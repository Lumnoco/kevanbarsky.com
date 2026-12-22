"""35 mm sync-sound film camera after the Panavision Millennium XL2. No brand marks.

  blender -b -P blender/models/cinema_camera.py -- --out OUT.glb [--renders DIR]
Dimensions (mm) come from the drawings in the 2000 Millennium manual (magazine 321 long, lens centre
83 up) and from Panavision's side and top photos, which agree at 0.705 mm per pixel.
Lens axis at x = 0; the film door's front edge is y = 0; the camera's own base is z = 0.
+x is the operator's side (film door, viewfinder), -x the assistant's.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import knurl_lean as knurl                            # 30-odd gripped rings: they were half the file
from mathutils import Matrix

BODY = mat("crinkle", "a09a8b", rough=0.5)                        # cream crinkle paint, greyed because the site light is warm
BLACK = mat("prism", "1f2023", rough=0.38)
RUBBER = mat("rubber", "141517", rough=0.7)
GRIP = mat("grip", "141517", rough=0.58)                        # the lens's grip rings: smooth, no grain
LENS = mat("lens", "1f2023", rough=0.38)                        # lens barrel: next to no texture (see grain.ts)
STEEL = mat("steel", "c3c5c8", metal=1, rough=0.32)
GLASS = mat("glass", "070a12", rough=0.04, coat=1.0)
CLEAR, OPTIC = lens_glass()
SLEEVE = mat("sleeve", "25272a", rough=0.6)                      # paler ring edges down inside the lens
WELL = mat("well", "060607", rough=0.85)
TAPE = mat("tape", "c22a22", rough=0.75)
BARE = mat("bare", "8f8e8a", metal=0.9, rough=0.45)            # metal showing where paint has rubbed off
WHITE = mat("white", "e9e9e6", rough=0.6)
GREY = mat("grey", "a3a5a6", rough=0.5)
INK = mat("ink", "1b1c1e", rough=0.6)
YELLOW = mat("yellow", "e3c62f", rough=0.6)
RED = mat("red", "c6281f", rough=0.4)
LED = mat("led", "ff3a22", rough=0.4, glow=1.5)
AX = 88                                                        # lens centre height

def stadium(w, h, seg=8): return rrect(w, h, min(w, h) / 2 - 0.01, seg)
def turned(start, pivot, deg):
    """Tip every part made since `start` round a left-right line through pivot (+ lifts the back)."""
    p = Matrix.Translation(Vector(pivot))
    m = p @ Matrix.Rotation(math.radians(deg), 4, "X") @ p.inverted()
    for o in PARTS[start:]: o.data.transform(m)
def screw(axis, c, r=2.2, m=STEEL):
    lathe(axis, c, [(r, 0), (r, 0.5), (r - 0.4, 0.8), (0, 0.8)], m, 20 if r > 2.5 else 14)
    prism(axis, frame(axis, c)(0, 0, 0.75), rrect(r * 1.5, r * 0.32, 0.1, 1), 0.12, INK, 0)
def socket(axis, c, r, pins=5):
    lathe(axis, c, [(r + 1.4, 0), (r + 1.4, 1.5), (r + 0.8, 2.2), (r, 2.2), (r - 0.3, 0.6), (0, 0.6)], STEEL, 32 if r > 6 else 24)
    lathe(axis, frame(axis, c)(0, 0, 0.7), [(r - 0.5, 0), (r - 0.5, 0.4), (0, 0.4)], INK, 28 if r > 6 else 20)
    for i in range(pins):
        a = TAU * i / pins; disc(axis, frame(axis, c)(r * 0.5 * math.cos(a), r * 0.5 * math.sin(a), 1), r * 0.12, 0.8, STEEL, 0.1, 6)

# ---- body
box(-84, 37, -2, 138, 12, 171, BODY, 3, 3)
box(-60, 37, -3, 73, 0, 16, BODY, 1.5)                         # the foot it stands on
hull([(x, y, z) for x, y in ((-84, 2), (-84, -64), (-58, -67), (36, -41), (36, 2)) for z in (30, 168)] +
     [(x, y, 10) for x, y in ((-84, 2), (-84, -48), (-58, -50), (36, -41), (36, 2))], BODY, 3, 3)       # nose
hull([(x, y, z) for x, y in ((-80, -27), (-124, -27), (-129, -20), (-129, 118), (-80, 128)) for z in (22, 162)] +
     [(x, y, z) for x, y in ((-80, -27), (-120, -27), (-122, -20), (-122, 114), (-80, 128)) for z in (12, 169)], BODY, 2.5, 3)

# ---- film door, operator's side: a full panel with a thicker, slanted front half
D = 36.5
door = [(1, 24), (118, 24), (125, 30), (125, 112), (122, 142), (117, 174), (1, 174)]
prism("+x", (D, 0, 0), door, 4.5, BODY, 1.4, 3)
prism("+x", (D + 0.5, 0, 0), [(0.5, 7), (69, 7), (72, 10), (76, 27), (90, 91), (90, 97), (80, 174), (0.5, 174)], 6.5, BODY, 1.8, 3)
def half(r, a0, a1, n=24): return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def latch(axis, c, r):
    """Flush round latch: a steel dish with a fold-out half-moon handle and thumb ridges."""
    lathe(axis, c, [(r + 1.1, 0), (r + 1.1, 0.4), (r, 0.4)], INK, 64)            # shadow gap round the dish
    lathe(axis, c, [(r, 0), (r, 0.6), (r - 0.7, 1.1), (r * 0.955, 1.1), (r * 0.95, 0.85), (r * 0.935, 0.85), (r * 0.93, 1.15), (r * 0.5, 1.5), (0, 1.6)], STEEL, 64)
    for sx in (-1, 1): lathe("+x" if axis == "+x" else axis, frame(axis, c)(sx * r * 0.52, r * 0.1, 1.5), [(r * 0.05, 0), (r * 0.05, 0.6), (0, 0.75)], STEEL, 12)    # hinge pins
    g = frame(axis, c)
    prism(axis, g(0, 0, 1.0), half(r * 0.945, 180, 360), 0.75, INK, 0)       # the gap round the handle
    prism(axis, g(0, r * 0.14, 1.0), half(r * 0.5, 0, 180), 0.9, INK, 0)
    prism(axis, g(0, 0, 1.0), half(r * 0.9, 180, 360), 1.0, STEEL, 0.25)
    prism(axis, g(0, 0, 1.0), rrect(r * 0.86, r * 0.62, r * 0.1), 1.1, STEEL, 0.25)
    prism(axis, g(0, r * 0.14, 1.2), half(r * 0.46, 0, 180), 1.0, STEEL, 0.2)
    for sx in (-1, 1): prism(axis, g(sx * r * 0.68, r * 0.015, 2.06), rrect(r * 0.46, r * 0.03, 0.05, 1), 0.12, INK, 0)
    prism(axis, g(0, -r * 0.1, 2.1), rrect(r * 0.8, r * 0.03, 0.05, 1), 0.12, INK, 0)
    for i in range(7):
        w = r * (0.95 - i * 0.07)
        prism(axis, g(0, -r * (0.34 + i * 0.065), 1.9), rrect(w, r * 0.028, 0.05, 1), 0.35, GREY, 0)
latch("+x", (D + 6.6, 51, 109), 20.5)
label("35 MM", 5.5, INK, "+x", (D + 4.55, 103, 36)); label("SYNC SOUND", 2.6, INK, "+x", (D + 4.55, 103, 30.5))
for z0, z1 in ((8, 23), (98, 118), (158, 173)):                # hinges: three knuckles on a pin, and a screwed leaf
    k = (z1 - z0) / 3
    for i in range(3): lathe("+z", (D + 1, 129.5, z0 + i * k + 0.25), [(0, 0), (3.3, 0), (3.8, 0.5), (3.8, k - 1), (3.3, k - 0.5), (0, k - 0.5)], STEEL, 18)
    lathe("+z", (D + 1, 129.5, z0 - 0.8), [(0, 0), (1.7, 0), (2, 0.4), (2, z1 - z0 + 1.2), (1.7, z1 - z0 + 1.6), (0, z1 - z0 + 1.6)], BLACK, 16)
    box(D + 4.2, D + 4.9, 114, 127.5, z0 + 1, z1 - 1, STEEL, 0.25, 1) if z0 > 24 else None
    for z in ((z0 + 4, z1 - 4) if z0 > 24 else ()): screw("+x", (D + 4.8, 118.5, z), 1.7)
prism("+x", (D - 0.4, 0, 0), [(-0.8, 5.6), (70, 5.6), (74, 9), (77.5, 22.4), (119, 22.4), (126.6, 29), (126.6, 113), (123.6, 143), (118.4, 175.4), (-0.8, 175.4)], 1.2, INK, 0)       # dark seal showing round the door
for y, z in ((6, 13), (64, 13), (6, 168), (74, 168)): screw("+x", (D + 6.9, y, z), 1.6)
box(D - 3, D + 1, 125, 133, 48, 88, STEEL, 0.6); box(D + 0.5, D + 4, 126.5, 131.5, 56, 68, BLACK, 0.8)
for z in (52, 73): screw("+x", (D + 1, 129, z))

# ---- controls ahead of the door
box(34, 40, -40, -1, 9, 61, BODY, 1.6)
box(38, 41.5, -28.5, -1, 18, 62, BLACK, 0.8)
box(41.3, 42, -12.4, -10.8, 34, 47, RUBBER, 0.1, 1)
for y, z in ((-4, 52), (-4, 26), (-12, 58.5), (-25, 21)): screw("+x", (41.4, y, z), 1.5, BLACK)
prism("+x", (39.6, -34.6, 32), stadium(9.4, 26), 1.2, STEEL, 0.3)
for z in (24, 32, 40): screw("+x", (40.7, -34.6, z), 2.4, BLACK)
glow = hull([(x, y, z) for y, z in ((-47, 110), (-47, 80), (-41, 71), (-3, 71), (-3, 110)) for x in (22, 46)], BLACK, 1.8, 3)
prism("+x", (45.8, -25, 91), [(-20, 17), (20, 17), (19, -2), (11, -17), (-12, -17), (-20, -8)], 0.9, BLACK, 0.4)
prism("+x", (46.5, -38, 98), stadium(7.4, 12), 0.7, RUBBER, 0.2); box(47, 49, -39.6, -36.4, 94.5, 100.5, STEEL, 0.5)
prism("+x", (46.5, -38, 83), stadium(7.4, 13), 0.7, RUBBER, 0.2); box(47, 49, -39, -37, 78.5, 87.5, BLACK, 0.4)
disc("+x", (46.6, -31.5, 99), 0.8, 0.3, LED, 0.1, 12); label("GLOW", 4, RED, "+x", (46.78, -18, 93))
for y in (-43, -8): screw("+x", (46.6, y, 104.5), 1.6, BLACK)
box(20, 45, -48, -2, 112, 176, BLACK, 2, 3)                    # viewfinder tube housing
for y, z in ((-42, 170), (-8, 170), (-8, 118)): screw("+x", (44.8, y, z), 1.6, BLACK)

# ---- top: finder beam, video assist, handle
box(-52, 62, -27, 2, 166, 180, BLACK, 1.2)
label("FOCUS ADJUST", 3, mat("blue", "4f8fd0", rough=0.6), "+z", (38, -20, 180.06), math.pi)
screw("+z", (28, -38, 175.8), 5)
box(-67, -44, -26, -4, 178, 185, BLACK, 1); prism("+z", (-55, -15, 184.8), rrect(17, 17, 1), 1, STEEL, 0.3)      # hot shoe
prism("+z", (-55, -15, 185.7), rrect(8, 8, 0.5), 0.28, INK, 0)
for x in (-61, -49):
    for y in (-21, -9): disc("+z", (x, y, 185.7), 1.1, 0.4, BLACK, 0.1, 12)
hull([(x, y, z) for x, y in ((-76, -2), (-46, -2), (-46, 56), (-52, 61), (-76, 50)) for z in (170, 190)] + [(-70, 4, 195), (-52, 4, 195), (-52, 48, 195), (-70, 42, 195)], BLACK, 2, 3)
prism("+z", (-62, 78, 170), rrect(12, 52, 3), 6, BLACK, 0.8)
for y in (80, 97): screw("+z", (-62, y, 176), 2.2, BLACK)
for i in range(4): disc("-x", (-75.6, 6 + i * 10, 181), 2.4, 3, STEEL, 0.6, 20)      # video assist switches
box(-77, -75.5, 46, 47, 177, 185, WHITE, 0)
box(-33, 30, 30, 112, 170, 172.5, RUBBER, 0.6)                 # soft pad and heater plate
box(-6, 28, 52, 94, 172, 179, BLACK, 1.4); socket("+z", (20, 83, 178.6), 4, 0); label("HEATER", 3.4, WHITE, "+z", (11, 101, 172.56), math.pi)
box(-34, -4, -4, 28, 170, 172.2, BODY, 0.5)
for x in (-31, -7):
    for y in (0, 24): screw("+z", (x, y, 172), 2)
lathe("+z", (20, 12, 170), [(12, 0), (12, 3), (9.5, 7), (0, 8)], STEEL, 40)          # magazine port lock
hull([(18, 9, 177), (22, 15, 177), (-6, -9, 180), (-4, -13, 180), (18, 9, 180), (22, 15, 180), (-6, -9, 183), (-4, -13, 183)], STEEL, 0.8)
bar = hull([(x, y, z) for x in (-31, -8) for y, z in ((-2, 206), (2, 214), (104, 214), (110, 206), (110, 203), (-2, 203))], BLACK, 3, 3)
THREAD = mat("thread", "26272a", metal=0.6, rough=0.5)          # the dark grooves of a tapped hole; the crests are bare metal
def threaded(c, major, pitch, depth, seg=24):
    """Lining for a tapped hole: a true right-hand helix from the chamfer at c down through `depth`. major and pitch in mm."""
    from kit import _obj as raw
    r1, r0 = major / 2, major / 2 - 0.54 * pitch; f = frame("+z", c)
    prof = ((0, r0), (0.24, r0), (0.62, r1))                   # crest flat, then down one flank to the root; the next crest closes the other
    rows = [[f(r * math.cos(TAU * i / seg), r * math.sin(TAU * i / seg), -min(max((t + u - i / seg) * pitch, 0), depth)) for i in range(seg + 1)]
            for t in range(int(depth / pitch) + 2) for u, r in prof]
    for m, pick in ((BARE, lambda k: k % 3 == 0), (THREAD, lambda k: k % 3)):
        bm = bmesh.new()
        for k, (a, b) in enumerate(zip(rows, rows[1:])):
            if not pick(k): continue
            for i in range(seg):
                q = []
                for v in (a[i], b[i], b[i + 1], a[i + 1]):
                    if all((v - w).length > 1e-5 for w in q): q.append(v)
                if len(q) > 2: bm.faces.new([bm.verts.new(v) for v in q])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.normal_update()
        flip = [q for q in bm.faces if q.normal.dot(q.calc_center_median() - Vector((c[0], c[1], q.calc_center_median().z))) > 0]
        if flip: bmesh.ops.reverse_faces(bm, faces=flip)
        raw(bm, m, angle=30, recalc=False)
TAPS = [(12 + 19 * i, *((9.525, 25.4 / 16) if i % 2 == 0 else (6.35, 25.4 / 20))) for i in range(5)]      # 3/8"-16 and 1/4"-20, alternating
cut(bar, *[lathe("+z", (-19.5, y, 214), [(0, -20), (d / 2, -20), (d / 2, -0.7), (d / 2 + 0.8, 0.1), (d / 2 + 0.8, 3), (0, 3)], BLACK, 32) for y, d, _ in TAPS])
for y, d, p in TAPS: threaded((-19.5, y, 213.3), d, p, 10.2)
box(-29, -10, -2, 10, 171, 206, BLACK, 2.4, 3); hull([(x, y, z) for x in (-29, -10) for y, z in ((98, 206), (110, 206), (112, 171), (102, 171))], BLACK, 2.4, 3)

# ---- assistant's side: cover panel, connector strip, soft pad on top
S = -129
prism("-x", (S + 0.4, 48, 98), [(-66, -54), (18, -54), (30, -84 + 36), (68, -48), (68, 58), (-66, 58)], 1.6, BODY, 0.7)
for y, z in ((-14, 150), (108, 150), (-14, 50), (108, 56)): screw("-x", (S - 1.1, y, z), 2, BLACK)
label("35 MM  SYNC SOUND", 5.6, INK, "-x", (S - 1.25, 78, 142))
box(-131, -88, 4, 118, 167.6, 171, RUBBER, 1)
hull([(x, y, z) for x in (-133, -118) for y, z in ((28, 16), (114, 16), (114, 44), (36, 44))], BLACK, 1.4)
for y, r in ((101, 6.6), (81, 8), (63, 5), (49.5, 5), (37.5, 4)): socket("-x", (-132.9, y, 30), r)
for i, y in enumerate((101, 81, 63, 49.5)): box(-133.2, -132.9, y - 3, y + 3, 40.5, 41.3, WHITE if i else RED, 0)
box(-132.5, -128, -22, -5, 90, 122, BLACK, 1)                  # remote hot shoe
for z in (96, 103, 110, 117): box(-133.2, -132.3, -18, -9, z - 1, z + 1, STEEL, 0.2, 1)
lathe("-x", (S, -16, 34), [(3, 0), (3, 2), (1.6, 3), (1.6, 6), (3, 7), (3, 8), (0, 8.6)], STEEL, 24)  # tape hook on the film plane
lathe("-x", (S - 0.1, -4, 68), [(4.2, 0), (4.2, 0.3), (3.6, 0.3), (3.6, 0.1)], INK, 32)          # film plane mark
box(S - 0.5, S - 0.1, -4.3, -3.7, 61, 75, INK, 0)

# ---- back panel: display, buttons, thumbwheels, connectors
R = 126
prism("+y", (-104, 119, 92), rrect(38, 132, 3), 5.5, BLACK, 0.8)
prism("+y", (-104, 124.4, 142), rrect(31, 22, 1.5), 0.8, GLASS, 0.2)
label("24.00", 8.4, LED, "+y", (-104, 125.3, 145.5)); label("0400 FT", 4.6, LED, "+y", (-104, 125.3, 136.5))
for i in range(4): disc("+y", (-116 + i * 8, 124.4, 122), 2.7, 2, STEEL, 0.6, 20)
for z, n in ((104, 4), (88, 6)):
    prism("+y", (-104, 124.4, z), rrect(n * 4.4 + 3, 10, 1), 0.6, RUBBER, 0.1)
    for i in range(n): box(-104 + (i - (n - 1) / 2) * 4.4 - 1.6, -104 + (i - (n - 1) / 2) * 4.4 + 1.6, 124.8, 126.2, z - 3.6, z + 3.6, WHITE, 0.4, 1)
for z in (72, 62): disc("+y", (-113, 124.4, z), 2.5, 2, STEEL, 0.6, 20)
box(-101, -92, 124.4, 130, 62, 72, RED, 1)                     # run switch
for x, z in ((-114, 40), (-98, 40)):
    socket("+y", (x, 124.4, z), 4.6, 1); lathe("+y", (x, 126, z), [(3.6, 0), (3.6, 8), (3, 9), (2.4, 9), (2.2, 5)], STEEL, 24)
box(-78, -46, 136, 141, 24, 160, BLACK, 1)
for z in (148, 40): screw("+y", (-62, 140.8, z), 2.4)
for i in range(5): box(-74, -50, 140.8, 141.4, 66 + i * 12, 69 + i * 12, STEEL, 0.1, 1)
for z in (20, 27, 34): hull([(x, y, z + k) for x in (10, 34) for y, k in ((137, 0), (137, 3), (148, 2), (148, 4))], RUBBER, 0.4, 1)     # cable fins
knurl("+y", (24, 138, 150), 11, 0.8, 30, 0, 9, RUBBER); lathe("+y", (24, 138, 150), [(9.4, 8.8), (9, 9.6), (0, 9.6)], BLACK, 40)

# ---- magazine, on the rear port: modelled upright, then tipped 10 degrees like the real mount
M0, MC = len(PARTS), (0, 269, 118)
def _magline():
    """Two nearly straight long sides, two bowed ends, softened corners. (y, z), centred."""
    L, W = 160.5, 102
    side = [(W - z * z / 1500, z) for z in [-124 + 248 * i / 14 for i in range(15)]]
    b = side[-1][0]
    end = [(y, L - y * y / 250) for y in [b - 12 - (2 * b - 24) * i / 16 for i in range(17)]]
    p = side[1:-1] + end + [(-y, -z) for y, z in side[1:-1]] + [(-y, -z) for y, z in end]
    for _ in range(2):
        q = []
        for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
            if math.hypot(x1 - x0, y1 - y0) < 9: q.append(((x0 + x1) / 2, (y0 + y1) / 2))
            else: q += [(x0 * 0.75 + x1 * 0.25, y0 * 0.75 + y1 * 0.25), (x0 * 0.25 + x1 * 0.75, y0 * 0.25 + y1 * 0.75)]
        p = q
    return p
MAG = _magline()
def magline(grow=0.0): return [(y * (102 + grow) / 102, z * (160.5 + grow) / 160.5) for y, z in MAG]
def loft(axis, c, rings, m, bevel=0):
    """Skin a stack of same-length outlines [(outline, w)...] and cap both ends."""
    f, bm = frame(axis, c), bmesh.new()
    rs = [[bm.verts.new(f(u, v, w)) for u, v in o] for o, w in rings]; n = len(rs[0])
    bm.faces.new(rs[0]); bm.faces.new(rs[-1])
    for a, b in zip(rs, rs[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return _obj_(bm, m, bevel)
from kit import _obj as _kit_obj
def _obj_(bm, m, bevel): return _kit_obj(bm, m, bevel, angle=40)
y0, z0 = MC[1], MC[2]
loft("+x", (-44, y0, z0), [(magline(-7), 0), (magline(-2.2), 1.6), (magline(-0.5), 4.2), (magline(), 8), (magline(), 41.4), (magline(-0.7), 42), (magline(-0.7), 43), (magline(), 43.6),
     (magline(), 67), (magline(-0.5), 70.8), (magline(-2.2), 73.4), (magline(-7), 75), (magline(-15), 75), (magline(-16.5), 73.8), (magline(-18), 73.6)], BODY)   # two shells, seam, raised rim
MX = 29.6
lathe("+x", (MX - 0.4, y0, z0), [(47, 0), (47, 1), (45.5, 2.4), (30, 4.4), (0, 5)], STEEL, 80)
latch("+x", (MX + 4.1, y0, z0), 31)
label("400 FT", 19, INK, "+x", (MX + 0.12, y0 + 63, z0), math.pi / 2); label("35 MM FILM", 7, INK, "+x", (MX + 0.12, y0 - 62, z0), math.pi / 2)
for z in (-60, 50): screw("-y", (-6, y0 - 99.6, z0 + z), 2.2)
hump = -44
loft("-x", (hump + 2, y0 - 4, z0), [(stadium(126, 254, 12), 0), (stadium(124, 252, 12), 5), (stadium(112, 240, 12), 11), (stadium(106, 234, 12), 12.4)], BODY)      # raised middle
def grip(z):
    c = (hump - 10, y0 - 4, z0 + z)
    lathe("-x", c, [(50, 0), (45, 6), (43.5, 18)], BODY, 72)
    knurl("-x", c, 44.2, 1.1, 64, 18, 33, BODY)
    lathe("-x", c, [(42.2, 33), (42, 36), (39, 39), (30, 39.6), (28, 38.6), (27.4, 28)], BODY, 72)
    knurl("-x", c, 26, 1.1, 40, 26, 36, BODY)                 # inching knob: a ring with three spokes
    lathe("-x", c, [(22.9, 36), (22.9, 27)], BODY, 40)        # the ring's inside wall
    lathe("-x", c, [(26, 27), (0, 27)], INK, 48)
    lathe("-x", c, [(8, 26), (8, 34), (7, 35.4), (0, 35.6)], STEEL, 32)
    g = frame("-x", c)
    for k in range(3):
        a = TAU * k / 3 + math.pi / 2; d, e = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        prism("-x", g(0, 0, 28), [(d[0] * r + e[0] * s, d[1] * r + e[1] * s) for r, s in ((6, -2.4), (24, -3.4), (24, 3.4), (6, 2.4))], 6, BODY, 0.6)
grip(63); grip(-63)
F = hump - 10.3                                                # footage scale and its lever, between the grips
prism("-x", (F, y0 - 4, z0), rrect(52, 24, 2), 1.2, BLACK, 0.4)
for i in range(13): box(F - 1.5, F - 1.1, y0 - 25 + i * 3.6, y0 - 24.4 + i * 3.6, z0 - (8 if i % 3 == 0 else 5), z0 + 1, WHITE, 0)
for i, s in enumerate(("400", "300", "200", "100", "0")): label(s, 4, WHITE, "-x", (F - 1.3, y0 - 25 + i * 10.8, z0 + 6))
lathe("-x", (F + 0.5, y0 - 50, z0 - 8), [(5, 0), (5, 3), (4, 4), (0, 4.4)], STEEL, 28); prism("-x", (F - 2, y0 - 50, z0 + 3), stadium(4.6, 24), 2, STEEL, 0.6)
# Red camera tape right round the seam where the two halves meet, sealing out light.
SEAM, TW, _n2 = -1.5, 24, len(MAG)                             # seam position and tape width (one inch)
ring = [Vector((y, z)) for y, z in MAG]; k0 = min(range(_n2), key=lambda k: abs(ring[k].x) + (1e3 if ring[k].y < 0 else 0)); ring = ring[k0:] + ring[:k0]
arc = [0.0]                                                    # distance along the edge from the top middle, heading for the lens
for a, b in zip(ring, ring[1:] + ring[:1]): arc.append(arc[-1] + (b - a).length)
heading = -1 if ring[1].x < ring[0].x else 1
def on_edge(u, x, lift):
    """u mm along the magazine's edge from the top middle (+ = toward the lens), at x across it."""
    u = (u * -heading) % arc[-1]
    k = next(k for k in range(_n2) if arc[k + 1] >= u - 1e-6); a, b = ring[k], ring[(k + 1) % _n2]
    t = (u - arc[k]) / (arc[k + 1] - arc[k]); q = a.lerp(b, t)
    nm = lambda k: ((ring[(k + 1) % _n2] - ring[k - 1]).normalized())
    d = nm(k).lerp(nm((k + 1) % _n2), t).normalized(); out = Vector((d.y, -d.x)); out = out if out.dot(q) > 0 else -out
    q = q + out * lift; return (x, y0 + q.x, z0 + q.y)
def outward(p): return Vector((0, p.y - y0, p.z - z0))
bm = bmesh.new(); N = 150; span = arc[-1] + 26                 # overlaps itself by an inch, torn end on top
rows = []
for i in range(N + 1):
    u = 96 - span * i / N; lift = 0.5 + 0.25 * max(0, 1 - i / 8)       # the starting end lies over the finish
    rows.append([bm.verts.new(on_edge(u + ((0.9 if k % 2 else -0.9) if i in (0, N) else 0), SEAM - TW / 2 + TW * k / 5, lift)) for k in range(6)])
for a, b in zip(rows, rows[1:]):
    for k in range(5): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
bm.normal_update()
flip = [f for f in bm.faces if f.normal.dot(outward(f.calc_center_median())) < 0]
if flip: bmesh.ops.reverse_faces(bm, faces=flip)
_kit_obj(bm, TAPE, angle=60, recalc=False)
text("Zo\u00eb goes on an adventure", 14.5, INK, lambda u, v: on_edge(u, SEAM + v, 0.95), outward, font=os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/PermanentMarker-Regular.ttf"))
turned(M0, MC, 10)
T0 = len(PARTS)                                                # throat: stepped plates down to the camera's port
hull([(x, y, z) for x in (-30, 28) for y, z in ((150, 44), (150, 142), (200, 28), (180, 154))], BODY, 1.4)   # runs on into the tipped magazine, so no gap
hull([(x, y, z) for x in (-27, 25) for y, z in ((128, 46), (128, 138), (152, 46), (152, 138))], STEEL, 1)
for y in (143, 147): box(-27.4, 25.4, y, y + 0.7, 45.6, 138.4, INK, 0)
turned(T0, (0, 137, 92), 6)

# ---- viewfinder: arm forward, turning ring, knuckle, eyepiece tipped up
V = (0, -150, 172)
hull([(x, y, z) for x, y in ((57, 2), (104, 2), (104, -118), (100, -128), (57, -96)) for z in (140, 181)], BLACK, 2.6, 3)
box(43, 60, -46, 2, 140, 179, BLACK, 1.6); box(58, 100, 1, 6, 144, 177, BLACK, 1)
hull([(x, y, z) for x, y in ((74, -92), (104.4, -92), (104.4, -186), (92, -186)) for z in (146, 198)], BLACK, 5, 3)
lathe("+z", (80, -58, 180.6), [(13.5, 0), (13.5, 1.6), (12.6, 2.4), (0, 2.4)], BLACK, 48); prism("+z", (80, -58, 182.8), stadium(24, 5.4), 2.4, BLACK, 0.8)
label("LOCK", 3.2, RED, "+z", (80, -49, 183.06), math.pi)
prism("+x", (103.6, -36, 160), rrect(8, 6, 0.3, 1), 0.4, GREY, 0); prism("+x", (103.9, -36, 160), rrect(6.6, 4.6, 0.2, 1), 0.2, BLACK, 0)
P = (103, V[1], V[2])
lathe("+x", P, [(0, 0), (34, 0), (34, 6), (44, 7), (46, 9)], LENS, 72); knurl("+x", P, 47, 1, 84, 8, 16, GRIP); lathe("+x", P, [(45, 15.5), (44, 20), (38, 21), (0, 21)], LENS, 72)
for a in (1.75, 4.9):                                          # the ring's two little levers
    o = Vector((P[0] + 12, P[1] + 46 * math.cos(a), P[2] + 46 * math.sin(a))); n0 = len(PARTS)
    lathe("+z", (o.x, o.y, o.z), [(1.5, -2), (1.5, 4), (3, 12), (2.6, 14), (0, 15)], STEEL, 16); turned(n0, o, math.degrees(a) - 90)
E0 = len(PARTS)
EX = 146                                                       # eyepiece axis, out from the ring
hull([(x, V[1] + y, V[2] + z) for x, y, z in ((123, -30, -24), (123, -30, 24), (158, -30, -20), (158, -30, 20), (168, -16, -16), (168, -16, 16), (170, 22, -16), (170, 22, 16), (166, 34, -20), (166, 34, 20), (123, 34, -26), (123, 34, 26))], BLACK, 2.4, 3)
prism("+x", (168.6, V[1] + 8, V[2]), rrect(24, 26, 2), 1.6, BLACK, 0.4)
for v in (-9, 9): screw("+x", (170, V[1] + 8, V[2] + v), 1.4, BLACK)
prism("+x", (168.4, V[1] + 27, V[2]), stadium(6, 24), 2.2, RUBBER, 0.8)
E = (EX, V[1] + 30, V[2])
lathe("+y", E, [(23, -3), (24.4, 7), (27.6, 7.6), (27.6, 19.5), (26.6, 24), (32.5, 34), (35, 40), (35, 66), (35.5, 66.6), (35.5, 88), (32.5, 97), (24.4, 104), (23.5, 107)], WELL, 48)   # dark core: no seam shows daylight
lathe("+y", E, [(24, -4), (25, 4), (25, 8)], LENS, 64)
knurl("+y", E, 29.5, 0.9, 72, 7, 20, GRIP)
lathe("+y", E, [(27, 19), (27, 24), (33, 34), (35.5, 40)], LENS, 72)
knurl("+y", E, 36.6, 0.8, 90, 40, 66, GRIP)
lathe("+y", E, [(36, 65.5), (37.4, 66.5), (37.4, 79), (36.4, 80)], GREY, 72)
lathe("+y", E, [(36, 79.5), (36, 88), (33, 97), (25, 104), (24, 108)], LENS, 72)
lathe("+y", E, [(24, 106), (25, 109), (30, 113), (25.5, 118), (25.5, 121), (31.5, 127), (28, 130), (30, 135), (35, 142), (34, 142.6), (26, 134), (20, 128), (19, 110)], RUBBER, 64)
lathe("+y", E, [(19.4, 111), (12, 113), (0, 114)], GLASS, 48, angle=60)
lathe("-z", (EX + 14, E[1] + 90, E[2] - 26), [(4, 0), (4, 22), (5, 22), (5, 26), (0, 26.6)], BLACK, 24)            # leveller stud
box(EX + 26, EX + 32, E[1] + 7.5, E[1] + 19.5, E[2] - 6, E[2] + 6, BLACK, 1); disc("+x", (EX + 31.8, E[1] + 13.5, E[2]), 3, 0.3, RED, 0.1, 20); disc("+x", (EX + 31.8, E[1] + 13.5, E[2]), 2, 1.4, STEEL, 0.4, 20)
def wrap(s, size, m, w, r, a0):                                # lettering round the eyepiece's lock ring
    text(s, size, m, lambda u, v: (EX + r * math.cos(a0 + u / r), E[1] + w - v, E[2] + r * math.sin(a0 + u / r)), lambda p: Vector((p.x - EX, 0, p.z - E[2])))
wrap("OPEN", 5, YELLOW, 13.5, 29.8, 0.62); wrap("LOCK", 5, RED, 13.5, 29.8, -0.62)
turned(E0, (0, V[1], V[2]), 22)

# ---- lens mount and a prime lens. w runs forward from y = -41.
L = (0, -41, AX)
lathe("-y", L, [(36, 0), (36, 27), (41.4, 30), (41.6, 45), (42.4, 62), (44.8, 63), (45, 108), (46.4, 109), (46.4, 124)], WELL, 56)   # dark core, as in the finder
lathe("-y", L, [(38, 0), (46, 0), (46, 5), (44, 7), (39, 7), (39, 12)], STEEL, 80)
lathe("-y", L, [(39, 11), (45, 12), (45, 20), (43.6, 21), (36, 21)], STEEL, 80)
for a in (0.5, 2.1, 3.7, 5.3):                                 # the mount ring's grab lugs
    g = frame("-y", L); d, e = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    prism("-y", g(0, 0, 12), [(d[0] * r + e[0] * s, d[1] * r + e[1] * s) for r, s in ((40, -11), (50, -8), (52, -3), (52, 5), (49, 9), (40, 11))], 7, STEEL, 0.8)
lathe("-y", L, [(37, 20), (37, 26), (42, 29), (42, 36)], LENS, 80)
knurl("-y", L, 43.6, 1.1, 90, 35, 45, GRIP)                  # iris ring
lathe("-y", L, [(42.4, 45), (43, 46), (43, 62)], LENS, 80)
knurl("-y", L, 47.4, 2, 110, 62, 74, LENS, 0.5)               # geared focus ring
lathe("-y", L, [(45.4, 74), (46, 75), (46, 108), (47, 109)], LENS, 80)
knurl("-y", L, 48.4, 1, 72, 108, 122, GRIP)
lathe("-y", L, [(47, 122), (51, 126), (51, 146), (50, 147.4), (47, 147.4), (46, 142), (38, 134), (36, 134)], LENS, 88)
dome("-y", L, 37, 132, 11.6, CLEAR, 72, 16)
lathe("-y", L, [(37, 132.2), (35.4, 119)], WELL, 56); lathe("-y", L, [(35.5, 119), (32.6, 118), (32.3, 114)], SLEEVE, 56); lathe("-y", L, [(32.4, 114), (31.2, 106)], WELL, 56)
front = dome("-y", L, 31.4, 106, 5, OPTIC, 56, 14)              # the coated element; below it the tube steps down to a deeper one
lathe("-y", L, [(31.3, 106), (28.6, 82)], WELL, 48); lathe("-y", L, [(28.7, 82), (25.4, 81), (25.1, 77)], SLEEVE, 48); lathe("-y", L, [(25.2, 77), (22.8, 54)], WELL, 48)
dome("-y", L, 23, 54, 4, CLEAR, 40)
lathe("-y", L, [(22.9, 54), (20.5, 36)], WELL, 40); lathe("-y", L, [(20.6, 36), (17.6, 35), (17.4, 32)], SLEEVE, 40); lathe("-y", L, [(17.5, 32), (16, 24), (0, 24)], WELL, 40)
def coated(p):
    """Overlapping soft reflections, as in multi-coated glass: (centre x, z, size, colour)."""
    out = Vector((0.004, 0.005, 0.010)); k = 37 / 31.4; px, pz = p.x * k, (p.z - AX) * k
    for cx, cz, s, col in ((-7, 9, 15, (0.05, 0.11, 0.42)), (9, -8, 11, (0.22, 0.04, 0.26)), (-13, 16, 7, (0.05, 0.30, 0.30)), (12, 13, 5, (0.30, 0.16, 0.03)), (0, 0, 28, (0.02, 0.02, 0.07))):
        out += Vector(col) * math.exp(-((px - cx) ** 2 + (pz - cz) ** 2) / (s * s))
    e = math.hypot(px, pz) / 37
    return out * 0.3 * (1 - e ** 6)                              # faint, so you look through it
_c = front.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
for v in front.data.vertices: _c.data[v.index].color = (*coated(v.co), 1)
def scale(labels, w, r, size, m, step, mid):
    """A row of figures round the barrel, centred on angle `mid` from the top."""
    for i, s in enumerate(labels):
        a0 = mid + (i - (len(labels) - 1) / 2) * step
        text(s, size, m, lambda u, v: (-r * math.sin(a0 + u / r), L[1] - w - v, L[2] + r * math.cos(a0 + u / r)), lambda p: Vector((p.x, 0, p.z - L[2])), res=1)
for mid in (0, math.pi / 2):                                   # the operator side is left bare: the finder hides it
    scale(["1.9", "2.8", "4", "5.6", "8", "11", "16", "22"], 53, 43.12, 4.6, WHITE, 0.19, mid)
    scale(["2'", "2'6", "3'", "4'", "5'", "7'", "12'", "∞"], 96, 46.12, 5.2, YELLOW, 0.19, mid)
    scale(["|"] * 24, 85, 46.12, 5, WHITE, 0.063, mid)
scale(["50 mm  T1.9"], 136, 51.12, 6, WHITE, 0, 0)

# ---- iris rod bracket, rods and lens clamp, on the assistant's side
RX = -102
box(RX - 13, RX + 13, -48, -26, 60, 176, BLACK, 2.4, 3)
box(-92, -80, -46, -28, 100, 140, BLACK, 1)
for z in (AX + 66, AX - 10):
    lathe("-y", (RX, -44, z), [(8, 0), (8, 200), (7, 201.4), (0, 201.4)], BLACK, 36)
    lathe("-y", (RX, -47, z), [(11, 0), (11, 7), (10, 8), (8, 8)], BLACK, 36)
    disc("-x", (RX - 12.6, -37, z), 6, 5, STEEL, 1, 28)
for z in (128, 118): socket("-y", (RX, -47.8, z), 4, 4)
hull([(RX + x, y, z) for x in (-11, 11) for y in (-172, -160) for z in (AX - 24, AX + 80)], BLACK, 2.4, 3)
hull([(x, y, z) for y in (-171, -161) for x, z in ((RX, AX + 26), (RX, AX - 4), (-47, AX + 16), (-47, AX - 10))], BLACK, 1.5)
lathe("-y", (0, -160, AX), [(47.6, 0), (55, 0), (55, 11), (47.6, 11)], BLACK, 80)              # lens ring
for z in (AX + 66, AX - 10): lathe("-x", (RX - 10.8, -166, z), [(4, 0), (4, 4), (7, 5), (7, 12), (6, 13), (0, 13)], BLACK, 28)

# ---- focus and iris motors, geared to the lens and clamped to the rods, each with a short lead
def motor(cx, cz, gy, gr, y0_, y1_, rod, plug):
    knurl("-y", (cx, gy, cz), gr, 1.8, round(gr * 2.3), 0, 9, STEEL, 0.5); lathe("-y", (cx, gy, cz), [(0, 0.1), (gr - 1.8, 0.1)], STEEL, 40); lathe("-y", (cx, gy, cz), [(gr - 2.5, 0), (gr - 2.5, 9.6), (5, 9.8), (4, 11), (0, 11)], BLACK, 40)
    lathe("-y", (cx, y0_, cz), [(0, 0), (12.4, 0), (13.6, 1.2), (13.6, y0_ - y1_ - 9), (13, y0_ - y1_ - 8), (13, y0_ - y1_ - 7), (13.6, y0_ - y1_ - 6), (13.6, y0_ - y1_ - 1.2), (12.4, y0_ - y1_), (0, y0_ - y1_)], BLACK, 48)
    ym = (y0_ + y1_) / 2
    hull([(x, y, z) for y in (ym - 7, ym + 7) for x, z in ((cx - 7, cz - 8), (cx - 7, cz + 8), (RX + 2, rod - 9), (RX + 2, rod + 9))], BLACK, 1.4)
    lathe("+y", (RX, ym - 8, rod), [(8, 0), (12, 0), (12.6, 0.6), (12.6, 15.4), (12, 16), (8, 16)], BLACK, 40)
    knurl("-x", (RX - 12, ym, rod), 5, 0.6, 18, 0, 8, RUBBER); lathe("-x", (RX - 12, ym, rod), [(4.2, 7.8), (4, 8.4), (0, 8.4)], STEEL, 20)
    a, b = Vector((cx - 6, y1_ + 4, cz + 9)), Vector((RX, -60, plug))
    lathe("-x", (cx - 11, y1_ + 9, cz), [(4, 0), (4, 5), (3, 6), (3, 9), (0, 9)], STEEL, 20)
    a = Vector((cx - 19, y1_ + 9, cz))
    tube((a, a + Vector((-26, -4, 4)), b + Vector((-22, -34, 0)), b), 2.1, RUBBER)
    lathe("-y", (RX, -48, plug), [(4.4, 0), (4.4, 7), (3, 9), (2.6, 14), (0, 14)], STEEL, 24)
motor(-49, 129, -103.5, 17.5, -116, -157, AX + 66, 128)                   # focus
motor(-64, 80, -76.5, 21.2, -88, -148, AX - 10, 118)                     # iris

# ---- light wear on the edges hands and gear rub
X, Yy, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); nX, nY = (-1, 0, 0), (0, -1, 0)
wear((-31, 6, 214), (-31, 100, 214), nX, Z, 3, BARE, 1); wear((-8, 6, 214), (-8, 100, 214), X, Z, 3, BARE, 2)
wear((-52, -114, 0.4), (-52, 146, 0.4), nX, Z, 2, BARE, 3); wear((34, -114, 0.4), (34, -60, 0.4), X, Z, 2, BARE, 4)
wear((-48, 150, 0.4), (30, 150, 0.4), Yy, Z, 2, BARE, 5)
wear((RX - 13, -48, 64), (RX - 13, -48, 172), nX, nY, 2.4, BARE, 6); wear((RX - 13, -44, 176), (RX - 13, -30, 176), nX, Z, 2.4, BARE, 7, 0.7, 4)
wear((RX - 13, -26, 64), (RX - 13, -26, 172), nX, Yy, 2.4, BARE, 8)
for k in range(2):
    for sx in (-1, 1): wear((sx * 86, -192 - k * 14, AX + 72), (sx * 86, -203 - k * 14, AX + 72), (sx, 0, 0), Z, 4, BARE, 20 + k * 2 + sx, 0.45, 4)
wear((-94, -314, AX + 102.4), (94, -314, AX + 102.4), nY, Z, 0.8, BARE, 9, 1.4, 14)
wear((-76, 2, 190), (-76, 40, 190), nX, Z, 2, BARE, 10, 0.7)
wear((57, -90, 181), (57, -4, 181), nX, Z, 2.6, BARE, 11)

# ---- follow focus on the operator's side
FY, FZ = -98, 26
box(-34, 36, -62, -50, 8, 44, BLACK, 1.6); box(-26, 32, -96, -61, 4, 40, BLACK, 2.4, 3)
knurl("-y", (0, -102, 27.5), 15.4, 2, 34, 0, 13, STEEL, 0.5); lathe("-y", (0, -94, 27.5), [(12, 0), (12, 22), (8, 23), (0, 23)], BLACK, 36)
prism("-y", (0, -95.8, 12), rrect(34, 9, 1.2), 0.6, GREY, 0.2)
G = (31, -80, 22)
lathe("+x", G, [(12, 0), (12, 14), (9, 15), (9, 44), (14, 45), (14, 52)], BLACK, 48)
lathe("+x", G, [(14, 51), (40, 52), (41, 53), (41, 57)], BLACK, 80)
lathe("+x", G, [(41, 56.5), (41, 59), (40.4, 59.6), (28, 59.6)], WHITE, 80)
lathe("+x", G, [(28.8, 59.1), (20, 60), (20, 66)], BLACK, 64); knurl("+x", G, 29, 2.2, 22, 65, 79, RUBBER, 0.6); lathe("+x", G, [(26, 78.6), (24, 81), (6, 82), (5, 81), (0, 81)], BLACK, 64)
hull([(G[0] + x, G[1] + y, G[2] + z) for x in (52, 61) for y, z in ((-3, 38), (3, 38), (3, 47), (-3, 47))], STEEL, 0.8)   # index pointer
PEN = mat("pen", "1d2230", rough=0.6)                             # dry-erase marker
for deg, r0, r1, w, lean, bow in ((24, 31.2, 39.6, 1.5, 2, 0.25), (51, 30.6, 39.9, 1.7, -3, -0.3), (66, 32.4, 39.3, 1.35, 3, 0.2), (103, 30.9, 39.7, 1.6, -2, 0.3), (139, 31.6, 39.8, 1.5, 4, -0.2)):
    # focus marks, drawn by hand: each points out from the wheel's centre, none quite straight, spaced as the shot needs
    a, k = math.radians(deg), math.tan(math.radians(lean)); side = []
    cap = [w / 2 * (1 - math.cos(math.pi / 2 * q / 5)) for q in range(6)]       # round ends, as the pen's tip leaves them
    for r in [r0 + d for d in cap] + [r0 + (r1 - r0) * q / 6 for q in range(2, 5)] + [r1 - d for d in reversed(cap)]:
        t = (r - r0) / (r1 - r0); d = 1 - min(1, min(r - r0, r1 - r) / (w / 2)); off = (r - (r0 + r1) / 2) * k + bow * math.sin(math.pi * t); h = w / 2 * max(0.04, (1 - d * d) ** 0.5) * (1.08 - 0.16 * t)
        side.append((r, off - h, off + h))
    prism("+x", (G[0] + 59.6, G[1], G[2]), [(r * math.cos(a) - q * math.sin(a), r * math.sin(a) + q * math.cos(a)) for r, q in [(r, lo) for r, lo, _ in side] + [(r, hi) for r, _, hi in reversed(side)]], 0.15, PEN, 0)

# ---- matte box: ring, two filter trays, open hood with a top flag
Y = -186
lathe("-y", (0, Y + 10, AX), [(52, 0), (62, 0), (62, 10), (52, 10), (52, 0)], BLACK, 80)
def shell(y0, y1, w0, h0, w1, h1, t, m, r=5):
    """An open rectangular tube from y0 to y1, outside then back down the inside."""
    f = lambda w, h, y: [(u, v, y) for u, v in rrect(w, h, r, 4)]
    bm = bmesh.new()
    rs = [[bm.verts.new((u, y, AX + v)) for u, v, y in q] for q in (f(w0, h0, y0), f(w1, h1, y1), f(w1 - 2 * t, h1 - 2 * t, y1), f(w0 - 2 * t, h0 - 2 * t, y0))]
    n = len(rs[0])
    for a, b in zip(rs, rs[1:] + rs[:1]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return _obj_(bm, m, 0.7)
plate = box(-84, 84, Y - 5, Y, AX - 70, AX + 70, BLACK, 2)
cut(plate, disc("-y", (0, Y + 5, AX), 52, 20, BLACK, 0.4, 72))
for k in range(2):
    y = Y - 5 - k * 14
    shell(y, y - 13, 172, 144, 172, 144, 17, BLACK, 4)
    box(-40, 40, y - 11, y - 2, AX + 71, AX + 77, BLACK, 1); box(-14, 14, y - 9.5, y - 3.5, AX + 76, AX + 82, RUBBER, 1)        # filter tray tab
    for sx in (-1, 1): knurl("+x" if sx > 0 else "-x", (sx * 85.6, y - 6.5, AX + 40), 6, 0.6, 20, 0, 8, BLACK); disc("+x" if sx > 0 else "-x", (sx * 85.6, y - 6.5, AX + 40), 4.4, 7.8, BLACK, 0.3, 20)
shell(Y - 33, Y - 84, 164, 136, 206, 160, 3, BLACK, 6)
shell(Y - 80, Y - 85, 210, 164, 210, 164, 5, RUBBER, 7)
flag = hull([(x, y, z) for x, y, z in ((-92, Y - 76, AX + 82), (92, Y - 76, AX + 82), (-98, Y - 128, AX + 100), (98, Y - 128, AX + 100), (-92, Y - 76, AX + 84.4), (92, Y - 76, AX + 84.4), (-98, Y - 128, AX + 102.4), (98, Y - 128, AX + 102.4))], BLACK, 0.8)
for x in (-70, 70): lathe("+x", (x - 9, Y - 78, AX + 84), [(0, 0), (4, 0), (4, 18), (0, 18)], STEEL, 20)
hull([(x, y, z) for y in (Y - 4, Y + 2) for x, z in ((RX - 12, AX + 76), (RX + 12, AX + 76), (-70, AX + 40), (-70, AX - 30), (RX - 12, AX - 22))], BLACK, 1.6)

# ---- sliding base plate it stands on (the magazine hangs 42 mm below the camera)
B = -46
box(-52, 34, -118, 150, -19, 0.4, BLACK, 2, 3)
hull([(x, y, z) for x, z in ((-62, B), (44, B), (44, B + 14), (34, -18), (-52, -18), (-62, B + 14)) for y in (-150, 158)], BLACK, 2, 3)
for y in (-130, 128): 
    for x in (-40, 22): screw("+z", (x, y, -18.4 if y < -118 else 0.2), 3)
knurl("+x", (34, 96, -9), 8, 0.8, 24, 0, 14, RUBBER); knurl("-x", (-52, 96, -9), 8, 0.8, 24, 0, 14, RUBBER)
for a, x in (("+x", 34), ("-x", -52)): lathe(a, (x, 96, -9), [(5.3, 14), (5, 13.4), (0, 13.4)], BLACK, 20)       # their end caps
hull([(44, 20, B + 6), (44, 28, B + 6), (44, 20, B + 12), (44, 28, B + 12), (64, 2, B + 7), (64, 8, B + 7), (64, 2, B + 12), (64, 8, B + 12)], STEEL, 1)
for y in range(-140, 150, 20): box(-62.3, -61.9, y - 0.4, y + 0.4, B + 3, B + 10, WHITE, 0)

if arg("--tally"):                                             # which parts cost the most triangles
    for o in sorted(PARTS, key=lambda o: -len(o.data.loop_triangles) if not o.data.calc_loop_triangles() else 0)[:25]: print("MODEL part", len(o.data.loop_triangles), o.data.materials[0].name, [round(sum(v.co[i] for v in o.data.vertices) / len(o.data.vertices)) for i in range(3)])
finish("cinema-camera", arg("--out"), arg("--renders"), cull=True, views=(("site", (-0.8, -0.1, 0.62)), ("operator", (0.85, -0.55, 0.32)), ("assistant", (-0.85, -0.55, 0.3)), ("rear", (-0.62, 0.78, 0.42)), ("door", (1, 0.12, 0.12)),
    ("near-door", (1, -0.35, 0.3), (40, 45, 95), 105), ("near-finder", (1, -0.3, 0.35), (140, -90, 190), 95), ("near-front", (-0.5, -1, 0.35), (0, -170, 95), 130),
    ("near-right", (-1, -0.35, 0.45), (-110, 40, 100), 120), ("near-back", (-0.75, 0.9, 0.45), (-90, 190, 110), 150), ("near-lens", (-0.75, -0.75, 0.75), (-40, -120, 105), 95), ("near-tape", (-0.45, 0.05, 0.9), (-5, 245, 268), 80), ("near-seam", (-0.5, 1, 0.5), (0, 320, 150), 125), ("near-glass", (-0.15, -1, 0.1), (0, -180, 90), 62), ("near-joint", (-0.8, -0.1, 0.62), (100, -140, 172), 75), ("near-joint2", (-0.8, -0.6, 0.1), (100, -140, 172), 75), ("near-hinge", (1, 0.3, 0.15), (40, 105, 110), 55), ("join-left", (1, 0.05, 0.05), (0, 165, 90), 80), ("join-right", (-0.8, 0.1, -0.12), (0, 165, 70), 90), ("join-top", (-0.5, 0.1, 0.9), (0, 165, 120), 90), ("near-top", (-0.2, -0.15, 1), (-20, 30, 180), 105), ("near-focus", (1, -0.25, 0.25), (90, -80, 26), 52)))
