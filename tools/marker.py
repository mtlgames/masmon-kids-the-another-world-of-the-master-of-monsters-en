"""Build byte-stable ID probes. All offsets, timed commands and fixed copies survive."""
import json
import re
from collections import defaultdict

import extract
import latin
from disc import ROOT

OUT = ROOT / "work/qa/marker"
SYMBOLS = "23456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
COMMAND = re.compile(r"(\{[^}]+\})")


def records():
    n = 0
    for path in sorted(extract.SCRIPT.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for e in doc["entries"]:
            if e["status"] == "data":
                continue
            a, b = divmod(n, len(SYMBOLS))
            yield doc["file"], e, SYMBOLS[a] + SYMBOLS[b]
            n += 1


def ruler(tag, size):
    prefix = f"[{tag}]" if size >= 4 else tag
    return (prefix + " The quick brown fox jumps over a lazy dog!")[:size]


def probe(e, tag):
    """Printable bytes are one half-cell. Keep offsets even within control runs."""
    box = e["box"]
    if box == "data_save_hdr":
        return ("".join(chr(ord(c) + 0xfee0) for c in tag + "MasMonKids") + "　"*7).encode("cp932") + b"\0"
    if box == "data_level":
        return b"\x04" + ruler(tag, 6).encode() + b"\x03\x82\x4f\x82\x4f\x01"
    if e["id"] == "exe_0ED078":
        # Odd-length default knight tests the join at {return}.
        return f"[{tag}]X".encode() + b"\x1f\0"
    if box == "pre_books":
        return b"\x10" + ruler(tag, 18).encode() + b" "*10 + tag.encode()
    parts = COMMAND.split(e["jp"])
    out = bytearray()
    remaining = 28
    for i, part in enumerate(parts):
        if i % 2:
            if part in ("{nl}", "{page}"):
                remaining = 28
            out.extend(extract.japanese().encode(part))
        elif part:
            count = 2 * len(part)
            if box == "dialogue":
                count = min(count, remaining)
                remaining -= count
            out.extend(ruler(tag, count).encode())
    # Four JP event lines run beyond the 168px texture. Pad after the end.
    if box == "dialogue":
        return bytes(out).ljust(e["max"], b"\0")
    return bytes(out)


def patches():
    result = defaultdict(dict)
    for name, e, tag in records():
        raw = probe(e, tag)
        if len(raw) != e["max"] or tag.encode() not in raw and e["box"] != "data_save_hdr":
            raise ValueError(f"{e['id']} {tag}: {raw!r} vs {e['max']}")
        result[name][e["offset"]] = raw
    return result


def install(tree):
    OUT.mkdir(exist_ok=True, parents=True)
    for name, changes in patches().items():
        with (tree / name).open("r+b") as f:
            for offset, raw in changes.items():
                f.seek(offset)
                f.write(raw)
    latin.install(tree)
    with (OUT / "ids.tsv").open("w", encoding="utf-8", newline="\n") as f:
        for _, e, tag in records():
            f.write(f"{tag}\t{e['id']}\t{e['box']}\t{probe(e, tag).hex()}\n")


def viewer_list(path):
    data = {e["id"]: (tag, probe(e, tag)) for _, e, tag in records()}
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for key, size in (("comd_000004", 28), ("comd_00C198", 28),
                          ("comd_006284", 28), ("comd_0170E4", 28)):
            tag, raw = data[key]
            head = raw[:3 if raw.startswith(b"\x1d") else 2]
            row = (ruler(tag, size - 1) + "|").encode()
            test = head + b"\1".join([row]*4) + b"\x15" + row + b"\2"
            f.write(f"{key}\t{test.hex()}\n")
        for key in ("chr_455804", "exe_0D7A84", "exe_0F68F0", "chr_3D8804"):
            f.write(f"{key}\t{data[key][1].hex()}\n")
