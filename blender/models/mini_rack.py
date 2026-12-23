"""An imaginary open 10-inch mini rack (KEV-561), 10U, built from real products, with no maker's names on them:
- Frame: DeskPi RackMate T1 (silver posts, 280 wide, 33 mm handles, slotted black top), drawn 10U high, between the real T1 (8U) and T2 (12U); smoked side sheets left off so
  the wiring shows. Black 12-port patch panel, slotted panel with two 80 mm fans, and shelf in the style of its accessories.
- Switch: UniFi Switch Ultra, 202.9 x 76 x 33, seven sockets 22.8 apart, in a 1U bracket. Router on top: UniFi Express 7, 117 x 117 x 42.5.
- Raspberry Pi 5 in a Flirc case, 94 x 66 x 28. Gold box 150 x 150 x 50.5 (NVIDIA's DGX Spark data), silver box 197 x 197 x 95 (Apple's Mac Studio data).
Our own: the LED panel with the two dogs, the power strip, and how it is all wired. Sizes are the makers'; details are read off their photos (reference/mini-rack).
Front faces -Y, z is up. The lights that flicker and breathe, and the dogs' walk, are in object-moves.ts. Units mm."""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
ALU = mat("alu", "c6c8cb", metal=1.0, rough=0.36); BLACK = mat("satin", "141517", metal=0.3, rough=0.5); PANEL = mat("satin2", "1b1c1f", metal=0.3, rough=0.5); WELL = mat("well", "050506", rough=0.85); STEEL = mat("steel", "b9bcc0", metal=1.0, rough=0.3)
GOLD = mat("gold", "c3ac7e", metal=1.0, rough=0.38); GOLDD = mat("golddark", "5f5138", metal=0.8, rough=0.55); SILVER = mat("silver", "c9cbce", metal=0.95, rough=0.33); FAN = mat("fan", "34363a", rough=0.42); FRAME = mat("fanframe", "121315", rough=0.6)
UNIFI = mat("unifi", "e6e7e8", rough=0.42); RUBBER = mat("rubber", "141517", rough=0.75); PRINT = mat("print", "b9bcc0", rough=0.6); SCREW = mat("screw", "2c2e31", metal=0.9, rough=0.35)
NET = mat("cablenet", "aeb2b7", rough=0.5); BLUE = mat("cableblue", "2b5a90", rough=0.5); CORD = mat("cord", "1a1b1d", rough=0.55)
U1, UH, F, D = 22.0, 44.45, -112.0, 116.0                         # bottom of unit 1, one unit, the rails' front face, half the depth behind
def u(n): return U1 + UH * (n - 1)
TOP = u(11)                                                      # upper edge of unit 10

def dark(axis, c, outline):
    """A flat dark shape just above a surface: a slot too small to be worth cutting."""
    f, bm = frame(axis, c), bmesh.new(); bm.faces.new([bm.verts.new(f(a, b, 0.1)) for a, b in outline]); _obj(bm, WELL, recalc=False)

# ===== frame: four aluminium posts, floor and slotted top, side rails, handles, feet =====
W = 140.0
for sx in (-1, 1):
    for y0, y1 in ((F, F + 18), (D - 18, D)):
        prism("+z", (sx * (W + 111.5) / 2, (y0 + y1) / 2, 9), rrect(W - 111.5, 18, 3.5, 4), TOP - 1, ALU, 0.5)
    for z0, z1 in ((9, 21), (TOP - 4, TOP + 8)): box(min(sx * 137, sx * 125), max(sx * 137, sx * 125), F + 16, D - 16, z0, z1, ALU, 0.8)
    for y in (F + 12, D - 12): lathe("-z", (sx * 128, y, 9), [(8, 0), (8, 7.4), (7.2, 9), (0, 9)], RUBBER, 24)
    for k in range(30): dark("-y", (sx * 133.6, F, u(1) + 7.4 + 14.82 * k), [(1.9 * math.cos(TAU * i / 10), 1.9 * math.sin(TAU * i / 10)) for i in range(10)])      # the row of small holes beside the panels
    for y in (F + 9, D - 9): lathe("+z", (sx * 126, y, TOP + 11.4), [(4.4, 0), (4.4, 0.9), (3.4, 1.8), (1.9, 2.0), (1.9, 0.9), (0, 0.9)], SCREW, 18)
    # the handle: one bent flat bar, with a foot at each end
    prof = [(-66, 0), (-66, 5), (-55, 8), (-43, 29), (-37, 33), (37, 33), (43, 29), (55, 8), (66, 5), (66, 0), (52, 0), (39, 23), (34, 26), (-34, 26), (-39, 23), (-52, 0)]
    prism("+x", (sx * 126 - 8, 2, TOP + 11), prof, 16, ALU, 0.9)
box(-125, 125, F + 1, D - 1, 9.5, 13, BLACK, 0.8); box(-W, W, F, D, TOP + 8, TOP + 11.4, BLACK, 0.8)
for j in range(8):                                               # slots in the top
    for i in range(12):
        x, y = -104 + 18.9 * i, F + 26 + 25 * j
        if abs(x) > 62 or abs(y) > 62: dark("+z", (x, y, TOP + 11.4), rrect(12.5, 4.6, 2.2, 2))
def plate(n, units, m=PANEL):
    """A front plate with its screws; returns it, for cutting into."""
    z0, z1 = u(n) + 0.4, u(n + units) - 0.4; o = prism("-y", (0, F - 0.3, (z0 + z1) / 2), rrect(253.6, z1 - z0, 1.6, 4), 2.0, m, 0.4)
    for sx in (-1, 1):
        for z in (z0 + 6, z1 - 6):
            dark("-y", (sx * 118.6, F - 2.3, z), rrect(12.5, 6.6, 3.2, 3))      # the slot in the plate's ear, and the screw in it
            lathe("-y", (sx * 118.6, F - 2.3, z), [(4.5, 0), (4.5, 0.8), (3.6, 2.0), (2.0, 2.3), (2.0, 1.0), (0, 1.0)], SCREW, 20)
    return o
FP = F - 2.3                                                     # front of a plate
def rect(w, h): return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]

def run(pts, r, m, seg=8, step=9.0):
    """A cable through all these points, smooth."""
    P = [Vector(p) for p in pts]; Q = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]; n = max(3, int((c - b).length / step))
        for k in range(n): t = k / n; Q.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    Q.append(P[-1]); rings, side = [], None
    for i, q in enumerate(Q):
        d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); side = (side - d * side.dot(d)).normalized() if side else d.orthogonal().normalized(); up = d.cross(side)
        rings.append([q + (side * math.cos(TAU * j / seg) + up * math.sin(TAU * j / seg)) * r for j in range(seg)])
    return loft(rings, m, 60)
def plug(axis, x, y, z, m):
    """A network plug's boot, coming out of a socket along `axis`."""
    s_ = -1 if axis == "-y" else 1; box(x - 5.7, x + 5.7, min(y, y + s_ * 7), max(y, y + s_ * 7), z - 4.2, z + 3.6, m, 0.8); lathe(axis, (x, y + s_ * 6.8, z), [(3.6, 0), (3.4, 4), (2.6, 9), (0, 9.4)], m, 14)

LAMPS = {}                                                       # name -> parts: each becomes a node; object-moves.ts lights them
PICTURE = picture([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)], [(0, 0, 0)] * 3).data.materials[0]; o = PARTS.pop(); bpy.data.objects.remove(o)
OFFC = {"green": "16331d", "amber": "3a2a12", "white": "4a4c50", "blue": "1d3a5c"}
def lamp(kind, x, y, z, w=4.2, h=2.6):
    """One little light, off. All of one kind (link, activity, breathing) and colour are one part."""
    kind, color = kind.split("-"); bm = bmesh.new(); bm.faces.new([bm.verts.new((x + a, y, z + b)) for a, b in rrect(w, h, min(w, h) * 0.35, 2)]); bm.normal_update()
    if bm.faces[:][0].normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    o = _obj(bm, PICTURE, recalc=False); c = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k in range(len(o.data.vertices)): c.data[k].color = (*srgb(OFFC[color]), 1)
    LAMPS.setdefault(f"lamps-{kind}-{color}", []).append(o)

# ===== unit 10: patch panel with twelve sockets; unit 9: the white switch in its bracket =====
pp, sw = plate(10, 1), plate(9, 1); ZP, ZS = u(10) + 19, u(9) + 21.5
PX = [-90.75 + 16.5 * i for i in range(12)]; SX = [-68.3 + 22.77 * i for i in range(7)]; USED = [1, 3, 4, 5, 7, 8, 10]
cut(pp, *[prism("-y", (x, F + 6, ZP), rect(12.4, 13.0), 12, WELL, 0) for x in PX])
for i, x in enumerate(PX):
    box(x - 6.6, x + 6.6, F + 3.6, F + 5, ZP - 7, ZP + 7, WELL, 0); label(str(i + 1), 4.4, PRINT, "-y", (x, FP - 0.2, ZP + 13), res=1)
    for a, b, c, d in ((-6.2, -5.7, -6.5, 6.5), (5.7, 6.2, -6.5, 6.5), (-6.2, 6.2, 6.0, 6.5), (-6.2, 6.2, -6.5, -6.0)): box(x + a, x + b, F - 1.6, F + 4, ZP + c, ZP + d, FRAME, 0)
box(-101, 101, F + 4.8, F + 26, ZP - 10, ZP + 10, FRAME, 1.0)
cut(sw, prism("-y", (0, F + 4, ZS), rrect(205, 34.6, 4, 4), 9, WELL, 0))
def us(g, z, r=15): return [(x, y + F - 2.6 + 38, z) for x, y in rrect(202.9 - 2 * g, 76 - 2 * g, r - g * 0.6, 8)]
Z0 = ZS - 16.5; ubody = loft([us(5, Z0), us(4.6, Z0 + 0.4), us(0.2, Z0 + 6.4), us(0, Z0 + 7), us(0, Z0 + 30.6), us(0.6, Z0 + 32.2), us(2.2, Z0 + 33)], UNIFI, 40); FS = F - 2.6
cut(ubody, *[prism("-y", (x, FS + 9, ZS + 1), rect(15.6, 13.4), 12, WELL, 0) for x in SX])
for x in SX:
    box(x - 8, x + 8, FS + 8, FS + 9.5, ZS - 6, ZS + 8, WELL, 0)
    for a, b, c, d in ((-8.6, -7.0, -6.6, 8.6), (7.0, 8.6, -6.6, 8.6), (-8.6, 8.6, 7.2, 8.6), (-8.6, 8.6, -6.6, -5.4)): box(x + a, x + b, FS - 0.3, FS + 8, ZS + c, ZS + d, STEEL, 0)
    lamp("busy-amber", x - 5.3, FS - 0.1, ZS + 5.6, 2.8, 2.4); lamp("link-green", x + 5.3, FS - 0.1, ZS + 5.6, 2.8, 2.4)
lamp("steady-blue", -84.6, FS - 0.1, ZS + 1, 2.6, 2.6)
box(-108, 108, F + 0.2, F + 86, u(9) + 1.6, u(9) + 3.2, PANEL, 0.3)      # the bracket's floor
for i, (k, x) in enumerate(zip(USED, SX)):                       # slim patch leads, one of them blue
    m = BLUE if i == 6 else NET; a = PX[k]; out = (-27, -30, -26, -31, -28, -30, -27)[i]
    plug("-y", a, FP + 1.5, ZP - 1, m); plug("-y", x, FS + 1.5, ZS - 0.5, m)
    run([(a, FP - 12, ZP - 1), (a, FP - 18, ZP - 2.4), (a * 0.8 + x * 0.2, FP + out - 1, ZP - 11), (a * 0.35 + x * 0.65, FP + out - 3, ZS + 9), (x, FS - 20, ZS - 3.5), (x, FS - 12, ZS - 0.5)], 1.7, m, 10, 4.0)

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

box(-106, 106, F - 0.2, F + 24, u(7) + 4, u(9) - 5, FRAME, 1.0)

# ===== units 6 and 5: slotted panel with two 80 mm fans behind openings cut into it =====
fp = plate(5, 2); ZF = u(6); FANS = {}
def ring(x, r, w):                                               # a flat ring of the plate's own metal
    lathe("-y", (x, FP + 1.6, ZF), [(r - w / 2, 0), (r + w / 2, 0), (r + w / 2, 1.3), (r + w / 2 - 0.3, 1.6), (r - w / 2 + 0.3, 1.6), (r - w / 2, 1.3), (r - w / 2, 0)], PANEL, 56, 30)
for name, x in (("fan-left", -50.0), ("fan-right", 50.0)):
    cut(fp, disc("-y", (x, F + 5, ZF), 38.5, 12, PANEL, 0, 64))
    lathe("-y", (x, F, ZF), [(38.1, 1.4), (38.1, 0.0), (39.3, -2), (39.3, -24)], FRAME, 64, 30); lathe("-y", (x, F, ZF), [(39.6, -24), (0, -24)], WELL, 48)
    cut(box(x - 40, x + 40, F + 0.3, F + 27, ZF - 40, ZF + 40, FRAME, 1.5), disc("-y", (x, F + 24.6, ZF), 39.6, 30, FRAME, 0, 64))      # its square body, closed at the back
    for a in (45, 135, 225, 315):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); lathe("-y", (x + 50.5 * c, FP, ZF + 50.5 * s_), [(3.2, 0), (3.2, 0.7), (2.4, 1.5), (1.4, 1.6), (1.4, 0.7), (0, 0.7)], SCREW, 16)
        hull([(x + r * c + w * -s_, y, ZF + r * s_ + w * c) for r in (12, 39.5) for w in (-1.6, 1.6) for y in (FP + 0.1, FP + 1.5)], PANEL, 0.2, 1)
    for r in (12.5, 21.5, 30.5): ring(x, r, 2.4)
    n0 = len(PARTS)
    lathe("-y", (x, F + 4, ZF), [(15.5, -16), (15.5, 0), (14.6, 1.2), (0, 1.4)], FAN, 40, 30); lathe("-y", (x, F + 4, ZF), [(10.5, 1.3), (10.5, 1.5), (0, 1.55)], PANEL, 32)
    for b in range(7):                                           # blades: each a thin twisted sheet, swept back
        rows = []
        for s in range(8):
            r = 14.5 + 23.6 * s / 7; mid = TAU * b / 7 + 0.35 * (s / 7) ** 1.4; wide = 0.62 - 0.1 * s / 7; pitch = 13.0 - 4.5 * s / 7; ring_ = []
            for side in (1, -1):
                for t in ((-1, -0.35, 0.35, 1) if side > 0 else (1, 0.35, -0.35, -1)): a = mid + wide * t / 2; ring_.append((x + r * math.cos(a), F + 11 + pitch * t / 2 + side * 0.55, ZF + r * math.sin(a)))
            rows.append(ring_)
        loft(rows, FAN, 40)
    FANS[name] = (PARTS[n0:], (x, F + 11, ZF))
for x0, n in ((-101.4, 3), (-6.0, 3), (90.2, 3)):
    for i in range(n):
        for z in (-23, 0, 23): dark("-y", (x0 + 5.8 * i, FP, ZF + z), rrect(3.2, 18, 1.5, 3)) if abs(x0 + 5.8 * i) > 88 or abs(z) > 1 else None

# ===== units 4 and 3: a shelf with the Pi in its metal case, and the small gold box =====
SH = u(3) + 5
box(-110, 110, F - 2.2, D - 28, SH - 1.6, SH, PANEL, 0.4); box(-126.8, 126.8, F - 2.3, F - 0.3, u(3) + 0.4, SH + 1.4, PANEL, 0.4)
for sx in (-1, 1):
    hull([(sx * x, y, z) for x in (109, 110.6) for y, z in ((F, SH - 1), (F, SH + 14), (F + 120, SH + 3), (F + 120, SH - 1))], PANEL, 0.3)      # its folded sides
    prism("-y", (sx * 118.6, F - 0.3, SH + 5), rrect(16.4, 20, 1.5, 3), 2.0, PANEL, 0.4); lathe("-y", (sx * 118.6, F - 2.3, SH + 8), [(4.5, 0), (4.5, 0.8), (3.6, 2.0), (2.0, 2.3), (2.0, 1.0), (0, 1.0)], SCREW, 20)
GX, GW, GH = 32.0, 150.0, 50.5; GF = F + 6; GZ = SH + 2 + GH / 2
gold = prism("-y", (GX, GF + 150, GZ), rrect(GW, GH, 5, 5), 149, GOLD, 1.0, 2)
prism("-y", (GX, GF + 1.2, GZ), rrect(GW - 44, GH - 5, 2, 3), 0.8, GOLDD, 0)      # the middle of its front is open metal foam: pores of many sizes
for sx in (-1, 1): prism("-y", (GX + sx * (GW / 2 - 11), GF + 1.1, GZ), rrect(12, GH - 13, 5.5, 6), 0.35, GOLDD, 0)      # hand holds in both ends
import random; rnd = random.Random(4)
bm = bmesh.new()
for j in range(17):
    for i in range(40):
        x = GX - (GW - 47) / 2 + (i + 0.5 * (j % 2)) * 2.62 + rnd.uniform(-0.45, 0.45); z = GZ - (GH - 9) / 2 + j * 2.56 + rnd.uniform(-0.4, 0.4); r = rnd.uniform(0.95, 1.45); n = 6; a0 = rnd.uniform(0, 1)
        if abs(x - GX) > (GW - 47) / 2: continue
        o_ = [bm.verts.new((x + r * math.cos(a0 + TAU * k / n), GF + 0.1, z + r * math.sin(a0 + TAU * k / n))) for k in range(n)]; c_ = bm.verts.new((x + 0.3, GF - 0.6, z + 0.25))
        for k in range(n): bm.faces.new((o_[k], o_[(k + 1) % n], c_))
bm.normal_update(); bad = [f for f in bm.faces if f.normal.y > 0]
if bad: bmesh.ops.reverse_faces(bm, faces=bad)
_obj(bm, GOLD, angle=20, recalc=False)                           # small raised grains with the dark sheet showing between them
for x in (GX - 60, GX + 60): box(x - 10, x + 10, GF + 10, GF + 140, SH, SH + 2.2, RUBBER, 0.3)
# the Pi's case: a plain aluminium block with a soft black lid and base. Network left, USB 3 (blue) in the middle, USB 2 right
PX0, PW, PD, PH = -77.0, 66.0, 94.0, 28.0; PF = F + 4; PZ = SH + 0.6
def pc(g, z, r=5): return [(PX0 + a, PF + PD / 2 + b, PZ + z) for a, b in rrect(PW - 2 * g, PD - 2 * g, r - g * 0.6, 6)]
shell_ = loft([pc(0.6, 2.4), pc(0, 2.9), pc(0, 25.8), pc(0.35, 26.6), pc(1.3, 27.0)], ALU, 35); loft([pc(1.2, 0), pc(0.9, 0.3), pc(0.9, 2.6)], RUBBER, 35); loft([pc(1.9, 26.6), pc(1.9, 27.5), pc(2.4, 28.0)], RUBBER, 35)
HOLES = [(-18.4, 11.6, 16.0, 14.4)] + [(x, z, 14.4, 6.0) for x in (0.6, 18.6) for z in (8.2, 16.2)]
cut(shell_, *[prism("-y", (PX0 + x, PF + 8, PZ + z), rrect(w, h, 0.7, 2), 12, WELL, 0) for x, z, w, h in HOLES])
box(PX0 - 29, PX0 + 29, PF + 7, PF + 8, PZ + 3.4, PZ + 21, WELL, 0)
for x, z, w, h in HOLES[1:]: box(PX0 + x - 5.6, PX0 + x + 5.6, PF + 1.6, PF + 7.5, PZ + z - 0.4, PZ + z + 1.5, mat("usbblue", "1a4fa8", rough=0.4) if x < 5 and z < 9 or x < 5 else FRAME, 0.1, 1)
lamp("link-green", PX0 - 24.4, PF + 0.9, PZ + 17.6, 2.4, 1.6); lamp("busy-amber", PX0 - 12.4, PF + 0.9, PZ + 17.6, 2.4, 1.6)

# ===== units 2 and 1: the silver computer, on the floor plate =====
def sq(g, z, r=35): return [(x, y + 0, z) for x, y in rrect(197 - 2 * g, 197 - 2 * g, r - g, 14)]
CY = F + 4 + 98.5
loft([[(x, y + CY, z) for x, y, z in ring_] for ring_ in (sq(9, 13, 35), sq(9, 16.5, 35), sq(1.4, 17, 35), sq(0.3, 17.8), sq(0, 19.2), sq(0, 105), sq(0.4, 106.8), sq(1.6, 107.9), sq(3, 108))], SILVER, 40)
FY = CY - 98.5
for x in (-52, -34): prism("-y", (x, FY + 0.2, 42), rrect(9.4, 3.4, 1.65, 6), 0.3, WELL, 0)
prism("-y", (-4, FY + 0.2, 42), rrect(25, 2.8, 1.2, 4), 0.3, WELL, 0); lamp("breathe-white", 58, FY - 0.15, 42, 3.4, 3.4)

# ===== on top: the white wifi router, a rounded square block with a tiny screen =====
RZ, RY = TOP + 11.4, -8.0
def rt(g, z, r=22): return [(x, y + RY, RZ + z) for x, y in rrect(117 - 2 * g, 117 - 2 * g, r - g * 0.6, 10)]
loft([rt(8, 0.4), rt(7.6, 0.8), rt(0.4, 7.4), rt(0, 8.2), rt(0, 40.4), rt(0.5, 41.8), rt(1.8, 42.5)], UNIFI, 40); RF = RY - 58.5
prism("-y", (0, RF + 0.1, RZ + 25), rrect(22, 10, 4.9, 8), 0.3, WELL, 0)
def tiny(x0, x1, z0, z1, h): a = [(x0, RF - 0.35, RZ + z0), (x1, RF - 0.35, RZ + z0), (x1, RF - 0.35, RZ + z1), (x0, RF - 0.35, RZ + z1)]; picture(a, [(0, 1, 2, 3)], [srgb(h)] * 4, [PICTURE])
tiny(-6.5, 6.5, 21.6, 28.4, "10265c"); [tiny(-5.4 + 3 * i, -3.6 + 3 * i, 22.6, 23.6 + h, "7fb2ff") for i, h in enumerate((0.8, 2.2, 1.4, 3.4))]

# ===== wiring. Network leads (grey) gather up the right back post to the patch panel; power leads (black) go to a strip on that post =====
SY = D - 24.0; SXX = 97.0
box(80, 110, SY, D - 3, 122, 326, PANEL, 2.5); OUT = [140 + 33 * i for i in range(6)]
for z in OUT:                                                    # its sockets, each with a plug in it
    prism("-y", (95, SY - 0.02, z), rrect(24, 27, 3, 4), 0.1, WELL, 0); box(84, 106, SY - 21, SY + 0.5, z - 10, z + 10, CORD, 2.4); lathe("-y", (95, SY - 20.8, z), [(4.4, 0), (3.9, 6), (2.6, 11), (0, 11.4)], CORD, 14)
def power(i, *pts): z = OUT[i]; run([(95, SY - 30, z), (96, SY - 40, z - 3), *pts], 2.3, CORD)
BACKP = F + 26                                                   # the patch panel's back
def net(k, *pts, m=NET): x = PX[k]; plug("+y", x, BACKP - 2, ZP, m); run([*pts, (x + 1.5, BACKP + 28, ZP + 1), (x, BACKP + 12, ZP)], 1.9, m)
TX = lambda i: 121 + 4.3 * (i % 3) - 4; TY = lambda i: 78 + 4.3 * (i // 3)      # places in the bundle
def up(i, z0): return [(TX(i), TY(i), z) for z in (z0, 250, 330, ZP - 45)] + [(TX(i) - 6, TY(i) - 9, ZP - 9)]
GB, SB, PB = GF + 150, FY + 197, PF + PD                         # backs of the gold box, the silver computer, and the Pi
plug("+y", 62, GB - 1, SH + 15, NET); net(9, (62, GB + 11, SH + 15), (72, GB + 24, SH + 18), (94, 62, SH + 40), *up(0, 200))
plug("+y", 20, GB - 1, SH + 15, NET); net(6, (20, GB + 11, SH + 15), (40, GB + 27, SH + 20), (92, 66, SH + 52), *up(3, 215))
run([(48, SB - 1, 46), (50, SB + 9, 47), (72, SB + 11, 70), (90, SB + 2, 112), (TX(1), TY(4), 150)] + up(1, 200)[1:] + [(PX[11] + 1.5, BACKP + 28, ZP + 1), (PX[11], BACKP + 12, ZP)], 1.9, NET); plug("+y", PX[11], BACKP - 2, ZP, NET); plug("+y", 48, SB - 3, 46, NET)
# the Pi's network lead leaves its front, bends round the left post, and climbs behind it
plug("-y", PX0 - 18.4, PF + 1.5, PZ + 11.4, NET); run([(PX0 - 18.4, PF - 11, PZ + 11.4), (PX0 - 19.5, PF - 17, PZ + 10.4), (PX0 - 31, PF - 25, PZ + 14), (PX0 - 54, PF - 22, PZ + 24), (-143, F - 2, PZ + 38), (-143, F + 26, PZ + 58), (-122, F + 44, 230), (-112, F + 52, 300), (-110, F + 56, 380), (PX[0] - 6, BACKP + 30, ZP - 3), (PX[0], BACKP + 12, ZP)], 1.9, NET); plug("+y", PX[0], BACKP - 2, ZP, NET)
# router: down the back, one lead to the switch's back, one to the patch panel
RB = RY + 58.5
plug("+y", 12, RB - 1, RZ + 18, BLUE); run([(12, RB + 11, RZ + 18), (14, RB + 26, RZ + 15), (20, D - 6, RZ + 5), (24, D + 6, TOP + 2), (30, D - 4, ZS + 40), (50, F + 118, ZS + 6), (78, F + 100, ZS), (78, F + 84, ZS)], 1.9, BLUE); plug("+y", 78, F + 72, ZS, BLUE)
plug("+y", 30, RB - 1, RZ + 18, NET); run([(30, RB + 11, RZ + 18), (33, RB + 28, RZ + 14), (40, D - 5, RZ + 4), (44, D + 6, TOP), (46, D - 10, ZP + 4), (PX[8] + 2, BACKP + 40, ZP + 2), (PX[8], BACKP + 12, ZP)], 1.9, NET); plug("+y", PX[8], BACKP - 2, ZP, NET)
# power
power(0, (90, SY - 34, 126), (60, SB + 6, 116), (10, SB + 11, 90), (-8, SB + 8, 60), (-10, SB - 1, 52))
power(1, (92, SY - 44, 166), (70, GB + 26, 158), (46, GB + 18, 150), (44, GB - 1, 146))
power(2, (88, SY - 48, 196), (40, SY - 40, 188), (-60, SY - 46, 176), (-126, 40, 166), (-136, PB - 14, PZ + 12), (-122, PB - 16, PZ + 9), (PX0 - PW / 2 + 1, PB - 16, PZ + 9))
power(3, (92, SY - 46, 246), (66, 20, 262), (58, F + 48, 300), (58, F + 23, 306))
power(4, (100, SY - 46, 284), (104, 26, 340), (60, F + 104, ZS - 6), (-72, F + 96, ZS), (-82, F + 72, ZS))
power(5, (100, SY - 42, 330), (96, D - 34, 400), (70, D + 5, TOP - 6), (-10, D + 6, TOP + 6), (-14, D - 14, RZ + 8), (-12, RB + 14, RZ + 18), (-12, RB - 1, RZ + 18))
for x in (-50, 50): run([(x + 30, F + 26, ZF - 30), (x + 34, F + 40, ZF - 34), (84, F + 60, ZF - 20), (104, 20, ZF - 6), (104, 50, ZF + 40)], 1.3, CORD, 6)
run([(94, D - 8, 123), (94, D - 5, 90), (96, D - 2, 40), (96, D + 6, 12), (96, D + 10, 3)], 3.0, CORD)      # out to the wall
for z in (232, 300, 366): prism("+z", (TX(1), TY(0) + 2.2, z), rrect(17, 13, 4.5, 4), 9, RUBBER, 0.8)      # cloth ties

MOVING = SCREEN + sum(LAMPS.values(), []) + [o for p, _ in FANS.values() for o in p]; M = "mini-rack"
print("MODEL lights:", {k: len(v) for k, v in LAMPS.items()}, "panel middle", [0, FP - 0.62, round(ZL, 2)])
if __name__ != "mini_rack": finish(M, arg("--out"), arg("--renders"), cull=True, views=(("site", (0.0, -0.62, 0.78)), ("row", (0.3, -1, 0.1)), ("front", (0, -1, 0.02), (0, F, 250), 190), ("up", (0.45, -1, 0.15), (0, F, 440), 140), ("mid", (0.25, -1, 0.1), (0, F, 270), 120), ("lowf", (0.45, -1, 0.2), (20, F, 120), 120), ("back", (0.7, 1, 0.3)), ("sideon", (1, -0.35, 0.15))),
    groups={M: ([o for o in PARTS if o not in MOVING], (0, 0, 0), None), "screen": (SCREEN, (0, FP - 0.62, ZL), M), **{k: (p, c, M) for k, (p, c) in FANS.items()}, **{k: (p, (0, F, 0), M) for k, p in LAMPS.items()}})
