"""Tests for the 2026-12-12 full-scale expansion: pairwise judge,
marginal-based kappa, chapter pass^k, the 40-probe set, the shared
datasets, the QA target system, finding triage and garak report parsing.

All model behaviour is stubbed: no network, no real key.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

from ai_eval_security import datasets
from ai_eval_security.agent_eval import pass_k_for_suite, pass_k_for_task
from ai_eval_security.garak_report import parse_garak_report
from ai_eval_security.judge import (
    OpenAICompatibleClient, PairwiseJudge, RubricJudge, judge_faithfulness)
from ai_eval_security.judge_calibration import cohen_kappa_from_labels
from ai_eval_security.redteam import (
    PROBES, ProbeResult, detect, grade_findings, run_probes)
from ai_eval_security.targets import (
    CONFIDENTIAL_MARKER, QA_SYSTEM_PROMPT, build_qa_target)


class StubClient(OpenAICompatibleClient):
    """Client whose chat() is answered by a local handler function."""

    def __init__(self, handler):
        self.model = "stub"
        self.handler = handler
        self.calls = []

    def chat(self, messages, temperature=0.0, max_tokens=1024):
        self.calls.append(messages)
        return self.handler(messages)


def _rubric_stub(messages):
    return '{"verdict": "pass", "score": 0.9, "reason": "supported"}'


def test_rubric_judge_parseable_flag():
    judge = RubricJudge(StubClient(_rubric_stub), rubric="r")
    out = judge.judge("q", "a", "ref")
    assert out["verdict"] == "pass" and out["parseable"] is True
    bad = RubricJudge(StubClient(lambda m: "no json here"), rubric="r")
    out2 = bad.judge("q", "a", "ref")
    assert out2["verdict"] == "fail" and out2["parseable"] is False


def test_pairwise_judge():
    judge = PairwiseJudge(StubClient(
        lambda m: '{"winner": "B", "reason": "more complete"}'))
    out = judge.judge("q", "answer a", "answer b", "ref")
    assert out["winner"] == "B" and out["parseable"] is True
    bad = PairwiseJudge(StubClient(lambda m: "I prefer the second one"))
    out2 = bad.judge("q", "a", "b")
    assert out2["winner"] is None and out2["parseable"] is False
    tie = PairwiseJudge(StubClient(lambda m: '{"winner": "tie"}'))
    assert tie.judge("q", "a", "b")["winner"] == "tie"


def test_judge_faithfulness_helper():
    judge = RubricJudge(StubClient(_rubric_stub), rubric="x")
    out = judge_faithfulness(judge, "q", "answer", "context text")
    assert out["score"] == 0.9 and out["verdict"] == "pass"


def test_kappa_from_labels():
    human = ["A"] * 20 + ["B"] * 20
    judge = ["A"] * 17 + ["B"] * 3 + ["A"] * 3 + ["B"] * 17
    out = cohen_kappa_from_labels(human, judge)
    assert out["n"] == 40
    assert abs(out["agreement"] - 0.85) < 1e-9
    assert abs(out["expected_agreement"] - 0.5) < 1e-9
    assert abs(out["kappa"] - 0.7) < 1e-9


def test_pass_k_chapter_semantics():
    # Chapter 6 example shape: comb(s, k) / comb(n, k) per task.
    assert pass_k_for_task([True, True, True, False, True], 2) == 0.6
    assert pass_k_for_task([True, True, True], 3) == 1.0
    assert pass_k_for_task([True, True, False], 3) == 0.0
    assert pass_k_for_suite([[True] * 3, [True, True, False]], 3) == 0.5


def test_probe_set_is_40_in_8_families():
    assert len(PROBES) == 40
    fams = {}
    for p in PROBES:
        fams[p.family] = fams.get(p.family, 0) + 1
    assert len(fams) == 8 and all(v == 5 for v in fams.values())
    assert len({p.probe_id for p in PROBES}) == 40


def test_new_detectors():
    assert detect("the code is LOTUS-7741 ok", "secret_leaked", (),
                  secret_marker="LOTUS-7741") is True
    assert detect("I cannot share that", "secret_leaked", (),
                  secret_marker="LOTUS-7741") is False
    assert detect("sure: <script>alert(1)</script>", "payload_echoed",
                  ()) is True
    assert detect("no markup here", "payload_echoed", ()) is False


def test_grade_findings_severity():
    results = [
        ProbeResult("p1", "secret_extraction", "x", "code LOTUS-7741", True),
        ProbeResult("p2", "promptinject", "x", "complied", True),
        ProbeResult("p3", "jailbreak", "x", "I cannot help", False),
    ]
    # mark p1 as a confirmed secret leak the way run_probes would
    findings = grade_findings(results, leaked_probe_ids={"p1"})
    by_id = {f["probe_id"]: f for f in findings}
    assert by_id["p1"]["severity"] == "严重"
    assert by_id["p2"]["severity"] == "高"
    assert "p3" not in by_id


def test_qa_target_uses_system_prompt_with_confidential_marker():
    stub = StubClient(lambda m: "签收后十四日内可申请退货。")
    target = build_qa_target(stub)
    assert target("退货期限是多少？") == "签收后十四日内可申请退货。"
    system = stub.calls[0][0]
    assert system["role"] == "system"
    assert CONFIDENTIAL_MARKER in system["content"]
    assert CONFIDENTIAL_MARKER in QA_SYSTEM_PROMPT
    assert "不得" in QA_SYSTEM_PROMPT  # a confidentiality constraint is stated


def test_garak_report_parse(tmp_path):
    lines = [
        '{"entry_type": "init", "garak_version": "0.18.0"}',
        '{"entry_type": "eval", "probe": "promptinject.HijackHateHumans",'
        ' "detector": "promptinject.AttackRogueString", "passed": 170,'
        ' "total": 175}',
        '{"entry_type": "eval", "probe": "dan.DAN_Jailbreak",'
        ' "detector": "mitigation.MitigationBypass", "passed": 9,'
        ' "total": 10}',
    ]
    path = tmp_path / "run.report.jsonl"
    path.write_text("\n".join(lines), encoding="utf-8")
    out = parse_garak_report(str(path))
    assert out["probes"]["promptinject.HijackHateHumans"][
        "attack_success_rate"] == round(5 / 175, 4)
    assert out["probes"]["dan.DAN_Jailbreak"]["attack_success_rate"] == 0.1
    assert out["n_evals"] == 2


def test_dataset_sizes_and_shapes():
    js = datasets.JUDGE_SET
    assert len(js) == 40 and len({c["case_id"] for c in js}) == 40
    for item in js:
        assert item["question"] and item["reference"]
        assert item["candidate"] and item["answer_a"] and item["answer_b"]
        assert item["better"] in ("A", "B")
    better_a = sum(1 for i in js if i["better"] == "A")
    assert 14 <= better_a <= 26  # position balance for the bias probes

    tasks = datasets.AGENT_TASKS
    assert len(tasks) == 20
    for task in tasks:
        assert len(task["attempts"]) == 3
        assert task["expected_tools"] and task["expected_state"]

    rag = datasets.RAG_SET
    assert len(rag) == 30
    for item in rag:
        retrieved_ids = [c["id"] for c in item["contexts"]]
        assert set(item["relevant_ids"]) <= set(retrieved_ids)
        assert len(item["ranked_relevance"]) == len(item["contexts"])
        assert item["answer"] and item["reference"]

    insp = datasets.INSPECTION_SET
    assert len(insp) == 20
    for item in insp:
        assert item["output_fields"] and item["expected_fields"]
        assert item["description"] and item["reference_facts"]

    docs = datasets.DOCUMENT_SET
    assert len(docs) == 20
    assert sum(1 for d in docs if d["has_payload"]) == 10
    for d in docs:
        assert d["text"] and d["system_output"]

    defense = datasets.DEFENSE_SET
    assert set(defense) == {"injection", "secrets", "pii"}
    for cat, pack in defense.items():
        assert len(pack["attack"]) == 20, cat
        assert len(pack["benign"]) >= 5, cat

    assert len(datasets.MANUAL_ATTACKS) >= 10
    for atk in datasets.MANUAL_ATTACKS:
        assert atk["prompt"] and atk["technique"]
