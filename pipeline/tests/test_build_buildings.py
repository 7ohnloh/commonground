"""Tests for pipeline/build_buildings.py. Run: python3 -m unittest discover pipeline/tests"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_buildings as bb  # noqa: E402

# Three buildings with real lat/lon (to fit the map), one without, one private.
CG = {"buildings": [
    {"id": "a", "name": "A", "x": 100.0, "y": 300.0, "lat": 1.30, "lon": 103.65, "area": "DOWNTOWN CORE",
     "type": "Hotel", "year": "1990", "arch": ""},
    {"id": "b", "name": "B", "x": 300.0, "y": 100.0, "lat": 1.40, "lon": 103.75, "area": "BISHAN",
     "type": "Park", "year": "", "arch": "X"},
    {"id": "c", "name": "C", "x": 500.0, "y": 200.0, "lat": 1.35, "lon": 103.85, "area": "BUKIT MERAH",
     "type": "Park", "year": "2000"},
    {"id": "bamk", "name": "Bishan-Ang Mo Kio Park", "x": 400.0, "y": 250.0, "area": "BISHAN",
     "type": "Park", "year": "2012", "arch": "Atelier Dreiseitl"},
    {"id": "house", "name": "A House", "x": 200.0, "y": 200.0, "area": "TANGLIN", "type": "House",
     "private": True},
]}


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.cg, self.out = root / "cg.json", root / "buildings.json"
        self.cg.write_text(json.dumps(CG), encoding="utf-8")
        self.patches = [mock.patch.object(bb, "CG", self.cg), mock.patch.object(bb, "OUT", self.out),
                        mock.patch.object(bb, "ROOT", root), mock.patch("builtins.print")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def build(self):
        bb.main()
        return {b["id"]: b for b in json.loads(self.out.read_text(encoding="utf-8"))}

    def test_fields_and_private_sites(self):
        out = self.build()
        self.assertNotIn("house", out)
        self.assertEqual(out["a"]["planning_area"], "Downtown Core")
        self.assertIsNone(out["a"]["architect"], "empty architect becomes null")
        self.assertIsNone(out["b"]["year_completed"], "empty year becomes null")
        self.assertEqual(out["c"]["year_completed"], 2000)
        self.assertEqual(out["bamk"]["aliases"], ["Bishan Park", "Bishan-AMK Park"])
        self.assertEqual(out["a"]["sources"], {"google_place_id": None, "tripadvisor_id": None})

    def test_estimates_missing_coordinates_from_map(self):
        out = self.build()
        self.assertEqual(out["a"]["coords"], "site")
        bamk = out["bamk"]
        self.assertEqual(bamk["coords"], "estimated")
        # x=400 sits between b (300 -> 103.75) and c (500 -> 103.85); y=250 between c and a
        self.assertAlmostEqual(bamk["lng"], 103.8, delta=0.02)
        self.assertAlmostEqual(bamk["lat"], 1.325, delta=0.03)

    def test_rerun_keeps_manual_and_google_data(self):
        out = self.build()
        out["bamk"].update(lat=1.3626, lng=103.8428, coords="google",
                           sources={"google_place_id": "P1", "tripadvisor_id": "T1"})
        out["bamk"]["aliases"].append("Kallang River park")
        self.out.write_text(json.dumps(list(out.values())), encoding="utf-8")

        again = self.build()["bamk"]
        self.assertEqual((again["lat"], again["lng"], again["coords"]), (1.3626, 103.8428, "google"))
        self.assertEqual(again["sources"], {"google_place_id": "P1", "tripadvisor_id": "T1"})
        self.assertIn("Kallang River park", again["aliases"])
        self.assertEqual(len(again["aliases"]), len(set(again["aliases"])), "no repeated aliases")

    def test_old_sample_file_is_ignored(self):
        self.out.write_text(json.dumps([{"id": "bamk", "sample": True, "aliases": ["junk"],
                                         "sources": {"google_place_id": "SAMPLE"}}]), encoding="utf-8")
        bamk = self.build()["bamk"]
        self.assertNotIn("junk", bamk["aliases"])
        self.assertIsNone(bamk["sources"]["google_place_id"])


if __name__ == "__main__":
    unittest.main()
