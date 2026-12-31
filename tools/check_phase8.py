"""Phase 8 gate: tests/lint, boxes.py, textcover.py, visual-QA gate, inkbox.py, stress saves, and cold-boot smoke.

    python -X utf8 tools/check_phase8.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def run(label, cmd):
    print(f"== {label}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit(f"Phase 8 gate failed at {label} (exit {r.returncode})")


def main():
    run("check.py", PY + ["tools/check.py"])
    run("boxes.py", PY + [f"{SCRIPTS}/boxes.py", "build/text.tsv", "docs/boxes.tsv"])
    run("textcover.py", PY + [
        f"{SCRIPTS}/textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv",
    ])
    run("qa_gate.py", PY + [
        f"{SCRIPTS}/qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md",
    ])
    run("inkbox prep_main", PY + [
        f"{SCRIPTS}/inkbox.py", "work/qa/tour_raw/prep_main/final.png",
        "249,39,42,10", "249,58,42,10", "249,77,42,10",
        "--ink", "248,248,248", "--diff", "60", "--tol", "3",
    ])
    run("inkbox battle_gameover", PY + [
        f"{SCRIPTS}/inkbox.py", "work/qa/tour_raw/battle_gameover/final.png",
        "124,155,80,18", "124,175,80,18", "124,195,80,18",
        "--ink", "248,248,248", "--diff", "80", "--tol", "4",
    ])
    run("inkbox save_bars", PY + [
        f"{SCRIPTS}/inkbox.py", "work/qa/tour_raw/interstage_save/f001350.png",
        "48,150,224,30", "--ink", "238,238,238", "--diff", "50", "--tol", "4",
    ])
    run("inkbox save_none", PY + [
        f"{SCRIPTS}/inkbox.py", "work/qa/tour_raw/interstage_save/f002540.png",
        "56,58,208,20", "56,86,208,64", "--ink", "255,255,255", "--diff", "50", "--tol", "4",
    ])
    for sav in ("stress_max.mcd", "stress_zero.mcd", "stress_late.mcd"):
        run(f"save inspect {sav}", PY + ["tools/debug/save.py", "inspect", f"work/saves/{sav}"])
    run("smoke", PY + [
        f"{SCRIPTS}/emu.py", "build/masmon_kids_en.cue", "--out", "work/qa/smoke", "--frames", "1500", "--smoke",
    ])
    print("Phase 8 gate OK")


if __name__ == "__main__":
    main()
