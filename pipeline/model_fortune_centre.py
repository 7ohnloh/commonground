"""Hand-made massing model for Fortune Centre (190 Middle Road).

OpenStreetMap only has two outlines for this building: the podium footprint
(way/46529046, building:levels=8) and the tower above it (way/320473514, a
building:part from level 8 to level 20). Both are embedded below, so the model
stays aligned to the map. Everything else (floor bands, sun-shading ledges,
open podium decks, the corner entrance frame) is modelled by hand from photos:

  https://commons.wikimedia.org/wiki/File:Fortune_Centre.JPG
  https://commons.wikimedia.org/wiki/File:Fortune_Centre_2.JPG
  https://commons.wikimedia.org/wiki/File:Fortune_Centre_3.JPG

Heights are estimates: 3.5 m per storey (the same rule as fetch_osm.py), so the
podium tops out at 28 m and the tower at 70 m.

The neighbouring buildings are reused from the existing site file, which
pipeline/fetch_osm.py wrote (run `python3 pipeline/fetch_osm.py fortune-centre`
first if the file is missing).

Run:  python3 pipeline/model_fortune_centre.py
Output: src/artifact/data/sites/fortune-centre.json
"""

import json
import math
from datetime import date
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "artifact" / "data" / "sites" / "fortune-centre.json"

ORIGIN = {"lat": 1.3003, "lon": 103.8522}

# OSM way/46529046 (podium outline), metres east / north of ORIGIN
FOOTPRINT = [[-13.6, 52.4], [-9.7, 53.0], [52.9, -1.1], [33.3, -23.4], [26.0, -31.8], [23.1, -32.1],
             [19.7, -32.5], [4.3, -19.5], [-32.5, 11.8], [-34.2, 26.7], [-31.2, 30.4]]
# OSM way/320473514 (tower outline, building:min_level=8, building:levels=20)
TOWER = [[-0.8, -6.6], [-1.2, -1.4], [18.4, 22.2], [24.1, 22.4], [45.8, 4.4], [46.5, -0.5], [27.5, -24.3], [21.6, -24.5]]
OWN_WAYS = {"way/46529046", "way/320473514"}

STOREY = 3.5
SHOPS_TOP = 3 * STOREY    # food and retail on the first three storeys
PODIUM_TOP = 8 * STOREY   # OSM building:levels=8
TOWER_TOP = 20 * STOREY   # OSM building:levels=20
CROWN = 4.0               # plain parapet band at the top of the tower


# ---------- geometry helpers ----------

def area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2


def offset(ring, d):
    """Grow (d > 0) or shrink (d < 0) a convex-ish ring by d metres (mitred corners)."""
    sign = 1 if area(ring) > 0 else -1
    n = len(ring)
    out = []
    for i in range(n):
        (px, py), (cx, cy), (nx, ny) = ring[i - 1], ring[i], ring[(i + 1) % n]
        # outward unit normals of the two edges meeting at this corner
        normals = []
        for (ax, ay), (bx, by) in (((px, py), (cx, cy)), ((cx, cy), (nx, ny))):
            length = math.hypot(bx - ax, by - ay)
            normals.append((sign * (by - ay) / length, -sign * (bx - ax) / length))
        mx, my = normals[0][0] + normals[1][0], normals[0][1] + normals[1][1]
        scale = d / (1 + normals[0][0] * normals[1][0] + normals[0][1] * normals[1][1])
        out.append([round(cx + mx * scale, 2), round(cy + my * scale, 2)])
    return out


def local(origin, u, n, pts):
    """Map (along, outward) coordinates on a facade to site coordinates."""
    return [[round(origin[0] + a * u[0] + b * n[0], 2), round(origin[1] + a * u[1] + b * n[1], 2)] for a, b in pts]


def box(a0, a1, b0, b1):
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


def facade(p, q):
    """Origin (midpoint), unit vector along, outward unit normal and length of edge p -> q."""
    length = math.hypot(q[0] - p[0], q[1] - p[1])
    u = ((q[0] - p[0]) / length, (q[1] - p[1]) / length)
    n = (u[1], -u[0])
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    if n[0] * mid[0] + n[1] * mid[1] < n[0] * CENTRE[0] + n[1] * CENTRE[1]:
        n = (-n[0], -n[1])
    return mid, u, n, length


CENTRE = (sum(p[0] for p in FOOTPRINT) / len(FOOTPRINT), sum(p[1] for p in FOOTPRINT) / len(FOOTPRINT))

shapes = []


def add(part, ring, top, bottom=0.0, tone=None, source="default"):
    s = {"part": part, "height_m": round(top, 2), "min_height_m": round(bottom, 2), "height_source": source,
         "ring": [[round(x, 2), round(y, 2)] for x, y in ring]}
    if tone:
        s["tone"] = tone
    shapes.append(s)


# ---------- street level: covered walkway, columns, shopfronts ----------

GROUND_TOP = 4.2
add("frontage", FOOTPRINT, 0.25, tone="light")  # walkway paving, out to the building line
add("shops", offset(FOOTPRINT, -3.0), GROUND_TOP, 0.25, tone="glass")  # shopfronts set back behind the columns

# Columns along the two street fronts: Middle Road (south-west) and Waterloo Street (south-east)
MIDDLE_ROAD = (FOOTPRINT[6], FOOTPRINT[8])
WATERLOO_ST = (FOOTPRINT[4], FOOTPRINT[2])
for p, q in (MIDDLE_ROAD, WATERLOO_ST):
    mid, u, n, length = facade(p, q)
    count = int(length // 6.5)
    for i in range(count + 1):
        a = -length / 2 + 1.2 + i * (length - 2.4) / count
        add("frontage", local(mid, u, n, box(a - 0.45, a + 0.45, -1.2, -0.3)), GROUND_TOP, 0.25)
    # fascia band over the walkway
    add("frontage", local(mid, u, n, box(-length / 2, length / 2, -0.5, 0.25)), GROUND_TOP + 0.9, GROUND_TOP, tone="light")

# ---------- shop and food floors above the street (storeys 2 and 3) ----------

add("shops", FOOTPRINT, 7.3, GROUND_TOP)
add("shops", offset(FOOTPRINT, -0.35), 7.7, 7.3, tone="dark")  # shadow line between the floors
add("shops", FOOTPRINT, SHOPS_TOP, 7.7)

# ---------- open-sided podium decks (storeys 4 to 8) ----------

z = SHOPS_TOP
while z < PODIUM_TOP - 0.1:
    add("decks", offset(FOOTPRINT, -1.3), z + 2.0, z, tone="dark")      # open side, in shadow
    add("decks", FOOTPRINT, z + STOREY, z + 2.0, source="levels")       # deck edge and parapet
    z += STOREY
# podium roof: a low parapet with the roof deck inside it
add("decks", FOOTPRINT, PODIUM_TOP + 1.0, PODIUM_TOP, source="levels")
shapes[-1]["holes"] = [offset(FOOTPRINT, -0.6)]

# ---------- office tower: window bands under deep concrete ledges ----------

FLOORS = 12
floor_h = (TOWER_TOP - CROWN - PODIUM_TOP) / FLOORS
ledge = offset(TOWER, 1.0)
add("tower", offset(TOWER, 0.4), PODIUM_TOP + 0.9, PODIUM_TOP)  # plain band where the tower meets the podium
for i in range(FLOORS):
    z0 = PODIUM_TOP + i * floor_h
    if i:
        add("tower", ledge, z0 + 0.9, z0, tone="light", source="levels")       # projecting ledge
    add("tower", TOWER, z0 + floor_h, z0 + 0.9, tone="glass", source="levels")  # recessed windows

# ---------- crown: plain parapet that carries the building's name ----------

add("crown", ledge, TOWER_TOP, TOWER_TOP - CROWN, tone="light", source="levels")
add("crown", offset(TOWER, -6.0), TOWER_TOP + 2.2, TOWER_TOP)  # rooftop plant room

# ---------- corner entrance at Middle Road / Waterloo Street ----------

mid, u, n, length = facade(FOOTPRINT[6], FOOTPRINT[4])
E = "entrance"
FRAME_TOP = PODIUM_TOP + 3.0
# pale splayed wall behind the frame, rising just past the podium roof
add(E, local(mid, u, n, [(-5.2, -0.6), (5.2, -0.6), (3.4, -3.6), (-3.4, -3.6)]), PODIUM_TOP + 2.0, 5.2, tone="light")
# tall frame: two posts and a lintel
for a in (-6.0, 6.0):
    add(E, local(mid, u, n, box(a - 0.4, a + 0.4, 0.2, 1.0)), FRAME_TOP, 0.25, tone="blue")
add(E, local(mid, u, n, box(-6.4, 6.4, 0.2, 1.0)), FRAME_TOP, FRAME_TOP - 0.9, tone="blue")
# name sign bar and the globe behind it
add(E, local(mid, u, n, box(-6.0, 6.0, 0.35, 0.85)), 15.2, 13.8, tone="blue")
GLOBE_R, GLOBE_Z = 2.6, 13.2
for k in range(6):
    h0 = -GLOBE_R + k * GLOBE_R / 3
    r = math.sqrt(max(GLOBE_R ** 2 - (h0 + GLOBE_R / 6) ** 2, 0))
    disc = [(r * math.cos(t * math.pi / 6), -0.2 + 0.55 * r * math.sin(t * math.pi / 6)) for t in range(12)]
    add(E, local(mid, u, n, disc), GLOBE_Z + h0 + GLOBE_R / 3, GLOBE_Z + h0, tone="blue")
# canopy over the doors and a lower frame around them
add(E, local(mid, u, n, [(-4.6, -0.4), (4.6, -0.4), (3.6, 3.4), (-3.6, 3.4)]), 5.6, 4.9, tone="red")
for a in (-4.4, 4.4):
    add(E, local(mid, u, n, box(a - 0.3, a + 0.3, 2.6, 3.2)), 4.9, 0.25, tone="blue")


# ---------- neighbours: reuse the OSM context already fetched ----------

if not OUT.exists():
    raise SystemExit(f"{OUT} is missing. Run: python3 pipeline/fetch_osm.py fortune-centre")
previous = json.loads(OUT.read_text())
context = [s for s in previous["shapes"] if s["part"] == "context" and s.get("osm") not in OWN_WAYS]

site = {
    "id": "fortune-centre",
    "name": "Fortune Centre",
    "private": False,
    "attribution": "Footprint, tower outline and neighbours © OpenStreetMap contributors · massing detail modelled by hand from photos",
    "license": "ODbL 1.0, https://www.openstreetmap.org/copyright",
    "fetched": previous.get("fetched", date.today().isoformat()),
    "modelled": date.today().isoformat(),
    "origin": ORIGIN,
    "view_from_deg": 188,
    "parts": [
        {"key": "tower", "label": "Office tower",
         "description": "The office floors rising from the podium. The tower has chamfered corners, and each floor's "
                        "band of windows sits under a deep concrete ledge.",
         "label_at": [10, 6, 50]},
        {"key": "crown", "label": "Tower crown",
         "description": "The plain band at the top of the tower, which carries the building's name.",
         "label_at": [22, -1, 77]},
        {"key": "decks", "label": "Podium decks",
         "description": "The open-sided upper levels of the podium, between the shop floors and the tower.",
         "label_at": [-22, 30, 32]},
        {"key": "shops", "label": "Shop and food floors",
         "description": "The first three storeys: small shops and eateries. This is the part the building is known "
                        "for, with its vegetarian food stalls and religious goods shops.",
         "label_at": [2, -19, 8.5]},
        {"key": "frontage", "label": "Middle Road frontage",
         "description": "Street level along Middle Road and round the corner into Waterloo Street, where the shopfronts "
                        "meet the pavement.",
         "label_at": [-38, 12, 0]},
        {"key": "entrance", "label": "Corner entrance",
         "description": "The entrance at the corner of Middle Road and Waterloo Street, directly below the tower. "
                        "Photos show it marked by a tall blue frame, the building's name and a dark globe.",
         "label_at": [31, -37, 24]},
    ],
    "shapes": shapes + context,
}

OUT.write_text(json.dumps(site, indent=1))
print(f"Saved {OUT} ({len(shapes)} own shapes, {len(context)} neighbours)")
