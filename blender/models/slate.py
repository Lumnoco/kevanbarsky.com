"""Digital timecode slate (KEV-553), after the Denecke TS-3 with colour sticks: white acrylic face, LED window, laminated
wooden sticks. Lies face up: x runs along the sticks, +Y is the stick edge, z is up. Units mm.
Measured from one angled photo with its perspective taken out; the board is 279 mm wide. The maker's drawing and name are left off.
The back (housing, switches, sockets, battery door) is a guess: no photo of it was found."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts")
MONO, HAND = f"{F}/ShareTechMono-Regular.ttf", f"{F}/PermanentMarker-Regular.ttf"

FACE = mat("acrylic", "dcdedb", rough=0.22, coat=0.25)
EDGE = mat("edge", "c3cfc6", rough=0.35)
CASE = mat("prism", "24262a", rough=0.55)
WOOD = mat("wood", "7d4f33", rough=0.55)
BLACK = mat("laminate", "111214", rough=0.32)
PLATE = mat("plate", "17181b", metal=0.3, rough=0.42)
STEEL = mat("steel", "c3c6ca", metal=1.0, rough=0.28)
INK = mat("ink", "15161a", rough=0.5)
PEN = mat("pen", "1d2230", rough=0.6)                          # dry-erase marker
WINDOW = mat("window", "1a0f11", rough=0.12, coat=0.6)
OFF = mat("ledoff", "3a1116", rough=0.35)
LIT = mat("led", "d60a04", rough=0.6, glow=0.8)
RUBBER = mat("rubber", "1b1c1f", rough=0.85)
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
prism("+z", (0, 0, 2.4), outline(6), TOP - 6.4, CASE, 2.2, 3)
box(-W / 2 + 6, W / 2 - 6, H - 8, H + 30, 6, TOP - 6, CASE, 1.2)          # housing carries on behind the lower stick
for x in (-W / 2 + 26, W / 2 - 26):
    for y in (24, H - 4): lathe("-z", (x, y, 3), [(8, 0), (8, 2), (7, 3), (0, 3)], RUBBER, 28)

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
pair, gap = 24.4, 49.1; cy = (y0 + y1) / 2 + 0.6
for i, ch in enumerate("10241608"):
    cx = x0 + 12.4 + (i // 2) * gap + (i % 2) * pair
    for s in "abcdefg": segment(cx, cy, s, s in SEG[ch])
    disc("+z", (cx + 11.4, cy - DH / 2 + 1.6, LZ), 1.5, 0.12, LIT if i in (1, 3, 5) else OFF, 0, 14)

# ---- sticks: hardwood with a black laminate face carrying the colour and grey chips
SX, SL, SH, ST = -146.0, 287.0, 35.0, 37.4
def stick(y, up):
    o = box(SX, SX + SL, y, y + SH, 13, ST - 1.8, WOOD, 1.1, 3)
    box(SX + 0.4, SX + SL - 0.4, y + 0.5, y + SH - 0.5, ST - 1.9, ST, BLACK, 0.35)
    lo, hi, d, sl = y + 1.0, y + SH - 1.0, 23.5, 22.6
    for i, m in enumerate(CHIPS):
        a = SX + 73 + i * d; b = a + d - 0.35
        q = [(a, lo), (b, lo), (b + sl, hi), (a + sl, hi)] if up else [(a + sl, lo), (b + sl, lo), (b, hi), (a, hi)]
        prism("+z", (0, 0, ST - 0.05), q, 0.2, m, 0)
    return o
stick(H + 0.6, True)
stick(H + 0.6 + SH + 0.7, False)
box(SX + 30, SX + SL - 0.6, H + SH + 0.4, H + SH + 1.6, 13.6, ST - 2.4, WELL, 0)      # shadow line where the sticks meet

# ---- hinge plate, with three pan-head cross screws
B = H + 0.6
prism("+z", (SX, B, ST - 0.1), [(11, 2.5), (74, 2.5), (78.5, 7), (78.5, 16), (41, 58), (37, 60), (11, 60), (8.5, 57.5), (8.5, 5)], 1.5, PLATE, 0.45, 2)
def cross(axis, c, r, turn):
    s = lathe(axis, c, [(r, 0), (r, r * 0.16), (r * 0.86, r * 0.42), (r * 0.5, r * 0.56), (0, r * 0.6)], STEEL, 32)
    f = frame(axis, c); g = lambda u, v: (u * math.cos(turn) - v * math.sin(turn), u * math.sin(turn) + v * math.cos(turn)); a, b = r * 0.54, r * 0.1
    cut(s, prism(axis, f(0, 0, r * 0.22), [g(*p) for p in ((a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b))], r, WELL, 0))
for u, v, t in ((16.5, 52.5, 0.3), (16.5, 9.5, 1.0), (70, 9.5, 0.7)): cross("+z", (SX + u, B + v, ST + 1.35), 4.1, t)
for y in (B + 9.5, B + 52): disc("-z", (SX + 16.5, y, 13.1), 4.4, 1.6, STEEL, 0.4, 24)

# ---- wear: varnish rubbed off the wood's corners, nicks in the plate
RAW = mat("rawwood", "a9805c", rough=0.7)
Zp, Yp, Xp = (0, 0, 1), (0, 1, 0), (1, 0, 0)
top = H + 0.6 + 2 * SH + 0.7
wear((SX, top, ST - 1.9), (SX + SL, top, ST - 1.9), Yp, Zp, 1.1, RAW, 3, 1.5, 26)
wear((SX, H + 2, 13), (SX, H + SH, 13), (-1, 0, 0), (0, 0, -1), 1.1, RAW, 5, 1, 10)
wear((SX + SL, H + SH + 3, ST - 1.9), (SX + SL, top - 2, ST - 1.9), Xp, Zp, 1.1, RAW, 6, 1, 8)
wear((SX + 78.5, B + 6, ST + 1.4), (SX + 78.5, B + 16, ST + 1.4), Xp, Zp, 0.45, STEEL, 7, 0.4, 5)

# ---- right side and back: power and backlight switches, sockets, battery door (guessed)
for y, m in ((40, STEEL), (58, STEEL)): lathe("+x", (W / 2 - 7, y, 15), [(5.2, 0), (5.2, 2.2), (4.4, 3), (0, 3)], m, 6); lathe("+x", (W / 2 - 4.2, y, 15), [(1.5, 0), (1.9, 5), (2.2, 8), (1.4, 9.4), (0, 9.8)], m, 18)
for y in (84, 104):
    s = lathe("+x", (W / 2 - 7, y, 15), [(7, 0), (7, 2.6), (6.2, 3.4), (4.2, 3.4), (4.2, -1), (0, -1)], STEEL, 36); disc("+x", (W / 2 - 7.8, y, 15), 1.2, 3.4, STEEL, 0.4, 14)
prism("-z", (0, 74, 2.5), rrect(112, 58, 4), 1.4, CASE, 0.5); prism("-z", (0, 97, 3.7), rrect(22, 5, 2.4), 0.5, WELL, 0)
for x in (-49, 49): cross("-z", (x, 74, 1.3), 2.8, 0.5)
finish("slate", arg("--out"), arg("--renders"), cull=True)
