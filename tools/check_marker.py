"""Phase 5. Rebuild the marker disc, verify inserted bytes and cold-boot the width tour."""
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build
import disc
import extract
import latin
import marker
import windows
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import sheet  # noqa: E402

RUN = marker.OUT / "run"
CUE = build.OUTPUT / build.CUE
PY = [sys.executable, "-X", "utf8"]
SKILL = PY + ["tools/skill.py"]
TERRAIN = "Guard Boot|"  # the widest terrain name's length, to the last visible column


def check_disc(image):
    patches = marker.patches()
    with image.open("rb") as f:
        for name, sector, size in disc.listing(f):
            if name not in patches:
                continue
            data = disc.read(f, sector, size if name != extract.PRE else 42 * disc.USER)
            for pos, raw in patches.pop(name).items():
                if data[pos:pos+len(raw)] != raw:
                    raise ValueError(f"{name} {pos:x}: marker missing from rebuilt track")
            if name == extract.EXE:
                for off, font in ((0xe9900, latin.bitmap()), (0xe8800, latin.compact())):
                    if data[off:off+len(font)] != font:
                        raise ValueError(f"missing font at {off:x}")
    if patches:
        raise ValueError(f"missing game files: {list(patches)}")


def commands():
    def emu(job, scene, frames, *extra):
        cmd = SKILL + ["emu.py", CUE, "--out", RUN / job]
        if scene:
            cmd.extend(["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'"])
        cmd.extend(["--frames", str(frames)] if isinstance(frames, int) else ["--route-str", frames])
        return cmd + list(extra)

    yield emu("battle", "battle_unit_info", 2800, "--debugger", "--script",
              "tools/debug/boxes.lua", "--shots", "2250")
    yield emu("labels", "battle_unit_info", 2800, "--script", "tools/debug/poke_labels.lua",
              "--var", f"TERRAIN='{TERRAIN}'", "--shots", "2250")
    yield PY + ["tools/debug/view_strings.py", "--rom", CUE, "--out", RUN / "viewer",
                "--tsv", marker.OUT / "stress.tsv", "--frames", "3900", "--sheet"]
    for plate in range(1, 4):
        yield emu(f"fields/{plate}", "narration_ch1", 1330, "--debugger",
                  "--script", "tools/debug/fields.lua", "--var", f"PLATE={plate}",
                  "--var", f"FIELDS='{(marker.OUT / 'fields.tsv').as_posix()}'")
    yield emu("smoke", None, 1500, "--smoke")
    yield emu("event", "event_s00_pre", 1970)
    yield emu("narration", "narration_ch1", 2480)
    yield emu("config", "battle_config", 2900)
    yield emu("shop", "prep_shop_buy_book", 1950)
    yield emu("units", "prep_spellbook", 1640)
    first = "1260 -;8 circle;90 -;8 down;30 -;"
    last = "8 circle;90 -;8 down;30 -;8 circle;90 -;8 circle;90 -"
    yield emu("inspect", "prep_main", first + last, "--shots", "1520")
    yield emu("discard", "prep_main", first + "8 down;30 -;" + last, "--shots", "1520,1650")
    yield emu("save", "interstage_save",
              "1300 -;8 circle;650 -;8 circle;240 -;8 circle;150 -;8 circle;450 -",
              "--shots", "1940,2540")


def run(cmd):
    subprocess.run(cmd, cwd=disc.ROOT, check=True)


def check_ink(shot, x, y, label, tiny=False):
    """Match the actual glyph strokes in a 1:1 PCSX frame. Catch repeated/wrong glyphs."""
    _, _, channels, pixels = sheet.read_png(shot)
    glyphs = latin.SMALL if tiny else latin.ROWS
    pitch = 4 if tiny else 6
    for i, char in enumerate(label):
        rows = glyphs.split()[ord(char)-32]
        for dy, bits in enumerate(rows):
            for dx in range(pitch-1):
                if int(bits, 32) & (1 << (pitch-2-dx)):
                    # PCSX repeats texels at the joins between screen quads.
                    col, row = x + i*pitch + dx, y + dy
                    if shot.name.startswith("fields"):
                        col += col >= 168
                        row += row >= 126
                    if shot.parent.name == "viewer":
                        row += (row >= 56) + (row >= 94)
                    col *= channels
                    if min(pixels[row][col:col+3]) < 145:
                        raise ValueError(f"{shot}: missing {char!r} at {x+i*pitch+dx},{y+dy}")


def verify():
    tags = {e["id"]: tag for _, e, tag in marker.records()}
    if len(tags) != 2730 or len(set(tags.values())) != len(tags):
        raise ValueError("incomplete or duplicate marker IDs")
    labels = (marker.OUT / "fields.tsv").read_text(encoding="utf-8").splitlines()
    for n, line in enumerate(labels):
        key, width, raw, group = line.split("\t")
        if group != "data_save_hdr":
            check_ink(RUN / f"fields/{1+n//8}/fields{1+n//8}.png", 40, 56+16*(n%8),
                      bytes.fromhex(raw)[:-1].decode())
    for i, key in enumerate(("comd_000004", "comd_00C198", "comd_006284", "comd_0170E4"), 1):
        for page, lines in ((1, 4), (2, 1)):
            shot = RUN / "viewer" / f"{i:04d}_{key}_p{page}.png"
            for j in range(lines):
                check_ink(shot, 112, 40+16*j, marker.ruler(tags[key], 27) + "|")
    check_ink(RUN / "event/final.png", 112, 40, f"[{tags['comd_000004']}]")
    check_ink(RUN / "battle/final.png", 32, 136, f"[{tags['exe_0EFEEC']}]", tiny=True)
    check_ink(RUN / "labels/f002250.png", 180, 216, TERRAIN, tiny=True)
    check_ink(RUN / "narration/final.png", 40, 56, f"[{tags['exe_0EC6AC']}]")
    card = (RUN / "save/memcard1.mcd").read_bytes()
    title = marker.patches()[extract.EXE][0xD5D14]
    if card[8192:8196+len(title)] != b"SC\x12\x02" + title:
        raise ValueError("marker title missing in game-written card")
    print(f"{len(tags)} unique IDs, {len(windows.limits())} groups, card header and glyph probes OK")
    run(SKILL + ["boxes.py", marker.OUT / "text.tsv", windows.BOXES])


def main():
    run(PY + ["-m", "unittest", "tests.test_extract", "tests.test_marker"])
    image = build.rebuild(build.OUTPUT, marker.install)
    check_disc(image)
    with image.open("rb") as f:
        print("Marker SHA-1", hashlib.file_digest(f, "sha1").hexdigest(), flush=True)
    windows.export(marker.OUT / "text.tsv")
    windows.stress_fields(marker.OUT / "fields.tsv")
    marker.viewer_list(marker.OUT / "stress.tsv")
    # Do not allow a previous successful viewer shot to satisfy a failed run.
    for cmd in commands():
        folder = Path(cmd[cmd.index("--out")+1])
        for pattern in ("*.png", "memcard1.mcd"):
            for old in folder.glob(pattern):
                old.unlink()
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run, commands()))
    verify()


if __name__ == "__main__":
    main()
