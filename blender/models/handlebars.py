"""Black drop bars with a bike computer, SRAM Force AXS (E1) levers, and Burgh Classic tape in its Hex pattern (KEV-561), on a small black display stand.
Bar: Zipp Service Course SL 70 XPLR, 44 cm: 70 reach, 115 drop, 10 degree ramp, 3 back sweep, drops flared so each end sits 30 mm wider than the hoods.
Levers: traced from SRAM's own side photo (reference/sram-force); its scale is a guess (0.23 mm a pixel, from a 44 mm hood opening), so about +-5 %. Wireless
shifting, so no cables; the brake hoses run inside bar and stem, as on current bikes. Tape: 30 wide, 2.5 thick; its hexagons are drawn at 7 mm instead of
about 5.5, with thicker lines, or they would vanish on the row. Stem: Zipp Service Course SL,
90 mm (bolts 27 x 42 mm apart, 41 mm high, both from the maker; the rest off SRAM's photo, reference/stem), without its lettering. Top cap and stand are our own.
Bar frame: x right, y forward, z up, origin in the middle of the clamp. All of it is then tipped TIP toward the viewer (we look from the rider's side),
so the screen, bar tops, and hoods show. The computer comes from bike_computer.py. Units mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils import Matrix
import bike_computer as BC
COMPUTER = list(PARTS)
TIP, ZB = math.radians(58), 158.0
T = Matrix.Translation((0, 0, ZB)) @ Matrix.Rotation(TIP, 4, "X")
BAR = mat("satin2", "17181a", metal=0.3, rough=0.4); TAPE = mat("bartape", "18191b", rough=0.62); INKW = mat("print", "dcdcda", rough=0.6); FINISH = mat("gloss", "0d0e0f", rough=0.3); HOOD = mat("grip", "1b1c1e", rough=0.72)
CARBON = mat("carbon", "2b2b2d", metal=0.35, rough=0.3); DECAL = mat("decal", "c9ccd0", metal=0.8, rough=0.3); STEEL_ = mat("bolt", "8d9095", metal=1.0, rough=0.35)

# ===== the bar's centre line, right half; the left is its mirror image =====
PTS = [Vector(p) for p in ((0, 0, 0), (60, 0, 0), (110, -2, 0), (155, -5, 0), (185, -3, -0.5), (205, 8, -2), (215, 24, -5), (219, 42, -8), (222, 56, -12), (225, 66, -22), (229, 70, -38),
                           (233, 67, -58), (237, 58, -78), (240, 44, -96), (243, 26, -108), (246, 6, -113.5), (250, -16, -115), (254, -38, -115.5))]
def spline(P, step=1.0):
    """Even steps along a smooth curve through the points: position, direction, and a side that never twists."""
    Q = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for k in range(24): t = k / 24; Q.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    Q.append(P[-1]); L = [0]
    for a, b in zip(Q, Q[1:]): L.append(L[-1] + (b - a).length)
    out, j = [], 0
    for n in range(int(L[-1] / step) + 1):
        s = n * step
        while j < len(L) - 2 and L[j + 1] < s: j += 1
        out.append(Q[j].lerp(Q[j + 1], (s - L[j]) / (L[j + 1] - L[j])))
    side, F = Vector((0, 0, 1)), []
    for i, q in enumerate(out):
        d = (out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]).normalized(); side = (side - d * side.dot(d)).normalized(); F.append((q, d, side, d.cross(side)))
    return F
LINE = spline(PTS); END = len(LINE) - 1
def at(l, th, r, s=1):
    """A point on the bar's skin: l mm from the middle, th round it, r out; s = 1 for the right half, -1 for the left."""
    i = min(END - 1, max(0, int(l))); (p, d, u, v), (q, _, u2, v2) = LINE[i], LINE[i + 1]; t = l - i
    x = p.lerp(q, t) + (u.lerp(u2, t) * math.cos(th) + v.lerp(v2, t) * math.sin(th)) * r; return Vector((x.x * s, x.y, x.z))
START, STOP = 62.0, END - 1.0                                    # where the tape begins (by the stem) and ends
HOOD_AT = min(range(END), key=lambda i: (LINE[i][0] - Vector((220.5, 50, -10))).length)
def skin(rows, m, angle=40):                                     # an open strip of rows, facing away from the bar
    bm = bmesh.new(); R = [[bm.verts.new(q) for q in r] for r in rows]
    for a, b in zip(R, R[1:]):
        for i in range(len(a) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    return bm, R
lathe("+x", (0, 0, 0), [(0, -66), (12.2, -66), (12.6, -58), (15.9, -44), (15.9, 44), (12.6, 58), (12.2, 66), (0, 66)], BAR, 40, 40)

PITCH, SEG, R0, R1 = 20.0, 22, 14.7, 16.2                        # each turn covers a third of the last, so its edge stands a little proud
def covered(l): return HOOD_AT - 14 < l < HOOD_AT + 6            # under the hood nothing shows
def radius(v): return R1 + (R0 - R1) * min(1, max(0, v / PITCH))
def tape(s):
    turns = (STOP - START) / PITCH; n = int(turns * SEG)
    bm = bmesh.new(); rows = []
    for k in range(-SEG, n + 1):
        th, l0 = TAU * k / SEG, START + PITCH * k / SEG
        def pt(v, r): return bm.verts.new(at(min(STOP, max(START, l0 + v)), th, r, s))
        rows.append([pt(0, R0 - 0.5), pt(0, R1 - 0.35), pt(0.5, R1), pt(PITCH * 0.5, radius(PITCH / 2)), pt(PITCH + 0.6, R0 - 0.1)])
    for a, b in zip(rows, rows[1:]):
        for i in range(4):
            q = (a[i], a[i + 1], b[i + 1], b[i])
            if len({tuple(round(x, 4) for x in v.co) for v in q}) > 2: bm.faces.new(q if s < 0 else q[::-1])
    return _obj(bm, TAPE, angle=30, recalc=False)
def hexes(s, P=7.0, W=0.8):
    """White honeycomb outlines, laid out on the flat tape (u along it, v across it), then wrapped on with it."""
    bm = bmesh.new(); H = P * math.sqrt(3) / 2; e = P / math.sqrt(3); R = 15.5; count = 0; long = TAU * R * (STOP - START) / PITCH
    def put(u, v):
        th = u / R; l = START + PITCH * th / TAU + v
        return bm.verts.new(at(l, th, radius(v) + 0.3, s)) if START + 13.5 < l < STOP - 1 else None
    for i in range(int(long / P) + 1):
        for j in range(4):
            cx, cy = (i + 0.5 * (j % 2)) * P, 1.0 + j * H
            for a0, a1 in ((30, 90), (90, 150), (150, 210)):         # three sides each; the neighbours bring the others
                a, b = [Vector((cx + e * math.cos(math.radians(k)), cy + e * math.sin(math.radians(k)))) for k in (a0, a1)]
                if not (0.7 < min(a.y, b.y) and max(a.y, b.y) < PITCH - 0.7): continue
                l = START + PITCH * a.x / R / TAU + a.y
                if covered(l): continue
                n = (b - a).normalized(); n = Vector((-n.y, n.x)) * W / 2; q = [put(*p) for p in (a - n, b - n, b + n, a + n)]
                if None in q: continue
                bm.faces.new(q[::-1] if s < 0 else q); count += 1
    o = _obj(bm, INKW, angle=60, recalc=False); return o, count
for s in (1, -1):
    o = tape(s); h, count = hexes(s)
    # finishing tape by the stem, and the end plug
    rows = [[at(START - 5 + w, TAU * k / 32, r, s) for k in range(32)] for w, r in ((0, 12.0), (0, 16.1), (0.4, 16.5), (17, 16.7), (17.6, 16.5), (17.8, 14))]
    loft(rows, FINISH, 40)
    loft([[at(STOP - 1.5, TAU * k / 32, r, s) + (LINE[-1][1] * w).to_3d() * Vector((1, 1, 1)).x if s > 0 else at(STOP - 1.5, TAU * k / 32, r, s) + Vector((-LINE[-1][1].x, LINE[-1][1].y, LINE[-1][1].z)) * w for k in range(32)]
          for w, r in ((0, 14), (0, 17), (1.2, 17.6), (3.4, 17.3), (4.8, 15.5), (5.4, 11), (5.0, 9), (5.0, 0.4))], FINISH, 40)
print("MODEL hexagon sides:", count, "each half; bar length", END)

# ===== stem, computer mount, and stand =====
BOLT = mat("boltdark", "6a6d72", metal=1.0, rough=0.32); GAP = mat("well", "050506", rough=0.8)
def arc(x0, x1, a0, a1, r0=16.0, r1=20.6, m=BAR):
    """A piece of a ring round the bar: angles from straight ahead (+y) up toward +z."""
    n = max(3, int(abs(a1 - a0) / 7)); c = 0.7
    return loft([[(x, r * math.cos(a), r * math.sin(a)) for x, r in ((x0, r0), (x1, r0), (x1, r1 - c), (x1 - c, r1), (x0 + c, r1), (x0, r1 - c))] for a in (math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1))], m, 35)
arc(-21, 21, 96, 264)                                            # the stem's half of the clamp; then the face plate, open between its bands
for s in (-1, 1): arc(min(s * 14, s * 21), max(s * 14, s * 21), -84, 84); arc(-14.5, 14.5, min(s * 56, s * 84), max(s * 56, s * 84))
arc(-14.5, 14.5, -17, 17)
for x in (-13.5, 13.5):                                          # four bolts, 27 x 42 mm apart, each through a boss on both halves
    for z in (-21, 21):
        lathe("+y", (x, -13, z), [(0, 0), (3.4, 0), (5.3, 4), (5.5, 11.4), (5.1, 11.8), (0, 11.8)], BAR, 24, 40); lathe("+y", (x, 1.2, z), [(0, 0), (5.1, 0), (5.5, 0.4), (5.5, 7.2), (4.9, 7.8), (0, 7.8)], BAR, 24, 40)
        lathe("+y", (x, 8.9, z), [(4.1, 0), (4.1, 3.2), (3.6, 3.9), (2.3, 3.9), (2.1, 3.5)], BOLT, 24, 35); lathe("+y", (x, 8.9, z), [(2.2, 3.5), (2.0, 1.4), (0, 1.4)], GAP, 6, 20)
SZ = -92.0
def oval(y, w, h, z, k=0.55, n=36): return [(w * math.copysign(abs(math.cos(a)) ** k, math.cos(a)), y, z + h * math.copysign(abs(math.sin(a)) ** k, math.sin(a))) for a in (TAU * i / n for i in range(n))]
loft([oval(-13, 18.5, 16.5, 0), oval(-20, 17.6, 16.2, 0), oval(-30, 16.2, 15.6, 0), oval(-52, 15.6, 15.8, 0, 0.6), oval(-68, 16.2, 17.2, 0, 0.6), oval(-78, 17.6, 18.8, 0), oval(-88, 18.4, 19.4, 0)], BAR, 50)
lathe("+z", (0, SZ, 0), [(16, -20.5), (18.7, -20.5), (19.5, -19.7), (19.5, 19.7), (18.7, 20.5), (16, 20.5)], BAR, 56, 40)      # round the fork's tube
for s in (-1, 1):                                                # the split at the back, pinched by two bolts from opposite sides
    hull([(s * x, y, z) for x, y, z in ((0.8, SZ - 26, 15), (0.8, SZ - 26, -15), (7.2, SZ - 25, 14), (7.2, SZ - 25, -14), (13, SZ - 12, 18), (13, SZ - 12, -18), (0.8, SZ - 12, 18), (0.8, SZ - 12, -18))], BAR, 1.6, 3)
    z = s * 9.0; ax = "+x" if s > 0 else "-x"; lathe(ax, (s * 6.0, SZ - 21, z), [(4.9, 0), (4.9, 3.2), (4.4, 3.8), (0, 3.8)], BAR, 22, 35); lathe(ax, (s * 9.6, SZ - 21, z), [(3.9, 0), (3.9, 2.6), (3.3, 3.2), (2.1, 3.2), (2.0, 2.8)], BOLT, 22, 35); lathe(ax, (s * 9.6, SZ - 21, z), [(2.1, 2.8), (1.9, 1.2), (0, 1.2)], GAP, 6, 20)
# top cap: a thin dark joint, a low domed disc, and a sunk bolt with a hexagon socket
lathe("+z", (0, SZ, 20.3), [(16.9, 0), (16.9, 0.8), (0, 0.8)], GAP, 48)
lathe("+z", (0, SZ, 20.9), [(16.8, 0), (17.6, 0), (18.1, 0.5), (18.1, 2.4), (17.5, 3.2), (13, 4.0), (7.4, 4.3), (6.6, 3.8), (6.2, 2.0), (0, 2.0)], BAR, 64, 28)
lathe("+z", (0, SZ, 22.8), [(4.9, 0), (4.9, 1.1), (4.3, 1.9), (3.0, 2.2), (2.75, 1.9)], BOLT, 32, 35); lathe("+z", (0, SZ, 22.8), [(2.9, 1.9), (2.7, 0.3), (0, 0.3)], GAP, 6, 20)
for z0, h in ((-31.5, 10.2), (-37.4, 5.2)): lathe("+z", (0, SZ, z0), [(14, 0), (17.0, 0), (17.5, 0.5), (17.5, h - 0.5), (17.0, h), (14, h)], BAR, 48, 35)      # spacers under it
# out-front mount: an arm from the face plate to a puck under the computer
CY, CZ = 27.0, 9.0                                               # the computer's lower edge, and its underside
hull([(sx * w, y, z) for sx in (-1, 1) for w, y in ((9, 16), (8, 70)) for z in (-4.5, 1.5)], FINISH, 1.6, 3)
lathe("+z", (0, CY + 56, -4.5), [(0, 0), (15.5, 0), (17.6, 2), (17.6, 9.4), (16.8, 10.2), (0, 10.2)], FINISH, 48, 40)

# ===== levers =====
PXL = 0.23
def SP(x, y): return ((x - 150) * PXL, (230 - y) * PXL)           # a pixel of SRAM's side photo -> mm forward and up from the hood's opening
HOODS = [((205, 308), (90, 150), 17.5), ((250, 304), (170, 151), 18.3), ((310, 298), (240, 149), 18.0), ((370, 289), (310, 147), 17.2), ((418, 272), (362, 138), 16.6), ((440, 250), (392, 108), 16.4),
         ((478, 236), (412, 70), 16.8), ((516, 200), (440, 43), 17.0), ((545, 160), (487, 37), 16.6), ((562, 141), (530, 66), 15.8), ((571, 131), (562, 100), 14.0)]
BLADE = [((553, 135), 26, 0.0, 7.5), ((545, 190), 46, 0.0, 8.6), ((538, 260), 44, 0.8, 9.0), ((531, 330), 32, 3.5, 9.0), ((516, 400), 32, 8.0, 8.8), ((491, 470), 34, 13.0, 8.6), ((464, 545), 36, 17.0, 8.4), ((458, 588), 38, 18.6, 8.2),
         ((468, 628), 30, 19.6, 7.6), ((483, 664), 14, 20.2, 5.0)]
P_, D_, U_, V_ = LINE[HOOD_AT]; HOLD = Matrix.Translation(P_) @ Matrix.Rotation(math.radians(5), 4, "Z") @ Matrix.Rotation(math.radians(7), 4, "X")     # hoods point a touch inward and up
LEVERS = {}
def round_(cx, cy, cz, nx, ny, nz, hw, hh, n=28, k=0.8):          # an oval ring in the plane of x and (ny, nz)
    return [(cx + hw * math.copysign(abs(math.cos(a)) ** k, math.cos(a)), cy + ny * hh * math.copysign(abs(math.sin(a)) ** k, math.sin(a)), cz + nz * hh * math.copysign(abs(math.sin(a)) ** k, math.sin(a))) for a in (TAU * i / n for i in range(n))]
def lever(s):
    n0 = len(PARTS); keys = [(i, *SP(*b), *SP(*t), w) for i, (b, t, w) in enumerate(HOODS)]; c = curve(keys); rings = []
    for i in range(31):
        by, bz, ty, tz, w = c(i / 3); h = math.hypot(ty - by, tz - bz) / 2; rings.append(round_(0, (by + ty) / 2, (bz + tz) / 2, 0, (ty - by) / 2 / h, (tz - bz) / 2 / h, w, h))
    y, z = SP(566, 117); rings.append([(a[0] * 0.75, y + (a[1] - y) * 0.75 + 0.9, z + (a[2] - z) * 0.75 + 0.5) for a in rings[-1]])
    loft(rings, HOOD, 60)
    hood = PARTS[n0:]; n0 = len(PARTS)
    keys = [(i, *SP(*p), t * PXL / 2, o, w) for i, (p, t, o, w) in enumerate(BLADE)]; c = curve(keys); rings = []
    for i in range(37):
        t = i / 4; y, z, th, o, w = c(t); y2, z2, *_ = c(min(9, t + 0.05)); y1, z1, *_ = c(max(0, t - 0.05)); d = Vector((y2 - y1, z2 - z1)).normalized()
        rings.append(round_(o, y, z, 0, -d.y, d.x, w, th, 20, 0.75))
    loft(rings, CARBON, 60)
    # the silver band with the name on it, wrapped round the outer front of the blade
    rows = []
    for i in range(9):
        t = 3.75 + 2.35 * i / 8; y, z, th, o, w = c(t); y2, z2, *_ = c(t + 0.05); d = Vector((y2 - y, z2 - z)).normalized(); r = round_(o, y, z, 0, -d.y, d.x, w + 0.18, th + 0.18, 40, 0.75); rows.append((r[34:] + r[:10], d))
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in r] for r, _ in rows]
    for a, b in zip(R, R[1:]):
        for i in range(len(a) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.normal_update()
    if sum(f.normal.x for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    _obj(bm, DECAL, angle=60, recalc=False)
    # shift paddle behind the blade: a ribbed plate
    pad = [SP(*p) for p in ((500, 366), (508, 372), (440, 566), (428, 568), (392, 542), (390, 528), (412, 424), (420, 414))]
    prism("+x", (8.0, 0, 0), pad, 9.0, FINISH, 1.0)
    for i in range(9): y, z = SP(428 - 2.6 * i + 6, 424 + 14 * i); hull([(x, y + dy, z + dz) for x in (16.8, 17.7) for dy, dz in ((-5.5, 1.2), (6.5, -1.6), (-5.5, 0.2), (6.5, -2.6))], HOOD, 0)
    blade = PARTS[n0:]
    M = HOLD if s > 0 else Matrix.Scale(-1, 4, (1, 0, 0)) @ HOLD
    for o in hood + blade:
        o.data.transform(M)
        if s < 0: o.data.flip_normals()
    y, z = SP(548, 128); return blade, M @ Vector((0, y, z))
LEVERS = {"lever-right": lever(1), "lever-left": lever(-1)}

BLADES = [o for p, _ in LEVERS.values() for o in p]
for o in PARTS:
    if o not in COMPUTER: o.data.transform(T)
# the stand: a bent post out of the stem's lower end, on a round foot
def tubes(P, r, m, seg=24):
    F = spline([Vector(p) for p in P], 4.0); return loft([[q + (a * math.cos(TAU * k / seg) + b * math.sin(TAU * k / seg)) * r for k in range(seg)] for q, _, a, b in F], m, 50)
low = T @ Vector((0, SZ, -30)); low2 = T @ Vector((0, SZ, -52)); tubes([low, low.lerp(low2, 0.5), low2, (0, 6, 34), (0, 10, 18), (0, 10, 3)], 14.2, BAR)
lathe("+z", (0, 10, 0), [(0, 0), (60, 0), (61, 1), (61, 5), (60, 6.2), (20, 7.4), (16.5, 9.5), (14.4, 14)], BAR, 72, 30)
lo = min(v.co.z for o in PARTS if o not in COMPUTER for v in o.data.vertices); drop = min(v.co.z for o in PARTS if o not in COMPUTER and abs(o.data.vertices[0].co.x) > 100 for v in o.data.vertices); print("MODEL lowest %.2f, drops' lowest %.1f" % (lo, drop))

M = "handlebars"; G = BC.GROUPS; PLACE = T @ Matrix.Translation((0, CY, CZ - 2.9 + 1.4))
groups = {M: ([o for o in PARTS if o not in COMPUTER and o not in BLADES], (0, 0, 0), None), "computer": (*G["bike-computer"][:2], M, PLACE)}
groups.update({n: (p, piv, "computer") for n, (p, piv, _) in G.items() if n != "bike-computer"})
groups.update({n: (p, tuple(T @ q), M) for n, (p, q) in LEVERS.items()})
UPV = T.to_3x3() @ Vector((0, 0, 1))
if __name__ != "handlebars": finish(M, arg("--out"), arg("--renders"), cull=True, groups=groups, views=(("site", (0.0, -0.62, 0.78)), ("row", (0, -1, 0.1)), ("quarter", (0.6, -0.75, 0.38)), ("hood", (0.5, -1, 0.5), tuple(T @ Vector((222, 90, 0))), 90), ("side", (1, -0.02, 0.05)),
    ("tape", (0.1, -1, 0.35), tuple(T @ Vector((130, 0, 0))), 60), ("stem", (0.35, -1, 0.35), tuple(T @ Vector((0, -45, 10))), 75), ("front", (-0.4, 1, 0.3)), ("lever", (0.9, 0.6, 0.2), tuple(T @ Vector((225, 110, -30))), 95)))
