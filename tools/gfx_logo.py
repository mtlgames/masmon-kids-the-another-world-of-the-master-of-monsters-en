"""The title logo and its two small copies: マスモン becomes MASMON, KIDS and the plate stay as drawn.

`big` redraws SEL.BIN's 320x100 logo. `small` puts a reduced copy of the new letters over a small logo.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from disc import ROOT

LETTERS = ("M", "A", "S", "M", "O", "N")
LEFT, RIGHT, TOP = 36, 173, 17          # room between the plate's left curve and the K
BOTTOM = (79, 66)                      # left and right end of the slanted baseline
SLANT = 27                              # how far the plate's left wall leans in over the letters' height
SCALE = 6


def shift_or(mask, steps):
    out = mask.copy()
    for dy, dx in steps:
        out |= np.roll(mask, (dy, dx), (0, 1))
    return out


def disc_steps(r):
    return [(y, x) for y in range(-r, r + 1) for x in range(-r, r + 1) if y * y + x * x <= r * r + 1]


def fill_holes(mask):
    """Everything a flood from the border can't reach."""
    im = Image.fromarray((~np.pad(mask, 1)).astype(np.uint8) * 255).copy()  # fromarray's image is read-only
    ImageDraw.floodfill(im, (0, 0), 128)
    return (np.asarray(im) != 128)[1:-1, 1:-1]


def old_letters(rgb):
    """Pixels of the four katakana: the gold-edged area left of the K, plus their soft edge."""
    r, b = rgb[..., 0].astype(int), rgb[..., 2].astype(int)
    warm = r - b > 40
    warm[:, 174:] = False
    mask = shift_or(fill_holes(warm), disc_steps(1))
    mask[:, 174:] = False
    return mask


def letters(width, height):
    """MASMON at SCALE times the size, each letter squeezed to its share of the room inside the plate."""
    font = ImageFont.truetype(str(ROOT / "fonts/Anton-Regular.ttf"), 60 * SCALE)
    share = np.array([1.2, 1.0, 0.95, 1.2, 1.0, 1.02])
    edges = np.concatenate([[0], np.cumsum(share)]) / share.sum()
    flat_w, flat_h, gap = 1200, 600, 14
    flat = Image.new("L", (flat_w, flat_h))  # the word on a rectangle, then warped to the plate's shape
    for ch, u0, u1 in zip(LETTERS, edges, edges[1:]):
        x0, x1 = round(u0 * flat_w) + gap, round(u1 * flat_w) - gap
        box = font.getbbox(ch)
        glyph = Image.new("L", (box[2] - box[0], box[3] - box[1]))
        ImageDraw.Draw(glyph).text((-box[0], -box[1]), ch, font=font, fill=255)
        flat.paste(glyph.resize((x1 - x0, flat_h), Image.Resampling.LANCZOS), (x0, 0))
    y, x = np.mgrid[0:height * SCALE, 0:width * SCALE] / SCALE
    left = LEFT + SLANT * (y - TOP) / (BOTTOM[0] - TOP)
    u = (x - left) / (RIGHT - left)
    v = (y - TOP) / (np.interp(x, (LEFT, RIGHT), BOTTOM) - TOP)
    inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
    out = np.zeros(x.shape, np.uint8)
    out[inside] = np.asarray(flat)[(v[inside] * flat_h).astype(int), (u[inside] * flat_w).astype(int)]
    return out


def nearest(rgb, palette, allowed):
    """Index of the nearest allowed palette colour for each row of an (n, 3) array."""
    pal = palette[allowed].astype(int)
    d = ((rgb[:, None].astype(int) - pal[None]) ** 2 * np.array([2, 4, 3])).sum(2)
    return np.asarray(allowed)[d.argmin(1)]


def big(idx, palette, clear):
    rgb = palette[idx].copy()
    mask = old_letters(rgb)
    height, width = idx.shape
    # colours per row from the stem of the original K, stretched over the new letters' height
    stem = rgb[20:62, 180:185].mean(1)
    rgb[mask] = (6, 6, 8)
    hi = letters(width, height)
    small = lambda m: np.asarray(Image.fromarray(m).resize((width, height), Image.Resampling.BOX)) / 255
    solid = hi > 127
    gold = shift_or(solid, disc_steps(round(1.7 * SCALE)))
    fill, edge = small((solid * 255).astype(np.uint8)), small((gold * 255).astype(np.uint8))
    out = rgb.astype(float)
    gold_rows = np.linspace((255, 176, 24), (214, 128, 0), height)[:, None]
    limit = np.zeros((height, width, 1))
    limit[:, :175] = 1
    a = edge[..., None] * limit
    out = out * (1 - a) + gold_rows * a
    baseline = np.interp(np.arange(width), (LEFT, RIGHT), BOTTOM)
    level = np.clip((np.arange(height)[:, None] - TOP) / (baseline[None] - TOP), 0, 1) * (len(stem) - 1)
    ink = stem[level.round().astype(int)]
    a = fill[..., None] * limit
    out = out * (1 - a) + ink * a
    changed = mask | (edge > 0.02) & (limit[..., 0] > 0)
    allowed = [i for i in range(len(palette)) if not clear[i]]
    new = idx.copy()
    new[changed] = nearest(out[changed].round(), palette, allowed)
    return new, changed


def small(idx, rect, palette, clear, logo_rgb, changed, keep):
    """Reduce the new logo over idx[rect]. `keep` maps the big logo's own box onto rect."""
    x, y, w, h = rect
    bx, by, bw, bh = keep
    pick = lambda a, how: np.asarray(Image.fromarray(a).crop((bx, by, bx + bw, by + bh)).resize((w, h), how))
    rgb = pick(logo_rgb, Image.Resampling.BOX)
    where = pick((changed * 255).astype(np.uint8), Image.Resampling.BOX) > 60
    area = idx[y:y + h, x:x + w]
    where &= area != 0
    allowed = [i for i in range(1, len(palette)) if not clear[i]]
    area[where] = nearest(rgb[where], palette, allowed)
