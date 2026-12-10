"""Card picks for a deep dive's part-by-part explorer (owner: John).

    python3 pipeline/case_picks.py <slug> --export   # write rules.md and parts.json for Claude
    (Claude Code reads pipeline/raw/case_<slug>_picks/rules.md and writes answer.json there)
    python3 pipeline/case_picks.py <slug> --import   # check answer.json, write data/<slug>-case-study/picks.json

Each part card in the explorer (the MBS layout: description, label box with quotes, "Most talked-about values",
"Each group in detail") shows, per part:
    about  a one- or two-sentence description of the part
    show   (optional) the label in the coloured box, when the sheet's category label alone would mislead
    keys   the 3 values that matter most for the part (rows of "Most talked-about values")
    q      2-3 quotes that show it: [comment id, the start of its tagged quote in tags.json]
MBS's picks are written by hand in app.js. For other case studies run_case.py runs this step after the page
data is exported; a part with no picks falls back to the feature description, the sheet's label, its most
mentioned values and the first quotes found, so the page works before (or without) this step.

The import checks every pick against the case study's data: values must be tagged on that part, and each quote
must be a tagged quote on that part (so the words on the card are exactly the comment's words).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "src" / "artifact" / "data"
RAW = ROOT / "pipeline" / "raw"
MAX_ABOUT = 260


def load(slug):
    d = DATA / f"{slug}-case-study"
    rd = lambda f: json.loads((d / f).read_text(encoding="utf-8")) if (d / f).exists() else None  # noqa: E731
    need = {f: rd(f) for f in ("findings.json", "tags.json", "features.json", "meta.json")}
    missing = [f for f, v in need.items() if v is None]
    if missing:
        raise SystemExit(f"{d.relative_to(ROOT)}: {', '.join(missing)} not found: run case_export_sheet.py first")
    return d, need, rd("explorer.json"), rd("about.json")


def parts_of(findings, tags, features, values, explorer):
    """Per part: name, features with descriptions, label, counts per value and the tagged quotes."""
    names = (explorer or {}).get("names", {})
    desc = {f["name"]: f.get("description", "") for f in features}
    out = []
    for p in findings.get("parts", []):
        feats = [f["feature"] for f in p.get("features", [])]
        rows = [t for t in tags if t.get("feature") in feats]
        counts = {}
        for side in ("Public", "Expert"):
            ids = {t["comment_id"] for t in rows if t["side"] == side}
            per = {}
            for v in values:
                pos = {t["comment_id"] for t in rows if t["side"] == side and t.get("values", {}).get(v) in ("+",)}
                neg = {t["comment_id"] for t in rows if t["side"] == side and t.get("values", {}).get(v) in ("-",)}
                if pos or neg:
                    per[v] = {"positive": len(pos), "negative": len(neg)}
            counts[side.lower()] = {"comments": len(ids), "values": per}
        quotes, seen = [], set()
        for t in rows:
            if t.get("quote") and (t["comment_id"], t["quote"]) not in seen:
                seen.add((t["comment_id"], t["quote"]))
                quotes.append({"comment_id": t["comment_id"], "side": t["side"], "quote": t["quote"],
                               "values": t.get("values", {})})
        out.append({"part": p["part"], "name": (names.get(p["part"]) or [p["part"]])[0], "label": p.get("label", ""),
                    "features": [{"name": f, "description": desc.get(f, "")} for f in feats],
                    "counts": counts, "quotes": quotes})
    return out


def rules(building, parts, about):
    return "\n".join([
        f"# Card picks: {building}",
        "",
        "parts.json lists the parts of the part-by-part explorer. For each part it gives the features in it (with the",
        "sheet's description), the sheet's label, how many public comments and expert texts speak well (+) or badly (-)",
        "of it on each value, and every tagged quote. facts.json is the building's fact sheet.",
        "",
        "For every part write, in answer.json:",
        f"- about: one or two plain sentences (at most {MAX_ABOUT} characters) saying what the part is, for a visitor who",
        "  has never been there. Use only the feature descriptions, the facts and what the comments make plain; no",
        "  numbers that are not in them, no opinions. For \"site\" say what the place is as a whole and that these",
        "  comments are about it in general, not one part.",
        "- show: leave it out, unless the sheet's label alone would mislead. Then a short label (at most 40 characters)",
        "  such as \"Experts talk about it far more\", \"Both negative\" or \"Contrasting · rests on 1 expert text\".",
        "- keys: the 3 values that matter most for this part, from the values listed in its counts: the ones raised most,",
        "  and any where public and experts clearly differ. Fewer than 3 only if fewer are tagged. Use the value names",
        "  exactly as they appear in parts.json.",
        "- q: 2 or 3 quotes that best show what people say about this part: [comment_id, the first 3 to 6 words of the",
        "  quote exactly as in parts.json]. Include an expert quote when the part has one. Prefer quotes that make a",
        "  point (a reason, a contrast) over plain praise, and avoid near-duplicates.",
        "",
        "answer.json:",
        "{\"parts\": {\"<part>\": {\"about\": \"...\", \"keys\": [\"...\", \"...\", \"...\"], \"q\": [[\"P-01\", \"The first words\"], ...]}, ...}}",
        "",
        "A part with no tagged comments can be left out (the page shows its own fallback).",
        "",
        f"Parts: {', '.join(p['part'] for p in parts)}",
    ]) + "\n"


def check(answer, parts, values):
    """The picks that pass, per part, and a list of problems (picks that fail are dropped, not guessed)."""
    by = {p["part"]: p for p in parts}
    ok, bad = {}, []
    for pid, a in (answer.get("parts") or {}).items():
        p = by.get(pid)
        if p is None:
            bad.append(f"{pid}: not a part of this explorer")
            continue
        o = {}
        about = (a.get("about") or "").strip()
        if about:
            if len(about) > MAX_ABOUT:
                bad.append(f"{pid}: about is {len(about)} characters (at most {MAX_ABOUT})")
            else:
                o["about"] = about
        show = (a.get("show") or "").strip()
        if show:
            if len(show) > 40:
                bad.append(f"{pid}: show is longer than 40 characters")
            else:
                o["show"] = show
        tagged = set(p["counts"]["public"]["values"]) | set(p["counts"]["expert"]["values"])
        keys = []
        for v in a.get("keys") or []:
            if v not in values:
                bad.append(f"{pid}: {v!r} is not a value")
            elif v not in tagged:
                bad.append(f"{pid}: {v!r} is not tagged on this part")
            elif v not in keys:
                keys.append(v)
        if keys:
            o["keys"] = keys[:3]
        q = []
        for item in a.get("q") or []:
            cid, start = (list(item) + ["", ""])[:2]
            if any(x["comment_id"] == cid and start and x["quote"].startswith(start) for x in p["quotes"]):
                q.append([cid, start])
            else:
                bad.append(f"{pid}: no tagged quote of {cid} on this part starts with {start!r}")
        if q:
            o["q"] = q[:3]
        if o:
            ok[pid] = o
    return ok, bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("slug")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--export", action="store_true", help="write rules.md and parts.json for Claude")
    g.add_argument("--import", dest="imp", action="store_true", help="check answer.json and write picks.json")
    a = ap.parse_args(argv)
    out_dir, need, explorer, about = load(a.slug)
    values = need["meta.json"]["values"]
    parts = parts_of(need["findings.json"], need["tags.json"], need["features.json"], values, explorer)
    d = RAW / f"case_{a.slug}_picks"
    building = (explorer or {}).get("building") or a.slug
    if a.export:
        d.mkdir(parents=True, exist_ok=True)
        (d / "parts.json").write_text(json.dumps(parts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        (d / "facts.json").write_text(json.dumps({k: v for k, v in (about or {}).items() if k != "_note"}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        (d / "rules.md").write_text(rules(building, parts, about), encoding="utf-8")
        print(f"Wrote {d.relative_to(ROOT)}/rules.md, parts.json and facts.json ({len(parts)} parts). "
              f"Claude: read rules.md, write answer.json there, then run with --import.")
        return 0
    ans = d / "answer.json"
    if not ans.exists():
        raise SystemExit(f"{ans.relative_to(ROOT)} not found: run --export, then write the answers")
    ok, bad = check(json.loads(ans.read_text(encoding="utf-8")), parts, values)
    for b in bad:
        print("  dropped: " + b)
    res = {"_note": "Written by pipeline/case_picks.py from Claude's answer.json (checked against tags.json). "
                    "The explorer's part cards read it; a part left out uses the page's fallback.", "parts": ok}
    (out_dir / "picks.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {(out_dir / 'picks.json').relative_to(ROOT)}: picks for {len(ok)} of {len(parts)} parts"
          + (f", {len(bad)} dropped (see above)" if bad else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
