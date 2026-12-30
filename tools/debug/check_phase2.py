"""Phase 2 check: ensure game-written base save & edited test saves exist in work/saves/,
then run scene_states.py regen over tools/debug/scenes.tsv and work/saves/test_*.mcd.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

DEFAULT_ROM = "rom/MasMon Kids - The Another World of the Master of Monsters (Japan).cue"
SAV_ROUTE = (
    "1280 -;8 circle;80 -;8 circle;180 -;8 circle;120 -;8 down;30 -;8 circle;"
    "750 -;8 circle;1100 -;8 circle;200 -;8 circle;200 -;8 circle;800 -"
)
SAV_FLAG = "801E0888=03"


def ensure_saves(rom: str) -> None:
    saves_dir = ROOT / "work/saves"
    saves_dir.mkdir(parents=True, exist_ok=True)
    base = saves_dir / "base.mcd"
    if not base.exists():
        cap_dir = ROOT / "work/qa/capture_base_save"
        r = subprocess.run([
            sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", rom,
            "--out", str(cap_dir),
            "--script", "tools/debug/warp.lua",
            "--var", "SCENE='interstage_save'",
            "--route-str", "1300 -;8 circle;650 -;8 circle;240 -;8 circle;150 -;8 circle;450 -",
        ], cwd=ROOT)
        if r.returncode != 0 or not (cap_dir / "memcard1.mcd").exists():
            sys.exit(f"Failed to capture base.mcd (rc={r.returncode})")
        shutil.copy2(cap_dir / "memcard1.mcd", base)

    for dst_name, extra in [
        ("test_stage05.mcd", ["--stage", "5", "--gold", "50000", "--books", "0:9,1:9,2:9,3:9"]),
        ("test_stage12.mcd", ["--stage", "12", "--gold", "999999", "--orbs", "99,99,99,99,99,99", "--fill-books"]),
    ]:
        r = subprocess.run([
            sys.executable, "-X", "utf8", "tools/debug/save.py", "edit",
            str(base), str(saves_dir / dst_name), "--slot", "0", *extra,
        ], cwd=ROOT)
        if r.returncode != 0:
            sys.exit(r.returncode)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=DEFAULT_ROM)
    ap.add_argument("--out", default="work/states")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args(argv)

    ensure_saves(a.rom)
    cmd = [
        sys.executable, "-X", "utf8", f"{SCRIPTS}/scene_states.py", "regen",
        "tools/debug/scenes.tsv",
        "--rom", a.rom,
        "--warp", "tools/debug/warp.lua",
        "--out", a.out,
        "--jobs", str(a.jobs),
        "--sav-cases", "work/saves/test_*.mcd",
        "--sav-route", SAV_ROUTE,
        "--sav-flag", SAV_FLAG,
    ]
    if a.resume:
        cmd.append("--resume")
    return subprocess.run(cmd, cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
