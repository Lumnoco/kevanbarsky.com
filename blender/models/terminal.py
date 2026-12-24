"""Desk terminal from the early 1980s (KEV-553), after the DEC VT220 family; no logo. Cream case, curved green-phosphor tube,
low-profile keyboard on a cord. Front faces -Y, z up. Units mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
from kit import _obj
from mathutils import Matrix
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED, MONO = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf", f"{F}/ShareTechMono-Regular.ttf"
CASE = mat("body", "b8ae96", rough=0.62); SURR = mat("satin", "4b4640", rough=0.6); TUBE = mat("tube", "0b120e", rough=0.22, coat=0.45); WELL = mat("well", "0a0a0a", rough=0.85); PHOS = mat("phosphor", "4be38a", rough=0.6, glow=1.1); HOT = mat("phosphorhot", "c9ffdd", rough=0.6, glow=1.4)
KEYC = mat("keycap", "c4bba4", rough=0.55); KEYG = mat("keygrey", "7b7569", rough=0.55); PRINT = mat("print", "35322d", rough=0.8); RUB = mat("rubber", "1c1b1a", rough=0.85); STEEL = mat("steel", "b4b6b8", metal=1.0, rough=0.35); LEDM = mat("led", "ff5a3c", rough=0.5, glow=0.9)
W, H, D = 302.0, 250.0, 300.0
def R(w, h, r, y, dz=0.0): return [(x, y, dz + z) for x, z in rrect(w, h, r, 6)]
# ---- case: square front, long sloping back
head = loft([R(W - 16, H - 16, 7, 0), R(W - 5, H - 5, 11, 1.4), R(W, H, 13, 6), R(W, H, 13, 70), R(W - 4, H - 4, 13, 74), R(W - 30, H - 34, 16, 150, 4), R(W - 78, H - 92, 18, 262, 10), R(W - 88, H - 102, 16, 270, 10)], CASE, 40)
AW, AH, AZ = 252.0, 192.0, 12.0
cut(head, prism("-y", (0, 46, AZ), rrect(AW, AH, 12, 8), 90, SURR, 0))
loft([R(AW + 0.4, AH + 0.4, 12, 2.4, AZ), R(AW - 1.2, AH - 1.2, 12, 2.2, AZ), R(AW - 8, AH - 8, 13, 9, AZ), R(AW - 24, AH - 22, 16, 21, AZ), R(AW - 25, AH - 23, 16, 30, AZ)], SURR, 40, (False, False))
TW, TH = AW - 22.0, AH - 20.0
def bulge(x, z): return 24 - 9.5 * (1 - (abs(x) / (TW / 2)) ** 2.2 * 0.62 - (abs(z) / (TH / 2)) ** 2.2 * 0.38)
rim = []                                                       # points all the way along the edges: with corners only, the glass was a few big flat facets
for (a, b), (c, d) in zip(rrect(TW, TH, 18, 8), rrect(TW, TH, 18, 8)[1:] + rrect(TW, TH, 18, 8)[:1]):
    n = max(1, round(math.hypot(c - a, d - b) / 9)); rim += [(a + (c - a) * k / n, b + (d - b) * k / n) for k in range(n)]
loft([[(x * s, bulge(x * s, z * s), AZ + z * s) for x, z in rim] for s in [1 - i / 16.3 for i in range(17)]], TUBE, 70)
lines = ["kevan@desk ~ $ make ship", "", "  build ........ ok", "  tests ........ 142 passed", "  size ......... smaller", "  demo ......... works live", "", "shipped. go outside.", "", "kevan@desk ~ $ "]
FS = 13.4; AD = FS * 0.54; x0, z0 = -94.0, 58.0
for r, s in enumerate(lines):
    for c, ch in enumerate(s):
        if ch == " ": continue
        x, z = x0 + c * AD, z0 - r * 13.2; o = label(ch, FS, HOT if r == 7 else PHOS, "-y", (x, 0, AZ + z), font=MONO)
        for v in o.data.vertices: v.co.y = bulge(v.co.x, v.co.z - AZ) - 0.75
x, z = x0 + len(lines[-1]) * AD, z0 - 9 * 13.2; box(x - 3.2, x + 3.2, bulge(x, z) - 0.6, bulge(x, z) + 0.6, AZ + z - 5.6, AZ + z + 5.6, PHOS, 0)      # block cursor
CURSOR = [PARTS[-1]]; TYPED = []; cell = lambda i: (x + i * AD, bulge(x + i * AD, z) - 0.75, AZ + z)
for i, ch in enumerate("walk zoë"):                            # hidden at rest; typed one by one on the site (KEV-557). Space included as an empty cell
    if ch == " ": TYPED.append([]); continue
    o = label(ch, FS, PHOS, "-y", (x + i * AD, 0, AZ + z), font=MONO); TYPED.append([o])
    for v in o.data.vertices: v.co.y = bulge(v.co.x, v.co.z - AZ) - 0.75
CELLS = [cell(i) for i in range(len(TYPED) + 1)]
# ---- front trim: badge plate with no name, power light, brightness wheel, side and top vents
prism("-y", (-108, 1.6, -106), rrect(46, 9, 2), 2, SURR, 0.4); disc("-y", (112, 1.4, -106), 2.6, 1.8, LEDM, 0.6, 24)
for i in range(16): box(-W / 2 + 40 + i * 14, -W / 2 + 49 + i * 14, 24, 62, H / 2 - 0.4, H / 2 + 0.12, WELL, 0)
for s in (-1, 1):
    for i in range(9): box(s * W / 2 - 0.4, s * W / 2 + 0.12, 26, 62, -78 + i * 12, -73 + i * 12, WELL, 0)
# back panel: power inlet and switch, two D-sub ports, fuse, rating plate, cooling slots
def back(x, z, w, h, r, y, m, t=1.0): return prism("+y", (x, y, 10 + z), rrect(w, h, r, 4), t, m, 0.2)
BY = 270.0; back(0, -34, 190, 58, 5, BY - 0.5, SURR, 1.6); Y = BY + 1.1
back(-66, -34, 30, 23, 2, Y, WELL, 0.5); [back(-66 + a, -34 + b, 2, 5, 0.3, Y + 0.4, STEEL, 3) for a, b in ((-7, 2), (7, 2), (0, -5))]
back(-34, -34, 15, 23, 2, Y, WELL, 1.4); back(-34, -30, 11, 10, 1, Y + 1.2, CASE, 1.6)
for x, w, n in ((8, 50, 13), (62, 36, 5)):
    back(x, -34, w, 14, 2, Y, STEEL, 0.8); prism("+y", (x, Y + 0.7, -24), [(-w / 2 + 8, -4.4), (w / 2 - 8, -4.4), (w / 2 - 6, 4.4), (-w / 2 + 6, 4.4)], 2.4, STEEL, 0.4); prism("+y", (x, Y + 3, -24), [(-w / 2 + 9, -3.4), (w / 2 - 9, -3.4), (w / 2 - 7.4, 3.4), (-w / 2 + 7.4, 3.4)], 0.3, WELL, 0)
    for s in (-1, 1): lathe("+y", (x + s * (w / 2 - 3.6), Y + 0.7, -24), [(2.4, 0), (2.4, 2.4), (1.2, 2.4), (1.1, 1), (0, 1)], STEEL, 6)
for s, x in (("AC IN", -66), ("HOST", 8), ("PRINTER", 62)): label(s, 6, KEYC, "+y", (x, Y + 0.12, -9), font=MED)
for i in range(15): back(-84 + i * 12, 22, 5, 30, 2, BY - 0.4, WELL, 0.6)
M = Matrix.Translation((0, 0, 164)) @ Matrix.Rotation(math.radians(-7), 4, "X")
for o in kit.PARTS: o.data.transform(M)
CELLS = [tuple(M @ kit.Vector(c)) for c in CELLS]
loft([[(x, 130 + y, z) for x, y in rrect(w, d, r, 6)] for w, d, r, z in ((206, 190, 14, 0), (208, 192, 15, 2), (208, 192, 15, 13), (196, 180, 14, 17), (150, 140, 20, 26), (140, 130, 20, 46))], CASE, 40)
# ---- keyboard: wedge, rows of caps with real legends
KY, KW, KD = -118.0, 330.0, 138.0; h = lambda y: 13 + 15 * (y + KD / 2) / KD
hull([(x, KY + y, z) for x in (-KW / 2, KW / 2) for y, z in ((-KD / 2, 0), (KD / 2, 0), (-KD / 2 - 0.0, 11), (KD / 2, 27))], CASE, 3.5, 3)
sl = math.atan2(16, KD); cs, sn = math.cos(sl), math.sin(sl); top = lambda y: 11 + 16 * (y + KD / 2) / KD
def tilt(x, y): return Matrix.Translation((x, KY + y, top(y))) @ Matrix.Rotation(sl, 4, "X")
o = prism("+z", (0, 0, 0), rrect(KW - 26, 104, 4, 4), 0.35, WELL, 0); o.data.transform(tilt(0, -4))
U = 18.6
def cap(x, y, w, m, s=""):
    a, b = w / 2 - 0.7, U / 2 - 0.7; o = loft([[(p, q, z) for p, q in rrect(2 * a - k, 2 * b - k, 1.6, 2)] for z, k in ((0.2, 0), (2.2, 0.2), (6.6, 4.2), (7.2, 5.4))], m, 35); o.data.transform(tilt(x, y))
    if s: o = label(s, 6.4 if len(s) == 1 else 4, PRINT, "+z", (0, -2.2 if len(s) == 1 else -1.4, 7.28), font=MED); o.data.transform(tilt(x, y))
rows = [(38, [("ESC", 1.0)] + [(c, 1) for c in "1234567890-="] + [("DEL", 2.1)]), (19.4, [("TAB", 1.5)] + [(c, 1) for c in "QWERTYUIOP[]"] + [("", 1.6)]), (0.8, [("CTRL", 1.8)] + [(c, 1) for c in "ASDFGHJKL;"] + [("RETURN", 3.3)]), (-17.8, [("SHIFT", 2.3)] + [(c, 1) for c in "ZXCVBNM,./"] + [("SHIFT", 2.8)]), (-36.4, [("LOCK", 1.6), ("", 1.6), ("", 8.7), ("", 1.6), ("", 1.6)])]
for y, ks in rows:
    x = -15.1 * U / 2
    for s, w in ks: cap(x + w * U / 2, y, w * U, KEYG if len(s) != 1 and w < 8 else KEYC, s); x += w * U
tube([(118, KY + KD / 2 - 2, 9), (120, KY + KD / 2 + 14, 4), (124, 30, 3.2), (112, 60, 3.4), (100, 74, 6)], 2.8, RUB, 10, 26)
finish("terminal", arg("--out"), arg("--renders"), cull=True, groups={
    "terminal": ([o for o in PARTS if o not in CURSOR + sum(TYPED, [])], (0, 0, 0), None), "cursor": (CURSOR, CELLS[0], "terminal"),
    **{f"type-{i}": (t, CELLS[i], "terminal") for i, t in enumerate(TYPED) if t}})
