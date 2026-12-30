"""disc.py: read-only access to the original disc's ISO9660 files (one MODE2/2352 track).

    python -X utf8 tools/disc.py list             # lba, size, path of every file
    python -X utf8 tools/disc.py x OUTDIR         # extract every file (2048-byte user data per sector)
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "rom/MasMon Kids - The Another World of the Master of Monsters (Japan).bin"
RAW, USER, HEAD = 2352, 2048, 24


def read(f, lba, size):
    out = bytearray()
    for i in range((size + USER - 1) // USER):
        f.seek((lba + i) * RAW + HEAD)
        out += f.read(USER)
    return bytes(out[:size])


def listing(f):
    """[(path, lba, size)] in directory order; directories are left out."""
    pvd = read(f, 16, USER)
    if pvd[1:6] != b"CD001":
        raise ValueError("no ISO9660 volume descriptor at sector 16")
    files = []

    def walk(lba, size, prefix):
        data, pos = read(f, lba, size), 0
        while pos < len(data):
            n = data[pos]
            if not n:  # records never cross a sector: skip to the next one
                pos = (pos // USER + 1) * USER
                continue
            rec = data[pos:pos + n]
            pos += n
            name = rec[33:33 + rec[32]]
            if name in (b"\x00", b"\x01"):  # . and ..
                continue
            name = prefix + name.decode("ascii").split(";")[0]
            child, length = struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
            if rec[25] & 2:
                walk(child, length, name + "/")
            else:
                files.append((name, child, length))

    root = pvd[156:190]
    walk(struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0], "")
    return files


def main(args):
    if args[:1] not in (["list"], ["x"]) or len(args) != (1 if args[0] == "list" else 2):
        sys.exit(__doc__)
    with open(BIN, "rb") as f:
        for name, lba, size in listing(f):
            print(f"{lba:7} {size:10} {name}")
            if args[0] == "x":
                out = Path(args[1]) / name
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(read(f, lba, size))


if __name__ == "__main__":
    main(sys.argv[1:])
