"""Industrial single-needle lockstitch machine after the Juki DDL-8700 (KEV-553): the head on its cast bed, no thread. No brand name.

  blender -b -P blender/models/sewing_machine.py -- --out OUT.glb [--renders DIR]
Sizes (mm): bed 477 x 178 and 255 needle to pillar (dealer spec); everything else is measured from two straight-on photos at
0.38 mm per pixel, which agree with both. Back and small parts follow Juki's manual and parts list.
While modelling: needle at x = 0, y = 0; bed top z = 0; the operator sits at -y. Moved to stand on z = 0 at the end.
Left off because they bolt to the table, not the head: belt cover, bobbin winder, thread stand, oil pan.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj, knurl_lean as knurl
from mathutils import Matrix

PAINT = mat("enamel", "b9b8b1", rough=0.36)                     # thick, slightly pebbled paint; greyed because the site light is strong and warm
PLASTIC = mat("plastic", "c4c2ba", rough=0.42)
CHROME = mat("steel", "c6c8cb", metal=1, rough=0.2)
PLATE = mat("plate", "a9acb0", metal=1, rough=0.34)            # brushed needle plate
CAST = mat("cast", "98938b", metal=0.85, rough=0.5)            # presser foot
BRASS = mat("brass", "b98a3e", metal=1, rough=0.3)
BLACK = mat("black", "17181a", rough=0.42)
RUBBER = mat("rubber", "1a1b1d", rough=0.7)
DARK = mat("dark", "08090a", rough=0.9)
INK = mat("ink", "2a2c2f", rough=0.6)
GREY = mat("grey", "b9babb", rough=0.5)
STRIP = mat("strip", "77797b", rough=0.5)
YELLOW = mat("yellow", "e9b41c", rough=0.5)
WHITE = mat("white", "f0efea", rough=0.55)
RED = mat("red", "c23a26", rough=0.5)
OIL = mat("oil", "c9a558", rough=0.25)
CLEAR = mat("cover", "e8edf0", rough=0.05, coat=0.5)
next(n for n in CLEAR.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.3
CHIP = mat("chip", "77797b", metal=0.6, rough=0.5)             # primer and iron where paint has been knocked off

def weighted(o):
    """Let big flat faces keep flat shading and give the bend to the small faces round their edges."""
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("n", "WEIGHTED_NORMAL"); m.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier="n"); return o
def spline(P, k=4):
    """Points along a smooth curve through P (any number of coordinates each)."""
    out = []; n = len(P)
    for i in range(n - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for j in range(k):
            t = j / k
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [tuple(P[-1])]
def wire(P, r, m, seg=8, k=5, smooth=True):
    """Bent wire through any number of points, with closed ends."""
    P = [Vector(p) for p in (spline(P, k) if smooth else P)]; rings = []; side = None
    for i, c in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        side = (side - d * side.dot(d)).normalized() if side else d.orthogonal().normalized(); up = d.cross(side)
        rings.append([c + (side * math.cos(TAU * j / seg) + up * math.sin(TAU * j / seg)) * r for j in range(seg)])
    return loft(rings, m, 60)
def strip(P, t, m, bevel=0.5):
    """Flat bar bent along a path in the y-z plane. P rows: (y, z, x0, x1); t = thickness."""
    P = spline(P, 5); rings = []
    for i, (y, z, x0, x1) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; d = Vector((b[0] - a[0], b[1] - a[1])).normalized(); n = Vector((-d.y, d.x)) * t / 2; e = bevel
        rings.append([(x, y + n.x * s, z + n.y * s) for x, s in ((x0, 1 - 2 * e / t), (x0 + e, 1), (x1 - e, 1), (x1, 1 - 2 * e / t), (x1, 2 * e / t - 1), (x1 - e, -1), (x0 + e, -1), (x0, 2 * e / t - 1))])
    return loft(rings, m, 35)
def stadium(w, h, seg=8):
    P = rrect(w, h, min(w, h) / 2, seg); return [p for p, q in zip(P, P[1:] + P[:1]) if math.dist(p, q) > 1e-4]
def screw(axis, c, r, m=BLACK, cross=False, turn=0.5, h=1.6):
    lathe(axis, c, [(r, -1), (r, h * 0.55), (r * 0.8, h * 0.9), (r * 0.4, h), (0, h)], m, 24)
    for a in ((turn, turn + math.pi / 2) if cross else (turn,)):
        w, l = r * 0.13, r * (0.55 if cross else 0.93); ca, sa = math.cos(a), math.sin(a)
        prism(axis, frame(axis, c)(0, 0, h * (0.9 if cross else 0.62)), [(u * ca - v * sa, u * sa + v * ca) for u, v in ((-l, -w), (l, -w), (l, w), (-l, w))], h * (0.16 if cross else 0.44), DARK, 0)

# ---- the casting: arm, head, and pillar, skinned front to back
FY, BY, TOP, FOOT = -38.0, 48.0, 216.0, 61.0
def smooth(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def seam(z): return -20 - 15 * (z - FOOT) / (TOP - FOOT)         # where the face plate meets the casting
def front(z, x=0): return FY + 21 * max(0, (135 - z) / 74) ** 1.5 * (1 - smooth((x - 15) / 35))        # the head narrows toward the needle
def back(z, x=0): return BY - 12 * max(0, (110 - z) / 49) ** 1.5 * (1 - smooth((x - 15) / 35))
KEYS = [(8, 61, 8, 61), (18, 63.5, 18, 63.5), (27, 74, 27, 74), (34, 87, 34, 87), (40, 100, 40, 100), (46, 112, 43, 120), (58, 121, 50, 139), (74, 125.5, 64, 153), (92, 126.5, 84, 163),
        (120, 126, 112, 169), (160, 125, 160, 170), (198, 124, 215, 170), (222, 119, 245, 167), (240, 105, 258, 156), (250, 84, 264, 132), (254, 60, 268, 100), (256, 30, 273, 50), (257, 8, 277, 14), (254, -2, 280, -2)]
LINE = [(seam(FOOT), FOOT, seam(FOOT), FOOT, 6, 0)] + [(*q, 6 if i < 14 else 5, 1) for i, q in enumerate(spline(KEYS, 4))]     # x, z, front x, front z, rounding, kind
LINE += [(x, z, x, z, 8, 2) for x, z in [(399, -2), (398, 8), (395, 100)] + [(386 + 9 * math.cos(a * math.pi / 12), 207 + 9 * math.sin(a * math.pi / 12)) for a in range(7)]] + [(seam(TOP), TOP, seam(TOP), TOP, 8, 3)]
def inward(i):
    if LINE[i][5] == 0: return Vector((0, 1))
    if LINE[i][5] == 3: return Vector((0, -1))
    if LINE[i][1] < 0: return Vector((-1 if LINE[i][0] > 300 else 1, 0))
    a, b = LINE[i - 1], LINE[(i + 1) % len(LINE)]; d = Vector((b[0] - a[0], b[1] - a[1])).normalized(); return Vector((-d.y, d.x))
NORM = [inward(i) for i in range(len(LINE))]
def at(i, y):
    x, z, fx, fz, r, kind = LINE[i]; p = Vector((x, z)); f = Vector((fx, fz)); u, v = y - FY, BY - y
    if (p - f).length > 0.01:
        p = f + (p - f) * min(1, u / 26)
        if u < 4: p -= (f - Vector((x, z))).normalized() * -1.1 * (1 - u / 4) ** 2 * min(1, (f - Vector((x, z))).length / 10) * -1      # soften the crease
        blend = max(0, 1 - (f - Vector((x, z))).length / 14)
    else: blend = 1
    if u < r: p += NORM[i] * (r - math.sqrt(max(0, r * r - (r - u) ** 2))) * blend
    if v < r: p += NORM[i] * (r - math.sqrt(max(0, r * r - (r - v) ** 2)))
    return (p.x, y, p.y)
def curve_in(r): return [r * (1 - math.cos(math.pi / 2 * k / 6)) for k in range(7)]
YS = [FY + q for q in curve_in(8)] + [FY + 18, FY + 26, 10] + [BY - q for q in curve_in(8)[::-1]]
bm = bmesh.new(); R = [[bm.verts.new(at(i, y)) for i in range(len(LINE))] for y in YS]; n = len(LINE)
for a, b in zip(R, R[1:]):
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
bm.faces.new(R[0]); bm.faces.new(R[-1])
def slice_at(co, no, test=lambda f: True):
    fs = [f for f in bm.faces if test(f)]; g = fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, dist=1e-4)
for x in (50, 43, 36, 29, 22, 15): slice_at((x, 0, 0), (1, 0, 0), lambda f: max(v.co.x for v in f.verts) < 400)
for z in range(66, 137, 6): slice_at((0, 0, z), (0, 0, 1), lambda f: f.calc_center_median().x < 50)
for v in bm.verts:
    if v.co.x < 50.01 and v.co.z < 135:
        t = (v.co.y - FY) / (BY - FY); f, b = front(v.co.z, v.co.x), back(v.co.z, v.co.x); v.co.y = f + (b - f) * t
body = _obj(bm, PAINT, angle=40)
slot = box(-16.4, -11.6, -60, -14, 147, 230, DARK, 0); spring_slot = box(-4.6, -0.4, -60, -22, 104, 134, DARK, 0)       # take-up lever slot runs over the top edge
body.data.materials.append(DARK); cut(body, slot, spring_slot); weighted(body)
box(-16.6, -11.4, -16, -13.6, 146, 212, DARK, 0); box(-4.8, -0.2, -24, -21.6, 103, 135, DARK, 0)

# ---- face plate, on a dark gasket. Its fittings are built flat at x = 0, then laid onto its slope
def face_line(g):
    zs = [FOOT + q for q in curve_in(6)] + list(range(72, 206, 6)) + [TOP - q for q in curve_in(8)[::-1]]; f, b = [], []
    for z in zs:
        u, v = z - FOOT, TOP - z; c = 6 - math.sqrt(max(0, 36 - (6 - u) ** 2)) if u < 6 else 8 - math.sqrt(max(0, 64 - (8 - v) ** 2)) if v < 8 else 0
        f.append((front(z) + c, z)); b.append((back(z) - c, z))
    P = f + b[::-1]; yc, zc = 8, 138
    return [(yc + (y - yc) * (1 - g / 38), zc + (z - zc) * (1 - g / 77)) for y, z in P]
def plate_ring(g, w): return [(seam(z) - w, y, z) for y, z in face_line(g)]
weighted(loft([plate_ring(0.9, -0.5), plate_ring(0.9, 0.9)], DARK))
weighted(loft([plate_ring(1.2, 0.5), plate_ring(0, 0.9), plate_ring(0, 5), plate_ring(0.5, 7), plate_ring(1.8, 8.6), plate_ring(3.8, 9.5), plate_ring(7, 10)], PAINT, 45))
start = len(PARTS)
badge = [(27, 26), (-27, 26), (-30, 22), (-28, -14), (-24, -18), (0, -27), (24, -18), (28, -14), (30, 22)]
def shield(k): return [(u * k, v * k) for u, v in badge]
prism("-x", (0.6, 6, 164), shield(1.0), 1.5, CHROME, 0.6); prism("-x", (-0.8, 6, 164), shield(0.9), 0.25, GREY, 0)
for i in range(5): box(-1.7, -0.8, 6 - 9 + i * 4.5 - 1, 6 - 9 + i * 4.5 + 1, 164 - 21 + abs(i - 2) * 1.8, 164 + 22.4, CHROME, 0.3, 1)
for y, z in ((10, 113), (-6, 87)):                              # rubber plugs over the needle bar screws
    lathe("-x", (0, y, z), [(8, -0.5), (8, 0.25), (7.2, 0.25)], INK, 40); lathe("-x", (0, y, z), [(7.2, 0), (7.2, 0.6), (6.6, 1.1), (0, 1.3)], RUBBER, 40)
for y, z in ((25, 73), (-6.5, 71)): lathe("-x", (0, y, z), [(5.6, -0.5), (5.6, 0.2), (4.6, 0.2)], INK, 32); screw("-x", (0.2, y, z), 4.4, BLACK, True, 0.4, 2.2)
screw("-x", (0.2, 6, 201), 4, BLACK, True, 0.9, 2)
for o in PARTS[start:]:
    for v in o.data.vertices: v.co.x += seam(v.co.z) - 10

# ---- bed: slab, needle plate, slide plate, cast skirt
def dee(g=0.0):
    r = 26 - g; return [(-9 + g, -r)] + [(8 + r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(-90, 91, 6)] + [(-9 + g, r)]
bed = prism("+z", (168.5, -3, -9), rrect(477, 178, 17, 8), 9, PAINT, 1.8, 3)
well = [(-90, -26)] + dee()[1:-1] + [(-90, 26)]
cut(bed, prism("+z", (0, 0, -2.2), well, 6, DARK, 0), lathe("+z", (43, -14, -2), [(0, 0), (12, 0), (12, 6), (0, 6)], DARK, 48))
prism("+z", (0, 0, -2.5), [(max(x, -69.6), y) for x, y in well], 0.4, DARK, 0)
np = prism("+z", (0, 0, -2.2), dee(0.25), 2.2, PLATE, 0.25, 1)
cut(np, *[prism("+z", (x, 0, -1.6), stadium(w, l), 4, DARK, 0) for x, w, l in ((-3.6, 2.0, 25), (3.6, 2.0, 25))], prism("+z", (0, 0, -1.6), stadium(1.7, 1.75), 4, DARK, 0),
    *[box(x - 0.17, x + 0.17, -math.sqrt(max(0, 25.7 ** 2 - (x - 8) ** 2)) - 1, math.sqrt(max(0, 25.7 ** 2 - (x - 8) ** 2)) + 1, -0.3, 1, DARK, 0) for x in (10, 16, 19.2, 22.4, 25.6)])
for x in (-3.6, 3.6):                                          # feed dogs: rows of small teeth in the slots
    for i in range(15):
        y = -10.5 + i * 1.5; hull([(x + s * 0.75, y + d, z) for s in (-1, 1) for d, z in ((-0.7, -1.5), (0.7, -1.5), (0.7, 0.0), (0.5, 0.55))], CHROME, 0)
for y in (-19, 19): lathe("+z", (13, y, -0.05), [(3.9, 0), (3.9, 0.12), (3.4, 0.12)], INK, 28); lathe("+z", (13, y, -0.1), [(3.4, 0), (3.4, 0.35), (2.9, 0.55), (0, 0.6)], CHROME, 28); prism("+z", (13, y, 0.42), [(-2.6, -0.4), (2.6, -0.4), (2.6, 0.4), (-2.6, 0.4)], 0.25, DARK, 0)
slide = prism("+z", (-39.6, 0, -2.2), rrect(60.4, 51.4, 0.8, 2), 2.15, PLATE, 0.25, 1)
cut(slide, prism("+z", (-54, 0, -0.8), stadium(5, 12), 4, DARK, 0))
for x, y in ((-24, -9), (-24, 9)): disc("+z", (x, y, -0.3), 1.1, 0.45, CHROME, 0.1, 16)
lathe("+z", (43, -14, -2), [(11.8, 0), (11.8, 1.9), (11.5, 2.05), (0, 2.05)], CHROME, 48)
for a in (0.5, 0.5 + math.pi): screw("+z", (43 + 6.2 * math.cos(a), -14 + 6.2 * math.sin(a), 0), 2.9, BLACK, False, a + 1, 0.7)
for a in (2.1, 5.2): disc("+z", (43 + 6 * math.cos(a), -14 + 6 * math.sin(a), 0), 1.3, 0.14, DARK, 0.05, 16)
for x, y in ((213, 0), (135, -72), (-28, -80), (-28, 72)): lathe("+z", (x, y, 0.02), [(1.9, 0), (1.9, 0.08), (0, 0.08)], DARK, 20)      # threaded holes for guides
SKIRT = spline([(-54, -8), (-50, -17), (-40, -23), (-26, -31), (-14, -41)], 4) + [(-10, -45), (4, -45), (6, -41)] + spline([(8, -35), (13, -29.5), (22, -28.5), (31, -31.5), (37, -38)], 4) + [(42, -45), (379, -45), (379, -8)]
for y0 in (-79, 65): prism("-y", (0, y0 + 8, 0), SKIRT, 8, PAINT, 1.2, 2)
box(-44, 379.6, -72, 58, -22, -8.5, DARK, 0); box(44, 378, -72, 66, -44, -20, DARK, 0)
box(377, 385, -74, 68, -43, -8.5, BLACK, 1.5); box(385, 397, -62, 56, -24, -8.5, PAINT, 2)      # end wall and hinge pad
for x in (60, 350): disc("-z", (x, -40, -44), 5, 0.9, RUBBER, 0.3, 24)

# ---- needle bar, presser bar, foot, finger guard
lathe("-z", (0, 0, FOOT + 2), [(5.6, 0), (5.6, 6), (4.9, 7), (4.9, 9.2), (0, 9.2)], BRASS, 36)
wire([(0, -4.6, 54.8), (4, -4.4, 54.6), (5.6, 0, 54.4), (3, 4.8, 54.6), (-3, 4.8, 54.6), (-5.6, 0, 54.6), (-4, -5, 54.6), (0, -8.5, 54.4), (3, -9.5, 53), (1.5, -10.5, 51.6), (-1.5, -9, 52)], 0.55, CHROME, 7, 4)
lathe("-z", (0, 0, 54), [(3.62, 0), (3.62, 9.2), (3.3, 9.8), (0, 9.8)], CHROME, 32)
lathe("-z", (0, 0, 51), [(3.7, 0), (4.4, 0.3), (4.4, 4.8), (3.7, 5.2)], CHROME, 32); screw("+x", (3.4, 0, 48), 2, CHROME, False, 0.2, 2.6)
lathe("-z", (0, 0, 44.5), [(1.0, 0), (1.0, 9), (0.55, 10.5), (0.5, 24), (0.32, 26.5), (0, 28)], CHROME, 16)                                         # needle
PY = 14.5
lathe("-z", (0, PY, FOOT + 2), [(5.4, 0), (5.4, 15), (4.9, 15.8), (0, 15.8)], CAST, 32)
lathe("-z", (0, PY, 50), [(3.95, 0), (3.95, 22), (0, 22)], CHROME, 28)
shank = hull([(x, y, z) for x in (-4.6, 4.6) for y, z in ((PY + 4.7, 28), (PY - 4.7, 28), (PY - 4.7, 14.5), (PY - 2.5, 11), (PY + 4.7, 13.5))], CAST, 0.7)
hull([(x, y, z) for x in (-3.4, 3.4) for y, z in ((PY + 1.5, 14.5), (PY - 4.4, 15), (PY - 9.2, 6.2), (PY - 8.4, 2.4), (PY - 5, 2.4), (PY - 2.4, 6.5))], CAST, 0.7)
screw("-x", (-4.4, PY, 21.5), 4.1, BLACK, False, 1.0, 3)
for s in (-1, 1):                                              # sole: hinge ears, heel, and two toes that curl up
    hull([(s * a, y, z) for a in (3.6, 5.6) for y, z in ((PY - 10.6, 1.8), (PY - 9.2, 6.8), (PY - 6.2, 6.8), (PY - 4.6, 1.8))], CAST, 0.6)
    lathe("+x" if s > 0 else "-x", (s * 5.4, PY - 7.6, 4.6), [(1.7, 0), (1.7, 0.5), (1.3, 0.8), (0, 0.8)], CHROME, 20)
    toe = spline([(2, 0.5, 2.1), (-3, 0.5, 1.9), (-7, 1.1, 2.3), (-11, 2.9, 3.9), (-15, 5.6, 6.4)], 4); w = lambda y: 5.9 - max(0, (-9 - y) / 4) ** 2 * 1.6
    loft([[(s * 1.25, y, a), (s * w(y), y, a), (s * w(y), y, b - 0.3), (s * (w(y) - 0.5), y, b), (s * 1.6, y, b), (s * 1.25, y, b - 0.3)] for y, a, b in toe], CAST, 35)
hull([(x, y, z) for x in (-5.9, 5.9) for y, z in ((1.8, 0.5), (1.8, 2.1), (14, 2.2), (17.5, 1.9), (17.5, 1.3), (15, 0.5))], CAST, 0.4)
wire([(-4.8, PY - 3, 15.4), (-7.4, 7, 15.6), (-7.6, -4, 15.2), (-7.2, -9.4, 14.6), (-5.4, -10.6, 14.4), (5.4, -10.6, 14.4), (7.2, -9.6, 14.2), (7.3, -9.4, 10.5), (6.6, -8.2, 7.4), (4.8, -4.6, 7)], 0.85, BLACK, 8, 4)
box(-5.4, 5.2, PY - 5.6, PY - 2.4, 14.4, 16.4, BLACK, 0.5)

# ---- top of the head: pressure screw, plugs, thread rod, oil window
lathe("+z", (-5, PY, TOP - 1), [(9.6, 0), (9.6, 1.4), (0, 1.4)], INK, 40)
knurl("+z", (-5, PY, TOP), 8.6, 0.7, 30, 0.4, 9, PLASTIC); lathe("+z", (-5, PY, TOP), [(7.4, 8.6), (6.2, 9.2)], PLASTIC, 36)
lathe("+z", (-5, PY, TOP), [(6.2, 8)] + [(5.4 + 0.7 * (k % 2), 9 + k * 0.62) for k in range(18)] + [(5.5, 21), (5.5, 23)], PLASTIC, 36, 20)
knurl("+z", (-5, PY, TOP), 8.6, 0.7, 30, 22.4, 30, PLASTIC); lathe("+z", (-5, PY, TOP), [(7.4, 29.6), (4.4, 30), (4, 28.4), (0, 28.4)], PLASTIC, 36)
lathe("+z", (-5, PY, TOP), [(5.3, 22.4), (8.2, 22.4)], PLASTIC, 36)
for x, y, r in ((0, -3.5, 5.6), (24, 0, 8.4), (16, 19, 5), (52, 17, 5)):
    lathe("+z", (x, y, TOP), [(r + 0.7, -0.5), (r + 0.7, 0.15), (r, 0.15)], INK, 36); lathe("+z", (x, y, TOP), [(r, 0), (r, 0.8), (r - 0.7, 1.5), (r * 0.5, 1.8), (0, 1.8)], RUBBER, 36)
screw("+z", (28, -20, TOP - 0.3), 3.6, BLACK, True); lathe("+z", (360, -14, TOP), [(1.8, 0), (1.8, 0.1), (0, 0.1)], DARK, 20)
lathe("+z", (108, 0, TOP - 1), [(3.4, 0), (3.4, 1.8), (2.4, 2.4), (2.4, 53), (1.8, 54.4), (0, 54.4)], CHROME, 24)
for w, m in ((2.2, CHROME), (3.6, CHROME)): lathe("-y", (108, 0, 257), [(0, w), (3, w), (6.6, w - 0.5), (6.8, w), (3, w + 0.6), (0, w + 0.6)], m, 36)
lathe("-y", (108, 0, 257), [(4.4, 4), (4.4, 4.6), (3.4, 6.6), (2.6, 7), (0, 7)], BLACK, 24); screw("-y", (108, -7, 257), 2.4, CHROME, False, 0.3, 1.2)
disc("-y", (108, -2.2, 247), 0.9, 0.3, DARK, 0.05, 12)
OX = 297
lathe("+z", (OX, 5, TOP - 1), [(15.4, 0), (15.4, 1.3), (14.4, 1.9), (13.4, 1.9), (13, 1.2), (0, 1.2)], CHROME, 56); disc("+z", (OX, 5, TOP + 0.2), 12.4, 0.5, OIL, 0.1, 48)
lathe("+z", (OX, 5, TOP), [(13.3, 0.9), (13.3, 2.6)] + [(13.3 * math.cos(a), 2.6 + 5.6 * math.sin(a)) for a in (0.25, 0.5, 0.75, 1.0, 1.25)] + [(0, 8.2)], CLEAR, 48, 60)
for i in range(6):
    a = TAU * i / 6; c, s = math.cos(a), math.sin(a)
    hull([(OX + c * r - s * t, 5 + s * r + c * t, TOP + z) for r, z in ((13.4, 1.2), (12.9, 4), (8.2, 8.4), (7.8, 6)) for t in (-1.3, 1.3)], CLEAR, 0.4, 1)

# ---- thread path on the operator's side: guides, take-up lever and its guard, tension
def link(c, l, w, m, up, axis="-y", t=1.6):
    """Flat guide plate with an eye at each end."""
    o = prism(axis, c, stadium(w, l) if up else stadium(l, w), t, m, 0.35); e = l / 2 - w / 2; h = w * 0.24
    return cut(o, *[lathe(axis, frame(axis, c)(0 if up else s * e, s * e if up else 0, -2), [(0, 0), (h, 0), (h, 8), (0, 8)], m, 20) for s in (-1, 1)])
g = link((15.5, FY - 3.4, 215), 38, 7.4, CHROME, True); g.data.transform(Matrix.Translation((15.5, 0, 200)) @ Matrix.Rotation(-0.14, 4, "Y") @ Matrix.Translation((-15.5, 0, -200)))
lathe("-y", (15.5, FY, 200), [(3, -2), (3, 3.6)], CHROME, 24); screw("-y", (15.5, FY - 4.8, 200), 3, CHROME, False, 0.8, 1.4)
prism("-y", (16, FY + 0.4, 138), stadium(33, 11), 2.4, PAINT, 0.7)                 # raised pad for the middle guide
o = prism("-y", (15, FY - 2, 138), stadium(30, 8), 1.7, CHROME, 0.4); cut(o, prism("-y", (11, FY + 2, 138), stadium(13, 2.8), 9, CHROME, 0))
screw("-y", (22.5, FY - 3.6, 138), 3.7, BLACK, False, 0.4, 2)
wire([(3, FY - 3, 138), (-1, FY - 4, 139.5), (-5, FY - 7, 139), (-6.5, FY - 10, 137), (-4.5, FY - 11.5, 135), (-1.5, FY - 9.5, 135.2), (-1.5, FY - 6, 136.4)], 0.95, CHROME, 8, 5)
prism("-y", (-32, FY - 0.2, 143), stadium(20, 7.4), 1.7, CHROME, 0.4); screw("-y", (-37, FY - 1.7, 143), 3.8, BLACK, False, -0.2, 2.6)
wire([(-24, FY - 1.4, 143), (-20, FY - 3.5, 143.5), (-17.5, FY - 8, 142), (-15, FY - 9.5, 139.6), (-12.4, FY - 7, 139.6), (-13, FY - 3.6, 141)], 0.95, CHROME, 8, 5)
lever = strip([(-16, 176, -15.6, -12.4), (-34, 181, -15.6, -12.4), (-43, 186, -15.4, -12.6), (-50, 192, -15.2, -12.8)], 5, CHROME, 0.8)      # take-up lever
lathe("+x", (-15.8, -51.5, 193.5), [(1.5, 0), (3.6, 0), (4, 0.5), (4, 3.1), (3.6, 3.6), (1.5, 3.6), (1.5, 0)], CHROME, 28)
strip([(-17, 215.5, -27, -14.5), (-24, 217, -29, -16), (-27, 223, -31, -17.5), (-28, 236, -33, -19.5), (-33, 242, -34, -20.5), (-46, 243.5, -34, -20.5), (-56, 241, -34, -20.5), (-60.5, 233, -34, -20.5), (-62.5, 205, -33, -20.5),
       (-61, 175, -31, -19), (-57, 148, -28, -17), (-53, 130, -26, -16), (-47, 124, -25, -15), (-40, 126, -25, -15), (-35, 129, -25, -15)], 3.6, PLASTIC, 0.8)        # guard
screw("+z", (-21, -13, TOP + 0.6), 3.4, CHROME, True, 0.2, 1.8); prism("+z", (-21, -14, TOP - 0.4), rrect(11, 12, 3), 1.6, PLASTIC, 0.4)
TX, TZ = 20, 113; T0 = front(TZ, TX)
def T(w): return (TX, T0 - w, TZ)
lathe("-y", T(0), [(15, -5), (15, 0.5), (13.6, 2.4), (12, 2.4)], PAINT, 56); lathe("-y", T(0), [(12, 1.5), (12, 6.5), (11.2, 7.2), (0, 7.2)], BLACK, 48)
for w in (7.6, 10.4): lathe("-y", T(w), [(0, 0), (6, 0), (10.6, 0.3 if w > 9 else 0.9), (11.8, 0 if w > 9 else 1.6), (12, 0.5 if w > 9 else 1.9), (10.6, 1.2 if w > 9 else 1.7), (6, 1.1), (0, 1.1)], CHROME, 56)
lathe("-y", T(11.6), [(0, 0), (9, 0), (9, 1.1), (8.4, 1.6), (0, 1.6)], BLACK, 40)
wire([(TX + (8 - 2.6 * k / 30) * math.cos(TAU * k / 8), T0 - 13.6 - 10.5 * k / 30, TZ + (8 - 2.6 * k / 30) * math.sin(TAU * k / 8)) for k in range(31)], 0.75, CHROME, 7, 2)     # cone spring
lathe("-y", T(8), [(3.2, 0), (3.2, 27), (2.6, 28), (0, 28)], CHROME, 24)
lathe("-y", T(24.2), [(3, 0), (7.6, 0), (7.6, 1.2), (3, 1.2)], BLACK, 32)
knurl("-y", T(25.2), 8.9, 0.8, 28, 0.4, 12.5, PLASTIC); lathe("-y", T(25.2), [(7.8, 12.2), (7.2, 13), (4.2, 13), (4, 12), (2.6, 12)], PLASTIC, 36); lathe("-y", T(25.2), [(3, 0.4), (8.4, 0.4)], PLASTIC, 36)
prism("-y", T(35.9), [(-2.2, -0.35), (2.2, -0.35), (2.2, 0.35), (-2.2, 0.35)], 0.2, DARK, 0)
wire([(TX - 9, T0 - 5, TZ + 7), (TX - 15, T0 - 7, TZ + 11), (TX - 21, T0 - 7.5, TZ + 11), (TX - 25, T0 - 6.5, TZ + 8), (TX - 25.5, T0 - 5, TZ + 5), (TX - 23, T0 - 4, TZ + 5.4)], 0.6, CHROME, 7, 5)      # thread take-up spring
strip([(T0 - 2.6, 121, -5, -0.6), (T0 - 4.8, 112, -5, -0.6), (T0 - 7.6, 103, -5.4, -1.4), (T0 - 6.4, 95, -5.2, -2), (T0 - 1.2, 89, -4.6, -2.6)], 1.1, CHROME, 0.3)          # spring guard
screw("-y", (33, front(107, 33) + 0.4, 107), 2.2, BLACK, False, 0.6, 1.4)

# ---- stitch-length dial
DX, DZ = 370, 122
lathe("-y", (DX, FY, DZ), [(17, -1), (17, 1.8), (16, 2.6), (0, 2.6)], PAINT, 48); lathe("-y", (DX, FY, DZ), [(12, 2), (12, 9)], BLACK, 40)
knurl("-y", (DX, FY - 8, DZ), 24.6, 1.5, 30, 0, 15.4, PLASTIC, 0.68); lathe("-y", (DX, FY - 8, DZ), [(10, 0.4), (23.4, 0.4)], PLASTIC, 56)
lathe("-y", (DX, FY - 8, DZ), [(23.4, 14.8), (22.6, 15.8), (13.4, 19.6), (12.4, 19.8), (6.6, 19.8), (6.2, 19), (6.2, 16.5)], PLASTIC, 72); lathe("-y", (DX, FY - 8, DZ), [(6.3, 17.6), (5.6, 18), (0, 18)], BLACK, 36)
for i in range(51):                                            # 0 to 5 mm on the sloping face, zero at the lower left as photographed
    a = math.radians(205 - i * 5.6); big = i % 10 == 0; r0, r1 = 22.3, 20.2 if big or i % 5 == 0 else 21.2
    P = lambda r, s: (DX + r * math.cos(a) - s * math.sin(a), FY - 8 - 15.95 - (22.6 - r) * 3.8 / 9.2, DZ + r * math.sin(a) + s * math.cos(a))
    q = bmesh.new(); f = q.faces.new([q.verts.new(P(r, s)) for r, s in ((r0, -0.17), (r0, 0.17), (r1, 0.17), (r1, -0.17))]); f.normal_update()
    if f.normal.y > 0: f.normal_flip()
    _obj(q, INK, recalc=False)
    if big:
        c, s = math.cos(a), math.sin(a); text(str(i // 10), 5.4, INK, lambda u, v: (DX + (17.2 + v) * c + u * s, FY - 8 - 15.97 - (22.6 - 17.2 - v) * 3.8 / 9.2, DZ + (17.2 + v) * s - u * c), (0, -1, 0))
lathe("-y", (372, FY, 151), [(1.7, 0), (1.7, 0.1), (0, 0.1)], DARK, 20)

# ---- reverse lever, name plate, safety label
lathe("+x", (394, -14, 65), [(11, 0), (11, 5), (10, 6), (0, 6)], PAINT, 40); lathe("+x", (394, -14, 65), [(6, 5), (6, 17), (5.4, 17.6), (0, 17.6)], CHROME, 32)
arm = [(408, -4), (420, -4), (423, -8), (422, -30), (415, -52), (405, -63), (392, -66), (300, -66), (292, -63), (290, -57), (293, -52), (300, -50), (388, -50), (398, -44), (404, -32), (406, -14)]
prism("+z", (0, 0, 62), arm, 5.4, PLASTIC, 1.4, 3); lathe("+x", (404, -14, 65), [(8.6, 0), (8.6, 10), (7.6, 11), (0, 11)], PLASTIC, 36); screw("+x", (414.6, -14, 65), 4, BLACK, False, 0.7, 2)
prism("-y", (338, FY, 23), rrect(61, 31, 1.2, 3), 0.7, GREY, 0.2, 1); prism("-y", (338, FY - 0.7, 16), rrect(58, 13.5, 0.6, 2), 0.12, STRIP, 0)
label("DDL-8700", 8.6, INK, "-y", (338, FY - 0.78, 31.5), bold=0.12)
label("1-NEEDLE LOCKSTITCH", 3, WHITE, "-y", (338, FY - 0.9, 18.6)); label("MAX 5500 STI/MIN", 2.6, WHITE, "-y", (338, FY - 0.9, 13.4))
for x in (311.5, 364.5): screw("-y", (x, FY - 0.5, 23), 2, BLACK, False, 0.4, 1.1)
LX, LZ = 300.5, 124
prism("-y", (LX, FY, LZ), rrect(43.5, 62, 2, 4), 0.16, INK, 0); prism("-y", (LX, FY - 0.14, LZ), rrect(42.3, 60.8, 1.6, 4), 0.14, YELLOW, 0)
def mark(u, v, outline, m, lift=0.28, h=0.12): prism("-y", (LX + u, FY - lift, LZ + v), outline, h, m, 0)
def tri(r): return [(-r, -r * 0.62), (r, -r * 0.62), (0, r * 1.1)]
for u in (-8.5, 8.5): mark(u, 22.6, tri(5.2), INK); mark(u, 22.6, tri(3.8), YELLOW, 0.38); mark(u, 23.4, [(-0.35, -1.4), (0.35, -1.4), (0.55, 1.8), (-0.55, 1.8)], INK, 0.48); mark(u, 21.1, rrect(0.9, 0.7, 0.3, 2), INK, 0.48)
for r in range(2):
    for c in range(3): mark(-13 + c * 13, 11.6 - r * 8.6, rrect(11.6, 7.6, 0.7, 2), WHITE); mark(-13 + c * 13 - 1, 11 - r * 8.6, [(-3, -2), (3, -2), (3, -1.2), (0.6, -0.4), (0.6, 2.2), (-0.4, 2.2), (-0.4, -0.4), (-3, -1.2)], INK, 0.38); mark(-13 + c * 13 + 3.8, 13.4 - r * 8.6, rrect(1.7, 1.7, 0.84, 4), INK if r else RED, 0.38)
mark(0, -3, rrect(42.2, 0.5, 0.1, 1), INK)
for u in (-6.5, 11): mark(u, -10, rrect(14.5, 10.5, 0.9, 2), WHITE); mark(u, -10, [(-5, -1.6), (-1, -3), (4.6, -2.2), (5, 0.2), (0.6, 0.8), (2.6, 2.6), (1.4, 3.2), (-2.4, 1.4), (-5, 1)], INK, 0.38); mark(u + 1, -10.6, [(-3.4, -0.8), (3.2, -1), (3.4, -0.2), (-1, 0.4), (-3.4, 0.6)], WHITE, 0.48)
mark(1, -17.2, [(-6, 1), (6, 1), (0, -1.8)], RED)
for c in range(4): mark(-14 + c * 10.2, -24.2, rrect(9.4, 8.6, 0.7, 2), WHITE); mark(-14 + c * 10.2, -24.2, [(-2.6, -2.8), (-1.6, -3), (0.2, -0.6), (2.4, -2.6), (3, -1.8), (1, 0.4), (1.8, 2.8), (0.8, 3), (-0.4, 1), (-2.2, 2)], INK, 0.38)
for v, s in ((-10, "1"), (-24.2, "2")): label(s, 4.4, INK, "-y", (LX - 18.2, FY - 0.42, LZ + v))

# ---- handwheel: a V-belt groove next to the casting and a deep open cup outside
WY, WZ = 5, 156
lathe("+x", (392, WY, WZ), [(41, 0), (41, 5), (39, 6.5), (0, 6.5)], PAINT, 72); lathe("+x", (396, WY, WZ), [(22, 0), (22, 6), (0, 6)], BLACK, 40)
lathe("+x", (400.5, WY, WZ), [(0, 0), (40, 0), (43.2, 0.8), (43.8, 2), (43.8, 4), (43, 5), (34.5, 9.4), (34.5, 12), (43, 16.4), (46.4, 17.2), (48.6, 18.4), (49, 20), (49, 41), (48.2, 42.6), (47, 43), (45.6, 42.4), (45, 41),
      (43.6, 22), (41.5, 19.6), (30, 18.6), (17, 18.6), (14.6, 20), (13.6, 31), (12.6, 32.4), (7.4, 32.4), (7, 31.6), (7, 27), (0, 27)], PLASTIC, 96, 28)
lathe("+x", (400.5, WY, WZ), [(6.4, 26.5), (6.4, 31), (5.8, 31.8), (3.4, 31.8), (3, 31), (3, 28), (0, 28)], CHROME, 32)
for i in range(6):                                             # ribs in the floor of the cup
    a = TAU * (i + 0.5) / 6; c, s = math.cos(a), math.sin(a)
    hull([(400.5 + x, WY + c * r - s * t, WZ + s * r + c * t) for r, x in ((13, 18), (13, 27), (43, 18.6), (43.2, 21.4)) for t in (-1.5, 1.5)], PLASTIC, 0.5, 1)
hull([(400.5 + x, WY - 1 + y, WZ + z) for x in (22, 28) for y in (-2, 4) for z in (14, 13)], PLASTIC, 0.3, 1); screw("+z", (425.5, WY, WZ + 13.6), 2.6, BLACK, False, 0.3, 1.4)

# ---- back: cover plate, hand lifter, plugs
cover = [(391, 203), (391, 142), (388, 139), (312, 119), (305, 119), (301, 123), (300, 134), (296, 138), (229, 140), (225, 144), (225, 199), (229, 203)]
prism("+y", (0, BY - 0.4, 0), [(-x, z) for x, z in cover], 0.9, DARK, 0); prism("+y", (0, BY + 0.3, 0), [(-x * 1 , z) for x, z in cover], 2.2, PAINT, 0.7)
for x, z in ((385, 197), (385, 147), (346, 134.5), (308, 126), (283, 144.5), (231, 146), (231, 197), (283, 197), (334, 197)): screw("+y", (x, BY + 2.3, z), 3.1, BLACK, True, x, 1.6)
prism("+y", (0, BY - 0.6, 0), [(-x, z) for x, z in ((217, 203), (40, 203), (33, 200), (30, 193), (30, 160), (33, 152), (40, 147), (217, 141))], 1.7, PAINT, 1, 3)
LZ2 = 158; L = 6
lathe("+y", (L, BY, LZ2), [(11, -2), (11, 1.4), (10, 2.2), (0, 2.2)], PAINT, 40); lathe("+y", (L, BY, LZ2), [(5, 1), (5, 5)], CHROME, 28)
lathe("+y", (L, BY + 4, LZ2), [(9.2, 0), (9.8, 0.8), (9.8, 9), (9, 10), (0, 10)], CAST, 40); lathe("+y", (L, BY + 4, LZ2), [(0, 0), (9.2, 0)], CAST, 40)
hull([(L + x, BY + y, z) for x, y, z in ((-7, 5, 154), (7, 5, 154), (-7, 13, 154), (7, 13, 154), (-8.5, 9, 116), (8.5, 9, 116), (-8.5, 15, 116), (8.5, 15, 116), (-6, 10, 111), (6, 10, 111), (-6, 15, 111), (6, 15, 111))], CAST, 1.8, 3)
screw("+z", (L, BY + 9, LZ2 + 9.4), 2.8, CHROME, False, 0.3, 1.8); screw("+y", (L, BY + 13.8, LZ2), 3.4, CHROME, False, 0.9, 1)
for x, z in ((38, 134), (27, 118)): lathe("+y", (x, back(z, x), z), [(7, -1), (7, 0.7), (6.2, 1.4), (0, 1.6)], RUBBER, 36)

lathe("+y", (3, back(74), 74), [(8.5, -6), (8.5, 3), (7.6, 4), (4, 4), (3.6, 3), (0, 3)], PAINT, 40)        # boss for the presser bar screw (manual, page 1)
# ---- light wear: knocks along the bed's front edge and left end, scratches where cloth and pins slide
F = Vector((0, -1, 0)); U = Vector((0, 0, 1))
wear((-45, -92, 0), (380, -92, 0), F, U, 1.8, CHIP, 11, 0.45, 90)
wear((407, -70, 0), (407, 60, 0), (1, 0, 0), U, 1.8, CHIP, 12, 0.4, 60); wear((-70, -75, 0), (-70, -30, 0), (-1, 0, 0), U, 1.8, CHIP, 13, 0.5, 22)
import random
rnd = random.Random(5); q = bmesh.new()
for _ in range(34):                                            # hairlines on the two steel plates, mostly along the feed
    x, y = rnd.uniform(-64, 6), rnd.uniform(-21, 14); l = rnd.uniform(3, 12); a = math.pi / 2 + rnd.gauss(0, 0.35); w = 0.05; d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * w
    if abs(x) < 7 or abs(x + 9) < 1.5 or abs(x + 54) < 4 or abs(y + l) > 24: continue
    p = Vector((x, y, 0.12)); q.faces.new([q.verts.new(v) for v in (p - e, p + d * l * 0.5 - e * 1.4, p + d * l, p + d * l * 0.5 + e * 1.4)])
q.normal_update()
for f in q.faces:
    if f.normal.z < 0: f.normal_flip()
_obj(q, GREY, recalc=False)

for o in PARTS: o.data.transform(Matrix.Translation((-168.5, 3, 45)))
C = lambda x, y, z: (x - 168.5, y + 3, z + 45)
finish("sewing-machine", arg("--out"), arg("--renders"), cull=True, views=(("site", (0, -0.62, 0.78)), ("front", (0.02, -1, 0.1)), ("juki", (-0.62, -1, 0.42)), ("above", (0.95, -1, 0.62)), ("rear", (-0.55, 1, 0.5)), ("end", (-1, -0.02, 0.05)),
    ("head", (-0.55, -1, 0.3), C(-5, -20, 160), 100), ("needle", (-0.62, -0.8, 0.9), C(0, 0, 30), 55), ("foot", (-1, -0.02, 0.12), C(0, 5, 30), 45), ("dial", (0.1, -1, 0.15), C(335, -38, 90), 95), ("wheel", (1, -0.7, 0.4), C(420, 5, 150), 85), ("top", (0.3, -0.7, 1), C(30, 0, 216), 75)))
