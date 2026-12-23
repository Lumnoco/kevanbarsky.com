"""70-200 mm f/2.8 telephoto zoom after the Nikon Z 70-200 f/2.8 VR S (the first version). No brand marks.

  blender -b -P blender/models/telephoto.py -- --out OUT.glb [--renders DIR] [--fast 1]
Measured off the maker's straight-on side and top pictures, scaled to its 220 mm length (0.14 mm a pixel).
It stands on its tripod foot (z = 0) with the glass facing -Y. The switches are on the +X side, the photographer's left.
No photo of the bare rear mount was found: its contacts and rear glass are generic. No lens hood, so the glass shows.
"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils import Matrix

BODY = mat("lens", "1b1c1e", rough=0.42)                         # lens barrel: next to no texture (see grain.ts)
SATIN = mat("satin", "17181a", rough=0.34)                      # the smoother rear barrel and front rim
RUBBER = mat("grip", "26272a", rough=0.58)
WELL = mat("well", "060607", rough=0.85)
CHROME = mat("chrome", "cfd1d4", metal=1, rough=0.22)
GOLD = mat("gold", "d9b45a", metal=1, rough=0.25)
GLASS = mat("glass", "07080c", rough=0.04, coat=1.0)
SCREEN = mat("screen", "08070c", rough=0.1, coat=1.0)            # switched off: nearly black, faintly purple
SLEEVE = mat("sleeve", "25272a", rough=0.6)                       # grey tube seen through the front glass
CLEAR, OPTIC = lens_glass()
WHITE = mat("white", "e9e9e6", rough=0.55)
SCUFF = mat("scuff", "3f4143", rough=0.6)
BARE = mat("bare", "85878a", metal=0.6, rough=0.45)
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/Barlow-Medium.ttf")

K = 0.14                                                        # mm per picture pixel
AX = (895 - 369) * K                                            # height of the lens's centre line above the foot's sole
def Y(u): return (u - 853) * K                                  # side-view pixels -> y (front is -)
def Z(v): return (895 - v) * K                                  # and height
C = (0, 0, AX)
def W(u): return -Y(u)                                          # distance forward, for lathe("-y")
def R(v): return (369 - v) * K                                  # radius of an outline point
def turn(o, up):
    """Roll a part made at +X round the lens: up = degrees above horizontal (90 = top, 180 = the far side)."""
    m = Matrix.Translation(C) @ Matrix.Rotation(-math.radians(up), 4, "Y") @ Matrix.Translation((0, 0, -AX))
    o.data.transform(m); return o
def made(up, fn):
    """Build parts at +X, then roll them into place."""
    k = len(PARTS); fn()
    for o in PARTS[k:]: turn(o, up)
def barrel(pts, m, seg=64, angle=30): return lathe("-y", C, [(r, W(u)) for u, r in pts], m, seg, angle)    # (pixel, radius), rear to front

def on(r, up, y):                                               # a point on the barrel, up in degrees
    a = math.radians(up); return Vector((r * math.cos(a), y, AX + r * math.sin(a)))
def outward(p): return Vector((p.x, 0, p.z - AX))
def upright(s, size, r, up, u, m=WHITE, align="CENTER", res=2):  # reads with the lens lying down, seen from its side
    text(s, size, m, lambda a, b: on(r, up + math.degrees(b / r), Y(u) + a), outward, align, res, FONT)
def around(s, size, r, up, u, m=WHITE, align="CENTER", res=2):   # reads round the barrel, letter tops toward the glass
    text(s, size, m, lambda a, b: on(r, up + math.degrees(a / r), Y(u) - b), outward, align, res, FONT)

def ribbed(u0, u1, r, depth, n, m, end=0.7, duty=0.5, soft=False):
    """A ribbed ring with few points: flat-topped ribs with sloping ends. u0 is the front. soft: rounded shading, for the fine grips."""
    bm, f = bmesh.new(), frame("-y", C); w0, w1 = W(u1), W(u0)
    def at(i, frac, q, w): a = TAU * (i + frac) / n; return bm.verts.new(f(q * math.cos(a), q * math.sin(a), w))
    ribs_ = [(at(i, 0, r - depth, w0), at(i, 0, r - depth, w1), at(i, 0.12, r, w0 + end), at(i, 0.12, r, w1 - end),
              at(i, duty, r, w0 + end), at(i, duty, r, w1 - end), at(i, duty + 0.12, r - depth, w0), at(i, duty + 0.12, r - depth, w1)) for i in range(n)]
    for i in range(n):
        a0, a1, b0, b1, c0, c1, d0, d1 = ribs_[i]; e0, e1 = ribs_[(i + 1) % n][:2]
        for g in ((a0, b0, b1, a1), (b0, c0, c1, b1), (c0, d0, d1, c1), (d0, e0, e1, d1), (a0, d0, c0, b0), (a1, b1, c1, d1)): bm.faces.new(g)
    return _obj(bm, m, angle=180 if soft else 20, recalc=False)

# ---- barrel, from the mount forward
BR = R(74)                                                      # main barrel, 82.6 mm across
barrel([(1622, 26.4), (1622, 33.2), (1617, R(122)), (1492, R(122)), (1491.5, 34.1)], SATIN)                   # rear barrel with the switches
barrel([(1492, R(122) - 0.25), (1488.5, R(122) - 0.25)], WHITE)                             # thin silver line
barrel([(1488.5, 34.0), (1488.5, R(120)), (1485, R(120)), (1485, 33.4)], SATIN)
ribbed(1420, 1485, R(117), 0.75, 124, RUBBER, 0.5, soft=True)                                         # control ring
barrel([(1421, 33.6), (1418, R(117)), (1414, R(116)), (1384, R(110)), (1376, R(105))], BODY)
barrel([(1376, R(105)), (1331, R(75.5)), (1327, BR), (1161, BR), (1159, BR - 0.6)], BODY)       # collar, with its sloping back
barrel([(1159, BR - 0.6), (1156, BR - 0.6)], WELL)                                          # hairline gap where the collar turns
mid = barrel([(1156, 0), (1156, BR - 0.6), (1155, BR), (953, BR), (951, BR - 0.6), (951, 0)], BODY)
barrel([(951, BR - 0.6), (947, BR - 0.6), (947, R(74)), (932, R(70.5)), (931, 40.8)], BODY)
FOCUS = [ribbed(786, 938, R(68.6), 1.0, 128, RUBBER, 1.1)]                                           # focus ring
barrel([(787, 40.8), (782, R(72)), (770, R(72)), (769, BR - 0.5), (766.5, BR - 0.5), (766, R(73)), (623, R(73)), (621, BR - 0.7), (618.5, BR - 0.7), (618, R(73)), (590, R(62)), (584, R(61.5)), (583, 42.5)], BODY)
ZOOM = [ribbed(290, 588, R(55.4), 1.1, 124, RUBBER, 2.0)]                                           # zoom ring
barrel([(292.5, 42.3), (291, R(60)), (254, R(60)), (253, R(60) - 0.6), (251, R(60) - 0.6), (250, R(60)), (224, R(60)), (219, R(57)), (218, 42.8)], BODY)
barrel([(183, 43.3), (177.5, 43.3)], WELL)                                               # floor of the slot between the two rows
ribbed(180.6, 219, R(55.6), 0.75, 144, RUBBER, 0.35, 0.6); ribbed(131, 179.4, R(55.6), 0.75, 144, RUBBER, 0.35, 0.6)     # fine two-row grip
barrel([(132, 42.6), (131, R(56)), (104, R(56)), (99, R(58.5)), (98, R(68)), (76, R(69)), (72, R(72)), (60, R(74)), (52, R(82)), (49, R(88)), (48.5, R(91))], SATIN)

# ---- inside the front: filter thread, stepped baffle, coated glass
th = [(48.5, R(91))]
for i in range(4): th += [(50 + i * 4.4, 38.4), (52.2 + i * 4.4, 37.8)]
barrel(th + [(68, 37.4), (76, 37.4), (76.5, 36.7), (84, 36.6)], SATIN, 64)
barrel([(84, 36.7), (90, 35.6), (118, 35.0)], WELL, 48)
barrel([(118, 35.1), (120, 34.2), (196, 32.6)], SLEEVE, 56)       # wide grey sleeve
barrel([(196, 32.7), (198, 30.6), (226, 29.6)], WELL, 48)
lathe("-y", C, [(36.5 * math.cos(i / 7 * math.pi / 2) if i < 7 else 0, W(92) + 5.5 * math.sin(i / 7 * math.pi / 2)) for i in range(8)], CLEAR, 48, angle=60)
# behind the second element: the barrel steps down past two pale ring edges to a small element deep inside
barrel([(225, 29.8), (288, 28.2)], WELL, 48)
barrel([(288, 28.3), (290, 26.2), (302, 25.9)], SLEEVE, 48)
barrel([(302, 26), (372, 24)], WELL, 48)
barrel([(372, 24.1), (374, 21.4), (384, 21.1)], SLEEVE, 48)
barrel([(384, 21.2), (452, 18.6)], WELL, 48)
dome("-y", C, 18.8, W(450), 4, CLEAR)
barrel([(452, 18.7), (524, 17)], WELL, 40)
barrel([(524, 17.1), (526, 14.8), (535, 14.6)], SLEEVE, 40)
barrel([(535, 14.7), (610, 13)], WELL, 40)
dome("-y", C, 13.2, W(608), 2.6, CLEAR, 32, 6)
barrel([(610, 13.1), (690, 11.5)], WELL, 32); lathe("-y", C, [(11.6, W(690)), (0, W(690))], WELL, 32)
g0, bulge = W(222), 4.6
front = lathe("-y", C, [(30.0 * math.cos(i / 11 * math.pi / 2) if i < 11 else 0, g0 + bulge * math.sin(i / 11 * math.pi / 2)) for i in range(12)], OPTIC, 56, angle=60)
def coated(p):
    """Overlapping soft reflections, as in multi-coated glass: (centre x, z, size, colour). Deep green with some magenta, as photographed."""
    out = Vector((0.004, 0.007, 0.007))
    for cx, cz, s, col in ((-8, 11, 14, (0.012, 0.05, 0.035)), (10, -9, 12, (0.07, 0.015, 0.075)), (-14, 17, 7, (0.02, 0.09, 0.08)), (13, 14, 5, (0.06, 0.05, 0.03)), (0, 0, 27, (0.004, 0.012, 0.015))):
        out += Vector(col) * math.exp(-((p.x - cx) ** 2 + (p.z - AX - cz) ** 2) / (s * s))
    return out * 0.45 * (1 - (math.hypot(p.x, p.z - AX) / 30.0) ** 6)     # faint: he wants to see through it
_c = front.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
for v in front.data.vertices: _c.data[v.index].color = (*coated(v.co), 1)

# ---- hood lugs on the nose: a raised arc above and below
def arc_bar(r0, r1, u0, u1, a0, a1, m, n=12):
    """A curved bar on the barrel between two angles (degrees up from +X)."""
    bm = bmesh.new(); rows = [[bm.verts.new(on(r, a0 + (a1 - a0) * i / n, Y(u))) for r, u in ((r0, u0), (r1, u0), (r1, u1), (r0, u1))] for i in range(n + 1)]
    bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    for p, q in zip(rows, rows[1:]):
        for j in range(4): bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    return _obj(bm, m, 0.25, 1)
for mid_a in (90, 270): arc_bar(41, 43.1, 80, 90, mid_a - 35, mid_a + 35, SATIN, 9)
for mid_a in (90, 270):
    for s in (-1, 1): arc_bar(41, 43.1, 80, 99, mid_a + s * 35 - 0.8, mid_a + s * 35 + 0.8, SATIN, 1)

# ---- buttons, information panel, and index marks
def button(u, boss=True):
    c = (0, Y(u), AX); f = lambda pts: [(r, BR + w) for r, w in pts]
    if boss: lathe("+x", c, f([(8.4, -1.6), (7.7, -0.1), (6.6, 0.65), (5.5, 0.75), (5.2, 0.45), (5.0, -0.4)]), BODY, 26)
    else: lathe("+x", c, f([(5.3, -0.7), (5.2, 0.14), (4.95, 0.2), (4.8, -0.4)]), BODY, 28)
    lathe("+x", c, f([(5.1, -0.35), (4.5, -0.35)]), WELL, 20)
    lathe("+x", c, f([(4.55, -0.5), (4.55, 0.55 if boss else 0.25), (4.2, 0.95 if boss else 0.5), (2.2, 0.8 if boss else 0.45), (0, 0.75 if boss else 0.4)]), RUBBER if boss else SATIN, 20)
for up in (0, 90, 180, 270): made(up, lambda: button(693))
button(1055); made(55, lambda: button(1054, False))
upright("L-Fn2", 3.1, R(73) + 0.07, 13.6, 693); upright("L-Fn", 3.1, BR + 0.07, 13.6, 1057); upright("DISP", 2.7, BR + 0.07, 65.2, 1054)

FL = 39.55                                                       # the flat the display sits in
top = lambda u, v: (Y(u), -(v - 369) * K)                         # picture from above -> (y, -x)
flat = [(-b, a) for a, b in [top(u, v) for u, v in ((1006, 284), (1096, 284), (1106, 305), (1112, 335), (1114, 367), (1112, 399), (1106, 430), (1096, 450), (1006, 450))]]
cut(mid, prism("+z", (0, 0, AX + FL), flat, 6, BODY, 0))
at = lambda u: (0, Y(u), 0)
prism("+z", (0, Y(1049), AX + FL - 0.2), rrect(23.0, 11.6, 1.2, 4), 1.0, SATIN, 0.35)
prism("+z", (0, Y(1055), AX + FL + 0.75), rrect(18.6, 7.8, 0.5, 2), 0.12, SCREEN, 0)
# the display stays dark: a lens off its camera has no power

for up in (0, 90, 180, 270):                                     # marks for lining up the collar
    if up == 90: made(up, lambda: prism("+x", (BR - 0.35, Y(1143), AX), rrect(1.9, 0.9, 0.4, 3), 0.44, WHITE, 0))
    else: made(up, lambda: disc("+x", (BR - 0.1, Y(1150), AX), 0.55, 0.17, WHITE, 0.03, 8))
    made(up, lambda: disc("+x", (BR - 0.1, Y(1174), AX), 0.55, 0.17, WHITE, 0.03, 8))
made(90, lambda: disc("+x", (R(73) - 0.1, Y(627), AX), 0.55, 0.17, WHITE, 0.03, 8))
made(90, lambda: disc("+x", (R(68) - 0.3, Y(98.6), AX), 0.6, 1.2, WHITE, 0.03, 8))
made(90, lambda: lathe("+x", (R(122) - 0.4, Y(1600), AX), [(1.35, 0), (1.35, 0.6), (1.0, 0.95), (0, 1.1)], WHITE, 20))    # mounting dot

# ---- lettering round the barrel
def cone(u): return R(73) + (R(62) - R(73)) * (618 - u) / 28 + 0.09  # the sloping band behind the zoom ring
def zoom_mark(s, deg):
    r = R(68)
    text(s, 3.1, WHITE, lambda a, b: on(cone(603 - b / K), 90 - deg + math.degrees(a / r), Y(603) - b), outward, "CENTER", 1, FONT)
n0 = len(PARTS)                                                 # the numbers turn with the zoom ring, past the dot behind them
for s, d in (("70", 0), ("85", 15.8), ("105", 33.8), ("135", 53), ("200", 80)): zoom_mark(s, d)
ZOOM += PARTS[n0:]
around("Z  70-200mm  1:2.8  VR S  \u00f877", 2.6, R(56) + 0.07, 90, 114, res=1)
around("70-200/2.8 S", 4.3, R(122) + 0.07, 90, 1546)

# ---- switch panel
RB = R(122)
def slider(v, right):
    """A sunken slot with a sliding knob, seated on the rear barrel."""
    up = math.degrees(math.asin((369 - v) * K / RB))
    def parts():
        c = (RB - 0.25, Y(1558), AX)
        prism("+x", c, rrect(13.4, 5.5, 0.8, 3), 0.5, SATIN, 0.2, 1)
        prism("+x", (RB + 0.26, Y(1558), AX), rrect(12.4, 4.5, 0.5, 2), 0.02, WELL, 0)
        prism("+x", (RB - 0.2, Y(1550), AX), rrect(6.0, 4.1, 0.5, 2), 1.5, SATIN, 0.35, 2)
        for i in (-2.1, -1.4, 1.4, 2.1): box(RB + 1.25, RB + 1.55, Y(1550) + i - 0.16, Y(1550) + i + 0.16, AX - 1.6, AX + 1.6, SATIN, 0)
        box(RB + 1.25, RB + 1.72, Y(1550) - 0.28, Y(1550) + 0.28, AX - 1.8, AX + 1.8, WHITE, 0.1, 1)
    made(up, parts)
def line(u0, u1, v0, v1):                                        # thin printed line, drawn on the barrel
    def p(u, v): return on(RB + 0.07, math.degrees(math.asin((369 - v) * K / RB)), Y(u))
    bm = bmesh.new(); bm.faces.new([bm.verts.new(p(*q)) for q in ((u0, v0), (u0, v1), (u1, v1), (u1, v0))]); bm.normal_update()
    for f in bm.faces:
        if f.normal.x < 0: f.normal_flip()
    _obj(bm, WHITE, recalc=False)
elev = lambda v: math.degrees(math.asin((369 - v) * K / RB))
slider(282, False); slider(456, True)
line(1512, 1550, 257.2, 259.2); line(1548, 1550, 257.2, 263); line(1566, 1604, 257.2, 259.2); line(1566, 1568, 257.2, 263)
line(1512, 1550, 478.6, 480.6); line(1548, 1550, 475, 480.6); line(1566, 1604, 478.6, 480.6); line(1566, 1568, 475, 480.6)
upright("A", 2.6, RB + 0.07, elev(248), 1523); upright("M", 2.6, RB + 0.07, elev(248), 1591)
upright("FULL", 2.3, RB + 0.07, elev(491), 1530, res=1); upright("\u221e-5m", 2.3, RB + 0.07, elev(491), 1586, res=1)
prism("+x", (RB - 0.35, Y(1560), AX), rrect(12.6, 10.4, 0.6, 3), 0.5, SATIN, 0.15, 1)           # name plate, left unbranded
prism("+x", (RB + 0.1, Y(1560), AX), rrect(11.6, 9.4, 0.4, 2), 0.12, GLASS, 0)
text("S", 6.4, WHITE, lambda a, b: (RB + 0.26, Y(1560) + a, AX + b), (1, 0, 0), res=2, font=FONT)

# ---- rear mount
lathe("+y", C, [(26.4, Y(1622)), (26.4, Y(1628))], SATIN, 64)
lathe("+y", C, [(27.6, Y(1621)), (27.6, Y(1627)), (27.2, Y(1629)), (25.9, Y(1629)), (25.9, Y(1649)), (25.5, Y(1652)), (24.2, Y(1652)), (24.0, Y(1640))], CHROME, 56)
for a0, a1 in ((-14, 38), (76, 128), (166, 218), (256, 308)): arc_bar(25, 27.0, 1639, 1651, a0, a1, CHROME, 6)
lathe("+y", C, [(24.1, Y(1650)), (22.6, Y(1649)), (22.0, Y(1625)), (17.5, Y(1618)), (17, Y(1600))], WELL, 32)
dome("+y", C, 17.2, Y(1600), 2, CLEAR, 36)
lathe("+y", C, [(17.1, Y(1600)), (16, Y(1540))], WELL, 32); lathe("+y", C, [(16.1, Y(1540)), (13.8, Y(1538)), (13.6, Y(1529))], SLEEVE, 32)
lathe("+y", C, [(13.7, Y(1529)), (12.6, Y(1465))], WELL, 32); dome("+y", C, 12.8, Y(1467), 1.8, CLEAR, 32, 6)
lathe("+y", C, [(12.7, Y(1465)), (11.4, Y(1395)), (0, Y(1395))], WELL, 32)
arc_bar(20.6, 23.2, 1630, 1653, 238, 302, RUBBER, 8)
for i in range(11): t = math.radians(243 + 5.4 * i); lathe("+y", (21.9 * math.cos(t), Y(1652.5), AX + 21.9 * math.sin(t)), [(0.62, 0), (0.62, 0.35), (0, 0.6)], GOLD, 6)
for a in (55, 145, 235, 325): t = math.radians(a); lathe("+y", (26.7 * math.cos(t), Y(1628.6), AX + 26.7 * math.sin(t)), [(0.8, 0), (0.7, 0.2), (0, 0.2)], SCUFF, 8)

# ---- tripod collar: clamp knob, base block, foot
def clamp():
    c = (0, Y(1255), AX)
    lathe("+x", c, [(7.2, BR - 2.5), (7.2, BR + 1.5)], SATIN, 28)
    knurl_lean("+x", c, 10.9, 1.2, 42, BR + 0.9, BR + 9.3, RUBBER, 0.62)
    lathe("+x", c, [(9.6, BR + 0.95), (10.4, BR + 0.9)], RUBBER, 24)
    lathe("+x", c, [(9.9, BR + 9.0), (9.9, BR + 9.6), (10.5, BR + 9.7), (10.5, BR + 10.5), (10.0, BR + 11.0), (9.2, BR + 11.1), (0, BR + 11.1)], SATIN, 36)
made(-40, clamp)
prism("+x", (-17, 0, 0), [(Y(1160), Z(600)), (Y(1160), Z(684)), (Y(1345.5), Z(684)), (Y(1381), Z(630)), (Y(1379), Z(590))], 34, BODY, 1.4, 3)
for sx in (1, -1): hull([(sx * x, y, z) for y in (Y(1166), Y(1350)) for x, z in ((12, Z(672)), (17, Z(672)), (12, Z(610)), (25, Z(612)))], BODY, 0.8, 2)     # shoulders into the ring
arc = lambda cu, cv, r, a0, a1, n: [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cv - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
side = [(1163, 687), (1344, 687), (1208, 889), (1200, 895), (764, 895), (746, 886), (740, 876), (740, 846), (752, 837), (1068, 826)] + [(1088, 824), (1108, 815), (1125, 802), (1139, 784), (1148, 764)]
foot = prism("+x", (-15, 0, 0), [(Y(u), Z(v)) for u, v in side], 30, BODY, 1.5, 3)
corners = [prism("+z", (sx * 15, Y(740), -3), [(sx * 2, -2), (sx * 2, 7)] + [(sx * (7 * math.cos(t) - 7), 7 - 7 * math.sin(t)) for t in (math.pi / 16 * i for i in range(9))] + [(sx * -7, -2)], 20, BODY, 0) for sx in (1, -1)]
cut(foot, *corners)
for u in (852, 1066):                                            # notches in the edge, and the two screw holes they mark
    for sx in (1, -1): prism("+x" if sx > 0 else "-x", (sx * 14.95, Y(u), Z(875)), [(-0.45, -2.6), (0.45, -2.6), (0.45, 2.2), (-0.45, 2.2)], 0.1, WELL, 0)
    zt = Z(837 - 11 * (u - 752) / 316)
    lathe("+z", (0, Y(u), zt - 0.05), [(2.9, 0.1), (2.6, 0.22), (0, 0.22)], WELL, 24)
    lathe("-z", (0, Y(u), 0), [(4.9, -0.1), (4.9, 0.12), (3.4, 0.12), (3.2, -1.2)], CHROME, 18); disc("-z", (0, Y(u), 0.4), 3.4, 0.5, WELL, 0.05, 18)
for x0, x1 in ((-12.5, -5.6), (5.6, 12.5)): box(x0, x1, Y(770), Y(1180), -0.35, 0.6, RUBBER, 0.25, 1)
# release catch in the crook of the foot, and the locking knob on the far side
lean = math.radians(13)                                           # the tab tips toward the glass at the bottom
f = lambda u, v, w: Vector((u, Y(1147) - w * math.cos(lean) + v * math.sin(lean) * 1.0, Z(752) + v * math.cos(lean) + w * math.sin(lean) * -1.0))
def tab(outline, w0, w1, m, b): return hull([f(u, v, w) for u, v in outline for w in (w0, w1)], m, b, 2)
hull([(x, Y(u), Z(v)) for x in (-6.4, 6.4) for u, v in ((1157, 710), (1146.4, 768), (1170, 710), (1170, 768))], WELL, 0, 1)                         # dark slot it sits in
tab([(-4.9, -5.4), (4.9, -5.4), (4.9, 4.4), (-4.9, 4.4)], -1.5, 2.4, SATIN, 0.7)
tab([(-2.6, 4.0), (2.6, 4.0), (2.6, 6.4), (-2.6, 6.4)], -1.5, 1.2, SATIN, 0.5)
for v in (-3.7, -2.5): tab([(-3.6, v - 0.28), (3.6, v - 0.28), (3.6, v + 0.28), (-3.6, v + 0.28)], 2.2, 2.75, SATIN, 0.15)
text("PUSH", 2.7, SCUFF, lambda a, b: f(a, b + 1.2, 2.47), (0, -1, 0), res=1, font=FONT)
L = (-14.9, Y(1218), Z(752))
lathe("-x", L, [(0, 0), (9.4, 0), (9.4, 0.8), (8.4, 1.1)], SATIN, 26)
knurl_lean("-x", L, 9.2, 0.7, 20, 1.0, 5.6, RUBBER, 0.62)
lathe("-x", L, [(9.0, 5.3), (9.0, 6.0), (8.5, 6.5), (6.6, 6.5), (6.3, 6.1), (0, 6.1)], SATIN, 26)

# ---- light wear: rubbed edges on the foot and rim, a few fine scratches
def flecks(place, L, half, m, seed, gap, sizes=(1.2, 2, 3, 6)):
    """Ragged worn patches along a line. place(s, t) -> point: s mm along, t from -1 to 1 across, already lifted off the surface."""
    rnd, bm, s = random.Random(seed), bmesh.new(), 0.0; s = rnd.uniform(0, gap)
    while s < L - 1:
        ln = min(rnd.choice(sizes) * rnd.uniform(0.7, 1.3), L - s); k = max(2, min(7, int(ln / 1.1))); prev = None
        for i in range(k + 1):
            fat = 0.15 + math.sin(math.pi * i / k) ** 0.6 * rnd.uniform(0.4, 1); mid_t = rnd.uniform(-0.15, 0.15)
            row = [bm.verts.new(place(s + ln * i / k, max(-1, min(1, mid_t + half * fat * e)))) for e in (-1, 0, 1)]
            if prev:
                for j in (0, 1): bm.faces.new((prev[j], prev[j + 1], row[j + 1], row[j]))
            prev = row
        s += ln + rnd.expovariate(1 / gap)
    return bm
def facing(bm, want, m):
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(want(f.calc_center_median())) < 0: f.normal_flip()
    _obj(bm, m, recalc=False, angle=60)
def foot_edge(p0, p1, sx, n, seed, gap=16):
    """Along one long edge of the foot (side-view pixels); n = the narrow face's outward (y, z)."""
    a, b = Vector((sx * 15, Y(p0[0]), Z(p0[1]))), Vector((sx * 15, Y(p1[0]), Z(p1[1]))); X, N = Vector((sx, 0, 0)), Vector((0, *n)).normalized(); d = (b - a).normalized()
    def place(s, t): q = math.pi / 4 * (1 + t); return a + d * s - (X + N) * 1.5 + (X * math.cos(q) + N * math.sin(q)) * 1.62
    facing(flecks(place, (b - a).length, 0.85, BARE, seed, gap), lambda p: X + N, BARE)
for sx in (1, -1):
    foot_edge((775, 895), (1190, 895), sx, (0, -1), 10 + sx, 13); foot_edge((800, 835.4), (1060, 826.3), sx, (-0.03, 1), 20 + sx, 20); foot_edge((1336, 699), (1214, 880), sx, (0.83, -0.56), 30 + sx, 15)
def rim(u, r, a0, a1, seed, gap, m, wide=0.35):
    facing(flecks(lambda s, t: on(r + 0.06, a0 + math.degrees(s / r), Y(u) + t * wide), math.radians(a1 - a0) * r, 0.8, m, seed, gap), outward, m)
rim(101.5, R(57.3) + 0.02, 0, 360, 41, 26, SCUFF); rim(1329, R(75) + 0.02, 0, 360, 43, 24, SCUFF); rim(1617.5, R(122), 0, 360, 44, 30, SCUFF, 0.25)
def scratch(n, u0, u1, a0, a1, r, seed):
    rnd, bm = random.Random(seed), bmesh.new()
    for _ in range(n):
        u, a, ln, sl = rnd.uniform(u0, u1), rnd.uniform(a0, a1), rnd.uniform(2, 8), rnd.gauss(0, 0.9); w = rnd.uniform(0.04, 0.1)
        pts = [(u + ln / K * q * math.cos(sl), a + math.degrees(ln * q * math.sin(sl) / r) + rnd.uniform(-0.15, 0.15)) for q in (0, 0.35, 0.7, 1)]
        if any(p[0] > u1 or p[0] < u0 for p in pts): continue
        row = [[bm.verts.new(on(r + 0.06, q[1] + e * math.degrees(w * (0.2 if i in (0, 3) else 1) / r), Y(q[0]))) for e in (-1, 1)] for i, q in enumerate(pts)]
        for p, q in zip(row, row[1:]): bm.faces.new((p[0], p[1], q[1], q[0]))
    facing(bm, outward, SCUFF)
scratch(5, 1200, 1322, -70, -15, BR, 51)                          # round the clamp knob
def twist(u0, u1, r, a0, a1, n, seed, m, place=None):
    """Fine rubbed lines running round the barrel, left by something that twists on and off."""
    rnd, bm = random.Random(seed), bmesh.new(); at = place or (lambda a, u, e: on(r + 0.07, a, Y(u) + e))
    for _ in range(n):
        u, a, sp, w = rnd.uniform(u0, u1), rnd.uniform(a0, a1), rnd.choice((6, 9, 14, 24)), rnd.uniform(0.05, 0.13); k = max(3, int(sp / 4)); row = []
        for i in range(k + 1): q = w * (0.2 if i in (0, k) else 1); row.append([bm.verts.new(at(a + sp * i / k, u, e * q)) for e in (-1, 1)])
        for p, q in zip(row, row[1:]): bm.faces.new((p[0], p[1], q[1], q[0]))
    return bm
facing(twist(105, 122, R(56), 95, 445, 16, 61, None), outward, SCUFF)                      # hood, twisting on
facing(twist(91.5, 97, R(68.2) + 0.05, 0, 360, 14, 62, None), outward, SCUFF)
for mid_a in (90, 270): facing(flecks(lambda s, t: on(43.17, mid_a - 33 + math.degrees(s / 43.1), Y(85) + t * 0.5), math.radians(66) * 43.1, 0.8, BARE, 63 + mid_a, 5), outward, BARE)
ring = lambda a, r, e: Vector(((r + e) * math.cos(math.radians(a)), Y(1652) + 0.05, AX + (r + e) * math.sin(math.radians(a))))
facing(twist(24.5, 25.4, 0, 0, 360, 12, 64, None, ring), lambda p: Vector((0, 1, 0)), SCUFF)                                # metal mount, twisting on
facing(twist(1632, 1637, 25.92, 0, 360, 10, 65, None), outward, SCUFF)
knob = lambda s, t: ((10.52 * math.cos(s / 10.5), 10.52 * math.sin(s / 10.5), BR + 10.1 + t * 0.3))
def knob_wear():
    bm = flecks(lambda s, t: Vector((knob(s, t)[2], Y(1255) + knob(s, t)[0], AX + knob(s, t)[1])), TAU * 10.5, 0.8, BARE, 66, 5, (1, 1.5, 3)); facing(bm, lambda p: Vector((0, p.y - Y(1255), p.z - AX)), BARE)
made(-40, knob_wear)
rnd, bm = random.Random(67), bmesh.new()                          # underside of the foot: dragged along tripod plates
for _ in range(26):
    x, y, ln = rnd.uniform(-13, 13), rnd.uniform(Y(770), Y(1130)), rnd.uniform(4, 16); dx, w = rnd.uniform(-1, 1), rnd.uniform(0.08, 0.22)
    if y + ln > Y(1190): continue
    a, b, c, d = [bm.verts.new((x + k * dx + e * w * g, y + k * ln, -0.06)) for k, e, g in ((0, 0, 1), (0.4, 1, 1), (1, 0, 1), (0.4, -1, 1))]; bm.faces.new((a, b, c, d))
facing(bm, lambda p: Vector((0, 0, -1)), SCUFF)

finish("telephoto", arg("--out"), arg("--renders"), cull=not arg("--fast"), groups={       # the bands beside the grips are plain and round, so they can stay put
    "telephoto": ([o for o in PARTS if o not in ZOOM + FOCUS], (0, 0, 0), None), "zoom-ring": (ZOOM, C, "telephoto"), "focus-ring": (FOCUS, C, "telephoto")}, views=(
    ("site", (0.62, 0.0, 0.78)), ("side", (1, 0, 0.02)), ("top", (0.02, 0, 1)), ("front", (0.75, -1, 0.35)), ("right", (-1, -0.25, 0.12)), ("rear", (0.55, 1, 0.35)),
    ("switches", (1, 0.3, 0.12), (34, 85, AX), 34), ("panel", (0.5, 0, 1), (10, 25, AX + 36), 34), ("glass", (0.55, -1, 0.45), (0, -100, AX), 50), ("foot", (0.8, -0.75, 0.1), (0, 25, 25), 52), ("catch", (0.45, -1, 0.1), (0, 42, 22), 22), ("belly", (0.5, -0.3, -0.9), (0, 20, 20), 60), ("knob", (1, -0.25, 0.05), (40, 57, 45), 24), ("grip", (1, -0.25, 0.4), (30, -88, AX + 15), 26)))
