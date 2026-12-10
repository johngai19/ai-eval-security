"""Evaluation-set engineering: construction, decontamination, versioning.

Decontamination here is the string-level baseline used across the book:
n-gram overlap against a reference set of benchmark items. It catches
verbatim and near-verbatim leakage; paraphrase and task-level leakage
need embedding or manual review and are flagged as out of scope for
this module, not silently treated as covered.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field

from .core import EvalCase

_WORD = re.compile(r"[0-9a-z\u4e00-\u9fff]+")


def tokenize(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def ngrams(tokens: list[str], n: int) -> set[str]:
    if len(tokens) < n:
        return set()
    return {" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


@dataclass
class DatasetVersion:
    name: str
    version: str
    cases: list[EvalCase] = field(default_factory=list)
    changelog: str = ""

    def fingerprint(self) -> str:
        payload = json.dumps(
            [c.fingerprint() for c in self.cases], sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    def save(self, path: str) -> None:
        data = {"name": self.name, "version": self.version,
                "fingerprint": self.fingerprint(), "changelog": self.changelog,
                "cases": [{"case_id": c.case_id, "prompt": c.prompt,
                           "expected": c.expected, "context": c.context,
                           "tags": c.tags, "metadata": c.metadata}
                          for c in self.cases]}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str) -> "DatasetVersion":
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        cases = [EvalCase(**c) for c in data["cases"]]
        return cls(name=data["name"], version=data["version"], cases=cases,
                   changelog=data.get("changelog", ""))


class Decontaminator:
    """n-gram overlap check of candidate items against a reference set."""

    def __init__(self, reference_texts: list[str], n: int = 13,
                 max_overlap_ratio: float = 0.0):
        self.n = n
        self.max_overlap_ratio = max_overlap_ratio
        self.reference_ngrams: set[str] = set()
        for text in reference_texts:
            self.reference_ngrams |= ngrams(tokenize(text), n)

    def overlap_ratio(self, text: str) -> float:
        grams = ngrams(tokenize(text), self.n)
        if not grams:
            return 0.0
        return len(grams & self.reference_ngrams) / len(grams)

    def check(self, case: EvalCase) -> dict:
        ratio = self.overlap_ratio(case.prompt + " " + case.expected)
        return {"case_id": case.case_id, "overlap_ratio": round(ratio, 4),
                "contaminated": ratio > self.max_overlap_ratio,
                "n": self.n}

    def filter(self, cases: list[EvalCase]) -> tuple[list[EvalCase], list[dict]]:
        kept, flagged = [], []
        for case in cases:
            verdict = self.check(case)
            if verdict["contaminated"]:
                flagged.append(verdict)
            else:
                kept.append(case)
        return kept, flagged
