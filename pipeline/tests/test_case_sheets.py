"""Tests for case_build_sheet.py and case_export_sheet.py on a small template (no real sheets, no network).

Run: python3 -m unittest discover pipeline/tests
"""

import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    import openpyxl
    HAVE_XLSX = True
except ImportError:
    HAVE_XLSX = False

VALUES = ["Aesthetic", "Functional", "Place attachment", "Social", "Cultural",
          "Environmental", "Economic", "Technical", "Wellbeing", "Contextual"]


def make_template(path):
    """The MBS sheet's tabs and the parts the scripts touch, with MBS-like content to be replaced."""
    wb = openpyxl.Workbook()
    c = wb.active
    c.title = "Comments"
    c.append(["ID", "Side", "Comment / text", "Source", "Link", "Date", "Added by", "Notes", "Voice type (experts)"])
    c.append(["P-01", "Public", "Old MBS comment", "Google Reviews", None, None, "Me", None, None])
    t = wb.create_sheet("Tags")
    t.append(["Comment ID", "Feature"] + VALUES + ["Evidence (exact words)", "Tagged by"])
    t.append(["P-01", "SkyPark", "+"] + [None] * 9 + ["Old", "Me"])
    f = wb.create_sheet("Features")
    f.append(["Feature", "What it is", "Where it's from"])
    for name in ("Whole complex (general)", "SkyPark", "Casino"):
        f.append([name, "MBS part", "PDA"])
    b = wb.create_sheet("Building facts")
    b.append(["Fact", "Section", "Said by", "Source", "Compared with the site's context card"])
    b.append(["Mixed-use integrated resort", "Where", "PDA", "PDA 2011", "ok"])
    s = wb.create_sheet("Summary")
    s["B5"] = "Top 10 features (most data and most interesting first)"
    for col, h in zip("BCDEFGH", ["Feature", "Total comments", "Public", "Expert", "Finding", "Share", "What the data shows"]):
        s[f"{col}6"] = h
    s["B7"], s["H7"] = "SkyPark", "MBS text about the SkyPark"
    s["B8"], s["H8"] = "Casino", "MBS text about the casino"
    s["B18"] = "The building's values"
    for col, h in zip("BCDEFGH", ["Value", "Public", "Expert", "P+-", "E+-", "Finding", "What the data shows"]):
        s[f"{col}19"] = h
    for i, v in enumerate(VALUES):
        s[f"B{20 + i}"], s[f"H{20 + i}"] = v, f"MBS text about {v}"
    s["B30"] = "Caveat: only 11 expert texts."
    s["B33"] = "MBS case study: summary"
    dd = wb.create_sheet("Dropdown options")
    for i, (a, d) in enumerate([("Jury", "Whole complex (general)"), ("Critic", "SkyPark"), (None, "Casino")], 1):
        dd[f"A{i}"], dd[f"D{i}"] = a, d
    wb.save(path)


@unittest.skipUnless(HAVE_XLSX, "openpyxl not installed")
class BuildAndExport(unittest.TestCase):
    def setUp(self):
        import case_build_sheet
        import case_export_sheet
        self.build, self.export = case_build_sheet, case_export_sheet
        self.dir = Path(tempfile.mkdtemp())
        self.template = self.dir / "mbs-sheet.xlsx"
        make_template(self.template)
        self.csv = self.dir / "comments_test-centre.csv"
        with self.csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, ["group", "source", "date", "link", "counts?", "text", "comment id"])
            w.writeheader()
            w.writerow({"group": "public", "source": "HappyCow", "date": "2025-01-01", "link": "https://x/1",
                        "counts?": "yes", "text": "Quiet upstairs, cheap food.", "comment id": "hc-1"})
            w.writerow({"group": "public", "source": "HappyCow", "date": "2025-01-02", "link": "https://x/2",
                        "counts?": "no (off_topic)", "text": "Laksa was nice.", "comment id": "hc-2"})
        self.settings = {"building": "Test Centre", "building_id": "test-centre", "public_only": True,
                         "features": [{"name": "Whole building (general)", "description": "All of it", "source": "test"},
                                      {"name": "Upper floors", "description": "Upstairs", "source": "test"}],
                         "out_dir": str(self.dir / "out"), "feature_parts": {"Upper floors": ["decks"]},
                         "explorer_parts": {"decks": ["Upper floors"], "site": ["Whole building (general)"]}}

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_build_replaces_mbs_content(self):
        out = self.dir / "test-centre-sheet.xlsx"
        self.build.build("test-centre", self.settings, self.template, self.csv, out)
        wb = openpyxl.load_workbook(out)
        c = wb["Comments"]
        self.assertEqual([x.value for x in c[2]][:4], ["P-01", "Public", "Quiet upstairs, cheap food.", "HappyCow"])
        self.assertIsNone(c["A3"].value, "only comments the map counts")
        self.assertEqual(c["H2"].value, "map id hc-1")
        self.assertEqual(wb["Tags"].max_row, 1 if wb["Tags"]["A2"].value is None else 2)
        self.assertIsNone(wb["Tags"]["A2"].value)
        self.assertEqual([r[0].value for r in wb["Features"].iter_rows(min_row=2) if r[0].value],
                         ["Whole building (general)", "Upper floors"])
        self.assertIsNone(wb["Building facts"]["A2"].value)
        self.assertEqual([wb["Dropdown options"][f"D{i}"].value for i in (1, 2, 3)],
                         ["Whole building (general)", "Upper floors", None])
        self.assertEqual(wb["Dropdown options"]["A1"].value, "Jury", "other dropdown columns untouched")
        s = wb["Summary"]
        self.assertEqual((s["B7"].value, s["H7"].value, s["H8"].value), (None, None, None))
        self.assertEqual((s["B20"].value, s["H20"].value), ("Aesthetic", None))
        self.assertTrue(s["B30"].value.startswith("Caveat: public comments only"))
        self.assertEqual(s["B33"].value, "Test Centre case study: summary")

    def test_summary_and_export_after_tagging(self):
        out = self.dir / "test-centre-sheet.xlsx"
        self.build.build("test-centre", self.settings, self.template, self.csv, out)
        wb = openpyxl.load_workbook(out)
        t = wb["Tags"]
        for row in (["P-01", "Upper floors", None, None, None, None, None, None, None, None, "+", None, "Quiet upstairs", "C"],
                    ["P-01", "Whole building (general)"] + [None] * 6 + ["+", None, None, None, "cheap food", "C"]):
            t.append(row)
        wb.save(out)
        self.build.fill_summary(out)
        self.assertEqual(openpyxl.load_workbook(out)["Summary"]["B7"].value, "Whole building (general)")

        (self.dir / "case_studies").mkdir()
        (self.dir / "case_studies" / "test-centre.json").write_text(json.dumps(self.settings), encoding="utf-8")
        old = self.export.SETTINGS
        self.export.SETTINGS = self.dir / "case_studies"
        try:
            self.export.main("test-centre", str(out))
        finally:
            self.export.SETTINGS = old
        res = self.dir / "out"
        tags = json.loads((res / "tags.json").read_text())
        self.assertEqual([(x["feature"], x["parts"]) for x in tags],
                         [("Upper floors", ["decks"]), ("Whole building (general)", [])])
        kf = json.loads((res / "keyfindings.json").read_text())
        self.assertEqual([x["feature"] for x in kf["features"]], ["Whole building (general)", "Upper floors"])
        self.assertIsNone(kf["features"][0]["text"])
        self.assertEqual(len(kf["values"]), 10)
        meta = json.loads((res / "meta.json").read_text())
        self.assertEqual(meta["feature_parts"], {"Upper floors": ["decks"]})



@unittest.skipUnless(HAVE_XLSX, "openpyxl not installed")
class FetchComments(unittest.TestCase):
    """case_build_sheet writes the building's CSV straight from pipeline/raw/ (no pull in tests)."""

    def setUp(self):
        import case_build_sheet
        self.m = case_build_sheet
        self.dir = Path(tempfile.mkdtemp())
        self.old = (self.m.RAW, self.m.EXPORTS)
        self.m.RAW, self.m.EXPORTS = self.dir, self.dir / "exports"

    def tearDown(self):
        self.m.RAW, self.m.EXPORTS = self.old
        shutil.rmtree(self.dir)

    def test_writes_only_this_building(self):
        mentions = [
            {"id": "a1", "building_id": "mbs", "group": "public", "source": "google", "text": "Big hotel.",
             "filter": {"status": "kept"}},
            {"id": "b1", "building_id": "other", "group": "public", "source": "google", "text": "Elsewhere.",
             "filter": {"status": "kept"}},
        ]
        (self.dir / "filtered.json").write_text(json.dumps(mentions), encoding="utf-8")
        old = self.m.award_texts
        self.m.award_texts = lambda bid: [{"id": "award-pda-2011-1", "source": "PDA", "date": "2011", "link": "https://x",
                                           "text": "A fine building."}, {"id": "award-dup", "source": "PDA", "date": "2011",
                                                                         "link": "", "text": "Big  hotel."}]
        try:
            out = self.m.fetch_comments("mbs", pull=False)
        finally:
            self.m.award_texts = old
        with out.open(encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["comment id"] for r in rows], ["a1", "award-pda-2011-1"])  # duplicate text left out
        self.assertEqual(rows[0]["counts?"], "yes")
        self.assertEqual((rows[1]["group"], rows[1]["counts?"]), ("expert", "yes"))

    def test_award_texts(self):
        awards = [{"name": "Test Hall", "y": "2020", "src": "pda", "level": "Design of the Year", "url": "u", "cite": "Bold and civic."},
                  {"name": "Test Hall", "y": "2021", "src": "sia", "level": "Merit", "url": "", "cite": ""}]
        real = json.loads((Path(__file__).resolve().parents[2] / "src/artifact/data/cg.json").read_text(encoding="utf-8"))["buildings"]
        got = self.m.award_texts("th", awards, real + [{"id": "th", "name": "Test Hall", "area": "X"}])
        self.assertEqual([(g["text"], g["date"]) for g in got], [("Bold and civic.", "2020")])
        self.assertIn("President's Design Award", got[0]["source"])

    def test_no_raw_data(self):
        self.assertIsNone(self.m.fetch_comments("mbs", pull=False))

    def test_unknown_building_stops(self):
        (self.dir / "filtered.json").write_text("[]", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.m.fetch_comments("nope", pull=False)


if __name__ == "__main__":
    unittest.main()
