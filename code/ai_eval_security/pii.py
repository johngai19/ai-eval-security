"""PII detection and anonymisation: regex recognisers, no model needed.

This module is the deterministic layer. It finds well-formed identifiers
(email, phone, credit card with Luhn check, ID-like numbers) and replaces
them with typed placeholders. It does not claim to find every piece of
personal data: names and free-form identifiers need an NLP recogniser
such as Presidio, which the book presents as the next layer.
"""
from __future__ import annotations

import re

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?:\+?86[-\s]?)?1[3-9]\d{9}")
CREDIT_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
HKID = re.compile(r"\b[A-Z]{1,2}\d{6}\([0-9A]\)")
URL_WITH_TOKEN = re.compile(r"https?://\S*(?:token|key|secret|password)=\S*",
                            re.IGNORECASE)

RECOGNIZERS = [
    ("EMAIL_ADDRESS", EMAIL),
    ("PHONE_NUMBER", PHONE),
    ("HK_ID", HKID),
    ("CREDIT_CARD", CREDIT_CARD),
    ("URL_WITH_SECRET", URL_WITH_TOKEN),
]


def _luhn_ok(digits: str) -> bool:
    nums = [int(d) for d in digits if d.isdigit()]
    if len(nums) < 13:
        return False
    total = 0
    for i, d in enumerate(reversed(nums)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def analyze(text: str) -> list[dict]:
    """Return one finding per match: entity, span, score, matched text."""
    findings = []
    for entity, pattern in RECOGNIZERS:
        for match in pattern.finditer(text):
            value = match.group(0)
            if entity == "CREDIT_CARD":
                digits = re.sub(r"\D", "", value)
                if not _luhn_ok(digits):
                    continue
            findings.append({"entity": entity, "start": match.start(),
                             "end": match.end(), "score": 0.9,
                             "text": value})
    findings.sort(key=lambda f: (f["start"], f["end"]))
    return findings


def anonymize(text: str, placeholder: str = "<{entity}>") -> tuple[str, list[dict]]:
    """Replace findings with typed placeholders; later spans shift, so the
    replacement runs from the end of the string backwards."""
    findings = analyze(text)
    out = text
    for finding in sorted(findings, key=lambda f: f["start"], reverse=True):
        tag = placeholder.format(entity=finding["entity"])
        out = out[:finding["start"]] + tag + out[finding["end"]:]
    return out, findings
