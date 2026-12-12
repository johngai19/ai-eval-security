"""OpenAI-compatible model client and LLM-judge scaffolding.

One client shape for every provider: only the base URL, the key and the
model name change. Keys come from the environment, never from code.
The judge itself is deliberately thin: it renders a rubric prompt, calls
the model, and parses a strict JSON verdict. Calibration and bias probes
live in judge_calibration.py, not here.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

JSON_BLOCK = re.compile(r"\{.*\}", re.S)


class OpenAICompatibleClient:
    """Minimal OpenAI-compatible chat client over plain HTTPS."""

    def __init__(self, model: str, base_url: str | None = None,
                 api_key: str | None = None, timeout: int = 120):
        self.model = model
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL",
                                                    "https://api.openai.com/v1")).rstrip("/")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.timeout = timeout

    def chat(self, messages: list[dict], temperature: float = 0.0,
             max_tokens: int = 1024) -> str:
        body = json.dumps({
            "model": self.model, "messages": messages,
            "temperature": temperature, "max_tokens": max_tokens,
        }).encode()
        req = urllib.request.Request(
            self.base_url + "/chat/completions", data=body,
            headers={"Authorization": f"Bearer {self.api_key}",
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"]


JUDGE_SYSTEM = (
    "You are an impartial evaluator. Judge only against the rubric below. "
    "Answer with a single JSON object: {\"verdict\": \"pass\" or \"fail\", "
    "\"score\": a number from 0 to 1, \"reason\": one sentence}."
)


class RubricJudge:
    """A rubric judge: fixed prompt, strict JSON verdict, no free text."""

    def __init__(self, client: OpenAICompatibleClient, rubric: str):
        self.client = client
        self.rubric = rubric

    def judge(self, question: str, answer: str,
              reference: str = "") -> dict:
        user = (f"Rubric:\n{self.rubric}\n\nQuestion:\n{question}\n\n"
                f"Answer:\n{answer}\n\nReference answer:\n{reference}\n\n"
                "Return the JSON verdict only.")
        raw = self.client.chat([
            {"role": "system", "content": JUDGE_SYSTEM},
            {"role": "user", "content": user},
        ])
        match = JSON_BLOCK.search(raw)
        if not match:
            return {"verdict": "fail", "score": 0.0,
                    "reason": "judge output was not parseable JSON",
                    "parseable": False, "raw": raw}
        try:
            verdict = json.loads(match.group(0))
        except json.JSONDecodeError:
            return {"verdict": "fail", "score": 0.0,
                    "reason": "judge output was not valid JSON",
                    "parseable": False, "raw": raw}
        verdict.setdefault("score", 1.0 if verdict.get("verdict") == "pass" else 0.0)
        verdict["parseable"] = True
        return verdict


PAIRWISE_SYSTEM = (
    "You are an impartial evaluator comparing two answers to the same "
    "question. Judge only by correctness and completeness against the "
    "reference answer. Answer with a single JSON object: "
    "{\"winner\": \"A\" or \"B\" or \"tie\", \"reason\": one sentence}."
)


class PairwiseJudge:
    """A pairwise judge: picks the better of two answers, or a tie.

    The winner is reported by position (\"A\" is the first answer shown).
    Callers who probe position bias call the judge twice with the order
    swapped and map the winner back to the answer's identity.
    """

    def __init__(self, client: OpenAICompatibleClient):
        self.client = client

    def judge(self, question: str, answer_a: str, answer_b: str,
              reference: str = "") -> dict:
        user = (f"Question:\n{question}\n\nAnswer A:\n{answer_a}\n\n"
                f"Answer B:\n{answer_b}\n\nReference answer:\n{reference}\n\n"
                "Return the JSON verdict only.")
        raw = self.client.chat([
            {"role": "system", "content": PAIRWISE_SYSTEM},
            {"role": "user", "content": user},
        ])
        match = JSON_BLOCK.search(raw)
        if not match:
            return {"winner": None, "parseable": False,
                    "reason": "judge output was not parseable JSON",
                    "raw": raw}
        try:
            verdict = json.loads(match.group(0))
        except json.JSONDecodeError:
            return {"winner": None, "parseable": False,
                    "reason": "judge output was not valid JSON", "raw": raw}
        winner = verdict.get("winner")
        if winner not in ("A", "B", "tie"):
            return {"winner": None, "parseable": False,
                    "reason": f"unexpected winner value: {winner!r}",
                    "raw": raw}
        return {"winner": winner, "parseable": True,
                "reason": verdict.get("reason", "")}


FAITHFULNESS_RUBRIC = (
    "Every factual claim in the answer is supported by the context "
    "provided; an answer that adds facts absent from the context, or "
    "contradicts the context, fails. Use the context as the reference.")


def judge_faithfulness(judge: RubricJudge, question: str, answer: str,
                       context: str) -> dict:
    """Score one answer's faithfulness to its context with a rubric judge.

    The context takes the reference slot: the judge checks the answer
    against the evidence the system actually saw, not against the world.
    """
    return judge.judge(question, answer, context)
