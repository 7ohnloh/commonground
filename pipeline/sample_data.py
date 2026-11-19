"""Make SAMPLE data so the website works before the real pipeline exists.

Writes public/data/buildings.json, mentions.json and awards.json in the exact
format the real pipeline must produce (see docs/DATA_FORMAT.md).

Everything here is invented: quotes, counts and award records. Building names
and locations are real places so the map makes sense. Every record carries
"sample": true and the site shows a banner while sample data is loaded.

Run:  python3 pipeline/sample_data.py
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "data"
CODEBOOK = json.loads((ROOT / "pipeline" / "codebook.json").read_text(encoding="utf-8"))
DIMS = [d["key"] for d in CODEBOOK["dimensions"]]

rng = random.Random(42)

# Real places, approximate coordinates. Facts beyond name/location/type are
# left for the pipeline to fill from URA / HDB / SIA sources.
BUILDINGS = [
    # id, name, aliases, lat, lng, planning area, type, year
    ("bishan-amk-park", "Bishan-Ang Mo Kio Park", ["Bishan Park"], 1.3631, 103.8435, "Bishan", "Park", 2012),
    ("kampung-admiralty", "Kampung Admiralty", [], 1.4396, 103.8010, "Woodlands", "Mixed-use / housing", 2017),
    ("pinnacle-duxton", "The Pinnacle@Duxton", ["Pinnacle Duxton"], 1.2768, 103.8414, "Bukit Merah", "Public housing", 2009),
    ("jewel-changi", "Jewel Changi Airport", ["Jewel"], 1.3602, 103.9894, "Changi", "Retail / transport", 2019),
    ("esplanade", "Esplanade - Theatres on the Bay", ["Esplanade", "the durian"], 1.2897, 103.8555, "Downtown Core", "Civic / cultural", 2002),
    ("national-gallery", "National Gallery Singapore", [], 1.2903, 103.8515, "Downtown Core", "Civic / cultural", 2015),
    ("oasia-downtown", "Oasia Hotel Downtown", ["Oasia"], 1.2762, 103.8448, "Downtown Core", "Hotel / office", 2016),
    ("the-interlace", "The Interlace", [], 1.2823, 103.8020, "Bukit Merah", "Private housing", 2013),
    ("skyville-dawson", "SkyVille@Dawson", ["Skyville"], 1.2945, 103.8090, "Queenstown", "Public housing", 2015),
    ("gardens-by-the-bay", "Gardens by the Bay", ["GBTB"], 1.2816, 103.8636, "Marina South", "Park", 2012),
    ("our-tampines-hub", "Our Tampines Hub", ["OTH"], 1.3530, 103.9400, "Tampines", "Community", 2017),
    ("tiong-bahru-market", "Tiong Bahru Market", [], 1.2850, 103.8325, "Bukit Merah", "Hawker centre", 2006),
    ("toa-payoh-hub", "HDB Hub Toa Payoh", ["Toa Payoh Hub"], 1.3326, 103.8478, "Toa Payoh", "Community / office", 2002),
    ("lasalle", "LASALLE College of the Arts", ["Lasalle"], 1.3025, 103.8513, "Rochor", "Education", 2007),
    ("marina-bay-sands", "Marina Bay Sands", ["MBS"], 1.2834, 103.8607, "Downtown Core", "Hotel / retail", 2010),
    ("punggol-waterway", "Punggol Waterway Park", [], 1.4090, 103.9050, "Punggol", "Park", 2011),
]

# How much each group talks about each dimension, per building type (weights).
PUBLIC_BIAS = {
    "Park": {"wellbeing": 5, "environmental": 4, "social": 4, "place_attachment": 3, "functional": 2, "aesthetic": 2},
    "Public housing": {"functional": 4, "social": 3, "place_attachment": 4, "wellbeing": 2, "economic": 2, "aesthetic": 2},
    "Hawker centre": {"place_attachment": 5, "social": 5, "cultural": 4, "economic": 3, "functional": 2},
    "Community": {"functional": 5, "social": 4, "wellbeing": 2, "economic": 2},
    "Community / office": {"functional": 4, "place_attachment": 3, "economic": 2, "social": 2},
}
PUBLIC_DEFAULT = {"aesthetic": 5, "functional": 3, "wellbeing": 2, "social": 2, "economic": 2, "place_attachment": 1}
EXPERT_BIAS = {"aesthetic": 3, "technical": 4, "contextual": 4, "environmental": 4, "functional": 2, "cultural": 2, "social": 2}

PUBLIC_SOURCES = [("google", "Google Reviews"), ("tripadvisor", "Tripadvisor")]
EXPERT_SOURCES = [("sia_award", "SIA Architectural Design Awards"), ("pda_award", "President's Design Award"), ("paper", "Research paper")]

PHRASES = {
    "aesthetic": [("+", "stunning facade"), ("+", "beautifully designed"), ("-", "looks a bit dated now"), ("+", "the shape is so striking")],
    "functional": [("+", "easy to find my way around"), ("-", "so confusing to navigate"), ("+", "lifts and ramps everywhere"), ("-", "not enough shelter from the rain")],
    "place_attachment": [("+", "my parents had their first date here"), ("+", "grew up coming here"), ("+", "feels like home"), ("-", "doesn't feel the same anymore")],
    "social": [("+", "my friends and I meet here to talk"), ("+", "lots of families and uncles chatting"), ("-", "a bit empty at night")],
    "cultural": [("+", "feels like our history still lives here"), ("+", "the old charm is kept"), ("-", "lost some of its heritage")],
    "environmental": [("+", "so breezy here, no aircon needed"), ("+", "greenery everywhere"), ("-", "so hot inside")],
    "economic": [("+", "the shops around here are doing well"), ("-", "everything is overpriced"), ("+", "always busy with people")],
    "wellbeing": [("+", "such a peaceful place to unwind"), ("+", "feels safe even late"), ("-", "too crowded and noisy")],
    "technical": [("+", "still standing years later, can tell it's built well"), ("-", "leaks when it rains"), ("+", "the details are well made")],
    "contextual": [("+", "it fits right into the neighbourhood"), ("-", "feels out of place here"), ("+", "nice view of the surroundings")],
}
EXPERT_PHRASES = {
    "aesthetic": "a restrained material palette gives the building a clear identity",
    "functional": "the plan resolves circulation with clarity and generosity",
    "place_attachment": "the project builds a strong sense of place for residents",
    "social": "shared decks create spaces for community interaction across ages",
    "cultural": "the scheme reinterprets local typologies with sensitivity",
    "environmental": "passive design and extensive greenery respond to the tropical climate",
    "economic": "a durable, low-maintenance approach delivers long-term value",
    "wellbeing": "daylight and natural ventilation support occupant comfort",
    "technical": "construction and detailing are executed with precision",
    "contextual": "the massing responds carefully to its urban context",
}
REMOVED = [("too_short", "Nice"), ("too_short", "\U0001F44D"), ("spam", "Best deals! Call 9123 4567 now"),
           ("off_topic", "The chicken rice stall was great, very cheap"), ("duplicate", "Great place to visit")]


def weighted_pick(weights, k):
    keys = list(weights)
    w = [weights[x] for x in keys]
    out = []
    while len(out) < k:
        c = rng.choices(keys, w)[0]
        if c not in out:
            out.append(c)
    return out


def rand_date(start_year, end_year=2026):
    start = date(start_year, 1, 1)
    end = date(end_year, 10, 31)
    return (start + timedelta(days=rng.randint(0, (end - start).days))).isoformat()


def make_public(b, n, mid):
    bid, _, _, _, _, _, btype, year = b
    bias = PUBLIC_BIAS.get(btype, PUBLIC_DEFAULT)
    weights = {d: bias.get(d, 0.3) for d in DIMS}
    out = []
    for _ in range(n):
        dims = weighted_pick(weights, 1 if rng.random() < 0.7 else 2)
        tags, bits = [], []
        for d in dims:
            pol, words = rng.choice(PHRASES[d])
            tags.append({"dimension": d, "polarity": pol, "evidence": words})
            bits.append(words)
        text = (" but ".join(bits) if len(bits) == 2 else bits[0]).capitalize() + "."
        src, sname = rng.choice(PUBLIC_SOURCES)
        mid += 1
        out.append({
            "id": f"m{mid:05d}", "building_id": bid, "group": "public", "source": src, "source_name": sname,
            "date": rand_date(max(year, 2014)), "text": text, "url": None, "award_id": None,
            "filter": {"status": "kept", "reason": None}, "usefulness": rng.choice([1, 2, 2, 3]),
            "tags": tags, "sample": True,
        })
    # A few removed comments per building, still counted and shown
    for _ in range(rng.randint(1, max(2, n // 8))):
        reason, text = rng.choice(REMOVED)
        src, sname = rng.choice(PUBLIC_SOURCES)
        mid += 1
        out.append({
            "id": f"m{mid:05d}", "building_id": bid, "group": "public", "source": src, "source_name": sname,
            "date": rand_date(max(year, 2014)), "text": text, "url": None, "award_id": None,
            "filter": {"status": "removed", "reason": reason}, "usefulness": None, "tags": [], "sample": True,
        })
    return out, mid


def make_expert(bid, dims_weights, n, mid, award=None, year=None):
    out = []
    for _ in range(n):
        dims = weighted_pick(dims_weights, rng.choice([2, 2, 3]))
        text = "; ".join(EXPERT_PHRASES[d] for d in dims).capitalize() + "."
        if award:
            src = "sia_award" if award["award"].startswith("SIA") else "pda_award"
            sname = award["award"]
            d = f"{award['year']}-{rng.randint(3, 11):02d}-15"
        else:
            src, sname = "paper", "Research paper"
            d = rand_date(year or 2012)
        mid += 1
        out.append({
            "id": f"m{mid:05d}", "building_id": bid, "group": "expert", "source": src, "source_name": sname,
            "date": d, "text": text, "url": None, "award_id": award["id"] if award else None,
            "filter": {"status": "kept", "reason": None}, "usefulness": 3,
            "tags": [{"dimension": x, "polarity": "+", "evidence": EXPERT_PHRASES[x]} for x in dims],
            "sample": True,
        })
    return out, mid


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    buildings, mentions, awards = [], [], []
    mid = 0

    for b in BUILDINGS:
        bid, name, aliases, lat, lng, area, btype, year = b
        buildings.append({
            "id": bid, "name": name, "aliases": aliases, "lat": lat, "lng": lng,
            "planning_area": area, "type": btype, "year_completed": year,
            "architect": None, "sources": {"google_place_id": None, "tripadvisor_id": None},
            "sample": True,
        })
        # Landmarks get lots of public voices; everyday places fewer (thin evidence)
        n_public = rng.randint(6, 18) if btype in ("Hawker centre", "Community / office", "Education") else rng.randint(25, 90)
        pub, mid = make_public(b, n_public, mid)
        mentions += pub
        if rng.random() < 0.9:
            exp, mid = make_expert(bid, EXPERT_BIAS, rng.randint(3, 8), mid, year=year)
            mentions += exp

    # Sample award records: 2008-2025. Juries shift slowly towards environmental
    # and social values over time, which the trend page should reveal.
    award_names = ["SIA Architectural Design Awards", "President's Design Award"]
    aid = 0
    for yr in range(2008, 2026):
        t = (yr - 2008) / 17
        weights = {
            "aesthetic": 5 - 2 * t, "technical": 4 - 1.5 * t, "contextual": 3, "functional": 2.5,
            "environmental": 1 + 4 * t, "social": 1 + 3 * t, "wellbeing": 0.5 + 2 * t,
            "cultural": 1.5, "place_attachment": 0.3 + 1.5 * t, "economic": 0.5,
        }
        eligible = [b for b in BUILDINGS if b[7] <= yr]
        if not eligible:
            continue
        for b in rng.sample(eligible, k=min(len(eligible), rng.randint(3, 5))):
            aid += 1
            award = {
                "id": f"a{aid:03d}", "award": rng.choice(award_names), "year": yr,
                "category": rng.choice(["Building of the Year", "Design Award", "Honourable Mention"]),
                "building_id": b[0], "citation_url": None, "sample": True,
            }
            awards.append(award)
            exp, mid = make_expert(b[0], weights, 1, mid, award=award)
            mentions += exp

    # Never replace the real building list (pipeline/build_buildings.py) with sample buildings.
    bpath = OUT / "buildings.json"
    if bpath.exists() and not any(b.get("sample") for b in json.loads(bpath.read_text(encoding="utf-8"))):
        print("kept the real buildings.json (not overwritten with sample buildings)")
    else:
        bpath.write_text(json.dumps(buildings, indent=2), encoding="utf-8")
    (OUT / "mentions.json").write_text(json.dumps(mentions, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "awards.json").write_text(json.dumps(awards, indent=2), encoding="utf-8")
    print(f"wrote {len(buildings)} buildings, {len(mentions)} mentions, {len(awards)} awards (SAMPLE)")


if __name__ == "__main__":
    main()
