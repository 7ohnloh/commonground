"""Tests for the explorer card picks (case_picks.py) and the map sync (case_sync_map.py).

Small synthetic data only: python3 -m unittest discover -s pipeline/tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import case_picks as cp  # noqa: E402
import case_sync_map as csm  # noqa: E402
import build_map_data  # noqa: E402

VALUES = ["Aesthetic", "Functional", "Social"]
FINDINGS = {"parts": [{"part": "roof", "label": "Public only", "features": [{"feature": "Green roof"}]},
                      {"part": "site", "label": "Shared", "features": [{"feature": "Whole place"}]}]}
FEATURES = [{"name": "Green roof", "description": "The lawn on top"}, {"name": "Whole place", "description": "In general"}]
TAGS = [
    {"comment_id": "P-01", "side": "Public", "feature": "Green roof", "values": {"Social": "+"}, "quote": "Great for picnics on the grass"},
    {"comment_id": "P-02", "side": "Public", "feature": "Green roof", "values": {"Social": "-", "Functional": "-"}, "quote": "No shade at all"},
    {"comment_id": "E-01", "side": "Expert", "feature": "Whole place", "values": {"Aesthetic": "+"}, "quote": "A fine civic work"},
]


class Picks(unittest.TestCase):
    def setUp(self):
        self.parts = cp.parts_of(FINDINGS, TAGS, FEATURES, VALUES, {"names": {"roof": ["The green roof", "Roof"]}})

    def test_parts(self):
        roof = self.parts[0]
        self.assertEqual((roof["name"], roof["features"][0]["description"]), ("The green roof", "The lawn on top"))
        self.assertEqual(roof["counts"]["public"]["comments"], 2)
        self.assertEqual(roof["counts"]["public"]["values"]["Social"], {"positive": 1, "negative": 1})
        self.assertEqual(len(roof["quotes"]), 2)

    def test_check_keeps_good_picks(self):
        ok, bad = cp.check({"parts": {"roof": {"about": "The lawn on top.", "keys": ["Social", "Functional"],
                                               "q": [["P-01", "Great for picnics"], ["P-02", "No shade"]]}}}, self.parts, VALUES)
        self.assertEqual(bad, [])
        self.assertEqual(ok["roof"]["keys"], ["Social", "Functional"])
        self.assertEqual(len(ok["roof"]["q"]), 2)

    def test_check_drops_bad_picks(self):
        ok, bad = cp.check({"parts": {
            "roof": {"about": "x" * (cp.MAX_ABOUT + 1), "keys": ["Aesthetic", "Wellbeing"], "q": [["E-01", "A fine"], ["P-01", "Made up words"]]},
            "nope": {"about": "?"}}}, self.parts, VALUES)
        self.assertNotIn("roof", ok)  # nothing in it passed
        self.assertEqual(len(bad), 6)  # about too long, Aesthetic not on roof, Wellbeing not a value, 2 quotes, unknown part


class SyncMap(unittest.TestCase):
    DIMS = ["Aesthetic", "Functional"]
    META = {"counts": {"public_comments": 10, "expert_texts": 2},
            "by_value": {"Aesthetic": {"public": {"comments": 6}, "expert": {"comments": 2}},
                         "Functional": {"public": {"comments": 3}, "expert": {"comments": 0}}}}

    def cg(self, private=False):
        return {"buildings": [{"id": "b", "name": "B", "area": "A", "P": 4, "E": 1, "pub": [1, 1], "exp": [1, 0], **({"private": True} if private else {})},
                              {"id": "o", "name": "O", "area": "A", "P": 5, "E": 0, "pub": [2, 2], "exp": [0, 0]}],
                "areas": [{"id": "A", "P": 9, "E": 1, "pub": [3, 3], "exp": [1, 0]}]}

    def test_counts(self):
        self.assertEqual(csm.case_counts(self.META, self.DIMS), (10, 2, [6, 3], [2, 0]))

    def test_apply_moves_building_and_area(self):
        cg = self.cg()
        self.assertTrue(csm.apply(cg, "b", *csm.case_counts(self.META, self.DIMS)))
        b, a = cg["buildings"][0], cg["areas"][0]
        self.assertEqual((b["P"], b["E"], b["pub"], b["exp"], b["pubTagged"], b["expReal"]), (10, 2, [6, 3], [2, 0], True, True))
        self.assertEqual((a["P"], a["E"], a["pub"], a["exp"]), (15, 2, [8, 5], [2, 0]))
        self.assertEqual(csm.apply(cg, "b", *csm.case_counts(self.META, self.DIMS)), [])  # second run: nothing to do

    def test_private_home_leaves_area(self):
        cg = self.cg(private=True)
        csm.apply(cg, "b", *csm.case_counts(self.META, self.DIMS))
        self.assertEqual(cg["areas"][0]["P"], 9)

    def test_map_scripts_keep_every_case_study(self):
        for bid in ("mbs", "fortune-centre", "bamk", "mbar", "espl"):
            self.assertIn(bid, build_map_data.CASE_STUDY)


if __name__ == "__main__":
    unittest.main()
