"""Tests for pipeline/export_comments.py. Run: python3 -m unittest discover pipeline/tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import export_comments as ec  # noqa: E402

DIMS = [("aesthetic", "Aesthetic"), ("wellbeing", "Wellbeing")]


def m(i, bid="mbs", status="kept", reason=None, tags=(), group="public"):
    return {"id": f"c{i}", "building_id": bid, "group": group, "source": "google", "source_name": "Google Reviews",
            "date": "2026-01-01", "url": "https://x", "text": f"text {i}",
            "filter": {"status": status, "reason": reason}, "tags": list(tags)}


class Rows(unittest.TestCase):
    def test_one_row_per_comment_with_value_columns(self):
        t = [{"dimension": "wellbeing", "polarity": "+", "evidence": "calm"},
             {"dimension": "wellbeing", "polarity": "-", "evidence": "hot"}]
        table = ec.rows([m(1, tags=t), m(2, status="removed", reason="off_topic")], {"mbs": "Marina Bay Sands"}, DIMS)
        header, first, second = table
        self.assertEqual(header[7:9], ["Aesthetic", "Wellbeing"])
        self.assertEqual((first[0], first[6], first[7], first[8]), ("Marina Bay Sands", "yes", "", "+ -"))
        self.assertIn('Wellbeing +: "calm"', first[9])
        self.assertEqual(second[6], "no (off_topic)", "counted comments come first")

    def test_only_filters_buildings(self):
        table = ec.rows([m(1), m(2, bid="kadm")], {}, DIMS, only={"kadm"})
        self.assertEqual([r[1] for r in table[1:]], ["kadm"])


if __name__ == "__main__":
    unittest.main()
