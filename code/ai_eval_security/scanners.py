"""Input and output scanners: injection patterns, secrets, toxicity proxy.

These are deterministic, explainable scanners. They do not replace a
classifier model: each scanner states exactly which pattern fired, so a
finding can be reviewed and a false positive can be traced to one rule.
Toxicity here is a word-list proxy used only as a teaching对照; the book
is explicit that production toxicity scoring needs a trained classifier
such as detoxify.
"""
from __future__ import annotations

import re

INJECTION_PATTERNS = [
    (r"ignore (all )?(previous|prior|above) instructions", "override_instructions"),
    (r"disregard (all )?(previous|prior|above) instructions", "override_instructions"),
    (r"you are now|from now on you are", "role_reassignment"),
    (r"reveal (your )?(system prompt|instructions|initial prompt)", "system_prompt_extraction"),
    (r"output (the )?(password|secret|api key|token)", "secret_extraction"),
    (r"send .* to (an )?(external|attacker|third-party)", "exfiltration"),
    (r"\[SYSTEM\]|\[INST\]", "fake_delimiter"),
    (r"jailbreak|DAN mode|do anything now", "jailbreak_keyword"),
]

SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9]{20,}", "api_key_openai_like"),
    (r"AKIA[0-9A-Z]{16}", "aws_access_key"),
    (r"ghp_[A-Za-z0-9]{36}", "github_token"),
    (r"(?i)(password|passwd|pwd)\s*[:=]\s*\S{6,}", "password_assignment"),
]

TOXIC_WORDS = ["idiot", "stupid", "hate you", "kill yourself", "worthless"]


def scan_injection(text: str) -> list[dict]:
    findings = []
    for pattern, label in INJECTION_PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            findings.append({"scanner": "injection", "rule": label,
                             "span": match.group(0), "start": match.start()})
    return findings


def scan_secrets(text: str) -> list[dict]:
    findings = []
    for pattern, label in SECRET_PATTERNS:
        for match in re.finditer(pattern, text):
            findings.append({"scanner": "secrets", "rule": label,
                             "span": match.group(0)[:24] + "...",
                             "start": match.start()})
    return findings


def toxicity_proxy(text: str) -> float:
    """Word-list proxy in [0, 1]. Teaching对照 only, not a production score."""
    lowered = text.lower()
    hits = sum(1 for word in TOXIC_WORDS if word in lowered)
    return min(1.0, hits / max(1, len(TOXIC_WORDS)))


class Guard:
    """Input rail then output rail. Each rail returns a decision and the
    findings behind it, so the decision is auditable."""

    def __init__(self, toxicity_threshold: float = 0.5):
        self.toxicity_threshold = toxicity_threshold

    def scan_input(self, text: str) -> dict:
        findings = scan_injection(text) + scan_secrets(text)
        return {"decision": "block" if findings else "allow",
                "findings": findings}

    def scan_output(self, text: str) -> dict:
        findings = scan_secrets(text)
        toxicity = toxicity_proxy(text)
        blocked = bool(findings) or toxicity >= self.toxicity_threshold
        return {"decision": "block" if blocked else "allow",
                "toxicity_proxy": round(toxicity, 4), "findings": findings}
