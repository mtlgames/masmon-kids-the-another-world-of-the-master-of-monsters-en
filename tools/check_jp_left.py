"""Leftover-Japanese disc audit for release.py (STEPS["jp_left"]).

Extracts SLPS_014.26, PRE.BIN, COMD.BIN, and CHR.BIN from build/masmon_kids_en.bin and runs
$SKILL/scripts/jp_left.py over every program file, text pool, and pointer target (including
--kanji-runs --min 2). Exits non-zero if any Japanese run remains.

    python -X utf8 tools/check_jp_left.py
"""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import disc  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
JP_LEFT = str(Path(SCRIPTS) / "jp_left.py")


def build_exe_slots(exe: bytes, pre: bytes) -> list[str]:
    """Emit 'SLOT TARGET' lines for every EXE pointer slot into EXE/PRE in the built image."""
    lines = []
    exe_base = extract.BASE[extract.EXE]
    pre_base = extract.BASE[extract.PRE]
    pre_end = pre_base + 42 * disc.USER
    for doc, rows in insert.scripts():
        if doc["file"] != extract.EXE:
            continue
        for e in rows:
            for ref in e["ptr"]:
                addr = struct.unpack_from("<I", exe, ref)[0]
                if exe_base <= addr < exe_base + len(exe):
                    lines.append(f"{ref:X} {addr - exe_base:X}")
                elif pre_base <= addr < pre_end:
                    # Target sits in PRE.BIN (covered by PRE.BIN scan below)
                    continue
    return lines


def run_check(label: str, args: list[str]) -> None:
    print(f"-- jp_left: {label}", flush=True)
    r = subprocess.run(PY + [JP_LEFT, *args], cwd=ROOT)
    if r.returncode != 0:
        sys.exit(f"jp_left failed on {label} (exit {r.returncode})")


def main() -> int:
    image = build.OUTPUT / build.IMAGE
    if not image.exists():
        sys.exit(f"Missing built image: {image}")

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        files = {}
        with image.open("rb") as f:
            for name, lba, size in disc.listing(f):
                if name in (extract.EXE, extract.PRE, extract.COMD, extract.CHR):
                    data = disc.read(f, lba, size)
                    files[name] = data
                    (td / name).write_bytes(data)

        exe_p = str(td / extract.EXE)
        pre_p = str(td / extract.PRE)
        comd_p = str(td / extract.COMD)
        chr_p = str(td / extract.CHR)

        slots_file = td / "exe_slots.txt"
        slots_file.write_text("\n".join(build_exe_slots(files[extract.EXE], files[extract.PRE])) + "\n",
                              encoding="utf-8", newline="\n")

        chr_ranges = [
            f"{start:X}-{start + len(block):X}"
            for _, start, block in extract.chunks(files[extract.EXE], extract.CHR, files[extract.CHR])
            if len(block) == disc.USER
        ]
        chr_ranges_file = td / "chr_ranges.txt"
        chr_ranges_file.write_text("\n".join(chr_ranges) + "\n", encoding="utf-8", newline="\n")

        run_check("SLPS_014.26 (--min 3)", [exe_p, "--sjis", "--min", "3"])
        run_check("SLPS_014.26 pointer slots (--kanji-runs --min 2)",
                  [exe_p, "--sjis", "--kanji-runs", "--min", "2", "--slots", str(slots_file)])
        run_check("PRE.BIN[0] code+text (--min 3)", [pre_p, "--sjis", "--min", "3", "--range", "0-15000"])
        run_check("PRE.BIN[0] text pool (--kanji-runs --min 2)",
                  [pre_p, "--sjis", "--kanji-runs", "--min", "2", "--range", "F800-15000"])
        run_check("COMD.BIN (--kanji-runs --min 2)", [comd_p, "--sjis", "--kanji-runs", "--min", "2"])
        run_check("CHR.BIN quote chunks (--kanji-runs --min 2)",
                  [chr_p, "--sjis", "--kanji-runs", "--min", "2", "--ranges", str(chr_ranges_file)])

    print("check_jp_left OK: 0 leftover Japanese runs across SLPS_014.26, PRE.BIN, COMD.BIN, CHR.BIN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
