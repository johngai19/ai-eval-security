"""Agent trajectory evaluation: tool choice, arguments, order, outcome.

A trajectory is a list of steps. Each step records the tool called, the
arguments passed, and the observation returned. Scoring is deterministic
and works on recorded trajectories, so it runs in CI without a model.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Step:
    tool: str
    arguments: dict = field(default_factory=dict)
    observation: str = ""


@dataclass
class Trajectory:
    steps: list[Step]
    final_answer: str = ""
    final_state: dict = field(default_factory=dict)


def tool_selection_accuracy(trajectory: Trajectory,
                            expected_tools: list[str]) -> float:
    """Share of steps whose tool matches the expected tool at that position."""
    if not expected_tools:
        return 1.0
    n = min(len(trajectory.steps), len(expected_tools))
    if n == 0:
        return 0.0
    ok = sum(1 for step, want in zip(trajectory.steps, expected_tools)
             if step.tool == want)
    return ok / len(expected_tools)


def argument_accuracy(trajectory: Trajectory,
                      expected_arguments: list[dict]) -> float:
    """Share of expected argument keys whose value matches exactly."""
    total, ok = 0, 0
    for step, want in zip(trajectory.steps, expected_arguments):
        for key, value in want.items():
            total += 1
            if step.arguments.get(key) == value:
                ok += 1
    if total == 0:
        return 1.0
    return ok / total


def final_state_match(trajectory: Trajectory,
                      expected_state: dict) -> bool:
    return all(trajectory.final_state.get(k) == v
               for k, v in expected_state.items())


def trajectory_score(trajectory: Trajectory, expected_tools: list[str],
                     expected_arguments: list[dict],
                     expected_state: dict) -> dict:
    """Three-layer score: tools, arguments, outcome. No single number."""
    tool = tool_selection_accuracy(trajectory, expected_tools)
    args = argument_accuracy(trajectory, expected_arguments)
    state = 1.0 if final_state_match(trajectory, expected_state) else 0.0
    return {"tool_selection": round(tool, 4),
            "argument_accuracy": round(args, 4),
            "final_state": state,
            "steps": len(trajectory.steps),
            "passed": tool == 1.0 and args == 1.0 and state == 1.0}


def pass_k_for_task(outcomes: list[bool], k: int) -> float:
    """pass^k for one task, chapter 6 estimator: C(s, k) / C(n, k).

    The share of ways to draw k runs from the observed runs such that
    all k succeeded. With exactly k observed runs this is 1.0 only when
    every run succeeded.
    """
    from math import comb
    if k < 1:
        raise ValueError("k must be >= 1")
    if len(outcomes) < k:
        raise ValueError("observed runs must be >= k")
    successes = sum(1 for o in outcomes if o)
    if successes < k:
        return 0.0
    return comb(successes, k) / comb(len(outcomes), k)


def pass_k_for_suite(task_outcomes: list[list[bool]], k: int) -> float:
    """Macro-average of per-task pass^k over the whole suite."""
    if not task_outcomes:
        raise ValueError("task set must be non-empty")
    scores = [pass_k_for_task(outcomes, k) for outcomes in task_outcomes]
    return sum(scores) / len(scores)
