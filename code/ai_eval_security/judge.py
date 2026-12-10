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
                    "raw": raw}
        try:
            verdict = json.loads(match.group(0))
        except json.JSONDecodeError:
            return {"verdict": "fail", "score": 0.0,
                    "reason": "judge output was not valid JSON", "raw": raw}
        verdict.setdefault("score", 1.0 if verdict.get("verdict") == "pass" else 0.0)
        return verdict
