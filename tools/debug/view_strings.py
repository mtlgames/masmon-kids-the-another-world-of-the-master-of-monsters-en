"""Run the in-game String Viewer on any string IDs from SLPS_014.26, COMD.BIN, CHR.BIN, PRE.BIN[0], or a TSV.

Usage examples:
  # Show specific RAM addresses from SLPS_014.26:
  python -X utf8 tools/debug/view_strings.py --ram 0x801CC4E0,0x801DFCB4 --out work/qa/viewer_test

  # Show first 10 strings of COMD.BIN chunk 0:
  python -X utf8 tools/debug/view_strings.py --comd 0:0-9 --out work/qa/viewer_comd0

  # Show strings from a custom TSV (id<TAB>hex_bytes):
  python -X utf8 tools/debug/view_strings.py --tsv work/qa/my_strings.tsv --out work/qa/viewer_custom
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402
from skill import SCRIPTS  # noqa: E402

DEFAULT_CUE = ROOT / "rom/MasMon Kids - The Another World of the Master of Monsters (Japan).cue"


def parse_comd_strings(comd_bytes: bytes, exe_bytes: bytes, chunk_idx: int) -> list[tuple[str, bytes]]:
    for index, _, block in extract.chunks(exe_bytes, extract.COMD, comd_bytes):
        if index == chunk_idx:
            strings = extract.dialogue(extract.COMD, index, block)
            return [(f"comd_{index:02d}_{n:03d}", block[pos:pos + size])
                    for n, (pos, _, _, size) in enumerate(strings)]
    raise ValueError(f"unknown COMD chunk {chunk_idx}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(DEFAULT_CUE), help="Disc .cue to boot (default: original JP disc)")
    ap.add_argument("--out", required=True, help="Output directory for shots, sheet, and log.txt")
    ap.add_argument("--ram", help="Comma-separated hex RAM addresses in SLPS_014.26 (e.g. 0x801CC4E0,0x801DFCB4)")
    ap.add_argument("--comd", help="COMD.BIN spec: CHUNK or CHUNK:START-END (e.g. 0:0-9)")
    ap.add_argument("--tsv", help="Existing TSV of id<TAB>hex_bytes or id<TAB>@ram_addr")
    ap.add_argument("--frames", type=int, default=3000, help="Frame budget (viewer stops early once done)")
    ap.add_argument("--sheet", action="store_true", help="Build a 2x zoomed dialogue-box contact sheet")
    a = ap.parse_args(argv)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows: list[tuple[str, str]] = []

    if a.tsv:
        for ln in Path(a.tsv).read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#"):
                k, v = ln.split("\t", 1)
                rows.append((k, v))

    if a.ram:
        for tok in a.ram.split(","):
            addr = int(tok.strip(), 16)
            rows.append((f"ram_{addr:08X}", f"@{addr:08X}"))

    if a.comd:
        files = extract.originals()
        if ":" in a.comd:
            ch_s, rng = a.comd.split(":", 1)
            lo_s, hi_s = rng.split("-", 1) if "-" in rng else (rng, rng)
            lo, hi = int(lo_s), int(hi_s)
        else:
            ch_s, lo, hi = a.comd, 0, 9999
        strs = parse_comd_strings(files[extract.COMD], files[extract.EXE], int(ch_s))
        for sid, raw in strs[lo:hi + 1]:
            rows.append((sid, raw.hex()))

    if not rows:
        ap.error("Specify at least one of --ram, --comd, or --tsv")

    list_path = (out / "view_list.tsv").resolve()
    list_path.write_text("\n".join(f"{k}\t{v}" for k, v in rows) + "\n", encoding="utf-8")

    cmd = [
        sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", a.rom,
        "--out", str(out),
        "--script", str(ROOT / "tools/debug/string_viewer.lua"),
        "--var", f"VIEW_LIST={str(list_path).replace(chr(92), '/')!r}",
        "--frames", str(a.frames),
    ]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        return r.returncode

    if a.sheet:
        # Speech bubble sits in top half of 320x240 frame: crop x=0,y=20,w=320,h=105 at 2x zoom
        shots = sorted(str(p) for p in out.glob("0*.png"))
        if shots:
            subprocess.run([
                sys.executable, "-X", "utf8", f"{SCRIPTS}/sheet.py", *shots,
                "--crop", "0,20,320,105", "--zoom", "2", "--cols", "2",
                "--out", str(out / "viewer_sheet.png"),
            ], cwd=ROOT, check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
