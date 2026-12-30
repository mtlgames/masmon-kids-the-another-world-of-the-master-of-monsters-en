"""Phase 3 gate. A missing disc or missing build tools must fail this check."""
import filecmp
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import disc  # noqa: E402


class Identity(unittest.TestCase):
    def test_roundtrip(self):
        with TemporaryDirectory() as tmp:
            image = build.rebuild(Path(tmp))
            self.assertTrue(filecmp.cmp(disc.BIN, image, shallow=False),
                            "rebuilt raw track differs from the verified original")
            original = disc.BIN.with_suffix(".cue").read_text(encoding="ascii")
            expected = original.replace(disc.BIN.name, image.name)
            self.assertEqual(image.with_suffix(".cue").read_text(encoding="ascii"), expected)

    def test_repack_uses_edited_tree(self):
        # A stale XML source path could pass the identity test while ignoring edits.
        marker = b"MasMon test edit"

        def edit(tree):
            with (tree / "COMD.BIN").open("r+b") as f:
                f.write(marker)

        with TemporaryDirectory() as tmp:
            image = build.rebuild(Path(tmp), edit)
            with image.open("rb") as f:
                lba = next(lba for name, lba, _ in disc.listing(f) if name == "COMD.BIN")
                self.assertEqual(disc.read(f, lba, len(marker)), marker)
