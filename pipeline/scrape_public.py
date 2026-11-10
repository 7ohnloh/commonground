"""Step 1a - Scrape PUBLIC comments (owner: person 1).

Reads public/data/buildings.json, writes pipeline/raw/public_<source>.json
as a list of raw mentions (same fields as mentions.json, without filter/tags).

TODO:
- Google Places API (New): place details -> reviews. Note: returns at most
  ~5 reviews per place, and Google's terms limit storing review content.
  Check both before relying on it.
- Tripadvisor Content API: location reviews (also ~5 per location).
- YouTube Data API: comments on videos about each building.
- Store building_id, group="public", source, date, text, url.
"""

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"


def google_reviews(building):
    key = os.environ.get("GOOGLE_PLACES_API_KEY")
    place_id = building["sources"].get("google_place_id")
    if not key or not place_id:
        return []
    raise NotImplementedError("Call Places API details for place_id and map reviews to raw mentions")


def tripadvisor_reviews(building):
    raise NotImplementedError


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    buildings = json.loads((ROOT / "public" / "data" / "buildings.json").read_text())
    out = []
    for b in buildings:
        out += google_reviews(b)
    (RAW / "public_google.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
