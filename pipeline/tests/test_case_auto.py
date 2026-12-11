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
import case_site_model as cps  # noqa: E402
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


def building_data():
    """A 40 m tall building with a green roof, a fountain beside it, a dam, a road and a neighbour."""
    return {"elements": [
        {"type": "way", "id": 10, "tags": {"building": "yes", "name": "Test Barrage", "building:levels": "4"}, "geometry": square(1.300, 103.870, 0.0003)},
        {"type": "way", "id": 11, "tags": {"amenity": "fountain", "natural": "water"}, "geometry": square(1.3006, 103.8706, 0.0001)},
        {"type": "way", "id": 12, "tags": {"waterway": "dam", "name": "Test Barrage"}, "geometry": [node(1.2995, 103.8690), node(1.2995, 103.8720)]},
        {"type": "way", "id": 13, "tags": {"building": "yes", "height": "20"}, "geometry": square(1.3004, 103.8715, 0.0001)},
        {"type": "way", "id": 14, "tags": {"highway": "primary"}, "geometry": [node(1.2990, 103.8690), node(1.3010, 103.8690)]},
    ]}


class Building(unittest.TestCase):
    def setUp(self):
        self.settings = {"building": "Test Barrage", "building_id": "tb", "type": "building", "features": [
            {"name": "Whole building (general)", "kind": "aspect"},
            {"name": "Green roof and lawn", "kind": "place", "osm": "roof"},
            {"name": "Gallery", "kind": "place", "osm": "main"},
            {"name": "Dam and bridge", "kind": "place", "osm": "structures"},
            {"name": "Water playground", "kind": "place", "osm": "play"},
            {"name": "Location and access", "kind": "aspect"}]}

    def test_layers(self):
        self.assertEqual(cps.layer({"amenity": "fountain", "natural": "water"}, True), ("play", "area"))
        self.assertEqual(cps.layer({"waterway": "dam"}, False), ("structures", "line"))
        self.assertEqual(cps.layer({"man_made": "pier"}, True), ("structures", "area"))

    def test_bands(self):
        got = cps.bands({"h": 14.0, "mh": 0.0}, "green")
        self.assertEqual([g[0] for g in got], ["ground", "main", "roof"])
        self.assertEqual(got[-1][2:], (14.0, "green"))
        self.assertEqual([g[0] for g in cps.bands({"h": 4.0, "mh": 0.0}, "light")], ["main", "roof"])
        self.assertEqual(cps.bands({"h": 0.5, "mh": 0.0}, "light"), [])

    def test_build(self):
        site, ex, parts, notes = cps.build(self.settings, building_data(), {("way", 10), ("way", 12)}, today="2026-12-10")
        self.assertEqual(ex["order"], ["roof", "main", "structures", "play", "access"])
        self.assertEqual(ex["model_parts"]["main"], ["main", "ground"])   # no feature for the ground floor: joins main
        self.assertEqual(ex["drawn_from"], "osm")
        self.assertEqual(notes, [])
        roof = [x for x in site["shapes"] if x["part"] == "roof"]
        self.assertEqual(roof[0]["tone"], "green")                         # a green-roof feature makes the roof green
        self.assertTrue(any(x["part"] == "context" for x in site["shapes"]))  # the neighbour, for context
        self.assertEqual(parts["site"], ["Whole building (general)"])
        self.assertEqual(parts["access"], ["Location and access"])

    def test_draws(self):
        site, ex, parts, _ = cps.build(self.settings, building_data(), {("way", 10), ("way", 12)}, today="2026-12-10")
        out = cde.draw("tb", dict(self.settings, explorer=ex, explorer_parts=parts, out_dir="x"), site)
        self.assertEqual(out["order"], ex["order"])
        self.assertIn("OpenStreetMap", out["aria"])

    def test_campus_outline(self):
        # Found as a campus outline (not a building): the buildings inside it are the place's own, the one outside is not
        data = {"elements": [
            {"type": "way", "id": 20, "tags": {"amenity": "university", "name": "Test Town"}, "geometry": square(1.300, 103.870, 0.002)},
            {"type": "way", "id": 21, "tags": {"building": "yes", "building:levels": "20"}, "geometry": square(1.3005, 103.8705, 0.0002)},
            {"type": "way", "id": 22, "tags": {"building": "yes", "building:levels": "4"}, "geometry": square(1.2995, 103.8695, 0.0002)},
            {"type": "way", "id": 23, "tags": {"building": "yes", "height": "10"}, "geometry": square(1.3030, 103.8730, 0.0002)}]}
        _, _, _, _, own, others = cps.shapes_from(data, {("way", 20)}, mode="building")
        self.assertEqual(len(own), 2)
        self.assertEqual(len(others), 1)
        # a feature naming its buildings gets them as its own part, drawn whole; other campus buildings become context
        st = {"building": "Test Town", "building_id": "tt", "type": "building", "features": [
            {"name": "Whole place (general)", "kind": "aspect"},
            {"name": "Halls", "kind": "place", "osm": "roof", "osm_buildings": ["Test Hall"]}]}
        data["elements"][1]["tags"]["name"] = "Test Hall North"
        site, ex, parts, notes = cps.build(st, data, {("way", 20)}, today="2026-12-11")
        self.assertEqual(ex["order"], ["bldg1", "access"])
        self.assertEqual(parts["bldg1"], ["Halls"])
        hall = [x for x in site["shapes"] if x["part"] == "bldg1"]
        self.assertEqual(len(hall), 1)
        self.assertEqual(hall[0]["min_height_m"] < 1, True)                # drawn whole, from the ground
        self.assertEqual(sum(x["part"] == "context" for x in site["shapes"]), 1)  # the other campus building; the far one is outside the box

    def test_campus_auto_match(self):
        # No osm_buildings: features get the campus buildings they name, by name start or in their description
        data = {"elements": [
            {"type": "way", "id": 20, "tags": {"amenity": "university", "name": "Test Town"}, "geometry": square(1.300, 103.870, 0.002)},
            {"type": "way", "id": 21, "tags": {"building": "yes", "name": "Test Residence North", "building:levels": "20"}, "geometry": square(1.3005, 103.8705, 0.0002)},
            {"type": "way", "id": 22, "tags": {"building": "yes", "name": "Learning Centre", "building:levels": "4"}, "geometry": square(1.2995, 103.8695, 0.0002)},
            {"type": "way", "id": 24, "tags": {"building": "yes", "name": "Dining Hall"}, "geometry": square(1.2990, 103.8710, 0.0002)}]}
        st = {"building": "Test Town", "building_id": "tt", "type": "building", "features": [
            {"name": "Whole place (general)", "kind": "aspect"},
            {"name": "Test Residence", "kind": "place", "osm": "roof"},
            {"name": "Study spaces", "kind": "place", "osm": "main", "description": "Study rooms and the Learning Centre"}]}
        site, ex, parts, _ = cps.build(st, data, {("way", 20)}, today="2026-12-11")
        self.assertEqual(ex["order"], ["bldg1", "bldg2", "access"])
        self.assertEqual(parts["bldg2"], ["Study spaces"])
        self.assertEqual(sum(x["part"] == "context" for x in site["shapes"]), 1)  # the dining hall: no feature names it

    def test_name_variants(self):
        self.assertEqual(cps.name_variants("NUS University Town")[:2], ["NUS University Town", "University Town"])
        self.assertIn("Gardens and Bay", cps.name_variants("Gardens & Bay"))
        self.assertIn("Test Park", cps.name_variants("Test Park (East)"))
        self.assertEqual(cps.rx("Heartbeat@Bedok (old)"), "Heartbeat@Bedok .old.")

    def test_find_place(self):
        calls = []
        def fake(q):
            calls.append(q)
            if '"^University Town( |$)"' in q:  # only the simpler name is in OSM; one hit is a namesake 20 km away
                return {"elements": [{"type": "way", "id": 1, "tags": {"amenity": "university"}, "center": {"lat": 1.3057, "lon": 103.7729}},
                                     {"type": "way", "id": 2, "tags": {"amenity": "university"}, "center": {"lat": 1.4500, "lon": 103.9000}}]}
            return {"elements": []}
        old, cps.osm.overpass = cps.osm.overpass, fake
        try:
            found, how = cps.find_place(cps.name_variants("NUS University Town"), "building", (1.30575, 103.77291))
            self.assertEqual([e["id"] for e in found], [1])
            self.assertEqual(how, "name “University Town”")
            found, how = cps.find_place(["Nowhere"], "building", None)
            self.assertEqual(found, [])
        finally:
            cps.osm.overpass = old

    def test_no_model(self):
        data = {"elements": [{"type": "way", "id": 14, "tags": {"highway": "primary"}, "geometry": [node(1.299, 103.869), node(1.301, 103.869)]}]}
        with self.assertRaises(SystemExit) as e:
            cps.build(self.settings, data, {("way", 99)})
        self.assertEqual(e.exception.code, cps.NO_MODEL)


class Runner(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual([run_case.tier_for(n) for n in (0, 14, 15, 29, 30, 116)], [3, 3, 2, 2, 1, 1])

    def test_needs_redraft(self):
        f = [{"name": "Whole place (general)"}]
        self.assertTrue(run_case.needs_redraft({"features": f, "tier": 2}, 1))          # drafted at tier 2, now 30+
        self.assertTrue(run_case.needs_redraft({"features": f, "features_max": 6}, 1))
        self.assertFalse(run_case.needs_redraft({"features": f, "features_max": 10, "tier": 2}, 1))  # fell to tier 2 on parts
        self.assertFalse(run_case.needs_redraft({"features": f, "tier": 2}, 2))
        self.assertFalse(run_case.needs_redraft({"features": f, "tier": 1}, 1))
        self.assertFalse(run_case.needs_redraft({"tier": 2}, 1))                         # nothing drafted yet
        self.assertTrue(run_case.needs_redraft({"features": f, "features_max": 1, "tier": 3}, 2))   # tier 3 grew to 15+
        self.assertFalse(run_case.needs_redraft({"features": f, "features_max": 1, "tier": 3}, 3))

    def test_busy_parts(self):
        # Parts count distinct public comments on their features; the whole place ("site") and expert texts do not count
        tags = [{"side": "Public", "comment_id": f"P-0{i}", "feature": "Roof"} for i in range(1, 4)] + \
               [{"side": "Public", "comment_id": "P-01", "feature": "Roof"},
                {"side": "Public", "comment_id": "P-01", "feature": "Gallery"}, {"side": "Public", "comment_id": "P-02", "feature": "Shop"},
                {"side": "Expert", "comment_id": "E-01", "feature": "Gallery"}, {"side": "Expert", "comment_id": "E-02", "feature": "Gallery"},
                {"side": "Public", "comment_id": "P-05", "feature": "Whole place"}] * 2
        parts = {"roof": ["Roof"], "main": ["Gallery", "Shop"], "site": ["Whole place"], "access": []}
        self.assertEqual(run_case.busy_parts(parts, tags), {"roof": 3})

    def test_answers_done(self):
        d = Path(tempfile.mkdtemp())
        self.assertFalse(run_case.answers_done(d))
        (d / "batch_01.json").write_text("[]")
        self.assertFalse(run_case.answers_done(d))
        (d / "answer_01.json").write_text("{}")
        self.assertTrue(run_case.answers_done(d))


if __name__ == "__main__":
    unittest.main()
