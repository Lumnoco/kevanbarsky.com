"""27 inch desk monitor (KEV-553), generic: thin bezels, aluminium stand. The sales demo is on screen, one ball two ways:
left a blocky video stream, right the crisp model. Panel leans back a little. Front faces -Y, z up. Units mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
from mathutils import Matrix
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
def lit(n, h, g=0.1): return dull(mat("s" + n, h, rough=0.45, glow=g))
CASE = mat("satin", "2a2c30", rough=0.45); BEZEL = mat("bezel", "060607", rough=0.35); ALU = mat("satin2", "b3b6ba", metal=1.0, rough=0.36); WELL = mat("well", "060607", rough=0.8); RUB = mat("rubber", "161617", rough=0.85); STEEL = mat("steel", "b9bcc0", metal=1.0, rough=0.3)
W, H, T = 614.0, 364.0, 13.0; SW, SH = 597.0, 336.0; CZ = 6.0   # screen sits a touch high; the chin is a little deeper
def rr(w, h, r, y, cz=0.0): return [(x, y, cz + z) for x, z in rrect(w, h, r, 6)]
loft([rr(W - 6, H - 6, 5, T), rr(W - 1, H - 1, 6.5, T - 1.6), rr(W, H, 7, T - 4), rr(W, H, 7, 1.4), rr(W - 0.6, H - 0.6, 6.7, 0.5), rr(W - 2, H - 2, 6, 0)], CASE, 40)
loft([rr(W - 3, H - 3, 5.5, 0.4), rr(W - 3, H - 3, 5.5, -0.3), rr(W - 4, H - 4, 5, -0.6)], BEZEL, 40)
loft([rr(380, 200, 26, T - 1, -4), rr(376, 196, 25, T + 14, -4), rr(352, 172, 20, T + 24, -4), rr(320, 140, 14, T + 26, -4)], CASE, 40)      # electronics hump
for i in range(24): box(-150 + i * 13 - 2.6, -150 + i * 13 + 2.6, T + 14, T + 23.4, 76, 77.6, WELL, 0)
S = -0.6; LV = 0.16
def shape(pts, m, k): prism("-y", (0, S - (k - 1) * LV, CZ), pts, LV + 0.05, m, 0)
def rect(x0, x1, z0, z1, m, k): shape([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], m, k)
WHITE = lit("white", "d4d7dc", 0.2); BAR = lit("bar", "0c1424")
BX, BZ, BR = SW / 4, 8.0, 100.0; L = Vector((-0.5, 0.62, 0.62)).normalized()      # light: from the upper left, toward us
mix = lambda a, b, t: tuple(p + (q - p) * max(0, min(1, t)) for p, q in zip(a, b)); C = lambda h: srgb(h)
def ball(u, v):
    """Colour of the ball at (u, v) in radii from its middle."""
    n = Vector((u, v, math.sqrt(max(0, 1 - u * u - v * v)))); d = max(0, n.dot(L)); bounce = max(0, -n.y) * 0.16; r = 2 * n.dot(L) * n - L; g = max(0, r.z)
    return mix(mix(mix(C("2c0a12"), C("dc4c3a"), 0.10 + 0.95 * d), C("51688f"), bounce), C("ffe9e0"), 0.95 * g ** 38 + 0.16 * g ** 6)
HOR = -52.0
def room(x, z):
    """Wall and floor behind it, x measured from the ball's middle; a soft shadow where the ball stands."""
    if z > HOR: return mix(C("16294a"), C("2b4a7c"), 0.75 - ((x + 60) / 260) ** 2 - ((z - 90) / 300) ** 2)
    s = math.sqrt(((x - 24) / 122) ** 2 + ((z + 95) / 25) ** 2); return mix(C("0b1424"), mix(C("2a4166"), C("3a5684"), (HOR - z) / 110), (s - 0.35) / 0.85)
def grid(xs, zs, col, k, flat=False):
    y = S - k * LV; V, Fc, Q = [], [], []
    for x in xs:
        for z in zs: V.append((x, y, CZ + z)); Q.append(col(x, z))
    n = len(zs)
    for i in range(len(xs) - 1):
        for j in range(n - 1): Fc.append((i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1))
    picture(V, Fc, Q)
span = lambda a, b, n: [a + (b - a) * i / n for i in range(n + 1)]
# right: the crisp model
grid(span(0, SW / 2, 22), span(HOR + 0.01, SH / 2, 12), lambda x, z: room(x - BX, z), 1); grid(span(0, SW / 2, 40), span(-SH / 2, HOR, 24), lambda x, z: room(x - BX, z - 0.001), 1)
V, Fc, Q = [(BX, S - 3 * LV, CZ + BZ)], [], [ball(0, 0)]; NR, NA = 26, 72
for i in range(1, NR + 1):
    r = math.sin(math.pi / 2 * i / NR)
    for j in range(NA): a = TAU * j / NA; u, v = r * math.cos(a), r * math.sin(a); V.append((BX + BR * u, S - 3 * LV, CZ + BZ + BR * v)); Q.append(ball(u * 0.998, v * 0.998))
for j in range(NA): Fc.append((0, 1 + j, 1 + (j + 1) % NA))
for i in range(NR - 1):
    for j in range(NA): p, q = 1 + i * NA, 1 + (i + 1) * NA; k = (j + 1) % NA; Fc.append((p + j, q + j, q + k, p + k))
picture(V, Fc, Q)
# left: the same picture as a starved video stream, one colour per block
NX, NZ = 20, 22; V, Fc, Q = [], [], []
for i in range(NX):
    for j in range(NZ):
        x0, x1, z0, z1 = -SW / 2 + SW / 2 * i / NX, -SW / 2 + SW / 2 * (i + 1) / NX, -SH / 2 + SH * j / NZ, -SH / 2 + SH * (j + 1) / NZ; tot = Vector((0, 0, 0))
        for p in range(4):
            for q in range(4): x, z = x0 + (x1 - x0) * (p + 0.5) / 4 + BX, z0 + (z1 - z0) * (q + 0.5) / 4; u, v = x / BR, (z - BZ) / BR; tot += Vector(ball(u, v) if u * u + v * v < 1 else room(x, z)) / 16
        w = 1 + (((i // 2) * 7 + (j // 2) * 5) % 5 - 2) * 0.05; n = len(V); V += [(x0, S - LV, CZ + z0), (x1, S - LV, CZ + z0), (x1, S - LV, CZ + z1), (x0, S - LV, CZ + z1)]; Q += [tuple(tot * w)] * 4; Fc.append((n, n + 1, n + 2, n + 3))
picture(V, Fc, Q)
rect(-1.6, 1.6, -SH / 2, SH / 2, WHITE, 19); shape([(15 * math.cos(TAU * j / 40), 8 + 15 * math.sin(TAU * j / 40)) for j in range(40)], WHITE, 20)
for s in (-1, 1): shape([(s * 10, 8), (s * 3.6, 8 + s * 5.4), (s * 3.6, 8 - s * 5.4)], BAR, 21)
for x, s, w in ((-SW / 2 + 16, "VIDEO", 84), (SW / 2 - 16 - 84, "MODEL", 84)):
    shape([(x + w / 2 + a, SH / 2 - 31 + b) for a, b in rrect(w, 30, 15, 8)], BAR, 18); label(s, 18, WHITE, "-y", (x + w / 2, S - 19 * LV, CZ + SH / 2 - 31), font=BOLD)
# ---- lean the panel back and stand it up
M = Matrix.Translation((0, 0, 262)) @ Matrix.Rotation(math.radians(-11), 4, "X")
for o in kit.PARTS: o.data.transform(M)
PY = 58.0                                                      # stand: round-edged column on a slab
prism("+z", (0, PY, 6), [(x, y) for x, y in rrect(74, 20, 9, 8)], 300, ALU, 1.2, 3); hull([(x, y, z) for x in (-34, 34) for y, z in ((36, 235), (36, 292), (52, 226), (52, 300))], CASE, 3, 3)
b = prism("+z", (0, 30, 1.2), rrect(250, 190, 14, 10), 6.2, ALU, 1.6, 3); prism("+z", (0, 30, 0), rrect(240, 180, 12, 10), 1.3, RUB, 0)
lathe("+y", (0, PY + 10, 60), [(21, 0), (21, 0.5), (19, 0.9), (18.4, -0.6), (0, -0.6)], WELL, 48)
finish("monitor", arg("--out"), arg("--renders"), cull=True)
