"""Bottomless 58 mm portafilter (KEV-553), generic: polished steel, filled basket, walnut handle. Rests on its open rim.
The basket's centre is the origin, the handle runs along +x (so the wood figure does too), z is up. Units mm."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
STEEL = mat("steel", "c9c8c6", metal=1.0, rough=0.13); BRUSH = mat("brushed", "bfc0c1", metal=1.0, rough=0.33); WALNUT = mat("wood", "573220", rough=0.42, coat=0.35)
COFFEE = mat("coffee", "3a2114", rough=0.95); CRUMB = mat("crumb", "2e190e", rough=0.95); WELL = mat("well", "0a0807", rough=0.9); BRASS = mat("brass", "b98f4e", metal=1.0, rough=0.3)
N = 96
# ---- body: a heavy ring, open underneath
lathe("+z", (0, 0, 0), [(29.6, 14), (29.6, 1.6), (30.2, 0.5), (31.2, 0), (32.2, 0.2), (32.9, 1.0), (33.4, 4), (33.6, 18.2), (34.1, 19.4), (35.2, 20.0), (35.6, 20.8), (35.6, 27.4), (35.2, 28.2), (34.4, 28.4), (31, 28.4)], STEEL, N, 40)
# ---- basket: rolled rim, straight wall, dished floor with its holes
lathe("+z", (0, 0, 0), [(33.6, 28.3), (34.9, 28.5), (35.4, 29.2), (35.1, 30.0), (34.2, 30.3), (32.2, 30.2), (30.6, 29.6), (29.6, 28.2), (29.25, 26), (29.15, 20)], BRUSH, N, 50)
lathe("-z", (0, 0, 8.0), [(29.3, -12), (29.2, -1.5), (28.4, -0.3), (27.2, 0), (0, 0)], BRUSH, N, 40)
bm = bmesh.new()
for r in range(1, 19):                                         # laser-cut holes, ring by ring
    for i in range(6 * r):
        a = TAU * i / (6 * r); x, y = r * 1.42 * math.cos(a), r * 1.42 * math.sin(a); bm.faces.new([bm.verts.new((x + 0.36 * math.cos(q), y + 0.36 * math.sin(q), 7.9)) for q in (0, -TAU / 5, -2 * TAU / 5, -3 * TAU / 5, -4 * TAU / 5)])
_obj(bm, WELL, recalc=False)
# ---- coffee: tamped flat, a soft edge where the tamper stopped, a few loose grains
lathe("+z", (0, 0, 0), [(29.3, 24.6), (28.9, 24.3), (28.5, 23.7), (28.2, 23.5), (20, 23.46), (10, 23.44), (0, 23.43)], COFFEE, 72, 25)
rnd = random.Random(4)
for i in range(120):
    a, spot = rnd.uniform(0, TAU), rnd.random(); r, z = (rnd.uniform(27.6, 28.9), 24.0) if spot < 0.62 else (rnd.uniform(6, 27), 23.5) if spot < 0.86 else (rnd.uniform(31.6, 34.2), 30.25)
    s = rnd.uniform(0.22, 0.5); x, y = r * math.cos(a), r * math.sin(a); hull([(x + rnd.uniform(-s, s), y + rnd.uniform(-s, s), z + rnd.uniform(-0.1, s)) for _ in range(7)], CRUMB, 0)
# ---- locking lugs
def arc(r0, r1, a0, a1, z0, z1, m, b=0.5, n=12): return prism("+z", (0, 0, z0), [(r * math.cos(a), r * math.sin(a)) for r, q in ((r1, range(n + 1)), (r0, range(n, -1, -1))) for a in (math.radians(a0 + (a1 - a0) * i / n) for i in q)], z1 - z0, m, b, 3)
for a in (90, 270): arc(34.5, 40.2, a - 17, a + 17, 21.6, 27.2, STEEL, 1.3)
# ---- neck and handle, raised a few degrees like the real thing
first = len(PARTS)
A = (0, 0, 15.5)
def turn(keys, m, seg=56, angle=40, steps=5):
    """Lathe a smooth profile along +x through (x, radius) keys."""
    at = curve([(x, r) for x, r in keys]); xs = [a[0] + (b[0] - a[0]) * i / steps for a, b in zip(keys, keys[1:]) for i in range(steps)] + [keys[-1][0]]
    return lathe("+x", A, [(at(x)[0], x) for x in xs], m, seg, angle)
turn([(31, 13.2), (35, 11.6), (41, 9.4), (50, 8.8), (58, 9.4)], STEEL)
lathe("+x", A, [(9, 57), (12.6, 57.6), (13.4, 58.6), (13.4, 61.4), (12.7, 62.2), (12.7, 71.4), (13.5, 72.2), (13.8, 73.2), (13.8, 75.4), (13.2, 76.2), (12, 76.2)], STEEL, 64, 25)
turn([(76.0, 12.9), (78, 13.6), (90, 13.2), (104, 13.9), (128, 16.4), (152, 17.2), (172, 16.2), (183, 14.6)], WALNUT, 72)
lathe("+x", A, [(13.6, 182.8), (14.9, 183.2), (15.2, 184.2), (15.2, 188.4), (14.4, 190), (12, 191.2), (6, 192), (0, 192.2)], STEEL, 64, 25)
lathe("+x", A, [(2.2, 192.0), (2.2, 192.7), (1.7, 193), (0, 193)], BRASS, 20)
from mathutils import Matrix
tilt = Matrix.Translation((33, 0, 15.5)) @ Matrix.Rotation(math.radians(-3.5), 4, "Y") @ Matrix.Translation((-33, 0, -15.5))
for o in PARTS[first:]: o.data.transform(tilt)
finish("portafilter", arg("--out"), arg("--renders"), cull=True)
