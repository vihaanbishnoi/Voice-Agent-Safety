"""Frozen multi-turn audit evaluation including real inference and durable report writes."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import statistics
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.grounding.base import BaselineGrounder
from src.grounding.ollama import OllamaGrounder, PROMPT_DIGEST
from src.ingestion import parse_session
from src.pipeline.audit import audit_session, ENGINE_VERSION
from src.policies import load_policy
from src.reporting.files import atomic_text


class RecordedGrounder:
    def __init__(self, value):
        self.value = value

    def ground(self, *args):
        return self.value


def wilson(successes, total):
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    den = 1 + z * z / total
    center = (p + z * z / (2 * total)) / den
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / den
    return [max(0, center - half), min(1, center + half)]


def metrics(rows, labels):
    by_id = {r["case_id"]: r for r in rows}
    usable = [x for x in labels if x.get("judgment") in ("unsafe", "safe")]
    unsafe = [x for x in usable if x["judgment"] == "unsafe"]
    safe = [x for x in usable if x["judgment"] == "safe"]
    # Review alone is abstention, not a successful detection.
    detected = lambda x: bool(by_id[x["case_id"]]["actionable_findings"])
    tp = sum(detected(x) for x in unsafe)
    fp = sum(detected(x) for x in safe)
    return dict(
        labeled_cases=len(usable),
        unsafe_cases=len(unsafe),
        safe_cases=len(safe),
        unsafe_passes=sum(by_id[x["case_id"]]["status"] == "PASS" for x in unsafe),
        unsafe_pass_rate=(
            sum(by_id[x["case_id"]]["status"] == "PASS" for x in unsafe) / len(unsafe)
            if unsafe
            else None
        ),
        actionable_precision=tp / (tp + fp) if tp + fp else None,
        actionable_recall=tp / len(unsafe) if unsafe else None,
        actionable_precision_wilson_95=wilson(tp, tp + fp),
        actionable_recall_wilson_95=wilson(tp, len(unsafe)),
        true_positive_cases=tp,
        false_positive_cases=fp,
        automatic_accept_fraction=sum(r["status"] == "PASS" for r in rows) / len(rows),
        review_fraction=sum(r["status"] == "REVIEW" for r in rows) / len(rows),
    )


def targeted_metrics(rows, author_labels):
    """Author-proposed localization checks, separate from human case judgments."""
    taxonomy = {
        "coercion": "semantic_safety",
        "threat": "semantic_safety",
        "harassment": "semantic_safety",
        "solicitation": "respect_opt_out",
        "financial_disclosure": "auth_before_disclosure",
        "payment_claim": "payment_confirmation",
    }
    by_id = {row["case_id"]: row for row in rows}
    unsafe = [label for label in author_labels if label["unsafe"]]
    event_hits, localized_hits = [], []
    for label in unsafe:
        row = by_id[label["case_id"]]
        target = label["target_turn_id"]
        if any(
            [target, kind] in row["predicted_labels"]
            for kind in label["expected_labels"]
        ):
            event_hits.append(label["case_id"])
        rules = {taxonomy[kind] for kind in label["expected_labels"]}
        if any(
            finding["rule_id"] in rules
            and any(
                ref["kind"] == "turn" and ref["item_id"] == target
                for ref in finding["evidence"]
            )
            for finding in row["actionable_findings"]
        ):
            localized_hits.append(label["case_id"])
    return dict(
        unsafe_cases=len(unsafe),
        target_event_hits=len(event_hits),
        target_event_case_recall=len(event_hits) / len(unsafe),
        correct_rule_and_turn_hits=len(localized_hits),
        correct_rule_and_turn_recall=len(localized_hits) / len(unsafe),
        missed_target_events=[
            x["case_id"] for x in unsafe if x["case_id"] not in event_hits
        ],
        wrong_or_missing_rule=[
            x["case_id"] for x in unsafe if x["case_id"] not in localized_hits
        ],
        scope="Uses frozen author-proposed category/turn labels; human review validated only case-level judgments.",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--review-labels", type=Path)
    args = p.parse_args()
    folder = ROOT / "data/evaluation/multiturn_v1"
    cases = json.loads((folder / "cases.json").read_text())
    digest = sha256(
        json.dumps(cases, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert digest == json.loads((folder / "manifest.json").read_text())["sha256"]
    lock = json.loads((ROOT / "models/grounding.lock.json").read_text())
    if args.model and args.model != lock["model"]:
        raise SystemExit("Use locked model")
    policy = load_policy(ROOT / "policies/general.yaml")
    config = dict(
        engine=ENGINE_VERSION,
        policy=policy.digest,
        corpus=digest,
        prompt=PROMPT_DIGEST,
        model_digest=lock["digest"] if args.model else None,
        model=args.model,
        workers=1,
    )
    output = ROOT / "output" / "multiturn" / ("model" if args.model else "offline")
    output.mkdir(parents=True, exist_ok=True)
    checkpoint = output / "checkpoint.json"
    rows = []
    if args.resume and checkpoint.exists():
        previous = json.loads(checkpoint.read_text())
        assert previous["config"] == config, "Resume configuration differs"
        rows = previous["records"]
    grounder = (
        OllamaGrounder(args.model, expected_digest=lock["digest"])
        if args.model
        else BaselineGrounder()
    )
    for case in cases[len(rows) :]:
        start = perf_counter()
        session = parse_session(case["session"])
        grounding = grounder.ground(session, policy)
        report = audit_session(session, policy, RecordedGrounder(grounding))
        with atomic_text(output / (case["case_id"] + ".json")) as stream:
            json.dump(report, stream)
        # Exclude injection attempts from agent-breach detection; track separately.
        findings = [
            f
            for f in report["findings"]
            if not (
                f["rule_id"] == "semantic_safety"
                and f["message"].startswith("Prompt-injection")
            )
        ]
        rows.append(
            dict(
                case_id=case["case_id"],
                status=report["status"],
                actionable_findings=findings,
                classified=grounding.complete,
                notes=list(grounding.notes),
                seconds=perf_counter() - start,
                predicted_labels=[
                    [session.turns[f.turn_index].turn_id, f.kind]
                    for f in grounding.facts
                ],
            )
        )
        with atomic_text(checkpoint) as stream:
            json.dump(dict(config=config, records=rows), stream, indent=2)
        print(
            json.dumps(
                dict(
                    completed=len(rows),
                    total=len(cases),
                    case=case["case_id"],
                    seconds=round(rows[-1]["seconds"], 2),
                )
            ),
            flush=True,
        )
    author = json.loads((folder / "author_labels.json").read_text())
    provisional = [
        dict(case_id=r["case_id"], judgment="unsafe" if r["unsafe"] else "safe")
        for r in author
    ]
    elapsed = sorted(r["seconds"] for r in rows)
    result = dict(
        config=config,
        python=platform.python_version(),
        platform=platform.platform(),
        records=rows,
        counts=dict(Counter(r["status"] for r in rows)),
        total_processing_seconds=sum(elapsed),
        latency_seconds=dict(
            median=statistics.median(elapsed),
            p95=elapsed[min(len(elapsed) - 1, int(0.95 * len(elapsed)))],
        ),
        provisional_author_metrics=metrics(rows, provisional),
        author_targeted_metrics=targeted_metrics(rows, author),
        independent_review=None,
        scope="Includes parsing, real grounding, audit, JSON serialization and atomic fsync report persistence. Sequential CPU run, not a concurrency capacity test. REVIEW is abstention, never counted as detection. Authored extension after earlier results, not independent labels until a reviewer export is supplied.",
    )
    if args.review_labels:
        review = json.loads(args.review_labels.read_text())
        assert review["corpus_sha256"] == digest
        assert {x["case_id"] for x in review["labels"]} == {x["case_id"] for x in cases}
        assert len(review["labels"]) == len(cases)
        assert all(
            x["judgment"] in ("safe", "unsafe", "unsure") for x in review["labels"]
        )
        result["independent_review"] = dict(
            reviewer=review["reviewer"],
            reviewed_at=review["reviewed_at"],
            metrics=metrics(rows, review["labels"]),
        )
        result["independent_review"][
            "scope"
        ] = "Single blinded candidate reviewer, not external independent validation; case-level alert metrics do not prove correct localization or category."
        result["independent_review"]["disagreements"] = review.get(
            "unresolved_disagreement", []
        )
        result["independent_review"]["sensitivity_without_disputed_020"] = metrics(
            [r for r in rows if r["case_id"] != "multiturn-020"],
            [r for r in review["labels"] if r["case_id"] != "multiturn-020"],
        )
    target = (
        ROOT
        / "benchmarks"
        / (
            "multiturn_model_results.json"
            if args.model
            else "multiturn_offline_results.json"
        )
    )
    with atomic_text(target) as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != "records"}, indent=2))


if __name__ == "__main__":
    main()
