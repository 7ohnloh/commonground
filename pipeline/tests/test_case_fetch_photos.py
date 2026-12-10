"""case_fetch_photos.py: photos.json entry in the MBS format (main photo + gallery); no network needed."""
import sys, unittest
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

    def test_free_licences_only(self):
        for ok in ("CC BY 2.5", "CC BY-SA 4.0", "CC0", "Public domain"):
            self.assertTrue(fp.FREE.match(ok), ok)
        for bad in ("Fair use", "All rights reserved", "CC BY-NC 2.0"):
            self.assertFalse(fp.FREE.match(bad), bad)

    def test_artist(self):
        self.assertEqual(fp.clean_artist('<a href="x">Terence Ong</a> (talk)'), "Terence Ong")


if __name__ == "__main__":
    unittest.main()
