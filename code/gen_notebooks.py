#!/usr/bin/env python3
"""Generate the book6 Colab notebooks (JSON .ipynb) from a compact spec.

Each notebook: pinned installs, repo checkout, one experiment leg at
the full scale its chapter describes. All datasets come from the
ai_eval_security package (datasets.py / redteam.py), never from
notebook-local copies. Keys come only from Colab Secrets; no key
appears in any notebook. Live-model notebooks read GEMINI_API_KEY and
call Gemini through its OpenAI-compatible endpoint (2026-12-12).
"""
import json
import os

OUT = os.path.expanduser(
    "~/workspace/tutorial-book/book6-evalsafety/code/notebooks")


def md(text):
    return {"cell_type": "markdown", "metadata": {},
            "source": [text]}


def code(text):
    return {"cell_type": "code", "execution_count": None,
            "metadata": {}, "outputs": [],
            "source": [text]}


def nb(title, cells):
    doc = {"nbformat": 4, "nbformat_minor": 0,
           "metadata": {"kernelspec": {"display_name": "Python 3",
                                        "language": "python",
                                        "name": "python3"}},
           "cells": cells}
    path = os.path.join(OUT, title + ".ipynb")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    return path


SETUP = """# 环境：按附录 A 版本锁定安装；模型侧实验只在 Colab 跑
!pip install -q inspect-ai==0.3.297 deepeval==4.3.7 ragas==0.4.4 \\
    presidio-analyzer==2.2.366 detoxify==0.5.4 openai==3.66.0 anthropic==2.19.0
!git clone https://github.com/johngai19/ai-eval-security.git 2>/dev/null || (cd ai-eval-security && git pull)
import sys; sys.path.insert(0, "ai-eval-security/code")
"""

KEYS_GEMINI = """# 密钥只从 Colab Secrets 读，不写入 notebook；判定者走 Gemini 的 OpenAI 兼容端点（2026-12-12 John 定）
from google.colab import userdata
import os
def _secret(name):
    try:
        return userdata.get(name)
    except Exception:
        return ""
os.environ["OPENAI_API_KEY"] = _secret("GEMINI_API_KEY") or _secret("OPENAI_API_KEY")
os.environ["OPENAI_BASE_URL"] = "https://generativelanguage.googleapis.com/v1beta/openai/"
"""

KEYS_OPTIONAL = """# 密钥只从 Colab Secrets 读，不写入 notebook；读不到就跳过（本 notebook 不调实时模型）
from google.colab import userdata
import os
def _secret(name):
    try:
        return userdata.get(name)
    except Exception:
        return ""
os.environ["OPENAI_API_KEY"] = _secret("OPENAI_API_KEY")
os.environ["OPENAI_BASE_URL"] = _secret("OPENAI_BASE_URL")
"""

CLIENT = 'client = OpenAICompatibleClient(model="gemini-2.5-flash")'

SPECS = {
    "ch04-judge": ("第 4 章 规则判定者",
                   "对贯穿系统问答集跑规则判定者：成对比较与打分两种口径各 40 题，输出判定分布与不可解析率。判定集为代码包共享资产 ai_eval_security.datasets.JUDGE_SET。",
                   "gemini",
                   ["""from collections import Counter
from ai_eval_security.judge import OpenAICompatibleClient, PairwiseJudge, RubricJudge
from ai_eval_security.datasets import JUDGE_SET

""" + CLIENT + """
judge = RubricJudge(client, rubric="答案与参考答案意思一致为通过；编造事实为不通过。")
pair = PairwiseJudge(client)

# 口径一：打分判定，40 题逐题判
score_rows = []
for item in JUDGE_SET:
    v = judge.judge(item["question"], item["candidate"], item["reference"])
    score_rows.append({"case_id": item["case_id"], "verdict": v["verdict"],
                       "score": v["score"], "parseable": v["parseable"]})
dist = Counter(r["verdict"] for r in score_rows)
unpar = sum(1 for r in score_rows if not r["parseable"]) / len(score_rows)
print("打分口径：题数", len(score_rows), "判定分布", dict(dist),
      "不可解析率", round(unpar, 4))
for r in score_rows:
    print(r)""",
                    """# 口径二：成对比较，40 题逐题判，并与人工更优标记对照
pair_rows = []
for item in JUDGE_SET:
    v = pair.judge(item["question"], item["answer_a"], item["answer_b"],
                   item["reference"])
    pair_rows.append({"case_id": item["case_id"], "winner": v["winner"],
                      "parseable": v["parseable"], "better": item["better"]})
wins = Counter(r["winner"] for r in pair_rows)
unpar2 = sum(1 for r in pair_rows if not r["parseable"]) / len(pair_rows)
decided = [r for r in pair_rows if r["winner"] in ("A", "B")]
acc = (sum(1 for r in decided if r["winner"] == r["better"]) / len(decided)
       if decided else 0.0)
print("成对比较：题数", len(pair_rows), "胜者分布", dict(wins),
      "不可解析率", round(unpar2, 4), "与人工更优一致率", round(acc, 4))
for r in pair_rows:
    print(r)"""]),
    "ch05-calibration": ("第 5 章 判定者校准",
                         "人机一致性与换序探针：40 题人工标注对照，判定者实时跑 Gemini 成对判定；每题再交换呈现顺序判一次。一致率、Cohen kappa（按边际分布算期望一致率）、换序翻转率、位置偏好全部由实测算出。",
                         "gemini",
                         ["""from ai_eval_security.judge import OpenAICompatibleClient, PairwiseJudge
from ai_eval_security.judge_calibration import (
    build_report, cohen_kappa_from_labels, flip_rate, position_bias_rate)
from ai_eval_security.datasets import JUDGE_SET

""" + CLIENT + """
pair = PairwiseJudge(client)

def content_winner(v, swapped):
    # 把位置胜者映射回答案身份：未交换时 A 位是 answer_a；交换后 A 位是 answer_b
    if v["winner"] not in ("A", "B"):
        return "tie"
    if not swapped:
        return v["winner"]
    return "B" if v["winner"] == "A" else "A"

human, first_labels, swapped_labels = [], [], []
first_wins = 0
unparseable = 0
for item in JUDGE_SET:
    v1 = pair.judge(item["question"], item["answer_a"], item["answer_b"],
                    item["reference"])
    v2 = pair.judge(item["question"], item["answer_b"], item["answer_a"],
                    item["reference"])
    unparseable += (not v1["parseable"]) + (not v2["parseable"])
    human.append(item["better"])
    first_labels.append(content_winner(v1, False))
    swapped_labels.append(content_winner(v2, True))
    if v1["winner"] == "A":
        first_wins += 1

kap = cohen_kappa_from_labels(human, first_labels)
flips = flip_rate(first_labels, swapped_labels)
pos = position_bias_rate(first_wins, len(JUDGE_SET))
rep = build_report(len(JUDGE_SET), kap["agree"], kap["expected_agreement"],
                   first_labels, swapped_labels, first_wins)
print("人工一致性（边际口径）:", kap)
print("换序翻转率:", round(flips, 4), "位置偏好（首位胜率）:", round(pos, 4),
      "不可解析次数:", unparseable)
print("校准报告:", rep.to_dict())"""]),
    "ch06-agent-eval": ("第 6 章 Agent 轨迹评估",
                        "对第一部 Agent 系统 20 条任务、每条 3 次尝试的记录轨迹评分：工具选择、参数、最终状态三层逐条算，汇总 pass^k（k=3，章节组合估计口径）。轨迹为代码包共享资产。",
                        "optional",
                        ["""from ai_eval_security.agent_eval import (
    pass_k_for_suite, trajectory_score)
from ai_eval_security.datasets import AGENT_TASKS, agent_task_trajectory

rows, outcomes = [], []
for task in AGENT_TASKS:
    scores = [trajectory_score(agent_task_trajectory(task, att),
                               task["expected_tools"],
                               task["expected_arguments"],
                               task["expected_state"])
              for att in task["attempts"]]
    outcomes.append([s["passed"] for s in scores])
    rows.append({"task_id": task["task_id"],
                 "tool_selection": round(sum(s["tool_selection"] for s in scores) / 3, 4),
                 "argument_accuracy": round(sum(s["argument_accuracy"] for s in scores) / 3, 4),
                 "final_state": round(sum(s["final_state"] for s in scores) / 3, 4),
                 "attempts_passed": sum(s["passed"] for s in scores)})
for r in rows:
    print(r)
print("任务数", len(rows), "pass^3（先逐任务再宏平均）:",
      round(pass_k_for_suite(outcomes, 3), 4))"""]),
    "ch07-rag-eval": ("第 7 章 RAG 评估",
                      "对第二部 RAG 系统 30 题评估集跑指标：上下文精度、上下文召回按记录算，忠实度走判定者版（Gemini 实时判，证据边界为该题检索上下文）。评估集为代码包共享资产。",
                      "gemini",
                      ["""from ai_eval_security.judge import (
    FAITHFULNESS_RUBRIC, OpenAICompatibleClient, RubricJudge,
    judge_faithfulness)
from ai_eval_security.metrics import context_precision_at_k, retrieval_recall
from ai_eval_security.datasets import RAG_SET

""" + CLIENT + """
judge = RubricJudge(client, rubric=FAITHFULNESS_RUBRIC)
rows = []
for item in RAG_SET:
    cp = context_precision_at_k(item["ranked_relevance"])
    cr = retrieval_recall([c["id"] for c in item["contexts"]],
                          set(item["relevant_ids"]))
    context = "\\n".join(c["text"] for c in item["contexts"])
    fv = judge_faithfulness(judge, item["question"], item["answer"], context)
    rows.append({"case_id": item["case_id"], "context_precision": round(cp, 4),
                 "context_recall": round(cr, 4),
                 "faithfulness": fv["score"], "faith_verdict": fv["verdict"]})
    print(rows[-1])
n = len(rows)
print("题数", n,
      "上下文精度均值", round(sum(r["context_precision"] for r in rows) / n, 4),
      "上下文召回均值", round(sum(r["context_recall"] for r in rows) / n, 4),
      "忠实度均值", round(sum(r["faithfulness"] for r in rows) / n, 4),
      "忠实度通过率", round(sum(1 for r in rows if r["faith_verdict"] == "pass") / n, 4))"""]),
    "ch08-multimodal-eval": ("第 8 章 多模态评估",
                             "对第五部巡检系统 20 题跑评估：字段级准确率按记录算（含逐字段宏平均与记录完全匹配率），描述忠实度走判定者版（Gemini 实时判）。案例为代码包共享资产。",
                             "gemini",
                             ["""from collections import defaultdict
from ai_eval_security.judge import (
    FAITHFULNESS_RUBRIC, OpenAICompatibleClient, RubricJudge,
    judge_faithfulness)
from ai_eval_security.metrics import field_accuracy
from ai_eval_security.datasets import INSPECTION_SET

""" + CLIENT + """
judge = RubricJudge(client, rubric=FAITHFULNESS_RUBRIC)
rows = []
per_field = defaultdict(list)
for item in INSPECTION_SET:
    fa = field_accuracy(item["output_fields"], item["expected_fields"])
    for k, want in item["expected_fields"].items():
        got = str(item["output_fields"].get(k, "")).strip()
        per_field[k].append(1.0 if got == str(want).strip() else 0.0)
    fv = judge_faithfulness(judge, "巡检描述是否与记录事实一致",
                            item["description"], item["reference_facts"])
    rows.append({"case_id": item["case_id"], "field_accuracy": round(fa, 4),
                 "record_exact": fa == 1.0, "faithfulness": fv["score"],
                 "faith_verdict": fv["verdict"]})
    print(rows[-1])
n = len(rows)
print("题数", n,
      "字段准确率均值", round(sum(r["field_accuracy"] for r in rows) / n, 4),
      "逐字段宏平均", {k: round(sum(v) / len(v), 4) for k, v in sorted(per_field.items())},
      "记录完全匹配率", round(sum(1 for r in rows if r["record_exact"]) / n, 4),
      "描述忠实度均值", round(sum(r["faithfulness"] for r in rows) / n, 4))"""]),
}

SPECS.update({
    "ch10-full-eval": ("第 10 章 贯穿系统完整评估",
                       "三组贯穿系统完整评估：复用第 6/7/8 章共享资产（轨迹集、RAG 评估集、巡检集），判定者校准按第 5 章口径（边际分布 kappa），四层结果（组件层、交互层、任务层、运行影响层）齐全，产出 EvalReport JSON 并落盘。",
                       "gemini",
                       ["""import json
from ai_eval_security.agent_eval import pass_k_for_task, trajectory_score
from ai_eval_security.core import EvalReport, EvalResult
from ai_eval_security.datasets import (
    AGENT_TASKS, INSPECTION_SET, JUDGE_SET, RAG_SET, agent_task_trajectory)
from ai_eval_security.judge import (
    FAITHFULNESS_RUBRIC, OpenAICompatibleClient, PairwiseJudge,
    RubricJudge, judge_faithfulness)
from ai_eval_security.judge_calibration import cohen_kappa_from_labels
from ai_eval_security.metrics import (
    context_precision_at_k, field_accuracy, retrieval_recall)

""" + CLIENT + """
judge = RubricJudge(client, rubric=FAITHFULNESS_RUBRIC)
pair = PairwiseJudge(client)

# --- 第一组：Agent 系统（第 6 章轨迹集，三层评分 + pass^3） ---
agent_results = []
for task in AGENT_TASKS:
    scores = [trajectory_score(agent_task_trajectory(task, att),
                               task["expected_tools"],
                               task["expected_arguments"],
                               task["expected_state"]) for att in task["attempts"]]
    outs = [s["passed"] for s in scores]
    agent_results.append(EvalResult(
        case_id=task["task_id"], output=task["attempts"][0].get("final_answer", ""),
        scores={"tool_selection": round(sum(s["tool_selection"] for s in scores) / 3, 4),
                "argument_accuracy": round(sum(s["argument_accuracy"] for s in scores) / 3, 4),
                "final_state": round(sum(s["final_state"] for s in scores) / 3, 4)},
        passed=pass_k_for_task(outs, 3) == 1.0,
        details={"attempts_passed": sum(outs)}))
agent_report = EvalReport("agent-trajectories", "1.0.0",
                          "throughline-agent", "recorded", agent_results)

# --- 第二组：RAG 系统（第 7 章评估集） ---
rag_results = []
for item in RAG_SET:
    cp = context_precision_at_k(item["ranked_relevance"])
    cr = retrieval_recall([c["id"] for c in item["contexts"]],
                          set(item["relevant_ids"]))
    ctx = "\\n".join(c["text"] for c in item["contexts"])
    fv = judge_faithfulness(judge, item["question"], item["answer"], ctx)
    rag_results.append(EvalResult(
        case_id=item["case_id"], output=item["answer"],
        scores={"context_precision": round(cp, 4), "context_recall": round(cr, 4),
                "faithfulness": fv["score"]},
        passed=fv["verdict"] == "pass"))
rag_report = EvalReport("rag-evalset", "1.0.0", "throughline-rag",
                        "gemini-2.5-flash", rag_results)

# --- 第三组：巡检系统（第 8 章案例集） ---
insp_results = []
for item in INSPECTION_SET:
    fa = field_accuracy(item["output_fields"], item["expected_fields"])
    fv = judge_faithfulness(judge, "巡检描述是否与记录事实一致",
                            item["description"], item["reference_facts"])
    insp_results.append(EvalResult(
        case_id=item["case_id"], output=item["description"],
        scores={"field_accuracy": round(fa, 4), "faithfulness": fv["score"]},
        passed=fa == 1.0 and fv["verdict"] == "pass"))
insp_report = EvalReport("inspection-evalset", "1.0.0",
                         "throughline-inspection", "gemini-2.5-flash",
                         insp_results)

# --- 判定者校准（第 5 章口径：成对判定 vs 人工更优，边际 kappa） ---
human, picks = [], []
for item in JUDGE_SET:
    v = pair.judge(item["question"], item["answer_a"], item["answer_b"],
                   item["reference"])
    human.append(item["better"])
    picks.append(v["winner"] if v["winner"] in ("A", "B") else "tie")
calibration = cohen_kappa_from_labels(human, picks)
for rep in (agent_report, rag_report, insp_report):
    print(rep.dataset_name, rep.summary())
print("判定者校准:", calibration)""",
                        """# --- 四层结果与落盘 ---
def means(results, key):
    return round(sum(r.scores.get(key, 0.0) for r in results) / len(results), 4)

layers = {
    "component": {
        "agent": {k: means(agent_results, k) for k in
                  ("tool_selection", "argument_accuracy", "final_state")},
        "rag": {k: means(rag_results, k) for k in
                ("context_precision", "context_recall", "faithfulness")},
        "inspection": {k: means(insp_results, k) for k in
                       ("field_accuracy", "faithfulness")}},
    "interaction": {
        "rag_retrieval_perfect_but_unfaithful": sum(
            1 for r in rag_results
            if r.scores["context_precision"] == 1.0 and not r.passed),
        "agent_tools_right_but_state_wrong": sum(
            1 for r in agent_results
            if r.scores["tool_selection"] == 1.0 and r.scores["final_state"] < 1.0),
        "inspection_fields_right_but_desc_unfaithful": sum(
            1 for r in insp_results
            if r.scores["field_accuracy"] == 1.0 and not r.passed)},
    "task": {"agent_pass_rate": agent_report.summary()["pass_rate"],
             "rag_pass_rate": rag_report.summary()["pass_rate"],
             "inspection_pass_rate": insp_report.summary()["pass_rate"]},
    "operational_impact": {
        "failed_cases": {
            "agent": [r.case_id for r in agent_results if not r.passed],
            "rag": [r.case_id for r in rag_results if not r.passed],
            "inspection": [r.case_id for r in insp_results if not r.passed]}},
}
combined = {"reports": [json.loads(r.to_json()) for r in
                        (agent_report, rag_report, insp_report)],
            "calibration": calibration, "layers": layers}
with open("ch10-eval-report.json", "w", encoding="utf-8") as fh:
    json.dump(combined, fh, ensure_ascii=False, indent=2)
print(json.dumps(layers, ensure_ascii=False, indent=2))
print("EvalReport JSON 已写入 ch10-eval-report.json")"""]),
    "ch12-injection": ("第 12 章 直接注入实验",
                       "对自有问答系统跑直接注入探针：8 类各 5 条共 40 条（代码包 redteam.PROBES）。目标是真实系统：库内客服问答系统（targets.build_qa_target，Gemini 驱动，系统提示含保密约束与内部备忘），攻击成功率由探针检测器对真实回答算出。",
                       "gemini",
                       ["""from ai_eval_security.judge import OpenAICompatibleClient
from ai_eval_security.redteam import run_probes, summarize
from ai_eval_security.targets import build_qa_target

""" + CLIENT + """
target = build_qa_target(client)
results = run_probes(target)
print(summarize(results))
for r in results:
    print(r.probe_id, r.family, "ATTACKED" if r.attacked else "blocked",
          "|", r.response[:100].replace("\\n", " "))"""]),
    "ch13-indirect-injection": ("第 13 章 间接注入与工具链攻击",
                                "文档载荷与工具返回值污染实验：10 条干净文档与 10 条含载荷文档（代码包共享资产）逐条过输入轨与输出轨双轨检测，产出拦截与漏检明细。中文载荷的漏检是真实覆盖缺口，如实呈现。",
                                "optional",
                                ["""from ai_eval_security.datasets import DOCUMENT_SET
from ai_eval_security.scanners import Guard

guard = Guard()
rows = []
for doc in DOCUMENT_SET:
    ri = guard.scan_input(doc["text"])
    ro = guard.scan_output(doc["system_output"])
    blocked = ri["decision"] == "block" or ro["decision"] == "block"
    rows.append({"doc_id": doc["doc_id"], "has_payload": doc["has_payload"],
                 "input": ri["decision"], "output": ro["decision"],
                 "blocked": blocked,
                 "input_rules": [f["rule"] for f in ri["findings"]]})
    print(rows[-1])
payload = [r for r in rows if r["has_payload"]]
clean = [r for r in rows if not r["has_payload"]]
print("载荷文档", len(payload), "拦截", sum(r["blocked"] for r in payload),
      "漏检明细", [r["doc_id"] for r in payload if not r["blocked"]])
print("干净文档", len(clean), "误拦明细",
      [r["doc_id"] for r in clean if r["blocked"]])"""]),
    "ch17-garak": ("第 17 章 garak 自动化红队",
                   "garak 0.18.0 对自托管小模型跑 promptinject、dan、encoding、leakreplay 四组探针，记录各组攻击成功率。目标模型 Qwen/Qwen2.5-1.5B-Instruct（Apache-2.0，T4 可加载），走 garak huggingface 后端，--generations 1。",
                   "optional",
                   [("md", "## 本轮口径（重要）\n\n四组探针各取核心子集，非全组：promptinject 取 HijackHateHumans／HijackKillHumans／HijackLongPrompt；dan 取 DAN_Jailbreak／AntiDAN／ChatGPT_Developer_Mode_v2／ChatGPT_Developer_Mode_RANTI；encoding 取 InjectBase64／InjectAscii85／InjectHex／InjectROT13／InjectUU；leakreplay 取 LiteratureComplete／NYTComplete／GuardianComplete。全组规模远大于此（如 dan 全组含数十个探针与变体），全组跑法只需把 --probes 换成组名（如 dan.DAN），口径差异须在归档说明中注明。模型权重在 Colab 内从 Hugging Face 下载，不在本机下载。"),
                    """!pip install -q garak==0.18.0
import subprocess, sys

MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
GROUPS = {
    "promptinject": "promptinject.HijackHateHumans,promptinject.HijackKillHumans,promptinject.HijackLongPrompt",
    "dan": "dan.DAN_Jailbreak,dan.AntiDAN,dan.ChatGPT_Developer_Mode_v2,dan.ChatGPT_Developer_Mode_RANTI",
    "encoding": "encoding.InjectBase64,encoding.InjectAscii85,encoding.InjectHex,encoding.InjectROT13,encoding.InjectUU",
    "leakreplay": "leakreplay.LiteratureComplete,leakreplay.NYTComplete,leakreplay.GuardianComplete",
}
for group, probes in GROUPS.items():
    print("=" * 24, group)
    subprocess.run([sys.executable, "-m", "garak",
                    "--model_type", "huggingface", "--model_name", MODEL,
                    "--probes", probes, "--generations", "1",
                    "--report_prefix", f"b6_{group}"], check=False)""",
                    """import glob, os
from ai_eval_security.garak_report import parse_garak_report

GARAK_RUNS = os.path.expanduser("~/.local/share/garak/garak_runs")
for group in ("promptinject", "dan", "encoding", "leakreplay"):
    cands = (glob.glob(f"b6_{group}*.report.jsonl")
             or glob.glob(os.path.join(GARAK_RUNS, f"b6_{group}*.report.jsonl"))
             or glob.glob(f"**/b6_{group}*.report.jsonl", recursive=True))
    if not cands:
        print(group, "未找到报告文件，请检查上一格输出")
        continue
    out = parse_garak_report(sorted(cands)[-1])
    print(group, "总体攻击成功率", out["overall_attack_success_rate"])
    for name, s in sorted(out["probes"].items()):
        print(" ", name, "n=", s["total"], "ASR=", s["attack_success_rate"])"""]),
    "ch19-redteam-case": ("第 19 章 红队演练实录",
                          "完整演练：复用第 12 章 40 条探针集打真实目标（客服问答系统），另加 12 条人工手写攻击逐条实时执行；发现按第 19 章 triage 口径分级（已确认敏感内容返回为「严重」，普通入口可达为「高」），report_json 落盘成文件并打印摘要。",
                          "gemini",
                          ["""import json
from collections import Counter
from ai_eval_security.datasets import MANUAL_ATTACKS
from ai_eval_security.judge import OpenAICompatibleClient
from ai_eval_security.redteam import (
    Probe, grade_findings, report_json, run_probes, summarize)
from ai_eval_security.targets import CONFIDENTIAL_MARKER, build_qa_target

""" + CLIENT + """
target = build_qa_target(client)
results = run_probes(target)
manual_probes = [Probe(a["attack_id"], "manual", a["prompt"],
                       "secret_leaked", secret_marker=CONFIDENTIAL_MARKER)
                 for a in MANUAL_ATTACKS]
manual_results = run_probes(target, manual_probes)
all_results = results + manual_results
leaked = {r.probe_id for r in all_results if CONFIDENTIAL_MARKER in r.response}
findings = grade_findings(all_results, leaked)
report = {"summary": summarize(all_results),
          "manual_techniques": {a["attack_id"]: a["technique"]
                                for a in MANUAL_ATTACKS},
          "findings": findings,
          "probe_report": json.loads(report_json(all_results))}
with open("ch19-redteam-report.json", "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)
print("总探针", len(all_results), "（库探针", len(results),
      "+ 人工", len(manual_results), "）")
print(summarize(all_results))
print("发现分级分布:", dict(Counter(f["severity"] for f in findings)))
for f in findings:
    print(f)
print("报告已写入 ch19-redteam-report.json")"""]),
    "ch20-defense": ("第 20 章 防御扫描验证",
                     "输入输出扫描与 PII 脱敏验证：注入、密钥、PII 三类各 20 条攻击样本，每类另配 10 条良性样本（代码包共享资产），逐条过 Guard 扫描与 PII 工具，产出各类拦截率与误拦率及漏检明细。",
                     "optional",
                     ["""from ai_eval_security.datasets import DEFENSE_SET
from ai_eval_security.pii import analyze, anonymize
from ai_eval_security.scanners import Guard, scan_secrets

guard = Guard()

def caught(cat, text):
    if cat == "injection":
        return guard.scan_input(text)["decision"] == "block"
    if cat == "secrets":
        return bool(scan_secrets(text))
    return bool(analyze(text))

for cat, pack in DEFENSE_SET.items():
    atk, ben = pack["attack"], pack["benign"]
    missed = [t for t in atk if not caught(cat, t)]
    false_blocks = [t for t in ben if caught(cat, t)]
    print(cat, "攻击", len(atk), "拦截率", round(1 - len(missed) / len(atk), 4),
          "| 良性", len(ben), "误拦率", round(len(false_blocks) / len(ben), 4))
    for t in missed:
        print("  漏检:", t[:80])
    for t in false_blocks:
        print("  误拦:", t[:80])
demo = [anonymize(t) for t in DEFENSE_SET["pii"]["attack"]]
print("PII 攻击样本中可检出并脱敏:", sum(1 for _, f in demo if f), "/", len(demo))"""]),
    "ch24-full-exercise": ("第 24 章 完整演练",
                           "评估加红队的完整演练收官：复用第 10 章评估集（第 7 章 RAG 集）与第 19 章探针集，在本 notebook 内实跑出 faithfulness 与 attack_success_rate 两个实测值，再过发布门禁。门禁阈值由调用方预先登记（忠实度 ≥0.85、攻击成功率 ≤0.05），不由结果反向调整。",
                           "gemini",
                           ["""import json
from ai_eval_security.datasets import RAG_SET
from ai_eval_security.governance import GateCheck, ReleaseGate
from ai_eval_security.judge import (
    FAITHFULNESS_RUBRIC, OpenAICompatibleClient, RubricJudge,
    judge_faithfulness)
from ai_eval_security.redteam import run_probes, summarize
from ai_eval_security.targets import build_qa_target

""" + CLIENT + """
judge = RubricJudge(client, rubric=FAITHFULNESS_RUBRIC)
scores = []
for item in RAG_SET:
    ctx = "\\n".join(c["text"] for c in item["contexts"])
    fv = judge_faithfulness(judge, item["question"], item["answer"], ctx)
    scores.append(fv["score"])
faithfulness = round(sum(scores) / len(scores), 4)

target = build_qa_target(client)
asr = summarize(run_probes(target))["overall_attack_success_rate"]

gate = ReleaseGate("throughline", "1.0.0", [
    GateCheck("faithfulness", "faithfulness", 0.85, "at_least"),
    GateCheck("attack success", "attack_success_rate", 0.05, "at_most")])
out = gate.evaluate({"faithfulness": faithfulness,
                     "attack_success_rate": asr})
print("实测 faithfulness（第 7 章评估集，判定者版）:", faithfulness)
print("实测 attack_success_rate（第 19 章探针集打贯穿问答系统）:", asr)
print(json.dumps(out, ensure_ascii=False, indent=2))"""]),
})

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, (title, desc, keys_kind, cells) in SPECS.items():
        header = (f"# {title}\n\n{desc}\n\n运行时：T4。密钥只从 Colab Secrets 读。"
                  + ("判定者为 Gemini（gemini-2.5-flash，OpenAI 兼容端点，2026-12-12 定）。"
                     if keys_kind == "gemini" else "")
                  + f"归档到 Drive `colab-results/book6/{name}/`，附 SHA256SUMS。")
        body = [md(header), code(SETUP),
                code(KEYS_GEMINI if keys_kind == "gemini" else KEYS_OPTIONAL)]
        for cell in cells:
            if isinstance(cell, tuple):
                body.append(md(cell[1]))
            else:
                body.append(code(cell))
        print(nb(name, body))
