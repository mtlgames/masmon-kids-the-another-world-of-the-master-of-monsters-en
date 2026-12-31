"""Phase 7: lint and tests, build the English disc, read every string back from it, allow no other change, boot it.

    python -X utf8 tools/check_build.py
"""
import json
import struct
import subprocess
import sys
from pathlib import Path

import build
import disc
import extract
import gfx
import insert
import latin
import tim

PY = [sys.executable, "-X", "utf8"]
EXE, PRE, COMD, CHR = extract.EXE, extract.PRE, extract.COMD, extract.CHR
BASE = extract.BASE
# RAM ranges tools/asm/latin.asm writes: lookup and advance hooks, the four terrain sites, the battle-name hook,
# and the freed level-1 kanji bitmap (moved strings, both fonts and their code).
ENGINE = [(0x80149B48, 12), (0x80149CAC, 8), (0x8014A780, 8), (0x801BA20C, 0x801CA0D8 - 0x801BA20C),
          *((a, 4) for a in (0x8011242C, 0x80112478, 0x80112F90, 0x80112FDC,
                             0x801152A0, 0x801152EC, 0x80117444, 0x80117490,
                             0x8011C960, 0x8011C9A4))]


def run(cmd):
    subprocess.run(cmd, cwd=disc.ROOT, check=True)


def read_disc(image):
    with image.open("rb") as f:
        return {name: disc.read(f, lba, size) for name, lba, size in disc.listing(f)}


def sectors(exe):
    return struct.unpack_from(f"<{insert.COMD_CHUNKS}h", exe, insert.COMD_TABLE - BASE[EXE])


def verify_text(old, new):
    """Every string reads back through the pointers the game follows. Returns {name: allowed (start, stop)}."""
    allowed = {name: [] for name in BASE}
    starts = sectors(new[EXE])
    if starts[0] or list(starts) != sorted(starts) or starts[-1] * disc.USER != len(new[COMD]):
        raise ValueError("bad COMD sector table")
    count = 0
    for doc, rows in insert.scripts():
        name = doc["file"]
        start, moved_start = doc.get("start", 0), doc.get("start", 0)
        if name == COMD:
            index = doc["chunk"]
            moved_start = starts[index] * disc.USER
            if (starts[index + 1] - starts[index]) * disc.USER > insert.ARENA:
                raise ValueError(f"COMD[{index}] is larger than its 8 KB arena")
        for e in rows:
            raw = insert.encode(e["en"]) or insert.encode(insert.layout.TAIL.search(e["jp"])[0])
            count += 1
            span = (e["offset"], insert.slot_end(old[name], e))
            allowed[name].append(span)
            if not e["ptr"]:
                if new[name][e["offset"]:e["offset"] + len(raw)] != raw:
                    raise ValueError(f"{e['id']}: not in its slot")
                continue
            for ref in e["ptr"]:
                allowed[name].append((ref, ref + 4))
                address = struct.unpack_from("<I", new[name], ref - start + moved_start)[0]
                if name in (COMD, CHR):
                    target, at = name, address - BASE[name] + moved_start
                else:
                    target = PRE if BASE[PRE] <= address < BASE[PRE] + 42 * disc.USER else EXE
                    at = address - BASE[target]
                if new[target][at:at + len(raw)] != raw:
                    raise ValueError(f"{e['id']}: pointer {ref:#x} does not reach its English")
    print(f"{count} strings read back from the disc")
    return allowed


def diffs(a, b):
    """Offsets that differ; compared by block first, the archives are megabytes of identical data."""
    for i in range(0, len(a), 4096):
        if a[i:i + 4096] != b[i:i + 4096]:
            yield from (j for j in range(i, min(i + 4096, len(a))) if a[j] != b[j])


def outside(a, b, spans):
    ok = set()
    for start, stop in spans:
        ok.update(range(start, stop))
    return [hex(i) for i in diffs(a, b) if i not in ok][:8]


def verify_ranges(old, new, allowed):
    exe = old[EXE]
    allowed[EXE] += [(a - BASE[EXE], a - BASE[EXE] + n) for a, n in ENGINE]
    table = insert.COMD_TABLE - BASE[EXE]
    allowed[EXE].append((table, table + 2 * insert.COMD_CHUNKS))
    for i in range(36):  # mission card layout records
        at = struct.unpack_from("<I", exe, gfx.CARD_POINTERS + 4 * i - gfx.EXE_BASE)[0] - gfx.EXE_BASE
        allowed[EXE].append((at + 2, at + 8 + 6 * 4))
    for places in gfx.SHEETS.values():
        for name, offset in places:
            sheet = tim.Tim(old[name], offset)
            allowed.setdefault(name, []).append((sheet.pixels, sheet.pixels + sheet.size))
    for _, start, block in extract.chunks(exe, CHR, old[CHR]):  # moved quotes use the chunk's zero tail
        allowed[CHR].append((start + (((len(block.rstrip(b"\0")) + 15) & ~15) + 16), start + len(block)))
    if set(old) != set(new):
        raise ValueError("the disc's file list changed")
    for name in old:
        if name == COMD:
            continue
        if len(old[name]) != len(new[name]):
            raise ValueError(f"{name} changed size")
        if bad := outside(old[name], new[name], allowed.get(name, [])):
            raise ValueError(f"{name}: writes outside the allowed ranges at {bad}")
    # COMD chunks may move and grow: compare each with its original, allowing its text and its zero tail.
    was, now = sectors(exe), sectors(new[EXE])
    chunk_starts = {index: start for index, start, _ in extract.chunks(exe, COMD, old[COMD])}
    for index in range(insert.COMD_CHUNKS - 1):
        a = old[COMD][was[index] * disc.USER:was[index + 1] * disc.USER]
        b = new[COMD][now[index] * disc.USER:now[index + 1] * disc.USER]
        spans = []
        if index in chunk_starts:
            base = chunk_starts[index]
            spans = [(s - base, t - base) for s, t in allowed[COMD] if base <= s < base + len(a)]
            spans.append((((len(a.rstrip(b"\0")) + 15) & ~15) + 16, len(a)))
        if len(b) < len(a) or outside(a, b[:len(a)], spans):
            raise ValueError(f"COMD[{index}]: {outside(a, b[:len(a)], spans)}")
    font = [(0x801C8000, latin.compact()), (0x801C9100, latin.bitmap())]
    for address, raw in font:
        if new[EXE][address - BASE[EXE]:address - BASE[EXE] + len(raw)] != raw:
            raise ValueError(f"font missing at {address:#x}")
    print("no writes outside the allowed ranges")


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify-only", action="store_true",
                    help="Verify existing build/masmon_kids_en.bin without rebuilding or booting smoke")
    args = ap.parse_args(argv)
    if args.verify_only:
        image = build.OUTPUT / build.IMAGE
        if not image.exists():
            sys.exit(f"Missing built image: {image}")
    else:
        run(PY + ["tools/check.py"])
        image = build.rebuild(build.OUTPUT, insert.install)
    with disc.BIN.open("rb") as f, image.open("rb") as g:
        if [n for n, _, _ in disc.listing(f)] != [n for n, _, _ in disc.listing(g)]:
            raise ValueError("the disc's file list changed")
    old, new = read_disc(disc.BIN), read_disc(image)
    verify_ranges(old, new, verify_text(old, new))
    if not args.verify_only:
        cue = build.OUTPUT / build.CUE
        run(PY + ["tools/skill.py", "emu.py", str(cue), "--out", "work/qa/smoke", "--frames", "1500", "--smoke"])


if __name__ == "__main__":
    main()
