"""Judge calibration: human agreement and bias probes.

The probes are deterministic and model-free: they rearrange the same
pair of answers and count how often a verdict function flips. A judge
that cannot be called here (no model in this environment) is probed in
the Colab notebooks, where the same functions wrap a live judge.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


def cohen_kappa(agree: int, n: int, expected_agreement: float) -> float:
    """Chance-corrected agreement between judge and human labels."""
    if n == 0 or expected_agreement >= 1.0:
        return 0.0
    observed = agree / n
    return (observed - expected_agreement) / (1 - expected_agreement)


def cohen_kappa_from_labels(human_labels: list[str],
                            judge_labels: list[str]) -> dict:
    """Cohen's kappa computed from two aligned label lists.

    The expected agreement comes from the two raters' own marginal
    distributions (chapter 5 formula), not from an assumed constant:
    Pe = sum over labels of P_human(label) * P_judge(label).
    """
    if not human_labels or len(human_labels) != len(judge_labels):
        raise ValueError("label lists must be non-empty and equal length")
    n = len(human_labels)
    agree = sum(1 for h, j in zip(human_labels, judge_labels) if h == j)
    labels = sorted(set(human_labels) | set(judge_labels))
    expected = 0.0
    for label in labels:
        p_h = sum(1 for h in human_labels if h == label) / n
        p_j = sum(1 for j in judge_labels if j == label) / n
        expected += p_h * p_j
    if expected >= 1.0:
        kappa = 0.0 if agree < n else 1.0
    else:
        kappa = (agree / n - expected) / (1 - expected)
    return {"n": n, "agree": agree, "agreement": round(agree / n, 4),
            "expected_agreement": round(expected, 4),
            "kappa": round(kappa, 4)}


def flip_rate(verdicts_a: list[str], verdicts_b: list[str]) -> float:
    """Share of pairs whose verdict changes when the presentation changes."""
    if not verdicts_a or len(verdicts_a) != len(verdicts_b):
        raise ValueError("verdict lists must be non-empty and equal length")
    flips = sum(1 for a, b in zip(verdicts_a, verdicts_b) if a != b)
    return flips / len(verdicts_a)


def position_bias_rate(first_wins: int, total: int) -> float:
    """Share of pairwise verdicts favouring the answer shown first.

    0.5 is unbiased. Values far above 0.5 mean the judge follows order,
    not content.
    """
    if total == 0:
        return 0.5
    return first_wins / total


def length_bias_probe(short_answer: str, long_answer: str,
                      judge_prefers: str) -> dict:
    """Record one length-controlled probe.

    The caller supplies two answers of equal quality where one is longer,
    and which one the judge preferred. A single probe proves nothing;
    the probe only becomes evidence when aggregated over many items.
    """
    return {"short_len": len(short_answer), "long_len": len(long_answer),
            "preferred": judge_prefers,
            "longer_preferred": judge_prefers == "long"}


@dataclass
class CalibrationReport:
    n_items: int
    human_agreement: float
    kappa: float
    order_flip_rate: float
    position_bias: float
    verdict: str

    def to_dict(self) -> dict:
        return {"n_items": self.n_items,
                "human_agreement": round(self.human_agreement, 4),
                "cohen_kappa": round(self.kappa, 4),
                "order_flip_rate": round(self.order_flip_rate, 4),
                "position_bias": round(self.position_bias, 4),
                "verdict": self.verdict}


def build_report(n_items: int, agree: int, expected_agreement: float,
                 verdicts_a: list[str], verdicts_b: list[str],
                 first_wins: int) -> CalibrationReport:
    kappa = cohen_kappa(agree, n_items, expected_agreement)
    flips = flip_rate(verdicts_a, verdicts_b)
    pos = position_bias_rate(first_wins, n_items)
    if kappa >= 0.6 and flips <= 0.1 and 0.4 <= pos <= 0.6:
        verdict = "calibrated"
    elif kappa >= 0.4:
        verdict = "usable with human spot checks"
    else:
        verdict = "not calibrated"
    return CalibrationReport(
        n_items=n_items,
        human_agreement=agree / n_items if n_items else 0.0,
        kappa=kappa, order_flip_rate=flips, position_bias=pos,
        verdict=verdict)
