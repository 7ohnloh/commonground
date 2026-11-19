"""Tests for pipeline/scrape_public.py, with the APIs faked (no keys or network needed).

Run: python3 -m unittest discover pipeline/tests
"""

import csv
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scrape_public as sp  # noqa: E402


def building(bid="bamk", name="Bishan-Ang Mo Kio Park", aliases=("Bishan Park",),
             lat=1.3636, lng=103.8451, coords="estimated", place_id=None):
    return {"id": bid, "name": name, "aliases": list(aliases), "lat": lat, "lng": lng,
            "coords": coords, "planning_area": "Bishan", "type": "Park", "year_completed": 2012,
            "architect": None, "sources": {"google_place_id": place_id, "tripadvisor_id": None}}


class FakeResponse:
    def __init__(self, data, status=200):
        self.data, self.status_code = data, status

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise sp.requests.HTTPError(str(self.status_code))


def google_place(pid="P1", name="Bishan-Ang Mo Kio Park", lat=1.3626, lng=103.8428):
    return {"places": [{"id": pid, "displayName": {"text": name},
                        "location": {"latitude": lat, "longitude": lng},
                        "formattedAddress": "1384 Ang Mo Kio Ave 1"}]}


REVIEWS = {"id": "P1", "googleMapsUri": "https://maps.google.com/?cid=1", "reviews": [
    {"name": "places/P1/reviews/r1", "rating": 5, "publishTime": "2025-03-04T10:00:00Z",
     "text": {"text": "So peaceful to unwind here", "languageCode": "en"},
     "originalText": {"text": "So peaceful to unwind here", "languageCode": "en"},
     "authorAttribution": {"displayName": "Jane Doe", "uri": "https://maps.google.com/user/1"}},
    {"name": "places/P1/reviews/r2", "rating": 4, "publishTime": "2025-02-01T10:00:00Z",
     "text": {"text": "Beautiful river park, great for walks", "languageCode": "en"},
     "originalText": {"text": "美丽的河边公园", "languageCode": "zh"}},
    {"name": "places/P1/reviews/r3", "rating": 5, "publishTime": "2025-02-01T10:00:00Z"},
]}


class Workspace(unittest.TestCase):
    """Points the scraper at a temporary buildings.json and raw folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.raw = root / "raw"
        self.raw.mkdir()
        self.bfile = root / "buildings.json"
        self.patches = [
            mock.patch.object(sp, "RAW", self.raw),
            mock.patch.object(sp, "BUILDINGS", self.bfile),
            mock.patch.object(sp, "ROOT", root),
            mock.patch.object(sp, "load_env", lambda: None),
            mock.patch.object(sp.time, "sleep", lambda s: None),
            mock.patch.dict(os.environ, {"GOOGLE_PLACES_API_KEY": "test"}, clear=False),
            mock.patch("builtins.print"),
        ]
        os.environ.pop("TRIPADVISOR_API_KEY", None)
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def write_buildings(self, buildings):
        self.bfile.write_text(json.dumps(buildings), encoding="utf-8")

    def read_buildings(self):
        return {b["id"]: b for b in json.loads(self.bfile.read_text(encoding="utf-8"))}

    def run_cli(self, *args, responder):
        calls = []

        def fake(method, url, **kw):
            calls.append((method, url, kw))
            return FakeResponse(responder(method, url, kw))

        with mock.patch.object(sp.requests, "request", fake), mock.patch.object(sys, "argv", ["x", *args]):
            sp.main()
        return calls

    def matches_csv(self):
        with (self.raw / "place_matches.csv").open(encoding="utf-8") as f:
            return list(csv.DictReader(f))


class GoogleReviews(unittest.TestCase):
    def test_maps_reviews_without_reviewer_names(self):
        with mock.patch.object(sp.requests, "request", lambda *a, **k: FakeResponse(REVIEWS)):
            out = sp.google_reviews(building(place_id="P1"), "test")
        self.assertEqual(len(out), 2, "review with no text is skipped")
        first, second = out
        self.assertEqual(first["building_id"], "bamk")
        self.assertEqual(first["group"], "public")
        self.assertEqual(first["date"], "2025-03-04")
        self.assertIsNone(first["original_text"], "no original_text when it was already English")
        self.assertEqual(second["original_text"], "美丽的河边公园")
        self.assertEqual(second["language"], "zh")
        self.assertNotIn("Jane Doe", json.dumps(out))
        self.assertNotIn("maps.google.com/user", json.dumps(out))

    def test_ids_are_stable(self):
        with mock.patch.object(sp.requests, "request", lambda *a, **k: FakeResponse(REVIEWS)):
            a = sp.google_reviews(building(place_id="P1"), "test")
            b = sp.google_reviews(building(place_id="P1"), "test")
        self.assertEqual([x["id"] for x in a], [x["id"] for x in b])

    def test_no_place_id_means_no_call(self):
        with mock.patch.object(sp.requests, "request", side_effect=AssertionError("called")):
            self.assertEqual(sp.google_reviews(building(), "test"), [])


class FindIds(Workspace):
    def test_saves_id_and_google_coordinates(self):
        self.write_buildings([building(), building("kadm", "Kampung Admiralty", ())])
        self.run_cli("--find-ids", "--only", "bamk", responder=lambda *a: google_place())
        saved = self.read_buildings()
        self.assertEqual(saved["bamk"]["sources"]["google_place_id"], "P1")
        self.assertEqual((saved["bamk"]["lat"], saved["bamk"]["coords"]), (1.3626, "google"))
        # --only must not drop or change other buildings
        self.assertIn("kadm", saved)
        self.assertIsNone(saved["kadm"]["sources"]["google_place_id"])

    def test_falls_back_to_alias_and_flags_it(self):
        self.write_buildings([building()])
        queries = []

        def responder(method, url, kw):
            queries.append(kw["json"]["textQuery"])
            return google_place() if kw["json"]["textQuery"].startswith("Bishan Park") else {}

        self.run_cli("--find-ids", responder=responder)
        self.assertEqual(queries, ["Bishan-Ang Mo Kio Park, Singapore", "Bishan Park, Singapore"])
        self.assertEqual(self.read_buildings()["bamk"]["sources"]["google_place_id"], "P1")
        self.assertIn("alias 'Bishan Park'", self.matches_csv()[0]["note"])

    def test_no_match_on_any_name(self):
        self.write_buildings([building()])
        self.run_cli("--find-ids", responder=lambda *a: {})
        self.assertIsNone(self.read_buildings()["bamk"]["sources"]["google_place_id"])
        self.assertEqual(self.matches_csv()[0]["note"], "NO MATCH")

    def test_far_match_is_flagged(self):
        self.write_buildings([building(coords="site")])
        self.run_cli("--find-ids", responder=lambda *a: google_place(lat=1.40, lng=103.90))
        self.assertTrue(self.matches_csv()[0]["note"].startswith("CHECK"))

    def test_match_outside_singapore_is_not_saved(self):
        self.write_buildings([building()])
        self.run_cli("--find-ids", responder=lambda *a: google_place(lat=3.14, lng=101.69))
        self.assertIsNone(self.read_buildings()["bamk"]["sources"]["google_place_id"])

    def test_existing_ids_are_never_overwritten(self):
        self.write_buildings([building(place_id="KEEP")])
        calls = self.run_cli("--find-ids", responder=lambda *a: google_place())
        self.assertEqual(calls, [])
        self.assertEqual(self.read_buildings()["bamk"]["sources"]["google_place_id"], "KEEP")


class Scrape(Workspace):
    def test_runs_merge_instead_of_replace(self):
        self.write_buildings([building(place_id="P1")])
        self.run_cli(responder=lambda *a: REVIEWS)
        self.run_cli(responder=lambda *a: REVIEWS)
        out = json.loads((self.raw / "public_google.json").read_text(encoding="utf-8"))
        self.assertEqual(len(out), 2)

        newer = {**REVIEWS, "reviews": [{"name": "places/P1/reviews/r9", "publishTime": "2025-06-01T00:00:00Z",
                                         "text": {"text": "New boardwalk is great", "languageCode": "en"}}]}
        self.run_cli(responder=lambda *a: newer)
        out = json.loads((self.raw / "public_google.json").read_text(encoding="utf-8"))
        self.assertEqual(len(out), 3)

    def test_refuses_sample_buildings(self):
        self.write_buildings([{**building(), "sample": True}])
        with self.assertRaises(SystemExit):
            self.run_cli(responder=lambda *a: {})

    def test_unknown_only_id(self):
        self.write_buildings([building()])
        with self.assertRaises(SystemExit):
            self.run_cli("--only", "nope", responder=lambda *a: {})


if __name__ == "__main__":
    unittest.main()
