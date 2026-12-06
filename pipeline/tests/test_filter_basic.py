"""Tests for pipeline/filter_basic.py. Run: python3 -m unittest discover pipeline/tests"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import filter_basic as fb  # noqa: E402


def m(text, bid="bamk", group="public", **kw):
    return {"id": kw.pop("id", text[:10]), "building_id": bid, "group": group, "text": text, **kw}


class Reasons(unittest.TestCase):
    def reason(self, text, seen=None, bid="bamk"):
        return fb.basic_filter(m(text, bid), set() if seen is None else seen)

    def test_too_short(self):
        self.assertEqual(self.reason("Nice"), "too_short")
        self.assertEqual(self.reason("Very nice place"), "too_short")
        self.assertIsNone(self.reason("Very nice place overall"))

    def test_cjk_counts_characters_not_words(self):
        self.assertIsNone(self.reason("公园很漂亮，河边散步非常舒服"))
        self.assertEqual(self.reason("很漂亮"), "too_short")

    def test_spam(self):
        for text in [
            "Great views, more at www.example.com today",
            "Lovely park, see https://t.co/abc for photos",
            "Best place! WhatsApp 9123 4567 for bookings",
            "Call +65 6123 4567 to book your party here",
            "Use code PARK10 for a discount on tickets",
        ]:
            self.assertEqual(self.reason(text), "spam", text)

    def test_price_talk_in_real_reviews_is_not_spam(self):
        # Real Google reviews that an earlier version wrongly removed as spam.
        for text in [
            "Start from the Supermarket with cheap price, Yakun Kaya Toast, Saizeriya and more",
            "Best option for travellers seeking good quality chinese food with cheap prices",
            "Walk around a few stalls first to compare rates and ensure you get a fair deal",
            "Don Don Donki often has special promotions, worth visiting regularly",
            "If CNY at this price is really a good deal. Bro and Sis, no harm trying",
            "Follow @foodie.sg for more foodie reviews of this mall",
        ]:
            # main() blanks handles before filtering, so "@foodie.sg" is gone by then
            self.assertIsNone(self.reason(fb.redact(text)), text)

    def test_numbers_that_are_not_phones(self):
        self.assertIsNone(self.reason("Built in 2017, around 1965 3000 residents use it"))
        self.assertIsNone(self.reason("The 4 km loop takes about 45 minutes"))

    def test_duplicate_ignores_case_and_punctuation(self):
        seen = set()
        self.assertIsNone(self.reason("So peaceful to unwind here, love it.", seen))
        self.assertEqual(self.reason("so peaceful to unwind here - LOVE it!!", seen), "duplicate")

    def test_same_text_for_another_building_is_not_duplicate(self):
        seen = set()
        self.assertIsNone(self.reason("Clean and well kept place overall", seen, "bamk"))
        self.assertIsNone(self.reason("Clean and well kept place overall", seen, "kadm"))


class Redaction(unittest.TestCase):
    def test_blanks_names_and_contacts(self):
        cases = {
            "Thanks to Mr Tan for the tour": "Thanks to Mr [name] for the tour",
            "Staff named Aisha Rahman was helpful": "Staff named [name] was helpful",
            "The staff called Ben helped": "The staff called [name] helped",
            "thanks to Ravi for the tour": "thanks to [name] for the tour",
            "uncle Lim sells great kopi": "uncle [name] sells great kopi",
            "email me at a.b@gmail.com": "email me at [email]",
            "follow @kadm_fan for more": "follow @[name] for more",
        }
        for raw, want in cases.items():
            self.assertEqual(fb.redact(raw), want)

    def test_more_titles_lists_and_thanks(self):
        cases = {
            "1. PSA Atikah handled registration": "1. PSA [name] handled registration",
            "RN Cherry was soft-spoken": "RN [name] was soft-spoken",
            "sitting on Mr Lee Kuan Yew's seat": "sitting on Mr [name]'s seat",
            "I would like to thank Ravin and the team": "I would like to thank [name] and the team",
            "Thank you Marvin, Weylin and all of the team": "Thank you [name], [name] and all of the team",
            "Miss Tan was helpful": "Miss [name] was helpful",
        }
        for raw, want in cases.items():
            self.assertEqual(fb.redact(raw), want)

    def test_leaves_place_names_alone(self):
        for text in ["Thank you Gardens team, Bishan Park is lovely.",
                     "Went to the clinic @Admiralty for acupuncture",
                     "that's a miss Here is what they should add",
                     "Thank God for the aircon.",
                     "The guard was rude", "Kampung Admiralty has a rooftop garden"]:
            self.assertEqual(fb.redact(text), text)

    def test_redacted_email_is_not_spam(self):
        self.assertFalse(fb.is_spam(fb.redact("Wrote to a.b@gmail.com about the lifts")))


class ForumLinks(unittest.TestCase):
    def run_main(self, mentions):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            (raw / "public_web.json").write_text(json.dumps(mentions), encoding="utf-8")
            with mock.patch.object(fb, "RAW", raw), mock.patch("builtins.print"):
                fb.main()
            return {x["id"]: x for x in json.loads((raw / "filtered.json").read_text(encoding="utf-8"))}

    def test_forum_opinion_with_a_link_is_kept_without_the_link(self):
        out = self.run_main([
            m("Old story lah. The building is developed by Capitaland https://en.wikipedia.org/wiki/X",
              id="f1", source="hardwarezone"),
            m("https://www.todayonline.com/singapore/landmarks", id="f2", source="hardwarezone"),
            m("Nice hotel with a view, book at www.cheaprooms.com", id="g1", source="google"),
        ])
        self.assertEqual(out["f1"]["filter"]["status"], "kept")
        self.assertEqual(out["f1"]["text"], "Old story lah. The building is developed by Capitaland")
        self.assertEqual(out["f2"]["filter"]["reason"], "too_short", "a bare link says nothing")
        self.assertEqual(out["g1"]["filter"]["reason"], "spam", "links in reviews stay spam")


class Language(unittest.TestCase):
    def test_guess(self):
        self.assertEqual(fb.guess_language("A lovely park by the river"), "en")
        self.assertEqual(fb.guess_language("公园很漂亮，河边散步非常舒服"), "other")


class Main(unittest.TestCase):
    def test_end_to_end_on_raw_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            (raw / "public_google.json").write_text(json.dumps([
                m("So peaceful to unwind here &amp; relax", id="g1"),
                m("so peaceful to unwind here & relax!", id="g2"),
                m("Nice", id="g3"),
                m("Thanks to Mr Tan for showing us around the park", id="g4",
                  original_text="Thanks to Mr Tan for showing us around"),
            ]), encoding="utf-8")
            (raw / "expert_sia_award.json").write_text(json.dumps([
                m("Short.", group="expert", id="e1")]), encoding="utf-8")
            with mock.patch.object(fb, "RAW", raw), mock.patch("builtins.print"):
                fb.main()
            out = {x["id"]: x for x in json.loads((raw / "filtered.json").read_text(encoding="utf-8"))}

        self.assertEqual(out["g1"]["text"], "So peaceful to unwind here & relax")
        self.assertEqual(out["g1"]["filter"], {"status": "kept", "reason": None})
        self.assertEqual(out["g2"]["filter"]["reason"], "duplicate")
        self.assertEqual(out["g3"]["filter"]["reason"], "too_short")
        self.assertIn("[name]", out["g4"]["text"])
        self.assertIn("[name]", out["g4"]["original_text"])
        self.assertEqual(out["g1"]["language"], "en")
        # Expert text is not filtered, even when short
        self.assertEqual(out["e1"]["filter"]["status"], "kept")


class KnownNames(unittest.TestCase):
    def test_listed_first_names_are_blanked_whole_word_only(self):
        self.assertEqual(fb.redact("Thanks Mark and Yuna!"), "Thanks [name] and [name]!")
        self.assertEqual(fb.redact("Marks n spenser, marked down"), "Marks n spenser, marked down")


if __name__ == "__main__":
    unittest.main()
