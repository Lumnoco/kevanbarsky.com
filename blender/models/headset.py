"""Mixed-reality headset (KEV-553), after the Apple Vision Pro with the Solo Knit Band; no logo. Sizes come from Apple's published
dimensional drawings (glass 175.5 x 100.6, 229 front to back). Modelled level, then tipped to rest on the glass and the band. Units mm.
Front faces -Y, x to the viewer's right, z up. The digital crown and the fit dial are on the wearer's right, our left (-x)."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
GLASS = mat("glass", "07070b", rough=0.05, coat=1.0); ALU = mat("satin", "c3c5c8", metal=0.9, rough=0.36); LINE = mat("well", "0a0a0c", rough=0.7); VENT = mat("vent", "08080a", rough=0.8)
SEAL = mat("fabric", "a9a8a6", rough=0.9); CUSHION = mat("fabric2", "5c5b5c", rough=0.95); WHITE = mat("strap", "dcdcdb", rough=0.5); POD = mat("pod", "e4e4e3", rough=0.45); KNIT = mat("fabric3", "b9b8b6", rough=0.95)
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
R = smooth(HALF, 44); OUT = R + [Vector((-p.x, p.y)) for p in R[-2:0:-1]]; C = Vector((0, 56)); N = len(OUT)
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
ELL = []                                                       # the nose notch fades out towards the middle of the glass
for p in OUT: d = p - C; ELL.append(C + d / math.sqrt((d.x / 87.77) ** 2 + (d.y / 47) ** 2))
g = []
for i in range(23):
    s = math.sin(math.pi / 2 * (1 - i / 22.4)); dome = 17 * (1 - max(0, 1 - s ** 2.5) ** 0.5); k = max(0, (s - 0.25) / 0.75) ** 1.7; q = [C + (e.lerp(p, k) - C) * s for p, e in zip(OUT, ELL)]; g.append([(p.x, 32 * (abs(p.x) / 87.77) ** 2.1 + dome, p.y) for p in q])
loft([ring(1.0, 1.2)] + g, GLASS, 60, (False, True))
loft([ring(1.1, 0.4), ring(1.1, 3.0)], LINE, 40, (False, False))
# ---- aluminium frame
PR = [(1.6, 1.4), (0.5, 1.5), (0.1, 2.0), (0.1, 4.5), (0.7, 9), (2.1, 13.5), (4.4, 17), (6.4, 18.6), (8.5, 19)]
frame = loft([ring(a, b) for a, b in PR], ALU, 45, (False, False))
def on_top(x, dy):
    """Point and outward normal on the frame's top edge at x, dy behind the glass edge."""
    i = next(k for k in range(-20, 20) if OUT[k].x <= x <= OUT[k + 1].x); t = (x - OUT[i].x) / (OUT[i + 1].x - OUT[i].x); p, n = OUT[i].lerp(OUT[i + 1], t), NRM[i].lerp(NRM[i + 1], t)
    j = next(k for k in range(len(PR) - 1) if PR[k + 1][1] >= dy); (a0, b0), (a1, b1) = PR[j], PR[j + 1]; inset = a0 + (a1 - a0) * (dy - b0) / (b1 - b0); return Vector((x, rim(x) + dy, p.y - n.y * inset)), Vector((n.x, 0.12, n.y)).normalized()
def patch(xs, dy0, dy1, lift, m, bottom=False):
    """A strip lying on the frame between two depths, following its curve."""
    bm = bmesh.new(); rows = []
    for k, x in enumerate(xs):
        e = min(k, len(xs) - 1 - k); w = (dy1 - dy0) / 2 * min(1, math.sqrt(max(0.05, 1 - (1 - min(1, abs(xs[e] - xs[0]) / ((dy1 - dy0) / 2))) ** 2))); mid = (dy0 + dy1) / 2; r = []
        for t in (-1, -0.6, -0.2, 0.2, 0.6, 1): p, n = on_top(x, mid + w * t); r.append(bm.verts.new(p + n * lift))
        rows.append(r)
    for a, b in zip(rows, rows[1:]):
        for j in range(5): bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    bm.normal_update(); fl = [f for f in bm.faces if f.normal.z < 0]
    if fl: bmesh.ops.reverse_faces(bm, faces=fl)
    for v in bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary])["geom"]:
        if isinstance(v, bmesh.types.BMVert): v.co.z -= 0.8
    return _obj(bm, m, angle=60, recalc=False)
for s in (-1, 1): patch([s * (4 + 46 * i / 26) for i in range(27)], 6.2, 11.4, 0.4, VENT)
from mathutils import Matrix
def seat(p, n):
    z = n.normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); return Matrix.Translation(p) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
def turned(profile, m, M, seg=40, angle=30):
    o = lathe("+z", (0, 0, 0), profile, m, seg, angle); o.data.transform(M); return o
p, n = on_top(-63, 9.5); M = seat(p, n)
turned([(5.2, -1), (5.2, 0.5), (0, 0.5)], LINE, M); turned([(4.6, 0.2), (4.6, 2.6), (4.2, 3.3), (0, 3.5)], ALU, M)       # digital crown
bm = bmesh.new()
for i in range(44):                                            # its fine teeth
    a = TAU * i / 44; r0, r1 = 4.5, 4.95; q = [(r0 * math.cos(a - 0.05), r0 * math.sin(a - 0.05)), (r1 * math.cos(a), r1 * math.sin(a)), (r0 * math.cos(a + 0.05), r0 * math.sin(a + 0.05))]
    lo = [bm.verts.new((x, y, 0.6)) for x, y in q]; hi = [bm.verts.new((x, y, 2.5)) for x, y in q]; bm.faces.new(hi)
    for j in range(2): bm.faces.new((lo[j], lo[j + 1], hi[j + 1], hi[j]))
o = _obj(bm, ALU, angle=20); o.data.transform(M)
p, n = on_top(63, 9.5); M = seat(p, n); o = prism("+z", (0, 0, -0.6), rrect(15, 6.6, 3.3, 8), 1.2, LINE, 0); o.data.transform(M); o = prism("+z", (0, 0, -0.5), rrect(13.8, 5.4, 2.7, 8), 2.2, ALU, 0.6, 2); o.data.transform(M)
# ---- light seal: knit shell, soft cushion round the face, dark inside with the two lenses
back = lambda x: 62 + 46 * (min(1.05, abs(x) / 70)) ** 2.1
def mix(t, s, inset): return [tuple(Vector(a).lerp(Vector(b), t)) for a, b in zip(ring(6.5, 17.5), ring(inset, 0, s, back))]
S0 = 0.86
loft([ring(7.2, 16.5), ring(6.6, 18.2)] + [mix(t, S0, 2) for t in (0.2, 0.45, 0.7, 0.88, 1.0)] + [ring(5, 1.0, S0, back)], SEAL, 60, (False, False))
loft([ring(3.2, -4, S0, back), ring(1.0, -1.5, S0, back), ring(0.2, 2.5, S0, back), ring(0.6, 6.5, S0, back), ring(3, 10, S0, back), ring(6.5, 11.3, S0, back), ring(10, 10.2, S0, back), ring(12.5, 7, S0, back), ring(13.2, 2, S0, back), ring(13, -6, S0, back), ring(12, -14, S0, back)], CUSHION, 60, (False, False))
deep = lambda d: (lambda x: rim(x) + d)
loft([ring(7, 0, S0, deep(19.6)), ring(7, -12, S0, back), ring(12.9, -12, S0, back), ring(12.9, 0, S0, deep(21.5))] + [ring(12.9, 0, S0 * k, deep(21.5)) for k in (0.8, 0.6, 0.4, 0.2, 0.05)], INNER, 40, (False, True))
for s in (-1, 1):
    c = (s * 31, 46.5, 54); lathe("+y", c, [(25, -6), (25, 0.5), (23.6, 1.6), (22.4, 1.2), (21.6, -0.6)], BEZ, 56, 40); lathe("+y", c, [(21.8, -0.4)] + [(21.8 * math.cos(a), -0.4 + 4.2 * math.sin(a)) for a in (math.pi / 2 * i / 8 for i in range(1, 9))], LENSM, 56, 60)
# ---- audio straps: slim arm with the speaker pod
def arm(s):
    top = curve([(44, 70), (66, 68.4), (88, 70.5), (112, 73.5), (137, 76), (150, 79)]); bot = curve([(44, 47), (66, 47.6), (80, 41), (92, 37), (112, 36.2), (128, 39.5), (140, 49), (150, 52)]); xo = curve([(44, 81.5), (66, 84.2), (90, 86.1), (137, 86.0), (152, 84.6), (166, 82.4)]); rows = []
    for i in range(41):
        y = 44 + 121.4 * i / 40; e = max(0, (y - 150) / 15.5); k = math.sqrt(max(0, 1 - e * e)); mid = 65.5; t, b = (top(y)[0], bot(y)[0]) if y < 150 else (mid + 13.5 * k, mid - 13.5 * k); x = xo(y)[0]; h = (t - b) / 2; m = (t + b) / 2; sec = []
        for j in range(20): a = TAU * j / 20; u, v = math.cos(a), math.sin(a); sec.append((s * (x - 2.4 + 2.4 * math.copysign(abs(u) ** 0.6, u)), y, m + max(0.3, h) * math.copysign(abs(v) ** 0.62, v)))
        rows.append(sec)
    loft(rows, WHITE, 50)
    # the pod itself: a soft raised pebble on the outside
    pod = []
    for lift, k in ((-1.5, 1.0), (1.2, 1.0), (2.4, 0.965), (3.2, 0.9), (3.6, 0.8), (3.7, 0.6)):
        pod.append([(s * (xo(113 + u * k)[0] + lift), 113 + u * k, 55.2 + 0.09 * u * k + v * k) for u, v in rrect(47, 31, 15, 8)])
    loft(pod, POD, 60)
for s in (-1, 1): arm(s)
o = turned([(6.6, -0.5), (6.6, 1.2), (6, 1.8), (4.4, 1.8), (4.2, 1.2), (0, 1.2)], STEEL, seat(Vector((85.4, 146, 66)), Vector((1, 0.06, 0))))                              # power socket, wearer's left
box(-81, -78.9, 149, 157, 60, 72, ORANGE, 0.5)
# ---- solo knit band: smooth sides flowing into a ribbed back
TOP = curve([(143, 78.4), (148.25, 79.03), (163.69, 82.5), (178.62, 87.41), (191.29, 95), (201.59, 103.18), (207.84, 109.03), (212.4, 113.5), (222, 115.0)]); BOT = curve([(143, 52), (151.53, 51.52), (167.6, 51.73), (183.52, 50.24), (198.09, 45.78), (209.96, 41.04), (217.04, 36.72), (222, 32.6)])
path = []; m = 400
for i in range(m + 1):
    a = math.pi * i / m; c, s = math.cos(a), math.sin(a); path.append(Vector((81.5 * math.copysign(abs(c) ** 0.74, c), 146 + 76 * s ** 0.74)))
L = [0]
for a, b in zip(path, path[1:]): L.append(L[-1] + (b - a).length)
tot = L[-1]; K = 250; RIB = 5.0; rows = []; j = 0
for i in range(K + 1):
    d = tot * i / K
    while j < m - 1 and L[j + 1] < d: j += 1
    p = path[j].lerp(path[j + 1], (d - L[j]) / max(1e-6, L[j + 1] - L[j])); t = (path[min(m, j + 2)] - path[max(0, j - 1)]).normalized(); out = Vector((t.y, -t.x)); out = out if out.dot(p - Vector((0, 146))) > 0 else -out
    side = min(d, tot - d); rib = min(1, max(0, (side - 62) / 14)); y = p.y; hi, lo = TOP(y)[0], BOT(y)[0]
    if side < 13: k = math.sqrt(max(0.02, 1 - (1 - side / 13) ** 2)); md = 65.5; hi, lo = md + (hi - md) * k, md - (md - lo) * k
    bump = abs(math.sin(math.pi * (d - tot / 2) / RIB + math.pi / 2)) ** 0.7; h = 1.5 + rib * (1.4 + 2.7 * bump); inn = 1.5 + rib * (0.4 + 1.5 * bump); sec = []
    for u, v in ((1, 0.06), (1, 0.3), (1, 0.7), (1, 0.94), (0.55, 0.99), (-0.55, 0.99), (-1, 0.94), (-1, 0.7), (-1, 0.3), (-1, 0.06), (-0.55, 0.01), (0.55, 0.01)):
        z = lo + (hi - lo) * v; off = u * (h if u > 0 else inn) + 1.6 * rib * math.sin(math.pi * v); lean = (0.5 - v) * 9 * rib; q = p + out * (off + lean); sec.append((q.x, q.y, z))
    rows.append(sec)
loft(rows, KNIT, 38)
# ---- fit dial
i = min(range(len(path)), key=lambda k: abs(path[k].y - 190) + (0 if path[k].x < 0 else 999)); t = (path[i + 1] - path[i - 1]).normalized(); out = Vector((t.y, -t.x)); out = out if out.x < 0 else -out
M = seat(Vector((path[i].x, path[i].y, 71)) + Vector((out.x, out.y, 0)) * 1.0, Vector((out.x, out.y, 0)))
turned([(12.6, -1.5), (12.6, 1.2), (0, 1.2)], WHITE, M, 48); turned([(10.2, 1), (10.2, 5.4), (9.4, 6.4), (7.6, 6.6), (7.2, 6.0), (0, 5.8)], WHITE, M, 48)
o = knurl("+z", (0, 0, 1.4), 11.2, 0.9, 40, 0.6, 3.9, WHITE); o.data.transform(M)
# ---- set it down: glass and band both touch the desk
tilt = Matrix.Rotation(-math.atan2(32.0, 194.0), 4, "X")
import kit
for o in kit.PARTS: o.data.transform(tilt)
low = min(v.co.z for o in kit.PARTS for v in o.data.vertices); mid = 115 * math.cos(math.atan2(32.0, 194.0))
for o in kit.PARTS: o.data.transform(Matrix.Translation((0, -mid, -low)))
finish("headset", arg("--out"), arg("--renders"), cull=True)
