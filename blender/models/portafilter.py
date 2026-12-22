"""Bottomless 58 mm portafilter (KEV-553), after Sworks Design's: an open-frame polished stainless head with side windows,
two flat lugs, a flared black handle with a knurled end cap, and an empty precision basket with its holes drilled through.
Four separate, complete objects for later animation: BASKET, HEAD (ring, lugs, neck), SPRING, HANDLE; joined only at export.
Sizes come from camera fits to the maker's photos (reference/portafilter/sworks), scaled by the 58 mm bore; about +-1.5 mm.
No logos. The basket's centre is the origin, the handle runs along +x, z is up, it rests on the frame's front and the handle's flared collar. Units mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils import Matrix
from mathutils.geometry import delaunay_2d_cdt
STEEL = mat("steel", "cac9c7", metal=1.0, rough=0.11); BRUSH = mat("brushed", "c2c2c1", metal=1.0, rough=0.3); BLACK = mat("grip", "0c0c0d", rough=0.4)
H = 25.6                                    # rim face of the head above the lowest point of its frame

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

# ===== HEAD: the cast ring, one piece with its lugs and neck =====
# Lower edge of the frame as depth below the rim, by angle from the handle (0) to the front (180); measured off the side photos.
BOTTOM = [(0, 22.5), (25, 23.6), (50, 24.2), (60, 23.2), (66, 16.5), (72, 13), (90, 12.4), (105, 12.8), (112, 14.2), (119, 18), (126, 24), (131, 25.6), (150, 25.6), (164, 25.2), (180, 23.4)]
# Upper edge of the front strap: where it is deeper than the band (7), there is a window between them.
WINDOW = [(121, 7), (126, 10), (131, 16.5), (137, 21), (146, 21.6), (160, 21.6), (172, 19.4), (180, 19)]
def r_out(d): return 35.0 - max(0, d - 7) * 0.085          # the skirt draws in a little below the band
def head_ring():
    ths = sorted({i * 2.0 for i in range(180)} | {s * k % 360 for k, _ in BOTTOM + WINDOW for s in (1, -1)})
    bm = bmesh.new(); cols = []
    for t in ths:
        a = math.radians(t); q = 180 - abs(180 - t); b = lerp(BOTTOM, q); w = lerp(WINDOW, q) if q > 121 else 7.0
        def V(r, d): return bm.verts.new((r * math.cos(a), r * math.sin(a), H - d))
        outer = [V(32.6, 0), V(33.0, 0.35), V(33.0, 1.5), V(35.0, 1.7), V(r_out(7), 7)]
        low = [V(r_out(w), w), V(r_out(b) - 0.1, b - 0.45), V(r_out(b) - 0.6, b)]
        inlow = [V(31.1, b), V(30.7, b - 0.45), V(30.6, w)]
        inner = [V(30.6, 10.0), V(31.5, 9.7), V(31.5, 8.3), V(30.6, 8.0), V(30.6, 7), V(30.6, 0.5), V(31.1, 0)]     # spring groove and lead-in
        if w >= 8.0: inner = inner[4:]
        elif w > 7: inner = inner[4:]
        cols.append((w, outer, low, inlow, inner))
    def face(*v):
        u = []
        for x in v:
            if x not in u and not any((x.co - y.co).length < 1e-4 for y in u): u.append(x)
        if len(u) > 2: bm.faces.new(u)
    def strip(a, b):
        for i in range(len(a) - 1): face(a[i], b[i], b[i + 1], a[i + 1])
    for (w0, o0, l0, n0, i0), (w1, o1, l1, n1, i1) in zip(cols, cols[1:] + cols[:1]):
        strip(o0, o1); strip(l0, l1); face(l0[-1], l1[-1], n1[0], n0[0]); strip(n0, n1)
        g0, g1 = i0[-3:], i1[-3:]; strip(g0, g1)                       # bore above the band's lower edge
        face(i0[-1], i1[-1], o1[0], o0[0])                              # top face
        if w0 > 7 or w1 > 7:                                            # window: the band's underside and the strap's top
            face(o0[-1], i0[-3], i1[-3], o1[-1]); face(l0[0], l1[0], n1[-1], n0[-1])
        else:                                                           # closed: join band to skirt, groove included
            a, b = i0[:-2], i1[:-2]
            a = [n0[-1]] + a if len(i0) > 3 else a; b = [n1[-1]] + b if len(i1) > 3 else b
            if len(a) == len(b): strip(a, b)
            else:                                                       # one side of a window corner has no groove points
                long, short = (a, b) if len(a) > len(b) else (b, a)
                for i in range(len(long) - 1): face(long[i], long[i + 1], short[-1] if i else short[0])
                face(long[0], short[0], short[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=8)
    return _obj(bm, STEEL, angle=35)
head_ring()

def arc_pts(r, a0, a1, n=10): return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
for c in (90, 270):                                              # locking lugs: a flat ear under the lip, corners cut back
    out = arc_pts(40.0, c - 13.5, c + 13.5) + arc_pts(38.3, c + 16.5, c + 17, 1) + arc_pts(34.3, c + 17, c - 17) + arc_pts(38.3, c - 17, c - 16.5, 1)
    prism("+z", (0, 0, H - 7.0), out, 5.0, STEEL, 0.9, 3)

# neck: a web up the skirt, then an 18 mm stem with a flat thumb rest on top and an oval cut beneath, and the M10 stud
NZ = H - 16.0
web = [(31.5, NZ - 5), (39.8, NZ - 5), (39.8, NZ + 4.6), (39.2, NZ + 5.78), (37.8, NZ + 6.35), (37.0, NZ + 7.2), (36.6, NZ + 8.2), (36.5, NZ + 8.8), (31.5, NZ + 8.8)]
prism("+y", (0, -7.35, 0), [(-x, z) for x, z in web], 14.7, STEEL, 0.25)      # sweeps down from the ring into the thumb rest, as wide as the rest is
def along_x(profile, z, m, seg=56, angle=35): return lathe("+x", (0, 0, z), profile, m, seg, angle)
stem = along_x([(0, 32.0), (9.2, 32.0), (9.2, 62), (8.8, 63), (8.8, 74.2), (8.2, 75), (0, 75)], NZ, STEEL)
wedge = lambda pts: hull([(x, y, z) for x, z in pts for y in (-14, 14)], STEEL, 0)
cut(stem, wedge([(31, NZ + 5.6), (50.5, NZ + 5.6), (55, NZ + 9.4), (55, NZ + 14), (31, NZ + 14)]),
          wedge([(40, NZ - 14), (59, NZ - 14), (59, NZ - 10), (51, NZ - 6.4), (43, NZ - 6.4)]))
bpy.context.view_layer.objects.active = stem; bpy.ops.object.select_all(action="DESELECT"); stem.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(12))    # crisp edges where the flats meet the round stem
thread = [(0, 74.6), (4.9, 74.6)] + [(r, 76 + i * 1.5 + dx) for i in range(5) for r, dx in ((4.2, 0), (5.0, 0.6), (5.0, 0.9), (4.2, 1.5))] + [(3.6, 84.4), (0, 84.4)]
along_x(thread, NZ, STEEL, 24, 20)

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

# ===== HANDLE: black, flared at the collar, waisted, swelling to the butt; knurled cap with a recessed face; screws on the M10 stud =====
HANDLE = len(PARTS)
keys = [(70.6, 15.9), (72, 16.5), (74.5, 16.1), (78, 13.6), (83, 11.1), (89, 10.0), (96, 9.9), (108, 10.7), (122, 11.7), (145, 13.0), (170, 14.8), (190, 16.4), (195.5, 16.8)]
grip = curve(keys); xs = [a[0] + (b[0] - a[0]) * i / 5 for a, b in zip(keys, keys[1:]) for i in range(5)] + [keys[-1][0]]
along_x([(0, 84.8), (5.3, 84.8), (5.3, 70.0), (14.6, 70.0)] + [(grip(x)[0], x) for x in xs] + [(15.6, 196.0), (15.6, 196.9), (0, 196.9)], NZ, BLACK, 72, 35)
knurl("+x", (0, 0, NZ), 16.7, 0.3, 72, 196.6, 200.6, BLACK)
along_x([(16.3, 200.4), (16.3, 201.0), (13.8, 203.0), (11.8, 203.0), (11.2, 202.2), (0, 202.2)], NZ, BLACK, 72, 25)

# ===== rest it as a real one lies: the handle is fatter than the head is deep, so it stands on the collar's flare and the frame's front =====
def low(a, parts): M = Matrix.Rotation(a, 3, "Y"); return min((M @ v.co).z for o in parts for v in o.data.vertices)
a0, a1 = -0.2, 0.0
for _ in range(30):
    m = (a0 + a1) / 2
    if low(m, PARTS[HANDLE:]) < low(m, PARTS[:HANDLE]): a1 = m          # turning -Y lifts +x and lets the head down
    else: a0 = m
M = Matrix.Rotation(a0, 4, "Y"); T = Matrix.Translation((-(M @ Vector((0, 0, H / 2))).x, 0, -low(a0, PARTS))) @ M     # basket centre back over the origin
for o in PARTS: o.data.transform(T)
print("MODEL rest: handle up %.2f deg; basket mid %s mm, handle ends %s %s" % (math.degrees(-a0), [round(c, 1) for c in T @ Vector((0, 0, H / 2))],
      [round(c, 1) for c in T @ Vector((70, 0, NZ))], [round(c, 1) for c in T @ Vector((203, 0, NZ))]))

VIEWS = (("site", (0.0, -0.62, 0.78)), ("top", (0.0, -0.02, 1), (0, 0, 14), 40), ("under", (-0.25, -0.35, -1), (5, 0, 10), 52), ("side", (0.0, -1, 0.02)),
         ("joint", (0.25, -0.75, 0.65), (50, 0, 14), 28), ("lug", (-0.45, -0.85, 0.35), (0, -36, 20), 18), ("handle", (0.5, -0.6, 0.8)),
         ("neck", (0.8, -0.45, 0.75), (25, 0, 16), 52), ("below", (0.3, -0.5, -0.8), (40, 0, 10), 40), ("frame", (-0.9, -0.45, -0.2), (0, 0, 14), 42), ("below2", (-0.75, -0.35, -0.55), (5, 0, 12), 48))
finish("portafilter", arg("--out"), arg("--renders"), views=VIEWS, cull=True)
