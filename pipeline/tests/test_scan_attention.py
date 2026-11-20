"""Tests for pipeline/scan_attention.py (Google faked, no keys or network).

Run: python3 -m unittest discover pipeline/tests
"""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scan_attention as sa  # noqa: E402
import scrape_public  # noqa: E402


def building(bid, pid):
    return {"id": bid, "name": bid.upper(), "type": "Park", "planning_area": "Bishan",
            "sources": {"google_place_id": pid, "tripadvisor_id": None}}


class Quadrant(unittest.TestCase):
    def test_four_corners(self):
        self.assertEqual(sa.quadrant(5000, 2, 1000, 1), "public_and_experts")
        self.assertEqual(sa.quadrant(5000, 0, 1000, 1), "public_only")
        self.assertEqual(sa.quadrant(10, 1, 1000, 1), "experts_only")
        self.assertEqual(sa.quadrant(10, 0, 1000, 1), "neither")

    def test_split_is_inclusive_and_missing_count_is_not_public(self):
        self.assertEqual(sa.quadrant(1000, 1, 1000, 1), "public_and_experts")
        self.assertEqual(sa.quadrant(None, 0, 0, 1), "neither")


class Workspace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.raw = root / "raw"
        self.raw.mkdir()
        (root / "cg.json").write_text(json.dumps({"buildings": [{"id": "mbs", "tier": "icon"}]}), encoding="utf-8")
        (root / "awards.json").write_text(json.dumps([{"bid": "mbs"}, {"bid": "mbs"}, {"bid": None}, {"bid": "bamk"}]),
                                          encoding="utf-8")
        self.patches = [mock.patch.object(sa, "RAW", self.raw), mock.patch.object(sa, "COUNTS", self.raw / "c.json"),
                        mock.patch.object(sa, "CG", root / "cg.json"), mock.patch.object(sa, "AWARDS", root / "awards.json"),
                        mock.patch("builtins.print")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()


class GoogleCounts(Workspace):
    def test_fetches_once_then_reuses_saved_counts(self):
        bs = [building("mbs", "P1"), building("fc", "P2"), building("none", None)]
        calls = []

        def fake_get(url, **kw):
            calls.append((url, kw["headers"]["X-Goog-FieldMask"]))
            return {"userRatingCount": 1234 if url.endswith("P1") else 0, "rating": 4.5}

        with mock.patch.object(scrape_public, "get", fake_get):
            got = sa.google_counts(bs, "key")
            self.assertEqual(got["P1"]["ratings"], 1234)
            self.assertEqual(got["P2"]["ratings"], 0)
            self.assertEqual([c[1] for c in calls], ["userRatingCount,rating"] * 2, "count only, no review text")
            sa.google_counts(bs, "key")
            self.assertEqual(len(calls), 2, "second run reuses the saved counts")
            sa.google_counts(bs, "key", refresh=True)
            self.assertEqual(len(calls), 4)

    def test_offline_makes_no_calls_and_needs_no_key(self):
        with mock.patch.object(scrape_public, "get", side_effect=AssertionError("API called")):
            self.assertEqual(sa.google_counts([building("mbs", "P1")], None, offline=True), {})

    def test_missing_key_stops_with_a_message(self):
        with self.assertRaises(SystemExit):
            sa.google_counts([building("mbs", "P1")], None)


class Scan(Workspace):
    def test_counts_and_quadrants(self):
        (self.raw / "filtered.json").write_text(json.dumps([
            {"building_id": "fc", "group": "public", "filter": {"status": "kept"}},
            {"building_id": "fc", "group": "public", "filter": {"status": "kept"}},
            {"building_id": "fc", "group": "public", "filter": {"status": "removed"}},
            {"building_id": "mbs", "group": "expert", "source": "sia_award", "filter": {"status": "kept"}},
            {"building_id": "bamk", "group": "expert", "source": "paper", "filter": {"status": "kept"}},
        ]), encoding="utf-8")
        bs = [building("mbs", "P1"), building("fc", "P2"), building("bamk", "P3"), building("quiet", "P4")]
        counts = {"P1": {"ratings": 50000}, "P2": {"ratings": 1200}, "P3": {"ratings": 30}, "P4": {"ratings": 5}}
        public, other = sa.comment_counts()
        rows, split = sa.scan(bs, counts, public, other, sa.award_counts())
        r = {x["id"]: x for x in rows}
        self.assertEqual(split, (1200 + 30) / 2, "median of the four counts")
        self.assertEqual((r["mbs"]["expert_awards"], r["mbs"]["expert_other"]), (2, 0), "award text not counted twice")
        self.assertEqual((r["bamk"]["expert_awards"], r["bamk"]["expert_other"]), (1, 1))
        self.assertEqual(r["fc"]["public_comments"], 2, "only kept comments")
        self.assertEqual({k: v["quadrant"] for k, v in r.items()},
                         {"mbs": "public_and_experts", "fc": "public_only", "bamk": "experts_only", "quiet": "neither"})
        self.assertEqual(r["mbs"]["tier"], "icon")
        self.assertEqual(r["mbs"]["case_study"], "yes")

    def test_outputs_csv_sorted_and_chart_escapes_names(self):
        bs = [building("quiet", "P4"), building("mbs", "P1")]
        bs[0]["name"] = 'Tom & Jerry <Hall>'
        rows, split = sa.scan(bs, {"P1": {"ratings": 50000}, "P4": {"ratings": 5}}, *sa.comment_counts(),
                              sa.award_counts(), public_split=100)
        sa.write_csv(rows, self.raw / "a.csv")
        sa.write_chart(rows, split, 1, self.raw / "a.html")
        with (self.raw / "a.csv").open(encoding="utf-8") as f:
            self.assertEqual([x["id"] for x in csv.DictReader(f)], ["mbs", "quiet"], "by quadrant order")
        page = (self.raw / "a.html").read_text(encoding="utf-8")
        self.assertIn("Tom &amp; Jerry &lt;Hall&gt;", page)
        self.assertNotIn("<Hall>", page)
        self.assertEqual(page.count("<circle"), 2)


if __name__ == "__main__":
    unittest.main()
