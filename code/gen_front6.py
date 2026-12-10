#!/usr/bin/env python3
"""Generate book6 front matter: preface (2 calls) + 5 part intros."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_book6 import call, STYLE, LOC
from gen_specs import PARTS

BASE = os.path.expanduser("~/workspace/tutorial-book/book6-evalsafety")
CH = os.path.join(BASE, "chapters")

PREFACE_1 = f"""为科技书《AI 评估、安全与红队实战》撰写前言第一部分，目标约 5000 个汉字。

{STYLE}

{LOC}
前言固定四件中的前两件，依次成节，标题直陈不带冒号：一、写给谁（读者是负责把 AI 系统质量与安全关口立起来的工程师，前置知识为 Python 基础与前五部系统的基本了解，不要求机器学习研究背景）；二、覆盖范围（以正面陈述写本书覆盖什么：前半本评估体系化——能力、任务、系统三层，判定者与校准，Agent、RAG、多模态与线上评估；后半本安全与红队——威胁建模、注入、数据与隐私、权限滥用、供应链、自动化与人工红队、防御、监测、合规与流程治理；读者对象为工程师、评估负责人与安全负责人）。只输出前言正文，开头写标题行「# 前言」。"""

PREFACE_2 = f"""为科技书《AI 评估、安全与红队实战》撰写前言第二部分，目标约 5000 个汉字。

{STYLE}

{LOC}
前言固定四件中的后两件，依次成节，标题直陈不带冒号：三、怎么读（五部结构、章节依赖关系、按需阅读的三条路径、贯穿项目三组系统的推进方式、配套仓库的用法、每章末的失效征兆小结与附录 B 清单的用法）；四、作者立场（总纲一句话与选型口径，判断带条件、例子承担说服、评估与安全的数字以可复现的实验为准）。前言中给出全书定位图：用一张 Markdown 表格呈现五部定位图并逐部说明对应的章。只输出前言正文，不重复写标题行。"""


def part_intro(num, name, scope):
    return f"""为科技书《AI 评估、安全与红队实战》撰写{name}导言，目标约 2200 个汉字。{name}，含{scope}。

{STYLE}

{LOC}
导言写三件事：本部在定位图中占哪几格的位置；本部要解决的问题组；与前后部的依赖（判定概念来自前部，本部的产出是后部的素材）。不复述各章目录，不逐章介绍。开头写标题行「# {name}」。只输出正文。"""


if __name__ == "__main__":
    p1 = call(PREFACE_1)
    p2 = call(PREFACE_2, )
    open(os.path.join(CH, "preface.md"), "w", encoding="utf-8").write(
        p1.strip() + "\n\n" + p2.strip() + "\n")
    print("preface", len(p1) + len(p2), flush=True)
    for num, name, scope in PARTS:
        text = call(part_intro(num, name, scope))
        open(os.path.join(CH, f"part{num}-intro.md"), "w",
             encoding="utf-8").write(text.strip() + "\n")
        print(f"part{num}", len(text), flush=True)
