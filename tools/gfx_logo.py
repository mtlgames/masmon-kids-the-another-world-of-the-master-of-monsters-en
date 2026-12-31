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


SMALL_GLYPHS = {
    "M": [
        "11000011",
        "11100111",
        "11111111",
        "11011011",
        "11011011",
        "11000011",
        "11000011",
        "11000011",
        "11000011",
        "11000011",
        "11000011",
        "11000011",
        "11000011",
    ],
    "A": [
        "0011100",
        "0111110",
        "1110111",
        "1100011",
        "1100011",
        "1100011",
        "1111111",
        "1111111",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
    ],
    "S": [
        "0111110",
        "1111111",
        "1100011",
        "1100000",
        "1110000",
        "0111100",
        "0011110",
        "0000111",
        "0000011",
        "1100011",
        "1100011",
        "1111111",
        "0111110",
    ],
    "O": [
        "0111110",
        "1111111",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
        "1111111",
        "0111110",
    ],
    "N": [
        "1100011",
        "1110011",
        "1110011",
        "1111011",
        "1111011",
        "1101111",
        "1101111",
        "1100111",
        "1100111",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
    ],
}


def small(idx, rect, palette, clear, logo_rgb, changed, keep):
    """Draw pixel-crisp MASMON over idx[rect] (replaces blurred downsampling that merged M/N into H)."""
    x, y, w, h = rect
    bx, by, bw, bh = keep
    pick = lambda a, how: np.asarray(Image.fromarray(a).crop((bx, by, bx + bw, by + bh)).resize((w, h), how))
    where = pick((changed * 255).astype(np.uint8), Image.Resampling.BOX) > 60
    area = idx[y:y + h, x:x + w]
    where &= area != 0
    allowed = [i for i in range(1, len(palette)) if not clear[i]]
    # Clear old katakana inside the plate to dark plate interior
    dark = int(nearest(np.array([[16, 16, 20]]), palette, allowed)[0])
    area[where] = dark

    # Render crisp pixel-art MASMON matching KIDS' red-to-yellow gradient and dark outline
    fill = np.zeros((h, w), bool)
    row_level = np.zeros((h, w), float)
    cx = 9
    for idx_ch, ch in enumerate(LETTERS):
        g = SMALL_GLYPHS[ch]
        gh, gw = len(g), len(g[0])
        # Slight upward slant from left (y=7) to right (y=5) matching the plate baseline
        cy = 7 - (idx_ch * 2) // 5
        for ry, line in enumerate(g):
            for rx, bit in enumerate(line):
                if bit == "1":
                    py, px = cy + ry, cx + rx
                    if 0 <= py < h and 0 <= px < w:
                        fill[py, px] = True
                        row_level[py, px] = ry / max(1, gh - 1)
        cx += gw + 1

    outline = shift_or(fill, [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]) & ~fill
    # Sample KIDS' own vertical flame gradient from the right half of logo_rgb (red -> orange -> cream-yellow)
    grad = np.array([
        (218, 28, 12),
        (232, 64, 16),
        (244, 112, 24),
        (252, 164, 48),
        (255, 212, 96),
        (255, 244, 172),
    ], dtype=float)
    edge_idx = int(nearest(np.array([[20, 16, 16]]), palette, allowed)[0])
    area[outline & (area != 0)] = edge_idx
    ys, xs = np.where(fill)
    t = row_level[ys, xs] * (len(grad) - 1)
    lo = np.floor(t).astype(int)
    hi = np.minimum(lo + 1, len(grad) - 1)
    frac = (t - lo)[:, None]
    rgb = grad[lo] * (1 - frac) + grad[hi] * frac
    area[ys, xs] = nearest(rgb.round(), palette, allowed)
