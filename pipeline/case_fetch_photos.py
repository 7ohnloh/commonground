"""Photos for a case study's deep-dive page: a main photo plus a gallery, like Marina Bay Sands has.

MBS's photos were picked by hand (photos.json "mbs": src, credit, gallery with captions). This does the same
for any case study, using only freely licensed photos on Wikimedia Commons (CC BY, CC BY-SA, CC0, public
domain), with the author and licence as the credit shown under each photo:
  1. the Commons files listed in the settings ("photos": {"files": [...]}), in that order (first = main photo), then
  2. files found by a Commons search for the building ("photos": {"search": "..."}), until there are "max" photos;
     only hits whose file name has the place's distinctive name words in it (about_place).
"captions" ({file: caption}) replaces Commons' description, which is often just the building's name.
Each photo is saved as an 800 px JPEG in public/photos/<id>.jpg, <id>-2.jpg, ... and listed in
src/artifact/data/photos.json under the building id (first = main photo, the rest = gallery).

"credits" ({file: credit}) replaces the credit when Commons' author field is untidy.

Every deep dive should have at least MIN (3) photos, whatever its tier.
- No photos.json entry yet: up to "max" photos as above.
- An entry already there (a team photo, say) is kept as it is, first photo included. The settings' "files" not
  already in it are added to its gallery, then search hits only while it has fewer than MIN; never past "max".
  New files take the next free number (<id>-2.jpg, <id>-3.jpg, ...), so no photo on disk is overwritten.
- --force replaces the entry with a fresh pick instead.

Checks
- Private homes (cg.json "private": true) are never given photos here (Touching Eden House rule).
- Look through --check before downloading: a search hit is sometimes another building or a detail.

Run:  python3 pipeline/case_fetch_photos.py fortune-centre --check     (list only)
      python3 pipeline/case_fetch_photos.py fortune-centre             (download, update photos.json)
"""
import html, json, re, sys, time
from urllib.parse import unquote
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "src/artifact/data/photos.json"
OUT_DIR = ROOT / "public/photos"
COMMONS = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "CommonGroundStudentProject/1.0 (SUTD x SIA student research; case-study photo lookup)"}
WIDTH, DELAY_S, MIN = 800, 1.0, 3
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
    text = re.sub(r"\s*\([^)]*(?:=|OTRS|www\.)[^)]*\)", "", text)   # "(= www.example.com; OTRS confirmation)"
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


GENERIC = {"the", "of", "and", "singapore", "park", "centre", "center", "city", "hub", "building", "campus", "house", "@"}


def about_place(file_name, building):
    """True when a search hit's file name has every distinctive word of the place's name in it. Commons search
    also returns photos that only mention the place in their description (Boat Quay for Fort Canning Park)."""
    words = [w for w in re.findall(r"[a-z0-9]+", building["name"].lower()) if w not in GENERIC] or \
            re.findall(r"[a-z0-9]+", building["name"].lower())
    have = set(re.findall(r"[a-z0-9]+", file_name.lower()))
    return all(w in have for w in words)


def have_files(old):
    """Commons file names already used by a photos.json entry (from each photo's "source" link)."""
    items = [old, *old.get("gallery", [])] if old and old.get("src") else []
    return {unquote(i["source"].rsplit("File:", 1)[-1]).replace(" ", "_") for i in items if "File:" in (i.get("source") or "")}


def pick(settings, building, old=None):
    """Photos to fetch. With an existing entry (old): only what to add to it (see the top of this file)."""
    cfg = settings.get("photos", {})
    want = int(cfg.get("max", 5))
    listed = [n.replace(" ", "_") for n in cfg.get("files", [])]
    n_old = len([old, *old.get("gallery", [])]) if old and old.get("src") else 0
    if old:
        used = have_files(old)
        listed = [n for n in listed if n not in used]
    names = list(listed)
    if not old or n_old + len(listed) < MIN:
        q = cfg.get("search") or f"\"{building['name']}\" Singapore"
        names += [n.replace(" ", "_") for n in search(q) if n.replace(" ", "_") not in names
                  and n.replace(" ", "_") not in (have_files(old) if old else ()) and about_place(n, building)]
    found = {}
    for i in range(0, len(names), 50):
        found.update(info(names[i:i + 50]))
    skip = set(n.replace(" ", "_") for n in cfg.get("skip", []))
    caps = {k.replace(" ", "_"): v for k, v in cfg.get("captions", {}).items()}   # hand-written, after looking at the photo
    creds = {k.replace(" ", "_"): v for k, v in cfg.get("credits", {}).items()}
    for n, f in found.items():
        if n in caps: f["cap"] = caps[n]
        if n in creds: f["credit"] = creds[n]
    ok = [(n, found[n]) for n in names if n in found and n not in skip]
    if not old: return ok[:want]
    extra = [x for x in ok if x[0] in listed] + [x for x in ok if x[0] not in listed][:max(0, MIN - n_old - len(listed))]
    return extra[:max(0, want - n_old)]


def entry(bid, chosen, old=None, srcs=None):
    """photos.json entry: first photo + gallery. With old, the chosen photos go on the end of old's gallery.
    srcs: the file each chosen photo was saved as (default <id>.jpg, <id>-2.jpg, ...)."""
    srcs = srcs or [f"photos/{bid}{'' if k == 0 else f'-{k + 1}'}.jpg" for k in range(len(chosen))]
    items = [{"src": src, "credit": f["credit"], "source": f["page"], "cap": f["cap"]} for src, (_, f) in zip(srcs, chosen)]
    if old and old.get("src"):
        return {**old, "gallery": [*old.get("gallery", []), *items]}
    return {**items[0], "gallery": items[1:]} if items else None


def free_names(bid, n, taken):
    """n photo paths not yet used on disk or in photos.json: <id>.jpg, <id>-2.jpg, <id>-3.jpg, ..."""
    out, k = [], 1
    while len(out) < n:
        src = f"photos/{bid}{'' if k == 1 else f'-{k}'}.jpg"
        if src not in taken and not (OUT_DIR.parent / src).exists(): out.append(src)
        k += 1
    return out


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
    old = None if "--force" in argv else photos.get(bid)
    n_old = len([old, *old.get("gallery", [])]) if old and old.get("src") else 0
    chosen = pick(settings, building, old)
    for n, f in chosen:
        print(f"  {n[:60]:60} {f['licence']:14} {f['cap'][:60]}")
    if old:
        print(f"photos.json has {n_old} photo(s) for {building['name']}, kept; {len(chosen)} to add")
    else:
        print(f"{len(chosen)} free photos found for {building['name']}")
    if n_old + len(chosen) < MIN:
        print(f"  ! fewer than {MIN} photos: add Commons files to \"photos\": {{\"files\": [...]}} in its settings, or team photos")
    if "--check" in argv or not chosen: return
    import requests
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    taken = {i["src"] for i in ([old, *old.get("gallery", [])] if n_old else [])}
    names = free_names(bid, len(chosen), taken) if old else [f"photos/{bid}{'' if k == 0 else f'-{k + 1}'}.jpg" for k in range(len(chosen))]
    ok, srcs = [], []
    for (n, f), src in zip(chosen, names):
        r = requests.get(f["thumb"], headers=HEADERS, timeout=60)
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
            print(f"  could not download {n} ({r.status_code})"); continue
        (OUT_DIR.parent / src).write_bytes(r.content)
        ok.append((n, f)); srcs.append(src); time.sleep(DELAY_S)
    if not ok: return
    photos[bid] = entry(bid, ok, old, srcs)
    PHOTOS.write_text(json.dumps(photos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(ok)} photos to public/photos and {PHOTOS.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
