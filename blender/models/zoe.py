# Zoë, Kevan's blue merle Australian Shepherd (KEV-562). Not a kit.py object: she is soft, so her body is grown
# from smoothly blended muscles instead of assembled from parts, and her coat is written out as fur roots
# (place, direction, length, colour) that src/scenes/zoe-fur.ts turns into strands in the browser.
#   Blender -b -P blender/models/zoe.py -- --out public/models/zoe.bin
# Game units: 1 = about 0.92 m. Nose at +x, up = y, her right side = +z, paws on y = 0. The joints carry the names
# zoe-rig.ts uses, so the movement Kevan approved can drive her. Coat map: blender/maps/zoe_coat.py.
import bpy, bmesh, sys, os, json, base64, struct
import numpy as np
import openvdb
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[argv.index("--out") + 1]
rng = np.random.default_rng(562)
A = lambda *v: np.array(v, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def seat(p): q = p.copy(); q[:, 0] = np.where(p[:, 0] > 0.05, 0.05 + (p[:, 0] - 0.05) * 0.80, p[:, 0]); return q * HS + HEAD      # head frame -> her body, muzzle drawn in to the breed's length
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t):                                          # colours and directions are rows of three; t is one number per row
    if np.ndim(t) and (np.ndim(a) == 2 or np.ndim(b) == 2 or np.shape(a) == (3,)): t = t[..., None]
    return a + (b - a) * t

# ---------------------------------------------------------------- joints
HEAD, HS = A(0.362, 0.640, 0), 1.20                         # middle of her skull, and how much bigger than drawn below
J = {"body": A(0, 0, 0), "spine": A(-0.05, 0.45, 0), "chest": A(0.12, 0.47, 0), "neck": A(0.205, 0.49, 0), "head": A(0.318, 0.618, 0)}
PARENT = {"body": None, "spine": "body", "chest": "spine", "neck": "chest", "head": "neck", "earL": "head", "earR": "head", "tail": "body", "tail2": "tail", "tail3": "tail2"}
for s, z in (("L", -1), ("R", 1)):
    J["ear" + s] = HEAD + HS * A(-0.018, 0.040, 0.043 * z)
    J.update({f"front{s}": A(0.185, 0.40, 0.066 * z), f"front{s}2": A(0.150, 0.262, 0.072 * z), f"front{s}3": A(0.166, 0.105, 0.068 * z), f"front{s}Pad": A(0.190, 0.032, 0.068 * z),
              f"hind{s}": A(-0.195, 0.435, 0.058 * z), f"hind{s}2": A(-0.148, 0.285, 0.070 * z), f"hind{s}3": A(-0.262, 0.148, 0.066 * z), f"hind{s}Pad": A(-0.226, 0.030, 0.066 * z)})
    for l, up in (("front", "chest"), ("hind", "body")):
        PARENT.update({f"{l}{s}": up, f"{l}{s}2": f"{l}{s}", f"{l}{s}3": f"{l}{s}2", f"{l}{s}Pad": f"{l}{s}3"})
TAIL = np.array([A(-0.262, 0.497, 0), A(-0.325, 0.445, 0), A(-0.372, 0.365, 0), A(-0.400, 0.275, 0), A(-0.425, 0.205, 0)])
J.update({"tail": TAIL[0], "tail2": A(-0.345, 0.417, 0), "tail3": A(-0.388, 0.315, 0)})
BONES = list(PARENT); BI = {n: i for i, n in enumerate(BONES)}

NECK, NECKLEN = A(0.185, 0.448, 0), 0.211; UPNECK = unit(A(0.133, 0.164, 0))

# ---------------------------------------------------------------- blended shapes: signed distance, minus = inside
def ball(c, r, tilt=0.0):                                   # ellipsoid, tilted in the side view
    c, r = A(*c), A(*r); ca, sa = np.cos(tilt), np.sin(tilt)
    def f(p):
        q = p - c; q = np.stack([q[:, 0] * ca + q[:, 1] * sa, -q[:, 0] * sa + q[:, 1] * ca, q[:, 2]], 1)
        k = np.linalg.norm(q / r, axis=1); g = np.linalg.norm(q / (r * r), axis=1)
        return np.where(g > 1e-9, k * (k - 1) / np.maximum(g, 1e-9), -r.min())
    return f
def limb(a, b, ra, rb, flat=1.0):                           # tapered rod with round ends; flat < 1 = thinner across
    a, b = A(*a), A(*b)
    def f(p):
        mid = a + (b - a) * np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None]
        q = p.copy(); q[:, 2] = mid[:, 2] + (p[:, 2] - mid[:, 2]) / flat
        t = np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        return (np.linalg.norm(q - a - t[:, None] * (b - a), axis=1) - (ra + (rb - ra) * t)) * min(1, flat ** 0.5)
    return f
def join(d, e, k): h = np.clip(0.5 + 0.5 * (d - e) / k, 0, 1); return d + (e - d) * h - k * h * (1 - h)
def carve(d, e, k=0.002): return -join(-d, e, k)
def total(shapes, p):
    d = None
    for f, k in shapes: e = f(p); d = e if d is None else join(d, e, k)
    return d

trunk = [
    (ball((0.070, 0.387, 0), (0.190, 0.154, 0.102), 0.05), 0.02), (ball((0.195, 0.388, 0), (0.108, 0.128, 0.092), -0.25), 0.05),
    (ball((-0.085, 0.422, 0), (0.175, 0.108, 0.086), -0.03), 0.06), (ball((-0.200, 0.446, 0), (0.096, 0.088, 0.086), -0.25), 0.05),
    (ball((0.135, 0.484, 0), (0.110, 0.062, 0.054), 0.05), 0.05), (limb((0.185, 0.448, 0), (0.318, 0.612, 0), 0.100, 0.066, 0.94), 0.05),
    (limb((0.262, 0.42, 0), (0.340, 0.590, 0), 0.058, 0.046), 0.05)]
legs = {}
for s, z in (("L", -1), ("R", 1)):
    toes = lambda x, w: [(ball((x + dx, 0.0165, (w + o) * z), (0.0195, 0.0150, 0.0092)), 0.006) for o, dx in ((-0.0195, -0.005), (-0.0065, 0.003), (0.0065, 0.003), (0.0195, -0.005))]
    legs["front" + s] = [
        (limb((0.145, 0.475, 0.058 * z), (0.222, 0.360, 0.070 * z), 0.050, 0.046, 0.7), 0.04), (limb((0.215, 0.360, 0.070 * z), (0.150, 0.270, 0.072 * z), 0.046, 0.036, 0.8), 0.03),
        (limb((0.150, 0.270, 0.072 * z), (0.166, 0.115, 0.068 * z), 0.0345, 0.0205), 0.025), (ball((0.1665, 0.108, 0.068 * z), (0.0225, 0.022, 0.0215)), 0.012),
        (limb((0.167, 0.105, 0.068 * z), (0.180, 0.042, 0.068 * z), 0.0195, 0.0195), 0.012), (ball((0.190, 0.024, 0.068 * z), (0.030, 0.0235, 0.0265)), 0.014)] + toes(0.211, 0.068)
    legs["hind" + s] = [
        (limb((-0.200, 0.440, 0.046 * z), (-0.165, 0.310, 0.066 * z), 0.080, 0.048, 0.62), 0.045), (ball((-0.148, 0.288, 0.069 * z), (0.036, 0.040, 0.029)), 0.03),
        (limb((-0.155, 0.285, 0.070 * z), (-0.252, 0.160, 0.066 * z), 0.040, 0.0180, 0.85), 0.03), (ball((-0.268, 0.154, 0.066 * z), (0.0195, 0.0215, 0.0165)), 0.014),
        (limb((-0.264, 0.148, 0.066 * z), (-0.246, 0.042, 0.066 * z), 0.0185, 0.0175), 0.012), (ball((-0.230, 0.022, 0.066 * z), (0.029, 0.0215, 0.0245)), 0.014)] + toes(-0.210, 0.066)
tail = [(limb(TAIL[i], TAIL[i + 1], 0.024 - 0.0035 * i, 0.0205 - 0.0035 * i), 0.012) for i in range(4)]
body_shapes = trunk + [x for l in legs.values() for x in l] + tail
def body_d(p):                                              # each leg blends into the trunk, never into its neighbour
    d = out = total(trunk, p)
    for l in legs.values(): out = np.minimum(out, join(d, total(l, p), 0.028))
    return out

# Her head, measured from the middle of the skull. Everything below is in that frame.
EYE_R = 0.0127
EYES = {1: A(0.0515, 0.0088, 0.0312), -1: A(0.0515, 0.0088, -0.0312)}
GAZE = {z: unit(A(1, 0.05, 0.34 * z)) for z in (1, -1)}
LOOK = {z: unit(A(1, 0.05, 0.50 * z)) for z in (1, -1)}                 # her lids sit on the sides of the head, her pupils look ahead
def frame_of(z): g = GAZE[z]; side = unit(np.cross(A(0, 1, 0), g)) * z; return g, side, np.cross(g, side) * z    # forward, outward, up
MOUTH = [A(0.1290, -0.0345, 0), A(0.1200, -0.0385, 0.0160), A(0.1000, -0.0425, 0.0255), A(0.0740, -0.0435, 0.0310), A(0.0520, -0.0390, 0.0330)]
def seg(p, a, b): t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1)
def mouth_d(p):                                             # along the front lip, then wherever the line crosses the side of the muzzle
    q = p * [1, 1, 0] + np.abs(p) * [0, 0, 1]; f = [1, 1, 0]
    side = np.min([seg(q * f, MOUTH[i] * f, MOUTH[i + 1] * f) for i in range(1, 4)], axis=0)
    return np.minimum(np.min([seg(q, MOUTH[i], MOUTH[i + 1]) for i in range(4)], axis=0), np.where(q[:, 2] > 0.012, side, 1))
both = lambda f: [f(1), f(-1)]
face = [
    (ball((-0.006, 0.006, 0), (0.073, 0.050, 0.060)), 0.02), (ball((-0.042, 0.016, 0), (0.040, 0.034, 0.040)), 0.03),
    *both(lambda z: (ball((-0.010, 0.022, 0.030 * z), (0.048, 0.0250, 0.0270)), 0.022)),
    *both(lambda z: (ball((0.002, -0.022, 0.039 * z), (0.050, 0.040, 0.0270)), 0.026)),
    *both(lambda z: (ball((0.010, -0.044, 0.028 * z), (0.050, 0.0210, 0.0190)), 0.020)),
    *both(lambda z: (ball((0.040, 0.0300, 0.0235 * z), (0.0215, 0.0160, 0.0195), -0.35), 0.014)),
    (limb((0.040, -0.004, 0), (0.1085, -0.0125, 0), 0.0340, 0.0250, 1.08), 0.022),
    (limb((0.060, 0.004, 0), (0.1220, -0.0030, 0), 0.0180, 0.0140, 1.0), 0.012),
    *both(lambda z: (ball((0.0960, -0.0245, 0.0150 * z), (0.0390, 0.0195, 0.0160), 0.05), 0.010)),
    *both(lambda z: (ball((0.054, -0.0190, 0.0215 * z), (0.034, 0.0190, 0.0135)), 0.014)),
    (limb((0.010, -0.040, 0), (0.0985, -0.0470, 0), 0.0310, 0.0165, 1.30), 0.008),
    (limb((-0.020, -0.012, 0), (-0.075, -0.075, 0), 0.056, 0.058, 0.92), 0.035)]                                  # stub of neck, so the head also stands alone
def head_d(p):
    d = total(face, p)
    for z in (1, -1):
        c = EYES[z]; g, side, up = frame_of(z); q = p - c; f, u, v = q @ g, q @ side, q @ up; r = np.linalg.norm(q, axis=1)
        d = carve(d, r - (EYE_R + 0.0002), 0.0015); d = join(d, np.maximum(r - (EYE_R + 0.0025), -(r - EYE_R - 0.0002)), 0.004)       # socket, then lids round it
        t = np.clip(u / 0.0118, -1, 1); top, low = 0.0070 * (1 - np.abs(t) ** 2.0) ** 0.75, 0.0054 * (1 - np.abs(t) ** 2.0) ** 0.8
        gap = np.maximum(np.maximum(v - 0.10 * u - top, -(v - 0.10 * u) - low), np.maximum(np.abs(u) - 0.0118, -f))
        d = np.maximum(d, -np.maximum(gap, r - EYE_R - 0.008))
    d = carve(d, nose_d(p, True) + 0.0008, 0.001)                                                                          # room for the nose
    return carve(d, np.maximum(mouth_d(p) - 0.0014, -d - 0.004), 0.0022)
NOSE = A(0.1415, -0.0010, 0)
def nose_d(p, solid=False):
    q = (p - NOSE) / 0.90; a = q * [1, 1, 0] + np.abs(q) * [0, 0, 1]
    d = total([(ball((-0.001, 0.0022, 0), (0.0130, 0.0092, 0.0128)), 0.004), (ball((0.0005, -0.0020, 0.0102), (0.0100, 0.0078, 0.0066)), 0.0045), (ball((0.0010, -0.0080, 0), (0.0095, 0.0085, 0.0062)), 0.005)], a)
    d = carve(d, 0.0085 - q[:, 0] - 0.30 * (q[:, 1] + 0.002), 0.0045)                                                # the flat front, leaning back at the top
    if solid: return 0.90 * d
    d = carve(d, limb((0.0100, -0.0017, 0.0073), (-0.0060, 0.0008, 0.0062), 0.0030, 0.0020)(a), 0.0010)                               # nostril
    d = carve(d, limb((0.0080, -0.0030, 0.0090), (0.0030, -0.0058, 0.0145), 0.0017, 0.0007)(a), 0.0012)              # and the slit that curls out from it
    return 0.90 * carve(d, limb((0.0105, 0.0010, 0), (0.0098, -0.0170, 0), 0.0008, 0.0010)(a), 0.0012)

def skin(field, lo, hi, step, faces, name):
    """Turn a blended shape into a mesh with about `faces` triangles."""
    n = [int(np.ceil((b - a) / step)) for a, b in zip(lo, hi)]; ax = [lo[i] + step * np.arange(n[i]) for i in range(3)]
    g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3); d = np.concatenate([field(c) for c in np.array_split(g, max(1, len(g) // 400000))])
    grid = openvdb.FloatGrid(1.0); grid.copyFromArray(np.clip(d.reshape(n), -4 * step, 4 * step).astype(np.float32))
    v, q = grid.convertToQuads(isovalue=0.0); me = bpy.data.meshes.new(name); me.from_pydata((v * step + lo).tolist(), [], q.tolist()); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, faces / (2 * len(q))); o.modifiers.new("t", "TRIANGULATE")
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    P = np.array([x.co[:] for x in me.vertices]); F = np.array([x.vertices[:] for x in me.polygons], int)
    e = 0.0006; N = unit(np.stack([field(P + e * np.eye(3)[i]) - field(P - e * np.eye(3)[i]) for i in range(3)], 1))
    c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    if (np.einsum("ij,ij->i", c, N[F].mean(1)) < 0).mean() > 0.5: F = F[:, ::-1]
    return P, N, F

# ---------------------------------------------------------------- ears: folded flaps, a flat sweep that bends over and down
def ear(z):
    c = np.array([(-0.020, 0.032, 0.034), (-0.020, 0.051, 0.046), (-0.013, 0.056, 0.060), (-0.002, 0.049, 0.0705), (0.004, 0.034, 0.0740), (0.007, 0.016, 0.0735), (0.007, 0.002, 0.0715)])
    w = np.array([0.028, 0.033, 0.035, 0.034, 0.029, 0.018, 0.004]); T = np.linspace(0, 6, 25); U = 14; P, F, path = [], [], c
    at = lambda a, t: np.array([np.interp(t, range(7), a[:, i]) for i in range(3)]) if a.ndim > 1 else np.interp(t, range(7), a)
    sm = lambda a, t: (at(a, max(t - .45, 0)) + at(a, t) * 2 + at(a, min(t + .45, 6))) / 4
    for t in T:
        d = unit(sm(c, min(t + .2, 6)) - sm(c, max(t - .2, 0))); wide = unit(A(1, -0.12, -0.30) - d * (A(1, -0.12, -0.30) @ d)); out = np.cross(d, wide); m = sm(c, t); hw = sm(w, t)
        if out @ A(0, 0.6, 1) < 0: out = -out
        for k in range(U): a = 2 * np.pi * k / U; P.append(m + wide * hw * np.cos(a) + out * (0.0032 * np.sin(a) - 0.010 * np.cos(a) ** 2 * (1 - t / 7)))
    for r in range(len(T) - 1):
        for k in range(U): a, b = r * U + k, r * U + (k + 1) % U; F += [(a, b, a + U), (b, b + U, a + U)]
    P = np.array(P) * [1, 1, 0.94 * z]; F = np.array(F); n = np.zeros_like(P); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    ring = P.reshape(len(T), U, 3); mid = ring.mean(1, keepdims=True).repeat(U, 1).reshape(-1, 3)
    for i in range(3): np.add.at(n, F[:, i], c)
    n = unit(n)
    if (np.einsum("ij,ij->i", n, P - mid)).mean() < 0: n, F = -n, F[:, ::-1]
    return P, n, F, np.repeat(T / 6, U), np.repeat([unit(sm(path, min(t + .3, 6)) - sm(path, max(t - .3, 0))) * [1, 1, z] for t in T], U, 0)

# ---------------------------------------------------------------- noise, for ragged edges
class Noise:
    def __init__(s, n=32): s.t = rng.random((n, n, n)); s.n = n
    def __call__(s, p):
        i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); r = 0
        for c in np.ndindex(2, 2, 2): r = r + np.prod(np.where(c, f, 1 - f), axis=1) * s.t[tuple((i + c).T % s.n)]
        return r * 2 - 1
noise = Noise(); fbm = lambda p, s: noise(p * s) * 0.6 + noise(p * s * 2.3 + 7) * 0.3 + noise(p * s * 5.1 + 3) * 0.15

# ---------------------------------------------------------------- her markings (sRGB)
hexc = lambda h: A(*[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
BLACK, SLATE, SILVER, PALE, WHITE, CREAM = map(hexc, ("18181b", "5f626a", "9c9fa7", "c4c6cb", "e9e5dd", "dccbb2"))
COPPER, RUST, LIP, LEATHER = map(hexc, ("a97b56", "7a5238", "1c1718", "262122"))
coat = json.load(open(os.path.join(HERE, "..", "maps", "zoe-coat.json")))
MAP = {k: np.frombuffer(base64.b64decode(coat[k]), np.uint8).reshape(coat["h"], coat["w"]) / 255 for k in coat if "_" in k}
def sample(k, x, y):
    u, v = np.clip((x - coat["x0"]) / coat["step"], 0, coat["w"] - 1.01), np.clip((y - coat["y0"]) / coat["step"], 0, coat["h"] - 1.01)
    i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; m = MAP[k]
    return (m[j, i] * (1 - a) + m[j, i + 1] * a) * (1 - b) + (m[j + 1, i] * (1 - a) + m[j + 1, i + 1] * a) * b
def ramp(m):                                                # 0 black .. 1 white
    stops, cols = [0, 0.17, 0.40, 0.62, 0.80, 1], np.array([BLACK, BLACK * 1.3, SLATE, SILVER, PALE, WHITE]); return np.stack([np.interp(m, stops, cols[:, i]) for i in range(3)], 1)
def back_y(x): return np.interp(x, [-0.32, -0.27, -0.2, -0.05, 0.1, 0.17, 0.2], [0.47, 0.50, 0.522, 0.530, 0.538, 0.545, 0.57])
def coat_color(p, group):
    x, y, z = p.T; e = fbm(p, 26) ; e2 = fbm(p + 5, 55)
    my, mx = np.clip(np.minimum(y, back_y(x) - 0.004), 0.265, 0.70), np.clip(x, -0.295, 0.275)
    right, left = (np.clip((sample(k + "_lum", mx, my) - a) / b, 0, 1) for k, a, b in (("right", 0.14, 0.47), ("left", 0.15, 0.49)))
    m = lerp(left, right, smooth(-0.022, 0.022, z + 0.02 * e))
    m = m * (1 - 0.22 * smooth(0.035, 0.0, np.abs(z)) * smooth(0.45, 0.52, y) * (x < 0.2)) + 0.02 * e2                 # darker along the spine
    m = np.minimum(m, np.interp(x, [-0.15, 0.0], [0.66, 0.72]) + 0.03 * e2)                                            # her haunches are pale grey, not white
    c = ramp(m)
    # white: collar right round the neck, chest, belly
    along = ((p - NECK) @ UPNECK) / NECKLEN; front = (p - NECK) @ unit(A(0.164, -0.133, 0))
    collar = smooth(0.50, 0.60, along + 0.55 * np.clip(front, -0.05, 0.12) / 0.1 + 0.10 * e)
    chest = smooth(0.205, 0.235, x + 0.35 * np.clip(0.40 - y, -0.1, 0.12) + 0.03 * e)
    belly = smooth(0.315, 0.295, y + 0.012 * e) * smooth(-0.13, -0.08, x)
    c = lerp(c, WHITE, np.clip(np.maximum.reduce([collar, chest, belly]), 0, 1))
    c = lerp(c, CREAM, 0.35 * smooth(-0.25, -0.30, x + 0.02 * e) * smooth(0.46, 0.38, y))                             # pale breeches
    fl = np.isin(group, ("frontL", "frontR")); hl = np.isin(group, ("hindL", "hindR")); t = group == "tail"
    c[fl] = lerp(c, WHITE, smooth(0.375, 0.335, y + 0.03 * e))[fl]
    cop = lerp(np.tile(COPPER, (len(p), 1)), RUST, np.clip(0.35 + 0.8 * e, 0, 0.7)); behind = smooth(-0.21, -0.25, x - 0.35 * (0.30 - y))
    h = lerp(c, cop, smooth(0.300, 0.262, y + 0.05 * np.clip(-0.17 - x, -0.05, 0.1) + 0.02 * e))
    h = lerp(h, np.tile(BLACK * 1.4, (len(p), 1)), smooth(0.02, 0.25, e2 + 0.1) * smooth(0.20, 0.25, y) * smooth(0.31, 0.27, y) * (np.abs(z) > 0.07) * 0.9)
    h = lerp(h, WHITE, smooth(0.092, 0.070, y + 0.012 * e)); c[hl] = h[hl]
    u = np.clip((0.505 - y) / 0.30, 0, 1); under = smooth(-0.004, 0.012, (p - TAIL[0]) @ unit(A(0.88, -0.47, 0)) - 0.02 * e)
    tc = ramp(np.clip(0.10 + 0.62 * smooth(0.10, 0.45, u + 0.16 * e) + 0.04 * e2, 0, 0.76)); c[t] = lerp(tc, lerp(CREAM, PALE, u), 0.85 * under)[t]
    return np.clip(c, 0, 1)
def spots(p, lst): return np.max([smooth(1.15, 0.8, np.linalg.norm((p - A(*c)) / A(*r), axis=1)) for c, r in lst], axis=0)
# Her face is traced from three photos (--trace FOLDER, upright copies): landmarks on the model and in the picture give where
# the camera stood; what is left over is stretched to fit. Kept as a small map, x along the head by angle round it.
FX, FT, AXIS, FILE = np.linspace(-0.05, 0.15, 101), np.linspace(-np.pi, np.pi, 193), -0.014, os.path.join(HERE, "..", "maps", "zoe-face.json")
MARK = lambda z: {"eye": EYES[z] + EYE_R * unit(A(1, 0.05, 0.3 * z)), "brow": A(0.053, 0.032, 0.0225 * z), "nostril": NOSE + A(0.0075, -0.0015, 0.0065 * z), "wing": NOSE + A(0.001, -0.002, 0.0150 * z), "ear": A(0.006, 0.042, 0.046 * z), "corner": A(0.052, -0.038, 0.034 * z), "jaw": A(-0.032, -0.052, 0.050 * z), "lip": A(0.100, -0.040, 0.023 * z)}
MID = {"tip": NOSE + A(0.0076, -0.001, 0), "nosetop": NOSE + A(0.004, 0.0100, 0), "nosebase": NOSE + A(0.0065, -0.0145, 0), "mouth": A(0.1290, -0.0355, 0), "crown": A(-0.012, 0.0565, 0)}
SHOTS = [  # file, how far away, first guess at the angle, how far back along the head to trust it, landmarks as fractions of the picture
    ("IMG_5290.jpg", 0.55, 0.0, 0.012, 1.0, lambda x, y: (0.12 + (x - 62) / 775 * 0.62, 0.17 + (y - 700) / 700 * 0.42),
        {"tip": (487, 1190), "nosetop": (487, 1122), "nosebase": (490, 1262), "mouth": (508, 1312), "crown": (500, 775), "eye+": (362, 1003), "eye-": (636, 979), "brow+": (395, 922), "brow-": (592, 915), "nostril+": (430, 1196), "nostril-": (545, 1190), "wing+": (406, 1180), "wing-": (567, 1175), "ear+": (300, 850), "ear-": (690, 815)}),
    ("IMG_3345.jpg", 1.6, 1.0, -0.015, 0.7, lambda x, y: (0.62 + (x - 956) / 788 * 0.30, 0.29 + y / 700 * 0.20),
        {"tip": (1655, 365), "nosetop": (1598, 322), "nosebase": (1632, 428), "crown": (1370, 68), "eye+": (1372, 243), "brow+": (1400, 194), "brow-": (1505, 178), "wing+": (1585, 358), "ear+": (1240, 125), "corner+": (1318, 425), "jaw+": (1140, 480)}),
    ("IMG_5669.jpg", 1.0, -0.8, -0.015, 0.7, lambda x, y: (0.55 + (x - 900) / 900 * 0.42, 0.40 + (y - 793) / 514 * 0.18),
        {"tip": (1062, 1118), "nosetop": (1098, 1062), "eye-": (1395, 938), "brow-": (1365, 886), "eye+": (1182, 860), "brow+": (1222, 822), "wing-": (1146, 1115), "ear-": (1475, 850), "lip-": (1235, 1190), "corner-": (1375, 1150)})]
def camera(q, dist):
    yaw, pitch, roll, f, cx, cy = q; d = A(np.cos(pitch) * np.cos(yaw), np.sin(pitch), np.cos(pitch) * np.sin(yaw)); right = unit(np.cross(-d, A(0, 1, 0))); up = np.cross(right, -d); c, s = np.cos(roll), np.sin(roll)
    right, up = right * c + up * s, up * c - right * s; mid = A(0.05, 0, 0); eye = mid + d * dist
    def look(p): e = p - eye; z = -(e @ d); return np.stack([cx + f * (e @ right) / z, cy - f * (e @ up) / z], 1)
    return look, eye
def trace(folder):
    X, T = np.meshgrid(FX, FT, indexing="ij"); x, t = X.ravel(), T.ravel(); axis = np.stack([x, np.full_like(x, AXIS), 0 * x], 1); ray = np.stack([0 * t, np.cos(t), np.sin(t)], 1); lo, hi = np.full(len(x), 0.0), np.full(len(x), 0.085)
    for _ in range(12): m = (lo + hi) / 2; ins = head_d(axis + ray * m[:, None]) < 0; lo, hi = np.where(ins, m, lo), np.where(ins, hi, m)
    P = axis + ray * lo[:, None]; e = 0.0012; N = unit(np.stack([head_d(P + e * np.eye(3)[i]) - head_d(P - e * np.eye(3)[i]) for i in range(3)], 1)); col, tot = np.zeros((len(P), 3)), np.zeros(len(P))
    for name, dist, yaw, back, trust, where, marks in SHOTS:
        im = bpy.data.images.load(os.path.join(folder, name)); W, H = im.size; a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(H, W, 4)[::-1, :, :3]
        pts = np.array([MID[k] if k in MID else MARK(1 if k[-1] == "+" else -1)[k[:-1]] for k in marks]); uv = np.array([where(*v) for v in marks.values()]) * [1, H / W]
        q = np.r_[yaw, 0.2, 0.0, 1.5, uv.mean(0)]; lam = 1e-2; err = lambda q: (camera(q, dist)[0](pts) - uv).ravel(); cur = err(q)
        for _ in range(200):
            Jm = np.stack([(err(q + 1e-5 * np.eye(6)[i]) - cur) / 1e-5 for i in range(6)], 1); B = Jm.T @ Jm; step = np.linalg.solve(B + lam * np.diag(np.diag(B) + 1e-9), -Jm.T @ cur); new = err(q + step)
            if new @ new < cur @ cur: q, cur, lam = q + step, new, lam * 0.5
            else: lam *= 3
        look, eye = camera(q, dist); m = look(pts); size = np.ptp(uv, axis=0).max(); U = lambda r2: np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-12)), 0); n = len(m)
        K = U((((m[:, None] - m[None]) / size) ** 2).sum(-1)) + np.eye(n) * 0.02; Q = np.c_[np.ones(n), m / size]; w = np.linalg.solve(np.block([[K, Q], [Q.T, np.zeros((3, 3))]]), np.r_[uv - m, np.zeros((3, 2))])
        g = look(P); g = g + U((((g[:, None] - m[None]) / size) ** 2).sum(-1)) @ w[:n] + np.c_[np.ones(len(g)), g / size] @ w[n:]
        k = 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): k = k + a[np.clip((g[:, 1] * W + dy * W * 0.0008).astype(int), 0, H - 1), np.clip((g[:, 0] * W + dx * W * 0.0008).astype(int), 0, W - 1)] / 9
        face = np.einsum("ij,ij->i", N, unit(eye - P)); ww = trust * smooth(0.12, 0.65, face) ** 2 * smooth(back, back + 0.018, x) * (1 if "3345" not in name else smooth(-0.034, -0.026, P[:, 1]))
        k = k / lerp(0.50, 1.0, smooth(-0.95, 0.20, N[:, 1]))[:, None]                                          # undersides were in shade in the photo
        ww = ww * smooth(-0.036, -0.029, P[:, 1] - 0.25 * np.clip(0.05 - x, 0, 0.1)) * smooth(0.0010, 0.0050, nose_d(P, True))
        whites = k[(ww > 0.3) & (np.abs(P[:, 2]) < 0.008) & (P[:, 0] > 0.06) & (P[:, 0] < 0.115) & (P[:, 1] > 0)]; white = np.median(whites, 0); k = k * (np.array([0.93, 0.915, 0.885]) / white)
        print("TRACE", name, "angle", q[:3].round(2), "miss", (np.linalg.norm(cur.reshape(-1, 2), axis=1).mean() / size).round(3), "white", white.round(2)); col += k * ww[:, None]; tot += ww
    col = np.clip(col / np.maximum(tot, 1e-6)[:, None], 0, 1); json.dump({"col": base64.b64encode((col * 255).astype(np.uint8).tobytes()).decode(), "w": base64.b64encode((np.clip(tot * 1.6, 0, 1) * 255).astype(np.uint8).tobytes()).decode()}, open(FILE, "w"))
def face_map():
    j = json.load(open(FILE)); g = (len(FX), len(FT)); C = np.frombuffer(base64.b64decode(j["col"]), np.uint8).reshape(*g, 3) / 255; W = np.frombuffer(base64.b64decode(j["w"]), np.uint8).reshape(*g, 1) / 255; M = np.concatenate([C, W], 2)
    def f(p):
        u = np.clip((p[:, 0] - FX[0]) / (FX[1] - FX[0]), 0, len(FX) - 1.01); v = np.clip((np.arctan2(p[:, 2], p[:, 1] - AXIS) - FT[0]) / (FT[1] - FT[0]), 0, len(FT) - 1.01); i, k = u.astype(int), v.astype(int); a, b = (u - i)[:, None], (v - k)[:, None]
        r = (M[i, k] * (1 - a) + M[i + 1, k] * a) * (1 - b) + (M[i, k + 1] * (1 - a) + M[i + 1, k + 1] * a) * b; return r[:, :3], r[:, 3]
    return f
FACEMAP = None
def head_color(p):
    """p from the middle of the skull."""
    x, y, z = p.T; a = np.abs(z); e = fbm(p + 3, 70); e2 = fbm(p + 11, 150); R = z > 0; q = np.stack([x, y, a], 1)
    m = np.where(R, 0.10, 0.20) + 0.50 * smooth(0.02, 0.45, fbm(p + 17, 48)) * smooth(0.02, 0.05, y + 0.02) + 0.07 * e2       # dark sides, marbled on top
    c = ramp(np.clip(m, 0.03, 0.72))
    cop = lerp(np.tile(COPPER, (len(p), 1)), RUST, np.clip(0.15 + 0.7 * e, 0, 0.5))
    edge = np.interp(x, [-0.06, -0.02, 0.02, 0.05, 0.075, 0.10], [-0.034, -0.026, -0.020, -0.014, -0.005, -0.003]); cheek = smooth(0.004, -0.004, y - edge + 0.011 * e) * smooth(-0.062, -0.040, x + 0.012 * e) * smooth(0.004, 0.012, a)
    c = lerp(c, cop, cheek)
    c = lerp(c, np.tile(BLACK * 1.3, (len(p), 1)), 0.9 * spots(q + 0.003 * e[:, None], [((0.026, -0.020, 0.052), (0.013, 0.012, 0.02))] if True else []) * np.where(R, 0.45, 1))   # dark mark on the cheek
    c = lerp(c, np.tile(BLACK * 1.15, (len(p), 1)), spots(q + 0.0015 * e[:, None], [((0.0485, 0.0075, 0.034), (0.022, 0.0135, 0.020)), ((0.020, 0.004, 0.050), (0.024, 0.010, 0.02))]))        # round the eyes
    c = lerp(c, cop, spots(q + 0.0012 * e[:, None], [((0.0530, 0.0300, 0.0235), (0.016, 0.0088, 0.0095))]))                  # eyebrows
    half = np.interp(x, [-0.08, -0.03, 0.02, 0.045, 0.062, 0.078, 0.092, 0.105], [0.034, 0.022, 0.0160, 0.0105, 0.0110, 0.0150, 0.022, 0.060])
    blaze = smooth(0.0022, -0.0022, a - half + 0.0060 * e - 0.0015 * e2 - 0.35 * np.clip(-0.018 - y, 0, 0.02) * (x > 0.07)) * (y > -0.02 - 5 * (x > 0.078))
    chin = np.maximum(smooth(-0.036, -0.041, y + 0.003 * e) * smooth(0.052, 0.074, x + 0.006 * e), smooth(-0.040, -0.052, y) * smooth(0.028, 0.016, a + 0.005 * e)); throat = smooth(-0.064, -0.078, y + 0.25 * np.clip(x, -0.1, 0.03) + 0.010 * e)     # copper covers the side of the jaw, white only shows under it
    nape = smooth(-0.052, -0.066, x + 0.10 * y + 0.006 * e)
    c = lerp(c, WHITE, np.clip(np.maximum.reduce([blaze, chin, throat, nape]), 0, 1))
    if FACEMAP is not None:                                 # her real face, where a photo saw it
        rag = np.stack([noise(p * 330 + 5), noise(p * 330 + 15), noise(p * 330 + 25)], 1) * 0.0034; k, w = FACEMAP(p + rag); w = w * smooth(0.0045, -0.0005, -y - 0.030)     # hair makes every edge ragged
        warm = smooth(0.18, 0.40, np.ptp(k, axis=1)); k = k * (1 - 0.16 * warm)[:, None]
        ring = np.min([np.linalg.norm(p - EYES[z], axis=1) for z in (1, -1)], axis=0) - EYE_R; c = lerp(c, k, w * smooth(0.0030, 0.0060, ring)); c = lerp(c, np.tile(BLACK * 1.2, (len(p), 1)), 0.85 * smooth(0.0068, 0.0034, ring))
        grey = 1 - np.ptp(c, axis=1) / np.maximum(c.max(1), 0.05); c = lerp(c, WHITE, 0.92 * smooth(0.48, 0.62, grey) * smooth(0.066, 0.082, x) * smooth(0.010, 0.018, ring))    # what is grey on her muzzle in the photos is mostly shade
        c = lerp(c, SLATE, 0.40 * smooth(0.0050, 0.0012, nose_d(p, True)) * smooth(-0.006, -0.014, y))
    return np.clip(c, 0, 1)
def ear_color(p, t, inner):
    e = fbm(p + 9, 60); c = ramp(np.clip(0.07 + 0.35 * smooth(0.15, 0.5, e) * (t < 0.55), 0, 0.5)); cop = lerp(np.tile(COPPER, (len(p), 1)), RUST, np.clip(0.4 + 0.6 * e, 0, 0.8))
    return lerp(c, cop, 0.6 * inner * smooth(0.95, 0.6, t))

# ---------------------------------------------------------------- which part a point is on, and which joints carry it
NAMES = np.array(["trunk", *legs, "tail"], object)
def groups(p): return NAMES[np.argmin([total(s, p) + b for s, b in ((trunk, 0), *((l, 0) for l in legs.values()))], axis=0)]
def carry(p):
    """Weights for every joint, by position: soft across the spine and wherever a leg or the tail leaves the body."""
    W = np.zeros((len(p), len(BONES))); x, y, z = p.T; dt = total(trunk, p); left = np.ones(len(p))
    for n, l in legs.items():
        front = n.startswith("front"); s = 1 if n[-1] == "R" else -1
        w = smooth(0.030, -0.030, total(l, p) - dt) * smooth(0.0, 0.03, z * s) * (smooth(0.46, 0.30, y) if front else smooth(0.50, 0.32, y)); w = np.maximum(w, (y < (0.24 if front else 0.255)) * (z * s > 0) * ((x > -0.02) == front))
        y1, y2, k = (0.262, 0.105, 0.035) if front else (0.285, 0.150, 0.032); q = y if front else y + 0.35 * np.clip(x + 0.2, -0.1, 0.06) * (y > 0.2)
        lo = smooth(y1 + k, y1 - k, q); ft = np.minimum(lo, smooth(y2 + 0.022, y2 - 0.022, y)); pad = ft * smooth(0.060, 0.030, y)
        for b, v in ((n, 1 - lo), (n + "2", lo - ft), (n + "3", ft - pad), (n + "Pad", pad)): W[:, BI[b]] += w * v
        left -= w
    left = np.clip(left, 0, 1); ws, wc = smooth(-0.17, 0.07, x), smooth(0.02, 0.20, x)
    along = ((p - NECK) @ UPNECK) / NECKLEN; wn = wc * smooth(0.10, 0.55, along); wh = wn * smooth(0.72, 1.02, along)
    for n, v in (("body", 1 - ws), ("spine", ws - wc), ("chest", wc - wn), ("neck", wn - wh), ("head", wh)): W[:, BI[n]] += left * v
    return W
def carry_tail(p):
    W = np.zeros((len(p), len(BONES))); u = np.clip(((p - TAIL[0]) @ unit(TAIL[4] - TAIL[0])) / np.linalg.norm(TAIL[4] - TAIL[0]), -1, 1); a, b = smooth(0.20, 0.46, u), smooth(0.53, 0.79, u)
    for n, v in (("tail", 1 - a), ("tail2", a - b), ("tail3", b)): W[:, BI[n]] = v
    return W
def one(n, k): W = np.zeros((n, len(BONES))); W[:, BI[k]] = 1; return W

# ---------------------------------------------------------------- how the coat lies: direction, length, clump width, lift
def flow(p, n, g):
    x, y, z = p.T; N = len(p); s = np.clip(z / 0.05, -1, 1); wob = np.stack([fbm(p + 21, 18), fbm(p + 31, 18), fbm(p + 41, 18)], 1) * 0.12
    side = np.clip(np.abs(z) / 0.08, 0, 1)
    d = np.stack([-np.ones(N), -0.15 - 0.95 * side * smooth(0.52, 0.36, y), 0.25 * s * side], 1)                           # back, turning down the sides
    along = ((p - NECK) @ UPNECK) / NECKLEN; nk = smooth(0.0, 0.5, along)
    d = lerp(d, np.stack([-0.45 + 0.5 * smooth(0.0, 0.08, x - 0.27 - 0.4 * (y - 0.5)), -np.ones(N), 0.35 * s], 1), nk)     # the ruff falls down the neck
    d = lerp(d, np.stack([-0.25 * np.ones(N), -np.ones(N), 0.1 * s], 1), smooth(0.24, 0.29, x) * (1 - nk))                 # chest
    L = 0.044 + 0.046 * smooth(0.40, 0.26, y) + 0.030 * nk + 0.030 * smooth(0.25, 0.30, x) * smooth(0.55, 0.45, y)
    lift = np.full(N, 0.23); wd = np.full(N, 0.0120)
    leg = np.isin(g, ("frontL", "frontR", "hindL", "hindR")); L[leg] = 0.044                                      # the belly fringe is the trunk's only
    fr, hi, t = np.isin(g, ("frontL", "frontR")), np.isin(g, ("hindL", "hindR")), g == "tail"
    low = smooth(0.33, 0.25, y)
    d[fr] = lerp(d, np.stack([-0.15 * np.ones(N), -np.ones(N), 0 * z], 1), low)[fr]; back = smooth(-0.2, -0.8, n[:, 0])
    L[fr] = (lerp(L, 0.016, low) + 0.058 * back * smooth(0.10, 0.17, y) * low)[fr]; d[fr, 0] -= (0.7 * back * low)[fr]; lift[fr] += (0.12 * back * low)[fr]          # feathers behind the front legs
    lo = smooth(0.30, 0.24, y)
    d[hi] = lerp(d, np.stack([-0.35 * np.ones(N), -np.ones(N), 0 * z], 1), smooth(0.44, 0.34, y))[hi]; L[hi] = (lerp(L, 0.014, smooth(0.36, 0.27, y)) + 0.040 * back * smooth(0.21, 0.30, y) + 0.012 * back * smooth(0.13, 0.17, y))[hi]; d[hi] = lerp(d, np.stack([-0.62 * np.ones(N), -0.78 * np.ones(N), 0 * z], 1), smooth(0.33, 0.27, y) * smooth(0.13, 0.17, y))[hi]; lift[hi] += (0.06 * back)[hi]   # breeches
    foot = smooth(0.10, 0.05, y); fast = fr | hi; lift[fast] = lerp(lift, 0.13, foot)[fast]; lift[fast] = lerp(lift, np.minimum(lift, 0.16 + 0.35 * back), np.maximum(low, lo))[fast]; L[fast] = lerp(L, 0.0105, foot)[fast]; wd[fast] = lerp(wd, 0.0052, np.maximum(low * 0.8, foot))[fast]
    toe = fast & (y < 0.045); d[toe] = np.stack([np.ones(N), -0.75 * np.ones(N), 0.1 * s], 1)[toe]
    u = np.clip((0.505 - y) / 0.30, 0, 1); ax = unit(np.stack([np.interp(u, [0, .5, 1], [-0.8, -0.45, -0.35]), np.interp(u, [0, .5, 1], [-0.7, -0.95, -1]), 0 * u], 1))
    un = np.clip(n @ unit(A(0.88, -0.47, 0)), -1, 1); hang = smooth(-0.5, 0.6, un); ends = np.sin(np.pi * np.clip(0.12 + 0.70 * u, 0, 1))
    d[t] = (ax + n * (0.10 + 0.60 * hang)[:, None])[t]; L[t] = (0.034 + (0.026 + 0.098 * hang) * ends)[t]; lift[t] = (0.12 + 0.60 * hang)[t]; wd[t] = 0.0085            # the plume: long hair falls from its underside
    return d + wob, L, wd, lift
def head_flow(p, n):
    x, y, z = p.T; N = len(p); s = np.sign(z); a = np.abs(z); wob = np.stack([fbm(p + 21, 45), fbm(p + 31, 45), fbm(p + 41, 45)], 1) * 0.12
    d = np.stack([-np.ones(N), 0.25 * smooth(0.03, 0.06, x) * smooth(-0.02, 0.0, y) - 0.95 * smooth(0.02, -0.03, y) * smooth(0.09, 0.03, x), 0.55 * s * smooth(0.012, 0.03, a)], 1)
    L = np.interp(x, [-0.08, -0.05, 0.0, 0.035, 0.06, 0.10, 0.14], [0.050, 0.030, 0.0185, 0.0125, 0.0092, 0.0070, 0.0055])
    cheek = smooth(0.0, -0.03, y) * smooth(0.055, 0.0, x); L += 0.034 * cheek + 0.030 * smooth(0.005, -0.025, x) * smooth(0.018, 0.035, a) + 0.003 * smooth(0.075, 0.05, x); wd = np.interp(L, [0.006, 0.012, 0.03, 0.05], [0.0044, 0.0056, 0.0095, 0.0130]); lift = 0.17 + 0.20 * cheek
    for z in (1, -1):                                       # hair fans out from the eye, never across it
        q = p - EYES[z]; r = np.linalg.norm(q, axis=1); near = smooth(0.030, 0.016, r); d = lerp(d + wob * 0, unit(d) * 0.6 + q / r[:, None] * 1.1, near); wob = wob * (1 - near)[:, None]
    return d + wob, L, wd, lift
def ear_flow(p, n, t, run):
    N = len(p); edge = np.abs(n[:, 0]); wob = np.stack([fbm(p + 21, 60), fbm(p + 31, 60), fbm(p + 41, 60)], 1) * 0.15
    return run + A(-0.30, -0.10, 0) + wob, 0.016 + 0.006 * smooth(0.2, 0.5, t) + 0.018 * edge * smooth(0.30, 0.6, t), np.full(N, 0.0072), 0.08 + 0.10 * edge

def roots(P, N, F, density):
    """Scatter roots over the triangles, evenly: a candidate too close to a kept one is dropped. density(p) = spacing."""
    c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ar = np.linalg.norm(c, axis=1) / 2; sp = density(P[F].mean(1)); w = ar / sp ** 2
    k = rng.choice(len(F), int(w.sum() * 5), p=w / w.sum()); b = rng.random((len(k), 2)); b = np.where(b.sum(1, keepdims=True) > 1, 1 - b, b); b = np.c_[1 - b.sum(1), b]
    p = (P[F[k]] * b[..., None]).sum(1); n = unit((N[F[k]] * b[..., None]).sum(1)); v = F[k][np.arange(len(k)), b.argmax(1)]; r = density(p) * 0.80; cell = r.max(); seen, keep = {}, []
    for i, q in enumerate(p):
        key = tuple(np.floor(q / cell).astype(int)); ok = True
        for o in np.ndindex(3, 3, 3):
            for j in seen.get((key[0] + o[0] - 1, key[1] + o[1] - 1, key[2] + o[2] - 1), ()):
                if ((p[j] - q) ** 2).sum() < r[i] ** 2: ok = False; break
            if not ok: break
        if ok: seen.setdefault(key, []).append(i); keep.append(i)
    return p[keep], n[keep], v[keep], np.c_[k, b[:, 1:]][keep]          # last: triangle, and where in it

# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
if "--trace" in argv: trace(argv[argv.index("--trace") + 1])
if os.path.exists(FILE): FACEMAP = face_map()
SKIN, FUR = [], []; base = tris = 0                              # rows of arrays
def add(P, N, F, C, rough, W, tag, pile=None):                # pile = (direction, length) of the short dense fur that covers the skin
    global base, tris
    pile = pile or (N, np.zeros(len(P))); tris += len(F)
    SKIN.append((P, N, C, np.broadcast_to(rough, len(P)), W, np.full(len(P), tag), F + base, *pile)); base += len(P); return tris - len(F)
def lay(n, d, lift): d = unit(d - n * np.einsum("ij,ij->i", d, n)[:, None]); return unit(d + n * np.broadcast_to(lift, len(n))[:, None])
def comb(p, n, d, L, wd, lift, C, v, t0, tag, jitter=0.11, raw=False):
    d = d if raw else lay(n, d, lift); v = v + [t0, 0, 0]; k = 1 + (jitter * (1 - 0.7 * C.min(1)) * rng.normal(size=len(p)))[:, None]
    FUR.append((p, d, L * rng.uniform(0.75, 1.2, len(p)), wd, np.clip(C * k, 0, 1), v, np.full(len(p), tag)))
BODY, FACE, EARS, SNOUT = 0, 1, 2, 3
P, N, F = skin(body_d, A(-0.46, -0.004, -0.13), A(0.44, 0.76, 0.13), 0.004, 13000, "body")
g = groups(P); d, L, wd, lift = flow(P, N, g); t0 = add(P, N, F, coat_color(P, g), 0.9, carry(P), BODY, (lay(N, d, lift + 0.35), np.minimum(L * 0.6, 0.0080) * smooth(0.001, 0.008, P[:, 1])))
near = lambda p: np.where((p[:, 1] < 0.24) & (p[:, 0] > -0.3), 0.0066, np.where(p[:, 0] < -0.3, 0.0058, 0.0072))
hide = lambda p: np.linalg.norm((p - HEAD) / [1, 1, 1], axis=1) > 0.050 * HS
p, n, v, at = roots(P, N, F, near); g = groups(p); d, L, wd, lift = flow(p, n, g); k = (L > 0.0185) & hide(p)                   # long hair only where hers is long
p, n, d, L, wd, lift, g, at = p[k], n[k], d[k], L[k], wd[k], lift[k], g[k], at[k]; d = lay(n, d, lift)
for _ in range(6):                                          # no tuft may stick out: where its end is too far off the body, press it down and shorten it
    off = body_d(p + d * L[:, None]); room = 0.006 + np.where(g == "trunk", 0.30 + 0.35 * smooth(0.36, 0.28, p[:, 1]), 0.30) * L; far = off > room
    L = np.where(far, L * 0.90, L); d = np.where(far[:, None], unit(d - 0.12 * n), d)
comb(p, n, d, L, wd, np.zeros(len(p)), coat_color(p, g), at, t0, BODY, raw=True)
P, N, F = skin(lambda p: total(tail, p), A(-0.47, 0.17, -0.05), A(-0.21, 0.55, 0.05), 0.003, 1800, "tail"); g = np.full(len(P), "tail", object); d, L, wd, lift = flow(P, N, g)
t0 = add(P, N, F, coat_color(P, g), 0.9, carry_tail(P), BODY, (lay(N, d, np.minimum(lift, 0.3) + 0.3), np.full(len(P), 0.0085)))
p, n, v, at = roots(P, N, F, lambda p: np.full(len(p), 0.0036)); g = np.full(len(p), "tail", object); comb(p, n, *flow(p, n, g), coat_color(p, g), at, t0, BODY)
P, N, F = skin(head_d, A(-0.125, -0.13, -0.075), A(0.155, 0.075, 0.075), 0.0016, 17000, "head"); HP, HN = P, N
d = mouth_d(P); snout = smooth(0.0010, -0.0002, nose_d(P, True)); lids = np.min([np.linalg.norm(P - EYES[z], axis=1) for z in (1, -1)], axis=0) - EYE_R; dark = np.maximum(smooth(0.0022, 0.0010, d), smooth(0.0040, 0.0028, lids)); C = lerp(head_color(P), np.tile(LIP, (len(P), 1)), np.maximum(dark, snout))
fd, L, wd, lift = head_flow(P, N); short = np.minimum(L * 0.85, 0.0105) * smooth(0.0020, 0.0085, lids) * smooth(0.0008, 0.0036, d) * smooth(0.0004, 0.0050, nose_d(P, True))       # nothing at the lids, lips and nose
t0 = add(seat(P), N, F, C, lerp(0.85, 0.62, dark), one(len(P), "head"), FACE, (lay(N, fd, lift + 0.30), short * HS))
p, n, v, at = roots(P, N, F, lambda p: np.interp(p[:, 0], [-0.07, -0.02, 0.04, 0.09], [0.0062, 0.0044, 0.0038, 0.0042])); d, L, wd, lift = head_flow(p, n)
lid = np.min([np.linalg.norm(p - EYES[z], axis=1) for z in (1, -1)], axis=0) - EYE_R; k = (L > 0.0078) & (lid > 0.0085) & (mouth_d(p) > 0.004); comb(seat(p[k]), n[k], d[k], L[k] * HS, wd[k] * HS, lift[k], head_color(p[k]), at[k], t0, FACE, 0.05)
P, N, F = skin(nose_d, NOSE - 0.024, NOSE + 0.024, 0.0006, 4200, "nose"); q = (P - NOSE) / 0.90; q[:, 2] = np.abs(q[:, 2]); hole = np.maximum(smooth(1.0, 1.35, seg(q, A(0.0070, -0.0017, 0.0073), A(-0.0060, 0.0008, 0.0062)) / 0.0031), 0); add(seat(P), N, F, np.tile(LEATHER, (len(P), 1)) * hole[:, None], 1 - 0.60 * hole, one(len(P), "head"), SNOUT)
def whisker(root, d, sag, length, w, col):                    # a thin three-sided hair that bends back and tapers to nothing
    T = np.linspace(0, 1, 8); c = root + length * (T[:, None] * d + (T ** 2)[:, None] * sag); u = unit(np.cross(d, A(0.1, 1, 0.2))); v = np.cross(d, u); P = []
    for t, q in zip(T, c): P += [q + (w * (1 - 0.88 * t)) * (u * np.cos(a) + v * np.sin(a)) for a in (0, 2.094, 4.189)]
    F = [f for i in range(7) for k in range(3) for a, b in ((i * 3 + k, i * 3 + (k + 1) % 3),) for f in ((a, b, a + 3), (b, b + 3, a + 3))]
    P = np.array(P); add(seat(P), unit(P - np.repeat(c, 3, 0)), np.array(F), np.tile(col, (len(P), 1)), 0.45, one(len(P), "head"), FACE)
def on_face(x, y, z): k = np.argmin(((HP - A(x, y, 0)) ** 2)[:, :2].sum(1) + 9 * (HP[:, 2] * z < 0.008)); return HP[k], HN[k]
for z in (1, -1):
    for row, (y, xs) in enumerate(((-0.0100, (0.082, 0.093, 0.104)), (-0.0165, (0.076, 0.087, 0.098, 0.109)), (-0.0235, (0.080, 0.091, 0.102, 0.112)))):
        for x in xs:
            q, m = on_face(x + rng.normal() * 0.0012, y + rng.normal() * 0.0008, z); L = rng.uniform(0.75, 1.15) * np.interp(x, [0.076, 0.112], [0.058, 0.030])
            whisker(q, unit(m * 0.9 + A(-0.10, -0.10 - 0.14 * row, 0) + rng.normal(size=3) * 0.10), A(-0.42, -0.16, 0), L, 0.00036, hexc("2a2627") if rng.random() < 0.22 else hexc("f4f1ea"))
    for x, y, L in ((0.050, 0.030, 0.026), (0.044, 0.033, 0.031), (0.057, 0.029, 0.020)):          # brows
        q, m = on_face(x, y, z); whisker(q, unit(m * 0.8 + A(0.05, 0.9, 0) + rng.normal(size=3) * 0.10), A(-0.45, 0.05, 0.1 * z), L * 0.8, 0.00018, hexc("4a4446"))
    for x, y in ((0.018, -0.026), (0.024, -0.034), (0.085, -0.050)):                                # cheek and chin
        q, m = on_face(x, y, z); whisker(q, unit(m + A(-0.1, -0.2, 0)), A(-0.3, -0.3, 0), 0.034, 0.00030, hexc("e8e2d8"))
for z, name in ((1, "earR"), (-1, "earL")):
    P, N, F, t, run = ear(z); inner = lambda p, n: smooth(-0.1, -0.7, n @ A(0, 0.5, 0.85 * z)); W = one(len(P), "head") * (1 - smooth(0.05, 0.4, t))[:, None] + one(len(P), name) * smooth(0.05, 0.4, t)[:, None]
    fd, L, wd, lift = ear_flow(P, N, t, run); t0 = add(seat(P), N, F, ear_color(P, t, inner(P, N)), 0.85, W, EARS, (lay(N, fd, lift + 0.3), np.full(len(P), 0.0075) * smooth(-0.002, 0.003, head_d(P)))); p, n, v, at = roots(P, N, F, lambda p: np.full(len(p), 0.0046)); tt = t[v]; k = (head_d(p) > 0.001) & (tt > 0.34); p, n, v, tt, at = p[k], n[k], v[k], tt[k], at[k]
    comb(seat(p), n, *ear_flow(p, n, tt, run[v]), ear_color(p, tt, inner(p, n)), at, t0, EARS)
for nm, x0 in (("front", 0.211), ("hind", -0.210)):           # claws: small dark cones at the toes
    for s, z in (("L", -1), ("R", 1)):
        w = 0.068 if nm == "front" else 0.066
        for o, dx in ((-0.0195, -0.005), (-0.0065, 0.003), (0.0065, 0.003), (0.0195, -0.005)):
            c = A(x0 + dx + 0.0165, 0.0125, (w + o) * z); ring = np.array([c + A(0, 0.0034 * np.cos(a), 0.0026 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)]); P = np.vstack([ring, c + A(0.0125, -0.0085, 0)])
            F = np.array([(i, 6, (i + 1) % 6) for i in range(6)]); add(P, unit(P - c + A(-0.002, 0, 0)), F, np.tile(hexc("3a3230"), (7, 1)), 0.4, one(7, f"{nm}{s}Pad"), BODY)

# ---------------------------------------------------------------- write: a JSON header, then plain packed arrays
LO, HI = A(-0.5, -0.05, -0.2), A(0.6, 0.85, 0.2)
def u16(p): return np.round((p - LO) / (HI - LO) * 65535).clip(0, 65535).astype("<u2")
def oct8(n):
    n = n / np.abs(n).sum(1, keepdims=True); q = n[:, :2].copy(); b = n[:, 2] < 0; sg = np.where(q >= 0, 1, -1); q[b] = ((1 - np.abs(q[:, ::-1])) * sg)[b]; return np.round(q * 127).astype("i1")
u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype("u1")
P, N, C, Ro, W, T = (np.concatenate([s[i] for s in SKIN]) for i in range(6)); F = np.concatenate([s[6] for s in SKIN])
o = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, o, 1); w = w / w.sum(1, keepdims=True); wi = np.round(w * 255); wi[:, 0] += 255 - wi.sum(1)
f = [np.concatenate([s[i] for s in FUR]) for i in range(7)]; mix = rng.permutation(len(f[0])); f = [a[mix] for a in f]        # shuffled, so the first half is an even, thinner coat
parts = {"pos": u16(P), "nrm": oct8(N), "col": u8(C), "rough": u8(Ro), "tag": T.astype("u1"), "joint": o.astype("u1"), "weight": wi.astype("u1"), "index": F.astype("<u2"), "pdir": oct8(np.concatenate([s[7] for s in SKIN])), "plen": u8(np.concatenate([s[8] for s in SKIN]) / 0.02),
         "fpos": u16(f[0]), "fdir": oct8(f[1]), "flen": np.round(f[2] / 0.16 * 65535).clip(0, 65535).astype("<u2"), "fwid": u8(f[3] / 0.03), "fcol": u8(f[4]), "ftri": f[5][:, 0].astype("<u2"), "fbar": u8(f[5][:, 1:]), "ftag": f[6].astype("u1")}
head = {"lo": LO.tolist(), "hi": HI.tolist(), "verts": len(P), "tris": len(F), "strands": len(f[0]), "bones": [[n, PARENT[n], [round(float(v), 4) for v in J[n]]] for n in BONES],
        "eyes": [[(HEAD + HS * EYES[z]).round(5).tolist(), LOOK[z].round(5).tolist()] for z in (1, -1)], "eyeR": EYE_R * HS, "nose": seat(NOSE[None])[0].round(4).tolist(), "parts": {}}
blob = b""
for k, a in parts.items():
    blob += b"\0" * (-len(blob) % 4); head["parts"][k] = [len(blob), a.dtype.kind + str(a.dtype.itemsize), a.shape[1] if a.ndim > 1 else 1]; blob += a.tobytes()
h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4)
assert len(P) < 65536
open(OUT, "wb").write(b"ZOE1" + struct.pack("<I", len(h)) + h + blob)
print("ZOE verts", len(P), "tris", len(F), "strands", len(f[0]), "bytes", 8 + len(h) + len(blob), {t: int((f[6] == t).sum()) for t in range(4)})
