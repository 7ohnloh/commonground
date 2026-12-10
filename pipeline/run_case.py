"""Make a building's (or park's) deep dive with one command (owner: John).

    python3 pipeline/run_case.py <building id>            # e.g. bamk, fortune-centre
    python3 pipeline/run_case.py <building id> --no-pull  # use the raw data on this computer as it is
    python3 pipeline/run_case.py <building id> --refetch  # parks: fetch OpenStreetMap again

Runs every step in order and skips the ones whose output is already up to date, so you can run it again
at any point (after editing the settings, after Claude has written answers, ...). The sheet is rebuilt (and
tagged again) only when the feature list changes; delete reference/<id>-sheet.xlsx to pick up new comments.

    0  case_draft_features.py   start the settings from cg.json; Claude drafts the features from the comments
    1  case_build_sheet.py      latest comments from the data repo -> reference/<id>-sheet.xlsx
    2  classify.py --case       Claude tags every comment -> reference/<id>-sheet-tagged.xlsx (+ Summary top features)
    3  case_park_site.py        parks: drawing model from OpenStreetMap + explorer settings
    4  case_export_sheet.py     page data -> src/artifact/data/<id>-case-study/
       case_build_about.py      fact sheet (about.json)
    5  case_draw_explorer.py    explorer drawing (explorer.json), when there is a model
    6  case_fetch_photos.py     free-licence photos from Wikimedia Commons

Drafting (0) and tagging (2) are done by Claude. With no API key they run in a Claude Code session: the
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
    ap.add_argument("--refetch", action="store_true", help="parks: fetch OpenStreetMap again")
    a = ap.parse_args(argv)
    bid = a.bid
    settings_path = P / "case_studies" / f"{bid}.json"
    load = lambda: json.loads(settings_path.read_text(encoding="utf-8"))  # noqa: E731

    # 0. Settings and features
    if not settings_path.exists() or not load().get("features"):
        fd = RAW / f"case_{bid}_features"
        if not (fd / "answer.json").exists():
            if not a.no_pull and (RAW / ".git").exists():
                subprocess.run(["git", "-C", str(RAW), "pull", "--ff-only", "-q"])
            run(P / "case_draft_features.py", bid, "--export")
            wait(f"read {fd.relative_to(ROOT)}/rules.md and comments.json, write answer.json there.")
        run(P / "case_draft_features.py", bid, "--import")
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

    # 3. Parks: drawing model and explorer settings (the export needs explorer_parts)
    site = ROOT / "src" / "artifact" / "data" / "sites" / f"{bid}.json"
    if s.get("type") == "park":
        cached = (RAW / f"case_{bid}_osm.json").exists() and not a.refetch
        run(P / "case_park_site.py", bid, *(["--cached"] if cached else []))
        s = load()
    elif "explorer_parts" not in s:  # no drawing: every feature belongs to the whole building
        s["explorer_parts"] = {"site": [f["name"] for f in s["features"]]}
        settings_path.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    # 4. Page data and fact sheet
    run(P / "case_export_sheet.py", slug, tagged)
    run(P / "case_build_about.py", slug)

    # 5. Drawing
    if "explorer" in s and site.exists():
        run(P / "case_draw_explorer.py", slug)
        drawing = "made"
    else:
        drawing = "none: needs a 3D model in src/artifact/data/sites/ and an \"explorer\" block (the page shows no explorer)"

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
    print(f"\nDONE: {name} deep dive. Open http://localhost:5173/#sentiment-{bid}\n\nReview list (nothing here blocks the page):")
    for r in s.get("_review", []):
        print("  - " + r)
    print(f"  - Tag rows flagged for a person: {n_flag if n_flag is not None else '?'} (column \"Check (classify.py)\" in {tagged.relative_to(ROOT)})")
    print(f"  - Fact sheet values not found: {gaps} (add them to the sheet's Building facts tab, then run case_build_about.py --force)")
    print(f"  - Photos: {len(pics)}" + (f", {sum(1 for p in pics if not p.get('cap'))} without a caption" if pics else " (none with a free licence found)"))
    print(f"  - Drawing: {drawing}")
    print("  - Summary 'What the data shows' text: the team's own words (optional)")


if __name__ == "__main__":
    main()
