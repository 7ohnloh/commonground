"""Tests for the automatic case-study steps: feature drafting, the park drawing model and the runner helpers.

Small synthetic data only, no network: python3 -m unittest discover -s pipeline/tests
"""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import case_draft_features as cdf  # noqa: E402
import case_park_site as cps  # noqa: E402
import case_draw_explorer as cde  # noqa: E402
import run_case  # noqa: E402

TEMPLATE = json.loads((Path(__file__).resolve().parent.parent / "case_templates.json").read_text(encoding="utf-8"))
CG = {"buildings": [{"id": "pk", "name": "Test Park", "type": "Park"}, {"id": "bd", "name": "Test Hall", "type": "Civic"}]}
COMMENTS = [{"id": f"c{i}", "group": "public", "text": t} for i, t in enumerate([
    "Lovely river with otters", "The river was dirty", "Sat by the river all day", "Great playground for kids",
    "The playground is fun", "Kids love the playground", "McDonald's is nice"])] + [
    {"id": "e1", "group": "expert", "text": "The river was naturalised."}]


class Draft(unittest.TestCase):
    def test_init_settings(self):
        s = cdf.init_settings("pk", CG, COMMENTS)
        self.assertEqual((s["type"], s["public_only"], s["out_dir"]), ("park", False, "src/artifact/data/pk-case-study"))
        b = cdf.init_settings("bd", CG, COMMENTS[:2])
        self.assertEqual((b["type"], b["public_only"]), ("building", True))

    def test_check(self):
        s = cdf.init_settings("pk", CG, COMMENTS)
        ev = lambda *pairs: [{"id": i, "quote": q} for i, q in pairs]  # noqa: E731
        answer = {"features": [
            {"name": "The river", "kind": "place", "osm": "water", "description": "Water",
             "evidence": ev(("c0", "lovely river"), ("c1", "river was dirty"), ("e1", "naturalised"), ("c2", "not in text"))},
            {"name": "Playgrounds", "kind": "place", "osm": "play", "evidence": ev(("c3", "playground"), ("c4", "playground"), ("c5", "playground"))},
            {"name": "Food", "kind": "place", "osm": "facilities", "evidence": ev(("c6", "McDonald's"))},
            {"name": "Benches", "kind": "place", "evidence": ev(("c0", "river"), ("c1", "river"), ("c2", "river"))},
        ]}
        feats, notes = cdf.check(answer, s, TEMPLATE, COMMENTS)
        names = [f["name"] for f in feats]
        self.assertEqual(names[0], "Whole park (general)")            # general added first
        self.assertNotIn("Food", names)                               # 1 comment: dropped
        self.assertEqual(next(f for f in feats if f["name"] == "Benches")["kind"], "aspect")  # no osm layer
        self.assertEqual(next(f for f in feats if f["name"] == "The river")["osm"], "water")
        self.assertTrue(any("not found" in n for n in notes))
        self.assertTrue(any("Food" in n and "dropped" in n for n in notes))

    def test_max_features(self):
        s = cdf.init_settings("pk", CG, COMMENTS)
        answer = {"features": [{"name": f"F{i}", "kind": "aspect", "evidence": [{"id": f"c{j}", "quote": COMMENTS[j]["text"]} for j in range(3)]}
                               for i in range(15)]}
        feats, _ = cdf.check(answer, s, TEMPLATE, COMMENTS)
        self.assertEqual(len(feats), TEMPLATE["park"]["max_features"])


def node(lat, lon):
    return {"lat": lat, "lon": lon}


def square(lat, lon, d):
    pts = [node(lat - d, lon - d), node(lat - d, lon + d), node(lat + d, lon + d), node(lat + d, lon - d)]
    return pts + pts[:1]


def osm_data():
    """A 2 x 1 km park with a pond, a playground, a path that runs out of the park and a building outside it."""
    park = [node(1.350, 103.840), node(1.350, 103.858), node(1.359, 103.858), node(1.359, 103.840), node(1.350, 103.840)]
    return {"elements": [
        {"type": "way", "id": 1, "tags": {"leisure": "park", "name": "Test Park"}, "geometry": park},
        {"type": "way", "id": 2, "tags": {"natural": "water", "name": "Big Pond"}, "geometry": square(1.354, 103.845, 0.001)},
        {"type": "way", "id": 3, "tags": {"leisure": "playground"}, "geometry": square(1.356, 103.852, 0.0004)},
        {"type": "way", "id": 4, "tags": {"highway": "footway"}, "geometry": [node(1.3545, 103.842), node(1.3545, 103.850), node(1.3545, 103.870)]},
        {"type": "way", "id": 5, "tags": {"building": "yes"}, "geometry": square(1.370, 103.870, 0.0003)},
        {"type": "way", "id": 6, "tags": {"highway": "primary"}, "geometry": [node(1.351, 103.841), node(1.351, 103.857)]},
    ]}


class Park(unittest.TestCase):
    def setUp(self):
        self.settings = {"building": "Test Park", "building_id": "pk", "type": "park", "features": [
            {"name": "Whole park (general)", "kind": "aspect"},
            {"name": "The pond", "kind": "place", "osm": "water"},
            {"name": "Playgrounds", "kind": "place", "osm": "play"},
            {"name": "Food", "kind": "place", "osm": "facilities"},
            {"name": "Wildlife", "kind": "aspect"},
            {"name": "Location and access", "kind": "aspect"}]}

    def test_layer(self):
        self.assertEqual(cps.layer({"natural": "water"}, True), ("water", "area"))
        self.assertEqual(cps.layer({"waterway": "river"}, False), ("water", "line"))
        self.assertEqual(cps.layer({"highway": "cycleway"}, False), ("paths", "line"))
        self.assertEqual(cps.layer({"leisure": "dog_park"}, True), ("play", "area"))
        self.assertIsNone(cps.layer({"highway": "primary"}, False))
        self.assertIsNone(cps.layer({"building": "residential"}, True))

    def test_simplify_keeps_closed_rings(self):
        ring = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        self.assertGreaterEqual(len(cps.simplify(ring, 0.5)), 4)

    def test_box_clips(self):
        box = cps.Box([(0, 0), (100, 0), (100, 50), (0, 50)], 0)
        r = box.ring([(-50, 10), (50, 10), (50, 40), (-50, 40)])
        self.assertAlmostEqual(min(p[0] for p in r), 0, places=6)
        self.assertEqual(box.line([(-10, 5), (10, 5), (20, 5), (200, 5)]), [[(10, 5), (20, 5)]])

    def test_build(self):
        site, ex, parts, notes = cps.build(self.settings, osm_data(), {("way", 1)}, today="2026-12-10")
        self.assertEqual(ex["order"], ["play", "water", "access"])    # facilities had no shapes
        self.assertTrue(any("facilities" in n for n in notes))
        self.assertEqual(parts["water"], ["The pond"])
        self.assertEqual(parts["access"], ["Location and access"])
        self.assertIn("Food", parts["site"])                          # counted under the whole park
        self.assertIn("Wildlife", parts["site"])
        self.assertEqual(ex["labels"][0][0], "Big Pond")
        self.assertIn("paths", ex["model_parts"]["access"])           # drawn layer with no feature joins the ground
        kinds = {s["part"] for s in site["shapes"]}
        self.assertNotIn("facilities", kinds)                         # the building outside the park is left out
        path = [s for s in site["shapes"] if s["part"] == "paths"]
        east = max(p[0] for s in path for p in s["line"])
        west_edge, east_edge = min(p[0] for s in site["shapes"] if s["part"] == "boundary" for p in s["ring"]), \
            max(p[0] for s in site["shapes"] if s["part"] == "boundary" for p in s["ring"])
        self.assertLessEqual(east, east_edge + 1)                     # path clipped at the park edge
        self.assertGreater(east, west_edge)

    def test_draws(self):
        site, ex, parts, _ = cps.build(self.settings, osm_data(), {("way", 1)}, today="2026-12-10")
        s = dict(self.settings, explorer=ex, explorer_parts=parts, out_dir="x")
        out = cde.draw("pk", s, site)
        self.assertEqual(out["order"], ex["order"])
        self.assertIn("<polyline", out["svg"])                        # paths drawn as lines
        self.assertIn("OpenStreetMap", out["aria"])

    def test_view_bearing_long_axis(self):
        pts = [(x, 0.1 * x) for x in range(-500, 501, 50)] + [(0, 30), (0, -30)]
        b = cps.view_bearing(pts)
        axis = (90 - math.degrees(math.atan2(0.1, 1))) % 360
        self.assertAlmostEqual(abs(((b - axis) + 180) % 360 - 180) % 90, 45, delta=1)


class Runner(unittest.TestCase):
    def test_answers_done(self):
        d = Path(tempfile.mkdtemp())
        self.assertFalse(run_case.answers_done(d))
        (d / "batch_01.json").write_text("[]")
        self.assertFalse(run_case.answers_done(d))
        (d / "answer_01.json").write_text("{}")
        self.assertTrue(run_case.answers_done(d))


if __name__ == "__main__":
    unittest.main()
