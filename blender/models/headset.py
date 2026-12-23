"""Mixed-reality headset (KEV-553), after the Apple Vision Pro with the Solo Knit Band; no logo. Sizes come from Apple's published
dimensional drawings (glass 175.5 x 100.6, 229 front to back). Modelled level, then tipped to rest on the glass and the band. Units mm.
Front faces -Y, x to the viewer's right, z up. The digital crown and the fit dial are on the wearer's right, our left (-x)."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
GLASS = mat("glass", "05080f", rough=0.04); VISOR = mat("visorglass", "030406", rough=0.02); ALU = mat("satin", "c3c5c8", metal=0.9, rough=0.36); LINE = mat("well", "0a0a0c", rough=0.7); VENT = mat("vent", "08080a", rough=0.8)
SEAL = mat("fabric", "a9a8a6", rough=0.9); CUSHION = mat("fabric2", "5c5b5c", rough=0.95); WHITE = mat("strap", "dcdcdb", rough=0.5); POD = mat("pod", "e4e4e3", rough=0.45); KNIT = mat("fabric3", "b9b8b6", rough=0.95); DARK = mat("fabric4", "4a4a4c", rough=0.95); FLAP = mat("fabric5", "1d1d1f", rough=0.95)
INNER = mat("inner", "0c0c0e", rough=0.7); LENSM = mat("lensglass", "0b0c14", rough=0.05, coat=1.0); BEZ = mat("rubber", "18181a", rough=0.7); ORANGE = mat("orange", "e2571c", rough=0.6); STEEL = mat("steel", "c9cbce", metal=1.0, rough=0.25)
HALF = [(0, 100.5), (18, 100.4), (36, 99.4), (52, 96.6), (65, 91.2), (75.5, 82.6), (83, 70.5), (87, 57), (87.77, 46), (86, 33), (80.5, 20.5), (71.5, 9.8), (59.5, 2.6), (46.5, 0.05), (35, 2), (25, 7.4), (16, 14.4), (8, 19.9), (0, 21.6)]
def smooth(pts, n):
    """Even points along a rounded curve through pts (Catmull-Rom)."""
    out = []; P = [Vector(p) for p in pts]; P = [Vector((-P[1].x, P[1].y))] + P + [Vector((-P[-2].x, P[-2].y))]
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(8): t = k / 8; out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2]); L = [0]
    for a, b in zip(out, out[1:]): L.append(L[-1] + (b - a).length)
    res = []; j = 0
    for i in range(n + 1):
        s = L[-1] * i / n
        while j < len(L) - 2 and L[j + 1] < s: j += 1
        res.append(out[j].lerp(out[j + 1], (s - L[j]) / max(1e-6, L[j + 1] - L[j])))
    return res
R = smooth(HALF, 66); OUT = R + [Vector((-p.x, p.y)) for p in R[-2:0:-1]]; C = Vector((0, 56)); N = len(OUT)
NRM = []
for i in range(N): d = OUT[(i + 1) % N] - OUT[i - 1]; q = Vector((d.y, -d.x)).normalized(); NRM.append(q if q.dot(OUT[i] - C) > 0 or OUT[i].y < 25 and q.y < 0 else -q)
def rim(x): return 17 + 32 * (abs(x) / 87.77) ** 2.1
def ring(inset, dy, s=1.0, f=None):
    """The outline moved in by `inset`, shrunk by s about its middle, `dy` behind the glass edge (or at depth f(x))."""
    out = []
    for p, n in zip(OUT, NRM):
        q = C + (p - n * inset - C) * s; out.append((q.x, (f(q.x) if f else rim(q.x)) + dy, q.y))
    return out
# ---- cover glass: one piece, curved both ways, wrapping back to the metal
R2 = smooth(HALF, 88); G = R2 + [Vector((-p.x, p.y)) for p in R2[-2:0:-1]]; ELL = []      # twice as fine as the rest, for clean reflections; the nose notch fades out towards the middle
for p in G: d = p - C; ELL.append(C + d / math.sqrt((d.x / 87.77) ** 2 + (d.y / (47 if d.y > 0 else 40)) ** 2))
g = [[(q.x, rim(q.x) + 1.2, q.y) for q in (C + (p - C) * 0.985 for p in G)]]
for i in range(21):
    s = math.sin(math.pi / 2 * (1 - i / 20.4)); dome = 17 * (1 - max(0, 1 - s ** 2.5) ** 0.5); k = max(0, (s - 0.25) / 0.75) ** 1.7; q = [C + (e.lerp(p, k) - C) * s for p, e in zip(G, ELL)]; g.append([(p.x, 32 * (abs(p.x) / 87.77) ** 2.1 + dome, p.y) for p in q])
b = next(n for n in VISOR.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Alpha"].default_value = 0.22; b.inputs["IOR"].default_value = 1.6
UNDER = dull(mat("visorinner", "ffffff", rough=0.5)); t = UNDER.node_tree; a = t.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"; t.links.new(a.outputs["Color"], next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
BRIGHT = 16        # such dark colours would be rounded into visible bands, so they are stored brighter; models.ts darkens them again (previews here look too bright)
loft(g, VISOR, 35, (False, True))
# behind it: a dark layer, smoky brown towards the bottom and faintly violet where the outer display sits, then the front sensors
def tint(x, z, s):
    ease = lambda t: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, t))); low = ease((35 + 0.0036 * x * x - z) / 9); c = [0.002 + 0.0115 * low, 0.0024 + 0.0088 * low, 0.0045 + 0.0042 * low]      # the outer display ends in a wave above the nose
    for t in (-1, 1): h = math.exp(-((x - t * 31) / 21) ** 2 - ((z - 62) / 13) ** 2); k = math.exp(-((x - t * 22) / 9) ** 2 - ((z - 62) / 12) ** 2); c = [c[0] + 0.006 * h + 0.007 * k, c[1] + 0.004 * h + 0.001 * k, c[2] + 0.03 * h + 0.004 * k]
    edge = ease((s - 0.93) / 0.025) * ease((50 - z) / 12); return [q + (0.0012 - q) * edge for q in c]      # black border along the lower edge
E1 = []
for q in OUT: d = q - C; E1.append(C + d / math.sqrt((d.x / 87.77) ** 2 + (d.y / (47 if d.y > 0 else 40)) ** 2))
V, F, SV = [], [], []
for i in range(19):
    s = math.sin(math.pi / 2 * (1 - i / 18)); SV += [s] * N; dome = 17 * (1 - max(0, 1 - s ** 2.5) ** 0.5); k = max(0, (s - 0.25) / 0.75) ** 1.7
    for q, e in zip(OUT, E1): w = C + (e.lerp(q, k) - C) * s * 0.982; V.append((w.x, 32 * (abs(w.x) / 87.77) ** 2.1 + dome + 0.4 + 2.0 * (1 - s ** 4), w.y))
F = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(17) for j in range(N)]; V = V[:18 * N] + [V[18 * N]]; F += [(17 * N + j, 17 * N + (j + 1) % N, 18 * N) for j in range(N)]
def facing(V, F):
    """Turn every face towards the front."""
    out = []
    for f in F: a, b, c = (Vector(V[i]) for i in f[:3]); n = (b - a).cross(c - a); m = sum((Vector(V[i]) for i in f), Vector()) / len(f) - Vector((0, 60, 52)); out.append(f if n.dot(m) > 0 else f[::-1])
    return out
F = facing(V, F); picture(V, F, [[BRIGHT * c for c in tint(v[0], v[2], q)] for v, q in zip(V, SV)], [UNDER])
from mathutils.bvhtree import BVHTree
INNER_SKIN = BVHTree.FromPolygons([Vector(v) for v in V], F)
def oval(ra, rb, n=28): return [(ra * math.cos(TAU * i / n), rb * math.sin(TAU * i / n)) for i in range(n)]
def under(x, z, outline, steps, lift=0.3, side=False):
    """Something behind the glass, painted on a patch that hugs the dark layer: steps = (scale, colour) from the middle out, None = no fill inside."""
    aim = Vector((0, 1, 0)); c = Vector((x, -50, z)); U, W = Vector((1, 0, 0)), Vector((0, 0, 1))
    if side: h = INNER_SKIN.ray_cast(c, aim); aim = -h[1]; U = aim.cross(W).normalized(); W = U.cross(aim).normalized(); c = h[0] - aim * 8
    def at(u, v): o = c + U * u + W * v; h = INNER_SKIN.ray_cast(o, aim); h = h if h[0] else INNER_SKIN.find_nearest(Vector((o.x, rim(o.x) + 8, o.z))); return tuple(h[0] - aim * lift)
    dense = []                                                 # long straight edges would cut through the curve, so add points along them
    for a, b in zip(outline, outline[1:] + outline[:1]): k = max(1, math.ceil(math.dist(a, b) / 1.6)); dense += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    outline = dense; n = len(outline); V, F, K = [], [], []; solid = steps[0][0] == 0
    if solid: V, K = [at(0, 0)], [steps[0][1]]; F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    b = len(V); rest = steps[1:] if solid else steps
    for k, q in rest: V += [at(u * k, v * k) for u, v in outline]; K += [q] * n
    F += [(b + i * n + j, b + i * n + (j + 1) % n, b + (i + 1) * n + (j + 1) % n, b + (i + 1) * n + j) for i in range(len(rest) - 1) for j in range(n)]
    picture(V, facing(V, F), [[BRIGHT * q for q in c] for c in K], [UNDER])
# Layout measured from a straight-on photo and iFixit's glass-off teardown. All black on black: seen close up, not from afar.
K0, K1, K2, RIM = (0.0012, 0.0012, 0.0014), (0.0035, 0.0036, 0.004), (0.0065, 0.0066, 0.007), (0.013, 0.013, 0.0135)
def pill(w, h, turn, n=9): c, d = math.cos(turn), math.sin(turn); return [(u * c - v * d, u * d + v * c) for u, v in rrect(w, h, min(w, h) / 2 - 0.01, n)]
def lens(x, z, r, side=False, lift=0.5, core=0.17):
    under(x, z, oval(r, r, 32), [(0, (0.017, 0.018, 0.021)), (core * 0.6, (0.008, 0.0085, 0.0105)), (core, K0), (core + 0.2, K1), (core + 0.23, RIM), (core + 0.27, K1), (0.72, K0), (0.88, K0), (0.93, RIM), (0.97, K2), (1, K0)], lift, side)
for s in (-1, 1):
    under(s * 44.6, 13.0, pill(28.6, 14.2, -s * 0.25), [(0, K1), (0.3, K1), (0.6, K1), (0.9, K1), (0.96, K0), (1, K2)], 0.25)      # plate holding the pair
    lens(s * 38, 14.7, 5.9); lens(s * 51.6, 11.2, 4.7, core=0.24)                                                                    # colour camera, then the smaller tracking camera
    lens(s * 80.5, 32.4, 4.6, True, core=0.3)                                                                                      # side camera, round the corner
    under(s * 23.6, 22.4, oval(6.1, 6.1, 40), [(0.955, K0), (1, K0)], 0.25)                                                      # face camera and its projector: just an outline
    under(s * 63, 8.6, pill(10.5, 7.6, s * 0.55), [(0, K0), (0.5, K0), (1, K0)], 0.2)                                              # dark tab at the corner
under(0, 32.2, rrect(9, 13, 4.45, 10), [(0.945, K0), (1, K0)], 0.25)                                                               # depth scanner above the nose
loft([ring(1.1, 0.4), ring(1.1, 3.0)], LINE, 40, (False, False))
# ---- aluminium frame: a solid ring, so the vents and speaker holes are really cut into it
PR = [(1.6, 1.4), (0.5, 1.5), (0.1, 2.0), (0.1, 4.5), (0.7, 9), (2.1, 13.5), (4.4, 17), (6.4, 18.6), (8.5, 19)]
def band_loop(rings, m, angle):
    """Skin through closed rings that also joins the last ring back to the first."""
    bm = bmesh.new(); V = [[bm.verts.new(q) for q in r] for r in rings]; n = len(V[0])
    for a, b in zip(V, V[1:] + V[:1]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return _obj(bm, m, angle=angle)
frame = band_loop([ring(a, b) for a, b in PR + [(9.5, 17.5), (9.5, 4), (3, 2.2)]], ALU, 45)
ARC = [0]
for a, b in zip(R, R[1:]): ARC.append(ARC[-1] + (b - a).length)
def skin(a, dy, lift=0.0):
    """Point and outward normal on the frame, `a` mm round its edge from the top middle (right is +), dy behind the glass edge."""
    s = 1 if a >= 0 else -1; a = min(abs(a), ARC[-1] - 1e-4); i = next(k for k in range(66) if ARC[k + 1] >= a); t = (a - ARC[i]) / (ARC[i + 1] - ARC[i]); p, n = OUT[i].lerp(OUT[i + 1], t), NRM[i].lerp(NRM[i + 1], t)
    j = next(k for k in range(len(PR) - 1) if PR[k + 1][1] >= dy); (a0, b0), (a1, b1) = PR[j], PR[j + 1]; q = p - n * (a0 + (a1 - a0) * (dy - b0) / (b1 - b0)); nn = Vector((s * n.x, 0.12, n.y)).normalized()
    return Vector((s * q.x, rim(q.x) + dy, q.y)) + nn * lift, nn
def arc(x, bottom=False):
    """Distance round the edge to the point at x, on the top or the bottom."""
    k = next(i for i in (range(65, 0, -1) if bottom else range(66)) if (OUT[i].x >= x if bottom else OUT[i + 1].x >= x)); lo, hi = OUT[k].x, OUT[k + 1].x; return ARC[k] + (x - lo) / (hi - lo) * (ARC[k + 1] - ARC[k])
def slot_rows(a0, a1, dy, half, n):
    """Stations along a round-ended slot: (position, half width)."""
    c = [a0 + half * (1 - math.cos(math.pi / 2 * i / 6)) for i in range(7)]; w = [half * max(0.06, math.sin(math.pi / 2 * i / 6)) for i in range(7)]
    mid = [a0 + half + (a1 - a0 - 2 * half) * i / n for i in range(1, n)]; return list(zip(c, w)) + [(q, half) for q in mid] + [(a0 + a1 - q, h) for q, h in reversed(list(zip(c, w)))]
def spot(a, dy, outline, lifts, m):
    """A small piece lying on the frame, its outline (along, back) shrinking as it rises: lifts = (height, shrink)."""
    return loft([[skin(a + u * k, dy + v * k, h)[0] for u, v in outline] for h, k in lifts], m, 35, (False, True))
from mathutils import Matrix
def seat(p, n):
    z = n.normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); return Matrix.Translation(p) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
def turned(profile, m, M, seg=40, angle=30):
    o = lathe("+z", (0, 0, 0), profile, m, seg, angle); o.data.transform(M); return o
def fluted(r, depth, n, w0, w1, m, M):
    o = knurl("+z", (0, 0, 0), r, depth, n, w0, w1, m, 0.6); o.data.transform(M)
VENTS = [(s * 4, s * 51) for s in (-1, 1)]; cutters = []
for a0, a1 in VENTS:
    lo, hi = min(a0, a1), max(a0, a1)
    cutters.append(loft([[skin(q, 8.8 + v, h)[0] for v, h in ((-w, 1.5), (w, 1.5), (w, -4), (-w, -4))] for q, w in slot_rows(lo, hi, 8.8, 2.7, 14)], ALU, 30))
CAM = arc(40, True); NEAR = arc(53, True); bores = []
for s in (-1, 1):                                              # speaker holes under each side: four staggered rows, running up round the corner
    for r, dy in enumerate((3.8, 7.0, 10.2, 13.2)): bores += [(s * (NEAR - 3.9 * (i + (0.5, 0, 0.5, 0)[r])), dy) for i in range((0 if r else 1), 9)]
bm = bmesh.new()
for a, dy in bores:
    lo, hi = ([bm.verts.new(skin(a + u, dy + v, h)[0]) for u, v in oval(1.42, 1.42, 12)] for h in (-2.2, 1.2)); bm.faces.new(lo); bm.faces.new(hi)
    for i in range(12): bm.faces.new((lo[i], lo[(i + 1) % 12], hi[(i + 1) % 12], hi[i]))
cutters.append(_obj(bm, ALU))
p, n = skin(-arc(63), 9.0); CROWN = seat(p, Vector((n.x, 0.2, n.z))); cutters.append(turned([(0, -1.5), (5.7, -1.5), (5.7, 3), (0, 3)], ALU, CROWN, 56))      # pockets for the crown and the top button
B = arc(63); cutters.append(loft([[skin(q, 9.0 + v, h)[0] for v, h in ((-w, 1.5), (w, 1.5), (w, -0.9), (-w, -0.9))] for q, w in slot_rows(B - 7.4, B + 7.4, 9.0, 3.05, 8)], ALU, 30))
cut(frame, *cutters)
def floor_of(rows, m):
    bm = bmesh.new(); V = [[bm.verts.new(skin(q, dy, h)[0]) for q, dy, h in r] for r in rows]; n0 = skin(rows[0][0][0], rows[0][0][1])[1]
    for a, b in zip(V, V[1:]):
        for i in range(len(a) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.normal_update()
    if sum(f.normal.dot(n0) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return _obj(bm, m, angle=60, recalc=False)
for a0, a1 in VENTS: floor_of([[(q, 8.8 - w, -3.2), (q, 8.8 + w, -3.2)] for q, w in slot_rows(min(a0, a1), max(a0, a1), 8.8, 2.72, 14)], VENT)
bm = bmesh.new()
for a, dy in bores:
    f = bm.faces.new([bm.verts.new(skin(a + u, dy + v, -1.6)[0]) for u, v in oval(1.44, 1.44, 12)]); f.normal_update()
    if f.normal.dot(skin(a, dy)[1]) < 0: f.normal_flip()
_obj(bm, VENT, recalc=False)
for s in (-1, 1):                                              # downward cameras: dark round windows with a lens inside, and three pinholes
    spot(s * CAM, 8.4, oval(6.1, 5.6, 40), ((-0.3, 1), (0.1, 1)), LINE); spot(s * CAM, 8.4, oval(5.8, 5.3, 40), ((0, 1), (0.22, 0.98), (0.26, 0.9), (0.28, 0.6), (0.28, 0.3)), GLASS)
    spot(s * CAM, 8.4, oval(3.3, 3.1, 28), ((0.2, 1), (0.36, 1), (0.36, 0.5)), VENT); spot(s * CAM, 8.4, oval(2.2, 2.1, 24), ((0.3, 1), (0.46, 1), (0.56, 0.6), (0.58, 0.3)), GLASS)
    for a, dy in ((CAM - 9, 9.5), (CAM + 8.6, 6.6), (CAM + 9.6, 10.6)): spot(s * a, dy, oval(0.7, 0.7, 10), ((-0.2, 1), (0.1, 1)), LINE)
turned([(5.75, -1.35), (0, -1.35)], LINE, CROWN, 56)           # digital crown: low, with a fluted, sloping edge round a wide flat face
N0 = len(PARTS)
bm = bmesh.new(); T = 60; V = [[bm.verts.new((r * math.cos(TAU * (i + f) / T), r * math.sin(TAU * (i + f) / T), w)) for i in range(T) for f, r in ((0.05, a), (0.45, a), (0.6, b), (0.9, b))] for a, b, w in ((5.5, 5.2, -1.4), (5.5, 5.2, 1.15), (5.3, 5.0, 1.5), (4.55, 4.4, 1.95))]
for a, b in zip(V, V[1:]):
    for i in range(4 * T): bm.faces.new((a[i], a[(i + 1) % (4 * T)], b[(i + 1) % (4 * T)], b[i]))
o = _obj(bm, ALU, angle=25, recalc=False); o.data.transform(CROWN)
turned([(4.6, 1.7), (4.6, 1.98), (4.45, 2.1), (4.2, 2.12), (0, 2.16)], ALU, CROWN, 56); TURNS = PARTS[N0:]
floor_of([[(q, 9 - w, -0.75), (q, 9 + w, -0.75)] for q, w in slot_rows(B - 7.4, B + 7.4, 9.0, 3.07, 8)], LINE)      # top button: a smooth low pill that follows the metal
rows = slot_rows(B - 7.25, B + 7.25, 9.0, 2.9, 12); top = [0.55 * min(1, 0.45 + w / 2.2) for q, w in rows]
loft([[skin(q, 9 + v * w, h)[0] for v, h in ((-1, -0.85), (-1, t - 0.22), (-0.95, t - 0.06), (-0.85, t), (-0.4, t + 0.04), (0, t + 0.05), (0.4, t + 0.04), (0.85, t), (0.95, t - 0.06), (1, t - 0.22), (1, -0.85))] for (q, w), t in zip(rows, top)], ALU, 40)
# ---- light seal: knit shell, soft cushion round the face, dark inside with the two lenses
back = lambda x: 62 + 46 * (min(1.05, abs(x) / 70)) ** 2.1
def mix(t, s, inset): return [tuple(Vector(a).lerp(Vector(b), t)) for a, b in zip(ring(6.5, 17.5), ring(inset, 0, s, back))]
S0 = 0.86
loft([ring(7.2, 16.5), ring(6.6, 18.2)] + [mix(t, S0, 2) for t in (0.2, 0.45, 0.7, 0.88, 1.0)] + [ring(5, 1.0, S0, back)], SEAL, 60, (False, False))
CP = [(3.2, -4), (1.0, -1.5), (0.2, 2.5), (0.6, 6.5), (3, 10), (6.5, 11.3), (10, 10.2), (12.5, 7), (13.2, 2), (13, -6), (12, -14)]
CR = [[Vector(q) for q in ring(a, b, S0, back)] for a, b in CP]; END = 53.4
def across(i): k = math.floor(i); t = i - k; return [r[k % N].lerp(r[(k + 1) % N], t) for r in CR]
rows = []
for i in [-END + 2.85 * (1 - math.cos(math.pi / 2 * j / 6)) for j in range(6)] + list(range(-50, 51)) + [END - 2.85 * (1 - math.cos(math.pi / 2 * j / 6)) for j in range(5, -1, -1)]:
    e = max(0, 1 - (END - abs(i)) / 2.85); k = max(0.05, math.sqrt(max(0, 1 - e * e))); sec = across(i); mid = sum(sec, Vector()) / len(sec); rows.append([mid + (q - mid) * k for q in sec])
loft(rows, CUSHION, 60)
loft([ring(5, 0.9, S0, back), ring(9, 1.6, S0, back), ring(12, 0.4, S0, back), ring(12.2, -6, S0, back), ring(12.9, -12, S0, back)], FLAP, 50, (False, False))      # the seal's back edge, bare at the nose
bm = bmesh.new(); V = []                                       # dark stretch panel over the nose
for t, tuck in ((0.34, 1.2), (0.34, 0), (0.5, 0), (0.7, 0), (0.88, 0), (1.0, 0), (1.0, 3)):
    a, w = ring(6.0 + tuck, 17.5), 6.3 + 5.4 * t; b = ring(1.5 + tuck, 0.3 * tuck, S0, back); q = [Vector(x).lerp(Vector(y), t) for x, y in zip(a, b)]; r = []
    for j in range(25): i = 66 - w + 2 * w * j / 24; k = math.floor(i); r.append(bm.verts.new(q[k % N].lerp(q[(k + 1) % N], i - k)))
    V.append(r)
for a, b in zip(V, V[1:]):
    for j in range(24): bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
bm.normal_update()
if sum(f.normal.z for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
_obj(bm, FLAP, angle=60, recalc=False)
deep = lambda d: (lambda x: rim(x) + d)
loft([ring(7, 0, S0, deep(19.6)), ring(7, -12, S0, back), ring(12.9, -12, S0, back), ring(12.9, 0, S0, deep(21.5))] + [ring(12.9, 0, S0 * k, deep(21.5)) for k in (0.8, 0.6, 0.4, 0.2, 0.05)], INNER, 40, (False, True))
for s in (-1, 1):
    c = (s * 31, 46.5, 54); lathe("+y", c, [(29, -13), (28.4, -8), (27.4, -6.6), (26, -6.4), (25.4, -5.6), (25, 0.5), (23.6, 1.6), (22.4, 1.2), (21.6, -0.6)], BEZ, 56, 40); lathe("+y", c, [(21.8, -0.4)] + [(21.8 * math.cos(a), -0.4 + 4.2 * math.sin(a)) for a in (math.pi / 2 * i / 8 for i in range(1, 9))], LENSM, 56, 60)
# ---- audio straps: slim arm with a square front end let into the frame, a round back end and the speaker pod
front = curve(sorted((lambda q: (q.z, q.x))(skin(ARC[k] + 1e-3, 14.6)[0]) for k in range(66) if OUT[k].x > 60 and 40 < OUT[k].y < 78))      # where the strap's outer face meets the metal, by height
flat = lambda f: math.asin(f * abs(f)); SEC = [flat(-0.9 + 0.2 * i) for i in range(10)] + [math.acos(c * abs(c)) for c in (0.55, 0.2, -0.2, -0.55)] + [math.pi - flat(f) for f in (0.9, 0.5, 0.15, -0.15, -0.5, -0.9)] + [-math.acos(c * abs(c)) for c in (-0.55, -0.2, 0.2, 0.55)]      # the strap's cross-section, points spread evenly over its faces
def arm(s, grow=0.0):
    """One strap. With grow, only its front end, that much fatter: the tool that cuts the strap's slot in the frame."""
    top = curve([(57, 70.4), (70, 70.9), (100, 74.3), (143, 79.2), (152.4, 79.4)]); bot = curve([(57, 46.6), (76, 46.4), (86, 42.5), (95, 38), (112, 36.4), (127, 38.5), (138, 47), (146, 51.2), (152.4, 51.6)]); xo = curve([(57, 87.5), (70, 86.7), (90, 86.1), (137, 86.0), (152, 85.6), (166.4, 84.6)]); rows = []
    for y in ([55.0 - grow + 13 * i / 10 for i in range(11)] if grow else [55.4 + 1.4 * i for i in range(5)] + [62 + 90.4 * i / 34 for i in range(35)] + [152.4 + 13.9 * math.sin(math.pi / 2 * i / 10) for i in range(1, 11)]):
        e = max(0, (y - 152.4) / 13.9); k = math.sqrt(max(0.0004, 1 - e * e)); Y = min(max(y, 57), 152.4); t, b = top(Y)[0] + grow, bot(Y)[0] - grow; m = (t + b) / 2; h = (t - b) / 2 * k; x = xo(max(y, 57))[0]; th = 2.4 * min(1, k ** 0.5 + 0.02) + grow; e2 = min(1, max(0, (y - 62) / 30)); hug = 1 - e2 * e2 * (3 - 2 * e2); sec = []
        for a in SEC:
            u, v = math.cos(a), math.sin(a); z = m + h * math.copysign(abs(v) ** 0.5, v); sec.append((s * (x - 2.4 + th * math.copysign(abs(u) ** 0.5, u) - hug * (x - front(z)[0])), y, z))
        rows.append(sec)
    body = loft(rows, WHITE, 50)
    if grow: return body
    P = rrect(47.4, 34, 16.8, 10); face = lambda u, v, k, lift: (s * (xo(113 + u * k)[0] + lift), 113 + u * k, 55.0 + 0.09 * u * k + v * k)
    loft([[face(u, v, k, lift) for u, v in P] for lift, k in ((-1.5, 1.0), (1.4, 1.0), (2.5, 0.97), (3.2, 0.9), (3.48, 0.78), (3.5, 0.55))], POD, 60)      # the pod: a soft raised pebble outside
    bm = bmesh.new(); r = []
    for i in range(9):                                         # sound slot at the pod's lower back corner
        a = math.radians(-12 - 62 * i / 8); u, v = 6.9 + 16.95 * math.cos(a), 16.95 * math.sin(a) - 0.2; w = 0.75 * math.sqrt(max(0.05, 1 - ((i - 4) / 4) ** 2)); r.append([bm.verts.new(face(u, v, 1.004 - 0.027 * (0.5 + q * w / 1.5), 1.55 + 1.0 * (0.5 + q * w / 1.5) - 0.0)) for q in (-1, 1)])
    for a, b in zip(r, r[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    bm.normal_update()
    if sum(f.normal.dot(Vector((0, 1, -1))) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    _obj(bm, VENT, angle=60, recalc=False)
    ins = lambda u, v, k, lift: (s * (xo(110 + u * k)[0] - 4.8 - lift), 110 + u * k, 56.5 + 0.09 * u * k + v * k); Q = rrect(40, 25, 12.4, 9)      # speaker pad on the inside
    loft([[ins(u, v, k, lift) for u, v in Q] for lift, k in ((-0.6, 1.0), (0.12, 1.0), (0.12, 0.6))], LINE, 40, (False, True)); loft([[ins(u, v, k, lift) for u, v in Q] for lift, k in ((-0.4, 0.96), (0.5, 0.96), (0.8, 0.92), (0.85, 0.6))], POD, 40, (False, True))
    return body
import kit
whole = frame.copy(); whole.data = frame.data.copy(); bpy.context.collection.objects.link(whole)      # the metal before the slots, for its smooth shading
for s in (-1, 1):                                              # the slot each strap slides into: its dark walls show as the thin seam round the strap
    tool = arm(s, 0.24); tool.data.materials[0] = LINE; frame.select_set(True); bpy.context.view_layer.objects.active = frame
    m = frame.modifiers.new("slot", "BOOLEAN"); m.operation, m.solver, m.object, m.material_mode = "DIFFERENCE", "EXACT", tool, "TRANSFER"
    bpy.ops.object.modifier_apply(modifier="slot"); kit.PARTS.remove(tool); bpy.data.objects.remove(tool)
cut(frame)                                                     # no cutters: just smooths the metal again
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.separate(type="MATERIAL"); bpy.ops.object.mode_set(mode="OBJECT"); kit.PARTS.extend(o for o in bpy.context.selected_objects if o not in kit.PARTS)
g = frame.vertex_groups.new(name="near"); g.add([v.index for v in frame.data.vertices if abs(v.co.x) > 68 and 36 < v.co.z < 82], 1, "REPLACE"); bpy.context.view_layer.objects.active = frame
m = frame.modifiers.new("shade", "DATA_TRANSFER"); m.object, m.use_loop_data, m.data_types_loops, m.loop_mapping, m.vertex_group = whole, True, {"CUSTOM_NORMAL"}, "POLYINTERP_NEAREST", "near"
bpy.ops.object.modifier_apply(modifier="shade"); bpy.data.objects.remove(whole); frame.vertex_groups.clear()
arm(-1); left = arm(1)
# power socket, wearer's left: a well with a metal lip, three locking tabs, and a centre post ringed with contacts (worked out from the plug that fits it), plus the two alignment dots
SOCK = seat(Vector((85.55, 153, 65.6)), Vector((1, 0.05, 0))); cut(left, turned([(0, -2.0), (7.95, -2.0), (7.95, 2), (0, 2)], WHITE, SOCK, 56))
turned([(7.95, -0.6), (7.95, 0.12), (7.8, 0.26), (7.3, 0.26), (7.1, 0.08), (7.05, -0.3), (7.05, -1.95)], STEEL, SOCK, 56); turned([(7.1, -1.9), (0, -1.9)], LINE, SOCK, 56)
turned([(3.8, -1.95), (3.8, -0.5), (3.6, -0.32), (0, -0.32)], POD, SOCK, 48)
def bit(outline, w0, w1, m): o = loft([[(u, v, w) for u, v in outline] for w in (w0, w1)], m, 30); o.data.transform(SOCK)
wedge = lambda a, da, r0, r1, n=6: [(q * math.cos(a + da * (2 * i / n - 1)), q * math.sin(a + da * (2 * i / n - 1))) for q, seq in ((r0, range(n + 1)), (r1, range(n, -1, -1))) for i in seq]
for i in range(3): bit(wedge(TAU * i / 3 + 0.5, 0.36, 6.15, 7.07), -0.75, -0.25, STEEL)
for i in range(8): bit(wedge(TAU * (i + 0.5) / 8, 0.1, 3.7, 4.05, 2), -1.95, -0.62, mat("pins", "d0b27a", rough=0.3, metal=1.0) if i == 0 else bpy.data.materials["pins"])
dot = lambda u, v, r0, r1, m: turned([(r0, 0.06), (r1, 0.06)], m, SOCK @ Matrix.Translation((u, v, 0)), 20)
DOT = mat("dot", "9a9b9d", rough=0.6); dot(0, -10.2, 0.62, 0, DOT); dot(8.0, -6.2, 0.68, 0.45, DOT)
# ---- solo knit band: cloth sides, a rolled edge all round, and separate knitted ribs across the back
TOP = curve([(139, 78.4), (148.25, 79.03), (163.69, 82.5), (178.62, 87.41), (191.29, 95), (201.59, 103.18), (207.84, 109.03), (212.4, 113.0), (222, 114.0)]); BOT = curve([(139, 52), (151.53, 51.52), (167.6, 51.73), (183.52, 50.24), (198.09, 45.78), (209.96, 41.04), (217.04, 36.72), (222, 33.4)])
path = [Vector((79.6, 139 + 7 * i / 20)) for i in range(20)]; m = 600
for i in range(m + 1): a = math.pi * i / m; c, s = math.cos(a), math.sin(a); path.append(Vector((79.6 * math.copysign(abs(c) ** 0.74, c), 146 + 76 * s ** 0.74)))
path += [Vector((-79.6, 146 - 7 * i / 20)) for i in range(1, 21)]; L = [0]
for a, b in zip(path, path[1:]): L.append(L[-1] + (b - a).length)
tot = L[-1]
import bisect
def way(d):
    j = min(max(bisect.bisect_right(L, d) - 1, 0), len(L) - 2); return path[j].lerp(path[j + 1], (d - L[j]) / max(1e-6, L[j + 1] - L[j]))
def edge(f, d):
    """Band height at d, averaged along it so the top and bottom edges sweep round the back without a corner."""
    w = min(20, d, tot - d); return sum(f(way(d + w * k / 6).y)[0] * (7 - abs(k)) for k in range(-6, 7)) / 49
def cloth(d, v, off):
    """Point on the band: d along it, v from bottom edge to top, off outward. The back leans in at the top and bows out in the middle."""
    d = min(max(d, 0), tot); p = way(d); t = (way(min(tot, d + 2)) - way(max(0, d - 2))).normalized(); o = Vector((t.y, -t.x)); hi, lo = edge(TOP, d), edge(BOT, d); side = min(d, tot - d)
    if side < 13.4: k = math.sqrt(max(0.0004, 1 - (1 - side / 13.4) ** 2)); md = (hi + lo) / 2; hi, lo = md + (hi - md) * k, md - (md - lo) * k
    w = max(0, o.y); q = p + o * (off + w * (-10 * v + 6.5 * math.sin(math.pi * v))); return Vector((q.x, q.y, lo + (hi - lo) * v))
RIB0 = 67.0; NR = round((tot - 2 * RIB0) / 5.4); PITCH = (tot - 2 * RIB0) / NR
def sheet(ds, m, h):
    loft([[cloth(d, v, o) for v, o in [(v, h) for v in (0.01, 0.2, 0.4, 0.6, 0.8, 0.99)] + [(v, -h) for v in (0.99, 0.8, 0.6, 0.4, 0.2, 0.01)]] for d in ds], m, 50)
ends = [13.4 * (1 - math.cos(math.pi / 2 * i / 8)) for i in range(8)] + [13.4 + (RIB0 - 13.4) * i / 14 for i in range(15)]
sheet(ends, KNIT, 1.1); sheet([tot - d for d in reversed(ends)], KNIT, 1.1); sheet([RIB0 - 0.5 + (tot - 2 * RIB0 + 1) * i / 60 for i in range(61)], DARK, 0.7)
run = [13.4 * (1 - math.cos(math.pi / 2 * i / 8)) for i in range(8)] + [13.4 + (tot - 26.8) * i / 96 for i in range(97)] + [tot - 13.4 * (1 - math.cos(math.pi / 2 * i / 8)) for i in range(7, -1, -1)]
loop = [cloth(d, 0, 0) for d in run] + [cloth(d, 1, 0) for d in reversed(run)]; loop = [q for i, q in enumerate(loop) if (q - loop[i - 1]).length > 0.3]; rings = []
for i, q in enumerate(loop):                                   # the rolled edge
    t = (loop[(i + 1) % len(loop)] - loop[i - 1]).normalized(); flat = Vector((q.x, q.y - 146 if q.y > 146 else 0, 0)).normalized(); o = (flat - t * flat.dot(t)).normalized(); u = t.cross(o); rings.append([q + o * 1.75 * math.cos(TAU * j / 8) + u * 1.75 * math.sin(TAU * j / 8) for j in range(8)])
band_loop(rings, KNIT, 80)
VS = [0.0, 0.006, 0.02, 0.045] + [0.045 + 0.91 * i / 9 for i in range(1, 9)] + [0.955, 0.98, 0.994, 1.0]; FULL = [0.12, 0.5, 0.82, 1] + [1] * 8 + [1, 0.82, 0.5, 0.12]
def rib(d, half, deep, off, v0, m, n):
    loft([[cloth(d + half * k * math.cos(TAU * j / n), v0 + (1 - 2 * v0) * v, off + deep * k * math.sin(TAU * j / n)) for j in range(n)] for v, k in zip(VS, FULL)], m, 70)
for i in range(NR + 1): rib(RIB0 + PITCH * i, 2.05, 2.8, 2.4, 0.03, KNIT, 8)
for i in range(NR): rib(RIB0 + PITCH * (i + 0.5), 1.95, 1.7, -1.2, 0.035, DARK, 6)
for v in (0.075, 0.925):                                       # the orange cord that the dial tightens, showing between the ribs top and bottom
    n = NR * 3; rows = []
    for i in range(n + 1): d = RIB0 + (tot - 2 * RIB0) * i / n; rows.append([cloth(d, v + 0.011 * math.cos(TAU * k / 8), 1.0 + 0.85 * math.sin(TAU * k / 8)) for k in range(8)])
    loft(rows, ORANGE, 70)
# ---- catch inside each end: a metal plate with a raised pill button, and a folded ribbon pull coming out of its slot
CLOTHO = mat("fabricfine", "ec5120", rough=0.85)
def path_through(P, n=5):
    P = [Vector(q) for q in P]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n): t = k / n; out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]
for s in (-1, 1):
    f = lambda y, z, h: (s * (78.5 - h), y, 65.4 + z)            # h = height off the cloth, towards the head
    shape = lambda O, y0, steps, m, a=35: loft([[f(y0 + u * (1 - g / 7), v * (1 - g / 8), h) for u, v in O] for h, g in steps], m, a)
    P1, PILL = rrect(15, 16.6, 6.3, 9), rrect(5.4, 11.4, 2.69, 9)
    plate = shape(P1, 150.3, ((-0.6, 0), (0.55, 0), (0.75, 0.12), (0.82, 0.35)), ALU)
    cut(plate, shape(rrect(5.8, 11.8, 2.89, 9), 147.6, ((0.15, 0), (2, 0)), ALU), shape(rrect(1.7, 10.9, 0.7, 4), 154.3, ((0.1, 0), (2, 0)), ALU))
    shape(rrect(1.74, 10.94, 0.72, 4), 154.3, ((0.0, 0), (0.24, 0)), LINE)   # dark slot floor, a closed slab so it faces the right way on both sides
    shape(PILL, 147.6, ((0, 0), (0.95, 0), (1.12, 0.12), (1.2, 0.4)), ALU)
    mid = path_through([(154.3, 0.2), (154.6, 1.25), (156.6, 2.2), (160, 3.0), (163.6, 3.35), (166.0, 3.2), (166.75, 2.55), (165.9, 1.95), (163, 1.85), (159.5, 1.5), (156.4, 1.15)]); rows = []
    for k, q in enumerate(mid): t = (mid[min(k + 1, len(mid) - 1)] - mid[max(k - 1, 0)]).normalized(); o = Vector((-t.y, t.x)) * 0.27; rows.append([f(*(lambda e: (e.x, z, e.y))(q + o * w)) for w, z in ((-0.6, -5.1), (0.6, -5.1), (1, -4.8), (1, 0), (1, 4.8), (0.6, 5.1), (-0.6, 5.1), (-1, 4.8), (-1, 0), (-1, -4.8))])
    loft(rows, CLOTHO, 50)
# ---- fit dial: rounded edge with soft ribs, then a bright lip round a flat grey face
DIAL = mat("dial", "d3d5d6", rough=0.55); FACE = mat("dialface", "c3c6c9", rough=0.5)
d = next(d for d in range(int(tot / 2), int(tot)) if way(d).y < 187.5); t = (way(d + 2) - way(d - 2)).normalized(); out = Vector((t.y, -t.x, 0)); q = cloth(d, 0.5, 0.6); M = seat(q, out)
bm = bmesh.new(); RB = 58; V = []
for r, w, g in ((11.9, -1.6, 0), (12.1, 0.2, 0), (12.5, 0.9, 0.3), (12.75, 2.0, 0.5), (12.8, 3.2, 0.55), (12.7, 4.4, 0.5), (12.35, 5.5, 0.38), (11.8, 6.3, 0.18), (11.2, 6.75, 0), (10.75, 6.9, 0)):
    V.append([bm.verts.new(((r - g * e) * math.cos(TAU * (i + u) / RB), (r - g * e) * math.sin(TAU * (i + u) / RB), w)) for i in range(RB) for u, e in ((0, 1), (0.16, 0.3), (0.5, 0), (0.84, 0.3))])
for a, b in zip(V, V[1:]):
    for i in range(4 * RB): bm.faces.new((a[i], a[(i + 1) % (4 * RB)], b[(i + 1) % (4 * RB)], b[i]))
o = _obj(bm, DIAL, angle=75, recalc=False); o.data.transform(M)
turned([(10.78, 6.8), (10.7, 7.05), (10.5, 7.15), (10.1, 7.15), (9.95, 7.0), (9.9, 6.4)], POD, M, 72); turned([(9.95, 6.6), (0, 6.6)], DIAL, M, 72); turned([(9.78, 6.3), (9.78, 6.88), (9.68, 6.98), (0, 7.02)], FACE, M, 72)
# ---- set it down: glass and band both touch the desk
tilt = Matrix.Rotation(-math.atan2(32.0, 194.0), 4, "X")
for o in kit.PARTS: o.data.transform(tilt)
low = min(v.co.z for o in kit.PARTS for v in o.data.vertices); mid = 115 * math.cos(math.atan2(32.0, 194.0))
for o in kit.PARTS: o.data.transform(Matrix.Translation((0, -mid, -low)))
SEAT = Matrix.Translation((0, -mid, -low)) @ tilt @ CROWN; ax = SEAT.to_3x3() @ Vector((0, 0, 1)); print('MODEL crown axis on the site:', round(ax.x, 4), round(ax.z, 4), round(-ax.y, 4))
finish("headset", arg("--out"), arg("--renders"), cull=True, groups={
    "headset": ([o for o in kit.PARTS if o not in TURNS], (0, 0, 0), None), "crown": (TURNS, tuple(SEAT.translation), "headset")})
