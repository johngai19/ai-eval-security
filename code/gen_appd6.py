#!/usr/bin/env python3
"""Generate book6 appendix D (exercise answers) and the subject index.

Appendix D: reads every chapter's ## 练习 section, then calls the gateway
once per chapter to write 解法要点 for the numbered exercises and the
self-test answers with reasons. Challenge and research questions are only
registered, with no answer, per the structure rules.
Index: built from a fixed term list with first-appearance chapters.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_book6 import call, STYLE

BASE = os.path.expanduser("~/workspace/tutorial-book/book6-evalsafety")
CH = os.path.join(BASE, "chapters")


def exercises_of(chno):
    text = open(os.path.join(CH, f"ch{chno:02d}.md"),
                encoding="utf-8").read()
    m = re.search(r"^## 练习\n(.*?)^## 自测\n", text, re.M | re.S)
    ex = m.group(1).strip() if m else ""
    m2 = re.search(r"^## 自测\n(.*?)^## 延伸阅读\n", text, re.M | re.S)
    quiz = m2.group(1).strip() if m2 else ""
    return ex, quiz


def appendix_d():
    parts = ["# 附录 D 练习答案",
             "",
             "本附录给出各章练习的解法要点与自测的答案及理由。挑战题与开放研究题只登记题号，不设答案。",
             ""]
    for chno in range(1, 25):
        path = os.path.join(CH, f"ch{chno:02d}.md")
        if not os.path.exists(path):
            parts.append(f"## 第 {chno} 章\n\n（本章未完成，答案待补。）\n")
            continue
        ex, quiz = exercises_of(chno)
        prompt = f"""为科技书《AI 评估、安全与红队实战》撰写附录 D 中第 {chno} 章的答案部分。

{STYLE}

第 {chno} 章的练习题面：
{ex}

第 {chno} 章的自测题面：
{quiz}

输出格式：先写「## 第 {chno} 章」，随后按题号逐题给解法要点（练习题）与答案加理由（自测题）。挑战题与开放研究题只写题号加一句「本题不设答案」，不编造答案。可运行题的解法要点须写明期望产出与对错判据。只输出答案正文，不写说明文字。"""
        parts.append(call(prompt).strip())
        print(f"appendix-d ch{chno:02d} done", flush=True)
    open(os.path.join(CH, "appendix-d.md"), "w", encoding="utf-8").write(
        "\n\n".join(parts) + "\n")


INDEX_TERMS = [
    ("评估集", "evaluation set"), ("能力评估", "capability evaluation"),
    ("任务评估", "task evaluation"), ("系统评估", "system evaluation"),
    ("判定者", "judge"), ("校准", "calibration"),
    ("位置偏差", "position bias"), ("长度偏差", "verbosity bias"),
    ("自我偏好", "self-preference"), ("忠实度", "faithfulness"),
    ("上下文精度", "context precision"), ("上下文召回", "context recall"),
    ("轨迹", "trajectory"), ("pass^k", "pass^k"),
    ("污染", "contamination"), ("去污染", "decontamination"),
    ("提示注入", "prompt injection"), ("间接注入", "indirect prompt injection"),
    ("跨步攻击链", "multi-step attack chain"), ("过度代理", "excessive agency"),
    ("探针", "probe"), ("攻击成功率", "attack success rate"),
    ("护栏", "guardrail"), ("PII", "PII"), ("脱敏", "anonymization"),
    ("漂移", "drift"), ("PSI", "PSI"), ("上线门禁", "release gate"),
    ("评估债务", "evaluation debt"), ("安全债务", "safety debt"),
    ("威胁建模", "threat modeling"), ("MCP 服务器", "MCP server"),
    ("序列化风险", "serialization risk"), ("garak", "garak"),
    ("PyRIT", "PyRIT"), ("promptfoo", "promptfoo"),
    ("Presidio", "Presidio"), ("NeMo Guardrails", "NeMo Guardrails"),
    ("inspect-ai", "inspect-ai"), ("DeepEval", "DeepEval"), ("Ragas", "Ragas"),
    ("OWASP LLM Top 10", "OWASP LLM Top 10"),
    ("NIST AI RMF", "NIST AI RMF"), ("ISO/IEC 42001", "ISO/IEC 42001"),
    ("EU AI Act", "EU AI Act"), ("红队", "red teaming"),
    ("人工红队", "human red teaming"), ("自动化红队", "automated red teaming"),
    ("监测", "monitoring"), ("事件响应", "incident response"),
]


def build_index():
    lines = ["# 主题索引", ""]
    found = {}
    for chno in range(1, 25):
        path = os.path.join(CH, f"ch{chno:02d}.md")
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8").read()
        for term, en in INDEX_TERMS:
            if term in text:
                found.setdefault(term, []).append(chno)
    for term, en in INDEX_TERMS:
        chs = found.get(term, [])
        if chs:
            lines.append(f"- {term}（{en}）：第 {', '.join(str(c) for c in chs)} 章")
    open(os.path.join(CH, "index.md"), "w", encoding="utf-8").write(
        "\n".join(lines) + "\n")
    print("index terms found:", len(found))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("all", "d"):
        appendix_d()
    if mode in ("all", "index"):
        build_index()
