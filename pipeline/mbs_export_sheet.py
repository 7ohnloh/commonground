"""Export Reb's MBS case-study sheet to JSON for the MBS deep-dive page.

Usage (from the repo root):
    python pipeline/mbs_export_sheet.py path/to/mbs-sheet.xlsx

Reads the Comments, Tags, Features, Building facts and Summary tabs and writes
src/artifact/data/mbs-case-study/{comments,tags,features,facts,meta,findings,keyfindings}.json.
findings.json labels every feature, explorer part and value (contrasting / agree negative /
mostly public / mostly expert / common ground or shared / public only / expert only /
not enough data, plus a thin flag), using the same rules as the sheet's Calc tab (top of this file).
keyfindings.json takes only the order and the hand-written "What the data shows" text from the
Summary tab's Key findings tables; its numbers and labels come from this script.
It never touches cg.json, quotes.json or context.json.
"""
import json
import sys
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

VALUES = ["Aesthetic", "Functional", "Place attachment", "Social", "Cultural",
          "Environmental", "Economic", "Technical", "Wellbeing", "Contextual"]

# Which part of the team's 3D model (sites/mbs.json) each feature belongs to.
# An empty list means the feature is site-wide and has no single 3D part.
FEATURE_PARTS = {
    "Hotel towers": ["tower-1", "tower-2", "tower-3"],
    "SkyPark": ["skypark"],
    "SkyPark Observation Deck": ["skypark"],
    "Infinity pool": ["skypark"],
    "Podium": ["podium"],
    "Hotel lobby atrium": ["podium"],
    "The Shoppes (mall)": ["podium"],
    "Canal & sampan ride": ["podium"],
    "Casino": ["podium"],
    "Sands Expo & Convention Centre": ["podium"],
    "Theatres": ["podium"],
    "Grand Arcade (urban spine)": ["podium"],
    "Digital Light Canvas": ["podium"],
    "ArtScience Museum": ["artscience-museum"],
}

# Parts of the explorer illustration (src/artifact: MXMAP in app.js) and the features each one holds.
# "site" is for features that belong to MBS as a whole rather than to one drawn part.
EXPLORER_PARTS = {
    "ship": ["SkyPark", "SkyPark Observation Deck", "Infinity pool"],
    "towers": ["Hotel towers"],
    "shoppes": ["Podium", "The Shoppes (mall)", "Casino", "Grand Arcade (urban spine)", "Sands Expo & Convention Centre",
                "Theatres", "Hotel lobby atrium", "Canal & sampan ride", "Digital Light Canvas"],
    "museum": ["ArtScience Museum"],
    "crystal": ["Crystal Pavilions"],
    "plaza": ["Event piazza", "Spectra light & water show", "Waterfront promenade"],
    "site": ["Whole complex (general)", "Location & access", "Gardens & landscape", "Public art"],
}

# Finding rules, the same as the formulas in the sheet's Calc tab (Summary "Key findings").
MIN_PUBLIC = 3          # public comments needed before the two sides are compared
MIN_EXPERT = 1          # expert texts needed before the two sides are compared
GAP_POINTS = 40         # "mostly public/expert" when the two sides' shares differ by this many points or more
THIN_FEATURE = 10       # thin flag: fewer than this many comments (public + expert) on a feature or part
THIN_VALUE = 20         # thin flag: fewer than this many comments (public + expert) on a value

LABELS = {
    "contrasting": "Contrasting",
    "agree_negative": "Agree (negative)",
    "mostly_public": "Mostly public",
    "mostly_expert": "Mostly expert",
    "common_ground": "Common ground",
    "shared": "Shared",
    "public_only": "Public only",
    "expert_only": "Expert only",
    "not_enough_data": "Not enough data",
}


def side_profile(tags, side):
    """Counts for one side. Each comment counts once per value and once per polarity on that value."""
    ts = [t for t in tags if t["side"] == side]
    ids = {t["comment_id"] for t in ts}
    n = len(ids)
    values, net = {}, 0
    for v in VALUES:
        hit = {t["comment_id"] for t in ts if v in t["values"]}
        pos = {t["comment_id"] for t in ts if t["values"].get(v) == "+"}
        neg = {t["comment_id"] for t in ts if t["values"].get(v) == "-"}
        net += len(pos) - len(neg)
        if hit:
            # share here = % of this side's comments on this feature/part (display only, not used for labels)
            values[v] = {"comments": len(hit), "share": round(len(hit) / n * 100),
                         "positive": len(pos), "negative": len(neg)}
    return {"comments": n, "ids": sorted(ids), "net": net, "values": values}


def label(p, e, net_p, net_e, total_p, total_e, kind):
    """kind = "feature" (features and explorer parts) or "value". Returns (category, share gap in points)."""
    sp = p / total_p * 100 if total_p else 0
    se = e / total_e * 100 if total_e else 0
    if p >= MIN_PUBLIC and e >= MIN_EXPERT:
        if net_p * net_e < 0:
            cat = "contrasting"
        elif net_p < 0 and net_e < 0:
            cat = "agree_negative"
        elif abs(sp - se) >= GAP_POINTS:
            cat = "mostly_public" if sp > se else "mostly_expert"
        else:
            cat = "common_ground" if kind == "feature" else "shared"
    elif p >= MIN_PUBLIC and e == 0:
        cat = "public_only"
    elif kind == "value" and e >= MIN_EXPERT and p == 0:
        cat = "expert_only"      # the sheet has this for values only; a feature with 1-2 public is "mostly expert"
    elif e >= MIN_EXPERT:
        cat = "mostly_expert"
    else:
        cat = "not_enough_data"
    return cat, round(abs(sp - se))


def classify(tags, total_public, total_expert):
    """Finding for one feature or explorer part. Shares are % of each side's total comments on the building."""
    pub, exp = side_profile(tags, "Public"), side_profile(tags, "Expert")
    p, e = pub["comments"], exp["comments"]
    category, gap = label(p, e, pub["net"], exp["net"], total_public, total_expert, "feature")
    # Per value inside this feature, as the sheet's "Finding by feature" table: both sides present ->
    # differ if their net polarity on that value has opposite signs, otherwise agree.
    agree, differ = [], []
    for v in VALUES:
        a, b = pub["values"].get(v), exp["values"].get(v)
        if not (a and b):
            continue
        row = {"value": v, "public_share": a["share"], "expert_share": b["share"],
               "public_net": a["positive"] - a["negative"], "expert_net": b["positive"] - b["negative"]}
        if row["public_net"] * row["expert_net"] < 0:
            differ.append({**row, "reason": "opposite polarity"})
        else:
            agree.append(row)
    return {
        "category": category,
        "label": LABELS[category],
        "thin": p + e < THIN_FEATURE,
        "gap": gap,
        "public": {**pub, "share_of_all": round(p / total_public * 100) if total_public else 0},
        "expert": {**exp, "share_of_all": round(e / total_expert * 100) if total_expert else 0},
        "agree_values": agree,
        "differ_values": differ,
    }


def classify_values(by_value, total_public, total_expert):
    """Finding for each value across the whole building (the sheet's "The building's values" table)."""
    out = []
    for v in VALUES:
        pb, ex = by_value[v]["public"], by_value[v]["expert"]
        p, e = pb["comments"], ex["comments"]
        net_p, net_e = pb["positive"] - pb["negative"], ex["positive"] - ex["negative"]
        category, gap = label(p, e, net_p, net_e, total_public, total_expert, "value")
        out.append({
            "value": v, "category": category, "label": LABELS[category],
            "thin": p + e < THIN_VALUE, "gap": gap,
            "public": {**pb, "net": net_p, "share": round(p / total_public * 100) if total_public else 0},
            "expert": {**ex, "net": net_e, "share": round(e / total_expert * 100) if total_expert else 0},
        })
    return out


def build_findings(tags, feature_names, total_public, total_expert, by_value):
    part_of = {f: k for k, fs in EXPLORER_PARTS.items() for f in fs}
    features = []
    for name in feature_names:
        ft = [t for t in tags if t["feature"] == name]
        features.append({"feature": name, "part": part_of.get(name), **classify(ft, total_public, total_expert)})
    by_feature = {f["feature"]: f for f in features}
    parts = []
    for k, fs in EXPLORER_PARTS.items():
        pt = [t for t in tags if t["feature"] in fs]
        parts.append({"part": k, **classify(pt, total_public, total_expert),
                      "features": [{"feature": f, "category": by_feature[f]["category"]} for f in fs if f in by_feature]})
    compare = f"public >= {MIN_PUBLIC} and experts >= {MIN_EXPERT}"
    return {
        "rules": {
            "common_ground": f"{compare}, and none of the rules below applies (features and parts)",
            "shared": f"{compare}, and none of the rules below applies (values)",
            "contrasting": f"{compare}, and public and expert net polarity (+ minus -) have opposite signs",
            "agree_negative": f"{compare}, and both net polarities are negative",
            "mostly_public": f"{compare}, and the public's share is {GAP_POINTS}+ points higher",
            "mostly_expert": f"{compare}, and the experts' share is {GAP_POINTS}+ points higher; "
                             f"or experts >= {MIN_EXPERT} with 1-2 public comments",
            "public_only": f"public >= {MIN_PUBLIC}, experts 0",
            "expert_only": f"values only: experts >= {MIN_EXPERT}, public 0 (a feature in this case is mostly_expert)",
            "not_enough_data": "none of the above",
            "thin": f"flag: fewer than {THIN_FEATURE} comments (public + expert) on a feature or part, "
                    f"fewer than {THIN_VALUE} on a value",
            "share": "share for labels = % of that side's total comments on the building; each comment counts "
                     "once per feature and once per value",
            "caveat": "Expert texts are few, so one text moves an expert share a lot.",
        },
        "features": features,
        "parts": parts,
        "values": classify_values(by_value, total_public, total_expert),
    }


def read_key_findings(ws):
    """Name + hand-written 'What the data shows' text from the Summary tab's two Key findings tables.
    Tables are found by their heading text, so rows can move. Numbers and labels are not taken from the sheet."""
    grid = [[clean(c) for c in r] for r in ws.iter_rows(values_only=True)]

    def table(heading, name_col):
        start = next((i for i, r in enumerate(grid)
                      if any(isinstance(c, str) and c.startswith(heading) for c in r)), None)
        if start is None:
            sys.exit(f"Summary tab: heading starting {heading!r} not found")
        head = grid[start + 1]
        try:
            ni, ti = head.index(name_col), head.index("What the data shows")
        except ValueError:
            sys.exit(f"Summary tab: table {heading!r} needs columns {name_col!r} and 'What the data shows'")
        out = []
        for r in grid[start + 2:]:
            if ni >= len(r) or r[ni] is None or sum(c is not None for c in r) < 2:
                break                       # a blank name, or a one-cell note row (e.g. "Caveat: ..."), ends the table
            out.append((r[ni], r[ti] if ti < len(r) else None))
        return out

    return table("Top 10 features", "Feature"), table("The building's values", "Value")


OUT = Path(__file__).resolve().parent.parent / "src" / "artifact" / "data" / "mbs-case-study"


def clean(v):
    if v is None:
        return None
    if isinstance(v, (datetime, date)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v


def rows(ws):
    it = ws.iter_rows(values_only=True)
    header = [clean(h) for h in next(it)]
    for r in it:
        r = [clean(c) for c in r]
        if any(c is not None for c in r):
            yield dict(zip(header, r))


def polarity(v):
    if v is None:
        return None
    v = str(v).replace("−", "-").strip()
    return v if v in ("+", "-") else None


def main(xlsx):
    wb = load_workbook(xlsx, data_only=True)

    comments = []
    for r in rows(wb["Comments"]):
        if not r.get("ID"):
            continue
        comments.append({
            "id": r["ID"],
            "side": r.get("Side"),
            "text": r.get("Comment / text"),
            "source": r.get("Source"),
            "link": r.get("Link"),
            "date": r.get("Date"),
            "added_by": r.get("Added by"),
            "notes": r.get("Notes"),
            "voice_type": r.get("Voice type (experts)"),
        })
    side_of = {c["id"]: c["side"] for c in comments}

    tags = []
    for r in rows(wb["Tags"]):
        cid = r.get("Comment ID")
        if not cid:
            continue
        vals = {v: polarity(r.get(v)) for v in VALUES}
        tags.append({
            "comment_id": cid,
            "side": side_of.get(cid, "Public" if cid.startswith("P-") else "Expert"),
            "feature": r.get("Feature"),
            "parts": FEATURE_PARTS.get(r.get("Feature"), []),
            "values": {k: v for k, v in vals.items() if v},
            "quote": r.get("Evidence (exact words)"),
            "tagged_by": r.get("Tagged by"),
        })

    features = []
    for r in rows(wb["Features"]):
        name = r.get("Feature")
        if not name:
            continue
        features.append({
            "name": name,
            "description": r.get("What it is"),
            "sources": r.get("Where it's from"),
            "parts": FEATURE_PARTS.get(name, []),
        })

    facts = []
    for r in rows(wb["Building facts"]):
        if not r.get("Fact"):
            continue
        facts.append({
            "fact": r["Fact"],
            "section": r.get("Section"),
            "said_by": r.get("Said by"),
            "source": r.get("Source"),
            "check": r.get("Compared with the site's context card"),
        })

    # Counts by value: each comment counts at most once per value (and once per polarity).
    by_value = {}
    for v in VALUES:
        entry = {}
        for side, key in (("Public", "public"), ("Expert", "expert")):
            hit = {t["comment_id"] for t in tags if t["side"] == side and v in t["values"]}
            pos = {t["comment_id"] for t in tags if t["side"] == side and t["values"].get(v) == "+"}
            neg = {t["comment_id"] for t in tags if t["side"] == side and t["values"].get(v) == "-"}
            entry[key] = {"comments": len(hit), "positive": len(pos), "negative": len(neg)}
        by_value[v] = entry

    meta = {
        "exported": date.today().isoformat(),
        "source_file": Path(xlsx).name,
        "values": VALUES,
        "counts": {
            "public_comments": sum(1 for c in comments if c["side"] == "Public"),
            "expert_texts": sum(1 for c in comments if c["side"] == "Expert"),
            "tag_rows": len(tags),
        },
        "by_value": by_value,
        "rules": {
            "count": "Each comment counts at most once per value.",
            "polarity": "'+' positive, '-' negative; a comment can have both on one value.",
            "common_ground": "public >= 3 and expert >= 1",
            "thin": "fewer than 10 public comments on a value",
            "experts": "Architects and architecture/design award juries (incl. nominator and award-body editorial).",
        },
        "feature_parts": FEATURE_PARTS,
    }

    findings = build_findings(tags, [f["name"] for f in features],
                              meta["counts"]["public_comments"], meta["counts"]["expert_texts"], by_value)

    # Key findings: the sheet's order and hand-written text; every number and label from our own calculation.
    kf_features, kf_values = read_key_findings(wb["Summary"])
    calc_f = {f["feature"]: f for f in findings["features"]}
    calc_v = {v["value"]: v for v in findings["values"]}
    for name, _ in kf_features:
        if name not in calc_f:
            sys.exit(f"Key findings: feature {name!r} is not in the Features tab")
    for name, _ in kf_values:
        if name not in calc_v:
            sys.exit(f"Key findings: value {name!r} is not one of the ten values")

    keyfindings = {
        "note": "Order and 'text' are hand-written in the sheet's Summary tab (Key findings). "
                "Counts, shares, net polarity and labels are calculated by pipeline/mbs_export_sheet.py; "
                "rules are in findings.json.",
        "totals": {"public_comments": meta["counts"]["public_comments"],
                   "expert_texts": meta["counts"]["expert_texts"]},
        "features": [{
            "feature": name, "text": text,
            "category": calc_f[name]["category"], "label": calc_f[name]["label"],
            "thin": calc_f[name]["thin"], "gap": calc_f[name]["gap"],
            "total": calc_f[name]["public"]["comments"] + calc_f[name]["expert"]["comments"],
            "public": {"comments": calc_f[name]["public"]["comments"], "net": calc_f[name]["public"]["net"],
                       "share": calc_f[name]["public"]["share_of_all"]},
            "expert": {"comments": calc_f[name]["expert"]["comments"], "net": calc_f[name]["expert"]["net"],
                       "share": calc_f[name]["expert"]["share_of_all"]},
        } for name, text in kf_features],
        "values": [{
            "value": name, "text": text,
            "category": calc_v[name]["category"], "label": calc_v[name]["label"],
            "thin": calc_v[name]["thin"], "gap": calc_v[name]["gap"],
            "public": calc_v[name]["public"], "expert": calc_v[name]["expert"],
        } for name, text in kf_values],
    }

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (("comments", comments), ("tags", tags), ("features", features),
                       ("facts", facts), ("meta", meta), ("findings", findings), ("keyfindings", keyfindings)):
        (OUT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(comments)} comments, {len(tags)} tags, {len(features)} features, "
          f"{len(facts)} facts, meta, findings ({len(findings['features'])} features, "
          f"{len(findings['parts'])} explorer parts, {len(findings['values'])} values) and keyfindings "
          f"({len(kf_features)} features, {len(kf_values)} values) to {OUT}")

    print("\nFeatures (key findings order)")
    for f in keyfindings["features"]:
        print(f"  {f['feature']:<28} {f['label'] + (' (thin)' if f['thin'] else ''):<26} "
              f"P {f['public']['comments']:>3} net {f['public']['net']:>+4} {f['public']['share']:>3}%  |  "
              f"E {f['expert']['comments']:>2} net {f['expert']['net']:>+3} {f['expert']['share']:>3}%")
    print("\nValues (key findings order)")
    for v in keyfindings["values"]:
        print(f"  {v['value']:<28} {v['label'] + (' (thin)' if v['thin'] else ''):<26} "
              f"P {v['public']['comments']:>3} net {v['public']['net']:>+4} {v['public']['share']:>3}%  |  "
              f"E {v['expert']['comments']:>2} net {v['expert']['net']:>+3} {v['expert']['share']:>3}%  gap {v['gap']}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python pipeline/mbs_export_sheet.py path/to/mbs-sheet.xlsx")
    main(sys.argv[1])
