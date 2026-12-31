"""Run the in-game string viewer + field catalog across every live string in the English build.

1. Dialogue / Event / Battle-quote strings (1,203 COMD + 283 CHR + 102 EXE data_events + 3 EXE data_treasure
   = 1,591 strings): rendered in parallel blocks via tools/debug/string_viewer.lua on build/masmon_kids_en.cue,
   logging "TEXT <cover_hex> <id>" into work/qa/cover/dlg_XX/log.txt for textcover.py, and saving 2x zoomed
   dialogue-box contact sheets for the stress/longest/multi-page/variable lines into work/qa/tour/.
2. Live UI/catalog strings (EXE & PRE names, spells, books, descriptions, classes, conditions, terrain,
   movements, unit cards, results, card prompts/messages, hero vars): rendered through the game's real
   0x80149734 / 0x8014A780 renderers via tools/debug/catalog_cover.lua, logging "TEXT <hex>" into
   work/qa/cover/catalog/log.txt.

Usage:
  python -X utf8 tools/cover_all.py [--jobs 4] [--resume]
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402
import insert  # noqa: E402
import windows  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
DEFAULT_ROM = ROOT / "build/masmon_kids_en.cue"
VIEWER_GROUPS = {"speech_portrait", "speech_empty", "plain_portrait", "plain_empty"}
COMPACT_GROUPS = {"unit_name", "terrain"}
# Verified non-renderer strings (handled by BIOS MC header or replaced by live TIM art in PRE.BIN):
NON_RENDERER_GROUPS = {"data_save_hdr", "data_prologue", "shop_label", "shop_line", "prep_menu", "prep_actions"}


def load_strings_tsv(path: Path) -> dict[str, str]:
    out = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln and not ln.startswith("#"):
            k, v = ln.split("\t", 1)
            out[k] = v
    return out


def build_viewer_blocks(strings_map: dict[str, str], out_dir: Path, block_size: int = 100):
    """Return [(block_name, list_tsv_path, [entries])] for all dialogue-box strings."""
    items = []
    for doc, rows in insert.scripts():
        for e in rows:
            g = windows.group(e)
            if g not in VIEWER_GROUPS:
                continue
            raw = insert.encode(e["en"])
            if not raw:
                raw = insert.encode(insert.layout.TAIL.search(e["jp"])[0])
            items.append((e["id"], raw.hex(), strings_map[e["id"]], e))
    blocks = []
    for b, start in enumerate(range(0, len(items), block_size)):
        chunk = items[start:start + block_size]
        name = f"dlg_{b:02d}"
        bdir = out_dir / name
        bdir.mkdir(parents=True, exist_ok=True)
        tsv = bdir / "view_list.tsv"
        tsv.write_text("".join(f"{i}\t{h}\t{c}\n" for i, h, c, _ in chunk), encoding="utf-8", newline="\n")
        blocks.append((name, tsv, chunk))
    return blocks


def build_sample_dialogue_sheets(cover_dir: Path, tour_dir: Path, strings_map: dict[str, str]):
    """Build 2x zoomed dialogue-box contact sheets into tour_dir covering:
    - every group's widest/multi-page/{knight}/{color14}/{plain} dialogue lines, plus
    - uniform samples across every dialogue block (so every chapter & battle-quote block gets visual QA!)."""
    all_shots = []
    for bdir in sorted(cover_dir.glob("dlg_*")):
        shots = sorted(bdir.glob("0*.png"))
        if not shots:
            continue
        # Pick 8 representative shots per block (first, last, multi-page _p2/_p3, plus evenly spaced)
        multi = [p for p in shots if "_p2" in p.name or "_p3" in p.name]
        step = max(1, len(shots) // 6)
        picked = list(dict.fromkeys([shots[0], *shots[::step][:5], *multi[:2], shots[-1]]))[:8]
        all_shots.extend(picked)

    # Tile into crisp 2x zoomed sheets of 12 dialogue boxes each (2 cols x 6 rows = 1280 x 1260 px)
    tour_dir.mkdir(parents=True, exist_ok=True)
    for idx, start in enumerate(range(0, len(all_shots), 12), 1):
        batch = [str(p) for p in all_shots[start:start + 12]]
        out = tour_dir / f"dlg_sample_{idx:02d}.png"
        subprocess.run(PY + [
            f"{SCRIPTS}/sheet.py", *batch,
            "--crop", "0,20,320,105", "--zoom", "2", "--cols", "2", "--out", str(out),
        ], cwd=ROOT, check=True)
    print(f"Built {(len(all_shots) + 11) // 12} zoomed dialogue sheets ({len(all_shots)} boxes) in {tour_dir}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(DEFAULT_ROM))
    ap.add_argument("--cover", default="work/qa/cover")
    ap.add_argument("--tour", default="work/qa/tour")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--block-size", type=int, default=100)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--no-sheets", action="store_true", help="Skip building dialogue sample sheets")
    a = ap.parse_args(argv)

    strings_path = ROOT / "build/strings.tsv"
    if not strings_path.exists():
        sys.exit("build/strings.tsv missing: run tools/build.py --en first")
    strings_map = load_strings_tsv(strings_path)

    cover_dir = Path(a.cover)
    cover_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(strings_path, cover_dir / "strings.tsv")

    blocks = build_viewer_blocks(strings_map, cover_dir, a.block_size)
    rom_path = Path(a.rom).resolve()
    rom_bin = rom_path.with_suffix(".bin")
    rom_stat = rom_bin.stat() if rom_bin.exists() else rom_path.stat()
    viewer_hash = hashlib.sha1((ROOT / "tools/debug/string_viewer.lua").read_bytes()).hexdigest()[:12]

    by_name = {name: (tsv, chunk) for name, tsv, chunk in blocks}

    def block_key(name):
        tsv, _ = by_name[name]
        h = hashlib.sha1(tsv.read_bytes()).hexdigest()[:12]
        return f"{rom_path.name}:{rom_stat.st_size}:{int(rom_stat.st_mtime)}:{viewer_hash}:{h}"

    def run_block(name):
        tsv, chunk = by_name[name]
        bdir = cover_dir / name
        # Estimate frames: ~1400 boot + ~180 per string (L.stop() exits immediately on VIEWER_DONE)
        frames = 1400 + len(chunk) * 180
        cmd = PY + [
            f"{SCRIPTS}/emu.py", str(rom_path),
            "--out", str(bdir),
            "--script", "tools/debug/string_viewer.lua",
            "--var", f"VIEW_LIST={str(tsv.resolve()).replace(chr(92), '/')!r}",
            "--frames", str(frames),
        ]
        rc = pool.run_cmd(cmd, bdir / "emu.log", timeout=480)
        if rc == 0:
            log = (bdir / "log.txt").read_text(encoding="utf-8", errors="replace") if (bdir / "log.txt").exists() else ""
            if "VIEWER_DONE" not in log:
                return 2
        return rc

    res = pool.run_pool(
        [n for n, _, _ in blocks], run_block, workers=a.jobs,
        key=block_key if a.resume else None,
        marker=(lambda n: cover_dir / n / "done") if a.resume else None,
    )
    failed = {k: v for k, v in res.items() if v.startswith("FAIL")}
    print(f"viewer blocks: {sum(v=='ok' for v in res.values())} ok, "
          f"{sum(v=='skipped' for v in res.values())} skipped, {len(failed)} failed", flush=True)
    if failed:
        for k, v in sorted(failed.items()):
            print(f"  {k}: {v}", file=sys.stderr)
        return 1

    # Verify every viewer block finished (VIEWER_DONE in log.txt)
    incomplete = []
    for name, _, chunk in blocks:
        log = (cover_dir / name / "log.txt").read_text(encoding="utf-8", errors="replace")
        if "VIEWER_DONE" not in log:
            incomplete.append(name)
    if incomplete:
        print(f"ERROR: incomplete viewer blocks (increase frames): {incomplete}", file=sys.stderr)
        return 1

    # 2. Compact (unit_name + terrain via real 0x8014A780) & Shared catalog (all remaining live EXE/PRE strings via real 0x80149734)
    compact_rows, shared_rows = [], []
    for doc, rows in insert.scripts():
        for e in rows:
            g = windows.group(e)
            if g in VIEWER_GROUPS or g in NON_RENDERER_GROUPS:
                continue
            cover = strings_map[e["id"]]
            if g in COMPACT_GROUPS:
                compact_rows.append((e["id"], cover, cover))
            else:
                raw = insert.encode(e["en"]) or insert.encode(insert.layout.TAIL.search(e["jp"])[0])
                # Strip trailing 0x1F return codes for direct renderer test (data_hero_vars)
                if raw.endswith(b"\x1f"):
                    raw = raw[:-1] + b"\x02"
                shared_rows.append((e["id"], raw.hex(), cover))

    cat_jobs = {}
    cdir = cover_dir / "cat_compact"
    cdir.mkdir(parents=True, exist_ok=True)
    ctsv = cdir / "cat.tsv"
    ctsv.write_text("".join(f"{i}\t{s}\t{c}\n" for i, s, c in compact_rows), encoding="utf-8", newline="\n")
    cat_jobs["cat_compact"] = ("narration_ch1", "compact", ctsv, 2600)

    for idx, start in enumerate(range(0, len(shared_rows), 250)):
        chunk = shared_rows[start:start + 250]
        sname = f"cat_shared_{idx:02d}"
        sdir = cover_dir / sname
        sdir.mkdir(parents=True, exist_ok=True)
        stsv = sdir / "cat.tsv"
        stsv.write_text("".join(f"{i}\t{s}\t{c}\n" for i, s, c in chunk), encoding="utf-8", newline="\n")
        cat_jobs[sname] = ("narration_ch1", "shared", stsv, 1600 + len(chunk) * 6)

    cat_hash = hashlib.sha1((ROOT / "tools/debug/catalog_cover.lua").read_bytes()).hexdigest()[:12]

    def run_cat(name):
        scene, mode, tsv, frames = cat_jobs[name]
        jdir = cover_dir / name
        cmd = PY + [
            f"{SCRIPTS}/emu.py", str(rom_path), "--out", str(jdir), "--debugger",
            "--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'",
            "--script", "tools/debug/catalog_cover.lua",
            "--var", f"MODE='{mode}'",
            "--var", f"CAT_LIST={str(tsv.resolve()).replace(chr(92), '/')!r}",
            "--frames", str(frames),
        ]
        return pool.run_cmd(cmd, jdir / "emu.log", timeout=360)

    cres = pool.run_pool(
        list(cat_jobs), run_cat, workers=a.jobs,
        key=(lambda n: f"{rom_path.name}:{rom_stat.st_size}:{int(rom_stat.st_mtime)}:{cat_hash}:{hashlib.sha1(cat_jobs[n][2].read_bytes()).hexdigest()[:12]}") if a.resume else None,
        marker=(lambda n: cover_dir / n / "done") if a.resume else None,
    )
    cfailed = {k: v for k, v in cres.items() if v.startswith("FAIL")}
    print(f"catalog blocks: {sum(v=='ok' for v in cres.values())} ok, "
          f"{sum(v=='skipped' for v in cres.values())} skipped, {len(cfailed)} failed", flush=True)
    if cfailed:
        for k, v in sorted(cfailed.items()):
            print(f"  {k}: {v}", file=sys.stderr)
        return 1
    for name in cat_jobs:
        log = (cover_dir / name / "log.txt").read_text(encoding="utf-8", errors="replace")
        if "CATALOG_DONE" not in log:
            print(f"ERROR: catalog job {name} did not reach CATALOG_DONE", file=sys.stderr)
            return 1

    if not a.no_sheets:
        build_sample_dialogue_sheets(cover_dir, Path(a.tour), strings_map)
    return 0


if __name__ == "__main__":
    sys.exit(main())
