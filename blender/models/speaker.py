"""Two-way studio monitor (KEV-553), generic: 5 inch paper-cone woofer, soft-dome tweeter in a waveguide, rear port. Units mm.
185 wide, 285 high, 222 deep plus knobs. Front faces -Y."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/Barlow-Medium.ttf")
CAB = mat("vinyl", "1d1e21", rough=0.6); BAF = mat("satin", "202125", rough=0.5); TRIM = mat("lens", "141518", rough=0.42); SUR = mat("surround", "0f1012", rough=0.7)
CONE = mat("cone", "c4c3bd", rough=0.72); CAP = mat("cap", "bbbab4", rough=0.6); DOME = mat("dome", "17181b", rough=0.38); STEEL = mat("steel", "b9bcc1", metal=1.0, rough=0.32); BLACKM = mat("blackmetal", "17181a", metal=0.7, rough=0.42)
WELL = mat("well", "060607", rough=0.85); PRINT = mat("print", "c9ccd0", rough=0.6); LED = mat("led", "e9f4ff", rough=0.4, glow=1.6); RUBBER = mat("rubber", "17181a", rough=0.85); GOLD = mat("gold", "caa65a", metal=1.0, rough=0.3)
W, H, D = 185.0, 285.0, 222.0; F = -D / 2; TW, WF = 214.0, 84.0       # heights of the tweeter and woofer centres
Z0 = 3.0
# ---- cabinet and a baffle with generously rounded edges
cab = prism("+y", (0, F + 12, Z0 + H / 2), rrect(W, H, 5, 4), D - 12, CAB, 2.5, 3)
cut(cab, disc("-y", (0, F + 48, WF), 66, 60, CAB, 0, 72), disc("-y", (0, F + 40, TW), 43, 60, CAB, 0, 72), disc("+y", (0, D / 2 - 41, 232), 23.5, 60, CAB, 0, 64))
def rr(g, y, r): return [(u, y, Z0 + H / 2 + v) for u, v in rrect(W - 2 * g, H - 2 * g, r, 8)]
baf = loft([rr(0.8, F + 13.2, 5), rr(0.8, F + 11.8, 5), rr(0, F + 11.4, 5)] + [rr(11 * (1 - math.cos(a)), F + 11 * (1 - math.sin(a)), 5 + 5 * (1 - math.cos(a))) for a in (math.radians(9 * i) for i in range(1, 11))], BAF, 40)
cut(baf, disc("-y", (0, F + 20, WF), 66, 40, WELL, 0, 72), disc("-y", (0, F + 20, TW), 43, 40, WELL, 0, 72))
for s in (-1, 1): lathe("-z", (s * 66, F + 40, Z0), [(9, 0), (9, 2.4), (8, 3), (0, 3)], RUBBER, 28); lathe("-z", (s * 66, D / 2 - 30, Z0), [(9, 0), (9, 2.4), (8, 3), (0, 3)], RUBBER, 28)
def hexbolt(x, z, r, y, turn=0.3):
    s = lathe("-y", (x, y, z), [(r, 0), (r, 1.1), (r * 0.88, 1.7), (0, 1.8)], BLACKM, 28)
    cut(s, prism("-y", (x, y - 0.6, z), [(r * 0.5 * math.cos(turn + TAU * i / 6), r * 0.5 * math.sin(turn + TAU * i / 6)) for i in range(6)], 3, WELL, 0))
    prism("-y", (x, y - 0.6, z), [(r * 0.49 * math.cos(turn + TAU * i / 6), r * 0.49 * math.sin(turn + TAU * i / 6)) for i in range(6)], 0.08, WELL, 0)
# ---- woofer: trim ring, half-roll surround, paper cone with faint press rings, dust cap
c = (0, F, WF); a = lambda t0, t1, n: [t0 + (t1 - t0) * i / n for i in range(n + 1)]
lathe("-y", c, [(66.5, -14), (72.6, -0.2), (72.6, 1.6), (71.4, 2.6), (66.8, 2.8), (65, 1.6), (64.4, -1.2), (63.4, -1.6)], TRIM, 96, 32)
lathe("-y", c, [(63.6, -1.5), (62.6, -1.3)] + [(56.4 + 5.9 * math.cos(t), -1.0 + 5.4 * math.sin(t)) for t in a(0, math.pi, 12)] + [(50, -1.6), (49.2, -2.2)], SUR, 96, 60)
cone = []
for i in range(25):
    t = i / 24; r = 49.6 - 31.6 * t; cone.append((r, -2.1 - 21 * t ** 0.88 + (0.28 if i in (5, 6, 11, 12, 17, 18) else 0)))
lathe("-y", c, cone, CONE, 96, 60)
lathe("-y", c, [(19.4, -24.0), (19.2, -22.4)] + [(18.8 * math.cos(t), -22.2 + 7.4 * math.sin(t)) for t in a(0, math.pi / 2, 12)], CAP, 72, 60)
lathe("-y", c, [(20.6, -23.4), (20.1, -21.9), (19.2, -21.8), (18.7, -22.4)], SUR, 72, 60)
for i in range(4): q = math.radians(45 + 90 * i); hexbolt(68.9 * math.cos(q), WF + 68.9 * math.sin(q), 2.6, F - 2.6, 0.3 + i)
# ---- tweeter: shallow waveguide, dome, guard
c = (0, F, TW)
guide = curve([(43.6, 0.4), (41, 0.9), (34, -2.2), (26, -7.4), (19.5, -12.2), (15.6, -13.6)][::-1])
lathe("-y", c, [(48.4, -0.2), (48.4, 1.4), (47.4, 2.0), (44.4, 2.0)] + [(r, guide(r)[0] + 0.2) for r in a(43.4, 15.6, 22)] + [(15.2, -14.4)], TRIM, 96, 40)
lathe("-y", c, [(16, -14.4)] + [(14.2 + 1.5 * math.cos(t), -13.9 + 1.3 * math.sin(t)) for t in a(0, math.pi, 8)] + [(12.6, -14.2)], SUR, 64, 60)
lathe("-y", c, [(12.7, -14.4)] + [(12.6 * math.cos(t), -14 + 7.6 * math.sin(t)) for t in a(0, math.pi / 2, 12)], DOME, 64, 60)
for i in range(3):                                             # three slim guard arms
    q = math.radians(90 + 120 * i); d, e = (math.cos(q), math.sin(q)), (-math.sin(q), math.cos(q)); hull([(d[0] * r + e[0] * w, F - y, TW + d[1] * r + e[1] * w) for r, y in ((22, -9.4), (20, -8.6), (4, -3.4), (4, -4.6), (21, -11)) for w in (-0.9, 0.9)], TRIM, 0.3)
lathe("-y", c, [(5.2, -5.0), (5.4, -3.9), (4.6, -3.1), (0, -2.9)], TRIM, 32)
for i in range(4): q = math.radians(45 + 90 * i); hexbolt(46.2 * math.cos(q), TW + 46.2 * math.sin(q), 1.7, F - 1.9, 0.8 + i)
# ---- front light and a small plate (no brand)
prism("-y", (66, F - 0.05, 19), rrect(9, 2.2, 1.1), 0.5, LED, 0.1)
# ---- back: reflex port, amplifier plate with fins, controls, sockets
B = D / 2
lathe("+y", (0, B, 232), [(33, 0), (33, 1.6), (31, 2.4), (28, 1.6), (24, -3), (22, -10), (21.4, -40)], TRIM, 64, 45); lathe("+y", (0, B - 40, 232), [(21.4, 0), (0, 0)], WELL, 32)
prism("+y", (0, B - 0.1, 98), rrect(156, 178, 4), 3, BLACKM, 0.6)
for i in range(11): box(-72 + i * 4.4, -70.2 + i * 4.4, B + 2.8, B + 15, 98, 180, BLACKM, 0.4, 1)
for x, z, s in ((6, 164, "LEVEL"), (34, 164, "LOW"), (62, 164, "HIGH")):
    knurl("+y", (x, B + 2.8, z), 8, 0.8, 26, 0.6, 11, TRIM); disc("+y", (x, B + 2.8, z), 6.4, 11.6, TRIM, 0.8, 32); box(x - 0.5, x + 0.5, B + 14.3, B + 14.6, z + 1, z + 6, PRINT, 0); label(s, 5, PRINT, "+y", (x, B + 3.05, z - 14), font=FONT)
    for i in range(11): q = math.radians(-135 + 27 * i + 90); box(x + 11 * math.cos(q) - 0.35, x + 11 * math.cos(q) + 0.35, B + 2.9, B + 3.05, z + 11 * math.sin(q) - 0.9, z + 11 * math.sin(q) + 0.9, PRINT, 0)
c = (12, B + 2.8, 112); s = prism("+y", c, rrect(26, 31, 3), 2.2, BLACKM, 0.4); lathe("+y", c, [(11.6, 2.1), (11.6, 3.2), (10.2, 3.2), (9.8, 2.3)], STEEL, 48); lathe("+y", c, [(10, 2.26), (0, 2.26)], WELL, 40)
for i in range(3): q = math.radians(30 + 120 * i); disc("+y", (c[0] + 5 * math.cos(q), c[1] + 2.2, c[2] + 5 * math.sin(q)), 1.4, 0.5, GOLD, 0.1, 14)
c = (50, B + 2.8, 112); lathe("+y", c, [(9.4, 0), (9.4, 2.4), (8.6, 3.2), (4.6, 3.2), (4.2, 0.6), (0, 0.6)], STEEL, 6); lathe("+y", c, [(6.8, 3.1), (6.8, 3.7), (3.6, 3.7), (3.4, 0.8), (0, 0.8)], WELL, 36)
prism("+y", (0, B + 2.8, 44), rrect(34, 26, 3), 1.6, TRIM, 0.4); prism("+y", (0, B + 4.3, 44), [(-12, -8), (12, -8), (12, 5), (8, 8.5), (-8, 8.5), (-12, 5)], 0.25, WELL, 0)
for x, z in ((-6, 41.5), (6, 41.5), (0, 47.5)): box(x - 1, x + 1, B + 4.4, B + 6.4, z - 2, z + 2, STEEL, 0.3, 1)
prism("+y", (44, B + 2.8, 44), rrect(16, 24, 2), 2.4, TRIM, 0.4); hull([(44 + x, y, 44 + z) for x in (-5.5, 5.5) for y, z in ((B + 5, -9), (B + 9.4, -9), (B + 7, 0), (B + 5.6, 9), (B + 5, 9))], TRIM, 0.4)
label("BALANCED", 4.4, PRINT, "+y", (12, B + 3.05, 91), font=FONT); label("LINE", 4.4, PRINT, "+y", (50, B + 3.05, 98), font=FONT); label("POWER", 4.4, PRINT, "+y", (44, B + 3.05, 27), font=FONT)
for x in (-73, 73):
    for z in (14, 98, 182): lathe("+y", (x, B + 2.8, z), [(2.8, 0), (2.8, 0.8), (2, 1.6), (0, 1.8)], BLACKM, 20)
finish("speaker", arg("--out"), arg("--renders"), cull=True)
