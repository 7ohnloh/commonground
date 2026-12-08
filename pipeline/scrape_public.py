"""Step 1a - Scrape PUBLIC comments (owner: person 1, Dae).

Reads public/data/buildings.json. Writes pipeline/raw/public_<source>.json:
a list of raw mentions (the mentions.json fields from docs/DATA_FORMAT.md,
without filter / usefulness / tags, which later steps add).

Run from the repo root, with keys in .env (see .env.example):

    python3 pipeline/scrape_public.py --find-ids       # 1. match each building to its Google / Tripadvisor place
    python3 pipeline/scrape_public.py                  # 2. fetch reviews for every matched building
    python3 pipeline/scrape_public.py --only bamk      # one building (e.g. the Bishan checkpoint)
    python3 pipeline/scrape_public.py --source google  # one source
    python3 pipeline/scrape_public.py --check          # list missing or suspicious matches (no API calls)

   Big buildings have several Google listings (Marina Bay Sands: hotel, The
   Shoppes, SkyPark...), each with its own ~5 reviews. To collect them all:

    python3 pipeline/scrape_public.py --find-listings mbs             # list candidates nearby
    python3 pipeline/scrape_public.py --find-listings mbs --query "SkyPark Observation Deck"  # a part by name
    python3 pipeline/scrape_public.py --add-listings mbs PLACE_ID ... # save the ones that are the building
    python3 pipeline/scrape_public.py --only mbs                      # fetch reviews from every saved listing

1. --find-ids searches each source by building name near its coordinates and
   saves the place id in buildings.json -> sources. It also replaces estimated
   coordinates with Google's. Check pipeline/raw/place_matches.csv afterwards:
   a match far from the building, or with a different name, is probably the
   wrong place. If the name finds nothing, each alias is tried in turn (these
   matches are flagged for checking too). Fix a wrong match by hand in
   buildings.json (or set it to null) and run again; ids already set are never
   overwritten.

2. Reviews are merged into the existing raw file by review id, so running this
   every month adds new reviews instead of replacing old ones. That matters,
   because each source only returns about 5 reviews per place per call.

Limits to know about
- Google Places API (New) returns at most 5 reviews per place ("most relevant"),
  and Google's terms restrict storing review content. Agree with the team how
  long raw text is kept, and credit Google on the site.
- Tripadvisor Content API also returns at most 5 reviews per location, and its
  key only works from the IP addresses / domains registered with it.
- Reviewer names are never stored (PDPA). The review link is kept as the source.
"""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
BUILDINGS = ROOT / "public" / "data" / "buildings.json"

GOOGLE = "https://places.googleapis.com/v1"
TRIPADVISOR = "https://api.content.tripadvisor.com/api/v1"
# Singapore, for checking a search result is in the country at all.
SG_BOX = (1.15, 1.48, 103.59, 104.10)  # lat min, lat max, lng min, lng max
SEARCH_RADIUS_M = 1500
FAR_M = 600  # matches further than this from our coordinates get flagged

SOURCE_NAMES = {"google": "Google Reviews", "tripadvisor": "Tripadvisor"}


def load_env():
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(ROOT / ".env")


def distance_m(lat1, lng1, lat2, lng2):
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def in_singapore(lat, lng):
    return SG_BOX[0] <= lat <= SG_BOX[1] and SG_BOX[2] <= lng <= SG_BOX[3]


def mention_id(source, review_key):
    return f"{source}-" + hashlib.sha1(review_key.encode()).hexdigest()[:12]


def get(url, **kw):
    """GET/POST with a few retries on rate limits and server errors."""
    method = kw.pop("method", "GET")
    for attempt in range(4):
        r = requests.request(method, url, timeout=30, **kw)
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** attempt)
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------- Google

def google_find(building, key, query):
    body = {
        "textQuery": f"{query}, Singapore",
        "maxResultCount": 1,
        "languageCode": "en",
    }
    if building.get("lat") is not None:
        body["locationBias"] = {"circle": {
            "center": {"latitude": building["lat"], "longitude": building["lng"]},
            "radius": SEARCH_RADIUS_M}}
    data = get(f"{GOOGLE}/places:searchText", method="POST", json=body, headers={
        "X-Goog-Api-Key": key,
        "X-Goog-FieldMask": "places.id,places.displayName,places.location,places.formattedAddress",
    })
    places = data.get("places") or []
    if not places:
        return None
    p = places[0]
    return {"id": p["id"], "name": p.get("displayName", {}).get("text", ""),
            "lat": p["location"]["latitude"], "lng": p["location"]["longitude"],
            "address": p.get("formattedAddress", "")}


def google_place_ids(building):
    """The building's main Google listing, then any extra listings inside it
    (e.g. Marina Bay Sands: the hotel, The Shoppes, the SkyPark). Each listing
    gives its own ~5 reviews."""
    src = building["sources"]
    ids = [src.get("google_place_id")] + list(src.get("google_extra_place_ids") or [])
    return [i for i in dict.fromkeys(ids) if i]


def google_reviews(building, key):
    out = []
    for place_id in google_place_ids(building):
        out += google_listing_reviews(building, key, place_id)
    return out


def google_listing_reviews(building, key, place_id):
    data = get(f"{GOOGLE}/places/{place_id}", params={"languageCode": "en"}, headers={
        "X-Goog-Api-Key": key,
        "X-Goog-FieldMask": "id,displayName,googleMapsUri,reviews",
    })
    listing = (data.get("displayName") or {}).get("text")
    out = []
    for rv in data.get("reviews") or []:
        text = (rv.get("text") or {}).get("text") or ""
        original = rv.get("originalText") or {}
        if not text.strip():
            continue  # star rating with no words
        out.append({
            "id": mention_id("google", rv.get("name") or text),
            "building_id": building["id"],
            "group": "public",
            "source": "google",
            "source_name": SOURCE_NAMES["google"],
            # Which Google listing the review was left on, e.g. "The Shoppes at
            # Marina Bay Sands". Helps the AI filter judge if it is about the building.
            "listing": listing,
            "date": (rv.get("publishTime") or "")[:10] or None,
            # Google translates to English when asked; the original is kept so
            # the filter step can see the review was not written in English.
            "text": text,
            "original_text": original.get("text") if original.get("text") != text else None,
            "language": original.get("languageCode") or (rv.get("text") or {}).get("languageCode"),
            "rating": rv.get("rating"),
            "url": rv.get("googleMapsUri") or data.get("googleMapsUri"),
            "award_id": None,
        })
    return out


LISTING_FIELDS = ("places.id,places.displayName,places.formattedAddress,places.location,"
                  "places.userRatingCount,places.primaryTypeDisplayName")


def google_listings_near(building, key, radius_m, queries=()):
    """Google listings within radius_m of the building: what a name search finds
    plus the most popular places right there. Sorted by number of ratings."""
    centre = {"latitude": building["lat"], "longitude": building["lng"]}
    found = {}
    for query in list(dict.fromkeys(search_names(building) + list(queries))):
        data = get(f"{GOOGLE}/places:searchText", method="POST", headers={
            "X-Goog-Api-Key": key, "X-Goog-FieldMask": LISTING_FIELDS,
        }, json={"textQuery": f"{query}, Singapore", "maxResultCount": 20, "languageCode": "en",
                 "locationBias": {"circle": {"center": centre, "radius": float(radius_m)}}})
        for p in data.get("places") or []:
            found[p["id"]] = p
    data = get(f"{GOOGLE}/places:searchNearby", method="POST", headers={
        "X-Goog-Api-Key": key, "X-Goog-FieldMask": LISTING_FIELDS,
    }, json={"maxResultCount": 20, "rankPreference": "POPULARITY", "languageCode": "en",
             "locationRestriction": {"circle": {"center": centre, "radius": float(radius_m)}}})
    for p in data.get("places") or []:
        found[p["id"]] = p

    out = []
    for p in found.values():
        loc = p.get("location") or {}
        if "latitude" not in loc:
            continue
        far = distance_m(building["lat"], building["lng"], loc["latitude"], loc["longitude"])
        if far > radius_m:
            continue
        out.append({"id": p["id"], "name": (p.get("displayName") or {}).get("text", ""),
                    "type": (p.get("primaryTypeDisplayName") or {}).get("text", ""),
                    "ratings": p.get("userRatingCount") or 0, "distance_m": round(far),
                    "address": p.get("formattedAddress", "")})
    return sorted(out, key=lambda x: -x["ratings"])


# ----------------------------------------------------------- Tripadvisor

def tripadvisor_find(building, key, query):
    params = {"key": key, "searchQuery": query, "language": "en"}
    if building.get("lat") is not None:
        params["latLong"] = f"{building['lat']},{building['lng']}"
    data = get(f"{TRIPADVISOR}/location/search", params=params, headers={"accept": "application/json"})
    hits = data.get("data") or []
    if not hits:
        return None
    h = hits[0]
    return {"id": str(h["location_id"]), "name": h.get("name", ""), "lat": None, "lng": None,
            "address": (h.get("address_obj") or {}).get("address_string", "")}


def tripadvisor_reviews(building, key):
    loc = building["sources"].get("tripadvisor_id")
    if not loc:
        return []
    data = get(f"{TRIPADVISOR}/location/{loc}/reviews", params={"key": key, "language": "en"},
               headers={"accept": "application/json"})
    out = []
    for rv in data.get("data") or []:
        text = " ".join(x for x in (rv.get("title"), rv.get("text")) if x).strip()
        if not text:
            continue
        out.append({
            "id": mention_id("tripadvisor", str(rv.get("id") or text)),
            "building_id": building["id"],
            "group": "public",
            "source": "tripadvisor",
            "source_name": SOURCE_NAMES["tripadvisor"],
            "date": (rv.get("published_date") or "")[:10] or None,
            "text": text,
            "original_text": None,
            "language": rv.get("lang"),
            "rating": rv.get("rating"),
            "url": rv.get("url"),
            "award_id": None,
        })
    return out


SOURCES = {
    "google": {"env": "GOOGLE_PLACES_API_KEY", "field": "google_place_id",
               "find": google_find, "reviews": google_reviews},
    "tripadvisor": {"env": "TRIPADVISOR_API_KEY", "field": "tripadvisor_id",
                    "find": tripadvisor_find, "reviews": tripadvisor_reviews},
}


# ------------------------------------------------------------------ steps

def search_names(building):
    """The building's name first, then its aliases, without repeats."""
    return list(dict.fromkeys([building["name"]] + building.get("aliases", [])))


def find_place(find, building, key):
    """Search by name; if nothing comes back, try each alias in turn.
    Returns (hit, query that found it) or (None, None)."""
    for query in search_names(building):
        hit = find(building, key, query)
        if hit:
            return hit, query
    return None, None


def find_ids(buildings, sources):
    rows = []
    for name in sources:
        s = SOURCES[name]
        key = os.environ.get(s["env"])
        if not key:
            print(f"skip {name}: {s['env']} is not set in .env")
            continue
        for b in buildings:
            if b["sources"].get(s["field"]):
                continue
            try:
                hit, query = find_place(s["find"], b, key)
            except requests.RequestException as e:
                print(f"  {b['id']}: {name} search failed ({e})")
                continue
            if not hit:
                print(f"  {b['id']}: no {name} match")
                rows.append([b["id"], b["name"], name, "", "", "", "NO MATCH"])
                continue
            far = None
            if hit["lat"] is not None and b.get("lat") is not None:
                far = distance_m(b["lat"], b["lng"], hit["lat"], hit["lng"])
            flag = ""
            if hit["lat"] is not None and not in_singapore(hit["lat"], hit["lng"]):
                flag = "NOT IN SINGAPORE - not saved"
            elif far is not None and far > (FAR_M if b.get("coords") != "estimated" else 2 * FAR_M):
                flag = f"CHECK: {far:.0f} m from our location"
            if query != b["name"]:
                flag = "; ".join(x for x in (flag, f"CHECK: found via alias '{query}'") if x)
            rows.append([b["id"], b["name"], name, hit["id"], hit["name"], hit["address"],
                         flag or (f"{far:.0f} m" if far is not None else "")])
            if flag.startswith("NOT IN"):
                continue
            b["sources"][s["field"]] = hit["id"]
            if name == "google" and b.get("coords") != "google" and hit["lat"] is not None:
                b["lat"], b["lng"], b["coords"] = round(hit["lat"], 5), round(hit["lng"], 5), "google"
            time.sleep(0.2)
    report = write_report(rows)
    flagged = sum(1 for r in rows if is_flagged(r[-1]))
    print(f"saving ids in {BUILDINGS.relative_to(ROOT)}; {flagged} of {len(rows)} new matches to check "
          f"in {report.relative_to(ROOT)} (run --check any time to list suspicious matches again)")


REPORT_HEADER = ["building_id", "our_name", "source", "place_id", "matched_name", "address", "note"]


def is_flagged(note):
    return note.startswith(("CHECK", "NO MATCH", "NOT IN"))


def write_report(rows):
    """Add this run's rows to place_matches.csv, keeping rows from earlier runs
    (a later run only searches buildings that still have no id)."""
    report = RAW / "place_matches.csv"
    merged = {}
    if report.exists():
        with report.open(newline="", encoding="utf-8") as f:
            for r in csv.reader(f):
                if r and r != REPORT_HEADER:
                    merged[(r[0], r[2])] = r
    for r in rows:
        merged[(r[0], r[2])] = r
    with report.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(REPORT_HEADER)
        w.writerows(merged.values())
    return report


def map_positions():
    """Where the site's map puts each building: cg.json lat/lon, or estimated from x/y."""
    import build_buildings
    cg = json.loads(build_buildings.CG.read_text(encoding="utf-8"))["buildings"]
    estimate = build_buildings.coordinate_estimator(cg)
    out = {}
    for b in cg:
        if b.get("lat") is not None:
            out[b["id"]] = (b["lat"], b["lon"], "site")
        elif b.get("x") is not None:
            out[b["id"]] = (*estimate(b["x"], b["y"]), "estimated")
    return out


def check(buildings):
    """List buildings with no Google id, or whose Google place is far from where
    the map puts them. No API calls."""
    positions = map_positions()
    problems = []
    for b in buildings:
        pid = b["sources"].get("google_place_id")
        if not pid:
            problems.append((b["id"], b["name"], "NO GOOGLE ID", ""))
            continue
        ref = positions.get(b["id"])
        if b.get("coords") != "google" or not ref:
            continue
        far = distance_m(ref[0], ref[1], b["lat"], b["lng"])
        if far > (FAR_M if ref[2] == "site" else 2 * FAR_M):
            problems.append((b["id"], b["name"], f"CHECK: {far:.0f} m from the map position",
                             f"https://www.google.com/maps/place/?q=place_id:{pid}"))
    for bid, name, note, link in problems:
        print(f"{bid:16} {name[:36]:36} {note}" + (f"\n{'':16} {link}" if link else ""))
    print(f"{len(problems)} of {len(buildings)} buildings to check")


def find_listings(building, radius_m, queries=()):
    key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not key:
        sys.exit("GOOGLE_PLACES_API_KEY is not set in .env")
    if building.get("lat") is None:
        sys.exit(f"{building['id']} has no coordinates")
    have = set(google_place_ids(building))
    rows = google_listings_near(building, key, radius_m, queries)
    print(f"Google listings within {radius_m} m of {building['name']} (most ratings first).")
    print("Pick the ones that ARE the building or a part of it, not every shop inside.\n")
    for i, r in enumerate(rows, 1):
        mark = "  [saved]" if r["id"] in have else ""
        print(f"{i:3}. {r['name']}{mark}\n     {r['type'] or 'place'} · {r['ratings']} ratings · "
              f"{r['distance_m']} m · {r['address']}\n     {r['id']}")
    report = RAW / f"listings_{building['id']}.csv"
    with report.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["place_id", "name", "type", "ratings", "distance_m", "address", "saved"])
        w.writerows([r["id"], r["name"], r["type"], r["ratings"], r["distance_m"], r["address"],
                     "yes" if r["id"] in have else ""] for r in rows)
    print(f"\n{len(rows)} listings, also saved to {report.relative_to(ROOT)}")
    print(f"Add the ones you want with:  python pipeline/scrape_public.py --add-listings {building['id']} PLACE_ID ...")


def edit_listings(building, place_ids, add):
    src = building["sources"]
    extra = list(src.get("google_extra_place_ids") or [])
    if add:
        bad = [pid for pid in place_ids if pid == "PLACE_ID" or not re.fullmatch(r"[A-Za-z0-9_-]+", pid)]
        if bad:  # e.g. "PLACE_ID" or "..." copied from the help text
            sys.exit(f"not Google place ids: {', '.join(bad)}. Copy the ids (starting ChIJ) from the --find-listings list.")
    for pid in place_ids:
        if add and pid != src.get("google_place_id") and pid not in extra:
            extra.append(pid)
        elif not add and pid in extra:
            extra.remove(pid)
    if extra:
        src["google_extra_place_ids"] = extra
    else:
        src.pop("google_extra_place_ids", None)
    print(f"{building['id']}: {len(google_place_ids(building))} Google listing(s) saved "
          f"(main + {len(extra)} extra)")


def scrape(buildings, sources):
    for name in sources:
        s = SOURCES[name]
        key = os.environ.get(s["env"])
        if not key:
            print(f"skip {name}: {s['env']} is not set in .env")
            continue
        path = RAW / f"public_{name}.json"
        existing = {m["id"]: m for m in json.loads(path.read_text(encoding="utf-8"))} if path.exists() else {}
        before, missing_id = len(existing), 0
        for b in buildings:
            if not b["sources"].get(s["field"]):
                missing_id += 1
                continue
            try:
                for m in s["reviews"](b, key):
                    existing.setdefault(m["id"], m)
            except requests.RequestException as e:
                print(f"  {b['id']}: {name} reviews failed ({e})")
            time.sleep(0.2)
        path.write_text(json.dumps(list(existing.values()), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{name}: {len(existing) - before} new, {len(existing)} total in {path.relative_to(ROOT)}"
              + (f" ({missing_id} buildings have no {s['field']}; run --find-ids)" if missing_id else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--find-ids", action="store_true", help="match buildings to places and save the ids")
    ap.add_argument("--check", action="store_true",
                    help="list buildings with no Google id or a match far from the map (no API calls)")
    ap.add_argument("--find-listings", metavar="ID",
                    help="list Google listings inside or next to one building, to pick extra ones")
    ap.add_argument("--radius", type=int, default=250, help="metres, for --find-listings (default 250)")
    ap.add_argument("--query", action="append", default=[], metavar="TEXT",
                    help='extra name to search for with --find-listings, e.g. --query "SkyPark Observation Deck"')
    ap.add_argument("--add-listings", nargs="+", metavar=("ID", "PLACE_ID"),
                    help="save extra Google listings for a building: ID PLACE_ID [PLACE_ID ...]")
    ap.add_argument("--remove-listings", nargs="+", metavar=("ID", "PLACE_ID"),
                    help="remove extra Google listings from a building")
    ap.add_argument("--only", nargs="+", metavar="ID", help="building ids to run (default: all)")
    ap.add_argument("--source", choices=list(SOURCES), action="append", help="default: all sources")
    args = ap.parse_args()
    # Windows prints in an old character set (cp1252) when output is piped, which crashes
    # on listing names such as "号" or "Ō". Print UTF-8 everywhere instead.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    load_env()
    RAW.mkdir(parents=True, exist_ok=True)
    buildings = json.loads(BUILDINGS.read_text(encoding="utf-8"))
    if any(b.get("sample") for b in buildings):
        sys.exit("buildings.json is still sample data. Run python3 pipeline/build_buildings.py first.")
    chosen = buildings
    if args.only:
        unknown = set(args.only) - {b["id"] for b in buildings}
        if unknown:
            sys.exit(f"unknown building id(s): {', '.join(sorted(unknown))}")
        chosen = [b for b in buildings if b["id"] in args.only]
    sources = args.source or list(SOURCES)

    by_id = {b["id"]: b for b in buildings}

    def one(bid):
        if bid not in by_id:
            sys.exit(f"unknown building id: {bid}")
        return by_id[bid]

    edit = args.add_listings or args.remove_listings
    if edit:
        if len(edit) < 2:
            sys.exit("give a building id and at least one place id")
        edit_listings(one(edit[0]), edit[1:], add=bool(args.add_listings))
        BUILDINGS.write_text(json.dumps(buildings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    elif args.find_listings:
        find_listings(one(args.find_listings), args.radius, args.query)
    elif args.check:
        check(chosen)
    elif args.find_ids:
        find_ids(chosen, sources)  # edits the dicts inside `buildings`, then saves all
        BUILDINGS.write_text(json.dumps(buildings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        scrape(chosen, sources)


if __name__ == "__main__":
    main()
