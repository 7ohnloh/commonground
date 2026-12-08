"""Export every collected comment, with its value tags, as one spreadsheet (owner: Dae).

For the team, not the public site: open it in Google Sheets or Excel to read,
filter and check the tags. Run from the repo root, after classify.py:

    python3 pipeline/export_comments.py                 # every building
    python3 pipeline/export_comments.py --only mbs      # one building

Reads pipeline/raw/tagged.json (or filtered.json if nothing is tagged yet) and
writes pipeline/raw/exports/comments.csv (or comments_<id>.csv with --only).
One row per comment or expert text:
  building, group (public / expert), source, date, link, counts? (yes, or why not),
  one column per value ("+", "-" or "+ -"), tags with their evidence, the full text,
  and an empty "team check" column for notes.

Privacy and terms: reviewer names were never collected and names inside
comments are blanked by filter_basic.py. The file still holds full comment
texts from Google, HardwareZone and HappyCow, so share it with the team only
(a Drive folder or Sheet shared with named people), never by public link, and
never commit it (pipeline/raw/ is gitignored).
"""

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
OUT_DIR = RAW / "exports"
CG = ROOT / "src" / "artifact" / "data" / "cg.json"
CODEBOOK = ROOT / "pipeline" / "codebook.json"


def rows(mentions, names, dims, only=None):
    """Spreadsheet rows (header first), counted public comments first within each building."""
    keys = [k for k, _ in dims]
    header = ["building", "building id", "group", "source", "date", "link", "counts?",
              *[label for _, label in dims], "tags (value, +/-, evidence)", "text", "team check", "comment id"]
    out = []
    for m in mentions:
        if only and m.get("building_id") not in only:
            continue
        st = m.get("filter") or {}
        counts = "yes" if st.get("status") == "kept" else "no (" + (st.get("reason") or "removed") + ")"
        tags = m.get("tags") or []
        per_value = []
        for k in keys:
            pols = sorted({t["polarity"] for t in tags if t["dimension"] == k}, key=lambda p: p != "+")  # "+" before "-"
            per_value.append(" ".join(pols))
        label = dict(dims)
        tag_text = "; ".join(f'{label.get(t["dimension"], t["dimension"])} {t["polarity"]}: "{t["evidence"]}"' for t in tags)
        out.append([names.get(m.get("building_id"), m.get("building_id")), m.get("building_id"), m.get("group", ""),
                    m.get("source_name") or m.get("source", ""), m.get("date") or "", m.get("url") or "", counts,
                    *per_value, tag_text, m.get("text") or "", "", m.get("id", "")])
    out.sort(key=lambda r: (r[0], r[2] != "public", r[6] != "yes", r[3], r[4]))
    return [header, *out]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", nargs="+", metavar="ID", help="building ids to export (default: all)")
    args = ap.parse_args()

    src = RAW / "tagged.json" if (RAW / "tagged.json").exists() else RAW / "filtered.json"
    if not src.exists():
        raise SystemExit("pipeline/raw/filtered.json not found: run the scrapers and filter_basic.py first")
    mentions = json.loads(src.read_text(encoding="utf-8"))
    names = {b["id"]: b["name"] for b in json.loads(CG.read_text(encoding="utf-8"))["buildings"]}
    dims = [(d["key"], d["label"]) for d in json.loads(CODEBOOK.read_text(encoding="utf-8"))["dimensions"]]
    table = rows(mentions, names, dims, set(args.only) if args.only else None)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / ("comments.csv" if not args.only else "comments_" + "_".join(args.only) + ".csv")
    with out.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel shows Chinese text correctly
        csv.writer(f).writerows(table)
    body = table[1:]
    counted = sum(1 for r in body if r[2] == "public" and r[6] == "yes")
    print(f"Read {src.relative_to(ROOT)}")
    print(f"Wrote {out.relative_to(ROOT)}: {len(body)} rows ({counted} public comments that count, "
          f"{sum(1 for r in body if r[2] == 'expert')} expert texts)")
    print("Share with the team only (named people), never by public link.")


if __name__ == "__main__":
    main()
