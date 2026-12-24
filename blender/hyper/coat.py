# Grows the coat of Zoë's head (KEV-563): a hand-set groom (GUIDES), locks, and each hair's colour from IMG_5290 through the matched camera.
# The photo and everything made from it stay out of git. Run by portrait.py.
import time
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
import head as H, match
from head import smooth, unit, curve
rng = np.random.default_rng(5); lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
# where (her left side), which way it lies, how long (mm), how far it stands off (0 flat, 1 upright), how tightly it locks
GUIDES = [((0.090, 0.010, -0.002), (-0.8, 0.5, 0.2), 4, .25, .1), ((0.060, 0.004, 0.008), (-1, 0.12, 0.1), 7, .22, .2), ((0.065, 0.024, -0.020), (-1, 0.1, -0.30), 8, .22, .2), ((0.095, 0.010, -0.042), (-0.3, 0.8, -0.7), 3.2, .3, .1),
  ((0.060, 0.026, -0.046), (-0.7, 0.1, -0.7), 9, .35, .2), ((0.085, 0.005, -0.062), (-0.5, 0, -1), 9, .45, .3), ((0.030, 0.012, 0.014), (-1, 0.12, 0.35), 8, .25, .2), ((0.012, 0.004, 0.027), (-1, 0.10, 0.5), 10, .30, .3), ((-0.020, 0.010, 0.040), (-1, 0.15, 0.2), 15, .30, .45), ((-0.065, 0.006, 0.045), (-1, 0.25, 0), 20, .16, .6),
  ((0.000, 0.026, 0.020), (-0.35, 0.45, 0.8), 11, .40, .4), ((-0.022, 0.044, 0.018), (-0.8, 0.55, 0.05), 17, .32, .5), ((0.014, 0.022, -0.003), (-0.1, 0.5, -0.9), 6, .22, .1), ((0.004, 0.034, -0.017), (-0.5, 0.45, -1), 9, .28, .3), ((-0.018, 0.047, -0.003), (-1, 0.5, -0.35), 14, .28, .4), ((0.025, 0.031, -0.030), (-0.8, 0.25, -0.7), 12, .26, .35),
  ((-0.020, 0.050, -0.030), (-0.6, 0.35, -1), 24, .32, .65), ((-0.045, 0.057, -0.048), (-0.25, 0.50, -1), 48, .45, .9), ((-0.070, 0.056, -0.025), (-0.35, 0.60, -1), 66, .50, .9), ((-0.055, 0.053, 0.012), (-0.6, 0.6, -0.6), 40, .35, .7), ((0.020, 0.028, -0.066), (-0.7, 0.15, -0.8), 20, .35, .5), ((-0.020, 0.030, -0.078), (-0.4, 0.15, -1), 44, .35, .7), ((-0.030, 0.000, -0.085), (-0.4, 0, -1), 46, .30, .7),
  ((-0.120, 0.062, -0.060), (-0.30, 0.75, -1), 95, .60, .85), ((-0.120, 0.000, 0.015), (-1, 0.2, -0.3), 45, .12, .8), ((-0.090, 0.010, -0.130), (0.05, 0.02, -1), 90, .35, .85), ((-0.085, 0.030, -0.240), (0.0, 0.10, -1), 95, .35, .85), ((-0.180, 0.110, -0.220), (-0.2, 0.45, -1), 85, .5, .85), ((-0.180, 0.0, -0.05), (-1, 0, -0.3), 70, .4, .8)]
OUTLINE = [(480, 130), (640, 122), (760, 125), (900, 150), (960, 65), (1090, 75), (1225, 160), (1290, 290), (1262, 440), (1200, 500), (1150, 560), (1225, 660), (1250, 770), (1320, 880), (1340, 1217), (1270, 1600), (900, 1830), (650, 1830), (330, 1500), (215, 1217), (215, 1000), (225, 900), (215, 800), (240, 700), (215, 560), (115, 545), (68, 460), (70, 360), (175, 225), (310, 155)]
HOLES = [((633, 704), (136, 132)), ((451, 437), (66, 64)), ((853, 402), (66, 64)), ((630, 1410), (150, 75)), ((655, 895), (95, 40))]     # nose, eyes, collar, open mouth: not hair
def inside(u):
    x, y = u.T; k = np.zeros(len(u), bool); q = np.array(OUTLINE, float)
    for (x1, y1), (x2, y2) in zip(q, np.roll(q, -1, 0)): k ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-9) + x1)
    for (cx, cy), (a, b) in HOLES: k &= ((x - cx) / a) ** 2 + ((y - cy) / b) ** 2 > 1
    return k
def sdf(p, lids=False, n=150000): return np.concatenate([H.head(p[i:i + n, 0][:, None, None], np.abs(p[i:i + n, 1])[:, None, None], p[i:i + n, 2][:, None, None], lids=lids)[:, 0, 0] for i in range(0, len(p), n)])
def lean(p, lids=False, e=0.0006): return unit(np.stack([sdf(p + e * v, lids) - sdf(p - e * v, lids) for v in np.eye(3)], 1))
def tree(p): t = KDTree(len(p)); [t.insert(q, i) for i, q in enumerate(p)]; t.balance(); return t
def near(t, p): return np.array([t.find(q)[1] for q in p])
class Photo:
    def __init__(s, bpy, path):
        i = bpy.data.images.load(path); i.colorspace_settings.name = "Non-Color"; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1, :, :3]; s.a = a[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)); s.dim = w, h; bpy.data.images.remove(i)
    def at(s, u): x = ((u[:, 0] * match.K + match.CROP[0]) / 2).astype(int); y = ((u[:, 1] * match.K + match.CROP[1]) / 2).astype(int); h, w = s.a.shape[:2]; return s.a[y.clip(0, h - 1), x.clip(0, w - 1)], (x >= 0) & (x < w) & (y >= 0) & (y < h)
def down():
    """Which way is down for a sitting dog looking up: the phone was tipped about 50 degrees toward the floor."""
    R = match.camera()[1]; return unit(0.62 * R[1] + 0.78 * R[2])

def groom(r, n):
    g = [(np.array(p) * (1, s, 1), np.array(d, float) * (1, s, 1), L, f, c) for p, d, L, f, c in GUIDES for s in (1, -1)]; gp = np.array([q[0] for q in g]); gd = unit(np.array([q[1] for q in g])); gv = np.array([q[2:] for q in g], float); d, v = np.empty_like(r), np.empty((len(r), 3))
    for i in range(0, len(r), 100000): q = r[i:i + 100000]; w = 1 / (((q[:, None] - gp) ** 2).sum(-1) + 0.004 ** 2) ** 1.9; w /= w.sum(1, keepdims=True); d[i:i + 100000] = w @ gd; v[i:i + 100000] = np.exp(w @ np.log(gv))
    return d, v
def wander(p, f, seed):
    """Smooth unevenness: a few sines in random directions."""
    q = np.random.default_rng(seed); k = q.normal(size=(7, 3)) * f; ph = q.uniform(0, 6.28, (3, 7)); return np.stack([np.sin(p @ k.T + ph[i]).mean(1) for i in range(3)], 1)

def grow(P, F, ears, photo, share=1.0, K=10, say=print):
    t0 = time.time(); G = down(); tri = P[F]; ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1); m = tri.mean(1)
    dens = np.where(m[:, 0] > -0.085, 3.0, 1.0) * np.where((m[:, 0] > 0.01), 1.5, 1.0) * np.where(m[:, 0] < -0.21, 0.1, 1)
    N = int(1000000 * share); k = rng.choice(len(F), N, p=ar * dens / (ar * dens).sum()); b = rng.random((N, 2)); b = np.where(b.sum(1, keepdims=True) > 1, 1 - b, b); r = tri[k, 0] + b[:, :1] * (tri[k, 1] - tri[k, 0]) + b[:, 1:] * (tri[k, 2] - tri[k, 0])
    ok = sdf(r, False) > -0.0025
    q = (r - H.NOSE - (0, 0, -0.0025)) / (0.0130, 0.0160, 0.0125); ok &= (q ** 2).sum(1) > 1                                                               # leather
    for s in (1, -1): e = (r - H.EYE * (1, s, 1)); M = np.array([1, s, 1]); a_, b_ = (e * M) @ H.AA, (e * M) @ H.BB; ok &= ~((np.hypot(a_ / (H.WIDE + 0.0010), b_ / np.where(b_ > 0, H.HIGH + 0.0010, H.LOW + 0.0010)) < 1) & (np.linalg.norm(e, axis=1) < 0.02))
    lz = H.lipline(r[:, 0]); ok &= ~((np.abs(r[:, 2] - lz + 0.001) < 0.0022) & (r[:, 0] > 0.03)); ok &= ~((r[:, 2] < lz + 0.001) & (r[:, 2] > lz - 0.0085) & (r[:, 0] > 0.066) & (np.abs(r[:, 1]) < 0.0165)); r = r[ok]; n = lean(r); d, v = groom(r, n); L, lift, tight = v.T; L = L / 1000; kind = np.zeros(len(r), int)
    # the feather that hangs from behind each ear
    beh = np.exp(-(((r - (-0.074, 0, 0.006)) * (1, 0, 1) / (0.022, 1, 0.026)) ** 2).sum(1)) * (np.abs(r[:, 1]) > 0.03); L = L * (1 + 0.95 * beh); d = d + beh[:, None] * 1.5 * np.stack([0.5 + 0 * L, 0.30 * np.sign(r[:, 1]), -0.9 + 0 * L], 1); tight = np.maximum(tight, 0.9 * beh)
    # the ears themselves
    E = []
    for s, (g, out) in ears.items():
        nu, nv = g.shape[:2]; ne = int(75000 * share); u, t = rng.random(ne) ** 0.9, rng.uniform(-1, 1, ne); edge = rng.random(ne) < 0.22; t = np.where(edge, np.sign(t) * (1 - rng.random(ne) * 0.07), t); i, j = u * (nu - 1.001), (t + 1) / 2 * (nv - 1.001); i0, j0 = i.astype(int), j.astype(int); fi, fj = (i - i0)[:, None], (j - j0)[:, None]
        p = (g[i0, j0] * (1 - fi) + g[i0 + 1, j0] * fi) * (1 - fj) + (g[i0, j0 + 1] * (1 - fi) + g[i0 + 1, j0 + 1] * fi) * fj; al = unit(g[i0 + 1, j0] - g[i0, j0]); ac = unit(g[i0, j0 + 1] - g[i0, j0]); no = unit(np.cross(ac, al)) * s; face = np.where(rng.random(ne) < 0.72, 1, -1)[:, None]; no = no * np.sign((no * (match.camera()[0] - p)).sum(1, keepdims=True)) * face
        rim = smooth(0.55, 1.0, np.abs(t)); LL = (0.010 + 0.005 * smooth(0.4, 1, u) + 0.022 * rim ** 2 * rng.uniform(0.1, 1.4, ne)); dd = al + ac * (np.sign(t) * (0.15 + 0.75 * rim))[:, None] + 0.4 * G * rim[:, None]; E.append((p, no, dd, LL, np.full(ne, 0.11), np.full(ne, 0.8), np.full(ne, 1)))
    r, n, d, L, lift, tight, kind = (np.concatenate([a_] + [e[i] for e in E]) for i, a_ in enumerate((r, n, d, L, lift, tight, kind))); M = len(r); say(f"{time.time() - t0:.0f}s roots {M}")
    for s in (1, -1):                                               # hair parts round each eye and stays out of it
        e = r - H.EYE * (1, s, 1); far = np.linalg.norm(e, axis=1); w = smooth(0.026, 0.015, far) * (kind == 0); d = unit(d) * (1 - 0.75 * w)[:, None] + unit(e - n * (e * n).sum(1, keepdims=True)) * w[:, None]; L = L * (1 - 0.62 * smooth(0.028, 0.0145, far) * (kind == 0)); lift = lift * (1 - 0.3 * w); inner = smooth(0.036, 0.018, far) * smooth(0.002, 0.010, (e * (1, s, 1)) @ H.AA) * (kind == 0); L = L * (1 - 0.45 * inner); lift = lift * (1 - 0.75 * inner)
    long = smooth(0.012, 0.040, L); L = L * np.exp(0.16 * wander(r, 260, 1)[:, 0] * 2) * np.clip(rng.normal(1, 0.17, M), 0.45, 1.5); d = unit(d) + 0.42 * wander(r, 190, 2) + 0.30 * wander(r, 520, 3) + rng.normal(size=r.shape) * 0.07; t = unit(d - n * (d * n).sum(1, keepdims=True)); v = unit(t + n * (lift * rng.uniform(0.6, 1.5, M))[:, None]); p = r - 0.0008 * n; path = [p]; step = L / (K - 1); floor = np.minimum(0.0005 + 0.05 * L, 0.004) * rng.uniform(0.3, 1.8, M)
    for i in range(1, K):
        s = i / (K - 1); p = p + v * step[:, None]; dist = sdf(p); bad = np.nonzero(dist < floor * s)[0]
        if len(bad): g = lean(p[bad]); p[bad] += g * (floor[bad] * s - dist[bad])[:, None]; w = v[bad]; w = w - g * np.minimum((w * g).sum(1, keepdims=True), 0); v[bad] = unit(w + 0.05 * g)
        v = unit(v + t * 0.10 + G * (0.02 + 0.30 * long * s)[:, None]); path.append(p)
    q = np.stack(path, 1).astype(np.float32); say(f"{time.time() - t0:.0f}s laid")
    ts = np.linspace(0, 1, K)[None, :, None]; same = lambda c: ((n[c] * n).sum(1) > 0.5) & (kind[c] == kind) & (np.linalg.norm(r[c] - r, axis=1) < 0.012 + 0.012 * long)
    order = rng.permutation(M); small = order[:M // 16]; big = order[:M // 150]; far_ = order[:M // 700]; cs, cb = small[near(tree(r[small]), r)], big[near(tree(r[big]), r)]; fly = np.where(rng.random(M) < 0.05, 0.1, 1.0)
    base = q.copy(); q += (base[cs] - base) * (0.70 * (0.35 + 0.65 * tight) * same(cs) * fly)[:, None, None] * ts ** 1.0; stray = rng.normal(size=(M, 3)) * L[:, None] * (0.12 + 0.13 * long[:, None])
    q += ((base[cb] - base) + stray[cb][:, None]) * (0.62 * tight ** 1.4 * same(cb) * fly)[:, None, None] * ts ** 1.5
    cf = far_[near(tree(r[far_]), r)]; base = q.copy(); q += ((base[cf] - base) * 0.45 + (rng.normal(size=(M, 3)) * L[:, None] * 0.22)[cf][:, None]) * (long * (kind == 0) * same(cf) * fly)[:, None, None] * ts ** 1.7      # the big locks of her ruff
    ph = rng.uniform(0, 6.28, (M, 2)); sd = unit(np.cross(n, t)); amp = (0.0002 + 0.075 * L * long)[:, None] * np.where(kind == 1, 0.5, 1)[:, None] * ts[..., 0] ** 1.3; run = L[:, None] * ts[..., 0]; q += sd[:, None] * (amp * np.sin(run * 120 + ph[cb][:, :1]))[..., None] + n[:, None] * (0.45 * amp * np.cos(run * 120 + ph[cb][:, 1:]))[..., None]
    q += rng.normal(size=(M, 1, 3)) * (0.035 * L * np.where(fly < 1, 2.5, 1))[:, None, None] * ts ** 1.5; say(f"{time.time() - t0:.0f}s locked")
    beh = np.concatenate([beh, np.zeros(M - len(beh))]); trim = np.zeros(M, bool); uv = match.pixels(q.reshape(-1, 3))[0].reshape(M, K, 2)
    for s in (1, -1): e = match.pixels((H.EYE * (1, s, 1) + 0.0112 * unit(match.camera()[0] - H.EYE * (1, s, 1)))[None])[0][0]; trim |= (np.linalg.norm((uv - e) / (43, 36), axis=2) < 1).any(1)
    keep = ~trim; say("trimmed off her eyes", int(trim.sum())); new = np.cumsum(keep) - 1; back = lambda c_: np.where(keep[c_], new[c_], 0)[keep]; cb, cs = back(cb), back(cs); q, r, n, L, kind, beh = (v[keep] for v in (q, r, n, L, kind, beh)); M = len(r)
    # colour: what the photo shows where this hair lies; hidden hairs borrow from the nearest seen one, on either side
    see = BVHTree.FromPolygons(P.tolist(), F.tolist()); cam = match.camera()[0]; mid = q[:, K // 2]; u, _ = match.pixels(mid); c, okp = photo.at(u); front = (n * unit(cam - r)).sum(1); seen = okp & inside(u) & (front > 0.12); idx = np.nonzero(seen)[0]; blocked = np.array([see.ray_cast(Vector(mid[i] + 0.001 * n[i]), Vector(cam - mid[i]), 0.5)[0] is not None for i in idx]); seen[idx[blocked]] = False; say(f"{time.time() - t0:.0f}s seen {seen.mean():.2f}")
    for k_ in (0, 1): src = rng.permutation(np.nonzero(seen & (kind == k_) & ((k_ == 0) | (c.max(1) < 0.55) | (np.ptp(c, axis=1) > 0.25)))[0])[:50000]; pool = np.concatenate([r[src], r[src] * (1, -1, 1)]); hid = np.nonzero((~seen | (((k_ == 1) | (beh > 0.25)) & (c.max(1) > 0.5) & (np.ptp(c, axis=1) < 0.2))) & (kind == k_))[0]; Tk = tree(pool); own = np.tile(src, 2); c[hid] = np.array([c[own[[h[1] for h in Tk.find_n(x, 30 if k_ == 0 else 6)][:: 1 if k_ == 0 else 6]]].mean(0) for x in r[hid]])
    under = np.nonzero(~seen & (kind == 0) & (r[:, 2] < -0.058) & (np.abs(r[:, 1]) < 0.036 + 0.1 * np.maximum(-0.09 - r[:, 2], 0)) & (r[:, 0] < 0.07))[0]; c[under] = np.array([0.86, 0.82, 0.80])      # white under her chin, where the photo only sees chin
    return dict(pts=q, col=lin(c.astype(np.float64)), length=L, kind=kind, lock=cb, wisp=cs, ear=np.maximum(beh, kind == 1), root=r, seen=seen)
