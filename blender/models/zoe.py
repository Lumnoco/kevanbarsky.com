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
def seat(p): q = p.copy(); q[:, 0] = np.where(p[:, 0] > 0.05, 0.05 + (p[:, 0] - 0.05) * 0.90, p[:, 0]); return q * HS + HEAD      # head frame -> her body, muzzle drawn in to the breed's length
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t):                                          # colours and directions are rows of three; t is one number per row
    if np.ndim(t) and (np.ndim(a) == 2 or np.ndim(b) == 2 or np.shape(a) == (3,)): t = t[..., None]
    return a + (b - a) * t

# ---------------------------------------------------------------- joints
HEAD, HS = A(0.362, 0.640, 0), 1.14                         # middle of her skull, and how much bigger than drawn below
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
    d = total(trunk, p); d = join(d, total(tail, p), 0.03); out = d
    for l in legs.values(): out = np.minimum(out, join(d, total(l, p), 0.028))
    return out

# Her head, measured from the middle of the skull. Everything below is in that frame.
EYE_R = 0.0127
EYES = {1: A(0.0485, 0.0085, 0.0315), -1: A(0.0485, 0.0085, -0.0315)}
GAZE = {z: unit(A(1, 0.05, 0.42 * z)) for z in (1, -1)}
def frame_of(z): g = GAZE[z]; side = unit(np.cross(A(0, 1, 0), g)) * z; return g, side, np.cross(g, side) * z    # forward, outward, up
MOUTH = [A(0.1330, -0.0320, 0), A(0.1240, -0.0345, 0.0135), A(0.0980, -0.0375, 0.0232), A(0.0700, -0.0365, 0.0292), A(0.0540, -0.0315, 0.0325)]
def seg(p, a, b): t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1)
def mouth_d(p):                                             # along the front lip, then wherever the line crosses the side of the muzzle
    q = p * [1, 1, 0] + np.abs(p) * [0, 0, 1]; f = [1, 1, 0]
    side = np.min([seg(q * f, MOUTH[i] * f, MOUTH[i + 1] * f) for i in range(1, 4)], axis=0)
    return np.minimum(np.min([seg(q, MOUTH[i], MOUTH[i + 1]) for i in range(4)], axis=0), np.where(q[:, 2] > 0.012, side, 1))
both = lambda f: [f(1), f(-1)]
face = [
    (ball((-0.004, 0.008, 0), (0.073, 0.053, 0.055)), 0.02), (ball((-0.040, 0.020, 0), (0.040, 0.036, 0.040)), 0.03),
    *both(lambda z: (ball((0.004, -0.016, 0.033 * z), (0.050, 0.036, 0.027)), 0.025)),
    *both(lambda z: (ball((0.044, 0.0245, 0.0245 * z), (0.022, 0.0120, 0.0175), -0.35), 0.016)),
    (limb((0.040, -0.004, 0), (0.1220, -0.0115, 0), 0.0330, 0.0215, 1.0), 0.022),
    (limb((0.060, 0.004, 0), (0.1330, -0.0035, 0), 0.0165, 0.0125, 0.95), 0.012),
    *both(lambda z: (ball((0.100, -0.0215, 0.0110 * z), (0.0390, 0.0150, 0.0135), -0.03), 0.010)),
    *both(lambda z: (ball((0.054, -0.0190, 0.0215 * z), (0.034, 0.0190, 0.0135)), 0.014)),
    (limb((0.010, -0.036, 0), (0.1130, -0.0415, 0), 0.0290, 0.0110, 1.05), 0.008),
    (limb((-0.020, -0.012, 0), (-0.075, -0.075, 0), 0.056, 0.058, 0.92), 0.035)]                                  # stub of neck, so the head also stands alone
def head_d(p):
    d = total(face, p)
    for z in (1, -1):
        c = EYES[z]; g, side, up = frame_of(z); q = p - c; f, u, v = q @ g, q @ side, q @ up; r = np.linalg.norm(q, axis=1)
        d = carve(d, r - (EYE_R + 0.0002), 0.0015); d = join(d, np.maximum(r - (EYE_R + 0.0030), -(r - EYE_R - 0.0002)), 0.004)       # socket, then lids round it
        t = np.clip(u / 0.0118, -1, 1); top, low = 0.0075 * np.sqrt(1 - np.abs(t) ** 2.1), 0.0066 * np.sqrt(1 - np.abs(t) ** 2.1)
        gap = np.maximum(np.maximum(v - 0.10 * u - top, -(v - 0.10 * u) - low), np.maximum(np.abs(u) - 0.0118, -f))
        d = np.maximum(d, -np.maximum(gap, r - EYE_R - 0.008))
    return carve(d, np.maximum(mouth_d(p) - 0.0014, -d - 0.004), 0.0022)
NOSE = A(0.1395, -0.0015, 0)
def nose_d(p):
    q = (p - NOSE) / 0.90; a = q * [1, 1, 0] + np.abs(q) * [0, 0, 1]
    d = total([(ball((0, 0.0015, 0), (0.0135, 0.0105, 0.0142)), 0.004), (ball((0.0015, -0.0015, 0.0098), (0.0115, 0.0088, 0.0072)), 0.005), (ball((0, -0.0085, 0), (0.0105, 0.0085, 0.0080)), 0.006)], a)
    d = carve(d, ball((0.0125, -0.0018, 0.0072), (0.0068, 0.0036, 0.0036))(a), 0.0016)                               # nostril, with its slit at the side
    d = carve(d, limb((0.0085, -0.0035, 0.0105), (0.0030, -0.0050, 0.0180), 0.0016, 0.0010)(a), 0.0014)
    return 0.90 * carve(d, limb((0.0150, -0.0020, 0), (0.0105, -0.0170, 0), 0.0009, 0.0009)(a), 0.0012)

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
    c = np.array([(-0.020, 0.032, 0.034), (-0.020, 0.051, 0.046), (-0.013, 0.056, 0.060), (-0.002, 0.048, 0.0715), (0.006, 0.022, 0.0745), (0.008, -0.008, 0.0725), (0.006, -0.030, 0.069)])
    w = np.array([0.028, 0.033, 0.035, 0.034, 0.029, 0.018, 0.004]); T = np.linspace(0, 6, 25); U = 14; P, F = [], []
    at = lambda a, t: np.array([np.interp(t, range(7), a[:, i]) for i in range(3)]) if a.ndim > 1 else np.interp(t, range(7), a)
    sm = lambda a, t: (at(a, max(t - .45, 0)) + at(a, t) * 2 + at(a, min(t + .45, 6))) / 4
    for t in T:
        d = unit(sm(c, min(t + .2, 6)) - sm(c, max(t - .2, 0))); wide = unit(A(1, -0.12, -0.30) - d * (A(1, -0.12, -0.30) @ d)); out = np.cross(d, wide); m = sm(c, t); hw = sm(w, t)
        if out @ A(0, 0.6, 1) < 0: out = -out
        for k in range(U): a = 2 * np.pi * k / U; P.append(m + wide * hw * np.cos(a) + out * (0.0032 * np.sin(a) - 0.010 * np.cos(a) ** 2 * (1 - t / 7)))
    for r in range(len(T) - 1):
        for k in range(U): a, b = r * U + k, r * U + (k + 1) % U; F += [(a, b, a + U), (b, b + U, a + U)]
    P = np.array(P) * [1, 1, z]; F = np.array(F); n = np.zeros_like(P); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    ring = P.reshape(len(T), U, 3); mid = ring.mean(1, keepdims=True).repeat(U, 1).reshape(-1, 3)
    for i in range(3): np.add.at(n, F[:, i], c)
    n = unit(n)
    if (np.einsum("ij,ij->i", n, P - mid)).mean() < 0: n, F = -n, F[:, ::-1]
    return P, n, F, np.repeat(T / 6, U)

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
BLACK, SLATE, SILVER, PALE, WHITE, CREAM = map(hexc, ("18181b", "565a63", "9da0a8", "c9cbd0", "e9e5dd", "dccbb2"))
COPPER, RUST, LIP, LEATHER = map(hexc, ("a97b56", "7a5238", "1a1617", "1b191b"))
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
    right, left = (np.clip((sample(k + "_lum", mx, my) - a) / b, 0, 1) for k, a, b in (("right", 0.13, 0.53), ("left", 0.15, 0.54)))
    m = lerp(left, right, smooth(-0.022, 0.022, z + 0.02 * e))
    m = m * (1 - 0.22 * smooth(0.035, 0.0, np.abs(z)) * smooth(0.45, 0.52, y) * (x < 0.2)) + 0.05 * e2                 # darker along the spine
    m = np.minimum(m, np.interp(x, [-0.15, 0.0], [0.64, 0.72]) + 0.08 * e2)                                            # her haunches are pale grey, not white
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
    tc = ramp(np.clip(0.10 + 0.62 * smooth(0.10, 0.45, u + 0.16 * e) + 0.13 * e2, 0, 0.82)); c[t] = lerp(tc, lerp(CREAM, PALE, u), 0.65 * under)[t]
    return np.clip(c, 0, 1)
def spots(p, lst): return np.max([smooth(1.15, 0.8, np.linalg.norm((p - A(*c)) / A(*r), axis=1)) for c, r in lst], axis=0)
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
    chin = smooth(-0.036, -0.041, y + 0.003 * e) * smooth(0.020, 0.050, x); throat = smooth(-0.045, -0.060, y + 0.25 * np.clip(x, -0.1, 0.03) + 0.006 * e)
    nape = smooth(-0.052, -0.066, x + 0.10 * y + 0.006 * e)
    c = lerp(c, WHITE, np.clip(np.maximum.reduce([blaze, chin, throat, nape]), 0, 1))
    fleck = smooth(0.42, 0.55, noise(p * 420)) * smooth(0.075, 0.095, x) * smooth(0.0, -0.012, y); c = lerp(c, SLATE, 0.55 * fleck)
    return np.clip(c, 0, 1)
def ear_color(p, t, inner):
    e = fbm(p + 9, 60); c = ramp(np.clip(0.07 + 0.35 * smooth(0.15, 0.5, e) * (t < 0.55), 0, 0.5)); cop = lerp(np.tile(COPPER, (len(p), 1)), RUST, np.clip(0.4 + 0.6 * e, 0, 0.8))
    return lerp(c, cop, 0.6 * inner * smooth(0.95, 0.6, t))

# ---------------------------------------------------------------- which part a point is on, and which joints carry it
NAMES = np.array(["trunk", *legs, "tail"], object)
def groups(p): return NAMES[np.argmin([total(s, p) + b for s, b in ((trunk, 0), *((l, 0) for l in legs.values()), (tail, 0))], axis=0)]
def carry(p):
    """Weights for every joint, by position: soft across the spine and wherever a leg or the tail leaves the body."""
    W = np.zeros((len(p), len(BONES))); x, y, z = p.T; dt = total(trunk, p); left = np.ones(len(p))
    for n, l in legs.items():
        front = n.startswith("front"); s = 1 if n[-1] == "R" else -1
        w = smooth(0.030, -0.030, total(l, p) - dt) * smooth(0.0, 0.03, z * s) * (smooth(0.46, 0.30, y) if front else smooth(0.50, 0.32, y)); w = np.maximum(w, (y < (0.24 if front else 0.255)) * (z * s > 0) * ((x > -0.02) == front) * (total(tail, p) > total(l, p)))
        y1, y2, k = (0.262, 0.105, 0.035) if front else (0.285, 0.150, 0.032); q = y if front else y + 0.35 * np.clip(x + 0.2, -0.1, 0.06) * (y > 0.2)
        lo = smooth(y1 + k, y1 - k, q); ft = np.minimum(lo, smooth(y2 + 0.022, y2 - 0.022, y)); pad = ft * smooth(0.060, 0.030, y)
        for b, v in ((n, 1 - lo), (n + "2", lo - ft), (n + "3", ft - pad), (n + "Pad", pad)): W[:, BI[b]] += w * v
        left -= w
    u = np.clip(((p - TAIL[0]) @ unit(TAIL[4] - TAIL[0])) / np.linalg.norm(TAIL[4] - TAIL[0]), -1, 1); w = left * smooth(0.012, -0.012, total(tail, p) - dt) * smooth(-0.245, -0.275, x)
    a, b = smooth(0.24, 0.42, u), smooth(0.57, 0.75, u)
    for n, v in (("tail", 1 - a), ("tail2", a - b), ("tail3", b)): W[:, BI[n]] += w * v
    left = np.clip(left - w, 0, 1); ws, wc = smooth(-0.17, 0.07, x), smooth(0.02, 0.20, x)
    along = ((p - NECK) @ UPNECK) / NECKLEN; wn = wc * smooth(0.10, 0.55, along); wh = wn * smooth(0.72, 1.02, along)
    for n, v in (("body", 1 - ws), ("spine", ws - wc), ("chest", wc - wn), ("neck", wn - wh), ("head", wh)): W[:, BI[n]] += left * v
    return W
def one(n, k): W = np.zeros((n, len(BONES))); W[:, BI[k]] = 1; return W

# ---------------------------------------------------------------- how the coat lies: direction, length, clump width, lift
def flow(p, n, g):
    x, y, z = p.T; N = len(p); s = np.clip(z / 0.05, -1, 1); wob = np.stack([fbm(p + 21, 18), fbm(p + 31, 18), fbm(p + 41, 18)], 1) * 0.35
    side = np.clip(np.abs(z) / 0.08, 0, 1)
    d = np.stack([-np.ones(N), -0.15 - 0.95 * side * smooth(0.52, 0.36, y), 0.25 * s * side], 1)                           # back, turning down the sides
    along = ((p - NECK) @ UPNECK) / NECKLEN; nk = smooth(0.0, 0.5, along)
    d = lerp(d, np.stack([-0.45 + 0.5 * smooth(0.0, 0.08, x - 0.27 - 0.4 * (y - 0.5)), -np.ones(N), 0.35 * s], 1), nk)     # the ruff falls down the neck
    d = lerp(d, np.stack([-0.25 * np.ones(N), -np.ones(N), 0.1 * s], 1), smooth(0.24, 0.29, x) * (1 - nk))                 # chest
    L = 0.044 + 0.046 * smooth(0.40, 0.26, y) + 0.030 * nk + 0.030 * smooth(0.25, 0.30, x) * smooth(0.55, 0.45, y)
    lift = np.full(N, 0.30); wd = np.full(N, 0.0125)
    fr, hi, t = np.isin(g, ("frontL", "frontR")), np.isin(g, ("hindL", "hindR")), g == "tail"
    low = smooth(0.33, 0.25, y)
    d[fr] = lerp(d, np.stack([-0.15 * np.ones(N), -np.ones(N), 0 * z], 1), low)[fr]; back = smooth(-0.2, -0.8, n[:, 0])
    L[fr] = (lerp(L, 0.016, low) + 0.058 * back * smooth(0.10, 0.17, y) * low)[fr]; d[fr, 0] -= (0.7 * back * low)[fr]; lift[fr] += (0.30 * back * low)[fr]          # feathers behind the front legs
    lo = smooth(0.30, 0.24, y)
    d[hi] = lerp(d, np.stack([-0.35 * np.ones(N), -np.ones(N), 0 * z], 1), smooth(0.44, 0.34, y))[hi]; L[hi] = (lerp(L, 0.016, lo) + 0.052 * back * smooth(0.20, 0.27, y) + 0.018 * back * smooth(0.13, 0.17, y))[hi]; lift[hi] += (0.18 * back)[hi]   # breeches
    foot = smooth(0.10, 0.05, y); fast = fr | hi; lift[fast] = lerp(lift, 0.13, foot)[fast]; lift[fast] = lerp(lift, np.minimum(lift, 0.16 + 0.35 * back), np.maximum(low, lo))[fast]; L[fast] = lerp(L, 0.0105, foot)[fast]; wd[fast] = lerp(wd, 0.0052, np.maximum(low * 0.8, foot))[fast]
    toe = fast & (y < 0.045); d[toe] = np.stack([np.ones(N), -0.75 * np.ones(N), 0.1 * s], 1)[toe]
    u = np.clip((0.505 - y) / 0.30, 0, 1); ax = unit(np.stack([np.interp(u, [0, .5, 1], [-0.8, -0.45, -0.35]), np.interp(u, [0, .5, 1], [-0.7, -0.95, -1]), 0 * u], 1))
    un = np.clip(n @ unit(A(0.88, -0.47, 0)), -1, 1); hang = smooth(-0.5, 0.6, un); ends = np.sin(np.pi * np.clip(0.12 + 0.70 * u, 0, 1))
    d[t] = (ax + n * (0.5 + 0.7 * hang)[:, None])[t]; L[t] = (0.050 + (0.038 + 0.062 * hang) * ends)[t]; lift[t] = (0.45 + 0.30 * hang)[t]; wd[t] = 0.0175            # the plume: long hair falls from its underside
    return d + wob, L, wd, lift
def head_flow(p, n):
    x, y, z = p.T; N = len(p); s = np.sign(z); a = np.abs(z); wob = np.stack([fbm(p + 21, 45), fbm(p + 31, 45), fbm(p + 41, 45)], 1) * 0.30
    d = np.stack([-np.ones(N), 0.25 * smooth(0.03, 0.06, x) * smooth(-0.02, 0.0, y) - 0.7 * smooth(0.0, -0.03, y) * smooth(0.09, 0.03, x), 0.55 * s * smooth(0.012, 0.03, a)], 1)
    L = np.interp(x, [-0.08, -0.05, 0.0, 0.035, 0.06, 0.10, 0.14], [0.050, 0.030, 0.0185, 0.0125, 0.0092, 0.0070, 0.0055])
    cheek = smooth(0.0, -0.03, y) * smooth(0.055, 0.0, x); L += 0.020 * cheek; wd = np.interp(L, [0.006, 0.012, 0.03, 0.05], [0.0026, 0.0040, 0.0085, 0.0125]); lift = 0.11 + 0.16 * cheek
    return d + wob, L, wd, lift
def ear_flow(p, n, t, z):
    N = len(p); down = np.stack([-0.35 + 0.0 * t, np.where(t < 0.22, 0.25, -1.0), np.where(t < 0.4, 1.0, 0.12) * z], 1); edge = np.abs(n[:, 0])
    wob = np.stack([fbm(p + 21, 60), fbm(p + 31, 60), fbm(p + 41, 60)], 1) * 0.55
    return down + wob, 0.018 + 0.010 * smooth(0.2, 0.4, t) + 0.014 * edge * smooth(0.25, 0.5, t) + 0.020 * smooth(0.3, 0.9, t), np.full(N, 0.0090), 0.14 + 0.22 * edge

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
    return p[keep], n[keep], v[keep]

# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
SKIN, FUR = [], []; base = 0                                # rows of arrays
def add(P, N, F, C, rough, W, tag):
    global base
    SKIN.append((P, N, C, np.broadcast_to(rough, len(P)), W, np.full(len(P), tag), F + base)); base += len(P); return base - len(P)
def comb(p, n, d, L, wd, lift, C, v, tag, jitter=0.16):
    d = unit(d - n * np.einsum("ij,ij->i", d, n)[:, None]); d = unit(d + n * lift[:, None]); k = 1 + (jitter * (1 - 0.7 * C.min(1)) * rng.normal(size=len(p)))[:, None]
    FUR.append((p, d, L * rng.uniform(0.75, 1.2, len(p)), wd, np.clip(C * k, 0, 1), v, np.full(len(p), tag)))
BODY, FACE, EARS, SNOUT = 0, 1, 2, 3
P, N, F = skin(body_d, A(-0.46, -0.004, -0.13), A(0.44, 0.76, 0.13), 0.004, 13000, "body")
g = groups(P); b0 = add(P, N, F, coat_color(P, g) * np.where(P[:, 1:2] < 0.25, 0.9, 0.72), 0.9, carry(P), BODY)
near = lambda p: np.where(total(tail, p) < 0.012, 0.0052, np.where((p[:, 1] < 0.24) & (p[:, 0] > -0.3), 0.0066, np.where(p[:, 0] < -0.3, 0.0062, 0.0096)))
hide = lambda p: np.linalg.norm((p - HEAD) / [1, 1, 1], axis=1) > 0.050 * HS
p, n, v = roots(P, N, F, near); k = (p[:, 1] > 0.004) & hide(p); p, n, v = p[k], n[k], v[k]; g = groups(p); comb(p, n, *flow(p, n, g), coat_color(p, g), v + b0, BODY)
P, N, F = skin(head_d, A(-0.125, -0.13, -0.075), A(0.155, 0.075, 0.075), 0.0017, 11000, "head")
d = mouth_d(P); snout = smooth(0.004, 0.0015, nose_d(P)); lids = np.min([np.linalg.norm(P - EYES[z], axis=1) for z in (1, -1)], axis=0) - EYE_R; dark = np.maximum(smooth(0.0034, 0.0020, d), smooth(0.0050, 0.0034, lids)); C = lerp(head_color(P) * 0.80, np.tile(LIP, (len(P), 1)), np.maximum(dark, snout))
b0 = add(seat(P), N, F, C, lerp(0.85, 0.55, dark), one(len(P), "head"), FACE)
p, n, v = roots(P, N, F, lambda p: np.interp(p[:, 0], [-0.07, -0.02, 0.04, 0.09], [0.0082, 0.0058, 0.0037, 0.0031]))
lid = np.min([np.linalg.norm(p - EYES[z], axis=1) for z in (1, -1)], axis=0) - EYE_R; k = (mouth_d(p) > 0.0036) & (lid > 0.0042) & (nose_d(p) > 0.0015); p, n, v = p[k], n[k], v[k]; d, L, wd, lift = head_flow(p, n)
L = np.minimum(L, np.interp(lid[k], [0.004, 0.02], [0.0060, 0.05])); comb(seat(p), n, d, L * HS, wd * HS, lift, head_color(p), v + b0, FACE, 0.08)
P, N, F = skin(nose_d, NOSE - 0.024, NOSE + 0.024, 0.0007, 2600, "nose"); q = (P - NOSE) / 0.90; q[:, 2] = np.abs(q[:, 2]); hole = smooth(1.0, 1.35, np.linalg.norm((q - A(0.0105, -0.0018, 0.0072)) / A(0.0075, 0.0036, 0.0036), axis=1)); add(seat(P), N, F, np.tile(LEATHER, (len(P), 1)) * hole[:, None], 1 - 0.58 * hole, one(len(P), "head"), SNOUT)
for z, name in ((1, "earR"), (-1, "earL")):
    P, N, F, t = ear(z); inner = lambda p, n: smooth(0.2, -0.5, n @ A(0, 0.5, 0.85 * z)); W = one(len(P), "head") * (1 - smooth(0.05, 0.4, t))[:, None] + one(len(P), name) * smooth(0.05, 0.4, t)[:, None]
    b0 = add(seat(P), N, F, ear_color(P, t, inner(P, N)) * 0.8, 0.85, W, EARS); p, n, v = roots(P, N, F, lambda p: np.full(len(p), 0.0056)); tt = t[v]; k = head_d(p) > -0.001; p, n, v, tt = p[k], n[k], v[k], tt[k]
    comb(seat(p), n, *ear_flow(p, n, tt, z), ear_color(p, tt, inner(p, n)), v + b0, EARS)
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
parts = {"pos": u16(P), "nrm": oct8(N), "col": u8(C), "rough": u8(Ro), "tag": T.astype("u1"), "joint": o.astype("u1"), "weight": wi.astype("u1"), "index": F.astype("<u2"),
         "fpos": u16(f[0]), "fdir": oct8(f[1]), "flen": np.round(f[2] / 0.16 * 65535).clip(0, 65535).astype("<u2"), "fwid": u8(f[3] / 0.03), "fcol": u8(f[4]), "fvert": f[5].astype("<u2"), "ftag": f[6].astype("u1")}
head = {"lo": LO.tolist(), "hi": HI.tolist(), "verts": len(P), "tris": len(F), "strands": len(f[0]), "bones": [[n, PARENT[n], [round(float(v), 4) for v in J[n]]] for n in BONES],
        "eyes": [[(HEAD + HS * EYES[z]).round(5).tolist(), GAZE[z].round(5).tolist()] for z in (1, -1)], "eyeR": EYE_R * HS, "nose": seat(NOSE[None])[0].round(4).tolist(), "parts": {}}
blob = b""
for k, a in parts.items():
    blob += b"\0" * (-len(blob) % 4); head["parts"][k] = [len(blob), a.dtype.kind + str(a.dtype.itemsize), a.shape[1] if a.ndim > 1 else 1]; blob += a.tobytes()
h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4)
assert len(P) < 65536
open(OUT, "wb").write(b"ZOE1" + struct.pack("<I", len(h)) + h + blob)
print("ZOE verts", len(P), "tris", len(F), "strands", len(f[0]), "bytes", 8 + len(h) + len(blob), {t: int((f[6] == t).sum()) for t in range(4)})
