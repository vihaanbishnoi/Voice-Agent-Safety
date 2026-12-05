"""Shared immutable results and validated evidence serialization."""

from dataclasses import asdict, dataclass

from src.schemas import Event, EvidenceRef, Session


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    certainty: str
    message: str
    evidence: tuple[EvidenceRef, ...]


@dataclass(frozen=True)
class Check:
    rule_id: str
    status: str
    findings: tuple[Finding, ...] = ()
    note: str = ""


def finish(rule, findings, *, complete=True, note=""):
    findings = tuple(findings)
    status = "FAIL" if any(f.certainty == "confirmed" for f in findings) else (
        "REVIEW" if findings or not complete else "PASS")
    return Check(rule, status, findings, note)


def serialize_finding(finding: Finding, session: Session) -> dict:
    result = asdict(finding)
    result["evidence"] = []
    for ref in finding.evidence:
        resolved = session.resolve_evidence(ref)
        record = asdict(ref)
        record["value"] = asdict(resolved) if isinstance(resolved, Event) else resolved
        result["evidence"].append(record)
    return result
