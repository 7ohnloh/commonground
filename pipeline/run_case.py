"""Make a building's (or park's) deep dive with one command (owner: John).

    python3 pipeline/run_case.py <building id>            # e.g. bamk, fortune-centre
    python3 pipeline/run_case.py <building id> --no-pull  # use the raw data on this computer as it is
    python3 pipeline/run_case.py <building id> --refetch  # parks: fetch OpenStreetMap again

Tiers, from the number of public comments the map counts for the place:
    tier 1 (30+)    full deep dive, with the part-by-part explorer drawn from OpenStreetMap (or a hand-made model);
                    if no drawing model can be made it becomes tier 2
    tier 2 (15-29)  basic deep dive: the same page without the explorer, at most 6 features
    tier 3 (<15)    no deep dive: the place keeps its general page, and the runner stops
--tier N overrides it.

Runs every step in order and skips the ones whose output is already up to date, so you can run it again
at any point (after editing the settings, after Claude has written answers, ...). The sheet is rebuilt (and
tagged again) only when the feature list changes; delete reference/<id>-sheet.xlsx to pick up new comments.

    0  case_draft_features.py   start the settings from cg.json; Claude drafts the features from the comments
    1  case_build_sheet.py      latest comments from the data repo -> reference/<id>-sheet.xlsx
    2  classify.py --case       Claude tags every comment -> reference/<id>-sheet-tagged.xlsx (+ Summary top features)
    3  case_site_model.py        parks: drawing model from OpenStreetMap + explorer settings
    4  case_export_sheet.py     page data -> src/artifact/data/<id>-case-study/
       case_build_about.py      fact sheet (about.json)
       case_sync_map.py         the deep dive's counts into cg.json, so the map shows the same numbers
    5  case_draw_explorer.py    explorer drawing (explorer.json), when there is a model
       case_picks.py            Claude picks each part card's description, key values and quotes (picks.json)
    6  case_fetch_photos.py     free-licence photos from Wikimedia Commons (at least 3; keeps team photos, adds to them)

Drafting (0), tagging (2) and the card picks (5) are done by Claude. With no API key they run in a Claude Code session: the
script writes the texts and rules, stops with exit code 2 and says where; Claude writes the answers; run the
same command again and it carries on. The page finds the new case study by itself (app.js looks for
data/*-case-study/ folders), so no code change is needed.

At the end it prints a review list: drafted features, tag rows flagged for a person, facts not found,
photos without captions. Nothing on it blocks the run; fix what is wrong and run again.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "pipeline"
RAW = P / "raw"
WAIT = 2  # exit code: waiting for Claude's answers


T1, T2 = 30, 15  # public comments for a full deep dive (tier 1) and a basic one (tier 2)
TIERS = {1: "full deep dive with explorer", 2: "basic deep dive, no explorer", 3: "general page only"}


def tier_for(n_public):
    return 1 if n_public >= T1 else 2 if n_public >= T2 else 3


def run(*args):
    print("\n$ python3 " + " ".join(str(a) for a in args), flush=True)
    r = subprocess.run([sys.executable, *map(str, args)], cwd=ROOT)
    if r.returncode:
        sys.exit(f"Stopped: {Path(args[0]).name} failed (exit {r.returncode}). Fix the error above and run again.")


def newer(a, *b):
    """True if file a exists and is newer than every existing file in b."""
    return a.exists() and all(not x.exists() or a.stat().st_mtime >= x.stat().st_mtime for x in b)


def wait(msg):
    print("\nWAITING FOR CLAUDE: " + msg + "\nThen run this command again.")
    sys.exit(WAIT)


def answers_done(d):
    batches = sorted(d.glob("batch_*.json"))
    return bool(batches) and all((d / b.name.replace("batch_", "answer_")).exists() for b in batches)


def flagged(tagged):
    """Tag rows Claude marked for a person to check."""
    try:
        from openpyxl import load_workbook
    except ImportError:
        return None
    ws = load_workbook(tagged, read_only=True)["Tags"]
    rows = ws.iter_rows(values_only=True)
    head = next(rows)
    if "Check (classify.py)" not in head:
        return 0
    i = head.index("Check (classify.py)")
    return sum(1 for r in rows if r[i])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("bid", help="building id in cg.json")
    ap.add_argument("--no-pull", action="store_true")
    ap.add_argument("--refetch", action="store_true", help="fetch OpenStreetMap again")
    ap.add_argument("--tier", type=int, choices=[1, 2, 3], help="override the tier worked out from the comment count")
    a = ap.parse_args(argv)
    bid = a.bid
    settings_path = P / "case_studies" / f"{bid}.json"
    load = lambda: json.loads(settings_path.read_text(encoding="utf-8"))  # noqa: E731
    save = lambda d: settings_path.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")  # noqa: E731

    # Tier, from the number of public comments the map counts
    sys.path.insert(0, str(P))
    import case_draft_features as cdf
    n_pub = sum(1 for c in cdf.counted(bid) if c["group"] == "public")
    tier = a.tier or tier_for(n_pub)
    print(f"{bid}: {n_pub} public comments -> tier {tier} ({TIERS[tier]})")
    if tier == 3:
        print(f"Tier 3: too few comments for a deep dive (needs {T2}+). The building keeps its general page; nothing to run.")
        return 3

    # 0. Settings and features
    if not settings_path.exists() or not load().get("features"):
        fd = RAW / f"case_{bid}_features"
        if not (fd / "answer.json").exists():
            if not a.no_pull and (RAW / ".git").exists():
                subprocess.run(["git", "-C", str(RAW), "pull", "--ff-only", "-q"])
            run(P / "case_draft_features.py", bid, "--export", *(["--max", "6"] if tier == 2 else []))
            wait(f"read {fd.relative_to(ROOT)}/rules.md and comments.json, write answer.json there.")
        run(P / "case_draft_features.py", bid, "--import", *(["--max", "6"] if tier == 2 else []))
    s = load()
    name, slug = s["building"], bid

    # 1. Sheet
    sheet = ROOT / "reference" / f"{slug}-sheet.xlsx"
    tagged = ROOT / "reference" / f"{slug}-sheet-tagged.xlsx"
    stamp = RAW / f"case_{slug}_features.stamp"  # the feature list the sheet was built with
    feats = json.dumps(s["features"], sort_keys=True)
    if not sheet.exists() or not stamp.exists() or stamp.read_text(encoding="utf-8") != feats:
        run(P / "case_build_sheet.py", slug, *(["--no-pull"] if a.no_pull else []))
        stamp.write_text(feats, encoding="utf-8")

    # 2. Tagging
    exp = RAW / f"case_{slug}_export"
    if not newer(tagged, sheet):
        if not newer(exp / "rules.md", sheet):
            for f in exp.glob("*_*.json") if exp.exists() else []:
                f.unlink()  # answers to an older sheet would not match
            run(P / "classify.py", "--case", sheet, "--building", name, "--slug", slug, "--export", exp)
        if not answers_done(exp):
            wait(f"tag each batch_NN.json in {exp.relative_to(ROOT)} by rules.md into answer_NN.json.")
        run(P / "classify.py", "--case", sheet, "--building", name, "--slug", slug, "--import", exp)
        run(P / "case_build_sheet.py", slug, "--summary", tagged)

    # 3. Tier 1: drawing model from OpenStreetMap and explorer settings (the export needs explorer_parts).
    #    A hand-made model (Fortune Centre) is kept. If no model can be made, the place drops to tier 2.
    site = ROOT / "src" / "artifact" / "data" / "sites" / f"{bid}.json"
    out = ROOT / s["out_dir"]
    reason = "comments" if tier == 2 else None
    if tier == 1:
        hand = "explorer" in s and site.exists() and s["explorer"].get("drawn_from") != "osm"
        if not hand:
            cached = (RAW / f"case_{bid}_osm.json").exists() and not a.refetch
            print("\n$ python3 pipeline/case_site_model.py " + bid + (" --cached" if cached else ""), flush=True)
            r = subprocess.run([sys.executable, str(P / "case_site_model.py"), bid, *(["--cached"] if cached else [])], cwd=ROOT)
            if r.returncode == 3:
                tier, reason = 2, "no_model"
                print("No drawing model could be made: carrying on as tier 2 (no explorer).")
            elif r.returncode:
                sys.exit(f"Stopped: case_site_model.py failed (exit {r.returncode}). Fix the error above and run again.")
            s = load()
    if tier == 2:  # no drawing: every feature belongs to the whole place
        s.pop("explorer", None)
        s["explorer_parts"] = {"site": [f["name"] for f in s["features"]]}
        if (out / "explorer.json").exists():
            (out / "explorer.json").unlink()
    s["tier"] = tier
    save(s)

    # 4. Page data and fact sheet
    run(P / "case_export_sheet.py", slug, tagged)
    run(P / "case_build_about.py", slug)

    out.mkdir(parents=True, exist_ok=True)
    (out / "tier.json").write_text(json.dumps({"_note": "Written by pipeline/run_case.py. The page reads it to say why there is no part-by-part view.",
                                               "tier": tier, "reason": reason, "public": n_pub, "tier1_min": T1}, indent=1) + "\n", encoding="utf-8")

    # 4b. Map: the heat map, the map popup and Value shapes show the deep dive's own counts
    run(P / "case_sync_map.py", slug)

    # 5. Drawing
    if tier == 1 and "explorer" in s and site.exists():
        run(P / "case_draw_explorer.py", slug)
        drawing = "made"
    else:
        drawing = ("none: tier 2, fewer than %d public comments" % T1 if reason == "comments" else
                   "none: no drawing model could be made from OpenStreetMap (set \"osm_name\" in the settings to try another name)")

    # 5b. Card picks for the explorer's part cards (Claude): description, label, key values, quotes per part.
    #     Asked again whenever the tags change; the page has a fallback for parts without picks.
    if tier == 1 and (out / "explorer.json").exists():
        pk = RAW / f"case_{slug}_picks"
        if not newer(out / "picks.json", out / "tags.json"):
            if not newer(pk / "answer.json", out / "tags.json"):
                if (pk / "answer.json").exists():
                    (pk / "answer.json").unlink()  # picks for older tags would point at quotes that may be gone
                run(P / "case_picks.py", slug, "--export")
                wait(f"read {pk.relative_to(ROOT)}/rules.md, parts.json and facts.json, write answer.json there.")
            run(P / "case_picks.py", slug, "--import")
    elif (out / "picks.json").exists():
        (out / "picks.json").unlink()

    # 6. Photos
    run(P / "case_fetch_photos.py", slug)

    # Review list
    s = load()
    out = ROOT / s["out_dir"]
    about = json.loads((out / "about.json").read_text(encoding="utf-8")) if (out / "about.json").exists() else {}
    gaps = sum(1 for c in ("why", "what", "who", "when") for r in about.get(c, []) if r[1] == "—")
    photos = json.loads((ROOT / "src/artifact/data/photos.json").read_text(encoding="utf-8")).get(bid, {})
    pics = [photos, *photos.get("gallery", [])] if photos.get("src") else []
    n_flag = flagged(tagged)
    print(f"\nDONE: {name} deep dive, tier {tier} ({TIERS[tier]}). Open http://localhost:5173/#sentiment-{bid}\n\nReview list (nothing here blocks the page):")
    for r in s.get("_review", []):
        print("  - " + r)
    print(f"  - Tag rows flagged for a person: {n_flag if n_flag is not None else '?'} (column \"Check (classify.py)\" in {tagged.relative_to(ROOT)})")
    print(f"  - Fact sheet values not found: {gaps} (add them to the sheet's Building facts tab, then run case_build_about.py --force)")
    print(f"  - Photos: {len(pics)}" + (f", {sum(1 for p in pics if not p.get('cap'))} without a caption" if pics else " (none with a free licence found)")
          + (" - fewer than 3: list Commons files under \"photos\" in the settings and run again" if len(pics) < 3 else ""))
    print(f"  - Drawing: {drawing}")
    print("  - Summary 'What the data shows' text: the team's own words (optional)")


if __name__ == "__main__":
    main()
