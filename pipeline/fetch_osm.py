#!/usr/bin/env python3
"""Fetch a site's building shapes from OpenStreetMap for the 3D deep-dive viewer.

Python 3.9, standard library only. Run once per site; the saved JSON is the
source of truth (the browser never calls Overpass).

    python3 pipeline/fetch_osm.py mbs
    python3 pipeline/fetch_osm.py fortune-centre
    python3 pipeline/fetch_osm.py touching-eden-house --lat <approx> --lon <approx>
    python3 pipeline/fetch_osm.py mbs --dry-run     # print what was found, save nothing

Output: src/artifact/data/sites/<id>.json

    {
      "id", "name", "private", "attribution", "fetched",
      "origin": {"lat", "lon"},            # rounded to ~1 km for private sites
      "view_from_deg": 250,                # compass bearing the camera starts at
      "parts":  [{"key", "label", "description"}],
      "shapes": [{"part", "height_m", "min_height_m", "height_source",
                  "ring": [[x, y], ...], "holes": [[[x, y], ...]],
                  "name", "osm"}]
    }

x is metres east and y metres north of the origin. `part` is one of the keys in
`parts`, or "context" for neighbouring buildings drawn as a pale backdrop.

How shapes are chosen
- Every way / multipolygon relation tagged building=* or building:part=* within
  `radius_m` of the site centre is fetched.
- building:part features are preferred: a building outline with no usable
  height that has parts inside it is dropped, so the parts are not buried.
- height_m: `height` tag, else building:levels x 3.5 m, else DEFAULT_HEIGHT_M.
  min_height_m: `min_height`, else building:min_level x 3.5 m, else 0.
- Each shape gets a `part` from the first matching rule in the site's `rules`.

Private sites ("private": True, e.g. a house): no coordinates live in this
file. Pass an approximate --lat/--lon on the command line. The output keeps
only the matched building (no neighbours), drops OSM ids and names, rounds the
origin to 2 decimals (~1 km), and re-centres the shape on its own centroid so
the local coordinates give nothing away.
"""
import argparse
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
ROUNDS = 4
USER_AGENT = "osm-site-fetch/0.1 (student project; one-off fetch)"
LEVEL_M = 3.5
DEFAULT_HEIGHT_M = 10.0
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "src", "artifact", "data", "sites")

# Rule keys (all given keys must match; first matching rule wins):
#   name    regex searched in the OSM name tag
#   ids     list of "way/123" / "relation/123"
#   tag     [key, value] exact tag match (value "*" = any)
#   kind    "part" (building:part) or "building"
#   within  [lat, lon, radius_m] of the shape's centroid
#   part    the part key to assign ("context" = backdrop, "drop" = discard)
SITES = {
    "mbs": {
        "name": "Marina Bay Sands",
        "lat": 1.2838, "lon": 103.8598, "radius_m": 300,
        "view_from_deg": 285,
        "parts": [
            {"key": "tower-1", "label": "Tower 1",
             "description": "Southern hotel tower, 55 storeys. Its two splayed slabs lean together and meet at level 23."},
            {"key": "tower-2", "label": "Tower 2",
             "description": "Middle hotel tower, 55 storeys, carrying the centre of the SkyPark."},
            {"key": "tower-3", "label": "Tower 3",
             "description": "Northern hotel tower, 55 storeys. The SkyPark cantilevers past it towards the bay."},
            {"key": "skypark", "label": "SkyPark",
             "description": "The roof deck bridging all three towers about 200 m up: infinity pool, gardens and the public observation deck."},
            {"key": "podium", "label": "Podium",
             "description": "The low waterfront base: hotel atrium, The Shoppes mall, convention centre, casino and theatres under the finned roofs."},
            {"key": "artscience-museum", "label": "ArtScience Museum",
             "description": "The lotus-shaped museum on the promenade at the north end of the site."},
        ],
        "rules": [
            {"name": r"Tower 1\b", "part": "tower-1"},
            {"name": r"Tower 2\b", "part": "tower-2"},
            {"name": r"Tower 3\b", "part": "tower-3"},
            {"name": r"^SkyPark$", "part": "skypark"},
            {"kind": "part", "within": [1.28600, 103.85930, 60], "part": "artscience-museum"},
            {"name": r"Shoppes|Theatres|Crystal Pavilion|Apple Marina Bay Sands", "part": "podium"},
            {"kind": "part", "part": "podium"},
            # the two low lobby blocks between the towers are mapped as unnamed building=hotel
            {"kind": "building", "tag": ["building", "hotel"], "part": "podium"},
        ],
    },
    "fortune-centre": {
        "name": "Fortune Centre",
        "lat": 1.3003, "lon": 103.8522, "radius_m": 120,
        "view_from_deg": 200,
        # OSM only has the podium outline and one tower building:part, so this fetch gives
        # a single box. It is used for the neighbours only: run
        # pipeline/model_fortune_centre.py afterwards to replace the box with the
        # hand-made, multi-part model.
        "parts": [
            {"key": "block", "label": "Fortune Centre",
             "description": "The whole block: vegetarian eateries, Buddhist supply shops and small traders on the lower floors, offices above."},
        ],
        "rules": [
            {"name": r"Fortune Cent(re|er)", "part": "block"},
        ],
    },
    "touching-eden-house": {
        "name": "Touching Eden House",
        "private": True,  # likely a private home: no coordinates here, pass --lat/--lon
        "radius_m": 40,
        "view_from_deg": 200,
        "parts": [
            {"key": "house", "label": "House",
             "description": "The house as a single volume. Location is deliberately approximate."},
        ],
        "rules": [],  # private sites keep only the building nearest the given point
    },
}


# ---------- Overpass ----------

def build_query(lat, lon, radius):
    a = "(around:%d,%.6f,%.6f)" % (radius, lat, lon)
    return ("[out:json][timeout:60];("
            'way["building"]%s;way["building:part"]%s;'
            'relation["building"]["type"="multipolygon"]%s;'
            'relation["building:part"]["type"="multipolygon"]%s;'
            ");out geom;" % (a, a, a, a))


def overpass(query):
    """POST the query, trying each mirror in turn for a few rounds (the public
    servers are often busy). Uses urllib, then the system curl: macOS's stock
    Python 3.9 is linked against an old LibreSSL that some servers reject."""
    body = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for attempt in range(ROUNDS):
        if attempt:
            print("  all mirrors busy, retrying in %d s..." % (15 * attempt), file=sys.stderr)
            time.sleep(15 * attempt)
        for url in OVERPASS_URLS:
            try:
                req = urllib.request.Request(url, data=body, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=60) as r:
                    return json.load(r)
            except Exception as e:
                last = e
                print("  urllib %s: %s" % (url, e), file=sys.stderr)
            if shutil.which("curl"):
                try:
                    r = subprocess.run(["curl", "-sS", "-f", "-m", "60", "-A", USER_AGENT, "--data-binary", "@-", url],
                                       input=body, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
                    return json.loads(r.stdout.decode("utf-8"))
                except Exception as e:
                    last = e
                    print("  curl   %s: %s" % (url, (getattr(e, "stderr", b"") or b"").decode().strip() or e), file=sys.stderr)
    raise SystemExit("All Overpass endpoints failed (%s). They are rate-limited public servers: try again in a few minutes." % last)


# ---------- geometry ----------

def projector(lat0, lon0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    ky = 110574.0
    return lambda p: ((p["lon"] - lon0) * kx, (p["lat"] - lat0) * ky)


def close_ring(pts):
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts


def area(ring):
    return 0.5 * sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
                     for i in range(len(ring)))


def centroid(ring):
    a = area(ring)
    if abs(a) < 1e-9:
        return (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
    cx = cy = 0.0
    for i in range(len(ring)):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % len(ring)]
        f = x0 * y1 - x1 * y0
        cx += (x0 + x1) * f
        cy += (y0 + y1) * f
    return (cx / (6 * a), cy / (6 * a))


def inside(pt, ring):
    x, y = pt
    hit = False
    for i in range(len(ring)):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % len(ring)]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def stitch(ways):
    """Join multipolygon member ways (lists of points) into closed rings."""
    ways = [list(w) for w in ways if len(w) > 1]
    rings = []
    while ways:
        cur = ways.pop(0)
        while cur[0] != cur[-1]:
            for i, w in enumerate(ways):
                if w[0] == cur[-1]:
                    cur += w[1:]
                elif w[-1] == cur[-1]:
                    cur += w[-2::-1]
                else:
                    continue
                ways.pop(i)
                break
            else:
                break  # open ring: give up on it
        if cur[0] == cur[-1] and len(cur) > 3:
            rings.append(cur)
    return rings


# ---------- tags ----------

def num(v):
    m = re.match(r"\s*(-?\d+(?:\.\d+)?)", v or "")
    return float(m.group(1)) if m else None


def heights(tags):
    h, src = num(tags.get("height")), "tag"
    if not h or h <= 0:
        lv = num(tags.get("building:levels"))
        h, src = (lv * LEVEL_M, "levels") if lv and lv > 0 else (None, "default")
    mh = num(tags.get("min_height"))
    if mh is None:
        ml = num(tags.get("building:min_level"))
        mh = ml * LEVEL_M if ml else 0.0
    return h, max(mh, 0.0), src


def matches(rule, f, project):
    if "name" in rule and not re.search(rule["name"], f["name"] or ""):
        return False
    if "ids" in rule and f["osm"] not in rule["ids"]:
        return False
    if "kind" in rule and rule["kind"] != f["kind"]:
        return False
    if "tag" in rule:
        k, v = rule["tag"]
        if k not in f["tags"] or (v != "*" and f["tags"][k] != v):
            return False
    if "within" in rule:
        lat, lon, r = rule["within"]
        cx, cy = project({"lat": lat, "lon": lon})
        if math.hypot(f["c"][0] - cx, f["c"][1] - cy) > r:
            return False
    return True


# ---------- main ----------

def features(data, project):
    out = []
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        if el["type"] == "way":
            geom = el.get("geometry") or []
            if len(geom) < 4 or geom[0] != geom[-1]:
                continue
            outers, inners = [[project(p) for p in geom]], []
        elif el["type"] == "relation":
            mem = [m for m in el.get("members", []) if m["type"] == "way" and m.get("geometry")]
            ring = lambda role: stitch([[project(p) for p in m["geometry"]] for m in mem if (m.get("role") or "outer") == role])
            outers, inners = ring("outer"), ring("inner")
        else:
            continue
        for o in outers:
            o = close_ring(o)
            if len(o) < 3 or abs(area(o)) < 1.0:
                continue
            h, mh, src = heights(tags)
            out.append({
                "osm": "%s/%d" % (el["type"], el["id"]),
                "kind": "part" if "building:part" in tags and "building" not in tags else "building",
                "tags": tags, "name": tags.get("name"),
                "ring": o, "holes": [close_ring(i) for i in inners if inside(i[0], o)],
                "c": centroid(o), "area": abs(area(o)),
                "h": h, "mh": mh, "src": src,
            })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("site", choices=sorted(SITES))
    ap.add_argument("--lat", type=float, help="override / supply the site centre (required for private sites)")
    ap.add_argument("--lon", type=float)
    ap.add_argument("--radius", type=float, help="override search radius in metres")
    ap.add_argument("--dry-run", action="store_true", help="print what was found, do not save")
    a = ap.parse_args()

    cfg = SITES[a.site]
    private = bool(cfg.get("private"))
    lat = a.lat if a.lat is not None else cfg.get("lat")
    lon = a.lon if a.lon is not None else cfg.get("lon")
    if lat is None or lon is None:
        raise SystemExit("%s has no stored coordinates (private site): pass --lat and --lon." % a.site)
    radius = a.radius or cfg["radius_m"]

    print("Querying Overpass for %s (radius %d m)..." % (a.site, radius))
    project = projector(lat, lon)
    feats = features(overpass(build_query(lat, lon, radius)), project)
    if not feats:
        raise SystemExit("No buildings found. Check the coordinates / radius.")

    # Prefer building:part: drop outlines with no usable height that contain parts.
    parts = [f for f in feats if f["kind"] == "part"]
    kept = []
    for f in feats:
        if f["kind"] == "building" and f["h"] is None and any(inside(p["c"], f["ring"]) for p in parts):
            print("  dropped outline %s (%s): its building:part features are used instead" % (f["osm"], f["name"] or "unnamed"))
            continue
        kept.append(f)

    if private:
        target = min(kept, key=lambda f: math.hypot(*f["c"]))
        key = cfg["parts"][0]["key"]
        tx, ty = target["c"]
        kept = [f for f in kept if f is target or (f["kind"] == "part" and inside(f["c"], target["ring"]))]
        for f in kept:  # re-centre so local coordinates carry no offset from the query point
            f["ring"] = [(x - tx, y - ty) for x, y in f["ring"]]
            f["holes"] = [[(x - tx, y - ty) for x, y in h] for h in f["holes"]]
            f["part"] = key
    else:
        for f in kept:
            f["part"] = next((r["part"] for r in cfg["rules"] if matches(r, f, project)), "context")
        kept = [f for f in kept if f["part"] != "drop"]

    shapes = []
    for f in sorted(kept, key=lambda f: (f["part"] == "context", f["part"], -f["area"])):
        r1 = lambda ring: [[round(x, 1), round(y, 1)] for x, y in ring]
        s = {
            "part": f["part"],
            "height_m": round(f["h"] if f["h"] else DEFAULT_HEIGHT_M, 1),
            "min_height_m": round(f["mh"], 1),
            "height_source": f["src"],
            "ring": r1(f["ring"]),
        }
        if s["min_height_m"] >= s["height_m"]:
            s["min_height_m"] = 0.0
        if f["holes"]:
            s["holes"] = [r1(h) for h in f["holes"]]
        if not private:
            s["osm"] = f["osm"]
            if f["name"]:
                s["name"] = f["name"]
        shapes.append(s)

    used = {s["part"] for s in shapes}
    out = {
        "id": a.site,
        "name": cfg["name"],
        "private": private,
        "attribution": "© OpenStreetMap contributors",
        "license": "ODbL 1.0, https://www.openstreetmap.org/copyright",
        "fetched": datetime.date.today().isoformat(),
        "origin": {"lat": round(lat, 2 if private else 5), "lon": round(lon, 2 if private else 5)},
        "view_from_deg": cfg.get("view_from_deg", 200),
        "parts": cfg["parts"],
        "shapes": shapes,
    }

    print("\n%-20s %6s  %-28s %s" % ("part", "shapes", "heights (m)", "height source"))
    for key in [p["key"] for p in cfg["parts"]] + ["context"]:
        ss = [s for s in shapes if s["part"] == key]
        if not ss:
            print("%-20s %6d  %s" % (key, 0, "!! nothing in OSM matched this part" if key != "context" else ""))
            continue
        hs = [s["height_m"] for s in ss]
        src = {k: sum(1 for s in ss if s["height_source"] == k) for k in ("tag", "levels", "default")}
        print("%-20s %6d  %-28s %s" % (key, len(ss), "%.0f to %.0f" % (min(hs), max(hs)),
                                         ", ".join("%d %s" % (v, k) for k, v in src.items() if v)))
    missing = [p["key"] for p in cfg["parts"] if p["key"] not in used]
    if missing:
        print("\nWARNING: no shapes for %s. Edit SITES['%s'] rules/parts and re-run." % (", ".join(missing), a.site))

    if a.dry_run:
        print("\n(dry run: nothing saved)")
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.normpath(os.path.join(OUT_DIR, a.site + ".json"))
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
        fh.write("\n")
    print("\nSaved %s (%d shapes, %.0f kB)" % (path, len(shapes), os.path.getsize(path) / 1024.0))


if __name__ == "__main__":
    main()
