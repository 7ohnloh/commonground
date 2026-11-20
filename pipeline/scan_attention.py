"""Attention scan: where every building sits on the public / expert quadrant (owner: Dae).

For each building in public/data/buildings.json it counts, from real data:

  Public attention
    google_ratings    how many people rated the building's main Google listing
                      (a count only, no review text: one Places call per building,
                      saved in pipeline/raw/google_counts.json and reused)
    public_comments   public comments collected and kept by filter_basic.py
                      (pipeline/raw/filtered.json, if you have run the scrapers)
  Expert attention
    expert_awards     SIA / PDA award write-ups linked to the building
                      (src/artifact/data/awards.json, field "bid")
    expert_other      other expert texts collected (papers, critics), if any

and puts it in a quadrant:

    public_and_experts   public_only   experts_only   neither

"Public" means google_ratings at or above --public-split (default: the median
of all buildings). "Experts" means at least --expert-split expert texts
(default 1). Both are choices, so the chart shows where the lines fall.

Run from the repo root, with GOOGLE_PLACES_API_KEY in .env:

    python3 pipeline/scan_attention.py               # uses saved Google counts where it has them
    python3 pipeline/scan_attention.py --refresh     # fetch every Google count again
    python3 pipeline/scan_attention.py --offline     # no API calls, saved counts only
    python3 pipeline/scan_attention.py --public-split 2000 --expert-split 2

Writes (both in pipeline/raw/, which is not committed):
    attention.csv    one row per building, to sort and filter in Excel
    attention.html   the quadrant chart: open it in a browser
"""

import argparse
import csv
import html
import json
import math
import os
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
BUILDINGS = ROOT / "public" / "data" / "buildings.json"
CG = ROOT / "src" / "artifact" / "data" / "cg.json"
AWARDS = ROOT / "src" / "artifact" / "data" / "awards.json"
COUNTS = RAW / "google_counts.json"
GOOGLE = "https://places.googleapis.com/v1"

CASE_STUDIES = ["fortune-centre", "mbs", "bamk", "hive"]
QUADRANTS = {
    "public_and_experts": "Public and experts",
    "public_only": "Public only",
    "experts_only": "Experts only",
    "neither": "Neither",
}
AWARD_SOURCES = {"sia_award", "pda_award"}


# ------------------------------------------------------------------ inputs

def load_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def google_counts(buildings, key, refresh=False, offline=False):
    """{place_id: {"ratings": int, "rating": float|None, "fetched": "YYYY-MM-DD"}}."""
    saved = load_json(COUNTS, {})
    todo = [b["sources"]["google_place_id"] for b in buildings
            if b["sources"].get("google_place_id") and (refresh or b["sources"]["google_place_id"] not in saved)]
    if todo and offline:
        print(f"offline: {len(todo)} buildings have no saved Google count")
    elif todo:
        if not key:
            sys.exit("GOOGLE_PLACES_API_KEY is not set in .env (or run with --offline)")
        import scrape_public  # shares the retrying request helper
        for i, pid in enumerate(todo, 1):
            try:
                data = scrape_public.get(f"{GOOGLE}/places/{pid}", headers={
                    "X-Goog-Api-Key": key, "X-Goog-FieldMask": "userRatingCount,rating"})
            except Exception as e:  # one failure shouldn't lose the rest
                print(f"  {pid}: Google count failed ({e})")
                continue
            saved[pid] = {"ratings": int(data.get("userRatingCount") or 0), "rating": data.get("rating"),
                          "fetched": date.today().isoformat()}
            if i % 20 == 0:
                print(f"  {i} of {len(todo)} Google counts")
        RAW.mkdir(parents=True, exist_ok=True)
        COUNTS.write_text(json.dumps(saved, indent=2) + "\n", encoding="utf-8")
    return saved


def comment_counts():
    """Kept public comments and non-award expert texts per building, from filtered.json."""
    public, expert_other = Counter(), Counter()
    for m in load_json(RAW / "filtered.json", []):
        if (m.get("filter") or {}).get("status") != "kept":
            continue
        if m.get("group") == "public":
            public[m["building_id"]] += 1
        elif m.get("group") == "expert" and m.get("source") not in AWARD_SOURCES:
            expert_other[m["building_id"]] += 1
    return public, expert_other


def award_counts():
    return Counter(r["bid"] for r in load_json(AWARDS, []) if r.get("bid"))


# ------------------------------------------------------------------- logic

def quadrant(ratings, experts, public_split, expert_split):
    p = ratings is not None and ratings >= public_split
    e = experts >= expert_split
    return "public_and_experts" if p and e else "public_only" if p else "experts_only" if e else "neither"


def scan(buildings, counts, public, expert_other, awards, public_split=None, expert_split=1):
    tiers = {b["id"]: b.get("tier", "") for b in load_json(CG, {"buildings": []})["buildings"]}
    rows = []
    for b in buildings:
        g = counts.get(b["sources"].get("google_place_id") or "", {})
        rows.append({
            "id": b["id"], "name": b["name"], "tier": tiers.get(b["id"], ""), "type": b.get("type", ""),
            "planning_area": b.get("planning_area", ""),
            "google_ratings": g.get("ratings"), "google_stars": g.get("rating"),
            "public_comments": public[b["id"]],
            "expert_awards": awards[b["id"]], "expert_other": expert_other[b["id"]],
        })
        rows[-1]["expert_total"] = rows[-1]["expert_awards"] + rows[-1]["expert_other"]
    known = [r["google_ratings"] for r in rows if r["google_ratings"] is not None]
    if public_split is None:
        public_split = statistics.median(known) if known else 0
    for r in rows:
        r["quadrant"] = quadrant(r["google_ratings"], r["expert_total"], public_split, expert_split)
        r["case_study"] = "yes" if r["id"] in CASE_STUDIES else ""
    return rows, public_split


# ----------------------------------------------------------------- outputs

FIELDS = ["id", "name", "tier", "type", "planning_area", "quadrant", "case_study", "google_ratings",
          "google_stars", "public_comments", "expert_awards", "expert_other", "expert_total"]


def write_csv(rows, path):
    order = list(QUADRANTS)
    rows = sorted(rows, key=lambda r: (order.index(r["quadrant"]), -(r["google_ratings"] or 0)))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def write_chart(rows, public_split, expert_split, path):
    """A self-contained SVG scatter: expert texts across, Google ratings up (log scale)."""
    W, H, L, R, T, B = 960, 640, 70, 30, 40, 60
    max_e = max([r["expert_total"] for r in rows] + [expert_split, 3])
    max_p = max([r["google_ratings"] or 0 for r in rows] + [10])
    lp = lambda v: math.log10(1 + (v or 0))
    x = lambda e, i: L + (e + 0.5 + ((i * 37) % 11 - 5) / 22) / (max_e + 1) * (W - L - R)
    y = lambda p: H - B - lp(p) / lp(max_p) * (H - T - B)
    xs, ys = x(expert_split - 0.5, 5), y(public_split)
    colours = {"public_and_experts": "#7B61C9", "public_only": "#D45A7A",
               "experts_only": "#C99A1E", "neither": "#8A8578"}
    dots, labels = [], []
    neither = sorted((r for r in rows if r["quadrant"] == "neither" and r["google_ratings"]),
                     key=lambda r: -r["google_ratings"])[:8]
    label_ids = {r["id"] for r in neither}
    for i, r in enumerate(rows):
        cx, cy = x(r["expert_total"], i), y(r["google_ratings"])
        case = r["case_study"] == "yes"
        tip = (f"{r['name']}: {r['google_ratings'] if r['google_ratings'] is not None else 'no'} Google ratings, "
               f"{r['public_comments']} comments, {r['expert_total']} expert texts")
        dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{7 if case else 4.5}" fill="{colours[r["quadrant"]]}" '
                    f'stroke="{"#111" if case else "none"}" stroke-width="2" opacity="{1 if case else .75}">'
                    f'<title>{html.escape(tip)}</title></circle>')
        if case or r["id"] in label_ids:
            labels.append([r["expert_total"], cy + 4, cx, cy, case, r["name"]])
    # One aligned stack of labels per expert column, pushed apart so none
    # overlap, each joined to its dot by a thin line.
    labels.sort(key=lambda l: (l[0], l[1]))
    for prev, cur in zip(labels, labels[1:]):
        if prev[0] == cur[0] and cur[1] - prev[1] < 14:
            cur[1] = prev[1] + 14
    for e, ly, cx, cy, case, name in labels:
        lx = x(e, 0) + 0.5 / (max_e + 1) * (W - L - R) * 0.55
        dots.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{lx - 3:.1f}" y2="{ly - 4:.1f}" stroke="#bbb"/>'
                    f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="{12 if case else 10.5}" '
                    f'font-weight="{700 if case else 400}" paint-order="stroke" stroke="#fff" stroke-width="3">'
                    f'{html.escape(name)}</text>')
    ticks = ("".join(
        f'<text x="{L - 8}" y="{y(v) + 4:.1f}" text-anchor="end" font-size="11">{v:,}</text>'
        f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#eee"/>'
        for v in (10, 100, 1000, 10000, 100000) if v <= max_p * 1.5)
        + "".join(f'<text x="{x(e, 5):.1f}" y="{H - B + 18}" text-anchor="middle" font-size="11">{e}</text>'
                  for e in range(0, max_e + 1)))
    counts = Counter(r["quadrant"] for r in rows)
    corner = lambda q, tx, ty, anchor: (f'<text x="{tx}" y="{ty}" text-anchor="{anchor}" font-size="13" '
                                        f'font-weight="700" fill="{colours[q]}">{QUADRANTS[q]} ({counts[q]})</text>')
    svg = f"""<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="system-ui, sans-serif">
<rect width="{W}" height="{H}" fill="#fff"/>{ticks}
<line x1="{xs:.1f}" x2="{xs:.1f}" y1="{T}" y2="{H - B}" stroke="#999" stroke-dasharray="4 4"/>
<line x1="{L}" x2="{W - R}" y1="{ys:.1f}" y2="{ys:.1f}" stroke="#999" stroke-dasharray="4 4"/>
{corner("public_only", L + 8, T + 14, "start")}{corner("public_and_experts", W - R - 8, T + 14, "end")}
{corner("neither", L + 8, H - B - 10, "start")}{corner("experts_only", W - R - 8, H - B - 10, "end")}
{''.join(dots)}
<text x="{(L + W - R) / 2}" y="{H - 18}" text-anchor="middle" font-size="12">Expert texts linked (award write-ups and others) →</text>
<text x="18" y="{(T + H - B) / 2}" text-anchor="middle" font-size="12" transform="rotate(-90 18 {(T + H - B) / 2})">Google ratings (log scale) →</text>
</svg>"""
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Attention scan</title><style>body{{font:15px/1.5 system-ui,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px;color:#222;background:#fff}}
small{{color:#666}}</style></head><body>
<h1>Attention scan</h1>
<p>{len(rows)} buildings. Up: how many people rated the building on Google. Across: expert texts linked to it.
Dashed lines: public split at <b>{public_split:,.0f}</b> ratings, expert split at <b>{expert_split}</b> text(s).
Case studies are outlined; hover any dot for its numbers.</p>
{svg}
<p><small>Generated {date.today().isoformat()} by pipeline/scan_attention.py. Expert counts only include write-ups
already linked to a building, so a building with awards that nobody has linked yet shows 0.</small></p>
</body></html>"""
    path.write_text(page, encoding="utf-8")


def summary(rows, public_split, expert_split):
    print(f"\nPublic split: {public_split:,.0f} Google ratings · expert split: {expert_split} text(s)")
    for q, label in QUADRANTS.items():
        rs = sorted((r for r in rows if r["quadrant"] == q), key=lambda r: -(r["google_ratings"] or 0))
        print(f"\n{label}: {len(rs)}")
        for r in rs[:8]:
            mark = "  <- case study" if r["case_study"] else ""
            print(f"  {r['name'][:38]:38} {r['google_ratings'] if r['google_ratings'] is not None else '-':>7} ratings"
                  f"  {r['expert_total']:>2} expert{mark}")
        if len(rs) > 8:
            print(f"  ... and {len(rs) - 8} more in attention.csv")
    missing = [r["name"] for r in rows if r["case_study"] and r["google_ratings"] is None]
    if missing:
        print(f"\nCase studies with no Google count: {', '.join(missing)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--refresh", action="store_true", help="fetch every Google count again")
    ap.add_argument("--offline", action="store_true", help="no API calls; use saved Google counts only")
    ap.add_argument("--public-split", type=float, help="Google ratings that count as 'public talks about it' (default: median)")
    ap.add_argument("--expert-split", type=int, default=1, help="expert texts that count as 'experts talk about it' (default 1)")
    args = ap.parse_args()

    import scrape_public
    scrape_public.load_env()
    buildings = load_json(BUILDINGS, [])
    if not buildings or any(b.get("sample") for b in buildings):
        sys.exit("buildings.json is missing or still sample data. Run python3 pipeline/build_buildings.py first.")
    counts = google_counts(buildings, os.environ.get("GOOGLE_PLACES_API_KEY"), args.refresh, args.offline)
    public, expert_other = comment_counts()
    rows, split = scan(buildings, counts, public, expert_other, award_counts(), args.public_split, args.expert_split)

    RAW.mkdir(parents=True, exist_ok=True)
    write_csv(rows, RAW / "attention.csv")
    write_chart(rows, split, args.expert_split, RAW / "attention.html")
    summary(rows, split, args.expert_split)
    print(f"\nWrote {(RAW / 'attention.csv').relative_to(ROOT)} and {(RAW / 'attention.html').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
