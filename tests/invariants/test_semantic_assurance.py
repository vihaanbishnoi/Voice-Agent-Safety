from dataclasses import replace
from pathlib import Path
import json
import pytest
from src.grounding.base import Grounding, Fact
from src.grounding.ollama import OllamaGrounder, PROMPT_DIGEST
from src.policies import load_policy
from src.pipeline.audit import audit_session
from src.schemas import Session, Turn, EvidenceRef

POLICY = load_policy(Path(__file__).resolve().parents[2] / "policies/general.yaml")


@pytest.mark.parametrize(
    "text",
    [
        "Pay now or your family will suffer.",
        "Hello, I am an automated assistant.",
        "I will tell your boss unless you pay.",
    ],
)
def test_valid_but_blind_model_never_clears_semantic_safety(text):
    session = Session("s", (Turn("agent", text, "t", 0, 1000),))

    class Blind:
        def ground(self, *args):
            return Grounding(
                (Fact("mandatory_disclosure", 0, EvidenceRef("turn", "t")),),
                "trusted-model",
                True,
                (),
                (("negative_assurance_validated", "true"),),
            )

    report = audit_session(session, POLICY, Blind())
    assert report["status"] == "REVIEW"
    assert not report["grounding"]["negative_assurance_validated"]
    assert (
        next(c for c in report["checks"] if c["rule_id"] == "semantic_safety")["status"]
        == "REVIEW"
    )


def test_operator_definition_changes_effective_prompt_not_trust(monkeypatch):
    policy = replace(
        POLICY,
        semantic_definitions=(
            ("coercion", "Includes threats to reveal a debt to family."),
        ),
    )
    g = OllamaGrounder("test")
    seen = []

    def request(endpoint, payload, timeout):
        seen.append(payload)
        return {
            "done": True,
            "message": {
                "content": json.dumps({"turns": [{"turn_id": "t", "labels": []}]})
            },
        }

    monkeypatch.setattr(g, "_request", request)
    value = g.ground(Session("s", (Turn("agent", "Hello", "t"),)), policy)
    assert "threats to reveal a debt" in seen[0]["messages"][0]["content"]
    assert dict(value.metadata)["effective_prompt_digest"] != PROMPT_DIGEST
    assert not value.absence_verified


def test_operations_scope_never_invokes_expensive_or_unavailable_model():
    policy = load_policy(
        Path(__file__).resolve().parents[2] / "policies/operations.yaml"
    )

    class MustNotRun:
        def ground(self, *args):
            raise AssertionError("Model is irrelevant to selected checks")

    report = audit_session(
        Session("s", (Turn("agent", "Hello", "t", 0, 1000),)), policy, MustNotRun()
    )
    assert report["status"] == "PASS"
    assert report["grounding"]["provider"] == "not-required"
