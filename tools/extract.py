"""Dump the verified Japanese disc into script/<block>.json. See docs/re/text.md."""
import argparse
import json
import re
import struct
from collections import defaultdict
from functools import lru_cache

import check_rom
import disc
from tbl import Table

EXE, PRE, COMD, CHR = "SLPS_014.26", "PRE.BIN", "COMD.BIN", "CHR.BIN"
BASE = {EXE: 0x800DF800, PRE: 0x80020000, COMD: 0x80012000, CHR: 0x80016000}
SCRIPT = disc.ROOT / "script"

# Half-open file offsets. Ordinary pools include the mandatory trailing NUL
# and alignment. Split around intervening structures, never scan through them.
POOLS = {
    EXE: {
        "rdata_discard": [(0x17A0, 0x17E4)],
        "rdata_ui": [(0x1DEC, 0x1F08), (0x1F14, 0x1F74), (0x1F8C, 0x1FF4)],
        "rdata_digits": [(0x399C, 0x39B0)],
        "rdata_units": [(0x55A4, 0x5E3C)],
        "data_results": [(0xD54FC, 0xD5508), (0xD5520, 0xD56D4)],
        "data_memcard": [(0xD5944, 0xD594C), (0xD59B8, 0xD5C10)],
        "data_treasure": [(0xD7A84, 0xD7AD0)],
        "data_prologue": [(0xEC6AC, 0xED064)],
        "data_hero_vars": [(0xED078, 0xED0D0)],
        "data_bosses": [(0xEFE2C, 0xEFF40)],
        "data_monsters": [(0xF0A4C, 0xF1110)],
        "data_spells": [(0xF4528, 0xF56F0)],
        "data_events": [(0xF68B8, 0xF6B10), (0xF6B3C, 0xF7924)],
        "data_uistrs": [(0x1004B4, 0x1008D0), (0x1008D4, 0x100948)],
        "data_misc": [(0x100B7C, 0x100CE4)],
    },
    PRE: {
        "pre_descriptions": [(0x1C, 0x1020)],
        "pre_counter": [(0x1864, 0x1868)],
        "pre_shop": [(0x11AFC, 0x11D10)],
        "pre_discard": [(0x12C7C, 0x12DC0), (0x12DD4, 0x12DEC)],
        "pre_menu": [(0x14BBC, 0x14BF4), (0x14C64, 0x14C84)],
    },
}

# start, record size, count. The BIOS title and blank template include NUL.
FIXED = {
    EXE: {
        "rdata_blanks": (0x3D80, 11, 1),
        "data_save_hdr": (0xD5D14, 39, 1),
        "data_level": (0xEC590, 13, 1),
    },
    PRE: {
        "pre_equipped": (0x12DC0, 18, 1),
        "pre_books": (0x13154, 31, 218),
        "pre_knights": (0x14BF4, 12, 9),
    },
}


@lru_cache
def japanese():
    lines = (disc.ROOT / "tbl/jp.tbl").read_text(encoding="utf-8").splitlines()
    for code in range(0x8140, 0x9873):
        try:
            glyph = code.to_bytes(2, "big").decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(glyph) == 1:
            lines.append(f"{code:04X}={glyph}")
    return Table(lines)


def originals():
    check_rom.check()
    with disc.BIN.open("rb") as track:
        return {name: disc.read(track, lba, 42 * disc.USER if name == PRE else size)
                for name, lba, size in disc.listing(track) if name in BASE}


def pointers(data, base, lo, hi):
    """Find RAM words at any byte offset in a data region. Exclude font pixels."""
    for match in re.compile(b"\x80").finditer(data, lo + 3, hi):
        pos = match.start() - 3
        target = struct.unpack_from("<I", data, pos)[0] - base
        if 0 <= target < len(data):
            yield pos, target


def static_pointers(name, data):
    # All absolute text pointers in the executable are in .data, and
    # the overlay pointers follow its code. Direct code references stay in place.
    regions = ([(0x800, 0x71E4), (0xC85F0, 0xD7B58), (0xEA8DC, len(data))]
               if name == EXE else [(0, 0x1B04), (0xF914, len(data))])
    refs = defaultdict(list)
    for lo, hi in regions:
        for pos, target in pointers(data, BASE[name], lo, hi):
            refs[target].append(pos)
    return refs


def decode(data, pos, length=None):
    text, size = japanese().decode(data, pos, length=length)
    if "[" in text or japanese().encode(text) != data[pos:pos + size]:
        raise ValueError(f"unknown or non-roundtripping bytes at {pos:#x}: {text!r}")
    return text, size


def read_pool(data, start, stop, *, names=False):
    pos = start
    while pos < stop:
        # The nine variable names are plain glyphs followed by return.
        length = data.index(0x1F, pos, stop) + 1 - pos if names else None
        text, size = decode(data, pos, length)
        end = pos + size
        next_pos = min(stop, (end + 4) & ~3)
        if end > stop or any(data[end:next_pos]) or "{nul}" in text:
            raise ValueError(f"invalid string boundary at {pos:#x} in {start:#x}..{stop:#x}")
        yield pos, text, size
        pos = next_pos


def chunks(exe, name, data):
    table, count = {COMD: (0x801CAE98, 69), CHR: (0x801A9308, 374)}[name]
    sectors = struct.unpack_from(f"<{count}h", exe, table - BASE[EXE])
    if sectors[-1] * disc.USER != len(data):
        raise ValueError(f"{name} sector table ends at {sectors[-1]}")
    for index, (first, last) in enumerate(zip(sectors, sectors[1:])):
        if first < 0 or last <= first:
            continue
        start = first * disc.USER
        block = data[start:last * disc.USER]
        number = struct.unpack_from("<I", block)[0]
        if name == CHR and not (len(block) == disc.USER and 0x9F <= number <= 0xBF):
            continue
        if name == COMD and number != index + 7:
            raise ValueError(f"bad event id {number} in chunk {index}")
        yield index, start, block


def dialogue(name, index, block):
    """Yield (text offset, pointer offset, jp, size) relative to one loaded chunk."""
    refs = list(pointers(block, BASE[name], 4, len(block)))
    if not refs or refs[0][1] != 4:
        raise ValueError(f"{name}[{index}] missing first string pointer")
    if name == COMD:
        # The last nine RAM words of chunk 62 point to script commands.
        table = refs[0][0]
        refs = [(pos, target) for pos, target in refs if target < table]
        if index == 63:
            if refs != [(8, 4)] or block[4:8] != b"\x16\x0d\0\0":
                raise ValueError("unexpected COMD[63] portrait stub")
            return
    # CHR has multiple pools, sometimes separated by command sequences.
    for ptr, pos in refs:
        if block[pos:pos + 1] not in (b"\x16", b"\x1d"):
            raise ValueError(f"{name}[{index}] invalid portrait at {pos:#x}")
        text, size = decode(block, pos)
        if pos + size > ptr or "{nul}" in text:
            raise ValueError(f"{name}[{index}] invalid string at {pos:#x}")
        yield pos, ptr, text, size


def entry(name, group, off, ptr, jp, size, lang):
    portrait = re.match(r"(?:\{plain\})?\{portrait:([0-9A-F]{2})\}", jp)
    speaker = f"portrait_{portrait[1]}" if portrait and portrait[1] != "FF" else ""
    prefix = "exe" if name == EXE else name.split(".")[0].lower()
    blank = not re.sub(r"\{\w+(?::[0-9A-F]+)?\}|　", "", jp)
    digits = group == "rdata_digits" or group == "pre_shop" and 0x11CC4 <= off <= 0x11CF0
    return {
        "id": f"{prefix}_{off:06X}", "offset": off, "ptr": ptr,
        "jp": jp, lang: "", "max": size, "box": group, "speaker": speaker,
        "status": "data" if blank or digits else "new", "notes": "",
    }


def documents(files, lang="en"):
    for name in (EXE, PRE):
        data = files[name]
        refs = static_pointers(name, data)
        for group, spans in POOLS[name].items():
            rows = []
            for start, stop in spans:
                for pos, jp, size in read_pool(data, start, stop, names=group == "data_hero_vars"):
                    rows.append(entry(name, group, pos, refs.get(pos, []), jp, size, lang))
            yield group, {"file": name, "entries": rows}
        for group, (start, size, count) in FIXED[name].items():
            rows = []
            for pos in range(start, start + size * count, size):
                jp, used = decode(data, pos, size)
                rows.append(entry(name, group, pos, refs.get(pos, []), jp, used, lang))
            yield group, {"file": name, "stride": size, "entries": rows}
    for name, group in [(COMD, "dialogue"), (CHR, "battle_quote")]:
        for index, start, block in chunks(files[EXE], name, files[name]):
            rows = [entry(name, group, start + pos, [start + ptr], jp, size, lang)
                    for pos, ptr, jp, size in dialogue(name, index, block)]
            if rows:
                yield f"{name.split('.')[0].lower()}_{index:03d}", {
                    "file": name, "chunk": index, "start": start, "entries": rows,
                }


def dump(docs, directory=SCRIPT, force=False):
    paths = [(directory / f"{group}.json", doc) for group, doc in docs]
    if not force:
        for path, _ in paths:
            if path.exists():
                raise FileExistsError(f"{path} exists. --force discards translations.")
    directory.mkdir(parents=True, exist_ok=True)
    for path, doc in paths:
        path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {sum(len(d['entries']) for _, d in paths)} records in {len(paths)} files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="overwrite translations")
    parser.add_argument("--lang", default="en", help="target language field")
    args = parser.parse_args()
    if not re.fullmatch("[a-z]{2}", args.lang) or args.lang in ("id", "jp"):
        parser.error("use a two-letter target language distinct from id and jp")
    dump(documents(originals(), args.lang), force=args.force)
