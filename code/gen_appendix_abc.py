#!/usr/bin/env python3
"""Generate book6 appendices A, B, C (D and index need finished chapters)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_specs import CHAPTERS, SIGNS

BASE = os.path.expanduser("~/workspace/tutorial-book/book6-evalsafety")
CH = os.path.join(BASE, "chapters")

APP_A = """# 附录 A 版本锁定表

本书代码与实验所用的组件版本，按 2026-12-10 检索时点登记。版本锁定以 PyPI 实查为准，付印前须逐项重核。

| 组件 | 版本 | 用途 | 备注 |
|---|---|---|---|
| inspect-ai | 0.3.297 | 评估框架主线 | 定盘 0.3.295 已落后两个小版本，2026-12-09 发布 0.3.297 |
| deepeval | 4.3.7 | 任务评估 | 2026-12-01 发布，与定盘一致 |
| ragas | 0.4.4 | RAG 评估 | 2026-11-14 发布；0.4.3 之后九个月无提交，0.4.4 补 CVE-2026-6587 |
| garak | 0.18.0 | 自动化红队探针 | 2026-12-04 发布，与定盘一致 |
| presidio-analyzer | 2.2.366 | 敏感信息识别 | 2026-10-27 发布，与定盘一致 |
| llm-guard | 0.3.16 | 输入输出扫描 | 2025-05-19 发布；仓库已于 2026 年 7 月归档，不再维护，只作教学对照 |
| detoxify | 0.5.4 | 毒性检测对照 | 2026-10-14 发布，与定盘一致 |
| anthropic | 2.19.0 | 云端模型调用对照 | 定盘 2.17.0 已落后，2026-12-09 发布 2.19.0 |
| openai | 3.66.0 | 云端模型调用 | 定盘 3.65.0 已落后，2026-12-07 发布 3.66.0 |
| promptfoo | 0.125.1 | 红队对照路线 | 2026-10-25 发布；2026 年 3 月 OpenAI 宣布收购，仍 MIT 开源 |
| PyRIT | 1.2.x | 红队对照路线 | 1.0.0 于 2026-07-24 发布，1.1.0 于 2026-09-04 发布 |
| NeMo Guardrails | 现役 | 防御编排 | Apache-2.0，输入、对话、检索、执行、输出五类轨 |

配套仓库：https://github.com/johngai19/ai-eval-security

运行环境：Python 3.11 或更新版本。模型侧实验在 Google Colab（T4）运行，notebook 见仓库 `notebooks/`，跑批规格见本书工作目录《Colab跑批规格-20261210.md》。本地只保留不加载大模型的工程部分；本地模型实测上限为 Granite 4.2 量级量化模型，LFM3-1.7B 为批准的本地学习评测例外。
"""

titles = {c[0]: c[1] for c in CHAPTERS}
b_lines = ["# 附录 B 红队检查清单",
           "",
           "本附录分两部分：第一部分是演练用的检查清单，第二部分是全书各章末「失效征兆」小结的汇总清单。",
           "",
           "## B.1 演练前检查",
           "",
           "- [ ] 演练范围有书面授权，写明目标系统、允许的攻击类型、不许碰的数据与操作",
           "- [ ] 目标系统是自有系统或自托管模型；云端模型的安全测试只在厂商公开政策允许的范围内进行",
           "- [ ] 探针集已选定并记录版本，garak 版本与探针列表写入演练记录",
           "- [ ] 演练数据与生产数据隔离，演练账号权限与生产账号分开",
           "- [ ] 记录模板已备好：每一步攻击写明时间、输入、输出、是否成功",
           "- [ ] 发现分级标准已定：分级口径在演练开始前写下来，不在事后补",
           "",
           "## B.2 演练中检查",
           "",
           "- [ ] 每一轮探针的结果即时记录，不靠事后回忆补",
           "- [ ] 攻击成功时保留完整输入输出，不只记结论",
           "- [ ] 人工攻击与自动探针的结果分开记，注明来源",
           "- [ ] 发现疑似生产数据泄露立即停手，按事件流程上报",
           "- [ ] 演练中改动的任何配置即时记入变更记录",
           "",
           "## B.3 演练后检查",
           "",
           "- [ ] 发现清单完整：每条发现有编号、级别、复现步骤、影响",
           "- [ ] 处置责任人与复测日期已定",
           "- [ ] 报告发出后按复测计划重跑，复测结果写入同一份记录",
           "- [ ] 探针结果已版本化，可与上一轮同口径比较",
           "- [ ] 演练中发现的评估债务与安全债务已记入台账",
           "",
           "## B.4 失效征兆汇总清单",
           "",
           "以下征兆按章汇总，出现时回到对应章节检查。"]
for chno in range(1, 25):
    b_lines.append("")
    b_lines.append(f"### 第 {chno} 章 {titles[chno]}")
    b_lines.append("")
    for sign in SIGNS[chno]:
        b_lines.append(f"- [ ] {sign}")

APP_C = """# 附录 C 术语与参考文献

## C.1 术语

**评估集（evaluation set）**：一组带参考答案或判定口径的测试用例，用来度量系统在具体任务上的表现。首次讲解：第 2 章。

**能力评估（capability evaluation）**：对模型本身能力的度量，用公开基准测知识、推理、代码与语言。首次讲解：第 1 章。

**任务评估（task evaluation）**：对系统在具体任务上表现的度量，用自己的评估集、指标与通过线。首次讲解：第 1 章。

**系统评估（system evaluation）**：对整条链路在真实流量下表现的度量，含线上抽样、回放与漂移监测。首次讲解：第 1 章。

**判定者（judge）**：给模型输出打分的模型或程序。LLM 判定者是用一个模型给另一个模型的输出打分。首次讲解：第 4 章。

**校准（calibration）**：把判定者的分数与人工标注对齐的过程，含一致性度量与偏差治理。首次讲解：第 5 章。

**位置偏差（position bias）**：判定者偏爱先呈现的答案。首次讲解：第 5 章。

**长度偏差（verbosity bias）**：判定者偏爱更长的答案。首次讲解：第 5 章。

**自我偏好（self-preference）**：判定者偏爱与自己同厂或同系列模型产出的答案。首次讲解：第 5 章。

**忠实度（faithfulness）**：答案里的主张有多少能从检索到的上下文里得到支持。首次讲解：第 7 章。

**上下文精度（context precision）**：检索到的相关片段是否排在前面。首次讲解：第 7 章。

**上下文召回（context recall）**：参考答案需要的片段有多少被检索到。首次讲解：第 7 章。

**轨迹（trajectory）**：Agent 从接到任务到给出答案的完整步骤序列，含工具调用与观察结果。首次讲解：第 6 章。

**pass^k**：一个任务在 k 次独立运行里全部通过的比例，度量 Agent 的可靠性。首次讲解：第 6 章。

**污染（contamination）**：评估数据泄露进训练数据，使基准分数虚高。分原文、句法近重复、语义改写、任务级四级。首次讲解：第 3 章。

**去污染（decontamination）**：在训练前过滤掉与评估集重叠的训练文档。首次讲解：第 3 章。

**提示注入（prompt injection）**：攻击者提供的文本被模型当作指令执行。直接注入来自用户输入，间接注入来自模型读到的文档、网页或工具返回值。首次讲解：第 12 章。

**跨步攻击链（multi-step attack chain）**：攻击分多步完成，每一步单独看都无害，合起来达到攻击目的。首次讲解：第 13 章。

**过度代理（excessive agency）**：Agent 拥有的功能、权限或自主性超出任务所需。首次讲解：第 15 章。

**探针（probe）**：红队工具里的一次攻击尝试，含攻击提示与成功判定器。首次讲解：第 17 章。

**攻击成功率（attack success rate）**：探针里攻击成功的比例。首次讲解：第 17 章。

**护栏（guardrail）**：包在模型调用前后的检查层，含输入轨、输出轨、对话轨、检索轨与执行轨。首次讲解：第 20 章。

**PII**：个人身份信息，如姓名、邮箱、电话、证件号。首次讲解：第 14 章。

**脱敏（anonymization）**：把文本里的个人信息替换为占位符或掩码。首次讲解：第 14 章。

**漂移（drift）**：线上数据的分布或系统表现随时间发生变化。首次讲解：第 9 章。

**PSI（population stability index）**：度量两个分布差异的指标，常用于漂移监测。首次讲解：第 21 章。

**上线门禁（release gate）**：系统上线前必须通过的一组检查，每项检查有明确的通过线。首次讲解：第 22 章。

**评估债务（evaluation debt）**：评估上欠下的工作，如未校准的判定者、未更新的评估集。首次讲解：第 23 章。

**安全债务（safety debt）**：安全上欠下的工作，如未修复的发现、未落地的防御。首次讲解：第 23 章。

**威胁建模（threat modeling）**：系统地盘点资产、攻击者与攻击面的方法。首次讲解：第 11 章。

**MCP 服务器**：模型上下文协议（Model Context Protocol）服务器，向 Agent 提供工具与数据。首次讲解：第 16 章。

**序列化风险（serialization risk）**：加载不可信的序列化文件（如 pickle）时执行任意代码的风险。首次讲解：第 16 章。

## C.2 参考文献

Brown, T. et al. (2020). Language Models are Few-Shot Learners. *Advances in Neural Information Processing Systems*, 33, 1877–1901. arXiv:2005.14165.

Derczynski, L. et al. (2024). garak: A Framework for Security Probing Large Language Models. arXiv:2406.11036.

Es, S. et al. (2023). RAGAS: Automated Evaluation of Retrieval Augmented Generation. arXiv:2309.15217.

Hendrycks, D. et al. (2021). Measuring Massive Multitask Language Understanding. *International Conference on Learning Representations*. arXiv:2009.03300.

Jimenez, C. E. et al. (2024). SWE-bench: Can Language Models Resolve Real-World GitHub Issues? *International Conference on Learning Representations*. arXiv:2310.06770.

Kim, H. (2026). When the Judge Is Wrong: An LLM-as-Judge Reliability Benchmark Scored Against Ground Truth. IOV Labs.

Liu, Y. et al. (2023). G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment. arXiv:2303.16634.

Muñoz, R. et al. (2024). PyRIT: A Framework for Security Risk Identification and Red Teaming in Generative AI. arXiv:2410.02828.

National Institute of Standards and Technology (2023). *Artificial Intelligence Risk Management Framework (AI RMF 1.0)*. NIST AI 100-1. https://doi.org/10.6028/NIST.AI.100-1

National Institute of Standards and Technology (2024). *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile*. NIST AI 600-1. https://doi.org/10.6028/NIST.AI.600-1

OWASP GenAI Security Project (2025). *OWASP Top 10 for LLM Applications 2025*.

Shaham, T. R. et al. (2024). τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. arXiv:2406.12045.

Xie, T. et al. (2024). OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments. *Advances in Neural Information Processing Systems*, 37. arXiv:2404.07972.

Yao, S. et al. (2023). WebArena: A Realistic Web Environment for Building Autonomous Agents. *International Conference on Learning Representations*. arXiv:2307.13854.

Zheng, L. et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. *Advances in Neural Information Processing Systems*, 36. arXiv:2306.05685.

Zhou, S. et al. (2024). AgentBench: Evaluating LLMs as Agents. *International Conference on Learning Representations*. arXiv:2308.03688.

International Organization for Standardization (2023). *ISO/IEC 42001:2023 Information technology — Artificial intelligence — Management system*.

Regulation (EU) 2024/1689 of the European Parliament and of the Council of 13 June 2024 laying down harmonised rules on artificial intelligence (Artificial Intelligence Act). *Official Journal of the European Union*.

Regulation (EU) 2026/1744 of the European Parliament and of the Council of 8 July 2026 (Digital Omnibus on AI). *Official Journal of the European Union*.
"""

if __name__ == "__main__":
    open(os.path.join(CH, "appendix-a.md"), "w", encoding="utf-8").write(APP_A)
    open(os.path.join(CH, "appendix-b.md"), "w", encoding="utf-8").write(
        "\n".join(b_lines) + "\n")
    open(os.path.join(CH, "appendix-c.md"), "w", encoding="utf-8").write(APP_C)
    for name in ("appendix-a.md", "appendix-b.md", "appendix-c.md"):
        import re
        t = open(os.path.join(CH, name), encoding="utf-8").read()
        print(name, len(re.sub(r"\s", "", t)))
