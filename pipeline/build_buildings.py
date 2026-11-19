"""Step 0 - Real building list (owner: person 1, Dae).

Builds public/data/buildings.json from the buildings the site already shows
(src/artifact/data/cg.json), so every comment the pipeline collects uses the
same building id as the map, the building pages and the award links.

Run from the repo root:

    python3 pipeline/build_buildings.py

Safe to run again. For a building already in buildings.json it keeps what
was added by hand or by scrape_public.py --find-ids: aliases, sources
(Google / Tripadvisor ids), and coordinates confirmed by Google.

Coordinates
- Buildings in cg.json with lat/lon use them.
- The rest only have map x/y. Their lat/lng is estimated from x/y with a
  straight-line fit to the buildings that have both (typically within a few
  hundred metres). scrape_public.py --find-ids replaces the estimate with
  Google's location for the matched place.

Left out
- Private sites (cg.json "private": true), such as a private house. They have
  no public reviews and their location must not be published.
"""

import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CG = ROOT / "src" / "artifact" / "data" / "cg.json"
OUT = ROOT / "public" / "data" / "buildings.json"

# Other names people use in reviews and forum posts. Helps the scrapers find
# the right place and the filters spot comments about the building.
ALIASES = {
    "bamk": ["Bishan Park", "Bishan-AMK Park"],
    "jewl": ["Jewel", "Jewel Changi"],
    "espl": ["Esplanade - Theatres on the Bay", "the durian"],
    "gbtb": ["GBTB", "Gardens by the Bay"],
    "otah": ["OTH"],
    "mbs": ["MBS"],
    "pinn": ["The Pinnacle@Duxton", "Pinnacle Duxton"],
    "skyv": ["Skyville"],
    "oasi": ["Oasia"],
    "lasl": ["Lasalle"],
    "tphub": ["HDB Hub", "Toa Payoh Hub"],
    "sbg": ["Botanic Gardens"],
    "shub": ["Sports Hub", "National Stadium"],
    "ktph": ["KTPH"],
    "utown": ["UTown"],
    "nlib": ["National Library"],
    "ion": ["ION"],
    "tpc": ["Guoco Tower"],
    "rcty": ["Raffles City Shopping Centre"],
    "ccx": ["Chinatown Complex"],
    "sbwr": ["Sungei Buloh"],
    "btnr": ["Bukit Timah Hill"],
}


def title_area(area):
    return " ".join(w.capitalize() for w in area.split())


def fit_line(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return slope, my - slope * mx


def coordinate_estimator(buildings):
    """lat/lng from map x/y, fitted on the buildings that have both."""
    known = [b for b in buildings if b.get("lat") and b.get("x") is not None]
    a, b = fit_line([k["x"] for k in known], [k["lon"] for k in known])
    c, d = fit_line([k["y"] for k in known], [k["lat"] for k in known])
    return lambda x, y: (round(c * y + d, 4), round(a * x + b, 4))


def year(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def main():
    cg = json.loads(CG.read_text(encoding="utf-8"))["buildings"]
    estimate = coordinate_estimator(cg)

    old = {}
    if OUT.exists():
        for b in json.loads(OUT.read_text(encoding="utf-8")):
            if not b.get("sample"):
                old[b["id"]] = b

    out, estimated = [], 0
    for b in cg:
        if b.get("private"):
            continue
        prev = old.get(b["id"], {})
        if prev.get("coords") == "google":
            lat, lng, coords = prev["lat"], prev["lng"], "google"
        elif b.get("lat") is not None:
            lat, lng, coords = b["lat"], b["lon"], "site"
        else:
            (lat, lng), coords = estimate(b["x"], b["y"]), "estimated"
            estimated += 1
        aliases = list(dict.fromkeys(prev.get("aliases", []) + ALIASES.get(b["id"], [])))
        aliases = [a for a in aliases if a != b["name"]]
        out.append({
            "id": b["id"],
            "name": b["name"],
            "aliases": aliases,
            "lat": lat,
            "lng": lng,
            "coords": coords,
            "planning_area": title_area(b["area"]),
            "type": b["type"],
            "year_completed": year(b.get("year")),
            "architect": b.get("arch") or None,
            "sources": prev.get("sources") or {"google_place_id": None, "tripadvisor_id": None},
        })

    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(out)} buildings to {OUT.relative_to(ROOT)} "
          f"({estimated} with estimated coordinates; run scrape_public.py --find-ids to confirm them)")


if __name__ == "__main__":
    main()
