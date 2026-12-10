#!/usr/bin/env python3
"""Build the book6 full-book PDF from chapters/."""
import pathlib
import re
import sys

import markdown
from weasyprint import HTML, CSS

sys.path.insert(0, str(pathlib.Path.home() / "workspace/tools"))
src = (pathlib.Path.home() / "workspace/tools/build_sample_pdf3.py").read_text(encoding="utf-8")
CSS_TEXT = re.search(r'CSS_TEXT = """(.*?)"""', src, re.S).group(1)
CSS_TEXT += """
.toc h1 { page-break-before: auto; border-bottom: 2.5px solid #333; }
.toc a { text-decoration: none; color: #1a1a1a; }
.toc li { margin: 0.16cm 0; list-style: none; }
.toc ul { padding-left: 0.4cm; }
.toc a::after { content: leader('.') target-counter(attr(href), page); }
.part-intro h1 { page-break-before: always; }
.cover-page { page-break-after: always; text-align: center; }
.cover-page img { width: 100%; }
"""

BASE = pathlib.Path.home() / "workspace/tutorial-book/book6-evalsafety"
CH = BASE / "chapters"
OUT = BASE / "全书-中文版-初稿-20261210.pdf"
COVER = BASE / "cover-book6-1920x2560.jpg"

SEQ = [("preface.md", "前言")]
PART_RANGES = {1: (1, 5), 2: (6, 10), 3: (11, 16), 4: (17, 19), 5: (20, 24)}
for i in range(1, 6):
    SEQ.append((f"part{i}-intro.md", None))
    for ch in range(PART_RANGES[i][0], PART_RANGES[i][1] + 1):
        SEQ.append((f"ch{ch:02d}.md", None))
for a in "abcd":
    SEQ.append((f"appendix-{a}.md", None))
SEQ.append(("index.md", "主题索引"))


def title_of(path, fallback):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback or path.stem


def render(md_path):
    text = md_path.read_text(encoding="utf-8")
    # mermaid blocks become styled pre blocks in PDF
    text = re.sub(r"```mermaid\n(.*?)```",
                  lambda m: "```\n" + m.group(1) + "```", text, flags=re.S)
    html = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"],
                             output_format="html5")
    html = re.sub(r"<p>\s*(<img[^>]*>)\s*</p>", r'<figure class="keep">\1</figure>', html)
    return html


ids = {}
body_parts = []
for fname, fallback in SEQ:
    p = CH / fname
    if not p.exists():
        print("MISSING", fname)
        continue
    title = title_of(p, fallback)
    anchor = "sec-" + fname.replace(".md", "")
    ids[fname] = (anchor, title)
    html = render(p)
    html = re.sub(r"<h1>", f'<h1 id="{anchor}">', html, count=1)
    if fname.startswith("part"):
        html = f'<div class="part-intro">{html}</div>'
    body_parts.append(html)

toc_items = "".join(
    f'<li><a href="#{a}">{t}</a></li>' for a, t in ids.values())
toc_html = '<div class="toc"><h1>目录</h1><ul>' + toc_items + "</ul></div>"

cover_html = ""
if COVER.exists():
    cover_html = (f'<div class="cover-page"><img src="file://{COVER}"/>'
                  "</div>")
else:
    cover_html = ('<div class="cover-page"><h1>AI 评估、安全与红队实战</h1>'
                  "<p>中文版初稿 2026-12-10</p></div>")

html = ("<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'></head><body>"
        + cover_html + toc_html + "".join(body_parts) + "</body></html>")
HTML(string=html, base_url=str(CH) + "/").write_pdf(
    str(OUT), stylesheets=[CSS(string=CSS_TEXT)])
print("written", OUT)
