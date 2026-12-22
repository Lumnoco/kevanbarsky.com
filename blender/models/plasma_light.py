"""1000 W plasma PAR light after the Hive Wasp 1000 (the "Plasma 1000" head, B&H 1275502). No brand marks.

  blender -b -P blender/models/plasma_light.py -- --out OUT.glb [--renders DIR] [--tilt 0]
Side view measured off the spec sheet's photometric page, scaled so the front ring is 14 in (352 mm) across;
that makes it 17 in deep, where the sheet says 15.5. Widths come from the B&H three-quarter photo.
No photo of the back was found: only the connector that shows in the side view is modelled there.
It stands on its own skid bars (z = 0) facing -Y, with the yoke locked up and leaning back (--tilt 0: hanging down, as in the photos).
"""
import sys, os, random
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
MESH = mat("mesh", "e6e8e8", metal=0.3, rough=0.4)
HEX = mat("hexmesh", "f0f1f0", metal=0.2, rough=0.4); HEX.use_backface_culling = False      # seen from both sides
next(n for n in HEX.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.3
PLATE = mat("plate", "a9b3ab", metal=1, rough=0.12)
QUARTZ = mat("sightglass", "2b2c2c", rough=0.06, coat=1.0)       # clear glass: models.ts keeps its reflections at full strength
next(n for n in QUARTZ.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.14
ELEMENT = mat("element", "b81f18", rough=0.3, coat=1.0)
WHITE = mat("white", "eceded", rough=0.55)
BARE = mat("bare", "7f8284", metal=0.55, rough=0.45)            # aluminium where the black has worn through
SCUFF = mat("scuff", "3b3d3f", rough=0.6)                       # and where it is only rubbed grey
BOARD = mat("board", "2c6b48", rough=0.5)                       # circuit board, glimpsed through the vents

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
    """Countersunk cross-head screw. Returns its parts."""
    k = len(PARTS); lathe(axis, c, [(r, 0), (r - 0.4, 0.7), (0, 0.8)], m, 12)
    for a, b in ((r * 1.05, 0.5), (0.5, r * 1.05)): prism(axis, frame(axis, c)(0, 0, 0.6), [(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)], 0.28, WELL, 0)
    return PARTS[k:]

def rub(p0, p1, n1, n2, w, seed, size=1.0, gap=22.0, m=BARE, creep=0.7):
    """Finish worn off along an edge: ragged patches that wrap the bevel and creep onto both faces.
    p0-p1: the sharp corner line (or p0 = a function of distance in mm and p1 = its length); n1, n2: the faces' outward
    directions (or functions of distance); w: bevel width; creep: how far patches may spread past the bevel, mm."""
    rnd = random.Random(seed)
    if callable(p0): P, L = p0, p1
    else:
        A, B = Vector(p0), Vector(p1); L = (B - A).length; P = lambda s: A + (B - A) * (s / L)
    N = [n if callable(n) else (lambda s, n=Vector(n).normalized(): n) for n in (n1, n2)]
    bm, at = bmesh.new(), 0 if rnd.random() < 0.6 else rnd.uniform(0, gap); lift = 0.3      # corners get knocked most
    while at < L - 1.5:
        ln = min((rnd.uniform(6, 11) if at == 0 else rnd.choice((1.5, 1.5, 2, 3, 5, 14))) * size * rnd.uniform(0.7, 1.3), L - at); slim = min(1, 0.3 + ln / 9); k = max(3, min(9, int(ln / 1.3))); prev = None
        for i in range(k + 1):
            s = at + ln * i / k; q, a, b = P(s), N[0](s), N[1](s); fat = math.sin(math.pi * i / k) ** 0.6
            half = math.acos(max(-1, min(1, a.dot(b)))) / 2; R = w / math.tan(half); mid = (a + b).normalized(); c = q - mid * (R / math.cos(half))
            ta, tb = (mid - a * mid.dot(a)).normalized(), (mid - b * mid.dot(b)).normalized()
            ea, eb = fat * rnd.uniform(0.1, 1) * creep, fat * rnd.uniform(0.1, 1) * creep
            row = [c + a * (R + lift) - ta * ea, c + mid * (R + lift), c + b * (R + lift) - tb * eb]
            row = [row[1].lerp(x, 0.12 if i in (0, k) and not (i == 0 and at == 0) else slim * rnd.uniform(0.6, 1)) for x in row]
            row = [bm.verts.new(x) for x in row]
            if prev:
                for j in (0, 1): bm.faces.new((prev[j], prev[j + 1], row[j + 1], row[j]))
            prev = row
        bm.normal_update(); at += ln + (rnd.uniform(0.8, 3) if rnd.random() < 0.35 else rnd.expovariate(0.75 / gap))
    for f in bm.faces:
        s = f.calc_center_median(); d = N[0](0) + N[1](0) if not callable(n1) and not callable(n2) else s - Vector((0, 0, AX)) - Vector((0, 40, 0))
        if f.normal.dot(d) < 0: f.normal_flip()
    if not bm.faces: bm.free(); return None
    return _obj(bm, m, recalc=False, angle=60)

def ribbon(f, pts, width, m, taper=True, lift=0.13):
    """A thin flat line on a face: a scratch (tapered) or a moulded line."""
    bm, rows = bmesh.new(), []; Q = [Vector((*q, 0)) for q in pts]
    for i, q in enumerate(Q):
        d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); w = width / 2 * (0.15 if taper and i in (0, len(Q) - 1) else 1)
        rows.append([bm.verts.new(f(q.x - d.y * w * e, q.y + d.x * w * e, lift)) for e in (1, -1)])
    for a, b in zip(rows, rows[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    bm.normal_update(); n = f(0, 0, 1) - f(0, 0, 0)
    for x in bm.faces:
        if x.normal.dot(n) < 0: x.normal_flip()
    return _obj(bm, m, recalc=False)
def scratches(axis, c, area, n, seed, lean=0.0, length=(6, 40), m=SCUFF, width=(0.16, 0.42)):
    """n fine scratches inside area (u0, u1, v0, v1), mostly running one way (lean, radians), many in little groups."""
    rnd, f, k = random.Random(seed), frame(axis, c), 0; u0, u1, v0, v1 = area
    while k < n:
        u, v, t = rnd.uniform(u0, u1), rnd.uniform(v0, v1), lean + rnd.gauss(0, 0.5)
        for j in range(rnd.choice((1, 1, 1, 2))):
            L, bow = rnd.uniform(*length) * (0.5 if j else 1), rnd.uniform(-0.012, 0.012); du, dv = rnd.uniform(-3, 3), rnd.uniform(1, 2.6) * j
            pts = [(u + du + L * q * math.cos(t) - (dv + bow * L * 4 * q * (1 - q)) * math.sin(t), v + L * q * math.sin(t) + (dv + bow * L * 4 * q * (1 - q)) * math.cos(t)) for q in (0, 0.33, 0.67, 1)]
            if all(u0 <= a <= u1 and v0 <= b <= v1 for a, b in pts): ribbon(f, pts, rnd.uniform(*width), m)
            k += 1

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
    inside = random.Random(5 + s)                               # what shows through the vents: board, a red wire, bright metal
    fi = frame(a, (sx * (SIDE - 3.1), 0, 0))
    for u, v in rows[8:]:
        if inside.random() < 0.42:
            g = inside.uniform(-1.6, 1.6); ribbon(fi, [(u - 2.4, v + g * 0.5), (u + 2.4, v - g * 0.4)], inside.uniform(0.9, 2.2), inside.choice((BOARD, BOARD, BOARD, SCUFF, STEEL, SCUFF, ELEMENT)), False, 0)
    pair = STEEL if sx > 0 else TRIM                            # bright on one side, black on the other, as photographed
    if sx < 0:
        for px, py in ((264, 436), (264, 462), (440, 462)): screw(a, (-SIDE + 0.1, P(px), Z(py)))
    for px, py, m in ((92, 436, pair), (92, 462, pair), (184, 436, pair), (184, 462, pair), (440, 436, TRIM), (562, 440, TRIM), (598, 482, TRIM), (628, 482, TRIM)): screw(a, (x, P(px), Z(py)), m=m)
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

# ---- screws on top of the lid and the raised block, and in the block's sloping side
for sx in (1, -1):
    for y in (P(74), P(300)): screw("+z", (sx * 78, y, Z(390) - 0.1), 3)
    screw("+z", (sx * 44, P(545), Z(290) - 0.1), 3); screw("+z", (sx * 44, P(636), Z(290) - 0.1), 3)
lean = math.atan2(32, 0.435 * 101)
def on_slope(o, px, py):
    return move(o, Matrix.Translation((-58 - 32 * (py - 290) / 101 + 0.1, P(px), Z(py))) @ Matrix.Rotation(lean, 4, "Y"))
for px in (587, 640):
    for o in screw("-x", (0, 0, 0)): on_slope(o, px, 323)
on_slope(prism("-x", (0, 0, 0), rrect(9, 2.6, 1.2, 3), 0.3, WELL, 0), 567, 350)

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

# The lamp's screen: 74 mm across, its front 54 mm inside the mouth. Plain surfaces here: the hexagonal holes (2.7 mm apart,
# counted off Hive's own photo) are drawn by addHexMesh in src/scenes/grain.ts, since real wire this fine would be 50,000+ triangles
# and shimmer at card size. Blender previews only show a grey veil: judge it on the site.
lathe("-y", C, [(37, 4), (37, 101)], HEX, 64)
lathe("-y", C, [(36.6, 101.2), (0, 101.2)], HEX, 64)
lathe("-y", C, [(36.5, 100.4), (37.4, 100.4), (37.4, 101.8), (36.5, 101.8), (36.5, 100.4)], MESH, 64)    # thin band round the front edge
lathe("-y", C, [(36.4, 5), (37.5, 5), (37.5, 8), (36.4, 8), (36.4, 5)], MESH, 64)              # and round the foot
box(-37.6, -36.8, -100.6, -5, AX - 0.9, AX + 0.9, MESH, 0.2, 1)                                  # the seam where the sheet meets itself
lathe("-y", C, [(41, -4), (41, 5), (40, 6), (30, 6), (29, 9), (0, 9)], TRIM, 48)         # lamp socket, with teeth round its edge
for i in range(16): spin(box(39, 43.4, -(4), 3, AX - 3, AX + 3, TRIM, 0.4, 1), i * 22.5)
lathe("-y", C, [(29.6, 9.4), (0, 9.4)], PLATE, 48)                # shiny plate at the foot; nothing stands on it
# The bulb has no socket or wires: radio waves light it. A 29 mm quartz ball hangs in the middle of the screen on three clear
# quartz rods clamped to the mesh (Kevan, who worked on it, and Hive's photo hv220.jpg).
BULB, BR = 60, 14.5
for q in (BR, BR - 1.3):                                         # outer and inner wall, for the double edge real glass shows
    lathe("-y", C, [(q * math.sin(math.pi * i / 20), BULB - q * math.cos(math.pi * i / 20)) for i in range(21)], QUARTZ, 40, angle=180)
for deg in (12, 132, 252):
    t = math.radians(deg); d = Vector((math.cos(t), 0, math.sin(t))); mid = Vector((0, -BULB, AX))
    for q in (2.4, 1.5): tube([mid + d * x for x in (BR - 0.4, 21, 29, 36.6)], q, QUARTZ, 12, 1)
    a, b = Vector((0, 1, 0)), d.cross(Vector((0, 1, 0)))        # the clamp, a small capped barrel through the mesh
    hull([mid + d * x + (a * math.cos(TAU * j / 12) + b * math.sin(TAU * j / 12)) * 2.9 for x in (35.6, 38.6) for j in range(12)], STEEL, 0.3, 1)
salt = random.Random(4); bm = bmesh.new()                       # the red fill, dried in blotches on the inside of the glass
for i in range(16):
    n = Vector((-0.75 + salt.gauss(0, 0.2), -0.45 + salt.gauss(0, 0.25), 0.05 + salt.gauss(0, 0.2))).normalized(); r = salt.uniform(0.9, 2.3)
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(Vector((0, -BULB, AX)) + n * (BR - 1.9)) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, salt.uniform(0.6, 1), 0.22, 1)))
_obj(bm, ELEMENT, angle=60)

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
    for x, y in ((172, -F0 + 2.8), (86.5, -17.5)):
        for d in (-7, 7):
            for o in screw("+x", (x - 0.1, y, AX + d), 2.2): spin(o, deg)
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
yoke = prism("-y", (0, PIV.y + HW, 0), u, 2 * HW, BODY, 0.9, 2)
RC = 6.0                                                        # the arms' ends have rounded corners
cut(yoke, *[prism("+x", (-WO - 5, PIV.y, zt), [(e * (HW - RC + RC * math.sin(t)), -RC + RC * math.cos(t)) for t in (math.pi / 12 * i for i in range(7))] + [(e * (HW + 3), -RC), (e * (HW + 3), 3), (e * (HW - RC), 3)], 2 * WO + 10, BODY, 0) for e in (1, -1)])
for sx, a in ((1, "+x"), (-1, "-x")): lathe(a, (sx * (SIDE - 0.5), PIV.y, PIV.z), [(13, 0), (13, WO - TK - SIDE + 0.8)], RUBBER, 32)    # friction washers
lathe("+x", (WO, PIV.y, PIV.z), [(11, 0), (11, 1.6), (10.4, 2.2), (8, 2.2)], STEEL, 32)                 # hex bolt on this side
lathe("+x", (WO, PIV.y, PIV.z), [(8.2, 2), (8.2, 8.2), (7.2, 9), (0, 9)], STEEL, 6, angle=20)
text("A2-70", 3.6, SCUFF, lambda p, q: (WO + 9.1, PIV.y + p, PIV.z + q), (1, 0, 0), font=DIN, res=1)      # stamped steel grade
L = (-WO, PIV.y, PIV.z)                                         # clamping lever on the other
lathe("-x", L, [(11.5, 0), (11.5, 2.4), (9.5, 3), (9.5, 15), (8.4, 16.4), (4.4, 16.4), (4.2, 15), (0, 15)], TRIM, 32)
lv = [(L[0] - x, L[1] + y, L[2] + z) for x, y, z in ((5, -7, -3), (15, -7, -3), (5, 7, 0), (15, 7, 0), (17, -29, -52), (24, -29, -52), (17, -18, -55), (24, -18, -55))]
hull(lv, TRIM, 2.4, 3)
S = (0, PIV.y, zb)                                              # receiver for the light stand, with its T-handle, and the bolt through the yoke
lathe("+z", (0, PIV.y, zb + TK), [(12, 0), (12, 2), (10, 2.4)], STEEL, 28); lathe("+z", (0, PIV.y, zb + TK + 2), [(9.6, 0), (9.6, 7), (8.4, 8), (0, 8)], STEEL, 6, angle=20)
lathe("-z", S, [(11.5, 0), (11.5, 12), (14.2, 13), (14.2, 47), (13.2, 48.4), (8.6, 48.4), (8.4, 36), (0, 36)], TRIM, 40)
lathe("-y", (0, PIV.y - 13, zb - 30), [(5, 0), (5, 7), (3.6, 8), (3.6, 15)], STEEL, 20)
o = prism("-y", (0, PIV.y - 27, zb - 30), [(-22, -4.5), (-19, -6.5), (-6, -7.5), (6, -7.5), (19, -6.5), (22, -4.5), (22, 4.5), (19, 6.5), (6, 7.5), (-6, 7.5), (-19, 6.5), (-22, 4.5)], 7.5, STEEL, 1.8, 3)
grip = [(-14, -3.4)] + [(x + 4.3 * math.cos(t), 0.2 + 3 * math.sin(t)) for x in (-9.3, 0, 9.3) for t in (math.pi - math.pi / 9 * i for i in range(10))] + [(14, -3.4)]
m3 = ribbon(frame("-y", (0, PIV.y - 34.5, zb - 30)), grip, 0.65, BARE, False)            # the moulded finger pattern
c = Matrix.Translation((0, 0, zb - 30))
for o in (o, m3): move(o, c @ Matrix.Rotation(0.35, 4, "Y") @ c.inverted())
# wear: long edges of the arms and crossbar, a rubbed ring where the lever and washer turn, scratches
for sx in (1, -1):
    for e in (1, -1): rub((sx * WO, PIV.y + e * HW, zb + ro), (sx * WO, PIV.y + e * HW, zt - RC), (sx, 0, 0), (0, e, 0), 0.9, 40 + 3 * sx + e, 1.1, 30)
    scratches("+x" if sx > 0 else "-x", (sx * WO, PIV.y, 0), (-19, 19, zb + 24, PIV.z - 62), 14, 60 + sx, 1.35)
    fr = frame("+x" if sx > 0 else "-x", (sx * WO, PIV.y, PIV.z))
    for q, a0, a1 in ((12.6, 0.3, 2.4), (13.4, 0.9, 1.9), (12.8, 3.4, 5.2)): ribbon(fr, [(q * math.cos(a0 + (a1 - a0) * i / 9), q * math.sin(a0 + (a1 - a0) * i / 9)) for i in range(10)], 0.6, SCUFF)
for e in (1, -1): rub((-WO + ro, PIV.y + e * HW, zb), (WO - ro, PIV.y + e * HW, zb), (0, 0, -1), (0, e, 0), 0.9, 50 + e, 1.3, 20)
scratches("-z", (0, PIV.y, zb), (-84, -17, -19, 19), 12, 70, 0.2); scratches("-z", (0, PIV.y, zb), (17, 84, -19, 19), 12, 71, 0.2)
c = Matrix.Translation(PIV); turn = c @ Matrix.Rotation(math.radians(float(arg("--tilt", "145"))), 4, "X") @ c.inverted()
for o in PARTS[first:]: move(o, turn)

# ---- wear on the head: corners that get knocked, the ring it gets set down on, bars it stands on
for sx in (1, -1):
    X, a = (sx, 0, 0), "+x" if sx > 0 else "-x"
    rub((sx * SIDE, P(505), Z(390)), (sx * SIDE, P(45), Z(390)), X, (0, 0, 1), 1.2, 80 + sx, 1.1, 24)
    rub((sx * SIDE, P(112) - 0.6, Z(792)), (sx * SIDE, P(49), Z(420)), X, (0, 0.986, -0.165), 1.2, 84 + sx, 1.2, 26)
    rub((sx * SIDE, 0, Z(792)), (sx * SIDE, 0, Z(420)), X, (0, -1, 0), 1.2, 88 + sx, 0.8, 40)
    slope = (sx * math.cos(lean), 0, math.sin(lean))
    rub((sx * 58, 3, Z(290)), (sx * 58, P(510) - 3, Z(290)), slope, (0, 0, 1), 2, 92 + sx, 1.1, 12)
    rub((sx * 58, P(510), Z(290)), (sx * SIDE, P(510), Z(389)), slope, (0, 1, 0), 2, 96 + sx, 0.9, 20)
    rub((sx * (SIDE - 2), 6, Z(806)), (sx * (SIDE - 2), P(116) - 4, Z(806)), X, Vector((sx * 0.56, 0, -0.83)), 1.2, 100 + sx, 0.9, 34)
    rub((sx * 71.4, P(590), -0.4), (sx * 71.4, P(185), -0.4), X, (0, 0, -1), 3.4, 104 + sx, 2.6, 14, creep=0)      # skid bar: worn where it stands
    s = 1 if sx > 0 else -1
    lo, hi = sorted((s * P(480), s * P(75))); scratches(a, (sx * SIDE, 0, 0), (lo, hi, Z(690), Z(480)), 20, 110 + sx, 0.25 * s)
    f1, chips = frame(a, (sx * (SIDE + 0.08), 0, 0)), random.Random(7 + sx)                                       # nicks in the lettering
    for _ in range(9):
        u, v, t = s * P(chips.uniform(135, 310)), Z(chips.uniform(714, 768)), chips.uniform(0, 3); q = chips.uniform(1.2, 4)
        ribbon(f1, [(u, v), (u + q * math.cos(t) / 2, v + q * math.sin(t) / 2 + 0.2), (u + q * math.cos(t), v + q * math.sin(t))], chips.uniform(0.4, 0.8), BODY, lift=0.12)
rub((-SIDE, P(45), Z(390)), (SIDE, P(45), Z(390)), (0, 0, 1), (0, 0.99, -0.15), 1.2, 120, 1.4, 18)
rub((-58, P(510), Z(290)), (-13, P(510), Z(290)), (0, 0, 1), (0, 1, 0), 2, 121, 1, 12); rub((13, P(510), Z(290)), (58, P(510), Z(290)), (0, 0, 1), (0, 1, 0), 2, 122, 1, 12)
scratches("+z", (0, 0, Z(390)), (-80, 80, P(480), P(60)), 34, 123, 0.5, (6, 38)); scratches("+z", (0, 0, Z(290)), (-50, 50, 8, 58), 10, 124, 0.3, (5, 20))
def rim_wear(a0, a1, seed, size, gap):                          # front edge of the ring, by angle
    a0, a1 = math.radians(a0), math.radians(a1); ang = lambda q: a0 + q / 176
    rub(lambda q: Vector((edge(ang(q)) * math.cos(ang(q)), -F1, AX + edge(ang(q)) * math.sin(ang(q)))), (a1 - a0) * 176, lambda q: Vector((0, -1, 0)), lambda q: Vector((math.cos(ang(q)), 0, math.sin(ang(q)))), 0.8, seed, size, gap)
rim_wear(22, 68, 130, 1, 22); rim_wear(112, 168, 131, 1, 22); rim_wear(204, 262, 132, 1.5, 11); rim_wear(278, 346, 133, 1.5, 11)
for deg, r in ((-4, 169), (176, 169), (270, 165)):              # holders: bare where scrims slide in and out
    o = rub((-9.5, -F1 - 29.6, AX + r + 8), (9.5, -F1 - 29.6, AX + r + 8), (0, -1, 0), (0, 0, 1), 0.4, 140 + deg, 0.9, 3)
    if o: spin(o, deg - 90)
for deg in (45, 135, 225, 315):                                 # outer edges of the end blocks on the struts
    for e in (1, -1):
        o = rub((172, -F0 - 0.2, AX + e * 12), (172, -F0 + 6, AX + e * 12), (1, 0, 0), (0, 0, e), 1, 150 + deg + e, 0.7, 2)
        if o: spin(o, deg)

if arg("--tally"):
    import collections
    t = collections.Counter()
    for o in PARTS: t[(o.data.materials[0].name, len(o.data.polygons))] += sum(len(p.vertices) - 2 for p in o.data.polygons)
    for k, n in t.most_common(28): print("MODEL part", k, n)
finish("plasma-light", arg("--out"), arg("--renders"), cull=not arg("--fast"), views=(
    ("site", (0, -0.62, 0.78)), ("photo", (0.85, -0.53, 0.04)), ("side", (-1, -0.04, 0.02)), ("front", (0.1, -1, 0.15)), ("back", (-0.6, 0.8, 0.45)), ("belly", (0.4, -0.5, -0.8)),
    ("near-body", (0.85, -0.4, 0.1), (60, 120, 150), 150), ("near-lamp", (0.45, -0.89, 0.1), (0, -110, AX), 130), ("near-clip", (0.7, -0.7, 0.2), (165, -160, AX), 60), ("near-latch", (0.5, -0.7, 0.5), (0, -150, AX + 165), 60), ("near-tee", (0.3, 0.9, -0.25), (0, 250, 395), 42), ("near-text", (1, 0.1, 0.1), (90, 200, 45), 55), ("near-top", (0.35, 0.6, 0.72), (0, 150, 230), 130), ("near-yoke", (0.3, -0.5, 0.8), (0, 230, 410), 110), ("near-lever", (-0.9, -0.3, 0.3), (-100, 48, 150), 90)))
