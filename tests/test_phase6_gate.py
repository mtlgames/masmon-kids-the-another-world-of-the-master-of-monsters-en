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
import flow  # noqa: E402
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

    def test_a_finding_is_open_until_its_english_changes_and_a_minor_note_until_it_is_answered(self):
        (self.folder / "x.report.md").write_text(self.REPORT, encoding="utf-8")
        quiet = {"story_gate": lambda: ({}, []), "chapter_files": lambda synopsis: ({}, set()), "unseen": dict}
        with mock.patch.multiple(batches, **quiet), mock.patch.object(gfx, "check", list):
            text = "\n".join(batches.evidence({"exe_1007F8": {"en": "Bus"}}))
            self.assertIn("exe_1007F8: finding open", text)
            self.assertIn("pre_000001: Minor note without an answer", text)
            (Path(self.folder).parents[1] / "docs").mkdir()
            (Path(self.folder).parents[1] / "docs/polish.md").write_text("- [x] `pre_000001` - kept: taste\n", encoding="utf-8")
            self.assertEqual(batches.evidence({"exe_1007F8": {"en": "Bus Stop"}}), [])


class Story(unittest.TestCase):
    def test_a_chapter_missing_from_the_manifest_fails(self):
        """The chapter file and every pairs report stay: only the manifest row goes, or points elsewhere."""
        names = ["01_one.txt", "02_two.txt"]
        rows = [[n[:-4], f"work/qa/story/chapters/{n}", "sha", "0"] for n in names]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(batches, "ROOT", Path(tmp)):
            manifest = Path(tmp) / "work/qa/story/manifest.tsv"
            manifest.parent.mkdir(parents=True)

            def problems(rows):
                manifest.write_text("".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
                return "\n".join(batches.story_rows(names))
            self.assertEqual(problems(rows), "")
            self.assertIn("02_two: not in", problems(rows[:1]))
            self.assertIn("02_two: not in", problems([rows[0], ["02_two", *rows[0][1:]]]))
            self.assertIn("03_old: in the manifest", problems([*rows, ["03_old", *rows[0][1:]]]))

    def test_the_whole_check_sees_the_missing_row(self):
        real, dropped = batches.read_tsv, "07_chapter_7_the_way_home"
        with (mock.patch.object(batches, "read_tsv", lambda path: [r for r in real(path) if r[0] != dropped]),
              mock.patch.object(gfx, "check", list)):
            self.assertIn(f"story: {dropped}: not in", "\n".join(batches.evidence(batches.index())))


class Branches(unittest.TestCase):
    """tools/flow.py on the farewells and endings, read from the bytecode."""

    @classmethod
    def setUpClass(cls):
        cls.labels = {}
        for chunk in (62, 64, 65):
            label = "all routes"
            for row in flow.labelled(chunk, next(es for path, _, es in batches.docs() if path.stem == f"comd_{chunk:03}")):
                if isinstance(row, str):
                    label = row
                else:
                    cls.labels[row["id"]] = label

    def test_the_jumps_split_every_case_once(self):
        for labels in flow.JUMPS.values():
            self.assertEqual(sum(labels.values()), flow.EVERY)

    def test_farewells_need_who_leaves(self):
        self.assertEqual(self.labels["comd_024F70"], "if Yuko is here")
        self.assertEqual(self.labels["comd_0252FC"], "if Crank is here, at least two of Bolt, Barl, Reamer are here")
        self.assertEqual(self.labels["comd_0253D0"], "if Crank and Yuko are here")
        self.assertEqual(self.labels["comd_0253E0"], "if Crank or Yuko is here")

    def test_a_scene_ends_with_its_branch(self):
        self.assertEqual(self.labels["comd_0270F0"], "if Crank and Yuko are gone")
        self.assertEqual(self.labels["comd_027120"], "if Crank or Yuko is here")
        self.assertEqual(self.labels["comd_0271C0"], "all routes")

    def test_a_label_does_not_reach_into_the_next_scene(self):
        rows = dict(batches.story(batches.ROOT / "docs/synopsis.md"))["Chapter 7 The Way Home"]
        first = next(i for i, r in enumerate(rows) if not isinstance(r, str) and r["id"] == "comd_028004")
        self.assertEqual(rows[first - 1], "if Agnera is here")

    def test_a_branch_after_the_end_command_keeps_its_condition(self):
        self.assertEqual(self.labels["comd_0279D8"], "if Agnera is here")
        self.assertEqual(self.labels["comd_027B68"], "if Agnera is gone")

    def test_shared_dialogue_after_a_choice_is_not_an_alternative(self):
        self.assertEqual(self.labels["comd_024C90"], "if Belle and Agnera are gone")
        self.assertEqual(self.labels["comd_024CB0"], "all routes")

    def test_the_last_alternative_is_not_shared(self):
        self.assertEqual(self.labels["comd_024A9C"], "in all other cases")
        self.assertEqual(self.labels["comd_024AB0"], "all routes")

    def test_a_line_no_command_shows_says_so(self):
        self.assertIn("unused", self.labels["comd_024A64"])


class Graphics(unittest.TestCase):
    def test_a_label_without_english_fails(self):
        """The rows and rects stay, only the English cell is empty: clearing the Japanese is no translation."""
        rects = [("hud", "2,194,28,12"), ("book", "7,23,123,14"), *(("roster30", f"143,{y},80,15") for y in range(0, 144, 16))]
        real, empty = gfx.table, {rect: " " * (n % 2) for n, rect in enumerate(rects)}
        with mock.patch.object(gfx, "table", lambda name: [[*r[:3], empty.get(tuple(r[:2]), r[3]), *r[4:]] if name == "labels.tsv" else r
                                                           for r in real(name)]):
            text = "\n".join(gfx.check())
        for sheet, rect in rects:
            self.assertIn(f"{sheet} {rect}: no English", text)

    def test_an_erasure_needs_its_reason(self):
        real = gfx.table
        with mock.patch.object(gfx, "table", lambda name: [r[:2] if name == "erased.tsv" else r for r in real(name)]):
            text = "\n".join(gfx.check())
        self.assertIn("talk1 111,160,16,13: no English", text)
        self.assertIn("no English label stands in for 個", text)

    def test_a_card_without_english_fails(self):
        real = gfx.table
        with mock.patch.object(gfx, "table", lambda name: [[r[0], "", *r[2:]] if name == "cards.tsv" and int(r[0]) == 3 else r
                                                           for r in real(name)]):
            self.assertIn("card03: a title or condition has no English", "\n".join(gfx.check()))

    def test_a_label_missing_from_the_tables_fails(self):
        rows = [("roster30", f"143,{y},80,15") for y in range(0, 144, 16)] + [("book", "7,23,123,14"), ("roster18", "0")]
        with mock.patch.object(gfx, "table", without(*rows)):
            text = "\n".join(gfx.check())
        for want in ("モンスターモンスタ1 is still there", "モンスターモンスタ9 is still there", "呪文書ロッパー",
                     "roster18 (160, 0, 64, 16): 100% of the original row 0"):
            self.assertIn(want, text)


if __name__ == "__main__":
    unittest.main()
