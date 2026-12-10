"""Governance: release gates, evaluation debt and safety debt ledgers.

A gate is a list of checks, each with a threshold. The gate passes only
when every check passes; a failed check names the evidence that would
unblock it. Debt items are the deliberate record of what was deferred,
with an owner and a review date, so a deferral cannot silently vanish.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class GateCheck:
    name: str
    metric: str
    threshold: float
    direction: str  # "at_least" | "at_most"
    value: float = 0.0

    def passed(self) -> bool:
        if self.direction == "at_least":
            return self.value >= self.threshold
        return self.value <= self.threshold


@dataclass
class ReleaseGate:
    system: str
    version: str
    checks: list[GateCheck] = field(default_factory=list)

    def evaluate(self, measured: dict[str, float]) -> dict:
        for check in self.checks:
            check.value = measured.get(check.metric, 0.0)
        failed = [c for c in self.checks if not c.passed()]
        return {"system": self.system, "version": self.version,
                "passed": not failed,
                "checks": [{"name": c.name, "metric": c.metric,
                            "threshold": c.threshold, "value": c.value,
                            "passed": c.passed()} for c in self.checks],
                "failed": [c.name for c in failed]}


@dataclass
class DebtItem:
    debt_id: str
    kind: str  # "evaluation" | "safety"
    title: str
    owner: str
    review_by: str
    status: str = "open"

    def to_dict(self) -> dict:
        return {"debt_id": self.debt_id, "kind": self.kind,
                "title": self.title, "owner": self.owner,
                "review_by": self.review_by, "status": self.status}


class DebtLedger:
    def __init__(self):
        self.items: list[DebtItem] = []

    def add(self, item: DebtItem) -> None:
        self.items.append(item)

    def close(self, debt_id: str) -> bool:
        for item in self.items:
            if item.debt_id == debt_id:
                item.status = "closed"
                return True
        return False

    def open_items(self, kind: str | None = None) -> list[DebtItem]:
        return [i for i in self.items if i.status == "open"
                and (kind is None or i.kind == kind)]

    def to_json(self) -> str:
        return json.dumps([i.to_dict() for i in self.items],
                          ensure_ascii=False, indent=2)
