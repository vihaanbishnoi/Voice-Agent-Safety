"""Small real-model concurrency probe through the durable queue; no scale extrapolation."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.queue import AuditQueue, configuration, work_once
from src.policies import load_policy


def main():
    policy = load_policy(ROOT / "policies/general.yaml")
    lock = json.loads((ROOT / "models/grounding.lock.json").read_text())
    cases = json.loads((ROOT / "data/evaluation/multiturn_v1/cases.json").read_text())[
        :4
    ]
    with tempfile.TemporaryDirectory(prefix="voiceguard-model-") as directory:
        q = AuditQueue(Path(directory) / "audit.sqlite", max_pending=4)
        start = perf_counter()
        for case in cases:
            q.enqueue(
                case["session"], configuration(policy, lock["model"], lock["digest"])
            )

        def worker():
            with q.worker_connection():
                while work_once(q, policy):
                    pass

        with ThreadPoolExecutor(max_workers=2) as executor:
            tasks = [executor.submit(worker) for _ in range(2)]
            for task in tasks:
                task.result()
        elapsed = perf_counter() - start
        reports = list(q.export())
        assert len(reports) == 4
        result = dict(
            calls=4,
            workers=2,
            elapsed_seconds=elapsed,
            calls_per_second=4 / elapsed,
            fully_classified=sum(
                r["report"]["grounding"]["all_turns_classified"] for r in reports
            ),
            review_fraction=sum(r["report"]["status"] == "REVIEW" for r in reports) / 4,
            model_digest=lock["digest"],
            reports=reports,
            scope="Four fixed multi-turn cases, two concurrent local CPU workers, real model, complete audit and durable SQLite persistence. Fallbacks remain included. Tiny contention probe, not production capacity evidence.",
        )
        (ROOT / "benchmarks/model_queue_results.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps({k: v for k, v in result.items() if k != "reports"}, indent=2))


if __name__ == "__main__":
    main()
