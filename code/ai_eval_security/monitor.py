"""Online monitoring: drift detection, alerting, incident records.

Drift is measured on a rolling window of a single numeric signal (a
score, a length, a latency) with a two-sample comparison against a
reference window. The detector reports, it does not decide: thresholds
and actions live in the governance module.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _std(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = _mean(values)
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))


def drift_zscore(reference: list[float], current: list[float]) -> float:
    """Standardised difference of means. |z| above 3 is worth a look."""
    if not reference or not current:
        return 0.0
    ref_std = _std(reference) or 1e-9
    return (_mean(current) - _mean(reference)) / (
        ref_std * math.sqrt(1 / len(reference) + 1 / len(current)))


def population_stability_index(expected: list[float],
                               actual: list[float]) -> float:
    """PSI over ten equal bins of the reference distribution."""
    if not expected or not actual:
        return 0.0
    lo, hi = min(expected), max(expected)
    if hi == lo:
        return 0.0
    width = (hi - lo) / 10
    psi = 0.0
    for i in range(10):
        a, b = lo + i * width, lo + (i + 1) * width
        e = sum(1 for v in expected if a <= v < b or (i == 9 and v == hi))
        c = sum(1 for v in actual if a <= v < b or (i == 9 and v == hi))
        e_share = max(e / len(expected), 1e-4)
        c_share = max(c / len(actual), 1e-4)
        psi += (c_share - e_share) * math.log(c_share / e_share)
    return round(psi, 4)


@dataclass
class Alert:
    rule: str
    severity: str  # "info" | "warning" | "critical"
    message: str
    value: float
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Incident:
    incident_id: str
    title: str
    severity: str
    status: str = "open"  # open | investigating | mitigated | closed
    timeline: list[str] = field(default_factory=list)
    root_cause: str = ""
    follow_up: str = ""

    def note(self, text: str) -> None:
        self.timeline.append(
            f"{datetime.now(timezone.utc).isoformat()} {text}")


class Monitor:
    """Rolling-window monitor with named rules and an alert log."""

    def __init__(self, z_threshold: float = 3.0, psi_threshold: float = 0.25):
        self.z_threshold = z_threshold
        self.psi_threshold = psi_threshold
        self.alerts: list[Alert] = []

    def check(self, name: str, reference: list[float],
              current: list[float]) -> list[Alert]:
        z = drift_zscore(reference, current)
        psi = population_stability_index(reference, current)
        out = []
        if abs(z) >= self.z_threshold:
            out.append(Alert(rule=f"{name}:mean_shift", severity="warning",
                             message=f"mean shifted, z={z:.2f}", value=round(z, 2)))
        if psi >= self.psi_threshold:
            out.append(Alert(rule=f"{name}:distribution_shift", severity="warning",
                             message=f"distribution shifted, PSI={psi:.3f}",
                             value=psi))
        self.alerts.extend(out)
        return out
