#!/usr/bin/env python3
"""Repair pass for book6: missing HEADs (ch05/ch08), missing 未解边界 (ch16),
preface/part2 expansion, appendix A/B/C expansion to target word counts.

All generation goes through the retry-hardened call() from gen_book6.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_book6 import call, STYLE, LOC

BASE = os.path.expanduser("~/workspace/tutorial-book/book6-evalsafety")
CH = os.path.join(BASE, "chapters")


def ncc(t):
    return len(re.sub(r"\s", "", t))


def read(name):
    return open(os.path.join(CH, name), encoding="utf-8").read()


def write(name, text):
    open(os.path.join(CH, name), "w", encoding="utf-8").write(text)


def insert_after_intro(fname, piece):
    """Insert a piece right before the first '## ' heading (HEAD position)."""
    t = read(fname)
    m = re.search(r"^## ", t, re.M)
    assert m, fname
    write(fname, t[:m.start()] + piece.strip() + "\n\n" + t[m.start():])
    print("inserted HEAD into", fname, flush=True)


def head_for(chno, title, body_head):
    prompt = f"""为科技书《AI 评估、安全与红队实战》的第 {chno} 章 {title}补写章首件，只输出下面两段，不写其他文字。

{STYLE}

{LOC}

本章开头约 800 字：
{body_head}

第一段：一句总纲定位（本章在全书中的位置，本章占定位图的哪一格，用一句话写完，不另起标题）。
第二段：标题用「## 本章产出物」，至多 6 条项目符号，列本章要写出的程序、要跑通的项目、要得到的判断，禁用「了解」「掌握」一类词。"""
    return call(prompt).strip()


def repair_ch05():
    t = read("ch05.md")
    # The kit put the three sidebars into HEAD, so they sit right after the
    # intro. Move them to the end, just before ## 失效征兆.
    m = re.search(r"(> \*\*(注意|经验|行动)\*\*\n(?:> .*\n)+)", t)
    blocks = re.findall(r"> \*\*(?:注意|经验|行动)\*\*\n(?:> .*\n)+", t)
    assert len(blocks) == 3, f"ch05 boxes found: {len(blocks)}"
    boxes = "\n".join(b.strip() for b in blocks)
    for b in blocks:
        t = t.replace(b, "", 1)
    t = re.sub(r"\n{3,}", "\n\n", t)
    write("ch05.md", t)
    # insert boxes before 失效征兆
    t = read("ch05.md")
    m = re.search(r"^## 失效征兆", t, re.M)
    write("ch05.md", t[:m.start()] + boxes + "\n\n" + t[m.start():])
    print("ch05 boxes moved to end", flush=True)
    head = head_for(5, "判定者的校准与偏差治理", read("ch05.md")[:1200])
    insert_after_intro("ch05.md", head)


def repair_ch08():
    head = head_for(8, "多模态评估", read("ch08.md")[:1200])
    insert_after_intro("ch08.md", head)


def repair_ch16():
    t = read("ch16.md")
    tail = t[t.index("## 判断回收"):t.index("## 练习")]
    prompt = f"""为科技书《AI 评估、安全与红队实战》第 16 章补写「## 未解边界」一节，只输出该节正文（标题行加一段，约 500 字），不写其他文字。

{STYLE}

{LOC}

本章判断回收部分：
{tail}
未解边界要写：本章方法在什么情况下不适用、没解决什么、去向是哪一章。"""
    piece = call(prompt).strip()
    t = read("ch16.md")
    m = re.search(r"^## 练习", t, re.M)
    write("ch16.md", t[:m.start()] + piece + "\n\n" + t[m.start():])
    print("ch16 未解边界 inserted", flush=True)


def expand_preface():
    t = read("preface.md")
    prompt = f"""为科技书《AI 评估、安全与红队实战》的前言追加一节，约 2200 个汉字，只输出该节正文，不写其他文字。

{STYLE}

{LOC}

前言现有末尾约 800 字：
{t[-800:]}

追加一节，标题为「五、配套仓库与实验环境」，内容：仓库 https://github.com/johngai19/ai-eval-security 的结构与用法（ai_eval_security 模块、tests、notebooks）、读者按步骤复现的顺序、评估实验只针对自有系统与自托管模型、云端模型安全测试只在厂商公开政策允许范围内、读数如实记录。不得写仓库地址以外的任何网址，不得编造版本号。"""
    piece = call(prompt).strip()
    write("preface.md", read("preface.md").rstrip() + "\n\n" + piece + "\n")
    print("preface expanded to", ncc(read("preface.md")), flush=True)


def expand_part2():
    t = read("part2-intro.md")
    prompt = f"""为科技书《AI 评估、安全与红队实战》第二部导言追加一段结尾，约 400 个汉字，只输出该段，不写其他文字。

{STYLE}

第二部导言现有全文：
{t}

追加一段：点明第二部三组贯穿系统（Agent、RAG、多模态巡检）各自的评估落点，以及第 10 章生产级案例如何把前四章的方法收束成一次完整评估。"""
    piece = call(prompt).strip()
    write("part2-intro.md", read("part2-intro.md").rstrip() + "\n\n" + piece + "\n")
    print("part2 expanded to", ncc(read("part2-intro.md")), flush=True)


def expand_appendix(name, target, brief):
    t = read(name)
    prompt = f"""为科技书《AI 评估、安全与红队实战》扩写附录，只输出附录正文全文（从标题行开始），目标约 {target} 个汉字，不写其他文字。

{STYLE}

{brief}

附录现有全文：
{t}

扩写要求：保留现有全部内容与结构，在其基础上按 brief 补充，不得删除已有条目，不得编造不存在的论文、规范、版本号或网址；凡提到版本号，只用前沿调研中已核实的版本（inspect-ai 0.3.297、deepeval 4.3.7、ragas 0.4.4、garak 0.18.0、presidio-analyzer 2.2.366、llm-guard 0.3.16、detoxify 0.5.4）。"""
    out = call(prompt).strip()
    write(name, out + "\n")
    print(name, "expanded to", ncc(out), flush=True)


def main():
    repair_ch05()
    repair_ch08()
    repair_ch16()
    expand_preface()
    expand_part2()
    expand_appendix("appendix-a.md", 8000,
        "附录 A 为仓库与代码使用说明。补充：逐个模块说明（core、evalset、metrics、judge、"
        "judge_calibration、agent_eval、pii、scanners、redteam、monitor、governance、runner），"
        "每个模块写职责、主要接口与一个最小调用示例；安装口径（Python 版本、pytest、"
        "虚拟环境建立顺序）；读者按步骤复现的顺序；密钥只从环境变量读取，仓库中不得出现真实密钥。")
    expand_appendix("appendix-b.md", 10000,
        "附录 B 为检查清单与失效征兆汇总。补充：B.1 评估上线前检查清单与 B.2 红队演练前检查清单、"
        "B.3 安全事件记录模板逐项写明每项填什么、怎么判、何时升级；B.4 失效征兆汇总保留各章征兆，"
        "每条加一句出现时先查哪一节。")
    expand_appendix("appendix-c.md", 10000,
        "附录 C 为术语表与参考文献。补充：术语条目扩到约 60 条，每条一句定义加一句使用场景；"
        "参考文献只收录各章延伸阅读中已出现过的论文、规范与书籍，逐条加一句注解说明它在本书面"
        "的用途，不得新增未在正文中出现过的引用。")
    print("REPAIR DONE", flush=True)


if __name__ == "__main__":
    main()
