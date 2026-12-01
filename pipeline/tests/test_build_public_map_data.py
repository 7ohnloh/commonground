"""Tests for pipeline/build_public_map_data.py. Run: python3 -m unittest discover pipeline/tests"""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_public_map_data as bp  # noqa: E402

ORDER = ["aesthetic", "economic", "wellbeing"]


def cg():
    return {"dims": ["Aesthetic", "Economic", "Wellbeing"],
            "buildings": [
                {"id": "fc", "name": "Fortune Centre", "area": "ROCHOR", "P": 50, "pub": [10, 20, 30], "E": 0, "exp": [0, 0, 0]},
                {"id": "other", "name": "Other", "area": "ROCHOR", "P": 40, "pub": [4, 4, 4], "E": 1, "exp": [1, 0, 0]},
                {"id": "home", "name": "A House", "area": "TANGLIN", "P": 3, "pub": [1, 1, 1], "private": True},
            ],
            "areas": [{"id": "ROCHOR", "P": 90, "pub": [14, 24, 34], "E": 1, "exp": [1, 0, 0]},
                      {"id": "TANGLIN", "P": 0, "pub": [0, 0, 0], "E": 0, "exp": [0, 0, 0]}]}


def m(bid, tags=None, status="kept", group="public"):
    out = {"building_id": bid, "group": group, "filter": {"status": status}, "text": "x"}
    if tags is not None:
        out["tags"] = [{"dimension": t, "polarity": "+", "evidence": "x"} for t in tags]
    return out


class Counts(unittest.TestCase):
    def test_only_kept_public(self):
        c = bp.public_counts([m("fc"), m("fc"), m("fc", status="removed"), m("fc", group="expert")], ORDER)
        self.assertEqual(c, {"fc": (2, None)}, "no tags yet: total only")

    def test_tagged_comments_give_real_values(self):
        c = bp.public_counts([m("fc", ["aesthetic", "wellbeing"]), m("fc", ["wellbeing", "wellbeing"]), m("fc", [])], ORDER)
        self.assertEqual(c["fc"], (3, [1, 0, 2]), "a comment counts once per value")

    def test_partly_tagged_building_is_not_treated_as_tagged(self):
        self.assertEqual(bp.public_counts([m("fc", ["aesthetic"]), m("fc")], ORDER)["fc"], (2, None))


class Apply(unittest.TestCase):
    def test_real_total_with_sample_pattern_scaled(self):
        data = cg()
        bp.apply(data, {"fc": (100, None)}, ORDER, log=lambda *a: None)
        fc = data["buildings"][0]
        self.assertEqual((fc["P"], fc["pub"], fc["pubReal"]), (100, [20, 40, 60], True))
        self.assertNotIn("pubTagged", fc)
        self.assertEqual(data["buildings"][1]["P"], 40, "other buildings untouched")
        self.assertNotIn("pubReal", data["buildings"][1])
        rochor = data["areas"][0]
        self.assertEqual((rochor["P"], rochor["pub"]), (140, [24, 44, 64]), "area moves by the building's change")
        self.assertEqual((fc["E"], fc["exp"]), (0, [0, 0, 0]), "expert side untouched")

    def test_tagged_values_replace_sample(self):
        data = cg()
        bp.apply(data, {"fc": (3, [1, 0, 2])}, ORDER)
        fc = data["buildings"][0]
        self.assertEqual((fc["P"], fc["pub"], fc.get("pubTagged")), (3, [1, 0, 2], True))

    def test_running_twice_changes_nothing(self):
        data = cg()
        bp.apply(data, {"fc": (100, None)}, ORDER)
        once = copy.deepcopy(data)
        changed_b, changed_a = bp.apply(data, {"fc": (100, None)}, ORDER)
        self.assertEqual(data, once)
        self.assertEqual((changed_b, changed_a), ([], []))

    def test_private_home_never_gets_public_numbers(self):
        data = cg()
        bp.apply(data, {"home": (9, None)}, ORDER)
        self.assertEqual(data["buildings"][2]["P"], 3)
        self.assertNotIn("pubReal", data["buildings"][2])
        self.assertEqual(data["areas"][1]["P"], 0)

    def test_area_smaller_than_its_buildings_never_goes_negative(self):
        data = cg()
        data["areas"][0]["P"], data["areas"][0]["pub"] = 10, [1, 1, 1]  # sample area < its buildings
        bp.apply(data, {"fc": (3, [1, 0, 2])}, ORDER)
        self.assertEqual((data["areas"][0]["P"], data["areas"][0]["pub"]), (3, [1, 0, 2]))
        once = copy.deepcopy(data)
        bp.apply(data, {"fc": (3, [1, 0, 2])}, ORDER)
        self.assertEqual(data, once, "running again changes nothing")

    def test_scaled_never_exceeds_total(self):
        self.assertEqual(bp.scaled([10, 0], 10, 3), [3, 0])
        self.assertEqual(bp.scaled([5, 5], 0, 7), [0, 0])


if __name__ == "__main__":
    unittest.main()
