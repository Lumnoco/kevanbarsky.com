"""Raspberry Pi 5 (KEV-553), lying flat: x along the 85 mm edge, +Y is the pin-header edge, z up. Units mm; no logos or maker names.
Outline, holes and port positions and heights come from Raspberry Pi's mechanical drawing. Everything on the board is traced from a
straight-down 8400 px photo (Wikimedia Commons "Raspberry Pi 5 Board"), squared up on the four mounting holes: K(n, tx, ty) below is a
point on crop n of that picture (40 px to the mm). The official Active Cooler is fitted (its own group at the end; the rotor is a function of its own).
Port faces follow CNX Software's side photos and a Commons end-on shot."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/ShareTechMono-Regular.ttf")
# ---- finishes (colours kept muted: a real board is not a bright green)
PCB = dull(mat("pcb", "0b4a20", rough=0.42), 0.22); TRACE = dull(mat("trace", "18622f", rough=0.4), 0.25); BARE = dull(mat("barelaminate", "236b33", rough=0.45), 0.25)
EDGE = mat("boardedge", "8b9a58", rough=0.55); VIA = mat("via", "07301a", rough=0.4); SILK = mat("silk", "c2c9c0", rough=0.65)
RING = mat("ring", "b48c38", metal=0.75, rough=0.45); PAD = mat("pad", "b08a4a", metal=0.7, rough=0.42); GOLD = mat("gold", "d3c49c", metal=1.0, rough=0.32)
TIN = mat("tin", "a9aaa6", metal=0.85, rough=0.42); STEEL = mat("steel", "9e988e", metal=1.0, rough=0.28); ETHS = mat("ethsteel", "87847d", metal=1.0, rough=0.4)
LID = mat("satin", "a89f93", metal=0.9, rough=0.42); CAN = mat("can", "aeb3b7", metal=0.75, rough=0.55); FERRITE = mat("ferrite", "66645f", metal=0.35, rough=0.55)
CHIP = dull(mat("chip", "101113", rough=0.55), 0.2); ETCH = mat("etch", "4c4d50", rough=0.55); LETCH = mat("lidetch", "48433c", metal=0.3, rough=0.55)
BLACK = dull(mat("plastic", "0c0d0e", rough=0.5), 0.2); CREAM = mat("cream", "d3c6a8", rough=0.5); LATCH = mat("latch", "382a1d", rough=0.42); TAN = mat("tan", "93714a", rough=0.5)
INSERT = mat("insert", "b0935f", rough=0.45); BLUE = mat("usbblue", "1a4fa8", rough=0.36); WELL = mat("well", "08080a", rough=0.75)
LENS = mat("ledlens", "c4cdb6", rough=0.18, coat=0.3); AMBER = mat("amber", "c7961f", rough=0.3); GREEN = mat("green", "3b9a46", rough=0.3); SUB = mat("substrate", "5e4a2a", metal=0.3, rough=0.45)

B = 2.2; T = B + 1.4                                           # underside and top of the board
ORIGIN = {1: (-1, 58), 2: (28, 58), 3: (58, 58), 4: (-1, 28), 5: (28, 28), 6: (58, 28)}
def K(n, tx, ty): x0, y0 = ORIGIN[n]; return (x0 + tx / 40, y0 - ty / 40)
def R(n, tx0, ty0, tx1, ty1):
    """(x0, x1, y0, y1) of a photo rectangle."""
    a, b = K(n, tx0, ty0), K(n, tx1, ty1); return (a[0], b[0], b[1], a[1])

# ---- cheap open shapes: thousands of points saved by leaving out bottoms and bevels
BM = {}
def bm_of(m): return BM.setdefault(m, bmesh.new())
def face(m, pts): bm = bm_of(m); bm.faces.new([bm.verts.new(p) for p in pts])
def slab(m, x0, x1, y0, y1, z0, z1, sx=0.0, sy=0.0):
    """A block without its underside; sx/sy pull the top in, which reads as a soldered fillet."""
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]; b = [(x0 + sx, y0 + sy, z1), (x1 - sx, y0 + sy, z1), (x1 - sx, y1 - sy, z1), (x0 + sx, y1 - sy, z1)]
    face(m, b)
    for i in range(4): face(m, (a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
def flat(m, pts, z): face(m, [(x, y, z) for x, y in pts])
def rect(m, x0, x1, y0, y1, z): flat(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z)
def ngon(m, x, y, r, z, n=6): flat(m, [(x + r * math.cos(TAU * i / n), y + r * math.sin(TAU * i / n)) for i in range(n)], z)
rnd = random.Random(7)

# ---- overlap test: every part on the board gives its footprint (with legs and solder), and no two parts may come within GAP of each other
FP = {}; GAP = 0.15
def foot(name, x0, x1, y0, y1): FP.setdefault(name, []).append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
def apart(a, b):
    """Distance between two convex outlines, 0 if they overlap."""
    def split(P, Q):
        for i in range(len(P)):
            ex, ey = P[(i + 1) % len(P)][0] - P[i][0], P[(i + 1) % len(P)][1] - P[i][1]; u = [x * -ey + y * ex for x, y in P]; v = [x * -ey + y * ex for x, y in Q]
            if max(u) < min(v) or max(v) < min(u): return True
        return False
    if not (split(a, b) or split(b, a)): return 0.0
    def seg(p, q, r):
        dx, dy = r[0] - q[0], r[1] - q[1]; t = max(0, min(1, ((p[0] - q[0]) * dx + (p[1] - q[1]) * dy) / (dx * dx + dy * dy or 1))); return math.hypot(p[0] - q[0] - t * dx, p[1] - q[1] - t * dy)
    return min(seg(p, Q[i], Q[(i + 1) % len(Q)]) for P, Q in ((a, b), (b, a)) for p in P for i in range(len(Q)))
def overlaps():
    names = list(FP); boxes = {n: (min(x for p in FP[n] for x, y in p), max(x for p in FP[n] for x, y in p), min(y for p in FP[n] for x, y in p), max(y for p in FP[n] for x, y in p)) for n in names}; out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B_ = boxes[a], boxes[b]
            if A[0] > B_[1] + GAP or B_[0] > A[1] + GAP or A[2] > B_[3] + GAP or B_[2] > A[3] + GAP: continue
            d = min(apart(p, q) for p in FP[a] for q in FP[b])
            if d < GAP - 1e-6: out.append((a, b, round(d, 2)))
    return out

# ---- the board
board = prism("+z", (0, 0, B), [(42.5 + x, 28 + y) for x, y in rrect(85, 56, 3, 7)], 1.4, PCB, 0.1, 1)
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]; PLAIN = [(61.5, 46.6), (3.5, 9.5)]
cut(board, *[disc("+z", (x, y, 0), r, 8, PCB, 0, 28) for (x, y), r in [(h, 1.35) for h in HOLES] + [(h, 1.5) for h in PLAIN]])
board.data.materials.append(EDGE)                              # the sawn edge and the hole walls show the laminate
for p in board.data.polygons:
    if abs(p.normal.z) < 0.5: p.material_index = 1
for x, y in HOLES:
    lathe("+z", (x, y, T), [(2.7, 0), (2.65, 0.06), (1.45, 0.06), (1.33, -0.25)], RING, 32); lathe("-z", (x, y, B), [(2.7, 0), (2.65, 0.05), (1.45, 0.05), (1.33, -0.25)], RING, 24)
for x, y in PLAIN: lathe("+z", (x, y, T), [(1.85, 0.0), (1.75, 0.055), (1.5, 0.055), (1.49, -0.2)], TRACE, 24)

# ---- under the mask: traces, ground areas, vias
def poly(n, *p): return [K(n, p[i], p[i + 1]) for i in range(0, len(p), 2)]
for pts in (poly(1, 92, 596, 274, 446, 274, 596), poly(1, 92, 652, 274, 652, 274, 806), poly(1, 72, 335, 190, 335, 190, 398, 72, 398)): flat(BARE, pts, T + 0.025)       # the aerial's copper-free windows
TR = []; LANDS = []                                            # every single trace, and every via a trace may end in
def via(x, y, r=0.17):
    if any(math.hypot(x - a, y - b) < 3.0 for a, b in HOLES): return
    for row in TR:                                             # never drop a via on top of somebody else's trace
        for p, q in zip(row, row[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]; t = max(0, min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy or 1)))
            if math.hypot(x - p[0] - t * dx, y - p[1] - t * dy) < r + 0.14: return
    ngon(VIA, x, y, r, T + 0.075)
def route(path, lanes, w=0.14):
    """Parallel traces `lanes` mm to the side of one path. The path turns only by 45 degrees."""
    P = [Vector(p) for p in path]
    for o in lanes:
        row = []
        for i, q in enumerate(P):
            ds = [d.normalized() for d in ((q - P[i - 1]) if i else None, (P[i + 1] - q) if i < len(P) - 1 else None) if d]
            ns = [Vector((-d.y, d.x)) for d in ds]; n = (ns[0] + ns[-1]).normalized(); row.append(q + n * (o / n.dot(ns[0])))
        L, Rr = [], []
        for i, q in enumerate(row):
            ds = [d.normalized() for d in ((q - row[i - 1]) if i else None, (row[i + 1] - q) if i < len(row) - 1 else None) if d]
            ns = [Vector((-d.y, d.x)) for d in ds]; n = (ns[0] + ns[-1]).normalized(); h = w / 2 / n.dot(ns[0]); L.append(q + n * h); Rr.append(q - n * h)
        for i in range(len(row) - 1): flat(TRACE, [Rr[i], Rr[i + 1], L[i + 1], L[i]], T + 0.05)
        TR.append([(v.x, v.y) for v in row])
def pairs(n, pitch=0.66): return [(k - (n - 1) / 2) * pitch + s for k in range(n) for s in (-0.13, 0.13)]     # matched pairs, wider gaps between them
def even(n, pitch=0.34): return [(k - (n - 1) / 2) * pitch for k in range(n)]
# memory to processor, the nested bundle each side of the two packages
route([(25.9, 43.4), (24.6, 43.4), (22.9, 41.7), (22.9, 32.0), (24.2, 30.7), (25.2, 30.7)], even(8))
route([(40.3, 43.4), (41.6, 43.4), (43.2, 41.8), (43.2, 32.0), (41.9, 30.7), (41.2, 30.7)], even(6))
# processor to the I/O chip: six lanes at 45 degrees, each with its pair of series capacitors
for c, x1 in ((-14.3, 52.9), (-15.8, 52.9), (-17.4, 52.9), (-20.0, 52.9)):
    route([(41.4, 42.6 + c), (42.6, 42.6 + c), (51.4, 51.4 + c), (x1, 51.4 + c)], (-0.34, 0.34))
route([(41.4, 20.3), (42.6, 20.3), (52.6, 30.3)], (-0.34, 0.34)); route([(41.4, 18.1), (42.6, 18.1), (54.6, 30.1)], (-0.34, 0.34))
# I/O chip to the two camera/display sockets
route([(55.5, 30.0), (55.5, 29.5), (51.8, 25.8), (51.8, 16.0), (50.6, 14.8)], pairs(2, 0.56), 0.13)
route([(57.7, 30.0), (57.7, 17.3), (56.4, 16.0)], pairs(2, 0.56), 0.13)
# pin header down to the I/O chip
route([(50.0, 50.6), (50.0, 48.0), (54.0, 44.0), (54.0, 41.2)], even(6))
# flat-cable (PCIe) socket to the processor
route([(4.2, 27.5), (19.0, 27.5), (21.0, 25.5), (25.0, 25.5)], pairs(3))
# processor to the two video sockets
route([(28.2, 15.3), (28.2, 11.2), (26.2, 9.2), (26.2, 7.2)], pairs(4, 0.58), 0.13)
route([(36.9, 15.3), (36.9, 11.6), (39.2, 9.3), (39.2, 7.2)], pairs(4, 0.58), 0.13)
# I/O chip to the network chip, and on to the jack
route([(63.0, 25.0), (61.5, 26.5), (61.5, 30.0)], pairs(3, 0.58), 0.13)
route([(65.3, 22.8), (67.9, 20.2), (67.9, 18.3)], pairs(4, 0.58), 0.13)
# I/O chip to the two USB stacks
route([(64.4, 30.6), (67.0, 30.6), (68.0, 31.6), (70.6, 31.6)], (-0.34, 0.34))
route([(64.4, 40.35), (70.6, 40.35)], pairs(2, 0.56), 0.13)
def vias(n, tx0, ty0, tx1, ty1, count):                        # clusters where the photo has them, on a loose grid
    x0, x1, y0, y1 = R(n, tx0, ty0, tx1, ty1)
    for _ in range(count): via(round(rnd.uniform(x0, x1) / 0.55) * 0.55, round(rnd.uniform(y0, y1) / 0.55) * 0.55, rnd.choice((0.13, 0.15, 0.18)))
for a in ((1, 60, 340, 310, 450, 16), (1, 60, 700, 300, 900, 14), (1, 760, 850, 900, 1000, 6), (2, 840, 420, 960, 520, 6), (2, 620, 940, 740, 1100, 6), (4, 740, 100, 800, 260, 18), (4, 820, 330, 1020, 700, 34),
          (4, 200, 560, 780, 620, 16), (4, 340, 780, 690, 810, 10), (5, 560, 640, 760, 760, 10), (6, 40, 420, 200, 520, 14), (6, 300, 940, 560, 1000, 6), (3, 0, 450, 270, 640, 8), (3, 290, 720, 500, 1000, 8)): vias(*a)
for k in range(24):                                            # the stitching along the left edge
    via(0.55, 38.6 + k * 0.6, 0.12)
    if k % 2: via(1.4, 38.9 + k * 0.6, 0.12)

# ---- white printing
def silk(s, size, n, tx, ty, turn=0.0): x, y = K(n, tx, ty); label(s, size, SILK, "+z", (x, y, T + 0.1), turn, res=1, font=FONT, bold=0.012)
def line(pts, w=0.13):
    for a, b in zip(pts, pts[1:]):
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized() * (w / 2); e = Vector((-d.y, d.x)); A, C = Vector(a) - d, Vector(b) + d
        flat(SILK, [A - e, C - e, C + e, A + e], T + 0.1)
def frame_line(n, tx0, ty0, tx1, ty1, w=0.13): line(poly(n, tx0, ty0, tx1, ty0, tx1, ty1, tx0, ty1, tx0, ty0), w)
line(poly(2, -110, 515, 512, 515, 512, 985, -110, 985, -110, 515))                  # memory outline
frame_line(2, 560, 532, 1178, 605); line(poly(2, 770, 532, 770, 320)); silk("HAT+ GPIO INTERFACE", 1.55, 2, 869, 570)
frame_line(2, 668, 655, 850, 918); silk("MEMORY", 1.4, 2, 630, 786, -math.pi / 2)
for i, s in enumerate(("8G", "4G", "2G", "1G")): silk(s, 1.45, 2, 800, 697 + i * 60)
line(poly(2, 1278, 655, 972, 655, 972, 1165, 1262, 1165)); line(poly(3, 40, 1160, 270, 1160, 270, 890))
line(poly(1, 1110, 985, 1060, 985, 1060, 515)); line(poly(5, 555, 540, 555, 555, -110, 555))
silk("Made in the UK", 1.3, 1, 790, 690, -math.pi / 2); silk("J8", 1.15, 1, 278, 322); silk("PCIe", 1.25, 1, 275, 1100, -math.pi / 2)
silk("J20", 1.2, 4, 212, 207); silk("PSW", 1.15, 4, 76, 190, -math.pi / 2); silk("STAT", 1.2, 4, 80, 732, -math.pi / 2); silk("PWR", 1.2, 4, 308, 757, -math.pi / 2); silk("J1", 1.2, 4, 256, 852)
silk("BAT", 1.2, 4, 788, 768, -math.pi / 2); silk("J5", 1.1, 4, 872, 818); silk("J2", 1.1, 4, 958, 797, -math.pi / 2); silk("HDMI0", 1.3, 4, 1075, 778); silk("J6", 1.1, 4, 1237, 780)
silk("J13", 1.1, 5, 312, 806); silk("HDMI1", 1.3, 5, 447, 782); silk("UART", 1.3, 5, 178, 1070); silk("J6", 1.1, 5, 98, 830, -math.pi / 2); silk("VID", 1.2, 5, 660, 852, -math.pi / 2); silk("J7", 1.0, 5, 610, 990, -math.pi / 2)
silk("CAM/DISP 1", 1.3, 5, 728, 535, -math.pi / 2); silk("CAM/DISP 0", 1.3, 5, 978, 535, -math.pi / 2); silk("J4", 1.1, 5, 955, 1070, -math.pi / 2); silk("J3", 1.1, 5, 1200, 1070, -math.pi / 2)
silk("J14", 1.1, 6, 32, 575, -math.pi / 2); silk("PoE", 1.2, 6, 143, 594); silk("J10", 1.15, 6, 550, 1055); silk("ETHERNET", 1.3, 6, 832, 1055)
silk("FAN", 1.3, 3, 245, 370, -math.pi / 2); silk("J17", 1.0, 3, 445, 430, -math.pi / 2)
frame_line(4, 706, 1008, 912, 1100); frame_line(5, 636, 892, 724, 1100); frame_line(6, 36, 600, 252, 838)
line(poly(6, 335, 385, 362, 385)); line(poly(6, 335, 385, 335, 1027, 590, 1027)); line(poly(6, 700, 1027, 1045, 1027))
line(poly(3, 295, 690, 295, 702, 465, 702, 465, 690))
ngon(SILK, *K(6, 161, 488), 0.22, T + 0.11, 10); ngon(SILK, *K(2, 1028, 343), 0.2, T + 0.11, 8)

# ---- round test pads and through pads
def thpad(x, y, square=False):
    foot(f"through pad {x:.1f},{y:.1f}", x - 0.75, x + 0.75, y - 0.75, y + 0.75)
    if square: rect(PAD, x - 0.72, x + 0.72, y - 0.72, y + 0.72, T + 0.1)
    else: ngon(PAD, x, y, 0.75, T + 0.1, 14)
    ngon(WELL, x, y, 0.42, T + 0.13, 12)
thpad(*K(4, 757, 1053), True); thpad(*K(4, 860, 1053)); thpad(*K(5, 680, 943), True); thpad(*K(5, 680, 1043))
ngon(TIN, *K(6, 648, 1025), 0.55, T + 0.12, 12)
for n, tx, ty in ((1, 247, 373), (2, 828, 433), (2, 703, 1022), (4, 742, 162), (4, 957, 545), (5, 1188, 912), (6, 232, 1075), (1, 290, 445)): ngon(PAD, *K(n, tx, ty), 0.24, T + 0.1, 10); ngon(WELL, *K(n, tx, ty), 0.1, T + 0.13, 6)
for n, tx, ty in ((4, 832, 726), (4, 897, 726), (4, 832, 765), (4, 897, 765)): ngon(TIN, *K(n, tx, ty), 0.3, T + 0.1, 8)

# ---- tiny parts, one by one where the photo has them
def chipc(x, y, l, w, h, m, along="x"):
    """A chip capacitor or resistor: coloured middle, a soldered fillet at each end."""
    e = l * 0.24
    def S(mm, u0, u1, hw, z, s=0.0):
        if along == "x": slab(mm, x + u0, x + u1, y - hw, y + hw, T, z, s, s)
        else: slab(mm, x - hw, x + hw, y + u0, y + u1, T, z, s, s)
    foot(f"chip {x:.2f},{y:.2f}", *((x - l / 2, x + l / 2, y - w / 2, y + w / 2) if along == "x" else (x - w / 2, x + w / 2, y - l / 2, y + l / 2)))
    rect(PAD if m is None else TIN, *((x - l / 2 - 0.07, x + l / 2 + 0.07, y - w / 2 - 0.03, y + w / 2 + 0.03) if along == "x" else (x - w / 2 - 0.03, x + w / 2 + 0.03, y - l / 2 - 0.07, y + l / 2 + 0.07)), T + 0.1)
    if m is None: return
    S(m, -l / 2 + e, l / 2 - e, w / 2 - 0.02, T + h); S(TIN, -l / 2, -l / 2 + e, w / 2, T + h + 0.02, 0.05); S(TIN, l / 2 - e, l / 2, w / 2, T + h + 0.02, 0.05)
def C(n, tx0, ty0, tx1, ty1, m=TAN, h=None):
    """A chip part from its photo rectangle; lies along its longer side."""
    x0, x1, y0, y1 = R(n, tx0, ty0, tx1, ty1); dx, dy = x1 - x0, y1 - y0; l, w = max(dx, dy), min(dx, dy)
    l *= 0.9; w *= 0.85                                       # the photo rectangle takes in the solder round the part
    chipc((x0 + x1) / 2, (y0 + y1) / 2, l, w, h or min(0.75, w * 0.6), m, "x" if dx >= dy else "y")
# power section
for a in ((228, 307, 297, 345), (668, 307, 745, 346), (466, 190, 505, 262)): C(4, *a, h=0.9)
for a in ((342, 330, 390, 365), (423, 330, 467, 365), (500, 330, 547, 365), (583, 330, 630, 365), (320, 420, 346, 470), (318, 495, 346, 545), (218, 452, 266, 478), (218, 488, 262, 513), (630, 422, 657, 470), (628, 497, 656, 545),
          (708, 453, 756, 479), (708, 486, 756, 511), (380, 638, 427, 670), (458, 638, 506, 670), (535, 638, 585, 670), (276, 634, 303, 690), (312, 634, 339, 690), (265, 585, 318, 617), (410, 722, 437, 766),
          (445, 722, 473, 766), (548, 722, 576, 766), (628, 620, 655, 680), (678, 600, 703, 650), (772, 632, 836, 660)): C(4, *a)
for a in ((334, 305, 358, 325), (372, 305, 396, 325), (418, 305, 440, 325), (456, 305, 480, 325), (532, 305, 556, 325), (616, 305, 640, 325), (715, 650, 732, 668), (858, 282, 893, 298), (145, 198, 166, 228),
          (1074, 570, 1092, 594), (800, 578, 830, 594), (800, 603, 830, 620), (967, 8, 997, 26)): C(4, *a, m=CHIP, h=0.3)
# round the radio and memory
C(1, 573, 882, 672, 930, h=0.9); C(1, 834, 482, 856, 540); C(1, 140, 350, 182, 388, m=CHIP)
for a in ((796, 392, 812, 418), (838, 392, 854, 418), (838, 560, 854, 584), (868, 560, 884, 584), (898, 560, 914, 584), (60, 592, 72, 624), (152, 592, 166, 624), (60, 645, 72, 676), (152, 645, 166, 676),
          (204, 392, 222, 410), (936, 1066, 960, 1076), (966, 1092, 990, 1106), (968, 1120, 994, 1132), (968, 1146, 994, 1158)): C(1, *a, m=CHIP, h=0.28)
# series capacitors in pairs, each on its own trace of a diagonal lane (photo positions)
def pair(x, y, ang):
    a = math.radians(ang); c, s = math.cos(a), math.sin(a)
    for k in (-0.34, 0.34):
        ox, oy = x - s * k, y + c * k
        for u0, u1, m, z in ((-0.42, -0.2, TIN, 0.3), (-0.2, 0.2, CHIP, 0.27), (0.2, 0.42, TIN, 0.3)):
            q = [(ox + c * u - s * v, oy + s * u + c * v) for u, v in ((u0, -0.2), (u1, -0.2), (u1, 0.2), (u0, 0.2))]
            FP.setdefault(f"pair {x},{y},{k}", []).append(q)
            flat(m, q, T + z)
            for i in range(4): face(m, [(*q[i], T), (*q[(i + 1) % 4], T), (*q[(i + 1) % 4], T + z), (*q[i], T + z)])
for p in ((47.3, 33.0), (43.1, 27.3), (44.75, 27.35), (47.6, 30.2), (48.6, 28.6), (46.0, 23.7), (48.2, 25.9), (50.9, 26.4)): pair(*p, 45)
pair(65.9, 30.6, 0)
for a in ((590, 472, 622, 492), (643, 444, 662, 470), (505, 576, 520, 594), (524, 576, 540, 594), (527, 604, 542, 636), (560, 745, 575, 775), (600, 745, 615, 775), (185, 746, 200, 772), (212, 746, 228, 772),
          (1212, 390, 1240, 404), (560, 800, 588, 812), (690, 816, 718, 870)): C(5, *a, m=CHIP, h=0.3)
for a in ((78, 292, 108, 305), (262, 348, 282, 372), (205, 392, 220, 415)): C(6, *a, h=0.35)
for a in ((318, 738, 345, 752), (320, 768, 348, 782), (378, 778, 405, 795), (322, 828, 348, 842), (322, 888, 355, 904), (322, 920, 355, 935)): C(3, *a, m=CHIP, h=0.28)
for a in ((1005, 352, 1025, 380), (1008, 420, 1035, 440), (1090, 460, 1108, 478), (1138, 460, 1160, 478)): C(2, *a, m=CHIP, h=0.3)
for i in range(4):                                             # memory-size straps: only the 4G one is fitted
    ty = 692 + i * 60
    if i == 1: C(2, 692, 737, 750, 763, m=CHIP, h=0.4)
    else:
        for tx in (700, 740): x, y = K(2, tx, ty); foot(f"strap {i} {tx}", x - 0.28, x + 0.28, y - 0.25, y + 0.25); slab(TIN, x - 0.28, x + 0.28, y - 0.25, y + 0.25, T, T + 0.14, 0.1, 0.1)

# ---- black packages
def package(x0, x1, y0, y1, h, dot=True, legs=(0.0, 0.0)):
    foot(f"package {x0:.2f},{y0:.2f}", x0 - legs[0], x1 + legs[0], y0 - legs[1], y1 + legs[1])
    box(x0, x1, y0, y1, T + 0.05, T + h, CHIP, 0.09, 1)
    if dot: ngon(ETCH, x0 + 0.55, y1 - 0.55, 0.2, T + h + 0.03, 10)
def marks(words, size, x, y, z, m=ETCH, align="CENTER", turn=0.0):
    for i, s in enumerate(words): label(s, size, m, "+z", (x + math.sin(turn) * i * size * 1.2, y - math.cos(turn) * i * size * 1.2, z + 0.03), turn, res=1, align=align, font=FONT)
for a in ((212, 388, 298, 445), (212, 520, 298, 578), (680, 385, 762, 445), (677, 518, 758, 580), (347, 688, 395, 773), (483, 688, 530, 773), (587, 688, 637, 773), (662, 683, 737, 765), (870, 315, 908, 377)):
    x0, x1, y0, y1 = R(4, *a); package(x0, x1, y0, y1, 0.75, False, (0, 0.06))
    for k in (0.25, 0.75):                                     # their soldered feet
        for yy in (y0, y1): x = x0 + (x1 - x0) * k; slab(TIN, x - 0.2, x + 0.2, yy - 0.06, yy + 0.06, T, T + 0.18, 0.06, 0.06)
x0, x1, y0, y1 = R(4, 368, 375, 607, 618); package(x0, x1, y0, y1, 0.85); marks(("7Q4 0915", "2418 AG"), 0.95, (x0 + x1) / 2, (y0 + y1) / 2, T + 0.85)
for k in range(10):                                            # its pads just showing round the edge
    u = x0 + 0.45 + k * (x1 - x0 - 0.9) / 9
    for yy in (y0 - 0.06, y1 + 0.06): rect(TIN, u - 0.11, u + 0.11, yy - 0.1, yy + 0.1, T + 0.04)
def soic(n, tx0, ty0, tx1, ty1, k, sides, h=0.8, words=()):
    """A small package with gull-wing legs on two sides ("x": legs stick out along x)."""
    x0, x1, y0, y1 = R(n, tx0, ty0, tx1, ty1); package(x0, x1, y0, y1, h, True, (0.55, 0) if sides == "x" else (0, 0.5))
    for i in range(k):
        t = (i + 0.5) / k
        for s in (0, 1):
            if sides == "x": y = y0 + (y1 - y0) * t; e, d = (x1, 1) if s else (x0, -1); slab(TIN, *sorted((e, e + d * 0.55)), y - 0.14, y + 0.14, T, T + 0.22, 0.05, 0.03)
            else: x = x0 + (x1 - x0) * t; e, d = (y1, 1) if s else (y0, -1); slab(TIN, x - 0.14, x + 0.14, *sorted((e, e + d * 0.5)), T, T + 0.22, 0.03, 0.05)
    if words: marks(words, 0.62, (x0 + x1) / 2, (y0 + y1) / 2, T + h, turn=-math.pi / 2)
soic(5, 558, 585, 640, 715, 4, "y", 0.8, ("1R333",)); soic(2, 1092, 327, 1158, 442, 3, "x", 1.0); soic(6, 210, 446, 312, 490, 5, "y", 0.7)
C(5, 590, 500, 628, 522, m=CHIP, h=0.55)
# Ethernet chip, set at 45 degrees
def diamond(x, y, a, z0, z1, m, bevel): d = a / math.sqrt(2); return prism("+z", (x, y, z0), [(0, -d), (d, 0), (0, d), (-d, 0)], z1 - z0, m, bevel, 1)
cx, cy = K(6, 235, 168); FP["ethernet chip"] = [[(cx + u, cy + v) for u, v in ((0, -4.2), (4.2, 0), (0, 4.2), (-4.2, 0))]]; diamond(cx, cy, 5.9, T + 0.05, T + 0.9, CHIP, 0.1)
s2 = 1 / math.sqrt(2)
for side in range(4):
    a = math.radians(45 + 90 * side); nx, ny = math.cos(a), math.sin(a); tx, ty = -ny, nx
    for k in range(12):
        u = (k - 5.5) * 0.4
        q = [(cx + nx * d + tx * (u + v), cy + ny * d + ty * (u + v)) for d, v in ((2.93, -0.1), (3.45, -0.1), (3.45, 0.1), (2.93, 0.1))]
        flat(TIN, q, T + 0.16)
for i, s in enumerate(("7T2 P21", "TA2302", "002-38 1")): label(s, 0.7, ETCH, "+z", (cx + (0.55 - i * 0.55) * 1.0, cy + (0.55 - i * 0.55) * 1.0, T + 0.93), math.pi / 4, res=1, font=FONT)
ngon(ETCH, cx - 2.9, cy, 0.25, T + 0.93, 10)
x0, x1, y0, y1 = R(6, 80, 325, 180, 465); foot("crystal", x0, x1, y0, y1)      # a gilt-rimmed tin lid
slab(GOLD, x0, x1, y0, y1, T, T + 0.55); box(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, T + 0.5, T + 0.85, TIN, 0.2, 1); marks(("26.00",), 0.6, (x0 + x1) / 2, (y0 + y1) / 2, T + 0.85, LETCH, turn=-math.pi / 2)
# power inductors: grey ferrite between two tin ends
for tx in (262, 360, 527, 628):
    x0, x1, y0, y1 = R(4, tx, 172, tx + 82, 290); foot(f"inductor {tx}", x0, x1, y0, y1)
    box(x0, x1, y0 + 0.45, y1 - 0.45, T, T + 1.25, FERRITE, 0.15, 1)
    for a, b in ((y0, y0 + 0.55), (y1 - 0.55, y1)): box(x0 + 0.02, x1 - 0.02, a, b, T, T + 1.2, TIN, 0.14, 1)

# ---- the radio can, its soldered tabs round the foot
x0, x1, y0, y1 = R(1, 318, 336, 748, 860); foot("radio", x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2)
box(x0, x1, y0, y1, T + 0.22, T + 1.7, CAN, 0.22, 2); slab(TIN, x0 + 0.12, x1 - 0.12, y0 + 0.12, y1 - 0.12, T, T + 0.3)
for k in range(9):
    u = x0 + 0.6 + k * (x1 - x0 - 1.2) / 8
    for yy in (y0 - 0.02, y1 + 0.02): slab(PAD if k % 2 else TIN, u - 0.3, u + 0.3, yy - 0.18, yy + 0.18, T, T + 0.2, 0.06, 0.06)
for k in range(11):
    v = y0 + 0.6 + k * (y1 - y0 - 1.2) / 10
    for xx in (x0 - 0.02, x1 + 0.02): slab(PAD if k % 2 else TIN, xx - 0.18, xx + 0.18, v - 0.3, v + 0.3, T, T + 0.2, 0.06, 0.06)

# ---- memory
x0, x1, y0, y1 = R(2, -97, 533, 505, 940); package(x0, x1, y0, y1, 1.05, False); slab(SUB, x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, T + 0.02, T + 0.2)
ngon(ETCH, x1 - 0.95, y1 - 0.85, 0.3, T + 1.08, 12)
marks(("334  SGC", "7U 8E3D", "4A8MGCL", "9139R"), 1.15, (x0 + x1) / 2 - 0.3, (y0 + y1) / 2 - 1.75, T + 1.05, turn=math.pi)          # printed upside down, as on the board
for i in range(9):                                             # the little square dot code
    for j in range(9):
        if rnd.random() < 0.45: x, y = x0 + 3.0 + i * 0.2, y0 + 1.1 + j * 0.2; rect(ETCH, x, x + 0.17, y, y + 0.17, T + 1.08)

# ---- I/O chip
x0, x1, y0, y1 = R(2, 983, 655, 1470, 1142); package(x0, x1, y0, y1, 1.1, False); slab(SUB, x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, T + 0.02, T + 0.2)
ngon(ETCH, x0 + 0.8, y1 - 0.75, 0.28, T + 1.13, 12)
marks(("C0      23/29", "P1HG51.00"), 1.15, x0 + 0.65, y0 + 3.4, T + 1.1, align="LEFT")

# ---- processor: thin package substrate, a stepped metal lid with a corner dot
x0, x1, y0, y1 = 24.75, 41.6, 14.9, 31.75; foot("processor", x0, x1, y0, y1)
box(x0, x1, y0, y1, T + 0.12, T + 0.75, SUB, 0.06, 1); slab(TIN, x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, T, T + 0.14)
lx0, lx1, ly0, ly1 = x0 + 0.22, x1 - 0.22, y0 + 0.28, y1 - 0.18
box(lx0, lx1, ly0, ly1, T + 0.7, T + 1.75, LID, 0.22, 2)
hull([(x, y, z) for x in (lx0, lx1) for y, z in ((17.55, T + 1.7), (18.25, T + 2.25), (28.75, T + 2.25), (29.45, T + 1.7))], LID, 0.12, 1)
ngon(WELL, 25.95, 30.75, 0.45, T + 1.78, 16)
marks(("7ZK2 0B1T", "TN2333 P31", "192-17 T3"), 1.15, 27.2, 25.4, T + 2.25, LETCH, "LEFT")

# ---- the tall ribbed capacitor by the fan socket
x0, x1, y0, y1 = 65.45, 69.55, 41.7, 48.2; foot("tall capacitor", x0, x1, y0 - 0.55, y1 + 0.45)
box(x0, x1, y0, y1, T + 0.15, T + 2.1, CHIP, 0.25, 2)
for a, b in ((y0 - 0.55, y0 + 0.1), (y1 - 0.1, y1 + 0.45)): slab(TIN, x0 + 0.8, x1 - 0.8, a, b, T, T + 0.45, 0.12, 0.1)
marks(("100",), 1.7, 67.0, 45.0, T + 2.1, turn=math.pi / 2); marks(("394PF",), 0.95, 68.4, 44.7, T + 2.1, turn=math.pi / 2)

# ---- header pins: square posts with a chamfered tip
def pin(x, y, z1, z0=T + 2.4, w=0.32):
    a = [(x - w, y - w), (x + w, y - w), (x + w, y + w), (x - w, y + w)]; b = [(x - w * 0.45, y - w * 0.45), (x + w * 0.45, y - w * 0.45), (x + w * 0.45, y + w * 0.45), (x - w * 0.45, y + w * 0.45)]
    for i in range(4):
        j = (i + 1) % 4; face(GOLD, ((*a[i], z0), (*a[j], z0), (*a[j], z1 - 0.45), (*a[i], z1 - 0.45))); face(GOLD, ((*a[i], z1 - 0.45), (*a[j], z1 - 0.45), (*b[j], z1), (*b[i], z1)))
    flat(GOLD, b, z1)
def shoe(x, y, w, d, z0, z1, c, m=BLACK): prism("+z", (x, y, z0), [(-w / 2 + c, -d / 2), (w / 2 - c, -d / 2), (w / 2, -d / 2 + c), (w / 2, d / 2 - c), (w / 2 - c, d / 2), (-w / 2 + c, d / 2), (-w / 2, d / 2 - c), (-w / 2, -d / 2 + c)], z1 - z0, m, 0.12, 1)
foot("header", 7.13, 57.83, 50.02, 54.98); foot("poe", 59.02, 64.22, 7.5, 12.7)
for i in range(10): shoe(9.64 + i * 5.08, 52.5, 5.02, 4.95, T, T + 2.5, 0.55)
for i in range(20):
    for j in (0, 1):
        x, y = 8.37 + i * 2.54, 51.23 + j * 2.54; pin(x, y, T + 8.5)
        lathe("-z", (x, y, B), [(0.75, 0), (0.55, 0.5), (0.32, 1.5), (0, 1.6)], TIN, 7)
# PoE pins
shoe(61.62, 10.1, 5.2, 5.2, T, T + 2.5, 0.4)
for i in (-1.27, 1.27):
    for j in (-1.27, 1.27): pin(61.6 + i, 10.1 + j, T + 8.5)

# ---- white wire sockets (fan, battery, serial)
def jst(x0, x1, y0, y1, n, along, h):
    o = box(x0, x1, y0, y1, T + 0.15, T + h, CREAM, 0.12, 1); g = 0.5
    foot(f"socket {x0:.1f},{y0:.1f}", x0 - (0.25 if along == "x" else 0), x1 + (0.25 if along == "x" else 0.75), y0 - (0 if along == "x" else 0.35), y1 + (0.75 if along == "x" else 0.35))
    cut(o, box(x0 + g, x1 - g, y0 + g, y1 - g, T + 1.4, T + h + 1, CREAM, 0))
    cut(o, *([box(x0 + 1.1, x1 - 1.1, y0 - 1, y0 + g + 0.1, T + h - 1.0, T + h + 1, CREAM, 0)] if along == "x" else [box(x0 - 1, x0 + g + 0.1, y0 + 1.1, y1 - 1.1, T + h - 1.0, T + h + 1, CREAM, 0)]))       # the keyed gap in one wall
    for i in range(n):
        t = i - (n - 1) / 2; x, y = ((x0 + x1) / 2 + t, (y0 + y1) / 2) if along == "x" else ((x0 + x1) / 2, (y0 + y1) / 2 + t)
        pin(x, y, T + h - 0.9, T + 1.3, 0.2)
        if along == "x": slab(TIN, x - 0.18, x + 0.18, y1 - 0.1, y1 + 0.75, T, T + 0.35, 0.04, 0.1)
        else: slab(TIN, x1 - 0.1, x1 + 0.75, y - 0.18, y + 0.18, T, T + 0.35, 0.1, 0.04)
    for s in (0, 1):                                           # hold-down tabs at the two ends
        if along == "x": e = x1 if s else x0; slab(TIN, e - 0.25, e + 0.25, y0 + 0.2, y0 + 1.5, T, T + 0.5, 0.1, 0.1)
        else: e = y1 if s else y0; slab(TIN, x0 + 0.2, x0 + 1.5, e - 0.35, e + 0.35, T, T + 0.5, 0.1, 0.1)
jst(65.2, 68.15, 49.2, 55.6, 4, "y", 4.4); jst(16.75, 20.95, 3.7, 7.5, 2, "x", 4.4); jst(29.8, 35.05, 2.85, 6.8, 3, "x", 4.4)

# ---- flat-cable sockets (PCIe and two camera/display): brown flip latch, tan insert with its comb of contacts, legs both sides
def fpc(x0, x1, y0, y1, legs, ncon, h=4.0):
    xm = x0 + (x1 - x0) * 0.66; foot(f"flat-cable socket {x0}", x0 - 0.4, x1 + 0.55, y0 - 0.25, y1 + 0.25)
    box(x0 + 0.25, x1 - 0.1, y0 + 0.5, y1 - 0.5, T, T + 1.3, INSERT, 0.08, 1)
    for a, b in ((y0, y0 + 2.3), (y1 - 2.3, y1)):              # the two tall ends of the latch
        box(x0 + 0.2, x1 - 0.3, a + 0.12, b - 0.12, T, T + h - 1.2, INSERT, 0.1, 1)
        hull([(x, y, z) for y in (a, b) for x, z in ((x0 + 0.05, T + h - 1.25), (x1 - 0.2, T + h - 1.25), (x0 + 0.35, T + h), (x1 - 0.35, T + h))], LATCH, 0.14, 1)
        slab(INSERT, x0 + 0.7, x0 + 1.9, a - 0.25 if a == y0 else b - 0.4, a + 0.4 if a == y0 else b + 0.25, T, T + 0.9)
    hull([(x, y, z) for y in (y0 + 2.2, y1 - 2.2) for x, z in ((x0 + 0.05, T + 0.4), (xm, T + 0.4), (x0 + 0.3, T + h - 0.35), (xm - 0.15, T + h - 0.35))], LATCH, 0.14, 1)
    box(xm - 0.05, x1 - 0.55, y0 + 2.2, y1 - 2.2, T + 1.2, T + 2.55, INSERT, 0.08, 1)
    span = y1 - y0 - 5.0
    for i in range(ncon): y = y0 + 2.5 + span * i / (ncon - 1); rect(GOLD, xm + 0.02, x1 - 0.62, y - 0.1, y + 0.1, T + 2.58)
    for i in range(legs):
        y = y0 + 2.6 + (y1 - y0 - 5.2) * i / (legs - 1)
        slab(TIN, x1 - 0.2, x1 + 0.55, y - 0.14, y + 0.14, T, T + 0.3, 0.08, 0.03)
        if i < legs - 1: y += (y1 - y0 - 5.2) / (legs - 1) / 2; slab(TIN, x0 - 0.4, x0 + 0.2, y - 0.14, y + 0.14, T, T + 0.3, 0.08, 0.03)
fpc(1.0, 4.25, 24.4, 38.6, 9, 18, 3.6); fpc(47.1, 50.4, 1.35, 18.1, 11, 30); fpc(53.3, 56.6, 1.35, 18.1, 11, 30)

# ---- ports on the near edge
def shell(axis, c, outline, depth, inner, opening, m=STEEL):
    """A pressed-metal port: open along the axis for `opening` mm, dark at the back."""
    f = frame(axis, c); o = prism(axis, f(0, 0, -depth), outline, depth, m, 0.16, 2)
    cut(o, prism(axis, f(0, 0, -opening), inner, opening + 1, m, 0)); prism(axis, f(0, 0, -opening + 0.02), inner, 0.08, WELL, 0); return f
def tabs(x, y, dx=0.45, dy=1.3): slab(TIN, x - dx, x + dx, y - dy / 2, y + dy / 2, T, T + 0.4, 0.15, 0.2)
# USB-C power
foot("usb-c", 6.35, 16.1, -1.2, 6.15)
f = shell("-y", (11.1, -1.2, T + 1.62), rrect(8.94, 3.16, 1.45), 7.3, rrect(8.34, 2.56, 1.2), 5.8)
prism("-y", f(0, 0, -5.7), rrect(6.7, 0.7, 0.2), 4.9, BLACK, 0.1, 1)
for s in (-1, 1):
    for i in range(6): slab(GOLD, 11.1 - 2.5 + i * 1.0 - 0.14, 11.1 - 2.5 + i * 1.0 + 0.14, 0.0, 2.6, T + 1.62 + s * 0.36 - 0.02, T + 1.62 + s * 0.36 + 0.02)
for s in (-1, 1):
    x = 11.1 + s * 1.97; flat(WELL, [(x - 0.65, 5.45), (x + 0.65, 5.45), (x + 0.65, 4.4), (x + 0.3, 4.4), (x + 0.3, 4.95), (x - 0.3, 4.95), (x - 0.3, 4.4), (x - 0.65, 4.4)], T + 3.23)
    for y in (0.9, 4.6): tabs(11.1 + s * 4.5, y, 0.25)
ngon(WELL, 11.1, 3.5, 0.42, T + 3.23, 10); ngon(STEEL, 11.1, 3.58, 0.34, T + 3.26, 10)
# micro HDMI
HO = [(-3.25, 1.5), (-3.25, -0.35), (-2.35, -1.5), (2.35, -1.5), (3.25, -0.35), (3.25, 1.5)]
for x in (25.8, 39.2):
    foot(f"hdmi {x}", x - 3.5, x + 3.5, -0.55, 7.55)
    f = shell("-y", (x, -0.55, T + 1.85), HO, 7.9, [(u * 0.9, v * 0.8) for u, v in HO], 6.0)
    box(x - 2.0, x + 2.0, -0.3, 4.0, T + 1.75, T + 2.3, BLACK, 0.08, 1)
    for i in range(9): rect(GOLD, x - 1.75 + i * 0.42, x - 1.55 + i * 0.42, 0.0, 3.0, T + 2.33)
    for s in (-1, 1):                                          # flared lips at the mouth
        hull([(x + s * a, y, z) for a, y in ((2.9, -0.5), (3.25, -0.5), (3.6, -1.1), (3.4, -1.1)) for z in (T + 1.6, T + 3.0)], STEEL, 0)
        u = x + s * 1.75                                       # the U-shaped spring cut in the lid, its tongue inside
        flat(WELL, [(u - 0.6, 3.9), (u - 0.42, 0.7), (u + 0.42, 0.7), (u + 0.6, 3.9)], T + 3.38)
        hull([(u + w, y, z) for y, w0, z in ((3.9, 0.3, T + 3.39), (1.4, 0.2, T + 3.45)) for w in (-w0, w0) for z in (z, z + 0.05)], STEEL, 0)
        ngon(WELL, x + s * 2.0, 5.4, 0.3, T + 3.39, 8)
        box(x + s * 3.0 - 0.45, x + s * 3.0 + 0.45, 6.7, 7.55, T, T + 2.2, BLACK, 0.1, 1)
        for y in (1.2, 5.6): tabs(x + s * 3.2, y, 0.3, 1.0)
    hull([(x + a, y, z) for a in (-1.3, 1.3) for y, z in ((-0.5, T + 0.35), (-0.5, T + 0.5), (-2.1, T + 0.0), (-2.1, T + 0.12))], STEEL, 0)

# ---- power button and status light on the left edge
foot("button", -0.55, 3.0, 16.9, 22.1); foot("status light", 0.45, 1.75, 12.25, 15.75)
box(0.3, 3.0, 17.4, 21.6, T, T + 2.0, BLACK, 0.18, 1); box(-0.55, 0.45, 18.15, 20.05, T + 0.55, T + 1.7, CREAM, 0.3, 2)
for y in (17.9, 21.0): slab(TIN, 0.5, 2.7, y - 0.4, y + 0.4, T + 1.98, T + 2.1)
for y in (17.25, 21.75): tabs(1.6, y, 1.1, 0.7)
for x, y in ((2.25, 20.3), (2.25, 18.5)): rect(CREAM, x - 0.25, x + 0.25, y - 0.25, y + 0.25, T + 2.11)
box(0.75, 1.55, 12.7, 15.3, T, T + 0.55, CREAM, 0.08, 1); dome("+z", (0.95, 14.0, T), 0.82, 0.4, 0.75, LENS, 14, 4); disc("-z", (0.95, 14.0, T + 0.42), 0.82, 0.02, LENS, 0.01, 14)
for y in (12.55, 15.45): slab(PAD, 0.45, 1.75, y - 0.3, y + 0.3, T, T + 0.25, 0.1, 0.1)

# ---- USB: two stacked pairs, USB 2 at the back (black tongues), USB 3 in front (blue)
def usb(y0, tongue, three):
    foot(f"usb {y0}", 70.1, 87.9, y0 - 0.8, y0 + 14.3)
    y1 = y0 + 13.5; x0, x1 = 70.9, 87.9; h = 15.7; ym = (y0 + y1) / 2; ports = [(T + 1.7, T + 7.0), (T + 9.1, T + 14.4)]
    o = box(x0, x1, y0 + 0.12, y1 - 0.12, T + 0.35, T + h, STEEL, 0.38, 2)
    cut(o, *[box(79, x1 + 2, ym - 6.2, ym + 6.2, a, b, STEEL, 0) for a, b in ports])
    for a, b in ports:
        face(WELL, ((79.05, ym - 6.15, a), (79.05, ym + 6.15, a), (79.05, ym + 6.15, b), (79.05, ym - 6.15, b)))
        box(79.0, x1 - 0.7, ym - 5.6, ym + 5.6, b - 2.55, b - 0.65, tongue, 0.22, 1)
        for i in range(4): yy = ym - 3.5 + i * 2.33; box(81, x1 - 1.6, yy - 0.45, yy + 0.45, b - 2.66, b - 2.5, GOLD, 0)
        for s in (-1, 1):                                      # flared side lips of the mouth, with the spring dimples inside
            hull([(x, ym + s * w, z) for x, w in ((x1 - 0.25, 6.2), (x1 + 0.6, 6.55), (x1 + 0.6, 6.75), (x1 - 0.25, 6.6)) for z in (a + 0.5, b - 0.5)], STEEL, 0)
        hull([(x, y, z) for y in (ym - 5.4, ym + 5.4) for x, z in ((x1 - 0.2, a), (x1 - 0.2, a - 0.25), (x1 + 0.55, a - 0.7), (x1 + 0.55, a - 0.45))], STEEL, 0)
    face(TIN, ((x1 + 0.03, ym - 6.1, T + 7.6), (x1 + 0.03, ym + 6.1, T + 7.6), (x1 + 0.03, ym + 6.1, T + 8.5), (x1 + 0.03, ym - 6.1, T + 8.5)))
    hull([(x, y, z) for y in (ym - 5.6, ym + 5.6) for x, z in ((x1 - 0.4, T + h), (x1 - 0.4, T + h - 0.25), (x1 + 0.55, T + h + 0.55), (x1 + 0.55, T + h + 0.33))], STEEL, 0)
    zt = T + h + 0.03
    for s in (-1, 1):                                          # the two sprung tongues cut in the lid
        c = ym + s * 3.0
        flat(WELL, [(81.6, c - 0.55), (87.5, c - 1.45), (87.5, c + 1.45), (81.6, c + 0.55)], zt)
        if three: flat(tongue, [(86.4, c - 1.15), (87.5, c - 1.35), (87.5, c + 1.35), (86.4, c + 1.15)], zt + 0.025)
        hull([(x, c + w, z) for x, w0, z0 in ((81.3, 0.3, zt), (86.6, 0.72, zt + 0.02)) for w in (-w0, w0) for z in (z0, z0 + 0.07)], STEEL, 0)
        hull([(x, c + w, z) for w in (-0.55, 0.55) for x, z in ((86.5, zt + 0.02), (86.5, zt + 0.09), (87.1, zt + 0.32), (87.1, zt + 0.22), (87.5, zt + 0.04))], TIN, 0)
    if three:
        flat(WELL, [(83.5, ym - 0.35), (87.5, ym - 0.65), (87.5, ym + 0.65), (83.5, ym + 0.35)], zt)
        hull([(x, ym + w, z) for x, z0 in ((83.3, zt), (86.8, zt + 0.03)) for w in (-0.28, 0.28) for z in (z0, z0 + 0.07)], STEEL, 0)
        for s in (-1, 1): slab(CAN, 77.6, 79.0, ym + s * 2.2 - 0.45, ym + s * 2.2 + 0.45, T + h - 0.02, T + h + 0.12, 0.3, 0.2)
    for yy, d in ((y0 + 0.11, -1), (y1 - 0.11, 1)):            # seams and catches on the sides
        for x, z, w, hh in ((75.5, T + 12.4, 2.0, 0.9), (82.5, T + 5.0, 1.0, 2.2)):
            face(WELL, [(x + d * u, yy + d * 0.03, z + v) for u, v in ((w / 2, -hh / 2), (-w / 2, -hh / 2), (-w / 2, hh / 2), (w / 2, hh / 2))])
        face(WELL, [(x, yy + d * 0.03, z) for x, z in (((x0 + 0.5, T + 8.0), (x1 - 0.5, T + 8.0), (x1 - 0.5, T + 8.13), (x0 + 0.5, T + 8.13)) if d < 0 else ((x1 - 0.5, T + 8.0), (x0 + 0.5, T + 8.0), (x0 + 0.5, T + 8.13), (x1 - 0.5, T + 8.13)))])
    for x in (72.8, 82.0):
        for yy in (y0, y1): box(x - 0.8, x + 0.8, yy - 0.3, yy + 0.3, T, T + 1.6, STEEL, 0.12, 1); slab(TIN, x - 1.3, x + 1.3, yy - 0.8, yy + 0.8, T, T + 0.45, 0.5, 0.45)
    for i in range(9): slab(TIN, 70.1, 71.1, y0 + 2.0 + i * 1.18, y0 + 2.5 + i * 1.18, T, T + 0.4, 0.15, 0.08)
usb(40.2, BLACK, False); usb(22.2, BLUE, True)

# ---- Ethernet
foot("ethernet", 66.8, 88.0, 1.6, 18.9)
ex0, ex1, ey0, ey1, eh = 66.8, 88.0, 2.3, 18.2, 13.4; em = (ey0 + ey1) / 2
o = box(ex0, ex1, ey0, ey1, T + 0.25, T + eh, ETHS, 0.4, 2)
cut(o, box(76, 90, em - 6.0, em + 6.0, T + 4.2, T + 11.6, ETHS, 0), box(76, 90, em - 3.1, em + 3.1, T + 2.2, T + 4.5, ETHS, 0))
# inside the jack: a black moulded lining (floor, latch notch, roof, walls, back), eight sprung gold contacts in a slotted comb
face(WELL, ((76.05, em - 5.95, T + 2.3), (76.05, em + 5.95, T + 2.3), (76.05, em + 5.95, T + 11.55), (76.05, em - 5.95, T + 11.55)))
for sgn in (-1, 1):
    box(76.0, 87.4, *sorted((em + sgn * 3.12, em + sgn * 5.96)), T + 4.2, T + 4.45, BLACK, 0)          # floor each side of the notch
    box(76.0, 87.4, *sorted((em + sgn * 5.7, em + sgn * 5.98)), T + 4.45, T + 11.55, BLACK, 0)         # walls
    box(76.0, 84.0, *sorted((em + sgn * 4.55, em + sgn * 5.7)), T + 4.45, T + 6.0, BLACK, 0.12, 1)     # the plug guides
box(76.0, 87.4, em - 3.1, em + 3.1, T + 2.2, T + 2.4, BLACK, 0)
box(76.0, 87.6, em - 5.98, em + 5.98, T + 11.3, T + 11.57, BLACK, 0)
box(76.0, 79.4, em - 5.6, em + 5.6, T + 6.4, T + 11.3, BLACK, 0.2, 1)                                  # the insert the wires run back into
CONTACT = mat("contactgold", "e3bf6c", metal=0.65, rough=0.3)
def strip(path, y, w, t, m):
    """A flat spring wire following (x, z) points."""
    for (xa, za), (xb, zb) in zip(path, path[1:]): hull([(x, y + a, z + b) for x, z in ((xa, za), (xb, zb)) for a in (-w / 2, w / 2) for b in (-t / 2, t / 2)], m, 0)
for i in range(8): strip(((87.1, T + 10.85), (86.55, T + 10.45), (81.6, T + 7.45), (80.7, T + 7.2), (79.3, T + 7.2)), em + (i - 3.5) * 1.02, 0.36, 0.3, CONTACT)
for i in range(9):                                             # comb teeth: one each side of every wire
    y = em + (i - 4) * 1.02
    hull([(x, y + a, z) for a in (-0.19, 0.19) for x, z in ((87.4, T + 11.35), (87.4, T + 10.45), (86.6, T + 10.05), (84.0, T + 9.4), (84.0, T + 11.35))], BLACK, 0)
    box(79.4, 80.6, y - 0.19, y + 0.19, T + 6.4, T + 7.7, BLACK, 0)
# the shell's sprung earthing tabs, stamped out of the roof and sides near the mouth
for y in (em - 3.6, em + 3.6):
    flat(WELL, [(82.6, y - 0.95), (86.6, y - 0.75), (86.6, y + 0.75), (82.6, y + 0.95)], T + eh + 0.03)
    hull([(x, y + w, z) for x, z0 in ((82.6, T + eh + 0.03), (86.0, T + eh + 0.12)) for w in (-0.48, 0.48) for z in (z0, z0 + 0.1)], ETHS, 0)
for yy, d in ((ey0, -1), (ey1, 1)):
    face(WELL, [(x + d * u, yy + d * 0.03, T + 8.2 + v) for x, u, v in ((84.2, 2.0, -0.95), (84.2, -2.0, -0.95), (84.2, -2.0, 0.95), (84.2, 2.0, 0.95))])
    hull([(x, yy + d * w, z + T + 8.2) for x, w0 in ((82.2, 0.02), (85.8, 0.16)) for w in (w0, w0 + 0.1) for z in (-0.6, 0.6)], ETHS, 0)
for s, m in ((-1, GREEN), (1, AMBER)): prism("+x", (ex1 - 0.05, em + s * 5.6, T + 2.35), rrect(2.4, 1.5, 0.35, 3), 0.2, m, 0.06, 1)
for yy, d in ((ey0, -1), (ey1, 1)):                            # folded seams on the sides: a shallow V and a little window
    def side(pts): face(WELL, [(x, yy + d * 0.03, z) for x, z in (pts if d < 0 else pts[::-1])])
    for a, b in (((67.2, T + 10.6), (72.5, T + 10.6)), ((72.5, T + 10.6), (75.2, T + 13.0)), ((72.5, T + 0.6), (72.5, T + 10.6))):
        dv = Vector((b[0] - a[0], b[1] - a[1])).normalized(); n = (-dv.y * 0.08, dv.x * 0.08)
        side([(a[0] - n[0], a[1] - n[1]), (b[0] - n[0], b[1] - n[1]), (b[0] + n[0], b[1] + n[1]), (a[0] + n[0], a[1] + n[1])])
    side([(69.0, T + 2.0), (70.4, T + 2.0), (70.4, T + 3.6), (69.0, T + 3.6)])
    for x in (70.5, 80.5): slab(TIN, x - 1.2, x + 1.2, yy - 0.7, yy + 0.7, T, T + 0.5, 0.4, 0.4)
for yy in (5.6, 10.2, 14.8): flat(WELL, [(ex0 + 0.3, yy - 0.5), (ex0 + 1.0, yy - 0.5), (ex0 + 1.0, yy + 0.5), (ex0 + 0.3, yy + 0.5)], T + eh + 0.03)
for i, (s, z) in enumerate((("1000B-T", 1.45), ("M 2330", 1.45))): label(s, z, LETCH, "+z", (74.8 + i * 2.4, em, T + eh + 0.03), -math.pi / 2, res=1, font=FONT)

# ---- underneath: card slot with a card in it, and solder tails
box(0.3, 13.5, 21.6, 35.4, B - 1.45, B, STEEL, 0.25, 1); prism("-z", (0, 0, B - 1.45), [(0.8, -34), (4.4, -34), (4.4, -23), (0.8, -23)], 0.06, WELL, 0)
box(-2.0, 11, 23, 34, B - 1.15, B - 0.35, BLACK, 0.2, 1)
for y0, n in ((41, 4), (23, 4)):
    for i in range(n):
        for x in (72, 74.6): lathe("-z", (x, y0 + 2 + i * 3, B), [(0.8, 0), (0.5, 0.7), (0, 1.6)], TIN, 7)
for i in range(8): lathe("-z", (70 + (i % 2) * 2.5, 5.5 + i * 1.27, B), [(0.8, 0), (0.5, 0.7), (0, 1.6)], TIN, 7)

for x, y in HOLES: FP[f"mounting ring {x},{y}"] = [[(x + 2.7 * math.cos(TAU * i / 24), y + 2.7 * math.sin(TAU * i / 24)) for i in range(24)]]
def inside(p, poly):
    s = [(poly[(i + 1) % len(poly)][0] - poly[i][0]) * (p[1] - poly[i][1]) - (poly[(i + 1) % len(poly)][1] - poly[i][1]) * (p[0] - poly[i][0]) for i in range(len(poly))]
    return all(v > 0 for v in s) or all(v < 0 for v in s)
def on(p, r=0.45): return [n for n in FP if any(inside(p, q) or apart([p, p], q) < r for q in FP[n])]
def crosses(a, b, c, d):
    def side(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return side(a, b, c) * side(a, b, d) < -1e-9 and side(c, d, a) * side(c, d, b) < -1e-9
def trace_check():
    cross = sum(1 for i, a in enumerate(TR) for b in TR[i + 1:] if any(crosses(p, q, r, t) for p, q in zip(a, a[1:]) for r, t in zip(b, b[1:])))
    loose = sum(1 for a in TR if any(not on(e) and not any(math.dist(e, v) < 0.3 for v in LANDS) for e in (a[0], a[-1])))
    off = sum(1 for a in TR if any(not (0.3 < x < 84.7 and 0.3 < y < 55.7) for x, y in a))
    under = 0; angle = 0
    for a in TR:
        ends = set(on(a[0])) | set(on(a[-1])); hit = False
        for p, q in zip(a, a[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]
            if min(abs(dx), abs(dy), abs(abs(dx) - abs(dy))) > 0.02: angle += 1
            for k in range(1, 30):
                m = (p[0] + dx * k / 30, p[1] + dy * k / 30)
                if any(n not in ends and not n.startswith(("pair", "chip")) and any(inside(m, f) for f in FP[n]) for n in FP): hit = True; break
        under += hit
    return cross, loose, off, under, angle
print("MODEL traces %d: crossing %d, ending nowhere %d, leaving board %d, running under a part %d, odd-angle segments %d" % (len(TR), *trace_check()))
OV = overlaps()
print(f"MODEL overlaps: {len(OV)} of {len(FP)} parts")
for o in OV: print("MODEL   overlap", o)
BOARD_ART = []; BOARD_END = len(PARTS)
for m, bm in BM.items():
    bm.normal_update()
    for f_ in bm.faces:                                        # flat artwork faces up, block sides face out
        if f_.normal.z < -0.5: f_.normal_flip()
    BOARD_ART.append(_obj(bm, m, recalc=False))
BM2 = BM = {}


# =====================================================================================================================
# THE ACTIVE COOLER, a group of its own: anodised aluminium heatsink, blower, two sprung push pins and the fan lead.
# Outline, fin grid, 30 mm fan box, pin positions and 13.7 mm pin length from the maker's mechanical drawing (DW() turns
# its pixels into mm: the two pin heads sit over the board's 3.5,9.5 and 61.5,46.5 holes). Looks from a Commons top photo.
# =====================================================================================================================
N_BOARD = len(PARTS)
ALU = mat("alu", "b4b7ba", metal=1.0, rough=0.46); FANCASE = mat("fancase", "a6a7a6", metal=1.0, rough=0.38); NYLON = mat("nylon", "b9bcbc", rough=0.32, coat=0.2)
ROTOR = dull(mat("rotor", "0e0f11", rough=0.42), 0.3); SCREW = mat("screw", "b7b5ae", metal=1.0, rough=0.3); THERMAL = mat("thermal", "7d858c", rough=0.8)
WIRE = [mat(n, c, rough=0.42) for n, c in (("wireblack", "101011"), ("wirered", "8a1d1a"), ("wireyellow", "bf9a1d"), ("wireblue", "1d3a85"))]
def DW(px, py): return (3.5 + (px - 292) / 6.66, 9.5 + (583 - py) / 6.66)
P0, P1 = T + 2.6, T + 4.1                                     # underside and top of the base plate
# thermal pads: the only places the heatsink touches anything
for x0, x1, y0, y1, z in ((26.8, 39.6, 17.0, 29.6, T + 2.27), (27.0, 39.2, 35.6, 43.6, T + 1.1), (54.2, 63.2, 31.0, 40.0, T + 1.16), (9.0, 13.4, 13.4, 17.8, T + 0.87)):
    box(x0, x1, y0, y1, z, P0 + 0.02, THERMAL, 0.15, 1)
plate = prism("+z", (0, 0, P0), [DW(*p) for p in ((279, 566), (316, 522), (316, 320), (460, 320), (467, 323), (508, 323), (514, 320), (668, 320), (695, 340), (695, 512), (686, 521), (674, 523),
                                                  (580, 523), (566, 529), (518, 582), (505, 587), (322, 587), (305, 601), (290, 603), (277, 596), (272, 582))], P1 - P0, ALU, 0.2, 1)
PINS = [(3.5, 9.5), (61.5, 46.5)]
cut(plate, *[disc("+z", (x, y, P0 - 1), 1.45, 4, ALU, 0, 24) for x, y in PINS])
# fins: six blades cut into nine rows, rounded tops and rippled flanks as extruded
prof = [(1.02, 0.0), (1.02, 1.1), (0.78, 1.6), (1.02, 2.1), (1.02, 2.7), (0.78, 3.2), (1.02, 3.7), (1.02, 4.3), (0.78, 4.8), (1.02, 5.3), (1.02, 7.1), (0.78, 7.6), (0.3, 7.8)]
prof = prof + [(-u, v) for u, v in prof[::-1]]
for col in range(6):
    xc = DW(325.5 + col * 22.8, 0)[0]
    for row in range(9):
        yc = DW(0, 329.5 + row * 31.0)[1]
        prism("-y", (xc, yc + 1.4, P1 - 0.02), prof, 2.8, ALU, 0.0)
# the blower: a 30 mm pressed case, open over the wheel and on the side facing the fins
FX0, FX1, FY0, FY1 = DW(452.5, 0)[0], DW(652.5, 0)[0], DW(0, 526.5)[1], DW(0, 326.5)[1]; Z0, Z1 = T + 5.1, T + 11.9
FC = DW(547, 422)
case = box(FX0, FX1, FY0, FY1, Z0, Z1, FANCASE, 0.35, 2)
cut(case, disc("+z", (*FC, Z0 + 0.7), 12.0, Z1 - Z0 - 1.3, FANCASE, 0, 64), disc("+z", (*FC, Z1 - 1.0), 11.1, 2, FANCASE, 0, 64), box(FX0 - 1, FX0 + 6.0, FC[1] - 9.5, FC[1] + 9.5, Z0 + 0.7, Z1 - 0.7, FANCASE, 0))
disc("+z", (*FC, Z0 + 0.7), 11.95, 0.06, WELL, 0.02, 48)
SCREWS = [DW(478.5, 338), DW(632, 343), DW(632, 510)]
for x, y in SCREWS:
    disc("+z", (x, y, P1 - 0.02), 1.9, Z0 - P1 + 0.04, ALU, 0.1, 16)          # boss under the case
    disc("+z", (x, y, Z1), 1.55, 0.12, FANCASE, 0.05, 24)
    lathe("+z", (x, y, Z1 + 0.1), [(1.75, 0), (1.72, 0.55), (1.35, 0.95), (0.6, 1.1), (0, 1.12)], SCREW, 24)
    for a in (0.5, 0.5 + math.pi / 2):                         # the cross slot
        c, s = math.cos(a), math.sin(a); flat(WELL, [(x + c * u - s * v, y + s * u + c * v) for u, v in ((-1.0, -0.19), (1.0, -0.19), (1.0, 0.19), (-1.0, 0.19))], Z1 + 1.24)
for x, y in (DW(468, 343), DW(640, 500)): ngon(WELL, x + 0.9, y, 0.45, Z1 + 0.03, 12)
def rotor(cx, cy, z0, z1):
    """THE ROTOR, kept apart for animating later: hub and backward-curved blades, turning about the vertical through (cx, cy)."""
    n0 = len(PARTS)
    lathe("+z", (cx, cy, z0), [(0, 0), (7.3, 0), (7.3, z1 - z0 - 0.35), (6.95, z1 - z0), (6.7, z1 - z0 + 0.04), (6.5, z1 - z0 - 0.06), (1.3, z1 - z0 - 0.02), (1.0, z1 - z0 + 0.18), (0, z1 - z0 + 0.2)], ROTOR, 48)
    for i in range(27):
        rings = []
        for k in range(5):
            t = k / 4; r = 7.1 + t * 3.55; a = TAU * i / 27 - 0.62 * t * t - 0.1 * t; h = 0.25 / r; top = z1 - 0.15 - 0.25 * t
            rings.append([(cx + r * math.cos(a + d), cy + r * math.sin(a + d), z) for d, z in ((-h, z0 + 0.2), (h, z0 + 0.2), (h, top), (-h, top))])
        loft(rings, ROTOR, angle=40)
    lathe("+z", (cx, cy, z0), [(7.0, 0), (10.75, 0), (10.75, 0.35), (7.0, 0.35), (7.0, 0)], ROTOR, 48)
    disc("+z", (cx + 2.4, cy + 3.6, z1 - 0.03), 0.75, 0.06, WELL, 0, 12)     # balancing dab
    return PARTS[n0:]
ROTOR_PARTS = rotor(*FC, Z0 + 0.85, Z1 - 0.15)
# push pins: white nylon hex head and shank through the board, barbs sprung open under it, a steel coil holding the plate down
def coil(x, y, z0, z1, r, wr, turns, m, n=14, seg=6):
    rings = []; N = int(turns * n)
    for i in range(N + 1):
        a = TAU * i / n; z = z0 + (z1 - z0) * i / N; u = Vector((math.cos(a), math.sin(a), 0)); c = Vector((x, y, z)) + u * r
        rings.append([c + u * (wr * math.cos(TAU * j / seg)) + Vector((0, 0, wr * math.sin(TAU * j / seg))) for j in range(seg)])
    loft(rings, m, angle=60)
for x, y in PINS:
    hx = [(3.1 * math.cos(TAU * i / 6 + 0.1), 3.1 * math.sin(TAU * i / 6 + 0.1)) for i in range(6)]
    prism("+z", (x, y, T + 9.2), hx, 1.5, NYLON, 0.25, 2)
    lathe("+z", (x, y, B), [(0, -0.05), (1.22, -0.05), (1.22, T - B + 7.25), (0, T - B + 7.25)], NYLON, 20)
    lathe("-z", (x, y, B - 0.02), [(0, 0), (1.25, 0), (1.72, 0.35), (1.15, 1.5), (0, 1.58)], NYLON, 20)
    flat(WELL, [(x - 0.3, y - 1.0), (x + 0.3, y - 1.0), (x + 0.3, y + 1.0), (x - 0.3, y + 1.0)][::-1], B - 1.62)
    disc("+z", (x, y, P1), 2.45, 0.3, NYLON, 0.1, 20)
    coil(x, y, P1 + 0.62, T + 8.9, 1.95, 0.3, 4.5, SCREW)
# the four-wire lead: out of the case's right side, up beside the USB stack and into a plug in the FAN socket
box(65.45, 68.0, 50.3, 55.3, T + 4.42, T + 6.3, CREAM, 0.2, 1)
for k, m in enumerate(WIRE):
    o = (k - 1.5) * 0.78; a = (FX1 - 0.2, 24.0 + o, T + 7.0); mid = (68.6 - o * 0.85, 27.0 + o * 0.85, T + 7.4); end = (65.7 + (3 - k) * 0.68, 50.45, T + 5.5)
    tube((a, (a[0] + 4.5, a[1] - 2.0, a[2]), (mid[0], mid[1] - 6.0, mid[2]), mid), 0.31, m, 6, 14)
    tube((mid, (mid[0], mid[1] + 8.0, mid[2]), (end[0] + 0.4, end[1] - 9.0, T + 7.6), end), 0.31, m, 6, 18)
    box(FX1 - 0.4, FX1 + 0.5, a[1] - 0.36, a[1] + 0.36, a[2] - 0.45, a[2] + 0.45, CHIP, 0.08, 1)
N_COOLER = len(PARTS)
for m, bm in BM2.items():
    bm.normal_update()
    _obj(bm, m, recalc=False)

# clearance: nothing in the cooler may cut into the board or its parts (the plug seats in the FAN socket, so it is left out)
from mathutils.bvhtree import BVHTree
def tree(objs):
    V, F = [], []
    for o in objs:
        b = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F), V, F
board_tree = tree(PARTS[:BOARD_END] + BOARD_ART)[0]; clash = []
for o in PARTS[N_BOARD:]:
    t, V, F = tree([o]); hits = board_tree.overlap(t)
    if hits and not (o.data.materials[0].name == "cream" or (o.data.materials[0].name.startswith("wire") and max(v.co.y for v in o.data.vertices) > 50)):
        c = sum((V[i] for i in F[hits[0][1]]), Vector()) / len(F[hits[0][1]]); clash.append((o.data.materials[0].name, [round(q, 2) for q in c]))
print(f"MODEL cooler clashes: {len(clash)}", clash[:6])

if os.environ.get("PI_BARE"):                                  # previews only: the board without its cooler, to compare with bare-board photos
    for o in PARTS[N_BOARD:]: bpy.data.objects.remove(o)
    del PARTS[N_BOARD:]
VIEWS = (("site", (0.0, -0.62, 0.78)), ("top", (0.0, -0.001, 1.0)), ("ports", (1.0, -0.42, 0.42), (80, 28, 10), 27), ("end", (1.0, -0.02, 0.18), (84, 28, 10), 28),
         ("edge", (0.06, -0.75, 0.6), (30, 7, 4), 23), ("soc", (0.04, -0.42, 0.9), (42, 30, 4), 20), ("header", (0.2, -0.65, 0.72), (22, 46, 5), 17), ("power", (-0.1, -0.45, 0.88), (11, 16, 4), 14),
         ("cooler", (-0.3, -0.62, 0.72), (33, 29, 8), 33), ("coolerside", (0.0, -1.0, 0.16), (33, 26, 7), 33), ("jack", (1.0, -0.07, 0.1), (86, 10.2, 11), 10), ("tiny", (0.0, -0.12, 1.0), (11.5, 17, 4), 9),
         ("traces", (0.0, -0.001, 1.0), (40, 34, 4), 17), ("graze", (-0.45, -0.85, 0.24)), ("near", (0.25, -0.85, 0.42), (60, 14, 6), 26))
if arg("--renders"): sys.argv += ["--size", "1100"]
finish("pi-board", arg("--out"), arg("--renders"), views=VIEWS, cull=True, groups=None if os.environ.get("PI_BARE") else {
    "pi-board": ([o for o in PARTS if o not in ROTOR_PARTS], (0, 0, 0), None), "rotor": (ROTOR_PARTS, (*FC, Z0), "pi-board")})
