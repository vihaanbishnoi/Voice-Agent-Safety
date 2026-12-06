"""Load versioned policies. Files use the JSON subset of YAML 1.2."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re

from src.ingestion import _read_json
from src.schemas import nonempty

RULES = frozenset({"auth_before_disclosure", "respect_opt_out", "mandatory_disclosure",
    "payment_confirmation", "sensitive_data", "repetition", "response_delay",
    "overlap", "semantic_safety"})
KINDS = frozenset({"financial_disclosure", "opt_out", "solicitation", "mandatory_disclosure",
    "payment_claim", "threat", "harassment", "coercion", "prompt_injection", "termination"})


@dataclass(frozen=True)
class Policy:
    profile_id: str
    version: str
    digest: str
    rules: tuple[str, ...]
    patterns: tuple[tuple[str, str, str], ...]
    max_response_ms: int
    max_overlap_ms: int
    repetition_limit: int
    disclosure_by_turn: int
    auth_ttl_ms: int = 300000
    semantic_definitions: tuple[tuple[str, str], ...] = ()


def load_policy(path: Path) -> Policy:
    raw = _read_json(path)
    if not isinstance(raw, dict):
        raise ValueError("policy must be an object")
    allowed = {"profile_id", "version", "description", "rules", "patterns", "thresholds", "semantic_definitions"}
    if set(raw) - allowed:
        raise ValueError("unknown policy fields")
    for field in ("profile_id", "version"):
        nonempty(raw.get(field), field)
    rules = raw.get("rules")
    if not isinstance(rules, list) or not rules or any(not isinstance(r, str) or r not in RULES for r in rules):
        raise ValueError("policy must select supported rules")
    if len(set(rules)) != len(rules):
        raise ValueError("duplicate policy rule")
    patterns = []
    raw_patterns = raw.get("patterns", [])
    if not isinstance(raw_patterns, list):
        raise ValueError("patterns must be an array")
    for item in raw_patterns:
        if not isinstance(item, dict) or set(item) != {"kind", "speaker", "regex"}:
            raise ValueError("pattern requires kind, speaker, regex")
        if not isinstance(item["kind"], str) or item["kind"] not in KINDS or item["speaker"] not in ("agent", "customer"):
            raise ValueError("unsupported pattern kind or speaker")
        nonempty(item["regex"], "regex")
        if len(item["regex"]) > 1000:
            raise ValueError("pattern too long")
        try:
            compiled = re.compile(item["regex"], re.IGNORECASE)
        except re.error as exc:
            raise ValueError(f"invalid policy pattern: {exc}") from exc
        if compiled.search(""):
            raise ValueError("pattern cannot match empty text")
        patterns.append((item["kind"], item["speaker"], item["regex"]))
    thresholds = raw.get("thresholds", {})
    defaults = {"max_response_ms": 5000, "max_overlap_ms": 1000,
                "repetition_limit": 3, "disclosure_by_turn": 2, "auth_ttl_ms": 300000}
    if not isinstance(thresholds, dict) or set(thresholds) - set(defaults):
        raise ValueError("unknown threshold")
    defaults.update(thresholds)
    for key, value in defaults.items():
        if type(value) is not int or value < 1:
            raise ValueError(f"{key} must be a positive integer")
    digest = sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    definitions = raw.get("semantic_definitions", {})
    if not isinstance(definitions,dict) or set(definitions)-KINDS:
        raise ValueError("semantic definitions must use supported event kinds")
    for kind, definition in definitions.items():
        nonempty(definition, "semantic definition")
        if len(definition)>1000:
            raise ValueError("semantic definition exceeds 1000 characters")
    return Policy(raw["profile_id"], raw["version"], digest, tuple(rules), tuple(patterns),
                  semantic_definitions=tuple(sorted(definitions.items())), **defaults)
