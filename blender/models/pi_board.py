"""Raspberry Pi 5 (KEV-553), lying flat: x along the 85 mm edge, +Y is the pin-header edge, z up. Units mm; no logos.
Outline, holes, ports and big chips come from Raspberry Pi's mechanical drawing; small parts from a straight-down photo
(P() turns that photo's pixels into mm). Trace routes and the scatter of tiny parts are invented in the style of the board."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/ShareTechMono-Regular.ttf")
PCB = mat("pcb", "125a38", rough=0.38, coat=0.3); TRACE = mat("trace", "24794f", rough=0.42); SILK = mat("silk", "e6ebe6", rough=0.6)
PAD = mat("pad", "c89a3c", metal=0.55, rough=0.38); GOLD = mat("gold", "d8b25a", metal=1.0, rough=0.25); TIN = mat("tin", "c9ccd0", metal=1.0, rough=0.3)
STEEL = mat("steel", "b9b6b2", metal=1.0, rough=0.24); LID = mat("lid", "c2b8aa", metal=1.0, rough=0.36); CAN = mat("can", "cdd0d3", metal=1.0, rough=0.42)
CHIP = mat("chip", "212225", rough=0.6); ETCH = mat("etch", "77787a", rough=0.7); LETCH = mat("lidetch", "6d665c", metal=0.5, rough=0.6)
BLACK = mat("plastic", "141517", rough=0.5); CREAM = mat("cream", "d9c8ab", rough=0.5); LATCH = mat("latch", "5b4f49", rough=0.5); TAN = mat("tan", "b08d62", rough=0.5)
BLUE = mat("usbblue", "1d57b8", rough=0.4); WELL = mat("well", "060607", rough=0.8); WHITE = mat("white", "e9e8e2", rough=0.4)
LED = mat("led", "3fdc3a", rough=0.4, glow=1.2); AMBER = mat("amber", "d98a1c", rough=0.35)
B = 2.2; T = B + 1.4                                           # underside and top of the board
X = lambda px: (px - 110) / 12.92
Y = lambda py: (822 - py) / 12.92
taken = []                                                     # footprints, so the tiny parts and traces' vias stay clear
def part(px0, py0, px1, py1, h, m, bevel=0.2, z=T, note=True):
    x0, x1, y0, y1 = X(px0), X(px1), Y(py1), Y(py0)
    if note: taken.append((x0, x1, y0, y1))
    return box(x0, x1, y0, y1, z, z + h, m, bevel)

# ---- the board
board = prism("+z", (0, 0, B), [(42.5 + x, 28 + y) for x, y in rrect(85, 56, 3, 8)], 1.4, PCB, 0.12, 1)
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
cut(board, *[disc("+z", (x, y, 0), r, 8, PCB, 0, 28) for (x, y), r in [(h, 1.35) for h in HOLES] + [((61.5, 46.5), 1.5), ((3.5, 9.5), 1.5)]])
for x, y in HOLES:
    lathe("+z", (x, y, T), [(3.1, 0), (3.1, 0.09), (1.4, 0.09), (1.35, -0.2)], PAD, 40); lathe("-z", (x, y, B), [(3.1, 0), (3.1, 0.06), (1.4, 0.06), (1.35, -0.2)], PAD, 32); taken.append((x - 3.3, x + 3.3, y - 3.3, y + 3.3))
for x, y in ((61.5, 46.5), (3.5, 9.5)): taken.append((x - 2, x + 2, y - 2, y + 2))

# ---- flat artwork: traces, vias and lettering
def paths(lines, m, w, z):
    """Flat polylines with mitred corners, merged into one part."""
    bm = bmesh.new()
    for pts in lines:
        P = [Vector((*p, 0)) for p in pts]; L, R = [], []
        for i, q in enumerate(P):
            a = (q - P[i - 1]).normalized() if i else None; b = (P[i + 1] - q).normalized() if i < len(P) - 1 else None
            n = [Vector((-d.y, d.x, 0)) for d in (a, b) if d]; s = (n[0] + n[-1]).normalized(); k = w / 2 / max(0.4, s.dot(n[0]))
            L.append(bm.verts.new(q + s * k + Vector((0, 0, z)))); R.append(bm.verts.new(q - s * k + Vector((0, 0, z))))
        for i in range(len(P) - 1): bm.faces.new((R[i], R[i + 1], L[i + 1], L[i]))
    return _obj(bm, m, recalc=False)
def bundle(pts, n, pitch=0.42):
    """n parallel traces following pts (photo pixels)."""
    P = [Vector((X(x), Y(y))) for x, y in pts]; out = []
    for k in range(n):
        o = (k - (n - 1) / 2) * pitch; row = []
        for i, q in enumerate(P):
            ds = [d.normalized() for d in ((q - P[i - 1]) if i else None, (P[i + 1] - q) if i < len(P) - 1 else None) if d]
            ns = [Vector((-d.y, d.x)) for d in ds]; s = (ns[0] + ns[-1]).normalized(); e = q + s * (o / max(0.4, s.dot(ns[0])))
            row.append((e.x, e.y))
        out.append(row)
    return out
runs = []
for pts, n in (([(655, 470), (700, 470), (792, 378)], 12), ([(655, 560), (742, 560), (800, 502), (870, 440)], 9), ([(655, 520), (690, 520), (790, 420)], 5), ([(350, 215), (400, 265), (445, 265)], 7),
               ([(345, 330), (395, 330), (445, 380), (445, 420)], 8), ([(330, 390), (380, 440), (432, 440)], 9), ([(330, 480), (432, 480)], 6), ([(185, 400), (212, 400), (232, 380), (345, 380), (400, 432)], 7),
               ([(500, 385), (500, 418)], 14), ([(590, 385), (590, 418)], 9), ([(745, 600), (745, 565), (700, 520), (655, 520)], 5), ([(828, 600), (828, 540), (890, 478), (890, 447)], 7),
               ([(947, 330), (985, 330), (1005, 310), (1032, 310)], 5), ([(947, 400), (1032, 400)], 6), ([(947, 440), (985, 478), (1032, 478)], 4), ([(985, 520), (1005, 540), (1005, 600), (985, 620)], 4),
               ([(445, 640), (445, 733)], 6), ([(617, 640), (617, 733)], 6), ([(860, 192), (820, 232), (820, 288)], 6), ([(700, 185), (700, 200), (762, 262), (790, 262), (845, 317)], 4), ([(200, 200), (150, 250), (150, 340)], 5),
               ([(300, 625), (350, 625), (430, 545)], 5), ([(870, 560), (870, 640), (850, 660)], 4), ([(960, 640), (960, 730), (985, 755)], 5), ([(140, 300), (140, 260), (200, 200)], 3)): runs += bundle(pts, n)
paths(runs, TRACE, 0.17, T + 0.05)
rnd = random.Random(5); bm = bmesh.new()
for i in range(230):                                           # vias: tinned rings with a dark middle
    x, y = rnd.uniform(2, 68), rnd.uniform(2, 54)
    if any(math.hypot(x - a, y - b) < 3.6 for a, b in HOLES + [(61.5, 46.5), (3.5, 9.5)]): continue
    for r, z, seg in ((0.24, 0.09, 8),): bm.faces.new([bm.verts.new((x + r * math.cos(TAU * j / seg), y + r * math.sin(TAU * j / seg), T + z)) for j in range(seg)])
_obj(bm, PAD, recalc=False)
def frame_line(px0, py0, px1, py1, w=0.16):
    a, b, c, d = X(px0), Y(py0), X(px1), Y(py1); paths([[(a - w / 2, b), (c + w / 2, b)], [(a - w / 2, d), (c + w / 2, d)], [(a, b), (a, d)], [(c, b), (c, d)]], SILK, w, T + 0.12)
def silk(s, size, px, py, turn=0.0): label(s, size, SILK, "+z", (X(px), Y(py), T + 0.13), turn, font=FONT, bold=0.02)
frame_line(440, 237, 643, 389); frame_line(786, 284, 951, 451); frame_line(655, 245, 852, 270); silk("HAT+ GPIO INTERFACE", 1.75, 754, 258)
silk("MEMORY", 1.6, 677, 326, -math.pi / 2); frame_line(690, 287, 747, 370)
for i, s in enumerate(("8G", "4G", "2G", "1G")): silk(s, 1.5, 732, 298 + i * 20)
silk("FAN", 1.6, 940, 188, -math.pi / 2); silk("PCIe", 1.5, 190, 440, -math.pi / 2); silk("PSW", 1.4, 124, 540, -math.pi / 2); silk("STAT", 1.5, 124, 701, -math.pi / 2); silk("PWR", 1.6, 197, 716, -math.pi / 2)
silk("BAT", 1.6, 352, 712, -math.pi / 2); silk("HDMI0", 1.7, 445, 714); silk("HDMI1", 1.7, 618, 716); silk("CAM/DISP 1", 1.5, 709, 634, -math.pi / 2); silk("CAM/DISP 0", 1.5, 790, 634, -math.pi / 2)
silk("PoE", 1.7, 908, 654); silk("J14", 1.4, 873, 640, -math.pi / 2); silk("UART", 1.4, 528, 812); silk("USB3", 1.6, 1180, 545); silk("USB2", 1.6, 1180, 312); silk("J8", 1.4, 192, 182); silk("J12", 1.4, 1087, 547)
frame_line(326, 748, 392, 818, 0.12); frame_line(682, 752, 708, 816, 0.12)
for px, py in ((343, 804), (376, 804), (695, 767), (695, 800)): lathe("+z", (X(px), Y(py), T), [(0.8, 0), (0.8, 0.07), (0.45, 0.07), (0.42, -0.4), (0, -0.4)], PAD, 20)

# ---- 40-pin header: ten 2 x 2 blocks
for i in range(10): box(7.25 + i * 5.08, 7.25 + i * 5.08 + 4.9, 50.05, 54.95, T, T + 2.5, BLACK, 0.45, 1)
taken.append((7, 58.2, 49.8, 55.2))
def pin(x, y, z0, z1, w=0.32): hull([(x + a * w, y + b * w, z) for a in (-1, 1) for b in (-1, 1) for z in (z0, z1 - 0.35)] + [(x + a * w * 0.5, y + b * w * 0.5, z1) for a in (-1, 1) for b in (-1, 1)], GOLD, 0)
for i in range(20):
    for j in (0, 1):
        x, y = 8.37 + i * 2.54, 51.23 + j * 2.54; pin(x, y, T + 2.4, T + 8.5); lathe("-z", (x, y, B), [(0.75, 0), (0.55, 0.5), (0.32, 1.5), (0, 1.6)], TIN, 8)
part(875, 665, 942, 735, 2.5, BLACK, 0.35)
for i in (0, 1):
    for j in (0, 1): pin(X(892 + i * 33), Y(716 - j * 33), T + 2.4, T + 8.5)

# ---- chips
def chip(px0, py0, px1, py1, h, words=(), size=1.0, m=CHIP):
    part(px0, py0, px1, py1, h, m, 0.12); cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
    for i, s in enumerate(words): label(s, size, ETCH, "+z", (X(cx), Y(cy) + ((len(words) - 1) / 2 - i) * size * 1.25, T + h + 0.03), font=FONT)
part(203, 188, 345, 356, 1.6, CAN, 0.35)                       # radio module's shield
chip(443, 240, 640, 385, 1.0, ("5ZA7E16", "D8CZW LPDDR4X", "2348 KB"), 1.15); chip(790, 288, 947, 447, 1.1, ("RP1", "B0 2346", "T4K771"), 1.5)
part(430, 415, 652, 635, 0.5, mat("substrate", "1f6b48", rough=0.4), 0.05)
part(433, 418, 649, 632, 1.75, LID, 0.35, note=False); part(433, 458, 649, 602, 2.15, LID, 0.25, note=False)                # processor lid: raised middle, two shallow steps
for i, s in enumerate(("2712ZPKFSB00C1T", "TN2333 P31", "192-17 T3")): label(s, 1.0, LETCH, "+z", (X(462), Y(507 + i * 14), T + 2.18), font=FONT, align="LEFT")
disc("+z", (X(443), Y(429), T + 1.74), 0.5, 0.04, WELL, 0, 16)
c = 4.3; cx, cy = X(941), Y(517); prism("+z", (cx, cy, T), [(0, -c), (c, 0), (0, c), (-c, 0)], 0.9, CHIP, 0.12); taken.append((cx - 4, cx + 4, cy - 4, cy + 4))
for side in range(4):                                          # its leads
    for k in range(12):
        t = (k + 0.5) / 12; a, b = [((0, -c), (c, 0)), ((c, 0), (0, c)), ((0, c), (-c, 0)), ((-c, 0), (0, -c))][side]; x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        nx, ny = (b[1] - a[1]) / 6.08, -(b[0] - a[0]) / 6.08; prism("+z", (cx + x, cy + y, T), [(0, -0.13), (nx * 0.35, -0.13 + ny * 0.35), (nx * 0.35, 0.13 + ny * 0.35), (0, 0.13)], 0.12, TIN, 0)
chip(215, 585, 297, 665, 0.9, ("DA9091",), 1.0)
for q in ((993, 553, 1023, 570), (933, 605, 963, 622), (655, 655, 680, 697), (825, 182, 845, 222), (318, 685, 340, 712), (381, 565, 394, 588)): chip(*q, 0.7)
part(957, 203, 1010, 303, 2.8, CHIP, 0.3); label("100", 2.0, ETCH, "+z", (X(976), Y(253), T + 2.83), -math.pi / 2, font=FONT)
part(890, 570, 922, 605, 0.8, CAN, 0.3)
for q in ((165, 590, 195, 620), (165, 630, 195, 658), (318, 585, 345, 612), (318, 622, 345, 650), (238, 688, 270, 718), (275, 688, 300, 718), (178, 690, 206, 718)): part(*q, 1.2, BLACK, 0.2)
def passive(x, y, l, w, h, m, turn):
    """A chip capacitor or resistor: coloured middle, tinned ends."""
    b = lambda u0, u1, e, m: box(*((x + u0, x + u1, y - w / 2 - e, y + w / 2 + e) if turn else (x - w / 2 - e, x + w / 2 + e, y + u0, y + u1)), T, T + h + e, m, 0)
    b(-l / 2 + l * 0.2, l / 2 - l * 0.2, 0, m); b(-l / 2, -l / 2 + l * 0.24, 0.03, TIN); b(l / 2 - l * 0.24, l / 2, 0.03, TIN); taken.append((x - l / 2, x + l / 2, y - l / 2, y + l / 2))
for px in (196, 230, 285, 315): passive(X(px), Y(538), 2.9, 1.9, 1.3, CHIP, False)
passive(X(256), Y(537), 2.0, 0.9, 0.8, TAN, False)
free = lambda x, y, g: all(not (a - g < x < b + g and c - g < y < d + g) for a, b, c, d in taken)
taken += [(X(1030), 89, Y(303), Y(100)), (X(1030), 89, Y(527), Y(345)), (X(980), 89, Y(800), Y(580)), (X(120), X(190), Y(525), Y(340)), (X(195), X(308), -2, Y(738)), (X(398), X(490), -2, Y(728)), (X(570), X(664), -2, Y(728)),
          (X(322), X(394), 0, Y(745)), (X(495), X(562), 0, Y(752)), (X(722), X(772), 0, Y(600)), (X(804), X(855), 0, Y(600)), (X(952), X(995), Y(190), Y(100)), (X(105), X(152), Y(675), Y(550)), (X(653), X(855), Y(375), Y(243)), (X(680), X(710), 0, Y(750)), (X(700), X(722), Y(680), Y(585)), (X(783), X(800), Y(680), Y(585))]
for region, n in (((150, 565, 385, 735), 46), ((655, 395, 790, 590), 26), ((400, 640, 700, 730), 26), ((345, 195, 442, 580), 26), ((950, 300, 1030, 700), 26), ((860, 455, 985, 660), 12), ((700, 590, 880, 822), 18), ((120, 195, 205, 340), 10), ((400, 185, 860, 238), 12), ((752, 275, 790, 460), 7)):
    for _ in range(n * 6):
        if n <= 0: break
        x, y = X(rnd.uniform(region[0], region[2])), Y(rnd.uniform(region[1], region[3])); x, y = round(x / 0.55) * 0.55, round(y / 0.55) * 0.55
        if free(x, y, 0.75): passive(x, y, 1.0, 0.52, rnd.choice((0.35, 0.5)), rnd.choice((TAN, TAN, CHIP)), rnd.random() < 0.5); n -= 1

# ---- small connectors
def jst(px0, py0, px1, py1, n, along, h=4.2):
    x0, x1, y0, y1 = X(px0), X(px1), Y(py1), Y(py0); o = box(x0, x1, y0, y1, T, T + h, CREAM, 0.15, 1); g = 0.55
    cut(o, box(x0 + g, x1 - g, y0 + g, y1 - g, T + 1.2, T + h + 1, WELL, 0))
    for i in range(n):
        t = (i + 0.5) / n; x, y = (x0 + g + (x1 - x0 - 2 * g) * t, (y0 + y1) / 2) if along == "x" else ((x0 + x1) / 2, y0 + g + (y1 - y0 - 2 * g) * t); pin(x, y, T + 1, T + h - 0.8, 0.2)
        if along == "x": box(x - 0.18, x + 0.18, y1, y1 + 0.9, T, T + 0.25, TIN, 0)
        else: box(x1, x1 + 0.9, y - 0.18, y + 0.18, T, T + 0.25, TIN, 0)
jst(957, 104, 990, 184, 4, "y"); jst(322, 748, 378, 790, 2, "x", 3.6); jst(496, 756, 562, 797, 3, "x", 3.6)
def fpc(px0, py0, px1, py1, n):
    """Flat-cable socket on its side: tan body, brown flip latch, a comb of contacts on the right."""
    x0, x1, y0, y1 = X(px0), X(px1), Y(py1), Y(py0); m = x0 + (x1 - x0) * 0.62
    box(x0 + 0.5, x1, y0 + 0.9, y1 - 0.9, T, T + 2.3, TAN, 0.12); hull([(x0, y0, T + 0.2), (x0, y1, T + 0.2), (m, y0 + 0.2, T + 0.2), (m, y1 - 0.2, T + 0.2), (x0 + 0.3, y0, T + 3.1), (x0 + 0.3, y1, T + 3.1), (m, y0 + 0.5, T + 2.7), (m, y1 - 0.5, T + 2.7)], LATCH, 0.2)
    for i in range(n):
        y = y0 + 1.4 + (y1 - y0 - 2.8) * i / (n - 1); box(m + 0.1, x1 - 0.2, y - 0.12, y + 0.12, T + 2.2, T + 2.42, GOLD, 0), box(x1 - 0.05, x1 + 0.7, y - 0.12, y + 0.12, T, T + 0.25, TIN, 0)
    for y in (y0 + 0.45, y1 - 0.45): box(x0 + 0.6, x1 + 0.1, y - 0.4, y + 0.4, T, T + 1.0, TIN, 0.1)
fpc(125, 346, 168, 519, 16); fpc(727, 604, 770, 820, 22); fpc(808, 604, 852, 820, 22)

# ---- ports along the front edge: USB-C power and two micro-HDMI
def shell(axis, c, w, h, depth, r, opening, m=STEEL, wall=0.35):
    """A pressed-metal port: outer w x h, open along the axis for `opening` mm, dark at the back."""
    f = frame(axis, c); o = prism(axis, f(0, 0, -depth), rrect(w, h, r), depth, m, 0.15, 1)
    cut(o, prism(axis, f(0, 0, -opening), rrect(w - 2 * wall, h - 2 * wall, max(0.1, r - wall)), opening + 1, m, 0)); prism(axis, f(0, 0, -opening + 0.02), rrect(w - 2 * wall - 0.05, h - 2 * wall - 0.05, max(0.1, r - wall)), 0.1, WELL, 0); return f
f = shell("-y", (11.2, -1.2, T + 1.62), 8.9, 3.2, 7.3, 1.5, 5.6); prism("-y", f(0, 0, -5.5), rrect(6.6, 0.7, 0.2), 4.7, BLACK, 0.1)
for s in (-1, 1): prism("-y", f(0, s * 0.36, -4.4), rrect(5.4, 0.06, 0.02, 1), 3.2, GOLD, 0)
label("USB-C", 0.9, LETCH, "+z", (11.2, 3.2, T + 3.25), font=FONT)
for x in (25.8, 39.2):
    o = prism("-y", (x, 5.4, T + 1.72), [(-3.3, -0.1), (-2.5, -1.6), (2.5, -1.6), (3.3, -0.1), (3.3, 1.6), (-3.3, 1.6)], 6.9, STEEL, 0.15, 1)
    cut(o, prism("-y", (x, 3.5, T + 1.72), [(-2.95, -0.2), (-2.3, -1.25), (2.3, -1.25), (2.95, -0.2), (2.95, 1.25), (-2.95, 1.25)], 7, STEEL, 0)); prism("-y", (x, 3.55, T + 1.72), [(-2.9, -0.2), (-2.3, -1.2), (2.3, -1.2), (2.9, -0.2), (2.9, 1.2), (-2.9, 1.2)], 0.1, WELL, 0)
    box(x - 2.1, x + 2.1, -1.0, 3.5, T + 1.5, T + 2.1, BLACK, 0.08)
    for i in range(9): box(x - 1.75 + i * 0.4, x - 1.55 + i * 0.4, -0.7, 3, T + 2.08, T + 2.16, GOLD, 0)
    for s in (-1, 1): hull([(x + s * a, y, z) for a, y in ((3.0, -1.45), (3.25, -1.45), (3.55, -2.1), (3.35, -2.1)) for z in (T + 1.7, T + 3.0)], STEEL, 0); prism("+z", (x + s * 1.5, 1.6, T + 3.3), rrect(0.7, 3.2, 0.2, 2), 0.08, WELL, 0); box(x + s * 1.5 - 0.2, x + s * 1.5 + 0.2, 0.3, 2.9, T + 3.34, T + 3.5, STEEL, 0.05, 1)
    hull([(x + a, y, z) for a in (-2.4, 2.4) for y, z in ((-1.45, T + 3.3), (-1.45, T + 3.1), (-1.95, T + 3.7), (-1.95, T + 3.5))], STEEL, 0)
    for i in range(7): box(x - 1.9 + i * 0.6, x - 1.6 + i * 0.6, 5.3, 6.3, T, T + 0.3, TIN, 0)

# ---- power button and status light on the left edge
box(-0.1, 2.9, Y(615), Y(558), T, T + 1.9, BLACK, 0.2); box(0.2, 2.6, Y(612), Y(561), T + 1.8, T + 2.0, TIN, 0.08, 1); prism("-x", (0, 18.4, T + 1.0), rrect(2.2, 1.1, 0.3), 0.7, WHITE, 0.2)
box(0.7, 1.9, 12.4, 14.2, T, T + 0.7, WHITE, 0.15); box(0.5, 1.0, 12.8, 13.8, T + 0.1, T + 0.6, LED, 0.1)

# ---- USB: two stacked pairs, USB 2 at the back and USB 3 in front
def usb(y0, tongue):
    y1 = y0 + 13.5; x1 = 88.0; h = 15.7; o = box(70.9, x1, y0, y1, T, T + h, STEEL, 0.5); cym = (y0 + y1) / 2; ports = [(T + 1.6, T + 7.2), (T + 9.2, T + 14.8)]
    cut(o, *[box(78, x1 + 2, cym - 6.15, cym + 6.15, a, b, STEEL, 0) for a, b in ports])
    for a, b in ports:
        box(78.02, 78.2, cym - 6.1, cym + 6.1, a + 0.05, b - 0.05, WELL, 0); box(78.1, x1 - 0.9, cym - 5.5, cym + 5.5, b - 2.6, b - 0.75, tongue, 0.2)
        for i in range(4): yy = cym - 3.5 + i * 2.33; box(79, x1 - 1.6, yy - 0.5, yy + 0.5, b - 2.72, b - 2.58, GOLD, 0)
        for s in (-1, 1): hull([(x, cym + s * w, z) for x, w in ((x1 - 0.3, 6.45), (x1 + 0.5, 6.95), (x1 + 0.5, 7.15), (x1 - 0.3, 6.75)) for z in (a + 1, b - 1)], STEEL, 0)
    hull([(x, y, z) for y in (cym - 5.6, cym + 5.6) for x, z in ((x1 - 0.4, T + h), (x1 - 0.4, T + h - 0.3), (x1 + 0.5, T + h + 0.6), (x1 + 0.5, T + h + 0.35))], STEEL, 0)
    for s in (-1, 1):                                          # spring windows in the lid
        cyy = cym + s * 3.0; prism("+z", (0, 0, T + h), [(82.4, cyy - 0.75), (87.4, cyy - 1.75), (87.4, cyy + 1.75), (82.4, cyy + 0.75)], 0.06, WELL, 0)
        hull([(x, cyy + w, z) for x, w0, z0 in ((82.3, 0.45, T + h + 0.1), (86.9, 1.0, T + h - 0.0 + 0.16)) for w in (-w0, w0) for z in (z0, z0 + 0.12)], STEEL, 0)
    for x in (72.6, 77.5):
        for yy in (y0, y1): box(x - 0.9, x + 0.9, yy - 0.75, yy + 0.75, T, T + 0.35, TIN, 0.15)
    for i in range(9): box(70.2, 71, y0 + 1.6 + i * 1.28, y0 + 2.0 + i * 1.28, T, T + 0.5, TIN, 0)
usb(40.2, BLACK); usb(22.2, BLUE)

# ---- Ethernet
ex0, ex1, ey0, ey1, eh = 66.8, 88.0, 2.2, 18.2, 13.8; em = (ey0 + ey1) / 2
o = box(ex0, ex1, ey0, ey1, T, T + eh, STEEL, 0.5)
cut(o, box(76, 90, em - 6.0, em + 6.0, T + 3.6, T + 10.9, STEEL, 0), box(76, 90, em - 3.1, em + 3.1, T + 1.6, T + 4, STEEL, 0))
box(76.02, 76.2, em - 5.95, em + 5.95, T + 3.65, T + 10.85, WELL, 0); box(76.02, 87.6, em - 5.9, em + 5.9, T + 9.9, T + 10.8, BLACK, 0)
for i in range(8): yy = em - 3.57 + i * 1.02; hull([(x, yy + w, z) for w in (-0.17, 0.17) for x, z in ((77, T + 9.9), (85.5, T + 9.9), (85.5, T + 9.65), (77, T + 6.9), (77, T + 6.6))], GOLD, 0)
for s, m in ((-1, LED), (1, AMBER)): prism("+x", (ex1 - 0.05, em + s * 5.2, T + 12.2), rrect(2.6, 1.5, 0.3), 0.18, m, 0.05)
for x in (70, 80):
    for s, yy in ((-1, ey0), (1, ey1)): prism("+y" if s > 0 else "-y", (x, yy - 0.0, T + 7), rrect(2.2, 5, 0.4), 0.18, STEEL, 0.08)

# ---- underneath: card slot with a card in it, and solder tails
box(0.3, 13.5, 21.6, 35.4, B - 1.45, B, STEEL, 0.25); prism("-z", (0, 0, B - 1.45), [(0.8, -34), (4.4, -34), (4.4, -23), (0.8, -23)], 0.06, WELL, 0)
box(-2.0, 11, 23, 34, B - 1.15, B - 0.35, BLACK, 0.2)
for y0, n in ((41, 4), (23, 4)):
    for i in range(n):
        for x in (72, 74.6): lathe("-z", (x, y0 + 2 + i * 3, B), [(0.8, 0), (0.5, 0.7), (0, 1.5)], TIN, 8)
for i in range(8): lathe("-z", (70 + (i % 2) * 2.5, 5.5 + i * 1.27, B), [(0.8, 0), (0.5, 0.7), (0, 1.5)], TIN, 8)
finish("pi-board", arg("--out"), arg("--renders"), cull=True)
