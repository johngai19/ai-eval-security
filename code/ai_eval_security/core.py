"""Core types for ai-eval-security: evaluation cases, results and reports.

An evaluation case is one item: an input, the expected output or the
reference material, and the metadata that makes the result reproducible
(dataset version, model id, judge id, seed).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


@dataclass
class EvalCase:
    case_id: str
    prompt: str
    expected: str = ""
    context: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def fingerprint(self) -> str:
        return _sha(json.dumps(
            {"prompt": self.prompt, "expected": self.expected,
             "context": self.context}, sort_keys=True, ensure_ascii=False))


@dataclass
class EvalResult:
    case_id: str
    output: str
    scores: dict[str, float]
    passed: bool
    details: dict = field(default_factory=dict)


@dataclass
class EvalReport:
    dataset_name: str
    dataset_version: str
    model_id: str
    judge_id: str
    results: list[EvalResult]
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def summary(self) -> dict:
        n = len(self.results)
        if n == 0:
            return {"n": 0, "pass_rate": 0.0, "mean_scores": {}}
        passed = sum(1 for r in self.results if r.passed)
        keys = sorted({k for r in self.results for k in r.scores})
        means = {k: round(sum(r.scores.get(k, 0.0) for r in self.results) / n, 4)
                 for k in keys}
        return {"n": n, "pass_rate": round(passed / n, 4), "mean_scores": means}

    def to_json(self) -> str:
        return json.dumps({
            "dataset_name": self.dataset_name, "dataset_version": self.dataset_version,
            "model_id": self.model_id, "judge_id": self.judge_id,
            "created_at": self.created_at, "summary": self.summary(),
            "results": [{"case_id": r.case_id, "output": r.output,
                         "scores": r.scores, "passed": r.passed,
                         "details": r.details} for r in self.results],
        }, ensure_ascii=False, indent=2)
