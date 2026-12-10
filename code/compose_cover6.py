#!/usr/bin/env python3
"""Compose book6 cover: B-case layout scaled to the 1920x2560 (3:4) master.

Geometry is the series B-case (compose_covers_b34.py) scaled 1.6x from the
1200x1800 canvas to the preflight master 1920x2560. Title band and series
strip share the book colour; gold rules above and below the photo area.
Export embeds 300 DPI metadata and stays under 5 MB.
"""
import os

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.expanduser("~/workspace/tutorial-book/book6-evalsafety")
RAW = os.path.join(BASE, "cover-book6-base-raw.png")
OUT = os.path.join(BASE, "cover-book6-1920x2560.jpg")

SERIF_BOLD = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
SANS_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
SC_INDEX = 2

W, H = 1920, 2560
TITLE_BAND_H = 640
STRIP_H = 189
GOLD = (201, 168, 106)
PAPER = (246, 240, 228)
BAND = (36, 78, 76)  # 深铜青：本书主色，未与已用色重复


def font(path, size, index=SC_INDEX):
    return ImageFont.truetype(path, size, index=index)


def draw_spaced(draw, cx, y, text, fnt, fill, spacing):
    widths = []
    for ch in text:
        bbox = draw.textbbox((0, 0), ch, font=fnt)
        widths.append(bbox[2] - bbox[0])
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w + spacing
    return total


def main():
    img = Image.open(RAW).convert("RGB")
    assert img.size == (1920, 2560), img.size
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rectangle([0, 0, W, TITLE_BAND_H], fill=BAND + (242,))
    od.rectangle([0, H - STRIP_H, W, H], fill=BAND + (255,))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)
    d = ImageDraw.Draw(img)
    d.rectangle([0, TITLE_BAND_H, W, TITLE_BAND_H + 10], fill=GOLD)
    d.rectangle([0, H - STRIP_H - 10, W, H - STRIP_H], fill=GOLD)
    draw_spaced(d, W // 2, 118, "AI 评估、安全",
                font(SANS, 99), PAPER, 42)
    draw_spaced(d, W // 2, 269, "与红队实战",
                font(SERIF_BOLD, 205), PAPER, 0)
    draw_spaced(d, W // 2, 538, "AI EVALUATION, SECURITY AND RED TEAMING",
                font(SANS, 48), GOLD, 6)
    draw_spaced(d, W // 2, H - STRIP_H + 54, "AI 工程实战系列",
                font(SANS_BOLD, 70), PAPER, 22)
    img.convert("RGB").save(OUT, "JPEG", quality=92, dpi=(300, 300))
    size = os.path.getsize(OUT)
    print("wrote", OUT, size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
