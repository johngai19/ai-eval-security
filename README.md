# 《AI 评估、安全与红队实战》

科技书系列第 6 本中文初稿（2026-12-10）。读者是负责把 AI 系统质量与安全关口立起来的工程师：前半本评估体系化（能力、任务、系统三层），后半本安全与红队（威胁建模、攻击面、自动化红队、防御与监测）。

## 内容

- 全书中文初稿：`全书-中文版-初稿-20261210.md` / `.pdf` / `.epub`（1,144,354 非空白字符）
- 各章与附录：`chapters/`（24 章＋前言＋5 篇部导言＋附录 A–D＋主题索引）
- 配套代码：`code/`（`ai_eval_security` 模块＋测试＋12 份 Colab notebook）
- 封面：`cover-book6-1920x2560.jpg`（1920×2560，300 DPI，B 案版式）

## 代码用法

```bash
cd code
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/ -q
```

密钥只从环境变量读取（`OPENAI_API_KEY`、`OPENAI_BASE_URL`），仓库中不得出现真实密钥与真实网关地址。大模型实测用 `code/notebooks/` 中的 Colab notebook，按 `Colab跑批规格-20261210.md` 在 Colab 上跑批，输出归档于 `code/runs-colab/`。

## 作者

John Wei
