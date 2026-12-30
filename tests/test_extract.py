"""Phase 4 gate. Compare the checked-in sources to the original raw track."""
import json
import re
import struct
import sys
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract as x  # noqa: E402
from debug.view_strings import parse_comd_strings  # noqa: E402


class Extraction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = x.originals()
        cls.docs = dict(x.documents(cls.files))
        cls.exe = cls.files[x.EXE]

    def test_committed_roundtrip(self):
        seen = set()
        counts = Counter()
        sizes = Counter()
        refs = Counter()
        for group, expected in self.docs.items():
            doc = json.loads((x.SCRIPT / f"{group}.json").read_text(encoding="utf-8"))
            self.assertEqual({k: v for k, v in doc.items() if k != "entries"},
                             {k: v for k, v in expected.items() if k != "entries"})
            name = doc["file"]
            data = self.files[name]
            for row, source in zip(doc["entries"], expected["entries"], strict=True):
                key = row["id"]
                self.assertNotIn(key, seen)
                seen.add(key)
                for field in ("id", "offset", "ptr", "jp"):
                    self.assertEqual(row[field], source[field], key)
                pos = row["offset"]
                raw = data[pos:pos + source["max"]]
                self.assertEqual(x.japanese().encode(row["jp"]), raw, key)
                self.assertEqual(x.japanese().decode(raw, length=len(raw)), (row["jp"], len(raw)), key)
                self.assertNotIn("[", row["jp"], key)
                for ptr in row["ptr"]:
                    address, = struct.unpack_from("<I", data, ptr)
                    self.assertEqual(address, x.BASE[name] + pos - doc.get("start", 0), key)
                counts[name] += 1
                sizes[name] += len(raw)
                refs[name] += len(row["ptr"])
        self.assertEqual(counts, {x.EXE: 900, x.PRE: 361, x.COMD: 1203, x.CHR: 283})
        self.assertEqual(sizes, {x.EXE: 17001, x.PRE: 11638, x.COMD: 54194, x.CHR: 8019})
        self.assertEqual(refs, {x.EXE: 840, x.PRE: 256, x.COMD: 1203, x.CHR: 283})

    def test_static_coverage(self):
        for name in (x.EXE, x.PRE):
            data = self.files[name]
            covered = bytearray(len(data))
            starts = set()
            for group, spans in x.POOLS[name].items():
                rows = iter(self.docs[group]["entries"])
                for start, stop in spans:
                    pos = start
                    while pos < stop:
                        row = next(rows)
                        self.assertEqual(row["offset"], pos, group)
                        starts.add(pos)
                        end = pos + row["max"]
                        self.assertLessEqual(end, stop)
                        self.assertEqual(data[end - 1], 31 if group == "data_hero_vars" else 2)
                        self.assertFalse(any(covered[pos:end]))
                        covered[pos:end] = b"\1" * (end - pos)
                        pos = min(stop, (end + 4) & ~3)
                        self.assertFalse(any(data[end:pos]), f"{name} gap at {end:#x}")
                self.assertIsNone(next(rows, None))
            for group, (start, stride, count) in x.FIXED[name].items():
                rows = self.docs[group]["entries"]
                self.assertEqual(len(rows), count)
                for i, row in enumerate(rows):
                    pos = start + stride * i
                    starts.add(pos)
                    self.assertEqual((row["offset"], row["max"]), (pos, stride))
                    self.assertFalse(any(covered[pos:pos + stride]))
                    covered[pos:pos + stride] = b"\1" * stride

            # The unaligned match in the shop coordinates straddles two records.
            inside = {(ptr, target) for target, refs in x.static_pointers(name, data).items()
                      if covered[target] and target not in starts for ptr in refs}
            self.assertEqual(inside, {(0x12BC7, 0x14001)} if name == x.PRE else set())

            # Independent run scan over the original, including code and fixed
            # records. Inspect every apparent run outside the extracted bytes.
            exclusions = ([(0xD7B58, 0xEA8DC), (0x100004, 0x100050)]  # font and SDK table
                          if name == x.EXE else [])
            hits = [m.start() for m in re.finditer(rb"(?:[\x81-\x98][\x40-\xfc]){3,}", data)
                    if not all(covered[m.start():m.end()])
                    and not any(lo <= m.start() < hi for lo, hi in exclusions)]
            # Numeric parameter arrays and a sequence of 0x7eXX tile indices.
            self.assertEqual(hits, [0xD744A, 0xD7456] if name == x.EXE else [0x12872])
            # Include isolated counters like PRE 0x1864. The only other matches
            # are sra instructions in the main executable.
            for m in re.finditer(rb"[\x81-\x98][\x40-\xfc]\x02\x00", data):
                pos = m.start()
                if pos % 4 or covered[pos] or any(a <= pos < b for a, b in exclusions):
                    continue
                self.assertEqual(name, x.EXE)
                self.assertIn(m[0], (b"\x83\x80\x02\0", b"\x83\x88\x02\0", b"\x83\x90\x02\0"))

    def test_dialogue_coverage(self):
        for name, table, step, total in [(x.COMD, 0xED0F4, 8, 68), (x.CHR, 0x42D0, 4, 34)]:
            chunks = list(x.chunks(self.exe, name, self.files[name]))
            self.assertEqual(len(chunks), total)
            for n, (index, start, block) in enumerate(chunks):
                # Independent EXE directory gives the first table boundary.
                address, = struct.unpack_from("<I", self.exe, table + step * n)
                boundary = address - x.BASE[name]
                group = f"{name.split('.')[0].lower()}_{index:03d}"
                if name == x.COMD and index == 63:
                    self.assertNotIn(group, self.docs)
                    self.assertEqual(block[4:].rstrip(b"\0"), bytes.fromhex("160d000004200180"))
                    continue
                rows = self.docs[group]["entries"]
                self.assertEqual(rows[0]["ptr"], [start + boundary])
                cursor = 4
                remaining = bytearray(block)
                for i, row in enumerate(rows):
                    pos = row["offset"] - start
                    ptr = row["ptr"][0] - start
                    if name == x.COMD:
                        self.assertEqual(ptr, boundary + 4 * i)
                        self.assertEqual(pos, cursor)
                    else:
                        self.assertGreaterEqual(pos, cursor)
                    end = pos + row["max"]
                    self.assertEqual(block[end - 1], 2)
                    cursor = (end + 4) & ~3
                    self.assertFalse(any(block[end:cursor]))
                    remaining[pos:end] = bytes(end - pos)
                    remaining[ptr:ptr + 4] = bytes(4)
                if name == x.COMD:
                    self.assertEqual(cursor, boundary)
                else:
                    # CHR can interleave command words and second quote pools.
                    self.assertLess(max(remaining[4:]), 0x81, group)
                self.assertNotRegex(remaining, rb"[\x81-\x98][\x40-\xfc]\x02", group)
                self.assertNotRegex(remaining, rb"(?:[\x81-\x98][\x40-\xfc]){2}", group)

    def test_viewer_preserves_portrait_argument(self):
        strings = parse_comd_strings(self.files[x.COMD], self.exe, 3)
        self.assertEqual(len(strings), 5)
        self.assertEqual(strings[1][1], b"\x16\x02" + "・・・\x01一応、エンケルの部下よ。\x02".encode("cp932"))

    def test_dump_protects_existing_work(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            existing = path / "pre_menu.json"
            existing.write_text("translated", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                x.dump(self.docs.items(), path)
            self.assertEqual(existing.read_text(encoding="utf-8"), "translated")
            self.assertEqual(list(path.iterdir()), [existing])
