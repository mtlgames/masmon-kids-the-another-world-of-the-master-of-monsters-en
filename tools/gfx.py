"""English text drawn into the game's TIM images, from the tables under gfx/.

    python -X utf8 tools/gfx.py check                   every table draws and fits; exit 1 with the rows that don't
    python -X utf8 tools/gfx.py show SHEET [--jp] [--clut 0 1] [--zoom 3] [--crop x,y,w,h] --out FILE.png

SHEET is a name in SHEETS, card00..card35, prep00..prep32 or roster00..roster33.
gfx/labels.tsv    sheet, x,y,w,h, style, English ('|' breaks a line)    one row per Japanese label
gfx/cards.tsv     card, title, up to 3 clear conditions                  mission cards: art and layout record
gfx/rosters.tsv   sheet, column, row, Japanese name                      monster lists; English from glossary.md
gfx/survey.tsv    sheet, x,y,w,h, Japanese     every Japanese text the survey found, to prove the tables above miss none
                  FILE@offset, -, Japanese, reason                       an image kept as it is
gfx/contacts.tsv  sheet, x,y,w,h, what         label rects whose original text touches other art, checked by eye
gfx/erased.tsv    sheet, x,y,w,h, why          the only label rects that may have no English
The build calls install(tree).
"""
import argparse
import csv
import json
import re
import struct
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gfx_logo
import latin
import rectcover
import tim
from disc import ROOT

GFX = ROOT / "gfx"
SANS = "LiberationSans-Regular.ttf"
SHEETS = {  # name: every (file, offset) that holds this image
    "pause": [("OTH.BIN", 0x3000)],
    "hud": [("OTH.BIN", 0xB800), ("SEL.BIN", 0x1BE800)],
    "titlemenu": [("SEL.BIN", 0x1BB000)],
    "savebox": [("SEL.BIN", 0x1DA000)],
    "select": [("SEL.BIN", 0x34800)],
    "masters": [("SEL.BIN", 0x3D000)],
    "prep": [("PRE.BIN", 0x190800)],
    "shop": [("PRE.BIN", 0x1B5000)],
    "book": [("PRE.BIN", 0x1C6000)],
    "talk1": [("PRE.BIN", 0x1CE800)],
    "talk2": [("PRE.BIN", 0x1D7000)],
    "news": [("EVE.BIN", 0xB9B800)],
    "quake": [("MAG.BIN", 0x4C000)],
    "credits1": [("END21.BIN", 0x8800)],
    "credits2": [("END21.BIN", 0x11000)],
    "credits3": [("END21.BIN", 0x19800)],
    "banner": [("MAP.BIN", 0x320800)],
    "station": [("MAP.BIN", 0x2C9000)],
    "park": [("MAP.BIN", 0x43800)],
    "safety": [("MAP.BIN", 0x35A000), ("MAP.BIN", 0x387000)],
    "slow": [("MAP.BIN", 0x3D0000)],
    "sale": [("MAP.BIN", 0x473800)],
    "logo": [("SEL.BIN", 0x1A0000)],
    "prepframe": [("PRE.BIN", 0x188000)],
}
SHEETS |= {f"card{i:02}": [("MISTAI.BIN", i * 0x8800)] for i in range(36)}
SHEETS |= {f"prep{i:02}": [("PRE.BIN", 0x6F800 + i * 0x8800)] for i in range(33)}
SHEETS |= {f"roster{i:02}": [("SEL.BIN", 0x4E000 + i * 0x8800)] for i in range(34)}

# ink: palette index, or one index per 1/n of the capitals' height (a vertical gradient). bg: index, or one per row.
# tile, in place of bg: repeat the rect's first n columns, for a textured wall.
# outline: index of a 1px edge; drop: the edge is 2px at the lower right; shadow: index of a 1px drop shadow;
# smooth: anti-alias over black in the colours of that palette row.
STYLES = {
    "lit": dict(font="rows", ink=9, shadow=8, bg=2),
    "lit4": dict(font="small", ink=9, shadow=8, bg=2),
    "dim": dict(font="rows", ink=11, shadow=8, bg=3),
    "dim4": dict(font="small", ink=11, shadow=8, bg=3),
    "white": dict(font="rows", ink=15, shadow=11, bg=0, align="l"),
    "white4": dict(font="small", ink=15, shadow=11, bg=0, align="l"),
    "badge": dict(font="small", ink=15, outline=11, bg=12),
    "box": dict(font="rows", ink=15, shadow=8, bg=0),
    "menu": dict(font="LiberationSans-Bold.ttf", size=12, ink=(1, 2, 3, 4, 5, 6, 7, 8, 9), outline=15, bg=0,
                 align="l"),
    "menuc1": dict(font="LiberationSans-Bold.ttf", size=12, ink=(1, 2, 3, 4, 5, 6, 7, 8, 9), outline=15, bg=0),
    "gold": dict(font="LilitaOne-Regular.ttf", size=21, ink=(1, 1, 1, 2, 2, 3, 3, 4, 5), outline=12, drop=12, bg=0,
                 align="l"),
    "blue": dict(font="LilitaOne-Regular.ttf", size=21, ink=(14, 6, 6, 7, 7, 8, 8, 9, 9, 10), outline=12, drop=12,
                 bg=0, align="l"),
    "name": dict(font="rows", ink=15, bg=0, align="l"),
    "talk": dict(font="rows", ink=1, bg=0, align="l"),
    "talkc": dict(font="rows", ink=1, bg=0),
    "news": dict(font=SANS, size=12, ink=15, bg=7, align="l", leading=14),
    "quake": dict(font=SANS, size=12, ink=13, bg=0, align="l"),
    "quakec": dict(font=SANS, size=12, ink=13, bg=0),
    "plate": dict(font="rows", ink=(15, 15, 15, 7, 7, 8, 8), outline=14, bg=(14, 9, 6, 9, 6, 5, 6, 5, 14)),
    "plate4": dict(font="small", ink=(15, 15, 15, 7, 7, 8, 8), outline=14, bg=(14, 9, 6, 9, 6, 5, 6, 5, 14)),
    "plain1": dict(font="rows", ink=1, bg=0),
    "pop": dict(font="small", ink=(1, 1, 7, 7, 4, 6), outline=8, bg=0, align="l"),
    "times": dict(font="rows", ink=12, bg=1, align="l"),
    "menuc": dict(font="LiberationSans-Bold.ttf", size=12, ink=(1, 2, 3, 4, 5, 6, 7, 8, 9), outline=15, bg=0,
                  leading=16),
    "bluer": dict(font="LilitaOne-Regular.ttf", size=21, ink=(14, 6, 6, 7, 7, 8, 8, 9, 9, 10), outline=12, drop=12,
                  bg=0, align="r", pad_r=5),
    "header": dict(font="LiberationSans-BoldItalic.ttf", size=17, ink=1, bg=0, smooth=1),
    "credit": dict(font=SANS, size=15, ink=1, bg=2),
    "staff": dict(font=SANS, size=11, ink=1, bg=2),
    "role": dict(font="rows", ink=1, bg=2),
    "role4": dict(font="small", ink=1, bg=2),
    "banner": dict(font="LiberationSans-Bold.ttf", size=13, ink=(11, 14, 4), bg=(3,) * 3 + (2,) * 10 + (1,) * 10),
    "station": dict(font="LiberationSans-Bold.ttf", size=16, ink=(1, 1, 2, 2, 2, 4, 4, 0), outline=14, drop=13,
                    bg=(9, 9, 9, 10, 9, 10, 9, 10, 7, 10, 7, 10, 7, 7, 7, 7, 5, 7, 5, 7, 5, 5, 5, 8, 5, 8, 5, 8, 8, 8)),
    "goal": dict(font=SANS, size=13, ink=15, bg=0, leading=16, y_off=-1),
    "smoke": dict(font="small", ink=0, bg=(11, 11, 11, 11, 13, 13, 7, 7, 7, 7, 5, 5, 9, 9), leading=7),
    "plaque": dict(font="small", ink=0, bg=(7,) * 5 + (12,) * 4),
    "entry": dict(font="small", ink=15, bg=3),
    "park": dict(font="rows", ink=15, bg=14, leading=8),
    "shutter": dict(font="LiberationSans-Bold.ttf", size=15, ink=1, shadow=3, tile=16),
    "fence": dict(font="rows", ink=0, bg=11),
    "slow": dict(font="LiberationSans-Bold.ttf", size=17, ink=0, outline=3, bg=6),
    "sale": dict(font="LiberationSans-Bold.ttf", size=13, ink=0, shadow=2, tile=2, leading=12),
    "deals": dict(font="LiberationSans-Bold.ttf", size=11, ink=0, shadow=2, tile=2, leading=10),
}


class Misfit(ValueError):
    pass


# --- text to 1-bit masks -------------------------------------------------------------------------

# In the HUD every letter must fit a 4px cell; painted labels have room for a legible M and W and a thin i.
SMALL_WIDE = {"M": "0HRLLHHH", "m": "000QLLLL", "W": "0HHHLLRH", "w": "000HLLLA", "i": "04044444", "N": "0IQQMMII"}


@lru_cache(None)
def _pixel_glyph(name, ch):
    if name == "small" and ch in SMALL_WIDE:
        text, base, bits = SMALL_WIDE[ch], 32, 5
    else:
        glyphs, base, bits = (latin.ROWS, 32, 5) if name == "rows" else (latin.SMALL, 8, 3)
        text = glyphs.split()[ord(ch) - 32]
    rows = [int(c, base) for c in text.ljust(11, "0")]
    g = np.array([[v >> (bits - 1 - i) & 1 for i in range(bits)] for v in rows], bool)
    ink = np.where(g.any(0))[0]
    return g[:, ink[0]:ink[-1] + 1] if len(ink) else np.zeros((11, 2), bool)


@lru_cache(None)
def _font(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / name), size)


def line_mask(text, font, size=0, xscale=1.0):
    """Ink of one line. Rows run from the font's top to its bottom, so lines of one style share a baseline."""
    if font in ("rows", "small"):
        parts = []
        for ch in text:
            parts += [_pixel_glyph(font, ch), np.zeros((11, 1), bool)]
        return np.concatenate(parts[:-1], 1)
    f = _font(font, size)
    asc, desc = f.getmetrics()
    im = Image.new("L", (int(f.getlength(text)) + 8, asc + desc))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((3, 0), text, font=f, fill=255)
    if xscale != 1.0:
        im = im.resize((max(1, round(im.width * xscale)), im.height), Image.Resampling.BOX)
    m = np.asarray(im) > 127
    cols = np.where(m.any(0))[0]
    return m[:, cols[0]:cols[-1] + 1]


def cap_rows(font, size=0):
    """First and last+1 row of a capital letter: what gets centred, so 'p' doesn't push a label up."""
    rows = np.where(line_mask("H", font, size).any(1))[0]
    return rows[0], rows[-1] + 1


def grow(m):
    p = np.pad(m, 1)
    out = p.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out |= np.roll(p, (dy, dx), (0, 1))
    return out[1:-1, 1:-1]


# --- one label ------------------------------------------------------------------------------------

def draw(idx, rect, style, text, palette=None):
    """Clear rect on the index plane and set text inside it. Misfit if any part would fall outside."""
    x, y, w, h = rect
    s = STYLES[style]
    font, size = s["font"], s.get("size", 0)
    area = idx[y:y + h, x:x + w]
    if area.shape != (h, w):
        raise Misfit("rect leaves the image")
    if "tile" in s:
        area[:] = np.tile(area[:, :s["tile"]], (1, w // s["tile"] + 1))[:, :w]
    else:
        area[:] = np.array(s["bg"])[:, None] if isinstance(s["bg"], tuple) else s["bg"]
    if not text:
        return
    if "smooth" in s:
        m = aa_mask(text, font, size)
        top, bottom = cap_rows(font, size)
        if m.shape[1] > w:
            raise Misfit(f"{text!r} is {m.shape[1]}px, room for {w}")
        shade(area, m, top, (s["ink"],), bottom - top, palette, (h - bottom + top) // 2 - top, 0)
        return
    lines = text.split("|")
    masks = [line_mask(t, font, size) for t in lines]
    edge = 1 if "outline" in s else 0
    right = max(1 if "shadow" in s else 0, edge + (1 if "drop" in s else 0)) + s.get("pad_r", 0)
    top, bottom = cap_rows(font, size)
    step = s.get("leading", masks[0].shape[0] + 1)
    first = (h - (bottom - top) - step * (len(lines) - 1) - right + edge) // 2 - top + s.get("y_off", 0)
    ink = np.zeros((h, w), bool)
    level = np.zeros((h, w), int)
    colors = s["ink"] if isinstance(s["ink"], tuple) else (s["ink"],)
    for n, m in enumerate(masks):
        free = w - m.shape[1] - edge - right
        if free < 0:
            raise Misfit(f"{lines[n]!r} is {m.shape[1] + edge + right}px, room for {w}")
        left = edge + {"l": 0, "c": free // 2, "r": free}[s.get("align", "c")]
        for r in np.where(m.any(1))[0]:
            at = first + n * step + r
            if not edge <= at < h - right:
                raise Misfit(f"{lines[n]!r} needs row {at} of {h}")
            ink[at, left:left + m.shape[1]] |= m[r]
            level[at] = colors[min(max(0, (r - top) * len(colors) // (bottom - top)), len(colors) - 1)]
    if "outline" in s:
        around = grow(ink)
        if "drop" in s:
            around[1:, 1:] |= around[:-1, :-1]
        area[around] = s["outline"]
    if "shadow" in s:
        behind = np.zeros_like(ink)
        behind[1:, 1:] = ink[:-1, :-1]
        area[behind] = s["shadow"]
    area[ink] = level[ink]


def table(name):
    with open(GFX / name, encoding="utf-8", newline="") as f:
        return [r for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r and not r[0].startswith("#")]


def blank(text):
    """Any of its lines holds no lettering."""
    return any(not line.strip() for line in text.split("|"))


def erased():
    """{(sheet, rect)} of the Japanese that goes without English, each with its reason."""
    return {(r[0], r[1]) for r in table("erased.tsv") if len(r) > 2 and r[2].strip()}


def labels(sheet, t, problems):
    for name, rect, style, text, *_ in table("labels.tsv"):
        if name != sheet:
            continue
        palette = t.rgb(STYLES[style]["smooth"])[0] if "smooth" in STYLES[style] else None
        x, y, w, h = place = tuple(map(int, rect.split(",")))
        if blank(text):
            if text or (sheet, rect) not in erased():
                problems.append(f"{sheet} {rect}: no English (gfx/erased.tsv lists the labels that need none, and why)")
            text = ""
        try:
            draw(t.idx, place, style, "")
            cleared = t.idx[y:y + h, x:x + w].copy()
            if text:
                draw(t.idx, place, style, text, palette)
                if (t.idx[y:y + h, x:x + w] == cleared).all():
                    problems.append(f"{sheet} {rect}: {text!r} leaves no lettering")
        except Misfit as e:
            problems.append(f"{sheet} {rect}: {e}")


# --- mission cards --------------------------------------------------------------------------------

EXE_BASE = 0x800E0000 - 0x800
CARD_POINTERS = 0x800E594C
TITLE = ("LiberationSans-BoldItalic.ttf", 23)
HEADER = ("LiberationSans-BoldItalic.ttf", 17)
# Target gold gradient RGBs from top to bottom of card title capitals (matched per-card against each card's palette,
# since MISTAI.BIN cards shuffle palette row 0 indices across sheets).
TITLE_RGB = (
    (255, 255, 255), (255, 246, 213), (255, 246, 213), (255, 246, 213), (255, 242, 190),
    (255, 238, 156), (255, 234, 140), (255, 230, 123), (255, 222, 106), (255, 222, 90),
    (255, 213, 60), (246, 206, 48), (238, 197, 41), (222, 184, 36),
)


def aa_mask(text, font, size, xscale=1.0):
    f = _font(font, size)
    asc, desc = f.getmetrics()
    scale = 4
    big = _font(font, size * scale)
    im = Image.new("L", (int(big.getlength(text)) + 16 * scale, (asc + desc) * scale))
    ImageDraw.Draw(im).text((6 * scale, 0), text, font=big, fill=255)
    im = im.resize((round(im.width / scale * xscale), asc + desc), Image.Resampling.BOX)
    m = np.asarray(im) / 255
    cols = np.where((m > 0.15).any(0))[0]
    return m[:, cols[0]:cols[-1] + 1]


def shade(area, m, top, inks, height, palette, y0, x0):
    """Anti-aliased gradient text over black, in the palette's nearest colours (inks = palette indices or RGB tuples)."""
    pal = palette.astype(float)
    for r in np.where((m > 0.15).any(1))[0]:
        spec = inks[min(max(0, (r - top) * len(inks) // height), len(inks) - 1)]
        base = np.array(spec, float) if isinstance(spec, tuple) else pal[spec]
        for c in np.where(m[r] > 0.15)[0]:
            d = ((pal[1:] - base * m[r, c]) ** 2).sum(1)
            area[y0 + r, x0 + c] = 1 + int(d.argmin())


def card(i, t, exe, problems):
    """Redraw card i and rewrite its layout record: title, conditions, 'or', sprites."""
    row = next(r for r in table("cards.tsv") if int(r[0]) == i)
    title, goals = row[1].split("|"), [g for g in row[2:] if g]
    at = struct.unpack_from("<I", exe, CARD_POINTERS + 4 * i - EXE_BASE)[0] - EXE_BASE
    if exe[at] != len(goals):
        problems.append(f"card{i:02}: {len(goals)} conditions, the game draws {exe[at]}")
        return
    if any(map(blank, [row[1], *goals])):
        problems.append(f"card{i:02}: a title or condition has no English")
        return
    idx = t.idx
    idx[24:200] = 0
    palette = t.rgb(0)[0]
    y = 24

    def place(record, width, height):
        if width > 256 or y + height > 200:
            problems.append(f"card{i:02}: {width}x{height} at row {y} leaves the sheet")
        exe[record + 2:record + 5] = bytes((y, min(width, 256) - 1, height - 1))

    masks = [aa_mask(s, *TITLE) for s in title]
    masks = [m if m.shape[1] <= 250 else aa_mask(s, *TITLE, 250 / m.shape[1]) for m, s in zip(masks, title)]
    top, bottom = cap_rows(*TITLE)
    width = max(m.shape[1] for m in masks) + 2
    for n, m in enumerate(masks):
        lead = (32 - (bottom - top)) // 2 - top
        shade(idx, m, top, TITLE_RGB, bottom - top, palette, y + n * 32 + lead, (width - m.shape[1]) // 2)
    place(at + 2, width, 32 * len(masks))
    y += 32 * len(masks)
    record = at + 8
    for text in goals:
        lines = text.split("|")
        size = max(line_mask(s, SANS, 13).shape[1] for s in lines) + 1
        height = 16 * len(lines)
        try:
            draw(idx, (0, y, min(size, 256), height), "goal", text)
        except Misfit as e:
            problems.append(f"card{i:02}: {e}")
        place(record, size, height)
        y += height
        record += 6
    if len(goals) > 1:
        draw(idx, (0, y, 16, 16), "goal", "or")
        place(record, 16, 16)


# --- monster lists ---------------------------------------------------------------------------------

@lru_cache(None)
def monsters():
    """Japanese to English names: the glossary's Monsters section. Later forms of a cell ("Lord / Load") are other
    meanings of the word, not names. The script's own monster table must agree."""
    section = (ROOT / "glossary.md").read_text(encoding="utf-8").split("\n## Monsters\n")[1].split("\n## ")[0]
    rows = [[c.strip() for c in r.split("|")[1:3]] for r in section.splitlines() if r.startswith("| ")]
    names = {jp: en.split(" / ")[0] for jp, en in rows}
    for e in json.loads((ROOT / "script/data_monsters.json").read_text(encoding="utf-8"))["entries"]:
        jp, en = (e[k].removesuffix("{end}") for k in ("jp", "en"))
        if names.get(jp, en) != en:
            raise SystemExit(f"{jp}: glossary {names[jp]!r}, script {en!r}")
    return names


def roster(sheet, idx, problems):
    kind = sheet[:-2]
    for where, column, row, jp in table("rosters.tsv"):
        if where != sheet:
            continue
        name = monsters().get(jp)
        if not name:
            problems.append(f"{sheet}: no English for {jp}")
            continue
        c, r = int(column), int(row)
        x, y, width = c * 64 if kind == "prep" else 160, 16 * r, 64
        bg = int(np.bincount(idx.ravel()).argmax()) if kind == "prep" else 0
        cell = idx[y:y + 16, x:x + width]
        used = np.bincount(cell[cell != bg], minlength=16)
        if (used > 4).sum() != 1:  # a name is one colour; prep17 has a stray dot in another
            problems.append(f"{sheet} {c},{r}: expected one ink, found {used.nonzero()[0]}")
            continue
        for font in ("rows", "small"):
            m = line_mask(name, font)
            if m.shape[1] <= width - 1:
                break
        else:
            problems.append(f"{sheet}: {name!r} is {m.shape[1]}px, room for {width - 1}")
            continue
        cell[:] = bg
        cell[3:14, 0:m.shape[1]][m] = used.argmax()


# --- battle menu plates ----------------------------------------------------------------------------

PLATE = STYLES["plate"]["bg"]  # colour of each of the nine striped rows


def plates(idx):
    """Take every stroke of セーブ, ロード and メモリーカード off the four plates, frame rows included; the slot
    numbers (colours 11 and 13, 10 and 12, with their outline) stay."""
    for top in (0, 16, 32, 48):
        area = idx[top + 1:top + 14, 1:61]
        clean = np.empty_like(area)
        clean[0], clean[1], clean[11], clean[12] = 2, 4, 3, 1
        clean[2:11] = np.array(PLATE)[:, None]
        clean[2:11, 2] = clean[2:11, 58] = 14
        clean[2:11, 59] = 3
        clean[2:12, 1] = 4
        clean[1:12, 0] = 2
        clean[0, 0], clean[12, 0] = 1, 15
        number = np.isin(area, (10, 11, 12, 13))
        area[:] = np.where(grow(number) if number.any() else False, area, clean)


# --- what the survey found ------------------------------------------------------------------------

def plain(text):
    """Japanese letters only: the survey and the label tables differ in brackets, marks and widths."""
    return "".join(c for c in unicodedata.normalize("NFKC", text) if "ぁ" <= c <= "ヺ" or c == "ー" or "一" <= c <= "鿿")


def surveyed():
    """{(file, offset): [Japanese strings]} for every image docs/re/graphics.md lists by its own offset."""
    out, section = {}, ""
    for line in (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line
        code = re.findall(r"`([^`]+)`", line)
        name = next((c for c in code if re.match(r"\w+\.BIN", c)), None)
        if not name and "END21.BIN" in section and line.startswith("| `"):
            name = "END21.BIN"
        if not name or section[3:5] not in ("1.", "2.", "5.", "6.") or not line.startswith(("| `", "- `")):
            continue
        offset = next((int(c, 16) for c in code if re.fullmatch(r"0x[0-9A-Fa-f]+", c)), None)
        if offset is not None:
            out[name.split("[")[0], offset] = [p for c in code if (p := plain(c))]
    return out


def left_over(old, new, rect):
    """Share of the original lettering in rect that still shows the same colour. Taken for the colour that changed most:
    English and Japanese on a small badge share much of their outline."""
    x, y, w, h = rect
    a, b = old[y:y + h, x:x + w], new[y:y + h, x:x + w]
    count = np.bincount(a.ravel())
    count[count.argmax()] = 0
    colors = np.where(count > count.sum() / 10)[0]
    return min(((a == b)[a == c].mean() for c in colors), default=0.0)


def coverage(sheets, problems):
    """Every Japanese text the survey lists is gone from the English images. sheets: {name: (original, English) index
    planes}. gfx/survey.tsv holds the survey's own rects, so a label missing from the drawing tables shows up here."""
    rows, kept = {}, set()
    for sheet, rect, jp, *why in table("survey.tsv"):
        if sheet in SHEETS:
            rows.setdefault(sheet, []).append((tuple(map(int, rect.split(","))), jp))
        elif why and why[0]:
            name, offset = sheet.split("@")
            kept.add((name, int(offset, 16)))
        else:
            problems.append(f"survey.tsv: {sheet} is no sheet and gives no reason to keep it")
    where = {place: sheet for sheet, places in SHEETS.items() for place in places}
    for place, texts in surveyed().items():
        sheet = where.get(place)
        if place in kept or not texts or sheet in ("logo", "prepframe"):
            continue
        if sheet not in rows:
            problems.append(f"{place[0]} {place[1]:#x}: surveyed, but in neither survey.tsv nor the drawing tables")
            continue
        listed = [plain(jp) for _, jp in rows[sheet]]
        problems += [f"{sheet}: surveyed {t} is missing from survey.tsv" for t in texts
                     if t not in "".join(listed) and not any(t in s for s in listed)]
    for sheet, (old, new) in sheets.items():
        areas = [(rect, jp) for rect, jp in rows.get(sheet, [])]
        kind = sheet[:-2]
        if kind == "roster" and sheet not in rows:  # names sit right of the L/N/C badge, one per 16 rows
            areas = [((160, y, 64, 16), f"row {y // 16}") for y in range(0, 256, 16) if (old[y:y + 16, 160:224] == 15).any()]
        elif kind == "prep":  # more than a stray dot (prep23 has one)
            areas = [((x, y, 64, 16), f"cell {x // 64},{y // 16}") for y in range(0, 256, 16) for x in range(0, 256, 64)
                     if (cell := old[y:y + 16, x:x + 64]).size - np.bincount(cell.ravel()).max() > 4]
        elif kind == "card":
            areas = [((0, y, 256, 16), f"row {y}") for y in range(24, 200, 16)] + [((141, 2, 100, 21), "header")]
        elif sheet in ("logo", "prepframe"):
            areas = [((0, 0, old.shape[1], old.shape[0]), "logo")] if (old == new).all() else []
        elif not areas:
            problems.append(f"{sheet}: not in survey.tsv")
        for rect, jp in areas:
            if (share := left_over(old, new, rect)) > 0.6:
                problems.append(f"{sheet} {rect}: {share:.0%} of the original {jp} is still there")


def lettered(problems):
    """Every surveyed text has an English label over it or a line in gfx/erased.tsv: a neighbour's clear rect can wipe a
    text whose own row is missing, and coverage() only sees that the Japanese went."""
    def over(a, b):
        (x, y, w, h), (x2, y2, w2, h2) = (map(int, r.split(",")) for r in (a, b))
        return x < x2 + w2 and x2 < x + w and y < y2 + h2 and y2 < y + h

    rows, gone, drawn = table("labels.tsv"), erased(), {}
    for sheet, rect, _, text, *_ in rows:
        if not blank(text):
            drawn.setdefault(sheet, []).append(rect)
    x, y, w, h = SMALL_LOGO
    drawn["hud"].append(f"{x + 128},{y - 128},{w},{h}")  # logo() draws it
    for sheet, rect, jp, *_ in table("survey.tsv"):
        if sheet in SHEETS and not any(over(rect, r) for r in [*drawn.get(sheet, []), *(r for s, r in gone if s == sheet)]):
            problems.append(f"{sheet} {rect}: no English label stands in for {jp}")
    problems += [f"erased.tsv: {s} {r}: labels.tsv has no blank row there"
                 for s, r in sorted(gone - {(r[0], r[1]) for r in rows if not r[3]})]


def edges(sheet, old, problems):
    """Original strokes that start inside a label's rect and run out of it would stay as stray pixels. Beside a button's
    frame the rect's ink joins the frame, so there only the lettering's own colours are followed. gfx/contacts.tsv lists
    what is left: text that touches a neighbour of the same colour, each checked by eye."""
    known = {(s, r) for s, r, *_ in table("contacts.tsv")}
    for name, rect, style, *_ in table("labels.tsv"):
        if name != sheet or (name, rect) in known or sheet == "hud" and style.startswith("plate"):  # plates() clears those
            continue
        x, y, w, h = map(int, rect.split(","))
        run = rectcover.spill(old.tolist(), (x, y, w, h))
        if run[4]:
            s = STYLES[style]
            colors = {*np.ravel(s["ink"]), s.get("shadow", s.get("outline"))} - {None}
            run = rectcover.spill(np.isin(old, list(colors)).tolist(), (x, y, w, h))
        if any(run[:4]):
            problems.append(f"{sheet} {rect}: the original runs past it: left {run[0]}, right {run[1]}, top {run[2]}, "
                            f"bottom {run[3]}{', joining other art' if run[4] else ''}")


# --- whole build -----------------------------------------------------------------------------------

SMALL_LOGO = (17, 224, 110, 31)  # in PRE.BIN's prep frame; the HUD atlas holds the same pixels 128 right, 128 up


@lru_cache(None)
def logo(read):
    """English planes of the title logo and the prep frame, and where the prep frame changed."""
    title = tim.Tim(read("SEL.BIN"), SHEETS["logo"][0][1])
    colors, clear = title.rgb(0)
    plane, changed = gfx_logo.big(title.idx, colors, clear)
    frame = tim.Tim(read("PRE.BIN"), SHEETS["prepframe"][0][1])
    before = frame.idx.copy()
    gfx_logo.small(frame.idx, SMALL_LOGO, *frame.rgb(1), colors[plane], changed, (20, 1, 283, 96))
    return plane, frame.idx, before != frame.idx


def render(sheet, read, exe, problems):
    """English index plane of one sheet. `read(name)` gives the original bytes of a disc file."""
    name, offset = SHEETS[sheet][0]
    t = tim.Tim(read(name), offset)
    if sheet == "logo":
        t.idx = logo(read)[0]
        return t
    if sheet == "prepframe":
        t.idx = logo(read)[1]
        return t
    if sheet == "hud":
        _, frame, changed = logo(read)
        ys, xs = np.where(changed)
        t.idx[ys - 128, xs + 128] = frame[ys, xs]
        # ターン is scribbled over the left end of the turn plate: rebuild that end from the clean right one
        plate = t.idx[64:77]
        plate[:, :4] = 0
        plate[:, 4:16] = plate[:, 48:60][:, ::-1]
        plate[:, 16:24] = plate[:, 15:16]
        plates(t.idx)
    if sheet.startswith("card"):
        labels("card", t, problems)
        card(int(sheet[-2:]), t, exe, problems)
    elif sheet[:-2] in ("prep", "roster"):
        roster(sheet, t.idx, problems)
        labels(sheet, t, problems)
    else:
        labels(sheet, t, problems)
    return t


def install(tree):
    """Write every sheet and the card layout records into an extracted disc tree."""
    problems, files = [], {}
    tree = Path(tree)
    read = lru_cache(None)(lambda name: (tree / name).read_bytes())
    exe = bytearray(read("SLPS_014.26"))
    for sheet, places in SHEETS.items():
        t = render(sheet, read, exe, problems)
        for name, offset in places:  # every copy of a sheet is the same image
            data = files.setdefault(name, bytearray(read(name)))
            spot = tim.Tim(read(name), offset)
            data[spot.pixels:spot.pixels + spot.size] = t.pack()
    if problems:
        raise SystemExit("\n".join(problems))
    for name, data in files.items():
        (tree / name).write_bytes(data)
    (tree / "SLPS_014.26").write_bytes(exe)


def check():
    """Problems in the drawing tables, their rects and the survey's coverage."""
    original = lru_cache(None)(lambda name: (tim.FILES / name).read_bytes())
    exe, problems, sheets = bytearray(original("SLPS_014.26")), [], {}
    for sheet, places in SHEETS.items():
        first = tim.Tim(original(places[0][0]), places[0][1])
        for name, offset in places[1:]:
            if tim.Tim(original(name), offset).pack() != first.pack():
                problems.append(f"{sheet}: {name} {offset:#x} is not a copy of the first")
        sheets[sheet] = first.idx, render(sheet, original, exe, problems).idx
        edges(sheet, first.idx, problems)
    coverage(sheets, problems)
    lettered(problems)
    return problems


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    show = sub.add_parser("show")
    show.add_argument("sheet", nargs="+")
    show.add_argument("--jp", action="store_true", help="original beside the English")
    show.add_argument("--clut", type=int, nargs="+", default=[0])
    show.add_argument("--zoom", type=int, default=3)
    show.add_argument("--crop")
    show.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    original = lru_cache(None)(lambda name: (tim.FILES / name).read_bytes())
    exe = bytearray(original("SLPS_014.26"))
    problems = []
    if a.command == "check":
        problems = check()
        print("\n".join(problems) or f"{len(SHEETS)} sheets, 0 problems")
        sys.exit(bool(problems))
    tiles = []
    for sheet in a.sheet:
        name, offset = SHEETS[sheet][0]
        data = original(name)
        english = render(sheet, original, exe, problems)
        for c in a.clut:
            if a.jp:
                tiles.append(tim.Tim(data, offset).image(c))
            tiles.append(english.image(c))
    if a.crop:
        x, y, w, h = map(int, a.crop.split(","))
        tiles = [t.crop((x, y, x + w, y + h)) for t in tiles]
    sheet = Image.new("RGB", (sum(t.width + 4 for t in tiles), max(t.height for t in tiles)), "white")
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.width + 4
    a.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.resize((sheet.width * a.zoom, sheet.height * a.zoom), 0).save(a.out)
    print("\n".join(problems) or a.out)


if __name__ == "__main__":
    main()
