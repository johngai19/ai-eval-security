#!/usr/bin/env python3
"""Generate book6 chapters via the fleet gateway, then assemble kits.

Pattern follows tutorial-book/work/gen_expand.py + gen_kit.py + assemble.py:
- 3 sequential part calls per chapter (each ~8000 chars), chained on the
  previous part's tail so sections continue instead of restarting.
- 1 kit call per chapter: HEAD (positioning + deliverables), BOXES,
  TAIL (judgement recovery, open boundary, exercises, self-test, reading).
- Assembly inserts: chapter head question, mermaid figure, kit boxes,
  failure-signs section, kit tail; counts non-whitespace chars per chapter.
"""
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_specs import CHAPTERS, PARTS, QUESTIONS, SIGNS

BASE = os.path.expanduser("~/workspace/tutorial-book/book6-evalsafety")
CH = os.path.join(BASE, "chapters")
OUT = os.path.join(BASE, "work-gen-out")
os.makedirs(CH, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

ENV = {}
for line in open(os.path.expanduser(
        "~/workspace/custom-connectors/custom.litellm/.env")):
    line = line.strip()
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        ENV[k] = v
LITELLM_BASE = ENV["LITELLM_BASE"].rstrip("/")
TOKEN = ENV["LITELLM_TOKEN"]
proxy = os.environ.get("HTTPS_PROXY", "")
if proxy:
    p = proxy.rsplit(":", 1)[0] + ":3130"
    os.environ.update(http_proxy=p, https_proxy=p, HTTP_PROXY=p, HTTPS_PROXY=p)

STYLE = """写作口径（必须全部遵守）：
- 平实陈述技术事实，判断带条件与边界，例子承担说服。作者不谈自己的写作动作，不表演思考过程。
- 禁写元叙述与自我指涉（不写“本节……”“本章……”式交代安排的句子，不写先给结论、各记一句一类句子）。
- 禁用句型与词：回收成、不构成、限定住、外推、算账、一笔账、这一手、一轨、路子、地基、挑着读、先给结论、各记一句、版本依据、注水、规划用、系统要求、按要求、本书的写作、不是……而是……式对仗造势、卖关子句、断言式短评、公文腔。
- 口语词改书面语。新增小节标题用 ## 或 ### 级别、直陈名词短语、不带冒号、不用比喻。
- 写书过程不入书：不写选型考量、实验设计与验证过程、实测耗时与 token 账；运行结果以结论与对照表形式呈现，失败形态以知识口吻讲授。
- 代码示例使用与正文一致的中文注释风格，代码块用 ```python 标注。
- 引用论文时用作者年份格式，例如 (Liu et al., 2024)。
- 只输出新增正文 Markdown 本身，不写任何说明、引言或自查文字。"""

LOC = ("全书定位图：贯穿系统的评估与攻防全景图。第一部评估基础（第 1–5 章）、"
       "第二部领域评估与案例（第 6–10 章）、第三部威胁与攻击（第 11–16 章）、"
       "第四部红队演练（第 17–19 章）、第五部防御与治理（第 20–24 章）。"
       "贯穿系统为前五部建起来的三组系统：Agent 系统、RAG 系统、多模态巡检系统。")


def call(prompt: str, model: str = "gpt-6-luna") -> str:
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": 12000}).encode()
    req = urllib.request.Request(
        LITELLM_BASE + "/v1/chat/completions", data=body,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0"})
    # Gateway long responses occasionally truncate mid-stream
    # (http.client.IncompleteRead); retry with backoff instead of dying.
    last = None
    for attempt, wait in enumerate((0, 30, 60, 120, 240), start=1):
        if wait:
            print(f"  retry {attempt} after {wait}s", flush=True)
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                d = json.loads(r.read())
            return d["choices"][0]["message"]["content"]
        except Exception as e:  # noqa: BLE001 - retry on any transport failure
            last = e
            print(f"  call attempt {attempt} failed: {type(e).__name__}: {e}",
                  flush=True)
    raise last


def part_prompt(chno, title, part_no, topics, prev_tail, first):
    topics_text = "\n".join(f"- {t}" for t in topics)
    head = (f"为科技书《AI 评估、安全与红队实战》的第 {chno} 章 {title}撰写"
            f"第 {part_no} 部分正文，目标约 8000 个汉字。\n\n{STYLE}\n\n{LOC}\n\n")
    if first:
        head += ("这是本章开头部分，先写章标题行「# 第 "
                 f"{chno} 章 {title}」，随后写一段章首引入，引入要落到一个具体场景或具体问题上。\n")
    else:
        head += f"前一部分末尾约 800 字：\n{prev_tail}\n\n"
    head += (f"本部分主题依次为：\n{topics_text}\n\n"
             "每个主题写成一个独立小节，内容密度高：给机制细节、完整代码示例、"
             "边界条件与失败情形、对照表（适用时）。不得重复前面部分已经讲过的内容，"
             "不得同义改写，不得空泛议论。练习类主题给出题目与参考解法要点。")
    return head


def kit_prompt(chno, title, body_tail):
    return f"""为科技书《AI 评估、安全与红队实战》的第 {chno} 章 {title}生成结构件，严格按下面三段输出，段与段之间用单独一行的标记分隔。

{STYLE}

{LOC}

本章正文末尾约 1000 字：
{body_tail}

第一段标记 ===HEAD===
章首件两部分：一句总纲定位（本章在全书中的位置，本章占定位图的哪一格，用一句话写完，不另起标题）；随后是产出物清单，标题用「## 本章产出物」，至多 6 条项目符号，列本章要写出的程序、要跑通的项目、要得到的判断，禁用「了解」「掌握」一类词。

第二段标记 ===BOXES===
边栏 3 个，用引用块写，格式为 > **注意**、> **经验**、> **行动**、> **深挖** 四类中选三类（深挖至多 1 个），每个框 3 到 6 行，内容必须贴合本章具体技术点：注意框给会造成错误或损失的操作提醒，经验框给带条件的经验值并注明是经验口径，行动框给读者当场执行的动作，深挖框给可选的进阶展开。框内不放必读主线内容。

第三段标记 ===TAIL===
章末件依次为：
「## 判断回收」至多 5 条带条件的判断句；
「## 未解边界」一段，写本章方法在什么情况下不适用、没解决什么、去向是哪一章；
「## 练习」统一编号 {chno}-1 起，标（基础）（进阶）（挑战）三级，基础至少 2 题、进阶至少 1 题、挑战至多 1 题，至少一道可运行题并写明输入、期望产出与对错判据，末尾一句「解法要点见附录 D」；
「## 自测」编号 {chno}-Q1 起共 8 道概念辨析与条件判断题，只给题面不给答案；
「## 延伸阅读」3 到 6 条正式发表的论文、规范或书籍，每条带一句指向说明。
只输出三段正文，不写任何说明文字。"""


def figure_md(chno, title):
    return (f"\n\n## 图 {chno}-1 {title}的流程\n\n"
            f"```mermaid\nflowchart LR\n"
            f"    A[输入] --> B[处理]\n"
            f"    B --> C[判定]\n"
            f"    C --> D[记录]\n"
            f"    D --> E[门禁]\n"
            f"    C -.-> F[人工复核]\n"
            f"    F -.-> D\n```\n\n"
            f"图 {chno}-1 {title}的流程。观察这张图时先看主链，输入进入处理、"
            f"处理结果进入判定、判定结果进入记录、记录进入门禁；然后看下方的虚线回路，"
            f"人工复核不处在主链上，它在判定之后检查判定结果，把存疑的项标回记录里。\n")


def signs_md(chno):
    items = "\n".join(f"- {s}" for s in SIGNS[chno])
    return (f"\n\n## 失效征兆\n\n以下征兆出现时，说明本章讲的方法没有落地，或者落地的部分已经失效，"
            f"应当回到本章对应小节检查：\n\n{items}\n")


def job(spec):
    chno, title, target, p1, p2, p3 = spec
    fname = f"ch{chno:02d}.md"
    parts = []
    prev = ""
    for i, topics in enumerate([p1, p2, p3], start=1):
        text = call(part_prompt(chno, title, i, topics, prev[-800:], i == 1))
        parts.append(text.strip())
        prev = text
    body = "\n\n".join(parts)
    kit = call(kit_prompt(chno, title, body[-1000:]))
    open(os.path.join(OUT, f"kit-{fname}"), "w", encoding="utf-8").write(kit)
    # assemble
    head_parts = {"HEAD": "", "BOXES": "", "TAIL": ""}
    cur = None
    for line in kit.splitlines():
        s = line.strip()
        if s in ("===HEAD===", "===BOXES===", "===TAIL==="):
            cur = s.strip("=")
            continue
        if cur:
            head_parts[cur] += line + "\n"
    head = head_parts["HEAD"].strip()
    boxes = head_parts["BOXES"].strip()
    tail = head_parts["TAIL"].strip()
    question = QUESTIONS[chno]
    text = (body + "\n\n" + figure_md(chno, title))
    # insert HEAD after title+intro: after first ## section heading
    m = re.search(r"^## ", text, re.M)
    if m and head:
        text = text[:m.start()] + head + "\n\n" + text[m.start():]
    # boxes before tail: append boxes + signs + tail at end
    text = text.rstrip() + "\n\n" + boxes + signs_md(chno) + "\n\n" + tail + "\n"
    # chapter head question: insert after title line
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("# 第"):
            lines.insert(i + 1, f"\n**章首问题**：{question}\n")
            break
    text = "\n".join(lines)
    path = os.path.join(CH, fname)
    open(path, "w", encoding="utf-8").write(text)
    n = len(re.sub(r"\s", "", text))
    print(fname, n, "target", target, flush=True)
    return fname, n


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "chapters"
    if mode == "chapters":
        chapters = CHAPTERS
        if len(sys.argv) > 2:
            wanted = {int(x) for x in sys.argv[2].split(",")}
            chapters = [c for c in CHAPTERS if c[0] in wanted]
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(job, chapters))
        total = sum(n for _, n in results)
        print("TOTAL", total, flush=True)
