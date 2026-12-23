"""Wendougee Lita LA in black (KEV-561) with a 13-inch iPad Pro on its tablet stand, an oak-handled bottomless portafilter locked in, and an empty glass.
Body 260 W x 386 D x 334 H mm (retailer's figures); everything else is read off the product photos in reference/lita-la, scaled by those, about +-4 mm.
iPad 281.6 x 215.5 x 5.1 mm (Apple). Its screen is Kevan's Exact Extract app, laid out after a real capture: small print is bars.
Guesses: the back below the photos' edge, the two nozzles under the group, and the small post behind the tray (left out: its use isn't clear).
Front faces -Y, z is up. The stream and the coffee are made in object-moves.ts. Units mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils import Matrix
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
BLACK = mat("satin", "1c1d1f", metal=0.25, rough=0.42); GLOSS = mat("gloss", "08090a", rough=0.12); CHROME = mat("steel", "cfd0d1", metal=1.0, rough=0.14); RUBBER = mat("rubber", "141517", rough=0.7)
DARK = mat("well", "050506", rough=0.8); GRID = mat("grid", "232527", metal=0.6, rough=0.4); OAK = mat("wood", "b9814e", rough=0.5); PRINT = mat("print", "d3d4d6", rough=0.5)
GLASS = mat("frontglass", "1b1f20", rough=0.05); next(n for n in GLASS.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.13
FACE, GX, GY = -71.0, -34.0, -113.0                              # the body's front face; the group's centre

# ===== base: four legs, arches between them, a drawer front =====
def slab(w, d, r, z, dy=0): return [(x, y + dy, z) for x, y in rrect(w, d, r, 6)]
base = loft([slab(256, 382, 10, 3), slab(260, 386, 12, 5), slab(258, 384, 12, 30), slab(255, 381, 12, 52), slab(252, 378, 11, 54)], BLACK, 30)
cut(base, hull([(x * s, y, z) for x, z in ((94, 0), (90, 14)) for s in (-1, 1) for y in (-220, 220)] + [(s * 94, y, -5) for s in (-1, 1) for y in (-220, 220)], BLACK, 0),
          hull([(x, y * s, z) for y, z in ((140, 0), (128, 14)) for s in (-1, 1) for x in (-160, 160)] + [(x, s * 140, -5) for s in (-1, 1) for x in (-160, 160)], BLACK, 0))
for x in (-111, 111):
    for y in (-172, 172): lathe("-z", (x, y, 4), [(10, 0), (10, 3.4), (9.4, 4), (0, 4)], RUBBER, 24)
for x in (-98, 98): box(x - 0.45, x + 0.45, -193.3, -190, 15, 52, DARK, 0)             # the drawer's joints
label("on·off", 9, PRINT, "+x", (129.3, 40, 38), font=MED, res=1)

# ===== drip tray: steel rim, slotted grid, and the steel lip that climbs the body behind it =====
def rim(g, z): return [(x, y - 126, z) for x, y in rrect(252 - 2 * g, 134 - 2 * g, 12 - g, 6)]
loft([rim(0, 53.5), rim(0, 75.5), rim(0.6, 76.7), rim(1.8, 77), rim(3.4, 77), rim(3.8, 76.4), rim(3.8, 74)], CHROME, 30, caps=(True, False))
loft([rim(3.7, 74), rim(3.7, 74.8)], GRID, 30)
slots = bmesh.new()
for j in range(9):
    for i in range(24):
        x, y = -115 + i * 10 + (5 if j % 2 else 0), -183 + j * 13
        if abs(x) < 118: slots.faces.new([slots.verts.new((x + u, y + v, 75.0)) for u, v in ((-1.9, -4.6), (1.9, -4.6), (1.9, 4.6), (-1.9, 4.6))])
_obj(slots, DARK, recalc=False)
hull([(s * 122, y, z) for s in (-1, 1) for y, z in ((-60, 70), (-66, 76.5), (-59, 98), (-52, 98), (-52, 70))], CHROME, 1.2)

# ===== body: a wrapped shell over a narrower lower part =====
box(-103, 103, -58, 181, 50, 140, BLACK, 5, 3)
def shell_outline():
    out = []
    for cx, cy, r, a0 in ((112 - 26, 188 - 26, 26, 0), (-112 + 26, 188 - 26, 26, 90), (-112 + 7, FACE + 7, 7, 180), (112 - 7, FACE + 7, 7, 270)):
        for i in range(9): a = math.radians(a0 + 90 * i / 8); out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out
body = prism("+z", (0, 0, 80), shell_outline(), 254, BLACK, 0)
cut(body, hull([(x, y, z) for x in (-140, 140) for y, z in ((-100, 60), (-100, 99.0), (220, 139), (220, 60))], BLACK, 0))      # its lower edge climbs toward the back
top = prism("+z", (0, 0, 333.6), [(x * 0.988, (y - 58) * 0.99 + 58) for x, y in shell_outline()], 1.2, BLACK, 0.6, 2)
label("wendougee", 13.6, PRINT, "-y", (108 - 60 / 2 - 12, FACE - 0.15, 124), font=MED, res=2)
# ----- round display: 92 degrees over a blue glow
RX, RZ = 82.0, 283.0
lathe("-y", (RX, FACE + 0.5, RZ), [(23.6, 0), (23.6, 1.2), (22.8, 1.9), (0, 1.9)], GLOSS, 56)
def tilt_none(p): return p
def lin(h): return srgb(h)
def dial():
    V, C, Fc = [], [], []; rows = [(-20.5 + i * 41 / 12) for i in range(13)]
    for z in rows:
        w = math.sqrt(max(0, 21.0 ** 2 - z * z)); t = max(0, min(1, (2 - z) / 20)); c = [a * t ** 1.4 + b * (1 - t ** 1.4) for a, b in zip(lin("2b8cf0"), lin("060709"))]
        for u in (-1, -0.5, 0, 0.5, 1): V.append((RX + w * u, FACE - 1.55, RZ + z)); C.append(c)
    for i in range(12):
        for k in range(4): a = i * 5 + k; Fc.append((a, a + 1, a + 6, a + 5))
    picture(V, Fc, C)
dial(); label("92", 17, PRINT, "-y", (RX - 1.5, FACE - 1.75, RZ + 1.5), font=BOLD, res=2)

# ===== brew group: steel underside, black drum, glossy cap =====
g = (GX, GY, 0)
lathe("+z", g, [(36, 229), (47, 229), (54.5, 233), (57.2, 239), (57.6, 246.5), (56, 247)], CHROME, 72, 35)
lathe("+z", g, [(0, 231), (30, 231), (30, 229), (36, 229)], DARK, 40)
lathe("+z", g, [(56, 246.6), (58.6, 246.6), (59, 247.2), (59, 307.4), (58.4, 308), (57, 308)], BLACK, 72, 35)
lathe("+z", g, [(57, 307.8), (57.6, 308.2), (57.6, 334), (56.2, 337.6), (53, 339), (47, 339), (45, 337), (44, 330), (0, 330)], GLOSS, 72, 35)
box(GX - 58, GX + 72, GY + 12, FACE + 3, 247, 308, BLACK, 3, 3)                       # the block that carries it
box(GX - 45, GX + 45, GY + 20, FACE + 3, 308, 333, BLACK, 3, 2)

# ===== portafilter: a steel ring with the basket showing below, neck, oak handle toward the front =====
P0 = 201.0
lathe("+z", (GX, GY, P0), [(28.5, 0.6), (30.6, 0), (33.6, 0), (34.6, 0.9), (34.8, 17), (35.4, 18), (35.4, 25), (33, 27), (33, 30)], CHROME, 64, 35)
lathe("+z", (GX, GY, P0), [(0, 5.0), (25.5, 5.0), (27, 4.0), (28.5, 0.6)], CHROME, 48, 40)      # the basket's underside
for s in (0, 1): prism("+z", (GX, GY, P0 + 18.5), [(r * math.cos(a), r * math.sin(a)) for r, q in ((41, (-13, -6, 0, 6, 13)), (34, (15, 0, -15))) for a in (math.radians(180 * s + k) for k in q)], 5, CHROME, 0.6)
TURN = math.radians(-90 + 9); DOWN = math.radians(-7)            # toward the front, a touch to the right, sloping down a little
def along(profile, m, seg=48, angle=35):
    o = lathe("+x", (0, 0, 0), profile, m, seg, angle); M = Matrix.Translation((GX, GY, P0 + 13)) @ Matrix.Rotation(TURN, 4, "Z") @ Matrix.Rotation(-DOWN, 4, "Y"); o.data.transform(M); return o
along([(11, 30), (9.2, 36), (7.6, 44), (7.2, 56), (7.8, 60), (10.8, 60.5), (11.2, 62), (11.2, 66)], CHROME)
along([(0, 64), (11.0, 64), (12.4, 66), (13.2, 84), (14.2, 118), (15.2, 150), (15.4, 160), (14.6, 164.5), (12.4, 167), (0, 167.6)], OAK, 48, 40)

# ===== steam wand on the left: round flange, bent tube, black sleeve, steel tip =====
WX, WZ = -92.0, 281.0
lathe("-y", (WX, FACE + 0.5, WZ), [(12, 0), (12, 2.5), (10.5, 4), (6, 4.4)], CHROME, 36)
P1 = (-130.0, -112.0)                                            # where it hangs, x and y
def pipe(pts, r, m, seg=16, caps=True):
    """A tube through many points, with one radius each or one for all."""
    Q = [Vector(p) for p in pts]; R = r if isinstance(r, (list, tuple)) else [r] * len(Q); rings, side = [], None
    for i, q in enumerate(Q):
        d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); side = (side - d * side.dot(d)).normalized() if side else d.orthogonal().normalized(); up = d.cross(side)
        rings.append([q + (side * math.cos(TAU * j / seg) + up * math.sin(TAU * j / seg)) * R[i] for j in range(seg)])
    return loft(rings, m, 50, caps=(caps, caps))
def bez(p, n): p = [Vector(q) for q in p]; return [p[0] * (1 - t) ** 3 + p[1] * 3 * t * (1 - t) ** 2 + p[2] * 3 * t * t * (1 - t) + p[3] * t ** 3 for t in (i / n for i in range(n + 1))]
bend = bez([(WX, FACE - 2, WZ), (WX - 8, FACE - 24, WZ + 5), (P1[0], P1[1] + 4, WZ + 6), (P1[0], P1[1], WZ - 24)], 18)
pipe(bend[:7], 4.6, CHROME); pipe(bend[5:] + [Vector((*P1, WZ - 60)), Vector((*P1, WZ - 64))], [7.2] + [7.8] * 12 + [7.8] * (len(bend) - 5 - 13) + [7.8, 6.6], RUBBER)
pipe([(*P1, WZ - 62), (*P1, 120), (*P1, 112), (*P1, 108), (*P1, 107)], [3.6, 3.6, 4.4, 4.4, 3.0], CHROME)

# ===== the glass, standing on the tray under the basket =====
n0 = len(PARTS); TRAY = 75.2
lathe("+z", (GX, GY, TRAY), [(0, 0.2), (21, 0), (22.8, 1.2), (24.2, 10), (27.4, 76), (27.3, 77.4), (26.4, 77.8), (25.4, 77.2), (25.1, 76), (22.4, 9.4), (20.5, 7), (0, 6.6)], GLASS, 64, 40)
CUP = PARTS[n0:]; FLOOR = (GX, GY, TRAY + 6.8)

# ===== iPad: built flat (x right, y up, z out of the screen), then stood up on the machine =====
n0 = len(PARTS); IW, IH, IT = 281.6, 215.5, 5.1
def pad(gap, z, r=12.5): return [(x, y, z) for x, y in rrect(IW - 2 * gap, IH - 2 * gap, r - gap, 10)]
loft([pad(0.9, -IT), pad(0.25, -IT + 0.35), pad(0, -IT + 1.0), pad(0, -0.7), pad(0.2, -0.25), pad(0.7, 0)], mat("silver", "55575b", metal=0.9, rough=0.34), 35, caps=(True, False))
loft([pad(0.7, -0.5), pad(0.7, 0.0)], GLOSS, 35, caps=(False, True))
U = 264.8 / 1000; LV = 0.13                                      # the app is laid out 1000 x 750, y down
X = lambda x: (x - 500) * U; Y = lambda y: (375 - y) * U
def paint(o, h):
    """Gives a flat shape one colour in the shared picture material, so the whole screen is one draw."""
    o.data.materials.clear(); o.data.materials.append(PICTURE); c = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k in range(len(o.data.vertices)): c.data[k].color = (*srgb(h), 1)
    return o
PICTURE = picture([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)], [(0, 0, 0)] * 3).data.materials[0]; o = PARTS.pop(); bpy.data.objects.remove(o)
def poly(pts, h, k):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((X(x), Y(y), LV * k)) for x, y in pts]); bm.normal_update()
    if f.normal.z < 0: bmesh.ops.reverse_faces(bm, faces=[f])
    return paint(_obj(bm, PICTURE, recalc=False), h)
def rr(x0, y0, x1, y1, h, k, r=9, seg=3): return poly([((x0 + x1) / 2 + x, (y0 + y1) / 2 + y) for x, y in rrect(x1 - x0, y1 - y0, r, seg)], h, k)
def say(s, size, x, y, h, k=4, font=BOLD, align="LEFT"): return paint(label(s, size * U, PICTURE, "+z", (X(x), Y(y), LV * k), font=font, align=align, res=1), h)
def bar(x, y, w, h="6e6e78", t=7, k=4): return poly([(x, y - t / 2), (x + w, y - t / 2), (x + w, y + t / 2), (x, y + t / 2)], h, k)
BG, PANEL, TILE, INK, MUTE, GREEN, BLUE, TAN, RED = "0b0b0d", "1d1c23", "2a2932", "f4f4f6", "8d8d97", "52d583", "5ea6fa", "d6a562", "f0685e"
rr(0, 0, 1000, 750, BG, 1, 26, 6)
# profiles
rr(12, 12, 190, 738, PANEL, 2, 14); say("Exact Extract", 21, 26, 38, INK); bar(26, 66, 40, MUTE, 6)
rr(20, 82, 182, 132, "24342f", 3)
for y, w, h in ((98, 84, GREEN), (156, 124, "b9b9c1"), (208, 74, "b9b9c1"), (260, 66, "b9b9c1")): bar(30, y, w, h, 10); bar(30, y + 18, w * 0.8 + 18, "62626b", 6)
rr(20, 300, 182, 332, "24232b", 3); bar(54, 316, 94, "5d7a69", 9); bar(26, 684, 150, "34333d", 2); bar(44, 712, 52, "8fd9ab", 10)
# toolbar
rr(198, 12, 988, 58, PANEL, 2, 14)
for x, w in ((210, 50), (278, 38)): poly([(x + 4 * math.cos(TAU * i / 10), 35 + 4 * math.sin(TAU * i / 10)) for i in range(10)], GREEN, 4); bar(x + 10, 35, w, "d5d5da", 9)
bar(342, 35, 84, "d5d5da", 9); bar(446, 35, 84, "d5d5da", 9); rr(560, 20, 660, 50, TILE, 3); bar(596, 35, 26, GREEN, 10); rr(676, 20, 730, 50, "24342f", 3); bar(688, 35, 30, GREEN, 10)
for x, w in ((742, 62), (814, 82), (906, 72)): rr(x, 20, x + w, 50, "24232b", 3); bar(x + 12, 35, w - 24, "5a5a63", 9)
# title, clock, and weight
say("Classic 9 bar", 28, 204, 86, INK); bar(386, 88, 190, MUTE, 8)
CELL, BIG = 20.0, 40.0                                           # each figure gets a cell of its own, so nothing shifts while it counts
def figures(s, x, y):                                            # the dot's cell is half as wide
    out = []
    for ch in s:
        w = CELL * (0.5 if ch == "." else 1); out.append(say(ch, BIG, x + w / 2, y, INK, 4, BOLD, "CENTER")); x += w
    return out
CLOCK_X, GRAMS_X, NUM_Y = 700.0, 820.0, 84.0
CLOCK, GRAMS = figures("28.0", CLOCK_X, NUM_Y), figures("36.0", GRAMS_X, NUM_Y); say("s", 18, 776, 92, MUTE, 4, MED); say("/ 36 g", 20, 898, 91, MUTE, 4, MED)
# chart
rr(198, 112, 988, 512, PANEL, 2, 14); L, R_, T, B = 236.0, 944.0, 128.0, 424.0
poly([(L, T), (R_, T), (R_, B), (L, B)], "1d2a27", 3)
for v in (5, 10): poly([(L, B - (B - T) * v / 12 - 0.8), (R_, B - (B - T) * v / 12 - 0.8), (R_, B - (B - T) * v / 12 + 0.8), (L, B - (B - T) * v / 12 + 0.8)], "31423e", 4)
for v in (0, 5, 10): bar(216, B - (B - T) * v / 12, 12, MUTE, 7)
for v in range(4): bar(952, B - (B - T) * v / 3 + (6 if v == 3 else 0), 24, "a04a45", 7)
SHOT, LONG = 28.0, 45.0; PX = lambda t: L + (R_ - L) * t / LONG; PY = lambda v: B - (B - T) * v / 12
rr(L, 440, R_, 474, "22392d", 3, 5); rr(L, 440, PX(5) - 1.5, 474, "3f945c", 4, 5); rr(PX(5) + 1.5, 440, PX(SHOT), 474, "3f945c", 4, 5); say("3 bar", 13, L + 7, 457, INK, 5, BOLD); say("9 bar", 13, PX(5) + 9, 457, INK, 5, BOLD)
for i, h in enumerate((GREEN, BLUE, TAN, RED)): bar(240 + i * 150, 494, 22, h, 4); bar(268 + i * 150, 494, 80, MUTE, 7)
def dashes(v, t0, t1):
    n = round((t1 - t0) / 0.9)
    for i in range(n): a = t0 + (t1 - t0) * i / n; bar(PX(a), PY(v), (PX(t1) - PX(t0)) / n * 0.6, "3d8f5c", 2.6, 4)
dashes(3, 0, 5); dashes(9, 5, LONG)
# the four curves, as in the capture: pressure, pump flow, flow into the cup, and temperature (right-hand scale, 85 to 100 degrees)
e = math.exp
def pressure(t): return 3.2 * (1 - e(-t / 1.4)) if t < 5 else 9.1 - 2.4 * e(-(t - 5) / 1.5) - 3.6 * e(-(t - 5) / 0.12)
def pump(t): return 2.2 + 4.6 * e(-t / 2.9) if t < 5 else 2.35 + 2.7 * e(-(t - 5) / 6.5) + 1.6 * e(-((t - 5.3) / 0.25) ** 2)
def cup(t): return 0 if t < 5 else 2.55 * (1 - e(-(t - 5) / 1.1)) - 0.012 * (t - 5)
def temp(t): return (92.9 - 85 + 0.7 * e(-t / 0.4) - 1.4 * (e(-t / 9) - e(-t / 0.8))) * 12 / 15
def trace(f, h, k, w=5.0):
    ts = sorted({SHOT * i / 56 for i in range(57)} | {0.15, 0.3, 4.98, 5.08, 5.2, 5.35, 5.6}); pts = [Vector((PX(t), PY(max(0.1, f(t))))) for t in ts]; bm = bmesh.new(); prev = None
    for i, q in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); n = Vector((-d.y, d.x)) * w / 2
        row = [bm.verts.new((X(p.x), Y(p.y), LV * k)) for p in (q - n, q + n)]
        if prev: bm.faces.new((prev[1], row[1], row[0], prev[0]))
        prev = row
    bm.normal_update(); bad = [f_ for f_ in bm.faces if f_.normal.z < 0]
    if bad: bmesh.ops.reverse_faces(bm, faces=bad)
    return paint(_obj(bm, PICTURE, recalc=False), h)
CHART = [trace(cup, TAN, 5), trace(temp, RED, 6), trace(pump, BLUE, 7), trace(pressure, GREEN, 8)]
HEAD = [poly([(PX(0) - 1.6, T), (PX(0) + 1.6, T), (PX(0) + 1.6, B), (PX(0) - 1.6, B)], "f4f4f6", 9)]
# tiles and buttons
rr(198, 520, 734, 738, PANEL, 2, 14)
for i, (v, w, unit) in enumerate((("9.1", 62, 26), ("2.4", 74, 36), ("2.3", 70, 26), ("93.0", 70, 20))):
    x = 208 + i * 131; rr(x, 530, x + 123, 728, TILE, 3); bar(x + 12, 552, w, MUTE, 8); say(v, 42, x + 11, 594, INK, 4); bar(x + 12, 636, unit + 20, "b4b4bc", 8); bar(x + 12, 660, 70, "5f5f69", 6)
rr(744, 520, 988, 738, PANEL, 2, 14); rr(754, 530, 978, 658, "dc3a32", 3, 11); say("STOP", 34, 866, 594, "ffffff", 4, BOLD, "CENTER")
for x in (754, 870): rr(x, 670, x + 108, 728, "24232b", 3); bar(x + 26, 699, 56, "5a5a63", 9)
GLYPHS = {}
for ch in "0123456789.": GLYPHS["figure-" + ("dot" if ch == "." else ch)] = [say(ch, BIG, CLOCK_X, NUM_Y, INK, 4, BOLD, "CENTER")]
IPAD = PARTS[n0:]
LEAN = math.radians(25); STAND = Matrix.Translation((0, -47, 341.5)) @ Matrix.Rotation(math.pi / 2 - LEAN, 4, "X") @ Matrix.Translation((0, IH / 2, 0))
for o in IPAD: o.data.transform(STAND)
def on_pad(x, y, z=0): return tuple(STAND @ Vector((X(x), Y(y), z)))
# the stand it rests on: a foot on the machine, a leaning back plate, and a lip under the lower edge
n1 = len(PARTS); hull([(s * 38, y, z) for s in (-1, 1) for y, z in ((-IH / 2 - 1.8, -8), (-IH / 2 - 1.8, 3), (-IH / 2 - 0.3, 3), (-IH / 2 - 0.3, -8))], BLACK, 0.4); hull([(s * 34, y, z) for s in (-1, 1) for y, z in ((-IH / 2 - 1.8, -9), (IH / 2 - 95, -9), (IH / 2 - 95, -5.3), (-IH / 2 - 1.8, -5.3))], BLACK, 0.8)
for o in PARTS[n1:]: o.data.transform(STAND)
box(-40, 40, -52, 40, 334, 338.5, BLACK, 1.2); hull([(s * 24, y, z) for s in (-1, 1) for y, z in ((-30, 337), (32, 337), (4, 394), (0, 394))], BLACK, 1.2)

MOVING = CHART + HEAD + CLOCK + GRAMS + CUP + sum(GLYPHS.values(), [])
print("MODEL espresso, mm: clock starts", [round(v, 2) for v in on_pad(CLOCK_X, NUM_Y)], "grams start", [round(v, 2) for v in on_pad(GRAMS_X, NUM_Y)], "cell", round(CELL * U, 3), "chart from", round(X(PX(0)), 2), "to", round(X(PX(SHOT)), 2), "glass floor", FLOOR, "basket underside", P0)
AT = {"clock": on_pad(CLOCK_X, NUM_Y), "grams": on_pad(GRAMS_X, NUM_Y), "head": on_pad(PX(0), B)}
V = (("site", (0.0, -0.62, 0.78)), ("photo", (0.42, -0.95, 0.32)), ("level", (0.36, -1, 0.1)), ("back", (-0.6, 1, 0.3)), ("screen", (0, -math.cos(LEAN), math.sin(LEAN)), (0, -5, 440), 150),
     ("group", (0.35, -1, 0.15), (GX, GY, 190), 130), ("wand", (-0.7, -1, 0.3), (-90, -90, 220), 130), ("low", (0.5, -1, -0.12), (0, -60, 80), 190))
M = "espresso-machine"
finish(M, arg("--out"), arg("--renders"), views=V, cull=True, groups={M: ([o for o in PARTS if o not in MOVING], (0, 0, 0), None), "glass": (CUP, FLOOR, M), "chart": (CHART, AT["head"], M), "playhead": (HEAD, AT["head"], M),
    "clock": (CLOCK, AT["clock"], M), "grams": (GRAMS, AT["grams"], M), **{n: (p, AT["clock"], M) for n, p in GLYPHS.items()}})
