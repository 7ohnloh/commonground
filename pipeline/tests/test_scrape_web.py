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
            r = mock.Mock(status_code=200 if url in pages else 404, encoding="utf-8")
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


if __name__ == "__main__":
    unittest.main()
