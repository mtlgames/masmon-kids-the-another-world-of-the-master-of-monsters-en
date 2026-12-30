"""`batches.py check` and `gfx.py check` fail on unfinished work: blank English, open findings, unread text, Japanese
left in the graphics."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402
import gfx  # noqa: E402


def without(*dropped):
    """gfx.table() minus the label and roster rows whose first cells are `dropped`."""
    real = gfx.table
    return lambda name: [r for r in real(name) if name == "survey.tsv" or tuple(r[:2]) not in dropped]


class Text(unittest.TestCase):
    def test_blank_english_fails(self):
        entries = batches.index()
        entries["comd_000004"]["en"] = ""
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(batches.check_all(entries, batches.glossary(), False), 1)
        self.assertIn("comd_000004: no English", out.getvalue())


class Reviews(unittest.TestCase):
    REPORT = ("### Issues\n#### Critical\nNone.\n#### Important\n- `exe_1007F8` - a stop, not `exe_000001`\n"
              "1. **`comd_000004`**: flat\n\n`pre_0147F0` - no bullet, like `exe_000002`\n#### Minor\n- `pre_000001` - taste\n### Assessment\nNeeds fixes\n")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(mock.patch.object(batches, "ROOT", Path(tmp.name)))
        self.folder = Path(tmp.name) / "work/review"
        self.folder.mkdir(parents=True)
        (self.folder / "x.txt.hashes").write_text(f"exe_1007F8\t{batches.digest('Bus')}\n", encoding="utf-8")

    def test_findings_are_the_critical_and_important_ids(self):
        path = self.folder / "x.report.md"
        path.write_text(self.REPORT, encoding="utf-8")
        self.assertEqual(list(batches.findings(path)), ["exe_1007F8", "comd_000004", "pre_0147F0"])

    def test_pairs_without_a_finished_report_prove_nothing(self):
        self.assertEqual(list(batches.reports()), [])
        (self.folder / "x.report.md").write_text("### Issues\ncut off", encoding="utf-8")
        self.assertEqual(list(batches.reports()), [])
        (self.folder / "x.report.md").write_text(self.REPORT, encoding="utf-8")
        self.assertEqual(len(list(batches.reports())), 1)

    def test_a_finding_is_open_until_its_english_changes(self):
        (self.folder / "x.report.md").write_text(self.REPORT, encoding="utf-8")
        quiet = {"story_gate": lambda: ({}, []), "chapter_files": lambda synopsis: ({}, set()), "unseen": dict}
        with mock.patch.multiple(batches, **quiet), mock.patch.object(gfx, "check", list):
            self.assertIn("exe_1007F8: finding open", "".join(batches.evidence({"exe_1007F8": {"en": "Bus"}})))
            self.assertEqual(batches.evidence({"exe_1007F8": {"en": "Bus Stop"}}), [])


class Graphics(unittest.TestCase):
    def test_a_label_missing_from_the_tables_fails(self):
        rows = [("roster30", f"143,{y},80,15") for y in range(0, 144, 16)] + [("book", "7,23,123,14"), ("roster18", "0")]
        with mock.patch.object(gfx, "table", without(*rows)):
            text = "\n".join(gfx.check())
        for want in ("モンスターモンスタ1 is still there", "モンスターモンスタ9 is still there", "呪文書ロッパー",
                     "roster18 (160, 0, 64, 16): 100% of the original row 0"):
            self.assertIn(want, text)


if __name__ == "__main__":
    unittest.main()
