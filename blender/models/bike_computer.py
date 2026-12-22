"""Garmin Edge 1040 Solar (KEV-553), lying on its back, screen up: x across, +Y is the top edge, z up. 59.3 x 117.6 x 20 mm.
Shape measured from review photos (one straight-on). Name left off. The screen shows Kevan's own ride app, laid out after
its RideView: radar ribbon, turn banner, map (the real Fremont Bridge), then speed as the one big number. Guess: the back, beyond a metal quarter-turn mount."""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
TOPC = mat("satin", "24262c", rough=0.42); LOWC = mat("lens", "1b1c1f", rough=0.6); BRONZE = mat("bronze", "6b5a45", metal=1.0, rough=0.27)
GLASSB = mat("bezel", "08080a", rough=0.35); SOLAR = mat("solar", "3a1c12", rough=0.4); GAP = mat("well", "050506", rough=0.8)
RED = mat("red", "b3202a", rough=0.45); ICON = mat("icon", "17130e", rough=0.6); STEEL = mat("steel", "aeb1b6", metal=1.0, rough=0.35); RUBBER = mat("rubber", "191a1c", rough=0.85)
COVER = mat("frontglass", "0a0a0a", rough=0.32); next(n for n in COVER.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.05; next(n for n in COVER.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = 0.12
W, H = 29.65, 117.6; YC = H / 2
# ---- outline: straight sides, gently arched top and bottom, round corners. Every ring has the same points, so rings can be skinned.
R = 8.0; BASE = [(s * (W - R), y) for s in (-1, 1) for y in (R + 5.4, H - R - 5.4)] + [(x, y) for i in range(41) for x in [(i / 20 - 1) * (W - R)] for y in (H - R - 5.4 * (x / (W - R)) ** 2, R + 5.4 * (x / (W - R)) ** 2)]
def edge(phi, g=0.0):
    c, s = math.cos(phi), math.sin(phi); b = max(BASE, key=lambda p: p[0] * c + p[1] * s); return (b[0] + (R - g) * c, b[1] + (R - g) * s)
PH = [TAU * i / 128 for i in range(128)]
def ring(g, z): return [(*edge(p, g), z) for p in PH]
Z0 = 2.5
loft([ring(g, Z0 + z) for g, z in ((9, 0), (6.5, 0.3), (3.6, 1.6), (1.7, 3.6), (0.8, 6), (0.55, 8.3), (0.9, 8.7))], LOWC, 50)
loft([ring(g, Z0 + z) for g, z in ((1.7, 8.2), (1.7, 9.4))], GAP)
loft([ring(g, Z0 + z) for g, z in ((0.8, 9.1), (0.1, 9.5), (0, 12), (0.2, 14.6), (0.9, 16.4), (1.6, 17.1), (2.2, 17.2), (2.5, 16.9))], TOPC, 50)
ZG = Z0 + 17.0
def flat(pts, z, m): return _obj(_poly(pts, z), m, recalc=False)
def _poly(pts, z):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z)) for x, y in pts]); bm.normal_update()
    if f.normal.z < 0: bmesh.ops.reverse_faces(bm, faces=[f])
    return bm
flat([edge(p, 2.4) for p in PH], ZG - 0.05, GLASSB)

# ---- screen: 48 x 79 mm lit area with the solar strips above and below it
SX, SY0, SY1 = 24.0, 21.4, 100.4
flat([(-SX, 17.8), (-SX + 0.35, 16.0), (-SX + 1.3, 14.6), (-SX + 2.8, 13.8), (-SX + 4.6, 13.5), (-10, 12.95), (0, 12.8), (10, 12.95), (SX - 4.6, 13.5), (SX - 2.8, 13.8), (SX - 1.3, 14.6), (SX - 0.35, 16.0), (SX, 17.8), (SX, 103.5)] + [(SX * math.cos(a), 103.5 + 4.2 * math.sin(a)) for a in (math.pi * i / 16 for i in range(17))], ZG + 0.0, SOLAR)
lit = lambda n, h: mat(n, h, rough=0.6, glow=0.04)
PAPER, INK, GREEN, WATER, ROAD, PARK, ROUTE, MUTED, RULE, AMBER, LAND, TURN, LANE = (lit("s" + n, h) for n, h in (("paper", "a9aba8"), ("ink", "15171a"), ("green", "1f8a42"), ("water", "5387a8"), ("road", "c2c1b8"), ("park", "6f9460"), ("route", "6f16c8"), ("muted", "41464c"), ("rule", "8f9498"), ("amber", "f39a1e"), ("land", "8f8c7a"), ("turn", "2b6fe0"), ("lane", "a9a796")))
U = lambda px: -SX + px / 246 * 48; V = lambda py: SY1 - py / 405 * 79        # the app's 246-wide panel, stretched to this taller screen
L = 0.1
def rect(x0, y0, x1, y1, m, k=1): return flat([(U(x0), V(y1)), (U(x1), V(y1)), (U(x1), V(y0)), (U(x0), V(y0))], ZG + L * k, m)
def say(s, px, x, y, m, k=3, align="CENTER", font=BOLD): label(s, px / 246 * 48, m, "+z", (U(x), V(y), ZG + L * k), align=align, font=font)
rect(0, 0, 246, 405, LAND)
# map: the real streets, water and park round the Fremont Bridge, from US Census data (blender/maps/fremont.py); the route is made up
MAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../maps/fremont.json")))
def layer(name, m, k):
    bm = bmesh.new(); V_ = [bm.verts.new((U(x), V(y), ZG + L * k)) for x, y in MAP[name]["v"]]
    for t in MAP[name]["t"]:
        f = bm.faces.new([V_[i] for i in t]); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    return _obj(bm, m, recalc=False)
for name, m, k in (("water", WATER, 2), ("park", PARK, 2), ("small", LANE, 3), ("big", ROAD, 4), ("route", ROUTE, 5)): layer(name, m, k)
def stroke(pts, w, m, k):
    for _ in range(2 if len(pts) > 4 or k == 3 else 0):          # round the bends off
        pts = [pts[0]] + [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(pts, pts[1:]) for t in (0.25, 0.75)] + [pts[-1]]
    P = [Vector((U(x), V(y), 0)) for x, y in pts]; bm = bmesh.new(); L_, R_ = [], []
    for i, q in enumerate(P):
        d = [(b - a).normalized() for a, b in ((P[i - 1], q) if i else (q, P[1]), (q, P[i + 1]) if i < len(P) - 1 else (P[-2], q))]
        n = sum((Vector((-e.y, e.x, 0)) for e in d), Vector()).normalized(); s = w / 2 / max(0.5, n.dot(Vector((-d[0].y, d[0].x, 0)))); up = Vector((0, 0, ZG + L * k)); L_.append(bm.verts.new(q + n * s + up)); R_.append(bm.verts.new(q - n * s + up))
    for i in range(len(P) - 1): bm.faces.new((R_[i], R_[i + 1], L_[i + 1], L_[i]))
    return _obj(bm, m, recalc=False)
def arrow(pts, k, m):                                          # where the rider is, pointing along the route
    a = math.radians(MAP["heading"] + 90); (rx, ry), c, s = MAP["rider"], math.cos(a), math.sin(a)
    flat([(U(rx + x * c - y * s), V(ry + x * s + y * c)) for x, y in pts], ZG + L * k, m)
arrow(((0, -16), (-12, 16), (0, 8), (12, 16)), 6, PAPER); arrow(((0, -10), (-8, 11), (0, 5), (8, 11)), 7, TURN)
# radar ribbon: clear road, one car well back; then the turn banner
rect(0, 0, 246, 12, GREEN, 2); rect(58, 0, 84, 12, AMBER, 3)
rect(0, 12, 246, 78, PAPER, 5)
stroke(((22, 68), (22, 44), (28, 38), (40, 38)), 1.3, ROUTE, 6); flat([(U(x), V(y)) for x, y in ((38, 28), (38, 48), (54, 38))], ZG + L * 6, ROUTE)
say("NEXT TURN", 11, 64, 24, MUTED, 6, "LEFT"); say("350", 40, 62, 52, INK, 6, "LEFT"); say("m", 18, 118, 59, MUTED, 6, "LEFT", MED); say("Fremont Br", 17, 240, 38, INK, 6, "RIGHT", MED); say("THEN 350 m", 11, 240, 60, MUTED, 6, "RIGHT", MED)
rect(0, 77, 246, 79, RULE, 6)
# strip: one hero number, heart-rate zone bar, gear, and the reference rail
rect(0, 268, 246, 405, PAPER, 5); rect(0, 267, 246, 270, INK, 6)
say("28.4", 84, 8, 312, INK, 6, "LEFT"); say("km/h", 15, 154, 296, MUTED, 6, "LEFT", MED); say("17", 34, 208, 325, INK, 6, "LEFT"); say("GEAR", 11, 208, 349, MUTED, 6, "LEFT")
rect(8, 353, 194, 372, RULE, 6); rect(8, 353, 132, 372, GREEN, 7); say("148", 18, 112, 363, PAPER, 8); say("3", 13, 20, 363, PAPER, 8)
say("42.7 km", 19, 8, 390, INK, 6, "LEFT", MED); say("1:31", 19, 142, 390, INK, 6, "CENTER", MED); say("10:24", 19, 240, 390, INK, 6, "RIGHT", MED)
flat([edge(p, 2.55) for p in PH], ZG + 0.95, COVER)

# ---- bottom edge: two bronze buttons either side of the port cover, and the lower rim that dips round it
def band(a0, a1, prof, m, n=26):
    """A strip following the outline between two angles; prof = closed (outward, z) section."""
    rings = [[(x + c * o, y + s * o, Z0 + z) for o, z in prof] for p in (math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)) for x, y, c, s in [(*edge(p), math.cos(p), math.sin(p))]]
    return loft(rings, m, 40)
btn = [(-3, 3.6), (-0.9, 3.7), (0.15, 4.6), (0.45, 6.2), (0.3, 7.9), (-0.5, 8.5), (-3, 8.5)]
band(212, 247, btn, BRONZE); band(293, 328, btn, BRONZE)
band(248.2, 291.8, [(-3, 0.4), (-1.6, 0.4), (-0.1, 1.6), (0.9, 4), (0.8, 6.6), (0.2, 8.2), (-0.6, 8.6), (-3, 8.6)], BRONZE)
band(244, 296, [(-5, -0.4), (-1.6, -0.5), (-0.6, 0.0), (0.1, 1.0), (-0.3, 1.5), (-1.4, 0.7), (-5, 0.7)], LOWC)
band(209, 331, [(-3, 2.6), (-0.9, 2.6), (0.0, 3.3), (0.1, 3.9), (-0.8, 3.8), (-3, 3.8)], LOWC, 40)
for a in (247.6, 292.4, 211.4, 328.6): band(a - 0.5, a + 0.5, [(-3, 1.6), (-0.4, 1.6), (0.0, 5), (-0.3, 8.6), (-3, 8.6)], GAP, 2)
def on_band(a, dx, dz, o):
    p = math.radians(a); x, y = edge(p); c, s = math.cos(p), math.sin(p); return (x + c * o - s * dx, y + s * o + c * dx, Z0 + 6.1 + dz)
def icon(a, pts):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(on_band(a, u, v, 0.56)) for u, v in pts]); bm.normal_update(); p = math.radians(a)
    if f.normal.dot(Vector((math.cos(p), math.sin(p), 0))) < 0: bmesh.ops.reverse_faces(bm, faces=[f])
    _obj(bm, ICON, recalc=False)
icon(306, [(-0.2, -0.85), (1.3, 0), (-0.2, 0.85)]); icon(306, [(-1.2, -0.85), (-0.7, -0.85), (-0.7, 0.85), (-1.2, 0.85)])
t = [(1.3 * math.cos(q), 0.7 * math.sin(q)) for q in (math.radians(20 + 320 * i / 18) for i in range(19))]; icon(233, t + [(u * 0.62, v * 0.5) for u, v in reversed(t)])
# power button on the left side, in a recess with a red edge
prism("-x", (W - 0.75 - 2 * W + 0.0 + 0.55, 78, Z0 + 5.6), rrect(12.5, 5.2, 2.5), 0.45, GAP, 0.1); prism("-x", (-W + 0.15, 78, Z0 + 5.6), rrect(11.4, 4.1, 2.0), 0.35, RED, 0.1); prism("-x", (-W + 0.0, 78, Z0 + 5.6), rrect(10.2, 3.0, 1.45), 0.75, LOWC, 0.35, 3)

# ---- back: metal quarter-turn mount, screws, lanyard slot
c = (0, 56, Z0 + 0.4)
lathe("-z", c, [(16.5, 0), (16.5, 0.5), (15.6, 1.1), (11.5, 1.1)], STEEL, 56); lathe("-z", c, [(11.5, 0.6), (11.5, 2.9), (10.6, 2.9), (10.6, 0.6), (0, 0.6)], STEEL, 48)
for s in (-1, 1): prism("-z", (0, 56, Z0 + 0.4 - 1.5), [(r * math.cos(a), r * math.sin(a)) for r, q in ((14, range(-6, 7)), (11.2, range(6, -7, -1))) for a in (math.radians(90 * s + 4.5 * i) for i in q)], 1.4, STEEL, 0.25)
for x, y in ((-20, 24), (20, 24), (-20, 94), (20, 94)): lathe("-z", (x, y, Z0 + 0.9), [(2.1, 0), (2.1, 1.0), (1.2, 1.0), (1.2, 0.2), (0, 0.2)], STEEL, 20)
prism("-z", (0, 14, Z0 + 0.35), rrect(11, 3, 1.4), 0.5, GAP, 0.1)
finish("bike-computer", arg("--out"), arg("--renders"), cull=True, views=(("site", (0.0, -0.62, 0.78)), ("quarter", (0.6, -0.75, 0.38)), ("back", (0.4, -0.5, -0.8)), ("screen", (0, -0.001, 1), (0, 62, 20), 42)))
