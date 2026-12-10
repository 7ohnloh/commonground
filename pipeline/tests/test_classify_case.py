"""Tests for classify.py's case-study mode (deep dives), with a fake Claude client (no key, no cost).

Run: python3 -m unittest discover pipeline/tests
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import classify as cl  # noqa: E402

try:
    import openpyxl
    HAVE_XLSX = True
except ImportError:
    HAVE_XLSX = False

FEATURES = ["Whole complex (general)", "Location & access", "SkyPark"]
TAG_HEADER = ["Comment ID", "Feature"] + cl.CASE_VALUES + ["Evidence (exact words)", "Tagged by"]


def make_sheet(path, comments, tags=()):
    """A small sheet with the MBS sheet's tabs and headers (and its Tagged by dropdown)."""
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = openpyxl.Workbook()
    c = wb.active
    c.title = "Comments"
    c.append(["ID", "Side", "Comment / text", "Source", "Link", "Date", "Added by", "Notes", "Voice type (experts)"])
    for row in comments:
        c.append(row)
    t = wb.create_sheet("Tags")
    t.append(TAG_HEADER)
    for row in tags:
        t.append(row)
    f = wb.create_sheet("Features")
    f.append(["Feature", "What it is", "Where it's from"])
    for name in FEATURES:
        f.append([name, f"About {name}", "test"])
    dd = wb.create_sheet("Dropdown options")
    for i, v in enumerate(["Team (Claude)", "Me"], 1):
        dd[f"F{i}"] = v
    dv = DataValidation(type="list", formula1="'Dropdown options'!$F$1:$F$2")
    dv.add("N2:N470")
    t.add_data_validation(dv)
    wb.save(path)


def tag_row(cid, feature, evidence, **marks):
    row = [cid, feature] + [None] * 10 + [evidence, "Me"]
    for v, p in marks.items():
        row[2 + cl.CASE_VALUES.index(v.replace("_", " "))] = p
    return row


def reply(results, stop="end_turn"):
    return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=json.dumps({"results": results}))],
                           usage=SimpleNamespace(input_tokens=100, cache_read_input_tokens=50, output_tokens=20))


class Clean(unittest.TestCase):
    def test_rows_need_known_feature_marks_and_copied_evidence(self):
        text = "Stunning facade, but the queue at the SkyPark was a massive bottleneck."
        rows = [
            {"feature": "SkyPark", "marks": [{"value": "Functional", "polarity": "-"}], "evidence": "massive bottleneck",
             "doubtful": False, "doubt_reason": ""},
            {"feature": "Whole complex (general)", "marks": [{"value": "Aesthetic", "polarity": "+"}],
             "evidence": "stunning FACADE", "doubtful": True, "doubt_reason": "facade of which part?"},
            {"feature": "Casino", "marks": [{"value": "Social", "polarity": "-"}], "evidence": "Stunning", "doubtful": False},
            {"feature": "SkyPark", "marks": [], "evidence": "queue", "doubtful": False},
            {"feature": "SkyPark", "marks": [{"value": "Wellbeing", "polarity": "-"}], "evidence": "made up", "doubtful": False},
        ]
        out, dropped = cl.clean_case_rows(rows, text, FEATURES)
        self.assertEqual(dropped, 3)
        self.assertEqual(out[0], {"feature": "SkyPark", "marks": {"Functional": "-"}, "evidence": "massive bottleneck", "doubt": ""})
        self.assertEqual(out[1]["evidence"], "Stunning facade", "case-insensitive match keeps the text's own words")
        self.assertEqual(out[1]["doubt"], "facade of which part?")

    def test_polarity_reads_the_minus_sign(self):
        self.assertEqual([cl.polarity_of(v) for v in ("+", cl.MINUS, "-", " + ", "x", None)], ["+", "-", "-", "+", None, None])

    def test_chunks_respect_the_text_budget(self):
        cs = [{"id": str(i), "text": "x" * n} for i, n in enumerate([3000, 3000, 3000, 9000, 100])]
        self.assertEqual([[c["id"] for c in ch] for ch in cl.case_chunks(cs, budget=8000)], [["0", "1"], ["2"], ["3"], ["4"]])

    def test_schema_limits_features_and_values(self):
        s = cl.case_schema(FEATURES)["properties"]["results"]["items"]["properties"]["rows"]["items"]["properties"]
        self.assertEqual(s["feature"]["enum"], FEATURES)
        self.assertEqual(s["marks"]["items"]["properties"]["value"]["enum"], cl.CASE_VALUES)


class Compare(unittest.TestCase):
    def test_counts_each_comment_once_per_value_and_feature(self):
        ref = {"P-01": [{"feature": "SkyPark", "marks": {"Aesthetic": "+"}},
                        {"feature": "SkyPark", "marks": {"Aesthetic": "+", "Wellbeing": "-"}}],
               "P-02": [{"feature": "Location & access", "marks": {"Functional": "+"}}]}
        pred = {"P-01": [{"feature": "SkyPark", "marks": {"Aesthetic": "+", "Wellbeing": "+"}}],
                "P-02": [{"feature": "Whole complex (general)", "marks": {"Functional": "+", "Social": "+"}}]}
        rep = cl.compare_tags(ref, pred, ["P-01", "P-02"])
        self.assertEqual((rep["value"]["tp"], rep["value"]["fp"], rep["value"]["fn"]), (3, 1, 0))
        self.assertEqual((rep["value_polarity"]["tp"], rep["value_polarity"]["fp"], rep["value_polarity"]["fn"]), (2, 2, 1))
        self.assertEqual((rep["feature"]["tp"], rep["feature"]["fp"], rep["feature"]["fn"]), (1, 1, 1))
        self.assertEqual(rep["per_value"]["Aesthetic"], {"reference": 1, "script": 1, "both": 1})


@unittest.skipUnless(HAVE_XLSX, "openpyxl not installed")
class Sheet(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.src = self.dir / "test-sheet.xlsx"
        make_sheet(self.src, [
            ["P-01", "Public", "Stunning views from the SkyPark, worth every penny.", "Google Reviews", None, None, "Me", None, None],
            ["P-02", "Public", "Staff were rude at check-in.", "Google Reviews", None, None, "Me", "Old note.", None],
            ["E-01", "Expert", "The towers define the skyline of the new downtown.", "Journal", None, None, "Me", None, "Critic"],
        ], [tag_row("E-01", "Whole complex (general)", "define the skyline", Contextual="+")])

    def test_read_sheet(self):
        s = cl.read_case_sheet(self.src)
        self.assertEqual([c["id"] for c in s["comments"]], ["P-01", "P-02", "E-01"])
        self.assertEqual([f["name"] for f in s["features"]], FEATURES)
        self.assertEqual(s["tags"][0]["marks"], {"Contextual": "+"})

    def test_examples_cover_and_stay_deterministic(self):
        s = cl.read_case_sheet(self.src)
        ex = cl.pick_examples(s, k=5)
        self.assertEqual([e["id"] for e in ex], ["E-01"], "only tagged comments can be examples")
        self.assertEqual(ex[0]["rows"][0]["marks"], [{"value": "Contextual", "polarity": "+"}])
        self.assertEqual(cl.pick_examples(s, k=5, exclude={"E-01"}), [])

    def test_write_appends_rows_and_keeps_the_original(self):
        results = {
            "P-01": {"rows": [{"feature": "SkyPark", "marks": {"Contextual": "+", "Economic": "-"},
                               "evidence": "worth every penny", "doubt": "irony?"}], "untagged_note": ""},
            "P-02": {"rows": [], "untagged_note": "service and staff only"},
        }
        dst = self.dir / "out.xlsx"
        s = cl.read_case_sheet(self.src)
        n = cl.write_case_sheet(self.src, dst, results, [c for c in s["comments"] if c["id"] in results])
        self.assertEqual(n, 1)
        wb = openpyxl.load_workbook(dst)
        t = wb["Tags"]
        header = [c.value for c in t[1]]
        self.assertEqual(header[-1], cl.CASE_CHECK_HEADER)
        row = {h: t.cell(row=3, column=i + 1).value for i, h in enumerate(header)}
        self.assertEqual((row["Comment ID"], row["Feature"], row["Contextual"], row["Economic"]), ("P-01", "SkyPark", "+", cl.MINUS))
        self.assertEqual((row["Tagged by"], row[cl.CASE_CHECK_HEADER]), (cl.CASE_TAGGED_BY, "irony?"))
        self.assertEqual(wb["Comments"]["H3"].value, "Old note. classify.py left it untagged: service and staff only")
        self.assertEqual(wb["Dropdown options"]["F3"].value, cl.CASE_TAGGED_BY)
        self.assertEqual(t.data_validations.dataValidation[0].formula1, "'Dropdown options'!$F$1:$F$3")
        self.assertEqual(len(cl.read_case_sheet(self.src)["tags"]), 1, "the original sheet is unchanged")

    def test_tagger_end_to_end_with_fake_client(self):
        s = cl.read_case_sheet(self.src)
        system = cl.case_system_prompt("Test Sands", s["features"], cl.pick_examples(s))
        self.assertIn("SkyPark", system)
        self.assertIn("define the skyline", system, "examples are in the prompt")
        calls = []

        def create(**kw):
            calls.append(kw)
            batch = json.loads(kw["messages"][0]["content"].split("\n\n", 1)[1])
            return reply([{"id": c["id"], "untagged_note": "" if "SkyPark" in c["text"] else "staff only",
                           "rows": [{"feature": "SkyPark", "marks": [{"value": "Economic", "polarity": "+"}],
                                     "evidence": "worth every penny", "doubtful": False, "doubt_reason": ""}]
                           if "SkyPark" in c["text"] else []} for c in batch])

        client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))
        tag = cl.make_case_tagger("Test Sands", s["features"], system)
        out, _ = tag(client, s["comments"][:2])
        self.assertEqual(out["P-01"]["rows"][0]["marks"], {"Economic": "+"})
        self.assertEqual(out["P-02"], {"rows": [], "dropped": 0, "untagged_note": "staff only"})
        kw = calls[0]
        self.assertEqual(kw["output_config"]["effort"], cl.CASE_EFFORT)
        self.assertEqual(kw["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(json.loads(kw["messages"][0]["content"].split("\n\n", 1)[1])[0]["side"], "Public")

    def test_export_then_import_without_api(self):
        s = cl.read_case_sheet(self.src)
        todo = [c for c in s["comments"] if c["id"] != "E-01"]
        out = self.dir / "export"
        cl.export_case("test", "Test Sands", "RULES", todo, out)
        self.assertIn("Answer format", (out / "rules.md").read_text())
        self.assertEqual([c["id"] for c in json.loads((out / "batch_01.json").read_text())], ["P-01", "P-02"])
        (out / "answer_01.json").write_text(json.dumps({"results": [
            {"id": "P-01", "untagged_note": "", "rows": [
                {"feature": "SkyPark", "marks": [{"value": "Aesthetic", "polarity": "+"}], "evidence": "Stunning views",
                 "doubtful": False, "doubt_reason": ""},
                {"feature": "SkyPark", "marks": [{"value": "Economic", "polarity": "+"}], "evidence": "not there",
                 "doubtful": False, "doubt_reason": ""}]},
            {"id": "P-02", "untagged_note": "staff only", "rows": []},
            {"id": "P-99", "rows": []}]}))
        cache = {}
        cl.import_case(out, todo, s["features"], cache, lambda c: c["id"])
        self.assertEqual(cache["P-01"]["rows"][0]["marks"], {"Aesthetic": "+"})
        self.assertEqual(cache["P-01"]["dropped"], 1)
        self.assertEqual(cache["P-02"]["untagged_note"], "staff only")
        self.assertNotIn("P-99", cache)


if __name__ == "__main__":
    unittest.main()
