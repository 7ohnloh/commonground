"""Illustrative 3D model for Touching Eden House (a private home).

No real footprint, address, location or neighbour is used, and none must be
added. Every dimension here is invented. The shapes only follow what the
publicly published award page says and shows:

  https://singaporearchitect.sg/awards/projects/touching-eden-house

  "a biophilic pavilion raised on stilts and wrapped in timber lattice", at the
  edge of the Botanic Gardens, composed around "borrowed scenery".

The page's photo shows a curved volume wrapped in tiers of dark timber slats
with planting spilling over its top edge, a planted terrace above it, and a
thin, wide roof with a timber underside floating over a set-back upper level.
The model keeps those traits and nothing more specific.

Run:  python3 pipeline/illustrative_house.py
Output: src/artifact/data/sites/touching-eden-house.json
"""

import json
import math
import random
from datetime import date
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "artifact" / "data" / "sites" / "touching-eden-house.json"

rng = random.Random(7)  # fixed seed: the same model every run
shapes = []


def add(part, ring, top, bottom=0.0, tone=None):
    s = {"part": part, "height_m": round(top, 2), "min_height_m": round(bottom, 2), "height_source": "default",
         "ring": [[round(x, 2), round(y, 2)] for x, y in ring]}
    if tone:
        s["tone"] = tone
    shapes.append(s)
    return s


def rounded(x0, y0, x1, y1, r, steps=7):
    """Rectangle with rounded corners, counter-clockwise."""
    pts = []
    for cx, cy, start in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(steps + 1):
            t = math.radians(start + 90 * i / steps)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def blob(cx, cy, rx, ry, n=12, wobble=0.14, power=2.0):
    """Soft irregular outline (a superellipse with a little noise)."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        k = 1 + rng.uniform(-wobble, wobble)
        pts.append((cx + rx * k * math.copysign(abs(c) ** (2 / power), c),
                    cy + ry * k * math.copysign(abs(s) ** (2 / power), s)))
    return pts


def disc(cx, cy, r, n=10):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def walk(ring, spacing, shift=0.0):
    """Points along a closed ring every `spacing` metres, with the direction of travel."""
    edges = list(zip(ring, ring[1:] + ring[:1]))
    total = sum(math.dist(a, b) for a, b in edges)
    count = round(total / spacing)
    step = total / count
    out, target, done = [], shift * step, 0.0
    for a, b in edges:
        length = math.dist(a, b)
        while target < done + length and len(out) < count:
            f = (target - done) / length
            out.append(((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f),
                        ((b[0] - a[0]) / length, (b[1] - a[1]) / length)))
            target += step
        done += length
    return out


def tree(part, x, y, height, spread, tones=("green-dark", "green", "green")):
    """A trunk and a canopy of three stacked soft discs."""
    crown = height * 0.52
    add(part, disc(x, y, 0.35, 6), height - crown + 0.5, 0.3, tone="timber-dark")
    base = height - crown
    for (lo, hi, k), tone in zip(((0, 0.38, 0.78), (0.38, 0.76, 1.0), (0.76, 1.0, 0.62)), tones):
        add(part, blob(x + rng.uniform(-0.4, 0.4), y + rng.uniform(-0.4, 0.4), spread * k, spread * k, n=11),
            base + crown * hi, base + crown * lo, tone=tone)


# Invented heights (metres)
GROUND = 0.3
FLOOR = 3.5        # underside of the raised pavilion
BODY_TOP = 9.3     # top of the lattice-wrapped volume
TERRACE = 9.7
UPPER_TOP = 12.6
ROOF_TOP = 13.5

BODY = rounded(-13, -5.5, 13, 5.5, 4.6)

# ---------- garden: lawn, low planting, a few small trees ----------

add("garden", blob(0.5, -3.5, 21.5, 13.5, n=28, wobble=0.05, power=2.8), GROUND, tone="lawn")
for x, y, rx, ry, h in ((-15, -10.5, 3.4, 2.0, 1.2), (-8, -13.5, 2.8, 1.5, 0.8), (13.5, -11.5, 3.8, 2.0, 1.3),
                        (18.5, -3, 1.8, 3.2, 1.0), (-18, -1, 1.8, 3.4, 1.1), (5.5, -14, 2.6, 1.3, 0.7)):
    add("garden", blob(x, y, rx, ry, n=10), GROUND + h, GROUND, tone="green")
tree("garden", -18, -7.5, 6.5, 2.6)
tree("garden", 18.5, -8.5, 5.5, 2.3)
# stepping stones from the garden to the space under the house
for i in range(6):
    add("garden", disc(-2.5 + i * 0.45, -13.5 + i * 1.45, 0.55, 7), GROUND + 0.12, GROUND, tone="light")

# ---------- stilts and the open ground level ----------

for x in (-10.5, -6.3, -2.1, 2.1, 6.3, 10.5):
    for y in (-3.6, 3.6):
        add("stilts", disc(x, y, 0.28, 10), FLOOR, GROUND)
add("stilts", rounded(-12.4, -4.9, 12.4, 4.9, 4.0), GROUND + 0.15, GROUND, tone="light")  # paved floor under the house
add("stilts", rounded(4.5, -1.6, 9.5, 1.6, 0.6, 3), FLOOR, GROUND + 0.15, tone="glass")   # small entry and stair core

# ---------- raised pavilion: the living spaces ----------

add("pavilion", BODY, FLOOR + 0.4, FLOOR, tone="light")                                       # floor slab
add("pavilion", rounded(-12.5, -5.0, 12.5, 5.0, 4.1), BODY_TOP, FLOOR + 0.4, tone="glass")   # rooms behind the lattice
add("pavilion", rounded(-7.5, -3.6, 10.5, 3.6, 3.0), UPPER_TOP, TERRACE, tone="glass")       # set-back upper level

# ---------- timber lattice: tiers of staggered vertical slats ----------

TIERS = 4
tier_h = (BODY_TOP - FLOOR - 0.4) / TIERS
screen = rounded(-13.3, -5.8, 13.3, 5.8, 4.9, 9)
for t in range(TIERS):
    z0 = FLOOR + 0.4 + t * tier_h
    for (px, py), (ux, uy) in walk(screen, 1.05, shift=0.5 * (t % 2)):
        nx, ny = uy, -ux  # outward normal of a counter-clockwise ring
        half = 0.3
        add("lattice", [(px - ux * half, py - uy * half), (px + ux * half, py + uy * half),
                        (px + ux * half + nx * 0.2, py + uy * half + ny * 0.2),
                        (px - ux * half + nx * 0.2, py - uy * half + ny * 0.2)],
            z0 + tier_h - 0.12, z0 + 0.12, tone="timber-dark" if (t + rng.randint(0, 2)) % 3 else "timber")
for t in range(TIERS + 1):  # rails between the tiers
    z0 = FLOOR + 0.4 + t * tier_h
    rail = add("lattice", rounded(-13.45, -5.95, 13.45, 5.95, 5.05, 9), z0 + 0.12, z0 - 0.12, tone="timber-dark")
    rail["holes"] = [rounded(-13.2, -5.7, 13.2, 5.7, 4.8, 9)]

# ---------- planted terrace on top of the lattice volume ----------

add("terrace", BODY, TERRACE, BODY_TOP, tone="light")
for x, y, rx, ry, h in ((-10.2, 0, 2.0, 3.6, 1.5), (-5.5, -4.3, 3.4, 0.9, 1.1), (1.5, -4.5, 3.0, 0.8, 0.8),
                        (8.0, -4.4, 3.2, 0.9, 1.2), (11.6, -1.0, 1.0, 2.6, 0.9), (-4.5, 4.4, 4.0, 0.8, 1.0),
                        (5.0, 4.5, 4.5, 0.8, 0.9)):
    add("terrace", blob(x, y, rx, ry, n=10, wobble=0.1), TERRACE + h, TERRACE, tone="green")
add("terrace", blob(-10.6, 0.4, 1.3, 1.6, n=9), TERRACE + 3.0, TERRACE + 1.5, tone="green-dark")  # a taller shrub
# planting trailing down over the lattice
for (px, py), (ux, uy) in walk(screen, 4.7, shift=0.3)[::2]:
    nx, ny = uy, -ux
    w, drop = rng.uniform(0.5, 1.0), rng.uniform(1.4, 3.6)
    add("terrace", [(px - ux * w + nx * 0.2, py - uy * w + ny * 0.2), (px + ux * w + nx * 0.2, py + uy * w + ny * 0.2),
                    (px + ux * w + nx * 0.42, py + uy * w + ny * 0.42), (px - ux * w + nx * 0.42, py - uy * w + ny * 0.42)],
        BODY_TOP + 0.3, BODY_TOP - drop, tone="green")

# ---------- roof: a thin, wide plane with a timber underside ----------

for x in (-6.5, 0, 6.5, 12):
    for y in (-4.6, 4.6):
        add("roof", disc(x, y, 0.14, 6), UPPER_TOP + 0.3, TERRACE)  # slim posts
add("roof", blob(3.2, 0.3, 13.6, 6.9, n=40, wobble=0, power=2.7), UPPER_TOP + 0.55, UPPER_TOP + 0.3, tone="timber")
add("roof", blob(3.2, 0.3, 14.2, 7.5, n=40, wobble=0, power=2.7), ROOF_TOP, UPPER_TOP + 0.55, tone="light")

# ---------- Botanic Gardens edge: generic tall tree masses behind the garden ----------

add("gardens-edge", blob(0.5, 15.5, 23, 5.2, n=24, wobble=0.06, power=3), GROUND + 0.5, tone="green")
for x, y, h, r in ((-19, 14.5, 13, 4.0), (-12.5, 17, 17.5, 4.8), (-5.5, 14.5, 14.5, 4.2), (1, 17.2, 19, 5.2),
                   (8, 14.5, 15, 4.4), (14.5, 17, 18, 4.8), (20.5, 14.5, 13.5, 4.0)):
    tree("gardens-edge", x, y, h, r, tones=("green-dark", "green-dark", "green"))

site = {
    "id": "touching-eden-house",
    "name": "Touching Eden House",
    "private": True,
    "illustrative": True,
    "attribution": "Illustrative model · private residence, not the real building or location",
    "fetched": date.today().isoformat(),
    "view_from_deg": 205,
    "view_elev_deg": 17,
    "parts": [
        {"key": "pavilion", "label": "Living spaces",
         "description": "The house itself: living spaces lifted off the ground as a pavilion, looking out to the greenery around it.",
         "label_at": [6, -3.6, 11.3]},
        {"key": "lattice", "label": "Timber lattice",
         "description": "The timber lattice that wraps the pavilion, filtering light and views.",
         "label_at": [6, -6.2, 6.4]},
        {"key": "stilts", "label": "Stilts and open ground",
         "description": "The stilts that raise the pavilion, leaving the ground level open beneath the house.",
         "label_at": [-7, -6.5, 1.2]},
        {"key": "terrace", "label": "Planted terrace",
         "description": "Planting on top of the lattice-wrapped volume, spilling over its edge.",
         "label_at": [-11.5, -2, 12.6]},
        {"key": "roof", "label": "Roof",
         "description": "A thin, wide roof with a timber underside, floating over the upper level.",
         "label_at": [9, 0.3, 15.0]},
        {"key": "garden", "label": "Garden",
         "description": "The house's own garden, composed so that it merges with the landscape beyond.",
         "label_at": [12, -14.5, 1.2]},
        {"key": "gardens-edge", "label": "Botanic Gardens edge",
         "description": "The Gardens' greenery behind the house: 'borrowed scenery' that becomes part of the house's own view. "
                        "Shown as generic tree shapes.",
         "label_at": [1, 17.2, 20.6]},
    ],
    "shapes": shapes,
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(site, separators=(",", ":")))
print(f"Saved {OUT} ({len(shapes)} shapes)")
