"""Folding camera drone after the DJI Mavic 3 Pro, arms and propellers open. No brand marks.

  blender -b -P blender/models/drone.py -- --out OUT.glb [--renders DIR]
Scale (mm) from DJI's top view and its 380.1 mm motor diagonal: that gives 347 mm across, matching the
347.5 mm in the spec sheet. Heights fit the 107.7 mm spec but are estimated from angled photos.
The back end follows the manual's drawing, since no clear photo of it was found.
Ground is z = 0 (the feet); the drone looks toward -Y.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils import Matrix

SHELL = mat("body", "686d72", rough=0.5)
BLACK = mat("prism", "1b1c1e", rough=0.42)
BLADE = mat("blade", "26282b", rough=0.46)
MOTOR = mat("motor", "141517", metal=0.6, rough=0.28)
WELL = mat("well", "060607", rough=0.85)
METAL = mat("metal", "8f9296", metal=1, rough=0.38)
CHROME = mat("chrome", "c9cbce", metal=1, rough=0.22)
GLASS = mat("glass", "07080a", rough=0.05, coat=1.0)
ORANGE = mat("orange", "f08a1c", rough=0.5)
AMBER = mat("amber", "c98a35", rough=0.25, coat=1.0)
BEZEL = mat("bezel", "0f1012", rough=0.34)
DOME = mat("dome", "050607", rough=0.16, coat=0.4)
RING = mat("ring", "5a6063", metal=0.3, rough=0.35)
def clear_mat(name, hexcol, alpha):
    m = mat(name, hexcol, rough=0.03, coat=1.0)
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = alpha
    return m
COVER = clear_mat("cover", "1a2b28", 0.09)                                              # clear pane or dome in front of a lens
RED_LED = mat("led-red", "ff1408", rough=0.3, glow=1.5)                                 # front lights: solid red when switched on and parked (manual p. 44)
GREEN_LED = mat("led-green", "18e05a", rough=0.3, glow=1.3)                             # rear status lights
MARK = mat("mark", "46494c", rough=0.4)
WORN = mat("worn", "858a8e", rough=0.6)
NICK = mat("nick", "54585b", rough=0.6)                                                 # scuffed edges
BLUE = mat("blue", "1546b8", rough=0.2, coat=1.0)
WHITE = mat("white", "dfe0de", rough=0.5)

# Small parts are seen from a distance here, so they get fewer segments than the kit's defaults.
_rrect, _prism = rrect, prism
def rrect(w, h, r, seg=3): return _rrect(w, h, r, seg)
def prism(axis, c, outline, h, m, bevel=0.5, seg=1): return _prism(axis, c, outline, h, m, bevel, seg)

def loft(rings, m, bevel=1.0, seg=2, angle=30):
    """Skin a row of matching outlines (world points); the two ends are capped."""
    bm = bmesh.new()
    rs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rs[0])
    bm.faces.new(rs[0]); bm.faces.new(rs[-1])
    for a, b in zip(rs, rs[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return _obj(bm, m, bevel, seg, angle)

def sym(y, *half):
    """A left-right symmetric outline: half = (x, z[, y shift]) from the top edge down the +x side."""
    r = [(h[0], y + (h[2] if len(h) > 2 else 0), h[1]) for h in half]
    return r + [(-x, yy, z) for x, yy, z in reversed(r)]

def move(o, loc, rx=0.0, rz=0.0):
    """Tip a part made at the origin by rx, swing it by rz, then put it at loc."""
    o.data.transform(Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(rx, 4, "X"))
    return o

def strut(p0, p1, w0, h0, w1, h1, m, bevel=2.0, seg=3):
    """A tapered bar between two points, upright in section."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; s = Vector((-d.y, d.x, 0)).normalized()
    return hull([p + s * a * w / 2 + Vector((0, 0, b * h / 2)) for p, w, h in ((p0, w0, h0), (p1, w1, h1)) for a in (-1, 1) for b in (-1, 1)], m, bevel, seg)

def eye(loc, rx, rz, r=6.9, deep=3.6):
    """A navigation camera: a wide black surround, a dark well with the small lens down inside it, and a clear
    protective dome over the top. The surface behind must be cut away to `deep`."""
    def part(profile, m, seg=36, angle=60): move(lathe("-y", (0, 0, 0), profile, m, seg if r > 6.5 else 20, angle), loc, rx, rz)   # small ones get fewer sides
    part([(r + 1.3, 0.25), (r + 0.9, -0.9), (r - 0.2, -1)], WELL)
    part([(r, -1), (r, 0.3), (r - 0.25, 0.8), (r - 0.8, 1.15), (r * 0.76, 1.55), (r * 0.72, 1.5), (r * 0.69, 0.9)], BEZEL)
    part([(r * 0.69, 0.9), (r * 0.6, -deep * 0.5), (r * 0.55, -deep), (0, -deep)], WELL, 28, 30)
    b = -deep
    part([(r * 0.42, b), (r * 0.42, b + 1.3), (r * 0.38, b + 1.5), (r * 0.31, b + 1.5), (r * 0.28, b + 1)], RING, 28, 30)
    part([(r * 0.285, b + 1), (r * 0.16, b + 1.35), (0, b + 1.5)], DOME, 24)
    part([(r * 0.735, 1.5), (r * 0.67, 2.15), (r * 0.54, 2.85), (r * 0.36, 3.35), (r * 0.17, 3.6), (0, 3.66)], COVER)
def well_cutter(loc, rx, rz, r, deep):
    return move(lathe("-y", (0, 0, 0), [(0, -deep), (r, -deep), (r, 6), (0, 6)], BLACK, 32), loc, rx, rz)

def screw(axis, c, r=1.5):
    lathe(axis, c, [(r, 0), (r, 0.3), (r * 0.75, 0.45), (r * 0.5, 0.15), (0, 0.15)], MOTOR, 10)

# ---- upper shell: the top panel is narrow at the back and steps out to the shoulders near the front
# Outline points: panel crease, top edge, shoulder, side, bottom. The last ring is the angled nose seam.
main = loft([
    sym(60, (21, 96.2), (23.8, 95.6), (31, 88), (34, 68), (32, 58)),
    sym(-4, (25, 99.5), (28, 98.8), (37.5, 88.5), (39.5, 68), (36, 58)),
    sym(-23, (26, 100), (38, 98.6), (42.8, 90), (42.6, 70), (38, 60)),
    sym(-62, (25.5, 99.7), (38, 98.6), (42.8, 89.6), (42.4, 71.5), (37.4, 62)),
    [q for q in sym(0, (24, 97.7, -98.4), (28.5, 97, -98), (42.2, 88.6, -82.6), (41.9, 73, -81), (36, 65, -80))],
], SHELL, 0.6, 2)
nose = loft([
    sym(0, (24, 97.6, -99), (28.4, 96.9, -98.6), (42.1, 88.5, -83.3), (41.8, 73, -81.7), (36, 65.2, -80.7)),
    sym(0, (23, 96.3, -102.6), (27, 95.4, -102.4), (38.4, 87.6, -93.5), (38.4, 74, -92.5), (32.5, 67, -91)),
    sym(0, (21, 92, -107.4), (24.5, 91, -107), (28.5, 85.5, -105.6), (28.5, 75.5, -105), (24, 70, -104)),
], SHELL, 1.8, 3, 40)
loft([sym(0, (23, 96.9, -96), (28, 96.2, -95.6), (41.6, 88.1, -80.6), (41.4, 73.3, -79), (35.6, 65.6, -78)),
      sym(0, (23, 96.6, -101), (27, 95.8, -100.6), (40.8, 88, -85.6), (40.6, 73.6, -84), (35, 66, -83))], WELL, 0)      # shadow in the seam
# Top intake: a ramp scooped into the shell, deepest at the back, whose soft side walls fade out toward the
# nose; at its deep end a narrow round-ended slot with twelve curved fins.
def skin(y): return 99.7 - (-62 - y) * 0.055                                            # height of the top panel
def ramp(y, w, d):
    z = skin(y)
    half = [(w - 3.4, z - d), (w - 1.6, z - d * 0.9), (w, z - d * 0.62), (w + 1.1, z - d * 0.28), (w + 2, z + 0.02), (w + 2.6, z + 3)]
    return [(x, y, q) for x, q in half] + [(-x, y, q) for x, q in reversed(half)]
cut(main, loft([ramp(-78.6, 18.6, 3.3), ramp(-79, 19.9, 3.3), ramp(-79.8, 20.9, 3.25), ramp(-81.6, 21.4, 3.1), ramp(-85, 21.5, 2.3), ramp(-89, 21.6, 1.4), ramp(-93, 21.8, 0.55), ramp(-96, 22, -0.1)], SHELL, 0))
cut(main, prism("+z", (0, -80.4, 90), rrect(41.4, 2.9, 1.42, 5), 12, SHELL, 0))
def crisp(o, lo=5, area=45):
    """Keep the gentle creases between the shell's large facets sharp, so they catch the light."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for e in bm.edges:
        if len(e.link_faces) == 2 and min(f.calc_area() for f in e.link_faces) > area and e.calc_face_angle(0) > math.radians(lo): e.smooth = False
    bm.to_mesh(o.data); bm.free()
    bpy.context.view_layer.objects.active = o
    w = o.modifiers.new("n", "WEIGHTED_NORMAL"); w.keep_sharp = True; bpy.ops.object.modifier_apply(modifier="n")
crisp(main)
box(-20.6, 20.6, -81.8, -79, 90.5, 92.4, WELL, 0); box(-19.6, 19.6, -79.2, -79, 92, 96, WELL, 0)                                       # intake: dark floor and the fins
for i in range(12):
    x = -17.9 + i * 3.25
    fin = [(-81.8, 92), (-81.8, 94.4), (-81.3, 95.2), (-80.5, 95.7), (-79, 95.9), (-79, 92)]
    loft([[(x + dx, y, z) for y, z in fin] for dx in (0, 1.05)], BLACK, 0.22, 1)
for sx in (1, -1):
    # a clean dish cut into the corner of the nose, with a softened rim, for the lens to sit in
    cut(nose, move(lathe("-y", (0, 0, 0), [(0, -5), (7.7, -5), (7.7, -1.6), (8, -0.7), (8.7, 0.1), (9.8, 0.7), (11.4, 1.1), (11.4, 9), (0, 9)], SHELL, 48), (sx * 35.4, -95.6, 81), 0, sx * 0.92))
    eye((sx * 35.5, -95.7, 81), 0.0, sx * 0.92, 6.9)                                  # forward vision sensors
    for i in range(2):                                                                  # side vents, by the back
        y = 46 - i * 9
        hull([(sx * (x + dx), y + dy, z) for x, z, dy in ((31.6 + (46 - y) * 0.09, 87.5, 0), (34.6 + (46 - y) * 0.075, 72, 3)) for dx in (-2.5, 0.5) for dy in (dy, dy + 4.6)], WELL, 0.2, 1)

# ---- lower body, battery bay and the dark bay the camera hangs in
loft([
    sym(92, (31, 60), (32, 46), (27, 27), (23, 24)),
    sym(40, (35, 60), (35, 46), (30, 27), (26, 24)),
    sym(-30, (38, 61), (37, 32), (32, 28), (27, 24)),
    sym(-36, (38, 64, -26), (35.5, 50, -14), (31, 30, 0), (26, 26, 2)),
], SHELL, 1.6, 3)
loft([sym(-34, (33, 68), (31, 50), (26, 32), (22, 29)), sym(-41, (33, 68, -24), (30, 50, -8), (25, 33), (21, 30))], WELL, 0.5)
hull([(x, y, z) for x in (-30, 30) for y, z in ((-36, 60.2), (-62, 61.6), (-80, 64.6), (-89, 66.4), (-89, 69), (-36, 69))], WELL, 0)
for sx in (1, -1):
    screw("+x" if sx > 0 else "-x", (sx * 33.6, -20, 28)); screw("+x" if sx > 0 else "-x", (sx * 32, 60, 28))

# ---- back end: black hood with the two upward sensors, battery face under it
hood = loft([
    sym(60, (23, 95.4), (31, 87.6), (34.4, 66), (33, 58)),
    sym(74, (25, 94), (34, 86), (36, 66), (34, 58)),
    sym(90, (23, 87), (32, 79), (34, 64), (32, 58)),
    sym(98, (18, 78), (25, 73), (27, 64), (26, 58)),
], BLACK, 2, 3)
cut(hood, box(-9, 9, 59, 77, 90, 99, BLACK, 1))
box(-8.8, 8.8, 60, 76.6, 88, 90.4, WELL, 0)
for i in range(6): hull([(x, y, z) for x in (-7.6 + i * 2.7, -6.2 + i * 2.7) for y, z in ((60.2, 89), (60.2, 94.6), (76.4, 89), (76.4, 92))], BLACK, 0)
for sx in (1, -1):
    cut(hood, well_cutter((sx * 19.7, 79.5, 91.6), -1.98, 0, 5, 3.6))
    eye((sx * 19.7, 79.5, 91.6), -1.98, 0, 4.6, 3.2)
battery = loft([sym(88, (30, 59), (31, 32), (26.5, 28), (23, 25.5)), sym(98.4, (25, 58), (26, 47), (22, 30), (19, 28))], BLACK, 2, 3)
for i in range(4): box(5 + i * 4.2, 6.4 + i * 4.2, 98, 98.7, 45.5, 48.5, WHITE, 0)
prism("+y", (-9, 98, 47), rrect(11, 7, 2), 0.9, MOTOR, 0.35)
prism("+y", (0, 97.4, 66), rrect(26, 6, 1.5), 0.9, MOTOR, 0.3)                          # port cover
for sx, a in ((1, "+x"), (-1, "-x")):                                                   # battery buckles
    c = (sx * 30.2, 90, 47); prism(a, c, rrect(9, 12, 2), 1.6, BLACK, 0.5); ribs(a, (c[0] + sx * 1.4, 90, 47), 6, 8, 5, "u", BLACK, 0.6)

# ---- underside: finned metal plate, downward sensors, light, infrared window, rubber feet
plate = prism("-z", (0, 38, 24.6), rrect(52, 108, 5), 1.8, METAL, 0.6)
for y in (62, 17): cut(plate, well_cutter((0, y, 22), math.pi / 2, 0, 6, 1.9))
def clear(x, y): return all(math.hypot(x - cx, y - cy) > r for cx, cy, r in ((0, 62, 13.2), (0, 17, 13.2), (0, 81, 10.4), (0, -3, 9.6)))
for i in range(12):
    x = -22 + i * 4; y = -13.0; start = None
    if abs(x) > 17: box(x - 0.7, x + 0.7, -12, 66, 21.9, 23, METAL, 0); continue
    while y <= 91:
        ok = y < 91 and clear(x, y)
        if ok and start is None: start = y
        if not ok and start is not None:
            if y - start > 3: box(x - 0.7, x + 0.7, start, y, 21.9, 23, METAL, 0)
            start = None
        y += 1
for y in (62, 17):
    for q in (10, 12.2): lathe("-z", (0, y, 22.9), [(q + 1, 0), (q + 1, 0.9), (q, 0.9), (q, 0)], METAL, 32)
    lathe("-z", (0, y, 22.9), [(8.4, 0), (8.4, 1.4), (7.6, 1.6), (6, 1.6)], BLACK, 28)
    eye((0, y, 22), math.pi / 2, 0, 6, 1.8)
prism("-z", (0, -3, 22.9), rrect(9, 22, 4.4), 1, BLACK, 0.3)
for x in (-5, 5): lathe("-z", (x, -3, 23.9), [(3.6, 0.1), (1.6, -0.3), (1.6, 0.2), (0, 0.4)], AMBER, 24)
prism("-z", (0, 81, 22.9), rrect(19.4, 9.6, 4.7), 0.8, BLUE, 0.2); box(-0.2, 0.2, 76.2, 85.8, 22, 22.09, WELL, 0)
for x in (-21.4, 21.4): prism("-z", (x, 73, 22.9), rrect(5, 21, 1.6), 1.5, BLACK, 0.5)
for x in (-24.4, 24.4):
    for y in (70, 20): screw("-z", (x, y, 23))
hull([(sx * x, y, z) for sx in (1, -1) for x, y, z in ((26, -16.5, 22.6), (31, -20, 27), (29, -36, 25.6), (29, -33, 23.4), (26, -16.5, 28))], SHELL, 1, 2)
for x in (-24, 24): screw("-z", (x, -27, 23))

# ---- arms, motors, propellers
FRONT, REAR = (163, -81), (128.4, 163.8)                                                # motor centres
def motor(x, y, z):
    lathe("+z", (x, y, z), [(13, 0), (13.4, 0.6), (13.4, 2.8), (12.9, 3), (12.2, 3), (12.2, 4), (13.2, 4), (13.6, 4.4), (13.6, 16.6), (12.8, 17.6), (7.2, 17.8), (6.4, 17.2), (6.4, 19), (0, 19)], MOTOR, 32)
    for w in (7.4, 14.8): lathe("+z", (x, y, z), [(13.72, w), (13.72, w + 0.45)], METAL, 32)
    global SLOTS; n0 = len(PARTS)
    for i in range(9):                                                                  # cooling slots round the top
        a = TAU * i / 9; move(prism("+z", (0, 0, 0), rrect(4.2, 1.7, 0.8, 2), 0.08, WELL, 0), (x + 10 * math.cos(a), y + 10 * math.sin(a), z + 17.68), 0, a + 0.5)
    SLOTS = PARTS[n0:]                                                                  # they turn with the propeller; the rest of the motor is round

MOVING = {}                                                                             # name -> (parts, pivot): kept apart for animation (KEV-557)

# (radius, chord, how far the leading edge sits ahead of the pivot line, twist, thickness)
SPAN = [(9.5, 8, 4, 0.10, 3.4), (15, 9, 4.6, 0.28, 3.0), (21, 14.5, 9, 0.36, 2.6), (28, 20, 13.4, 0.36, 2.3), (36, 22.5, 14.6, 0.32, 2.1), (50, 21.6, 13, 0.27, 1.8),
        (68, 19, 10.8, 0.22, 1.5), (86, 16.2, 8.8, 0.18, 1.2), (102, 13.6, 7.2, 0.15, 1.0), (106.5, 12.9, 6.8, 0.14, 0.95), (112.5, 11.8, 6.2, 0.14, 0.9), (117, 9.6, 5, 0.13, 0.8), (119.6, 5.4, 2.6, 0.13, 0.6)]
PROFILE = [(0, 0.0), (0.06, 0.42), (0.25, 0.8), (0.55, 0.72), (1, 0.08)]                # upper surface, leading to trailing edge
def blade(c, ang, hand):
    """One blade pointing along ang; hand = +1 puts the full leading side anticlockwise seen from above."""
    top, bot = [], []
    for r, ch, lead, tw, th in SPAN:
        for out, k in ((top, 1), (bot, -0.35)):
            row = []
            for t, h in PROFILE:
                s = lead - ch * t; z = th * h * k
                s, z = s * math.cos(tw) - z * math.sin(tw), s * math.sin(tw) + z * math.cos(tw)
                row.append(Vector((c[0] + r * math.cos(ang) - hand * s * math.sin(ang), c[1] + r * math.sin(ang) + hand * s * math.cos(ang), c[2] + z + (r / 119) ** 2 * 2.4)))
            out.append(row)
    for tip, m in ((False, BLADE), (True, ORANGE)):
        bm = bmesh.new(); V = {}
        def v(side, i, j):
            key = (0 if j == 0 else side, i, j)
            if key not in V: V[key] = bm.verts.new((top if side == 0 else bot)[i][j])
            return V[key]
        for i in range(len(SPAN) - 1):
            for j in range(len(PROFILE) - 1):
                if (i >= 10 or (i == 9 and j >= 2)) != tip: continue                     # the coloured tip has a step in it
                for side in (0, 1):
                    q = [v(side, i, j), v(side, i, j + 1), v(side, i + 1, j + 1), v(side, i + 1, j)]
                    f = bm.faces.new(q); f.normal_update()
                    if (f.normal.z > 0) != (side == 0): f.normal_flip()
            if ((i >= 9) == tip):
                q = [v(0, i, 4), v(1, i, 4), v(1, i + 1, 4), v(0, i + 1, 4)]; f = bm.faces.new(q); f.normal_update()
                aft = Vector((hand * math.sin(ang), -hand * math.cos(ang), 0))
                if f.normal.dot(aft) < 0: f.normal_flip()
        for i in ((len(SPAN) - 1,) if tip else (0,)):
            f = bm.faces.new([v(0, i, j) for j in range(5)] + [v(1, i, j) for j in range(4, 0, -1)]); f.normal_update()
            if f.normal.dot(Vector((math.cos(ang), math.sin(ang), 0))) * (1 if tip else -1) < 0: f.normal_flip()
        _obj(bm, m, angle=40, recalc=False)

def on_blade(c, ang, hand, rad, s, up=0.1):
    """A point on a blade's upper surface: rad out from the hub, s ahead of the pivot line."""
    a, b = next((a, b) for a, b in zip(SPAN, SPAN[1:]) if a[0] <= rad <= b[0]); f = (rad - a[0]) / (b[0] - a[0])
    _, ch, lead, tw, th = [x + (y - x) * f for x, y in zip(a, b)]
    t = min(max((lead - s) / ch, 0), 1); (t0, h0), (t1, h1) = next((a, b) for a, b in zip(PROFILE, PROFILE[1:]) if a[0] <= t <= b[0])
    z = th * (h0 + (h1 - h0) * (t - t0) / (t1 - t0)) + up
    s, z = s * math.cos(tw) - z * math.sin(tw), s * math.sin(tw) + z * math.cos(tw)
    return Vector((c[0] + rad * math.cos(ang) - hand * s * math.sin(ang), c[1] + rad * math.sin(ang) + hand * s * math.cos(ang), c[2] + z + (rad / 119) ** 2 * 2.4))
def patch(pts, m):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in pts]); f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    _obj(bm, m, recalc=False)
import random
RND = random.Random(7)
def marks(c, ang, hand):
    """The moulded part number and spin arrow near the root, and scuffs on the leading edge."""
    text("9453F", 3.4, MARK, lambda u, v: on_blade(c, ang, hand, 45 + u, hand * v - 3.4, 0.32), (0, 0, 1), res=1)
    for a, b, w in ((25.5, 30, 0.35), (28.6, 30, 1.2)): patch([on_blade(c, ang, hand, q, t) for q, t in ((a, 2 - w), (a, 2 + w), (b, 2 + 0.1), (b, 2 - 0.1))], MARK)
    for i in range(3):
        a = RND.uniform(58, 100); b = a + RND.uniform(1.5, 5); e = [next(l0[2] + (l1[2] - l0[2]) * (q - l0[0]) / (l1[0] - l0[0]) for l0, l1 in zip(SPAN, SPAN[1:]) if l0[0] <= q <= l1[0]) for q in (a, b)]
        patch([on_blade(c, ang, hand, q, t) for q, t in ((a, e[0] - 0.1), ((a + b) / 2, sum(e) / 2 - RND.uniform(0.25, 0.55)), (b, e[1] - 0.1))], NICK)

def propeller(name, x, y, z, angs, hand):
    n0 = len(PARTS)
    a = angs[0]; plate = prism("+z", (0, 0, 0), rrect(28, 11, 5.4), 2.2, MOTOR, 0.6); move(plate, (x, y, z + 2.6), 0, a)
    move(prism("+z", (0, 0, 0), rrect(27, 10, 4.9), 1.8, MOTOR, 0.4), (x, y, z - 1.6), 0, a)
    lathe("+z", (x, y, z), [(4.4, -2), (4.4, 5), (3.6, 5.6), (2.2, 5.6), (1.8, 5), (0, 5)], CHROME, 18)
    for s in (1, -1):
        px, py = x + s * 9.5 * math.cos(a), y + s * 9.5 * math.sin(a)
        lathe("+z", (px, py, z + 4.6), [(2.9, 0), (2.9, 0.5), (2.2, 0.9), (1.5, 0.9), (1.2, 0.4), (0, 0.4)], CHROME, 14)
    for ang in angs: blade((x, y, z + 1), ang, hand); marks((x, y, z + 1), ang, hand)
    MOVING[name] = (PARTS[n0:] + SLOTS, (x, y, z))

for sx in (1, -1):
    # front arm: from the shoulder, sloping down to the motor, with the tall landing leg under it
    fx, fy = sx * FRONT[0], FRONT[1]
    lathe("+z", (sx * 38, -45, 57), [(0, 0), (8, 0), (9.4, 1.4), (9.4, 17), (8, 18.4), (0, 18.4)], SHELL, 28)
    strut((sx * 40, -45.5, 66), (sx * 62, -52, 63.4), 16, 15.6, 15.4, 15, SHELL)
    strut((sx * 59.5, -51.2, 63.7), (sx * 65.5, -53, 63), 15.1, 14.7, 15.1, 14.7, SHELL, 1.2, 2)
    strut((sx * 62, -51.95, 63.4), (sx * 62.5, -52.1, 63.35), 15.3, 14.9, 15.3, 14.9, WELL, 1, 2)
    strut((sx * 62.6, -52.1, 63.3), (sx * (FRONT[0] - 6), fy + 1.8, 48.6), 15.4, 15, 12.4, 12.6, SHELL)
    lathe("+z", (fx, fy, 42), [(0, 0), (9, 0.4), (12, 2.4), (13.4, 6), (13.4, 13), (12.8, 13.6), (0, 13.6)], SHELL, 32)
    hull([(fx + sx * dx, fy + dy, z) for dx, dy, z in ((-10, -7, 50), (11, -7, 50), (-10, 7, 50), (11, 7, 50), (-17.5, -4, 1.4), (-9, -4, 0), (-17.5, 4, 1.4), (-9, 4, 0))], SHELL, 2.4, 3)
    turn = -sx * (math.pi / 2 - 0.3)                                                    # facing outward and a little forward
    spot = Vector((fx + sx * 9.6, fy - 1.6, 41.5))
    def lamp(o): o.data.transform(Matrix.Translation(spot) @ Matrix.Rotation(sx * 0.36, 4, "Y") @ Matrix.Rotation(-turn, 4, "Z")); return o
    lamp(prism("-y", (0, 0, 0), rrect(7.4, 14.6, 3.4), 0.9, SHELL, 0.4)); lamp(prism("-y", (0, 0, 0), rrect(5.6, 12.6, 2.6), 1.15, GLASS, 0.15))
    for dz in (-3.9, -1.3, 1.3, 3.9): lamp(box(-1.7, 1.7, -1.3, -1.1, dz - 1.05, dz + 1.05, RED_LED, 0))
    A, B = Vector((sx * 62.6, -52.1, 63.3)), Vector((sx * (FRONT[0] - 6), fy + 1.8, 48.6))
    def arm(t, side=0, up=0): d = B - A; n = Vector((-d.y, d.x, 0)).normalized(); return A + d * t + n * side + Vector((0, 0, up))
    strut(arm(0.05, 0, 7.4), arm(0.84, 0, 6.5), 4.6, 0.9, 3.4, 0.9, SHELL, 0.35, 1)                  # raised spine
    screw("-z", (sx * 38, -45, 57), 2); screw("-z", arm(0.12, 0, -7), 1.4); screw("-z", arm(0.88, 0, -6.3), 1.4)
    n = (arm(0, 1) - arm(0)).normalized(); f = n if n.y < 0 else -n                     # f = the arm's front side
    wear(arm(0.1) + f * 7.6 + Vector((0, 0, 7.4)), arm(0.92) + f * 6.4 + Vector((0, 0, 6.4)), f, (0, 0, 1), 2.0, WORN, 11 + sx, 0.45, 26)
    wear((fx - sx * 9, fy - 4, 0), (fx - sx * 17.5, fy - 4, 1.4), (0, -1, 0), (0, 0, -1), 2.4, WORN, 31 + sx, 0.7, 2)
    motor(fx, fy, 55.4)
    propeller("prop-front-" + ("left" if sx > 0 else "right"), fx, fy, 75.4, [math.atan2(-105, -55.7 * sx), math.atan2(102.7, 63.8 * sx)], sx)
    # rear arm: hinged low on the body, on a short rounded foot
    rx, ry = sx * REAR[0], REAR[1]
    lathe("+z", (sx * 31, 72, 25), [(0, 0), (8.6, 0), (10, 1.4), (10, 13.6), (8.6, 15), (0, 15)], SHELL, 28)
    strut((sx * 32, 73, 32.6), (sx * 47, 87, 31.6), 17, 14, 15.6, 13.4, SHELL)
    strut((sx * 45, 85.1, 31.7), (sx * 50, 89.8, 31.1), 15.3, 13.1, 15.3, 13.1, SHELL, 1.2, 2)
    strut((sx * 47.1, 87.1, 31.5), (sx * 47.5, 87.5, 31.5), 15.55, 13.35, 15.55, 13.35, WELL, 1, 2)
    strut((sx * 47.6, 87.6, 31.5), (sx * (REAR[0] - 4), ry - 4, 21), 15.6, 13.4, 12.6, 11.6, SHELL)
    strut((sx * 104, 140.6, 17.6), (sx * 110, 146.4, 16.8), 7, 3.4, 7, 3.4, SHELL, 0.8, 2)
    lathe("+z", (rx, ry, 0), [(0, 0), (4.6, 0), (6.4, 1.2), (10.6, 9), (13, 14), (13.4, 17), (13.4, 27), (12.8, 27.6), (0, 27.6)], SHELL, 32)
    out = -sx * math.atan2(81, 77)                                                      # along the arm, away from the body
    spot2 = (rx + sx * 0.725 * 11.4, ry + 0.689 * 11.4, 13)
    move(prism("+y", (0, 0, 0), rrect(6.4, 8.4, 2.8), 1.2, GLASS, 0.3), spot2, -0.42, out)
    for dz in (-2, 0.6): move(box(-1.8, 1.8, 1.2, 1.4, dz - 0.1, dz + 1.7, GREEN_LED, 0), spot2, -0.42, out)
    screw("-z", (sx * 31, 72, 25), 2); screw("-z", (rx - sx * 14, ry - 14, 16.4), 1.4)
    tri = [Vector((sx * 39.5, 77, 24.9)), Vector((sx * 46.4, 79.6, 24.7)), Vector((sx * 43, 87.4, 24.7))]  # triangle mark by the hinge
    for i in range(3): strut(tri[i], tri[(i + 1) % 3], 1, 1, 1, 1, SHELL, 0.2, 1)
    strut((sx * 53, 93, 37.6), (sx * 112, 148.4, 29.6), 4.6, 0.9, 3.6, 0.9, SHELL, 0.35, 1)
    wear((sx * 55, 86.5, 37.4), (sx * 118, 145.6, 28.5), (0.69 * sx, -0.73, 0), (0, 0, 1), 2.0, WORN, 41 + sx, 0.45, 26)
    motor(rx, ry, 27.4)
    propeller("prop-rear-" + ("left" if sx > 0 else "right"), rx, ry, 47.4, [math.atan2(-81, 88 * sx), math.atan2(84, -82 * sx)], -sx)

# ---- three-lens camera on its gimbal. (u, v) = right and up on the face, centred at C. The face, windows and
# lens positions are measured off a straight-on photo (52 mm across the top).
C = (0, -96, 35.5); FY = -122
LENS = mat("lens", "686d6d", metal=0.3, rough=0.4)
PANE = mat("pane", "0a100f", rough=0.12, coat=1.0)
STEP = mat("step", "3c4041", metal=0.3, rough=0.4)
MASK = mat("mask", "23282b", rough=0.4)
CAM0 = len(PARTS)
COAT = mat("coat", "1f4a37", metal=0.6, rough=0.08, coat=1.0, glow=0.08)   # the faint glow stands in for light passing through
face = [(19.9, 26.2), (-19.9, 26.2), (-26, 18), (-25.7, 13), (-16.6, -22.5), (-14, -26), (14, -26), (16.6, -22.5), (25.7, 13), (26, 18)]
def ray(outline, a):
    """Where a line from the centre at angle a leaves a convex outline."""
    d = (math.cos(a), math.sin(a)); best = 0
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        ex, ey = x1 - x0, y1 - y0; k = d[0] * ey - d[1] * ex
        if abs(k) < 1e-9: continue
        t = (x0 * ey - y0 * ex) / k; w = (x0 * d[1] - y0 * d[0]) / k
        if t > 0 and -1e-6 <= w <= 1 + 1e-6: best = max(best, t)
    return best
angles = sorted({round(math.atan2(v, u) % TAU, 4) for u, v in face} | {round(TAU * i / 36 + 0.03, 4) for i in range(36)})
angles = [a for i, a in enumerate(angles) if i == 0 or a - angles[i - 1] > 0.03 or any(abs(a - math.atan2(v, u) % TAU) < 1e-3 for u, v in face)]
def pod(y, blend, w, h, r, inset=0):
    """A slice of the housing: the shield-shaped face (blend 0) swelling into a rounded box (blend 1)."""
    back = _rrect(w, h, r, 8); out = []
    for a in angles:
        t = ray(face, a) * (1 - blend) + ray(back, a) * blend - inset
        out.append((t * math.cos(a), y, C[2] + t * math.sin(a)))
    return out
cam = loft([pod(FY, 0, 52, 53, 13, 1.1), pod(FY + 0.25, 0, 52, 53, 13, 0.55), pod(FY + 0.75, 0, 52, 53, 13, 0.18), pod(FY + 1.5, 0, 52, 53, 13), pod(FY + 2.5, 0.0, 52, 53, 13), pod(FY + 7, 0.35, 52, 53, 13), pod(FY + 13, 0.75, 52.5, 53, 13), pod(FY + 20, 1, 53, 53, 13),
            pod(FY + 34, 1, 53, 53, 14), pod(FY + 41, 1, 49, 49, 15), pod(FY + 45, 1, 41, 41, 15), pod(FY + 46.5, 1, 32, 32, 13)], BLACK, 0, 2, 40)
top_l = [(-19, 24.4), (-1.3, 24.4), (-1.3, 8.8), (-17.6, 3.3), (-23.9, 17.3)]
top_r = [(-u, v) for u, v in reversed(top_l)]
low, low_in = [(0, 5.6), (16.4, 0.4), (13.9, -21), (-13.9, -21), (-16.4, 0.4)], [(0, 2.6), (14.6, -1.9), (12.9, -19.9), (-12.9, -19.9), (-14.6, -1.9)]
fc = (0, FY, C[2])
def shrink(o, k):
    cu = sum(p[0] for p in o) / len(o); cv = sum(p[1] for p in o) / len(o); return [(cu + (u - cu) * k, cv + (v - cv) * k) for u, v in o]
def soften(o, r=1.3, n=3):
    """Round a convex outline's corners."""
    out = []
    for i, p in enumerate(o):
        p = Vector(p); a = (Vector(o[i - 1]) - p).normalized() * r; b = (Vector(o[(i + 1) % len(o)]) - p).normalized() * r
        for k in range(n + 1): t = k / n; out.append(tuple(p + a * (1 - t) ** 2 + b * t ** 2))
    return out
def window(o, floor, depth):
    """A cutter for a sunken window whose rim is rounded over instead of sharp."""
    o, floor = soften(o), soften(floor)
    rings = [(floor, depth), (o, 0.9), (shrink(o, 1.025), 0.4), (shrink(o, 1.065), 0.1), (shrink(o, 1.1), 0), (shrink(o, 1.1), -3)]
    return loft([[(u, FY + d, C[2] + v) for u, v in ring] for ring, d in rings], BLACK, 0)
cut(cam, window(top_l, shrink(top_l, 0.9), 12), window(top_r, shrink(top_r, 0.9), 12), window(low, low_in, 3.4),
    prism("-y", (0, FY + 12, C[2]), shrink(low_in, 0.96), 9.5, BLACK, 0))
bpy.context.view_layer.objects.active = cam; cam.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(48))
for o in (top_l, top_r): prism("-y", (0, FY + 12.2, C[2]), shrink(o, 0.9), 0.4, WELL, 0)
for o in (top_l, top_r): prism("-y", (0, FY + 2.6, C[2]), shrink(o, 0.982), 0.3, COVER, 0)
mask = prism("-y", (0, FY + 5, C[2]), shrink(low_in, 0.965), 0.8, MASK, 0)              # dark panel with a flat-sided opening for the lens
cut(mask, prism("-y", (0, FY + 7, C[2] - 11.2), rrect(15.8, 13.2, 5.2, 5), 5, MASK, 0))
prism("-y", (0, FY + 12.2, C[2]), shrink(low_in, 0.96), 0.4, WELL, 0)
prism("-y", (0, FY + 3.5, C[2]), shrink(low_in, 0.985), 0.3, COVER, 0)
def lens(u, v, r, y0, h, steps=3):
    """Stepped grey rings going down to a dark coated element. y0 = where it starts, h = how far it stands out."""
    c = (u, y0, C[2] + v)
    lathe("-y", c, [(r, 0), (r, h - 0.3), (r - 0.3, h), (r - 0.9, h)], LENS, 40)
    pr, k = [(r - 0.9, h)], h
    for i in range(steps): k -= 0.55; q = r - 0.9 - i * 0.62; pr += [(q, k), (q - 0.62, k)]
    lathe("-y", c, pr, STEP, 40)
    e = r - 0.9 - steps * 0.62
    lathe("-y", c, [(e + 0.15, k - 0.1), (e - 0.25, k + 0.1)], LENS, 40)
    lathe("-y", c, [(e - 0.2, k - 0.2), (e * 0.8, k + 0.22)], PANE, 32, angle=60)
    lathe("-y", c, [(e * 0.8, k + 0.22), (e * 0.4, k + 0.6), (0, k + 0.7)], COAT, 32, angle=60)
lens(-12.9, 13, 6.9, FY + 12, 6.8, 1)
lens(12.7, 12.4, 7.5, FY + 12, 7.6)
lens(0, -11.2, 6.1, FY + 12, 7)
loft([pod(FY + 30, 1, 53, 53, 13, -0.04), pod(FY + 30.45, 1, 53, 53, 13, -0.04)], WELL, 0, 2, 40)  # where the housing's halves meet
n0 = len(PARTS)
for sx in (1, -1):
    for z in (33, 58): lathe("-y", (sx * 21.5, -37, z), [(3.6, 0), (3.6, 1.6), (2.2, 2.6), (2.2, 4), (3.4, 4.8), (3.4, 6.4), (2.4, 7), (0, 7)], BLACK, 20)  # rubber dampers
    tube([(sx * 9, -57, C[2] + 7), (sx * 13, -62, C[2] + 24), (sx * 17, -48, C[2] + 26), (sx * 14, -38, C[2] + 22)], 1.3, WELL, 8, 14)                       # gimbal cable
MOUNT = PARTS[n0:]
for i in range(9):                                                                      # cooling fins, sunk into the top and bottom
    x = -11 + i * 2.6
    box(x, x + 1.2, -109, -97, 60, 62.7, BLACK, 0.4, 1)
    if i < 8: box(x + 0.7, x + 1.9, -109, -92, 8.3, 11, BLACK, 0.4, 1)
for sx, a in ((1, "+x"), (-1, "-x")):
    # tilt motor: flares out of the housing, ribbed neck, flat cap
    pr = [(17.5, 0), (15.4, 2.2), (14, 4.6), (13.4, 7)]
    for i in range(4): pr += [(13.4, 7.2 + i * 1.9), (14, 7.3 + i * 1.9), (14, 8.3 + i * 1.9), (12.6, 8.4 + i * 1.9), (12.6, 9 + i * 1.9)]
    lathe(a, (sx * 22.5, C[1], C[2]), pr + [(13, 15), (12.4, 16.4), (0, 16.4)], BLACK, 40)
    n0 = len(PARTS)
    # gimbal arm: a rounded ear over the cap, narrowing as it runs back, then turning in behind the housing
    ear = [(C[1] + 11 * math.cos(t), C[2] + 11 * math.sin(t)) for t in [math.pi / 2 + math.pi * i / 12 for i in range(13)]] + [(-73, C[2] - 7.6), (-73, C[2] + 7.6)]
    prism(a, (sx * 38.6, 0, 0), [(sx * y, z) for y, z in ear], 3, BLACK, 0.9, 2)
    hull([(sx * x, y, C[2] + z) for x, y in ((38.6, -75), (41.6, -73.6), (21, -57), (23, -53.6)) for z in (-7.6, 7.6)], BLACK, 0.9, 2)
    MOUNT += PARTS[n0:]
    for v in (15.5, -15.5): screw(a, (sx * 26.2, -86, C[2] + v), 1.1)
n0 = len(PARTS)
box(-22.5, 22.5, -58, -53.8, C[2] - 7.6, C[2] + 7.6, BLACK, 0.9)
lathe("-y", (0, -38, 41), [(17, 0), (17, 12), (16, 13), (15, 13), (15, 17.6), (0, 17.6)], BLACK, 32)
lathe("-y", (0, -38, 41), [(17.1, 9.4), (17.1, 10.2)], METAL, 32)
MOUNT += PARTS[n0:]
MOVING["camera"] = ([o for o in PARTS[CAM0:] if o not in MOUNT], C)                       # tilts on its two side motors; the arm holding them stays put
taken = {o for parts, _ in MOVING.values() for o in parts}
GROUPS = {"drone": ([o for o in PARTS if o not in taken], (0, 0, 0), None), **{n: (parts, at, "drone") for n, (parts, at) in MOVING.items()}}

if arg("--tally"):
    import collections
    t = collections.Counter()
    for o in PARTS: t[(o.data.materials[0].name, len(o.data.polygons))] += sum(len(p.vertices) - 2 for p in o.data.polygons)
    for k, n in t.most_common(28): print("MODEL part", k, n)
finish("drone", arg("--out"), arg("--renders"), cull=True, groups=GROUPS, views=(
    ("site", (0.0, -0.62, 0.78)), ("front", (0.18, -1, 0.3)), ("top", (0, -0.001, 1)), ("back", (-0.6, 0.8, 0.45)), ("side", (1, -0.02, 0.06)), ("belly", (0.3, -0.5, -0.9)),
    ("near-camera", (0.5, -1, 0.35), (0, -100, 50), 48), ("cam-front", (0.02, -1, 0.02), (0, -100, 45), 48), ("cam-quarter", (0.55, -1, 0.42), (0, -98, 45), 50), ("cam-side", (1, -0.12, 0.1), (0, -90, 50), 52), ("near-body", (0.5, -0.8, 0.8), (0, -20, 75), 85), ("near-motor", (0.5, -0.8, 0.6), (150, -80, 50), 55), ("near-hinge", (0.4, -0.35, -0.9), (35, 60, 28), 62), ("near-prop", (0.3, -0.5, 1), (150, -95, 78), 48), ("near-nose", (0.55, -0.8, 0.75), (10, -75, 85), 58), ("near-led", (1, -0.75, 0.15), (155, -80, 50), 48), ("near-rled", (0.75, 0.9, 0.1), (125, 160, 28), 42), ("near-vent", (0.25, -1, 0.75), (0, -84, 97), 27), ("near-vtop", (0.001, -0.05, 1), (0, -84, 97), 34), ("near-reye", (-0.2, 1, 1.5), (0, 80, 91), 27), ("near-deye", (0.3, -0.4, -1), (0, 40, 22), 34), ("near-eye", (0.75, -0.8, 0.12), (34, -96, 81), 20), ("near-back", (-0.5, 1, 0.6), (0, 80, 60), 62)))
