"""case_draw_explorer.py: a small synthetic 3D model becomes an explorer drawing with every part the page needs."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import case_draw_explorer as dx

SQ = [[0, 0], [20, 0], [20, 20], [0, 20]]
SITE = {"id": "test", "view_from_deg": 200, "parts": [{"key": "tower", "label_at": [10, 10, 30]}],
        "shapes": [{"part": "base", "ring": SQ, "min_height_m": 0, "height_m": 10, "tone": "glass"},
                   {"part": "tower", "ring": [[5, 5], [15, 5], [15, 15], [5, 15]], "min_height_m": 10, "height_m": 40},
                   {"part": "context", "ring": [[30, 30], [40, 30], [40, 40], [30, 40]], "min_height_m": 0, "height_m": 15}]}
SETTINGS = {"building": "Test Block", "explorer": {
    "order": ["tower", "base", "access"], "model_parts": {"tower": ["tower"], "base": ["base"], "access": []},
    "names": {"tower": ["The tower", "Tower"], "base": ["The base", "Base"], "access": ["Access", "Access"], "site": ["Whole", "Whole"]},
    "offsets_m": {"tower": -10, "base": 0, "access": 10},
    "roads": [{"name": "Test Road", "edge": [[0, 0], [20, 0]], "side": 1, "offset": 6, "width": 6}]}}


class DrawTest(unittest.TestCase):
    def test_parts_and_constants(self):
        out = dx.draw("test", SETTINGS, SITE)
        self.assertEqual(out["order"], ["tower", "base", "access"])
        for k in ("box", "off", "col", "anch", "side"):
            self.assertEqual(set(out[k]), set(out["order"]), k)
        for pid in out["order"]:
            self.assertIn(f'data-p="{pid}"', out["svg"])
        self.assertIn("Test Road", out["svg"])
        self.assertIn('class="k-gl"', out["svg"])           # glass tone
        self.assertLess(out["off"]["tower"], 0)
        self.assertGreater(out["off"]["access"], 0)
        b = out["box"]["tower"]; self.assertTrue(b[0] < b[2] and b[1] < b[3])
        self.assertEqual(out["names"]["site"][0], "Whole")

    def test_missing_part_fails(self):
        bad = {**SETTINGS, "explorer": {**SETTINGS["explorer"], "model_parts": {"tower": ["nope"], "base": ["base"], "access": []}}}
        with self.assertRaises(SystemExit):
            dx.draw("test", bad, SITE)


if __name__ == "__main__":
    unittest.main()
