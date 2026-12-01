"""Tests for pipeline/export_quotes.py. Run: python3 -m unittest discover pipeline/tests"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import export_quotes as eq  # noqa: E402


def m(bid, text, group="public", source="hardwarezone", status="kept", date="2024-01-01", url="https://x/1"):
    return {"building_id": bid, "group": group, "source": source, "source_name": source.title(), "text": text,
            "date": date, "url": url, "filter": {"status": status}}


LONG = "Fortune Centre is old and a bit confusing inside, but the vegetarian food on every floor keeps me coming back"
B = {"fc": {"id": "fc", "name": "Fortune Centre", "aliases": []},
     "teh": {"id": "teh", "name": "Touching Eden House", "aliases": [], "private": True}}


class Excerpt(unittest.TestCase):
    def test_short_text_unchanged(self):
        self.assertEqual(eq.excerpt("Lovely park by the river."), "Lovely park by the river.")

    def test_long_text_cut_at_sentence_end(self):
        text = "First sentence is here. " * 30
        out = eq.excerpt(text, max_words=12)
        self.assertTrue(out.endswith("."))
        self.assertLessEqual(len(out.split()), 12)

    def test_one_huge_sentence_cut_with_ellipsis(self):
        out = eq.excerpt("word " * 200, max_words=10)
        self.assertEqual(len(out.split()), 10)
        self.assertTrue(out.endswith("…"))


class Build(unittest.TestCase):
    def test_only_kept_linked_and_long_enough(self):
        data = eq.build([m("fc", LONG), m("fc", LONG + " again", status="removed"),
                         m("fc", "too short", url="https://x/2"), m("fc", LONG + " more", url="javascript:alert(1)"),
                         m("fc", LONG + " no link", url=None)], B)
        self.assertEqual(len(data["fc"]["items"]), 1)
        self.assertEqual(data["fc"]["public_total"], 1)

    def test_sources_take_turns_and_limit_applies(self):
        ms = [m("fc", LONG + f" {i}", source="happycow", url=f"https://h/{i}") for i in range(20)]
        ms += [m("fc", LONG + f" f{i}", source="hardwarezone", url=f"https://f/{i}") for i in range(3)]
        items = eq.build(ms, B)["fc"]["items"]
        self.assertEqual(len(items), eq.MAX_PUBLIC)
        self.assertEqual(sum(i["source"] == "Hardwarezone" for i in items), 3, "a small source still gets its turns")

    def test_expert_items_kept_separately(self):
        data = eq.build([m("fc", LONG, group="expert", source="archdaily")], B)["fc"]
        self.assertEqual([i["side"] for i in data["items"]], ["exp"])
        self.assertEqual(data["expert_total"], 1)

    def test_private_home_never_shows_public_comments(self):
        data = eq.build([m("teh", LONG.replace("Fortune Centre", "Touching Eden House")),
                         m("teh", LONG, group="expert", source="cna_luxury", url="https://cna/1")], B)["teh"]
        self.assertEqual([i["side"] for i in data["items"]], ["exp"])
        self.assertEqual(data["public_total"], 0)

    def test_unknown_building_skipped(self):
        self.assertEqual(eq.build([m("nowhere", LONG)], B), {})

    def test_site_file_is_valid_json_with_expected_shape(self):
        data = json.loads(eq.OUT.read_text(encoding="utf-8"))
        self.assertIn("buildings", data)
        for v in data["buildings"].values():
            for it in v["items"]:
                self.assertIn(it["side"], ("pub", "exp"))
                self.assertTrue(it["url"].startswith(("http://", "https://")))


class Values(unittest.TestCase):
    def test_quote_per_value_is_the_sentence_with_the_evidence(self):
        m = {"id": "c1", "source": "google", "source_name": "Google Reviews", "url": "https://x", "date": "2026-01-01",
             "text": "Nice food. The park is so peaceful at night. Parking is bad.",
             "tags": [{"dimension": "wellbeing", "polarity": "+", "evidence": "so peaceful"}]}
        v = eq.pick_values([m], ["Wellbeing", "Aesthetic"], ["wellbeing", "aesthetic"], ["the park"])
        self.assertEqual(list(v), ["Wellbeing"])
        self.assertEqual(v["Wellbeing"][0]["text"], "The park is so peaceful at night.")


if __name__ == "__main__":
    unittest.main()
