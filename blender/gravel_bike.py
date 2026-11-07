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

M = {
    "paint": mat("Paint_SageLuster", "8f8c68", 0.30, 0.32, coat=1.0, coat_rough=0.02),
    "gloss_black": mat("Paint_GlossBlack", "0c0c0c", 0.0, 0.35, coat=1.0, coat_rough=0.03),
    "satin_black": mat("Satin_Black", "141414", 0.0, 0.45, coat=0.3, coat_rough=0.25),
    "anod_black": mat("Anodized_Black", "191919", 0.7, 0.38),
    "carbon": mat("Carbon_Matte", "161616", 0.0, 0.42, coat=0.4, coat_rough=0.2),
    "rubber": mat("Tire_Rubber", "151515", 0.0, 0.82, spec=0.35),
    "tape": mat("Bar_Tape", "121212", 0.0, 0.68, spec=0.4),
    "hood": mat("Hood_Rubber", "1a1a1a", 0.0, 0.62, spec=0.4),
    "saddle": mat("Saddle_Cover", "0e0e0e", 0.0, 0.72, spec=0.3),
    "steel": mat("Steel_Polished", "c9c9c9", 1.0, 0.18),
    "chain": mat("Chain_Steel", "8f8f8f", 1.0, 0.32),
    "alloy": mat("Alloy_Silver", "bdbdbd", 1.0, 0.26),
    "stanchion": mat("Stanchion_Black", "121212", 0.8, 0.12),
    "red": mat("Anodized_Red", "c4161c", 0.6, 0.3),
    "studio": mat("Studio_Cyc", "bdbdbd", 0.0, 0.85),
}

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
    apply_mods(o)
    bpy.data.objects.remove(c)

BIKE = []   # every exported object

# ============================================================ key points
# Size L geometry from santacruzbicycles.com Stigmata spec (checked 2026-11-07)
REACH, STACK, HA_DEG, HT_LEN = 0.420, 0.600, 69.5, 0.145
STA_DEG, ST_LEN, BB_DROP, CS = 74.0, 0.515, 0.076, 0.423
A2C, OFFSET = 0.430, 0.045
BB = V(0, 0)
HA = math.radians(HA_DEG)
AXIS = Vector((-math.cos(HA), 0, math.sin(HA)))     # steering axis, up
FWD = Vector((math.sin(HA), 0, math.cos(HA)))       # perpendicular to AXIS, forward
HT_TOP = V(REACH, STACK)
HT_BOT = HT_TOP - AXIS * HT_LEN
FRONT = HT_BOT - AXIS * math.sqrt(A2C ** 2 - OFFSET ** 2) + FWD * OFFSET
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
WHEEL_R = 0.3595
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
      lambda t: (smooth(0.034, 0.025, t), smooth(0.031, 0.026, t), smooth(3.4, 2.4, t)), n=90, ring=48)
sweep(fb, [BB - ST_DIR * 0.01, lerp(BB, ST_TOP, 0.5), ST_TOP],
      lambda t: (smooth(0.029, 0.0165, t * 2.2), smooth(0.024, 0.0165, t * 2.2), smooth(3.0, 2.0, t * 2)), n=80, ring=48)
sweep(fb, [TT_FRONT, lerp(TT_FRONT, TT_REAR, 0.5), TT_REAR],
      lambda t: (smooth(0.0215, 0.0160, t), smooth(0.0175, 0.0150, t), 2.8), n=80, ring=48)
sweep(fb, [HT_BOT - AXIS * 0.004, HT_TOP + AXIS * 0.004],
      lambda t: (smooth(0.0315, 0.0262, t) + 0.0015 * math.exp(-((t - 0.02) / 0.06) ** 2), smooth(0.0315, 0.0262, t), 2.0),
      n=40, ring=56, up=Vector((0, 1, 0)))
lathe(fb, [(0.008, -0.034), (0.0235, -0.034), (0.0235, 0.034), (0.008, 0.034)], BB, seg=64)  # 68 mm threaded BB shell
for s in (-1, 1):
    # chainstays stay inboard of the 42t ring (inner face at |y| 0.047) until they clear its radius
    sweep(fb, [V(0.004, -0.002, s * 0.020), V(-0.05, 0.002, s * 0.0265), V(-0.092, 0.012, s * 0.0355),
               V(-0.22, 0.042, s * 0.058), V(REAR.x + 0.015, REAR.z, s * 0.074)],
          lambda t: (smooth(0.0085, 0.0072, t), smooth(0.026, 0.011, t), smooth(3.0, 2.2, t)), n=90, ring=36)
    sweep(fb, [V(SS_JOIN.x, SS_JOIN.z, s * 0.006), V(-0.17, 0.30, s * 0.037), V(-0.29, 0.17, s * 0.058),
               V(REAR.x + 0.016, REAR.z + 0.016, s * 0.074)],
          lambda t: (smooth(0.0095, 0.0075, t), smooth(0.012, 0.009, t), 2.4), n=90, ring=32)
    lathe(fb, [(0.0062, -0.0055), (0.0195, -0.0055), (0.0195, 0.0055), (0.0062, 0.0055)], REAR + Vector((0, s * 0.0765, 0)), seg=48)
frame = obj_from_bm("Frame", fb, "paint")
frame.data.materials.append(M["gloss_black"])
log("frame remesh")
remesh(frame, VOXEL, smooth_iter=10, factor=0.5)
# gloss black on the chainstays and around the bottom bracket, like the photo
me = frame.data
n = len(me.polygons)
cen = [0.0] * (3 * n)
me.polygons.foreach_get("center", cen)
idx = [1 if cen[3 * i + 2] < 0.046 + max(0.0, -cen[3 * i]) * 0.085 else 0 for i in range(n)]
me.polygons.foreach_set("material_index", idx)
BIKE.append(frame)
log("frame faces", n)

# bottle bosses
bb_ = B("Bolts", "alloy")
dt_n = Vector((-DT_DIR.z, 0, DT_DIR.x))
st_n = Vector((ST_DIR.z, 0, -ST_DIR.x))
for d in (0.21, 0.274):
    p = BB + DT_DIR * d + dt_n * 0.0275
    cyl(bb_, p - dt_n * 0.002, p + dt_n * 0.0022, 0.0042, 0.0040, 20)
    p = BB + ST_DIR * d + st_n * 0.0182
    cyl(bb_, p - st_n * 0.002, p + st_n * 0.0022, 0.0042, 0.0040, 20)

# headset + seat collar
hs = B("Headset", "gloss_black")
lathe(hs, [(0.0145, -0.010), (0.0300, -0.010), (0.0318, 0.0), (0.0145, 0.0)], HT_BOT, AXIS, 64)
lathe(hs, [(0.0145, 0.0), (0.0268, 0.0), (0.0250, 0.006), (0.0145, 0.006)], HT_TOP + AXIS * 0.004, AXIS, 64)
for i in range(1):
    lathe(hs, [(0.0145, 0.0), (0.0208, 0.0), (0.0208, 0.0092), (0.0145, 0.0092)], HT_TOP + AXIS * (0.010 + i * 0.0098), AXIS, 64)
sc = B("SeatCollar", "gloss_black")
lathe(sc, [(0.0155, -0.012), (0.0198, -0.012), (0.0198, 0.004), (0.0185, 0.007), (0.0155, 0.007)], ST_TOP, ST_DIR, 64)
cyl(B("Bolts", "alloy"), ST_TOP + st_n * 0.019 - ST_DIR * 0.004 + Vector((0, -0.008, 0)),
    ST_TOP + st_n * 0.019 - ST_DIR * 0.004 + Vector((0, 0.008, 0)), 0.003, seg=16)

# ============================================================ fork (RockShox Rudy XPLR, 40 mm, A2C 430, offset 45)
log("fork")
CROWN = HT_BOT - AXIS * 0.012
LEG_LEN = (CROWN - FRONT).dot(AXIS)
LOWER_TOP = 0.360
crown_b = bmesh.new()
legtops = {s: V(FRONT.x, FRONT.z, s * 0.060) + AXIS * LEG_LEN for s in (-1, 1)}
sweep(crown_b, [legtops[-1], legtops[-1] + Vector((-0.012, 0.025, 0)), CROWN + FWD * 0.006,
                legtops[1] + Vector((-0.012, -0.025, 0)), legtops[1]],
      lambda t: (0.0155, 0.021, 2.6), n=60, ring=32, up=AXIS)
for s in (-1, 1):
    lathe(crown_b, [(0.0110, -0.020), (0.0215, -0.020), (0.0215, 0.016), (0.0110, 0.016)], legtops[s], AXIS, 48)
lathe(crown_b, [(0.0100, -0.017), (0.0240, -0.017), (0.0240, 0.013), (0.0100, 0.013)], CROWN, AXIS, 48)
crown = obj_from_bm("ForkCrown", crown_b, "gloss_black")
remesh(crown, 0.0007, 8)
BIKE.append(crown)
caps = B("ForkTopCaps", "anod_black")
for s in (-1, 1):
    lathe(caps, [(0.002, 0.016), (0.0135, 0.016), (0.0125, 0.0215), (0.008, 0.024), (0.002, 0.0245)], legtops[s], AXIS, 32)

low_b = bmesh.new()
for s in (-1, 1):
    foot = V(FRONT.x, FRONT.z, s * 0.060)
    sweep(low_b, [foot - AXIS * 0.017, foot + AXIS * 0.15, foot + AXIS * LOWER_TOP],
          lambda t: (smooth(0.0172, 0.0218, t * 1.3), smooth(0.0172, 0.0218, t * 1.3), 2.0), n=70, ring=40)
    lathe(low_b, [(0.0062, -0.009), (0.0185, -0.009), (0.0185, 0.009), (0.0062, 0.009)], foot, Y, 48)
# arch in front, above the tire (tire crown is 0.36 from the axle)
arch_base = {s: V(FRONT.x, FRONT.z, s * 0.060) + AXIS * (LOWER_TOP - 0.02) for s in (-1, 1)}
sweep(low_b, [arch_base[-1], arch_base[-1] + FWD * 0.024 + AXIS * 0.016 + Vector((0, 0.022, 0)),
              V(FRONT.x, FRONT.z) + AXIS * (LOWER_TOP + 0.012) + FWD * 0.042,
              arch_base[1] + FWD * 0.024 + AXIS * 0.016 + Vector((0, -0.022, 0)), arch_base[1]],
      lambda t: (0.0105, 0.0135, 2.6), n=70, ring=28, up=AXIS)
foot_nd = V(FRONT.x, FRONT.z, 0.060)
sweep(low_b, [foot_nd + AXIS * 0.02, foot_nd + AXIS * 0.06 - FWD * 0.035 + Vector((0, -0.006, 0)),
              foot_nd + AXIS * 0.09 - FWD * 0.012],
      lambda t: (0.007, 0.011, 2.5), n=30, ring=24)
lowers = obj_from_bm("ForkLowers", low_b, "satin_black")
remesh(lowers, VOXEL, 8)
BIKE.append(lowers)
st_b = B("Stanchions", "stanchion")
seal = B("ForkSeals", "rubber")
for s in (-1, 1):
    foot = V(FRONT.x, FRONT.z, s * 0.060)
    cyl(st_b, foot + AXIS * (LOWER_TOP - 0.02), legtops[s], 0.0150, seg=64)
    lathe(seal, [(0.0150, 0.0), (0.0222, 0.0), (0.0215, 0.007), (0.0158, 0.010)], foot + AXIS * LOWER_TOP, AXIS, 64)
cyl(B("Steerer", "anod_black"), CROWN, HT_TOP + AXIS * 0.06, 0.0143, seg=48)

# ============================================================ wheels
log("wheels")
def tire(c, label):
    prof2 = [(0.3115, -0.0125), (0.316, -0.0190), (0.325, -0.0225), (0.336, -0.0222), (0.346, -0.0190),
             (0.3530, -0.0120), (0.3562, -0.0045), (0.3568, 0.0), (0.3562, 0.0045), (0.3530, 0.0120),
             (0.346, 0.0190), (0.336, 0.0222), (0.325, 0.0225), (0.316, 0.0190), (0.3115, 0.0125)]
    dense = resample(catmull([Vector((r, y, 0)) for r, y in prof2], 200), 44)
    prof = [(p.x, p.y) for p in dense] + [(0.3090, 0.0125), (0.3090, -0.0125)]
    bm = B(f"Tire_{label}", "rubber")
    lathe(bm, prof, c, Y, 256)
    # tread: alternating centre knobs + shoulder knobs (small-file gravel tread)
    rr = [(-0.0030, -0.0020), (0.0030, -0.0020), (0.0034, 0.0), (0.0030, 0.0020), (-0.0030, 0.0020), (-0.0034, 0.0)]
    sh = [(-0.0034, -0.0026), (0.0034, -0.0026), (0.0038, 0.0), (0.0034, 0.0026), (-0.0034, 0.0026), (-0.0038, 0.0)]
    NK = 168
    for i in range(NK):
        th = TAU * i / NK
        R = Vector((math.cos(th), 0, math.sin(th)))
        Tn = Vector((-math.sin(th), 0, math.cos(th)))
        yo = 0.0042 if i % 2 else -0.0042
        prism(bm, rr, c + R * 0.3560 + Y * yo, Tn, Y, R, -0.0006, 0.0013)
        if i % 2 == 0:
            for s in (-1, 1):
                nrm = (R * 0.80 + Y * s * 0.60).normalized()
                across = (Y * 0.80 - R * 0.60 * s).normalized()
                prism(bm, sh, c + R * 0.3525 + Y * s * 0.0135, Tn, across, nrm, -0.0008, 0.0022)

def rim(c, label):
    prof = [(0.3125, 0.0125), (0.3130, 0.0145), (0.3112, 0.0157), (0.300, 0.0159), (0.290, 0.0152),
            (0.2835, 0.0118), (0.2800, 0.0055), (0.2793, 0.0), (0.2800, -0.0055), (0.2835, -0.0118),
            (0.290, -0.0152), (0.300, -0.0159), (0.3112, -0.0157), (0.3130, -0.0145), (0.3125, -0.0125),
            (0.3085, -0.0115), (0.3045, -0.0040), (0.3045, 0.0040), (0.3085, 0.0115)]
    lathe(B(f"Rim_{label}", "carbon"), prof, c, Y, 192)

HUB_F = [(0.0065, -0.050), (0.0115, -0.050), (0.0115, -0.040), (0.0160, -0.034), (0.0275, -0.0315),
         (0.0275, -0.0285), (0.0160, -0.026), (0.0135, 0.0), (0.0160, 0.026), (0.0275, 0.0285),
         (0.0275, 0.0315), (0.0180, 0.034), (0.0180, 0.040), (0.0215, 0.0405), (0.0215, 0.045),
         (0.0115, 0.047), (0.0115, 0.050), (0.0065, 0.050)]
HUB_R = [(0.0065, -0.071), (0.0115, -0.071), (0.0115, -0.066), (0.0170, -0.064), (0.0170, -0.0215),
         (0.0190, -0.0210), (0.0275, -0.0205), (0.0275, -0.0175), (0.0160, -0.0150), (0.0140, 0.010),
         (0.0160, 0.031), (0.0275, 0.0325), (0.0275, 0.0355), (0.0180, 0.037), (0.0180, 0.047),
         (0.0215, 0.0475), (0.0215, 0.0525), (0.0115, 0.055), (0.0115, 0.071), (0.0065, 0.071)]

def wheel(c, label, hub, flanges, rotor_y, axle_half):
    tire(c, label)
    rim(c, label)
    lathe(B(f"Hub_{label}", "anod_black"), hub, c, Y, 64)
    cyl(B("Axles", "anod_black"), c + Y * -axle_half, c + Y * axle_half, 0.0062, seg=24)
    for s in (-1, 1):
        lathe(B("Axles", "anod_black"), [(0.0062, 0.0), (0.0105, 0.0), (0.0105, 0.006), (0.0062, 0.006)],
              c + Y * (s * axle_half - (0.006 if s > 0 else 0)), Y, 32)
    sp = B(f"Spokes_{label}", "anod_black")
    nip = B(f"Nipples_{label}", "alloy")
    for side, fy in ((1, flanges[1]), (-1, flanges[0])):
        for k in range(12):
            th_h = math.radians(k * 30 + (0 if side > 0 else 15))
            th_r = th_h + math.radians(60 if k % 2 == 0 else -60)
            ph = c + Vector((0.0262 * math.cos(th_h), fy, 0.0262 * math.sin(th_h)))
            pr = c + Vector((0.2800 * math.cos(th_r), side * 0.0022, 0.2800 * math.sin(th_r)))
            d = (pr - ph).normalized()
            cyl(sp, ph - d * 0.002, pr - d * 0.010, 0.0009, seg=8)
            cyl(sp, ph - d * 0.0035, ph - d * 0.0015, 0.0022, seg=10)
            cyl(nip, pr - d * 0.013, pr + d * 0.001, 0.0016, seg=10)
    # rotor: braking band with holes, curved arms, centre-lock carrier
    rb = bmesh.new()
    annulus(rb, circle2d(0.080, 160), circle2d(0.0605, 160), c, Vector((1, 0, 0)), Vector((0, 0, 1)), Y,
            rotor_y - 0.0009, rotor_y + 0.0009)
    cut = bmesh.new()
    for i in range(48):
        a = TAU * i / 48
        r = (0.0665, 0.0715, 0.0760)[i % 3]
        p = c + Vector((r * math.cos(a), 0, r * math.sin(a)))
        cyl(cut, p + Y * (rotor_y - 0.004), p + Y * (rotor_y + 0.004), 0.0021, seg=12)
    band = obj_from_bm(f"RotorBand_{label}", rb, "steel")
    boolean_cut(band, cut)
    BIKE.append(band)
    arms = B(f"RotorArms_{label}", "steel")
    for i in range(6):
        base = TAU * i / 6
        cl = [(0.024 + 0.040 * u, base + 0.42 * u) for u in [j / 10 for j in range(11)]]
        left = [((r) * math.cos(a) + 0.0036 * -math.sin(a), (r) * math.sin(a) + 0.0036 * math.cos(a)) for r, a in cl]
        right = [((r) * math.cos(a) - 0.0036 * -math.sin(a), (r) * math.sin(a) - 0.0036 * math.cos(a)) for r, a in cl]
        prism(arms, right + list(reversed(left)), c, Vector((1, 0, 0)), Vector((0, 0, 1)), Y, rotor_y - 0.0009, rotor_y + 0.0009)
    annulus(B(f"RotorCarrier_{label}", "anod_black"), circle2d(0.029, 64), circle2d(0.0175, 64), c,
            Vector((1, 0, 0)), Vector((0, 0, 1)), Y, rotor_y - 0.0025, rotor_y + 0.0015)
    # valve with red cap, at the bottom like the photo
    a = math.radians(-90 + 7.5)
    R = Vector((math.cos(a), 0, math.sin(a)))
    cyl(B("Valves", "alloy"), c + R * 0.281, c + R * 0.262, 0.0032, seg=16)
    cyl(B("ValveCaps", "red"), c + R * 0.262, c + R * 0.250, 0.0042, seg=16)

wheel(FRONT, "Front", HUB_F, (-0.030, 0.030), 0.0442, 0.056)
wheel(REAR, "Rear", HUB_R, (-0.019, 0.034), 0.0512, 0.080)

def caliper(c, rotor_y, ang, label):
    R = Vector((math.cos(ang), 0, math.sin(ang)))
    Tn = Vector((-math.sin(ang), 0, math.cos(ang)))
    p = c + R * 0.066 + Y * (rotor_y + 0.003)
    bm = B("Calipers", "anod_black")
    rbox(bm, p, (0.064, 0.032, 0.030), (Tn, Y, R), bevel=0.006, segs=3)
    rbox(bm, p + R * 0.012 + Y * 0.004, (0.040, 0.020, 0.012), (Tn, Y, R), bevel=0.004, segs=2)
    for k in (-1, 1):
        cyl(B("Bolts", "alloy"), p + Tn * (k * 0.022) + R * 0.012 + Y * 0.016, p + Tn * (k * 0.022) + R * 0.012 + Y * 0.022, 0.0035, seg=16)
    return p, Tn, R

cf, cf_t, cf_r = caliper(FRONT, 0.0442, math.radians(152), "Front")
cr, cr_t, cr_r = caliper(REAR, 0.0512, math.radians(9), "Rear")

# ============================================================ drivetrain (Force XPLR 42t / 170 mm, X0 T-Type 10-52, X0 T-Type derailleur)
log("drivetrain")
EX, EZ = Vector((1, 0, 0)), Vector((0, 0, 1))
COGS = [52, 44, 38, 32, 28, 24, 21, 18, 16, 14, 12, 10]
cas = B("Cassette", "steel")
for i, N in enumerate(COGS):
    rp = pitch_r(N)
    y = -0.0215 - i * 0.00385
    inner = rp - 0.009 if N >= 21 else 0.0175
    annulus(cas, gear2d(N, rp, per=8), circle2d(inner, N * 8), REAR, EX, EZ, Y, y - 0.0008, y + 0.0008)
    if N >= 21:   # open spider arms like the T-Type cassette
        for k in range(6):
            a0 = TAU * k / 6 + i * 0.21
            cl = [(0.030 + (inner - 0.028) * u, a0 + 0.25 * u) for u in [j / 8 for j in range(9)]]
            L_ = [(r * math.cos(a) - 0.0040 * math.sin(a), r * math.sin(a) + 0.0040 * math.cos(a)) for r, a in cl]
            R_ = [(r * math.cos(a) + 0.0040 * math.sin(a), r * math.sin(a) - 0.0040 * math.cos(a)) for r, a in cl]
            prism(cas, R_ + list(reversed(L_)), REAR, EX, EZ, Y, y - 0.0008, y + 0.0008)
lathe(B("CassetteCarrier", "anod_black"),
      [(0.0175, -0.064), (0.0175, -0.0205), (0.032, -0.0205), (0.032, -0.058), (0.0230, -0.064)], REAR, Y, 96)
lathe(B("CassetteCarrier", "anod_black"), [(0.0062, -0.0675), (0.0185, -0.0675), (0.0185, -0.0625), (0.0062, -0.0625)], REAR, Y, 48)

RING_N = 42
ring_rp = pitch_r(RING_N)
annulus(B("Chainring", "anod_black"), gear2d(RING_N, ring_rp, per=8), circle2d(ring_rp - 0.012, RING_N * 8),
        BB, EX, EZ, Y, CHAIN_Y - 0.0016, CHAIN_Y + 0.0016)
# four-arm direct-mount carrier, like the Force XPLR ring in the photo
ca = B("ChainringArms", "anod_black")
for i in range(4):
    a0 = TAU * i / 4 + math.radians(20)
    cl = [(0.024 + (ring_rp - 0.034) * u, a0 + 0.30 * u) for u in [j / 10 for j in range(11)]]
    wd = lambda u: 0.0095 - 0.004 * u
    left = [(r * math.cos(a) - wd(k / 10) * math.sin(a), r * math.sin(a) + wd(k / 10) * math.cos(a)) for k, (r, a) in enumerate(cl)]
    right = [(r * math.cos(a) + wd(k / 10) * math.sin(a), r * math.sin(a) - wd(k / 10) * math.cos(a)) for k, (r, a) in enumerate(cl)]
    prism(ca, right + list(reversed(left)), BB, EX, EZ, Y, CHAIN_Y - 0.0055, CHAIN_Y - 0.0005)
lathe(ca, [(0.010, CHAIN_Y - 0.010), (0.0265, CHAIN_Y - 0.010), (0.0265, CHAIN_Y - 0.002), (0.010, CHAIN_Y - 0.002)], BB, Y, 64)

CRANK = 0.170
cr_b = B("Cranks", "carbon")
for s, ang in ((-1, math.radians(-8)), (1, math.radians(172))):
    d = Vector((math.cos(ang), 0, math.sin(ang)))
    y0 = s * 0.0625
    end = d * CRANK + Y * (s * 0.0745)
    sweep(cr_b, [Y * y0, d * (CRANK * 0.5) + Y * (y0 + s * 0.006), end],
          lambda t: (smooth(0.0085, 0.0072, t), smooth(0.0205, 0.0120, t), 3.0), n=50, ring=36)
    lathe(cr_b, [(0.0060, -0.0085), (0.0118, -0.0085), (0.0118, 0.0085), (0.0060, 0.0085)], end, Y, 32)
    lathe(cr_b, [(0.0050, -0.010), (0.0220, -0.010), (0.0220, 0.009), (0.0050, 0.009)], Y * y0, Y, 48)
cyl(B("Axles", "anod_black"), Y * -0.072, Y * 0.072, 0.0145, seg=32)
for s in (-1, 1):
    lathe(B("Bolts", "alloy"), [(0.004, 0.0), (0.0125, 0.0), (0.0120, 0.003), (0.004, 0.003)], Y * (s * 0.0725 - (0.003 if s < 0 else 0)), Y, 32)

# T-Type: full-mount on the axle, upper pulley ahead of and well below the axle (measured off the photo)
cog_i = 7
cog_rp = pitch_r(COGS[cog_i])
up_rp, low_rp = pitch_r(12), pitch_r(14)
U = (REAR.x + 0.034, REAR.z - 0.127)
L = (REAR.x - 0.018, REAR.z - 0.188)
KN = (REAR.x + 0.0626, REAR.z - 0.115)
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
    r = 0.0043 if inner else 0.0040
    lo, hi = (0.0028, 0.0037) if inner else (0.0039, 0.0048)
    out2 = stadium((p1 - p0).length, r)
    for s in (-1, 1):
        z0, z1 = (lo, hi) if s > 0 else (-hi, -lo)
        prism(plates, out2, p0, ex, ey, Y, z0, z1)
    cyl(rollers, p0 + Y * -0.0028, p0 + Y * 0.0028, 0.0039, seg=14)
    cyl(rollers, p0 + Y * -0.0052, p0 + Y * 0.0052, 0.0018, seg=10)
log("chain links", NL)

dr = B("Derailleur", "satin_black")
cage = hull2d(circle2d(0.0165, 32, U) + circle2d(0.0215, 32, L) + [(REAR.x - 0.058, REAR.z - 0.170)])
for s in (-1, 1):
    z0 = 0.0058 if s > 0 else -0.0078
    prism(dr, cage, Vector((0, CHAIN_Y, 0)), EX, EZ, Y, z0, z0 + 0.0020)
# cage arm from the knuckle down to the upper pulley (outer side)
sweep(dr, [Vector((KN[0], CHAIN_Y - 0.010, KN[1])), Vector((U[0], CHAIN_Y - 0.0085, U[1]))],
      lambda t: (0.003, 0.012, 3.0), n=12, ring=20)
pul = B("Pulleys", "anod_black")
for cxz, n_t, rp_ in ((U, 12, up_rp), (L, 14, low_rp)):
    c3 = Vector((cxz[0], CHAIN_Y, cxz[1]))
    annulus(pul, gear2d(n_t, rp_, d_in=0.0032, d_out=0.0020, per=8), circle2d(0.0075, n_t * 8), c3, EX, EZ, Y, -0.0014, 0.0014)
    cyl(B("Bolts", "red"), c3 + Y * -0.0098, c3 + Y * 0.0085, 0.0042, seg=20)
rel = lambda dx, dz, y: Vector((REAR.x + dx, y, REAR.z + dz))
# axle mount, outer and inner links, parallelogram body, cage knuckle, battery
lathe(dr, [(0.0063, -0.006), (0.0175, -0.006), (0.0175, 0.006), (0.0063, 0.006)], rel(0, 0, -0.085), Y, 48)
sweep(dr, [rel(-0.004, -0.006, -0.088), rel(-0.034, -0.045, -0.090), rel(-0.022, -0.085, -0.090),
           rel(0.030, -0.108, -0.089), rel(KN[0] - REAR.x, KN[1] - REAR.z, -0.088)],
      lambda t: (0.0055, smooth(0.024, 0.019, t), 3.2), n=60, ring=32)
sweep(B("DerailleurInner", "anod_black"), [rel(-0.004, -0.008, -0.073), rel(-0.026, -0.048, -0.074),
                                           rel(-0.012, -0.086, -0.074), rel(KN[0] - REAR.x - 0.01, KN[1] - REAR.z + 0.004, -0.073)],
      lambda t: (0.004, 0.012, 3.0), n=50, ring=24)
rbox(dr, rel(-0.010, -0.072, -0.080), (0.036, 0.022, 0.040), bevel=0.005)
rbox(B("DerailleurBattery", "anod_black"), rel(-0.036, -0.040, -0.094), (0.032, 0.012, 0.024), bevel=0.003)
kn3 = Vector((KN[0], 0, KN[1]))
cyl(dr, kn3 + Y * -0.093, kn3 + Y * (CHAIN_Y - 0.0078), 0.0195, seg=48)
lathe(B("DerailleurCap", "anod_black"), [(0.004, -0.096), (0.0185, -0.096), (0.0195, -0.093), (0.004, -0.093)], kn3, Y, 48)

# ============================================================ cockpit (Zipp SC stem 70 mm, SL-70 XPLR 44 cm, SRAM Force AXS)
log("cockpit")
STEM_C = HT_TOP + AXIS * 0.040
BAR = V(0.483, 0.6476)                      # bar centre, from the photo
stem = B("Stem", "anod_black")
lathe(stem, [(0.0145, -0.021), (0.0205, -0.021), (0.0208, 0.0), (0.0205, 0.021), (0.0145, 0.021)], STEM_C, AXIS, 64)
lathe(stem, [(0.002, 0.021), (0.0188, 0.021), (0.0182, 0.0245), (0.010, 0.0275), (0.002, 0.028)], STEM_C, AXIS, 48)
sdir = (BAR - STEM_C).normalized()
sweep(stem, [STEM_C + sdir * 0.012, lerp(STEM_C, BAR, 0.5), BAR - sdir * 0.014],
      lambda t: (smooth(0.0175, 0.0160, t), smooth(0.0190, 0.0175, t), 2.6), n=30, ring=40)
lathe(stem, [(0.0160, -0.026), (0.0205, -0.026), (0.0212, -0.020), (0.0212, 0.020), (0.0205, 0.026), (0.0160, 0.026)], BAR, Y, 64)
for yb in (-0.017, 0.017):
    for zb in (-0.010, 0.010):
        p = BAR + sdir * 0.020 + Vector((0, yb, zb))
        cyl(B("Bolts", "alloy"), p, p + sdir * 0.004, 0.0035, seg=16)
for k in (-1, 1):
    p = STEM_C - sdir * 0.020 + AXIS * (k * 0.008)
    cyl(B("Bolts", "alloy"), p + Y * -0.022, p + Y * 0.022, 0.0032, seg=16)

sweep(B("BarCenter", "carbon"), [BAR + Y * -0.072, BAR + Y * 0.072],
      lambda t: (smooth(0.0125, 0.0159, (0.5 - abs(t - 0.5)) * 6), smooth(0.0125, 0.0159, (0.5 - abs(t - 0.5)) * 6), 2.0),
      n=60, ring=40, up=Vector((1, 0, 0)))
# side-view path traced off the photo; width 44 cm at the hoods, 25-degree flare to ~55 cm at the drops
BAR_SIDE = [(0.483, 0.060, 0.6476), (0.485, 0.150, 0.6476), (0.503, 0.195, 0.6472), (0.536, 0.214, 0.6441),
            (0.5642, 0.222, 0.6193), (0.5748, 0.232, 0.5840), (0.5642, 0.248, 0.5486), (0.5359, 0.262, 0.5274),
            (0.4475, 0.275, 0.5288)]
def tape_mod(t, a, s):
    ph = (s / 0.030 - a / TAU) % 1.0
    return 1.0 + 0.045 * math.exp(-((ph - 0.5) / 0.08) ** 2)
# Force AXS hood: stations (x, top z, bottom z, half width) traced off the photo
HOOD = [(0.512, 0.661, 0.634, 0.0135), (0.540, 0.673, 0.628, 0.0150), (0.570, 0.691, 0.623, 0.0158),
        (0.595, 0.708, 0.624, 0.0150), (0.612, 0.719, 0.640, 0.0125), (0.624, 0.716, 0.668, 0.0095),
        (0.631, 0.703, 0.684, 0.0065)]
def hood_prof(t):
    u = t * (len(HOOD) - 1)
    k = min(int(u), len(HOOD) - 2)
    f = u - k
    a, b = HOOD[k], HOOD[k + 1]
    return ((a[3] + (b[3] - a[3]) * f), ((a[1] - a[2]) + ((b[1] - b[2]) - (a[1] - a[2])) * f) / 2, 2.3)
for s in (-1, 1):
    sweep(B("BarTape", "tape"), [Vector((x, s * y, z)) for x, y, z in BAR_SIDE],
          lambda t: (0.0142, 0.0142, 2.0), n=260, ring=40, up=Vector((0, 0, 1)), mod=tape_mod)
    end = Vector(BAR_SIDE[-1]); end.y *= s
    prev = Vector(BAR_SIDE[-2]); prev.y *= s
    d = (end - prev).normalized()
    cyl(B("BarPlugs", "anod_black"), end - d * 0.002, end + d * 0.003, 0.0146, seg=32)
    sweep(B("Hoods", "hood"), [Vector((x, s * 0.214, (top + bot) / 2)) for x, top, bot, _ in HOOD],
          hood_prof, n=60, ring=48)
    # brake lever blade (curved, stands proud of the drop) + shift paddle behind it
    sweep(B("Levers", "gloss_black"), [Vector((x, s * y, z)) for x, y, z in ((0.627, 0.219, 0.692), (0.6384, 0.221, 0.6759),
                                                                              (0.6490, 0.222, 0.6335), (0.6455, 0.224, 0.5911),
                                                                              (0.6561, 0.226, 0.5557))],
          lambda t: (0.0050, smooth(0.0095, 0.0065, t), 2.8), n=60, ring=28)
    sweep(B("Paddles", "anod_black"), [Vector((x, s * 0.214, z)) for x, z in ((0.628, 0.668), (0.634, 0.635), (0.632, 0.600))],
          lambda t: (0.0030, smooth(0.0100, 0.0075, t), 3.0), n=30, ring=20)

# brake hoses: out from under the tape by the stem, down in front of the head tube
hose = B("Hoses", "gloss_black")
fl = V(FRONT.x, FRONT.z, 0.060)
sweep(hose, [Vector((0.49, 0.060, 0.636)), Vector((0.522, 0.075, 0.590)), Vector((0.518, 0.072, 0.520)),
             Vector((0.495, 0.066, 0.462)), fl + AXIS * 0.31 - FWD * 0.026 + Y * 0.008,
             fl + AXIS * 0.16 - FWD * 0.028 + Y * 0.006, cf + cf_t * 0.035 + Y * 0.008],
      lambda t: (0.0030, 0.0030, 2.0), n=120, ring=12)
sweep(hose, [Vector((0.49, -0.060, 0.636)), Vector((0.520, -0.075, 0.585)), Vector((0.495, -0.055, 0.545)),
             HT_TOP - AXIS * 0.03 + FWD * 0.026 + Y * -0.008],
      lambda t: (0.0030, 0.0030, 2.0), n=60, ring=12)
sweep(hose, [cr - cr_t * 0.035 + Y * 0.008, cr - cr_t * 0.06 + Vector((0, 0.012, 0.02)), V(REAR.x + 0.14, REAR.z - 0.004, 0.064)],
      lambda t: (0.0030, 0.0030, 2.0), n=30, ring=12)

# RockShox Reverb AXS XPLR 27.2, in line with the 74-degree seat tube
POST_TOP = on_st(0.688)
post = B("Seatpost", "anod_black")
cyl(post, ST_TOP - ST_DIR * 0.03, on_st(0.577), 0.0136, seg=48)
lathe(post, [(0.0110, 0.0), (0.0148, 0.0), (0.0148, 0.007), (0.0110, 0.009)], on_st(0.577), ST_DIR, 48)
cyl(B("DropperStanchion", "stanchion"), on_st(0.580), POST_TOP - ST_DIR * 0.006, 0.0115, seg=48)
rbox(post, POST_TOP + Vector((0, 0, 0.003)), (0.050, 0.034, 0.016), bevel=0.005)
for xo in (-0.018, 0.018):
    cyl(B("Bolts", "alloy"), POST_TOP + Vector((xo, 0, -0.010)), POST_TOP + Vector((xo, 0, 0.012)), 0.0032, seg=12)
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

os.makedirs(MASTER, exist_ok=True)
def select_bike():
    for o in scene.objects:
        o.select_set(o in BIKE or o == root)
select_bike()
full = os.path.join(MASTER, "gravel-bike-full.glb")
bpy.ops.export_scene.gltf(filepath=full, export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
log("exported", full, os.path.getsize(full) // 1_000_000, "MB")

# ============================================================ studio + renders
def studio():
    floor_z = min(FRONT.z, REAR.z) - 0.3595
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
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = look; break
        except Exception:
            pass

VIEWS = {
    "side": ((0.127, -6.0, 0.36), (0.127, 0, 0.36), 85),
    "three_quarter": ((2.3, -2.9, 1.05), (0.13, 0, 0.30), 60),
    "drivetrain": ((-0.10, -1.05, 0.15), (-0.22, -0.05, -0.01), 50),
    "cockpit": ((1.20, -0.80, 1.00), (0.53, 0, 0.62), 55),
    "seat": ((0.10, -1.10, 0.85), (-0.17, 0, 0.62), 55),
}
def render(names, suffix=""):
    cam_d = bpy.data.cameras.get("C") or bpy.data.cameras.new("C")
    cam = scene.objects.get("C")
    if cam is None:
        cam = bpy.data.objects.new("C", cam_d); scene.collection.objects.link(cam)
    scene.camera = cam
    for name in names:
        loc, tgt, lens = VIEWS[name]
        cam_d.lens = lens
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
    render(list(VIEWS))

# ============================================================ web version
ratio = min(1.0, WEB_TRIS / total)
log("decimate ratio", round(ratio, 3))
for o in BIKE:
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris > 4000 and ratio < 1:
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
