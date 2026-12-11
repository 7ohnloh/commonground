"""case_fetch_photos.py: photos.json entry in the MBS format (main photo + gallery); no network needed."""
import sys, unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import case_fetch_photos as fp


class PhotosTest(unittest.TestCase):
    def test_entry(self):
        f = lambda c: {"credit": "Photo: A, CC BY 2.5, via Wikimedia Commons", "page": "https://commons.wikimedia.org/wiki/File:" + c, "cap": c}
        e = fp.entry("x", [("a.jpg", f("a")), ("b.jpg", f("b")), ("c.jpg", f("c"))])
        self.assertEqual(e["src"], "photos/x.jpg")
        self.assertEqual([g["src"] for g in e["gallery"]], ["photos/x-2.jpg", "photos/x-3.jpg"])
        self.assertEqual(e["gallery"][0]["cap"], "b")
        self.assertIsNone(fp.entry("x", []))

    def test_keeps_team_photo_and_adds_to_gallery(self):
        old = {"src": "photos/x.jpg", "credit": "Team photo", "gallery": [{"src": "photos/x-2.jpg", "credit": "c"}]}
        f = {"credit": "Photo: A, CC0, via Wikimedia Commons", "page": "https://commons.wikimedia.org/wiki/File:n.jpg", "cap": "n"}
        e = fp.entry("x", [("n.jpg", f)], old, ["photos/x-3.jpg"])
        self.assertEqual((e["src"], e["credit"]), ("photos/x.jpg", "Team photo"))
        self.assertEqual([g["src"] for g in e["gallery"]], ["photos/x-2.jpg", "photos/x-3.jpg"])

    def test_free_names_skip_used(self):
        self.assertEqual(fp.free_names("zz-no-such-place", 2, {"photos/zz-no-such-place.jpg"}),
                         ["photos/zz-no-such-place-2.jpg", "photos/zz-no-such-place-3.jpg"])

    def test_have_files(self):
        old = {"src": "a", "source": "https://commons.wikimedia.org/wiki/File:A_%E2%80%93_B.jpg",
               "gallery": [{"src": "b", "source": "https://commons.wikimedia.org/wiki/File:C D.jpg"}, {"src": "c"}]}
        self.assertEqual(fp.have_files(old), {"A_\u2013_B.jpg", "C_D.jpg"})

    def test_pick_adds_listed_files_only_when_enough(self):
        old = {"src": "photos/x.jpg"}
        found = {n: {"credit": "c", "page": "p", "cap": n, "thumb": "t", "licence": "CC0"} for n in ("a.jpg", "b.jpg", "X_s.jpg")}
        with mock.patch.object(fp, "search", lambda q, n=20: ["X_s.jpg"]), \
             mock.patch.object(fp, "info", lambda names: {n: dict(found[n]) for n in names if n in found}):
            two = fp.pick({"photos": {"files": ["a.jpg", "b.jpg"]}}, {"name": "X"}, old)
            one = fp.pick({"photos": {"files": ["a.jpg"]}}, {"name": "X"}, old)
        self.assertEqual([n for n, _ in two], ["a.jpg", "b.jpg"])          # 1 + 2 = 3: no search hits added
        self.assertEqual([n for n, _ in one], ["a.jpg", "X_s.jpg"])          # topped up to 3 from the search

    def test_about_place(self):
        fc = {"name": "Fort Canning Park"}
        self.assertTrue(fp.about_place("Fort_Canning_Park_09-11-2023(1).jpg", fc))
        self.assertFalse(fp.about_place("Boat_Quay_aan_de_Singaporerivier_in_Singapore.jpg", fc))
        self.assertTrue(fp.about_place("Singapore Esplanade-Theatres-on-the-Bay-02.jpg", {"name": "Esplanade"}))

    def test_free_licences_only(self):
        for ok in ("CC BY 2.5", "CC BY-SA 4.0", "CC0", "Public domain"):
            self.assertTrue(fp.FREE.match(ok), ok)
        for bad in ("Fair use", "All rights reserved", "CC BY-NC 2.0"):
            self.assertFalse(fp.FREE.match(bad), bad)

    def test_artist(self):
        self.assertEqual(fp.clean_artist('<a href="x">Terence Ong</a> (talk)'), "Terence Ong")
        self.assertEqual(fp.clean_artist("Atelierdreiseitl (= www.dreiseitl.de; OTRS confirmation)"), "Atelierdreiseitl")


if __name__ == "__main__":
    unittest.main()
