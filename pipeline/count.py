"""Count step (code, no AI). Turns tagged mentions into summary.json for the site.

Input:  public/data/buildings.json, mentions.json, awards.json
Output: public/data/summary.json

This is the real count step, not sample code: it works on whatever the
classify step writes into mentions.json.

Run:  python3 pipeline/count.py
"""

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "public" / "data"
CODEBOOK = json.loads((ROOT / "pipeline" / "codebook.json").read_text(encoding="utf-8"))
DIMS = [d["key"] for d in CODEBOOK["dimensions"]]
T = CODEBOOK["thresholds"]


def empty_side():
    return {"pos": 0, "neg": 0, "total": 0, "share": 0.0}


def main():
    buildings = json.loads((DATA / "buildings.json").read_text(encoding="utf-8"))
    mentions = json.loads((DATA / "mentions.json").read_text(encoding="utf-8"))
    awards = json.loads((DATA / "awards.json").read_text(encoding="utf-8"))

    per_b = {}
    for b in buildings:
        per_b[b["id"]] = {
            "public_total": 0, "expert_total": 0, "removed": 0, "removed_by_reason": defaultdict(int),
            "award_count": 0, "dims": {d: {"public": empty_side(), "expert": empty_side()} for d in DIMS},
        }

    for m in mentions:
        s = per_b.get(m["building_id"])
        if s is None:
            continue
        if m["filter"]["status"] != "kept":
            s["removed"] += 1
            s["removed_by_reason"][m["filter"]["reason"] or "other"] += 1
            continue
        side_key = m["group"]
        s[f"{side_key}_total"] += 1
        for t in m.get("tags", []):
            side = s["dims"][t["dimension"]][side_key]
            side["total"] += 1
            side["pos" if t["polarity"] == "+" else "neg"] += 1

    for a in awards:
        if a["building_id"] in per_b:
            per_b[a["building_id"]]["award_count"] += 1

    # Shares, status (common ground / gap) and thin evidence
    for s in per_b.values():
        s["removed_by_reason"] = dict(s["removed_by_reason"])
        for d in DIMS:
            cell = s["dims"][d]
            for g in ("public", "expert"):
                tot = s[f"{g}_total"]
                cell[g]["share"] = round(cell[g]["total"] / tot, 4) if tot else 0.0
            p = cell["public"]["total"] >= T["common_public_min"]
            e = cell["expert"]["total"] >= T["common_expert_min"]
            cell["status"] = "common" if p and e else "public_only" if p else "expert_only" if e else "none"
            cell["thin"] = cell["public"]["total"] < T["value_public_min"]
        s["thin"] = s["public_total"] < T["area_public_min"]

    # Planning areas
    areas = defaultdict(lambda: {"public_total": 0, "expert_total": 0, "buildings": 0, "awards": 0})
    for b in buildings:
        a = areas[b["planning_area"]]
        s = per_b[b["id"]]
        a["public_total"] += s["public_total"]
        a["expert_total"] += s["expert_total"]
        a["awards"] += s["award_count"]
        a["buildings"] += 1
    for a in areas.values():
        a["thin"] = a["public_total"] < T["area_public_min"]

    # Award trend: share of each dimension in jury citations, per year
    by_year = defaultdict(lambda: {"citations": 0, "tags": defaultdict(int)})
    award_year = {a["id"]: a["year"] for a in awards}
    for m in mentions:
        if m.get("award_id") in award_year and m["filter"]["status"] == "kept":
            y = by_year[award_year[m["award_id"]]]
            y["citations"] += 1
            for t in m["tags"]:
                y["tags"][t["dimension"]] += 1
    award_trend = []
    for yr in sorted(by_year):
        y = by_year[yr]
        row = {"year": yr, "citations": y["citations"]}
        for d in DIMS:
            row[d] = round(y["tags"][d] / y["citations"], 4) if y["citations"] else 0.0
        award_trend.append(row)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sample": any(m.get("sample") for m in mentions),
        "thresholds": T,
        "buildings": per_b,
        "areas": dict(areas),
        "award_trend": award_trend,
    }
    (DATA / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"summary: {len(per_b)} buildings, {len(areas)} areas, {len(award_trend)} award years")


if __name__ == "__main__":
    main()
