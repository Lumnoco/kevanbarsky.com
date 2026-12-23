"""Digital timecode slate (KEV-553), after the Denecke TS-3 with colour sticks: white acrylic face, LED window, laminated
wooden sticks. Lies face up: x runs along the sticks, +Y is the stick edge, z is up. Units mm.
Measured from one angled photo with its perspective taken out; the board is 279 mm wide. The maker's drawing and name are left off.
The back follows Denecke's brochure photo and a rental house's (reference/slate/web): aluminium plate, smaller black housing, log plate
under two rubber bands. Along its top edge, two toggles in tapered metal collars (power, brightness); on the hinge side a 4-pin
connector and a 1/4 inch jack; on the other side the sliding battery door that hides the set-up controls. Sizes there are +-2 mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts")
MONO, HAND = f"{F}/ShareTechMono-Regular.ttf", f"{F}/PermanentMarker-Regular.ttf"

FACE = mat("acrylic", "dcdedb", rough=0.22, coat=0.25)
EDGE = mat("edge", "c3cfc6", rough=0.35)
CASE = mat("satin", "1d1e21", rough=0.5)
ALU = mat("aluminium", "d3d6d7", metal=0.5, rough=0.5)
BAND = mat("band", "d3ae78", rough=0.7)
NYLON = mat("insert", "3f7a5c", rough=0.45)
NICKEL = mat("nickel", "cdc9c0", metal=1.0, rough=0.24)
WOOD = mat("wood", "5f3c28", rough=0.55)
BLACK = mat("laminate", "111214", rough=0.32)
PLATE = mat("plate", "17181b", metal=0.3, rough=0.42)
STEEL = mat("steel", "c3c6ca", metal=1.0, rough=0.28)
INK = mat("ink", "15161a", rough=0.5)
PEN = mat("pen", "1d2230", rough=0.6)                          # dry-erase marker
WINDOW = mat("window", "1a0f11", rough=0.12, coat=0.6)
OFF = mat("ledoff", "3a1116", rough=0.35)
LIT = mat("led", "d60a04", rough=0.6, glow=0.8)
WELL = mat("well", "060607", rough=0.8)
CHIPS = [mat(n, h, rough=0.36) for n, h in (("green", "1d7d52"), ("yellow", "e8d62a"), ("blue", "2146a6"), ("red", "c91d24"), ("chipwhite", "f2f2f1"), ("grey1", "9a9897"), ("grey2", "606266"), ("grey3", "45413e"))]

W, H, TOP = 279.0, 175.0, 33.0                                 # board width, board height, face level
X = lambda x: x - W / 2                                        # from the left edge
Y = lambda y: H - y                                            # down from the top of the white face

# ---- board: acrylic face with cut-off lower corners, over a shallow housing
def outline(g, c=17):
    x0, x1, y0, y1 = -W / 2 + g, W / 2 - g, g, H - g * 0
    return [(x1, y1), (x0, y1), (x0, y0 + c), (x0 + c * 0.86, y0), (x1 - c * 0.86, y0), (x1, y0 + c)]
prism("+z", (0, 0, TOP - 4), outline(0), 3.4, EDGE, 0.3)
prism("+z", (0, 0, TOP - 1.2), outline(0.35), 1.2, FACE, 0.5, 3)
prism("+z", (0, 0, TOP - 5.6), outline(0.2), 1.6, ALU, 0.3)                # the aluminium plate it is mounted on
box(-W / 2 + 0.2, W / 2 - 0.2, H - 1.1, H + 0.5, 13.6, TOP - 4.4, ALU, 0.4)   # bent back into a shelf under the lower stick

# ---- printed layout
def rule(x0, x1, y, t=1.15): prism("+z", (0, 0, TOP - 0.05), [(X(x0), Y(y) - t / 2), (X(x1), Y(y) - t / 2), (X(x1), Y(y) + t / 2), (X(x0), Y(y) + t / 2)], 0.15, INK, 0)
def bar(x, y0, y1, t=1.15): prism("+z", (0, 0, TOP - 0.05), [(X(x) - t / 2, Y(y1)), (X(x) + t / 2, Y(y1)), (X(x) + t / 2, Y(y0)), (X(x) - t / 2, Y(y0))], 0.15, INK, 0)
def printed(s, size, x, y): label(s, size, INK, "+z", (X(x), Y(y), TOP + 0.1), font=MONO, bold=size * 0.012)
def stack(s, x, y, size=8.4, step=6.3):
    for i, ch in enumerate(s): printed(ch, size, x, y + i * step)
rule(6, 219, 85.4); rule(228, 273, 85.4); printed("DF", 4.6, 223.5, 85.4)
rule(6, 197, 119); rule(213, 273, 119); printed("SHOW#", 4.6, 205, 119)
rule(6, 273, 152)
rule(32, 197, 171.4); rule(211, 247, 171.4); printed("DATE", 4.8, 204, 171.4)
bar(97.6, 4, 38); bar(214.6, 4, 38)
stack("ROLL", 9, 8.5); stack("SCENE", 103, 7.5); stack("TAKE", 220, 7.5)
stack("PROD", 10, 91.5); stack("DIR", 10, 125.5); stack("CAM", 10, 156.6, 7.2, 5.2)
printed("FPS", 8.4, 26, 53); printed("CAM", 8.4, 262, 46)

# ---- filled in by hand
def pen(s, size, x, y, turn=0.0): label(s, size, PEN, "+z", (X(x), Y(y), TOP + 0.12), turn, font=HAND)
pen("A7", 27, 52, 23, -0.03); pen("12B", 28, 158, 23, 0.02); pen("3", 28, 248, 22, -0.05); pen("24", 13, 26, 66, 0.04)
pen("Zo\u00eb goes on an adventure", 18.5, 141, 103, -0.008)

# ---- LED window: eight seven-segment digits, the unlit parts faintly visible
x0, x1, y0, y1 = X(50), X(246.5), Y(83), Y(44)
prism("+z", (0, 0, TOP - 0.1), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.45, WINDOW, 0.1)
SEG = {c: s for c, s in zip("0123456789", ("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg"))}
DW, DH, T, LZ = 14.6, 29.0, 2.9, TOP + 0.36
def segment(cx, cy, s, lit):
    a, b, g = DW / 2 - T / 2, DH / 2 - T / 2, 0.45                 # centre lines of the outer strokes; gap at the mitres
    line = {"a": ((-a, b), (a, b)), "g": ((-a, 0), (a, 0)), "d": ((-a, -b), (a, -b)), "f": ((-a, 0), (-a, b)), "b": ((a, 0), (a, b)), "e": ((-a, -b), (-a, 0)), "c": ((a, -b), (a, 0))}[s]
    (ax, ay), (bx, by) = line; h = T / 2 - 0.1
    pts = [(ax + g, ay), (ax + g + h, ay + h), (bx - g - h, by + h), (bx - g, by), (bx - g - h, by - h), (ax + g + h, ay - h)] if ay == by else \
          [(ax, ay + g), (ax + h, ay + g + h), (bx + h, by - g - h), (bx, by - g), (bx - h, by - g - h), (ax - h, ay + g + h)]
    lean = lambda p: (cx + p[0] + p[1] * 0.05, cy + p[1])      # the digits lean very slightly
    prism("+z", (0, 0, LZ), [lean(p) for p in pts], 0.12, LIT if lit else OFF, 0)
pair, gap = 24.4, 49.1; cy = (y0 + y1) / 2 + 0.6; n0 = len(PARTS)
for i, ch in enumerate("10241608"):
    cx = x0 + 12.4 + (i // 2) * gap + (i % 2) * pair
    for s in "abcdefg": segment(cx, cy, s, s in SEG[ch])
    disc("+z", (cx + 11.4, cy - DH / 2 + 1.6, LZ), 1.5, 0.12, LIT if i in (1, 3, 5) else OFF, 0, 14)
DIGITS = PARTS[n0:]                                            # their own part, so the site can count: src/scenes/object-motion.ts sorts the
                                                               # triangles into segments by place, so keep its layout numbers the same as these

# ---- sticks: hardwood with a black laminate face carrying the colour and grey chips
SX, SL, SH, ST = -146.0, 287.0, 35.0, 37.4
def stick(y, up):
    o = box(SX, SX + SL, y, y + SH, 13, ST - 1.8, WOOD, 1.1, 3)
    p = box(SX + 0.4, SX + SL - 0.4, y + 0.5, y + SH - 0.5, ST - 1.9, ST, BLACK, 0.35)
    if not up:                                                 # the upper stick's inner corner is cut away at the hinge so it can swing
        for q in (o, p): cut(q, prism("+z", (SX, y, 0), [(-3, -3), (8, -3), (8, 5), (2, 11), (-3, 11)], 60, WOOD, 0))
    lo, hi, d, sl = y + 1.0, y + SH - 1.0, 23.5, 22.6
    for i, m in enumerate(CHIPS):
        a = SX + 73 + i * d; b = a + d - 0.35
        q = [(a, lo), (b, lo), (b + sl, hi), (a + sl, hi)] if up else [(a + sl, lo), (b + sl, lo), (b, hi), (a, hi)]
        prism("+z", (0, 0, ST - 0.05), q, 0.2, m, 0)
    return o
stick(H + 0.6, True)
n0 = len(PARTS)
stick(H + 0.6 + SH + 0.7, False)
CLAPPER = PARTS[n0:]                                           # the upper stick swings, so it is a part of its own
box(SX + 30, SX + SL - 0.6, H + SH + 0.4, H + SH + 1.6, 13.6, ST - 2.4, WELL, 0)      # shadow line where the sticks meet

# ---- hinge plate, with three pan-head cross screws
B = H + 0.6
prism("+z", (SX, B, ST - 0.1), [(11, 2.5), (74, 2.5), (78.5, 7), (78.5, 16), (41, 58), (37, 60), (11, 60), (8.5, 57.5), (8.5, 5)], 1.5, PLATE, 0.45, 2)
def cross(axis, c, r, turn):
    s = lathe(axis, c, [(r, 0), (r, r * 0.16), (r * 0.86, r * 0.42), (r * 0.5, r * 0.56), (0, r * 0.6)], STEEL, 32)
    f = frame(axis, c); g = lambda u, v: (u * math.cos(turn) - v * math.sin(turn), u * math.sin(turn) + v * math.cos(turn)); a, b = r * 0.54, r * 0.1
    cut(s, prism(axis, f(0, 0, r * 0.22), [g(*p) for p in ((a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b))], r, WELL, 0))
for u, v, t in ((16.5, 52.5, 0.3), (16.5, 9.5, 1.0), (70, 9.5, 0.7)): cross("+z", (SX + u, B + v, ST + 1.35), 4.1, t)
HEX = lambda r: [(r * math.cos(TAU * i / 6), r * math.sin(TAU * i / 6)) for i in range(6)]
prism("-z", (SX, B, 13.1), [(11, -2.5), (74, -2.5), (78.5, -7), (78.5, -16), (41, -58), (37, -60), (11, -60), (8.5, -57.5), (8.5, -5)], 1.6, PLATE, 0.45, 2)
for u, v in ((16.5, 52.5), (16.5, 9.5), (70, 9.5)):            # lock nuts on the back, the screw ends just showing
    c = (SX + u, B + v, 11.6)
    disc("-z", c, 5.4, 0.7, STEEL, 0.2, 28); prism("-z", (c[0], c[1], 11.0), HEX(4.7), 3.6, STEEL, 0.4)
    lathe("-z", (c[0], c[1], 7.5), [(3.9, 0), (3.9, 0.7), (3.4, 1.3), (2.5, 1.3), (2.5, 0.2), (0, 0.2)], STEEL, 28); disc("-z", (c[0], c[1], 7.4), 2.1, 1.0, STEEL, 0.3, 20)

# ---- wear: varnish rubbed off the wood's corners, nicks in the plate
RAW = mat("rawwood", "a9805c", rough=0.7)
Zp, Yp, Xp = (0, 0, 1), (0, 1, 0), (1, 0, 0)
top = H + 0.6 + 2 * SH + 0.7
n0 = len(PARTS)
wear((SX, top, ST - 1.9), (SX + SL, top, ST - 1.9), Yp, Zp, 1.1, RAW, 3, 1.5, 26)
wear((SX + SL, H + SH + 3, ST - 1.9), (SX + SL, top - 2, ST - 1.9), Xp, Zp, 1.1, RAW, 6, 1, 8)
CLAPPER += PARTS[n0:]
wear((SX, H + 2, 13), (SX, H + SH, 13), (-1, 0, 0), (0, 0, -1), 1.1, RAW, 5, 1, 10)
wear((SX + 78.5, B + 6, ST + 1.4), (SX + 78.5, B + 16, ST + 1.4), Xp, Zp, 0.45, STEEL, 7, 0.4, 5)

# ---- back: black housing, inset from the plate, with the switches along its top edge
HX, HB, HT, HZ = 113.5, 2.0, 147.0, 2.2                        # half width, bottom, top, back face
ZC = (HZ + TOP - 5.6) / 2                                      # middle of its depth
CIRC = lambda r, n=36: [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n)) for i in range(n)]
case = box(-HX, HX, HB, HT, HZ, TOP - 5.5, CASE, 1.4, 3)
def lean(o, c, a):                                             # tip a part about the front-back axis through c
    for v in o.data.vertices:
        x, y = v.co.x - c[0], v.co.y - c[1]; v.co.x, v.co.y = c[0] + x * math.cos(a) + y * math.sin(a), c[1] - x * math.sin(a) + y * math.cos(a)
def toggle(x, a):                                              # small bat lever down inside a tapered metal collar
    lathe("+y", (x, HT - 0.1, ZC), [(7.9, 0), (7.9, 1.9), (7.5, 2.3), (5.95, 12.7), (5.5, 13.3), (4.9, 13.3), (4.6, 12.9), (4.6, 3), (0, 3)], NICKEL, 44)
    lathe("+y", (x, HT, ZC), [(4.0, 3), (4.0, 5.4), (3.4, 6), (0, 6)], STEEL, 28)
    c = (x, HT + 5, ZC); lean(lathe("+y", c, [(1.3, 0), (1.35, 3), (1.95, 8), (1.9, 9), (1.3, 9.9), (0, 10.2)], NICKEL, 20), c, a)
toggle(82, 0.2)                                                # power: on
toggle(-82, 0.0)                                               # brightness: centre
# clip that holds the log plate, with its cap screw
box(-8, 8, HT - 0.1, HT + 0.9, 0.3, ZC + 5, STEEL, 0.25); box(-8, 8, HT - 5, HT + 0.9, 0, 0.9, STEEL, 0.25)
cap = disc("+y", (0, HT + 0.8, ZC + 1), 2.7, 4.6, PLATE, 0.4, 28); disc("+y", (0, HT + 5.41, ZC + 1), 1.4, 0.03, WELL, 0, 6)
# cable from the stick's switch
tube(((110, H - 0.5, ZC + 5), (111, H - 10, ZC + 5), (107, HT + 14, ZC + 4), (107, HT - 1, ZC + 3)), 1.7, WELL, 10, 12)
for x in (112, 6, -92): lathe("-y", (x, H - 1.0, ZC + 4), [(3.2, 0), (3.0, 0.9), (2, 1.6), (0, 1.8)], STEEL, 24)      # screws up into the stick

# log plate and its rubber bands
log = prism("+z", (0, (HB + HT - 1) / 2, 1.0), rrect(2 * HX, HT - 1 - HB, 6), 1.2, ALU, 0.2)
cut(log, *[prism("+z", (x, HT - 9, 0), CIRC(1.7, 20), 4, ALU, 0) for x in (-HX + 8, HX - 8)])
for x in (-86, 86): box(x - 3, x + 3, HB - 0.6, HT - 0.5, 0.4, 2.3, BAND, 0.25)

# hinge side: 4-pin connector on a plate, 1/4 inch jack, one button-head screw
XY, JY = 57.4, 25.3
cut(case, prism("-x", (-HX + 11, XY, ZC), CIRC(9.2), 14, NYLON, 0))
xlr = prism("-x", (-HX + 0.1, XY, ZC), rrect(42.5, 24, 0.8, 3), 2.0, NICKEL, 0.4)
cut(xlr, prism("-x", (-HX + 3, XY, ZC), CIRC(9.2), 10, NICKEL, 0))
lathe("-x", (-HX + 11, XY, ZC), [(9.15, 11.5), (9.15, 0.2), (0, 0.2)], NYLON, 36)      # green insulator lining
for a in (45, 135, 225, 315): lathe("-x", (-HX + 11, XY + 4.6 * math.cos(math.radians(a)), ZC + 4.6 * math.sin(math.radians(a))), [(1.15, 0), (1.15, 8.6), (0.6, 9.4), (0, 9.5)], NICKEL, 14)
for d in (-15.6, 15.6):                                        # countersunk screws, flush with the plate
    c = (-HX - 1.8, XY + d, ZC); disc("-x", c, 2.9, 0.22, STEEL, 0.1, 28); t = 0.35 + d * 0.03
    for q in (t, t + math.pi / 2): prism("-x", c, [(u * math.cos(q) - v * math.sin(q), u * math.sin(q) + v * math.cos(q)) for u, v in ((-1.5, -0.3), (1.5, -0.3), (1.5, 0.3), (-1.5, 0.3))], 0.28, WELL, 0)
lathe("-x", (-HX + 0.1, JY, ZC), [(8.6, 0), (8.6, 0.8), (8.2, 1.2), (0, 1.2)], NICKEL, 44)
prism("-x", (-HX - 1.0, JY, ZC), HEX(7.6), 2.6, NICKEL, 0.5)
lathe("-x", (-HX - 3.4, JY, ZC), [(5.4, 0)] + [(5.4 - 0.35 * (i % 2), 0.4 + i * 0.45) for i in range(8)] + [(4.9, 4.1), (3.4, 4.1), (3.2, 3.8), (3.2, 0.4)], NICKEL, 36)
disc("-x", (-HX - 3.75, JY, ZC), 3.3, 0.1, WELL, 0, 24)
def button(axis, c):
    s = lathe(axis, c, [(2.9, 0), (2.7, 0.8), (1.9, 1.5), (0, 1.6)], PLATE, 28); f = frame(axis, c)
    cut(s, prism(axis, f(0, 0, 0.7), HEX(1.2), 3, WELL, 0))
button("-x", (-HX, 127, ZC))
# other side: the sliding battery door (rotary switch, run/read switch, and set button are behind it), finger lip at its top end
prism("+x", (HX - 0.1, 41.5, ZC), rrect(78, 22.4, 1.6, 3), 0.25, WELL, 0)
prism("+x", (HX, 41.5, ZC), rrect(77, 21.4, 1.4, 3), 1.1, CASE, 0.35)
prism("+x", (HX + 0.9, 76.5, ZC), rrect(3.4, 15, 1.2, 3), 2.4, CASE, 0.5)
button("+x", (HX, 127, ZC))
VIEWS = (("site", (0.0, -0.62, 0.78)), ("right", (0.9, -0.25, 0.35)), ("back", (-0.62, 0.12, -0.78)), ("back2", (0.5, 0.5, -0.75)), ("hingeside", (-1, 0.1, -0.12)), ("top", (0.15, 1, -0.45)))
finish("slate", arg("--out"), arg("--renders"), VIEWS, cull=True, groups={
    "slate": ([o for o in PARTS if o not in DIGITS + CLAPPER], (0, 0, 0), None), "digits": (DIGITS, ((x0 + x1) / 2, cy, TOP), "slate"),
    "clapper": (CLAPPER, (SX + 16.5, B + 52.5, ST), "slate")})                     # turns on the hinge plate's upper screw
