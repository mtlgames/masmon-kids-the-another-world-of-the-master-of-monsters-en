"""Phase 8/9 visual-QA tour for MasMon Kids (SLPS-01426).

Runs cold-boot emulator routes across every UI screen, menu, shop, stress state,
battle HUD/menu, flow screen, ending credits, narration, story event, all 36 mission
cards, and all 6 diegetic 3D map-sign stages, building readable contact sheets under
--out with identical sheet IDs for both English and original Japanese builds.

Usage:
  python -X utf8 tools/tour.py --rom build/masmon_kids_en.cue --out work/qa/tour --cover work/qa/cover
  python -X utf8 tools/tour.py --rom "rom/MasMon Kids - The Another World of the Master of Monsters (Japan).cue" --out work/qa/tour_jp
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402
import sheet  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
DEFAULT_ROM = str(ROOT / "build/masmon_kids_en.cue")

# Prep menu helper routes (matching check_marker.py)
_PREP_BOOKS = "1260 -;8 circle;90 -;8 down;30 -;"
_PREP_OPEN = "8 circle;90 -;8 down;30 -;8 circle;90 -;8 circle;90 -"
_SAVE_ROUTE = "1300 -;8 circle;650 -;8 circle;240 -;8 circle;150 -;8 circle;450 -"

# Each job: name -> dict(scene, frames|route, shots, sav, vars, cover_hook, timeout)
def build_jobs(cover: bool):
    jobs = {}

    def add(name, scene, *, frames=None, route=None, shots=None, shot_every=None,
            sav=None, extra_vars=None, hook=False, timeout=240):
        jobs[name] = dict(
            scene=scene, frames=frames, route=route, shots=shots, shot_every=shot_every,
            sav=sav, extra_vars=extra_vars or [], hook=bool(cover and hook), timeout=timeout,
        )

    # 1. Title, Sound, Load (empty MC & real stress save)
    add("title", "title", frames=1400, hook=True)
    add("title_sound", "title_sound", frames=1500, hook=True)
    add("title_load_empty", "title_load", frames=1350, hook=True)
    add("title_load_sav", "title_load", frames=1450, sav="work/saves/stress_max.mcd", hook=True)
    add("stress_load_late", "title_load", frames=1450, sav="work/saves/stress_late.mcd", hook=True)

    # 2. Master select (scroll through masters + confirm Yes/No) & Monster select rosters
    add("select_master", "select_master",
        route="1350 -;8 down;40 -;8 down;40 -;8 down;40 -;8 down;40 -;8 circle;90 -",
        shots="1350,1440,1540,1660", hook=True)
    for st in (0, 10, 20, 33):
        add(f"select_monster_{st:02d}", f"select_monster_{st}", frames=1350, hook=True)

    # 3. Prep, Spellbook, Inspect, Discard
    add("prep_main", "prep_main", frames=1350, hook=True)
    add("prep_spellbook", "prep_spellbook", frames=1640, hook=True)
    add("prep_inspect", "prep_main", route=_PREP_BOOKS + _PREP_OPEN, shots="1520,1750", hook=True)
    add("prep_discard", "prep_main", route=_PREP_BOOKS + "8 down;30 -;" + _PREP_OPEN, shots="1520,1650", hook=True)

    # 4. Shop & Shopkeeper speech + Stress saves (max & zero & late)
    add("prep_shop", "prep_shop", frames=1550, hook=True)
    add("prep_shop_buy_orb", "prep_shop_buy_orb", frames=1900, hook=True)
    add("prep_shop_buy_book", "prep_shop_buy_book", frames=1950, hook=True)
    add("prep_shop_sell", "prep_shop_sell", frames=1950, hook=True)
    add("stress_max_books", "stress_max_books", frames=1700, hook=True)
    add("stress_max_shop", "stress_max_shop", frames=1950, hook=True)
    add("stress_zero_books", "stress_zero_books", frames=1750, hook=True)
    add("stress_zero_shop", "stress_zero_shop", frames=2100, hook=True)
    add("stress_late_prep", "stress_late_prep", frames=1640, hook=True)

    # 5. Battle HUD & Menus
    add("battle_s00", "battle_s00", frames=1600, hook=True)
    add("battle_unit_menu", "battle_unit_menu", frames=2460, hook=True)
    add("battle_info_menu", "battle_info_menu", frames=2680, hook=True)
    add("battle_unit_info", "battle_unit_info", frames=2800, hook=True)
    add("battle_system_menu", "battle_system_menu", frames=2720, hook=True)
    add("battle_config", "battle_config", frames=2900, hook=True)

    # 6. Flow screens (Game Over, Results, Inter-stage Save, Ending Illust)
    add("battle_gameover", "battle_gameover", frames=1800, hook=True)
    add("stage_results", "stage_results", frames=1800, hook=True)
    add("interstage_save", "interstage_save", route=_SAVE_ROUTE, shots="1350,1940,2540", hook=True)
    add("ending_illust", "ending_illust", frames=2450, hook=False)

    # 7. Ending Credits full roll (all 3 credits sheets + studio logo)
    add("ending_credits", "ending_credits", frames=15500, shot_every=250, hook=False, timeout=480)

    # 8. All 5 Narrations (capture multiple pages across each)
    for nname in ("narration_prologue", "narration_ch1", "narration_ch2", "narration_ch12", "narration_badend"):
        add(nname, nname,
            route="1600 -;8 circle;500 -;8 circle;500 -;8 circle;500 -",
            shots="1550,2100,2600,3100", hook=True)

    # 9. Live story events (real backgrounds, portraits, plain & speech boxes)
    for ev in ("event_s00_pre", "event_s00_post", "event_s12_pre", "event_s33_post", "event_tv_news"):
        add(ev, ev, frames=1850, hook=True)

    # 10. All 36 Mission Title & Clear-Condition Cards (MISTAI.BIN[000..035])
    # Shoot at frame 1180 (title centred before sliding out) and 1380 (Objectives screen)
    for c in range(36):
        add(f"card_{c:02d}", f"card_{c:02d}", frames=1400, shots="1180,1380", hook=False)

    # 11. Diegetic 3D Map Signs (stages 16, 18, 20, 23, 28; park is in event_tv_news)
    for st in (16, 18, 20, 23, 28):
        add(f"battle_{st:02d}", f"battle_{st}", frames=1650, hook=True)

    return jobs


def non_blank_credits(run_dir: Path) -> list[str]:
    """Select distinct credit text frames (skip pure-black and orb-burst frames)."""
    picked = []
    last_hash = None
    for p in sorted(run_dir.glob("f*.png")):
        w, h, ch, rows = sheet.read_png(p)
        if w < 100 or h < 100:
            continue
        # Credit text frames are white/grey text on black (very low saturation, <15% non-black pixels).
        # Orb burst frames have saturated red/green/blue/yellow pixels.
        bright = 0
        colorful = 0
        for row in rows[::4]:
            for x in range(0, w * ch, ch * 4):
                r, g, b = row[x], row[x + 1], row[x + 2]
                mx, mn = max(r, g, b), min(r, g, b)
                if mx > 120:
                    bright += 1
                    if mx - mn > 50:
                        colorful += 1
        if bright < 15:
            continue  # pure black
        if colorful > bright * 0.25 and bright > 80:
            continue  # orb burst / illustration
        hsh = hashlib.sha1(p.read_bytes()).hexdigest()[:12]
        if hsh != last_hash:
            last_hash = hsh
            picked.append(str(p))
    return picked


def make_sheet(paths: list[Path], out: Path, *, cols=2, zoom=2, crop=None):
    existing = [str(p) for p in paths if p.exists()]
    if not existing:
        print(f"WARN: no images for {out.name}", file=sys.stderr)
        return
    cmd = PY + [f"{SCRIPTS}/sheet.py", *existing, "--cols", str(cols), "--zoom", str(zoom), "--out", str(out)]
    if crop:
        cmd += ["--crop", crop]
    subprocess.run(cmd, cwd=ROOT, check=True)


def assemble_sheets(raw_dir: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    f = lambda job, name="final.png": raw_dir / job / name

    make_sheet([f("title"), f("title_sound"), f("title_load_empty"), f("title_load_sav")],
               out_dir / "ui_title.png", cols=2, zoom=2)
    make_sheet([f("select_master", n) for n in ("f001350.png", "f001440.png", "f001540.png", "f001660.png")],
               out_dir / "ui_select_master.png", cols=2, zoom=2)
    make_sheet([f(f"select_monster_{st:02d}") for st in (0, 10, 20, 33)],
               out_dir / "ui_select_monster.png", cols=2, zoom=2)
    make_sheet([f("prep_main"), f("prep_spellbook"), f("prep_inspect", "f001520.png"), f("prep_discard", "f001650.png")],
               out_dir / "ui_prep.png", cols=2, zoom=2)
    make_sheet([f("prep_shop"), f("prep_shop_buy_orb"), f("prep_shop_buy_book"),
                f("prep_shop_sell"), f("stress_zero_books"), f("stress_zero_shop")],
               out_dir / "ui_shop.png", cols=3, zoom=2)
    make_sheet([f("stress_max_books"), f("stress_max_shop"), f("stress_late_prep"), f("stress_load_late")],
               out_dir / "ui_stress.png", cols=2, zoom=2)
    make_sheet([f("battle_s00"), f("battle_unit_menu"), f("battle_info_menu"),
                f("battle_unit_info"), f("battle_system_menu"), f("battle_config")],
               out_dir / "ui_battle.png", cols=3, zoom=2)
    make_sheet([f("battle_gameover"), f("stage_results"), f("interstage_save", "f001350.png"),
                f("interstage_save", "f001940.png"), f("interstage_save", "f002540.png"), f("ending_illust")],
               out_dir / "ui_flow.png", cols=3, zoom=2)

    # Credits roll sheets: fixed frame schedule covering END21.BIN[001..004] so EN and JP match tile-for-tile
    credit_frames = [f("ending_credits", f"f{fr:06d}.png") for fr in (
        1500, 1750, 3000, 3250, 4500, 4750,
        5000, 5250, 5750, 6000, 6250, 6500,
        7750, 8000, 8750, 10500, 10750, 14000,
    )]
    for idx, start in enumerate(range(0, len(credit_frames), 6), 1):
        make_sheet(credit_frames[start:start + 6], out_dir / f"ui_credits_{idx:02d}.png", cols=3, zoom=2)

    # Narrations (all 5; ch2 fades in by frame 2100)
    make_sheet([f("narration_prologue", "f001550.png"), f("narration_prologue", "f002100.png"),
                f("narration_ch1", "f001550.png"), f("narration_ch2", "f002100.png")],
               out_dir / "narrations_1.png", cols=2, zoom=2)
    make_sheet([f("narration_ch12", "f001550.png"), f("narration_ch12", "f002100.png"),
                f("narration_badend", "f001550.png"), f("narration_badend", "f002100.png")],
               out_dir / "narrations_2.png", cols=2, zoom=2)

    # Live events (2x zoomed dialogue boxes + full frames)
    ev_names = ["event_s00_pre", "event_s00_post", "event_s12_pre", "event_s33_post"]
    make_sheet([f(n) for n in ev_names], out_dir / "events_live.png", cols=2, zoom=2)
    make_sheet([f(n) for n in ev_names], out_dir / "events_live_dlg.png", cols=2, zoom=2, crop="0,20,320,105")

    # All 36 Mission Cards (6 sheets of 6 at 2x zoom = 1920x960, crystal clear!) + Objectives sheet
    for g in range(6):
        lo, hi = g * 6, g * 6 + 5
        make_sheet([f(f"card_{c:02d}", "f001180.png") for c in range(lo, hi + 1)],
                   out_dir / f"cards_{lo:02d}_{hi:02d}.png", cols=3, zoom=2)
    make_sheet([f(f"card_{c:02d}", "f001380.png") for c in (0, 4, 20, 27, 31, 35)],
               out_dir / "cards_objectives.png", cols=3, zoom=2)

    # Diegetic 3D Map Signs (6 stages)
    make_sheet([f("event_tv_news"), f("battle_16"), f("battle_18"),
                f("battle_20"), f("battle_23"), f("battle_28")],
               out_dir / "maps_signs.png", cols=3, zoom=2)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=DEFAULT_ROM, help="Disc .cue to tour")
    ap.add_argument("--out", default="work/qa/tour", help="Output directory for contact sheets")
    ap.add_argument("--raw", help="Raw per-scene run directory (default: <out>_raw)")
    ap.add_argument("--cover", help="If set, enable textcover_hook.lua and copy logs + strings.tsv here")
    ap.add_argument("--jobs", type=int, default=4, help="Parallel emulator workers")
    ap.add_argument("--only", nargs="*", help="Only run these job names")
    ap.add_argument("--resume", action="store_true", help="Skip jobs whose done marker matches current ROM+warp")
    ap.add_argument("--sheets-only", action="store_true", help="Skip emulator runs and only rebuild sheets")
    a = ap.parse_args(argv)

    out_dir = Path(a.out)
    raw_dir = Path(a.raw) if a.raw else Path(f"{a.out}_raw")
    raw_dir.mkdir(parents=True, exist_ok=True)
    jobs = build_jobs(bool(a.cover))
    selected = a.only if a.only else list(jobs)

    if not a.sheets_only:
        rom_path = Path(a.rom).resolve()
        rom_bin = rom_path.with_suffix(".bin")
        rom_stat = rom_bin.stat() if rom_bin.exists() else rom_path.stat()
        warp_hash = hashlib.sha1((ROOT / "tools/debug/warp.lua").read_bytes()).hexdigest()[:12]
        base_key = f"{rom_path.name}:{rom_stat.st_size}:{int(rom_stat.st_mtime)}:{warp_hash}:{bool(a.cover)}"

        def run_one(name):
            spec = jobs[name]
            jdir = raw_dir / name
            jdir.mkdir(parents=True, exist_ok=True)
            cmd = PY + [f"{SCRIPTS}/emu.py", str(rom_path), "--out", str(jdir),
                        "--script", "tools/debug/warp.lua", "--var", f"SCENE='{spec['scene']}'"]
            if spec["hook"]:
                cmd += ["--debugger", "--script", "tools/debug/textcover_hook.lua"]
            for v in spec["extra_vars"]:
                cmd += ["--var", v]
            if spec["sav"]:
                cmd += ["--sav", str(ROOT / spec["sav"])]
            if spec["route"]:
                cmd += ["--route-str", spec["route"]]
            if spec["frames"]:
                cmd += ["--frames", str(spec["frames"])]
            if spec["shots"]:
                cmd += ["--shots", spec["shots"]]
            if spec["shot_every"]:
                cmd += ["--shot-every", str(spec["shot_every"])]
            rc = pool.run_cmd(cmd, jdir / "emu.log", timeout=spec["timeout"])
            if rc == 0 and a.cover and spec["hook"] and (jdir / "log.txt").exists():
                cdir = Path(a.cover) / "tour" / name
                cdir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(jdir / "log.txt", cdir / "log.txt")
            return rc

        res = pool.run_pool(
            selected, run_one, workers=a.jobs,
            key=(lambda n: f"{base_key}:{jobs[n]}") if a.resume else None,
            marker=(lambda n: raw_dir / n / "done") if a.resume else None,
            cost=lambda n: jobs[n]["frames"] or 2500,
        )
        failed = {k: v for k, v in res.items() if v.startswith("FAIL")}
        ok_n = sum(v == "ok" for v in res.values())
        skip_n = sum(v == "skipped" for v in res.values())
        print(f"tour {a.rom}: {ok_n} ok, {skip_n} skipped, {len(failed)} failed", flush=True)
        if failed:
            for k, v in sorted(failed.items()):
                print(f"  {k}: {v}", file=sys.stderr)
            return 1

    if a.cover and (ROOT / "build/strings.tsv").exists():
        cdir = Path(a.cover) / "tour"
        cdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "build/strings.tsv", cdir / "strings.tsv")

    assemble_sheets(raw_dir, out_dir)
    print(f"sheets written to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
