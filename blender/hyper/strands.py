# Zoë strand by strand (KEV-563), for still renders only: nothing here goes to the site.
# Runs the game's own build (zoe_rig.py) for its approved body, colours and lie of the coat, then grows about a million
# hairs from those fields instead of 16,000 tufts, and short fur on her face and paws, which the game only paints.
# Run: Blender -b -P blender/hyper/strands.py -- meshy.glb OUTDIR [share of the hairs, 1 = all]
# Sizes are the Meshy file's own (x 0.66 = metres); nose +x, up +y, her right side +z.
import os, runpy, sys, time
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
HERE = os.path.dirname(os.path.abspath(__file__)); MODELS = os.path.join(HERE, "..", "models"); sys.path.insert(0, MODELS)
import zoe_fur, zoe_eyes
from zoe_fur import A, unit, smooth, lerp, fbm, noise, take, normals
SRC, DIR = sys.argv[sys.argv.index("--") + 1:][:2]; SHARE = float((sys.argv[sys.argv.index("--") + 3:] or [1])[0])
rng = np.random.default_rng(8); T0 = time.time()
def say(*a): print("HAIR", f"{time.time() - T0:.0f}s", *a, flush=True)
GUIDES, BODY, FACE = 60000, int(900000 * SHARE), int(420000 * SHARE)
KB, KF = 12, 6                                              # points along a body hair, a face hair

def tree(p):
    t = KDTree(len(p)); [t.insert(q, i) for i, q in enumerate(p)]; t.balance(); return t
def nearest(t, p, k):
    out = np.array([[(h[1], h[2]) for h in t.find_n(q, k)] for q in p]); return out[..., 0].astype(int), out[..., 1]
def scatter(P, F, density, n):
    tri = P[F]; ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2; w = ar * density(tri.mean(1)); k = rng.choice(len(F), n, p=w / w.sum())
    b = rng.random((n, 2)); b = np.where(b.sum(1, keepdims=True) > 1, 1 - b, b); b = np.c_[1 - b.sum(1), b]; return (tri[k] * b[..., None]).sum(1), k, b
def parts(f, p, n=40000): return np.concatenate([f(p[i:i + n]) for i in range(0, len(p), n)])

def grow(L):
    G = type("G", (), L); body, NAMES = G.body, np.array(G.NAMES); S, SF, P, F, N = G.S, G.SF, G.P, G.F, G.N
    SN = normals(S, SF); SN = SN if (SN[:, 1] * (S[:, 1] - 0.7)).mean() > 0 else -SN; body.N = SN
    haired = lambda p: np.maximum(G.furred(p), smooth(0.05, 0.15, G.eared(p)))

    # ================ her coat
    dens = lambda m: (haired(m) > 0.4) * np.where(np.char.startswith(NAMES[G.held(m).argmax(1)].astype(str), "tail"), 3.2, np.where(G.eared(m) > 0.2, 2.6, np.where(m[:, 1] < 0.42, 3.4, 1.0)))
    gp, gk, gb = scatter(S, SF, dens, GUIDES); gn = unit(take(SN, SF[gk], gb)); d, Ln, _, lift, _ = G.flow(gp, gn); say("guides", len(gp), "length", np.quantile(Ln, [0, .5, 1]).round(3))
    gname = NAMES[G.held(gp).argmax(1)].astype(str); tail = np.char.startswith(gname, "tail"); ear = G.eared(gp); flap = smooth(0.034, 0.020, zoe_fur.on_ear(gp)[2])
    x, y, z = gp.T; ruff = smooth(0.34, 0.46, x) * smooth(0.45, 0.6, y) * (1 - ear) * ~tail
    Ln = Ln * np.clip(rng.normal(1.12, 0.13, len(Ln)), 0.7, 1.5); loft = (0.010 + 0.30 * lift * Ln * 0.55) * rng.uniform(0.35, 1.25, len(Ln)); loft[flap > 0.5] *= 0.45
    al, ac, _, run = zoe_fur.on_ear(gp); rim = flap * np.maximum(smooth(0.45, 0.95, np.abs(ac)), smooth(0.45, 0.9, al)); Ln = Ln * (1 + 0.45 * flap + 2.3 * rim * rng.uniform(0.35, 1.15, len(Ln)) + 0.45 * ear * (1 - flap)); loft = loft * (1 + 0.8 * flap + 1.5 * rim)    # wisps fringe the flap (IMG_5608)
    shin = ~tail * smooth(0.46, 0.34, y); hock = smooth(-0.1, -0.8, gn[:, 0]); Ln = np.maximum(Ln, (0.040 + 0.045 * hock * smooth(0.14, 0.24, y)) * shin); loft = np.maximum(loft, (0.009 + 0.012 * hock) * shin * rng.uniform(0.4, 1.3, len(Ln))); breech = ~tail * hock * smooth(0.34, 0.46, y) * smooth(0.74, 0.62, y) * (x < 0); Ln = Ln * (1 + 0.22 * breech)      # her britches
    free = tail | (Ln * lift > 0.055) | ((rim > 0.45) & (rng.random(len(Ln)) < 0.75))                       # the plume and the long feathers stand off her and fall by their own weight
    trunk = np.isin(gname, ("body", "spine", "chest", "neck", "frontLBlade", "frontRBlade", "hindL", "hindR")) * (1 - ear) * (1 - breech) * smooth(0.42, 0.52, y); flank = trunk * smooth(0.03, 0.10, np.abs(z))
    d = lerp(unit(d), unit(np.stack([np.full(len(y), -0.62), np.full(len(y), -1.0), 0 * y], 1)), 0.72 * flank * (1 - ruff)); Ln = Ln * (1 + 0.35 * trunk * smooth(0.56, 0.48, y) * smooth(0.45, 0.30, x)); Ln = Ln * (1 - 0.26 * trunk * (1 - ruff) * smooth(0.50, 0.60, y))      # on her sides it falls as much as it runs back (IMG_0976)
    t = d - gn * np.einsum("ij,ij->i", d, gn)[:, None]; way = unit(t); v = unit(way + gn * (0.35 + 0.9 * lift)[:, None]); v[tail] = unit(d[tail]); path = [gp - 0.001 * gn]; p = path[0]; step = Ln / (KB - 1)
    heavy = np.where(tail, 0.9, 0.55 + 0.4 * ruff); at = gn
    for i in range(1, KB):
        s = i / (KB - 1); p = p + v * step[:, None]; H, T, w = body.near(p); at = unit(take(SN, T, w)); h = np.einsum("ij,ij->i", p - H, at)
        want = loft * np.sin(np.pi * min(0.5, 0.15 + s * 0.6)); lie = unit(way - at * np.einsum("ij,ij->i", way, at)[:, None]); pull = np.clip((want - h) / np.maximum(step, 1e-4), -0.75, 0.9)
        hug = unit(lie + at * pull[:, None] * 0.8 + A(0, -1, 0) * (0.30 * s * heavy)[:, None]); fall = unit(v + A(0, -1, 0) * (0.055 + 0.13 * s * heavy)[:, None] * np.where(tail, 0.8, 1)[:, None])
        v = unit(np.where(free[:, None], fall, 0.45 * v + 0.55 * hug)); low = h < 0.0015 + 0.004 * s; v = np.where(low[:, None], unit(v + at * 0.5), v); p = np.where((h < 0.001)[:, None], H + at * 0.0015, p); path.append(p)
    path = np.stack(path, 1); say("guides laid")
    W = np.concatenate([G.held(gp[i:i + 20000]) for i in range(0, len(gp), 20000)]).astype(np.float32); W = np.concatenate([W, np.zeros((len(W), 1), np.float32)], 1)    # the jaw comes last

    r, k, b = scatter(S, SF, dens, BODY); rn = unit(take(SN, SF[k], b)); gt = tree(gp); near, dist = nearest(gt, r, 3); say("body hairs rooted")
    w = 1 / (dist + 0.0015) ** 2; agree = np.einsum("ijk,ik->ij", gn[near], rn); w = w * np.clip(agree, 0.01, 1) ** 2; w /= w.sum(1, keepdims=True)
    big = rng.permutation(len(gp))[:9000]; lock = big[nearest(tree(gp[big]), r, 1)[0][:, 0]]        # the lock each hair belongs to
    small_p, small = r[:BODY // 14], None; small = nearest(tree(small_p), r, 1)[0][:, 0]             # and the wisp inside it
    under = rng.random(BODY) < 0.30; fly = rng.random(BODY) < 0.035; ts = np.linspace(0, 1, KB); part = near[np.arange(BODY), w.argmax(1)]
    size = np.where(under, rng.uniform(0.40, 0.68, BODY), rng.uniform(0.80, 1.08, BODY)); out = np.empty((BODY, KB, 3), np.float32)
    wave = rng.uniform(0, 6.28, (len(gp), 2)); curly = 0.0018 + 0.0050 * np.maximum(np.maximum(ear * (1 - flap), rim), 0.7 * ruff) + 0.0026 * tail
    stray = gn * rng.normal(0.0012, 0.0042, len(gp))[:, None] + np.cross(gn, way) * rng.normal(0, 0.0085, len(gp))[:, None]; stray *= (np.clip(Ln / 0.10, 0.12, 1.6) * (1 + 0.9 * ruff) * (1 - 0.35 * trunk * (1 - ruff)))[:, None]; grown = rng.uniform(0.80, 1.12, len(gp)); tight = 0.42 + 0.33 * ruff + 0.25 * rim    # each lock goes a little its own way
    own = lambda idx: np.einsum("ij,ijkl->ikl", w[idx], path[near[idx]] - path[near[idx]][:, :, :1])
    def shape(idx): return r[idx][:, None] - 0.001 * rn[idx][:, None] + own(idx)
    for a in range(0, BODY, 60000):
        i = np.arange(a, min(a + 60000, BODY)); q = shape(i); c = shape(small[i]); g = lock[i]; big_c = path[g]; odd = np.linalg.norm(r[i] - gp[g], axis=1)
        same = (np.einsum("ij,ij->i", gn[g], rn[i]) > 0.6) & (odd < 0.035); q = q + (c - q) * (0.72 * ts ** 1.1 * np.where(fly[i], 0.15, 1)[:, None])[..., None]
        q = q + (big_c - q) * ((tight[g] * same * np.where(fly[i], 0.1, 1) * np.where(tail[part[i]], 0.5, 1))[:, None] * ts ** 1.5)[..., None] + (stray[g] * same[:, None])[:, None] * (ts ** 1.4)[None, :, None]
        axis = unit(np.cross(q[:, -1] - q[:, 0], rn[i])); ph = wave[g]; amp = curly[part[i]][:, None] * ts ** 1.2; run = np.linalg.norm(q[:, -1] - q[:, 0], axis=1)[:, None] * ts
        q = q + axis[:, None] * (amp * np.sin(run * 105 + ph[:, :1]))[..., None] + rn[i][:, None] * (0.5 * amp * np.cos(run * 105 + ph[:, 1:]))[..., None]
        fz = rng.normal(size=(len(i), 2, 3)) * np.where(fly[i], 0.0085, 0.0011)[:, None, None]; q = q + fz[:, 0, None] * ts[:, None] ** 1.5 + fz[:, 1, None] * (np.sin(np.pi * ts) * 0.5)[:, None]
        f = ts[None] * np.minimum(size[i] * grown[g], 1.12)[:, None] * (KB - 1); j = np.minimum(f.astype(int), KB - 2); f = (f - j)[..., None]; rows = np.arange(len(i))[:, None]; out[i] = q[rows, j] * (1 - f) + q[rows, j + 1] * f
    say("body hairs shaped"); col = parts(lambda p: G.paint(p, 10), r, 60000); say("body hairs coloured")
    kind = np.where(tail[part], 2, np.where(flap[part] > 0.5, 3, np.where(ear[part] > 0.3, 4, np.where(under, 1, 0))))
    top = np.argsort(-W[part], 1)[:, :4]; tw = np.take_along_axis(W[part], top, 1)
    np.savez(DIR + "/body.npz", wisp=small.astype(np.uint32), lock=lock.astype(np.uint32), pts=out, col=col.astype(np.float32), kind=kind.astype(np.uint8), joint=top.astype(np.uint8), weight=(tw / tw.sum(1, keepdims=True)).astype(np.float32), nrm=rn.astype(np.float32))

    sw = np.concatenate([G.held(S[i:i + 20000]) for i in range(0, len(S), 20000)]); stop = np.argsort(-sw, 1)[:, :4]; stw = np.take_along_axis(sw, stop, 1)      # a whole layer under the coat: her own skin has holes where the solid clumps came off
    np.savez(DIR + "/under.npz", pts=(S - 0.004 * SN).astype(np.float32), tri=SF.astype(np.int32), col=parts(lambda p: G.paint(p, 6), S, 60000).astype(np.float32), joint=stop.astype(np.uint8), weight=(stw / stw.sum(1, keepdims=True)).astype(np.float32), keep=(G.furred(S) > 0.6))

    # ================ short fur: her face, the top of her head and her paws
    eyes = list(zoe_eyes.EYES.values())
    def bare(p):
        """1 where no hair grows: the leather of her nose, her eyes, the line of her lips."""
        x, y, z = p.T; out = np.zeros(len(p))
        for at, s in eyes:
            o = unit(A(1, 0.05, 0.75 * s)); nose = unit(np.cross(A(0, 1, 0), o)) * s; up = unit(A(0, 1, 0) - o * o[1]); q = p - at; a, b = q @ nose, q @ up
            out = np.maximum(out, (np.hypot(a / 0.0178, b / np.where(b > 0, 0.0134, 0.0146)) < 1) & (np.linalg.norm(q, axis=1) < 0.04))
        return out
    fd = lambda m: (1 - smooth(0.35, 0.75, haired(m))) * np.where(m[:, 1] < 0.3, 0.55, 1.0) * np.where(m[:, 0] > 0.80, 1.7, 1.0) * (m[:, 1] > 0.012)
    P0, N0 = P, N; V2, F2 = np.r_[P, LID[0]], np.r_[F[LID[2]], LID[1] + len(P)]; N2 = np.r_[N, LID[3]]      # her skin with the real lids in it, not the painted eyes
    r, k, b = scatter(V2, F2, fd, int(FACE * 1.25)); n = unit(take(N2, F2[k], b)); T3, w3 = NEAR(r); u = take(G_uv, T3, w3); split = np.ptp(G_uv[T3], axis=1).max(1) > 0.3; u[split] = G_uv[T3[split, 0]]; pc = PX[(u[:, 1] * PX.shape[0]).astype(int).clip(0, PX.shape[0] - 1), (u[:, 0] * PX.shape[1]).astype(int).clip(0, PX.shape[1] - 1)]
    lum = pc @ A(0.3, 0.59, 0.11); leather = (r[:, 0] > 0.868) & (r[:, 1] > 0.885) & (nose_dark(r) > 0.5); say("face", len(r), "on leather", int(leather.sum()))
    ok = (bare(r) < 0.5) & ~leather; r, n, pc = (v[ok][:FACE] for v in (r, n, pc)); x, y, z = r.T; a = np.abs(z); sg = np.clip(z / 0.03, -1, 1); one = np.ones(len(r))
    for at, s in eyes: q = np.linalg.norm(r - at, axis=1); rim = smooth(0.0250, 0.0180, q)[:, None]; pc = pc * (1 - rim) + A(0.24, 0.215, 0.20) * np.clip(rng.normal(1, 0.5, len(r)), 0.25, 2.3)[:, None] * rim      # the painted eye is not hair colour
    paw = y < 0.3; back = smooth(0.90, 0.70, x)
    d = np.stack([-one, np.where(y > 0.96, 0.18, -0.10) - 0.65 * smooth(0.98, 0.88, y) * back, sg * (0.22 + 0.25 * smooth(0.06, 0.02, a))], 1)
    for at, s in eyes:                                      # hair parts round the eye and runs away from it
        q = r - at; m = np.linalg.norm(q, axis=1); d = d + 1.5 * unit(q) * smooth(0.050, 0.016, m)[:, None]
    d = np.where(paw[:, None], np.stack([0.55 * one, -one, 0 * one], 1), d); d = d + np.stack([fbm(r + j, 22) for j in (2, 12, 22)], 1) * 0.28 + rng.normal(size=r.shape) * 0.09
    ln = 0.0078 + 0.008 * smooth(0.88, 0.78, x) + 0.010 * smooth(0.80, 0.70, x) + 0.018 * smooth(0.76, 0.66, x) * smooth(1.0, 0.92, y)
    for at, s in eyes: ln = ln * (0.55 + 0.45 * smooth(0.018, 0.046, np.linalg.norm(r - at, axis=1)))
    ln = np.where(paw, 0.012, ln) * np.clip(rng.normal(1, 0.18, len(r)), 0.5, 1.6); t = unit(d - n * np.einsum("ij,ij->i", d, n)[:, None]); stand = np.where(paw, 0.30, 0.26 + 0.12 * smooth(0.8, 0.7, x)) * rng.uniform(0.7, 1.4, len(r))
    ts = np.linspace(0, 1, KF); v = unit(t + n * stand[:, None]); end = unit(t + n * (stand * 0.35)[:, None] + A(0, -0.10, 0)); q = r[:, None] - 0.0006 * n[:, None] + ln[:, None, None] * (v[:, None] * ts[:, None] + (end - v)[:, None] * (ts[:, None] ** 2) * 0.5)
    c = nearest(tree(r[:len(r) // 9]), r, 1)[0][:, 0]; q = q + (q[c] - q) * (0.42 * ts ** 1.3)[None, :, None]
    close = np.min([np.linalg.norm(r - at, axis=1) for at, _ in eyes], 0) < 0.075; whole = zoe_fur.Surface(V2, F2); whole.N = N2; g = q[close]      # round her eyes the skin folds; no hair may dive under a fold
    for j in range(1, KF): H, T, w = whole.near(g[:, j]); m = unit(take(N2, T, w)); h = np.einsum("ij,ij->i", g[:, j] - H, m); want = 0.0004 + 0.0016 * ts[j]; g[:, j] += m * np.maximum(want - h, 0)[:, None]
    q[close] = g; say("face hairs shaped")
    W = parts(G.held, r).astype(np.float32); W = G.jaw(r, W).astype(np.float32); hd = NAMES.tolist().index("head")
    for at, s in eyes: h = 1 - smooth(0.055, 0.105, np.linalg.norm(r - at, axis=1))[:, None]; W[:, :] = W * (1 - h) + np.eye(W.shape[1])[hd] * h
    top = np.argsort(-W, 1)[:, :4]; tw = np.take_along_axis(W, top, 1)
    np.savez(DIR + "/face.npz", pts=q.astype(np.float32), col=pc.astype(np.float32), kind=np.where(paw, 6, 5).astype(np.uint8), joint=top.astype(np.uint8), weight=(tw / tw.sum(1, keepdims=True)).astype(np.float32), nrm=n.astype(np.float32)); say("done")

# the leather of her nose, by place: dark in her picture and in front of the hair
def nose_dark(p):
    u = take(G_uv, *NEAR(p)); h, w = PX.shape[:2]; o = 0
    for dx, dy in ((0, 0), (5, 0), (-5, 0), (0, 5), (0, -5)): o = o + (PX[(u[:, 1] * h + dy).astype(int).clip(0, h - 1), (u[:, 0] * w + dx).astype(int).clip(0, w - 1)] @ A(0.3, 0.59, 0.11) < 0.24)
    return o / 5
def NEAR(p): H, T, w = SKIN.near(p); return T, w
keep = zoe_fur.marks
def marks(P, F, uv, px): global G_uv, PX, SKIN; keep(P, F, uv, px); G_uv, PX, SKIN = uv, px, zoe_fur.Surface(P, F)
make = zoe_eyes.make
def lids(*a): global LID; o = make(*a); LID = (o[1][0], o[4], o[0], o[2][0]); return o
zoe_eyes.make = lids; zoe_fur.marks, zoe_fur.HOOK = marks, grow
sys.argv = ["zoe_rig.py", "--", SRC, DIR + "/zoe-rigged.glb"]; os.makedirs(DIR, exist_ok=True)
runpy.run_path(os.path.join(MODELS, "zoe_rig.py"), run_name="__main__")
