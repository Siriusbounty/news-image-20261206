#!/usr/bin/env python3
"""Front-page generator for the news-image-20261206 entry.

Draws a 1024x1024 newspaper front page that sums up the world news of
Sunday 6 December 2026. Every letter on the page is typeset with PIL from
real font files (DejaVu), and every picture is a small vector illustration
drawn with PIL primitives, so the output is clean at any size and fully
deterministic: same stories.json in, byte-identical entry.png out.

Usage: python3 generate.py   (writes entry.png beside this file)

Layout (1024x1024, all coordinates in pixels):
  masthead  y 18-197   nameplate, rule lines, navy date band
  lead      y 210-462  one big story: glyph left, headline + label right
  grid      y 474-858  four stories in a 2x2 grid, colour band per story
  strip     y 866-962  one wide strip, glyph left, text right
  footer    y 976-1003 one centred line naming the sources' day

Options:
  --stories PATH   read the story file from PATH (default: stories.json)
  --out PATH       write the picture to PATH (default: entry.png)
  --check-only     render and validate, but do not write the file
"""

import argparse
import hashlib
import io
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SIZE = 1024
MARGIN = 36
RIGHT = SIZE - MARGIN  # 988
CONTENT_W = RIGHT - MARGIN  # 952

PAPER = (247, 243, 234)
CARD = (255, 255, 255)
INK = (26, 26, 32)
FAINT = (96, 94, 88)
NAVY = (23, 43, 77)
RED = (176, 32, 40)
GOLD = (206, 152, 32)
ORANGE = (217, 119, 6)
GREEN = (19, 136, 8)
DARK = (40, 44, 54)
STEEL = (58, 74, 102)
SEA = (16, 78, 122)
SKY = (135, 178, 214)
YELLOW = (255, 204, 0)

# Fixed seed for the paper grain: the same seed on every run means the
# finished page is byte-identical whenever the stories are unchanged.
GRAIN_SEED = 20261206

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
SERIF_BOLD = FONT_DIR / "DejaVuSerif-Bold.ttf"
SANS_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"
SANS = FONT_DIR / "DejaVuSans.ttf"


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def fit_font(draw: ImageDraw.ImageDraw, text: str, path: Path,
             start: int, max_width: int, minimum: int = 18) -> ImageFont.FreeTypeFont:
    """Largest size (stepping down from `start`) at which `text` fits `max_width`."""
    size = start
    while size > minimum:
        f = font(path, size)
        if draw.textlength(text, font=f) <= max_width:
            return f
        size -= 2
    return font(path, minimum)


def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont,
         max_width: int) -> list[str]:
    """Greedy word wrap so no line is wider than `max_width`."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if draw.textlength(trial, font=f) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def burst(draw: ImageDraw.ImageDraw, cx: float, cy: float,
          r_out: float, r_in: float, points: int, fill) -> None:
    """A jagged starburst centred on (cx, cy)."""
    pts = []
    for i in range(points * 2):
        radius = r_out if i % 2 == 0 else r_in
        angle = -math.pi / 2 + i * math.pi / points
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    draw.polygon(pts, fill=fill)


# ---------------------------------------------------------------- glyphs
# Each glyph draws one story's small vector illustration inside a box.
# All geometry is relative to the box, so a glyph works at any panel size.

def glyph_reko(draw: ImageDraw.ImageDraw, box) -> None:
    """Reko Diq copper mine: desert dusk, mountain, mine headframe tower."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(232, 196, 138))  # desert dusk
    # Mountain silhouette.
    draw.polygon([(x0, y1), (x0 + w * 0.30, y0 + h * 0.34),
                  (x0 + w * 0.62, y1)], fill=(122, 84, 52))
    draw.polygon([(x0 + w * 0.42, y1), (x0 + w * 0.72, y0 + h * 0.52),
                  (x1, y1)], fill=(94, 64, 40))
    # Mine headframe: A-frame tower with crossbeam and sheave wheel.
    cx = x0 + w * 0.68
    base = y1 - h * 0.06
    top = y0 + h * 0.16
    draw.line((cx - w * 0.13, base, cx, top), fill=DARK, width=5)
    draw.line((cx + w * 0.13, base, cx, top), fill=DARK, width=5)
    draw.line((cx - w * 0.13, base - h * 0.18, cx + w * 0.13, base - h * 0.18),
              fill=DARK, width=4)
    draw.ellipse((cx - w * 0.05, top - h * 0.05, cx + w * 0.05, top + h * 0.05),
                 fill=GOLD, outline=DARK, width=2)
    # Gold ore glint at the mountain foot.
    draw.ellipse((x0 + w * 0.10, y1 - h * 0.16, x0 + w * 0.20, y1 - h * 0.06),
                 fill=GOLD, outline=DARK, width=2)


def glyph_f16(draw: ImageDraw.ImageDraw, box) -> None:
    """F-16 over the sea: sky, delta-wing jet, white contrail."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=SKY)
    # Sea at the bottom.
    draw.rectangle((x0, y1 - h * 0.22, x1, y1), fill=SEA)
    for i in range(4):
        wx = x0 + w * (0.12 + i * 0.24)
        draw.arc((wx, y1 - h * 0.20, wx + w * 0.16, y1 - h * 0.06),
                 180, 360, fill=(255, 255, 255), width=3)
    # Contrail.
    cx, cy = (x0 + x1) / 2, y0 + h * 0.42
    draw.line((x0 + w * 0.06, cy + h * 0.10, cx - w * 0.10, cy + h * 0.02),
              fill=(255, 255, 255), width=4)
    # Jet silhouette, nose to the right.
    jet = [(cx - w * 0.30, cy + h * 0.02), (cx + w * 0.05, cy - h * 0.06),
           (cx + w * 0.34, cy), (cx + w * 0.05, cy + h * 0.06),
           (cx - w * 0.02, cy + h * 0.14), (cx - w * 0.16, cy + h * 0.10),
           (cx - w * 0.22, cy + h * 0.05)]
    draw.polygon(jet, fill=DARK)
    draw.polygon([(cx - w * 0.02, cy - h * 0.05), (cx + w * 0.10, cy - h * 0.20),
                  (cx + w * 0.14, cy - h * 0.04)], fill=DARK)


def glyph_fujian(draw: ImageDraw.ImageDraw, box) -> None:
    """Tunnel fire: dark tunnel mouth, flame burst, drifting smoke."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(70, 70, 74))
    # Tunnel mouth arch.
    draw.pieslice((x0 + w * 0.12, y0 + h * 0.10, x1 - w * 0.12, y1 - h * 0.06),
                  180, 360, fill=(12, 12, 16))
    draw.rectangle((x0 + w * 0.12, (y0 + y1) / 2, x1 - w * 0.12, y1 - h * 0.06),
                   fill=(12, 12, 16))
    # Road line into the tunnel.
    draw.polygon([(x0 + w * 0.44, y1 - h * 0.06), (x0 + w * 0.56, y1 - h * 0.06),
                  (x0 + w * 0.52, y0 + h * 0.58), (x0 + w * 0.48, y0 + h * 0.58)],
                 fill=(200, 200, 200))
    # Flame burst in the mouth.
    cx, cy = (x0 + x1) / 2, y0 + h * 0.66
    burst(draw, cx, cy, min(w, h) * 0.30, min(w, h) * 0.14, 10, (255, 140, 0))
    burst(draw, cx, cy, min(w, h) * 0.17, min(w, h) * 0.08, 8, RED)
    # Smoke puffs above the arch.
    for fx, fy, fr in ((0.30, 0.16, 0.07), (0.70, 0.12, 0.08)):
        draw.ellipse((x0 + w * fx - fr * w, y0 + h * fy - fr * h,
                      x0 + w * fx + fr * w, y0 + h * fy + fr * h),
                     fill=(150, 148, 142))


def glyph_bolton(draw: ImageDraw.ImageDraw, box) -> None:
    """Courthouse: navy ground, cream pediment and columns, gold base."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=NAVY)
    cx = (x0 + x1) / 2
    base = y1 - h * 0.10
    col = (243, 238, 222)
    # Pediment, columns, steps.
    draw.polygon([(cx - w * 0.32, y0 + h * 0.30), (cx + w * 0.32, y0 + h * 0.30),
                  (cx, y0 + h * 0.10)], fill=col)
    draw.rectangle((cx - w * 0.36, y0 + h * 0.30, cx + w * 0.36, y0 + h * 0.36),
                   fill=col)
    for i in range(4):
        lx = cx - w * 0.26 + i * w * 0.175
        draw.rectangle((lx, y0 + h * 0.38, lx + w * 0.06, base - h * 0.10),
                       fill=col)
    draw.rectangle((cx - w * 0.38, base - h * 0.10, cx + w * 0.38, base - h * 0.04),
                   fill=GOLD)
    draw.rectangle((cx - w * 0.42, base - h * 0.04, cx + w * 0.42, base),
                   fill=col)
    # Small flag on the pediment.
    draw.line((cx, y0 + h * 0.10, cx, y0 + h * 0.02), fill=col, width=3)
    draw.polygon([(cx, y0 + h * 0.02), (cx + w * 0.10, y0 + h * 0.05),
                  (cx, y0 + h * 0.08)], fill=RED)


def glyph_papua(draw: ImageDraw.ImageDraw, box) -> None:
    """Unrest at dusk: building silhouettes, smoke, flame burst."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(58, 74, 102))  # dusk sky
    heights = (0.42, 0.62, 0.50, 0.72, 0.38)
    n = len(heights)
    bw = w / n
    for i, fh in enumerate(heights):
        bx0 = x0 + i * bw + 2
        bx1 = x0 + (i + 1) * bw - 2
        by0 = y1 - h * fh
        draw.rectangle((bx0, by0, bx1, y1), fill=(24, 28, 40))
        for wy in range(int(by0) + 6, int(y1) - 6, 12):
            for wx in (int(bx0) + 5, int(bx0 + bw / 2)):
                if (wx + wy) % 3 == 0:
                    draw.rectangle((wx, wy, wx + 3, wy + 4), fill=GOLD)
    # Flame over the skyline.
    cx, cy = x0 + w * 0.55, y0 + h * 0.30
    burst(draw, cx, cy, h * 0.22, h * 0.10, 8, (255, 140, 0))
    draw.ellipse((cx - h * 0.07, cy - h * 0.07, cx + h * 0.07, cy + h * 0.07),
                 fill=(255, 220, 80))
    # Smoke.
    draw.ellipse((x0 + w * 0.12, y0 + h * 0.10, x0 + w * 0.30, y0 + h * 0.26),
                 fill=(120, 118, 112))


def glyph_tunisia(draw: ImageDraw.ImageDraw, box) -> None:
    """Boat on the sea: blue water, white wave arcs, small boat silhouette."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=SEA)
    # Sun glint.
    draw.ellipse((x0 + w * 0.68, y0 + h * 0.10, x0 + w * 0.88, y0 + h * 0.30),
                 fill=(255, 220, 80))
    # Wave arcs.
    for wy in (0.55, 0.72, 0.88):
        for wx in (0.05, 0.38, 0.70):
            draw.arc((x0 + w * wx, y0 + h * wy, x0 + w * (wx + 0.24),
                      y0 + h * (wy + 0.12)), 180, 360,
                     fill=(255, 255, 255), width=3)
    # Boat: tilted hull, mast, small sail.
    cx, cy = x0 + w * 0.42, y0 + h * 0.58
    draw.polygon([(cx - w * 0.26, cy), (cx + w * 0.26, cy - h * 0.04),
                  (cx + w * 0.16, cy + h * 0.12), (cx - w * 0.16, cy + h * 0.14)],
                 fill=DARK)
    draw.line((cx, cy - h * 0.02, cx, cy - h * 0.30), fill=DARK, width=3)
    draw.polygon([(cx, cy - h * 0.30), (cx + w * 0.14, cy - h * 0.14),
                  (cx, cy - h * 0.12)], fill=(255, 255, 255))


GLYPHS = {
    "reko": glyph_reko,
    "f16": glyph_f16,
    "fujian": glyph_fujian,
    "bolton": glyph_bolton,
    "papua": glyph_papua,
    "tunisia": glyph_tunisia,
}

BAND_COLORS = {"f16": NAVY, "fujian": ORANGE, "bolton": DARK, "papua": GREEN}


def parse_args(argv=None):
    """Command-line options; defaults reproduce the standard entry."""
    parser = argparse.ArgumentParser(
        description="Render the Global Daily front page for 6 December 2026.")
    parser.add_argument("--stories", default="stories.json",
                        help="story file to read (default: stories.json)")
    parser.add_argument("--out", default="entry.png",
                        help="picture to write (default: entry.png)")
    parser.add_argument("--check-only", action="store_true",
                        help="render and validate, but do not write the file")
    return parser.parse_args(argv)


def validate(img, png_bytes):
    """Refuse to ship a picture that breaks the competition's gates."""
    problems = []
    if img.size != (SIZE, SIZE):
        problems.append(f"bad size {img.size}, want {(SIZE, SIZE)}")
    if img.mode != "RGB":
        problems.append(f"bad mode {img.mode}, want RGB")
    if len(png_bytes) > 1_048_576:
        problems.append(f"too big: {len(png_bytes)} bytes, limit 1 MiB")
    for problem in problems:
        print(f"validate: {problem}", file=sys.stderr)
    return not problems


# ---------------------------------------------------------------- panels

def masthead(draw: ImageDraw.ImageDraw, paper_name: str, date_line: str) -> None:
    draw.line((MARGIN, 18, RIGHT, 18), fill=INK, width=3)
    draw.line((MARGIN, 25, RIGHT, 25), fill=INK, width=1)
    small = font(SANS_BOLD, 18)
    draw.text((MARGIN, 32), "WORLD EDITION", font=small, fill=INK, anchor="la")
    draw.text((RIGHT, 32), "ONE DAY — ONE PICTURE", font=small, fill=INK, anchor="ra")
    issue_line(draw)
    f = fit_font(draw, paper_name, SERIF_BOLD, 62, CONTENT_W)
    draw.text((SIZE // 2, 46), paper_name, font=f, fill=INK, anchor="ma")
    draw.line((MARGIN, 114, RIGHT, 114), fill=INK, width=3)
    draw.line((MARGIN, 120, RIGHT, 120), fill=INK, width=1)
    # The date band: the day, named as large as the page allows.
    draw.rectangle((MARGIN, 128, RIGHT, 186), fill=NAVY)
    f = fit_font(draw, date_line, SANS_BOLD, 50, CONTENT_W - 40)
    draw.text((SIZE // 2, 157), date_line, font=f, fill=(255, 255, 255), anchor="mm")
    draw.rectangle((MARGIN, 192, RIGHT, 197), fill=RED)


def lead_panel(draw: ImageDraw.ImageDraw, story: dict) -> None:
    x0, y0, x1, y1 = MARGIN, 210, RIGHT, 462
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    box = (x0 + 14, y0 + 14, x0 + 262, y1 - 14)
    GLYPHS[story["id"]](draw, box)
    draw.rectangle(box, outline=INK, width=2)
    tx = x0 + 286
    tw = x1 - tx - 16
    draw.text((tx, y0 + 16), story["kicker"], font=font(SANS_BOLD, 23),
              fill=RED, anchor="la")
    # Largest headline size whose wrap still fits the panel in two lines.
    hf = font(SERIF_BOLD, 40)
    lines: list[str] = []
    for size in (47, 44, 42, 40, 38, 36):
        hf = font(SERIF_BOLD, size)
        lines = wrap(draw, story["headline"], hf, tw)
        if len(lines) <= 2:
            break
    y = y0 + 52
    for line in lines[:2]:
        draw.text((tx, y), line, font=hf, fill=INK, anchor="la")
        y += hf.size + 9
    lf = font(SANS, 25)
    y += 8
    for line in wrap(draw, story["label"], lf, tw)[:3]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 32


def grid_panel(draw: ImageDraw.ImageDraw, story: dict, x0: int, y0: int) -> None:
    x1, y1 = x0 + 466, y0 + 186
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    band = BAND_COLORS[story["id"]]
    draw.rectangle((x0, y0, x1, y0 + 30), fill=band)
    draw.text((x0 + 12, y0 + 15), story["kicker"], font=font(SANS_BOLD, 19),
              fill=(255, 255, 255), anchor="lm")
    box = (x0 + 12, y0 + 44, x0 + 104, y0 + 136)
    GLYPHS[story["id"]](draw, box)
    draw.rectangle(box, outline=INK, width=1)
    tx = x0 + 116
    tw = x1 - tx - 12
    # Largest headline size whose wrap still fits the cell in two lines.
    hf = font(SERIF_BOLD, 24)
    hlines: list[str] = []
    for size in (28, 27, 26, 25, 24, 23, 22, 21, 20):
        hf = font(SERIF_BOLD, size)
        hlines = wrap(draw, story["headline"], hf, tw)
        if len(hlines) <= 2:
            break
    y = y0 + 40
    for line in hlines[:2]:
        draw.text((tx, y), line, font=hf, fill=INK, anchor="la")
        y += hf.size + 6
    lf = font(SANS, 20)
    y += 4
    for line in wrap(draw, story["label"], lf, tw)[:3]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 25


def sport_strip(draw: ImageDraw.ImageDraw, story: dict) -> None:
    x0, y0, x1, y1 = MARGIN, 866, RIGHT, 962
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    box = (x0 + 12, y0 + 10, x0 + 88, y0 + 86)
    GLYPHS[story["id"]](draw, box)
    tx = x0 + 112
    tw = x1 - tx - 14
    kf = font(SANS_BOLD, 18)
    draw.text((tx, y0 + 10), story["kicker"], font=kf, fill=RED, anchor="la")
    # Headline sits on the kicker's line, starting after it, sized to fit.
    hx = tx + draw.textlength(story["kicker"], font=kf) + 18
    hf = fit_font(draw, story["headline"], SERIF_BOLD, 27, x1 - hx - 12, minimum=20)
    draw.text((hx, y0 + 6), story["headline"], font=hf, fill=INK, anchor="la")
    lf = font(SANS, 20)
    y = y0 + 46
    for line in wrap(draw, story["label"], lf, tw)[:2]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 24


def footer(draw: ImageDraw.ImageDraw) -> None:
    draw.line((MARGIN, 976, RIGHT, 976), fill=INK, width=1)
    f = font(SANS, 17)
    draw.text((SIZE // 2, 986),
              "6 Desember 2026 — berita 5–6 Des",
              font=f, fill=FAINT, anchor="ma")


def apply_paper_grain(img: Image.Image) -> Image.Image:
    """A whisper of paper grain over the finished page.

    Twenty-six hundred two-pixel flecks, half a shade darker and half a
    shade lighter than the paper, scattered by a fixed-seed generator.
    The effect reads as newsprint fibre at full size and vanishes at
    thumbnail size; the fixed seed keeps the output deterministic.
    """
    rng = random.Random(GRAIN_SEED)
    overlay = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    fleck = ImageDraw.Draw(overlay)
    for _ in range(2600):
        x = rng.randint(0, SIZE - 2)
        y = rng.randint(0, SIZE - 2)
        tone = rng.choice(((90, 84, 70), (255, 252, 244)))
        fleck.rectangle((x, y, x + 1, y + 1), fill=tone + (9,))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def section_rules(draw: ImageDraw.ImageDraw, gap_y: int) -> None:
    """A hairline double rule across the gap between two sections.

    The dark line carries the break; the faint line a breath below it
    keeps the rule from reading as another box edge. Classic newspaper
    furniture for a crowded front page.
    """
    draw.line((MARGIN, gap_y, RIGHT, gap_y), fill=INK, width=1)
    draw.line((MARGIN, gap_y + 3, RIGHT, gap_y + 3), fill=FAINT, width=1)


def issue_line(draw: ImageDraw.ImageDraw) -> None:
    """The issue line, centred on the masthead's top row.

    Volume and issue numbers are the paper's own running count, kept
    consistent with the footer; they name no real-world edition.
    """
    f = font(SANS_BOLD, 18)
    draw.text((SIZE // 2, 32), "VOL. II — No. 341", font=f, fill=INK, anchor="ma")


def render(data: dict) -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE), PAPER)
    draw = ImageDraw.Draw(img)
    masthead(draw, data["paper"], data["date_line"])
    stories = {s["slot"]: s for s in data["stories"] if s["slot"] != "grid"}
    grid = [s for s in data["stories"] if s["slot"] == "grid"]
    lead_panel(draw, stories["lead"])
    section_rules(draw, 466)
    positions = [(MARGIN, 474), (522, 474), (MARGIN, 672), (522, 672)]
    for story, (gx, gy) in zip(grid, positions):
        grid_panel(draw, story, gx, gy)
    section_rules(draw, 860)
    sport_strip(draw, stories["strip"])
    footer(draw)
    return apply_paper_grain(img)


def main(argv=None) -> None:
    args = parse_args(argv)
    data = json.loads((HERE / args.stories).read_text(encoding="utf-8"))
    img = render(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    if not validate(img, png_bytes):
        raise SystemExit(1)
    if args.check_only:
        print(f"check-only: {len(png_bytes)} bytes, sha256 "
              f"{hashlib.sha256(png_bytes).hexdigest()}")
        return
    out = HERE / args.out
    out.write_bytes(png_bytes)
    print(f"{out.name}: {len(png_bytes)} bytes, "
          f"sha256 {hashlib.sha256(png_bytes).hexdigest()}")


if __name__ == "__main__":
    main()
