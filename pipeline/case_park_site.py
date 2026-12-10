"""Make a park's drawing model from OpenStreetMap, and its explorer settings (owner: John). Step 5a, parks only.

A building's explorer drawing comes from its 3D massing model (src/artifact/data/sites/<id>.json). A park has
no such model, so this step makes one: it finds the park's outline in OpenStreetMap by name, fetches what lies
inside it and sorts it into layers (the template's osm_layers):

    water       rivers, streams, ponds, wetlands        play        playgrounds, water play, dog runs
    green       gardens, woods, lawns, nurseries         sports      fitness corners, pitches, tracks
    paths       footpaths, park connectors, cycleways    facilities  cafes, restaurants, shelters, toilets, buildings

Each layer is drawn as a thin slab (paths and streams as lines) on top of the park's ground. Layers are made
taller than life so they read in the drawing; it is a diagram, not a survey.

Then it writes the settings case_draw_explorer.py needs, from the drafted features (case_draft_features.py):
a feature with kind 'place' and osm '<layer>' becomes that explorer part; the rest go to the whole park
("site"), or to the ground part ("access") when they are about location and access. Layers with shapes but no
feature are drawn as part of the ground. Order, callout sides, pull-apart offsets and the view angle are worked
out from the shapes.

    python3 pipeline/case_park_site.py bamk            # fetch OSM, write sites/bamk.json and the explorer settings
    python3 pipeline/case_park_site.py bamk --cached   # reuse the last fetch (pipeline/raw/case_bamk_osm.json)

Writes src/artifact/data/sites/<id>.json (only the 3D viewer's SITE_IDS show a 3D view, so it is used for the
drawing only) and the "explorer", "explorer_parts" and "feature_parts" blocks of pipeline/case_studies/<id>.json.
Outlines © OpenStreetMap contributors (ODbL), credited in the file and under the drawing.
"""
import argparse
import datetime
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_osm as osm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
SETTINGS = ROOT / "pipeline" / "case_studies"
SITES = ROOT / "src" / "artifact" / "data" / "sites"
CG = ROOT / "src" / "artifact" / "data" / "cg.json"
SG = "(1.15,103.55,1.50,104.10)"  # Singapore

# layer: (bottom, top) in units of the park's size / 300, tone (case_draw_explorer.TONE), stacking rank (top first)
LAYERS = {
    "facilities": (0.5, 3.5, "light", 0),
    "play": (0.5, 2.0, "play", 1),
    "sports": (0.5, 1.6, "dark", 2),
    "paths": (1.3, 1.3, "path", 3),
    "green": (0.5, 1.2, "green", 4),
    "water": (0.5, 0.9, "water", 5),
}
LABEL = {"water": "Water", "green": "Greenery", "paths": "Paths", "play": "Play areas", "sports": "Sports and fitness",
         "facilities": "Food and facilities"}
SKIP_BUILDINGS = {"residential", "apartments", "house", "construction"}


def layer(tags, closed):
    """(layer, 'area'|'line') for an OSM element's tags, or None to leave it out."""
    g = tags.get
    if g("natural") in ("water", "wetland") or g("water") or g("waterway") == "riverbank":
        return ("water", "area") if closed else None
    if g("waterway") in ("river", "stream", "canal", "drain", "ditch"):
        return ("water", "line")
    if g("leisure") in ("playground", "dog_park", "water_park") or g("playground"):
        return ("play", "area") if closed else None
    if g("leisure") in ("pitch", "fitness_station", "track", "sports_centre") or g("sport"):
        return ("sports", "area") if closed else ("sports", "line") if g("leisure") == "track" else None
    if (g("building") and g("building") not in SKIP_BUILDINGS) or g("amenity") in ("restaurant", "cafe", "fast_food", "toilets", "shelter"):
        return ("facilities", "area") if closed else None
    if g("leisure") == "garden" or g("landuse") in ("forest", "grass", "meadow", "plant_nursery", "allotments") \
            or g("natural") in ("wood", "scrub", "grassland"):
        return ("green", "area") if closed else None
    if g("highway") in ("footway", "cycleway", "path", "steps", "track", "pedestrian", "bridleway"):
        return ("paths", "line")
    return None


def simplify(pts, tol):
    """Douglas-Peucker on a list of (x, y)."""
    if len(pts) < 3:
        return pts
    if pts[0] == pts[-1]:  # closed ring: split at the point farthest from the start
        k = max(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - pts[0][0], pts[i][1] - pts[0][1]))
        if k == 0:
            return pts[:1]
        return simplify(pts[:k + 1], tol)[:-1] + simplify(pts[k:], tol)
    (ax, ay), (bx, by) = pts[0], pts[-1]
    L = math.hypot(bx - ax, by - ay) or 1e-9
    d = [abs((by - ay) * x - (bx - ax) * y + bx * ay - by * ax) / L for x, y in pts[1:-1]]
    i = max(range(len(d)), key=d.__getitem__)
    if d[i] <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[:i + 2], tol)[:-1] + simplify(pts[i + 1:], tol)


def axes(points):
    """Centre and long-axis angle (radians from east) of a point cloud."""
    n = len(points)
    mx, my = sum(p[0] for p in points) / n, sum(p[1] for p in points) / n
    sxx = sum((p[0] - mx) ** 2 for p in points); syy = sum((p[1] - my) ** 2 for p in points)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in points)
    return (mx, my), 0.5 * math.atan2(2 * sxy, sxx - syy)


class Box:
    """The park's outline box, square to its long axis (plus a margin). Shapes are clipped to it, so a river or
    path that OpenStreetMap stores as one long feature only shows inside the park."""
    def __init__(self, points, margin):
        (self.mx, self.my), t = axes(points)
        self.c, self.s = math.cos(t), math.sin(t)
        q = [self.to(p) for p in points]
        self.x0, self.x1 = min(u for u, _ in q) - margin, max(u for u, _ in q) + margin
        self.y0, self.y1 = min(v for _, v in q) - margin, max(v for _, v in q) + margin

    def to(self, p):
        x, y = p[0] - self.mx, p[1] - self.my
        return (x * self.c + y * self.s, -x * self.s + y * self.c)

    def back(self, q):
        u, v = q
        return (self.mx + u * self.c - v * self.s, self.my + u * self.s + v * self.c)

    def inside(self, p):
        u, v = self.to(p)
        return self.x0 <= u <= self.x1 and self.y0 <= v <= self.y1

    def ring(self, ring):
        """Sutherland-Hodgman clip of a ring to the box."""
        pts = [self.to(p) for p in ring]
        for k, lim, keep in ((0, self.x0, 1), (0, self.x1, -1), (1, self.y0, 1), (1, self.y1, -1)):
            if not pts:
                break
            out = []
            for i, cur in enumerate(pts):
                prev = pts[i - 1]
                cin, pin = (cur[k] - lim) * keep >= 0, (prev[k] - lim) * keep >= 0
                if cin != pin:
                    t = (lim - prev[k]) / (cur[k] - prev[k])
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                if cin:
                    out.append(cur)
            pts = out
        return [self.back(q) for q in pts]

    def line(self, line):
        """The runs of a line inside the box."""
        runs, cur = [], []
        for p in line:
            if self.inside(p):
                cur.append(p)
            elif cur:
                runs.append(cur); cur = []
        return [r for r in runs + [cur] if len(r) > 1]


def find_park(name, alt=()):
    names = "|".join(n.replace('"', "") for n in [name, *alt] if n)
    q = (f'[out:json][timeout:60];(way["leisure"="park"]["name"~"^({names})$"]{SG};'
         f'relation["leisure"="park"]["name"~"^({names})$"]{SG};);out ids tags;')
    return osm.overpass(q).get("elements", [])


def fetch(parks):
    sets = "".join(f'{p["type"]}({p["id"]});map_to_area->.a{i};' for i, p in enumerate(parks))
    inner = "".join(f"nwr(area.a{i});" for i in range(len(parks)))
    ids = "".join(f'{p["type"]}({p["id"]});' for p in parks)
    return osm.overpass(f"[out:json][timeout:120];{sets}({inner}{ids});out geom;")


def shapes_from(data, park_ids):
    """Project the fetch to metres round the park's centre: (boundary rings, {layer: [shape]}, origin, named water)."""
    els = data.get("elements", [])
    pts = [p for e in els if (e["type"], e["id"]) in park_ids for p in e.get("geometry", [])]
    pts += [p for e in els if (e["type"], e["id"]) in park_ids for m in e.get("members", []) for p in m.get("geometry", [])]
    if not pts:
        sys.exit("The park outline came back empty")
    lat0 = sum(p["lat"] for p in pts) / len(pts)
    lon0 = sum(p["lon"] for p in pts) / len(pts)
    pr = osm.projector(lat0, lon0)
    boundary, out, named = [], {k: [] for k in LAYERS}, []
    for e in els:
        tags = e.get("tags", {})
        rings, inners, line = [], [], None
        if e["type"] == "way" and e.get("geometry"):
            g = [pr(p) for p in e["geometry"]]
            closed = len(g) > 3 and g[0] == g[-1]
            if closed:
                rings = [osm.close_ring(g)]
            else:
                line = g
        elif e["type"] == "relation":
            mem = e.get("members", [])
            rings = [osm.close_ring(r) for r in osm.stitch([[pr(p) for p in m.get("geometry", [])] for m in mem if (m.get("role") or "outer") == "outer"])]
            inners = [osm.close_ring(r) for r in osm.stitch([[pr(p) for p in m.get("geometry", [])] for m in mem if m.get("role") == "inner"])]
            closed = bool(rings)
        elif e["type"] == "node" and "lat" in e:
            x, y = pr(e)
            if tags.get("amenity") in ("restaurant", "cafe", "fast_food", "toilets"):
                rings, closed = [[(x - 6, y - 6), (x + 6, y - 6), (x + 6, y + 6), (x - 6, y + 6)]], True
            else:
                continue
        else:
            continue
        if (e["type"], e["id"]) in park_ids:
            boundary += rings
            continue
        lk = layer(tags, closed)
        if not lk:
            continue
        name = tags.get("name")
        if lk[1] == "line" and line:
            out[lk[0]].append({"line": line, "name": name})
        for r in rings:
            out[lk[0]].append({"ring": r, "holes": [h for h in inners if osm.inside(osm.centroid(h), r)], "name": name})
            if lk[0] == "water" and name:
                named.append((abs(osm.area(r)), name, osm.centroid(r)))
    return boundary, out, {"lat": round(lat0, 5), "lon": round(lon0, 5)}, named


def view_bearing(points):
    """Compass bearing to view the park from: 45 degrees off its long axis (so a long park runs corner to corner and
    fills the drawing), from the south side."""
    _, theta = axes(points)                                          # long axis, maths angle from east
    axis = (90 - math.degrees(theta)) % 360                          # as a compass bearing
    cands = [(axis + d) % 360 for d in (45, 135, 225, 315)]
    return round(min(cands, key=lambda v: abs(((v - 180) + 180) % 360 - 180)))


def build(settings, data, park_ids, today=None):
    """(site dict, explorer settings dict, review notes) from the fetched OSM data and the drafted features."""
    boundary, found, origin, named = shapes_from(data, park_ids)
    allpts = [p for r in boundary for p in r]
    xs, ys = [p[0] for p in allpts], [p[1] for p in allpts]
    width = max(max(xs) - min(xs), max(ys) - min(ys))
    u, tol = width / 300, width / 600
    box = Box(allpts, width / 40)
    in_park = lambda pt: any(osm.inside(pt, r) for r in boundary)  # noqa: E731
    for lk in found:
        clipped = []
        for it in found[lk]:
            if "line" in it:  # paths and streams: only the runs inside the park outline
                runs, cur = [], []
                for pt in it["line"]:
                    if in_park(pt):
                        cur.append(pt)
                    elif cur:
                        runs.append(cur); cur = []
                clipped += [{**it, "line": run} for run in runs + [cur] if len(run) > 1]
            elif lk == "water":  # the river may be one long shape: cut it at the park's box
                r = box.ring(it["ring"])
                if len(r) >= 3:
                    clipped.append({**it, "ring": r, "holes": [h for h in it["holes"] if all(box.inside(p) for p in h)]})
            elif in_park(osm.centroid(it["ring"])):
                clipped.append(it)
        found[lk] = clipped
    named = [(a_, n, c) for a_, n, c in named if box.inside(c)]
    feats = settings["features"]
    by_layer = {}
    for f in feats:
        if f.get("kind") == "place" and f.get("osm"):
            by_layer.setdefault(f["osm"], []).append(f["name"])
    notes = []
    for lk, names in list(by_layer.items()):
        if not found.get(lk):
            notes.append(f"No OpenStreetMap shapes for layer {lk!r}; {', '.join(names)} counted under the whole park")
            del by_layer[lk]
    order = sorted(by_layer, key=lambda k: LAYERS[k][3]) + ["access"]

    shapes = [{"part": "boundary", "min_height_m": 0.0, "height_m": round(0.5 * u, 2), "tone": "light",
               "ring": [[round(x, 1), round(y, 1)] for x, y in simplify(r + r[:1], tol)[:-1]]} for r in boundary]
    parts = [{"key": "boundary", "label": "Park grounds", "description": "The park's outline from OpenStreetMap."}]
    for lk, items in found.items():
        z0, z1, tone, _ = LAYERS[lk]
        big = None
        for it in items:
            if "line" in it:
                ln = simplify(it["line"], tol)
                if len(ln) < 2:
                    continue
                shapes.append({"part": lk, "min_height_m": round((z0 if lk == "water" else z1) * u, 2), "height_m": round((z0 if lk == "water" else z1) * u, 2),
                               "tone": "stream" if lk == "water" else "path", "line": [[round(x, 1), round(y, 1)] for x, y in ln]})
            else:
                r = simplify(it["ring"] + it["ring"][:1], tol)[:-1]
                if len(r) < 3 or abs(osm.area(r)) < (2 * tol) ** 2:
                    continue
                s = {"part": lk, "min_height_m": round(z0 * u, 2), "height_m": round(z1 * u, 2), "tone": tone,
                     "ring": [[round(x, 1), round(y, 1)] for x, y in r]}
                hs = [[[round(x, 1), round(y, 1)] for x, y in simplify(h + h[:1], tol)[:-1]] for h in it["holes"]]
                if any(len(h) >= 3 for h in hs):
                    s["holes"] = [h for h in hs if len(h) >= 3]
                shapes.append(s)
                if big is None or abs(osm.area(r)) > abs(osm.area(big)):
                    big = r
        if big is None and items:
            ln = next((it["line"] for it in items if "line" in it), None)
            big = ln and [ln[len(ln) // 2]]
        if big:
            cx, cy = (osm.centroid(big) if len(big) > 2 else big[0])
            parts.append({"key": lk, "label": LABEL[lk], "description": f"{LABEL[lk]} from OpenStreetMap.",
                          "label_at": [round(cx, 1), round(cy, 1), round(z1 * u, 2)]})
    bx, by = osm.centroid(max(boundary, key=lambda r: abs(osm.area(r))))
    parts[0]["label_at"] = [round(bx, 1), round(by, 1), round(0.5 * u, 2)]

    site = {
        "id": settings["building_id"], "name": settings["building"], "private": False,
        "attribution": "Park outline and layers © OpenStreetMap contributors · drawn as a diagram, heights not to scale",
        "license": "ODbL 1.0, https://www.openstreetmap.org/copyright",
        "fetched": today or datetime.date.today().isoformat(), "origin": origin,
        "view_from_deg": view_bearing(allpts), "parts": parts, "shapes": shapes,
    }

    S = round(480 / width, 2)
    k = len(order) - 1
    px = {pid: -24 - 26 * (k - 1 - i) for i, pid in enumerate(order[:-1])}
    px["access"] = 40
    access_feats = [f["name"] for f in feats if f.get("kind") != "place" and any(w in f["name"].lower() for w in ("access", "location"))]
    site_feats = [f["name"] for f in feats if f["name"] not in access_feats and not any(f["name"] in v for v in by_layer.values())]
    short = lambda n: n if len(n) <= 26 else n.split(",")[0].split(" and ")[0]
    names = {pid: [by_layer[pid][0] if len(by_layer[pid]) == 1 else LABEL[pid], short(by_layer[pid][0]) if len(by_layer[pid]) == 1 else LABEL[pid]]
             for pid in order[:-1]}
    names["access"] = ["Location & access", "Location & access"]
    names["site"] = ["The whole park", "Whole park"]
    aspects = [n for n in site_feats if n != feats[0]["name"]]
    explorer = {
        "_note": "Written by pipeline/case_park_site.py from OpenStreetMap and the features. Read by case_draw_explorer.py. "
                 "Edit and re-run case_draw_explorer.py, or re-run case_park_site.py to start again.",
        "short": settings["building"],
        "order": order,
        "model_parts": {**{pid: [pid] for pid in order[:-1]}, "access": ["boundary"] + [lk for lk in found if lk not in by_layer and found[lk]]},
        "names": names,
        "offsets_m": {pid: round(v / S, 1) for pid, v in px.items()},
        "sides": {pid: "lr"[i % 2] for i, pid in enumerate(order)},
        "context_m": 0,
        "view": {"eps_deg": 55},
        "labels": [[n, [round(c[0], 1), round(c[1], 1)]] for _, n, c in sorted(named, reverse=True)[:1]],
        "site_note": ("Comments about the park as a whole" + (", and about " + " and ".join(a.lower() for a in aspects) if aspects else "") +
                      ", are counted here, not under one part."),
        "foot": f"{settings['building']} case-study data · drawing made from OpenStreetMap (© OpenStreetMap contributors), a diagram not to scale.",
    }
    explorer_parts = {pid: by_layer[pid] for pid in order[:-1]}
    explorer_parts["access"] = access_feats
    explorer_parts["site"] = site_feats
    return site, explorer, explorer_parts, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("bid")
    ap.add_argument("--cached", action="store_true", help="reuse pipeline/raw/case_<id>_osm.json")
    a = ap.parse_args(argv)
    path = SETTINGS / f"{a.bid}.json"
    settings = json.loads(path.read_text(encoding="utf-8"))
    if settings.get("type") != "park":
        sys.exit(f"{a.bid} is not a park (settings type {settings.get('type')!r})")
    if not settings.get("features"):
        sys.exit("No features yet: run case_draft_features.py first")
    cache = RAW / f"case_{a.bid}_osm.json"
    if a.cached and cache.exists():
        saved = json.loads(cache.read_text(encoding="utf-8"))
    else:
        b = next(x for x in json.loads(CG.read_text(encoding="utf-8"))["buildings"] if x["id"] == a.bid)
        alt = [b["name"].replace("-", " "), b["name"].split("-")[0] + " Park"] if "-" in b["name"] else []
        parks = find_park(b["name"], alt)
        if not parks:
            sys.exit(f"No park called {b['name']!r} in OpenStreetMap: add \"osm_names\" to the settings")
        print(f"Found {len(parks)} OpenStreetMap outline(s) for {b['name']}: " + ", ".join(f"{p['type']}/{p['id']}" for p in parks))
        saved = {"parks": [[p["type"], p["id"]] for p in parks], "data": fetch(parks)}
        cache.write_text(json.dumps(saved), encoding="utf-8")
    site, explorer, parts, notes = build(settings, saved["data"], {tuple(p) for p in saved["parks"]})
    (SITES / f"{a.bid}.json").write_text(json.dumps(site, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    settings["explorer"], settings["explorer_parts"] = explorer, parts
    settings.setdefault("feature_parts", {})
    settings["_review"] = [r for r in settings.get("_review", []) if not r.startswith("Drawing:")] + [f"Drawing: {n}" for n in notes]
    path.write_text(json.dumps(settings, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {lk: sum(1 for s in site["shapes"] if s["part"] == lk) for lk in LAYERS}
    print(f"Wrote src/artifact/data/sites/{a.bid}.json: " + ", ".join(f"{k} {v}" for k, v in counts.items()) +
          f"; view from {site['view_from_deg']}°. Explorer parts: {', '.join(explorer['order'])}")
    for n in notes:
        print("  check:", n)


if __name__ == "__main__":
    main()
