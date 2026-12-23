"""Clipboard with a test checklist (KEV-553), after a Saunders 05612: 1/8 in tempered hardboard, pressed nickel-plated lever clip
on a sprung hinge, a small stack of letter sheets. Lying flat, clip at the back; x across, top edge at +Y, z up. Units mm.
Measured from the maker's straight front and back photos (229 mm board = scale) and a Skilcraft close-up of the same clip
pattern; the side profile follows the hinge-and-coil section of patent US 2996774 (heights are estimates). The clip is 0.9 of
true size and sits about 10 mm low, so the overall size stays near what the site's colliders expect. No maker's name on it.
The top sheet bows and curls: everything printed or written is laid onto that surface (surf)."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts")
FONT = lambda *n: next(f"{F}/{x}" for x in n if os.path.exists(f"{F}/{x}"))
BOLD, MED = FONT("Barlow-SemiBold.ttf", "Barlow-Bold.ttf"), FONT("Barlow-Regular.ttf", "Barlow-Medium.ttf")

BOARD = mat("kraft", "462b17", rough=0.5); EDGE = mat("edge", "2c1b0e", rough=0.85)
FIBD = mat("fibre", "2f1c0f", rough=0.6); FIBL = mat("fibrepale", "5c3d25", rough=0.55); RUBBED = mat("rubbed", "7a573a", rough=0.75)
PAPER = mat("paper", "d5d2c8", rough=0.9); UNDER = mat("paperunder", "c6c2b6", rough=0.9)
INK = mat("ink", "141518", rough=0.6); GREY = mat("grey", "3e4147", rough=0.7); TICK = mat("tick", "07511f", rough=0.45); PEN = mat("pen", "142c7a", rough=0.4)
NICKEL = mat("nickel", "c4c5c1", metal=1.0, rough=0.2); SCUFF = mat("scuff", "c2c3bf", metal=1.0, rough=0.29); STEEL = mat("steel", "94979a", metal=1.0, rough=0.34)
for m in (INK, GREY, TICK, PEN): dull(m)

W, D, T, R = 229.0, 318.0, 3.2, 7.0
rnd = random.Random(12)

def flat(pts_faces, m, up=True):
    """Loose faces from [(points...)], facing up (or down)."""
    bm = bmesh.new()
    for f in pts_faces: bm.faces.new([bm.verts.new(p) for p in f])
    bm.normal_update(); flip = [f for f in bm.faces if (f.normal.z < 0) == up]
    if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    return _obj(bm, m, recalc=False)

# ---- board: dark sawn edge with a soft arris, speckled faces
def ring(inset, z): return [(x, y, z) for x, y in rrect(W - 2 * inset, D - 2 * inset, R - inset, 8)]
loft([ring(0.55, 0), ring(0.12, 0.2), ring(0, 0.6), ring(0, T - 0.6), ring(0.12, T - 0.2), ring(0.55, T)], EDGE, 50, caps=(False, False))
flat([ring(0.55, T)], BOARD); flat([ring(0.55, 0)], BOARD, False)
PW, PD, PY = 212.0, 276.0, -8.0
def fibres(n, z, up, hidden):
    out = {FIBD: [], FIBL: []}
    while n:
        x, y = rnd.uniform(-W / 2 + 2.5, W / 2 - 2.5), rnd.uniform(-D / 2 + 2.5, D / 2 - 2.5)
        if hidden(x, y): continue
        a = rnd.uniform(0, TAU); l = rnd.uniform(0.25, 0.8) if rnd.random() < 0.95 else rnd.uniform(0.9, 1.4); w = rnd.uniform(0.08, 0.2); c, s = math.cos(a), math.sin(a)
        out[FIBD if rnd.random() < 0.6 else FIBL].append([(x + c * l, y + s * l, z), (x - s * w, y + c * w, z), (x - c * l, y - s * l, z), (x + s * w, y - c * w, z)]); n -= 1
    for m, f in out.items(): flat(f, m, up)
fibres(900, T + 0.07, True, lambda x, y: abs(x) < PW / 2 - 2 and abs(y - PY) < PD / 2 - 2)     # only where no paper covers it
fibres(1300, -0.07, False, lambda x, y: False)
for sx in (-1, 1):                                             # corners rubbed pale: a ragged sliver along each radius
    for sy, k in ((-1, 1.0), (1, 0.6)):
        cx, cy = sx * (W / 2 - R), sy * (D / 2 - R); a0 = math.atan2(sy, sx); n = 16; sl = []; prev = None
        for i in range(n + 1):
            a = a0 + (i / n - 0.5) * 1.5 * rnd.uniform(0.95, 1.05); h = math.sin(math.pi * i / n) * k * rnd.uniform(0.35, 1.1) + 0.02
            row = [(cx + math.cos(a) * r, cy + math.sin(a) * r, T + 0.12) for r in (R - 0.6, R - 0.6 - h)]
            if prev: sl.append([prev[0], row[0], row[1], prev[1]])
            prev = row
        flat(sl, RUBBED)

# ---- paper: four sheets, never quite squared up; free corners curl and the stack bows a little below the jaw
def lift(x, y):
    z = 0.7 * math.exp(-((y - 78) / 22) ** 2) * max(0, 1 - (x / 118) ** 2)
    for cx, cy, a, reach in ((106, PY - 138, 6.0, 78), (-106, PY - 138, 2.6, 55), (106, PY + 138, 1.8, 45), (-106, PY + 138, 1.2, 40)):
        z += a * max(0, 1 - math.hypot(x - cx, y - cy) / reach) ** 2
    return z
surf = lambda x, y: T + 1.3 + lift(x, y)
for k, (dx, dy, turn) in enumerate(((1.5, 0.7, 0.011), (-1.1, -1.1, -0.007), (0.7, 0.3, 0.004), (-0.3, 0.0, -0.002))):
    n, m, c, s = 30, 42, math.cos(turn), math.sin(turn); bm = bmesh.new(); V = []
    for i in range(n + 1):
        row = []
        for j in range(m + 1):
            u, v = -PW / 2 + PW * i / n, -PD / 2 + PD * j / m; x, y = dx + u * c - v * s, PY + dy + u * s + v * c
            row.append(bm.verts.new((x, y, T + 0.325 * (k + 1) + lift(x, y) * (0.25 + 0.25 * k))))
        V.append(row)
    for i in range(n):
        for j in range(m): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    B = [[bm.verts.new(v.co - Vector((0, 0, 0.3))) for v in row] for row in V]     # its underside and edge: a curled corner is seen from below
    for i in range(n):
        for j in range(m): bm.faces.new((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]))
    edge = [(i, 0) for i in range(n)] + [(n, j) for j in range(m)] + [(i, m) for i in range(n, 0, -1)] + [(0, j) for j in range(m, 0, -1)]
    for (i, j), (a, b) in zip(edge, edge[1:] + edge[:1]): bm.faces.new((V[a][b], V[i][j], B[i][j], B[a][b]))
    bm.normal_update(); _obj(bm, PAPER if k in (1, 3) else UNDER, angle=50, recalc=False)
top = PY + PD / 2

# ---- laser print, laid on the sheet
def lay(o, z):
    for v in o.data.vertices: v.co.z = surf(v.co.x, v.co.y) + z
    return o
def say(s, size, x, y, m=INK, font=MED, align="LEFT", thin=0.0): lay(label(s, size, m, "+z", (x, y, 0), 0, 3, align, thin, font), 0.11)
def bar(x0, x1, y, h, m):
    n = max(1, int((x1 - x0) / 6)); X = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    flat([[(a, y - h / 2, surf(a, y) + 0.1), (b, y - h / 2, surf(b, y) + 0.1), (b, y + h / 2, surf(b, y) + 0.1), (a, y + h / 2, surf(a, y) + 0.1)] for a, b in zip(X, X[1:])], m)

STROKES = [0]
def stroke(pts, widths, m, z=0.18, step=5):
    STROKES[0] += 1; z += 0.05 * (STROKES[0] % 3)                # crossing strokes must not share a plane
    """A pen line through pts (smoothed), its width running through `widths` from start to end."""
    P = [Vector((*p, 0)) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; Q = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(step): t = k / step; Q.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    Q.append(P[-2]); n = len(Q) - 1; L, Rr = [], []
    for i, q in enumerate(Q):
        d = (Q[min(i + 1, n)] - Q[max(i - 1, 0)]).normalized(); nr = Vector((-d.y, d.x, 0)); t = i / n * (len(widths) - 1); j = min(int(t), len(widths) - 2)
        w = (widths[j] + (widths[j + 1] - widths[j]) * (t - j)) / 2 * rnd.uniform(0.9, 1.1)
        for side, o in ((L, q + nr * w), (Rr, q - nr * w)): side.append((o.x, o.y, surf(o.x, o.y) + z))
    flat([[L[i], Rr[i], Rr[i + 1], L[i + 1]] for i in range(n)], m)

say("TEST PLAN", 17, -92, top - 47, INK, BOLD, thin=-0.04); say("Release 2.4", 10, 92, top - 45, GREY, MED, "RIGHT"); bar(-92, 92, top - 56, 0.75, INK)
rows = [("Loads in under 2 s", 1), ("Works on Android", 1), ("Survives bad wifi", 1), ("Undo undoes it", 1), ("Dog walks on keyboard", 0)]
for i, (s, done) in enumerate(rows):
    y = top - 82 - i * 33
    for dy in (7, -7): bar(-92.3, -77.7, y + dy, 0.62, INK)
    for x in (-92, -78): bar(x - 0.31, x + 0.31, y, 14, INK)
    say(s, 13, -68, y - 0.2); bar(-68, 92, y - 14, 0.3, GREY)
    if done:                                                   # felt-tip tick: short heavy down stroke, fast flick up that runs dry
        j = lambda a=1.0: rnd.uniform(-a, a)
        stroke([(-90.6 + j(), y + 1.4 + j()), (-87.8 + j(0.6), y - 1.8 + j(0.6)), (-85.4 + j(0.6), y - 5.0 + j(0.5))], (1.2, 2.1, 2.7), TICK)
        stroke([(-85.7, y - 5.2), (-83.6 + j(0.4), y - 2.4 + j(0.5)), (-79.0 + j(), y + 5.0 + j()), (-71.5 + j(1.5), y + 12.5 + j(1.5))], (2.7, 2.4, 1.8, 1.1, 0.3), TICK)
# "ask Zoë", written by hand in ballpoint-blue felt pen: strokes in cap heights, tilted up a little
H, x0, y0, tilt = 8.6, 50.0, top - 82 - 4 * 33 - 2.6, 0.07
def hand(cx, lines, wid=(1.4, 1.15, 0.75)):
    for l in lines:
        q = [((cx + u + v * 0.12) * H + rnd.uniform(-0.2, 0.2), v * H + rnd.uniform(-0.2, 0.2)) for u, v in l]
        stroke([(x0 + a * math.cos(tilt) - b * math.sin(tilt), y0 + a * math.sin(tilt) + b * math.cos(tilt)) for a, b in q], wid, PEN, step=4)
def seg(*p): return [p[0], *[((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(p, p[1:])][:1], p[-1]] if len(p) == 2 else list(p)
hand(0.0, [seg((0, 0), (0.34, 1.02)), seg((0.34, 1.02), (0.62, -0.02)), seg((0.13, 0.36), (0.52, 0.39))])
hand(0.8, [[(0.55, 0.9), (0.33, 1.02), (0.08, 0.87), (0.14, 0.62), (0.38, 0.49), (0.52, 0.27), (0.36, 0.02), (0.02, 0.08)]])
hand(1.53, [seg((0.06, 1.0), (0.0, -0.02)), seg((0.56, 1.02), (0.04, 0.45)), seg((0.18, 0.56), (0.6, -0.02))])
hand(2.65, [[(0.04, 0.96), (0.33, 1.0), (0.6, 1.0)], seg((0.6, 1.0), (0.02, 0.02)), [(0.02, 0.02), (0.3, 0.02), (0.62, 0.06)]])
hand(3.4, [[(0.36, 0.86), (0.1, 0.7), (0.02, 0.33), (0.17, 0.03), (0.42, 0.08), (0.56, 0.4), (0.51, 0.72), (0.34, 0.87), (0.24, 0.83)]])
hand(4.15, [seg((0.05, 0.95), (0.0, 0.0)), seg((0.05, 0.95), (0.48, 0.98)), seg((0.03, 0.5), (0.39, 0.52)), seg((0.0, 0.0), (0.48, 0.03))])
for u in (0.14, 0.42):                                         # the two dots over the E: pen dabs
    cx, b = (4.15 + u + 0.16) * H, 1.27 * H; a, c = x0 + cx * math.cos(tilt) - b * math.sin(tilt), y0 + cx * math.sin(tilt) + b * math.cos(tilt)
    flat([[(a + math.cos(t) * 0.85, c + math.sin(t) * 0.75, surf(a, c) + 0.2) for t in [TAU * i / 9 for i in range(9)]]], PEN)

# ---- clip. s runs down the clip from the tip of the hanging loop (maker's photo, mm true size); K shrinks it
K, TIP = 0.9, 168.4
Yc = lambda s: TIP - s * K
def table(rows):
    def at(s):
        i = next((i for i in range(len(rows) - 1) if s <= rows[i + 1][0]), len(rows) - 2); (a, b), (c, d) = rows[i], rows[i + 1]
        return b + (d - b) * min(max((s - a) / (c - a), 0), 1)
    return at
half = table([(0, 2.5), (1.2, 6.5), (3.5, 10), (7, 12), (12, 12.6), (16, 11.9), (20, 12.4), (21.5, 17), (23, 26), (25, 28.6), (47, 29.2), (50, 33), (54, 52), (57.5, 74), (60, 76), (63, 73.5), (65.5, 70)])
LIP = surf(0, Yc(64)) + 0.05                                   # where the jaw bites the paper
# height of the pressed lever's top face above the board: tab, crown over the hinge, the long fall to the jaw, bevelled lip
zc = table([(0, 13.0), (8, 13.4), (16, 13.3), (24, 13.0), (30, 12.2), (42, 9.0), (52, 6.2), (56.5, LIP - T + 2.3), (59, LIP - T + 2.0), (64, LIP - T + 0.9), (65.5, LIP - T + 0.45)])
def Zc(s, x=0.0):
    z = T + zc(s)
    if 24 < s < 50: z -= 0.9 * min(1, max(0, (abs(x) - 25) / 4.2)) ** 2 * min(1, (s - 24) / 4, (50 - s) / 4)   # sides of the body roll over
    return z
S = sorted({0, 0.5, 1.2, 2.2, 3.5, 5, 7, 9, 12, 14, 16, 18, 20, 21.5, 23, 24, 25, 28, 30, 34, 38, 42, 47, 50, 52, 54, 56, 56.5, 57.5, 59, 60, 62, 63, 64, 65.5})
NX = 28
def section(s):
    h = half(s); us = [math.sin((i / NX - 0.5) * math.pi) * 0.35 + (2 * i / NX - 1) * 0.65 for i in range(NX + 1)]
    return [(u * h * K, Yc(s), Zc(s, u * h)) for u in us] + [(u * h * K, Yc(s), Zc(s, u * h) - 0.9) for u in us[::-1]]
lever = loft([section(s) for s in S], NICKEL, 40)
cut(lever, disc("+z", (0, Yc(12), T), 4.7 * K, 20, NICKEL, 0, 32))
def ridge(path, r, m=NICKEL):
    """A pressed bead: a half-buried round rod following the lever's surface through (x, s) points."""
    for a, b in zip(path, path[1:]):
        p = [Vector((x * K, Yc(s), Zc(s, x) - r * 0.35)) for x, s in (a, b)]
        tube([p[0], p[0].lerp(p[1], 1 / 3), p[0].lerp(p[1], 2 / 3), p[1]], r, m, 8, 4)
ridge([(math.cos(a) * 7.0, 12 - math.sin(a) * 7.0) for a in [math.radians(-55 + 290 * i / 22) for i in range(23)]], 1.0)     # bead round the eye
for sx in (-1, 1): ridge([(sx * 4.0, 17.7), (sx * 1.9, 21.5), (sx * 1.7, 30)], 1.0)                                          # and its two tails
ridge([(-72, 57), (-36, 57), (0, 57), (36, 57), (72, 57)], 0.55)                                                               # stiffening crease above the lip
for _ in range(20):                                                                                                           # fine scratches from use
    s, x = rnd.uniform(28, 63), rnd.uniform(-24, 24) if rnd.random() < 0.6 else rnd.uniform(-60, 60); a = rnd.uniform(-0.5, 0.5); l = rnd.uniform(1.5, 7)
    s = min(s, 55) if abs(x) < 27 else max(s, 59)
    p = [(x + d * math.cos(a), s + d * math.sin(a) * 0.5) for d in (-l / 2, 0, l / 2)]
    q = [[((px) * K, Yc(ps + o), Zc(ps + o, px) + 0.07) for o in (-w, w)] for (px, ps), w in zip(p, (0.004, 0.055, 0.004))]
    flat([[q[0][0], q[1][0], q[1][1], q[0][1]], [q[1][0], q[2][0], q[2][1], q[1][1]]], SCUFF)

# back plate riveted through the board, its ends turned up to carry the hinge pin
BP = T + 1.0
for sx in (-1, 1):
    out = [(24, 24.5), (41, 24.5), (48, 27), (51.5, 30), (51.5, 35.5), (48, 38.5), (24, 39.5)]
    prism("+z", (0, 0, T), [(sx * x * K, Yc(s)) for x, s in (out if sx > 0 else out[::-1])], 1.0, NICKEL, 0.35)
    # upturned ear, a rounded tab standing in the y-z plane
    ear = [(Yc(33), BP - 0.5), (Yc(19), BP - 0.5)] + [(Yc(24) + 4.2 * math.cos(a), T + 7.6 + 4.2 * math.sin(a)) for a in [math.radians(20 + 140 * i / 10) for i in range(11)]]
    prism("+x", (sx * 41.5 * K - 0.6, 0, 0), ear, 1.2, NICKEL, 0.3)
    disc("+x" if sx > 0 else "-x", (sx * 41.5 * K + sx * 0.4, Yc(23.5), T + 8.4), 2.2, 1.1, STEEL, 0.5, 20)             # pin head
    for z, axis, c0 in ((BP, "+z", None), (0.0, "-z", None)):                                                              # rivet: domed eyelet in front, flat head behind
        lathe(axis, (sx * 37 * K, Yc(32), z), [(4.1, 0), (4.0, 0.6), (3.1, 1.1), (2.0, 1.1), (1.5, 0.4), (0, 0.4)] if z else [(3.6, 0), (3.3, 0.45), (2.2, 0.6), (0, 0.55)], NICKEL, 28)
    disc("+z", (sx * 37 * K, Yc(32), BP + 0.42), 1.4, 0.2, STEEL, 0.05, 20)                                             # its punched centre
    # torsion spring wound on the pin, one tail bearing on the plate and one under the lever
    bm = bmesh.new(); rings = []; N, turns, seg_ = 150, 9, 6
    for i in range(N + 1):
        t = i / N; a = TAU * turns * t; c = Vector((sx * (27.5 + 11 * t) * K, Yc(23.5) + 3.1 * math.cos(a), T + 8.4 + 3.1 * math.sin(a)))
        rad = Vector((0, math.cos(a), math.sin(a))); ax = Vector((1, 0, 0))
        rings.append([bm.verts.new(c + (rad * math.cos(TAU * j / seg_) + ax * math.sin(TAU * j / seg_)) * 0.55) for j in range(seg_)])
    for p, q in zip(rings, rings[1:]):
        for j in range(seg_): bm.faces.new((p[j], p[(j + 1) % seg_], q[(j + 1) % seg_], q[j]))
    _obj(bm, STEEL, angle=60)
    a0 = Vector((sx * 38.5 * K, Yc(23.5) + 3.1, T + 8.4)); a1 = Vector((sx * 31 * K, Yc(33), BP + 0.4))
    tube([a0, a0 + Vector((0, 0, -3)), a1 + Vector((0, 3, 1)), a1], 0.55, STEEL, 6, 10)
tube([(-41.5 * K, Yc(23.5), T + 8.4), (-14, Yc(23.5), T + 8.4), (14, Yc(23.5), T + 8.4), (41.5 * K, Yc(23.5), T + 8.4)], 1.5, STEEL, 12, 2)

V = [("site", (0.0, -0.62, 0.78)), ("top", (0.0, -0.001, 1)), ("clip", (0.0, -0.45, 0.9), (0, 135, 6), 75), ("side", (1, -0.02, 0.09), (0, 137, 8), 46),
     ("hinge", (0.75, -0.35, 0.55), (22, 143, 8), 40), ("left", (1, -0.12, 0.3)), ("corner", (0.75, -0.65, 0.22), (88, -128, 5), 48), ("tick", (0.0, -0.25, 1), (-55, 8, 5), 40),
     ("hand", (0.0, -0.1, 1), (70, -82, 5), 34), ("back", (0.0, -0.25, -1))]
# the last box's tick, hidden at rest and drawn on the site (KEV-557). Last of all, so the random numbers above stay as approved
N0 = len(PARTS); y = top - 82 - 4 * 33
stroke([(-90.4, y + 1.2), (-87.8, y - 1.8), (-85.4, y - 5.0)], (1.2, 2.1, 2.7), TICK, step=9)
stroke([(-85.7, y - 5.2), (-83.4, y - 2.2), (-78.6, y + 5.4), (-71.0, y + 13.0)], (2.7, 2.4, 1.8, 1.1, 0.3), TICK, step=14)
finish("clipboard", arg("--out"), arg("--renders"), views=V, cull=True, groups={
    "clipboard": (PARTS[:N0], (0, 0, 0), None), "tick": (PARTS[N0:], (-81, y, surf(-81, y)), "clipboard")})
