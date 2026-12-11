"""Make a place's drawing model from OpenStreetMap, and its explorer settings (owner: John). Step 3 of run_case.py.

The explorer drawing (case_draw_explorer.py) is made from a model in src/artifact/data/sites/<id>.json. This step
makes that model from OpenStreetMap for any place, so no one has to build it by hand:

- park: finds the park's outline by name and fetches what lies inside it.
- building (or site): finds the OSM features named after the place (its building or buildings, a dam, a bridge, a
  pier ...) and fetches everything around them. The place's own buildings are cut into three bands with their
  real heights (from the height or building:levels tags): roof, main floors, ground floor and entrance.
  Other buildings nearby are drawn faded for context.

Landscape is sorted into layers for both:

    water       rivers, streams, ponds, wetlands, the sea    play        playgrounds, water play, dog runs
    green       gardens, woods, lawns, nurseries             sports      fitness corners, pitches, tracks
    paths       footpaths, park connectors, cycleways        facilities  cafes, shelters, toilets, small buildings
    structures  bridges, dams, piers                         roof / main / ground: the place's own buildings

Landscape layers are thin slabs (paths and streams as lines), taller than life so they read: a diagram, not a survey.

Then it writes the settings case_draw_explorer.py needs, from the drafted features (case_draft_features.py):
a feature with kind 'place' and osm '<layer>' becomes that explorer part; the rest go to the whole place
("site"), or to the ground part ("access") when they are about location and access. Landscape layers with shapes
but no feature are drawn as part of the ground; building bands are always drawn as parts. Order, callout sides,
pull-apart offsets and the view angle are worked out from the shapes.

    python3 pipeline/case_site_model.py bamk            # fetch OSM, write sites/bamk.json and the explorer settings
    python3 pipeline/case_site_model.py bamk --cached   # reuse the last fetch (pipeline/raw/case_bamk_osm.json)

Finding the place (find_place): the settings' osm_name if set, else the place's name and simpler versions of it
(without a leading acronym such as "NUS" or "The", without brackets, "&" as "and"); each searched as a building or
site and as a park or campus outline; hits more than 3 km from the place's map position (public/data/buildings.json)
are ignored. If no name matches, the outline or buildings at the place's map position are used, and the review list
says so. A campus outline's buildings are the place's own; features are matched to the buildings they name.

Exit code 3 means no model could be made (nothing in OpenStreetMap by that name, or nothing to draw): run_case.py
then makes the page without an explorer (tier 2).

Writes src/artifact/data/sites/<id>.json (only the 3D viewer's SITE_IDS show a 3D view, so it is used for the
drawing only) and the "explorer", "explorer_parts" and "feature_parts" blocks of pipeline/case_studies/<id>.json.
Outlines © OpenStreetMap contributors (ODbL), credited in the file and under the drawing.
"""
import argparse
import datetime
import json
import math
import re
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

NO_MODEL = 3  # exit code: no model could be made

# layer: (bottom, top) in units of the place's size / 300, tone (case_draw_explorer.TONE), stacking rank (top first)
LAYERS = {
    "facilities": (0.5, 3.5, "light", 0),
    "structures": (0.5, 2.5, "dark", 1),
    "play": (0.5, 2.0, "play", 2),
    "sports": (0.5, 1.6, "dark", 3),
    "paths": (1.3, 1.3, "path", 4),
    "green": (0.5, 1.2, "green", 5),
    "water": (0.5, 0.9, "water", 6),
}
BANDS = ["roof", "main", "ground"]  # a building's own parts, top first, drawn above the landscape layers
LABEL = {"water": "Water", "green": "Greenery", "paths": "Paths", "play": "Play areas", "sports": "Sports and fitness",
         "facilities": "Buildings and facilities", "structures": "Bridges and structures",
         "roof": "Roof", "main": "Main floors", "ground": "Ground floor and entrance"}
SKIP_BUILDINGS = {"residential", "apartments", "house", "construction"}


def layer(tags, closed):
    """(layer, 'area'|'line') for an OSM element's tags, or None to leave it out."""
    g = tags.get
    if g("amenity") == "fountain" and closed:  # a fountain area is usually water play (Marina Barrage), even if tagged water
        return ("play", "area")
    if g("natural") in ("water", "wetland") or g("water") or g("waterway") == "riverbank":
        return ("water", "area") if closed else None
    if g("waterway") in ("river", "stream", "canal", "drain", "ditch"):
        return ("water", "line")
    if g("man_made") in ("bridge", "pier", "dyke", "breakwater") or g("waterway") in ("dam", "weir"):
        return ("structures", "area" if closed else "line")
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


def rx(name):
    """A name as an Overpass regex: characters regex would read specially match any character."""
    return re.sub(r'[.^$*+?()\[\]{}|\\"]', ".", name)


def name_variants(name):
    """The name, then simpler versions OpenStreetMap may use instead (no leading acronym or "The", no brackets, & as and)."""
    v = [name, re.sub(r"\s*\(.*?\)", "", name)]
    v += [re.sub(r"^(The|[A-Z]{2,6})\s+(?=\S)", "", n) for n in list(v)]
    v += [n.replace("&", "and") for n in list(v)] + [n.replace(" and ", " & ") for n in list(v)]
    return [n.strip() for n in dict.fromkeys(v) if n.strip()]


def place_point(bid):
    """(lat, lon) of the place from public/data/buildings.json, if its position is from Google or the site; else None."""
    path = ROOT / "public" / "data" / "buildings.json"
    if not path.exists():
        return None
    b = next((x for x in json.loads(path.read_text(encoding="utf-8")) if x.get("id") == bid), None)
    return (b["lat"], b["lng"]) if b and b.get("lat") is not None and b.get("coords") in ("google", "site") else None


def near(found, pt, km=3.0):
    """Drop hits far from the place (namesakes elsewhere); hits without a centre are kept."""
    if not pt:
        return found
    def d(e):
        c = e.get("center") or ({"lat": e["lat"], "lon": e["lon"]} if "lat" in e else None)
        return 0 if not c else math.hypot((c["lat"] - pt[0]) * 111.0, (c["lon"] - pt[1]) * 111.0 * math.cos(math.radians(pt[0])))
    return [e for e in found if d(e) <= km]


def find_at(pt, mode):
    """Last resort, by position: the park (or campus) outline the point lies in, or for a building the buildings at the point."""
    lat, lon = pt
    kinds = '["leisure"~"^(park|garden|nature_reserve)$"]' if mode == "park" else '["amenity"~"^(university|college|school|hospital)$"]'
    q = f"[out:json][timeout:60];(way{kinds}(around:300,{lat},{lon});relation{kinds}(around:300,{lat},{lon}););out ids tags geom;"
    hits = []
    for e in osm.overpass(q).get("elements", []):
        rings = [[(p["lon"], p["lat"]) for p in e.get("geometry", [])]] if e["type"] == "way" else \
                [[(p["lon"], p["lat"]) for p in m.get("geometry", []) or []] for m in e.get("members", []) if (m.get("role") or "outer") == "outer"]
        if any(len(r) > 3 and osm.inside((lon, lat), r) for r in rings):
            hits.append({"type": e["type"], "id": e["id"], "tags": e.get("tags", {})})
    if hits or mode == "park":
        return hits
    q = f'[out:json][timeout:60];(way["building"](around:40,{lat},{lon});relation["building"](around:40,{lat},{lon}););out ids tags;'
    return [{"type": e["type"], "id": e["id"], "tags": e.get("tags", {})} for e in osm.overpass(q).get("elements", [])]


def find_place(names, mode, pt):
    """(OSM features for the place, how they were found). Tries each name as the place's own kind first, then the other."""
    for n in names:
        tries = [lambda: find_park(n), lambda: find_venue(n)] if mode == "park" else [lambda: find_venue(n), lambda: find_park(n, broad=True)]
        for get in tries:
            found = near(get(), pt)
            if found:
                return found, f"name “{n}”"
    if pt:
        found = find_at(pt, mode)
        if found:
            return found, "its map position (no name matched): check the drawing shows the right place"
    return [], ""


def find_park(name, alt=(), broad=False):
    names = "|".join(rx(n) for n in [name, *alt] if n)
    kind = '["leisure"~"^(park|garden|nature_reserve)$"]' if broad else '["leisure"="park"]'
    q = (f'[out:json][timeout:60];(way{kind}["name"~"^({names})$"]{SG};'
         f'relation{kind}["name"~"^({names})$"]{SG};);out ids tags center;')
    return osm.overpass(q).get("elements", [])


def find_venue(name):
    """OSM features named after a building or site (its buildings, a dam, a bridge ...), not car parks or roads."""
    n = rx(name)
    q = f'[out:json][timeout:60];(way["name"~"^{n}( |$)",i]{SG};relation["name"~"^{n}( |$)",i]{SG};);out ids tags center;'
    keep = ("building", "man_made", "waterway", "leisure", "tourism", "amenity")
    return [e for e in osm.overpass(q).get("elements", [])
            if any(k in e.get("tags", {}) for k in keep) and e["tags"].get("amenity") != "parking" and "highway" not in e["tags"]]


def fetch_around(venue, margin_deg=0.0012):
    """The venue's features and everything within ~130 m of them."""
    ids = "".join(f'{e["type"]}({e["id"]});' for e in venue)
    first = osm.overpass(f"[out:json][timeout:60];({ids});out geom;")
    pts = [p for e in first["elements"] for p in e.get("geometry", [])] + \
          [p for e in first["elements"] for m in e.get("members", []) for p in m.get("geometry", []) or []]
    if not pts:
        sys.exit(NO_MODEL)
    s_, w_ = min(p["lat"] for p in pts) - margin_deg, min(p["lon"] for p in pts) - margin_deg
    n_, e_ = max(p["lat"] for p in pts) + margin_deg, max(p["lon"] for p in pts) + margin_deg
    bb = f"({s_:.6f},{w_:.6f},{n_:.6f},{e_:.6f})"
    return osm.overpass(f"[out:json][timeout:120];(way{bb};relation{bb};node{bb}[amenity];{ids});out geom;")


def fetch(parks):
    sets = "".join(f'{p["type"]}({p["id"]});map_to_area->.a{i};' for i, p in enumerate(parks))
    inner = "".join(f"nwr(area.a{i});" for i in range(len(parks)))
    ids = "".join(f'{p["type"]}({p["id"]});' for p in parks)
    return osm.overpass(f"[out:json][timeout:120];{sets}({inner}{ids});out geom;")


def shapes_from(data, park_ids, mode="park"):
    """Project the fetch to metres round the place: (boundary rings, {layer: [shape]}, origin, named water, own
    buildings, other buildings). park_ids are the park outlines (park) or the place's own features (building)."""
    els = data.get("elements", [])
    pts = [p for e in els if (e["type"], e["id"]) in park_ids for p in e.get("geometry", [])]
    pts += [p for e in els if (e["type"], e["id"]) in park_ids for m in e.get("members", []) for p in m.get("geometry", [])]
    if not pts:
        print("The outline came back empty from OpenStreetMap, so no drawing model")
        sys.exit(NO_MODEL)
    lat0 = sum(p["lat"] for p in pts) / len(pts)
    lon0 = sum(p["lon"] for p in pts) / len(pts)
    pr = osm.projector(lat0, lon0)
    boundary, out, named, own, others = [], {k: [] for k in LAYERS}, [], [], []
    # A place found as an outline that is not itself a building (a campus such as "University Town"): the buildings
    # whose centre lies inside it are the place's own.
    grounds = [] if mode != "building" else [
        osm.close_ring([pr(p) for p in e["geometry"]]) for e in els
        if (e["type"], e["id"]) in park_ids and e["type"] == "way" and not e.get("tags", {}).get("building")
        and len(e.get("geometry", [])) > 3 and e["geometry"][0] == e["geometry"][-1]]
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
        if mode == "park" and (e["type"], e["id"]) in park_ids:
            boundary += rings
            continue
        if mode == "building" and tags.get("building") and rings and "building:part" not in tags:
            h, mh, _ = osm.heights(tags)
            item = [{"ring": r, "holes": [x for x in inners if osm.inside(osm.centroid(x), r)], "h": h, "mh": mh, "name": tags.get("name")} for r in rings]
            mine = (e["type"], e["id"]) in park_ids or any(osm.inside(osm.centroid(rings[0]), g) for g in grounds)
            (own if mine else others).extend(item)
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
    return boundary, out, {"lat": round(lat0, 5), "lon": round(lon0, 5)}, named, own, others


def view_bearing(points):
    """Compass bearing to view the park from: 45 degrees off its long axis (so a long park runs corner to corner and
    fills the drawing), from the south side."""
    _, theta = axes(points)                                          # long axis, maths angle from east
    axis = (90 - math.degrees(theta)) % 360                          # as a compass bearing
    cands = [(axis + d) % 360 for d in (45, 135, 225, 315)]
    return round(min(cands, key=lambda v: abs(((v - 180) + 180) % 360 - 180)))


def bands(b, roof_tone):
    """A building cut into roof / main / ground bands: [(band, z0, z1, tone)]."""
    h0, h1 = b["mh"], b["h"] or DEFAULT_H
    if h1 - h0 < 1:
        return []
    out, lo, hi = [], h0, h1
    if h0 < 1 and h1 - h0 > 6:
        g = min(4.5, (h1 - h0) / 3)
        out.append(("ground", h0, h0 + g, "light")); lo = h0 + g
    r = max(1.0, min(3.0, (h1 - h0) * 0.2))
    if hi - r > lo + 0.5:
        out.append(("main", lo, hi - r, "light")); lo = hi - r
    out.append(("roof", lo, hi, roof_tone))
    return out


DEFAULT_H = 10.0  # metres, when OSM has no height or levels


def build(settings, data, park_ids, today=None):
    """(site dict, explorer settings dict, explorer parts, review notes) from the fetched OSM data and the features."""
    mode = "park" if settings.get("type") == "park" else "building"
    boundary, found, origin, named, own, others = shapes_from(data, park_ids, mode)
    if mode == "building":
        vpts = [p for b in own for p in b["ring"]]
        for lk in ("structures",):  # the place's own dam, bridge or pier also frames the site
            vpts += [p for it in found[lk] for p in (it.get("ring") or it.get("line") or [])]
        if not vpts:
            sys.exit(NO_MODEL)
        (cx_, cy_), _ = axes(vpts)
        vpts = [p for p in vpts if math.hypot(p[0] - cx_, p[1] - cy_) < 1500] or vpts  # ignore far-off namesakes
        xs, ys = [p[0] for p in vpts], [p[1] for p in vpts]
        width = max(max(xs) - min(xs), max(ys) - min(ys), 60)
        box = Box(vpts, max(40, width * 0.2))
        boundary = [[box.back((box.x0, box.y0)), box.back((box.x1, box.y0)), box.back((box.x1, box.y1)), box.back((box.x0, box.y1))]]
    allpts = [p for r in boundary for p in r]
    xs, ys = [p[0] for p in allpts], [p[1] for p in allpts]
    width = max(max(xs) - min(xs), max(ys) - min(ys))
    u, tol = (width / 300, width / 600) if mode == "park" else (max(1.0, width / 300), max(0.5, width / 1200))
    if mode == "park":
        box = Box(allpts, width / 40)
    in_park = (lambda pt: any(osm.inside(pt, r) for r in boundary)) if mode == "park" else box.inside  # noqa: E731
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
            elif lk == "water" or mode == "building":  # long shapes (a river, the sea, a dam): cut at the box
                r = box.ring(it["ring"])
                if len(r) >= 3:
                    clipped.append({**it, "ring": r, "holes": [h for h in it["holes"] if all(box.inside(p) for p in h)]})
            elif in_park(osm.centroid(it["ring"])):
                clipped.append(it)
        found[lk] = clipped
    named = [(a_, n, c) for a_, n, c in named if box.inside(c)]
    feats = settings["features"]
    roof_green = any(f.get("osm") == "roof" and any(w in (f["name"] + f.get("description", "")).lower() for w in ("green", "lawn", "garden", "park"))
                     for f in feats)
    # A feature can name the OSM buildings it is about ("osm_buildings": name starts, e.g. a campus's halls). Those
    # buildings become that feature's part, drawn whole; the place's other buildings are then drawn for context only.
    # Without osm_buildings, a feature on a place with several named buildings (a campus) gets the buildings it names:
    # those whose name starts with the feature's name ("UTown Residence" -> "UTown Residence North Tower"), or whose
    # full name (two words or more) appears in the feature's name or description ("... the Education Resource Centre").
    bnames = sorted({b["name"] for b in own if b.get("name")})
    def named_in(f):
        core, text = re.sub(r"\s*\(.*?\)", "", f["name"]).lower(), (f["name"] + " " + f.get("description", "")).lower()
        return tuple(n.lower() for n in bnames if n.lower().startswith(core) or (len(n.split()) > 1 and re.search(r"\b" + re.escape(n.lower()) + r"\b", text)))
    blocks = {}
    for i, f in enumerate(feats):
        if mode != "building" or f.get("kind") != "place":
            continue
        pats = tuple(n.lower() for n in f.get("osm_buildings", [])) or (named_in(f) if len(bnames) > 1 else ())
        if pats:
            blocks[f"bldg{i}"] = (f["name"], pats)
    block_items, own_bands = {}, {}
    for b in own:
        r = box.ring(b["ring"]) if mode == "building" else b["ring"]
        if len(r) < 3:
            continue
        key = next((k for k, (_, pats) in blocks.items() if (b.get("name") or "").lower().startswith(pats)), None)
        if key:
            block_items.setdefault(key, []).append({"ring": r, "holes": b["holes"], "z0": b["mh"] or 0.0, "z1": b["h"] or DEFAULT_H, "name": b["name"]})
            continue
        if blocks:
            others.append(b)
            continue
        for band, z0, z1, tone in bands(b, "green" if roof_green else "light"):
            own_bands.setdefault(band, []).append({"ring": r, "holes": b["holes"], "z0": z0, "z1": z1, "tone": tone})
    by_layer = {}
    for f in feats:
        if f.get("kind") == "place" and f.get("osm") and not f.get("osm_buildings"):
            by_layer.setdefault(f["osm"], []).append(f["name"])
    notes = []
    for k, (n, pats) in blocks.items():
        if block_items.get(k):
            by_layer[k] = [n]
        else:
            notes.append(f"No OpenStreetMap building named {', '.join(pats)}; {n} counted under the whole place")
    noun = "park" if mode == "park" else "place"
    for lk, names in list(by_layer.items()):
        if not (found.get(lk) or own_bands.get(lk) or block_items.get(lk)):
            notes.append(f"No OpenStreetMap shapes for layer {lk!r}; {', '.join(names)} counted under the whole {noun}")
            del by_layer[lk]
    # a building band no feature is about joins the nearest band one is about (or the ground, if none is)
    featured = [b for b in BANDS if b in own_bands and b in by_layer]
    merged = {}
    for b in list(own_bands):
        if b not in featured:
            to = min(featured, key=lambda f: abs(BANDS.index(f) - BANDS.index(b))) if featured else "access"
            merged.setdefault(to, []).append(b)
    rank = lambda k: list(blocks).index(k) - 20 if k in blocks else BANDS.index(k) - 10 if k in BANDS else LAYERS[k][3]  # noqa: E731
    order = sorted(set(by_layer) | set(featured), key=rank) + ["access"]

    rnd = lambda r: [[round(x, 1), round(y, 1)] for x, y in r]  # noqa: E731
    shapes = [{"part": "boundary", "min_height_m": 0.0, "height_m": round(0.5 * u, 2), "tone": "light",
               "ring": rnd(simplify(r + r[:1], tol)[:-1])} for r in boundary]
    parts = [{"key": "boundary", "label": "Park grounds" if mode == "park" else "Site",
              "description": "The park's outline from OpenStreetMap." if mode == "park" else "The ground around the place."}]
    for band, items in own_bands.items():
        top = max(items, key=lambda it: abs(osm.area(it["ring"])))
        for it in items:
            r = simplify(it["ring"] + it["ring"][:1], tol / 2)[:-1]
            if len(r) >= 3:
                shapes.append({"part": band, "min_height_m": round(it["z0"] + 0.5 * u, 2), "height_m": round(it["z1"] + 0.5 * u, 2),
                               "tone": it["tone"], "ring": rnd(r)})
        cx, cy = osm.centroid(top["ring"])
        parts.append({"key": band, "label": LABEL[band], "description": f"{LABEL[band]} of the place's building, from OpenStreetMap.",
                      "label_at": [round(cx, 1), round(cy, 1), round(top["z1"] + 0.5 * u, 2)]})
    for key, items in block_items.items():
        top = max(items, key=lambda it: it["z1"])
        for it in items:
            r = simplify(it["ring"] + it["ring"][:1], tol / 2)[:-1]
            if len(r) >= 3:
                shapes.append({"part": key, "min_height_m": round(it["z0"] + 0.5 * u, 2), "height_m": round(it["z1"] + 0.5 * u, 2),
                               "tone": "light", "ring": rnd(r)})
        cx, cy = osm.centroid(top["ring"])
        parts.append({"key": key, "label": blocks[key][0], "label_at": [round(cx, 1), round(cy, 1), round(top["z1"] + 0.5 * u, 2)],
                      "description": ", ".join(sorted({it["name"] for it in items})) + ", from OpenStreetMap."})
    if mode == "building":
        dc = osm.centroid(boundary[0])
        for b in others:
            c = osm.centroid(b["ring"])
            if box.inside(c):
                shapes.append({"part": "context", "min_height_m": 0.0, "height_m": round(b["h"] or DEFAULT_H, 1), "tone": "light",
                               "ring": rnd(simplify(b["ring"] + b["ring"][:1], tol)[:-1])})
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
        "attribution": ("Park outline and layers" if mode == "park" else "Buildings, heights and surroundings") +
                       " © OpenStreetMap contributors · drawn as a diagram" + (", heights not to scale" if mode == "park" else ""),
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
    short = lambda n: n if len(n) <= 26 else n.split(",")[0].split(" and ")[0]  # noqa: E731
    one = lambda pid: len(by_layer.get(pid, [])) == 1  # noqa: E731
    names = {pid: [by_layer[pid][0] if one(pid) else LABEL[pid], short(by_layer[pid][0]) if one(pid) else LABEL[pid]] for pid in order[:-1]}
    names["access"] = ["Location & access", "Location & access"]
    names["site"] = ["The whole park", "Whole park"] if mode == "park" else ["The whole place", "Whole place"]
    aspects = [n for n in site_feats if n != feats[0]["name"]]
    explorer = {
        "_note": "Written by pipeline/case_site_model.py from OpenStreetMap and the features. Read by case_draw_explorer.py. "
                 "Edit and re-run case_draw_explorer.py, or re-run case_site_model.py to start again.",
        "drawn_from": "osm",
        "short": settings["building"],
        "order": order,
        "model_parts": {**{pid: [pid] + merged.get(pid, []) for pid in order[:-1]},
                        "access": ["boundary"] + merged.get("access", []) + [lk for lk in found if lk not in by_layer and found[lk]]},
        "scale": round(480 / width, 2),
        "names": names,
        "offsets_m": {pid: round(v / S, 1) for pid, v in px.items()},
        "sides": {pid: "lr"[i % 2] for i, pid in enumerate(order)},
        "context_m": 0 if mode == "park" else round(width),
        "view": {"eps_deg": 55 if mode == "park" else 40},
        "labels": [[n, [round(c[0], 1), round(c[1], 1)]] for _, n, c in sorted(named, reverse=True)[:1]],
        "site_note": (f"Comments about the {noun} as a whole" + (", and about " + " and ".join(a.lower() for a in aspects) if aspects else "") +
                      ", are counted here, not under one part."),
        "foot": f"{settings['building']} case-study data · drawing made from OpenStreetMap (© OpenStreetMap contributors), a diagram not to scale.",
    }
    explorer_parts = {pid: by_layer.get(pid, []) for pid in order[:-1]}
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
    if not settings.get("features"):
        sys.exit("No features yet: run case_draft_features.py first")
    cache = RAW / f"case_{a.bid}_osm.json"
    if a.cached and cache.exists():
        saved = json.loads(cache.read_text(encoding="utf-8"))
    else:
        b = next(x for x in json.loads(CG.read_text(encoding="utf-8"))["buildings"] if x["id"] == a.bid)
        name = settings.get("osm_name") or b["name"]
        mode = "park" if settings.get("type") == "park" else "building"
        names = [name] if settings.get("osm_name") else name_variants(name)
        if mode == "park" and "-" in name:
            names += [name.replace("-", " "), name.split("-")[0] + " Park"]
        found, how = find_place(names, mode, place_point(a.bid))
        if not found:
            print(f"Nothing called {name!r} (or {', '.join(names[1:]) or 'a simpler name'}) in OpenStreetMap and nothing at its map "
                  f"position, so no drawing model (set \"osm_name\" in the settings to try another name)")
            sys.exit(NO_MODEL)
        print(f"Found {len(found)} OpenStreetMap feature(s) for {name} by {how}: " + ", ".join(f"{p['type']}/{p['id']}" for p in found))
        settings["_review"] = [r for r in settings.get("_review", []) if not r.startswith("Drawing found by")]
        if how != f"name “{b['name']}”":
            settings["_review"].append(f"Drawing found by {how}")
        saved = {"parks": [[p["type"], p["id"]] for p in found],
                 "data": fetch(found) if settings.get("type") == "park" else fetch_around(found)}
        cache.write_text(json.dumps(saved), encoding="utf-8")
    site, explorer, parts, notes = build(settings, saved["data"], {tuple(p) for p in saved["parks"]})
    (SITES / f"{a.bid}.json").write_text(json.dumps(site, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    settings["explorer"], settings["explorer_parts"] = explorer, parts
    settings.setdefault("feature_parts", {})
    settings["_review"] = [r for r in settings.get("_review", []) if not r.startswith("Drawing:")] + [f"Drawing: {n}" for n in notes]
    path.write_text(json.dumps(settings, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {lk: sum(1 for s in site["shapes"] if s["part"] == lk) for lk in [*BANDS, *LAYERS, "context"]}
    print(f"Wrote src/artifact/data/sites/{a.bid}.json: " + ", ".join(f"{k} {v}" for k, v in counts.items()) +
          f"; view from {site['view_from_deg']}°. Explorer parts: {', '.join(explorer['order'])}")
    for n in notes:
        print("  check:", n)


if __name__ == "__main__":
    main()
