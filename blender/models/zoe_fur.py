# Zoë's coat (KEV-562), called by zoe_rig.py. The Meshy model's fur is solid: clumps with spiky ends. Here the clumps are
# smoothed off her body, the solid plume shrinks to a slim tail, and soft hair is rooted all over instead. Her face and
# paws stay as approved. Writes the coat in the format src/scenes/zoe-model.ts reads.
# Sizes are the Meshy file's own (SCALE turns them into the game's); nose +x, up +y, her right side +z.
import json, struct
import bmesh, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

rng = np.random.default_rng(5)
A = lambda *v: np.array(v, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def smooth(a, b, x): t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): t = np.asarray(t); return a + (b - a) * (t[:, None] if t.ndim == 1 and np.ndim(a) == 2 else t)
class Noise:
    def __init__(s, n=32): s.t = rng.random((n, n, n)); s.n = n
    def __call__(s, p):
        i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); r = 0
        for c in np.ndindex(2, 2, 2): r = r + np.prod(np.where(c, f, 1 - f), axis=1) * s.t[tuple((i + c).T % s.n)]
        return r * 2 - 1
HOOK = None
noise = Noise(); fbm = lambda p, s: noise(p * s) * 0.6 + noise(p * s * 2.3 + 7) * 0.3 + noise(p * s * 5.1 + 3) * 0.15
hexc = lambda h: A(*[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
BLACK, SLATE, SILVER, PALE, WHITE, CREAM, COPPER = map(hexc, ("1c1d20", "585d66", "888e98", "b0b4bc", "e9e5dd", "dccbb2", "b08050"))
def ramp(m):                                                # 0 black .. 1 white
    stops, cols = [0, 0.17, 0.40, 0.62, 0.80, 1], np.array([BLACK, BLACK * 1.3, SLATE, SILVER, PALE, WHITE]); return np.stack([np.interp(m, stops, cols[:, i]) for i in range(3)], 1)

OPEN, FINE, SKINS, SPACING = 0.010, 0.006, 26000, 0.0112      # how thick a clump has to be to survive; voxel; triangles under the pile; between tufts
FUR_LENGTH, FUR_WIDTH, PILE = 0.16, 0.03, 0.02                # the ranges zoe-model.ts unpacks, in game units

class Surface:
    """A mesh to ask for its nearest place, with values carried on its points."""
    def __init__(s, P, F): s.P, s.F = P, F; s.tree = BVHTree.FromPolygons(P.tolist(), F.tolist()); s.N = normals(P, F)
    def near(s, p):
        h = [s.tree.find_nearest(Vector(q)) for q in p]; H = np.array([x[0][:] for x in h]); T = s.F[[x[2] for x in h]]
        a, b, d = (s.P[T[:, i]] for i in range(3)); area = lambda u, v: np.linalg.norm(np.cross(u, v), axis=1)
        w = np.stack([area(b - H, d - H), area(a - H, d - H), area(a - H, b - H)], 1) + 1e-12; return H, T, w / w.sum(1, keepdims=True)
    def height(s, p): H, T, w = s.near(p); return np.einsum("ij,ij->i", p - H, unit(take(s.N, T, w)))
def take(V, T, w): return (V[T] * w[..., None]).sum(1)
def summed(n, i, v): return np.stack([np.bincount(i, v[:, k], n) for k in range(v.shape[1])], 1)    # np.add.at, but many times faster
def around(V, E): return summed(len(V), E.T.ravel(), V[E[:, ::-1].T.ravel()])    # the sum of each point's neighbours
def normals(P, F):
    c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    return unit(summed(len(P), F.T.ravel(), np.tile(c, (3, 1))))
def edges(F): e = np.sort(np.concatenate([F[:, :2], F[:, 1:], F[:, ::2]]), axis=1); return np.unique(e, axis=0)
def relax(V, E, times, k=0.5, mask=1):
    deg = np.maximum(np.bincount(E.ravel(), minlength=len(V))[:, None], 1)
    for _ in range(times): t = around(V, E); V = V + k * mask * (t / deg - V)
    return V

# Her ears. The model's own are paper-thin with thorns for fur, too thin to smooth, so a clean flap takes their place:
# same root, fold and tip. Along its middle, for her right ear: x, y, z, half its width, half its thickness.
EAR = np.array([(0.605, 1.070, 0.080, 0.056, 0.022), (0.610, 1.108, 0.118, 0.066, 0.016), (0.618, 1.106, 0.158, 0.064, 0.013), (0.630, 1.070, 0.190, 0.052, 0.012), (0.640, 1.030, 0.206, 0.034, 0.011), (0.645, 1.004, 0.210, 0.012, 0.009)])
ACROSS = unit(A(1, -0.18, 0.12))                            # the way its width runs
def ear_line(t): k = np.linspace(0, 1, len(EAR)); return np.stack([np.interp(t, k, EAR[:, i]) for i in range(5)], -1)
def on_ear(p):
    """Where on the flap: along it (0 root, 1 tip), across it (-1 back edge, 1 front edge), how far from its middle, and the way it runs."""
    near = (p[:, 1] > 0.90) & (np.abs(p[:, 2]) > 0.03) & (p[:, 0] > 0.42) & (p[:, 0] < 0.82)
    if not near.all():                                      # most of her is nowhere near an ear
        out = np.zeros(len(p)), np.zeros(len(p)), np.full(len(p), 9.0), np.tile(A(0, -1, 0), (len(p), 1))
        if near.any():
            for a, b in zip(out, on_ear(p[near])): a[near] = b
        return out
    q = p * A(1, 1, 0) + np.abs(p) * A(0, 0, 1); ts = np.linspace(0, 1, 61); L = ear_line(ts); off = q[:, None] - L[None, :, :3]; a = np.clip(off @ ACROSS, -L[:, 3], L[:, 3])
    far = np.linalg.norm(off - a[..., None] * ACROSS, axis=2); i = far.argmin(1); j = np.arange(len(p)); run = unit(np.gradient(L[:, :3], axis=0))[i]; run[:, 2] *= np.where(p[:, 2] < 0, -1, 1)
    return ts[i], a[j, i] / L[i, 3], far[j, i], run
def flaps():
    ts = np.linspace(0, 1, 22); L = ear_line(ts); C = L[:, :3].copy(); C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4; run = unit(np.gradient(C, axis=0)); up = unit(np.cross(run, ACROSS)); n = 24; g = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = (C[:, None] + (np.cos(g)[None] * L[:, 3:4])[..., None] * ACROSS + (np.sin(g)[None] * L[:, 4:5])[..., None] * up[:, None]).reshape(-1, 3)
    R = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(ts) - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]
    return np.r_[V, V * A(1, 1, -1)].tolist(), R + [tuple(i + len(V) for i in f[::-1]) for f in R]

def opened(P, F):
    """Shrink her, wrap again, and let her grow back: what is thinner than two OPENs never returns."""
    m = bpy.data.meshes.new("coat"); m.from_pydata(P.tolist(), [], F.tolist()); o = bpy.data.objects.new("coat", m); bpy.context.scene.collection.objects.link(o)
    def apply(kind, **k):
        x = o.modifiers.new("m", kind)
        for a, b in k.items(): setattr(x, a, b)
        new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = new
    def shift(d):
        v = o.data.vertices; n, p = np.empty(len(v) * 3, np.float32), np.empty(len(v) * 3, np.float32); o.data.vertex_normals.foreach_get("vector", n); v.foreach_get("co", p); v.foreach_set("co", p + n * d); o.data.update()
    wrap = lambda: apply("REMESH", mode="VOXEL", voxel_size=FINE)
    wrap()
    for _ in range(4): shift(-OPEN / 4); wrap()
    for _ in range(4): shift(OPEN / 4); apply("SMOOTH", factor=0.5, iterations=4)
    bm = bmesh.new(); bm.from_mesh(o.data); v, f = flaps(); v = [bm.verts.new(q) for q in v]; new = [bm.faces.new([v[i] for i in g]) for g in f]; bmesh.ops.recalc_face_normals(bm, faces=new); bm.to_mesh(o.data); bm.free()
    wrap(); apply("SMOOTH", factor=0.5, iterations=4); apply("TRIANGULATE")
    def get(): return np.array([v.co[:] for v in o.data.vertices]), np.array([f.vertices[:] for f in o.data.polygons])
    P, F = get(); e = edges(F); lab = np.arange(len(P))
    while True:                                             # keep the one big piece
        new = lab.copy(); np.minimum.at(new, e[:, 0], lab[e[:, 1]]); np.minimum.at(new, e[:, 1], lab[e[:, 0]]); new = new[new]
        if (new == lab).all(): break
        lab = new
    main = lab == np.bincount(lab).argmax(); ids = np.cumsum(main) - 1; F = ids[F[main[F].all(1)]]; return P[main], F, o, apply, get

def marks(P, F, uv, px):
    """The top of her head, repainted in her picture: white over the forehead to the top of her skull, blue merle round both sides and closed
    behind it (IMG_5290, IMG_5577). Meshy guessed a dark wedge there. px is changed in place; returns how many pixels."""
    high, wide = px.shape[:2]; lum = lambda c: c @ A(0.3, 0.59, 0.11)
    def recolour(p, c):
        x, y, z = p.T; hair = noise(p * A(38, 60, 190)) * 0.6 + noise(p * A(80, 120, 420) + 9) * 0.4; e = fbm(p + 11, 26)     # fine streaks along the hair
        half = np.interp(x, [0.600, 0.620, 0.645, 0.68, 0.72, 0.76], [-0.02, 0.018, 0.041, 0.054, 0.053, 0.046])
        white = smooth(-0.013, 0.013, half - np.abs(z - 0.004 * e) + 0.016 * hair + 0.012 * e - 0.030 * smooth(0.10, 0.45, fbm(p + 17, 60)) * smooth(0.675, 0.625, x))    # it breaks into speckles toward the back
        dapple = smooth(0.05, 0.40, fbm(p + 3, 44)); silver = ramp(np.clip(0.62 - 0.34 * dapple + 0.13 * hair + 0.05 * e, 0.12, 0.85))
        merle = lerp(c, silver, np.maximum(smooth(0.45, 0.62, lum(c)), smooth(0.055, 0.035, np.abs(z)) * smooth(0.70, 0.66, x)))       # dark merle that is already there stays
        grey = np.ptp(merle, axis=1) < 0.16; merle = lerp(merle, lum(merle)[:, None] * A(0.93, 1.0, 1.13), 0.85 * grey)               # blue, not brown; her copper stays copper
        new = lerp(merle, blaze * (0.965 + 0.09 * hair)[:, None], white)
        here = smooth(0.785, 0.745, x) * smooth(0.535, 0.575, x) * smooth(1.045, 1.075, y + 0.35 * np.maximum(0, 0.72 - x)) * smooth(0.125, 0.095, np.abs(z))
        return np.clip(lerp(c, new, here), 0, 1)
    m = P[F].mean(1); near = np.where((m[:, 0] > 0.50) & (m[:, 0] < 0.82) & (m[:, 1] > 0.98) & (np.abs(m[:, 2]) < 0.15))[0]; old = px.copy()
    at = lambda t: (uv[t] * A(wide, high)); q = P[(np.abs(P[:, 2]) < 0.025) & (P[:, 0] > 0.76) & (P[:, 0] < 0.80) & (P[:, 1] > 1.05)]
    blaze = np.median(old[(uv[:, 1] * high).astype(int).clip(0, high - 1), (uv[:, 0] * wide).astype(int).clip(0, wide - 1)][(np.abs(P[:, 2]) < 0.025) & (P[:, 0] > 0.76) & (P[:, 0] < 0.80) & (P[:, 1] > 1.05)], 0)
    done = np.zeros((high, wide), bool); count = 0
    for spill in (0, 3):                                    # then 3 pixels past each patch's edge, for the smaller copies
        fresh = []
        for f in F[near]:
            a, b, d = at(f); lo = np.floor(np.minimum(np.minimum(a, b), d)).astype(int) - spill; hi = np.ceil(np.maximum(np.maximum(a, b), d)).astype(int) + spill
            if (hi - lo).max() > 400: continue
            gx, gy = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], wide - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], high - 1) + 1)); g = np.stack([gx.ravel(), gy.ravel()], 1); r = g + 0.5
            det = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])
            if abs(det) < 1e-9: continue
            v = ((r[:, 0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (r[:, 1] - a[1])) / det; w = ((b[0] - a[0]) * (r[:, 1] - a[1]) - (r[:, 0] - a[0]) * (b[1] - a[1])) / det; k = np.stack([1 - v - w, v, w], 1)
            ok = (k > -1e-6).all(1) if spill == 0 else np.ones(len(k), bool); ok &= ~done[g[:, 1], g[:, 0]]; g, k = g[ok], k[ok]
            if not len(g): continue
            k = np.clip(k, 0, 1); k /= k.sum(1, keepdims=True); fresh.append(g); px[g[:, 1], g[:, 0]] = recolour(k @ P[f], old[g[:, 1], g[:, 0]])
            if spill == 0: done[g[:, 1], g[:, 0]] = True
        count += sum(map(len, fresh))
    print("MARKS blaze", blaze.round(2), "from", len(q), "points; triangles", len(near), "pixels", int((np.abs(px - old).max(2) > 0.01).sum()))

def grow(P, N, F, W, NAMES, J, joints, colour, exact, SCALE, OUT, jaw):
    """P, N, F, W: the Meshy skin and its joints. joints(p) = joint weights at any place. colour = each point's colour in the picture;
    exact(p) = the nearest place on the skin and the picture's colour right there.
    Returns the skin with its clumps gone, and the paint that goes over the picture there."""
    look, known = joints, {}
    def held(p):                                            # the same points are asked about many times
        k = hash(p.tobytes())
        if k not in known: known[k] = look(p)
        return known[k]
    B = {n: i for i, n in enumerate(NAMES)}; tails = [B[n] for n in NAMES if n.startswith("tail")]
    T = np.array([J[n] for n in NAMES if n.startswith("tail")] + [A(-0.85, 1.13, 0)])
    # ---- which places lose their clumps: not her face, nor her paws
    def facing(p): x, y, _ = p.T; return x - (0.655 - 0.26 * (y - 0.85) + 0.13 * smooth(0.875, 0.815, y))   # her throat has hair up to the jaw
    def furred(p):
        x, y, _ = p.T; face = facing(p); return np.maximum(smooth(0.015, -0.045, face) * smooth(0.075, 0.12, y), eared(p))
    def eared(p):
        """Her ears, and the sides of her head they hang over."""
        x, y, z = p.T; a = np.abs(z); return np.maximum(smooth(0.712, 0.672, x + 0.010 * fbm(p, 30)) * smooth(0.088, 0.108, a) * smooth(0.82, 0.88, y), smooth(0.030, 0.018, on_ear(p)[2]) * smooth(0.075, 0.095, a))
    def hairline(p): x, y, z = p.T; return smooth(0.655, 0.685, x) * smooth(0.028, 0.038, on_ear(p)[2]) * (np.abs(z) > 0.07) * (y > 0.80)    # where the hair under her ears begins, on her cheek
    def crown(p):
        """The top of her head, brows to nape: short fine hair through the skin, which stays as it is."""
        x, y, _ = p.T; return smooth(1.045, 1.085, y + 0.35 * np.maximum(0, 0.74 - x)) * smooth(0.815, 0.765, x) * smooth(0.54, 0.57, x) * (1 - smooth(0.3, 0.8, furred(p))) * smooth(0.024, 0.034, on_ear(p)[2])
    def on_tail(p):
        """Where along the tail (0 at the root, 1 at the tip), the nearest place on its middle, and the way it runs there."""
        best = np.full(len(p), 9.0); u, c, d = np.zeros(len(p)), np.zeros_like(p), np.zeros_like(p)
        for i in range(len(T) - 1):
            a, s = T[i], T[i + 1] - T[i]; t = np.clip((p - a) @ s / (s @ s), 0, 1); q = a + t[:, None] * s; r = np.linalg.norm(p - q, axis=1); k = r < best
            best[k], u[k], c[k], d[k] = r[k], ((i + t) / (len(T) - 1))[k], q[k], unit(s)
        return u, c, d
    def slim(p, w):
        """The solid plume shrinks to a tail as thick as a real one under its hair."""
        u, c, d = on_tail(p); r = p - c; r = r - d * np.einsum("ij,ij->i", r, d)[:, None]; tip = smooth(1.0, 0.93, u); thin = c + unit(r) * (np.interp(u, [0, 0.3, 1], [0.044, 0.030, 0.017]) * (0.15 + 0.85 * tip))[:, None]
        return lerp(p, thin, w * smooth(-0.44, -0.50, p[:, 0]))
    # ---- the smooth body
    S, SF, o, apply, get = opened(P, F); w = held(S); part = NAMES_ARR = np.array(NAMES)[w.argmax(1)]
    trunk = np.isin(part, ("body", "spine", "chest", "neck")).astype(float)[:, None]; e = edges(SF); trunk = relax(trunk, e, 10)
    S = relax(S, e, 60, 0.5, trunk); tw = smooth(0.25, 0.65, w[:, tails].sum(1)); S = slim(S, tw); S = relax(S, e, 12, 0.5, tw[:, None])
    S = S - normals(S, SF) * (0.012 * trunk)                # the hair brings back the thickness
    body = Surface(S, SF); print("SMOOTH BODY", len(S), "points", len(SF), "triangles")
    # ---- colours: hers from the picture, averaged so only the patches stay, then what the photos say
    kd = KDTree(len(P)); [kd.insert(q, i) for i, q in enumerate(P)]; kd.balance()
    def picture(p, k):
        out = np.empty((len(p), 3))
        for i, q in enumerate(p): out[i] = colour[[h[1] for h in kd.find_n(q, k)]].mean(0)
        return out
    some = P[(P[:, 0] > -0.45) & (P[:, 0] < 0.30) & (P[:, 1] > 0.52)][::40]; LUM = np.quantile(picture(some, 60) @ A(0.3, 0.59, 0.11), np.linspace(0, 1, 33))
    def paint(p, k=60):
        x, y, z = p.T; a = np.abs(z); e, e2 = fbm(p, 14), fbm(p + 5, 34); g = np.array(NAMES)[held(p).argmax(1)]; c = picture(p, k)
        lum = c @ A(0.3, 0.59, 0.11); m = np.interp(lum, LUM, np.linspace(0, 1, len(LUM))) + 0.10 * e2; grey = ramp(0.15 + 0.25 * smooth(0.02, 0.22, m) + 0.17 * smooth(0.25, 1.0, m) + 0.05 * e + 0.04 * e2)
        own = np.isin(g, ("body", "spine", "chest", "neck", "frontLBlade", "frontRBlade", "frontL", "frontR")) | ((y > 0.44) & np.isin(g, ("hindL", "hindR", "hindL2", "hindR2")))
        warm = np.ptp(c, axis=1) > 0.16; k2 = np.where(own, 1.0, smooth(0.34, 0.44, y) * ~warm); c = lerp(c, grey, k2)
        right = smooth(0.02, 0.07, z); edge = x + 0.30 * (y - 0.80) + 0.04 * e; collar = smooth(0.445, 0.485, edge) * (1 - 0.95 * right * smooth(0.90, 0.84, y + 0.03 * e) * smooth(0.66, 0.70, y + 0.03 * e) * smooth(0.60, 0.56, x + 0.03 * e))                                        # white all round her neck
        patch = smooth(1.15, 0.80, np.hypot((x - 0.385 + 0.25 * (y - 0.6)) / 0.095, (y - 0.555) / 0.120) + 0.25 * e) * smooth(0.03, 0.07, a)   # and over her shoulder
        chest = smooth(0.43, 0.48, x + 0.03 * e) * smooth(0.80, 0.70, y); belly = smooth(0.475, 0.43, y + 0.02 * e) * (x > -0.28) * (x < 0.5)
        front = np.char.startswith(g.astype(str), "front") & ~np.char.endswith(g.astype(str), "Blade")
        white = np.maximum.reduce([collar, patch * (x > 0.2), chest, belly * ~np.char.startswith(g.astype(str), "hind"), front * smooth(0.60, 0.52, y + 0.02 * e)]); nape = smooth(-0.105, -0.045, facing(p) + 0.03 * e) * smooth(0.86, 0.92, y + 0.02 * e); white = white * (1 - nape); c = lerp(c, WHITE, np.clip(white, 0, 1)); c = lerp(c, lerp(picture(p, 12), SLATE, 0.45), nape)
        u, q, d = on_tail(p); t = np.isin(g, [NAMES[i] for i in tails]); under = smooth(0.2, 0.9, unit(p - q) @ unit(A(-0.75, -0.65, 0)))
        tail = ramp(np.clip(0.32 + 0.18 * smooth(0.1, 0.7, u + 0.2 * e) + 0.12 * e2 + 0.14 * under, 0.16, 0.66)); c[t] = tail[t]     # blue-grey to the very tip
        # ears: black with a little slate, copper toward the front edge; the hair on her head under them is black too
        k = eared(p); al, ac, far, _ = on_ear(p); flap = smooth(0.034, 0.020, far) * smooth(0.05, 0.20, al); dark = lerp(np.broadcast_to(BLACK, c.shape), SLATE, (0.22 * (1 - flap) + 0.06) * smooth(0.0, 0.5, e2 + 0.4 * e))
        c = lerp(c, lerp(picture(p, 12), dark, lerp(0.75 * smooth(0.25, 0.95, k), 0.85 * smooth(0.955, 0.985, y + 0.02 * e2), hairline(p))), k * (1 - smooth(0.93, 0.88, y))); c = lerp(c, dark, k * flap)
        c = lerp(c, COPPER * (1 + 0.25 * e2[:, None]), 0.85 * flap * smooth(0.30, 0.55, noise(p * 370)) * smooth(0.45, 0.80, ac) * smooth(0.35, 0.50, al) * smooth(1.0, 0.85, al))
        return np.clip(c, 0, 1)
    # ---- how the hair lies: direction, length, tuft width (game units), how far it lifts
    def flow(p, n):
        x, y, z = p.T; one = np.ones(len(p)); s = np.clip(z / 0.06, -1, 1); side = np.clip(np.abs(z) / 0.12, 0, 1); g = np.array(NAMES)[held(p).argmax(1)].astype(str); wob = np.stack([fbm(p + k, 13) for k in (21, 31, 41)], 1) * 0.20
        vec = lambda a, b, c: np.stack([a * one, b * one, c * one], 1)
        d = vec(-1, -0.12 - 0.95 * side * smooth(0.74, 0.52, y), 0.22 * s * side)
        nk = smooth(0.38, 0.50, x + 0.5 * (y - 0.78)); d = lerp(d, vec(-0.65, -1, 0.35 * s), nk); ch = smooth(0.2, 0.7, n[:, 0]) * smooth(0.36, 0.44, x); d = lerp(d, vec(-0.12, -1, 0.1 * s), ch)
        hang = np.clip(-n[:, 1], 0, 1); L = 0.082 + 0.030 * smooth(0.66, 0.50, y) + 0.030 * nk + 0.030 * ch + 0.035 * hang * smooth(0.55, 0.45, y); lift = 0.24 + 0.60 * hang; wd = np.full(len(p), 0.0115)
        fr = np.char.startswith(g, "front") & ~np.char.endswith(g, "Blade"); hi = np.char.startswith(g, "hind"); back = smooth(-0.15, -0.8, n[:, 0]); low = smooth(0.52, 0.38, y)
        d[fr] = lerp(d, vec(-0.12 - 0.7 * back, -1, 0), low)[fr]; L[fr] = (lerp(L, 0.026 + 0.085 * back * smooth(0.13, 0.24, y), low))[fr]; lift[fr] = lerp(lift, 0.14 + 0.32 * back, low)[fr]
        d[hi] = lerp(d, vec(-0.45, -1, 0), smooth(0.66, 0.50, y))[hi]; lo = smooth(0.46, 0.34, y); L[hi] = (lerp(L, 0.024, lo) + 0.060 * back * smooth(0.33, 0.45, y) + 0.018 * back * smooth(0.16, 0.24, y) * lo)[hi]; lift[hi] = lerp(lift, 0.14 + 0.15 * back, lo)[hi]
        legs = fr | hi; bare = np.where(hi, lo, low); wd[legs] = lerp(wd, 0.0062, bare * (1 - back))[legs]
        u, q, ax = on_tail(p); t = np.char.startswith(g, "tail"); r = unit(p - q); under = smooth(-0.7, 0.8, r @ unit(A(-0.75, -0.65, 0))); ends = smooth(0.0, 0.30, u)
        d[t] = (ax * (1.0 - 0.25 * under)[:, None] + n * (0.36 + 0.66 * under * ends)[:, None] + A(0, -0.22, 0) * (under * ends)[:, None])[t]; L[t] = (0.090 + (0.085 + 0.065 * under) * ends)[t]; lift[t] = (0.36 + 0.66 * under * ends)[t]; wd[t] = 0.0095
        k = eared(p); al, ac, far, run = on_ear(p); flap = smooth(0.034, 0.020, far) * smooth(0.03, 0.15, al); sg = np.sign(z)
        d = lerp(d, vec(-0.16, -1, 0.16 * sg) , k); L = lerp(L, 0.070 * one, k); lift = lerp(lift, 0.30 * one, k); wd = lerp(wd, 0.0085 * one, k)
        rim = np.maximum(smooth(0.55, 1.0, np.abs(ac)), smooth(0.6, 1.0, al)); fd = run * 0.8 + ACROSS * A(1, 1, 0) * (0.35 * ac * smooth(0.1, 0.4, al))[:, None] + A(-0.15, -0.55, 0)
        d = lerp(d, fd, flap); L = lerp(L, 0.0275 + 0.010 * rim * smooth(0.3, 0.6, al), flap); lift = lerp(lift, 0.06 * one, flap); wd = lerp(wd, 0.0062 * one, flap); wob = wob * (1 - 0.8 * k)[:, None]    # the flap is short and sleek; only the hair under it is long
        t = t | (flap > 0.5)
        h = hairline(p); wd = lerp(wd, 0.0026 * one, h); L = lerp(L, 0.050 * one, h); d = lerp(d, vec(-0.75, -1, 0.1 * sg), h)
        L = L * np.maximum(0.25 + 0.75 * smooth(0.35, 1.0, furred(p)), 0.45 * (k > 0.1))
        cr = crown(p); fade = smooth(0.1, 0.7, cr); cr = (cr > 0.1) * 1.0; d = lerp(d, vec(-1, 0.1, 0.35 * np.clip(z / 0.1, -1, 1)), cr); wob = wob * (1 - 0.3 * cr)[:, None]
        L = lerp(L, 0.012 + 0.008 * fade + 0.014 * smooth(0.76, 0.62, x), cr); lift = lerp(lift, 0.10 + 0.12 * fade, cr); wd = lerp(wd, 0.0013 * one, cr); return d + wob, L, wd, lift, t
    def lay(n, d, lift): d = unit(d - n * np.einsum("ij,ij->i", d, n)[:, None]); return unit(d + n * np.broadcast_to(lift, len(n))[:, None])

    # ---- the short dense pile grows on a lighter copy of the smooth body
    m = bpy.data.meshes.new("pile"); m.from_pydata(S.tolist(), [], SF.tolist()); o.data = m; apply("DECIMATE", ratio=SKINS / len(SF)); apply("TRIANGULATE"); Q, QF = get(); QN = normals(Q, QF)
    if np.einsum("ij,ij->i", QN, Q - (Q - 0.01 * QN)).mean() < 0 or (QN[:, 1] * (Q[:, 1] - 0.7)).mean() < 0: QF = QF[:, ::-1]; QN = -QN
    H, HT, hw = body.near(Q); qw = held(H); d, L, wd, lift, t = flow(Q, QN); cover = furred(Q)
    pile = (lay(QN, d, np.minimum(lift, 0.4) + 0.3), np.minimum(L * SCALE * 0.5, 0.0085) * smooth(0.3, 0.8, cover) * (1 - hairline(Q))); qc = paint(Q)
    # ---- tufts, spread evenly
    tri = Q[QF]; ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2; mid = tri.mean(1); ug = np.array(NAMES)[held(mid).argmax(1)].astype(str)
    sp = np.where(crown(mid) > 0.1, SPACING * 0.33, np.where(np.char.startswith(ug, "tail"), SPACING * 0.60, np.where((on_ear(mid)[2] < 0.026) | ((hairline(mid) > 0.3) & (eared(mid) > 0.1)), SPACING * 0.62, np.where((mid[:, 1] < 0.36) | (eared(mid) > 0.3), SPACING * 0.8, SPACING)))); wt = ar / sp ** 2 * ((furred(mid) > 0.35) | (eared(mid) > 0.1) | (crown(mid) > 0.1))
    k = rng.choice(len(QF), int(wt.sum() * 5), p=wt / wt.sum()); b = rng.random((len(k), 2)); b = np.where(b.sum(1, keepdims=True) > 1, 1 - b, b); b = np.c_[1 - b.sum(1), b]; p = take(Q, QF[k], b); cell = SPACING; seen, keep = {}, []
    for i, q in enumerate(p):                               # a candidate too close to a kept one is dropped
        key = tuple(np.floor(q / cell).astype(int)); r2 = (sp[k[i]] * 0.8) ** 2
        if all(((p[j] - q) ** 2).sum() >= r2 for c in np.ndindex(3, 3, 3) for j in seen.get((key[0] + c[0] - 1, key[1] + c[1] - 1, key[2] + c[2] - 1), ())): seen.setdefault(key, []).append(i); keep.append(i)
    p, k, b = p[keep], k[keep], b[keep]; n = unit(take(QN, QF[k], b)); d, L, wd, lift, t = flow(p, n); free = (on_ear(p)[2] < 0.026) & (np.abs(p[:, 2]) > 0.09); own = unit(d); own = unit(own + n * np.maximum(0.07, 0.10 - np.einsum("ij,ij->i", own, n))[:, None]); d = np.where(free[:, None], own, lay(n, d, lift)); d0 = d.copy()    # on a thin flap, laying hair along the skin would turn it sideways at the rim
    long = (L * SCALE > 0.0165) & ((furred(p) > 0.2) | (eared(p) > 0.05)) | (crown(p) > 0.1); p, k, b, n, d, d0, L, wd, t, lift = (v[long] for v in (p, k, b, n, d, d0, L, wd, t, lift))
    for _ in range(8):                                      # no tuft may sink into her, nor stand off her more than its lift asks
        end = body.height(p + d * L[:, None]); half = body.height(p + d * L[:, None] * 0.5); sunk = np.minimum(end - 0.10 * L, half - 0.05 * L) < 0; high = (end > (0.10 + 1.1 * lift) * L + 0.01) & ~t
        d = np.where(sunk[:, None], unit(d + 0.12 * n), np.where(high[:, None], unit(d - 0.08 * n), d)); L = np.where(sunk, L * 0.97, L)
    ok = (np.einsum("ij,ij->i", d, d0) > 0.75) | (p[:, 0] < 0.40) | (p[:, 1] < 0.85); p, k, b, n, d, L, wd, t = (v[ok] for v in (p, k, b, n, d, L, wd, t))    # round her ears, one bent far off its way sticks out like a thorn
    p = p - n * (0.005 * hairline(p))[:, None]               # the first hairs come up through the skin; their square roots stay under it
    cr = crown(p); top = cr > 0.1; on = exact(p[top])[0]; own = np.zeros_like(p); own[top] = np.mean([exact(on + rng.normal(size=on.shape) * 0.0022)[1] for _ in range(6)], 0); p[top] = on - 0.0015 * n[top]    # neighbours share their colour, or the hair looks like tiles
    fc = np.clip(lerp(paint(p, 24), own, top * 1.0) * (1 + (0.10 * (1 - 0.7 * np.maximum(eared(p), top)) * rng.normal(size=len(p)))[:, None]), 0, 1); mix = rng.permutation(len(p))    # shuffled, so the first half is an even, thinner coat
    print("COAT pile triangles", len(QF), "points", len(Q), "tufts", len(p), "on tail and ears", int(t.sum())); assert len(QF) < 65536 and len(Q) < 65536
    if HOOK: HOOK(locals())                                 # blender/hyper/strands.py grows its strands from these same fields
    # ---- write
    LO, HI = A(-0.8, -0.05, -0.3), A(0.8, 1.0, 0.3)
    def oct8(n):
        n = n / np.abs(n).sum(1, keepdims=True); q = n[:, :2].copy(); neg = n[:, 2] < 0; sg = np.where(q >= 0, 1, -1); q[neg] = ((1 - np.abs(q[:, ::-1])) * sg)[neg]; return np.round(q * 127).astype("i1")
    u16 = lambda v: np.round((v * SCALE - LO) / (HI - LO) * 65535).clip(0, 65535).astype("<u2"); u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype("u1")
    qw = jaw(Q, qw); top = np.argsort(-qw, 1)[:, :4]; tw4 = np.take_along_axis(qw, top, 1); tw4 = np.round(tw4 / tw4.sum(1, keepdims=True) * 255).astype(int); tw4[:, 0] += 255 - tw4.sum(1); f = lambda v: v[mix]
    parts = {"pos": u16(Q), "nrm": oct8(QN), "col": u8(qc), "rough": u8(np.full(len(Q), 0.9)), "tag": np.zeros(len(Q), "u1"), "joint": top.astype("u1"), "weight": tw4.astype("u1"), "index": QF.astype("<u2"), "pdir": oct8(pile[0]), "plen": u8(pile[1] / PILE),
             "fpos": u16(f(p)), "fdir": oct8(f(d)), "flen": np.round(f(L) * SCALE / FUR_LENGTH * 65535).clip(0, 65535).astype("<u2"), "fwid": u8(f(wd) / FUR_WIDTH), "fcol": u8(f(fc)), "ftri": f(k).astype("<u2"), "fbar": u8(f(b)[:, 1:]), "ftag": np.zeros(len(p), "u1")}
    head = {"lo": LO.tolist(), "hi": HI.tolist(), "verts": len(Q), "tris": len(QF), "strands": len(p), "bones": [[n, None, [0, 0, 0]] for n in [*NAMES, "jaw"]], "eyes": [], "eyeR": 0.01, "nose": [0, 0, 0], "parts": {}}
    blob = b""
    for name, a in parts.items(): blob += b"\0" * (-len(blob) % 4); head["parts"][name] = [len(blob), a.dtype.kind + str(a.dtype.itemsize), a.shape[1] if a.ndim > 1 else 1]; blob += a.tobytes()
    h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); open(OUT, "wb").write(b"ZOE1" + struct.pack("<I", len(h)) + h + blob); print("COAT", OUT, round((8 + len(h) + len(blob)) / 1e6, 2), "MB")
    # ---- her own skin follows the smooth body wherever hair covers it
    tailed = smooth(0.25, 0.65, W[:, tails].sum(1)); start = slim(P, tailed); H, HT, hw = body.near(start)
    x, y, a = P[:, 0], P[:, 1], np.abs(P[:, 2]); loose = smooth(0.006, 0.013, np.linalg.norm(P - H, axis=1)) * (x < 0.74) * (y > 0.86) * (a > 0.085); cover = np.maximum(furred(P), loose)    # what stood off her head was the old ears: all of it goes
    BN = unit(take(body.N, HT, hw))
    if (body.N[:, 1] * (S[:, 1] - 0.7)).mean() < 0: BN = -BN
    return lerp(P, H - 0.002 * BN, cover), unit(lerp(N, BN, cover)), lerp(W, held(H), cover), np.c_[paint(P, 12), smooth(0.35, 0.9, cover)]
