"""Draw the building-explorer axonometric for a case study from its 3D model (any building, not only MBS).

pipeline/mbs_draw_explorer.py draws Marina Bay Sands by hand. This script makes the same kind of drawing,
in the same projection and line style (the CSS classes are shared), straight from the massing model the
3D viewer uses: src/artifact/data/sites/<building_id>.json. Each shape there is a footprint ring extruded
between two heights and tagged with a model part ("tower", "shops", ...). The case-study settings say which
model parts make up each explorer part, so the drawing splits into the parts people talk about.

Settings (pipeline/case_studies/<slug>.json), block "explorer":
  order        explorer parts from the top of the drawing to the bottom (the last one is the ground layer)
  model_parts  explorer part -> model part keys in the site file ("access" may be [] for the ground layer)
  names        explorer part -> [long name, short name]; "site" is the whole building (the first scroll step)
  offsets_m    explorer part -> how far it moves (metres, + down) when the drawing is pulled apart
  roads        [{name, edge:[[x,y],[x,y]], offset, width, extend:[before, after]}] drawn on the ground layer
  site_note    sentence under the "whole building" callout
  context_m    neighbours within this many metres of the building are drawn for context (default 90)
Explorer parts also need entries in "explorer_parts" (features per part), which case_export_sheet.py
turns into findings.json "parts"; the page reads each part's numbers from there.

Output: <out_dir>/explorer.json (the SVG plus the screen box, callout anchor, offset and colour of each part),
which the explorer in app.js loads for every case study except MBS.

Run:  python3 pipeline/case_draw_explorer.py fortune-centre
"""
import json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Same view as mbs_draw_explorer.py: viewer front-left and above, 14 degrees round, 25 degrees up.
PSI, EPS = math.radians(14), math.radians(25)
R = (math.cos(PSI), math.sin(PSI), 0.0)
V = (-math.sin(PSI) * math.cos(EPS), math.cos(PSI) * math.cos(EPS), math.sin(EPS))  # towards the viewer
U = (math.sin(EPS) * math.sin(PSI), -math.sin(EPS) * math.cos(PSI), math.cos(EPS))
COLOURS = ["#2F8FB0", "#D98E1E", "#D9667F", "#3E9B6E", "#8C9A2B", "#7A6FB0"]  # MBS explorer colours, in order
TONE = {None: "w", "light": "w", "glass": "k-gl", "dark": "k-dk", "blue": "k-bl", "red": "k-re", "green": "k-gr",
        "water": "k-wa", "play": "k-pl", "path": "k-pa", "stream": "k-st"}  # path and stream: line shapes (case_site_model.py)

dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
f1 = lambda v: f"{v:.1f}".replace("-0.0", "0.0")


class View:
    """Turns site metres (x east, y north, z up) into drawing units, turned so the model's view_from_deg
    bearing becomes the MBS drawing's front-left viewpoint."""
    def __init__(self, bearing, scale, eps=None):
        h = math.atan2(math.cos(math.radians(bearing)), math.sin(math.radians(bearing)))  # towards viewer, site frame
        t = math.atan2(math.cos(PSI), -math.sin(PSI))                                      # same, drawing frame
        self.c, self.s, self.S = math.cos(t - h), math.sin(t - h), scale
        self.R, self.V, self.U = R, V, U
        if eps is not None:  # a steeper view (parks: settings "view": {"eps_deg": 55}); buildings keep the MBS angle
            e = math.radians(eps)
            self.V = (-math.sin(PSI) * math.cos(e), math.cos(PSI) * math.cos(e), math.sin(e))
            self.U = (math.sin(e) * math.sin(PSI), -math.sin(e) * math.cos(PSI), math.cos(e))

    def rot(self, p):
        return (p[0] * self.c - p[1] * self.s, p[0] * self.s + p[1] * self.c, p[2])

    def P(self, p):
        q = self.rot(p)
        return (self.S * dot(q, self.R), -self.S * dot(q, self.U))

    def depth(self, p):
        return dot(self.rot(p), self.V)

    def pts(self, poly):
        return " ".join(f"{f1(x)},{f1(y)}" for x, y in (self.P(p) for p in poly))

    def line(self, p, q, cls):
        (x1, y1), (x2, y2) = self.P(p), self.P(q)
        return f'<line class="{cls}" x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>'


def area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2


class Prism:
    """One model shape: a ring extruded from z0 to z1. Drawn as its visible sides (far ones first) and top."""
    def __init__(self, vw, ring, z0, z1, cls, holes=(), mullions=0.0):
        self.vw, self.ring, self.z0, self.z1, self.cls, self.holes, self.mull = vw, ring, z0, z1, cls, holes, mullions
        rp = [vw.rot((x, y, 0)) for x, y in ring]
        self.lo = (min(p[0] for p in rp), min(p[1] for p in rp), z0)
        self.hi = (max(p[0] for p in rp), max(p[1] for p in rp), z1)
        cx, cy = sum(x for x, _ in ring) / len(ring), sum(y for _, y in ring) / len(ring)
        self.c = (cx, cy, (z0 + z1) / 2)
        sp = [vw.P((x, y, z)) for x, y in ring for z in (z0, z1)]
        self.sb = (min(x for x, _ in sp), min(y for _, y in sp), max(x for x, _ in sp), max(y for _, y in sp))

    def out(self):
        vw, ring, z0, z1 = self.vw, self.ring, self.z0, self.z1
        ccw = area(ring) > 0
        sides = []
        for i in range(len(ring)):
            (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]
            n = (by - ay, -(bx - ax), 0) if ccw else (-(by - ay), bx - ax, 0)   # outward normal
            if vw.depth(n) - vw.depth((0, 0, 0)) <= 1e-6 or z1 - z0 < .05: continue
            face = [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)]
            s = f'<polygon class="{self.cls}" points="{vw.pts(face)}"/>'
            L = math.hypot(bx - ax, by - ay)
            if self.mull and L > self.mull * 1.5:                                 # window mullions on glass bands
                k = int(L // self.mull)
                s += "".join(vw.line((ax + (bx - ax) * j / k, ay + (by - ay) * j / k, z0),
                                     (ax + (bx - ax) * j / k, ay + (by - ay) * j / k, z1), "d") for j in range(1, k))
            sides.append((vw.depth(((ax + bx) / 2, (ay + by) / 2, z0)), s))
        top = [(x, y, z1) for x, y in ring]
        if self.holes:
            d = "M" + " L".join(vw.pts([(x, y, z1)]) for x, y in ring) + " Z"
            for h in self.holes:
                d += " M" + " L".join(vw.pts([(x, y, z1)]) for x, y in h) + " Z"
            topsvg = f'<path class="{self.cls}" fill-rule="evenodd" d="{d}"/>'
        else:
            topsvg = f'<polygon class="{self.cls}" points="{vw.pts(top)}"/>'
        return "".join(s for _, s in sorted(sides, key=lambda t: t[0])) + topsvg


class Line:
    """A line shape ("line": [[x, y], ...] at one height): a park path or stream, drawn as a polyline."""
    def __init__(self, vw, pts, z, cls):
        self.vw, self.pts, self.z0, self.z1, self.cls = vw, pts, z, z, cls
        rp = [vw.rot((x, y, 0)) for x, y in pts]
        self.lo = (min(p[0] for p in rp), min(p[1] for p in rp), z)
        self.hi = (max(p[0] for p in rp), max(p[1] for p in rp), z)
        self.c = (sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts), z)
        sp = [vw.P((x, y, z)) for x, y in pts]
        self.sb = (min(x for x, _ in sp), min(y for _, y in sp), max(x for x, _ in sp), max(y for _, y in sp))

    def out(self):
        return f'<polyline class="{self.cls}" points="{self.vw.pts([(x, y, self.z0) for x, y in self.pts])}"/>'


def front(a, b):
    """True if a is drawn after (in front of) b; None if no separating axis (as in mbs_draw_explorer.py)."""
    e = .01
    if a.hi[0] <= b.lo[0] + e: return True
    if b.hi[0] <= a.lo[0] + e: return False
    if a.lo[1] >= b.hi[1] - e: return True
    if b.lo[1] >= a.hi[1] - e: return False
    if a.lo[2] >= b.hi[2] - e: return True
    if b.lo[2] >= a.hi[2] - e: return False
    return None


def order(pieces, vw):
    n = len(pieces); after = {i: set() for i in range(n)}
    ov = lambda a, b: not (a.sb[2] < b.sb[0] or b.sb[2] < a.sb[0] or a.sb[3] < b.sb[1] or b.sb[3] < a.sb[1])
    for i in range(n):
        for j in range(i + 1, n):
            a, b = pieces[i], pieces[j]
            if not ov(a, b): continue
            r = front(a, b)
            if r is None: r = (a.z0, vw.depth(a.c)) > (b.z0, vw.depth(b.c))
            (after[i] if r else after[j]).add(j if r else i)
    done, res = set(), []
    left = sorted(range(n), key=lambda i: (pieces[i].z0, vw.depth(pieces[i].c)))
    while left:
        for i in left:
            if after[i] <= done: break
        else:
            i = left[0]
        res.append(pieces[i]); done.add(i); left.remove(i)
    return res


def sbox(boxes):
    return [round(min(b[0] for b in boxes), 1), round(min(b[1] for b in boxes), 1),
            round(max(b[2] for b in boxes), 1), round(max(b[3] for b in boxes), 1)]


def road_ring(r):
    (ax, ay), (bx, by) = r["edge"]
    L = math.hypot(bx - ax, by - ay); u = ((bx - ax) / L, (by - ay) / L)
    n = (u[1], -u[0])
    if r.get("side", 1) < 0: n = (-n[0], -n[1])
    e0, e1 = r.get("extend", [30, 30])
    o, w = r["offset"], r["width"]
    p0 = (ax - u[0] * e0, ay - u[1] * e0); p1 = (bx + u[0] * e1, by + u[1] * e1)
    ring = [(p0[0] + n[0] * (o - w / 2), p0[1] + n[1] * (o - w / 2)), (p1[0] + n[0] * (o - w / 2), p1[1] + n[1] * (o - w / 2)),
            (p1[0] + n[0] * (o + w / 2), p1[1] + n[1] * (o + w / 2)), (p0[0] + n[0] * (o + w / 2), p0[1] + n[1] * (o + w / 2))]
    centre = [(p0[0] + n[0] * o, p0[1] + n[1] * o), (p1[0] + n[0] * o, p1[1] + n[1] * o)]
    return ring, centre


def draw(slug, settings, site):
    ex = settings["explorer"]
    order_ids = ex["order"]
    own = [s for s in site["shapes"] if s["part"] != "context"]
    xs = [p[0] for s in own for p in s.get("ring") or s["line"]]; ys = [p[1] for s in own for p in s.get("ring") or s["line"]]
    ctr = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    width = max(max(xs) - min(xs), max(ys) - min(ys))
    vw = View(site.get("view_from_deg", 200), ex.get("scale", round(480 / width, 2)), ex.get("view", {}).get("eps_deg"))
    S = vw.S

    part_of = {k: pid for pid, keys in ex["model_parts"].items() for k in keys}
    pieces = {pid: [] for pid in order_ids}
    for s in own:
        pid = part_of.get(s["part"])
        if pid is None: continue
        cls = TONE.get(s.get("tone"), "w")
        if "line" in s:
            pieces[pid].append(Line(vw, [tuple(p) for p in s["line"]], s["height_m"], cls)); continue
        pieces[pid].append(Prism(vw, [tuple(p) for p in s["ring"]], s["min_height_m"], s["height_m"], cls,
                                 holes=s.get("holes", ()), mullions=2.4 if s.get("tone") == "glass" else 0))

    # Ground layer: roads with centre lines, the building's footprint and the neighbours' footprints, place names
    ground = order_ids[-1]
    gsvg, gbox, labels = [], [], []
    for r in ex.get("roads", []):
        ring, centre = road_ring(r)
        poly = [(x, y, 0) for x, y in ring]
        gsvg.append(f'<polygon class="k-rd" points="{vw.pts(poly)}"/>')
        gsvg.append(vw.line((*centre[0], 0), (*centre[1], 0), "k-cl"))
        gbox += [vw.P(p) for p in poly]
        mx, my = r.get("label_at", [(centre[0][0] + centre[1][0]) / 2, (centre[0][1] + centre[1][1]) / 2])
        x, y = vw.P((mx, my, 0))
        labels.append(f'<text class="k-lb" x="{f1(x)}" y="{f1(y + 4)}" text-anchor="middle">{r["name"]}</text>')
    near = ex.get("context_m", 90)
    ctx = [s for s in site["shapes"] if s["part"] == "context"
           and math.hypot(sum(p[0] for p in s["ring"]) / len(s["ring"]) - ctr[0], sum(p[1] for p in s["ring"]) / len(s["ring"]) - ctr[1]) < near]
    base = [s["ring"] for s in own if "ring" in s and s["min_height_m"] <= .3 and s["height_m"] > 3][:1]
    fps = "".join(f'<polygon points="{vw.pts([(x, y, 0) for x, y in q])}"/>' for q in [s["ring"] for s in ctx] + base)
    gsvg.append(f'<g class="k-fp">{fps}</g>')
    for s in ctx: gbox += [vw.P((x, y, 0)) for x, y in s["ring"]]
    for name, at in ex.get("labels", []):
        x, y = vw.P((at[0], at[1], 0))
        labels.append(f'<text class="k-lb" x="{f1(x)}" y="{f1(y + 4)}" text-anchor="middle">{name}</text>')

    # Neighbours behind the building stand as faded blocks (k-ctx); the ones in front stay as footprints only,
    # so they never hide the building.
    dc = vw.depth((ctr[0], ctr[1], 0))
    back = [Prism(vw, [tuple(p) for p in s["ring"]], s.get("min_height_m", 0), s["height_m"], "w")
            for s in ctx if vw.depth((sum(p[0] for p in s["ring"]) / len(s["ring"]), sum(p[1] for p in s["ring"]) / len(s["ring"]), 0)) < dc - 15]

    def group(pid, extra_before="", extra_after=""):
        body = "".join(p.out() for p in order(pieces[pid], vw))
        return f'<g class="part" data-p="{pid}"><g class="pi">{extra_before}{body}{extra_after}</g></g>'

    BOX = {}
    for pid in order_ids:
        bs = [p.sb for p in pieces[pid]]
        if pid == ground and gbox:
            bs.append((min(x for x, _ in gbox), min(y for _, y in gbox), max(x for x, _ in gbox), max(y for _, y in gbox)))
        if not bs: sys.exit(f"explorer part {pid!r} has no shapes in the model and no roads")
        BOX[pid] = sbox(bs)

    labels_at = {p["key"]: p.get("label_at") for p in site.get("parts", [])}
    ANCH = {}
    for pid in order_ids:
        at = ex.get("anchors", {}).get(pid) or next((labels_at[k] for k in ex["model_parts"][pid] if labels_at.get(k)), None)
        if at is None:
            b = BOX[pid]; ANCH[pid] = [round((b[0] + b[2]) / 2, 1), round((b[1] + b[3]) / 2, 1)]
        else:
            ANCH[pid] = [round(c, 1) for c in vw.P(at)]
    OFF = {pid: round(ex["offsets_m"][pid] * S) for pid in order_ids}
    cx = (min(b[0] for b in BOX.values()) + max(b[2] for b in BOX.values())) / 2
    SIDE = ex.get("sides") or {pid: ("l" if ANCH[pid][0] < cx else "r") for pid in order_ids}
    COL = {pid: COLOURS[i % len(COLOURS)] for i, pid in enumerate(order_ids)}

    # Draw bottom part first so higher parts overlap it; MBS order is the same (ground, then up).
    body = group(ground, "".join(gsvg), "".join(labels))
    body += '<g class="k-ctx">' + "".join(p.out() for p in order(back, vw)) + "</g>"
    for pid in reversed(order_ids[:-1]):
        body += group(pid)
    allb = sbox(list(BOX.values()))
    vb = [allb[0] - 10, allb[1] - 10, allb[2] - allb[0] + 20, allb[3] - allb[1] + 20]
    names = ex["names"]
    park = settings.get("type") == "park"
    osm_made = park or ex.get("drawn_from") == "osm"
    aria = (f"Axonometric line drawing of {settings['building']}, drawn from "
            + ("OpenStreetMap" if osm_made else "its 3D massing model") + " and split into the parts "
            "people talk about: " + ", ".join(names[p][0] for p in order_ids) + "."
            + ("" if park else " Neighbouring buildings are drawn for context."))
    defs = ('<defs><pattern id="hz2" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<line x1="0" y1="0" x2="0" y2="3" stroke="#141414" stroke-width=".45"/></pattern></defs>')
    return {
        "_note": f"Written by pipeline/case_draw_explorer.py from data/sites/{site['id']}.json and pipeline/case_studies/{slug}.json. Do not edit by hand.",
        "building": settings["building"], "short": ex.get("short", settings["building"]),
        "viewBox": " ".join(f1(v) for v in vb), "aria": aria, "svg": defs + '<g class="gnd"></g>' + body,
        "order": order_ids, "box": BOX, "off": OFF, "col": COL, "anch": ANCH, "side": SIDE,
        "names": names, "site_note": ex.get("site_note", ""),
        "foot": ex.get("foot", f"{settings['building']} case-study data · drawing made from the 3D massing model, sizes approximate."),
    }


def main(argv):
    if not argv or argv[0].startswith("-"): sys.exit(__doc__)
    slug = argv[0]
    settings = json.loads((ROOT / "pipeline/case_studies" / f"{slug}.json").read_text())
    if "explorer" not in settings: sys.exit(f"pipeline/case_studies/{slug}.json has no \"explorer\" block")
    site = json.loads((ROOT / "src/artifact/data/sites" / f"{settings['building_id']}.json").read_text())
    out = draw(slug, settings, site)
    path = ROOT / settings["out_dir"] / "explorer.json"
    if "--dry" not in argv:
        path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {len(out['order'])} parts, svg {len(out['svg'])} chars, viewBox {out['viewBox']}")
    print("BOX =", json.dumps(out["box"])); print("ANCH =", json.dumps(out["anch"])); print("OFF =", json.dumps(out["off"]))
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
