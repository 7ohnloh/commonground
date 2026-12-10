"""Build a new building's case-study sheet from the comments already collected for the map (owner: John).

Copies the MBS sheet (Rebecca's template: same tabs, formulas, Summary and dropdowns), empties its data,
and fills in the new building's comments and features, so the rest of the pipeline works unchanged:

    python3 pipeline/export_comments.py --only <building id>     # Daena's export of the collected comments
    python3 pipeline/case_build_sheet.py <slug>                  # -> reference/<slug>-sheet.xlsx
    python3 pipeline/classify.py --case reference/<slug>-sheet.xlsx --building "<name>" --export ...  # tag
    python3 pipeline/classify.py --case ... --import ...                                               # -> -tagged.xlsx
    python3 pipeline/case_build_sheet.py <slug> --summary reference/<slug>-sheet-tagged.xlsx  # top features in Summary
    python3 pipeline/case_export_sheet.py <slug> reference/<slug>-sheet-tagged.xlsx           # page data

Inputs
- pipeline/case_studies/<slug>.json: "building", "building_id", "features" [{name, description, source}]
- pipeline/raw/exports/comments_<building id>.csv (export_comments.py). Only comments the map counts
  ("counts?" = yes) are used: off-topic, spam and too-short ones were already set aside by the filters.
- reference/mbs-sheet.xlsx as the template (--template to change)

The Comments tab gets IDs P-01, P-02 ... (public) and E-01 ... (expert), with the source, link and date;
the map's comment id goes in Notes so a row can be traced back. Reviewer names were never collected.
Tags, Building facts and the hand-written Summary text are left empty for the new building.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = Path(__file__).resolve().parent / "case_studies"
EXPORTS = ROOT / "pipeline" / "raw" / "exports"


def rel(p):
    """Path relative to the repo when inside it, for messages."""
    p = Path(p).resolve()
    return p.relative_to(ROOT) if ROOT in p.parents else p


def clear(ws, first_row=2):
    for row in ws.iter_rows(min_row=first_row, max_row=ws.max_row):
        for c in row:
            c.value = None


def header(ws):
    return {c.value: c.column for c in ws[1] if c.value}


def find(ws, text):
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and c.value.startswith(text):
                return c
    return None


def summary_tables(ws):
    """(first data row, name column, text column) for the two Key findings tables."""
    out = []
    for heading, name_col in (("Top 10 features", "Feature"), ("The building's values", "Value")):
        h = find(ws, heading)
        cols = {c.value: c.column for c in ws[h.row + 1] if c.value}
        out.append((h.row + 2, cols[name_col], cols["What the data shows"]))
    return out


def read_comments(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    kept = [r for r in rows if (r.get("counts?") or "").strip().lower() == "yes" and (r.get("text") or "").strip()]
    return rows, kept


def build(slug, settings, template, csv_path, out):
    all_rows, kept = read_comments(csv_path)
    wb = load_workbook(template)
    for name in ("Comments", "Tags", "Features", "Building facts", "Summary", "Dropdown options"):
        if name not in wb.sheetnames:
            sys.exit(f"Template {template} has no {name!r} tab")

    c = wb["Comments"]
    clear(c)
    col = header(c)
    n = {"public": 0, "expert": 0}
    for i, r in enumerate(kept, start=2):
        side = "Expert" if r.get("group") == "expert" else "Public"
        key = side.lower()
        n[key] += 1
        cid = f"{side[0]}-{n[key]:02d}"
        for h, v in (("ID", cid), ("Side", side), ("Comment / text", r["text"].strip()), ("Source", r.get("source")),
                     ("Link", r.get("link")), ("Date", r.get("date")), ("Added by", "export_comments.py (map scrape)"),
                     ("Notes", f"map id {r.get('comment id')}")):
            if h in col:
                c.cell(row=i, column=col[h]).value = v or None

    clear(wb["Tags"])

    f = wb["Features"]
    clear(f)
    for i, feat in enumerate(settings["features"], start=2):
        f.cell(row=i, column=1, value=feat["name"])
        f.cell(row=i, column=2, value=feat.get("description"))
        f.cell(row=i, column=3, value=feat.get("source"))

    clear(wb["Building facts"])

    # Feature dropdown for the Tags tab: the column of Dropdown options that lists the template's features.
    dd = wb["Dropdown options"]
    template_feats = {r[0].value for r in load_workbook(template, read_only=True)["Features"].iter_rows(min_row=2) if r[0].value}
    fcol = next((cell.column for row in dd.iter_rows() for cell in row if cell.value in template_feats), None)
    if fcol:
        for r in range(1, dd.max_row + 1):
            dd.cell(row=r, column=fcol).value = None
        for i, feat in enumerate(settings["features"], start=1):
            dd.cell(row=i, column=fcol, value=feat["name"])

    s = wb["Summary"]
    for first, name_col, text_col in summary_tables(s):
        r = first
        while s.cell(row=r, column=name_col).value not in (None, "") and not str(s.cell(row=r, column=name_col).value).startswith("Caveat"):
            s.cell(row=r, column=text_col).value = None
            r += 1
    (f_first, f_name, _), _ = summary_tables(s)
    for r in range(f_first, f_first + 10):
        s.cell(row=r, column=f_name).value = None          # filled after tagging with --summary
    caveat = find(s, "Caveat")
    if caveat:
        caveat.value = ("Caveat: public comments only (no expert texts), so every finding is public-only."
                        if settings.get("public_only") else
                        "Caveat: expert texts are few, so one text can move an expert share a lot. "
                        "Treat expert-side findings as indicative.")
    title = find(s, "MBS case study")
    if title:
        title.value = f"{settings['building']} case study: summary"

    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    print(f"Wrote {rel(out)}: {n['public']} public comments, {n['expert']} expert texts "
          f"(of {len(all_rows)} collected; the rest were set aside by the map's filters), "
          f"{len(settings['features'])} features. Tags, Building facts and Summary text are empty.")
    left = [(ws.title, cell.coordinate) for ws in wb.worksheets for row in ws.iter_rows() for cell in row
            if isinstance(cell.value, str) and not cell.value.startswith("=") and ("MBS" in cell.value or "Marina Bay" in cell.value)]
    if left:
        print("Cells that still mention MBS (check them):", ", ".join(f"{t}!{a}" for t, a in left[:20]))
    print(f"Next: python3 pipeline/classify.py --case {rel(out)} --building \"{settings['building']}\" "
          f"--export pipeline/raw/case_{slug}_export")


def fill_summary(sheet):
    """Put the 10 most-commented features (from the Tags tab) in the Summary's Key findings table."""
    wb = load_workbook(sheet)
    t = wb["Tags"]
    col = header(t)
    per = {}
    for r in t.iter_rows(min_row=2, values_only=True):
        cid, feat = r[col["Comment ID"] - 1], r[col["Feature"] - 1]
        if cid and feat:
            per.setdefault(feat, set()).add(cid)
    order = [r[0].value for r in wb["Features"].iter_rows(min_row=2) if r[0].value]
    top = sorted((x for x in order if x in per), key=lambda x: (-len(per[x]), order.index(x)))[:10]
    s = wb["Summary"]
    (first, name_col, _), _ = summary_tables(s)
    for i in range(10):
        s.cell(row=first + i, column=name_col).value = top[i] if i < len(top) else None
    wb.save(sheet)
    print(f"Summary Key findings in {Path(sheet).name}: {', '.join(f'{x} ({len(per[x])})' for x in top)}. "
          "'What the data shows' is still empty: the team writes it (or asks Claude for a draft).")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("slug", help="case-study slug: pipeline/case_studies/<slug>.json")
    ap.add_argument("--comments", help="comments CSV (default pipeline/raw/exports/comments_<building id>.csv)")
    ap.add_argument("--template", default=str(ROOT / "reference" / "mbs-sheet.xlsx"))
    ap.add_argument("--out", help="default reference/<slug>-sheet.xlsx")
    ap.add_argument("--summary", metavar="SHEET", help="after tagging: fill the Summary's top features in this sheet")
    args = ap.parse_args()

    path = SETTINGS / f"{args.slug}.json"
    if not path.exists():
        sys.exit(f"{rel(path)} not found")
    settings = json.loads(path.read_text(encoding="utf-8"))
    if args.summary:
        return fill_summary(args.summary)
    for k in ("building", "building_id", "features"):
        if k not in settings:
            sys.exit(f"{rel(path)} needs {k!r}")
    csv_path = Path(args.comments) if args.comments else EXPORTS / f"comments_{settings['building_id']}.csv"
    if not csv_path.exists():
        sys.exit(f"{csv_path} not found: run python3 pipeline/export_comments.py --only {settings['building_id']} "
                 "(or get the file from whoever ran the scrapers)")
    if not Path(args.template).exists():
        sys.exit(f"Template {args.template} not found: save the MBS case-study sheet there")
    out = Path(args.out) if args.out else ROOT / "reference" / f"{args.slug}-sheet.xlsx"
    build(args.slug, settings, Path(args.template), csv_path, out)


if __name__ == "__main__":
    main()
