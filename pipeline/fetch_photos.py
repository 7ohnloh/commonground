"""Freely licensed photos for buildings that have none yet (owner: Dae).

For each building in cg.json without a photo in src/artifact/data/photos.json,
this takes the lead image of the building's English Wikipedia article, but only
when the image is on Wikimedia Commons under a free licence (CC BY, CC BY-SA,
CC0 or public domain). It downloads an 800 px version to public/photos/<id>.jpg
and records the author and licence as the credit shown on the site.

Run from the repo root:

    python3 pipeline/fetch_photos.py --check    # list what it would add, download nothing
    python3 pipeline/fetch_photos.py            # download and update photos.json
    python3 pipeline/fetch_photos.py --skip ID ...   # leave out photos you judged wrong

Checks
- The article must exist, not be a disambiguation page, and its short
  description (or title) must mention Singapore.
- Only Commons files with a free licence are used; Wikipedia's non-free
  images (logos, posters) are skipped.
- Private homes (cg.json "private": true) are never given a photo here.
- Existing photos.json entries (team photos) are never replaced.
Look through --check before downloading: a lead image is sometimes a map or a
detail rather than the building.
"""

import argparse
import html
import json
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CG = ROOT / "src" / "artifact" / "data" / "cg.json"
PHOTOS = ROOT / "src" / "artifact" / "data" / "photos.json"
BUILDINGS = ROOT / "public" / "data" / "buildings.json"
OUT_DIR = ROOT / "public" / "photos"
WIKI = "https://en.wikipedia.org/w/api.php"
COMMONS = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "CommonGroundStudentProject/1.0 (SUTD x SIA student research; one-off photo lookup)"}
WIDTH = 800
FREE = re.compile(r"^(CC BY(-SA)? [\d.]+|CC0|Public domain|PD)", re.I)
DELAY_S = 1.0


def api(url, params):
    for attempt in range(6):
        r = requests.get(url, params={**params, "format": "json", "formatversion": 2}, headers=HEADERS, timeout=30)
        if r.status_code == 429 or "too many requests" in r.text[:200].lower():
            wait = 30 * (attempt + 1)
            print(f"  Wikipedia asked us to slow down; waiting {wait} s")
            time.sleep(wait)
            continue
        r.raise_for_status()
        time.sleep(DELAY_S)
        return r.json()
    raise SystemExit("Wikipedia keeps asking us to slow down; try again in a few minutes")


def lead_images(titles):
    """{title asked: (article title, description, file name or None)} for up to 50 titles."""
    data = api(WIKI, {"action": "query", "titles": "|".join(titles), "redirects": 1,
                      "prop": "pageimages|pageprops|description", "piprop": "name", "ppprop": "disambiguation"})
    q = data.get("query", {})
    to = {t: t for t in titles}
    for step in ("normalized", "redirects"):
        for n in q.get(step, []):
            for k, v in list(to.items()):
                if v == n["from"]:
                    to[k] = n["to"]
    pages = {p["title"]: p for p in q.get("pages", [])}
    out = {}
    for asked, final in to.items():
        p = pages.get(final)
        if not p or p.get("missing") or "disambiguation" in (p.get("pageprops") or {}):
            continue
        out[asked] = (final, p.get("description", ""), p.get("pageimage"))
    return out


def file_info(names):
    """{file name: {thumb, page, artist, licence}} for free Commons files only."""
    data = api(COMMONS, {"action": "query", "titles": "|".join("File:" + n for n in names),
                         "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": WIDTH})
    out = {}
    for p in data.get("query", {}).get("pages", []):
        info = (p.get("imageinfo") or [None])[0]
        if not info:
            continue  # not on Commons: a local (often non-free) Wikipedia file
        meta = info.get("extmetadata", {})
        lic = (meta.get("LicenseShortName") or {}).get("value", "")
        if not FREE.match(lic):
            continue
        artist = re.sub(r"<[^>]+>", "", html.unescape((meta.get("Artist") or {}).get("value", ""))).strip()
        out[p["title"].removeprefix("File:").replace(" ", "_")] = {"thumb": info.get("thumburl") or info["url"],
                                                 "page": info.get("descriptionurl"), "artist": artist or "Unknown author",
                                                 "licence": lic}
    return out


def clean_artist(text):
    """A plain author name from Commons' free-text Artist field."""
    text = re.sub(r"\s+", " ", text).strip()
    m = re.search(r"(?:taken|photo(?:graph)?(?:ed)?|img|image) by ([^.,;]+)", text, re.I)
    if m:
        text = m.group(1)
    text = re.sub(r"\s*\((?:talk|uploads|contribs)\)", "", text, flags=re.I)
    text = re.sub(r"\s+from [A-Z][\w ,]+$", "", text)
    return text.strip(" .,;")[:60] or "Unknown author"


def credit(f):
    artist = clean_artist(f["artist"])
    return f"Photo: {artist}, {f['licence']}, via Wikimedia Commons"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="list the photos it would add; download nothing")
    ap.add_argument("--skip", nargs="+", default=[], metavar="ID", help="building ids to leave out")
    args = ap.parse_args()

    cg = json.loads(CG.read_text(encoding="utf-8"))
    photos = json.loads(PHOTOS.read_text(encoding="utf-8"))
    aliases = {b["id"]: b.get("aliases", []) for b in json.loads(BUILDINGS.read_text(encoding="utf-8"))}
    todo = [b for b in cg["buildings"] if b["id"] not in photos and not b.get("private") and b["id"] not in args.skip]
    print(f"{len(todo)} buildings without a photo (private homes and existing photos left alone)")

    names = {}  # title to look up -> building id (name first, then aliases)
    for b in todo:
        for t in [b["name"], *aliases.get(b["id"], [])]:
            names.setdefault(t, b["id"])
    found = {}
    titles = list(names)
    for i in range(0, len(titles), 50):
        for asked, (title, desc, img) in lead_images(titles[i:i + 50]).items():
            bid = names[asked]
            if bid in found or not img or not img.lower().endswith((".jpg", ".jpeg")):  # photos only: no logos or maps
                continue
            if "singapore" not in (desc + " " + title).lower():
                continue
            found[bid] = (title, desc, img)

    files = {}
    imgs = sorted({v[2] for v in found.values()})
    for i in range(0, len(imgs), 50):
        files.update(file_info(imgs[i:i + 50]))

    added = []
    for b in todo:
        if b["id"] not in found:
            continue
        title, desc, img = found[b["id"]]
        f = files.get(img.replace(" ", "_"))
        if not f:
            continue
        added.append((b, title, img, f))
        print(f"  {b['id']:16} {b['name'][:34]:34} <- {title[:34]:34} | {img[:50]:50} | {f['licence']}")
    print(f"{len(added)} free photos found; {len(todo) - len(added)} buildings still without one")
    if args.check or not added:
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for b, title, img, f in added:
        r = requests.get(f["thumb"], headers=HEADERS, timeout=60)
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
            print(f"  could not download {img} ({r.status_code})")
            continue
        (OUT_DIR / f"{b['id']}.jpg").write_bytes(r.content)
        photos[b["id"]] = {"src": f"photos/{b['id']}.jpg", "credit": credit(f), "source": f["page"]}
        time.sleep(DELAY_S)
    PHOTOS.write_text(json.dumps(photos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {PHOTOS.relative_to(ROOT)} ({len(photos)} photos)")


if __name__ == "__main__":
    sys.exit(main())
