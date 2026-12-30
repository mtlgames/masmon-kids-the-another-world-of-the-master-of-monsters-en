"""PlayStation TIM images inside the game's BIN archives: index planes in, index planes out.

    python -X utf8 tools/tim.py show SEL.BIN 0x4E000 --clut 0 --zoom 2 --out work/gfx/view.png [--crop x,y,w,h]
"""
import argparse
import struct
from pathlib import Path

import numpy as np
from PIL import Image

import disc

FILES = disc.ROOT / "work/disc"


class Tim:
    """A 4bpp or 8bpp TIM at a byte offset. `idx` is a height x width array of palette indices."""

    def __init__(self, data, offset=0):
        magic, flags = struct.unpack_from("<II", data, offset)
        if magic != 0x10 or flags not in (8, 9):
            raise ValueError(f"no 4/8bpp TIM with a palette at {offset:#x}")
        self.bpp = 4 if flags == 8 else 8
        pos = offset + 8
        size, _, _, self.colors, rows = struct.unpack_from("<IHHHH", data, pos)
        raw = np.frombuffer(data, "<u2", self.colors * rows, pos + 12)
        self.cluts = raw.reshape(rows, self.colors)
        pos += size
        _, self.x, self.y, words, height = struct.unpack_from("<IHHHH", data, pos)
        self.pixels = pos + 12  # absolute offset of the pixel bytes
        self.size = words * 2 * height
        raw = np.frombuffer(data, np.uint8, self.size, self.pixels)
        if self.bpp == 4:
            raw = np.stack([raw & 15, raw >> 4], 1).reshape(-1)
        self.idx = raw.reshape(height, -1).copy()

    def pack(self, idx=None):
        idx = self.idx if idx is None else idx
        if idx.shape != self.idx.shape or idx.max() >= 1 << self.bpp:
            raise ValueError("image changed size or colour depth")
        flat = idx.astype(np.uint8).reshape(-1)
        return (flat if self.bpp == 8 else flat[::2] | flat[1::2] << 4).tobytes()

    def rgb(self, clut=0):
        """Palette row as (n, 3) 8-bit colours, plus which entries are fully transparent."""
        c = self.cluts[clut].astype(int)
        return np.stack([(c >> s & 31) * 255 // 31 for s in (0, 5, 10)], 1).astype(np.uint8), c == 0

    def image(self, clut=0, idx=None, backdrop=(70, 0, 90)):
        colors, clear = self.rgb(clut)
        colors = colors.copy()
        colors[clear] = backdrop
        full = np.zeros((1 << self.bpp, 3), np.uint8)
        full[:len(colors)] = colors
        return Image.fromarray(full[self.idx if idx is None else idx])


def load(name, offset):
    return Tim((FILES / name).read_bytes(), offset)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["show"])
    p.add_argument("file")
    p.add_argument("offset", type=lambda s: int(s, 0), nargs="+")
    p.add_argument("--clut", type=int, nargs="+", default=[0], help="several draw side by side")
    p.add_argument("--crop")
    p.add_argument("--zoom", type=int, default=2)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    tiles = [load(a.file, o).image(c) for o in a.offset for c in a.clut]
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


if __name__ == "__main__":
    main()
