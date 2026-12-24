"""Garmin Edge 1040 Solar (KEV-553), lying on its back, screen up: x across, +Y is the top edge, z up. 59.3 x 117.6 x 20 mm.
Shape measured from review photos (one straight-on). Name left off. The screen shows Kevan's own ride app, laid out after
its RideView: radar ribbon, turn banner, map (the real Fremont Bridge), then speed as the one big number. Guess: the back, beyond a metal quarter-turn mount."""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
TOPC = mat("satin", "24262c", rough=0.42); LOWC = mat("lens", "1b1c1f", rough=0.6); SILVER = mat("silver", "c2c4c8", metal=1.0, rough=0.27)   # buttons and port door: silver, like Kevan's own unit (review photos look bronze)
GLASSB = mat("bezel", "08080a", rough=0.35); SOLAR = mat("solar", "43200f", metal=0.55, rough=0.3); CELL = mat("solarcell", "2a120a", metal=0.4, rough=0.35); GAP = mat("well", "050506", rough=0.8)
RED = mat("red", "b3202a", rough=0.45); ICON = mat("icon", "17130e", rough=0.6); STEEL = mat("steel", "aeb1b6", metal=1.0, rough=0.35); RUBBER = mat("rubber", "191a1c", rough=0.85)
COVER = mat("frontglass", "0a0a0a", rough=0.32); next(n for n in COVER.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.05; next(n for n in COVER.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = 0.12
W, H = 29.65, 117.6; YC = H / 2
# ---- outline: straight sides, gently arched top and bottom, round corners. Every ring has the same points, so rings can be skinned.
R = 8.0; A = W - R
def edge(phi, g=0.0):                                            # the point whose outward direction is phi: a true curve, so the metal reflects without bands
    c, s = math.cos(phi), math.sin(phi); up = 1 if s > 0 else -1
    x = max(-A, min(A, c / max(1e-6, abs(s)) * A * A / 10.8)); y = R + 5.4 * (x / A) ** 2
    return (x + (R - g) * c, (H - y if up > 0 else y) + (R - g) * s)
PH = [TAU * i / 128 for i in range(128)]
def ring(g, z): return [(*edge(p, g), z) for p in PH]
Z0 = 2.5
def smooth(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def at_x(x):                                                     # the angle on the bottom edge where the outline reaches this x
    a, b = 226.0, 314.0
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if edge(math.radians(m))[0] < x else (a, m)
    return (a + b) / 2
def lip(p):                                                      # underside of the lip: one line round the case that dips in an S under the port door
    x, y = edge(p); return 5.8 - (3.6 * (1 - smooth(8.2, 13.6, abs(x))) if y < 20 else 0)
END0, END1, SEAM = 211.0, 329.0, 13.5                            # the recess for the buttons and door; where the two halves of the case meet
PL = sorted({i * 360 / 128 for i in range(128) if not END0 - 1 < i * 360 / 128 < END1 + 1} | {END0 - 0.4, END0, END1, END1 + 0.4} | {END0 + i for i in range(1, 118)})
def low(k):
    out = []
    for d in PL:
        p = math.radians(d); z = lip(p); g_in = 3.4 if END0 <= d <= END1 else 0.7
        g, zz = ((7.6, 2.5), (5.4, 2.5 + (z - 2.5) * 0.06), (3.0, 2.5 + (z - 2.5) * 0.34), (1.3, 2.5 + (z - 2.5) * 0.7), (0.45, z), (0.2, z + 0.3), (0.2, z + 1.15), (0.4, z + 1.4), (g_in, z + 1.45), (g_in, SEAM - 0.1), (g_in + 1.5, SEAM - 0.1))[k]
        out.append((*edge(p, g), zz))
    return out
loft([low(k) for k in range(11)], LOWC, 32)
loft([ring(1.5, SEAM - 0.5), ring(1.5, SEAM + 0.6)], GAP)
loft([ring(g, z) for g, z in ((1.7, SEAM + 0.15), (0.5, SEAM + 0.15), (0.1, SEAM + 0.5), (0, SEAM + 1.7), (0.2, SEAM + 3.8), (0.45, SEAM + 4.2), (1.9, 20.2), (2.2, 20.4), (2.45, 20.3), (2.5, 19.3))], TOPC, 24)     # upright side, crease, then a flat slope up to the glass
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
# the bands above and below the display are the dense part of the solar panel: copper brown, with fine upright collector lines
for i in range(-26, 27):
    x = i * 0.9; hi_, lo_ = 103.5 + 4.2 * math.sqrt(max(0, 1 - (x / SX) ** 2)) - 0.12, 12.95 + (0.55 * ((abs(x) - 10) / 9.4) if abs(x) > 10 else -0.12 * (1 - (x / 10) ** 2)) + (max(0, abs(x) - 19.6) ** 2) * 0.16 + 0.15
    for y0, y1 in ((lo_, 21.35), (100.45, hi_)): flat([(x - 0.09, y0), (x + 0.09, y0), (x + 0.09, y1), (x - 0.09, y1)], ZG + 0.1, CELL)
lit = lambda n, h: mat(n, h, rough=0.6, glow=0.04)
PAPER, INK, GREEN, WATER, ROAD, PARK, ROUTE, MUTED, RULE, AMBER, LAND, TURN, LANE = (lit("s" + n, h) for n, h in (("paper", "a9aba8"), ("ink", "15171a"), ("green", "1f8a42"), ("water", "5387a8"), ("road", "c2c1b8"), ("park", "6f9460"), ("route", "6f16c8"), ("muted", "41464c"), ("rule", "8f9498"), ("amber", "f39a1e"), ("land", "8f8c7a"), ("turn", "2b6fe0"), ("lane", "a9a796")))
U = lambda px: -SX + px / 246 * 48; V = lambda py: SY1 - py / 405 * 79        # the app's 246-wide panel, stretched to this taller screen
L = 0.1
def rect(x0, y0, x1, y1, m, k=1): return flat([(U(x0), V(y1)), (U(x1), V(y1)), (U(x1), V(y0)), (U(x0), V(y0))], ZG + L * k, m)
def say(s, px, x, y, m, k=3, align="CENTER", font=BOLD): label(s, px / 246 * 48, m, "+z", (U(x), V(y), ZG + L * k), align=align, font=font)
rect(0, 0, 246, 405, LAND)
# map: the real streets, water and park round the Fremont Bridge, from US Census data (blender/maps/fremont.py); the route is made up
MAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../maps/fremont.json")))
FAR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../maps/fremont-far.json")))
def layer(name, m, k, src=MAP, to=lambda x, y: (x, y)):
    bm = bmesh.new(); V_ = [bm.verts.new((U(x), V(y), ZG + L * k)) for x, y in (to(*p) for p in src[name]["v"])]
    for t in src[name]["t"]:
        f = bm.faces.new([V_[i] for i in t]); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    return _obj(bm, m, recalc=False)
LAYERS = (("water", WATER, 2), ("park", PARK, 2), ("small", LANE, 3), ("big", ROAD, 4), ("route", ROUTE, 5)); n0 = len(PARTS)
for name, m, k in LAYERS: layer(name, m, k)
NEAR_MAP = PARTS[n0:]; n0 = len(PARTS)
# For the ride (KEV-557): the same map, wide enough to follow the route to its end. Drawn at 0.4 of its size round the rider, so it stays
# inside the case (the row measures the whole file); bikeMove in object-moves.ts brings it back to size and cuts it off at the screen's edge.
for name, m, k in LAYERS: layer(name, m, k, FAR, lambda x, y: tuple(c + (v - c) * 0.4 for v, c in zip((x, y), MAP["rider"])))
FAR_MAP = PARTS[n0:]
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
n0 = len(PARTS); arrow(((0, -16), (-12, 16), (0, 8), (12, 16)), 6, PAPER); arrow(((0, -10), (-8, 11), (0, 5), (8, 11)), 7, TURN); RIDER = PARTS[n0:]
# radar ribbon: clear road, one car well back; then the turn banner
rect(0, 0, 246, 12, GREEN, 2); rect(58, 0, 84, 12, AMBER, 3)
rect(0, 12, 246, 78, PAPER, 5)
stroke(((22, 68), (22, 44), (28, 38), (40, 38)), 1.3, ROUTE, 6); flat([(U(x), V(y)) for x, y in ((38, 28), (38, 48), (54, 38))], ZG + L * 6, ROUTE)
say("NEXT TURN", 11, 64, 24, MUTED, 6, "LEFT"); say("350", 40, 62, 52, INK, 6, "LEFT"); say("m", 18, 118, 59, MUTED, 6, "LEFT", MED); say("Fremont Br", 17, 240, 38, INK, 6, "RIGHT", MED); say("THEN 350 m", 11, 240, 60, MUTED, 6, "RIGHT", MED)
rect(0, 77, 246, 79, RULE, 6)
# strip: one hero number, heart-rate zone bar, gear, and the reference rail
rect(0, 268, 246, 405, PAPER, 5); rect(0, 267, 246, 270, INK, 6)
n0 = len(PARTS); say("28.4", 84, 8, 312, INK, 6, "LEFT"); SPEED = PARTS[n0:]; say("km/h", 15, 154, 296, MUTED, 6, "LEFT", MED); say("17", 34, 208, 325, INK, 6, "LEFT"); say("GEAR", 11, 208, 349, MUTED, 6, "LEFT")
rect(8, 353, 194, 372, RULE, 6); rect(8, 353, 132, 372, GREEN, 7); say("148", 18, 112, 363, PAPER, 8); say("3", 13, 20, 363, PAPER, 8)
say("42.7 km", 19, 8, 390, INK, 6, "LEFT", MED); say("1:31", 19, 142, 390, INK, 6, "CENTER", MED); say("10:24", 19, 240, 390, INK, 6, "RIGHT", MED)
flat([edge(p, 2.55) for p in PH], ZG + 0.95, COVER)

# every digit in the speed's place, shown in turn while it rides
def width(s):                                                    # of a line of text, to the right edge of its last letter
    say(s, 84, 8, 312, INK, 6, "LEFT"); o = PARTS[-1]; w = max(v.co.x for v in o.data.vertices) - U(8); PARTS.remove(o); bpy.data.objects.remove(o); return w
print("MODEL speed, mm: next letter after", {c: round(width(c + "1") - width("1"), 3) for c in "0123456789."}, "| 28.4 is", round(width("28.4"), 3), "wide, 4 is", round(width("4"), 3))
DIGITS = {}
for ch in "0123456789.":
    n0 = len(PARTS); say(ch, 84, 8, 312, INK, 6, "LEFT"); DIGITS["speed-" + ("dot" if ch == "." else ch)] = PARTS[n0:]
moving = NEAR_MAP + FAR_MAP + RIDER + SPEED + sum(DIGITS.values(), []); AT = (U(MAP["rider"][0]), V(MAP["rider"][1]), ZG); NUM = (U(8), V(312), ZG)
GROUPS = {"bike-computer": (lambda: [o for o in PARTS if o not in moving], (0, 0, 0), None), "map": (NEAR_MAP, AT, "bike-computer"), "map-far": (FAR_MAP, AT, "bike-computer"), "rider": (RIDER, AT, "bike-computer"),
    "speed": (SPEED, NUM, "bike-computer"), **{n: (p, NUM, "bike-computer") for n, p in DIGITS.items()}}

# ---- bottom edge: two bronze buttons either side of the port cover, and the lower rim that dips round it
def band(a0, a1, prof, m, n=26):
    """A strip following the outline between two angles; prof = closed (outward, z) section."""
    rings = [[(x + c * o, y + s * o, Z0 + z) for o, z in prof] for p in (math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)) for x, y, c, s in [(*edge(p), math.cos(p), math.sin(p))]]
    return loft(rings, m, 40)
btn = [(-3.2, 4.85), (-0.5, 4.85), (-0.15, 5.2), (0.0, 7.4), (-0.15, 9.6), (-0.7, 10.75), (-3.2, 10.85)]      # they stand on the lip and stop just under the top half
XB = 13.2; B0, B1 = at_x(-XB), at_x(XB)
band(END0 + 0.7, B0 - 0.5, btn, SILVER); band(B1 + 0.5, END1 - 0.7, btn, SILVER)
door = []                                                        # port door: a rounded upper half, a crease, then a hollow down to the lip
for i in range(41):
    p = math.radians(B0 + 0.3 + (B1 - B0 - 0.6) * i / 40); x, y = edge(p); c, s_ = math.cos(p), math.sin(p); z = lip(p) + 1.5
    door.append([(x + c * o, y + s_ * o, h) for o, h in ((-3.2, z), (-0.35, z), (-0.45, z + 0.35), (-0.95, max(z + 0.6, 7.6)), (-0.75, max(z + 0.8, 8.5)), (-0.05, max(z + 1.1, 9.3)), (0.0, 11.0), (-0.1, 12.5), (-0.7, 13.25), (-3.2, 13.35))])
loft(door, SILVER, 28)
def on_band(a, dx, dz, o):
    p = math.radians(a); x, y = edge(p); c, s = math.cos(p), math.sin(p); return (x + c * o - s * dx, y + s * o + c * dx, Z0 + 7.7 + dz)
def icon(a, pts):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(on_band(a, u, v, 0.06)) for u, v in pts]); bm.normal_update(); p = math.radians(a)
    if f.normal.dot(Vector((math.cos(p), math.sin(p), 0))) < 0: bmesh.ops.reverse_faces(bm, faces=[f])
    _obj(bm, ICON, recalc=False)
icon(306, [(-0.2, -0.85), (1.3, 0), (-0.2, 0.85)]); icon(306, [(-1.2, -0.85), (-0.7, -0.85), (-0.7, 0.85), (-1.2, 0.85)])
t = [(1.3 * math.cos(q), 0.7 * math.sin(q)) for q in (math.radians(20 + 320 * i / 18) for i in range(19))]; icon(233, t + [(u * 0.62, v * 0.5) for u, v in reversed(t)])
icon(at_x(11.4), [(-0.45, 0.55), (0.45, 0.55), (0, -0.25)])                    # the door's small pull mark
# power button on the left side, in a recess with a red edge
prism("-x", (-28.6, 78, 10.4), rrect(12.5, 5.0, 2.45), 0.45, GAP, 0.1); prism("-x", (-28.6, 78, 10.4), rrect(11.5, 4.1, 2.0), 0.7, RED, 0.12); prism("-x", (-28.6, 78, 10.4), rrect(10.3, 3.0, 1.45), 1.0, LOWC, 0.3, 3)

# ---- back: metal quarter-turn mount, screws, lanyard slot
c = (0, 56, Z0 + 0.4)
lathe("-z", c, [(16.5, 0), (16.5, 0.5), (15.6, 1.1), (11.5, 1.1)], STEEL, 56); lathe("-z", c, [(11.5, 0.6), (11.5, 2.9), (10.6, 2.9), (10.6, 0.6), (0, 0.6)], STEEL, 48)
for s in (-1, 1): prism("-z", (0, 56, Z0 + 0.4 - 1.5), [(r * math.cos(a), r * math.sin(a)) for r, q in ((14, range(-6, 7)), (11.2, range(6, -7, -1))) for a in (math.radians(90 * s + 4.5 * i) for i in q)], 1.4, STEEL, 0.25)
for x, y in ((-20, 24), (20, 24), (-20, 94), (20, 94)): lathe("-z", (x, y, Z0 + 0.9), [(2.1, 0), (2.1, 1.0), (1.2, 1.0), (1.2, 0.2), (0, 0.2)], STEEL, 20)
prism("-z", (0, 14, Z0 + 0.35), rrect(11, 3, 1.4), 0.5, GAP, 0.1)
GROUPS["bike-computer"] = (GROUPS["bike-computer"][0](), *GROUPS["bike-computer"][1:])
# handlebars.py imports these parts, so only build a file when run by itself
if __name__ != "bike_computer": finish("bike-computer", arg("--out"), arg("--renders"), cull=True, groups=GROUPS, views=(("site", (0.0, -0.62, 0.78)), ("quarter", (0.6, -0.75, 0.38)), ("back", (0.4, -0.5, -0.8)), ("screen", (0, -0.001, 1), (0, 62, 20), 42), ("foot", (0.25, -1, 0.25), (0, 4, 9), 32), ("corner", (0.9, -0.8, 0.3), (24, 10, 9), 20), ("side", (-1, -0.15, 0.2), (-28, 60, 10), 62), ("end", (0.3, 1, 0.3), (0, 112, 9), 34), ("bottom", (0.15, -0.3, -1))))
