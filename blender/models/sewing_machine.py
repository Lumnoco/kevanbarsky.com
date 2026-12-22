"""Industrial single-needle lockstitch machine after the Juki DDL-8700 (KEV-553): the head on its cast bed, no thread. No brand name.

  blender -b -P blender/models/sewing_machine.py -- --out OUT.glb [--renders DIR]
Sizes (mm): bed 477 x 178 and 255 needle to pillar (dealer spec); everything else is measured from two straight-on photos at
0.38 mm per pixel, which agree with both. The thread mechanism is measured from iFixit's close-ups (reference/juki/ifx, h28 and h29).
Back and small parts follow Juki's manual and parts list.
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
INLAY = mat("inlay", "b4bcc2", metal=0.3, rough=0.35)
GLOSS = mat("gloss", "121315", metal=0.5, rough=0.22)            # black-chromed rings and springs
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
def bar_along(P, m, e=0.42, seg=16):
    """Rounded bar along a path in the y-z plane. P rows: (y, z, x centre, width across x, thickness)."""
    P = spline(P, 5); rings = []
    for i, (y, z, x, w, t) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; d = Vector((b[0] - a[0], b[1] - a[1])).normalized(); ring = []
        for k in range(seg):
            c, q = math.cos(TAU * (k + 0.5) / seg), math.sin(TAU * (k + 0.5) / seg); u = math.copysign(abs(c) ** e, c) * w / 2; v = math.copysign(abs(q) ** e, q) * t / 2
            ring.append((x + u, y - d.y * v, z + d.x * v))
        rings.append(ring)
    return loft(rings, m, 60)
def ribbon(P, z, h, t, m):
    """Flat ribbon standing on edge, bent along a path seen from above. P rows: (x, y)."""
    P = spline(P, 5); rings = []; e = 0.25
    for i, (x, y) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        rings.append([(x - d.y * v, y + d.x * v, z + q) for v, q in ((-t / 2, -h / 2 + e), (-t / 2, h / 2 - e), (-t / 2 + e, h / 2), (t / 2 - e, h / 2), (t / 2, h / 2 - e), (t / 2, -h / 2 + e), (t / 2 - e, -h / 2), (-t / 2 + e, -h / 2))])
    return loft(rings, m, 40)
def spun(objs, c, deg, axis="Z"):
    p = Matrix.Translation(Vector(c))
    for o in objs: o.data.transform(p @ Matrix.Rotation(math.radians(deg), 4, axis) @ p.inverted())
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
def seam(z): return -24 - 11 * (z - FOOT) / (TOP - FOOT)         # where the face plate meets the casting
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
slot = box(-16.4, -11.6, -60, -14, 147, 208.5, DARK, 0); spring_slot = box(-6.4, -2.2, -60, -22, 116, 142.4, DARK, 0)       # take-up lever slot runs over the top edge
body.data.materials.append(DARK); cut(body, slot, spring_slot); weighted(body)
box(-16.6, -11.4, -16, -13.6, 146, 209.5, DARK, 0); box(-6.6, -2, -24, -21.6, 115, 143.4, DARK, 0)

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
prism("-x", (0.6, 6, 164), shield(1.0), 2.4, PAINT, 0.9, 3); prism("-x", (-1.75, 6, 164), shield(0.89), 0.25, INK, 0); prism("-x", (-1.9, 6, 164), shield(0.875), 0.25, INLAY, 0)
for i in range(7): y = (i - 3) * 2.3; box(-2.32, -2.1, 6 + y - 0.3, 6 + y + 0.3, 164 - 22 + abs(y) * 0.33, 164 + 21, INK, 0)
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

# ---- thread path on the operator's side, after iFixit's close-ups
SX, GZ = -14, 143                                              # take-up slot centre; height of the two ribbon guides
# bump in the casting, with the upright guide: a rod out of a hole, flattened, bent up, two eyes facing sideways
UX, UZ = 19.5, 207
rows = []
for z, k in ((184, -0.6), (188, 0.2), (193, 1.6), (199, 3), (205, 3.6), (211, 3.6), (214.2, 3.1), (215.9, 2.1), (216.6, 0.6)):
    w = 13.4 - k * 0.95 if z < 206 else 9.4 + k * 0.16; rows.append([(UX + w * math.cos(math.pi * a / 12) , FY + 6 - (6 + k) * math.sin(math.pi * a / 12) ** 0.7, z) for a in range(13)] + [(UX - w, FY + 12, z), (UX + w, FY + 12, z)])
loft(rows, PAINT, 60)
lathe("-y", (UX, FY - 3.5, UZ), [(4.4, -1), (4.4, 0.12), (0, 0.12)], DARK, 32)
bar_along([(FY - 1, UZ, UX, 5.4, 5.4), (FY - 6, UZ - 0.2, UX, 5.2, 5.2), (FY - 10, UZ + 1.4, UX, 4.2, 6), (FY - 11.6, UZ + 5, UX, 3.2, 7.4), (FY - 11.4, UZ + 10, UX, 2.9, 7.8), (FY - 10.6, UZ + 18, UX, 2.9, 7.8), (FY - 10.2, UZ + 22, UX, 2.9, 6.6), (FY - 10.1, UZ + 23.6, UX, 2.4, 3.6)], CHROME, 0.6)
for z, y in ((UZ + 6.4, FY - 11.6), (UZ + 18.4, FY - 10.6)):
    for a, q in (("-x", -1.42), ("+x", 1.42)): lathe(a, (UX + q, y, z), [(2.3, -0.2), (2.3, 0.05), (1.9, 0.3), (1.5, 0.12), (1.5, -0.1)], CHROME, 24); lathe(a, (UX + q, y, z), [(1.52, 0), (1.52, 0.09), (0, 0.09)], DARK, 20)
# ribbon guides: one screwed across the face plate seam, one on a raised pad; each ends in an open hook the thread drops into
pad = prism("-y", (17, FY + 0.4, GZ), spline([(-9, 7), (6, 7), (22, 7), (26, 6), (28.2, 2.6), (26.8, -1.6), (23, -5.2), (18, -7), (6, -7), (-6, -7), (-10.4, -5.4), (-12.4, -1.6), (-12.6, 3), (-11.4, 6)], 4), 1.4, PAINT, 0.6, 3)
prism("-y", (-33.4, FY + 0.5, GZ), stadium(20, 11.4), 1.3, PAINT, 0.6, 3)
g = prism("-y", (-33.4, FY - 0.8, GZ), [(9, 3.6), (6, 4.1), (3, 4.6)] + [(-4.6 + 4.6 * math.cos(a), 4.6 * math.sin(a)) for a in [math.pi / 2 + math.pi * k / 12 for k in range(13)]] + [(2, -4.6), (5, -3.6), (7, -1.6), (9, -0.6)], 1.4, CHROME, 0.3)
cut(g, lathe("-y", (-29.4, FY, GZ + 0.4), [(0, 0), (2.3, 0), (2.3, 6), (0, 6)], CHROME, 24))
ribbon([(-26, FY - 1.8), (-22.6, FY - 1.8), (-20.2, FY - 2.6), (-19.2, FY - 5), (-19.8, FY - 7.6), (-22, FY - 8.8), (-25.6, FY - 8.8), (-28.4, FY - 8.2), (-29.6, FY - 7)], GZ + 1, 4.7, 1.3, CHROME)
screw("-y", (-38, FY - 2.1, GZ), 4.2, BLACK, False, math.pi / 2 - 0.1, 2.8)
g = prism("-y", (19.4, FY - 0.9, GZ), stadium(22, 9.4), 1.4, CHROME, 0.35); cut(g, prism("-y", (19.4, FY + 1, GZ), stadium(16.6, 4.4), 8, CHROME, 0))
ribbon([(12.4, FY - 1.95), (8, FY - 1.95), (4.6, FY - 2.4), (2.6, FY - 4.6), (3, FY - 7.4), (5.4, FY - 8.8), (9, FY - 8.8), (12, FY - 8.2), (13.2, FY - 7)], GZ, 4.7, 1.3, CHROME)
lathe("-y", (20.4, FY - 0.6, GZ), [(2.1, 0), (2.1, 2)], BLACK, 20); screw("-y", (20.4, FY - 2.2, GZ), 4, BLACK, False, math.pi / 2 + 0.25, 2.6)
# take-up lever: flat steel arm out of the slot, its eye turned part way toward the operator
bar_along([(-16, 181, SX, 2.6, 7), (-30, 187, SX, 2.6, 6.4), (-41, 193, SX, 2.4, 5.4), (-46, 196, SX, 2.4, 5)], CHROME, 0.5); n1 = len(PARTS)
lathe("+x", (SX - 1.3, -48.6, 197.4), [(2, 0), (4, 0), (4.5, 0.5), (4.5, 2.1), (4, 2.6), (2, 2.6), (2, 0)], CHROME, 32)
lathe("+x", (SX - 1.7, -48.6, 197.4), [(1.3, 0), (2.4, 0), (2.7, 0.3), (2.7, 3.1), (2.4, 3.4), (1.3, 3.4), (1.3, 0)], GLOSS, 28)       # hard bushing the thread runs through
spun(PARTS[n1:], (SX, -45, 197), 42)
# guard: one thick painted bar, up from the top, over, down in front of the slot, and square back into the casting
bar_along([(-27, 214, SX, 11.4, 3.6), (-27.4, 224, SX, 11.4, 3.6), (-27.8, 235, SX, 11.6, 3.8), (-30, 241, SX, 12, 4.4), (-36, 243.6, SX, 12.4, 5), (-50, 244, SX, 12.8, 6), (-58, 242, SX, 13, 6.4), (-62.6, 236, SX, 13, 6.6), (-64.6, 222, SX, 13, 6.8),
    (-65.6, 200, SX, 12.6, 6.8), (-65, 178, SX, 11.4, 6.6), (-63.4, 160, SX, 10, 6.2), (-61.6, 149, SX, 9, 5.8), (-57.6, 142.6, SX, 8.4, 5.2), (-50, 140.6, SX, 8, 4.6), (-42, 140.4, SX, 8, 4.4), (-34, 140.4, SX, 8.4, 4.4)], PAINT, 0.5, 20)
for sx in (-1, 1): box(SX + sx * 5.2 - 0.9, SX + sx * 5.2 + 0.9, -28.9, -23, 217.6, 237, PAINT, 0.7)             # channel edges on the back leg
hull([(SX + x, y, z) for x in (-6, 6) for y, z in ((-29, 215.4), (-9, 215.4), (-9, 217.4), (-29, 218.4))], PAINT, 0.8); screw("+z", (SX, -15, 217.2), 3.6, BLACK, True, 0.2, 2)
lathe("-y", (SX, front(140), 140.4), [(6.4, -1), (6.4, 0.5), (5.6, 1), (0, 1)], PAINT, 32)
# long shallow rib cast into the head below the first guide
loft([[(seam(z) + 7.6 + w * k, front(z, 0) - (h if abs(k) < 0.9 else -0.6), z) for k in (-1, -0.72, -0.4, 0.4, 0.72, 1)] + [(seam(z) + 7.6 + w, front(z) + 4, z), (seam(z) + 7.6 - w, front(z) + 4, z)]
      for z, w, h in ((133.4, 1.2, 0.0), (132, 2.8, 0.5), (129, 3.6, 0.8), (124, 3.9, 0.8), (112, 3.9, 0.8), (100, 3.9, 0.8), (88, 3.9, 0.8), (78, 3.9, 0.8), (72, 3.8, 0.6), (67, 3.6, 0.0))], PAINT, 60)
# thread hook out of the lower slot: straight out, a tight bend, then down and slightly back
bar_along([(-26, 121.4, -4.2, 1.7, 5), (-38, 120.8, -3.8, 1.8, 4.6), (-45, 119.4, -3, 2.2, 3.6), (-49, 116, -2.7, 2.8, 2.6), (-49.6, 111, -2.7, 3.1, 2.1), (-47, 103, -2.8, 3.1, 1.9), (-43.6, 95.6, -3, 2.8, 1.8), (-42.6, 93.4, -3, 1.8, 1.2)], CHROME, 0.6, 12)
# tension: cast boss, black ring, two bright discs, cone spring, fluted knob on a split threaded stud
TX, TZ = 17, 117; T0 = front(TZ, TX) - 0.4
def T(w): return (TX, T0 - w, TZ)
lathe("-y", T(0), [(16, -6), (16, 0.2), (14.8, 1.6), (12, 1.8)], PAINT, 64)
lathe("-y", T(0), [(12.6, 1), (12.6, 4.6), (12, 5.4), (10.6, 5.6), (10.4, 5), (0, 5)], GLOSS, 64)
for w, e in ((5.4, 1), (8.4, -1)): lathe("-y", T(w), [(0, 0), (7, 0), (11, 0.9 - 0.9 * e), (12, 1 - 1 * e), (12.3, 1.4 - 0.9 * e), (12, 1.9 - 0.9 * e), (11, 1.8 - 0.9 * e), (7, 1.0), (0, 1.0)], CHROME if e > 0 else GLOSS, 64)
lathe("-y", T(9.6), [(0, 0), (9.4, 0), (9.8, 0.4), (9.8, 1.2), (9.2, 1.7), (0, 1.7)], GLOSS, 48)
wire([(TX + (8.6 - 2.4 * k / 40) * math.cos(TAU * k / 10), T0 - 12 - 8.6 * k / 40, TZ + (8.6 - 2.4 * k / 40) * math.sin(TAU * k / 10)) for k in range(41)], 0.62, GLOSS, 7, 3)
lathe("-y", T(9), [(3.3, 0), (3.3, 13)], GLOSS, 24)
K, FL = 20.4, 24                                               # knob: flutes run from the back and die out before the smooth front edge
rings = []
for w, rr, d in ((0, 8.6, 0.9), (0.5, 9.3, 1.1), (9.5, 9.4, 1.0), (12, 9.4, 0.35), (13, 9.4, 0), (15, 9.2, 0), (16.3, 8.5, 0), (16.8, 7.6, 0)):
    rings.append([T(K + w) for _ in ()] or [(TX + (rr - d * q) * math.cos(TAU * (i + f) / FL), T0 - K - w, TZ + (rr - d * q) * math.sin(TAU * (i + f) / FL)) for i in range(FL) for f, q in ((0, 0), (0.62, 0), (0.7, 1), (0.92, 1))])
weighted(cut(loft(rings, PLASTIC, 32), lathe("-y", T(K + 6), [(0, 0), (4.1, 0), (4.1, 14), (0, 14)], PLASTIC, 40)))
lathe("-y", T(K + 6.02), [(4.05, 0), (4.05, 0.1), (0, 0.1)], DARK, 32)
stud = lathe("-y", T(K + 6.4), [(0, 0), (3.3, 0)] + [(3.3 - 0.38 * (k % 2), 0.5 + k * 0.4) for k in range(30)] + [(2.8, 13), (0, 13)], CHROME, 32, 20)
cut(stud, box(TX - 0.95, TX + 0.95, T0 - K - 30, T0 - K - 8, TZ - 8, TZ + 8, DARK, 0)); spun([stud], T(0), 0)
# thread take-up spring: black wire, a hairpin off the back ring with one long free end
wire([(TX + 1, T0 - 4, TZ + 12.4), (TX - 5, T0 - 4.6, TZ + 12.2), (7.8, T0 - 5, 129), (4, T0 - 5.6, 125.4), (2.2, T0 - 5.8, 123.6), (1.4, T0 - 5.8, 124.6), (3, T0 - 5.8, 128.6), (4.7, T0 - 5.6, 130.7), (6.6, T0 - 5.4, 130.2), (9, T0 - 5.2, 131), (12.6, T0 - 5.4, 133.1), (16.6, T0 - 5.6, 135.3)], 0.5, GLOSS, 7, 4)
prism("-y", (33.4, front(108, 33) + 0.8, 108), stadium(5.4, 3), 0.9, DARK, 0)
# hand warning beside the slot
W0 = (-26.4, FY, 191)
def tri3(k): return [(-7.2 * k, -5.2 * k), (-6.5 * k, -5.9 * k), (6.5 * k, -5.9 * k), (7.2 * k, -5.2 * k), (0.55 * k, 6.6 * k), (-0.55 * k, 6.6 * k)]
for k, m, w in ((0.94, YELLOW, 0), (0.86, INK, 0.12), (0.67, YELLOW, 0.24)): prism("-y", (W0[0], FY - w, W0[2]), tri3(k), 0.16, m, 0)
for o in ([(-0.5, 2.4), (0.5, 2.4), (0.5, 1.5), (1.1, 1.5), (0, 0.4), (-1.1, 1.5), (-0.5, 1.5)], [(-2.5, -0.6), (-0.4, -0.3), (0.4, 0.1), (2.2, -0.2), (2.4, -1.9), (0.6, -2.2), (-0.7, -2.1), (-2, -1.8), (-0.8, -1.4), (-2.6, -1.2), (-0.8, -0.95)], [(-0.7, -2.6), (-0.4, -3.2), (-0.1, -2.6), (-0.4, -2.3)], [(0.3, -2.7), (0.6, -3.3), (0.9, -2.7), (0.6, -2.4)]): prism("-y", (W0[0], FY - 0.38, W0[2]), o, 0.14, INK, 0)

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
label("1-NEEDLE LOCKSTITCH", 4.2, INK, "-y", (338, FY - 0.78, 31), bold=0.05); label("MAX SPEED 5500 STI/MIN", 3, WHITE, "-y", (338, FY - 0.9, 16))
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
wheel = lathe("+x", (400.5, WY, WZ), [(0, 0), (40, 0), (43.2, 0.8), (43.8, 2), (43.8, 4), (43, 5), (34.5, 9.4), (34.5, 12), (43, 16.4), (46.4, 17.2), (48.6, 18.4), (49, 20), (49, 41), (48.2, 42.6), (47, 43), (45.6, 42.4), (45, 41),
      (44, 35), (43, 33.6), (40, 32.6), (38.6, 31), (36.4, 22), (34.6, 20), (32.4, 19.4), (15, 19.4), (12.6, 20.4), (11.8, 23), (11.4, 31), (10.4, 32), (7.4, 32), (7.2, 31), (7.2, 14), (0, 14)], PLASTIC, 96, 28)
def arc_slot(a0, a1, r, w, k=8):
    """Kidney-shaped hole round the wheel's centre, with round ends. Degrees, mm."""
    A = [math.radians(a0 + (a1 - a0) * i / k) for i in range(k + 1)]; out = [((r + w / 2) * math.cos(a), (r + w / 2) * math.sin(a)) for a in A]
    out += [(r * math.cos(A[-1]) + w / 2 * math.cos(A[-1] + math.pi * i / 6), r * math.sin(A[-1]) + w / 2 * math.sin(A[-1] + math.pi * i / 6)) for i in range(1, 6)]
    out += [((r - w / 2) * math.cos(a), (r - w / 2) * math.sin(a)) for a in A[::-1]]
    return out + [(r * math.cos(A[0]) - w / 2 * math.cos(A[0] + math.pi * i / 6), r * math.sin(A[0]) - w / 2 * math.sin(A[0] + math.pi * i / 6)) for i in range(1, 6)]
HOLES = [arc_slot(8, 42, 18.6, 5), arc_slot(138, 172, 18.6, 5)]
weighted(cut(wheel, *[prism("+x", (400.5 + 12.5, WY, WZ), h, 14, DARK, 0) for h in HOLES]))
for h in HOLES: prism("+x", (400.5 + 12.6, WY, WZ), h, 0.2, DARK, 0)
lathe("+x", (400.5, WY, WZ), [(7.1, 14.1), (7.1, 30.6), (6.6, 31.2), (4, 31.2), (3.6, 30.6), (3.6, 16), (0, 16)], CAST, 40)       # steel hub
prism("+x", (400.5 + 19.2, WY, WZ), [(-8, -18), (-4, -19), (1, -18.6), (6, -16.8), (6.6, -13.8), (13.6, -16), (9.6, -22), (8.4, -19.8), (2, -22), (-3, -22.8), (-8, -22)], 0.6, PLASTIC, 0.25)       # turning-direction arrow, cast in

# ---- back: cover plate, hand lifter, plugs
cover = [(391, 203), (391, 142), (388, 139), (312, 119), (305, 119), (301, 123), (300, 134), (296, 138), (229, 140), (225, 144), (225, 199), (229, 203)]
prism("+y", (0, BY - 0.4, 0), [(-x, z) for x, z in cover], 0.9, DARK, 0); prism("+y", (0, BY + 0.3, 0), [(-x * 1 , z) for x, z in cover], 2.2, PAINT, 0.7)
for x, z in ((385, 197), (385, 147), (346, 134.5), (308, 126), (283, 144.5), (231, 146), (231, 197), (283, 197), (334, 197)): screw("+y", (x, BY + 2.3, z), 3.1, BLACK, True, x, 1.6)
prism("+y", (0, BY - 0.6, 0), [(-x, z) for x, z in ((217, 203), (40, 203), (33, 200), (30, 193), (30, 160), (33, 152), (40, 147), (217, 141))], 1.7, PAINT, 1, 3)
LZ2 = 158; L = 6
lathe("+y", (L, BY, LZ2), [(11, -2), (11, 1.4), (10, 2.2), (0, 2.2)], PAINT, 40); lathe("+y", (L, BY, LZ2), [(5, 1), (5, 5)], CHROME, 28)
lathe("+y", (L, BY + 4, LZ2), [(9.2, 0), (9.8, 0.8), (9.8, 9), (9, 10), (0, 10)], PLASTIC, 40); lathe("+y", (L, BY + 4, LZ2), [(0, 0), (9.2, 0)], PLASTIC, 40)
hull([(L + x, BY + y, z) for x, y, z in ((-7, 5, 154), (7, 5, 154), (-7, 13, 154), (7, 13, 154), (-8.5, 9, 116), (8.5, 9, 116), (-8.5, 15, 116), (8.5, 15, 116), (-6, 10, 111), (6, 10, 111), (-6, 15, 111), (6, 15, 111))], PLASTIC, 1.8, 3)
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
    ("head", (-0.62, -1, 0.22), C(-8, -35, 165), 62), ("headfront", (0.03, -1, 0.2), C(0, -40, 165), 68), ("tension", (-0.5, -1, 0.35), C(8, -45, 128), 34), ("needle", (-0.62, -0.8, 0.9), C(0, 0, 30), 55), ("foot", (-1, -0.02, 0.12), C(0, 5, 30), 45), ("dial", (0.1, -1, 0.15), C(335, -38, 90), 95), ("wheel", (1, -0.25, 0.12), C(420, 5, 156), 62), ("top", (0.3, -0.7, 1), C(30, 0, 216), 75)))
