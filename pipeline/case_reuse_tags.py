"""Tier 3 tagging without Claude for the public comments (owner: John). Used by run_case.py in place of step 2's
Claude tagging when a place has fewer than 15 public comments.

Every kept public comment was already tagged with its values by classify.py (pipeline/raw/tagged.json: value,
+/- and the exact words). A tier 3 page has one feature, the whole place, so those tags are all the case tagging
needs: each tag becomes one row on the general feature, with the same value, polarity and evidence.

Expert texts were not tagged by classify.py, so they are still tagged by Claude, but only them:

    python3 pipeline/case_reuse_tags.py <id> <export dir>
      - no expert texts, or experts_answer.json written: writes answer_NN.json for every batch_NN.json
      - expert texts and no experts_answer.json: writes experts.json and exits 2 (waiting for Claude)

experts_answer.json has the same format as an answer_NN.json (rules.md), for the ids in experts.json.
classify.py --import then checks every row as usual (evidence copied from the text, known feature and value).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
WAIT = 2
VALUE = {"aesthetic": "Aesthetic", "functional": "Functional", "place_attachment": "Place attachment", "social": "Social",
         "cultural": "Cultural", "environmental": "Environmental", "economic": "Economic", "technical": "Technical",
         "wellbeing": "Wellbeing", "contextual": "Contextual"}


def norm(s):
    return " ".join(str(s or "").split()).lower()


def public_tags(bid, raw=RAW):
    """{normalised comment text: [tag]} for this place's kept, tagged public comments in tagged.json."""
    out = {}
    for m in json.loads((raw / "tagged.json").read_text(encoding="utf-8")):
        if m.get("building_id") == bid and m.get("group", "public") == "public" and (m.get("filter") or {}).get("status") == "kept" \
                and m.get("tags") is not None:
            out[norm(m.get("text"))] = m["tags"]
    return out


def rows_from_tags(tags, general):
    """One answer row per classify.py tag, all on the general feature."""
    return [{"feature": general, "marks": [{"value": VALUE[t["dimension"]], "polarity": t["polarity"]}],
             "evidence": t["evidence"], "doubtful": False, "doubt_reason": ""}
            for t in tags if t.get("dimension") in VALUE and t.get("polarity") in ("+", "-") and t.get("evidence")]


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    bid, exp = argv[0], Path(argv[1])
    s = json.loads((ROOT / "pipeline" / "case_studies" / f"{bid}.json").read_text(encoding="utf-8"))
    general = s["features"][0]["name"]
    batches = sorted(exp.glob("batch_*.json"))
    texts = [c for b in batches for c in json.loads(b.read_text(encoding="utf-8"))]
    experts = [c for c in texts if str(c.get("side", "")).lower() != "public"]
    ans_path = exp / "experts_answer.json"
    if experts and not ans_path.exists():
        (exp / "experts.json").write_text(json.dumps(experts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{len(experts)} expert text(s) to tag: read {exp}/rules.md and experts.json, write experts_answer.json there.")
        return WAIT
    expert_rows = {r["id"]: r for r in (json.loads(ans_path.read_text(encoding="utf-8"))["results"] if experts else [])}
    tags = public_tags(bid)
    missing = 0
    for b in batches:
        res = []
        for c in json.loads(b.read_text(encoding="utf-8")):
            if str(c.get("side", "")).lower() == "public":
                t = tags.get(norm(c["text"]))
                missing += t is None
                rows = rows_from_tags(t or [], general)
                res.append({"id": c["id"], "rows": rows,
                            "untagged_note": "" if rows else ("not in tagged.json" if t is None else "no value tagged by classify.py")})
            else:
                r = expert_rows.get(c["id"]) or {"id": c["id"], "rows": [], "untagged_note": "no answer in experts_answer.json"}
                res.append(r)
        (exp / b.name.replace("batch_", "answer_")).write_text(json.dumps({"results": res}, indent=1, ensure_ascii=False) + "\n",
                                                               encoding="utf-8")
    print(f"Answers written from tagged.json for {sum(1 for c in texts if c not in experts)} public comment(s)"
          + (f" ({missing} not found there, left untagged)" if missing else "") + f" and {len(experts)} expert text(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
