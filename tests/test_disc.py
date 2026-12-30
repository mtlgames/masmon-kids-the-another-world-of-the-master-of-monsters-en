"""The disc reader finds the game's files, and the dump is the supported one."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import disc  # noqa: E402


@unittest.skipUnless(disc.BIN.is_file(), "requires the original disc")
class Disc(unittest.TestCase):
    def test_dump_hash(self):
        check_rom.check()

    def test_boot_file(self):
        with open(disc.BIN, "rb") as f:
            files = {name: (lba, size) for name, lba, size in disc.listing(f)}
            self.assertEqual(len(files), 18)
            self.assertIn(b"SLPS_014.26", disc.read(f, *files["SYSTEM.CNF"]))
            self.assertEqual(disc.read(f, *files["SLPS_014.26"])[:8], b"PS-X EXE")


if __name__ == "__main__":
    unittest.main()
