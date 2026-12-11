"""Start a case study and draft its feature list from the comments (owner: John). Step 0 of the pipeline.

The feature list (the parts of a place people talk about) used to be written by hand. This step drafts it
from the building's own comments, starting from a template for its type (pipeline/case_templates.json:
building or park), and writes it into the settings file. A person can still change it later; run_case.py
puts the drafted list on its end-of-run review list.

    python3 pipeline/case_draft_features.py <building id> --export     # writes rules + comments for Claude
    (Claude Code reads pipeline/raw/case_<id>_features/rules.md and writes answer.json there)
    python3 pipeline/case_draft_features.py <building id> --import     # checks the answer, writes the features

Like tagging (classify.py --export / --import), it needs no API key: the drafting is done by Claude in a
Claude Code session. run_case.py runs both halves for you.

What it writes: pipeline/case_studies/<id>.json. If the file does not exist yet it is created from cg.json
(name, id, type, output folder, photo search, public_only when there are no expert texts). Features are
only replaced with --force once they exist.

Checks on the answer (so nothing is invented):
- every evidence quote must be the exact words of the comment it cites;
- a feature needs at least min_comments different comments (template, default 3), else it is dropped and
  its comments count under the general feature;
- at most max_features (default 10), the general feature always first;
- a 'place' feature needs a drawing layer from the template's list (case_site_model.py), else it becomes
  an 'aspect' (counted under the whole place).
- --max N lowers the feature cap (run_case.py uses 6 for a basic deep dive).
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
SETTINGS = ROOT / "pipeline" / "case_studies"
TEMPLATES = ROOT / "pipeline" / "case_templates.json"
CG = ROOT / "src" / "artifact" / "data" / "cg.json"


def norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def place_type(building):
    t = norm(building.get("type"))
    return "park" if t.startswith("park") or "nature reserve" in t or t.startswith("garden") else "building"


def counted(bid, raw=RAW):
    """The comments the map counts for this building, and its expert texts: [{id, group, text}]."""
    src = raw / "tagged.json" if (raw / "tagged.json").exists() else raw / "filtered.json"
    if not src.exists():
        sys.exit(f"{src} not found: clone the data repo into pipeline/raw (README.md, \"Raw data (team only)\")")
    out = [{"id": m["id"], "group": m.get("group", "public"), "text": m.get("text") or ""}
           for m in json.loads(src.read_text(encoding="utf-8"))
           if m.get("building_id") == bid and (m.get("filter") or {}).get("status") == "kept" and m.get("text")]
    import case_build_sheet as cbs
    seen = {cbs.norm_text(c["text"]) for c in out}
    out += [{"id": a["id"], "group": "expert", "text": a["text"]} for a in cbs.award_texts(bid) if cbs.norm_text(a["text"]) not in seen]
    if not out:
        sys.exit(f"No counted comments for {bid!r} in {src.name}")
    return out


def init_settings(bid, cg=None, comments=None):
    """A new settings file for this building, from cg.json. Returns the dict (not saved)."""
    cg = cg or json.loads(CG.read_text(encoding="utf-8"))
    b = next((x for x in cg["buildings"] if x["id"] == bid), None)
    if b is None:
        sys.exit(f"{bid!r} is not a building id in cg.json")
    kind = place_type(b)
    experts = sum(1 for c in comments or [] if c["group"] == "expert")
    return {
        "_note": f"Settings for the {b['name']} case study. Started by pipeline/case_draft_features.py from cg.json; "
                 "features drafted by Claude from the comments. Edit any of it and re-run pipeline/run_case.py.",
        "building": b["name"],
        "building_id": bid,
        "type": kind,
        "out_dir": f"src/artifact/data/{bid}-case-study",
        "public_only": experts == 0,
        "features": [],
        "feature_parts": {},
        "photos": {"search": f"\"{b['name']}\" Singapore", "max": 5},
    }


def rules(settings, template, comments):
    t = template[settings["type"]]
    lines = [
        f"# Draft the feature list for {settings['building']} ({settings['type']})",
        "",
        "Read every text in comments.json. List the parts or aspects of this place that people actually talk about,",
        "so each comment can later be tagged against one or more of them. Write the result to answer.json in this folder.",
        "",
        "Start from this template and keep, rename, drop or add features to fit the comments:",
        "",
    ]
    for f in t["features"]:
        lines.append(f"- {f['name']} ({f['kind']}{', osm: ' + f['osm'] if f.get('osm') else ''}): {f['description']}")
    lines += [
        "",
        "Rules",
        f"- Always include \"{t['general']}\" first, for comments about the place as a whole.",
        f"- Every other feature needs at least {t['min_comments']} different comments as evidence. Fewer and it is dropped.",
        f"- At most {t['max_features']} features in all. Prefer the place's own names (e.g. a named river or pond) when comments use them.",
        "- kind is 'place' if you could point to it on a drawing of the place, else 'aspect'.",
    ]
    lines.append(f"- Every 'place' needs osm, one of: {', '.join(t['layers'])} (the drawing layer it belongs to"
                 + ("; roof, main and ground are the building itself" if "roof" in t["layers"] else "")
                 + "; any building inside a park, historic ones included, is on 'facilities', and 'structures' is only"
                   " bridges, dams and piers)."
                 + " Two or more features on one layer share one explorer part, so give each its own layer where you can.")
    lines += [
        "- Evidence quotes must be the exact words of the comment (a short phrase is enough). Expert texts count too.",
        "- Descriptions: one plain sentence saying what the feature covers.",
        "",
        "answer.json:",
        '{"features": [{"name": "...", "description": "...", "kind": "place|aspect", "osm": "water", ',
        '               "evidence": [{"id": "<comment id>", "quote": "exact words"}]}]}',
        "",
        f"{len(comments)} texts ({sum(c['group'] == 'expert' for c in comments)} expert).",
    ]
    return "\n".join(lines) + "\n"


def check(answer, settings, template, comments):
    """Checked features and review notes from Claude's answer."""
    t = template[settings["type"]]
    text = {c["id"]: norm(c["text"]) for c in comments}
    general = t["general"]
    notes, kept, seen = [], [], set()
    for f in answer.get("features", []):
        name = str(f.get("name") or "").strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        ids = {e.get("id") for e in f.get("evidence", []) if e.get("id") in text and norm(e.get("quote")) and norm(e.get("quote")) in text[e.get("id")]}
        bad = len(f.get("evidence", [])) - len(ids)
        if bad > 0:
            notes.append(f"{name}: {bad} evidence quote(s) not found in the comment, ignored")
        kind = f.get("kind") if f.get("kind") in ("place", "aspect") else "aspect"
        osm = f.get("osm") if f.get("osm") in t["layers"] else None
        if kind == "place" and not osm:
            notes.append(f"{name}: no drawing layer, treated as about the whole place")
            kind = "aspect"
        item = {"name": name, "description": str(f.get("description") or "").strip() or name, "kind": kind, "n": len(ids)}
        if kind == "place":
            item["osm"] = osm
        if name != general and len(ids) < t["min_comments"]:
            notes.append(f"{name}: only {len(ids)} comment(s), dropped (below {t['min_comments']})")
            continue
        kept.append(item)
    gen = next((k for k in kept if k["name"] == general), None) or {"name": general, "kind": "aspect", "n": 0,
                                                                     "description": next(f["description"] for f in t["features"] if f["name"] == general)}
    rest = sorted((k for k in kept if k["name"] != general), key=lambda k: -k["n"])
    if len(rest) > t["max_features"] - 1:
        notes += [f"{k['name']}: dropped, over {t['max_features']} features" for k in rest[t["max_features"] - 1:]]
        rest = rest[:t["max_features"] - 1]
    out = []
    for k in [gen] + rest:
        f = {"name": k["name"], "description": k["description"], "kind": k["kind"],
             "source": f"Drafted by Claude from {k['n']} comment(s) (case_draft_features.py)" if k["n"] else "Template"}
        if k.get("osm"):
            f["osm"] = k["osm"]
        out.append(f)
    return out, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("bid", help="building id in cg.json (also the case-study slug)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--export", action="store_true", help="write rules.md and comments.json for Claude")
    g.add_argument("--import", dest="imp", action="store_true", help="check answer.json and write the features")
    ap.add_argument("--force", action="store_true", help="replace features that already exist")
    ap.add_argument("--max", type=int, help="at most this many features (default: the template's max_features)")
    a = ap.parse_args(argv)

    template = json.loads(TEMPLATES.read_text(encoding="utf-8"))
    if a.max:
        for k in ("building", "park"):
            template[k]["max_features"] = min(template[k]["max_features"], a.max)
    comments = counted(a.bid)
    path = SETTINGS / f"{a.bid}.json"
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else init_settings(a.bid, comments=comments)
    settings.setdefault("type", "building")
    if not path.exists():
        path.write_text(json.dumps(settings, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Started {path.relative_to(ROOT)} from cg.json ({settings['type']}, "
              f"{'public only' if settings['public_only'] else 'public and expert'})")
    if settings.get("features") and not a.force:
        print(f"{path.relative_to(ROOT)} already has {len(settings['features'])} features; kept (use --force to redraft)")
        return settings
    d = RAW / f"case_{a.bid}_features"
    if a.export:
        d.mkdir(parents=True, exist_ok=True)
        (d / "rules.md").write_text(rules(settings, template, comments), encoding="utf-8")
        (d / "comments.json").write_text(json.dumps(comments, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {d.relative_to(ROOT)}/rules.md and comments.json ({len(comments)} texts). "
              f"Claude: read rules.md, write answer.json there, then run with --import.")
        return None
    ans = d / "answer.json"
    if not ans.exists():
        sys.exit(f"{ans.relative_to(ROOT)} not found: run --export and have Claude write it first")
    feats, notes = check(json.loads(ans.read_text(encoding="utf-8")), settings, template, comments)
    settings["features"] = feats
    settings["_review"] = [f"Drafted features: {', '.join(f['name'] for f in feats)}"] + notes
    path.write_text(json.dumps(settings, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(feats)} features to {path.relative_to(ROOT)}: " + "; ".join(f["name"] for f in feats))
    for n in notes:
        print("  check:", n)
    return settings


if __name__ == "__main__":
    main()
