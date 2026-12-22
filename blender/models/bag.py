"""Zip pouch (KEV-553), the kind Kevan's bag pattern tool draws: ripstop shell, tougher base, slip pocket, two-way coil zip.
Standing up: 230 wide, 150 high, 92 deep. x across, front faces -Y, z up. Units mm. Generic; no photo used."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
SHELL = mat("fabricgrid", "c98a1c", rough=0.78); BASE = mat("fabric2", "24262a", rough=0.85); POCKET = mat("fabricgrid2", "2f3339", rough=0.8); BIND = mat("fabric3", "1c1d20", rough=0.85); LINING = mat("fabric4", "8f959b", rough=0.85)
WEB = mat("fabric5", "1f2023", rough=0.8); COIL = mat("coil", "17181a", rough=0.45); METAL = mat("steel", "8d9196", metal=1.0, rough=0.34); CORD = mat("fabric6", "d9512f", rough=0.8); THREAD = mat("thread", "e4dcc4", rough=0.8); DARK = mat("threaddark", "0e0f10", rough=0.8); HEAT = mat("shrink", "141517", rough=0.4)
W, HT, DP = 115.0, 150.0, 46.0                                 # half width, height, half depth
def section(x, z):
    """Half depth of the bag at a point on it: a soft arch from the side, fuller in the middle than at the ends."""
    t = min(1, z / HT); e = min(1, abs(x) / W)
    y = DP * max(0, 1 - max(0, (t - 0.42) / 0.58) ** 2.3) ** 0.5 if t > 0.42 else DP * (1 - 0.05 * (1 - t / 0.42) ** 2)
    return y * (1 - 0.09 * e ** 2.4) + 1.3 * math.sin(x * 0.045 + 1) * math.sin(z * 0.06) * (1 - e) * (1 - t)
def top(x): return HT - 3.2 * (abs(x) / W) ** 2 - 0.9 * math.cos(x * 0.05)      # the zip line sags a touch at the ends
def loop_at(x, g=0.0, n=30):
    """One closed slice of the shell at x, front bottom -> top -> back bottom."""
    k = top(x) / HT; pts = []
    for s in (-1, 1):
        zs = [HT * (1 - (1 - i / n) ** 1.7) for i in range(n + 1)]; row = [(x, s * max(0, section(x, z) - g), 2 + (z * k - (g if z > HT * 0.8 else -g)) * 0.987) for z in zs]
        pts += row if s < 0 else row[::-1][1:]
    return pts
xs = [-W + 2 * W * i / 44 for i in range(45)]
def shrink(x): e = max(0, (abs(x) - (W - 5)) / 5); return 3.4 * (1 - math.sqrt(max(0, 1 - e * e)))         # seams round over at the ends
loft([loop_at(x, shrink(x)) for x in xs], SHELL, 50)
# ---- patches that follow the shell: base, pocket, stitches
def skin(x0, x1, z0, z1, side, lift, m, nx=30, nz=12, back=True):
    """A fabric layer lying on the front (-1) or back (1), `lift` mm proud, with its cut edge turned in."""
    bm = bmesh.new(); at = lambda x, z, g: (x, side * (section(x, z) - shrink(x) + g), 2 + z * top(x) / HT * 0.987)
    X_ = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]; Z_ = [z0 + (z1 - z0) * i / nz for i in range(nz + 1)]
    V = [[bm.verts.new(at(x, z, lift - (0.35 if i in (0, nx) or j in (0, nz) else 0))) for j, z in enumerate(Z_)] for i, x in enumerate(X_)]
    for i in range(nx):
        for j in range(nz): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    rim = [V[i][0] for i in range(nx + 1)] + [V[nx][j] for j in range(1, nz + 1)] + [V[i][nz] for i in range(nx - 1, -1, -1)] + [V[0][j] for j in range(nz - 1, 0, -1)]
    low = [bm.verts.new((v.co.x, v.co.y - side * (lift + 0.6), v.co.z)) for v in rim]
    for i in range(len(rim)): j = (i + 1) % len(rim); bm.faces.new((rim[i], low[i], low[j], rim[j]))
    return _obj(bm, m, angle=50)
def stitches(pts, side, lift, m, step=3.0, ln=2.1, w=0.42):
    """A row of thread stitches along (x, z) points on the shell."""
    P = [Vector(p) for p in pts]; at = lambda x, z, g: Vector((x, side * (section(x, z) - shrink(x) + g), 2 + z * top(x) / HT * 0.987)); bm = bmesh.new()
    for a, b in zip(P, P[1:]):
        L = (b - a).length; d = (b - a) / L; q = Vector((-d.y, d.x)); n = int(L / step)
        for i in range(n):
            s, e = a + d * (i * L / n), a + d * (i * L / n + ln); c = (s + e) / 2; ring = [s, c + q * w, e, c - q * w]; lo = [bm.verts.new(at(*p, lift - 0.1)) for p in ring]; t = bm.verts.new(at(*c, lift + 0.42))
            for j in range(4): bm.faces.new((lo[j], lo[(j + 1) % 4], t))
    return _obj(bm, m, angle=70)
BH, PH_, PW = 40.0, 97.0, 84.0
for s in (-1, 1): skin(-W + 1.2, W - 1.2, -1.6, BH, s, 0.9, BASE, 40, 8); stitches([(-W + 5, BH - 2.6), (W - 5, BH - 2.6)], s, 1.0, THREAD); stitches([(-W + 5, BH - 5.6), (W - 5, BH - 5.6)], s, 1.0, THREAD)
skin(-PW, PW, BH - 1, PH_, -1, 1.7, POCKET, 34, 12); skin(-PW - 0.4, PW + 0.4, PH_ - 7, PH_ + 0.6, -1, 2.5, BIND, 34, 3); stitches([(-PW + 1, PH_ - 5.4), (PW - 1, PH_ - 5.4)], -1, 2.6, THREAD)
for x in (-PW + 2.4, PW - 2.4): stitches([(x, BH + 1), (x, PH_ - 8)], -1, 1.8, THREAD)
stitches([(-18, BH + 1), (-18, PH_ - 8)], -1, 1.8, THREAD); stitches([(-20.6, BH + 1), (-20.6, PH_ - 8)], -1, 1.8, THREAD)      # divides the pocket for pens
prism("+z", (0, 0, 0), [(x * 0.985, y) for x, y in [(W * c, (DP * 0.955 - 0) * s) for c, s in ((-1, -0.9), (-0.985, -0.985), (0.985, -0.985), (1, -0.9), (1, 0.9), (0.985, 0.985), (-0.985, 0.985), (-1, 0.9))]], 3.2, BASE, 1.2, 3)
# ---- end panels bound with tape
for s in (-1, 1):
    ring = loop_at(s * (W - 4), 0.6, 22); path = [Vector((s * (W + 0.2), y * 0.985, z)) for _, y, z in ring]; bm = bmesh.new(); rows = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); out = Vector((0, d.z, -d.y)); c = sum(path, Vector()) / len(path); out = out if out.dot(p - c) > 0 else -out
        rows.append([bm.verts.new(p + Vector((s * u, 0, 0)) + out * v) for u, v in ((-2.6, 0.2), (-2.2, 1.6), (0, 2.1), (1.7, 1.4), (2.1, -0.8), (1.6, -3.6), (0.4, -4.0), (-2.6, -4.0))])
    for a, b in zip(rows, rows[1:]):
        for j in range(8): bm.faces.new((a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); _obj(bm, BIND, angle=50)
# ---- zip along the crown: tapes, two rows of coil, sliders with cord pulls
def crown(x, dy, dz):
    lo, hi = HT * 0.42, HT                                     # find the shell's height at this distance from the middle
    for _ in range(24):
        m = (lo + hi) / 2
        if section(x, m) - shrink(x) > abs(dy): lo = m
        else: hi = m
    return (x, dy, 2 + lo * top(x) / HT * 0.987 + dz)
def ribbon(y0, y1, z, m, x0=-W + 1.5, x1=W - 1.5, n=44, ny=5):
    bm = bmesh.new(); V = [[bm.verts.new(crown(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / ny, z)) for j in range(ny + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(ny): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    bm.normal_update(); flip = [f for f in bm.faces if f.normal.z < 0]
    if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    rim = [e for e in bm.edges if e.is_boundary]; ext = bmesh.ops.extrude_edge_only(bm, edges=rim)["geom"]      # turn the edges down so nothing shows under them
    for v in ext:
        if isinstance(v, bmesh.types.BMVert): v.co.z -= 1.2
    return _obj(bm, m, angle=60, recalc=False)
ribbon(-9, 9, 0.6, BIND)
for s in (-1, 1):
    ribbon(*sorted((s * 5.2, s * 15.5)), 1.05, SHELL); bm = bmesh.new()                      # folded shell edge either side, topstitched
    for i in range(72):
        x = -W + 9 + (2 * W - 18) * i / 71; q = [Vector(crown(x + a, s * b, c)) for a, b, c in ((-0.8, 12.2, 1.1), (0, 11.8, 1.1), (0.8, 12.2, 1.1), (0, 12.6, 1.1))]; t = bm.verts.new(crown(x, s * 12.2, 1.6)); lo = [bm.verts.new(p) for p in q]
        for j in range(4): bm.faces.new((lo[j], lo[(j + 1) % 4], t))
    _obj(bm, THREAD, angle=70)
bm = bmesh.new(); n = 118                                      # coil teeth, interlocked left and right
for i in range(n):
    x = -W + 8 + (2 * W - 16) * i / (n - 1); s = 1 if i % 2 else -1; base = [bm.verts.new(crown(x + a, s * b, 0.5)) for a, b in ((-0.75, -0.9), (0.75, -0.9), (0.75, 2.9), (-0.75, 2.9))]; tip = [bm.verts.new(crown(x + a, s * b, 2.3)) for a, b in ((-0.45, -0.4), (0.45, -0.4), (0.45, 2.2), (-0.45, 2.2))]
    bm.faces.new(tip)
    for j in range(4): bm.faces.new((base[j], base[(j + 1) % 4], tip[(j + 1) % 4], tip[j]))
_obj(bm, COIL, angle=30)
def slider(x, d):
    z = crown(x, 0, 0)[2] + 2.0
    prism("+z", (x, 0, z), [(d * u, v) for u, v in ((-6.5, -3.4), (-3, -5.2), (4.5, -5.6), (6.6, -4), (6.6, 4), (4.5, 5.6), (-3, 5.2), (-6.5, 3.4))], 2.2, METAL, 0.8, 3)
    tube([(x - d * 4, 0, z + 1.6), (x - d * 3.4, 0, z + 6.4), (x + d * 3.4, 0, z + 6.4), (x + d * 4, 0, z + 1.6)], 1.05, METAL, 10, 14)
    a = (x, 0, z + 4.2); y1 = -section(x, HT * 0.8) - 4.2; e = (x + d * 5, y1 - 1.5, HT * 0.66)
    for k in (-1.25, 1.25): tube([(a[0] + k, 0.6, a[2]), (x + k, -17, z + 5.5), (x + k + d * 3, y1 - 4, HT * 0.93), (e[0] + k * 0.9, e[1], e[2])], 1.25, CORD, 9, 22)
    p, q = Vector((x + d * 4.6, y1 - 2.2, HT * 0.735)), Vector((e[0] + d * 0.4, e[1] + 0.4, HT * 0.60)); tube([p, p.lerp(q, 0.33), p.lerp(q, 0.66), q], 2.95, HEAT, 14, 4)
    tube([q + Vector((-1.2, 0, 1)), q + Vector((-2, 0, -4.4)), q + Vector((2, 0, -4.4)), q + Vector((1.2, 0, 1))], 1.2, CORD, 9, 10)
slider(-15, 1); slider(15, -1)
# ---- webbing grab loops at both ends
for s in (-1, 1):
    bm = bmesh.new(); rows = []; n = 22
    for i in range(n + 1):
        a = math.pi * i / n; o, z = 15.5 * math.sin(a) ** 0.75, 104 - 21 * math.cos(a) * 0.9; c = Vector((s * (W - 0.4 + o), 0, z)); nrm = Vector((s * math.sin(a), 0, -math.cos(a))).normalized()
        rows.append([bm.verts.new(c + nrm * h + Vector((0, y, 0))) for y, h in ((-12.4, 0.2), (-11.8, 0.8), (11.8, 0.8), (12.4, 0.2), (12.4, -0.2), (11.8, -0.8), (-11.8, -0.8), (-12.4, -0.2))])
    for a, b in zip(rows, rows[1:]):
        for j in range(8): bm.faces.new((a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); _obj(bm, WEB, angle=40)
finish("bag", arg("--out"), arg("--renders"), cull=True)
