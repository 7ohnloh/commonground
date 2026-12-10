"""Photos for a case study's deep-dive page: a main photo plus a gallery, like Marina Bay Sands has.

MBS's photos were picked by hand (photos.json "mbs": src, credit, gallery with captions). This does the same
for any case study, using only freely licensed photos on Wikimedia Commons (CC BY, CC BY-SA, CC0, public
domain), with the author and licence as the credit shown under each photo:
  1. the Commons files listed in the settings ("photos": {"files": [...]}), in that order (first = main photo), then
  2. files found by a Commons search for the building ("photos": {"search": "..."}), until there are "max" photos.
"captions" ({file: caption}) replaces Commons' description, which is often just the building's name.
Each photo is saved as an 800 px JPEG in public/photos/<id>.jpg, <id>-2.jpg, ... and listed in
src/artifact/data/photos.json under the building id (first = main photo, the rest = gallery).

Checks
- Private homes (cg.json "private": true) are never given photos here (Touching Eden House rule).
- An existing photos.json entry is kept unless --force is given (team photos are never replaced by accident).
- Look through --check before downloading: a search hit is sometimes another building or a detail.

Run:  python3 pipeline/case_fetch_photos.py fortune-centre --check     (list only)
      python3 pipeline/case_fetch_photos.py fortune-centre             (download, update photos.json)
"""
import html, json, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "src/artifact/data/photos.json"
OUT_DIR = ROOT / "public/photos"
COMMONS = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "CommonGroundStudentProject/1.0 (SUTD x SIA student research; case-study photo lookup)"}
WIDTH, DELAY_S = 800, 1.0
FREE = re.compile(r"^(CC BY(-SA)? [\d.]+|CC0|Public domain|PD)", re.I)


def api(params):
    import requests
    for attempt in range(5):
        r = requests.get(COMMONS, params={**params, "format": "json", "formatversion": 2}, headers=HEADERS, timeout=30)
        if r.status_code == 429:
            time.sleep(30 * (attempt + 1)); continue
        r.raise_for_status(); time.sleep(DELAY_S)
        return r.json()
    raise SystemExit("Wikimedia Commons keeps asking us to slow down; try again in a few minutes")


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(s or ""))).strip()


def clean_artist(text):
    """A plain author name from Commons' free-text Artist field (as in fetch_photos.py)."""
    text = plain(text)
    m = re.search(r"(?:taken|photo(?:graph)?(?:ed)?|img|image) by ([^.,;]+)", text, re.I)
    if m: text = m.group(1)
    text = re.sub(r"\s*\((?:talk|uploads|contribs)\)", "", text, flags=re.I)
    return text.strip(" .,;")[:60] or "Unknown author"


def search(query, n=20):
    data = api({"action": "query", "list": "search", "srsearch": f"{query} filetype:bitmap", "srnamespace": 6, "srlimit": n})
    return [h["title"].removeprefix("File:") for h in data.get("query", {}).get("search", [])]


def info(names):
    """{file name: {thumb, page, credit, cap, licence}} for free JPEGs only, in the order asked."""
    if not names: return {}
    data = api({"action": "query", "titles": "|".join("File:" + n for n in names), "prop": "imageinfo",
                "iiprop": "url|extmetadata|mime", "iiurlwidth": WIDTH})
    out = {}
    for p in data.get("query", {}).get("pages", []):
        ii = (p.get("imageinfo") or [None])[0]
        if not ii or ii.get("mime") != "image/jpeg": continue
        meta = ii.get("extmetadata", {})
        lic = plain((meta.get("LicenseShortName") or {}).get("value"))
        if not FREE.match(lic): continue
        name = p["title"].removeprefix("File:")
        cap = plain((meta.get("ImageDescription") or {}).get("value"))[:120] or re.sub(r"\.\w+$", "", name).replace("_", " ")
        out[name.replace(" ", "_")] = {"thumb": ii.get("thumburl") or ii["url"], "page": ii.get("descriptionurl"), "licence": lic,
                                       "credit": f"Photo: {clean_artist((meta.get('Artist') or {}).get('value'))}, {lic}, via Wikimedia Commons",
                                       "cap": cap}
    return out


def pick(settings, building):
    cfg = settings.get("photos", {})
    want = int(cfg.get("max", 5))
    names = [n.replace(" ", "_") for n in cfg.get("files", [])]
    q = cfg.get("search") or f"\"{building['name']}\" Singapore"
    names += [n.replace(" ", "_") for n in search(q) if n.replace(" ", "_") not in names]
    found = {}
    for i in range(0, len(names), 50):
        found.update(info(names[i:i + 50]))
    skip = set(n.replace(" ", "_") for n in cfg.get("skip", []))
    caps = {k.replace(" ", "_"): v for k, v in cfg.get("captions", {}).items()}   # hand-written, after looking at the photo
    for n, f in found.items():
        if n in caps: f["cap"] = caps[n]
    return [(n, found[n]) for n in names if n in found and n not in skip][:want]


def entry(bid, chosen):
    items = [{"src": f"photos/{bid}{'' if k == 0 else f'-{k + 1}'}.jpg", "credit": f["credit"], "source": f["page"], "cap": f["cap"]}
             for k, (_, f) in enumerate(chosen)]
    return {**items[0], "gallery": items[1:]} if items else None


def main(argv):
    if not argv or argv[0].startswith("-"): sys.exit(__doc__)
    slug = argv[0]
    settings = json.loads((ROOT / "pipeline/case_studies" / f"{slug}.json").read_text())
    bid = settings.get("building_id", slug)
    cg = json.loads((ROOT / "src/artifact/data/cg.json").read_text())
    building = next((b for b in cg["buildings"] if b["id"] == bid), None)
    if not building: sys.exit(f"{bid} is not in cg.json")
    if building.get("private"): sys.exit(f"{building['name']} is a private home: no photos are fetched for it")
    photos = json.loads(PHOTOS.read_text(encoding="utf-8"))
    if bid in photos and "--force" not in argv:
        print(f"photos.json already has {bid}; kept (use --force to replace)"); return
    chosen = pick(settings, building)
    for n, f in chosen:
        print(f"  {n[:60]:60} {f['licence']:14} {f['cap'][:60]}")
    print(f"{len(chosen)} free photos found for {building['name']}")
    if "--check" in argv or not chosen: return
    import requests
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ok = []
    for k, (n, f) in enumerate(chosen):
        r = requests.get(f["thumb"], headers=HEADERS, timeout=60)
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
            print(f"  could not download {n} ({r.status_code})"); continue
        (OUT_DIR / f"{bid}{'' if len(ok) == 0 else f'-{len(ok) + 1}'}.jpg").write_bytes(r.content)
        ok.append((n, f)); time.sleep(DELAY_S)
    if not ok: return
    photos[bid] = entry(bid, ok)
    PHOTOS.write_text(json.dumps(photos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(ok)} photos to public/photos and {PHOTOS.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
