"""Rebuild the verified MasMon Kids disc as build/masmon_kids_en.bin + .cue."""
import hashlib
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import check_rom
import disc

TOOLS = disc.ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
OUTPUT = disc.ROOT / "build"
IMAGE = "masmon_kids_en.bin"
CUE = "masmon_kids_en.cue"


def rebuild(output: Path, edit=None) -> Path:
    """Run edit(tree) on a fresh extraction, or leave the files untouched for identity."""
    check_rom.check()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        # The XML resolves 'tree' relative to itself. Keep the two together.
        subprocess.run([TOOLS / "dumpsxiso.exe", "-q", "-x", "tree", "-s", "layout.xml",
                        disc.BIN.with_suffix(".cue")], cwd=tmp, check=True)
        if edit is not None:
            edit(Path(tmp) / "tree")
        subprocess.run([TOOLS / "mkpsxiso.exe", "-q", "-y", "-o", IMAGE, "-c", CUE,
                        "layout.xml"], cwd=tmp, check=True)
        for name in (IMAGE, CUE):
            (Path(tmp) / name).replace(output / name)
    return output / IMAGE


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--marker", action="store_true", help="Install the English font and ID probes")
    parser.add_argument("--en", action="store_true", help="The English patch")
    args = parser.parse_args()
    edit = None
    if args.en:
        import insert
        edit = insert.install
    elif args.marker:
        import marker
        edit = marker.install
    image = rebuild(OUTPUT, edit)
    with image.open("rb") as f:
        print(f"{image.name}  {image.stat().st_size:,} bytes  SHA-1 {hashlib.file_digest(f, 'sha1').hexdigest()}")
    print(image.with_suffix(".cue"))
