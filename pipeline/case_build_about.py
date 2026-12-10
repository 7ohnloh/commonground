"""Write the short fact sheet (about.json) for a case study's "More details" columns, in the MBS format.

data/mbs-case-study/about.json was written by hand from the MBS sheet's Building facts tab and the building's
context card. This script does the same for any case study, so every deep dive gets the same top section:
  intro                 the context card's story (data/context.json)
  why / what / who / when   rows from the context card (Client, Designers, Type, Programme, Size, Access, Opened),
                        plus every checked fact in the sheet's Building facts tab (facts.json), filed by its section
  awards                the context card's awards
"—" marks a value nobody has recorded yet, as on the full fact sheet; nothing is made up.
An about.json that already exists is kept unless --force is given, so a hand-checked one (MBS) is never overwritten.

Run:  python3 pipeline/case_build_about.py fortune-centre   (after case_export_sheet.py, which writes facts.json)
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
NONE = "—"
# facts.json "section" -> column; a fact can name several ("Who / Story"), the first known one wins
COLS = {"why": "why", "story": "why", "what": "what", "who": "who", "when": "when"}


def column(section):
    for part in str(section or "").lower().replace("/", " ").split():
        if part in COLS: return COLS[part]
    return None


def build(slug, settings, card, building, facts):
    v = lambda k: (card.get(k) or NONE) if isinstance(card.get(k, NONE), str) else NONE
    about = {
        "_note": f"Short fact sheet for the 'More details' columns, written by pipeline/case_build_about.py from "
                 f"facts.json (the sheet's Building facts tab) and the context card in data/context.json. "
                 f"{NONE} = not recorded yet. Check it, then edit by hand if needed (re-running keeps it unless --force).",
        "intro": card.get("story") or "",
        "why": [["Client", v("client")], ["Designers", v("designers")]],
        "what": [["Type", building.get("type") or NONE], ["Size", v("size")], ["Features", v("programme")]],
        "who": [["Access", v("access")]],
        "when": [["Opened", v("completed")]],
        "awards": [a if isinstance(a, str) else str(a.get("name", a)) for a in card.get("awards", [])],
    }
    for f in facts:
        col = column(f.get("section"))
        if col and f.get("fact"):
            about[col].append(["Fact", f["fact"]])
    src = ["context card (data/context.json)"] + (["the case-study sheet's Building facts"] if facts else []) + list(card.get("sources", []))
    about["sources"] = ", ".join(src)
    return about


def main(argv):
    if not argv or argv[0].startswith("-"): sys.exit(__doc__)
    slug = argv[0]
    settings = json.loads((ROOT / "pipeline/case_studies" / f"{slug}.json").read_text())
    bid = settings.get("building_id", slug)
    card = json.loads((ROOT / "src/artifact/data/context.json").read_text()).get(bid, {})
    cg = json.loads((ROOT / "src/artifact/data/cg.json").read_text())
    building = next((b for b in cg["buildings"] if b["id"] == bid), {})
    out_dir = ROOT / settings["out_dir"]
    fp = out_dir / "facts.json"
    facts = json.loads(fp.read_text()) if fp.exists() else []
    path = out_dir / "about.json"
    if path.exists() and "--force" not in argv:
        print(f"{path.relative_to(ROOT)} exists; kept (use --force to rewrite)"); return None
    about = build(slug, settings, card, building, facts)
    path.write_text(json.dumps(about, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    gaps = sum(r[1] == NONE for c in ("why", "what", "who", "when") for r in about[c])
    print(f"wrote {path.relative_to(ROOT)}: {len(facts)} sheet facts, {gaps} values not recorded yet")
    return about


if __name__ == "__main__":
    main(sys.argv[1:])
