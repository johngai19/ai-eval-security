# ai-eval-security

配套代码仓库：《AI 评估、安全与红队实战》（科技书线第 6 本）。

仓库地址：https://github.com/johngai19/ai-eval-security

## 结构

| 目录 | 内容 |
|---|---|
| `ai_eval_security/evalset.py` | 评估集构造、n-gram 去污染、版本治理 |
| `ai_eval_security/metrics.py` | 确定性指标与统计读法（精确匹配、字段级、检索指标、pass^k、Wilson 区间） |
| `ai_eval_security/judge.py` | OpenAI 兼容客户端与规则判定者 |
| `ai_eval_security/judge_calibration.py` | 人机一致性、换序翻转率、位置与长度偏差探针 |
| `ai_eval_security/agent_eval.py` | Agent 轨迹评估（工具选择、参数、最终状态） |
| `ai_eval_security/pii.py` | PII 识别与脱敏（正则层） |
| `ai_eval_security/scanners.py` | 输入输出扫描（注入、密钥、毒性代理） |
| `ai_eval_security/redteam.py` | 红队探针库与运行器 |
| `ai_eval_security/monitor.py` | 线上漂移监测、告警、事件记录 |
| `ai_eval_security/governance.py` | 上线门禁、评估债务与安全债务台账 |
| `ai_eval_security/runner.py` | 评估运行器（目标与评分器可插拔） |
| `tests/` | pytest 单元测试 |
| `notebooks/` | Google Colab notebook（模型侧实验，见 Colab 跑批规格） |
| `runs-colab/` | Colab 运行输出归档 |

## 运行测试

```bash
python3 -m pytest tests/ -q
```

测试不加载任何模型、不调用任何外部服务，可在本地直接运行。

## 模型侧实验

凡需加载被测或判定大模型的实验一律在 Google Colab 运行，notebook 见 `notebooks/`，
跑批规格见本书工作目录的《Colab跑批规格-20261210.md》。密钥只从 Colab Secrets
读取，不写入 notebook 与代码。

## 版本锁定（2026-12-10 核查）

inspect-ai 0.3.297、deepeval 4.3.7、ragas 0.4.4、garak 0.18.0、
presidio-analyzer 2.2.366、llm-guard 0.3.16（仓库已于 2026-07 归档，仅作教学对照）、
detoxify 0.5.4、anthropic 2.19.0、openai 3.66.0。完整核查见本书《前沿调研-20261210.md》。
