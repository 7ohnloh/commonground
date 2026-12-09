"""Draw the Marina Bay Sands axonometric for the building explorer (#mx on the MBS sentiment page).

The drawing is a simple 3D model in metres, projected to an axonometric view and written as SVG into
src/artifact/markup.html (the <svg id="mxSvg"> element). Proportions follow the photos in public/photos
(mbs.avif, mbs-topview.avif), a reference line illustration of the complex, and the facts in
data/mbs-case-study/features.json: three 55-storey towers (~191 m), each a straight back leg and a bay-side
leg that leans out towards its base, the two meeting at level 23, with curved glass lobby atriums between
the towers; a 340 m SkyPark, pointed where it cantilevers 65 m past the north tower and rounded at the
south end; the podium of finned shell roofs (theatres, casino, Sands Expo) split by two glass cross-arcades,
in front of them the glass Grand Arcade and the waterfront Shoppes, the Rain Oculus roof and the Event Plaza;
ArtScience Museum on the north promontory; the two Crystal Pavilions (Louis Vuitton, Apple) on the water.
It is a schematic: sizes are read off photos, not surveyed.

Axes: x runs along the tower row from the SkyPark's cantilever tip (north) to the south end;
y runs from the Gardens side (back, y<0) to the bay (front); z is up. The viewer is front-left and above.

Parts (data-p) match the explorer in app.js: skypark, towers, casino, shoppes, access.
Run:  python pipeline/mbs_draw_explorer.py      (also updates BOX / ANCH on the explorer's ORDER line in app.js)
"""
import math, json, re, sys, pathlib

PSI, EPS, S = math.radians(14), math.radians(25), 0.9
R = (math.cos(PSI), math.sin(PSI), 0.0)
V = (-math.sin(PSI) * math.cos(EPS), math.cos(PSI) * math.cos(EPS), math.sin(EPS))  # towards the viewer
U = (math.sin(EPS) * math.sin(PSI), -math.sin(EPS) * math.cos(PSI), math.cos(EPS))

dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def P(p): return (S * dot(p, R), -S * dot(p, U))
def depth(p): return dot(p, V)
f1 = lambda v: f'{v:.1f}'.replace('-0.0', '0.0')
def pts(poly): return ' '.join(f'{f1(x)},{f1(y)}' for x, y in (P(p) for p in poly))
def cen(poly): n = len(poly); return tuple(sum(p[i] for p in poly) / n for i in range(3))


class Piece:
    """A convex solid (faces culled by normal) or a free item (flat polygons, lines, text) drawn as given."""
    def __init__(self, faces=None, cls='w', svg=None, verts=None, fcls=None, details=None, cull=True, f=None):
        self.faces, self.cls, self.svg, self.cull, self.f = faces or [], cls, svg, cull, f
        self.fcls = fcls or {}          # face index -> class
        self.details = details or {}    # face index -> [(p, q, cls)]
        vs = verts or [p for fc in self.faces for p in fc]
        self.c = cen(vs)
        self.lo = tuple(min(p[i] for p in vs) for i in range(3))
        self.hi = tuple(max(p[i] for p in vs) for i in range(3))
        sp = [P(p) for p in vs]
        self.sb = (min(x for x, _ in sp), min(y for _, y in sp), max(x for x, _ in sp), max(y for _, y in sp))

    def out(self):
        if self.svg is not None: return self.svg
        s = []
        for i, fc in enumerate(self.faces):
            if self.cull:
                n = cross(sub(fc[1], fc[0]), sub(fc[2], fc[0]))
                if dot(n, sub(cen(fc), self.c)) < 0: n = (-n[0], -n[1], -n[2])
                if dot(n, V) <= 1e-6: continue
            s.append(f'<polygon class="{self.fcls.get(i, self.cls)}" points="{pts(fc)}"/>')
            for p, q, c in self.details.get(i, []):
                (x1, y1), (x2, y2) = P(p), P(q)
                s.append(f'<line class="{c}" x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>')
        body = ''.join(s)
        return f'<g data-f="{self.f}">{body}</g>' if self.f else body


def extrude(base, d, **kw):
    """Prism from a planar polygon `base` pushed along vector d. Faces: 0 base, 1 far cap, then the sides
    (side i runs from base[i] to base[i+1] and is face 2+i)."""
    top = [(p[0] + d[0], p[1] + d[1], p[2] + d[2]) for p in base]
    faces = [base, top] + [[base[i], base[(i + 1) % len(base)], top[(i + 1) % len(base)], top[i]] for i in range(len(base))]
    return Piece(faces, **kw)

def box(x0, x1, y0, y1, z0, z1, **kw):
    """Faces: 0 bottom, 1 top, 2 back (y0), 3 south end (x1), 4 bay side (y1), 5 north end (x0)."""
    return extrude([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, z1 - z0), **kw)

def lines(seg, cls='d'):
    return [(p, q, cls) for p, q in seg]

def front(a, b):
    """True if piece a must be drawn after (in front of) piece b; None if no separating axis."""
    e = .01
    if a.hi[0] <= b.lo[0] + e: return True      # viewer is on the -x side
    if b.hi[0] <= a.lo[0] + e: return False
    if a.lo[1] >= b.hi[1] - e: return True      # viewer is on the +y side
    if b.lo[1] >= a.hi[1] - e: return False
    if a.lo[2] >= b.hi[2] - e: return True      # viewer is above
    if b.lo[2] >= a.hi[2] - e: return False
    return None

def order(pieces):
    n = len(pieces); after = {i: set() for i in range(n)}
    ov = lambda a, b: not (a.sb[2] < b.sb[0] or b.sb[2] < a.sb[0] or a.sb[3] < b.sb[1] or b.sb[3] < a.sb[1])
    for i in range(n):
        for j in range(i + 1, n):
            a, b = pieces[i], pieces[j]
            if a.svg is not None and b.svg is not None and a.lo[2] == a.hi[2] == b.lo[2] == b.hi[2]: continue
            if not ov(a, b): continue
            r = front(a, b)
            if r is None: r = depth(a.c) > depth(b.c)
            (after[i] if r else after[j]).add(j if r else i)   # after[i] = pieces drawn before i
    done, res = set(), []
    left = sorted(range(n), key=lambda i: depth(pieces[i].c))
    while left:
        for i in left:
            if after[i] <= done: break
        else:
            i = left[0]                                     # cycle: fall back to depth
        res.append(pieces[i]); done.add(i); left.remove(i)
    return res

def grid_x(x0, x1, step):
    n = max(1, round((x1 - x0) / step)); return [x0 + (x1 - x0) * k / n for k in range(1, n)]

def bounds(vs):
    return [(min(p[0] for p in vs), min(p[1] for p in vs), min(p[2] for p in vs)),
            (max(p[0] for p in vs), max(p[1] for p in vs), max(p[2] for p in vs))]

def disc(cx, cy, z, r, n=28):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n), z) for k in range(n)]

def flat(poly, cls, f=None):
    s = f'<polygon class="{cls}" points="{pts(poly)}"/>'
    return Piece(svg=f'<g data-f="{f}">{s}</g>' if f else s, verts=poly)

def label(p, text, cls='k-lb', anchor='middle', dy=0):
    x, y = P(p)
    return Piece(svg=f'<text class="{cls}" x="{f1(x)}" y="{f1(y + dy)}" text-anchor="{anchor}">{text}</text>', verts=[p])

def line3(p, q, cls):
    (x1, y1), (x2, y2) = P(p), P(q)
    return f'<line class="{cls}" x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}"/>'

def poly3(ps, cls):
    return f'<polyline class="{cls}" points="{pts(ps)}"/>'

# ---- building blocks -------------------------------------------------------------------------------
TOWERS = [(67, 135), (169, 237), (271, 339)]   # x ranges, north (cantilever end) to south
TOP, L23 = 191.0, 80.0                            # tower roof, level 23 (where the legs meet)
YB, YF, YBL = 0.0, 30.0, 14.0                     # back face, bay face at the top, back leg's front face
def yout(z): return YF + 26 * (1 - z / TOP) ** 1.6     # bay face: leans out towards the base
def yin(z): return YBL + 18 * (1 - z / L23) ** 1.3     # bay-side leg's inner face, meets the back leg at L23

def tower(x0, x1):
    """One tower as a single piece: back leg, then slices bottom to top, then its outline."""
    W = x1 - x0
    sl = [box(x0, x1, YB, YBL, 0, L23, cls='k-ws',
              details={5: lines([((x0, YB, z), (x0, YBL, z)) for z in range(6, int(L23), 6)])})]
    zs = [L23 * k / 10 for k in range(11)] + [L23 + (TOP - L23) * k / 15 for k in range(1, 16)]
    for a, b in zip(zs, zs[1:]):
        lo = yin if b <= L23 else (lambda z: YB)
        prof = [(x0, lo(a), a), (x0, yout(a), a), (x0, yout(b), b), (x0, lo(b), b)]
        m = (a + b) / 2
        det = {3: lines([((x, yout(a), a), (x, yout(b), b)) for x in grid_x(x0, x1, 4.5)] + [((x0, yout(m), m), (x1, yout(m), m))]),
               0: lines([((x0, lo(m), m), (x0, yout(m), m))] + [((x0, y, a), (x0, y, b)) for y in grid_x(lo(a), yout(a), 5)])}
        sl.append(extrude(prof, (W, 0, 0), cls='k-ws', details=det))
    zz = [TOP * k / 40 for k in range(41)]
    o = [poly3([(x0, YB, 0), (x0, YB, TOP), (x0, yout(TOP), TOP)] + [(x0, yout(z), z) for z in reversed(zz)], 'o'),
         poly3([(x1, yout(z), z) for z in zz], 'o'),
         poly3([(x0, yin(z), z) for z in zz if z <= L23] + [(x0, YBL, L23), (x0, YBL, 0)], 'm'),
         line3((x0, yout(0), 0), (x1, yout(0), 0), 'o'), line3((x0, YF, TOP), (x1, YF, TOP), 'o')]
    svg = '<g data-f="facade">' + ''.join(p.out() for p in sl) + ''.join(o) + '</g>'
    return Piece(svg=svg, verts=bounds([q for p in sl for fc in p.faces for q in fc]))

def vault(x0, x1, y0, y1, zb, rise, n=10, cls='k-ws', f=None, front=1.0, fins=0):
    """Vault curved across x, running along y (like the podium's finned shells); `front` scales the rise at
    the bay end, so the shells dip towards the water; `fins` draws the scalloped fin edge on the bay end."""
    arc = lambda y, r: [(x0 + (x1 - x0) * k / n, y, zb + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    a, b = arc(y0, rise), arc(y1, rise * front)
    faces = [a, b] + [[a[i], a[(i + 1) % len(a)], b[(i + 1) % len(b)], b[i]] for i in range(len(a))]
    pc = Piece(faces, cls=cls, f=f)
    pc.fcls = {0: 'w', 1: 'w'}           # end caps
    if fins:
        t = [(q[0], q[1], q[2] + fins) for q in b]
        pc.details = {1: [(b[k], t[k], 'd') for k in range(1, n)] + [(t[k], b[k + 1], 'd') for k in range(1, n - 1)]}
    return pc

def barrel(x0, x1, y0, y1, zb, rise, n=8, cls='k-gl', f=None):
    """Glass barrel vault running along x (curved across y)."""
    prof = [(x0, y0 + (y1 - y0) * k / n, zb + rise * math.sin(math.pi * k / n)) for k in range(n + 1)]
    pc = extrude(prof, (x1 - x0, 0, 0), cls=cls, f=f)
    pc.fcls = {0: cls, 1: cls}
    pc.details = {2 + k: lines([((x, prof[k][1], prof[k][2]), (x, prof[k + 1][1], prof[k + 1][2])) for x in grid_x(x0, x1, 5)])
                  for k in range(n)}
    return pc

# ---- parts -----------------------------------------------------------------------------------------
parts = {}

# Towers + the curved glass lobby atriums between them (they rise towards the back)
tw = [tower(x0, x1) for x0, x1 in TOWERS]
for (a0, a1), (b0, b1) in zip(TOWERS, TOWERS[1:]):
    n = 10
    curve = [(a1, 60 - 56 * k / n, 8 + 50 * (1 - (1 - k / n) ** 2)) for k in range(n + 1)]
    prof = [(a1, 4, 0), (a1, 60, 0)] + curve
    at = extrude(prof, (b0 - a1, 0, 0), cls='k-gl', f='atrium')
    at.fcls = {0: 'w', 1: 'w'}
    at.details = {4 + k: lines([((x, curve[k][1], curve[k][2]), (x, curve[k + 1][1], curve[k + 1][2])) for x in grid_x(a1, b0, 4)])
                  for k in range(n)}
    tw.append(at)
parts['towers'] = tw

# SkyPark: pointed at the cantilever (north) end, rounded at the south end
sk = []
DZ = 5
ZT = TOP + DZ
deck = [(0, 17, TOP), (10, 8, TOP), (45, -4, TOP)] + \
       [(342 + 21 * math.cos(t), 17 + 21 * math.sin(t), TOP) for t in [-math.pi / 2 + math.pi * k / 10 for k in range(11)]] + \
       [(45, 38, TOP), (10, 26, TOP)]
sk.append(extrude(deck, (0, 0, DZ), f='deck'))
obs = [(3, 17, ZT), (12, 10, ZT), (40, 0, ZT), (62, 0, ZT), (62, 34, ZT), (40, 34, ZT), (12, 24, ZT)]
sk.append(Piece(svg=f'<g data-f="obs"><polygon class="w k-obs" points="{pts(obs)}"/>'
                    + ''.join(line3((x, 1, ZT), (x, 33, ZT), 'd') for x in (24, 36, 48)) + '</g>', verts=obs))
pool = [(196, 30, ZT), (336, 30, ZT), (336, 36.5, ZT), (196, 36.5, ZT)]
sk.append(Piece(svg=f'<g data-f="pool"><polygon class="k-pool" points="{pts(pool)}"/>' +
                    ''.join(line3((x, 30, ZT), (x, 36.5, ZT), 'd') for x in range(206, 336, 10)) + '</g>', verts=pool))
for (a, b, c, d, h) in [(70, 98, -1, 14, 7), (150, 166, 2, 14, 5), (304, 336, -2, 16, 8), (248, 262, 3, 14, 4)]:
    sk.append(box(a, b, c, d, ZT, ZT + h, f='dining'))
for x in range(68, 300, 8):
    for y in (20, 26):
        if 148 <= x <= 168 or 246 <= x <= 264: continue
        t = (x + (4 if y == 26 else 0), y, ZT)
        cx, cy = P((t[0], t[1], t[2] + 3))
        sk.append(Piece(svg=f'<g data-f="gardens">{line3(t, (t[0], t[1], t[2] + 3), "d")}<circle class="k-tr" cx="{f1(cx)}" cy="{f1(cy - 1.4)}" r="2.4"/></g>',
                        verts=[(t[0] - 2, t[1] - 2, t[2]), (t[0] + 2, t[1] + 2, t[2] + 5)]))
parts['skypark'] = sk

# Podium: finned shells (theatres, casino, Sands Expo), split by two glass cross-arcades
PY0, PY1 = 104, 206
def shell(x0, x1, zb, rise, f, n=16, front=.75):
    return [box(x0, x1, PY0, PY1, 0, zb, f=f, details={4: lines([((x, PY1, 0), (x, PY1, zb)) for x in grid_x(x0, x1, 6)])}),
            vault(x0, x1, PY0, PY1, zb, rise, n=n, f=f, front=front, fins=3.5)]
parts['casino'] = shell(120, 224, 14, 22, 'casino')
ctx_back = shell(252, 478, 16, 13, 'expo', n=24, front=.9) + shell(-14, 92, 14, 22, 'theatres')

# The Shoppes: glass cross-arcades, the glass Grand Arcade along the bay, the waterfront shops,
# and the sloping Rain Oculus roof in front of the Event Plaza
sh = []
for x0, x1 in [(96, 116), (228, 248)]:
    sh.append(box(x0, x1, 98, 206, 0, 14, f='arcade', details={4: lines([((x, 206, 0), (x, 206, 14)) for x in grid_x(x0, x1, 5)])}))
    sh.append(vault(x0, x1, 98, 206, 14, 10, n=8, cls='k-gl', f='arcade'))
sh.append(box(-22, 478, 206, 236, 0, 12, f='arcade'))
sh.append(barrel(-22, 478, 206, 236, 12, 11, f='arcade'))
FX0, FX1 = 236, 316                              # Rain Oculus roof
for x0, x1 in [(-22, FX0), (FX1, 478)]:
    sh.append(box(x0, x1, 236, 256, 0, 9, f='mall', details={4: lines([((x, 256, 0), (x, 256, 9)) for x in grid_x(x0, x1, 8)])}))
    k = max(1, round((x1 - x0) / 30))
    for i in range(k):
        a = x0 + (x1 - x0) * i / k; b = x0 + (x1 - x0) * (i + 1) / k
        sh.append(vault(a + .6, b - .6, 236, 256, 9, 6, n=8, f='mall', front=.55))
fz = lambda y: 26 - 22 * (y - 236) / 46          # roof slopes down to the water
fan = extrude([(FX0, 236, 0), (FX0, 282, 0), (FX0, 282, fz(282)), (FX0, 236, fz(236))], (FX1 - FX0, 0, 0), cls='k-gl', f='oculus')
fan.fcls = {0: 'w', 1: 'w'}
fan.details = {4: lines([((x, 282, fz(282)), (x, 236, fz(236))) for x in grid_x(FX0, FX1, 5)])}
sh.append(fan)
oc = [(276 + 9 * math.cos(t * math.pi / 14), 259 + 9 * math.sin(t * math.pi / 14), 0) for t in range(28)]
oc = [(x, y, fz(y) + .1) for x, y, _ in oc]
sh.append(Piece(svg=f'<g data-f="oculus"><polygon class="w k-oc" points="{pts(oc)}"/></g>', verts=oc))
parts['shoppes'] = sh

# ArtScience Museum (context): lotus on the promontory
AX, AY, AR = 8, 320, 60
art = [flat(disc(AX, AY, .05, 46), 'k-pond')]
art.append(extrude(disc(AX, AY, 0, 12, 16), (0, 0, 6)))
pet = []
for k in range(10):
    a = 2 * math.pi * k / 10 + .2
    tall = .5 + .5 * math.cos(a - math.radians(70))          # taller petals face the bay
    Rr, zt = 34 + 12 * tall, 22 + 38 * tall
    pt = lambda r, da, z: (AX + r * math.cos(a + da), AY + r * math.sin(a + da), z)
    poly = [pt(10, -.36, 7), pt(Rr * .6, -.42, zt * .4), pt(Rr * .9, -.22, zt * .85), pt(Rr, 0, zt),
            pt(Rr * .9, .22, zt * .85), pt(Rr * .6, .42, zt * .4), pt(10, .36, 7)]
    pet.append(Piece([poly], cls='w', cull=False, verts=poly))
pet.append(flat(disc(AX, AY, 10, 10, 20), 'w'))               # the dish, between the back and front petals
pet.sort(key=lambda p: depth(p.c))
art += pet

# Crystal Pavilions (context): the angular Louis Vuitton pavilion and the Apple sphere
LV = (136, 290)
lv = extrude([(LV[0], LV[1], 0), (LV[0] + 30, LV[1], 0), (LV[0] + 30, LV[1], 8), (LV[0] + 17, LV[1], 16), (LV[0], LV[1], 7)], (0, 18, 0), cls='k-gl')
lv.fcls = {0: 'w', 1: 'w'}
AP, APR = (384, 300), 12
def sphere():
    c = (AP[0], AP[1], 6); cx, cy = P(c); r = S * APR
    s = [f'<circle class="k-gl" cx="{f1(cx)}" cy="{f1(cy)}" r="{f1(r)}"/>']
    for la in (-.3, .15, .55, .85):
        ring = [(c[0] + APR * math.cos(la) * math.cos(t), c[1] + APR * math.cos(la) * math.sin(t), c[2] + APR * math.sin(la)) for t in [k * math.pi / 24 for k in range(49)]]
        vis = [p for p in ring if dot(sub(p, c), V) > 0]
        if len(vis) > 2: s.append(poly3(vis, 'd'))
    for lo in range(0, 360, 30):
        t = math.radians(lo)
        mer = [(c[0] + APR * math.cos(la) * math.cos(t), c[1] + APR * math.cos(la) * math.sin(t), c[2] + APR * math.sin(la)) for la in [-.5 + k * 2.07 / 16 for k in range(17)]]
        vis = [p for p in mer if dot(sub(p, c), V) > 0]
        if len(vis) > 2: s.append(poly3(vis, 'd'))
    return Piece(svg=''.join(s), verts=[(c[0] - APR, c[1] - APR, 0), (c[0] + APR, c[1] + APR, 18)])
ctx_front = [lv, sphere()]

# Location & access: roads, MRT, bridges, promenade, Event Plaza, link to the Gardens
acc, acc_top = [], []
ARC = [(AX + AR * math.cos(t / 20 * math.pi), AY + AR * math.sin(t / 20 * math.pi), 0) for t in range(-5, 31)]
SHORE = [(478, 276, 0), (FX1 + 8, 276, 0), (FX1, 302, 0), (FX0, 302, 0), (FX0 - 8, 276, 0), (66, 276, 0)] + ARC + [(-28, 276, 0)]
PROM = [(-28, 256, 0), (478, 256, 0)] + SHORE
acc.append(flat(PROM, 'k-pv', 'promenade'))
acc.append(Piece(svg='<g data-f="promenade">' + ''.join(line3((x, 258, 0), (x, 274, 0), 'd') for x in range(76, 478, 14) if not FX0 - 10 < x < FX1 + 10) + '</g>', verts=[(40, 258, 0), (478, 276, 0)]))
for x in range(80, 478, 16):                     # palms along the promenade
    if FX0 - 12 < x < FX1 + 12: continue
    cx, cy = P((x, 268, 6))
    acc.append(Piece(svg=f'<g data-f="promenade">{line3((x, 268, 0), (x, 268, 6), "d")}<circle class="k-tr" cx="{f1(cx)}" cy="{f1(cy)}" r="2"/></g>', verts=[(x - 1, 267, 0), (x + 1, 269, 7)]))
steps = [flat([(FX0, 284 + 3 * k, 0), (FX1, 284 + 3 * k, 0), (FX1, 286.5 + 3 * k, 0), (FX0, 286.5 + 3 * k, 0)], 'k-pv') for k in range(6)]
acc.append(Piece(svg='<g data-f="plaza">' + ''.join(s.svg for s in steps) + '</g>', verts=[(FX0, 284, 0), (FX1, 302, 0)]))
acc.append(flat([(-28, 70, 0), (478, 70, 0), (478, 98, 0), (-28, 98, 0)], 'k-rd', 'road'))
# footprints of the buildings, so the ground layer reads as a site plan when it is pulled apart
fp = [[(a, 0, 0), (b, 0, 0), (b, yout(0), 0), (a, yout(0), 0)] for a, b in TOWERS] + [[(-22, 98, 0), (478, 98, 0), (478, 256, 0), (-22, 256, 0)]]
acc.append(Piece(svg='<g class="k-fp">' + ''.join(f'<polygon points="{pts(q)}"/>' for q in fp + [disc(AX, AY, 0, 32)]) + '</g>', verts=[(-22, 0, 0), (478, 256, 0)]))
acc.append(Piece(svg='<g data-f="road">' + line3((-28, 84, 0), (478, 84, 0), 'k-cl') + '</g>', verts=[(-28, 84, 0), (478, 84, 0)]))
# Bayfront Avenue bridge over the water to the north
acc.append(box(-118, -28, 70, 98, 5, 8, f='road'))
for x in (-100, -64):
    acc.append(box(x, x + 3, 78, 90, 0, 5, f='road'))
# Helix Bridge from the promontory
HX0, HX1, HY = -118, AX - AR + 2, AY
acc.append(box(HX0, HX1, HY - 5, HY + 5, 4, 5.5, f='helix'))
hel = []
for s in (0, math.pi):
    hel.append(poly3([(HX0 + (HX1 - HX0) * k / 60, HY + 6 * math.cos(k / 60 * 6 * math.pi + s), 10.5 + 5 * math.sin(k / 60 * 6 * math.pi + s)) for k in range(61)], 'k-hx'))
acc_top.append(Piece(svg='<g data-f="helix">' + ''.join(hel) + '</g>', verts=[(HX0, HY - 7, 5), (HX1, HY + 7, 16)]))
# Bayfront MRT: exits either side of Bayfront Avenue
for (x, y) in [(150, 64), (205, 101), (290, 64)]:
    acc.append(box(x, x + 9, y - 3, y + 3, 0, 4.5, cls='w k-mrt', f='mrt'))
# Link bridge to Gardens by the Bay, behind the middle tower
acc.append(box(196, 206, -95, -4, 8, 10, f='link'))
for y in (-80, -50, -22):
    acc.append(box(199, 203, y, y + 3, 0, 8, f='link'))

# ---- assemble ------------------------------------------------------------------------------------
def water():
    s = []
    def ok(x, y):
        if (x - AX) ** 2 + (y - AY) ** 2 < (AR + 6) ** 2: return False
        if FX0 - 14 < x < FX1 + 14 and y < 308: return False
        if LV[0] - 8 < x < LV[0] + 40 and LV[1] - 6 < y < LV[1] + 24: return False
        if (x - AP[0]) ** 2 + (y - AP[1]) ** 2 < 18 ** 2: return False
        if HX0 - 10 < x < HX1 + 10 and abs(y - HY) < 12: return False
        return True
    for gy in range(281, 410, 11):
        for gx in range(-140, 478, 26):
            x = gx + (13 if (gy // 11) % 2 else 0)
            if x + 12 > 478 or not (ok(x, gy) and ok(x + 12, gy)): continue
            s.append(line3((x, gy, 0), (x + 12, gy, 0), 'wv'))
    for gy in range(-90, 281, 11):
        for gx in range(-140, -36, 26):
            x = gx + (13 if (gy // 11) % 2 else 0)
            if x + 12 > -30 or 64 < gy < 104 or not ok(x, gy): continue
            s.append(line3((x, gy, 0), (x + 12, gy, 0), 'wv'))
    s.append(poly3([(-28, -95, 0)] + SHORE[::-1], 'k-sh'))
    return ''.join(s)

def labels():
    """Place names on the ground layer; CSS shows them only while Location & access is the focused part."""
    L = [label((430, 84, 0), 'Bayfront Avenue', dy=4),
         label((-70, HY, 8), 'Helix Bridge', dy=18),
         label((150, 266, 0), 'Waterfront promenade', dy=4),
         label((276, 302, 0), 'Event Plaza', dy=12),
         label((201, -100, 10), 'to Gardens by the Bay', dy=-8),
         label((-75, 84, 8), 'to Marina Centre', dy=-8)]
    x, y = P((209, 101, 5))
    mrt = (f'<g class="k-mrtk" data-f="mrt"><circle cx="{f1(x)}" cy="{f1(y - 16)}" r="7.5"/><text x="{f1(x)}" y="{f1(y - 12.5)}" text-anchor="middle">M</text>'
           f'<line class="d" x1="{f1(x)}" y1="{f1(y - 8.5)}" x2="{f1(x)}" y2="{f1(y)}"/><text class="k-lb" x="{f1(x + 11)}" y="{f1(y - 12)}">Bayfront MRT</text></g>')
    return ''.join(l.svg for l in L) + mrt

def group(pid, pieces, extra=''):
    return f'<g class="part" data-p="{pid}"><g class="pi">' + ''.join(p.out() for p in order(pieces)) + extra + '</g></g>'

def sbox(pieces):
    b = [p.sb for p in pieces]
    return [round(min(x[0] for x in b), 1), round(min(x[1] for x in b), 1), round(max(x[2] for x in b), 1), round(max(x[3] for x in b), 1)]

svg_parts = {
    'access': group('access', acc + acc_top, labels()),
    'towers': group('towers', parts['towers']),
    'ctxb': '<g class="k-ctx">' + ''.join(p.out() for p in order(ctx_back)) + '</g>',
    'casino': group('casino', parts['casino']),
    'shoppes': group('shoppes', parts['shoppes']),
    'ctxf': '<g class="k-ctx">' + ''.join(p.out() for p in art) + ''.join(p.out() for p in order(ctx_front)) + '</g>',
    'skypark': group('skypark', parts['skypark']),
}
BOX = {k: sbox(v) for k, v in [('skypark', parts['skypark']), ('towers', parts['towers']), ('casino', parts['casino']),
                                ('shoppes', parts['shoppes']), ('access', acc + acc_top)]}
ANCH = {k: [round(c, 1) for c in P(p)] for k, p in {
    'skypark': (170, 17, ZT), 'towers': (101, yout(130), 130), 'casino': (172, 190, 28),
    'shoppes': (400, 236, 14), 'access': (-75, HY, 6)}.items()}
allb = sbox(parts['skypark'] + parts['towers'] + parts['shoppes'] + acc + acc_top)
vb = [allb[0] - 10, allb[1] - 10, allb[2] - allb[0] + 20, allb[3] - allb[1] + 20]

DEFS = ('<defs><pattern id="hz2" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<line x1="0" y1="0" x2="0" y2="3" stroke="#141414" stroke-width=".45"/></pattern></defs>')
ARIA = ('Axonometric line drawing of Marina Bay Sands, split into the five parts people talk about most: '
        'the SkyPark, the three hotel towers, the casino, The Shoppes and the waterfront, and location and access '
        '(Bayfront Avenue, Bayfront MRT, the Helix Bridge, the Event Plaza and the link to Gardens by the Bay). '
        'ArtScience Museum, the theatres, the Sands Expo and the two Crystal Pavilions are drawn for context.')
svg = (f'<svg class="mxd" id="mxSvg" viewBox="{" ".join(f1(v) for v in vb)}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="{ARIA}">'
       + DEFS + '<g class="gnd">' + water() + '</g>'
       + ''.join(svg_parts[k] for k in ['access', 'towers', 'ctxb', 'casino', 'shoppes', 'ctxf', 'skypark']) + '</svg>')

root = pathlib.Path(__file__).resolve().parents[1]
mk = root / 'src/artifact/markup.html'
html = mk.read_text(encoding='utf-8')
new, k = re.subn(r'<svg class="mxd" id="mxSvg".*?</svg>', lambda m: svg, html, count=1, flags=re.S)
if k != 1: sys.exit('mxSvg not found in markup.html')
# app.js keeps each part's screen box and callout anchor on the explorer's ORDER line
aj = root / 'src/artifact/app.js'
js = aj.read_text(encoding='utf-8')
js, n1 = re.subn(r'(const ORDER = \[[^\]]*\], BOX = )\{[^}]*\}', lambda m: m.group(1) + json.dumps(BOX), js, count=1)
js, n2 = re.subn(r'(\}, ANCH = )\{[^}]*\}', lambda m: m.group(1) + json.dumps(ANCH), js, count=1)
if n1 != 1 or n2 != 1: sys.exit('explorer ORDER line not found in app.js')
if '--dry' not in sys.argv:
    mk.write_text(new, encoding='utf-8', newline='')
    aj.write_text(js, encoding='utf-8', newline='')
print('BOX =', json.dumps(BOX))
print('ANCH =', json.dumps(ANCH))
print('viewBox', vb, 'svg chars', len(svg))
