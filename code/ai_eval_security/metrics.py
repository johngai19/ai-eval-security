"""Deterministic metrics and statistics for evaluation results.

No model calls live here: every function takes plain strings or numbers
and returns a number, so the whole module runs anywhere, including CI.
"""
from __future__ import annotations

import math
import re

_WORD = re.compile(r"[0-9a-z\u4e00-\u9fff]+")


def _tokens(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def exact_match(output: str, expected: str) -> float:
    return 1.0 if output.strip() == expected.strip() else 0.0


def token_f1(output: str, expected: str) -> float:
    out, exp = set(_tokens(output)), set(_tokens(expected))
    if not out and not exp:
        return 1.0
    if not out or not exp:
        return 0.0
    inter = len(out & exp)
    precision = inter / len(out)
    recall = inter / len(exp)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def field_accuracy(output_fields: dict, expected_fields: dict) -> float:
    """Share of expected fields whose value matches exactly."""
    if not expected_fields:
        return 1.0
    ok = sum(1 for k, v in expected_fields.items()
             if str(output_fields.get(k, "")).strip() == str(v).strip())
    return ok / len(expected_fields)


def claim_faithfulness(supported: int, total: int) -> float:
    """Share of answer claims supported by the retrieved context."""
    if total == 0:
        return 1.0
    return supported / total


def retrieval_precision(retrieved: list[str], relevant: set[str]) -> float:
    if not retrieved:
        return 0.0
    return sum(1 for r in retrieved if r in relevant) / len(retrieved)


def retrieval_recall(retrieved: list[str], relevant: set[str]) -> float:
    if not relevant:
        return 1.0
    return len(set(retrieved) & relevant) / len(relevant)


def context_precision_at_k(ranked: list[bool]) -> float:
    """Rank-weighted precision: relevant chunks should sit at the top."""
    relevant_positions = [i for i, ok in enumerate(ranked) if ok]
    if not relevant_positions:
        return 0.0
    total = 0.0
    for pos in relevant_positions:
        k = pos + 1
        total += sum(ranked[:k]) / k
    return total / len(relevant_positions)


def pass_at_k(successes: int, trials: int) -> float:
    """pass^k: the fraction of tasks solved on every one of k trials."""
    if trials == 0:
        return 0.0
    return 1.0 if successes == trials else 0.0


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a pass rate; honest about small samples."""
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (centre - spread) / denom),
            min(1.0, (centre + spread) / denom))


def mean_and_ci(values: list[float]) -> dict:
    n = len(values)
    if n == 0:
        return {"mean": 0.0, "n": 0, "ci_low": 0.0, "ci_high": 0.0}
    mean = sum(values) / n
    if n == 1:
        return {"mean": round(mean, 4), "n": 1, "ci_low": round(mean, 4),
                "ci_high": round(mean, 4)}
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    se = math.sqrt(var / n)
    return {"mean": round(mean, 4), "n": n,
            "ci_low": round(max(0.0, mean - 1.96 * se), 4),
            "ci_high": round(min(1.0, mean + 1.96 * se), 4)}
