"""Export any building's case-study sheet to JSON for its deep-dive page (owner: John).

The same export as Rebecca's pipeline/mbs_export_sheet.py, for any building: it runs her script's code
unchanged, with the building-specific parts read from a small settings file instead of written in the code.

Usage (from the repo root):
    python3 pipeline/case_export_sheet.py <slug> path/to/<slug>-sheet.xlsx
    python3 pipeline/case_export_sheet.py mbs reference/mbs-sheet.xlsx    # same output as mbs_export_sheet.py

Settings: pipeline/case_studies/<slug>.json
    "building":       name, for messages
    "out_dir":        where the JSON goes, e.g. src/artifact/data/fortune-centre-case-study
    "feature_parts":  feature name -> parts of the building's 3D model (sites/<id>.json); missing = site-wide
    "explorer_parts": explorer part -> the features it holds ("site" for features about the whole building)

Output, rules and counting are exactly those of mbs_export_sheet.py (comments, tags, features, facts, meta,
findings, keyfindings). One addition: if the sheet's Summary tab has no Key findings tables yet (a new
building), keyfindings.json lists the 10 features with the most comments and all 10 values, with empty
"text" for the team to write. It never touches cg.json, quotes.json or context.json.
"""
import json
import sys
from pathlib import Path

import mbs_export_sheet as ex

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = Path(__file__).resolve().parent / "case_studies"
_read_key_findings = ex.read_key_findings


def key_findings_or_default(ws):
    """The sheet's Key findings tables if it has them; otherwise the 10 most-commented features and all values,
    without text. Numbers and labels always come from the export's own calculation."""
    grid = [[ex.clean(c) for c in r] for r in ws.iter_rows(values_only=True)]
    has = lambda h: any(isinstance(c, str) and c.startswith(h) for r in grid for c in r)  # noqa: E731
    if has("Top 10 features") and has("The building's values"):
        feats, vals = _read_key_findings(ws)
        if feats:
            return feats, vals
    wb = ws.parent
    per = {}
    for r in ex.rows(wb["Tags"]):
        if r.get("Comment ID") and r.get("Feature"):
            per.setdefault(r["Feature"], set()).add(r["Comment ID"])
    order = [f.get("Feature") for f in ex.rows(wb["Features"]) if f.get("Feature")]
    top = sorted((f for f in order if f in per), key=lambda f: (-len(per[f]), order.index(f)))[:10]
    print("Summary tab has no Key findings rows the export can read yet: keyfindings.json lists the top features "
          "and all values, with empty text for the team to write.")
    return [(f, None) for f in top], [(v, None) for v in ex.VALUES]


def load_settings(slug):
    path = SETTINGS / f"{slug}.json"
    if not path.exists():
        sys.exit(f"{path.relative_to(ROOT)} not found: copy pipeline/case_studies/mbs.json and edit it for {slug}")
    s = json.loads(path.read_text(encoding="utf-8"))
    for k in ("out_dir", "feature_parts", "explorer_parts"):
        if k not in s:
            sys.exit(f"{path.relative_to(ROOT)} needs {k!r}")
    return s


def main(slug, xlsx):
    s = load_settings(slug)
    ex.FEATURE_PARTS = s["feature_parts"]
    ex.EXPLORER_PARTS = s["explorer_parts"]
    ex.OUT = ROOT / s["out_dir"]
    ex.read_key_findings = key_findings_or_default
    ex.main(xlsx)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python3 pipeline/case_export_sheet.py <slug> path/to/<slug>-sheet.xlsx")
    main(sys.argv[1], sys.argv[2])
