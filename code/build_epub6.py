#!/usr/bin/env python3
"""Build the book6 EPUB 3 edition from chapters/."""
import pathlib
import re
import uuid

import markdown
from ebooklib import epub

BASE = pathlib.Path.home() / "workspace/tutorial-book/book6-evalsafety"
CH = BASE / "chapters"
OUT = BASE / "全书-中文版-初稿-20261210.epub"
COVER = BASE / "cover-book6-1920x2560.jpg"

SEQ = [("preface.md", "前言")]
PARTS = []
PART_RANGES = {1: (1, 5), 2: (6, 10), 3: (11, 16), 4: (17, 19), 5: (20, 24)}
PART_NAMES = {1: "第一部 评估基础", 2: "第二部 领域评估与案例",
              3: "第三部 威胁与攻击", 4: "第四部 红队演练", 5: "第五部 防御与治理"}
for i in range(1, 6):
    rng = PART_RANGES[i]
    chs = [f"ch{c:02d}.md" for c in range(rng[0], rng[1] + 1)]
    PARTS.append((f"part{i}-intro.md", PART_NAMES[i], chs))
    SEQ.append((f"part{i}-intro.md", PART_NAMES[i]))
    for c in chs:
        SEQ.append((c, None))
for a in "abcd":
    SEQ.append((f"appendix-{a}.md", None))
SEQ.append(("index.md", "主题索引"))


def title_of(path, fallback):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback or path.stem


book = epub.EpubBook()
book.set_identifier("urn:uuid:" + str(uuid.uuid5(
    uuid.NAMESPACE_URL, "tutorial-book/book6-eval-security/zh/2026-12-10")))
book.set_title("AI 评估、安全与红队实战")
book.set_language("zh-CN")
book.add_metadata("DC", "creator", "晚灯")
book.add_metadata("DC", "date", "2026-12-10")
book.add_metadata("DC", "description", "中文版初稿（2026-12-10）。")

CSS = """
body { font-family: serif; line-height: 1.6; margin: 0 5%; }
h1 { font-size: 1.5em; border-bottom: 2px solid #333; padding-bottom: 0.2em; }
h2 { font-size: 1.25em; } h3 { font-size: 1.1em; }
code { font-family: monospace; font-size: 0.9em; }
pre { background: #f4f4f4; padding: 0.6em; overflow-x: auto; white-space: pre-wrap; word-wrap: break-word; }
pre code { background: none; }
table { border-collapse: collapse; margin: 0.8em 0; font-size: 0.92em; }
th, td { border: 1px solid #999; padding: 0.25em 0.5em; }
blockquote { border-left: 3px solid #888; margin: 0.8em 0; padding: 0.2em 0.8em; color: #333; }
.titlepage { text-align: center; margin-top: 30%; }
.titlepage .book-title { font-size: 2em; font-weight: bold; }
.titlepage .subtitle { font-size: 1.2em; margin-top: 0.6em; }
.titlepage .date { margin-top: 2em; color: #555; }
"""
style = epub.EpubItem(uid="style", file_name="style/book.css",
                      media_type="text/css", content=CSS.encode("utf-8"))
book.add_item(style)

if COVER.exists():
    cover_data = COVER.read_bytes()
    book.set_cover("cover.jpg", cover_data)

tp = epub.EpubHtml(title="书名页", file_name="titlepage.xhtml", lang="zh-CN")
tp.content = ('<div class="titlepage"><div class="book-title">AI 评估、安全与红队实战</div>'
              '<div class="subtitle">中文版初稿</div><div class="date">2026-12-10</div></div>')
tp.add_item(style)
book.add_item(tp)

chapters = {}
for fname, fallback in SEQ:
    p = CH / fname
    if not p.exists():
        print("MISSING", fname)
        continue
    title = title_of(p, fallback)
    text = p.read_text(encoding="utf-8")
    text = re.sub(r"```mermaid\n(.*?)```",
                  lambda m: "```\n" + m.group(1) + "```", text, flags=re.S)
    html = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"],
                             output_format="html5")
    ch = epub.EpubHtml(title=title, file_name=fname.replace(".md", ".xhtml"), lang="zh-CN")
    ch.content = html
    ch.add_item(style)
    book.add_item(ch)
    chapters[fname] = ch

toc = [epub.Link("titlepage.xhtml", "书名页", "titlepage")]
if "preface.md" in chapters:
    toc.append(chapters["preface.md"])
for intro, name, chs in PARTS:
    items = [chapters[intro]] + [chapters[c] for c in chs if c in chapters]
    toc.append((epub.Section(title_of(CH / intro, name)), items))
for a in "abcd":
    if f"appendix-{a}.md" in chapters:
        toc.append(chapters[f"appendix-{a}.md"])
if "index.md" in chapters:
    toc.append(chapters["index.md"])
book.toc = toc

book.add_item(epub.EpubNcx())
book.add_item(epub.EpubNav())
book.spine = ["nav", tp] + [chapters[f] for f, _ in SEQ if f in chapters]

epub.write_epub(str(OUT), book, {})
print("written", OUT)
