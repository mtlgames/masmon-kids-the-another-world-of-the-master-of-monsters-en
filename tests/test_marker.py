"""Fast source checks for the marker build. The cold boots live in check_marker.py."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import extract  # noqa: E402
import latin  # noqa: E402
import marker  # noqa: E402
import windows  # noqa: E402


class Markers(unittest.TestCase):
    def test_fonts(self):
        normal, tiny = latin.bitmap(), latin.compact()
        self.assertEqual(len(normal), 95*22)
        self.assertEqual(len(tiny), 95*32)
        self.assertFalse(any(normal[:22] + tiny[:32]))
        self.assertFalse(any(byte & 7 for byte in normal))
        self.assertFalse(any(byte & 0xf0 for byte in tiny[1::2]))
        for i in range(1, 95):
            self.assertTrue(any(normal[i*22:i*22+22]))
            self.assertTrue(any(tiny[i*32:i*32+32]))

    def test_ids_and_ranges(self):
        rows = list(marker.records())
        self.assertEqual(len(set(t for _, _, t in rows)), 2730)
        patches = marker.patches()
        seen = {key.split("#")[0] for key, *_ in windows.rows()}
        self.assertEqual(seen, {e["id"] for _, e, _ in rows})
        for name, e, tag in rows:
            raw = patches[name][e["offset"]]
            self.assertEqual(len(raw), len(extract.japanese().encode(e["jp"])), e["id"])
            if e["box"] in windows.SPEECH:
                self.assertTrue(raw.rstrip(b"\0").endswith(b"\2"))
                self.assertIn(tag, windows.marker_text(e, tag))
        self.assertEqual(patches[extract.EXE][0xEC590][8:], b"\x82O\x82O\1")
        self.assertNotIn(0x399c, patches[extract.EXE])
        self.assertNotIn(0x11cc4, patches[extract.PRE])
        self.assertEqual(len(patches[extract.PRE][0x1864]), 3)

    def test_control_arguments(self):
        rows = list(marker.records())
        for _, e, tag in rows:
            if e["box"] not in windows.SPEECH | {"data_prologue"}:
                continue
            raw = marker.probe(e, tag)
            want = [extract.japanese().encode(p) for p in marker.COMMAND.findall(e["jp"])]
            got = []
            i = 0
            while i < len(raw):
                b = raw[i]
                n = {22: 2, 26: 2, 27: 3}.get(b, 1)
                if 0 < b < 32:
                    got.append(raw[i:i+n])
                i += n
            self.assertEqual(got, want, e["id"])
