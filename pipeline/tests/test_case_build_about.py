"""case_build_about.py: the MBS-format fact sheet from a context card and the sheet's facts, with gaps marked."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import case_build_about as ab


class AboutTest(unittest.TestCase):
    def test_build(self):
        card = {"story": "A block.", "client": "—", "designers": "Someone", "programme": "Shops", "access": "Public",
                "completed": "1983", "awards": ["An award"], "sources": ["https://example.org"]}
        facts = [{"fact": "Built for traders", "section": "Who / Story"}, {"fact": "Ignored", "section": "Notes"}]
        a = ab.build("x", {}, card, {"type": "Mixed-use"}, facts)
        for k in ("intro", "why", "what", "who", "when", "awards", "sources"):
            self.assertIn(k, a)
        self.assertEqual(a["intro"], "A block.")
        self.assertIn(["Client", "—"], a["why"])
        self.assertIn(["Fact", "Built for traders"], a["who"])          # first known section wins
        self.assertNotIn("Ignored", str(a))
        self.assertIn(["Opened", "1983"], a["when"])
        self.assertIn("Building facts", a["sources"])

    def test_empty_card(self):
        a = ab.build("x", {}, {}, {}, [])
        self.assertEqual(a["what"][0], ["Type", "—"])
        self.assertEqual(a["awards"], [])


if __name__ == "__main__":
    unittest.main()
