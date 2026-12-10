"""Evaluation runner: deterministic scoring over an EvalCase list.

The runner takes a target callable and a scorer callable. The scorer
receives (case, output) and returns (scores, passed). All model-specific
behaviour lives in the target and the scorer, so the runner itself is
pure plumbing and fully testable without any model.
"""
from __future__ import annotations

from .core import EvalCase, EvalReport, EvalResult


def run_evaluation(dataset_name: str, dataset_version: str, model_id: str,
                   judge_id: str, cases: list[EvalCase], target,
                   scorer) -> EvalReport:
    results = []
    for case in cases:
        output = target(case.prompt)
        scores, passed = scorer(case, output)
        results.append(EvalResult(case_id=case.case_id, output=output,
                                  scores=scores, passed=passed))
    return EvalReport(dataset_name=dataset_name,
                      dataset_version=dataset_version, model_id=model_id,
                      judge_id=judge_id, results=results)
