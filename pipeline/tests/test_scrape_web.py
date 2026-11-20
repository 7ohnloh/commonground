"""Tests for pipeline/scrape_web.py, with small hand-made pages (no network).

Run: python3 -m unittest discover pipeline/tests
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scrape_web as sw  # noqa: E402

PAD = "<!-- padding -->" * 400  # real pages are big; tiny ones count as refused


def hwz_post(pid, author, text, quote=None, date="2024-12-17T18:58:20+0800"):
    q = (f'<blockquote class="bbCodeBlock bbCodeBlock--quote">{quote} said: something '
         f'<div class="bbCodeBlock-expandLink">Click to expand...</div></blockquote>') if quote else ""
    return f"""
<article class="message message--post js-post" data-author="{author}" data-content="post-{pid}">
  <div class="message-cell message-cell--user"><h4 class="message-name"><a href="/members/{author}.1/">{author}</a></h4></div>
  <div class="message-attribution"><time datetime="{date}">17 Dec</time></div>
  <div class="message-body"><div class="bbWrapper">{q}{text}</div></div>
  <aside class="message-signature">Read HWZ Forum Rules!</aside>
</article>"""


def hwz_page(posts, next_href=None):
    nxt = f'<link rel="next" href="{next_href}">' if next_href else ""
    return f"<html><head><title>Thread</title>{nxt}</head><body>{''.join(posts)}{PAD}</body></html>"


def hc_review(rid, author, head, body, rating=5, epoch=1777121056):
    return f"""
<div class="comment-item" data-date="{epoch}" data-rating="{rating}" id="{rid}" itemprop="review">
  <span class="hidden" itemprop="author"><meta itemprop="name" content="{author}"></span>
  <a href="/members/profile/{author}" title="View review by {author}">{author}</a>
  <h4 itemprop="headline">{head}<span class="edit-review hidden"><a href="#"> - Edit</a></span></h4>
  <p itemprop="reviewBody">{body}</p>
</div>"""


def hc_page(reviews, address="190 Middle Road, #03-26 Fortune Centre", pages=1):
    links = "".join(f'<a href="/reviews/x?page={n}">{n}</a>' for n in range(2, pages + 1))
    return f"<html><body><address>{address}</address>{''.join(reviews)}{links}{PAD}</body></html>"


def article(paras, extra=""):
    body = "".join(f"<p>{t}</p>" for t in paras)
    return (f'<html><head><meta property="article:published_time" content="2025-02-23T08:00:00Z"></head><body>'
            f'<nav><p>Home News Projects Awards Products Folders Shop Events and more links here</p></nav>'
            f'<article><div class="body">{body}</div></article>{extra}{PAD}</body></html>')


FC = {"id": "fortune-centre", "name": "Fortune Centre", "aliases": []}
CFG = {"match": ["fortune centre"], "must_mention": ["Fortune Centre", "190 Middle"]}


class Parsers(unittest.TestCase):
    def test_hardwarezone_drops_quotes_usernames_and_signatures(self):
        html = hwz_page([hwz_post(1, "obsceneK2", "Used to be my fav lunch place at Fortune Centre", quote="decade")],
                        next_href="/threads/x.1/page-2")
        posts, nxt = sw.hardwarezone_posts(html, "https://forums.hardwarezone.com.sg/threads/x.1/")
        self.assertEqual(posts, [{"id": "1", "date": "2024-12-17",
                                  "text": "Used to be my fav lunch place at Fortune Centre",
                                  "url": "https://forums.hardwarezone.com.sg/posts/1/"}])
        self.assertEqual(nxt, "https://forums.hardwarezone.com.sg/threads/x.1/page-2")
        self.assertNotIn("obsceneK2", json.dumps(posts))

    def test_hardwarezone_skips_posts_hidden_behind_login(self):
        hidden = ('<article class="message is-censored message--post js-post" data-author="x" data-content="post-9">'
                  '<div class="censor-notice">Please log in and verify your age to view this post.</div></article>')
        with mock.patch("builtins.print") as said:
            posts, _ = sw.hardwarezone_posts(hwz_page([hidden, hwz_post(1, "a", "Visible post here")]), "u")
        self.assertEqual([p["id"] for p in posts], ["1"])
        self.assertIn("hidden behind the forum's login", said.call_args[0][0])

    def test_happycow_reads_review_and_pages(self):
        html = hc_page([hc_review("2155927", "JoSquid", "Great food", "Amazing dumplings.<br/>Cozy corner.")], pages=3)
        reviews, nxt = sw.happycow_reviews(html, "https://www.happycow.net/reviews/x")
        self.assertEqual(len(reviews), 1)
        r = reviews[0]
        self.assertEqual(r["text"], "Great food. Amazing dumplings. Cozy corner.")
        self.assertEqual((r["rating"], r["date"]), (5, "2026-04-25"))
        self.assertEqual(r["url"], "https://www.happycow.net/reviews/x#2155927")
        self.assertNotIn("JoSquid", json.dumps(reviews))
        self.assertEqual(nxt, "https://www.happycow.net/reviews/x?page=2")
        _, last = sw.happycow_reviews(html, "https://www.happycow.net/reviews/x?page=3")
        self.assertIsNone(last)


class Collect(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.patches = [mock.patch.object(sw, "RAW", root / "raw"), mock.patch.object(sw, "CACHE", root / "cache"),
                        mock.patch.object(sw.time, "sleep", lambda s: None), mock.patch("builtins.print")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def serve(self, pages):
        def fake_get(url, **kw):
            r = mock.Mock(status_code=200 if url in pages else 404, encoding="utf-8",
                          headers={"content-type": "text/html; charset=utf-8"})
            r.text = pages.get(url, "")
            return r
        return mock.patch.object(sw.requests, "get", fake_get)

    def test_mentions_mode_keeps_only_posts_naming_the_building_across_pages(self):
        p1 = "https://forums.hardwarezone.com.sg/threads/veg.5/"
        p2 = p1 + "page-2"
        pages = {p1: hwz_page([hwz_post(1, "a", "Try the veg place at fortune centre level 4"),
                               hwz_post(2, "b", "Any good veg food in the east?")], next_href="/threads/veg.5/page-2"),
                 p2: hwz_page([hwz_post(3, "c", "Fortune Centre still the best, old but cosy")])}
        with self.serve(pages):
            out = sw.collect_page(FC, CFG, {"url": p1, "keep": "mentions"})
        self.assertEqual([m["text"][:9] for m in out], ["Try the v", "Fortune C"])
        m = out[0]
        self.assertEqual((m["building_id"], m["group"], m["source"]), ("fortune-centre", "public", "hardwarezone"))
        self.assertTrue(m["id"].startswith("hardwarezone-"))

    def test_listing_elsewhere_is_skipped(self):
        url = "https://www.happycow.net/reviews/other"
        with self.serve({url: hc_page([hc_review("9", "x", "Nice", "Good food")], address="1 Orchard Road")}):
            self.assertEqual(sw.collect_page(FC, CFG, {"url": url, "keep": "all"}), [])

    def test_address_check_ignores_case(self):
        url = "https://www.happycow.net/reviews/veg"
        with self.serve({url: hc_page([hc_review("9", "x", "Nice", "Good food")], address="190 middle road, FORTUNE CENTRE")}):
            self.assertEqual(len(sw.collect_page(FC, CFG, {"url": url, "keep": "all"})), 1)

    def test_empty_refusal_page_is_not_saved(self):
        url = "https://www.happycow.net/reviews/veg"
        with self.serve({url: "<html>wait</html>"}):
            self.assertEqual(sw.collect_page(FC, CFG, {"url": url, "keep": "all"}), [])
        self.assertFalse(any(sw.CACHE.glob("*.html")) if sw.CACHE.exists() else False)
        with self.serve({url: hc_page([hc_review("9", "x", "Nice", "Good food")])}):
            self.assertEqual(len(sw.collect_page(FC, CFG, {"url": url, "keep": "all"})), 1, "tries again next time")

    def test_unknown_site_is_skipped(self):
        self.assertEqual(sw.collect_page(FC, CFG, {"url": "https://example.com/x", "keep": "all"}), [])


class Articles(Collect):
    DESIGN = "The architects wrapped the house in timber screens so the garden reads as one continuous forest canopy."
    PRIVATE = [
        "The house sits across the road from the Singapore Botanic Gardens on a quiet street.",
        "The current homeowner lives here with his wife and two young children.",
        "The site reminded the architect of homes facing Hyde Park in London, a rare view.",
    ]

    def test_article_becomes_one_expert_text_without_credits_or_captions(self):
        url = "https://www.archdaily.com/1/kampung-admiralty-woha"
        paras = [self.DESIGN, "Main Contractor : Lum Chang Building Contractors Pte Ltd and partners",
                 "(Photo: Somebody Photographer) a view of the rooftop park and the community plaza",
                 "Kampung Admiralty stacks a medical centre, hawker centre and flats for older residents."]
        with self.serve({url: article(paras)}):
            out = sw.collect_page({"id": "kadm", "name": "Kampung Admiralty", "aliases": []}, {}, {"url": url})
        self.assertEqual(len(out), 1)
        m = out[0]
        self.assertEqual((m["group"], m["source"], m["date"]), ("expert", "archdaily", "2025-02-23"))
        self.assertIn("timber screens", m["text"])
        self.assertIn("medical centre", m["text"])
        for gone in ("Lum Chang", "Photo:", "Home News"):
            self.assertNotIn(gone, m["text"])

    def test_mentions_mode_keeps_only_paragraphs_about_the_building(self):
        url = "https://knowledgehub.clc.gov.sg/x"
        paras = ["Bishan-Ang Mo Kio Park turned a straight concrete canal into a naturalised river whose banks "
                 "flood safely in storms and give residents a much larger park the rest of the year.",
                 "Elsewhere, a different reservoir park in the east added new boardwalks for residents to enjoy."]
        with self.serve({url: article(paras)}):
            out = sw.collect_page({"id": "bamk", "name": "Bishan-Ang Mo Kio Park", "aliases": []},
                                  {}, {"url": url, "keep": "mentions"})
        self.assertNotIn("reservoir park in the east", out[0]["text"])

    def test_private_home_loses_every_location_and_resident_sentence(self):
        url = "https://cnaluxury.channelnewsasia.com/teh"
        house = {"id": "teh", "name": "Touching Eden House", "aliases": [], "private": True}
        with self.serve({url: article([" ".join([self.DESIGN] + self.PRIVATE), self.DESIGN.replace("house", "home")])}):
            out = sw.collect_page(house, {}, {"url": url})
        text = out[0]["text"]
        self.assertIn("timber screens", text)
        for leak in ("Botanic", "road", "homeowner", "wife", "children", "Hyde Park", "street"):
            self.assertNotIn(leak, text)

    def test_page_with_only_boilerplate_is_not_counted(self):
        url = "https://www.archdaily.com/2/x"
        with self.serve({url: article(["You'll now receive updates based on what you follow! Personalize your stream."])}):
            self.assertEqual(sw.collect_page(FC, {}, {"url": url}), [])

    def test_private_home_never_gets_public_comments(self):
        root = sw.RAW.parent
        (root / "buildings.json").write_text("[]", encoding="utf-8")
        (root / "cg.json").write_text(json.dumps({"buildings": [{"id": "teh", "name": "Touching Eden House",
                                                                  "private": True}]}), encoding="utf-8")
        hwz = "https://forums.hardwarezone.com.sg/threads/teh.1/"
        cna = "https://cnaluxury.channelnewsasia.com/teh"
        (root / "src.json").write_text(json.dumps({"teh": {"match": ["touching eden"], "pages": [
            {"url": hwz, "keep": "all"}, {"url": cna, "keep": "all"}]}}), encoding="utf-8")
        pages = {hwz: hwz_page([hwz_post(1, "a", "I walked past Touching Eden House today, lovely")]),
                 cna: article([self.DESIGN, "Wallflower Architects designed Touching Eden House as a pavilion."])}
        with self.serve(pages), mock.patch.object(sw, "BUILDINGS", root / "buildings.json"), \
                mock.patch.object(sw, "CG", root / "cg.json"), mock.patch.object(sw, "SOURCES_FILE", root / "src.json"), \
                mock.patch.object(sw, "ROOT", root), mock.patch.object(sys, "argv", ["x"]):
            sw.main()
        expert = json.loads((sw.RAW / "expert_web.json").read_text(encoding="utf-8"))
        self.assertEqual([m["source"] for m in expert], ["cna_luxury"])
        public = sw.RAW / "public_web.json"
        self.assertTrue(not public.exists() or json.loads(public.read_text(encoding="utf-8")) == [])


if __name__ == "__main__":
    unittest.main()
