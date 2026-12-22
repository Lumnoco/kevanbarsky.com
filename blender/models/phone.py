"""Smartphone lying face up (KEV-553), sized like a current 6.3 inch phone; no logo. A 3D model viewer is open. Units mm.
71.5 x 149.6 x 8, long side along y, top at +Y, z up, camera bump underneath."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
def lit(n, h, g=0.06): return dull(mat("s" + n, h, rough=0.5, glow=g))
FRAME = mat("satin", "8d8b88", metal=1.0, rough=0.34); BACK = mat("backglass", "2b2d31", rough=0.35); BEZEL = mat("bezel", "050506", rough=0.3); BAND = mat("antenna", "6f6d6a", rough=0.6); WELL = mat("well", "050506", rough=0.8); LENS = mat("lensglass", "0a0c14", rough=0.05, coat=1.0); RING = mat("steel", "a9a8a6", metal=1.0, rough=0.25)
W, L, T = 71.5, 149.6, 8.0; Z0 = 3.4                          # the bump lifts the body off the desk
def R(g, z, r=11.5): return [(x, y, Z0 + z) for x, y in rrect(W - 2 * g, L - 2 * g, r - g, 14)]
loft([R(1.4, 0.0), R(0.5, 0.35), R(0.08, 1.2), R(0, 2.2), R(0, 5.8), R(0.08, 6.8), R(0.5, 7.65), R(1.0, 7.9), R(1.6, 7.9)], FRAME, 32)
loft([R(1.5, 7.6), R(1.5, 8.0), R(1.75, 8.15), R(2.2, 8.2)], BEZEL, 40); loft([R(1.6, 0.3), R(1.6, -0.05), R(2.2, -0.12)], BACK, 40)
for s in (-1, 1):                                              # antenna lines
    for y in (-61, 61): box(s * W / 2 - 0.35, s * W / 2 + 0.06, y - 0.6, y + 0.6, Z0 + 1.4, Z0 + 6.6, BAND, 0)
    box(s * 23 - 0.6, s * 23 + 0.6, s * L / 2 - 0.35, s * L / 2 + 0.06, Z0 + 1.4, Z0 + 6.6, BAND, 0)
def key(s, y0, y1): prism("+x" if s > 0 else "-x", (s * (W / 2 - 0.2), (y0 + y1) / 2, Z0 + 4), rrect(y1 - y0, 2.7, 1.3, 6), 0.75, FRAME, 0.25, 2)
key(1, 16, 34); key(-1, 41, 48); key(-1, 24, 35); key(-1, 10, 21); key(1, -30, -16)
bot = -L / 2                                                   # charging port and speaker holes
prism("-y", (0, bot - 0.02, Z0 + 4), rrect(9, 3.1, 1.5, 8), 0.06, WELL, 0)
for i in range(5):
    for s in (-1, 1): disc("-y", (s * (10 + i * 2.6), bot - 0.02, Z0 + 4), 0.75, 0.06, WELL, 0, 12)
# ---- camera bump underneath, three lenses, flash
def P(g, z): return [(x + 15.4 - 0.0, y + L / 2 - 20.4, z) for x, y in rrect(37 - 2 * g, 37 - 2 * g, 9.5 - g, 8)]
loft([P(0, Z0 + 0.4), P(0, Z0 - 1.2), P(0.4, Z0 - 1.6), P(1, Z0 - 1.7)], BACK, 40)
for x, y in ((24.5, L / 2 - 11.3), (24.5, L / 2 - 29.5), (7, L / 2 - 20.4)):
    c = (x, y, Z0 - 1.6); lathe("-z", c, [(7.7, 0), (7.7, 1.5), (7.3, 1.8), (6.6, 1.8), (6.4, 1.3)], RING, 48); lathe("-z", c, [(6.5, 1.4), (0, 1.4)], LENS, 40); lathe("-z", c, [(3.1, 1.5), (0, 1.5)], WELL, 32)
disc("-z", (7, L / 2 - 8, Z0 - 1.65), 2.4, 0.3, mat("flash", "e9e2cf", rough=0.4), 0.1, 24)
# ---- screen
S = Z0 + 8.2; SW, SH = W - 5.4, L - 5.4; LV = 0.07
def shape(pts, m, k): prism("+z", (0, 0, S + (k - 1) * LV), pts, LV + 0.02, m, 0)
def rr(cx, cy, w, h, r, m, k, seg=6): shape([(cx + x, cy + y) for x, y in rrect(w, h, r, seg)], m, k)
def say(s, size, x, y, m, k, font=MED, align="CENTER"): label(s, size, m, "+z", (x, y, S + (k - 1) * LV + 0.02), font=font, align=align)
SKY = [lit(f"sky{i}", h) for i, h in enumerate(("101a33", "14213f", "19294c", "1f325a"))]; WHITE = lit("white", "d9dde6", 0.12); DIM = lit("dim", "7f8ba6"); GRID = lit("grid", "2c4270"); BLUE = lit("blue", "2f72e4", 0.12); ISLE = mat("isle", "010102", rough=0.4)
rr(0, 0, SW, SH, 9.2, SKY[0], 1, 12)
for i, (w, h) in enumerate(((60, 84), (48, 66), (34, 46))): shape([(w / 2 * math.cos(TAU * j / 44), 10 + h / 2 * math.sin(TAU * j / 44)) for j in range(44)], SKY[i + 1], 2 + i)
def line(a, b, w, m, k): a, b = Vector(a), Vector(b); d = (b - a).normalized(); n = Vector((-d.y, d.x)) * w / 2; shape([tuple(q) for q in (a - n, b - n, b + n, a + n)], m, k)
for i in range(7):                                             # floor grid the model stands on
    t = i / 6; line((-30 + 30 * t, -10 - 15 * t), (30 * t, 5 - 15 * t), 0.35, GRID, 5); line((30 - 30 * t, -10 - 15 * t), (-30 * t, 5 - 15 * t), 0.35, GRID, 5)
# the model: an isometric block bunny's stand-in, three stacked cubes shaded from the upper left
TOPC, LEFTC, RIGHTC = lit("ctop", "f0a08e", 0.1), lit("cleft", "e0674f", 0.1), lit("cright", "a63f2c", 0.1); TOPB, LEFTB, RIGHTB = lit("btop", "a9cbf7", 0.1), lit("bleft", "5f97e8", 0.1), lit("bright", "3264b5", 0.1)
def cube(cx, cy, a, mats, k):
    c, s = a * math.cos(math.pi / 6), a * 0.5
    shape([(cx - c, cy + s), (cx, cy), (cx + c, cy + s), (cx, cy + 2 * s)], mats[0], k); shape([(cx - c, cy + s), (cx - c, cy + s - a), (cx, cy - a), (cx, cy)], mats[1], k); shape([(cx, cy), (cx, cy - a), (cx + c, cy + s - a), (cx + c, cy + s)], mats[2], k)
cube(-10.4, 4, 12, (TOPC, LEFTC, RIGHTC), 6); cube(10.4, 4, 12, (TOPC, LEFTC, RIGHTC), 6); cube(0, -2, 12, (TOPC, LEFTC, RIGHTC), 7); cube(0, 16, 12, (TOPB, LEFTB, RIGHTB), 8)
say("10:24", 6.4, -22, SH / 2 - 9, WHITE, 5, BOLD)
for i in range(4): rr(14.4 + i * 1.7, SH / 2 - 7.8 + i * 0.35, 1.15, 1.6 + i * 0.7, 0.3, WHITE, 5, 2)
rr(26.4, SH / 2 - 7.2, 7, 3.4, 1.1, WHITE, 5, 4); rr(26.4, SH / 2 - 7.2, 6, 2.4, 0.7, SKY[0], 6, 3); rr(25.5, SH / 2 - 7.2, 3.8, 1.8, 0.5, WHITE, 7, 3)
rr(0, SH / 2 - 7.2, 20, 5.8, 2.9, ISLE, 5, 10)
say("Building blocks", 6.8, 0, SH / 2 - 24, WHITE, 5, BOLD); say("Drag to turn it", 4.2, 0, SH / 2 - 31, DIM, 5)
rr(0, -46, 44, 11.5, 5.75, BLUE, 5, 10); say("View in your room", 4.8, 0, -46, WHITE, 8, BOLD); say("12 MB  -  60 fps", 3.8, 0, -58, DIM, 5)
rr(0, -SH / 2 + 3.4, 23, 1.1, 0.55, WHITE, 5, 4)
finish("phone", arg("--out"), arg("--renders"), cull=True)
