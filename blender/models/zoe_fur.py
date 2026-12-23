# Zoë's coat (KEV-562), called by zoe_rig.py. The Meshy model's fur is solid: clumps with spiky ends. Here the clumps are
# smoothed off her body, the solid plume shrinks to a slim tail, and soft hair is rooted all over instead. Her face and
# paws stay as approved. Writes the coat in the format src/scenes/zoe-model.ts reads.
# Sizes are the Meshy file's own (SCALE turns them into the game's); nose +x, up +y, her right side +z.
import json, struct
import bpy, numpy as np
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
noise = Noise(); fbm = lambda p, s: noise(p * s) * 0.6 + noise(p * s * 2.3 + 7) * 0.3 + noise(p * s * 5.1 + 3) * 0.15
hexc = lambda h: A(*[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
BLACK, SLATE, SILVER, PALE, WHITE, CREAM = map(hexc, ("1c1d20", "585d66", "888e98", "b0b4bc", "e9e5dd", "dccbb2"))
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
def normals(P, F):
    n = np.zeros_like(P); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for i in range(3): np.add.at(n, F[:, i], c)
    return unit(n)
def edges(F): e = np.sort(np.concatenate([F[:, :2], F[:, 1:], F[:, ::2]]), axis=1); return np.unique(e, axis=0)
def relax(V, E, times, k=0.5, mask=1):
    deg = np.maximum(np.bincount(E.ravel(), minlength=len(V))[:, None], 1)
    for _ in range(times): t = np.zeros_like(V); np.add.at(t, E[:, 0], V[E[:, 1]]); np.add.at(t, E[:, 1], V[E[:, 0]]); V = V + k * mask * (t / deg - V)
    return V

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
    apply("TRIANGULATE")
    def get(): return np.array([v.co[:] for v in o.data.vertices]), np.array([f.vertices[:] for f in o.data.polygons])
    P, F = get(); e = edges(F); lab = np.arange(len(P))
    while True:                                             # keep the one big piece
        new = lab.copy(); np.minimum.at(new, e[:, 0], lab[e[:, 1]]); np.minimum.at(new, e[:, 1], lab[e[:, 0]]); new = new[new]
        if (new == lab).all(): break
        lab = new
    main = lab == np.bincount(lab).argmax(); ids = np.cumsum(main) - 1; F = ids[F[main[F].all(1)]]; return P[main], F, o, apply, get

def grow(P, N, F, W, NAMES, J, joints, colour, SCALE, OUT):
    """P, N, F, W: the Meshy skin and its joints. joints(p) = joint weights at any place. colour = each point's colour in the picture.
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
        x, y, _ = p.T; face = facing(p); return smooth(0.015, -0.045, face) * smooth(0.075, 0.12, y)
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
        L = L * (0.25 + 0.75 * smooth(0.35, 1.0, furred(p))); return d + wob, L, wd, lift, t
    def lay(n, d, lift): d = unit(d - n * np.einsum("ij,ij->i", d, n)[:, None]); return unit(d + n * np.broadcast_to(lift, len(n))[:, None])

    # ---- the short dense pile grows on a lighter copy of the smooth body
    m = bpy.data.meshes.new("pile"); m.from_pydata(S.tolist(), [], SF.tolist()); o.data = m; apply("DECIMATE", ratio=SKINS / len(SF)); apply("TRIANGULATE"); Q, QF = get(); QN = normals(Q, QF)
    if np.einsum("ij,ij->i", QN, Q - (Q - 0.01 * QN)).mean() < 0 or (QN[:, 1] * (Q[:, 1] - 0.7)).mean() < 0: QF = QF[:, ::-1]; QN = -QN
    H, HT, hw = body.near(Q); qw = held(H); d, L, wd, lift, t = flow(Q, QN); cover = furred(Q)
    pile = (lay(QN, d, np.minimum(lift, 0.4) + 0.3), np.minimum(L * SCALE * 0.5, 0.0085) * smooth(0.3, 0.8, cover)); qc = paint(Q)
    # ---- tufts, spread evenly
    tri = Q[QF]; ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2; mid = tri.mean(1); ug = np.array(NAMES)[held(mid).argmax(1)].astype(str)
    sp = np.where(np.char.startswith(ug, "tail"), SPACING * 0.60, np.where(mid[:, 1] < 0.36, SPACING * 0.8, SPACING)); wt = ar / sp ** 2 * (furred(mid) > 0.35)
    k = rng.choice(len(QF), int(wt.sum() * 5), p=wt / wt.sum()); b = rng.random((len(k), 2)); b = np.where(b.sum(1, keepdims=True) > 1, 1 - b, b); b = np.c_[1 - b.sum(1), b]; p = take(Q, QF[k], b); cell = SPACING; seen, keep = {}, []
    for i, q in enumerate(p):                               # a candidate too close to a kept one is dropped
        key = tuple(np.floor(q / cell).astype(int)); r2 = (sp[k[i]] * 0.8) ** 2
        if all(((p[j] - q) ** 2).sum() >= r2 for c in np.ndindex(3, 3, 3) for j in seen.get((key[0] + c[0] - 1, key[1] + c[1] - 1, key[2] + c[2] - 1), ())): seen.setdefault(key, []).append(i); keep.append(i)
    p, k, b = p[keep], k[keep], b[keep]; n = unit(take(QN, QF[k], b)); d, L, wd, lift, t = flow(p, n); d = lay(n, d, lift)
    long = L * SCALE > 0.0165; p, k, b, n, d, L, wd, t, lift = (v[long] for v in (p, k, b, n, d, L, wd, t, lift))
    for _ in range(8):                                      # no tuft may sink into her, nor stand off her more than its lift asks
        end = body.height(p + d * L[:, None]); half = body.height(p + d * L[:, None] * 0.5); sunk = np.minimum(end - 0.10 * L, half - 0.05 * L) < 0; high = (end > (0.10 + 1.1 * lift) * L + 0.01) & ~t
        d = np.where(sunk[:, None], unit(d + 0.12 * n), np.where(high[:, None], unit(d - 0.08 * n), d)); L = np.where(sunk, L * 0.97, L)
    fc = np.clip(paint(p, 24) * (1 + (0.10 * rng.normal(size=len(p)))[:, None]), 0, 1); mix = rng.permutation(len(p))    # shuffled, so the first half is an even, thinner coat
    print("COAT pile triangles", len(QF), "points", len(Q), "tufts", len(p), "on the tail", int(t.sum())); assert len(QF) < 65536 and len(Q) < 65536
    # ---- write
    LO, HI = A(-0.8, -0.05, -0.3), A(0.8, 1.0, 0.3)
    def oct8(n):
        n = n / np.abs(n).sum(1, keepdims=True); q = n[:, :2].copy(); neg = n[:, 2] < 0; sg = np.where(q >= 0, 1, -1); q[neg] = ((1 - np.abs(q[:, ::-1])) * sg)[neg]; return np.round(q * 127).astype("i1")
    u16 = lambda v: np.round((v * SCALE - LO) / (HI - LO) * 65535).clip(0, 65535).astype("<u2"); u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype("u1")
    top = np.argsort(-qw, 1)[:, :4]; tw4 = np.take_along_axis(qw, top, 1); tw4 = np.round(tw4 / tw4.sum(1, keepdims=True) * 255).astype(int); tw4[:, 0] += 255 - tw4.sum(1); f = lambda v: v[mix]
    parts = {"pos": u16(Q), "nrm": oct8(QN), "col": u8(qc), "rough": u8(np.full(len(Q), 0.9)), "tag": np.zeros(len(Q), "u1"), "joint": top.astype("u1"), "weight": tw4.astype("u1"), "index": QF.astype("<u2"), "pdir": oct8(pile[0]), "plen": u8(pile[1] / PILE),
             "fpos": u16(f(p)), "fdir": oct8(f(d)), "flen": np.round(f(L) * SCALE / FUR_LENGTH * 65535).clip(0, 65535).astype("<u2"), "fwid": u8(f(wd) / FUR_WIDTH), "fcol": u8(f(fc)), "ftri": f(k).astype("<u2"), "fbar": u8(f(b)[:, 1:]), "ftag": np.zeros(len(p), "u1")}
    head = {"lo": LO.tolist(), "hi": HI.tolist(), "verts": len(Q), "tris": len(QF), "strands": len(p), "bones": [[n, None, [0, 0, 0]] for n in NAMES], "eyes": [], "eyeR": 0.01, "nose": [0, 0, 0], "parts": {}}
    blob = b""
    for name, a in parts.items(): blob += b"\0" * (-len(blob) % 4); head["parts"][name] = [len(blob), a.dtype.kind + str(a.dtype.itemsize), a.shape[1] if a.ndim > 1 else 1]; blob += a.tobytes()
    h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); open(OUT, "wb").write(b"ZOE1" + struct.pack("<I", len(h)) + h + blob); print("COAT", OUT, round((8 + len(h) + len(blob)) / 1e6, 2), "MB")
    # ---- her own skin follows the smooth body wherever hair covers it
    cover = furred(P); tailed = smooth(0.25, 0.65, W[:, tails].sum(1)); start = slim(P, tailed); H, HT, hw = body.near(start); BN = unit(take(body.N, HT, hw))
    if (body.N[:, 1] * (S[:, 1] - 0.7)).mean() < 0: BN = -BN
    return lerp(P, H - 0.002 * BN, cover), unit(lerp(N, BN, cover)), lerp(W, held(H), cover), np.c_[paint(P, 12), smooth(0.35, 0.9, cover)]
