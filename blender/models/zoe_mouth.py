# Zoë's mouth (KEV-562), called by zoe_rig.py. The Meshy model's is a line painted on solid skin. Here the skin is made
# finer round that line and cut along it, a jaw joint takes the lower half, and a real inside goes behind the lips: black
# lips, gums, throat, teeth and a tongue. The tongue has a second shape, "out": over her front lip, as when she pants.
# Sizes are the Meshy file's own; nose +x, up +y, her right side +z. Photos: IMG_3345, IMG_4083, IMG_4707.
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = lambda *v: np.array(v, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def smooth(a, b, x): t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

HINGE = A(0.665, 0.912, 0.006)                              # where her jaw turns, below and behind the eye
CORNER = 0.785                                              # the lips part in front of this
FINE = 0.0035                                               # longest edge at the lips
LIP, INNER, GUM, FLESH, THROAT, IVORY, TONGUE = A(.016, .013, .014), A(.075, .022, .025), A(.22, .055, .06), A(.13, .028, .032), A(.006, .002, .002), A(.62, .56, .44), A(.37, .080, .105)      # linear light
middle = lambda x: 0.010 + 0.03 * (np.asarray(x) - 0.80)    # she faces a hair to one side in the file
def lip(x, z): return np.interp(x, [.70, .785, .80, .83, .86, .88, .90], [.899, .8845, .8805, .8735, .8680, .8660, .8665]) + 0.0055 * np.exp(-((z - middle(x)) / 0.016) ** 2) * np.clip((x - 0.86) / 0.03, 0, 1)
above = lambda p: p[:, 1] - lip(p[:, 0], p[:, 2])

def hold(p, side=None):
    """How much of each place goes with the jaw. At the corners both lips go half way, and the cheek behind stretches between them."""
    x, y = p[:, 0], p[:, 1]; s = above(p); side = np.sign(s) if side is None else side; far = x - CORNER
    shared = 0.5 * (1 - smooth(0, 0.045, far)) * smooth(0.022 + 0.35 * np.maximum(-far, 0), 0, np.abs(s))
    return np.where(side >= 0, shared, 1 - shared) * smooth(0.665, 0.745, x) * smooth(0.80, 0.85, y)

def give(p, W, side=None): k = hold(p, side)[:, None]; return np.concatenate([W * (1 - k), k], 1)      # the jaw is the last joint

def finer(F, V):
    """Halve every edge that is too long for where it lies. Both sides of an edge decide alike, so no cracks."""
    P = V[0]; e = np.sort(np.concatenate([F[:, :2], F[:, 1:], F[:, [2, 0]]]), 1); u, back = np.unique(e, axis=0, return_inverse=True); back = back.reshape(3, -1).T
    m = (P[u[:, 0]] + P[u[:, 1]]) / 2; s = np.abs(above(m)); want = np.clip(np.where(m[:, 0] > CORNER - 0.012, FINE, 0.007) + 0.16 * np.maximum(s - 0.006, 0), 0, 0.012)
    long = (np.linalg.norm(P[u[:, 0]] - P[u[:, 1]], axis=1) > want) & (m[:, 0] > 0.70) & (m[:, 1] > 0.80) & (m[:, 1] < 0.95)
    new = np.full(len(u), -1); new[long] = len(P) + np.arange(long.sum()); V = [np.concatenate([v, (v[u[long, 0]] + v[u[long, 1]]) / 2]) for v in V]
    M = new[back]; n = (M >= 0).sum(1); out = [F[n == 0]]
    k = n == 3; (a, b, c), (d, e, f) = F[k].T, M[k].T; out += [np.stack(t, 1) for t in ((a, d, f), (d, b, e), (f, e, c), (d, e, f))]
    for r in range(3):                                      # turned so the one split (or whole) edge comes first
        G, H = np.roll(F, -r, 1), np.roll(M, -r, 1)
        k = (n == 1) & (H[:, 0] >= 0); (a, b, c), d = G[k].T, H[k, 0]; out += [np.stack(t, 1) for t in ((a, d, c), (d, b, c))]
        k = (n == 2) & (H[:, 0] < 0); (a, b, c), e, f = G[k].T, H[k, 1], H[k, 2]; out += [np.stack(t, 1) for t in ((a, b, e), (a, e, f), (f, e, c))]
    return np.concatenate(out), V, int(long.sum())

def cut(F, V):
    """Cut the skin along the lip line. Returns the faces, the points, which side each point is on (0: hers by place), and the line as a chain."""
    P = V[0]; s = above(P); s = np.where(np.abs(s) < 1e-7, 1e-7, s); up = s > 0; cross = (np.ptp(up[F].astype(int), axis=1) > 0) & (P[F][:, :, 0].max(1) > CORNER - 0.012) & (P[F][:, :, 1].min(1) > 0.8)
    keep, C = F[~cross], F[cross]; lone = np.where(up[C].sum(1) == 1, up[C].argmax(1), (~up[C]).argmax(1)); C = np.stack([C[np.arange(len(C)), (lone + i) % 3] for i in range(3)], 1)
    a, b, c = C.T; e = np.sort(np.concatenate([np.stack([a, b], 1), np.stack([a, c], 1)]), 1); u, back = np.unique(e, axis=0, return_inverse=True); back = back.ravel(); n, m = len(P), len(u)
    t = (s[u[:, 0]] / (s[u[:, 0]] - s[u[:, 1]]))[:, None]; mid = [v[u[:, 0]] * (1 - t) + v[u[:, 1]] * t for v in V]; V = [np.concatenate([v, x, x]) for v, x in zip(V, mid)]      # upper copies, then lower
    d, f = back[:len(C)], back[len(C):]; high = up[a]; one, two = n + np.where(high, 0, m), n + np.where(high, m, 0)
    F = np.concatenate([keep, np.stack([a, d + one, f + one], 1), np.stack([d + two, b, c], 1), np.stack([d + two, c, f + two], 1)])
    side = np.concatenate([np.zeros(n), np.ones(m), -np.ones(m)])
    # the line, joined up by place: points split for the picture count as one
    _, same = np.unique(np.round(mid[0] * 2e5).astype(int), axis=0, return_inverse=True); same = same.ravel(); at = np.zeros((same.max() + 1, 3)); at[same] = mid[0]; near = {}
    for i, j in zip(same[d], same[f]):
        if i != j: near.setdefault(i, set()).add(j); near.setdefault(j, set()).add(i)
    ends = [i for i, v in near.items() if len(v) == 1]; assert len(ends) == 2 and max(map(len, near.values())) == 2, f"the lip line is not one line: {len(ends)} ends"
    chain = [max(ends, key=lambda i: at[i][2])]; last = None
    while True:
        go = near[chain[-1]] - {last}
        if not go: break
        last = chain[-1]; chain.append(go.pop())
    assert len(chain) == len(near), "loose bits on the lip line"
    return F, V, side, at[chain]

def even(P, line):
    """The skin is coarse, so the cut has corners; its lips are evened out, and the skin beside them moves along."""
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; t = np.arange(0, run[-1], 0.0005); L = np.stack([np.interp(t, run, line[:, i]) for i in range(3)], 1); k = np.exp(-0.5 * (np.arange(-40, 41) / 14) ** 2); k /= k.sum()
    S = np.stack([np.convolve(np.pad(L[:, i], 40, mode="reflect", reflect_type="odd"), k, "valid") for i in range(3)], 1); move = (S - L) * smooth(0, 0.012, np.minimum(t, t[-1] - t))[:, None]
    near = np.where((P[:, 0] > 0.75) & (np.abs(above(P)) < 0.03))[0]; d = np.linalg.norm(P[near][:, None] - L[None, ::2], axis=2); i = d.argmin(1); P = P.copy(); P[near] += move[::2][i] * smooth(0.016, 0.001, d.min(1))[:, None]
    print("LIPS EVENED by at most", np.linalg.norm(move, axis=1).max().round(4)); return P, line + np.stack([np.interp(run, t, move[:, i]) for i in range(3)], 1)

def shell(rows):                                            # rows x columns of points into triangles
    r, c = rows.shape[:2]; k = np.arange(r * c).reshape(r, c); a, b, d, e = k[:-1, :-1], k[:-1, 1:], k[1:, :-1], k[1:, 1:]; return np.concatenate([np.stack([a, b, e], -1), np.stack([a, e, d], -1)]).reshape(-1, 3)
def normals(P, F):
    c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); n = np.zeros_like(P); [np.add.at(n, F[:, i], c) for i in range(3)]
    _, one = np.unique(np.round(P * 1e6).astype(int), axis=0, return_inverse=True); one = one.ravel(); t = np.zeros((one.max() + 1, 3)); np.add.at(t, one, n); return unit(t[one])

class Skin:
    """Her face as a wall the inside may not come through while her mouth is shut."""
    def __init__(s, P, F): f = F[(P[F][:, :, 0].min(1) > 0.70) & (P[F][:, :, 1].max(1) < 0.96)]; s.tree = BVHTree.FromPolygons(P.tolist(), f.tolist()); c = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]); s.n = unit(c); s.sign = np.sign((c * (P[f].mean(1) - A(0.82, 0.90, 0.01))).sum())
    def out(s, p):                                          # how far out through the skin, and which way is out
        h = [s.tree.find_nearest(Vector(q)) for q in p]; n = s.n[[x[2] for x in h]] * s.sign; d = p - np.array([x[0][:] for x in h]); far = np.linalg.norm(d, axis=1); return far * np.where((d * n).sum(1) > 0, 1, -1), n
    def keep(s, p, deep):
        for _ in range(12):
            o, n = s.out(p); bad = o > -deep
            if not bad.any(): break
            p = p - n * (np.maximum(o + deep, 0) * 1.05)[:, None]
        return p

def pouch(Q, skin):
    """Behind each point of the lips a line runs in over the gum and back to her throat, one above and one below."""
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; blend = np.exp(-0.5 * ((run[:, None] - run) / 0.005) ** 2) * np.gradient(run); blend /= blend.sum(1, keepdims=True)
    n = len(Q); part = smooth(0, 0.05, Q[:, 0] - CORNER)[:, None] * 0.9 + 0.1; into = A(1, 0, 1) * (np.stack([np.clip(Q[:, 0], 0.70, 0.835), Q[:, 1], middle(Q[:, 0])], 1) - Q); room = np.linalg.norm(into, axis=1, keepdims=True); into = into / room
    turn = np.linspace(0, np.pi, n); bits, both = [], []
    for side, steps in ((1, [(0, 0), (.0022, .0006), (.0050, .0050), (.0100, .0130), (.0180, .0200), (.0300, .0240)]), (-1, [(0, 0), (.0022, -.0006), (.0050, -.0030), (.0100, -.0045), (.0180, -.0090), (.0300, -.0100)])):
        rows = [Q + part * (into * np.minimum(d, room * 0.9) + A(0, h, 0)) for d, h in steps]; tint = [LIP, LIP, INNER, GUM, FLESH, FLESH * 0.8]
        for j, deep in ((2, 0.0012), (3, 0.0025), (4, 0.004), (5, 0.005)): 
            for _ in range(4): rows[j] = blend @ skin.keep(rows[j], deep * part[:, 0])      # a lone point pushed in would stand out as a spike
            rows[j] = skin.keep(rows[j], 0.0003 * part[:, 0])
        back = np.stack([np.full(n, 0.715), 0.885 + side * 0.014 * np.sin(turn), middle(0.715) + 0.026 * np.cos(turn)], 1); end = np.tile(A(0.700, 0.885, float(middle(0.70))), (n, 1))
        for t in (0.3, 0.65, 1.0): rows.append(rows[5] * (1 - t) + back * t); tint.append(FLESH * 0.8 * (1 - t) ** 1.5 + THROAT)
        rows.append(end); tint.append(THROAT); rows = np.array(rows); both.append(rows); k = hold(Q, np.full(n, side)); deep = np.array([0] * 6 + [0.3, 0.65, 1, 1])[:, None]
        f = shell(rows); bits.append((rows.reshape(-1, 3), f if side > 0 else f[:, ::-1], np.repeat(np.array(tint), n, 0), (k * (1 - deep) + 0.5 * deep).ravel()))
    seam = (both[0][:, [0, -1]] + both[1][:, [0, -1]]) / 2       # at the corners the upper and the lower half are one, or there'd be a slit
    for i, rows in enumerate(both): rows[:, [0, -1]] = seam; bits[i] = (rows.reshape(-1, 3), *bits[i][1:])
    return bits

def teeth(Q):
    """Small teeth in front, a long one at each side of them, and the pointed ones behind. The lower ones go with the jaw."""
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; front = np.interp(0, -(Q[:, 2] - middle(Q[:, 0])), run); bits = []
    def tooth(along, inset, base, tall, wide, jaw, lean=0.0):
        q = np.array([np.interp(front + along, run, Q[:, i]) for i in range(3)]); c = A(min(q[0], 0.835), q[1], float(middle(q[0]))); into = unit((c - q) * A(1, 0, 1)); way = 1 if jaw else -1
        root = q + into * inset + A(0, base, 0); r, c = 7, 10; a = np.arange(c + 1) / c * 2 * np.pi; t = np.linspace(0, 1, r)[:, None]; size = wide * np.sqrt(np.maximum(1 - t ** 1.7, 0)); along = np.cross(into, A(0, 1, 0))
        mid = root + t[..., None] * A(0, way * tall, 0) + (t ** 2)[..., None] * (-into * lean); ring = mid + size[..., None] * (np.cos(a)[None, :, None] * into * 0.8 + np.sin(a)[None, :, None] * along); f = shell(ring); p = ring.reshape(-1, 3)
        if (np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]) * (p[f].mean(1) - mid.mean((0, 1)))).sum() < 0: f = f[:, ::-1]
        bits.append((p, f, np.repeat(IVORY * (0.55 + 0.45 * smooth(0, 0.45, t)), c + 1, 0), np.full(len(p), float(jaw))))
    for s in (-1, 1):
        for k, a in enumerate((0.0032, 0.0096, 0.0158)): tooth(s * a, 0.0095, -0.004, 0.0046 + 0.0007 * k, 0.0027, True); tooth(s * a, 0.0075, 0.008, 0.0068 + 0.0006 * k, 0.0030, False)
        tooth(s * 0.0250, 0.0105, -0.004, 0.0165, 0.0038, True, 0.0025); tooth(s * 0.0350, 0.0095, 0.010, 0.0118, 0.0040, False, 0.001)
        for a, h, w in ((0.0500, 0.0050, 0.0034), (0.0615, 0.0060, 0.0042), (0.0740, 0.0072, 0.0050), (0.0880, 0.0085, 0.0062)): tooth(s * a, 0.0135, -0.004, h, w, True); tooth(s * (a + 0.005), 0.0105, 0.010, h + 0.001, w, False)
    return bits

def tongue():
    """In her mouth, and out over the front lip: x, y of its middle, half its width, its thickness, from root to tip."""
    lie = np.array([(.745, .864, .012, .007), (.775, .860, .021, .009), (.805, .865, .0225, .008), (.830, .8745, .0190, .007), (.850, .8805, .0125, .006), (.866, .8820, .0095, .005), (.873, .8820, .002, .002)])
    out = np.array([(.745, .864, .012, .007), (.785, .864, .0195, .009), (.830, .877, .0180, .0095), (.862, .883, .0145, .0092), (.888, .8855, .0145, .0092), (.905, .8815, .0205, .0088), (.917, .8740, .0240, .0084), (.927, .8630, .0220, .0072), (.931, .8540, .0150, .0052), (.932, .8495, .003, .002)])
    shapes = []; R, C = 34, 16; u = np.linspace(-1, 1, C + 1); round_ = np.sqrt(np.maximum(1 - u ** 2, 0)); across = np.r_[u, u[::-1]]
    for path in (lie, out):
        run = np.r_[0, np.cumsum(np.hypot(*np.diff(path[:, :2], axis=0).T))]; run /= run[-1]; t = 1 - (1 - np.linspace(0, 1, R)) ** 1.5; v = np.stack([np.interp(t, run, path[:, i]) for i in range(4)], 1)
        for _ in range(3): v[1:-1] = v[1:-1] * 0.5 + (v[:-2] + v[2:]) * 0.25
        d = unit(np.gradient(v[:, :2], axis=0)); x, y, w, h = v.T; top = h[:, None] * (0.75 * round_ - 0.22 * np.exp(-(u / 0.13) ** 2) + 0.35 * u ** 2); low = -h[:, None] * (0.45 * round_ - 0.35 * u ** 2); lift = np.concatenate([top, low[:, ::-1]], 1)
        shapes.append(np.stack([x[:, None] - d[:, 1:] * lift, y[:, None] + d[:, :1] * lift, middle(x)[:, None] + w[:, None] * across], -1))
    f = shell(shapes[0]); f = f[:, ::-1]; groove = 1 - 0.35 * np.exp(-(across / 0.10) ** 2); groove[C + 1:] = 0.7; tint = TONGUE * (groove * (0.25 + 0.75 * smooth(0, 0.45, np.linspace(0, 1, R)))[:, None])[..., None]
    return shapes[0].reshape(-1, 3), f, tint.reshape(-1, 3), np.ones(shapes[0].shape[0] * shapes[0].shape[1]), shapes[1].reshape(-1, 3)

def make(P, N, F, W, PAINT, uv):
    """Her skin, cut, with the jaw as one more joint; and the inside: points and normals in the mouth and out, faces, colour, how much goes with the jaw."""
    V, was = [P, N, W, PAINT, uv], len(F)
    for _ in range(8):
        F, V, more = finer(F, V)
        if not more: break
    F, V, side, line = cut(F, V); P, N, W, PAINT, uv = V; s = above(P); W = give(P, W, np.where(side == 0, np.sign(s), side)); P, line = even(P, line)
    wide = np.where(np.where(side == 0, s, side) > 0, 0.0026, 0.0042); dark = (smooth(1, 0.35, np.abs(s) / wide) * smooth(-0.004, 0.012, P[:, 0] - CORNER) * (P[:, 1] > 0.8))[:, None]; PAINT = PAINT * (1 - dark) + A(0.15, 0.13, 0.13, 1) * dark      # her black lips
    open_ = np.where(line[:, 0] > CORNER)[0]; Q = line[open_[0] - 1:open_[-1] + 2]; print("MOUTH triangles", was, "->", len(F), "; points along the lips", len(Q), "; width", np.ptp(Q[:, 2]).round(3), "; front", Q[:, 0].max().round(3))
    skin = Skin(P, F); bits = [(*b, b[0]) for b in pouch(Q, skin) + teeth(Q)] + [tongue()]
    for name, b in (("gums", bits[:2]), ("teeth", bits[2:-1]), ("tongue", bits[-1:])): o = np.concatenate([skin.out(x[0])[0] for x in b]); print("THROUGH THE SKIN, SHUT:", name, int((o > 0.0006).sum()), "of", len(o), "points, worst", o.max().round(4))
    count, faces = 0, []
    for b in bits: faces.append(b[1] + count); count += len(b[0])
    lie, out = bits[-1][0], bits[-1][4]; fangs = np.concatenate([b[0] for b in bits[2:-1] if b[3][0] == 1])      # the lower teeth: her tongue slides out between and over them
    for m in np.linspace(0, 1, 11):
        t = lie + (out - lie) * m; tree = BVHTree.FromPolygons(t.tolist(), bits[-1][1].tolist()); hit = [sum(tree.ray_cast(Vector(q), Vector((0, d, 0)), 0.1)[0] is not None for d in (1, -1)) == 2 for q in fangs]
        if any(hit): print("TEETH IN TONGUE", round(m, 1), "out:", sum(hit), "points, x", fangs[hit][:, 0].min().round(3), fangs[hit][:, 0].max().round(3), "side", np.abs(fangs[hit][:, 2] - middle(fangs[hit][:, 0])).min().round(3), np.abs(fangs[hit][:, 2] - middle(fangs[hit][:, 0])).max().round(3), "tip", fangs[hit][:, 1].max().round(3))
    G = np.concatenate(faces); at, tint, jaw, out = (np.concatenate([b[i] for b in bits]) for i in (0, 2, 3, 4)); print("INSIDE points", count, "triangles", len(G))
    return P, unit(N), F, W, PAINT, uv, (at, out), (normals(at, G), normals(out, G)), G, tint, jaw
