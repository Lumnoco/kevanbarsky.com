"""An imaginary open 10-inch mini rack (KEV-561), 10U; no maker's names. From the top: wifi router, patch panel, 8-port switch, LED panel with the two dogs,
two 80 mm fans, a small gold AI box beside a Raspberry Pi stood on edge, and a silver desktop computer on the floor plate.
Rack: 254 mm front plates, 236.5 mm between screws, 222 mm clear, 44.45 mm a unit (the usual 10-inch figures). Gold box 150 x 150 x 50.5 (NVIDIA's DGX Spark
data), silver box 197 x 197 x 95 (Apple's Mac Studio data), Pi 85 x 56. Router, switch, frame, and all the details are our own design.
Front faces -Y, z is up. The lights that flicker and breathe, and the dogs' walk, are in object-moves.ts. Units mm."""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
BLACK = mat("satin", "1a1b1d", metal=0.35, rough=0.45); PANEL = mat("satin2", "232427", metal=0.3, rough=0.5); WELL = mat("well", "060607", rough=0.8); STEEL = mat("steel", "b9bcc0", metal=1.0, rough=0.3)
GOLD = mat("gold", "d9c49a", metal=0.95, rough=0.36); GOLDD = mat("golddark", "84704a", metal=0.8, rough=0.55); SILVER = mat("silver", "c9cbce", metal=0.95, rough=0.33); FAN = mat("fan", "a98f74", rough=0.5); FRAME = mat("fanframe", "4b3b30", rough=0.6)
PCB = mat("pcb", "145c2c", rough=0.45); WHITE = mat("white", "dcdcd8", rough=0.45); RUBBER = mat("rubber", "141517", rough=0.75); PRINT = mat("print", "b9bcc0", rough=0.6)
U1, UH, F, D = 22.0, 44.45, -112.0, 116.0                         # bottom of unit 1, one unit, the rails' front face, half the depth behind
def u(n): return U1 + UH * (n - 1)
TOP = u(11)                                                      # upper edge of unit 10

# ===== frame: four posts, floor and top plates, side rails, feet =====
for sx in (-1, 1):
    for y0, y1 in ((F, F + 16), (D - 16, D)): box(min(sx * 127, sx * 111.5), max(sx * 127, sx * 111.5), y0, y1, 9, TOP + 9, BLACK, 1.2)
    for z in (16, TOP + 2): box(min(sx * 124, sx * 116), max(sx * 124, sx * 116), F + 10, D - 10, z - 5, z + 5, BLACK, 0.8)
    for y in (F + 12, D - 12): lathe("-z", (sx * 116, y, 9), [(8, 0), (8, 7.4), (7.2, 9), (0, 9)], RUBBER, 24)
    for n in range(10):                                          # screw holes up the front posts; the ones in use get a screw below
        for k in (6.35, 22.2, 38.1): prism("-y", (sx * 118.25, F - 0.02, u(n + 1) + k), rrect(4.2, 4.2, 0.4, 1), 0.12, WELL, 0)
box(-127, 127, F, D, 9.5, 13, BLACK, 0.8); box(-127, 127, F, D, TOP + 6, TOP + 10, BLACK, 1.2)
def plate(n, units, m=PANEL):
    """A front plate with its four screws; returns it, for cutting into."""
    z0, z1 = u(n) + 0.4, u(n + units) - 0.4; o = prism("-y", (0, F - 0.3, (z0 + z1) / 2), rrect(253.6, z1 - z0, 2.2, 4), 2.4, m, 0.5)
    for sx in (-1, 1):
        for z in ((z0 + 6, z1 - 6) if units > 1 else ((z0 + z1) / 2,)): lathe("-y", (sx * 118.25, F - 2.6, z), [(4, 0), (4, 1.0), (3, 2.2), (1.7, 2.4), (1.7, 1.2), (0, 1.2)], STEEL, 18)
    return o
FP = F - 2.7                                                     # front of a plate
def rect(w, h): return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]

LAMPS = {}                                                       # name -> parts: each becomes a node; object-moves.ts lights them
PICTURE = picture([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)], [(0, 0, 0)] * 3).data.materials[0]; o = PARTS.pop(); bpy.data.objects.remove(o)
OFFC = {"green": "16331d", "amber": "3a2a12", "white": "4a4c50", "blue": "16283f"}
def lamp(kind, x, y, z, w=4.2, h=2.6):
    """One little light, off. All of one kind (link, activity, breathing) and colour are one part."""
    kind, color = kind.split("-"); bm = bmesh.new(); bm.faces.new([bm.verts.new((x + a, y, z + b)) for a, b in rrect(w, h, min(w, h) * 0.35, 2)]); bm.normal_update()
    if bm.faces[:][0].normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    o = _obj(bm, PICTURE, recalc=False); c = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k in range(len(o.data.vertices)): c.data[k].color = (*srgb(OFFC[color]), 1)
    LAMPS.setdefault(f"lamps-{kind}-{color}", []).append(o)

# ===== units 10 and 9: patch panel and switch, joined by short coloured cables =====
pp, sw = plate(10, 1), plate(9, 1, BLACK); ZP, ZS = u(10) + 23, u(9) + 17
PX = [-84 + 24 * i for i in range(8)]
def socket(o, x, z):
    cut(o, prism("-y", (x, F + 3, z), rect(14.6, 12.4), 9, WELL, 0)); box(x - 7.6, x + 7.6, F + 6, F + 9, z - 6.6, z + 6.6, WELL, 0)
    for a, b, c, d in ((-7.6, -7.2, -6.6, 6.6), (7.2, 7.6, -6.6, 6.6), (-7.6, 7.6, -6.6, -6.1), (-7.6, 7.6, 6.1, 6.6)): box(x + a, x + b, F - 2.0, F + 7, z + c, z + d, WELL, 0)
for x in PX: socket(pp, x, ZP); socket(sw, x, ZS)
for i, x in enumerate(PX): prism("-y", (x, FP, ZP + 13.5), rrect(13, 4.4, 0.8, 2), 0.25, WHITE, 0)
CABLES = ("d8392f", "e8842c", "efc53a", "3fae5a", "2f86d8", "7d55c7", "e9e9e6", "24b3b3")
for i, (x, h) in enumerate(zip(PX, CABLES)):
    m = mat(f"cable{i}", h, rough=0.5)
    for z in (ZP, ZS): box(x - 5.8, x + 5.8, FP - 9, F + 4, z - 4.2, z + 4.0, m, 1.0)
    out = -25 - 2.5 * (i % 3); sway = (3, -2, 4, -3, 2, -4, 3, -2)[i]
    tube([(x, FP - 8, ZP), (x + sway, FP + out - 6, ZP - 2), (x + sway, FP + out - 6, ZS + 4), (x, FP - 8, ZS)], 2.7, m, 10, 16)
for x in PX: lamp("link-green", x - 4, FP - 0.18, ZS + 13.8, 5, 3.2); lamp("busy-amber", x + 4, FP - 0.18, ZS + 13.8, 5, 3.2)
lamp("steady-green", 101, FP - 0.18, ZS + 13.8, 4, 3.2)

# ===== units 8 and 7: LED panel. One square per light, coloured as the dogs stand =====
led = plate(7, 2, BLACK); DOGS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../maps/dogs.json"))); C, R = DOGS["cols"], DOGS["rows"]
STEP, DOT, ZL = 2.2, 1.75, u(8)                                  # its middle
prism("-y", (0, FP + 0.05, ZL), rrect(C * STEP + 5, min(R * STEP + 3, 86.5), 1.5, 3), 0.5, WELL, 0.15, 1)
V, Q, K = [], [], []
for j in range(R):
    for i in range(C):
        x, z = (i - (C - 1) / 2) * STEP, ZL + ((R - 1) / 2 - j) * STEP; k = len(V); h = DOT / 2
        V += [(x - h, FP - 0.62, z - h), (x + h, FP - 0.62, z - h), (x + h, FP - 0.62, z + h), (x - h, FP - 0.62, z + h)]; Q.append((k, k + 1, k + 2, k + 3)); K += [srgb(DOGS["colors"][j * C + i])] * 4
SCREEN = [picture(V, Q, K, [PICTURE])]

# ===== units 6 and 5: two 80 mm fans behind round openings with wire guards =====
fp = plate(5, 2); ZF = u(6); FANS = {}
for name, x in (("fan-left", -52.0), ("fan-right", 52.0)):
    cut(fp, disc("-y", (x, F + 5, ZF), 39.5, 12, PANEL, 0, 64))
    lathe("-y", (x, F - 0.4, ZF), [(42.6, 2.7), (41.4, 2.7), (39.6, 1.2), (39.4, 0.0), (39.4, -26)], FRAME, 64, 30)      # the frame, seen inside the opening
    lathe("-y", (x, F, ZF), [(39.6, -25), (0, -25)], WELL, 48)
    for a in (45, 135, 225, 315):
        a = math.radians(a); lathe("-y", (x + 50.5 * math.cos(a), FP, ZF + 50.5 * math.sin(a)), [(3, 0), (3, 0.8), (2.2, 1.6), (0, 1.7)], STEEL, 16)
    n0 = len(PARTS)
    lathe("-y", (x, F + 4, ZF), [(15.5, -16), (15.5, 0), (14.6, 1.2), (0, 1.4)], FAN, 40, 30); lathe("-y", (x, F + 4, ZF), [(8, 1.42), (0, 1.5)], WHITE, 32)
    for b in range(7):                                           # blades: each a thin twisted sheet, swept back
        rows = []
        for s in range(8):
            r = 14.5 + 23.6 * s / 7; mid = TAU * b / 7 + 0.35 * (s / 7) ** 1.4; wide = 0.62 - 0.1 * s / 7; pitch = 13.0 - 4.5 * s / 7; ring_ = []
            for side in (1, -1):
                for t in ((-1, -0.35, 0.35, 1) if side > 0 else (1, 0.35, -0.35, -1)): a = mid + wide * t / 2; ring_.append((x + r * math.cos(a), F + 11 + pitch * t / 2 + side * 0.55, ZF + r * math.sin(a)))
            rows.append(ring_)
        loft(rows, FAN, 40)
    FANS[name] = (PARTS[n0:], (x, F + 11, ZF))
    for r in (12, 21, 30, 38): 
        bm = bmesh.new(); N, S_ = 48, 5; G = [[bm.verts.new((x + (r + 0.75 * math.cos(TAU * k / S_)) * math.cos(TAU * i / N), FP - 1.2 + 0.75 * math.sin(TAU * k / S_), ZF + (r + 0.75 * math.cos(TAU * k / S_)) * math.sin(TAU * i / N))) for k in range(S_)] for i in range(N)]
        for i in range(N):
            for k in range(S_): bm.faces.new((G[i][k], G[(i + 1) % N][k], G[(i + 1) % N][(k + 1) % S_], G[i][(k + 1) % S_]))
        _obj(bm, STEEL, angle=70)
    for a in (45, 135, 225, 315):
        a = math.radians(a); p, q = [Vector((x + r * math.cos(a), FP - 0.4, ZF + r * math.sin(a))) for r in (12, 47)]; tube([p, p.lerp(q, 0.33), p.lerp(q, 0.67), q], 0.8, STEEL, 6, 2)

# ===== units 4 and 3: a shelf with the small gold box, and the Pi stood on edge beside it =====
SH = u(3) + 5
box(-126, 126, F - 2.7, D - 20, SH - 2, SH, PANEL, 0.5); box(-126.5, 126.5, F - 2.8, F - 0.3, u(3) + 0.4, SH + 1, PANEL, 0.4)
for sx in (-1, 1): lathe("-y", (sx * 118.25, F - 2.6, SH - 2.2), [(2.2, 0), (2.2, 1.0), (0, 1.1)], STEEL, 14)
GX, GW, GH = -35.0, 150.0, 50.5; GF = F + 2; GZ = SH + 2 + GH / 2
gold = prism("-y", (GX, GF + 150, GZ), rrect(GW, GH, 5, 5), 149, GOLD, 1.0, 2)
prism("-y", (GX, GF + 1.2, GZ), rrect(GW - 44, GH - 5, 2, 3), 0.8, GOLDD, 0)      # the middle of its front is open metal foam: pores of many sizes
import random; rnd = random.Random(4)
for sx in (-1, 1):                                               # hand holds in both ends
    prism("-y", (GX + sx * (GW / 2 - 11), GF + 1.1, GZ), rrect(12, GH - 13, 5.5, 6), 0.35, GOLDD, 0)
bm = bmesh.new()
for j in range(12):
    for i in range(27):
        x = GX - (GW - 47) / 2 + (i + 0.5 * (j % 2)) * 3.95 + rnd.uniform(-0.7, 0.7); z = GZ - (GH - 9) / 2 + j * 3.72 + rnd.uniform(-0.6, 0.6); r = rnd.uniform(1.1, 1.95); n = 6; a0 = rnd.uniform(0, 1)
        if abs(x - GX) > (GW - 47) / 2: continue
        o_ = [bm.verts.new((x + r * math.cos(a0 + TAU * k / n), GF + 0.1, z + r * math.sin(a0 + TAU * k / n))) for k in range(n)]; c_ = bm.verts.new((x + 0.3, GF - 1.2, z + 0.35))
        for k in range(n): bm.faces.new((o_[k], o_[(k + 1) % n], c_))
bm.normal_update(); bad = [f for f in bm.faces if f.normal.y > 0]
if bad: bmesh.ops.reverse_faces(bm, faces=bad)
_obj(bm, GOLD, angle=20, recalc=False)                           # small raised grains with the dark sheet showing between them
for x in (GX - 60, GX + 60): box(x - 10, x + 10, GF + 10, GF + 140, SH, SH + 2.2, RUBBER, 0.3)
lamp("breathe-white", GX + GW / 2 - 11, GF - 0.05, GZ - GH / 2 + 5.2, 9, 2.4)
# Raspberry Pi 5 on a little bracket: its socket end faces us, so from the side of the board that carries them, network lowest
BX = 58.0; BZ = SH + 5
box(BX - 1.4, BX, F + 6, F + 91, BZ, BZ + 56, PCB, 0.1); box(BX - 12, BX + 24, F + 14, F + 80, SH, SH + 2, PANEL, 0.3); box(BX - 6, BX - 1.4, F + 20, F + 70, SH + 1, BZ + 8, PANEL, 0.4)
def usb(z, m):
    o = box(BX, BX + 16, F + 3, F + 20, z - 6.6, z + 6.6, STEEL, 0.4); 
    for dx in (4.4, 11.6): cut(o, prism("-y", (BX + dx, F + 14, z), rect(5.2, 11.4), 14, WELL, 0)); box(BX + dx - 2.6, BX + dx + 2.6, F + 13.6, F + 14.4, z - 5.7, z + 5.7, WELL, 0); box(BX + dx - 0.9, BX + dx + 0.9, F + 4.5, F + 14, z - 5.0, z + 5.0, m, 0)
eth = box(BX, BX + 13.5, F + 3, F + 24, BZ + 2.2, BZ + 18.2, STEEL, 0.4); cut(eth, prism("-y", (BX + 6.4, F + 14, BZ + 10.2), rect(9.6, 11.8), 14, WELL, 0)); box(BX + 1.6, BX + 11.2, F + 13.6, F + 14.4, BZ + 4.3, BZ + 16.1, WELL, 0)
usb(BZ + 29.1, mat("usbblue", "1a4fa8", rough=0.4)); usb(BZ + 47.0, WELL)
box(BX, BX + 9, F + 30, F + 84, BZ + 6, BZ + 46, SILVER, 0.8)     # its cooler
for i in range(9): box(BX + 9, BX + 13, F + 33 + 5.6 * i, F + 34.6 + 5.6 * i, BZ + 8, BZ + 44, SILVER, 0.2, 1)
lamp("link-green", BX + 3, F + 2.9, BZ + 17.1, 3.6, 2.0); lamp("busy-amber", BX + 10.4, F + 2.9, BZ + 17.1, 3.6, 2.0)

# ===== units 2 and 1: the silver computer, on the floor plate =====
def sq(g, z, r=35): return [(x, y + 0, z) for x, y in rrect(197 - 2 * g, 197 - 2 * g, r - g, 14)]
CY = F + 4 + 98.5
loft([[(x, y + CY, z) for x, y, z in ring_] for ring_ in (sq(9, 13, 35), sq(9, 16.5, 35), sq(1.4, 17, 35), sq(0.3, 17.8), sq(0, 19.2), sq(0, 105), sq(0.4, 106.8), sq(1.6, 107.9), sq(3, 108))], SILVER, 40)
FY = CY - 98.5
for x in (-52, -34): prism("-y", (x, FY + 0.2, 42), rrect(9.4, 3.4, 1.65, 6), 0.3, WELL, 0)
prism("-y", (-4, FY + 0.2, 42), rrect(25, 2.8, 1.2, 4), 0.3, WELL, 0); lamp("breathe-white", 58, FY - 0.15, 42, 4.6, 4.6)

# ===== on top: the wifi router, with four antennas =====
RZ = TOP + 10
def rt(g, z, r=16): return [(x, y - 8, z) for x, y in rrect(212 - 2 * g, 132 - 2 * g, r - g, 6)]
loft([rt(6, RZ + 1.5), rt(2, RZ + 3), rt(0, RZ + 7), rt(0, RZ + 18), rt(3, RZ + 23), rt(9, RZ + 25)], BLACK, 35)
for sx in (-1, 1):
    for y in (-60, 44): lathe("-z", (sx * 88, y, RZ + 2.5), [(7, 0), (7, 2), (6, 2.5), (0, 2.5)], RUBBER, 16)
for i in range(13): box(-60 + 10 * i - 2.6, -60 + 10 * i + 2.6, -50, 36, RZ + 24.6, RZ + 25.5, WELL, 0)
for i, k in enumerate(("steady-green", "link-green", "busy-amber", "busy-amber", "link-green")): lamp(k, -28 + 14 * i, -74.2, RZ + 12.5, 6, 2.6)
TIPS = []
for i, (x, lean) in enumerate(((-96, -0.95), (-42, -0.35), (42, 0.35), (96, 0.95))):
    lathe("+y", (x, 56, RZ + 14), [(5.2, 0), (5.2, 8), (4.4, 9), (0, 9)], BLACK, 20); a = Vector((x, 68, RZ + 14)); d = Vector((math.sin(lean), 0, math.cos(lean)))
    long = (538.5 - RZ - 14 - 3) / math.cos(0.35) if abs(lean) < 0.5 else 62; e = Vector((math.cos(lean), 0, -math.sin(lean)))
    loft([[a + d * h + e * w * math.cos(TAU * k / 12) + Vector((0, t * math.sin(TAU * k / 12), 0)) for k in range(12)] for h, w, t in ((-6, 4.6, 4.6), (4, 5.6, 4.6), (8, 5.6, 3.6), (long - 5, 4.6, 3.0), (long - 1, 3.8, 2.4), (long, 2.4, 1.4))], BLACK, 45)

MOVING = SCREEN + sum(LAMPS.values(), []) + [o for p, _ in FANS.values() for o in p]; M = "mini-rack"
print("MODEL lights:", {k: len(v) for k, v in LAMPS.items()}, "panel middle", [0, FP - 0.62, round(ZL, 2)])
if __name__ != "mini_rack": finish(M, arg("--out"), arg("--renders"), cull=True, views=(("site", (0.0, -0.62, 0.78)), ("row", (0.3, -1, 0.1)), ("front", (0, -1, 0.02), (0, F, 250), 190), ("up", (0.3, -1, 0.1), (0, F, 430), 120), ("mid", (0.25, -1, 0.1), (0, F, 270), 120), ("lowf", (0.3, -1, 0.15), (0, F, 100), 120), ("back", (-0.5, 1, 0.3))),
    groups={M: ([o for o in PARTS if o not in MOVING], (0, 0, 0), None), "screen": (SCREEN, (0, FP - 0.62, ZL), M), **{k: (p, c, M) for k, (p, c) in FANS.items()}, **{k: (p, (0, F, 0), M) for k, p in LAMPS.items()}})
