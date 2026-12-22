"""1000 W plasma PAR light after the Hive Wasp 1000 (the "Plasma 1000" head, B&H 1275502). No brand marks.

  blender -b -P blender/models/plasma_light.py -- --out OUT.glb [--renders DIR] [--tilt 0]
Side view measured off the spec sheet's photometric page, scaled so the front ring is 14 in (352 mm) across;
that makes it 17 in deep, where the sheet says 15.5. Widths come from the B&H three-quarter photo.
No photo of the back was found: only the connector that shows in the side view is modelled there.
It stands on its own skid bars (z = 0) facing -Y, with the yoke locked up and leaning back (--tilt 0: hanging down, as in the photos).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils import Matrix

BODY = mat("body", "151617", rough=0.44)
TRIM = mat("prism", "131415", rough=0.38)
RUBBER = mat("rubber", "121314", rough=0.66)
WELL = mat("well", "050506", rough=0.85)
MIRROR = mat("mirror", "e8ecf0", metal=1, rough=0.07)
RIM = mat("rim", "aebabd", rough=0.08, coat=1.0)
STEEL = mat("steel", "b9bcc0", metal=1, rough=0.26)
MESH = mat("mesh", "d9dcde", metal=0.7, rough=0.35)
CERAMIC = mat("ceramic", "dcd9d2", rough=0.55)
ELEMENT = mat("element", "c8492a", rough=0.3, coat=1.0)
WHITE = mat("white", "eceded", rough=0.55)

DIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/Barlow-Bold.ttf")
AX = 184.0                                                      # height of the light's centre line
def P(px): return (660 - px) * 0.435                            # side-view pixels -> y
def Z(py): return AX + (472 - py) * 0.435                       # and height

def move(o, m): o.data.transform(m); return o
def spin(o, deg):                                               # turn a part made at 3 o'clock round the light's centre line
    c = Matrix.Translation((0, 0, AX)); return move(o, c @ Matrix.Rotation(math.radians(-deg), 4, "Y") @ c.inverted())

def hexes(axis, c, spots, r, w0, w1, m):
    """Many little hexagonal pegs as one part: vent cutters, or their dark floors."""
    f, bm = frame(axis, c), bmesh.new()
    for u, v in spots:
        a, b = [[bm.verts.new(f(u + r * math.sin(TAU * i / 6), v + r * math.cos(TAU * i / 6), w)) for i in range(6)] for w in (w0, w1)]
        bm.faces.new(a); bm.faces.new(b)
        for i in range(6): bm.faces.new((a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i]))
    return _obj(bm, m)
def vents(target, axis, c, spots, r=3.2, depth=3.5):
    if depth > 0.25: cut(target, hexes(axis, c, spots, r, -depth, 2, BODY))
    f, bm = frame(axis, c), bmesh.new()
    for u, v in spots: bm.faces.new([bm.verts.new(f(u + r * math.sin(TAU * i / 6), v + r * math.cos(TAU * i / 6), 0.25 - depth)) for i in range(6)])
    bm.normal_update(); n = f(0, 0, 1) - f(0, 0, 0)
    bmesh.ops.reverse_faces(bm, faces=[x for x in bm.faces if x.normal.dot(n) < 0])
    _obj(bm, WELL, recalc=False)

def screw(axis, c, r=2.6, m=TRIM):
    """Countersunk cross-head screw."""
    lathe(axis, c, [(r, 0), (r - 0.4, 0.7), (0, 0.8)], m, 12)
    for a, b in ((r * 1.05, 0.5), (0.5, r * 1.05)): prism(axis, frame(axis, c)(0, 0, 0.6), [(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)], 0.28, WELL, 0)

# ---- body: side panels, lid, base pan, and the raised block behind the lamp
SIDE = 90.0
main = prism("+x", (-SIDE, 0, 0), [(0, Z(795)), (P(112) - 0.6, Z(795)), (P(49), Z(417)), (0, Z(417))], 2 * SIDE, BODY, 1.2, 2)
box(-SIDE + 1.5, SIDE - 1.5, 2, P(52), Z(420), Z(410), WELL, 0)                        # the dark seam under the lid
prism("+x", (-SIDE, 0, 0), [(0, Z(414.5)), (P(49), Z(414.5)), (P(45), Z(390)), (0, Z(390))], 2 * SIDE, BODY, 1.2, 2)
hull([(sx * x, y, z) for sx in (1, -1) for y in (0, P(510)) for x, z in ((SIDE, Z(391)), (58, Z(290)))], BODY, 2, 3)
hull([(sx * x, y, z) for sx in (1, -1) for y in (3, P(116)) for x, z in ((SIDE - 2, Z(794)), (SIDE - 2, Z(806)), (SIDE - 16, Z(828)))], TRIM, 1.2, 2)
for sx, a in ((1, "+x"), (-1, "-x")):
    s = 1 if a == "+x" else -1                                  # u runs toward +y on the +x side, toward -y on the other
    rows = [(s * P(612), Z(520 + i * 35.5)) for i in range(8)]  # one column by the front edge
    for i in range(9):                                          # and a stepped triangle behind the yoke
        n = [1, 2, 2, 3, 4, 6, 7, 8, 10][i]
        rows += [(s * (P(505) + 8.4 * k + (4.2 if i % 2 else 0)), Z(632 + i * 17.2)) for k in range(n)]
    vents(main, a, (sx * SIDE, 0, 0), rows)
    x = sx * (SIDE - 0.1)
    for px, py, m in ((92, 436, STEEL), (92, 462, STEEL), (184, 436, STEEL), (184, 462, STEEL), (440, 436, TRIM), (562, 440, TRIM), (598, 482, TRIM), (628, 482, TRIM)): screw(a, (x, P(px), Z(py)), m=m)
    screw(a, (x, P(562), Z(403)), 2.2)
    for px, py in ((194, 534), (194, 655), (422, 560), (422, 690)): lathe(a, (x, P(px), Z(py)), [(3, 0), (3, 0.5), (2.3, 0.7), (1.9, 0.2), (0, 0.2)], WELL, 16)
    # lettering ends at the rear edge on one side and starts there on the other
    f0, right = frame(a, (sx * (SIDE + 0.08), P(124), 0)), "RIGHT" if sx > 0 else "LEFT"
    text("PLASMA", 24, WHITE, lambda u, v: f0(u * 1.04, Z(726) + v, 0), (sx, 0, 0), right, font=DIN)
    text("1000", 13.5, WHITE, lambda u, v: f0(u + v * 0.2, Z(763) + v, 0), (sx, 0, 0), right, font=DIN)
    # skid bar
    k, r = sx * 68, 14; y0, y1, zt, zb = P(604), P(168), Z(815), 3.0
    rod = [(y0, zt), (y0, zb + r)] + [(y0 + r - r * math.cos(t), zb + r - r * math.sin(t)) for t in (math.pi / 8 * i for i in range(1, 5))]
    rod += [(y1 - r + r * math.sin(t), zb + r - r * math.cos(t)) for t in (math.pi / 8 * i for i in range(0, 5))] + [(y1, zt)]
    bm = bmesh.new(); rings = []
    for i, (y, z) in enumerate(rod):
        p, q = rod[max(i - 1, 0)], rod[min(i + 1, len(rod) - 1)]; d = Vector((0, q[0] - p[0], q[1] - p[1])).normalized(); n = d.cross(Vector((1, 0, 0)))
        rings.append([bm.verts.new(Vector((k, y, z)) + (Vector((1, 0, 0)) * math.cos(TAU * j / 12) + n * math.sin(TAU * j / 12)) * 3.4) for j in range(12)])
    for p, q in zip(rings, rings[1:]):
        for j in range(12): bm.faces.new((p[j], p[(j + 1) % 12], q[(j + 1) % 12], q[j]))
    _obj(bm, TRIM, angle=60)
    for y in (y0, y1): lathe("-z", (k, y, Z(827)), [(5.5, 0), (5.5, 1.6), (4.8, 2.2), (3.2, 2.2)], TRIM, 18)
vents(main, "-y", (0, 0, 0), [(-66 + 8.4 * k + (4.2 if i % 2 else 0), 76 - 7.4 * i) for i in range(4) for k in range(16)], depth=0.17)   # front face, under the lamp: always in shadow, so just dark shapes

# ---- rear connector for the power supply cable
lathe("+y", (0, P(112) + 4, Z(756)), [(17.5, 0), (17.5, 9), (16.8, 10), (15, 10), (14.6, 5), (0, 5)], STEEL, 36)
knurl_lean("+y", (0, P(112) + 3, Z(756)), 19, 0.8, 30, 0, 6, TRIM)
for i in range(7):
    a = TAU * i / 6; r = 8.5 if i < 6 else 0
    lathe("+y", (r * math.cos(a), P(112) + 9, Z(756) + r * math.sin(a)), [(1.4, 0), (1.4, 3), (0, 3.6)], STEEL, 10)

# ---- carry handle with a honeycomb rubber grip
H = (0, P(510), Z(316))
lathe("+y", H, [(11, -1), (11, 3), (12.2, 3.4), (12.2, 97), (11, 99.5), (8, 100.8), (0, 101)], RUBBER, 32)
bm, f = bmesh.new(), frame("+y", H)
N, R = 9, 12.2; pu = TAU * R / N                                # nine pads round, pitch in mm
for row in range(13):
    for i in range(N):
        cu, cw = (i + (row % 2) / 2) * pu, 8.6 + row * pu * 0.866
        if cw > 95: continue
        ring = [[bm.verts.new(f((R + h) * math.cos((cu + e * math.sin(TAU * j / 6)) / R), (R + h) * math.sin((cu + e * math.sin(TAU * j / 6)) / R), cw + e * math.cos(TAU * j / 6))) for j in range(6)] for h, e in ((-0.3, pu * 0.5), (1.1, pu * 0.43))]
        bm.faces.new(ring[1])
        for j in range(6): bm.faces.new((ring[0][j], ring[0][(j + 1) % 6], ring[1][(j + 1) % 6], ring[1][j]))
bm.normal_update(); mid = Vector(H)
bmesh.ops.reverse_faces(bm, faces=[x for x in bm.faces if x.normal.dot(Vector((x.calc_center_median().x, 0, x.calc_center_median().z - H[2]))) < -1e-4])
_obj(bm, RUBBER, recalc=False, angle=80)

# ---- neck plate, reflector, lamp
C = (0, 0, AX)
lathe("-y", C, [(58, 0), (84, 0), (84, 12.5), (83, 13.8), (76, 13.8), (76, 19)], TRIM, 72)
box(-15, 15, P(690), P(667), AX + 78, AX + 86.5, TRIM, 1)       # tab on top of the neck
def para(w): return math.sqrt(4900 + 137.6 * w)                 # the measured curve: 70 mm at the neck, 155 at the front
W0, W1 = 17.4, 139.0                                            # neck and mouth, forward of the body
ws = [W1 * (i / 9) ** 1.25 for i in range(10)]
lathe("-y", C, [(76.5, W0 - 1)] + [(para(w) + 2.2, W0 + w) for w in ws], TRIM, 72, angle=60)
lathe("-y", C, [(para(W1) + 2.2, W0 + W1), (para(W1) + 1.6, W0 + W1 + 1.6), (para(W1) - 1.2, W0 + W1 + 1.6), (para(W1) - 1.8, W0 + W1)], RIM, 72, angle=60)
lathe("-y", C, [(para(w) - 1.8, W0 + w) for w in reversed([-20, -10] + ws)], MIRROR, 72, angle=60)
lathe("-y", C, [(para(-20) - 1.8, W0 - 20), (0, W0 - 20)], WELL, 48)
for a in (15, 75, 105, 165, 195, 255, 285, 345):                # bolts that hold the reflector to the neck
    t = math.radians(a); lathe("-y", (79.5 * math.cos(t), -13.4, AX + 79.5 * math.sin(t)), [(2.9, 0), (2.9, 2), (2.3, 2.6), (0, 2.6)], STEEL, 8)

def perforated(r, w0, w1, n, rows, m, cap=False):
    """A metal mesh tube with hexagonal holes, seen from both sides (the site draws only the front of a face)."""
    for inside in (0, 1):
        bm, f = bmesh.new(), frame("-y", C); pitch = TAU / n; h = (w1 - w0) / rows; seen = {}
        def v(u, w):
            k = (round(u * 24) % (n * 24), round(w * 60))
            if k not in seen: seen[k] = bm.verts.new(f(r * math.cos(u * pitch), r * math.sin(u * pitch), min(max(w0 + w * h, w0), w1)))
            return seen[k]
        for j in range(rows):
            for i in range(n):
                cu, cw = i + (j % 2) / 2, j + 0.5
                cell = [(cu, cw + 2 / 3), (cu + 0.5, cw + 1 / 3), (cu + 0.5, cw - 1 / 3), (cu, cw - 2 / 3), (cu - 0.5, cw - 1 / 3), (cu - 0.5, cw + 1 / 3)]
                A = [v(u, w) for u, w in cell]; B = [bm.verts.new(f(r * math.cos((cu + (u - cu) * 0.74) * pitch), r * math.sin((cu + (u - cu) * 0.74) * pitch), min(max(w0 + (cw + (w - cw) * 0.74) * h, w0), w1))) for u, w in cell]
                for q in range(6):
                    try: bm.faces.new((A[q], A[(q + 1) % 6], B[(q + 1) % 6], B[q]))
                    except ValueError: pass
        bm.normal_update(); want = -1 if inside else 1
        back = [x for x in bm.faces if want * (x.normal.x * x.calc_center_median().x + x.normal.z * (x.calc_center_median().z - AX)) < 0]
        if back: bmesh.ops.reverse_faces(bm, faces=back)
        _obj(bm, m, recalc=False, angle=60)
perforated(37, 4, 101, 26, 11, MESH)                            # the lamp's screen: 74 mm across, its front 54 mm inside the mouth
lathe("-y", C, [(35.4, 99), (37.6, 99), (37.6, 102.4), (35.4, 102.4), (35.4, 99)], MESH, 40)
bm, f = bmesh.new(), frame("-y", C)                             # and its perforated front, as crossing wires
for turn in (0, math.pi / 3, 2 * math.pi / 3):
    c, s = math.cos(turn), math.sin(turn)
    for i in range(-5, 6):
        d = i * 6.4; L = math.sqrt(36 ** 2 - d * d)
        bm.faces.new([bm.verts.new(f(u * c - v * s, u * s + v * c, 101.2 + turn * 0.1)) for u, v in ((-L, d - 0.5), (L, d - 0.5), (L, d + 0.5), (-L, d + 0.5))])
_obj(bm, MESH, recalc=False)
lathe("-y", C, [(41, -4), (41, 5), (40, 6), (30, 6), (29, 9), (0, 9)], TRIM, 48)         # lamp socket, with teeth round its edge
for i in range(16): spin(box(39, 43.4, -(4), 3, AX - 3, AX + 3, TRIM, 0.4, 1), i * 22.5)
lathe("-y", C, [(16, 9), (16, 30), (14, 33), (6, 34), (5, 40)], CERAMIC, 32)
lathe("-y", C, [(5, 40), (6.4, 44), (6.8, 50), (5.6, 56), (3, 59.5), (0, 60.5)], RIM, 24, angle=60)       # the bulb itself: thumb-sized
lathe("-y", C, [(3.2, 60), (3.4, 62), (2, 64), (0, 64.4)], ELEMENT, 16, angle=60)
for i in range(3):                                              # rods that carry the screen
    t = TAU * i / 3 + 0.5; lathe("-y", (31 * math.cos(t), 0, AX + 31 * math.sin(t)), [(1.2, 8), (1.2, 100), (0, 100.2)], STEEL, 6)

# ---- accessory ring: flat on top, a squared ear with a slot on each side
F0, F1 = 151.0, 157.5
def edge(a):
    x, z = 176 * math.cos(a), 176 * math.sin(a)
    if z > 167: return 167 / math.sin(a)
    k = z if x > 0 else -z                                      # the ears are half a turn apart
    if -10 < k < 62 and abs(x) > 100: return 180.5 / abs(math.cos(a))
    return 176
NR = 120; bm, f = bmesh.new(), frame("-y", C)
an = [TAU * (i + 0.5) / NR for i in range(NR)]
loops = [[bm.verts.new(f(r * math.cos(a), r * math.sin(a), w)) for a in an for r in [(edge(a) - o) if o is not None else q]] for o, q, w in ((None, 153, F0), (0, 0, F0), (0, 0, F1 - 0.8), (0.8, 0, F1), (None, 153.8, F1), (None, 153, F1 - 0.8))]
for p, q in zip(loops, loops[1:] + loops[:1]):
    for i in range(NR): bm.faces.new((p[i], p[(i + 1) % NR], q[(i + 1) % NR], q[i]))
ring = _obj(bm, TRIM)
def at(deg, r): t = math.radians(deg); return (r * math.cos(t), -F1, AX + r * math.sin(t))
cut(ring, *[prism("-y", (sx * 164.5, -F0 + 3, AX + sx * 34), rrect(12, 34, 3, 3), 14, TRIM, 0) for sx in (1, -1)])
for sx in (1, -1):                                              # clips in the slots that hold the reflector's glass rim
    for dz in (-7, 7): box(*sorted((sx * 151, sx * 167)), -F1 - 5, -F1 + 5, AX + sx * 34 + dz - 5, AX + sx * 34 + dz + 5, TRIM, 1)
    for dz in (-7, 7): box(*sorted((sx * 157, sx * 173)), -F0 - 1, -F0 + 11, AX + sx * 34 + dz - 6.4, AX + sx * 34 + dz + 6.4, STEEL, 0.8)
for deg in (45, 135, 225, 315):                                 # four struts from neck to ring, two screws in the ring for each
    bar = lambda r0, r1, t0, t1, w: [(r, y, AX + s * w) for s in (1, -1) for r, y in ((r0, -10), (r0 + t0, -10), (r1, -F0 + 1), (r1 + t1, -F0 + 1))]
    spin(hull(bar(79, 160, 4.5, 4.5, 9), TRIM, 0.8, 1), deg)
    for s in (1, -1): spin(hull([(r, y, AX + s * w) for w in (7, 9.6) for r, y in ((82, -14), (88, -14), (158, -F0 + 6), (166, -F0 + 6))], TRIM, 0.6, 1), deg)
    spin(box(152, 172, -F0 - 0.2, -F0 + 6, AX - 12, AX + 12, TRIM, 1), deg)
    spin(box(76, 86.5, -24, -11, AX - 12, AX + 12, TRIM, 1), deg)
    for d in (-2.6, 2.6): screw("-y", at(deg + d, 168), 3, STEEL)
for deg, r in ((-4, 169), (176, 169), (270, 165)):              # holders that scrims, lenses, and barn doors slide into
    out = [(0, 0), (30, 0), (30, -9), (27.6, -9), (27.6, -3), (20.4, -3), (20.4, -9), (18, -9), (18, -3), (10.4, -3), (10.4, -9), (8, -9), (8, -3), (2.6, -3), (2.6, -17), (0, -17)]
    o = prism("+x", (-10, 0, 0), [(-F1 - w + 0.4, AX + r + v + 8) for w, v in out], 20, TRIM, 0.4, 1); spin(o, deg - 90)
    for d in (-5.5, 5.5): spin(lathe("-y", (r - 5.6, -F1 - 2.2, AX + d), [(2.7, 0), (2.7, 1.4), (2, 2.3), (0, 2.5)], STEEL, 14), deg)
T = AX + 167                                                    # spring latch on the flat top
box(-32, 28, -F1 - 6, -F0 + 18, T, T + 2.6, TRIM, 0.6); box(-20, 20, -F0 - 1, -F0 + 12, T - 14, T + 0.4, TRIM, 1)
lathe("+z", (-9, -F1 + 9, T + 2.4), [(5, 0), (5, 3.4), (4.4, 4), (2.6, 4), (2.6, 8), (0, 8.4)], STEEL, 6, angle=20)
lathe("+z", (7, -F1 + 6, T + 2.4), [(6, 0), (6, 3), (4, 3.6), (4, 10), (5.4, 12.2)], STEEL, 28); knurl_lean("+z", (7, -F1 + 6, T + 10), 6.4, 0.5, 22, 2, 12, STEEL)
lathe("+z", (7, -F1 + 6, T + 22), [(4.2, 0), (0, 0.4)], STEEL, 22)
for x in (-14, 14): screw("-y", (x, -F1, AX + 160), 3, STEEL)

# ---- yoke, built hanging down as in the photos, then swung about its bolts
PIV = Vector((0, P(550), Z(543))); first = len(PARTS)
WO, TK, DROP, RISE, HW = 101.0, 4.6, 286.0, 14.5, 23.3
def arc(cx, cz, r, a0, a1, n=6): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
zb, zt = PIV.z - DROP, PIV.z + RISE; ro, ri = 15, 15 - TK
u = [(-WO, zt)] + arc(-WO + ro, zb + ro, ro, 180, 270) + arc(WO - ro, zb + ro, ro, 270, 360) + [(WO, zt), (WO - TK, zt)]
u += arc(WO - ro, zb + ro, ri, 360, 270) + arc(-WO + ro, zb + ro, ri, 270, 180) + [(-WO + TK, zt)]
prism("-y", (0, PIV.y + HW, 0), u, 2 * HW, BODY, 0.9, 2)
for sx, a in ((1, "+x"), (-1, "-x")): lathe(a, (sx * (SIDE - 0.5), PIV.y, PIV.z), [(13, 0), (13, WO - TK - SIDE + 0.8)], RUBBER, 32)    # friction washers
lathe("+x", (WO, PIV.y, PIV.z), [(11, 0), (11, 1.6), (10.4, 2.2), (8, 2.2)], STEEL, 32)                 # hex bolt on this side
lathe("+x", (WO, PIV.y, PIV.z), [(8.2, 2), (8.2, 8.2), (7.2, 9), (0, 9)], STEEL, 6, angle=20)
L = (-WO, PIV.y, PIV.z)                                         # clamping lever on the other
lathe("-x", L, [(11.5, 0), (11.5, 2.4), (9.5, 3), (9.5, 15), (8.4, 16.4), (4.4, 16.4), (4.2, 15), (0, 15)], TRIM, 32)
lv = [(L[0] - x, L[1] + y, L[2] + z) for x, y, z in ((5, -7, -3), (15, -7, -3), (5, 7, 0), (15, 7, 0), (17, -29, -52), (24, -29, -52), (17, -18, -55), (24, -18, -55))]
hull(lv, TRIM, 2.4, 3)
S = (0, PIV.y, zb)                                              # receiver for the light stand, with its T-handle, and the bolt through the yoke
lathe("+z", (0, PIV.y, zb + TK), [(12, 0), (12, 2), (10, 2.4)], STEEL, 28); lathe("+z", (0, PIV.y, zb + TK + 2), [(9.6, 0), (9.6, 7), (8.4, 8), (0, 8)], STEEL, 6, angle=20)
lathe("-z", S, [(11.5, 0), (11.5, 12), (14.2, 13), (14.2, 47), (13.2, 48.4), (8.6, 48.4), (8.4, 36), (0, 36)], TRIM, 40)
lathe("-y", (0, PIV.y - 13, zb - 30), [(5, 0), (5, 7), (3.6, 8), (3.6, 15)], STEEL, 20)
o = prism("-y", (0, PIV.y - 27, zb - 30), [(-22, -4.5), (-19, -6.5), (-6, -7.5), (6, -7.5), (19, -6.5), (22, -4.5), (22, 4.5), (19, 6.5), (6, 7.5), (-6, 7.5), (-19, 6.5), (-22, 4.5)], 7.5, STEEL, 1.8, 3)
c = Matrix.Translation((0, 0, zb - 30)); move(o, c @ Matrix.Rotation(0.35, 4, "Y") @ c.inverted())
c = Matrix.Translation(PIV); turn = c @ Matrix.Rotation(math.radians(float(arg("--tilt", "145"))), 4, "X") @ c.inverted()
for o in PARTS[first:]: move(o, turn)

if arg("--tally"):
    import collections
    t = collections.Counter()
    for o in PARTS: t[(o.data.materials[0].name, len(o.data.polygons))] += sum(len(p.vertices) - 2 for p in o.data.polygons)
    for k, n in t.most_common(28): print("MODEL part", k, n)
finish("plasma-light", arg("--out"), arg("--renders"), cull=not arg("--fast"), views=(
    ("site", (0, -0.62, 0.78)), ("photo", (0.85, -0.53, 0.04)), ("side", (-1, -0.04, 0.02)), ("front", (0.1, -1, 0.15)), ("back", (-0.6, 0.8, 0.45)), ("belly", (0.4, -0.5, -0.8)),
    ("near-body", (0.85, -0.4, 0.1), (60, 120, 150), 150), ("near-lamp", (0.45, -0.89, 0.1), (0, -110, AX), 130), ("near-clip", (0.7, -0.7, 0.2), (165, -160, AX), 60), ("near-latch", (0.5, -0.7, 0.5), (0, -150, AX + 165), 60), ("near-lever", (-0.9, -0.3, 0.3), (-100, 48, 150), 90)))
