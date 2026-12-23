"""35 mm sync-sound film camera after the Panavision Millennium XL2. No brand marks.

  blender -b -P blender/models/cinema_camera.py -- --out OUT.glb [--renders DIR]
Dimensions (mm) come from the drawings in the 2000 Millennium manual (magazine 321 long, lens centre
83 up) and from Panavision's side and top photos, which agree at 0.705 mm per pixel.
Lens axis at x = 0; the film door's front edge is y = 0; the camera's own base is z = 0.
+x is the operator's side (film door, viewfinder), -x the assistant's. The assistant's side and rear panel follow the manual's own photos (p.14, p.84, p.86).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj, knurl_lean as knurl                      # 30-odd gripped rings: they were half the file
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
CABLE = mat("cable", "17181a", rough=0.34)                         # smooth plastic: no grain on the site
POLISHED = mat("polished", "d0d2d4", metal=1, rough=0.12)          # the support rods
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

def ngon(r, n, a0=0): return [(r * math.cos(TAU * i / n + a0), r * math.sin(TAU * i / n + a0)) for i in range(n)]
def csk(c, r=2.4, axis="-x"):
    """Black socket-head screw sunk in a plate: countersink ring and hex socket."""
    lathe(axis, c, [(r, -0.3), (r, 0.3), (r * 0.76, 0.3), (r * 0.55, 0.15), (0, 0.15)], BLACK, 20)
    prism(axis, frame(axis, c)(0, 0, 0.3), ngon(r * 0.4, 6), 0.1, WELL, 0)
OFFRED = mat("ledoff", "4a1210", rough=0.3)

def bore(axis, c, r, h, m):
    """A closed cylinder to cut with. (disc() has no back face, and an open cutter can throw away the wrong side.)"""
    return lathe(axis, c, [(0, 0), (r, 0), (r, h), (0, h)], m, 72)

# ---- body
box(-84, 37, -2, 138, 12, 171, BODY, 3, 3)
box(-60, 37, -3, 73, 0, 16, BODY, 1.5)                         # the foot it stands on
def nose_():
    """The front: flat round the lens mount, then a straight 45 degree step forward on the assistant's side (top photo and front photo)."""
    bm = bmesh.new()
    R = [[bm.verts.new((x, y, z)) for x, y in ((36, 2), (36, -41), (-53, -41), (-53 - (f - 41), -f), (-84, -f), (-84, 2))] for z, f in ((10, 48), (30, 65), (168, 65))]
    for a, b in zip(R, R[1:]):
        for k in range(6): bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
    bm.faces.new(R[0]); bm.faces.new(R[2])
    return _obj(bm, BODY, 3, 3)
nose_()
hull([(x, y, z) for x, y in ((-80, -27), (-124, -27), (-129, -20), (-129, 118), (-80, 128)) for z in (22, 162)] +
     [(x, y, z) for x, y in ((-80, -27), (-120, -27), (-122, -20), (-122, 114), (-80, 128)) for z in (12, 169)], BODY, 2.5, 3)

# ---- film door, operator's side: a full panel with a thicker, slanted front half
D = 36.5
door = [(1, 24), (118, 24), (125, 30), (125, 112), (122, 142), (117, 174), (1, 174)]
prism("+x", (D, 0, 0), door, 4.5, BODY, 1.4, 3)
prism("+x", (D + 0.5, 0, 0), [(0.5, 7), (69, 7), (72, 10), (76, 27), (90, 91), (90, 97), (80, 174), (0.5, 174)], 6.5, BODY, 1.8, 3)
def half(r, a0, a1, n=24): return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
RIB = mat("rib", "85888c", metal=1, rough=0.42)
def handle(c, r, top, turn, hub, line, slot, tip, half, wide, flap=None, dish=None, scoop=None):
    """Flush fold-out handle: a steel shell cut right through along its seams, over a dark bed. Plan coordinates (a, b): a points
    from the hub to the thumb scoop, turned `turn` degrees from +y. top(rho) is the shell's height at that radius."""
    t = math.radians(turn); X, Y0, Z0 = c
    def put(pts): return [(a * math.cos(t) - b * math.sin(t), a * math.sin(t) + b * math.cos(t)) for a, b in pts]
    def back(co): u, v = co.y - Y0, co.z - Z0; return u * math.cos(t) + v * math.sin(t), v * math.cos(t) - u * math.sin(t)
    def pol(a0, R, d0, d1, n=40): return [(a0 + R * math.cos(math.radians(d0 + (d1 - d0) * i / n)), R * math.sin(math.radians(d0 + (d1 - d0) * i / n))) for i in range(n + 1)]
    def slab(pts, w0, h, m, bevel=0): return prism("+x", (X + w0, Y0, Z0), put(pts), h, m, bevel, 1)
    def band(a0, R, d0, d1, w): return pol(a0, R + w / 2, d0, d1) + pol(a0, R - w / 2, d1, d0)
    def strip(a0, b0, a1, b1, w):
        lo, hi = (min(a0, a1) - w / 2, min(b0, b1) - w / 2), (max(a0, a1) + w / 2, max(b0, b1) + w / 2)
        return [lo, (hi[0], lo[1]), hi, (lo[0], hi[1])]
    rings = [r * k / 8 for k in range(8)] + [r * 0.965]
    shell = lathe("+x", c, [(0, top(0) - 0.8)] + [(q, top(q) - 0.8) for q in rings[1:]] + [(r * 0.965, -0.3), (r, -0.3), (r, max(top(r), 0.6))] + [(q, top(q)) for q in rings[:0:-1]] + [(0, top(0))], STEEL, 72)
    bed = lathe("+x", c, [(q, top(q) - 1.0) for q in rings[:0:-1]] + [(0, top(0) - 1.0), (0, top(0) - 1.3)] + [(q, top(q) - 1.3) for q in rings[1:]] + [(rings[-1], top(rings[-1]) - 1.0)], INK, 32)
    g, H = 0.42, top(0) + 3; cuts = []
    end = flap[1] if flap else r + 2
    for k in (-1, 1):
        cuts += [strip(line, k * wide, line, k * end, g), strip(slot, k * wide, line, k * wide, g), strip(slot - 0.25, k * half, slot - 0.25, k * wide, 0.95), strip(slot, k * half, tip, k * half, g)]
    cuts.append(strip(tip, -half, tip, half, g))
    ha, hr = hub; d = math.degrees(math.acos(max(-1, min(1, (slot - ha) / hr))))
    cuts.append(band(ha, hr, d, 360 - d, g))
    if flap: cuts.append(band(flap[0], flap[1], -90, 90, g))
    if dish: cuts.append(pol(dish[0], dish[1], 0, 360, 56)[:-1])
    if scoop:                                                                   # door: a ribbed ramp down to a curved lower edge
        ca, R, sp, la, lR = scoop; low = lambda e, h, n=16: [(la - lR * math.cos(x), lR * math.sin(x)) for x in ((h - 2 * h * i / n) for i in range(n + 1))]
        reach = lambda e: math.asin(e / lR)
        ramp = pol(ca, R, 180 + sp, 180 - sp, 24) + low(0, reach(R * math.sin(math.radians(sp))))
        cuts += [ramp, low(0, reach(r * 0.68)) + [(a - g, b) for a, b in low(0, reach(r * 0.68))[::-1]]]
    cut(shell, *[slab(q, -4, H + 6, INK) for q in cuts])
    if dish: cut(bed, slab(pol(dish[0], dish[1] - 0.6, 0, 360, 56)[:-1], -4, H + 6, INK))      # the bowl is deeper than the bed
    def drop(o, f):
        for v in o.data.vertices: v.co.x += f(*back(v.co))
    if dish:                                                                    # magazine: a polished bowl, ribbed on the side nearest the hub
        da, dr = dish; bowl = lambda a, b: top(math.hypot(a, b)) - 2.4 * (1 - min(1, math.hypot(a - da, b) / dr) ** 2)
        u, v = put([(da, 0)])[0]
        drop(lathe("+x", (X, Y0 + u, Z0 + v), [(dr - 0.12, 0)] + [(dr * k / 9, 0) for k in range(8, 0, -1)] + [(0, 0)], STEEL, 64), bowl)
        for i in range(8):
            Rr = dr - 1.3 - i * 1.25; sp = math.degrees(math.acos(min(1, max(-1, (1.2 + i * 0.12) / Rr))))
            drop(slab(band(da, Rr, 180 - sp, 180 + sp, 0.5), -0.15, 0.36, RIB), bowl)
    if scoop:
        ramp_ = lambda a, b: top(0) - 0.1 - 0.62 * (a - (ca - R)) / 8.5
        drop(slab([(a, b * 0.995) for a, b in ramp], -0.25, 0.25, STEEL), ramp_)
        for i in range(8):
            Rr = R - 0.7 - i * 0.82; sp = min(56, math.degrees(math.acos(min(0.999, 6.9 / Rr))))
            drop(slab(band(ca, Rr, 180 - sp, 180 + sp, 0.36), -0.1, 0.3, RIB), ramp_)
lathe("+x", (D + 6.6, 51, 109), [(21.2, 0), (21.2, 0.52), (20.4, 0.52)], INK, 72)      # shadow gap round the door's handle
handle((D + 6.6, 51, 109), 20.5, lambda q: 1.5, -90, (0, 12.5), 0.2, -3.4, 3.9, 8.15, 12.5, scoop=(19, 13.5, 58, 39.1, 26.8))
label("35 MM", 5.5, INK, "+x", (D + 4.55, 103, 36)); label("SYNC SOUND", 2.6, INK, "+x", (D + 4.55, 103, 30.5))
# hinge line (XL2 photo): a bright lift-out pin at the top of a painted barrel, a steel knuckle and catch plate, a short barrel at the foot
HX, HY = D + 1, 129.5
def barrel(z0, z1, r, m, seg=28, e=0.4): lathe("+z", (HX, HY, z0), [(0, 0), (r - e, 0), (r, e), (r, z1 - z0 - e), (r - e, z1 - z0), (0, z1 - z0)], m, seg)
barrel(97, 98.6, 3.3, STEEL); barrel(98.9, 109, 2.1, STEEL, 24, 0.8)              # pin, standing on its collar
barrel(84.3, 96.8, 3.7, BODY); hull([(x, y, z) for x in (D - 1, HX + 3) for y in (121, 129) for z in (85, 96)], BODY, 0.8)      # the door's knuckle, painted with it
barrel(74.5, 84, 3.7, STEEL)
barrel(17, 28, 3.7, STEEL); barrel(15.4, 16.8, 2.4, STEEL, 20)
hull([(x, y, z) for x in (D - 1, HX + 2.6) for y in (121, 128.5) for z in (18, 23)], BODY, 0.8)
box(D + 0.2, D + 6.2, 117.5, 126.5, 165.8, 174.4, STEEL, 0.5)                      # top corner fitting, with its two scored lines
for z in (168.4, 171.4): box(D + 6.05, D + 6.3, 117.9, 126.1, z - 0.16, z + 0.16, INK, 0)
prism("+x", (D - 0.4, 0, 0), [(-0.8, 5.6), (70, 5.6), (74, 9), (77.5, 22.4), (119, 22.4), (126.6, 29), (126.6, 113), (123.6, 143), (118.4, 175.4), (-0.8, 175.4)], 1.2, INK, 0)       # dark seal showing round the door
for y, z in ((6, 13), (64, 13), (6, 168), (74, 168)): screw("+x", (D + 6.9, y, z), 1.6)
# door safety: a black ribbed catch sliding in the steel plate below the knuckle, a slotted screw at each end
box(D - 3, D + 1.4, 125.5, 133.5, 43.5, 74.2, STEEL, 0.5)
box(D + 1.2, D + 1.65, 126.8, 132.2, 50.6, 62.6, WELL, 0)
hull([(D + x, y, z) for x, a, b in ((1.4, 51.4, 61.4), (4.2, 52.4, 60.4)) for y in (127.1, 131.9) for z in (a, b)], BLACK, 0.5)
for z in (53.6, 55, 56.4, 57.8, 59.2): box(D + 4, D + 4.6, 127.5, 131.5, z - 0.3, z + 0.3, BLACK, 0.15, 1)
for z in (47, 67.5): screw("+x", (D + 1.4, 129.5, z), 2)
# foot latch showing under the door's front half
box(36, 38.6, 8, 40, 2.6, 5.4, STEEL, 0.4); screw("+x", (38.6, 13, 4), 1.1)
# ---- controls ahead of the door
box(34, 40, -40, -1, 9, 61, BODY, 1.6)
box(38, 41.5, -28.5, -1, 18, 62, BLACK, 0.8)
box(41.3, 42, -12.4, -10.8, 34, 47, RUBBER, 0.1, 1)
for y, z in ((-4, 52), (-4, 26), (-12, 58.5), (-25, 21)): screw("+x", (41.4, y, z), 1.5, BLACK)
prism("+x", (39.6, -34.6, 32), stadium(9.4, 26), 1.2, STEEL, 0.3)
for z in (24, 32, 40): screw("+x", (40.7, -34.6, z), 2.4, BLACK)
glow = hull([(x, y, z) for y, z in ((-47, 110), (-47, 80), (-41, 71), (-3, 71), (-3, 110)) for x in (22, 46)], BLACK, 1.8, 3)
prism("+x", (45.8, -25, 91), [(-20, 17), (20, 17), (19, -2), (11, -17), (-12, -17), (-20, -8)], 0.9, BLACK, 0.4)
for z, h in ((97.5, 11), (83, 13.4)):                          # two switches, each in a raised black surround
    prism("+x", (46.5, -38.5, z), stadium(8.4, h), 0.8, BLACK, 0.3); prism("+x", (47.2, -38.5, z), stadium(6.2, h - 2.2), 0.2, WELL, 0)
box(47.2, 48.7, -40.8, -36.2, 95.4, 100.6, STEEL, 0.35, 1)
for z in (96.4, 97.4, 98.4, 99.4): box(48.6, 49.1, -40.4, -36.6, z - 0.2, z + 0.2, STEEL, 0.12, 1)
hull([(x, y, z) for x, a, b in ((47.2, -40.6, 5), (48.6, -39.4, 4.2)) for y in (a, -77 - a) for z in (83 - b, 83 + b)], BLACK, 0.5)
box(48.5, 49.5, -38.9, -38.1, 79.6, 86.4, BLACK, 0.25, 1)
box(46.5, 46.9, -33.4, -32.4, 82, 86.4, RED, 0)
disc("+x", (46.6, -31.5, 99), 0.8, 0.3, LED, 0.1, 12); label("GLOW", 4, RED, "+x", (46.78, -18, 93))
for y in (-43, -8): screw("+x", (46.6, y, 104.5), 1.6, BLACK)
tubebox = box(20, 45, -48, -2, 112, 176, BLACK, 2, 3)          # viewfinder tube housing
for o in (glow, tubebox): cut(o, bore("-y", (0, -41, AX), 41.2, 20, BLACK))      # both hollowed round the mount's neck
for y, z in ((-42, 170), (-8, 170), (-8, 118)): screw("+x", (44.8, y, z), 1.6, BLACK)

# ---- top: finder beam, video assist, handle
box(-52, 62, -27, 2, 166, 180, BLACK, 1.2)
label("FOCUS ADJUST", 3, mat("blue", "4f8fd0", rough=0.6), "+z", (38, -20, 180.06), math.pi)
screw("+z", (28, -38, 175.8), 5)
# hot shoe, video assist, and pad, from the XL2 seen from above (0.09 mm per pixel)
box(-69, -36, -27, 5, 168.5, 185, BLACK, 1.6, 2); box(-61.6, -44.2, -26.5, -5.4, 184.8, 185.9, STEEL, 0.3, 1)
box(-56.7, -49.2, -19, -8.5, 185.8, 186.05, WELL, 0)
for x in (-60, -45.8):
    for y in (-24.6, -11.6): csk((x, y, 185.9), 1.2, "+z")
box(-43, -36, 3, 13.5, 169, 176, BLACK, 0.8); csk((-39.5, 9.6, 176), 2.2, "+z")
hull([(x, y, 169.5) for x, y in ((-78.2, 5.6), (-78.2, 56.3), (-69.6, 62.2), (-66, 64.8), (-44.6, 64.5), (-44.6, 5.6))] +
     [(-78.2, 5.6, 185), (-78.2, 54, 185), (-69.6, 62, 184.5), (-66, 64.8, 184), (-44.6, 64.5, 183.5), (-44.6, 5.6, 190.5), (-44.6, 47, 190.5), (-61.4, 5.6, 194), (-61.4, 46, 194), (-65, 52, 191.5)], BLACK, 1.5, 3)      # raised along a ridge, falling away behind
hull([(x, y, z) for x, z in ((-78.2, 169.5), (-70, 169.5), (-70, 187.5), (-78.2, 184.6)) for y in (1.4, 9)], BLACK, 1, 2)
box(-81.5, -72, 14, 51.3, 169.5, 184.6, BLACK, 1.8, 3)
hull([(x, y, z) for x, y in ((-71, 58), (-50, 58), (-69, 72), (-58, 72), (-66.6, 105), (-58, 105)) for z in (169.5, 174.5)], BLACK, 1, 2)      # its tail, held by two screws
for y in (81, 98): csk((-62, y, 174.5), 2.2, "+z")
PILE = mat("fabricpad", "191a1c", rough=0.95)
hull([(x, y, z) for z, k in ((168, 0), (171.2, 0), (172.4, 1.4)) for x, y in ((-130.5 + k, 8.6 + k), (-130.5 + k, 100), (-126 + k, 114 - k), (-90 - k, 115 - k), (-90 - k, 8.6 + k))], PILE, 0.5, 2)      # fuzzy pad
def bat(c, lean=1.0):
    """A bat-handled toggle switch: hex nut, threaded collar, tapered lever with a round end."""
    x, y, z = c; HEX = [(3 * math.cos(TAU * i / 6), 3 * math.sin(TAU * i / 6)) for i in range(6)]
    prism("-x", (x + 0.2, y, z), HEX, 1.2, STEEL, 0.25, 1); lathe("-x", (x - 0.9, y, z), [(1.9, 0), (1.9, 1.3), (1.6, 1.6), (1.1, 1.6), (0.9, 1.1), (0, 1.1)], STEEL, 20)
    d = Vector((-1, 0, 0.55 * lean)).normalized(); e = Vector((0, 1, 0)); f = d.cross(e); o = Vector((x - 1.8, y, z)); P = []
    for t, r in ((0, 0.75), (5.2, 1.25), (6.1, 1.3), (6.8, 1.0), (7.1, 0.5)): P += [o + d * t + (e * math.cos(TAU * i / 12) + f * math.sin(TAU * i / 12)) * r for i in range(12)]
    hull(P, STEEL, 0)
for y, up in ((20.2, 1), (44, -1)): bat((-81.5, y, 177.6), up)
box(-33, 26, 32.5, 112, 170, 172.5, RUBBER, 0.6)               # soft pad and heater plate
box(-6, 28, 52, 94, 172, 179, BLACK, 1.4); socket("+z", (20, 83, 178.6), 4, 0); label("HEATER", 3.4, WHITE, "+z", (11, 101, 172.56), math.pi)
# viewfinder lock: plate, a turned steel cone, and a flat lever riding above the finder beam (its top is z 180)
box(-34, 25, 2.6, 31.6, 170, 172.2, BODY, 0.5)
for y in (13.3, 20.2, 27): csk((21.7, y, 172.2), 1.5, "+z")
for y in (13, 27): screw("+z", (-32, y, 172), 1.4)
LX, LY_ = -3.6, 20
lathe("+z", (LX, LY_, 172), [(8.6, 0), (8.6, 1.5), (8.1, 2), (7.4, 2.2), (4.9, 7.6), (4.6, 8.2), (4.6, 12.2), (4.1, 12.7), (0, 12.7)], STEEL, 56)
hull([(LX + 4.4 * math.cos(TAU * i / 20), LY_ + 4.4 * math.sin(TAU * i / 20), z) for i in range(20) for z in (181.4, 184)] + [(x, 9, z) for x in (LX - 2, LX + 2.8) for z in (181.4, 184)], STEEL, 0.5, 2)
hull([(x, y, z) for x, y in ((LX - 2, 10), (LX + 2.8, 10), (LX - 0.3, -9.4), (LX + 5.2, -8.6)) for z in (181.4, 184)], STEEL, 0.5, 2)
screw("+z", (LX, LY_, 184.7), 2.6)
box(3.6, 6.6, 4.6, 8.6, 172, 176, STEEL, 0.4); box(6, 24, 4, 9.4, 172, 177.4, STEEL, 0.6); box(17, 24.4, 3.8, 9.6, 172, 178.4, BODY, 0.6); disc("+z", (21, 6.7, 178.3), 0.9, 0.25, RED, 0, 14)      # finder release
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
# Followed from the manual's own photos: side view p.14, connector panel close-up p.84, rear panel p.86.
S = -129
INSUL = mat("insul", "77797d", rough=0.6)                        # the grey insulator that carries a connector's contacts
CAP = mat("grey", "a3a5a6", rough=0.5)
def words(s, size, axis, c, m=WHITE): return label(s, size, m, axis, c, res=3)
def collar(axis, c, r, depth, dish=False, key=False):
    """The bright collar of a panel socket and the dark bore behind it. Returns the bore's radius."""
    q = r * (0.62 if dish else 0.76); seg = 56 if r > 6 else 44; g = frame(axis, c)
    face = [(r, -0.3), (r * 0.99, 0.9), (r * 0.93, 1.6), (r * 0.86, 1.75), (q + 0.5, 0.75), (q, 0.5)] if dish else [(r, -0.3), (r, 0.9), (r - 0.3, 1.4), (r - 0.8, 1.6), (q + 0.4, 1.6), (q, 1.2)]
    lathe(axis, c, face + [(q, -depth), (0, -depth)], STEEL, seg, 40)
    lathe(axis, c, [(q + 0.02, -0.5), (q - 0.3, -0.5), (q - 0.3, -depth + 0.15), (0, -depth + 0.15)], WELL, seg)
    if key: prism(axis, g(0, q + 0.25, 1.0 if dish else 1.5), rrect(r * 0.2, 0.9, 0.05, 1), 0.16, WELL, 0)      # B series: keyway slot at the top
    return q - 0.3
def holes(axis, c, r, at_, lift): [disc(axis, frame(axis, c)(u * r, v * r, lift), max(0.42, r * k), 0.14, WELL, 0, 14) for u, v, k in at_]
def half_moon(axis, c, r, depth, sock, pins):
    """LEMO S series socket (the insert itself is the key): the lower half is filled by the insulator with its contacts sunk in it, the upper half is open with bare pins."""
    q = collar(axis, c, r, depth); g = frame(axis, c); top = -0.35
    prism(axis, g(0, 0, -depth + 0.1), [(q * math.cos(a), q * math.sin(a)) for a in (math.radians(183 + 174 * i / 28) for i in range(29))], depth + top - 0.1, INSUL, 0.12, 1)
    holes(axis, c, r, sock, top)
    for u, v, k in pins: lathe(axis, g(u * r, v * r, -depth), [(r * k, 0), (r * k, depth - 1.3), (r * k * 0.6, depth - 0.9), (0, depth - 0.85)], STEEL, 14)
def round_(axis, c, r, depth, dish=False):
    """LEMO B series socket, four contacts: a pale insulator standing in the bore, split by its key slots."""
    q = collar(axis, c, r, depth, dish, True); k = q * 0.74; disc(axis, frame(axis, c)(0, 0, -depth), k, depth - 0.1, INSUL, 0.15, 32)
    holes(axis, c, r, [(u * k * 0.42 / r, v * k * 0.42 / r, k * 0.17 / r) for u in (-1, 1) for v in (-1, 1)], -0.1)
def bnc(axis, c, r):
    """Bulkhead BNC: broad bright collar, dark gap, barrel with two bayonet studs, white insulator and centre contact."""
    g = frame(axis, c)
    lathe(axis, c, [(r, -0.3), (r, 0.9), (r - 0.4, 1.5), (r * 0.76, 1.6), (r * 0.7, 1.1), (r * 0.7, 0.3), (0, 0.3)], STEEL, 44)
    lathe(axis, c, [(r * 0.69, 0.3), (r * 0.69, 0.5), (0, 0.5)], WELL, 40)
    lathe(axis, c, [(r * 0.55, 0.4), (r * 0.55, 6.0), (r * 0.51, 6.5), (r * 0.43, 6.5), (r * 0.41, 6.1), (r * 0.41, 2.6), (0, 2.6)], STEEL, 36)
    lathe(axis, c, [(r * 0.3, 2.5), (r * 0.3, 5.2), (r * 0.26, 5.5), (r * 0.12, 5.5), (r * 0.12, 4.2), (0, 4.2)], WHITE, 24); disc(axis, g(0, 0, 4.1), r * 0.07, 0.8, STEEL, 0.1, 10)
    for k in (-1, 1): lathe({"-x": "+y" if k < 0 else "-y", "+y": "+x" if k < 0 else "-x"}[axis], g(k * r * 0.5, 0, 4.5), [(0.62, 0), (0.62, r * 0.16), (0.45, r * 0.2), (0, r * 0.2)], STEEL, 14)

# cover: thin plates proud of the body, a shallow crease running down to the connector strip, and a parting line near the front
F = S - 1.2                                                     # the cover's face
prism("-x", (S + 0.4, 0, 0), [(-115, 46), (-1.4, 46), (-1.4, 158), (-112, 158), (-115, 155)], 1.6, BODY, 0.7)
hull([(x, y, z) for x, pts in ((F + 0.4, ((60, 157), (1.4, 157), (1.4, 47), (39, 47))), (F - 1.1, ((55, 156.4), (2, 156.4), (2, 47.6), (34, 47.6)))) for y, z in pts], BODY, 0.5)
prism("-x", (S + 0.4, 0, 0), [(-0.4, 46), (19, 46), (19, 158), (-0.4, 158)], 1.6, BODY, 0.7)
for x, y, z in ((F, 96, 149), (F - 1.1, 9, 152), (F, 101, 68), (F - 1.1, 6, 54)): csk((x, y, z))
words("35 MM  SYNC SOUND", 4.4, "-x", (F - 0.16, 82, 142), INK)        # where the real one has its badge
# remote hot shoe, in the front strip: a black block with a square socket and two contacts
box(F - 2.4, F + 0.3, -17, -3, 97, 121, BLACK, 0.9)
for y0_, y1_, z0_, z1_ in ((-15.5, -4.5, 115, 119.5), (-15.5, -4.5, 98.5, 103), (-15.5, -13, 103.2, 114.8), (-7, -4.5, 103.2, 114.8)):
    box(F - 3.8, F - 2.2, y0_, y1_, z0_, z1_, BLACK, 0.5, 1)
box(F - 2.7, F - 2.4, -12.8, -7.2, 103.4, 114.6, WELL, 0)
for z in (106, 112): disc("-x", (F - 2.65, -10, z), 1.3, 0.9, STEEL, 0.25, 12)
for z in (100.8, 117.2): csk((F - 3.8, -10, z), 1.4)
# tape hook (a wire loop) and the film plane mark
tube([(F + 0.3, 5 - 4, 60), (F - 7, 5 - 4, 60), (F - 7, -10, 60), (F + 0.3, -10, 60)], 0.9, STEEL, 8, 14)
for y in (1, -10): disc("-x", (F + 0.1, y, 60), 2, 1.1, STEEL, 0.3, 14)
lathe("-x", (F, -5, 78), [(4.2, 0), (4.2, 0.2), (3.5, 0.2), (3.5, 0)], INK, 32)
box(F - 0.42, F + 0.1, -5.35, -4.65, 71.5, 84.5, INK, 0)

# connector strip: black plate with a slanted front end; five sockets, heater lamp, radio/cable switch
X = -133; SOCKETS = ((104, 7), (84, 9), (66, 5), (39, 5))     # y, radius: LEMO 1S, 2S, 0S, 0B
strip = hull([(x, y, z) for x in (X, -118) for y, z in ((115, 16), (29, 16), (37.5, 44), (115, 44))], BLACK, 1.0)
cut(strip, *[bore("-x", (X + 3.8, y, 29.5), r * 0.9, 9, WELL) for y, r in SOCKETS])
half_moon("-x", (X, 104, 29.5), 7, 3.6, [(-0.36, -0.2, 0.075), (0, -0.2, 0.075), (0.36, -0.2, 0.075), (-0.19, -0.44, 0.075), (0.19, -0.44, 0.075)], [(-0.3, 0.16, 0.045), (0, 0.16, 0.045), (0.3, 0.16, 0.045), (-0.15, 0.4, 0.045), (0.15, 0.4, 0.045)])      # accessory
half_moon("-x", (X, 84, 29.5), 9, 3.6, [(-0.24, -0.27, 0.1), (0.24, -0.27, 0.1)], [(0, 0.26, 0.085)])      # 24 V power
half_moon("-x", (X, 66, 29.5), 5, 3.6, [(0, -0.28, 0.11)], [(0, 0.27, 0.1)])      # 24 V heater
bnc("-x", (X, 52, 29.5), 5.6)                                   # FTZSAC / smart shutter
round_("-x", (X, 39, 29.5), 5, 3.6)                            # RS232
for s_, y in (("ACC", 104), ("PWR", 84), ("HTR", 66), ("FTZSAC", 52), ("RS232", 39)): words(s_, 2.7, "-x", (X - 0.16, y, 18.2))
lathe("-x", (X, 70, 40.5), [(2.3, -0.2), (2.3, 0.5), (1.7, 0.7), (1.5, 0.6)], BLACK, 24); lathe("-x", (X, 70, 40.5), [(1.55, 0), (1.5, 0.8), (1.0, 1.25), (0, 1.4)], OFFRED, 20)      # heater lamp, unlit
words("HTR ON", 2.5, "-x", (X - 0.16, 78, 40.5))
box(X - 0.45, X + 0.2, 44.9, 54, 37.9, 42.5, RUBBER, 0.3, 1); box(X - 0.62, X - 0.3, 45.7, 53.2, 38.7, 41.7, WELL, 0)
box(X - 1.7, X - 0.5, 46, 49.8, 38.95, 41.45, BLACK, 0.25, 1)
for y in (46.7, 47.5, 48.3, 49.1): box(X - 2.1, X - 1.6, y - 0.18, y + 0.18, 39.1, 41.3, BLACK, 0.1, 1)      # ribs on the slider
words("RF", 2.5, "-x", (X - 0.16, 56.5, 40.2)); words("CABLE", 2.3, "-x", (X - 0.16, 41.6, 40.2))

# ---- back panel: display, buttons, thumbwheels, connectors
# Manual p.86: it lies on the flat rear face beside the magazine port, with the rounded cheek and its eyeglass
# holder outboard. u runs from the port side (0) to the assistant's side, v down from the top.
R = 126
Y = 139.8                                                       # the panel's face, proud of the body's rear (y 138)
def at(u, v, lift=0.0): return (-34 - 47 * u, Y + lift, 156 - 104 * v)
panel = box(-81, -34, 137, Y, 52, 156, BLACK, 0.8)
cut(panel, *[bore("+y", (at(u, 0.865)[0], Y - 1.75, at(u, 0.865)[2]), r * 0.85, 5, WELL) for u, r in ((0.29, 7), (0.71, 5.0))])
def rule(u0, v0, u1, v1, w=0.35):
    a, b = Vector(at(u0, v0)), Vector(at(u1, v1))
    box(min(a.x, b.x) - w / 2, max(a.x, b.x) + w / 2, Y - 0.2, Y + 0.18, min(a.z, b.z) - w / 2, max(a.z, b.z) + w / 2, CAP, 0)
def frame_(u0, v0, u1, v1, w=0.35):
    rule(u0, v0 , u1, v0, w); rule(u0, v1, u1, v1, w)
    rule(u0, v0 + 0.006, u0, v1 - 0.006, w); rule(u1, v0 + 0.006, u1, v1 - 0.006, w)
frame_(0.035, 0.018, 0.965, 0.982)
box(-72.6, -42.4, Y - 0.3, Y + 0.25, 129.2, 149, GLASS, 0.15)
frame_(0.175, 0.064, 0.825, 0.262, 0.6)
words("24.000 FPS", 4.6, "+y", (-57.5, Y + 0.42, 143), LED); words("0400 FT", 4.2, "+y", (-57.5, Y + 0.42, 135), LED)
def button(c, r=3):
    """Flat pale push button in a thin dark well."""
    lathe("+y", c, [(r, -0.3), (r, 0.35), (r * 0.9, 0.35), (r * 0.88, 0.1)], WELL, 28)
    lathe("+y", c, [(r * 0.84, 0), (r * 0.84, 1.5), (r * 0.76, 1.85), (r * 0.5, 1.75), (0, 1.7)], GREY, 28)
def tri(c, up, w=1.3):
    """Arrow legend: a solid little triangle."""
    prism("+y", (c[0], Y, c[2]), [(-w, -w * 0.8 * up), (w, -w * 0.8 * up), (0, w * 0.9 * up)], 0.18, WHITE, 0)
for u in (0.17, 0.39, 0.61, 0.84): button(at(u, 0.348))
words("R", 2.8, "+y", at(0.17, 0.30, 0.16)); words("M", 2.8, "+y", at(0.84, 0.30, 0.16))
tri(at(0.39, 0.30), -1); tri(at(0.61, 0.30), 1)
def wheels(u0, v, digits):
    """A bank of push-button thumbwheel switches: digit window with a push button above and below it."""
    x0, z = at(u0, v)[0], at(u0, v)[2]
    box(x0 - 4.7 * len(digits) - 0.7, x0 + 0.7, Y - 0.4, Y + 0.7, z - 7, z + 7, RUBBER, 0.3, 1)
    for i, d in enumerate(digits):
        x = x0 - 4.7 * i - 2.35
        box(x - 2.05, x + 2.05, Y + 0.4, Y + 1.3, z - 6.4, z + 6.4, BLACK, 0.35, 1)
        box(x - 1.6, x + 1.6, Y + 1.1, Y + 1.5, z - 2.9, z + 2.9, WELL, 0)
        words(d, 4.4, "+y", (x, Y + 1.66, z))
        for k in (-1, 1):
            hull([(x + a, Y + b, z + k * c) for a in (-1.5, 1.5) for b, c in ((1.1, 3.4), (2.9, 3.8), (2.3, 5.9), (1.1, 6.2))], RUBBER, 0.3, 1)
wheels(0.175, 0.505, "1800")                                    # shutter angle: 180.0
wheels(0.175, 0.70, "24000")                                    # speed: 24.000 frames a second
for a, b in (((0.055, 0.505), (0.115, 0.47)), ((0.055, 0.505), (0.115, 0.54)), ((0.115, 0.47), (0.115, 0.54))):      # the shutter's wedge sign
    p, q = Vector(at(*a, 0.0)), Vector(at(*b, 0.0)); n = (q - p).cross(Vector((0, 1, 0))).normalized() * 0.22
    hull([v + Vector((0, k, 0)) for v in (p - n, p + n, q + n, q - n) for k in (-0.2, 0.18)], WHITE, 0)
words("FPS", 2.2, "+y", at(0.092, 0.70, 0.16))
for v in (0.635, 0.75): button(at(0.855, v), 2.9)
tri(at(0.855, 0.58), 1); tri(at(0.855, 0.805), -1)
words("PHASE", 2.2, "+y", at(0.855, 0.682, 0.16)); rule(0.79, 0.706, 0.92, 0.706, 0.25)
round_("+y", at(0.29, 0.865), 7, 1.6, dish=True)               # RS232, in a broad dished collar
round_("+y", at(0.71, 0.865), 5.0, 1.6)                           # remote (local area control)
words("RS232", 2.5, "+y", at(0.29, 0.95, 0.16)); words("REMOTE", 2.5, "+y", at(0.71, 0.95, 0.16))
for u in (0.075, 0.925):
    for v in (0.12, 0.79): csk(at(u, v), 1.4, "+y")
# under the panel: forward/reverse slide and the camera's on/off rocker
box(-81, -34, 137, Y, 19, 47, BLACK, 0.8)
box(-49.2, -39.4, Y - 0.3, Y + 0.35, 28.4, 43, RUBBER, 0.25, 1); box(-46.6, -42, Y + 0.1, Y + 0.5, 32, 39.6, WELL, 0)
box(-46.1, -42.5, Y + 0.4, Y + 1.7, 35.6, 39.2, BLACK, 0.3, 1)
for z in (36.4, 37.4, 38.4): box(-45.8, -42.8, Y + 1.6, Y + 2.05, z - 0.2, z + 0.2, BLACK, 0.1, 1)
words("FWD", 2.1, "+y", (-44.3, Y + 0.5, 41.3)); words("REV", 2.1, "+y", (-44.3, Y + 0.5, 30.2))
# on/off: a wide ridged rocker over a thumb scoop with a curved lower edge
scoop_ = lambda k: [(72 - k, 42 - k), (51 + k, 42 - k), (51 + k, 31)] + [(61.5 - (10.5 - k) * math.cos(a), 31 - (4.6 - k) * math.sin(a)) for a in (math.pi * i / 20 for i in range(1, 20))] + [(72 - k, 31)]
prism("+y", (0, Y - 0.2, 0), scoop_(0), 1.1, RUBBER, 0.35, 2); prism("+y", (0, Y + 0.7, 0), scoop_(0.9), 0.35, WELL, 0)
ROCK = [(41, 0.9), (41, 2.0), (39.6, 2.5), (35.6, 2.7), (34.6, 3.5), (33.6, 3.6), (32.8, 3.1), (31.9, 1.7), (31.6, 0.9)]
hull([(x, Y + o, z) for x in (-71, -52) for z, o in ROCK], BLACK, 0.3, 2)
for z in (40.1, 39.1, 38.1, 37.1): box(-70, -53, Y + 2.2, Y + 2.95, z - 0.2, z + 0.2, BLACK, 0.12, 1)
for x in (-62.2, -60.8): box(x - 0.4, x + 0.4, Y + 3.3, Y + 3.72, 33.75, 34.45, WHITE, 0)
# eyeglass holder on the cheek: a bright sprung tab, following the face's slope
def cheek(x): return 128 + (x + 80) * 10 / 49
hull([(x, cheek(x) + d, z) for x, zz in ((-123, (133, 139)), (-101, (131.5, 140.5))) for z in zz for d in (-0.5, 2.6)], STEEL, 0.8)
box(-103, -99, 122, 126, 131, 141, BLACK, 0.8)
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
# its handle is a different one: a shallow dome with a half-moon flap and a round thumb dish (XL2 photo)
handle((MX, y0, z0), 47, lambda q: 1.35 + 3.7 * (1 - min(1, q / 46) ** 2), 0, (1.2, 13.4), 3.7, -1.3, 7.1, 8.2, 13, flap=(3.7, 38), dish=(28, 15.6))
label("400 FT", 19, INK, "+x", (MX + 0.12, y0 + 63, z0), math.pi / 2); label("35 MM FILM", 7, INK, "+x", (MX + 0.12, y0 - 62, z0), math.pi / 2)
for z in (-60, 50): screw("-y", (-6, y0 - 99.6, z0 + z), 2.2)
hump = -44
loft("-x", (hump + 2, y0 - 4, z0), [(stadium(126, 254, 12), 0), (stadium(124, 252, 12), 5), (stadium(112, 240, 12), 11), (stadium(106, 234, 12), 12.4)], BODY)      # raised middle
SPOOLS = []
def grip(z):
    c = (hump - 10, y0 - 4, z0 + z)
    lathe("-x", c, [(50, 0), (45, 6), (43.5, 18)], BODY, 72)
    knurl("-x", c, 44.2, 1.1, 64, 18, 33, BODY)
    lathe("-x", c, [(42.2, 33), (42, 36), (39, 39), (30, 39.6), (28, 38.6), (27.4, 28)], BODY, 72)
    n0 = len(PARTS); knurl("-x", c, 26, 1.1, 40, 26, 36, BODY)                 # inching knob: a ring with three spokes
    lathe("-x", c, [(22.9, 36), (22.9, 27)], BODY, 40)        # the ring's inside wall
    lathe("-x", c, [(26, 27), (0, 27)], INK, 48); floor = PARTS[-1]
    lathe("-x", c, [(8, 26), (8, 34), (7, 35.4), (0, 35.6)], STEEL, 32)
    g = frame("-x", c)
    for k in range(3):
        a = TAU * k / 3 + math.pi / 2; d, e = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        prism("-x", g(0, 0, 28), [(d[0] * r + e[0] * s, d[1] * r + e[1] * s) for r, s in ((6, -2.4), (24, -3.4), (24, 3.4), (6, 2.4))], 6, BODY, 0.6)
    SPOOLS.append(([o for o in PARTS[n0:] if o != floor], c))  # the inching knob turns with the film spool behind it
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

MED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/Barlow-Medium.ttf")
def coat(o, at):
    """Overlapping soft reflections, as in multi-coated glass, painted on a lens element. at(p) -> (across, up), 1 at the rim."""
    c = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for v in o.data.vertices:
        px, pz = (k * 37 for k in at(v.co)); out = Vector((0.004, 0.005, 0.010))
        for cx, cz, s, col in ((-7, 9, 15, (0.05, 0.11, 0.42)), (9, -8, 11, (0.22, 0.04, 0.26)), (-13, 16, 7, (0.05, 0.30, 0.30)), (12, 13, 5, (0.30, 0.16, 0.03)), (0, 0, 28, (0.02, 0.02, 0.07))):
            out += Vector(col) * math.exp(-((px - cx) ** 2 + (pz - cz) ** 2) / (s * s))
        c.data[v.index].color = (*(out * 0.3 * (1 - (math.hypot(px, pz) / 37) ** 6)), 1)      # faint, so you look through it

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
# the eyepiece glass, built like the taking lens: a coated front element, then stepped dark sleeves down to deeper glass
lathe("+y", E, [(20.5, 113.5), (20.5, 114.6), (19.6, 115), (18.7, 114), (18.4, 110)], LENS, 64)       # retaining ring
eye = dome("+y", E, 18.5, 110.4, 4.2, OPTIC, 56, 14); coat(eye, lambda p: ((E[0] - p.x) / 18.5, (p.z - E[2]) / 18.5))
lathe("+y", E, [(18.5, 110.6), (17, 97)], WELL, 48); lathe("+y", E, [(17.1, 97), (15.2, 96.2), (15, 93)], SLEEVE, 48); lathe("+y", E, [(15.1, 93), (13.8, 80)], WELL, 48)
dome("+y", E, 13.9, 80, 3, CLEAR, 40)
lathe("+y", E, [(13.9, 80), (12.2, 66)], WELL, 40); lathe("+y", E, [(12.3, 66), (10.4, 65.2), (10.2, 62)], SLEEVE, 40); lathe("+y", E, [(10.3, 62), (9, 50), (0, 50)], WELL, 40)
lathe("-z", (EX + 14, E[1] + 90, E[2] - 26), [(4, 0), (4, 22), (5, 22), (5, 26), (0, 26.6)], BLACK, 24)            # leveller stud
box(EX + 26, EX + 32, E[1] + 7.5, E[1] + 19.5, E[2] - 6, E[2] + 6, BLACK, 1); disc("+x", (EX + 31.8, E[1] + 13.5, E[2]), 3, 0.3, RED, 0.1, 20); disc("+x", (EX + 31.8, E[1] + 13.5, E[2]), 2, 1.4, STEEL, 0.4, 20)
def wrap(s, size, m, w, r, a0):                                # lettering round the eyepiece's lock ring
    text(s, size, m, lambda u, v: (EX + r * math.cos(a0 + u / r), E[1] + w - v, E[2] + r * math.sin(a0 + u / r)), lambda p: Vector((p.x - EX, 0, p.z - E[2])), res=4, font=MED)
wrap("OPEN", 5, YELLOW, 13.5, 29.8, 0.62); wrap("LOCK", 5, RED, 13.5, 29.8, -0.62)
turned(E0, (0, V[1], V[2]), 22)

# ---- lens mount and a prime lens. w runs forward from y = -41.
L = (0, -41, AX)
lathe("-y", L, [(36, 0), (36, 27), (41.4, 30), (41.6, 45), (42.4, 62), (44.8, 63), (45, 108), (46.4, 109), (46.4, 124)], WELL, 56)   # dark core, as in the finder
lathe("-y", L, [(39.6, -0.4), (39.6, 8.2), (45.6, 8.2), (46, 8.6), (46, 10.6), (45.4, 11.2), (39, 11.2), (39, 12)], STEEL, 80)      # neck, then the flange in front of the body
lathe("-y", L, [(39, 11), (45, 12), (45, 20), (43.6, 21), (36, 21)], STEEL, 80)
for a in (0.5, 2.1, 3.7, 5.3):                                 # the mount ring's grab lugs
    g = frame("-y", L); d, e = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    prism("-y", g(0, 0, 12), [(d[0] * r + e[0] * s, d[1] * r + e[1] * s) for r, s in ((40, -11), (50, -8), (52, -3), (52, 5), (49, 9), (40, 11))], 7, STEEL, 0.8)
lathe("-y", L, [(37, 20), (37, 26), (42, 29), (42, 36)], LENS, 80)
IRIS_RING = [knurl("-y", L, 43.6, 1.1, 90, 35, 45, GRIP)]                  # iris ring
lathe("-y", L, [(42.4, 45), (43, 46), (43, 62)], LENS, 80)
FOCUS_RING = [knurl("-y", L, 47.4, 2, 110, 62, 74, LENS, 0.5)]               # geared focus ring
lathe("-y", L, [(45.4, 74), (46, 75), (46, 108), (47, 109)], LENS, 80)
FOCUS_RING.append(knurl("-y", L, 48.4, 1, 72, 108, 122, GRIP))
lathe("-y", L, [(47, 122), (51, 126), (51, 146), (50, 147.4), (47, 147.4), (46, 142), (38, 134), (36, 134)], LENS, 88)
dome("-y", L, 37, 132, 11.6, CLEAR, 72, 16)
lathe("-y", L, [(37, 132.2), (35.4, 119)], WELL, 56); lathe("-y", L, [(35.5, 119), (32.6, 118), (32.3, 114)], SLEEVE, 56); lathe("-y", L, [(32.4, 114), (31.2, 106)], WELL, 56)
front = dome("-y", L, 31.4, 106, 5, OPTIC, 56, 14)              # the coated element; below it the tube steps down to a deeper one
lathe("-y", L, [(31.3, 106), (28.6, 82)], WELL, 48); lathe("-y", L, [(28.7, 82), (25.4, 81), (25.1, 77)], SLEEVE, 48); lathe("-y", L, [(25.2, 77), (22.8, 54)], WELL, 48)
dome("-y", L, 23, 54, 4, CLEAR, 40)
lathe("-y", L, [(22.9, 54), (20.5, 36)], WELL, 40); lathe("-y", L, [(20.6, 36), (17.6, 35), (17.4, 32)], SLEEVE, 40); lathe("-y", L, [(17.5, 32), (16, 24), (0, 24)], WELL, 40)
coat(front, lambda p: (p.x / 31.4, (p.z - AX) / 31.4))
def barrel(r, a, w, h=0.0): return (-(r + h) * math.sin(a), L[1] - w, L[2] + (r + h) * math.cos(a))
def figure(s, size, m, w, r, a0, bold=0.0):
    """Lettering painted on the barrel, centred at angle a0 from the top, read from behind the camera."""
    text(s, size, m, lambda u, v: barrel(r, a0 + u / r, w + v), lambda p: Vector((p.x, 0, p.z - L[2])), res=4, font=MED, bold=bold)
def ticks(rows, m, r):
    """Index lines along the barrel, each a clean thin strip: (angle, from w, to w, width)."""
    bm = bmesh.new()
    for a, w0, w1, t in rows: bm.faces.new([bm.verts.new(barrel(r, a + d / r, w)) for d, w in ((-t / 2, w0), (t / 2, w0), (t / 2, w1), (-t / 2, w1))])
    bm.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.dot(Vector((f.calc_center_median().x, 0, f.calc_center_median().z - L[2]))) < 0])
    _obj(bm, m, recalc=False)
IRIS, FEET = ["1.9", "2.8", "4", "5.6", "8", "11", "16", "22"], ["2", "2.5", "3", "4", "5", "7", "12", "\u221e"]
for mid in (0, math.pi / 2):                                   # the operator side is left bare: the finder hides it
    at_ = [mid + (i - 3.5) * 0.19 for i in range(8)]
    n0 = len(PARTS)                                            # each scale turns with its ring
    for a, i_ in zip(at_, IRIS): figure(i_, 4.4, WHITE, 52, 43.12, a)
    ticks([(a, 56, 60.5, 0.45) for a in at_] + [(a + 0.095, 58.2, 60.5, 0.35) for a in at_[:-1]], WHITE, 43.12)
    IRIS_RING += PARTS[n0:]; n0 = len(PARTS)
    for a, f_ in zip(at_, FEET): figure(f_, 6 if f_ == "\u221e" else 5.4, YELLOW, 97, 46.12, a)
    ticks([(a, 84, 91.5, 0.5) for a in at_] + [(a + 0.0475 * k, 84, 89 if k == 2 else 87, 0.35) for a in at_[:-1] for k in (1, 2, 3)], WHITE, 46.12)
    FOCUS_RING += PARTS[n0:]
figure("50 mm   T1.9", 5.6, WHITE, 136, 51.12, 0)

# ---- iris rod bracket, rods and lens clamp, on the assistant's side
RX = -102
box(RX - 13, RX + 13, -48, -26, 60, 176, BLACK, 2.4, 3)
box(-92, -80, -46, -28, 100, 140, BLACK, 1)
for z in (AX + 66, AX - 10):
    lathe("-y", (RX, -44, z), [(8, 0), (8, 200), (7, 201.4), (0, 201.4)], POLISHED, 48)
    lathe("-y", (RX, -47, z), [(11, 0), (11, 7), (10, 8), (8, 8)], BLACK, 36)
    disc("-x", (RX - 12.6, -37, z), 6, 5, STEEL, 1, 28)
hull([(RX + x, y, z) for x in (-11, 11) for y in (-172, -160) for z in (AX - 24, AX + 80)], BLACK, 2.4, 3)
hull([(x, y, z) for y in (-171, -161) for x, z in ((RX, AX + 26), (RX, AX - 4), (-47, AX + 16), (-47, AX - 10))], BLACK, 1.5)
lathe("-y", (0, -160, AX), [(47.6, 0), (55, 0), (55, 11), (47.6, 11)], BLACK, 80)              # lens ring
for z in (AX + 66, AX - 10): lathe("-x", (RX - 10.8, -166, z), [(4, 0), (4, 4), (7, 5), (7, 12), (6, 13), (0, 13)], BLACK, 28)

# ---- focus and iris motors, geared to the lens and clamped to the rods, each with a short lead
def relief(axis, c, w0, n, r0, r1):
    """Smooth moulded bend relief: a plain sleeve tapering from r0 to r1, with a rounded lip where the cable leaves."""
    w1 = w0 + n * 2.1 + 1
    lathe(axis, c, [(r0, w0), (r0, w0 + 1.5), (r1 + 0.15, w1 - 0.9), (r1 - 0.05, w1 - 0.3), (r1 - 0.4, w1), (0, w1)], CABLE, 32, 40)
def nut_(axis, c, w):
    """The plug's back nut: a steel collar with two spanner flats' worth of facets."""
    lathe(axis, c, [(4.9, w), (4.9, w + 1), (4.6, w + 1.3), (4.6, w + 1.8)], STEEL, 32)
    prism(axis, frame(axis, c)(0, 0, w + 1.8), ngon_(4.95, 8), 4.4, STEEL, 0.35, 1)
ngon_ = lambda r, n: [(r * math.cos(TAU * (i + 0.5) / n), r * math.sin(TAU * (i + 0.5) / n)) for i in range(n)]
def plug_(c):
    """Straight LEMO 1B plug in its panel socket, pointing forward; 40 mm long to the end of its bend relief."""
    lathe("-y", c, [(7, -0.3), (7, 1.2), (6.6, 1.6), (6.1, 1.6), (6.1, 1.1), (5, 1.1)], STEEL, 40)                                   # the socket's flange
    lathe("-y", c, [(5, 0.8), (5.7, 2.2), (6, 2.5), (6, 5.4), (5.6, 5.6)], STEEL, 40); knurl("-y", c, 6, 0.45, 28, 5.6, 14.6, STEEL)      # the sliding sleeve and its grip
    lathe("-y", c, [(5.6, 14.6), (6, 14.8), (6, 16.4), (5.6, 16.8), (5.2, 16.8)], STEEL, 40); nut_("-y", c, 16.6)
    relief("-y", c, 22.8, 8, 4.1, 3)
    disc("+z", (c[0], c[1] - 4, c[2] + 5.85), 0.85, 0.3, RED, 0.1, 14)                                                                # alignment dot
def elbow_(c, up):
    """Right-angle LEMO 1B plug on the motor's side: goes out to -x, cable leaves up or down. The cable end is 23.5 mm off the axis."""
    lathe("-x", c, [(6.9, -1.5), (6.9, 1.4), (6.5, 1.8), (5.9, 1.8)], STEEL, 40); knurl("-x", c, 5.9, 0.4, 28, 1.8, 6, STEEL)
    k = frame("-x", c)(0, 0, 9.2); lathe("-x", c, [(5.6, 6), (5.9, 6.3), (5.9, 13.7), (5.2, 14.6), (0, 14.6)], STEEL, 40)
    a = "+z" if up else "-z"; lathe(a, k, [(5, 0), (5, 7), (4.8, 7.2)], STEEL, 32); nut_(a, k, 6.4); relief(a, k, 12.4, 5, 4.1, 3)
    disc("-y", (c[0] - 4, c[1] - 5.75, c[2]), 0.85, 0.3, RED, 0.1, 14)
MOTORS = []                                                     # their gears: (parts, pivot)
def motor(cx, cz, gy, gr, y0_, y1_, rod, path, up):
    MOTORS.append(([knurl("-y", (cx, gy, cz), gr, 1.8, round(gr * 2.3), 0, 9, STEEL, 0.5)], (cx, gy, cz))); lathe("-y", (cx, gy, cz), [(0, 0.1), (gr - 1.8, 0.1)], STEEL, 40); lathe("-y", (cx, gy, cz), [(gr - 2.5, 0), (gr - 2.5, 9.6), (5, 9.8), (4, 11), (0, 11)], BLACK, 40)
    lathe("-y", (cx, y0_, cz), [(0, 0), (12.4, 0), (13.6, 1.2), (13.6, y0_ - y1_ - 9), (13, y0_ - y1_ - 8), (13, y0_ - y1_ - 7), (13.6, y0_ - y1_ - 6), (13.6, y0_ - y1_ - 1.2), (12.4, y0_ - y1_), (0, y0_ - y1_)], BLACK, 48)
    ym = (y0_ + y1_) / 2
    hull([(x, y, z) for y in (ym - 7, ym + 7) for x, z in ((cx - 7, cz - 8), (cx - 7, cz + 8), (RX + 2, rod - 9), (RX + 2, rod + 9))], BLACK, 1.4)
    lathe("+y", (RX, ym - 8, rod), [(8, 0), (12, 0), (12.6, 0.6), (12.6, 15.4), (12, 16), (8, 16)], BLACK, 40)
    knurl("-x", (RX - 12, ym, rod), 5, 0.6, 18, 0, 8, RUBBER); lathe("-x", (RX - 12, ym, rod), [(4.2, 7.8), (4, 8.4), (0, 8.4)], STEEL, 20)
    elbow_((cx - 13.4, path[0][1], cz), up)
    e = Vector((0, 0, 4 if up else -4)); a, b = Vector(path[0]), Vector(path[-1])
    tube((a - e, a - e * 0.5, a, a + e * 0.2), 2.1, CABLE, 20, 2); tube(path[:4], 2.1, CABLE, 20, 20); tube(path[3:], 2.1, CABLE, 20, 24); tube((b, b + Vector((0, 1, 0)), b + Vector((0, 2, 0)), b + Vector((0, 3, 0))), 2.1, CABLE, 20, 2); plug_((RX, -48, b.z))
# cable routes: dead straight out of both glands (the inner points sit on each plug's own axis), and worked out to stay clear of the rods, arms, motors, lens, and each other
motor(-49, 129, -103.5, 17.5, -116, -157, AX + 66, ((-71.6, -150, 105.5), (-71.6, -150, 95.5), (-78.3, -140.6, 86.8), (-86, -127.5, 96.6), (-90, -120.6, 101.7), (-102, -108.7, 132), (-102, -88.6, 132)), False)      # focus
motor(-64, 80, -76.5, 21.2, -88, -148, AX - 10, ((-86.6, -141.5, 103.5), (-86.6, -141.5, 113.5), (-86.6, -131, 119.7), (-85.8, -122, 115.4), (-84.6, -106.9, 108.1), (-102, -108.7, 106), (-102, -88.6, 106)), True)      # iris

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
# plate lock: a cranked steel lever on a round boss, swung forward along the side
LY, LZ = 30, B + 7.4
lathe("+x", (44, LY, LZ), [(6.2, -0.4), (6.2, 1.2), (5.6, 1.8), (0, 1.8)], BLACK, 36)
lathe("+x", (45.6, LY, LZ), [(4.9, 0), (4.9, 6.6), (4.3, 7.2), (0, 7.2)], STEEL, 36); screw("+x", (52.7, LY, LZ), 2.6)
ring = lambda y, z, x, r, n=16: [(x, y + r * math.cos(TAU * i / n), z + r * math.sin(TAU * i / n)) for i in range(n)]
hull(ring(LY, LZ, 47.4, 4.5) + ring(LY, LZ, 51.2, 4.5) + ring(LY - 13, LZ + 0.4, 49.6, 2.7) + ring(LY - 13, LZ + 0.4, 52.8, 2.7), STEEL, 0.7, 3)
hull(ring(LY - 12, LZ + 0.4, 49.6, 2.7) + ring(LY - 12, LZ + 0.4, 52.8, 2.7) + ring(LY - 33, LZ + 1.2, 53.2, 3.9) + ring(LY - 33, LZ + 1.2, 56, 3.9), STEEL, 0.7, 3)
for y in range(-140, 150, 20): box(-62.3, -61.9, y - 0.4, y + 0.4, B + 3, B + 10, WHITE, 0)

if arg("--tally"):                                             # which parts cost the most triangles
    for o in sorted(PARTS, key=lambda o: -len(o.data.loop_triangles) if not o.data.calc_loop_triangles() else 0)[:25]: print("MODEL part", len(o.data.loop_triangles), o.data.materials[0].name, [round(sum(v.co[i] for v in o.data.vertices) / len(o.data.vertices)) for i in range(3)])
def tipped(c): a, y, z = math.radians(10), c[1] - y0, c[2] - z0; return (c[0], y0 + y * math.cos(a) - z * math.sin(a), z0 + y * math.sin(a) + z * math.cos(a))       # as the magazine is
TURNING = dict(zip(("spool-top", "spool-bottom", "focus-motor", "iris-motor", "focus-ring", "iris-ring"), [(q, tipped(c)) for q, c in SPOOLS] + MOTORS + [(FOCUS_RING, L), (IRIS_RING, L)]))
moving = [o for q, _ in TURNING.values() for o in q]
finish("cinema-camera", arg("--out"), arg("--renders"), cull=True, groups={"cinema-camera": ([o for o in PARTS if o not in moving], (0, 0, 0), None),
    **{n: (q, c, "cinema-camera") for n, (q, c) in TURNING.items()}}, views=(("site", (-0.8, -0.1, 0.62)), ("operator", (0.85, -0.55, 0.32)), ("assistant", (-0.85, -0.55, 0.3)), ("rear", (-0.62, 0.78, 0.42)), ("door", (1, 0.12, 0.12)),
    ("near-door", (1, -0.35, 0.3), (40, 45, 95), 105), ("near-finder", (1, -0.3, 0.35), (140, -90, 190), 95), ("near-front", (-0.5, -1, 0.35), (0, -170, 95), 130),
    ("near-right", (-1, -0.35, 0.45), (-110, 40, 100), 120), ("near-back", (-0.75, 0.9, 0.45), (-90, 190, 110), 150), ("near-lens", (-0.75, -0.75, 0.75), (-40, -120, 105), 95), ("eye", (0.22, 1, 0.5), (146, 0, 233), 55), ("near-tape", (-0.45, 0.05, 0.9), (-5, 245, 268), 80), ("near-seam", (-0.5, 1, 0.5), (0, 320, 150), 125), ("near-glass", (-0.15, -1, 0.1), (0, -180, 90), 62), ("near-joint", (-0.8, -0.1, 0.62), (100, -140, 172), 75), ("near-joint2", (-0.8, -0.6, 0.1), (100, -140, 172), 75), ("near-hinge", (1, 0.3, 0.15), (40, 105, 110), 55), ("join-left", (1, 0.05, 0.05), (0, 165, 90), 80), ("join-right", (-0.8, 0.1, -0.12), (0, 165, 70), 90), ("join-top", (-0.5, 0.1, 0.9), (0, 165, 120), 90), ("near-top", (-0.2, -0.15, 1), (-20, 30, 180), 105), ("his", (-0.72, 0.68, 0.16), (-100, 100, 100), 105), ("side", (-1, 0, 0), (-110, 48, 100), 110), ("strip", (-1, 0.15, 0.12), (-130, 73, 32), 52), ("sock", (-1, 0.3, 0.25), (-133, 88, 31), 24), ("low", (-0.8, 0.6, 0.1), (-60, 140, 46), 46), ("op", (1, 0, 0), (41, 50, 88), 118), ("hing", (0.9, 0.5, 0.2), (40, 128, 66), 52), ("lev", (0.85, -0.3, 0.45), (50, 14, -38), 42), ("mounta", (-0.6, -0.55, 0.3), (-20, -52, 95), 62), ("mounto", (0.75, -0.6, -0.1), (30, -50, 88), 62), ("dlatch", (1, 0.1, 0.35), (43, 51, 109), 36), ("mlatch", (1, 0.15, 0.35), (32, 265, 118), 74), ("cables", (-0.85, -0.45, 0.35), (-85, -110, 112), 82), ("cables2", (-0.8, 0.1, -0.3), (-85, -110, 112), 82), ("lock", (0.45, -0.5, 0.75), (-4, 8, 180), 42), ("topdown", (-0.05, -0.02, 1), (-45, 35, 180), 100), ("va", (-0.8, 0.75, 0.55), (-85, 60, 180), 72), ("panel", (0, 1, 0), (-57, 140, 88), 74), ("assist", (-1, 0.1, 0.25), (-75, 28, 182), 30), ("near-focus", (1, -0.25, 0.25), (90, -80, 26), 52)))
