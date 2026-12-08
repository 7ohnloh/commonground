"""Tests for pipeline/save_raw.py. Run: python3 -m unittest discover pipeline/tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import save_raw as sr  # noqa: E402


class Checks(unittest.TestCase):
    def test_keys_and_passwords_are_blocked(self):
        paths = [".env", "sub/.env.local", "google.key", "api_key.txt", "my-token.json", "credentials.json",
                 "tagged.json", "public_google.json", "cache_web/abc.html", "exports/comments.csv"]
        self.assertEqual(sr.blocked(paths), paths[:6])

    def test_files_over_the_limit_are_flagged(self):
        mb = 1024 * 1024
        self.assertEqual(sr.too_big({"a.json": 10 * mb, "b.json": 120 * mb}), ["b.json"])


if __name__ == "__main__":
    unittest.main()
