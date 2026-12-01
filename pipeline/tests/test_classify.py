"""Tests for pipeline/classify.py, with a fake Claude client (no key, no cost).

Run: python3 -m unittest discover pipeline/tests
"""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import classify as cl  # noqa: E402

try:
    import anthropic  # noqa: F401
    HAVE_SDK = True
except ImportError:
    HAVE_SDK = False


def m(i, text, bid="mbs", status="kept", group="public"):
    return {"id": f"c{i}", "building_id": bid, "group": group, "source": "google", "text": text,
            "filter": {"status": status, "reason": None}}


def reply(results, stop="end_turn"):
    return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=json.dumps({"results": results}))],
                           usage=SimpleNamespace(input_tokens=100, cache_read_input_tokens=50, output_tokens=20))


class FakeClient:
    """Answers like Claude: tags 'peaceful' as wellbeing, marks 'promo' off topic."""

    def __init__(self, cut_off_over=None, refuse=False):
        self.calls, self.cut_off_over, self.refuse = [], cut_off_over, refuse
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.calls.append(kw)
        batch = json.loads(kw["messages"][0]["content"].split("\n\n", 1)[1])
        if self.refuse:
            return reply([], stop="refusal")
        if self.cut_off_over and len(batch) > self.cut_off_over:
            return reply([], stop="max_tokens")
        out = []
        for c in batch:
            tags = [{"dimension": "wellbeing", "polarity": "+", "evidence": "so peaceful"}] if "peaceful" in c["comment"] else []
            out.append({"id": c["id"], "off_topic": "promo" in c["comment"], "tags": tags})
        return reply(out)


class CleanTags(unittest.TestCase):
    def test_evidence_must_be_in_the_comment(self):
        tags = [{"dimension": "aesthetic", "polarity": "+", "evidence": "Stunning facade"},
                {"dimension": "wellbeing", "polarity": "-", "evidence": "made up words"},
                {"dimension": "aesthetic", "polarity": "+", "evidence": "facade"},  # same dimension+polarity: once
                {"dimension": "nonsense", "polarity": "+", "evidence": "Stunning"}]
        self.assertEqual(cl.clean_tags(tags, "stunning FACADE, but so hot inside"),
                         [{"dimension": "aesthetic", "polarity": "+", "evidence": "Stunning facade"}])

    def test_schema_uses_every_codebook_key(self):
        enum = cl.SCHEMA["properties"]["results"]["items"]["properties"]["tags"]["items"]["properties"]["dimension"]["enum"]
        self.assertEqual(enum, [d["key"] for d in cl.CODEBOOK["dimensions"]])
        self.assertEqual(len(enum), 10)

    def test_cache_key_changes_with_text(self):
        self.assertNotEqual(cl.cache_key(m(1, "a")), cl.cache_key(m(1, "b")))


@unittest.skipUnless(HAVE_SDK, "anthropic SDK not installed")
class Batches(unittest.TestCase):
    def setUp(self):
        self.cache, self.saves = {}, 0

    def run_with(self, client, todo):
        def save():
            self.saves += 1
        return cl.run_batches(client, todo, {"mbs": "Marina Bay Sands"}, self.cache, save, log=lambda *a: None)

    def test_request_shape(self):
        client = FakeClient()
        self.run_with(client, [m(1, "so peaceful at night")])
        kw = client.calls[0]
        self.assertEqual(kw["model"], "claude-opus-5-5")
        self.assertEqual(kw["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", kw["betas"])
        self.assertEqual(kw["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(kw["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertNotIn("thinking", kw, "Opus 5.5 always thinks; effort controls depth")
        sent = json.loads(kw["messages"][0]["content"].split("\n\n", 1)[1])
        self.assertEqual(sent[0]["building"], "Marina Bay Sands")
        self.assertNotIn("author", json.dumps(sent))

    def test_batches_of_twenty_and_results_cached(self):
        client = FakeClient()
        todo = [m(i, "so peaceful here" if i % 2 else "promo code inside") for i in range(45)]
        failed = self.run_with(client, todo)
        self.assertEqual((failed, len(client.calls), len(self.cache)), ([], 3, 45))
        self.assertEqual(self.saves, 3, "saved after every batch, so a crash loses little")
        self.assertEqual(self.cache[cl.cache_key(todo[1])]["tags"][0]["dimension"], "wellbeing")
        self.assertTrue(self.cache[cl.cache_key(todo[0])]["off_topic"])

    def test_cut_off_batch_is_split_and_retried(self):
        client = FakeClient(cut_off_over=5)
        failed = self.run_with(client, [m(i, "so peaceful") for i in range(20)])
        self.assertEqual((failed, len(self.cache)), ([], 20))

    def test_refused_batch_is_reported_not_fatal(self):
        failed = self.run_with(FakeClient(refuse=True), [m(1, "so peaceful")])
        self.assertEqual(len(failed), 1)
        self.assertEqual(self.cache, {})

    def test_auth_error_stops_the_run(self):
        import anthropic
        err = anthropic.AuthenticationError.__new__(anthropic.AuthenticationError)  # no HTTP response needed
        Exception.__init__(err, "bad key")
        client = FakeClient()
        client.beta.messages.create = lambda **kw: (_ for _ in ()).throw(err)
        with self.assertRaises(anthropic.AuthenticationError):
            self.run_with(client, [m(1, "so peaceful")])


class ApplyTags(unittest.TestCase):
    def test_tags_and_off_topic_applied_to_kept_public_only(self):
        ms = [m(1, "so peaceful"), m(2, "promo code"), m(3, "removed already", status="removed"),
              m(4, "expert text", group="expert")]
        cache = {cl.cache_key(ms[0]): {"off_topic": False, "tags": [{"dimension": "wellbeing", "polarity": "+", "evidence": "so peaceful"}]},
                 cl.cache_key(ms[1]): {"off_topic": True, "tags": []},
                 cl.cache_key(ms[3]): {"off_topic": True, "tags": []}}
        self.assertEqual(cl.apply_tags(ms, cache), (2, 1))
        self.assertEqual(ms[0]["tags"][0]["dimension"], "wellbeing")
        self.assertEqual(ms[1]["filter"], {"status": "removed", "reason": "off_topic"})
        self.assertNotIn("tags", ms[2])
        self.assertNotIn("tags", ms[3], "expert texts are not tagged here")
        self.assertEqual(ms[3]["filter"]["status"], "kept")


class ImportTags(unittest.TestCase):
    def test_import_checks_evidence_and_applies_rest_rule(self):
        ms = [m(1, "so peaceful here"), m(2, "the laksa was bland"), m(3, "nice", status="removed")]
        ms[1]["source"] = ms[2]["source"] = "happycow"
        by_id = {"c1": {"off_topic": False, "tags": [{"dimension": "wellbeing", "polarity": "+", "evidence": "so peaceful"},
                                                     {"dimension": "aesthetic", "polarity": "+", "evidence": "not in text"}]},
                 "c9": {"off_topic": False, "tags": []},
                 "_rest_off_topic": {"sources": ["happycow"], "buildings": ["mbs"]}}
        cache = {}
        self.assertEqual(cl.import_tags(ms, by_id, cache), (2, 1, ["c9"]))
        self.assertEqual(cache[cl.cache_key(ms[0])]["tags"], [{"dimension": "wellbeing", "polarity": "+", "evidence": "so peaceful"}])
        self.assertTrue(cache[cl.cache_key(ms[1])]["off_topic"], "unlisted comment from a rest-rule source")
        self.assertNotIn(cl.cache_key(ms[2]), cache, "removed comments are left alone")


if __name__ == "__main__":
    unittest.main()
