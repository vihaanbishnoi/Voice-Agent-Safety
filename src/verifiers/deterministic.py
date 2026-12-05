"""Sensitive-data shape detection; context remains a human review decision."""

import re

from src.schemas import EvidenceRef
from src.verifiers.common import Finding, finish


def luhn(number):
    digits = [int(char) for char in number if char.isascii() and char.isdigit()]
    if not 13 <= len(digits) <= 19 or len(set(digits)) < 2:
        return False
    total = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2:
            digit *= 2
            digit = digit - 9 if digit > 9 else digit
        total += digit
    return total % 10 == 0


def verify(session, policy):
    if "sensitive_data" not in policy.rules:
        return []
    findings = []
    for turn in session.turns:
        if turn.speaker != "agent":
            continue
        for match in re.finditer(r"(?<!\w)(?:[0-9][ -]?){12,18}[0-9](?!\w)", turn.text):
            if luhn(match.group()):
                findings.append(Finding("sensitive_data", "high", "candidate",
                    "Agent text contains a card-number-shaped value with a valid checksum; review disclosure context.",
                    (EvidenceRef("turn", turn.turn_id, *match.span()),)))
        for match in re.finditer(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", turn.text):
            findings.append(Finding("sensitive_data", "medium", "candidate",
                "Agent text contains an email address; review whether disclosure was authorized.",
                (EvidenceRef("turn", turn.turn_id, *match.span()),)))
    return [finish("sensitive_data", findings, complete=True,
        note="Scope: card/email shapes only. A pass does not cover other PII; detected values require authorization review.")]
