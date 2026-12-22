"""Bottomless 58 mm lie-flat portafilter (KEV-553), after Weber Workshops' Buck: a closed polished stainless ring with a flat base, a neck
whose flat underside is level with that base, and a slim straight black rubber handle, so it rests level on the counter with no stand.
Four separate, complete objects for later animation: BASKET, HEAD (ring, lugs, neck), SPRING, HANDLE; joined only at export.
Sizes are read off the maker's photos (reference/portafilter/flat/buck), scaled by the 70 mm ring; about +-1.5 mm. No logos.
The basket's centre is the origin, the handle runs along +x, z is up, and everything rests on z = 0. Units mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils.geometry import delaunay_2d_cdt
STEEL = mat("steel", "cac9c7", metal=1.0, rough=0.11); BRUSH = mat("brushed", "c2c2c1", metal=1.0, rough=0.3); BLACK = mat("grip", "101113", rough=0.55)
H = 25.6                                    # rim face of the head above its flat base

def lerp(keys, x):
    if x <= keys[0][0]: return keys[0][1]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if x <= b: return p + (q - p) * (x - a) / (b - a)
    return keys[-1][1]
def ring(r, w, seg=128): return [(r * math.cos(TAU * i / seg), r * math.sin(TAU * i / seg), w) for i in range(seg)]
def revolve(profile, m, seg=128, angle=35):
    """A closed (r, z) outline spun round z; winding is worked out for us."""
    bm = bmesh.new(); R = [[bm.verts.new(q) for q in ring(r, z, seg)] for r, z in profile]
    for a, b in zip(R, R[1:] + R[:1]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    return _obj(bm, m, angle=angle)

# ===== HEAD: ring, lugs, and neck =====
revolve([(31.1, H), (32.6, H), (33.0, H - 0.35), (33.0, H - 1.5), (35.0, H - 1.7), (35.0, H - 7.0), (34.6, H - 7.4), (34.6, 0.7), (33.9, 0), (31.0, 0), (30.6, 0.4),
         (30.6, H - 10.0), (31.5, H - 9.7), (31.5, H - 8.3), (30.6, H - 8.0), (30.6, H - 0.5)], STEEL)       # with the spring's groove inside

def arc_pts(r, a0, a1, n=10): return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
for c in (90, 270):                                              # locking lugs: a flat ear under the lip, corners cut back
    out = arc_pts(40.0, c - 13.5, c + 13.5) + arc_pts(38.3, c + 16.5, c + 17, 1) + arc_pts(34.3, c + 17, c - 17) + arc_pts(38.3, c - 17, c - 16.5, 1)
    prism("+z", (0, 0, H - 7.0), out, 5.0, STEEL, 0.9, 3)

# neck: sweeps out of the ring, flat underneath right to a point at the handle; on top a thumb scoop, a ridge, then a flat that runs out into the round
NZ = 11.6                                   # the handle's axis: its own radius above the counter, so it lies flat
def along_x(profile, z, m, seg=56, angle=35): return lathe("+x", (0, 0, z), profile, m, seg, angle)
SIDE = [(30, 18.5), (31.5, 16.8), (33, 15.3), (35, 13.9), (37.5, 12.9), (41, 12.2), (47, 11.9), (54, 11.7), (61, NZ), (66.5, NZ)]      # half-width
DEEP = [(30, 26), (36, 19), (41, 14), (47, 9.5), (53, 5.6), (59, 2.4), (63, 0.8), (66.5, 0.0)]      # how far the blank hangs below the counter before the flat is milled
def neck():
    """Turned and milled like the real one: a solid that swells toward the ring, then one flat cut underneath and one shaped cut on top."""
    rows = []
    for x in sorted({k for q in (SIDE, DEEP) for k, _ in q} | {30 + 1.25 * i for i in range(29)}):
        w, d = lerp(SIDE, x), lerp(DEEP, x)
        rows.append([(x, w * math.cos(t), NZ + (NZ if math.sin(t) > 0 else NZ + d) * math.sin(t)) for t in (TAU * i / 72 for i in range(72))])
    blank = loft(rows, STEEL, angle=24)
    scoop_ = [(34.8 + 10 * i / 14, 18.3 - 3.1 * math.sin(math.pi / 2 * i / 14)) for i in range(15)]                 # thumb scoop, easing down from the ring
    over = [(28, 18.3)] + scoop_ + [(50.4, 15.2), (50.7, 15.5), (51, 17.4), (51.4, 17.8), (63.4, 23.7), (63.4, 45), (28, 45)]   # then the ridge, and a flat running out into the round
    return cut(blank, box(20, 80, -40, 40, -60, 0, STEEL, 0), prism("+y", (0, -40, 0), [(-x, z) for x, z in over], 80, STEEL, 0),
               lathe("+z", (0, 0, -5), [(0, 0), (32.6, 0), (32.6, 50), (0, 50)], STEEL, 128))                  # and trimmed inside the ring's wall
neck()
thread = [(0, 66)] + [(r, 66.6 + i * 1.5 + dx) for i in range(6) for r, dx in ((4.2, 0), (5.0, 0.6), (5.0, 0.9), (4.2, 1.5))] + [(3.6, 76.4), (0, 76.4)]
along_x(thread, NZ, STEEL, 24, 20)                               # M10 stud

# ===== SPRING: the wire clip in the groove that grips the basket, open toward the handle =====
def spring():
    bm = bmesh.new(); R = []
    for i in range(121):
        a = math.radians(14 + 332 * i / 120); c, s = math.cos(a), math.sin(a)
        R.append([bm.verts.new(((30.55 + 0.6 * math.cos(q)) * c, (30.55 + 0.6 * math.cos(q)) * s, H - 9 + 0.6 * math.sin(q))) for q in (TAU * j / 8 for j in range(8))])
    for a, b in zip(R, R[1:]):
        for j in range(8): bm.faces.new((a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]))
    bm.faces.new(R[0]); bm.faces.new(R[-1])
    return _obj(bm, BRUSH, angle=60)
spring()

# ===== BASKET: empty precision basket, 58 mm, its floor drilled through =====
TOP, FLOOR, T, FIELD = H + 1.2, 0.5, 0.7, 26.2          # flange top, floor underside, floor thickness, radius of the drilled disc
# inside: brushed. Wall tapers slightly, with a shallow retaining ridge at the spring's height; the rim is rolled.
inside = [(FIELD, FLOOR + T), (27.0, FLOOR + T), (28.1, FLOOR + 1.15), (28.9, FLOOR + 2.1), (29.15, FLOOR + 3.4),
          (29.3, H - 10.4), (29.55, H - 9), (29.32, H - 7.6), (29.45, H - 1.0), (29.7, H + 0.35), (30.4, H + 1.0), (31.3, TOP), (33.5, TOP), (34.15, TOP - 0.25), (34.4, TOP - 0.7)]
outside = [(34.4, TOP - 0.7), (34.15, H), (33.6, H), (30.9, H), (30.3, H - 0.25), (30.05, H - 0.9), (29.92, H - 7.6), (30.15, H - 9), (29.9, H - 10.4),
           (29.75, FLOOR + 3.6), (29.45, FLOOR + 2.0), (28.6, FLOOR + 0.8), (27.3, FLOOR + 0.1), (26.6, FLOOR), (FIELD, FLOOR)]
def skin(profile, m, inward):
    bm = bmesh.new(); R = [[bm.verts.new(q) for q in ring(r, z)] for r, z in profile]
    for a, b in zip(R, R[1:]):
        for i in range(128): bm.faces.new((a[i], a[(i + 1) % 128], b[(i + 1) % 128], b[i]))
    bm.normal_update()
    f = R and next(iter(bm.faces))                               # the first band lies on the floor: inside faces up, outside down
    if (f.normal.z > 0) != inward: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return _obj(bm, m, angle=45, recalc=False)
skin(inside, BRUSH, True); skin(outside, STEEL, False)

def floor():
    """The drilled disc: a hex field at the real 2 mm pitch. Holes are 0.7 mm (real ones about 0.3) so light still shows at card size."""
    P, HR, N = 2.0, 0.36, 6
    centres = [(x, y) for j in range(-15, 16) for i in range(-15, 16) for x, y in [((i + 0.5 * (j % 2)) * P, j * P * math.sqrt(3) / 2)] if math.hypot(x, y) <= 24.9]
    pts = [Vector((x, y)) for x, y, _ in ring(FIELD, 0)]; edges = [(i, (i + 1) % 128) for i in range(128)]
    for x, y in centres:
        k = len(pts); pts += [Vector((x + HR * math.cos(TAU * i / N), y + HR * math.sin(TAU * i / N))) for i in range(N)]
        edges += [(k + i, k + (i + 1) % N) for i in range(N)]
    V, _, F, *rest = delaunay_2d_cdt(pts, edges, [], 0, 1e-6)
    assert len(V) == len(pts)
    at = {}
    for i, (x, y) in enumerate(centres):
        at[(round(x / P * 2), round(y / (P * math.sqrt(3) / 2)))] = i
    def holed(tri):
        k = rest[0] if False else None
        c = (V[tri[0]] + V[tri[1]] + V[tri[2]]) / 3; j = round(c.y / (P * math.sqrt(3) / 2)); i = round(c.x / P * 2)
        return any((n := at.get((i + di, j + dj))) is not None and (c - Vector(centres[n])).length < HR * math.cos(math.pi / N) for di in (-1, 0, 1) for dj in (-1, 0, 1))
    F = [f for f in F if not holed(f)]
    for z, up, m in ((FLOOR + T, True, BRUSH), (FLOOR, False, STEEL)):
        bm = bmesh.new(); vs = [bm.verts.new((v.x, v.y, z)) for v in V]
        for f in F:
            face = bm.faces.new([vs[i] for i in f]); face.normal_update()
            if (face.normal.z > 0) != up: face.normal_flip()
        _obj(bm, m, recalc=False)
    bm = bmesh.new()
    for x, y in centres:                                         # hole walls, facing into the hole
        a, b = ([bm.verts.new((x + HR * math.cos(TAU * i / N), y + HR * math.sin(TAU * i / N), z)) for i in range(N)] for z in (FLOOR, FLOOR + T))
        for i in range(N): bm.faces.new((a[i], b[i], b[(i + 1) % N], a[(i + 1) % N]))
    _obj(bm, BRUSH, angle=70, recalc=False)
    print("MODEL holes:", len(centres))
floor()

# ===== HANDLE: a plain, straight rubber grip, no fatter than its axis is high; screws on the M10 stud =====
along_x([(0, 77), (5.3, 77), (5.3, 66.8), (10.9, 66.8), (11.5, 67.4), (11.55, 90), (11.55, 175.4), (11.3, 176.3), (10.6, 177), (0, 177)], NZ, BLACK, 80, 35)
low = [min(v.co.z for v in o.data.vertices) for o in PARTS]; print("MODEL rest: lowest point %.2f mm, handle %.2f mm above the counter" % (min(low), low[-1]))

VIEWS = (("site", (0.0, -0.62, 0.78)), ("top", (0.0, -0.02, 1), (0, 0, 14), 40), ("under", (-0.25, -0.35, -1), (5, 0, 10), 52), ("side", (0.0, -1, 0.02)), ("level", (0.0, -1, 0.0), (62, 0, 13), 75), ("buck", (0.75, -0.75, 0.6), (42, 0, 12), 42), ("flat", (0.15, -0.12, -1), (62, 0, 10), 75),
         ("joint", (0.25, -0.75, 0.65), (50, 0, 14), 28), ("lug", (-0.45, -0.85, 0.35), (0, -36, 20), 18), ("handle", (0.5, -0.6, 0.8)),
         ("neck", (0.8, -0.45, 0.75), (25, 0, 16), 52), ("below", (0.3, -0.5, -0.8), (40, 0, 10), 40), ("frame", (-0.9, -0.45, -0.2), (0, 0, 14), 42), ("below2", (-0.75, -0.35, -0.55), (5, 0, 12), 48))
finish("portafilter", arg("--out"), arg("--renders"), views=VIEWS, cull=True)
