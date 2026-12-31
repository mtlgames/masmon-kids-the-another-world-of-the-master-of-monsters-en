"""The English disc: script text, the Latin fonts and the redrawn graphics, applied to an extracted tree.

A string stays in its slot when it fits. A longer one moves and its pointers follow: EXE and PRE strings into the
retired kanji bitmap (always resident), COMD and CHR strings within their own chunk (the freed slots, then the zero
tail, growing by whole sectors up to the 8 KB arena). Strings the code addresses directly have no pointer and must
fit where they are.
"""
import json
import struct
from pathlib import Path

import batches
import extract
import gfx
import latin
import layout
import windows

# The part of the level-1 kanji bitmap below the compact font (tools/asm/latin.asm owns 801C8000 upward).
FREE = (0x801BA20C, 0x801C8000)
ARENA = 0x2000
COMD_TABLE, COMD_CHUNKS = 0x801CAE98, 69
TERMINATORS = (0x00, 0x02, 0x1F)


def encode(text):
    out = bytearray()
    for i, part in enumerate(layout.re.split(r"(\{[^}]*\})", text)):
        if i % 2:
            out += extract.japanese().encode(part)
        else:
            out += b"".join(c.encode("ascii" if c < "\x7f" else "cp932") for c in part)
    return bytes(out)


def scripts():
    """[(doc, entries to insert)] for every script file."""
    for path in sorted(extract.SCRIPT.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        rows = [e for e in doc["entries"] if e["status"] != "data"]
        # A record with no kana or kanji (brackets and a percent sign) stays as it is.
        rows = [e for e in rows if e["en"] or e["id"] in layout.BLANKED or batches.needs_english(e)]
        if empty := [e["id"] for e in rows if not e["en"] and e["id"] not in layout.BLANKED]:
            raise ValueError(f"no English: {empty}")
        yield doc, rows


def slot_end(data, e):
    """The string's bytes plus its alignment zeros."""
    end = e["offset"] + e["max"]
    while end % 4 and end < len(data) and not data[end]:
        end += 1
    return end


class Space:
    """First-fit allocator over [start, stop) file or RAM ranges."""

    def __init__(self, spans):
        self.spans = []
        for start, stop in sorted(spans):
            if self.spans and start <= self.spans[-1][1]:
                self.spans[-1][1] = max(stop, self.spans[-1][1])
            else:
                self.spans.append([start, stop])

    def take(self, size):
        for span in self.spans:
            start = (span[0] + 3) & ~3
            if start + size <= span[1]:
                span[0] = start + size
                return start
        raise ValueError(f"no room for {size} bytes")


def strings(rows, fixed):
    """{offset: (bytes, entry, [pointer offsets])}; a string with several pointers has one row for each."""
    out = {}
    for e in rows:
        raw = encode(e["en"])
        # "" is a heading that already names the unit: keep just the Japanese terminator.
        if not raw:
            raw = encode(layout.TAIL.search(e["jp"])[0])
        if not fixed and raw[-1] not in TERMINATORS:
            raise ValueError(f"{e['id']}: not terminated")
        refs = out.setdefault(e["offset"], (raw, e, []))[2]
        refs.extend(e["ptr"])
    return out


def put(data, pos, end, raw):
    data[pos:end] = raw.ljust(end - pos, b"\0")


def resident(files, addrs=None):
    """EXE and PRE strings, in place."""
    exe = files[extract.EXE]
    base = extract.BASE[extract.EXE]
    free = Space([(FREE[0] - base, FREE[1] - base)])
    exe[FREE[0] - base:FREE[1] - base] = bytes(FREE[1] - FREE[0])
    moved = 0
    for doc, rows in scripts():
        name = doc["file"]
        if name not in (extract.EXE, extract.PRE):
            continue
        data = files[name]
        fixed = "stride" in doc
        for pos, (raw, e, refs) in strings(rows, fixed).items():
            if fixed:
                if len(raw) != e["max"]:
                    raise ValueError(f"{e['id']}: fixed record needs {e['max']} bytes, got {len(raw)}")
                data[pos:pos + len(raw)] = raw
                if addrs is not None:
                    addrs[e["id"]] = extract.BASE[name] + pos
                continue
            end = slot_end(data, e)
            if len(raw) <= end - pos:
                put(data, pos, end, raw)
                if addrs is not None:
                    addrs[e["id"]] = extract.BASE[name] + pos
                continue
            if not refs:
                raise ValueError(f"{e['id']}: {len(raw)} bytes, its slot holds {end - pos} and nothing points to it")
            new = free.take(len(raw))
            exe[new:new + len(raw)] = raw
            put(data, pos, end, b"")
            for ref in refs:
                struct.pack_into("<I", data, ref, base + new)
            if addrs is not None:
                addrs[e["id"]] = base + new
            moved += 1
    return moved


def chunked(exe, name, data, docs, addrs=None):
    """The chunks of COMD.BIN or CHR.BIN that hold text, as {index: (start, new bytes)}."""
    blocks = {index: (start, block) for index, start, block in extract.chunks(exe, name, data)}
    tag = 0x10000000 if name == extract.COMD else 0x20000000
    out = {}
    for doc, rows in docs:
        if doc["file"] != name:
            continue
        index = doc["chunk"]
        start, original = blocks[index]
        texts = strings(rows, False)
        slots = {pos: slot_end(data, e) for pos, (_, e, _) in texts.items()}
        block = bytearray(original)
        size = len(block)
        used = len(block.rstrip(b"\0"))
        tail = ((used + 15) & ~15) + 16  # leave zeros that may end the last table or command
        for pos, end in slots.items():
            put(block, pos - start, end - start, b"")
        free = Space([(pos - start, end - start) for pos, end in slots.items()])
        rest = Space([(tail, ARENA)])
        end_of_data = size
        for pos, (raw, e, refs) in sorted(texts.items(), key=lambda item: -len(item[1][0])):
            try:
                new = free.take(len(raw))
            except ValueError:
                new = rest.take(len(raw))
                end_of_data = max(end_of_data, new + len(raw))
            block.extend(bytes(max(0, new + len(raw) - len(block))))
            block[new:new + len(raw)] = raw
            for ref in refs:
                struct.pack_into("<I", block, ref - start, extract.BASE[name] + new)
            if addrs is not None:
                addrs[e["id"]] = tag | (index << 16) | new
        length = -(-end_of_data // extract.disc.USER) * extract.disc.USER
        if name == extract.CHR and length != extract.disc.USER:
            raise ValueError(f"CHR[{index}] no longer fits one sector")
        out[index] = start, bytes(block[:length].ljust(length, b"\0"))
    return out


def apply(files, addrs=None):
    """{name: bytearray} of the four text files, edited in place. Returns a summary."""
    docs = list(scripts())
    moved = resident(files, addrs)

    exe = files[extract.EXE]
    table = COMD_TABLE - extract.BASE[extract.EXE]
    sectors = list(struct.unpack_from(f"<{COMD_CHUNKS}h", exe, table))
    comd = files[extract.COMD]
    new = chunked(exe, extract.COMD, comd, docs, addrs)
    out, starts, grown = bytearray(), [0], 0
    for index, (first, last) in enumerate(zip(sectors, sectors[1:])):
        old = comd[first * extract.disc.USER:last * extract.disc.USER]
        block = new[index][1] if index in new else old
        grown += len(block) > len(old)
        out += block
        starts.append(len(out) // extract.disc.USER)
    files[extract.COMD] = out
    struct.pack_into(f"<{COMD_CHUNKS}h", exe, table, *starts)

    chr_ = files[extract.CHR]
    for start, block in chunked(exe, extract.CHR, chr_, docs, addrs).values():
        chr_[start:start + len(block)] = block
    return f"{moved} EXE/PRE strings moved, {grown} event chunks grew"


def write_strings(path, addrs):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    lines = ["# id\taddr\n"] + [f"{k}\t{addrs[k]:08X}\n" for k in sorted(addrs)]
    Path(path).write_text("".join(lines), encoding="utf-8", newline="\n")


def install(tree):
    tree = Path(tree)
    files = {name: bytearray((tree / name).read_bytes()) for name in extract.BASE}
    addrs = {}
    print(apply(files, addrs))
    for name, data in files.items():
        (tree / name).write_bytes(data)
    latin.install(tree)
    gfx.install(tree)
    out = extract.disc.ROOT / "build"
    write_strings(out / "strings.tsv", addrs)
    windows.export(out / "text.tsv", markers=False, lang="en")
