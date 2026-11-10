"""High-detail gravel bike modelled on Kevan's Santa Cruz Stigmata (no logos).

Run headless (takes a few minutes):
  blender -b -P blender/gravel_bike.py -- --renders blender/renders

Outputs
  blender/master/gravel_bike_master.blend  full-detail scene with studio (gitignored)
  blender/master/gravel-bike-full.glb      full-detail glb (gitignored)
  public/models/gravel-bike.glb            decimated + Draco glb for the site

Geometry: frame points measured off the side-profile product photo, scaled so
the 700x45 tire is ~0.72 m across. Metres; X forward, Z up, bottom bracket at
the origin, drive side at -Y. The frame is swept tubes fused by voxel remesh
and smoothed, so joints get real fillets. Materials are Principled BSDF
(base/metal/rough/clearcoat), which the glTF exporter carries over as PBR.
"""
import bpy, bmesh, math, sys, os, time
from mathutils import Vector, Matrix

T0 = time.time()
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
OUT_WEB = arg("--out", "public/models/gravel-bike.glb")
MASTER = arg("--master", "blender/master")
RENDERS = arg("--renders", "")
WEB_TRIS = int(arg("--web-tris", "400000"))
SAMPLES = int(arg("--samples", "96"))
VOXEL = float(arg("--voxel", "0.0008"))
ONLY = [v for v in arg("--views", "").split(",") if v]   # subset of renders; skips web export when set
TAU = 2 * math.pi
Y = Vector((0, 1, 0))

def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ============================================================ materials
def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

def mat(name, hexcol, metal=0.0, rough=0.5, coat=0.0, coat_rough=0.03, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(hexcol), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = coat_rough
    return m

def thin_film(m, nm):
    b = m.node_tree.nodes["Principled BSDF"]
    if "Thin Film Thickness" in b.inputs:       # faint pearl colour flip in the clear coat
        b.inputs["Thin Film Thickness"].default_value = nm
    return m

M = {
    "paint": mat("Paint_PurpleGranite", "9d8494", 0.35, 0.28, coat=1.0, coat_rough=0.025),
    "gloss_black": mat("Paint_GlossBlack", "0c0c0c", 0.0, 0.35, coat=1.0, coat_rough=0.03),
    "satin_black": mat("Satin_Black", "141414", 0.0, 0.45, coat=0.3, coat_rough=0.25),
    "anod_black": mat("Anodized_Black", "191919", 0.7, 0.38),
    "carbon": mat("Carbon_Matte", "161616", 0.0, 0.42, coat=0.4, coat_rough=0.2),
    "rubber": mat("Tire_Rubber", "1d1b1a", 0.0, 0.86, spec=0.35),
    "rim_carbon": mat("Rim_Carbon", "0d0d0e", 0.0, 0.30, coat=0.7, coat_rough=0.12),
    "tape": mat("Bar_Tape", "0d0d0d", 0.0, 0.80, spec=0.35),
    "hood": mat("Hood_Rubber", "2a2a2a", 0.0, 0.62, spec=0.4),
    "paddle": mat("Paddle_Rubber", "0b0b0b", 0.0, 0.72, spec=0.35),
    "lever_carbon": mat("Lever_Carbon", "141416", 0.0, 0.24, coat=0.8, coat_rough=0.05),
    "lever_blade": mat("Lever_Blade", "1a1a1c", 0.0, 0.42, coat=0.25, coat_rough=0.18),   # Rival blade: satin dark grey, not mirror gloss
    "chrome": mat("Polished_Alloy", "d8d8d8", 1.0, 0.07),
    "rd_black": mat("Derailleur_Black", "060607", 0.10, 0.50, coat=0.15, coat_rough=0.35),
    "brass": mat("Spring_Brass", "b08a3a", 1.0, 0.30),
    "protector": mat("Stay_Protector", "0c0c0c", 0.0, 0.78, spec=0.3),
    "saddle": mat("Saddle_Cover", "0e0e0e", 0.0, 0.72, spec=0.3),
    "steel": mat("Steel_Polished", "c9c9c9", 1.0, 0.18),
    "gunmetal": mat("Steel_Gunmetal", "5a5b5e", 1.0, 0.30),
    "chain": mat("Chain_Steel", "7a7a7c", 1.0, 0.30),
    "alloy": mat("Alloy_Silver", "bdbdbd", 1.0, 0.26),
    "stanchion": mat("Stanchion_Black", "121212", 0.8, 0.12),
    "red": mat("Anodized_Red", "c4161c", 0.6, 0.3),
    "cog_dark": mat("Cog_Black", "1e1e20", 0.7, 0.34),
    "cog_steel": mat("Cog_Gunmetal", "6c6c70", 1.0, 0.28),
    "studio": mat("Studio_Cyc", "bdbdbd", 0.0, 0.85),
}

thin_film(M["paint"], 260)

# ============================================================ mesh helpers
MESHES = {}
def B(name, material):
    if name not in MESHES:
        MESHES[name] = (bmesh.new(), material)
    return MESHES[name][0]

def V(x, z, y=0.0):
    return Vector((x, y, z))

def catmull(ctrl, n):
    P = [Vector(c) for c in ctrl]
    if len(P) == 2:
        return [P[0].lerp(P[1], i / (n - 1)) for i in range(n)]
    pts = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    segs = len(P) - 1
    out = []
    for i in range(n):
        u = i / (n - 1) * segs
        k = min(int(u), segs - 1)
        t = u - k
        p0, p1, p2, p3 = pts[k:k + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    return out

def resample(pts, n):
    s = [0.0]
    for i in range(1, len(pts)):
        s.append(s[-1] + (pts[i] - pts[i - 1]).length)
    out, j = [], 0
    for i in range(n):
        target = s[-1] * i / (n - 1)
        while j < len(s) - 2 and s[j + 1] < target:
            j += 1
        seg = s[j + 1] - s[j]
        t = 0 if seg == 0 else (target - s[j]) / seg
        out.append(pts[j].lerp(pts[j + 1], min(max(t, 0), 1)))
    return out

def rmf(pts, up):
    n = len(pts)
    T = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    r = up - T[0] * up.dot(T[0])
    if r.length < 1e-6:
        r = T[0].orthogonal()
    N = [r.normalized()]
    for i in range(n - 1):
        v1 = pts[i + 1] - pts[i]
        c1 = v1.dot(v1)
        if c1 < 1e-14:
            N.append(N[-1]); continue
        rL = N[i] - (2 / c1) * v1.dot(N[i]) * v1
        tL = T[i] - (2 / c1) * v1.dot(T[i]) * v1
        v2 = T[i + 1] - tL
        c2 = v2.dot(v2)
        N.append((rL - (2 / c2) * v2.dot(rL) * v2 if c2 > 1e-14 else rL).normalized())
    return T, N, [T[i].cross(N[i]) for i in range(n)]

def sweep(bm, ctrl, prof, n=64, ring=32, up=Y, cap=True, mod=None):
    """Sweep a superellipse section along a Catmull-Rom path.
    prof(t) -> (w along N, h along B, exponent); N starts as `up`."""
    pts = resample(catmull(ctrl, max(n * 6, 12)), n)
    T, N, Bn = rmf(pts, Vector(up))
    s = [0.0]
    for i in range(1, n):
        s.append(s[-1] + (pts[i] - pts[i - 1]).length)
    rings = []
    for i, p in enumerate(pts):
        t = i / (n - 1)
        w, h, e = prof(t)
        r = []
        for k in range(ring):
            a = TAU * k / ring
            c, sn = math.cos(a), math.sin(a)
            x = math.copysign(abs(c) ** (2 / e), c) * w
            y = math.copysign(abs(sn) ** (2 / e), sn) * h
            if mod:
                f = mod(t, a, s[i]); x *= f; y *= f
            r.append(bm.verts.new(p + N[i] * x + Bn[i] * y))
        rings.append(r)
    for i in range(n - 1):
        for k in range(ring):
            k2 = (k + 1) % ring
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

def lathe(bm, prof, center, axis=Y, seg=64):
    """Revolve a closed (radius, axial) loop around axis through center."""
    ax = Vector(axis).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    c = Vector(center)
    rings = []
    for j in range(seg):
        a = TAU * j / seg
        d = u * math.cos(a) + v * math.sin(a)
        rings.append([bm.verts.new(c + d * r + ax * y) for r, y in prof])
    m = len(prof)
    for j in range(seg):
        A, Bq = rings[j], rings[(j + 1) % seg]
        for i in range(m):
            i2 = (i + 1) % m
            bm.faces.new((A[i], A[i2], Bq[i2], Bq[i]))

def cyl(bm, a, b, r1, r2=None, seg=24):
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    r2 = r1 if r2 is None else r2
    ring = [u * math.cos(TAU * k / seg) + v * math.sin(TAU * k / seg) for k in range(seg)]
    A = [bm.verts.new(a + d * r1) for d in ring]
    Bv = [bm.verts.new(b + d * r2) for d in ring]
    for k in range(seg):
        k2 = (k + 1) % seg
        bm.faces.new((A[k], A[k2], Bv[k2], Bv[k]))
    bm.faces.new(list(reversed(A)))
    bm.faces.new(Bv)

def prism(bm, outline, origin, ex, ey, ez, z0, z1):
    o = Vector(origin)
    bot = [bm.verts.new(o + ex * u + ey * v + ez * z0) for u, v in outline]
    top = [bm.verts.new(o + ex * u + ey * v + ez * z1) for u, v in outline]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    m = len(outline)
    for i in range(m):
        i2 = (i + 1) % m
        bm.faces.new((bot[i], bot[i2], top[i2], top[i]))

def annulus(bm, outer, inner, origin, ex, ey, ez, z0, z1):
    o = Vector(origin)
    def ring(pts, z):
        return [bm.verts.new(o + ex * u + ey * v + ez * z) for u, v in pts]
    ob, ot, ib, it = ring(outer, z0), ring(outer, z1), ring(inner, z0), ring(inner, z1)
    m = len(outer)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ob[j], ob[i], ib[i], ib[j]))
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((ib[j], ib[i], it[i], it[j]))

def circle2d(r, m, c=(0, 0)):
    return [(c[0] + r * math.cos(TAU * i / m), c[1] + r * math.sin(TAU * i / m)) for i in range(m)]

def capsule2d(r0, r1, L, m=20, x0=0.0):
    pts = [(x0 + r0 * math.cos(math.pi / 2 + math.pi * k / m), r0 * math.sin(math.pi / 2 + math.pi * k / m)) for k in range(m + 1)]
    return pts + [(x0 + L + r1 * math.cos(-math.pi / 2 + math.pi * k / m), r1 * math.sin(-math.pi / 2 + math.pi * k / m)) for k in range(m + 1)]

def gear2d(N, rp, d_in=0.0034, d_out=0.0020, per=8):
    pts = []
    for i in range(N * per):
        th = TAU * i / (N * per)
        frac = (i / per) % 1.0
        s = 0.5 + 0.5 * math.cos(TAU * frac)
        s = min(1.0, max(0.0, (s - 0.15) / 0.55))
        s = s * s * (3 - 2 * s)
        r = rp - d_in + (d_in + d_out) * s
        pts.append((r * math.cos(th), r * math.sin(th)))
    return pts

def sprocket2d(N, ha=0.0024, rs=0.00393, wt=0.0012, s=8, c=(0.0, 0.0)):
    """Sprocket outline for 1/2" chain (ISO 606 seat): a roller seat of radius rs centred on the pitch circle in
    every gap, straight flanks, and a flat tip of width wt at ha above the pitch circle. CCW, starts at angle ~0.
    See blender/specs/x0-ttype-spec.md section D."""
    Rp = pitch_r(N)
    Rt = Rp + ha
    beta = math.radians(60 - 45 / N)
    dphi = (wt / 2) / Rt
    pts = []
    for i in range(N):
        phi = TAU * i / N
        cx, cz = Rp * math.cos(phi), Rp * math.sin(phi)
        for k in range(s):                       # seat arc, inner side of the roller, CCW about the origin
            t = beta - 2 * beta * k / (s - 1)
            a = phi + math.pi + t
            pts.append((cx + rs * math.cos(a), cz + rs * math.sin(a)))
        pt = phi + math.pi / N                   # tooth centre: flank up to a flat, slightly rounded tip
        for f in (-1.0, -0.55, 0.0, 0.55, 1.0):
            a = pt + f * dphi
            r = Rt - 0.00025 * f * f
            pts.append((r * math.cos(a), r * math.sin(a)))
    return [(c[0] + x, c[1] + z) for x, z in pts]

def under(pts, r, c=(0.0, 0.0)):
    """The inner ring for annulus(): each outline point pulled in to radius r along its own angle."""
    out = []
    for x, z in pts:
        a = math.atan2(z - c[1], x - c[0])
        out.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    return out

def pitch_r(N):
    return 0.0127 / (2 * math.sin(math.pi / N))

def hull2d(pts):
    pts = sorted(set(pts))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

def rbox(bm, center, size, basis=None, bevel=0.003, segs=3):
    mtx = Matrix.Translation(Vector(center))
    if basis:
        mtx = mtx @ Matrix([basis[0], basis[1], basis[2]]).transposed().to_4x4()
    mtx = mtx @ Matrix.Diagonal((*size, 1))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mtx)
    vs = res["verts"]
    es = list({e for v in vs for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=vs + es, offset=bevel, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)

def cap_screw(bm, p, axis, r=0.0035, h=0.0032, flat=0.0015, depth=0.0020, m=24, socket="hex"):
    """Socket-head screw head sitting on p, facing along axis: a round head with a hex socket (flat = across-flats / 2)
    or, with socket="torx", a six-lobe socket whose lobes reach 1.35 x flat."""
    ax = Vector(axis).normalized()
    ex = ax.orthogonal().normalized()
    ey = ax.cross(ex)
    p = Vector(p)
    hexo = []
    for i in range(m):
        th = TAU * i / m
        hexo.append((flat / math.cos((th + math.pi / 6) % (math.pi / 3) - math.pi / 6) * math.cos(th),
                     flat / math.cos((th + math.pi / 6) % (math.pi / 3) - math.pi / 6) * math.sin(th)))
    if socket == "torx":
        m = 48
        hexo = [(flat * (1.12 + 0.23 * math.cos(6 * TAU * i / m)) * math.cos(TAU * i / m),
                 flat * (1.12 + 0.23 * math.cos(6 * TAU * i / m)) * math.sin(TAU * i / m)) for i in range(m)]
    if h > depth:
        cyl(bm, p, p + ax * (h - depth), r, seg=m)
    annulus(bm, circle2d(r, m), hexo, p, ex, ey, ax, h - depth, h)

def obj_from_bm(name, bm, material, parent=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    if material:
        me.materials.append(M[material])
    return o

def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    mats = list(o.data.materials)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    old = o.data
    o.data = me
    bpy.data.meshes.remove(old)
    if not me.materials:
        for m in mats:
            me.materials.append(m)

def remesh(o, voxel, smooth_iter=8, factor=0.5):
    r = o.modifiers.new("Remesh", "REMESH")
    r.mode = "VOXEL"; r.voxel_size = voxel; r.adaptivity = 0.0
    s = o.modifiers.new("Smooth", "SMOOTH")
    s.factor = factor; s.iterations = smooth_iter
    apply_mods(o)

def boolean_cut(o, cutter_bm):
    c = obj_from_bm("cutter", cutter_bm, None)
    b = o.modifiers.new("Bool", "BOOLEAN")
    b.operation = "DIFFERENCE"; b.object = c; b.solver = "EXACT"
    b.use_self = True; b.use_hole_tolerant = True   # cutters and cages are unions of overlapping parts
    apply_mods(o)
    bpy.data.objects.remove(c)

BIKE = []   # every exported object

# ============================================================ key points
# Size L geometry from santacruzbicycles.com Stigmata spec (checked 2026-11-07)
REACH, STACK, HA_DEG, HT_LEN = 0.420, 0.600, 69.5, 0.145
STA_DEG, ST_LEN, BB_DROP, CS = 74.0, 0.515, 0.076, 0.423
A2C, OFFSET = 0.430, 0.045
LOWER_STACK = 0.0036      # crown seat below the head tube's bottom face (integrated lower bearing); this puts both axles level
BB = V(0, 0)
HA = math.radians(HA_DEG)
AXIS = Vector((-math.cos(HA), 0, math.sin(HA)))     # steering axis, up
FWD = Vector((math.sin(HA), 0, math.cos(HA)))       # perpendicular to AXIS, forward
HT_TOP = V(REACH, STACK)
HT_BOT = HT_TOP - AXIS * HT_LEN
CROWN = HT_BOT - AXIS * LOWER_STACK                  # fork crown seat; axle-to-crown is measured from here
FRONT = CROWN - AXIS * math.sqrt(A2C ** 2 - OFFSET ** 2) + FWD * OFFSET
REAR = V(-math.sqrt(CS ** 2 - BB_DROP ** 2), BB_DROP)
STA = math.radians(STA_DEG)
ST_DIR = Vector((-math.cos(STA), 0, math.sin(STA)))
ST_TOP = BB + ST_DIR * ST_LEN
def on_st(z):
    return BB + ST_DIR * (z / ST_DIR.z)
# tube junctions measured off the side-profile photo, scaled to the chart
TT_FRONT = HT_TOP - AXIS * 0.024
TT_REAR = on_st(0.448)
SS_JOIN = on_st(0.375)
DT_FRONT = HT_TOP - AXIS * 0.115
DT_DIR = (DT_FRONT - BB).normalized()
WHEEL_R = 0.3600          # tread-top radius of the 700x50 RCG-1 (carcass crown 0.3590 + 1 mm centre tread)
# Rear tyre clearance envelope, (|y|, tread-top radius): the seat tube is scalloped to stay TYRE_CLEAR outside it
TYRE_ENV = [(0.0, 0.3600), (0.0055, 0.3593), (0.0140, 0.3572), (0.0218, 0.3520), (0.0253, 0.3400)]
TYRE_CLEAR = 0.006
def tyre_env(y):
    y = abs(y)
    for (y0, r0), (y1, r1) in zip(TYRE_ENV, TYRE_ENV[1:]):
        if y0 <= y <= y1:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0) + TYRE_CLEAR
    return 0.0
CHAIN_Y = -0.0485

def lerp(a, b, t):
    return a + (b - a) * t
def smooth(a, b, t):
    t = min(max(t, 0), 1)
    return a + (b - a) * (t * t * (3 - 2 * t))
log("front axle", [round(c, 4) for c in FRONT], "rear", [round(c, 4) for c in REAR], "wheelbase", round(FRONT.x - REAR.x, 4))

# ============================================================ frame
log("frame")
fb = bmesh.new()
sweep(fb, [BB, lerp(BB, DT_FRONT, 0.5), DT_FRONT],
      lambda t: (smooth(0.033, 0.025, t), smooth(0.038, 0.026, t), smooth(3.4, 2.4, t)), n=90, ring=48)
sweep(fb, [BB - ST_DIR * 0.01, lerp(BB, ST_TOP, 0.5), ST_TOP],
      lambda t: (smooth(0.029, 0.0165, t * 2.2), smooth(0.024, 0.0165, t * 2.2), smooth(3.0, 2.0, t * 2)), n=80, ring=48)
sweep(fb, [TT_FRONT, lerp(TT_FRONT, TT_REAR, 0.5), TT_REAR],
      lambda t: (smooth(0.0220, 0.0170, t), smooth(0.0185, 0.0128, t), smooth(2.6, 3.2, t)), n=80, ring=48)
sweep(fb, [HT_BOT, HT_TOP + AXIS * 0.004],
      lambda t: (smooth(0.0330, 0.0262, t) + 0.0035 * math.exp(-((t - 0.02) / 0.07) ** 2),
                 smooth(0.0330, 0.0262, t) + 0.0035 * math.exp(-((t - 0.02) / 0.07) ** 2), 2.0),
      n=40, ring=56, up=Vector((0, 1, 0)))
lathe(fb, [(0.008, -0.034), (0.0235, -0.034), (0.0235, 0.034), (0.008, 0.034)], BB, seg=64)  # 68 mm threaded BB shell
# Rear dropout lug, traced off Santa Cruz's frame-only side photo (MY26 Stigmata CC frameset, 3200 px,
# 0.659 mm/px; reference/stigmata/frame-only/). Both stays merge into one plate around the axle with a
# tight curved crotch between them. mm from the axle, X forward, Z up.
LUG = [(-2.5, -14.4), (7.4, -14.6), (25.6, -16.8), (37, -18.2), (37, 9.2), (32.2, 10.4), (27.2, 14.5),
       (25.6, 21.1), (27.2, 27.7), (31.5, 32.0), (24.5, 38.5), (0.8, 25.2), (-7.4, 14.5), (-11.6, 6.3),
       (-13.2, -0.3), (-9.9, -10.2)]   # the plate stops where the round stays take over
SS_END = REAR + Vector((0.012, 0, 0.024))   # the seat stay is straight and runs ~12 mm above the axle

def dropout_lug(bm, s, m=160, r_axle=0.006, y0=0.0745, y1=0.0845):
    pts = [Vector((x / 1000, z / 1000)) for x, z in LUG]
    for _ in range(3):   # chaikin: round the traced corners
        pts = [q for i in range(len(pts)) for q in (pts[i].lerp(pts[(i + 1) % len(pts)], 0.25),
                                                    pts[i].lerp(pts[(i + 1) % len(pts)], 0.75))]
    dense = []
    for i in range(len(pts)):
        a_, b_ = pts[i], pts[(i + 1) % len(pts)]
        k = max(1, int((b_ - a_).length / 0.0003))
        dense += [a_.lerp(b_, j / k) for j in range(k)]
    ang = [math.atan2(p.y, p.x) for p in dense]
    outer, inner = [], []
    for k in range(m):   # star-sample around the axle so the plate bridges quad to quad to the axle hole
        th = -math.pi + TAU * k / m
        i = min(range(len(dense)), key=lambda i: abs((ang[i] - th + math.pi) % TAU - math.pi))
        outer.append((dense[i].x, dense[i].y))
        inner.append((r_axle * math.cos(th), r_axle * math.sin(th)))
    t = bmesh.new()
    annulus(t, outer, inner, REAR, Vector((1, 0, 0)), Vector((0, 0, 1)), Y, s * y0, s * y1)
    bmesh.ops.recalc_face_normals(t, faces=t.faces[:])
    bmesh.ops.bevel(t, geom=[e for e in t.edges if e.calc_face_angle(0) > math.radians(30)], offset=0.0032,
                    segments=4, profile=0.5, affect="EDGES", clamp_overlap=True)
    tm = bpy.data.meshes.new("_lug")
    t.to_mesh(tm); t.free(); bm.from_mesh(tm); bpy.data.meshes.remove(tm)

# Chainstays, (x, z, |y|): a thin tall plate (12 mm wide) threading the ~21 mm slot between the 50 mm tyre
# (half-width 25.3) and the 42t ring (inner face at |y| 0.0465), ~6 mm off the tyre and ~3 mm off the ring.
CS_CTRL = [(0.004, -0.002, 0.022), (-0.045, 0.001, 0.030), (-0.085, 0.010, 0.0375), (-0.22, 0.042, 0.058),
           (REAR.x + 0.024, REAR.z - 0.005, 0.0795)]
def cs_w(t):
    return smooth(0.0060, 0.0050, t)
for s in (-1, 1):
    sweep(fb, [V(x, z, s * y) for x, z, y in CS_CTRL],
          lambda t: (cs_w(t), smooth(0.026, 0.0115, t), smooth(3.0, 2.2, t)), n=90, ring=36)
    sweep(fb, [V(SS_JOIN.x, SS_JOIN.z, s * 0.006), V(*lerp(SS_JOIN, SS_END, 0.21).xz, s * 0.040),
               V(*lerp(SS_JOIN, SS_END, 0.62).xz, s * 0.059), V(SS_END.x, SS_END.z, s * 0.0795)],
          lambda t: (smooth(0.0078, 0.0050, t), smooth(0.0115, 0.0075, t), 2.8), n=90, ring=32)
    dropout_lug(fb, s)
frame = obj_from_bm("Frame", fb, "paint")
prot = B("ChainstayProtector", "protector")
# the protector rides the drive-side stay's outer face, starting behind the chainring
_cs = resample(catmull([V(x, z, -y) for x, z, y in CS_CTRL], 540), 90)
def cs_face(x, dz):
    i = min(range(len(_cs)), key=lambda i: abs(_cs[i].x - x))
    return Vector((x, _cs[i].y - cs_w(i / (len(_cs) - 1)) - 0.0012, _cs[i].z + dz))
sweep(prot, [cs_face(-0.100, 0.016), cs_face(-0.150, 0.016), cs_face(-0.220, 0.012), cs_face(-0.300, 0.006)],
      lambda t: (0.0022, smooth(0.0095, 0.0070, t), 3.0), n=120, ring=24,
      mod=lambda t, a, sl: 1.0 + 0.10 * (math.sin(sl / 0.004 * math.pi) > 0.6))
log("frame remesh")
remesh(frame, VOXEL, smooth_iter=10, factor=0.5)
# tyre scallop: push the seat tube's rear face radially out of the rear tyre's clearance envelope
_moved = 0
for v in frame.data.vertices:
    if v.co.x < -0.14 or v.co.z < 0.08:      # seat tube only; the stays clear the tyre by their paths
        continue
    d = Vector((v.co.x - REAR.x, 0, v.co.z - REAR.z))
    R = tyre_env(v.co.y)
    if d.length < R:
        v.co += d * (R / d.length - 1); _moved += 1
frame.data.update()
log("tyre scallop moved", _moved, "verts")
# blend the flat dropout plate into the round stays: extra smoothing that fades in 12-30 mm from the axle
# and out again 45-75 mm along the stays, so the axle bore and the stays themselves keep their shape
vg = frame.vertex_groups.new(name="dropout_blend")
for v in frame.data.vertices:
    if abs(v.co.y) < 0.055:
        continue
    d = math.hypot(v.co.x - REAR.x, v.co.z - REAR.z)
    w = min(smooth(0, 1, (d - 0.012) / 0.018), smooth(1, 0, (d - 0.045) / 0.030))
    if w > 0:
        vg.add([v.index], w, "REPLACE")
sm = frame.modifiers.new("DropoutBlend", "SMOOTH")
sm.vertex_group = vg.name; sm.iterations = 60; sm.factor = 1.0
apply_mods(frame)
frame.vertex_groups.clear()
# one paint colour all over, chainstays included (Kevan, 2026-11-09)
me = frame.data
n = len(me.polygons)
BIKE.append(frame)
log("frame faces", n)

# bottle bosses
bb_ = B("Bolts", "alloy")
dt_n = Vector((-DT_DIR.z, 0, DT_DIR.x))
st_n = Vector((ST_DIR.z, 0, -ST_DIR.x))
for d in (0.21, 0.274):
    p = BB + DT_DIR * d + dt_n * 0.0275
    cap_screw(bb_, p - dt_n * 0.001, dt_n, r=0.0045, h=0.0030, flat=0.0015, depth=0.0016)
    p = BB + ST_DIR * d + st_n * 0.0182
    cap_screw(bb_, p - st_n * 0.001, st_n, r=0.0045, h=0.0030, flat=0.0015, depth=0.0016)

# headset + seat collar
hs = B("Headset", "gloss_black")
lathe(hs, [(0.0145, -LOWER_STACK), (0.0354, -LOWER_STACK), (0.0358, 0.0), (0.0145, 0.0)], HT_BOT, AXIS, 64)   # thin seal ring
lathe(hs, [(0.0145, 0.0), (0.0268, 0.0), (0.0250, 0.006), (0.0145, 0.006)], HT_TOP + AXIS * 0.004, AXIS, 64)
for i in range(1):
    lathe(hs, [(0.0145, 0.0), (0.0208, 0.0), (0.0208, 0.0092), (0.0145, 0.0092)], HT_TOP + AXIS * (0.010 + i * 0.0098), AXIS, 64)
sc = B("SeatCollar", "gloss_black")
lathe(sc, [(0.0155, -0.012), (0.0198, -0.012), (0.0198, 0.004), (0.0185, 0.007), (0.0155, 0.007)], ST_TOP, ST_DIR, 64)
cyl(B("Bolts", "alloy"), ST_TOP + st_n * 0.019 - ST_DIR * 0.004 + Vector((0, -0.008, 0)),
    ST_TOP + st_n * 0.019 - ST_DIR * 0.004 + Vector((0, 0.008, 0)), 0.003, seg=16)
cap_screw(B("BoltsBlack", "bolt_black"), ST_TOP + st_n * 0.019 - ST_DIR * 0.004 + Vector((0, 0.008, 0)), Y, r=0.0036, h=0.0032, flat=0.0015)

# ============================================================ fork (Santa Cruz rigid carbon, A2C 430, offset 45, painted)
# Side profile measured off the 3000 px Stigmata Apex photo (leg edges per row, scaled so A2C = 430 mm):
# straight legs 25 deg from vertical, fore-aft depth 26 mm at the dropout -> 46 mm high up -> 54 mm into the crown.
log("fork")
F_TOP = Vector((-0.157, 0, 0.332))            # leg centre where it turns into the crown, relative to the axle
def fk(dx, dz, y=0.0):
    return Vector((FRONT.x + dx, y, FRONT.z + dz))
LEG_L = F_TOP.length                           # 367 mm from the axle to the top of the straight leg
LD = F_TOP / LEG_L                             # up the leg
LN = Vector((LD.z, 0, -LD.x))                  # fore-aft across the leg, forward
def leg_pt(l, n=0.0, y=0.0):
    return FRONT + LD * l + LN * n + Y * y
LEG_DEPTH = [(0.0, 0.0263), (0.125, 0.0331), (0.25, 0.0369), (0.50, 0.0394), (0.75, 0.0444), (0.88, 0.0463), (1.0, 0.0494)]
def leg_depth(t):
    for (t0, d0), (t1, d1) in zip(LEG_DEPTH, LEG_DEPTH[1:]):
        if t0 <= t <= t1:
            return d0 + (d1 - d0) * (t - t0) / (t1 - t0)
    return LEG_DEPTH[-1][1]
# Front view, from Santa Cruz's head-on fork photo (proportions only; the photo has no scale, so the head tube's
# lower diameter sets it): the crown leaves the head tube round, flares into shoulders 117 mm across, and the
# underside is one smooth arch over the tyre, 70 mm wide and 36 mm high. Legs are 23 mm wide under the shoulders
# and narrow to 9 mm at the dropouts; their inner faces splay out to meet the 100 mm hub.
LEG_W = [(-0.011, 0.0042), (0.0, 0.0046), (0.040, 0.0060), (0.120, 0.0082), (0.250, 0.0105), (0.345, 0.0116)]   # (l, half-width)
LEG_OUT = [(-0.011, 0.0612), (0.345, 0.0586)]                                                                   # outer face |y|
ARCH_L, ARCH_H, ARCH_W = 0.379, 0.036, 0.0352     # arch apex up the leg line (18 mm over the 50 mm tyre), height, half-width
def tab(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, v0), (x1, v1) in zip(table, table[1:]):
        if x <= x1:
            return v0 + (v1 - v0) * (x - x0) / (x1 - x0)
    return table[-1][1]
def leg_prof(t):
    l = -0.011 + 0.356 * t
    hd = leg_depth(min(max(l / 0.345, 0), 1)) / 2
    if l < 0.004:                               # the tip rounds off 11 mm below the axle
        hd *= math.sqrt(max(0.06, 1 - ((0.004 - l) / 0.0155) ** 2))
    return tab(LEG_W, l), hd, smooth(2.2, 2.9, t)
fork_b = bmesh.new()
for s_ in (-1, 1):
    sweep(fork_b, [leg_pt(l, 0, s_ * (tab(LEG_OUT, l) - tab(LEG_W, l))) for l, _ in LEG_W], leg_prof, n=110, ring=40, up=Y)
# crown: one solid from the crown seat (round, head-tube diameter) flaring down into the shoulders, then the arch is cut out
crown_b = bmesh.new()
C_END = 0.322
sweep(crown_b, [CROWN + AXIS * 0.003, CROWN - AXIS * 0.014, CROWN - AXIS * 0.034 + FWD * 0.0050, leg_pt(LEG_L), leg_pt(C_END)],   # leaves square to the head tube, then leans onto the leg line
      lambda t: (smooth(0.0358, 0.0586, t / 0.55), smooth(0.0356, 0.0247, t / 0.60), smooth(2.0, 6.0, t / 0.6)),    # squarer lower down, so the prongs match the legs
      n=70, ring=64, up=Y)
arch_b = bmesh.new()
_rings = []
for i in range(25):
    w = -0.054 + 0.108 * i / 24
    f = 0.22 * min(1.3, max(0.0, (abs(w) - 0.010) / 0.018)) ** 2      # bell-mouth: the arch opens out toward both faces
    a_, b_ = ARCH_W * (1 + f), ARCH_H
    ring = [(-a_, C_END - 0.02)]
    for k in range(33):
        th = math.pi * (1 - k / 32)
        c_, s__ = math.cos(th), math.sin(th)
        ring.append((math.copysign(abs(c_) ** (2 / 2.3), c_) * a_, ARCH_L + f * 0.02 - b_ + b_ * abs(s__) ** (2 / 2.3)))
    ring.append((a_, C_END - 0.02))
    _rings.append([arch_b.verts.new(leg_pt(l, w, y)) for y, l in ring])
for r0, r1 in zip(_rings, _rings[1:]):
    for k in range(len(r0)):
        k2 = (k + 1) % len(r0)
        arch_b.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
arch_b.faces.new(list(reversed(_rings[0]))); arch_b.faces.new(_rings[-1])
_crown = obj_from_bm("_crown", crown_b, None)
boolean_cut(_crown, arch_b)
fork_b.from_mesh(_crown.data)
bpy.data.objects.remove(_crown)
# Brakes: rotor sizes and the caliper mount frame, needed here to place the fork's flat-mount pad
ROTOR_D = {"Front": 0.180, "Rear": 0.160}
def cal_frame(c, label, pad_ang, u_ang):
    """Origin on the caliper's mount face midway between the flat-mount bolts, U along the face (towards the hose),
    Vn away from it, and the pad centre (middle of the braking track, 20 mm off the mount face)."""
    U = Vector((math.cos(u_ang), 0, math.sin(u_ang)))
    Vn = Vector((-math.sin(u_ang), 0, math.cos(u_ang)))
    pc = c + Vector((math.cos(pad_ang), 0, math.sin(pad_ang))) * (ROTOR_D[label] / 2 + 0.0003 - 0.0085)
    return pc - U * 0.0047 - Vn * 0.020, U, Vn, pc
# Front caliper: SRAM's bracket bolts straight onto the flat rear face of the left leg, so the caliper's mount face is
# parallel to the leg, one bracket thickness (5 mm) behind it, and the pads (20 mm off the mount face) sit on the track.
CAL_F_U = math.atan2(LD.z, LD.x)
_nf = leg_depth(0.066 / 0.345) / 2 + 0.0050 + 0.020
_rp = ROTOR_D["Front"] / 2 + 0.0003 - 0.0085
CAL_F_ANG = CAL_F_U + math.atan2(_nf, math.sqrt(_rp ** 2 - _nf ** 2))
fork = obj_from_bm("Fork", fork_b, "paint")
remesh(fork, VOXEL, 8)
# blend the legs into the crown: heavy extra smoothing in a band around the joint, fading out above and below it
vg = fork.vertex_groups.new(name="crown_blend")
for v in fork.data.vertices:
    l = (v.co - FRONT).dot(LD)
    w = min(smooth(0, 1, (l - 0.275) / 0.030), smooth(1, 0, (l - 0.355) / 0.030))
    if w > 0:
        vg.add([v.index], w, "REPLACE")
sm = fork.modifiers.new("CrownBlend", "SMOOTH")
sm.vertex_group = vg.name; sm.iterations = 80; sm.factor = 1.0
apply_mods(fork)
fork.vertex_groups.clear()
# 12 mm thru-axle bore, right through both dropouts
_bore = bmesh.new()
cyl(_bore, FRONT - Y * 0.08, FRONT + Y * 0.08, 0.0062, seg=48)
boolean_cut(fork, _bore)
BIKE.append(fork)
cyl(B("Steerer", "anod_black"), CROWN, HT_TOP + AXIS * 0.06, 0.0143, seg=48)
# front brake hose: goes down into the top of the crown's left shoulder beside the head tube (internal routing) and
# comes out of the leg's rear face above the caliper
FORK_PORT = CROWN - AXIS * 0.030 + FWD * 0.004 + Y * 0.0440
PORT_DIR = (AXIS + FWD * 0.25 - Y * 0.10).normalized()
lathe(B("Grommets", "rubber"), [(0.0, -0.006), (0.0058, -0.006), (0.0058, 0.0015), (0.0042, 0.0035), (0.0, 0.0035)], FORK_PORT, PORT_DIR, 24)
# rear brake hose port: left side of the down tube, just behind the head tube
DT_PORT = DT_FRONT - DT_DIR * 0.040 + Y * 0.0240
DT_PORT_DIR = (DT_DIR * 0.75 + Y * 0.66).normalized()
lathe(B("Grommets", "rubber"), [(0.0, -0.004), (0.0058, -0.004), (0.0058, 0.0015), (0.0042, 0.0035), (0.0, 0.0035)], DT_PORT, DT_PORT_DIR, 24)
FORK_EXIT = leg_pt(0.162, -leg_depth(0.162 / 0.345) / 2 + 0.001, tab(LEG_OUT, 0.162) - tab(LEG_W, 0.162))
lathe(B("Grommets", "rubber"), [(0.0, -0.002), (0.0045, -0.002), (0.0045, 0.002), (0.0, 0.002)], FORK_EXIT, -LN, 24)

# ============================================================ wheels
# Chris King R45D hubs, ~30 mm carbon rims, Silca Protocol RCG-1 700x50 tan-wall tyres. Wheel materials are wheel_*
# and use baked PNG textures (numpy, seeded, written to blender/textures/) so they survive glTF export.
log("wheels")
import numpy as np

HUB_COLOR = "2e2e30"      # Chris King anodising colour (sRGB hex). Change this one value to recolour hubs and end caps.
TAN_COLOR = "9a7347"      # RCG-1 tan sidewall (matched by eye to Silca tan-wall photo)
TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# ---- baked textures ---------------------------------------------------------------------------------------------
def _noise(h, w, su, sv, seed):
    """Periodic gaussian-blurred noise in 0..1 (tiles in both directions); su/sv are blur sigmas in pixels."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    f *= np.exp(-2 * (np.pi ** 2) * ((su * fx) ** 2 + (sv * fy) ** 2))
    n = np.real(np.fft.ifft2(f))
    n -= n.mean()
    return n / (np.abs(n).max() + 1e-9)

def _normal(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5
    n = np.dstack([-dx * strength, -dy * strength, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5

def _save_tex(name, rgb):
    """Write an HxWx3 float array (0..1) to blender/textures/<name>.png and return it as a Non-Color image."""
    h, w = rgb.shape[:2]
    path = os.path.join(TEX_DIR, name + ".png")
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.pack()
    log("texture", name, f"{w}x{h}", os.path.getsize(path) // 1000, "kB")
    return img

def _mr(rough):
    """glTF metallic-roughness packing: R occlusion (white), G roughness, B metallic (0)."""
    return np.dstack([np.ones_like(rough), rough, np.zeros_like(rough)])

def wheel_textures():
    T = {}
    # tyre tread rubber, 1024x128 strip repeated 8x around the wheel: fine moulded grain
    g = _noise(128, 1024, 0.8, 0.8, 1)
    g2 = _noise(128, 1024, 5, 5, 2)
    T["tread_mr"] = _save_tex("wheel_tread_mr", _mr(np.clip(0.87 + 0.06 * g + 0.04 * g2, 0, 1)))
    T["tread_n"] = _save_tex("wheel_tread_n", _normal(0.6 * g + 0.4 * g2, 1.4))
    # tan sidewall, 512x128: fine radial ribbing (U runs around the wheel) over a fabric grain
    u = np.arange(512)[None, :] / 512.0
    ribs = 0.5 + 0.5 * np.sin(TAU * 64 * u) * np.ones((128, 1))
    gw = _noise(128, 512, 0.7, 0.7, 3)
    T["wall_n"] = _save_tex("wheel_wall_n", _normal(0.55 * ribs + 0.25 * gw, 1.1))
    # carbon rim, 1024x128, repeated 4x: unidirectional fibre streaks run around the rim (along U)
    f1 = _noise(128, 1024, 60, 0.7, 4)
    f2 = _noise(128, 1024, 18, 0.5, 5)
    T["rim_mr"] = _save_tex("wheel_rim_mr", _mr(np.clip(0.45 + 0.09 * f1 + 0.05 * f2, 0, 1)))
    T["rim_n"] = _save_tex("wheel_rim_n", _normal(0.7 * f1 + 0.3 * f2, 0.9))
    # rotor braking band, 512x512 planar: concentric sanded rings, rough varying with radius
    yy, xx = np.mgrid[0:512, 0:512]
    rr = np.hypot(xx - 255.5, yy - 255.5)
    ring = _noise(1, 512, 0.9, 0.0, 6)[0]
    idx = np.clip(rr.astype(int), 0, 511)
    rough = 0.30 + 0.07 * ring[idx] + 0.015 * _noise(512, 512, 1.0, 1.0, 7)
    T["rotor_mr"] = _save_tex("wheel_rotor_mr", _mr(rough))
    return T

def wheel_mat(name, hexcol, metal, rough, coat=0.0, coat_rough=0.03, spec=0.5, mr=None, normal=None, nstrength=1.0,
              uvscale=None):
    """Principled material; mr/normal are baked images (G channel = roughness) wired the way the glTF exporter reads."""
    m = mat(name, hexcol, metal, rough, coat=coat, coat_rough=coat_rough, spec=spec)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    def tex(img):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        t.extension = "REPEAT"
        return t
    if mr is not None:
        t = tex(mr)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
    if normal is not None:
        t = tex(normal)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nstrength
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m

WT = wheel_textures()
M["wheel_tread"] = wheel_mat("Wheel_TyreTread", "2b2a29", 0.0, 0.87, spec=0.4, mr=WT["tread_mr"], normal=WT["tread_n"], nstrength=0.3)
M["wheel_wall"] = wheel_mat("Wheel_TyreSidewall", TAN_COLOR, 0.0, 0.70, spec=0.45, normal=WT["wall_n"], nstrength=0.5)
M["wheel_rim"] = wheel_mat("Wheel_RimCarbon", "2a2a2c", 0.0, 0.45, coat=0.3, coat_rough=0.3, mr=WT["rim_mr"], normal=WT["rim_n"], nstrength=0.4)
M["wheel_spoke"] = mat("Wheel_Spoke", "3a3a3c", 1.0, 0.40)
M["wheel_nipple"] = mat("Wheel_Nipple", "3a3a3c", 1.0, 0.30)
M["wheel_hub"] = mat("Wheel_HubAnodised", HUB_COLOR, 1.0, 0.22)
M["wheel_axle"] = mat("Wheel_AxleAlloy", "c8c8c8", 1.0, 0.22)
M["wheel_hole"] = mat("Wheel_HubHole", "0a0a0a", 0.0, 0.6)
M["wheel_rotor_band"] = wheel_mat("Wheel_RotorBand", "b8b8ba", 1.0, 0.30, mr=WT["rotor_mr"])
M["wheel_rotor_arm"] = mat("Wheel_RotorArm", "26262a", 0.0, 0.60, spec=0.4)    # thermal-dissipating matt black paint
M["brake_rotor_carrier"] = mat("Brake_RotorCarrier", "2a2a2c", 1.0, 0.40)       # black anodised aluminium
M["brake_lockring"] = mat("Brake_Lockring", "2e2e30", 1.0, 0.35)
M["bolt_black"] = mat("Bolt_BlackOxide", "2c2c2e", 1.0, 0.38)                    # black socket-head screws (stem, post)
M["crank_black"] = mat("Crank_BlackAlloy", "232325", 1.0, 0.42)                 # SRAM Rival crank arms, black anodised
M["brake_steel"] = mat("Brake_Steel", "c2c2c4", 1.0, 0.30)                      # rivets, pin, banjo, bleed screw, bolts, pad spring
M["brake_caliper"] = mat("Brake_Caliper", "202022", 0.0, 0.30)                  # SRAM's photos show gloss-black paint, not bare anodising
M["brake_adapter"] = mat("Brake_Adapter", "2a2a2c", 1.0, 0.40)
M["brake_pad_plate"] = mat("Brake_PadPlate", "8c8c8e", 1.0, 0.45)
M["brake_pad"] = mat("Brake_Pad", "3a3632", 0.0, 0.90)
M["wheel_valve"] = mat("Wheel_Valve", "c0c0c0", 1.0, 0.25)
M["wheel_valve_cap"] = mat("Wheel_ValveCap", "c4161c", 0.0, 0.40)

# ---- UV-emitting lathe -------------------------------------------------------------------------------------------
def lathe_uv(bm, pts, vs, c, seg, rep, closed=False):
    """Revolve the (radius, y) polyline pts about Y through c. U = angle/2pi * rep (around the wheel),
    V = vs[i] (profile position). closed=True also joins last point to first."""
    ax = Y
    u_ax = ax.orthogonal().normalized()
    v_ax = ax.cross(u_ax)
    rings = []
    for j in range(seg):
        a = TAU * j / seg
        d = u_ax * math.cos(a) + v_ax * math.sin(a)
        rings.append([bm.verts.new(c + d * r + ax * y) for r, y in pts])
    uv = bm.loops.layers.uv.verify()
    m = len(pts)
    for j in range(seg):
        A, Bq = rings[j], rings[(j + 1) % seg]
        u0, u1 = rep * j / seg, rep * (j + 1) / seg
        for i in range(m if closed else m - 1):
            i2 = (i + 1) % m
            f = bm.faces.new((A[i], A[i2], Bq[i2], Bq[i]))
            for lp, (uu, vv) in zip(f.loops, ((u0, vs[i]), (u0, vs[i2]), (u1, vs[i2]), (u1, vs[i]))):
                lp[uv].uv = (uu, vv)

def planar_uv_obj(o, c, half):
    """Planar XZ UVs on a finished object, centred on c, 0..1 across +-half."""
    me = o.data
    uvl = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        p = me.vertices[lp.vertex_index].co
        uvl.data[lp.index].uv = (0.5 + (p.x - c.x) / (2 * half), 0.5 + (p.z - c.z) / (2 * half))

def cyl_uv(bm, c, arc_total, rep):
    """Cylindrical UVs for loops that have none yet (tread knobs): U from angle about the axle, V from lateral y."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        us = []
        for lp in f.loops:
            p = lp.vert.co - c
            us.append(math.atan2(p.z, p.x) / TAU)
        if max(us) - min(us) > 0.5:
            us = [u + 1 if u < 0 else u for u in us]
        for lp, u in zip(f.loops, us):
            if lp[uv].uv.length_squared == 0:
                lp[uv].uv = (u * rep, 0.5 + (lp.vert.co.y - c.y) / arc_total)

# ---- tyre: Silca Protocol RCG-1 700x50, tan sidewall ---------------------------------------------------------------
TIRE_REP = 8
TIRE_HALF = [(0.3115, 0.0125), (0.3165, 0.0200), (0.3270, 0.0247), (0.3400, 0.0250), (0.3510, 0.0218),
             (0.3562, 0.0140), (0.3583, 0.0055), (0.3590, 0.0)]
TIRE_CROWN = 0.3590
TIRE_PROF = [(r, -y) for r, y in TIRE_HALF] + [(r, y) for r, y in reversed(TIRE_HALF[:-1])]
_dense = resample(catmull([Vector((r, y, 0)) for r, y in TIRE_PROF], 300), 61)
TIRE_DENSE = [(p.x, p.y) for p in _dense]
_arc = [0.0]
for (r0, y0), (r1, y1) in zip(TIRE_DENSE, TIRE_DENSE[1:]):
    _arc.append(_arc[-1] + math.hypot(r1 - r0, y1 - y0))
TIRE_ARC = _arc[-1]
TIRE_V = [a / TIRE_ARC for a in _arc]

def tire_surface(y):
    """Carcass radius and dr/dy at lateral position y (crown region, |y| < 0.0245)."""
    best = None
    for (r0, y0), (r1, y1) in zip(TIRE_DENSE, TIRE_DENSE[1:]):
        if min(y0, y1) <= y <= max(y0, y1) and (r0 + r1) / 2 > 0.33:
            t = (y - y0) / (y1 - y0) if y1 != y0 else 0
            best = (r0 + (r1 - r0) * t, (r1 - r0) / (y1 - y0) if y1 != y0 else 0)
            break
    return best

def tire(c, label):
    # split the carcass into black (bead band, shoulder and crown) and tan (sidewall) strips by radius
    TAN_LO, TAN_HI = 0.3175, 0.3400
    tread = B(f"Tire_{label}", "wheel_tread")
    wall = B(f"TireWall_{label}", "wheel_wall")
    n = len(TIRE_DENSE)
    def seg_cls(k):      # tan if the segment's mid radius lies in the sidewall band, else black
        return "w" if TAN_LO < (TIRE_DENSE[k][0] + TIRE_DENSE[k + 1][0]) / 2 < TAN_HI else "t"
    i = 0
    while i < n - 1:
        kind = seg_cls(i)
        j = i
        while j < n - 1 and seg_cls(j) == kind:
            j += 1
        lathe_uv(wall if kind == "w" else tread, TIRE_DENSE[i:j + 1], TIRE_V[i:j + 1], c, 192, TIRE_REP)
        i = j
    # inner bead seat (never seen, closes the mesh)
    r_in = 0.3090
    lathe_uv(tread, [TIRE_DENSE[-1], (r_in, TIRE_DENSE[-1][1]), (r_in, TIRE_DENSE[0][1]), TIRE_DENSE[0]],
             [1.0, 1.0, 0.0, 0.0], c, 192, TIRE_REP)
    # tread: five columns of small forward-pointing chevrons (tip toward the direction of rotation) plus ramped
    # shoulder blocks; at the top of the tyre forward is -Tn.
    def chev(a, w, t):
        return [(a, 0.0), (-a, w), (-a - t, w), (a - t, 0.0), (-a - t, -w), (-a, -w)]
    cen = chev(0.0013, 0.0020, 0.0009)
    NR = 360
    cols = (0.0, 0.0046, -0.0046, 0.0092, -0.0092)
    for i in range(NR):
        for k, yc in enumerate(cols):
            th = TAU * (i + (0.5 if k % 2 else 0.0)) / NR
            R = Vector((math.cos(th), 0, math.sin(th)))
            Tn = Vector((-math.sin(th), 0, math.cos(th)))
            r0, sl = tire_surface(yc)
            nrm = (R - Y * sl).normalized()
            lat = (Y + R * sl).normalized()
            prism(tread, cen, c + R * r0 + Y * yc, -Tn, lat, nrm, -0.0005, 0.0010)
    NS = 180
    shoulder = [(0.0030, 0.0), (-0.0020, 0.0070), (-0.0058, 0.0070), (-0.0008, 0.0), (-0.0008, -0.0006), (0.0030, -0.0006)]
    for i in range(NS):
        for sd in (-1, 1):
            th = TAU * (i + (0.5 if sd > 0 else 0.0)) / NS
            R = Vector((math.cos(th), 0, math.sin(th)))
            Tn = Vector((-math.sin(th), 0, math.cos(th)))
            y0 = sd * 0.0150
            r0, sl = tire_surface(y0)
            nrm = (R - Y * sl).normalized()
            lat = (Y + R * sl).normalized() * sd
            prism(tread, shoulder, c + R * r0 + Y * y0, -Tn, lat, nrm, -0.0005, 0.0019)
    cyl_uv(tread, c, TIRE_ARC, TIRE_REP)

# ---- rim: carbon, 30 mm deep, 25 mm wide ------------------------------------------------------------------------
RIM_DEPTH = 0.030
RIM_OUT = 0.3132          # bead hook
def rim(c, label):
    base = [(0.3125, 0.0125), (0.3132, 0.0146), (0.3115, 0.0158), (0.3000, 0.0157), (0.2900, 0.0150),
            (0.2845, 0.0128), (0.2818, 0.0085), (0.2810, 0.0030), (0.2809, 0.0)]
    k = RIM_DEPTH / (RIM_OUT - 0.2809)
    half = [(RIM_OUT - (RIM_OUT - r) * k if r < 0.3115 else r, y) for r, y in base]
    prof = [(r, -y) for r, y in half] + [(r, y) for r, y in reversed(half[:-1])]
    inner = [(0.3085, 0.0115), (0.3045, 0.0040), (0.3045, -0.0040), (0.3085, -0.0115)]
    # profile order: sweep from bead hook on -y round the spoke bed to the +y hook, then the bead seat well
    prof = prof + inner
    vs = [i / (len(prof) - 1) for i in range(len(prof))]
    lathe_uv(B(f"Rim_{label}", "wheel_rim"), prof, vs, c, 192, 4, closed=True)
    log("rim profile radii", f"hook {RIM_OUT:.4f}", f"bed {min(r for r, y in prof):.4f}", f"depth {1000 * (RIM_OUT - min(r for r, y in prof)):.1f} mm")

# ---- hubs: Chris King R45D (centre-lock disc, 12x100 front / 12x142 rear, XD driver) -------------------------------
# Slim shell narrowing from each flange to a waisted centre, thin chamfered flanges, short smooth-sided driver
# body on the rear drive (-Y) side, stepped end caps. (radius, axial) loop. Flange diameters estimated, not measured.
HUB_F = [(0.0065, -0.050), (0.0112, -0.050), (0.0112, -0.0470), (0.0138, -0.0470), (0.0138, -0.0410),
         (0.0172, -0.0372), (0.0205, -0.0338), (0.0268, -0.0316), (0.0282, -0.0310), (0.0282, -0.0290),
         (0.0268, -0.0284), (0.0200, -0.0258), (0.0156, -0.0170), (0.0138, -0.0070), (0.0132, 0.0),
         (0.0138, 0.0070), (0.0156, 0.0170), (0.0200, 0.0258), (0.0268, 0.0284), (0.0282, 0.0290),
         (0.0282, 0.0310), (0.0268, 0.0316), (0.0205, 0.0338), (0.0182, 0.0362), (0.0182, 0.0385),
         (0.0205, 0.0390), (0.0205, 0.0455), (0.0150, 0.0462), (0.0112, 0.0470), (0.0112, 0.0500),
         (0.0065, 0.0500)]
HUB_R = [(0.0065, -0.071), (0.0112, -0.071), (0.0112, -0.0675), (0.0150, -0.0675), (0.0150, -0.0655),
         (0.0166, -0.0655), (0.0166, -0.0225), (0.0200, -0.0215), (0.0268, -0.0208), (0.0280, -0.0202),
         (0.0280, -0.0178), (0.0268, -0.0172), (0.0190, -0.0152), (0.0150, -0.0070), (0.0135, 0.0100),
         (0.0152, 0.0250), (0.0200, 0.0300), (0.0268, 0.0322), (0.0280, 0.0328), (0.0280, 0.0352),
         (0.0268, 0.0358), (0.0200, 0.0375), (0.0185, 0.0385), (0.0185, 0.0470), (0.0215, 0.0475),
         (0.0215, 0.0525), (0.0150, 0.0535), (0.0112, 0.0545), (0.0112, 0.0710), (0.0065, 0.0710)]

RIM_SHIFT = RIM_OUT - RIM_DEPTH - 0.2809       # spoke bed is raised by this much versus the old 32 mm rim

def outline_plate(name, loops, c, y_mid, thick, material):
    """A flat plate from closed outlines (mm, u to the right and v up as seen from +Y): holes are the inner loops."""
    bm = bmesh.new()
    for loop in loops:
        vs = [bm.verts.new(c + Vector((-u / 1000, y_mid, v / 1000))) for u, v in loop]      # seen from +Y, right is -X
        for i in range(len(vs)):
            bm.edges.new((vs[i], vs[(i + 1) % len(vs)]))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:], normal=(0, 1, 0))
    o = obj_from_bm(name, bm, material)
    sol = o.modifiers.new("Solid", "SOLIDIFY")
    sol.thickness = thick; sol.offset = 0.0
    apply_mods(o)
    return o

def rotor(c, label, rotor_y, diameter):
    """SRAM HS2 centre-lock rotor, 160 or 180 mm. The steel (track with its stepped outer edge and slots, the six
    curved arms, the hex ring) and the recessed painted fins are the outlines traced from SRAM's head-on product
    photos by blender/tools/trace_rotor.py (blender/parts/hs2_<size>.json, mm). Rivets, the black alloy carrier
    and the lockring are modelled on top."""
    import json
    ex_, ez_ = Vector((1, 0, 0)), Vector((0, 0, 1))
    data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts", f"hs2_{round(diameter * 1000)}.json")))
    radii = [math.hypot(u, v) for u, v in max(data["steel"], key=len)]
    Ro = max(max(math.hypot(u, v) for u, v in l) for l in data["steel"]) / 1000
    log("rotor", label, "outer", round(Ro, 4), "steel loops", len(data["steel"]), "fin loops", len(data["paint"]))
    def img2xz(u_, v_):             # SRAM's photo is mirrored relative to our +Y-side view
        return (-u_, v_)
    def pol(r, deg):
        return Vector((r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))))
    band = outline_plate(f"RotorBand_{label}", data["steel"], c, rotor_y, 0.0020, "wheel_rotor_band")
    planar_uv_obj(band, c, Ro + 0.002)
    BIKE.append(band)
    # recessed fins in thermal paint: 1.6 mm thick, so the 2.0 mm steel stands proud on both faces
    BIKE.append(outline_plate(f"RotorArms_{label}", data["paint"], c, rotor_y, 0.0016, "wheel_rotor_arm"))
    hexa = [90 + 60 * k for k in range(6)]
    rv = B("BrakeSteel", "brake_steel")
    for a in hexa:
        px, pz = img2xz(*pol(0.0304, a))
        cyl(rv, c + Vector((px, rotor_y - 0.0024, pz)), c + Vector((px, rotor_y + 0.0016, pz)), 0.0031, seg=16)
    # black alloy carrier inside the steel ring, then the lockring (35 mm across, 25 mm bore)
    annulus(B(f"RotorCarrier_{label}", "brake_rotor_carrier"), [img2xz(*pol(0.0275, a)) for a in hexa], circle2d(0.0170, 64),
            c, ex_, ez_, Y, rotor_y - 0.0024, rotor_y + 0.0006)
    lathe(B(f"Lockring_{label}", "brake_lockring"),
          [(0.0126, 0.0), (0.0186, 0.0), (0.0186, 0.0012), (0.0175, 0.0016), (0.0175, 0.0034), (0.0166, 0.0042), (0.0138, 0.0042),
           (0.0132, 0.0034), (0.0126, 0.0034)], c + Y * (rotor_y + 0.0006), Y, 64)

def wheel(c, label, hub, flanges, rotor_y, axle_half):
    tire(c, label)
    rim(c, label)
    lathe(B(f"Hub_{label}", "wheel_hub"), hub, c, Y, 96)
    for s in (-1, 1):     # stepped machined end caps in the hub colour
        e = hub[0][1] if s < 0 else hub[-1][1]
        cap = [(0.0065, 0.0), (0.0124, 0.0), (0.0124, 0.0025 * s), (0.0106, 0.0025 * s), (0.0106, 0.0042 * s),
               (0.0065, 0.0042 * s)]
        lathe(B("HubCaps", "wheel_hub"), cap, c + Y * e, Y, 48)
    lathe(B("Axles", "wheel_axle"), [(0.0040, -axle_half), (0.0060, -axle_half), (0.0060, axle_half), (0.0040, axle_half)], c, Y, 32)   # hollow thru-axle
    for s in (-1, 1):
        lathe(B("Axles", "wheel_axle"), [(0.0040, 0.0), (0.0086, 0.0), (0.0086, 0.006), (0.0040, 0.006)],
              c + Y * (s * axle_half - (0.006 if s > 0 else 0)), Y, 32)
    sp = B(f"Spokes_{label}", "wheel_spoke")
    nip = B(f"Nipples_{label}", "wheel_nipple")
    holes = B(f"HubHoles_{label}", "wheel_hole")
    r_end = 0.2800 + RIM_SHIFT
    for side, fy in ((1, flanges[1]), (-1, flanges[0])):
        for k in range(12):
            th_h = math.radians(k * 30 + (0 if side > 0 else 15))
            th_r = th_h + math.radians(60 if k % 2 == 0 else -60)
            ph = c + Vector((0.0262 * math.cos(th_h), fy, 0.0262 * math.sin(th_h)))
            pr = c + Vector((r_end * math.cos(th_r), side * 0.0022, r_end * math.sin(th_r)))
            d = (pr - ph).normalized()
            cyl(sp, ph - d * 0.002, pr - d * 0.010, 0.0009, seg=8)
            cyl(sp, ph - d * 0.0035, ph - d * 0.0015, 0.0022, seg=10)
            cyl(nip, pr - d * 0.013, pr + d * 0.001, 0.0016, seg=10)
            cyl(holes, ph - Y * 0.0012, ph + Y * 0.0012, 0.0024, seg=12)    # chamfered spoke hole in the flange
    rotor(c, label, rotor_y, ROTOR_D[label])
    # valve with red cap, at the bottom like the photo (moved out by the rim-depth change)
    a = math.radians(-90 + 7.5)
    R = Vector((math.cos(a), 0, math.sin(a)))
    s_ = RIM_SHIFT
    cyl(B("Valves", "wheel_valve"), c + R * (0.281 + s_), c + R * (0.262 + s_), 0.0032, seg=16)
    cyl(B("Valves", "wheel_valve"), c + R * (0.2812 + s_), c + R * (0.2775 + s_), 0.0060, seg=6)     # hex lock nut
    cyl(B("ValveCaps", "wheel_valve_cap"), c + R * (0.262 + s_), c + R * (0.250 + s_), 0.0042, seg=16)

wheel(FRONT, "Front", HUB_F, (-0.030, 0.030), 0.0442, 0.0625)
wheel(REAR, "Rear", HUB_R, (-0.019, 0.034), 0.0512, 0.080)

TMP_ME = bpy.data.meshes.new("_tmp")
def bprism(bm, outline, y0, y1, bevel=0.0015, segs=2):
    """Extrude an XZ outline along Y between y0 and y1 and round its cap edges."""
    t = bmesh.new()
    bot = [t.verts.new((x, y0, z)) for x, z in outline]
    top = [t.verts.new((x, y1, z)) for x, z in outline]
    t.faces.new(bot); t.faces.new(list(reversed(top)))
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        t.faces.new((bot[j], bot[i], top[i], top[j]))
    bmesh.ops.recalc_face_normals(t, faces=t.faces[:])
    cap = [e for e in t.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-7]
    bmesh.ops.bevel(t, geom=cap, offset=bevel, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
    t.to_mesh(TMP_ME); t.free(); bm.from_mesh(TMP_ME)

# SRAM Rival eTap AXS D1 flat-mount caliper. Side silhouette in the mount frame (mm): u along the mount face towards
# the hose, v away from it. Read row by row off the alpha channel of SRAM's side photo
# (reference/stigmata/caliper/rival-d1-shortbracketsides.png, 0.092 mm/px, taking the bracket as 8.5 mm thick):
# two mount feet with a notch between them, the sloped deck over the rotor that carries the pad pin, and the lower,
# narrower nose at the far end with the bleed port. Depths across the rotor are estimated from the 3/4 photo.
CAL_MAIN = [(35.0, 0.0), (34.5, 3.0), (29.6, 15.7), (25.0, 21.3), (20.5, 32.8), (15.8, 35.4), (11.2, 41.1), (8.8, 43.5),
            (-11.8, 43.5), (-16.4, 22.0), (-16.8, 15.4), (-21.0, 11.5), (-25.5, 0.2), (-14.5, 0.0), (-13.5, 3.6), (-11.8, 4.1),
            (-7.2, 5.0), (-2.5, 3.8), (2.0, 2.4), (6.6, 1.0), (9.5, 0.0)]
CAL_NOSE = [(8.8, 40.0), (7.4, 46.0), (5.5, 54.0), (2.5, 57.2), (-4.0, 57.3), (-8.5, 55.5), (-10.5, 50.0), (-11.8, 40.0)]   # rounded wedge (Kevan's photos)
CAL_PIN = (16.8, 30.8)        # pad retention pin, just outside the rotor's edge
def loft_outline(bm, pts, layers, to_world):
    """Closed solid from an outline stacked through (w, scale) layers; the outline shrinks about its centroid, which
    crowns the faces like a casting."""
    cu = sum(p[0] for p in pts) / len(pts); cv = sum(p[1] for p in pts) / len(pts)
    rings = [[bm.verts.new(to_world(cu + (u - cu) * sc, cv + (v - cv) * sc, w)) for u, v in pts] for w, sc in layers]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(len(pts)):
            k2 = (k + 1) % len(pts)
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])

def caliper(c, rotor_y, label, pad_ang, u_ang, bracket=False, platform=False):
    """One sculpted black body (voxel-fused and smoothed, then cut for the rotor slot and the pad window), pads, pad
    spring, retention pin, bleed port, banjo and hose. Returns the hose start and its direction. bracket=True adds
    SRAM's long front bracket between the caliper and the fork."""
    o, U, Vn, pc = cal_frame(c, label, pad_ang, u_ang)
    Rad = Vector((math.cos(pad_ang), 0, math.sin(pad_ang)))
    Tg = Vector((-math.sin(pad_ang), 0, math.cos(pad_ang)))
    rotor_r = ROTOR_D[label] / 2 + 0.0003
    def P(u, v, w=0.0):                     # mount-frame mm -> world; w is across the rotor, outboard positive
        return o + U * (u / 1000) + Vn * (v / 1000) + Y * (rotor_y + w / 1000)
    def Pw(u, v, w):                        # the body's depth is not uniform: it narrows to the deck that carries the pad
        d = (u - 4.7) * 0.81 + (v - 20.0) * 0.59      # pin (distance outward from the pads), and to two outboard feet at the mount face
        f = 1.0 - 0.42 * smooth(0, 1, (d - 2.0) / 14.0)
        foot = smooth(0, 1, (7.0 - v) / 7.0)
        return P(u, v, 2.0 + 8.0 * foot + (w - 2.0) * f * (1.0 - 0.45 * foot))
    body = bmesh.new()
    # 33 mm across the rotor at the pistons (measured on Kevan's scan of his own caliper), slimmer toward deck and nose
    loft_outline(body, CAL_MAIN, [(-15.0, 0.74), (-14.0, 0.88), (-12.0, 0.97), (-9.5, 1.0), (10.0, 1.0), (13.0, 0.97), (15.5, 0.90),
                                  (17.2, 0.80), (18.0, 0.66)], Pw)
    for ub in (22.0, -20.0):                # the two rounded bolt bosses that stand on the bracket, outboard of the rotor
        cyl(body, P(ub, 0.0, 10.0), P(ub, 10.5, 10.0), 0.0066, 0.0058, seg=28)
    # the raised, flat outboard panel with its diagonal upper edge (where SRAM prints the name)
    loft_outline(body, [(27.0, 7.0), (22.0, 24.0), (12.0, 36.0), (-9.0, 38.0), (-13.0, 20.0), (-14.0, 8.0), (8.0, 5.0)],
                 [(13.0, 1.0), (18.6, 0.95), (19.6, 0.84)], Pw)
    loft_outline(body, CAL_NOSE, [(-8.0, 0.45), (-7.2, 0.75), (-5.5, 0.93), (-3.0, 1.0), (5.0, 1.0), (7.5, 0.93), (9.2, 0.75), (10.0, 0.45)], P)
    cyl(body, pc + Y * (rotor_y - 0.0165), pc + Y * (rotor_y - 0.0120), 0.0105, 0.0122, seg=40)          # piston bore boss, inboard
    cyl(body, P(*CAL_PIN, -9.5), P(*CAL_PIN, 13.5), 0.0058, seg=24)                                      # pin lugs standing proud of the deck
    cyl(body, P(-8.0, 55.0, 3.0), P(-8.0, 61.0, 3.0), 0.0040, 0.0036, seg=24)                            # bleed port cap
    hd = U                                  # the hose leaves straight along the mount face
    b0 = P(32.0, 6.0, 8.0)
    cyl(body, b0 - hd * 0.006, b0 + hd * 0.004, 0.0062, 0.0052, seg=24)                                  # banjo boss
    bo = obj_from_bm(f"Caliper_{label}", body, "brake_caliper")
    remesh(bo, 0.0006, smooth_iter=3, factor=0.5)
    cut = bmesh.new()
    cyl(cut, c + Y * (rotor_y - 0.0024), c + Y * (rotor_y + 0.0024), rotor_r + 0.0020, seg=128)          # rotor slot
    prism(cut, [(-0.0140, -0.0095), (0.0140, -0.0095), (0.0140, 0.040), (-0.0140, 0.040)], pc, Tg, Rad, Y,
          rotor_y - 0.0063, rotor_y + 0.0063)                                                            # pad pocket, open on top
    boolean_cut(bo, cut)
    dec = bo.modifiers.new("Dec", "DECIMATE"); dec.ratio = 0.22
    apply_mods(bo)
    BIKE.append(bo)
    # pads: steel backing plate with the pin tab, friction block 0.3 mm off the rotor
    plates, blocks, steel = B("BrakePadPlates", "brake_pad_plate"), B("BrakePads", "brake_pad"), B("BrakeSteel", "brake_steel")
    tab = [(-0.0130, -0.0080), (0.0130, -0.0080), (0.0130, 0.0085), (0.0055, 0.0085), (0.0055, 0.0138), (-0.0055, 0.0138),
           (-0.0055, 0.0085), (-0.0130, 0.0085)]
    blk = [(-0.0122, -0.0075), (0.0122, -0.0075), (0.0122, 0.0075), (-0.0122, 0.0075)]
    for s in (-1, 1):
        y0, y1, y2 = rotor_y + s * 0.0013, rotor_y + s * 0.0043, rotor_y + s * 0.0061
        prism(blocks, blk, pc, Tg, Rad, Y, min(y0, y1), max(y0, y1))
        prism(plates, tab, pc, Tg, Rad, Y, min(y1, y2), max(y1, y2))
    prism(steel, [(-0.0100, 0.0102), (0.0100, 0.0102), (0.0100, 0.0108), (-0.0100, 0.0108)], pc, Tg, Rad, Y,
          rotor_y - 0.0060, rotor_y + 0.0060)                                                            # pad spring
    cyl(steel, P(*CAL_PIN, -10.5), P(*CAL_PIN, 13.5), 0.0016, seg=12)                                    # pad retention pin
    cap_screw(steel, P(*CAL_PIN, 13.5), Y, r=0.0034, h=0.0026, flat=0.0015, depth=0.0018, socket="torx")   # its silver Torx head, outboard
    for ub, vb in ((22.0, 15.0), (-5.0, 38.0)):          # two silver Torx body bolts on the inboard face (Kevan's photo)
        cap_screw(steel, Pw(ub, vb, -14.6), -Y, r=0.0036, h=0.0024, flat=0.0016, depth=0.0016, socket="torx")
    cyl(steel, P(-8.0, 61.0, 3.0), P(-8.0, 62.2, 3.0), 0.0022, seg=6)                                    # bleed screw
    cyl(steel, b0 + hd * 0.004, b0 + hd * 0.013, 0.0040, seg=6)                                          # hose nut
    cyl(B("Hoses", "gloss_black"), b0 + hd * 0.013, b0 + hd * 0.020, 0.0036, 0.0030, seg=20)
    if bracket:                             # SRAM's long front bracket: bolted to the caliper feet, and to the fork at both ends
        # thin flat bracket, as on Kevan's fork: two silver button-head Torx bolts through it into the leg, 70 mm apart
        rbox(B("BrakeAdapter", "brake_adapter"), P(2.0, -2.5, 10), (0.090, 0.016, 0.0050), (U, Y, Vn), bevel=0.0018)
        for k in (-1, 1):
            cap_screw(steel, P(2.0 + 35 * k, -0.2, 10), Vn, r=0.0048, h=0.0026, flat=0.0017, depth=0.0016, socket="torx")
    if platform:                            # rear: frame's flat-mount boss on the chainstay, bolts up through it from below
        rbox(B("BrakeMountRear", "paint"), P(0.0, -3.4, 15.0), (0.050, 0.026, 0.0068), (U, Y, Vn), bevel=0.002)
        for k in (-1, 1):
            cap_screw(B("BoltsBlack", "bolt_black"), P(17 * k, -6.8, 11), -Vn, r=0.0040, h=0.0032, flat=0.0017, socket="torx")
    return b0 + hd * 0.020, hd

cf, cf_h = caliper(FRONT, 0.0442, "Front", CAL_F_ANG, CAL_F_U, bracket=True)
# rear: the caliper stands on top of the left chainstay just ahead of the axle, inside the rear triangle, hose end forward
_c0 = Vector((REAR.x + 0.024, 0, REAR.z - 0.005))                       # chainstay centreline at the dropout
_sd = (Vector((CS_CTRL[-2][0], 0, CS_CTRL[-2][1])) - _c0).normalized()   # along the stay, forward
CAL_R_U = math.atan2(_sd.z, _sd.x)
_nr = (_c0 - REAR).dot(Vector((-_sd.z, 0, _sd.x))) + 0.0125 + 0.020     # stay top (half-height 12.5 mm) plus 20 mm to the pads
_rp = ROTOR_D["Rear"] / 2 + 0.0003 - 0.0085
cr, cr_h = caliper(REAR, 0.0512, "Rear", CAL_R_U + math.atan2(_nr, math.sqrt(_rp ** 2 - _nr ** 2)), CAL_R_U, platform=True)

# ============================================================ drivetrain (Force XPLR 42t / 170 mm, X0 T-Type 10-52, X0 T-Type derailleur)
log("drivetrain")
EX, EZ = Vector((1, 0, 0)), Vector((0, 0, 1))
COGS = [52, 44, 38, 32, 28, 24, 21, 18, 16, 14, 12, 10]
# X0 T-Type XS-1295 (photos: reference/stigmata/cassette/, bike-components.de, checked 2026-11-09): steel X-Dome
# cogs on a red alloy spider and an aluminium 52 t. The big cogs are open lattices of rounded cells (two rows on
# the 52 t), the small ones solid; the large cogs are near-black, the small ones gunmetal.
def round_poly(pts, it=6):
    """Round a closed polygon's corners by repeated neighbour averaging."""
    for _ in range(it):
        n = len(pts)
        pts = [((pts[i - 1][0] + 2 * pts[i][0] + pts[(i + 1) % n][0]) / 4,
                (pts[i - 1][1] + 2 * pts[i][1] + pts[(i + 1) % n][1]) / 4) for i in range(n)]
    return pts

def cell(c, ra, rb, a_a, a_b, step=0.0006):
    """Rounded annular-sector window between radii ra..rb and angles a_a..a_b, as an absolute XZ outline."""
    na = max(3, int((a_b - a_a) * rb / step))
    nr = max(2, int((rb - ra) / step))
    pts = [(ra, a_a + (a_b - a_a) * j / na) for j in range(na)] + [(ra + (rb - ra) * j / nr, a_b) for j in range(nr)] + \
          [(rb, a_b - (a_b - a_a) * j / na) for j in range(na)] + [(rb - (rb - ra) * j / nr, a_a) for j in range(nr)]
    pts = round_poly([(r * math.cos(a), r * math.sin(a)) for r, a in pts], 10)
    return [(c.x + x, c.z + z) for x, z in pts]

cas_small, cas_big, cells = bmesh.new(), bmesh.new(), bmesh.new()
spc = B("CassetteSpacers", "red")
for i, N in enumerate(COGS):
    rp = pitch_r(N)
    y = -0.0215 - i * 0.00385
    nxt = pitch_r(COGS[i + 1]) if i < 11 else 0.0
    r_in = max(0.0175, nxt - 0.0180) if N >= 28 else (rp - 0.009 if N >= 21 else 0.0175)
    prof = sprocket2d(N, ha=0.0022 if N <= 16 else 0.0025, s=6)
    annulus(cas_big if N >= 28 else cas_small, prof, under(prof, r_in), REAR, EX, EZ, Y,
            y - 0.0008, y + 0.0008)
    if 0 < i < 11:      # red alloy spacer ring between cogs, as seen through the open cassette
        lathe(spc, [(0.0255, y + 0.0009), (0.0285, y + 0.0009), (0.0285, y + 0.0029), (0.0255, y + 0.0029)], REAR, Y, 48)
    r0, r1 = r_in + 0.0032, rp - 0.0066
    if N >= 28 and r1 - r0 > 0.006:
        rows = max(1, round((r1 - r0) / 0.0125))
        h = (r1 - r0) / rows
        for row in range(rows):
            ra, rb = r0 + row * h + 0.0015, r0 + (row + 1) * h - 0.0015
            k = max(9, int(TAU * (ra + rb) / 2 / 0.0165))
            gap = 0.0019 / ((ra + rb) / 2)
            for c_ in range(k):
                a0 = TAU * (c_ + 0.5 * (row % 2) + 0.23 * i) / k
                bprism(cells, cell(REAR, ra, rb, a0 + gap, a0 + TAU / k - gap), y - 0.0016, y + 0.0016, bevel=0.0002, segs=1)
        if i < 4:   # red alloy pins tying each big cog to the next one in
            for k2 in range(6):
                a_ = TAU * k2 / 6 + 0.4 * i
                q = REAR + Y * y + Vector((math.cos(a_), 0, math.sin(a_))) * (r_in + 0.0018)
                cyl(spc, q + Y * 0.0008, q - Y * 0.0031, 0.0016, seg=12)
o_big = obj_from_bm("CassetteLarge", cas_big, "cog_dark")
boolean_cut(o_big, cells)
BIKE.append(o_big)
BIKE.append(obj_from_bm("Cassette", cas_small, "cog_steel"))
lathe(B("CassetteCarrier", "anod_black"),
      [(0.0175, -0.064), (0.0175, -0.0205), (0.032, -0.0205), (0.032, -0.058), (0.0230, -0.064)], REAR, Y, 96)
lathe(B("CassetteCarrier", "anod_black"), [(0.0062, -0.0675), (0.0185, -0.0675), (0.0185, -0.0625), (0.0062, -0.0625)], REAR, Y, 48)

RING_N = 42
ring_rp = pitch_r(RING_N)
# X-SYNC narrow-wide teeth: the whole ring at narrow-tooth thickness (1.9 mm), every other tooth thickened to
# 3.0 mm to fill the outer-link gap, and a 4 mm root band (spec section D2)
ring_prof = sprocket2d(RING_N, ha=0.0026, wt=0.0014, s=8)
annulus(B("Chainring", "anod_black"), ring_prof, under(ring_prof, ring_rp - 0.017), BB, EX, EZ, Y,
        CHAIN_Y - 0.00095, CHAIN_Y + 0.00095)
annulus(B("Chainring", "anod_black"), circle2d(ring_rp - 0.0050, 168), circle2d(ring_rp - 0.017, 168), BB, EX, EZ, Y,
        CHAIN_Y - 0.0020, CHAIN_Y + 0.0020)
per_t = len(ring_prof) // RING_N
for i in range(0, RING_N, 2):
    j0 = i * per_t + per_t // 2 - 2           # from mid-seat before the tooth to mid-seat after it
    tooth = [ring_prof[(j0 + k) % len(ring_prof)] for k in range(per_t + 4)]
    tooth = tooth + list(reversed(under(tooth, ring_rp - 0.0055)))
    prism(B("Chainring", "anod_black"), tooth, BB, EX, EZ, Y, CHAIN_Y - 0.0015, CHAIN_Y + 0.0015)
# Direct-mount spider of the Rival XPLR ring, from SRAM's drive-side photo: four broad arms in an X about the crank
# arm, each tapering out to the tooth band with a slot along it, on a round hub. Proportions by eye from the photo.
sp_b = bmesh.new()
sp_cut = bmesh.new()
for i in range(4):
    a0 = math.radians(-8 + 45) + TAU * i / 4
    e_r, e_t = Vector((math.cos(a0), 0, math.sin(a0))), Vector((-math.sin(a0), 0, math.cos(a0)))
    prism(sp_b, [(0.012, -0.0150), (ring_rp - 0.012, -0.0100), (ring_rp - 0.012, 0.0100), (0.012, 0.0150)], BB, e_r, e_t, Y,
          CHAIN_Y - 0.0050, CHAIN_Y - 0.0006)
    prism(sp_cut, capsule2d(0.0030, 0.0030, 0.021, x0=ring_rp - 0.041), BB, e_r, e_t, Y, CHAIN_Y - 0.01, CHAIN_Y + 0.01)
cyl(sp_b, BB + Y * (CHAIN_Y - 0.0075), BB + Y * (CHAIN_Y - 0.0006), 0.0270, seg=64)
sp_o = obj_from_bm("ChainringArms", sp_b, "anod_black")
boolean_cut(sp_o, sp_cut)
BIKE.append(sp_o)

CRANK = 0.170
# SRAM Rival XPLR (FC-RIV-1W-E1) arms, from SRAM's drive-side photo (reference/stigmata/crank, 0.30 mm/px): a flat black
# alloy arm 39 mm across at the spindle tapering to 25 mm at the pedal eye, chamfered edges, a 44 x 14 mm window
# through it next to the spindle, an open 9/16" pedal eye, and a silver self-extracting bolt cap with an 8 mm hex.
# Thickness (13.5 mm) is an estimate from the 3/4 photo.
cr_b = B("Cranks", "crank_black")
for s, ang in ((-1, math.radians(-8)), (1, math.radians(172))):
    d = Vector((math.cos(ang), 0, math.sin(ang)))
    org = Y * (s * 0.0625)
    end = d * CRANK + Y * (s * 0.0745)
    a_x = (end - org).normalized()
    a_len = (end - org).length
    a_y = Vector((-d.z, 0, d.x))
    a_z = a_x.cross(a_y).normalized()
    if a_z.y * s < 0:
        a_z = -a_z                                   # outboard
    arm = bmesh.new()
    rings = [[arm.verts.new(org + a_x * u + a_y * v + a_z * w) for u, v in capsule2d(0.0195 - ins, 0.0125 - ins, a_len)]
             for w, ins in ((-0.0068, 0.0030), (-0.0048, 0.0), (0.0046, 0.0), (0.0067, 0.0028))]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(len(r0)):
            k2 = (k + 1) % len(r0)
            arm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    arm.faces.new(list(reversed(rings[0]))); arm.faces.new(rings[-1])
    cut = bmesh.new()
    # window by the spindle: round toward the spindle, drawn out to a blunt point toward the pedal, with a shallow
    # recess round it on the outer face
    win = [(0.0425 + 0.0088 * math.cos(math.pi / 2 + math.pi * k / 16), 0.0088 * math.sin(math.pi / 2 + math.pi * k / 16)) for k in range(17)]
    win += [(0.0640, -0.0088), (0.0760, -0.0030), (0.0780, 0.0), (0.0760, 0.0030), (0.0640, 0.0088)]
    prism(cut, win, org, a_x, a_y, a_z, -0.02, 0.02)
    prism(cut, [(0.0425 + (u - 0.0425) * 1.16 + 0.0012, v * 1.22) for u, v in win], org, a_x, a_y, a_z, 0.0052, 0.02)
    cyl(cut, end - a_z * 0.02, end + a_z * 0.02, 0.0071, seg=32)                                  # pedal eye
    ao = obj_from_bm("_arm", arm, None)
    boolean_cut(ao, cut)
    cr_b.from_mesh(ao.data)
    bpy.data.objects.remove(ao)
    lathe(cr_b, [(0.0100, 0.0), (0.0150, 0.0), (0.0142, 0.0016), (0.0100, 0.0016)], org + a_z * 0.0066, a_z, 48)   # raised boss round the bolt
    cap_screw(B("Bolts", "alloy"), org + a_z * 0.0066, a_z, r=0.0112, h=0.0034, flat=0.0040, depth=0.0030, m=36)
cyl(B("Axles", "anod_black"), Y * -0.062, Y * 0.062, 0.0145, seg=32)

# T-Type: full-mount on the axle, upper pulley ahead of and well below the axle (measured off the photo)
cog_i = 7
cog_rp = pitch_r(COGS[cog_i])
up_rp, low_rp = pitch_r(12), pitch_r(14)
# Measured on Kevan's photogrammetry scan of his own derailleur (aligned on the axle bolt and dropout, 2026-11-09).
U = (REAR.x - 0.0697, REAR.z - 0.1347)     # upper pulley
L = (REAR.x - 0.0251, REAR.z - 0.2136)     # lower pulley
PIV = (REAR.x - 0.0280, REAR.z - 0.1170)   # cage pivot: the round end of the knuckle, with the red bolt beside it
circles = [((REAR.x, REAR.z), cog_rp), (U, -up_rp), (L, low_rp), ((0.0, 0.0), ring_rp)]

def tangent(cA, rA, cB, rB):
    dx, dz = cB[0] - cA[0], cB[1] - cA[1]
    m = math.hypot(dx, dz)
    phi = math.atan2(dz, dx) - math.asin((rB - rA) / m)
    n = (math.sin(phi), -math.cos(phi))
    return (cA[0] + rA * n[0], cA[1] + rA * n[1]), (cB[0] + rB * n[0], cB[1] + rB * n[1])

ins, outs = [None] * 4, [None] * 4
for i in range(4):
    (cA, rA), (cB, rB) = circles[i], circles[(i + 1) % 4]
    outs[i], ins[(i + 1) % 4] = tangent(cA, rA, cB, rB)
poly = []
for i in range(4):
    (c, r) = circles[i]
    a_in = math.atan2(ins[i][1] - c[1], ins[i][0] - c[0])
    a_out = math.atan2(outs[i][1] - c[1], outs[i][0] - c[0])
    da = (a_out - a_in) % TAU if r > 0 else -((a_in - a_out) % TAU)
    steps = max(4, int(abs(da) / 0.02))
    for k in range(steps + 1):
        a = a_in + da * k / steps
        poly.append(Vector((c[0] + abs(r) * math.cos(a), CHAIN_Y, c[1] + abs(r) * math.sin(a))))
    nxt, o = ins[(i + 1) % 4], outs[i]
    for k in range(1, 40):
        poly.append(Vector((o[0], CHAIN_Y, o[1])).lerp(Vector((nxt[0], CHAIN_Y, nxt[1])), k / 40))
poly.append(poly[0])
cum = [0.0]
for i in range(1, len(poly)):
    cum.append(cum[-1] + (poly[i] - poly[i - 1]).length)
NL = int(round(cum[-1] / 0.0127))
NL -= NL % 2
pitch = cum[-1] / NL
links, j = [], 0
for k in range(NL):
    target = k * pitch
    while cum[j + 1] < target:
        j += 1
    t = (target - cum[j]) / max(cum[j + 1] - cum[j], 1e-9)
    links.append(poly[j].lerp(poly[j + 1], t))
plates = B("ChainPlates", "chain")
rollers = B("ChainRollers", "chain")
def hourglass(Lh, r, waist, m=10, k=12):
    """Chain side plate: round ends on each pin, pinched waist between them."""
    out = []
    for i in range(m + 1):                      # left end, top -> bottom
        a = math.pi / 2 + math.pi * i / m
        out.append((r * math.cos(a), r * math.sin(a)))
    for i in range(1, k):                       # bottom edge
        x = Lh * i / k
        out.append((x, -(r - (r - waist) * math.sin(math.pi * x / Lh) ** 2)))
    for i in range(m + 1):                      # right end, bottom -> top
        a = -math.pi / 2 + math.pi * i / m
        out.append((Lh + r * math.cos(a), r * math.sin(a)))
    for i in range(k - 1, 0, -1):               # top edge
        x = Lh * i / k
        out.append((x, r - (r - waist) * math.sin(math.pi * x / Lh) ** 2))
    return out
def stadium(Lh, r, m=10):
    out = []
    for i in range(m + 1):
        a = -math.pi / 2 + math.pi * i / m
        out.append((Lh + r * math.cos(a), r * math.sin(a)))
    for i in range(m + 1):
        a = math.pi / 2 + math.pi * i / m
        out.append((r * math.cos(a), r * math.sin(a)))
    return out
for k in range(NL):
    p0, p1 = links[k], links[(k + 1) % NL]
    ex = (p1 - p0).normalized()
    ey = Y.cross(ex).normalized()
    inner = k % 2 == 0
    # 12-speed chain: 1/2" pitch, 7.65 mm rollers, 2.18 mm between the inner plates, 5.25 mm over the outer plates,
    # plates about 0.75 mm thick and 8.3 / 7.6 mm tall (bikegremlin's chain standards table; SRAM lists 5.25 mm)
    r = 0.00415 if inner else 0.0038
    lo, hi = (0.00109, 0.00185) if inner else (0.00187, 0.002625)
    out2 = hourglass((p1 - p0).length, r, 0.0030 if inner else 0.0028)
    for s in (-1, 1):
        z0, z1 = (lo, hi) if s > 0 else (-hi, -lo)
        prism(plates, out2, p0, ex, ey, Y, z0, z1)
    cyl(rollers, p0 + Y * -0.00109, p0 + Y * 0.00109, 0.003825, seg=14)
    cyl(rollers, p0 + Y * -0.00275, p0 + Y * 0.00275, 0.0018, seg=10)
log("chain links", NL)

# X0 T-Type, from the Santa Cruz side photo plus SRAM's manual CAD views: a tall hanger arm hugging the
# axle with the silver X0 plate on its outer face, the motor body behind it with the battery slotted into
# its back, an angular outer link down to a rounded knuckle, and one cage plate spanning both pulleys
# that pivots on the red bolt next to the upper pulley.
def bannulus(bm, outer, c, r_in, y0, y1, m=64, bevel=0.0008):
    """Plate with a round window: outer convex outline resampled by angle around c."""
    dense = []
    for i in range(len(outer)):
        a, b = outer[i], outer[(i + 1) % len(outer)]
        dense += [(a[0] + (b[0] - a[0]) * k / 20, a[1] + (b[1] - a[1]) * k / 20) for k in range(20)]
    ang = [math.atan2(z - c[1], x - c[0]) for x, z in dense]
    out = []
    for k in range(m):
        th = TAU * k / m
        i = min(range(len(dense)), key=lambda i: abs((ang[i] - th + math.pi) % TAU - math.pi))
        out.append(dense[i])
    t = bmesh.new()
    annulus(t, out, circle2d(r_in, m, c), Vector((0, 0, 0)), EX, EZ, Y, y0, y1)
    bmesh.ops.recalc_face_normals(t, faces=t.faces[:])
    cap = [e for e in t.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-7]
    bmesh.ops.bevel(t, geom=cap, offset=bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    t.to_mesh(TMP_ME); t.free(); bm.from_mesh(TMP_ME)

def RA(dx, dz):
    return (REAR.x + dx, REAR.z + dz)
def ring_pts(c, r, m=40):
    return circle2d(r, m, c)
def seg_outline(a, b, w0, w1=None, m=12):
    w1 = w0 if w1 is None else w1
    return hull2d(ring_pts(a, w0 / 2, m) + ring_pts(b, w1 / 2, m))

# ---------------------------------------------------------------- X0 T-Type, sculpted
# Side outlines are traced on a 3x gridded crop of the 3000 px Santa Cruz side photo (crop origin 640,1380,
# axle at 734,1409, 0.728 mm/px); depths and surface forms come from SRAM's product shot, manual CAD views
# and the review photos from behind. Every body part is a solid: back face, tapered outer face, machined
# chamfer, flat rim, recessed and slightly crowned centre panel, all edges softened. Parts are separate
# objects with origins on their real pivots so the site can animate a shift:
#   RD_Hanger (fixed) / RD_OuterLink, RD_InnerLink (swing about local Y at their upper pins) /
#   RD_Knuckle (moves with the links) > RD_Cage (rotates about local Y at the red pivot) > RD_Pulley_*.
def D(dx, dy):
    ix, iy = 640 + dx / 3, 1380 + dy / 3
    return (REAR.x + (ix - 734) * 0.000728, REAR.z - (iy - 1409) * 0.000728)
def DP(pts):
    return [D(x, y) for x, y in pts]

RD_MATS = ["rd_black", "anod_black", "chrome", "red", "brass", "gunmetal"]
MI = {m: i for i, m in enumerate(RD_MATS)}

def ccw(pts):
    a_ = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a_ > 0 else list(reversed(pts))

def offset_poly(pts, d):
    """Miter offset of a CCW polygon; d > 0 shrinks it."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        e1, e2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
        bis = (n1 + n2)
        bis = bis.normalized() if bis.length > 1e-6 else n1
        m = d / max(0.35, bis.dot(n1))
        q = p1 + bis * m
        out.append((q.x, q.y))
    return out

def chaikin(pts, it=2):
    for _ in range(it):
        out = []
        for i in range(len(pts)):
            a_, b_ = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
            out += [tuple(a_.lerp(b_, 0.25)), tuple(a_.lerp(b_, 0.75))]
        pts = out
    return pts

def star_resample(poly, c, m):
    """Sample a star-shaped outline at m angles around c (so two outlines can be bridged quad to quad)."""
    dense = resample_poly(poly, 0.0003)
    ang = [math.atan2(z - c[1], x - c[0]) for x, z in dense]
    out = []
    for k in range(m):
        th = -math.pi + TAU * k / m
        i = min(range(len(dense)), key=lambda i: abs((ang[i] - th + math.pi) % TAU - math.pi))
        out.append(dense[i])
    return out

def frame_ring(bm, outer, inner, y0, y1, m=96, soft=0.0003):
    """Solid border between two outlines (outer silhouette, inner window), extruded y0..y1, edges softened."""
    c = (sum(x for x, _ in inner) / len(inner), sum(z for _, z in inner) / len(inner))
    o_, i_ = star_resample(outer, c, m), star_resample(inner, c, m)
    t = bmesh.new()
    annulus(t, o_, i_, Vector((0, 0, 0)), EX, EZ, Y, y0, y1)
    bmesh.ops.remove_doubles(t, verts=t.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(t, faces=t.faces[:])
    bmesh.ops.bevel(t, geom=[e for e in t.edges if e.calc_face_angle(0) > math.radians(30)], offset=soft, segments=2,
                    profile=0.5, affect="EDGES", clamp_overlap=True)
    t.to_mesh(TMP_ME); t.free(); bm.from_mesh(TMP_ME)

def resample_poly(pts, step=0.0012):
    out = []
    for i in range(len(pts)):
        a_, b_ = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
        k = max(1, int((b_ - a_).length / step))
        out += [tuple(a_.lerp(b_, j / k)) for j in range(k)]
    return out

def with_mat(bm, mi, fn):
    n0 = len(bm.faces)
    fn()
    bm.faces.ensure_lookup_table()
    for f in list(bm.faces)[n0:]:
        f.material_index = mi

def slab(bm, outline, y_back, y_face, body="rd_black", chamfer_mat=None, panel="anod_black",
         ch=0.0014, rim=0.0016, recess=0.0008, crown=0.0005, tilt=None, soft=0.00035, rnd=3):
    """Sculpted solid from a side outline. y_face is the outboard face (more negative = further out)."""
    pts = ccw(resample_poly(chaikin(outline, rnd)))
    yf = lambda x, z: y_face + (tilt(x, z) if tilt else 0.0)
    rings = [(pts, lambda x, z: y_back, body),
             (pts, lambda x, z: yf(x, z) + ch, body),
             (offset_poly(pts, ch), yf, chamfer_mat or body)]
    if rim > 0:
        rings.append((offset_poly(pts, ch + rim), yf, body))
    if recess > 0:
        rings.append((offset_poly(pts, ch + rim), lambda x, z: yf(x, z) + recess, panel))
    rings.append((offset_poly(pts, ch + rim + 0.0012), lambda x, z: yf(x, z) + recess - crown, panel))
    t = bmesh.new()
    vr = [[t.verts.new((x, f(x, z), z)) for x, z in r] for r, f, _ in rings]
    n = len(pts)
    back = t.faces.new(list(reversed(vr[0])))
    back.material_index = MI[body]
    for k in range(len(vr) - 1):
        m = MI[rings[k + 1][2]]
        for i in range(n):
            j = (i + 1) % n
            f = t.faces.new((vr[k][i], vr[k][j], vr[k + 1][j], vr[k + 1][i]))
            f.material_index = m
    top = t.faces.new(vr[-1])
    top.material_index = MI[rings[-1][2]]
    bmesh.ops.recalc_face_normals(t, faces=t.faces[:])
    sharp = [e for e in t.edges if e.calc_face_angle(0) > math.radians(30)]
    bmesh.ops.bevel(t, geom=sharp, offset=soft, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    t.to_mesh(TMP_ME); t.free(); bm.from_mesh(TMP_ME)

def rd_obj(name, bm):
    o = obj_from_bm(name, bm, None)
    for m in RD_MATS:
        o.data.materials.append(M[m])
    BIKE.append(o)
    return o

def V3(xz, y):
    return Vector((xz[0], y, xz[1]))

# ---- X0 T-Type, rebuilt from SRAM's product shots (outer 3/4, inner, rear 3/4: reference/stigmata/derailleur/)
# and the service-manual CAD views. The layout (axle, link pivots, knuckle drum, pulleys) keeps the positions
# traced off the Santa Cruz side photo; every part is a 3D form. RP() takes mm from the rear axle (X forward,
# Z up); y values are metres, drive side negative, the dropout's outer face at y = -0.0845.
def RP(x, z):
    return (REAR.x + x / 1000, REAR.z + z / 1000)
def RPP(pts):
    return [RP(x, z) for x, z in pts]

def circ_m(r, m, c):
    return [(c[0] + r * math.cos(-math.pi + TAU * k / m), c[1] + r * math.sin(-math.pi + TAU * k / m)) for k in range(m)]

def hex_m(r_flat, m, c):
    """Hexagon sampled at the same m angles as circ_m, so annulus() can bridge a round cap to a hex socket."""
    out = []
    for k in range(m):
        th = -math.pi + TAU * k / m
        a_ = (th + TAU / 12) % (TAU / 6) - TAU / 12
        r = r_flat / math.cos(a_)
        out.append((c[0] + r * math.cos(th), c[1] + r * math.sin(th)))
    return out

def socket_cap(bm, c, y_back, y_face, r, r_flat, depth, mi, m=48):
    """Round bolt cap with a hex socket. y_face is the outboard end (more negative)."""
    edge = 0.0006
    with_mat(bm, mi, lambda: lathe(bm, [(0.0004, y_back), (r, y_back), (r, y_face + edge), (r - edge, y_face + edge * 0.3),
                                        (0.0004, y_face + edge * 0.3)], V3(c, 0), Y, m))
    with_mat(bm, mi, lambda: annulus(bm, circ_m(r - edge, m, c), hex_m(r_flat, m, c), Vector((0, 0, 0)), EX, EZ, Y,
                                     y_face + depth, y_face))

def plate(bm, outline, y0, y1, mi, bevel=0.0012, segs=2, rnd=2):
    with_mat(bm, mi, lambda: bprism(bm, ccw(chaikin(outline, rnd) if rnd else outline), y0, y1, bevel=bevel, segs=segs))

def stadium_xz(a, b, w0, w1=None):
    return seg_outline(a, b, w0, w1, 16)

def cutter_slot(bm, a, b, w, y0, y1):
    bprism(bm, ccw(stadium_xz(a, b, w)), y0, y1, bevel=0.0003, segs=1)

AX = RA(0, 0)
RD_PIVOTS = {}

# ---- hanger, links and knuckle: from Kevan's photogrammetry scan of his own derailleur (2026-11-09, rebuilt at
# full detail on the Mac), aligned on the axle bolt and the scanned dropout, cut into rigid parts, made watertight
# (voxel remesh) and coloured from the scan's texture. Stored in blender/parts/rd_scan_parts.blend; each object's
# origin is its pivot (the link and knuckle pivots are estimates). The derailleur is a SRAM GX Eagle T-Type.
RD_PARTS = os.path.join("blender", "parts", "rd_scan_parts.blend")
with bpy.data.libraries.load(RD_PARTS) as (src, dst):
    dst.objects = ["RD_Hanger", "RD_OuterLink", "RD_InnerLink", "RD_Knuckle"]
for o in dst.objects:
    scene.collection.objects.link(o)
    o.use_fake_user = False
    mb = o.matrix_basis.copy()           # matrix_world isn't evaluated yet right after a library load
    RD_PIVOTS[o.name] = mb.translation.copy()
    o.data.transform(mb)                  # bake to world coordinates like the generated parts; the assembly
    o.matrix_basis = Matrix.Identity(4)   # step moves each origin back onto its pivot
    o.data.validate()
    BIKE.append(o)

# ---- cage: rebuilt as clean plates from outlines traced on the scan (the scanned cage is fused with the chain).
# Outer plate: a head from the upper pulley to the pivot under the knuckle, a near-vertical arm to the lower pulley,
# and a guard round the lower pulley. Inner plate: a bar over the upper pulley, a diagonal strut, the same guard.
cb = bmesh.new()
Y_OUT = (-0.0555, -0.0525)                 # plate depths measured on the scan
Y_IN = (-0.0405, -0.0380)
plate(cb, hull2d(ring_pts(U, 0.0100) + ring_pts(RP(-40, -128), 0.0090) + ring_pts(RP(-22, -130), 0.0095)), *Y_OUT,
      MI["rd_black"], bevel=0.0010)                                                                         # head
plate(cb, hull2d(ring_pts(RP(-22, -130), 0.0095) + ring_pts(L, 0.0100)), *Y_OUT, MI["rd_black"], bevel=0.0010)  # arm
FOOT = [(-67.4, -232.1), (-51.4, -246.3), (-42.3, -250.9), (-10.3, -246.7), (10.3, -228.0), (11.4, -215.4),
        (-1.1, -200.6), (-17.1, -198.3), (-44.6, -216.6), (-60.6, -228.0)]
plate(cb, RPP(FOOT), *Y_OUT, MI["rd_black"], bevel=0.0010, rnd=1)
plate(cb, RPP(FOOT), *Y_IN, MI["rd_black"], bevel=0.0010, rnd=1)
plate(cb, hull2d(ring_pts(U, 0.0090) + ring_pts(RP(-35, -125), 0.0070)), *Y_IN, MI["rd_black"], bevel=0.0010)   # bar
plate(cb, hull2d(ring_pts(U, 0.0070) + ring_pts(RP(-60, -151), 0.0048)), *Y_IN, MI["rd_black"], bevel=0.0010)
plate(cb, hull2d(ring_pts(RP(-60, -151), 0.0048) + ring_pts(RP(-30, -201), 0.0048)), *Y_IN, MI["rd_black"],
      bevel=0.0010)                                                                                         # strut
for q in (RP(-60, -229), RP(5, -226), RP(-42, -247)):                                                       # spacers
    with_mat(cb, MI["gunmetal"], lambda q=q: cyl(cb, V3(q, Y_OUT[1]), V3(q, Y_IN[0]), 0.0024, seg=16))
socket_cap(cb, U, Y_OUT[0] + 0.0004, Y_OUT[0] - 0.0020, 0.0052, 0.0020, 0.0014, MI["anod_black"], m=36)  # upper bolt
socket_cap(cb, L, Y_OUT[0] + 0.0004, Y_OUT[0] - 0.0024, 0.0052, 0.0016, 0.0016, MI["chrome"], m=36)      # lower bolt
for q in (U, L):
    with_mat(cb, MI["chrome"], lambda q=q: lathe(cb, [(0.0004, Y_IN[1] - 0.0004), (0.0048, Y_IN[1] - 0.0004),
                                                      (0.0048, Y_IN[1] + 0.0014), (0.0004, Y_IN[1] + 0.0014)], V3(q, 0), Y, 36))
    with_mat(cb, MI["gunmetal"], lambda q=q: cyl(cb, V3(q, Y_OUT[1]), V3(q, Y_IN[0]), 0.0030, seg=20))     # axles
cage_o = rd_obj("RD_Cage", cb)
win = bmesh.new()
for k in range(3):                         # three windows between the lower hub spokes, through both guard plates
    a0 = math.radians(-100 + 120 * k)
    wedge = [(L[0] + r * math.cos(a0 + da), L[1] + r * math.sin(a0 + da)) for r, da in ((0.0105, 0.18), (0.0105, 1.55))] + \
            [(L[0] + 0.0215 * math.cos(a0 + da), L[1] + 0.0215 * math.sin(a0 + da)) for da in (1.62, 1.2, 0.8, 0.4, 0.1)]
    bprism(win, ccw(chaikin(wedge, 2)), Y_OUT[0] - 0.003, Y_IN[1] + 0.003, bevel=0.0003, segs=1)
bprism(win, ccw(chaikin(RPP([(-62, -231), (-48, -240), (-46, -224)]), 2)), Y_OUT[0] - 0.003, Y_IN[1] + 0.003,
       bevel=0.0003, segs=1)
boolean_cut(cage_o, win)
RD_PIVOTS["RD_Cage"] = V3(PIV, CHAIN_Y)

# ---- pulleys: toothed ring, five spokes, hub, bearing caps; bolts belong to the cage
def pulley(name, cxz, n_t, rp_):
    pb = bmesh.new()
    c3 = V3(cxz, CHAIN_Y)
    prof_p = sprocket2d(n_t, ha=0.0032, wt=0.0016, s=6)
    with_mat(pb, MI["anod_black"], lambda: annulus(pb, prof_p, under(prof_p, rp_ - 0.0062), c3, EX, EZ, Y, -0.0022, 0.0022))
    for k in range(5):
        a_ = TAU * k / 5 + 0.3
        d2 = Vector((math.cos(a_), math.sin(a_)))
        q0, q1 = d2 * 0.0080, d2 * (rp_ - 0.0050)
        with_mat(pb, MI["anod_black"], lambda q0=q0, q1=q1: sweep(pb, [c3 + Vector((q0.x, 0, q0.y)), c3 + Vector((q1.x, 0, q1.y))],
                                                                  lambda t: (0.0016, 0.0022, 3.0), n=8, ring=12, up=Y))
    with_mat(pb, MI["anod_black"], lambda: lathe(pb, [(0.0040, -0.0040), (0.0088, -0.0040), (0.0088, 0.0040), (0.0040, 0.0040)], c3, Y, 32))
    for sy in (-1, 1):
        with_mat(pb, MI["gunmetal"], lambda sy=sy: lathe(pb, [(0.0040, 0.0), (0.0076, 0.0), (0.0076, 0.0012), (0.0040, 0.0012)],
                                                          c3 + Y * (sy * 0.0040 - (0.0012 if sy < 0 else 0)), Y, 32))
    rd_obj(name, pb)
    RD_PIVOTS[name] = c3
pulley("RD_Pulley_Upper", U, 12, up_rp)
pulley("RD_Pulley_Lower", L, 14, low_rp)


# ============================================================ cockpit (Zipp SC stem 70 mm, SL-70 XPLR 44 cm, SRAM Force AXS)
log("cockpit")
STEM_C = HT_TOP + AXIS * 0.040
BAR = V(0.483, 0.6476)                      # bar centre, from the photo
# Zipp Service Course (ST-SC-B2), from Zipp's side and 3/4 photos (reference/stigmata/stem): a plain round body, a
# steerer clamp split at the back with two pinch bolts one above the other, and an open four-bolt faceplate (a
# frame with a window) with the bolt heads at the front. Proportions by eye; no logos.
sdir = (BAR - STEM_C).normalized()
s_up = Vector((-sdir.z, 0, sdir.x))
RING = [(0.0160, -0.020), (0.0200, -0.020), (0.0210, -0.016), (0.0210, 0.016), (0.0200, 0.020), (0.0160, 0.020)]
def stem_clamp(bm):
    lathe(bm, RING, BAR, Y, 64)
    for yb in (-0.0140, 0.0140):
        for zb in (-0.0172, 0.0172):
            cyl(bm, BAR + s_up * zb + Y * yb - sdir * 0.012, BAR + s_up * zb + Y * yb + sdir * 0.0185, 0.0052, seg=24)
stem_b = bmesh.new()
lathe(stem_b, [(0.0145, -0.020), (0.0200, -0.020), (0.0206, -0.016), (0.0206, 0.016), (0.0200, 0.020), (0.0145, 0.020)], STEM_C, AXIS, 64)
rbox(stem_b, STEM_C - sdir * 0.0225, (0.016, 0.019, 0.038), (sdir, Y, AXIS), bevel=0.004)      # split lug behind the steerer
sweep(stem_b, [STEM_C + sdir * 0.012, lerp(STEM_C, BAR, 0.5), BAR - sdir * 0.014],
      lambda t: (smooth(0.0170, 0.0158, t) + 0.0030 * smooth(0, 1, (t - 0.72) / 0.28), smooth(0.0180, 0.0165, t) + 0.0030 * smooth(0, 1, (t - 0.72) / 0.28), 2.3),
      n=40, ring=48)
stem_clamp(stem_b)
stem_o = obj_from_bm("Stem", stem_b, "anod_black")
cut = bmesh.new()
prism(cut, [(-0.0008, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.0008, 0.05)], BAR, sdir, s_up, Y, -0.05, 0.05)     # the faceplate's half
prism(cut, [(-0.045, -0.03), (-0.0160, -0.03), (-0.0160, 0.03), (-0.045, 0.03)], STEM_C, sdir, AXIS, Y, -0.0009, 0.0009)   # clamp slit
cyl(cut, BAR - Y * 0.05, BAR + Y * 0.05, 0.0159, seg=64)                                                           # bar bore
boolean_cut(stem_o, cut)
BIKE.append(stem_o)
face_b = bmesh.new()
stem_clamp(face_b)
face_o = obj_from_bm("StemFaceplate", face_b, "anod_black")
cut = bmesh.new()
prism(cut, [(-0.05, -0.05), (0.0008, -0.05), (0.0008, 0.05), (-0.05, 0.05)], BAR, sdir, s_up, Y, -0.05, 0.05)
prism(cut, [(0.004, -0.0095), (0.05, -0.0095), (0.05, 0.0095), (0.004, 0.0095)], BAR, sdir, s_up, Y, -0.0085, 0.0085)   # window
boolean_cut(face_o, cut)
BIKE.append(face_o)
lathe(B("StemCap", "anod_black"), [(0.002, 0.020), (0.0188, 0.020), (0.0182, 0.0235), (0.010, 0.0262), (0.002, 0.0265)], STEM_C, AXIS, 48)
cap_screw(B("BoltsBlack", "bolt_black"), STEM_C + AXIS * 0.0240, AXIS, r=0.0050, h=0.0034, flat=0.0025, depth=0.0026)
for yb in (-0.0140, 0.0140):
    for zb in (-0.0172, 0.0172):
        cap_screw(B("BoltsBlack", "bolt_black"), BAR + s_up * zb + Y * yb + sdir * 0.0185, sdir, r=0.0040, h=0.0030, flat=0.0020)
for k in (-1, 1):
    cap_screw(B("BoltsBlack", "bolt_black"), STEM_C - sdir * 0.0235 + AXIS * (k * 0.0105) + Y * 0.0095, Y, r=0.0038, h=0.0030, flat=0.0020)

sweep(B("BarCenter", "carbon"), [BAR + Y * -0.072, BAR + Y * 0.072],
      lambda t: (smooth(0.0125, 0.0159, (0.5 - abs(t - 0.5)) * 6), smooth(0.0125, 0.0159, (0.5 - abs(t - 0.5)) * 6), 2.0),
      n=60, ring=40, up=Vector((1, 0, 0)))
# bar path (left side): tops from the stem clamp, then the bend and drop as measured on Kevan's lever scan
# (tube centres of the scanned taped bar, in bike coordinates; 44 cm centre to centre at the hoods), extended
# rearward past the end of the scan. The scanned hood clamps onto this bend.
BAR_SIDE = [(0.483, 0.060, 0.6476), (0.485, 0.150, 0.6476), (0.500, 0.2017, 0.6476), (0.5049, 0.2068, 0.6448),
            (0.5109, 0.2113, 0.6426), (0.5204, 0.2169, 0.6386), (0.5358, 0.2200, 0.6216), (0.5465, 0.2249, 0.6037),
            (0.5462, 0.2264, 0.5970), (0.5441, 0.2287, 0.5859), (0.5394, 0.2316, 0.5757), (0.5304, 0.2339, 0.5651), (0.5201, 0.2355, 0.5573),
            (0.5102, 0.2366, 0.5536), (0.5003, 0.2368, 0.5512), (0.4917, 0.2376, 0.5507), (0.4475, 0.2400, 0.5495)]
TAPE_R = 0.0150                              # taped bar radius on the scan
def tape_mod(t, a, s):
    # overlapping wrap: each turn ramps up and drops at the overlap edge (~0.7 mm step, 22 mm pitch)
    ph = (s / 0.022 - a / TAU) % 1.0
    return 1.0 + 0.05 * min(ph / 0.92, (1.0 - ph) / 0.08)
# ---- SRAM Rival eTap AXS HRD shift-brake levers: modelled clean in blender/lever.py (hood, body, blade, paddle),
# in the lever's own frame and placed by the frame fitted to Kevan's lever scan. The scan is only the ruler (side
# outlines come from SRAM's side photo registered to it, widths from the scan); no scan geometry ships.
# The right lever is the mirror of the left.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lever
LEVERS = []    # (lever object name, pivot, paddle name, hinge, lever frame) for the articulation set-up after assembly
for s in (-1, 1):
    sweep(B("BarTape", "tape"), [Vector((x, s * y, z)) for x, y, z in BAR_SIDE],
          lambda t: (TAPE_R, TAPE_R, 2.0), n=260, ring=40, up=Vector((0, 0, 1)), mod=tape_mod)
    end = Vector(BAR_SIDE[-1]); end.y *= s
    prev = Vector(BAR_SIDE[-2]); prev.y *= s
    d = (end - prev).normalized()
    cyl(B("BarPlugs", "anod_black"), end - d * 0.002, end + d * 0.003, 0.0146, seg=32)
    st_ = Vector(BAR_SIDE[0]); st_.y *= s
    cyl(B("FinishTape", "gloss_black"), st_ + Vector((0, s * 0.000, 0)), st_ + Vector((0, s * 0.014, 0)), 0.0152, seg=40)
    tag = "R" if s < 0 else "L"
    lpiv, lhinge = lever.build(B, s, tag)
    LEVERS.append((f"BrakeLever_{tag}", lpiv, f"ShiftPaddle_{tag}", lhinge, lever.frame(s)))

# brake hoses: out from under the tape by the stem, down in front of the head tube
hose = B("Hoses", "gloss_black")
fl = V(FRONT.x, FRONT.z, 0.060)
# front (left lever): out of the tape by the stem, in toward the centreline, down in front of the head tube, then
# back out to drop into the top of the fork's left shoulder (Kevan's sketch, 2026-11-10)
sweep(hose, [Vector((0.490, 0.060, 0.636)), Vector((0.528, 0.040, 0.632)), Vector((0.554, 0.012, 0.604)),
             Vector((0.556, -0.002, 0.562)), Vector((0.548, 0.012, 0.522)), Vector((0.524, 0.032, 0.492)),
             FORK_PORT + PORT_DIR * 0.028, FORK_PORT - PORT_DIR * 0.003],
      lambda t: (0.0026, 0.0026, 2.0), n=90, ring=12)
sweep(hose, [cf - cf_h * 0.002, cf + cf_h * 0.016, FORK_EXIT - LN * 0.008 - LD * 0.014, FORK_EXIT + LN * 0.002],   # straight up from the caliper into the leg
      lambda t: (0.0026, 0.0026, 2.0), n=40, ring=12)
# rear (right lever): out of the tape on the right, across in front of the head tube but behind the front hose,
# into the left side of the down tube
sweep(hose, [Vector((0.490, -0.060, 0.636)), Vector((0.516, -0.042, 0.626)), Vector((0.530, -0.010, 0.598)),
             Vector((0.530, 0.022, 0.556)), Vector((0.512, 0.044, 0.512)), DT_PORT + DT_PORT_DIR * 0.030, DT_PORT - DT_PORT_DIR * 0.003],
      lambda t: (0.0026, 0.0026, 2.0), n=90, ring=12)
sweep(hose, [cr - cr_h * 0.002, cr + cr_h * 0.020, V(REAR.x + 0.175, REAR.z - 0.022, 0.066)],
      lambda t: (0.0030, 0.0030, 2.0), n=30, ring=12)

# RockShox Reverb AXS XPLR 27.2, in line with the 74-degree seat tube
POST_TOP = on_st(0.688)
post = B("Seatpost", "anod_black")
cyl(post, ST_TOP - ST_DIR * 0.03, on_st(0.577), 0.0136, seg=48)
lathe(post, [(0.0110, 0.0), (0.0148, 0.0), (0.0148, 0.007), (0.0110, 0.009)], on_st(0.577), ST_DIR, 48)
cyl(B("DropperStanchion", "stanchion"), on_st(0.580), POST_TOP - ST_DIR * 0.006, 0.0115, seg=48)
rbox(post, POST_TOP + Vector((0, 0, 0.003)), (0.050, 0.034, 0.016), bevel=0.005)
for xo in (-0.018, 0.018):
    cyl(B("BoltsBlack", "bolt_black"), POST_TOP + Vector((xo, 0, -0.008)), POST_TOP + Vector((xo, 0, 0.012)), 0.0026, seg=12)
    cap_screw(B("BoltsBlack", "bolt_black"), POST_TOP + Vector((xo, 0, -0.008)), Vector((0, 0, -1)), r=0.0040, h=0.0036, flat=0.0020)
for yy in (-0.021, 0.021):
    rbox(post, POST_TOP + Vector((0, yy, 0.0155)), (0.040, 0.010, 0.006), bevel=0.0015)
rbox(B("DropperBattery", "anod_black"), POST_TOP + Vector((-0.040, 0, -0.016)), (0.036, 0.030, 0.032), bevel=0.005)

# Selle Italia SLR Boost (S): 248 mm long, 130 mm wide, 7 mm rails
SAD_TAIL, SAD_NOSE = -0.318, -0.070
sad_path = [V(SAD_TAIL, 0.741), V(-0.26, 0.739), V(-0.19, 0.736), V(-0.12, 0.735), V(SAD_NOSE, 0.733)]
def sad_prof(t):
    if t < 0.06:
        w = 0.050 + 0.015 * math.sqrt(t / 0.06)
    elif t < 0.28:
        w = 0.065
    else:
        w = smooth(0.065, 0.016, (t - 0.28) / 0.50)
    if t > 0.93:
        w *= math.sqrt(max(0.15, (1 - t) / 0.07))
    h = smooth(0.0105, 0.0078, t)
    if t < 0.04:
        h *= 0.6 + 0.4 * t / 0.04
    return (w, h, smooth(3.2, 2.4, t))
sweep(B("Saddle", "saddle"), sad_path, sad_prof, n=140, ring=64, up=Y)
for s in (-1, 1):
    sweep(B("SaddleRails", "alloy"), [Vector((-0.300, s * 0.040, 0.733)), Vector((-0.262, s * 0.026, 0.704)),
                                      Vector((-0.190, s * 0.022, 0.700)), Vector((-0.125, s * 0.020, 0.703)),
                                      Vector((-0.092, s * 0.006, 0.728))],
          lambda t: (0.0035, 0.0035, 2.0), n=60, ring=14)

# ============================================================ assemble
log("assemble")
root = bpy.data.objects.new("GravelBike", None)
scene.collection.objects.link(root)
for name, (bm, material) in MESHES.items():
    BIKE.append(obj_from_bm(name, bm, material))
total = 0
for o in BIKE:
    o.parent = root
    me = o.data
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    total += sum(len(p.vertices) - 2 for p in me.polygons)
log("objects", len(BIKE), "triangles", total)
# Brake blades rotate about their local Y axis at the lever pivot (positive pulls the blade toward the bar, on
# both sides); each shift lever (ShiftPaddle_*: arm plus paddle) is a child of its blade (moves with it when braking)
# and swings about its local X axis at its top, toward the bike's centreline: lever.SHIFT_DEG (about 3.3 degrees,
# 4 mm at the paddle), negative on the left lever and positive on the right. The levers sit rolled outboard on the flared bar, so both objects carry the lever's frame as
# their rotation: local X is forward along the hood, Y the pivot axis, Z up the lever.
def set_origin(o, p):
    o.data.transform(Matrix.Translation(-p))
    o.location = p
byname = {o.name: o for o in BIKE}
for lname, lpiv, pname, ppiv, lrot in LEVERS:
    lo, po = byname[lname], byname[pname]
    set_origin(lo, lpiv)
    set_origin(po, ppiv)
    inv = lrot.inverted()
    for o in (lo, po):
        o.data.transform(inv.to_4x4())
    lo.rotation_euler = lrot.to_euler()
    po.parent = lo
    po.location = inv @ (ppiv - lpiv)
for name, piv in RD_PIVOTS.items():
    set_origin(byname[name], piv)
for child, parent in (("RD_Cage", "RD_Knuckle"), ("RD_Pulley_Upper", "RD_Cage"), ("RD_Pulley_Lower", "RD_Cage")):
    c_, p_ = byname[child], byname[parent]
    c_.parent = p_
    c_.location = RD_PIVOTS[child] - RD_PIVOTS[parent]

os.makedirs(MASTER, exist_ok=True)
def select_bike():
    for o in scene.objects:
        o.select_set(o in BIKE or o == root)
select_bike()
full = os.path.join(MASTER, "gravel-bike-full.glb")
bpy.ops.export_scene.gltf(filepath=full, export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
log("exported", full, os.path.getsize(full) // 1_000_000, "MB")
USD = arg("--usd", "")       # optional full-resolution USD/USDZ of the bike alone (e.g. blender/master/gravel-bike-full.usdz)
if USD:
    bpy.ops.wm.usd_export(filepath=os.path.abspath(USD), selected_objects_only=True, export_materials=True)
    log("exported", USD, os.path.getsize(USD) // 1_000_000, "MB")

# ============================================================ studio + renders
def studio():
    floor_z = min(FRONT.z, REAR.z) - WHEEL_R
    sb = bmesh.new()
    # cyclorama: floor curving up into a back wall behind the bike (+Y)
    prof = [Vector((0, -6 + i * 0.1, floor_z)) for i in range(70)]
    for i in range(1, 30):
        a = (i / 29) * math.pi / 2
        prof.append(Vector((0, 1.0 + 1.5 * math.sin(a), floor_z + 1.5 * (1 - math.cos(a)))))
    prof += [Vector((0, 2.5, floor_z + 1.5 + i * 0.25)) for i in range(1, 16)]
    rows = []
    for xi in range(2):
        x = -6 if xi == 0 else 6
        rows.append([sb.verts.new(Vector((x, p.y, p.z))) for p in prof])
    for k in range(len(prof) - 1):
        sb.faces.new((rows[0][k], rows[1][k], rows[1][k + 1], rows[0][k + 1]))
    cyc = obj_from_bm("Studio", sb, "studio")
    cyc.data.shade_smooth()
    w = bpy.data.worlds.new("W"); scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*srgb("dcdcdc"), 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.04
    for loc, e, size in (((0.2, -0.4, 2.6), 260, 2.2), ((1.6, -2.6, 1.6), 200, 1.6), ((-2.4, -1.8, 1.0), 60, 1.6), ((0.0, 2.0, 1.8), 120, 1.4)):
        ld = bpy.data.lights.new("L", "AREA"); ld.energy = e; ld.size = size
        lo = bpy.data.objects.new("L", ld); lo.location = loc
        scene.collection.objects.link(lo)
        lo.rotation_euler = (Vector((0.12, 0, 0.30)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    for loc, e in (((-0.6, -2.2, 1.5), 140), ((0.9, -2.4, 0.45), 90)):
        ld = bpy.data.lights.new("Strip", "AREA"); ld.energy = e
        ld.shape = "RECTANGLE"; ld.size, ld.size_y = 0.12, 3.0
        lo = bpy.data.objects.new("Strip", ld); lo.location = loc
        scene.collection.objects.link(lo)
        lo.rotation_euler = (Vector((0.12, 0, 0.30)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def setup_cycles():
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = "GPU"
    except Exception as ex:
        log("GPU setup failed, using CPU", ex)
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1067
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.35
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = look; break
        except Exception:
            pass

VIEWS = {
    "hub_rear": ((REAR.x - 0.22, 0.34, REAR.z + 0.08), (REAR.x, 0.03, REAR.z), 85),
    "hub_front": ((FRONT.x + 0.22, 0.34, FRONT.z + 0.08), (FRONT.x, 0.03, FRONT.z), 85),
    "wheels": ((FRONT.x + 0.80, -0.95, FRONT.z + 0.28), (FRONT.x - 0.05, -0.02, FRONT.z + 0.02), 60),
    "tread": ((FRONT.x + 0.12, -0.42, FRONT.z + 0.52), (FRONT.x - 0.02, 0.0, FRONT.z + 0.355), 90),
    "rear_view": ((REAR.x - 1.3, 0.0, REAR.z + 0.15), (REAR.x, 0.0, REAR.z + 0.1), 70),
    "brake_front": ((FRONT.x - 0.17, 0.42, FRONT.z + 0.10), (FRONT.x - 0.035, 0.045, FRONT.z + 0.02), 60),
    "brake_rear": ((REAR.x + 0.17, 0.42, REAR.z + 0.10), (REAR.x + 0.035, 0.05, REAR.z + 0.005), 60),
    "brake_front_back": ((FRONT.x - 0.36, 0.13, FRONT.z + 0.16), (FRONT.x - 0.06, 0.045, FRONT.z + 0.04), 70),
    "brake_rear_top": ((REAR.x + 0.10, 0.16, REAR.z + 0.36), (REAR.x + 0.06, 0.05, REAR.z + 0.02), 70),
    "fork_front": ((FRONT.x + 1.2, 0.10, FRONT.z + 0.75), (FRONT.x - 0.16, 0.02, FRONT.z + 0.45), 75),
    "fork_crown": ((FRONT.x + 0.30, -0.45, FRONT.z + 0.50), (FRONT.x - 0.15, 0, FRONT.z + 0.34), 90),
    "fork_tip": ((FRONT.x + 0.12, -0.28, FRONT.z + 0.06), (FRONT.x, -0.05, FRONT.z + 0.01), 70),
    "side": ((0.127, -6.0, 0.36), (0.127, 0, 0.36), 85),
    "three_quarter": ((2.3, -2.9, 1.05), (0.13, 0, 0.30), 60),
    "drivetrain": ((-0.10, -1.05, 0.15), (-0.22, -0.05, -0.01), 50),
    "cockpit": ((1.20, -0.80, 1.00), (0.53, 0, 0.62), 55),
    "seat": ((0.10, -1.10, 0.85), (-0.17, 0, 0.62), 55),
    "derailleur": ((-0.62, -0.75, -0.02), (-0.39, -0.06, -0.03), 70),
    "rd_front34": ((REAR.x + 0.30, -0.42, REAR.z - 0.02), (REAR.x + 0.02, -0.075, REAR.z - 0.11), 85),
    "rd_rear": ((REAR.x - 0.45, -0.20, REAR.z + 0.02), (REAR.x + 0.0, -0.075, REAR.z - 0.11), 85),
    "rd_ortho": ((REAR.x + 0.0262, -6.0, REAR.z - 0.1026), (REAR.x + 0.0262, 0, REAR.z - 0.1026), -0.3058),
    # levers, close up (not in the default set)
    "lv_right": ((0.80, -0.72, 0.78), (0.57, -0.22, 0.61), 60),
    "lv_front": ((1.35, 0.0, 0.76), (0.55, 0.0, 0.62), 45),
    "lv_left_top": ((0.38, 0.50, 0.98), (0.57, 0.22, 0.61), 55),
}
def render(names, suffix=""):
    cam_d = bpy.data.cameras.get("C") or bpy.data.cameras.new("C")
    cam = scene.objects.get("C")
    if cam is None:
        cam = bpy.data.objects.new("C", cam_d); scene.collection.objects.link(cam)
    scene.camera = cam
    for name in names:
        loc, tgt, lens = VIEWS[name]
        cam_d.type = "ORTHO" if lens < 0 else "PERSP"
        cam_d.ortho_scale = abs(lens)
        cam_d.lens = abs(lens)
        sq = lens < 0
        scene.render.resolution_x, scene.render.resolution_y = (840, 840) if sq else (1600, 1067)
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDERS, f"{name}{suffix}.png")
        bpy.ops.render.render(write_still=True)
        log("rendered", scene.render.filepath)

if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    studio()
    setup_cycles()
blend = os.path.join(os.path.abspath(MASTER), "gravel_bike_master.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend, compress=False)
log("saved", blend, os.path.getsize(blend) // 1_000_000, "MB")
if RENDERS:
    render(ONLY or [v for v in VIEWS if not v.startswith(("rd_", "lv_"))])
if ONLY:
    log("done (views only)"); sys.exit(0)

# ============================================================ web version
ratio = min(1.0, WEB_TRIS / total)
log("decimate ratio", round(ratio, 3))
for o in BIKE:
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris > 4000 and ratio < 1 and not o.name.startswith(("Tire", "Rim_", "RotorBand_", "Caliper_")):   # keep UVs, slots and caliper edges intact
        d = o.modifiers.new("Dec", "DECIMATE")
        d.ratio = ratio
        apply_mods(o)
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=math.radians(38))
select_bike()
os.makedirs(os.path.dirname(os.path.abspath(OUT_WEB)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT_WEB, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
log("exported web", OUT_WEB, round(os.path.getsize(OUT_WEB) / 1_000_000, 1), "MB")
if RENDERS:
    render(["side", "three_quarter"], suffix="_web")
log("done")
