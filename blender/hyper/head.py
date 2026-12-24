# Zoë's head, built from scratch for still renders (KEV-563). No game shape in here.
# Metres. The middle of her eyes is the origin; +x out of her nose, +y her left, +z up. Built as one half, then mirrored.
# Run on its own for a bare clay check against the photo: see check.py
import numpy as np
import openvdb as vdb
def smooth(a, b, x): t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def curve(xs, ys, x):
    """A smooth line through the given stations (monotone cubic, so it never bulges between them)."""
    xs, ys = np.array(xs, float), np.array(ys, float); h = np.diff(xs); s = np.diff(ys) / h; m = np.r_[s[0], np.where(s[1:] * s[:-1] > 0, 2 * s[1:] * s[:-1] / np.where(s[1:] + s[:-1] == 0, 1, s[1:] + s[:-1]), 0), s[-1]]
    x = np.clip(x, xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1); t = (x - xs[i]) / h[i]
    return ys[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h[i] * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * h[i] * t * t * (t - 1)
def join(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def cut(a, b, k): return -join(-a, b, k)                      # a without b
def ball(x, y, z, c, r): r = np.broadcast_to(r, 3); q = np.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2); return (q - 1) * r.min()
def rod(x, y, z, a, b, ra, rb):
    a, b = np.array(a), np.array(b); d = b - a; t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / (d @ d), 0, 1)
    return np.sqrt((x - a[0] - t * d[0]) ** 2 + (y - a[1] - t * d[1]) ** 2 + (z - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)

# ---- the measurements that make her her
X   = [-0.135, -0.105, -0.065, -0.025, 0.006, 0.028, 0.055, 0.080, 0.098]
TOP = [ 0.018,  0.032,  0.0405, 0.0390, 0.0275, 0.0145, 0.0080, 0.0025, -0.003]
BOT = [-0.060, -0.074, -0.082, -0.078, -0.072, -0.069, -0.066, -0.063, -0.059]
WID = [ 0.036,  0.053,  0.0585, 0.0555, 0.0465, 0.0345, 0.0270, 0.0245, 0.0200]
EYE, BALL = np.array([-0.0088, 0.0338, 0.0]), 0.0112           # centre of her left eyeball, and its radius
LOOK = unit(np.array([1.0, -0.05, 0.14]))                        # the way the socket faces
NOSEWARD = unit(np.cross(LOOK, [0, 0, 1.0])); NOSEWARD = NOSEWARD if NOSEWARD[1] < 0 else -NOSEWARD
UPWARD = unit(np.cross(NOSEWARD, LOOK)); UPWARD = UPWARD if UPWARD[2] > 0 else -UPWARD
SLANT = np.radians(9)                                           # the outer corner sits a little higher
AA, BB = NOSEWARD * np.cos(SLANT) - UPWARD * np.sin(SLANT), UPWARD * np.cos(SLANT) + NOSEWARD * np.sin(SLANT)
WIDE, HIGH, LOW = 0.0098, 0.0077, 0.0072                        # half the opening, corner to corner; above; below
lipline = lambda x: curve([0.020, 0.035, 0.055, 0.075, 0.092, 0.105], [-0.0480, -0.0535, -0.0530, -0.0505, -0.0480, -0.0475], x)
NOSE = np.array([0.0965, 0.0, -0.0195])

def head(x, y, z, lids=True):
    top, bot, wid = (curve(X, q, x[:, 0, 0])[:, None, None] for q in (TOP, BOT, WID)); mid = top * 0.46 + bot * 0.54; h = np.where(z > mid, top - mid, mid - bot); p = 2.35
    d = ((np.abs(y) / wid) ** p + (np.abs(z - mid) / h) ** p) ** (1 / p); d = (d - 1) * np.minimum(wid, h) * 0.92; d = np.maximum(d, x - 0.0915) if False else join(d, ball(x, y, z, (0.080, 0.0, -0.030), (0.0205, 0.0250, 0.0300)), 0.004); d = -join(-d, -(x - 0.0985), 0.012)
    g = lambda c, r: np.exp(-(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2))
    d = d - 0.0060 * g((-0.012, 0.0270, 0.0235), (0.017, 0.0145, 0.0095))       # brow
    d = d - 0.0050 * g((-0.026, 0.0480, -0.0160), (0.026, 0.0200, 0.0110))      # cheekbone under and behind the eye
    d = d - 0.0070 * g((-0.052, 0.0560, -0.0400), (0.030, 0.0250, 0.0280))      # cheek muscle
    d = d + 0.0060 * g((0.018, 0.0270, -0.0120), (0.016, 0.0120, 0.0140))       # the hollow in front of the eye
    d = d + 0.0032 * g((0.012, 0.0190, 0.0040), (0.012, 0.0090, 0.0100))       # room for the inner corner
    d = d + 0.0030 * g((-0.012, 0.0, 0.0500), (0.030, 0.0060, 0.0200))          # furrow down the forehead
    d = d + 0.0040 * g((-0.050, 0.0520, 0.0300), (0.022, 0.0200, 0.0150))       # temple
    d = d - 0.0036 * g((0.078, 0.0225, -0.0330), (0.018, 0.0130, 0.0110))       # whisker pads
    d = join(d, rod(x, y, z, (-0.075, 0.0, -0.030), (-0.190, 0.0, -0.130), 0.060, 0.082), 0.030); d = join(d, ball(x, y, z, (-0.185, 0, -0.245), (0.110, 0.112, 0.150)), 0.05)       # neck and chest
    lz = lipline(x[:, 0, 0])[:, None, None]; under = smooth(0.0015, -0.0035, z - lz) * smooth(0.022, 0.045, x) * smooth(-0.075, -0.060, z)
    d = d + 0.0042 * under + 0.0035 * under * smooth(0.080, 0.096, x)                                            # the lower jaw tucks inside the upper lip
    gap = 0.0007 + 0.0050 * smooth(0.070, 0.093, x) * smooth(0.016, 0.004, y); slot = np.maximum(np.abs(z - lz + gap * 0.6) - gap, 0.026 - x); d = cut(d, np.maximum(slot, -(d + 0.009)), 0.0012)
    if lids:
        r = np.stack([x - EYE[0], y - EYE[1], z - EYE[2]], -1); n = np.sqrt((r ** 2).sum(-1)); o, a, b = r @ LOOK, r @ AA, r @ BB
        d = d + 0.0035 * np.exp(-(np.maximum(n - 0.0145, 0) / 0.0045) ** 2) * smooth(-0.010, 0.004, o) * 0.6
        d = join(d, np.maximum(n - (BALL + 0.0024), -o - 0.001), 0.0040)                                          # lid skin over the ball
        t = np.clip(np.abs(a) / WIDE, 0, 1); lim = np.where(b > 0, HIGH * (1 - t ** 2.9), LOW * (1 - t ** 2.7)); hole = np.maximum(np.maximum(np.abs(b) - lim, (np.abs(a) - WIDE)), -o); d = cut(d, hole, 0.0009)
        d = cut(d, n - (BALL + 0.0010), 0.0004)
        crease = np.abs(b - (HIGH * 1.42 * (1 - 0.55 * np.clip(np.abs(a) / 0.0135, 0, 1) ** 2))) ; d = d + 0.0012 * np.exp(-(crease / 0.0011) ** 2) * (np.abs(a) < 0.0135) * (o > 0) * (n < 0.0175)
    return d

def nose(x, y, z):
    """The leather, on its own finer grid. u forward, v up, from the middle of it."""
    u, y, v = (x - NOSE[0]) / 0.96, y / 0.96, (z - NOSE[2]) / 0.96
    d = ball(u, y, v, (-0.0030, 0, 0.0012), (0.0135, 0.0165, 0.0120)); d = join(d, ball(u, y, v, (-0.0010, 0.0098, 0.0000), (0.0110, 0.0080, 0.0108)), 0.0045); d = join(d, ball(u, y, v, (-0.0005, 0, -0.0060), (0.0090, 0.0118, 0.0100)), 0.006)
    d = np.maximum(d, -(u + 0.0100)); d = join(d, rod(u, y, v, (-0.0110, 0.0, 0.0050), (-0.0060, 0.0, 0.0070), 0.0060, 0.0040), 0.006)
    hole = ball(u, y, v, (0.0105, 0.0088, -0.0022), (0.0085, 0.0042, 0.0034)); d = cut(d, hole, 0.0016)                            # nostril
    slit = np.maximum(rod(u, y, v, (0.0090, 0.0100, -0.0035), (0.0020, 0.0185, -0.0062), 0.0021, 0.0011), -0.02); d = cut(d, slit, 0.0014)     # the comma's tail, round the wing
    d = d + 0.0017 * np.exp(-(y / 0.0008) ** 2) * smooth(0.001, -0.004, v) + 0.0008 * np.exp(-(y / 0.0022) ** 2) * smooth(0.006, -0.002, v)             # the line down the middle
    return d

def mesh(f, lo, hi, step):
    """Half the shape on a grid, mirrored, as (points, quads)."""
    lo, hi = np.array(lo, float), np.array(hi, float); ny = int(round(hi[1] / step)); ax = [np.arange(lo[0], hi[0], step), np.arange(0, ny + 1) * step, np.arange(lo[2], hi[2], step)]; out = []
    for i in range(0, len(ax[0]), 24): x, y, z = np.meshgrid(ax[0][i:i + 24], ax[1], ax[2], indexing="ij"); out.append(f(x, y, z).astype(np.float32))
    d = np.concatenate(out); d = np.concatenate([d[:, :0:-1], d], 1); d = np.clip(d, -3 * step, 3 * step); g = vdb.FloatGrid(3 * step); g.copyFromArray(d); p, q = g.convertToQuads(0.0)
    edge = ((p < 1.6) | (p > np.array(d.shape) - 2.6)).any(1); q = q[~edge[q].any(1)]                    # no lids where the shape runs off the grid
    return p * step + np.array([lo[0], -ny * step, lo[2]]), q[:, ::-1]

def ear(side, nu=90, nv=60):
    """The leather flap: up and out from its root, over the fold, tip hanging. side +1 is her left. Returns a grid of points (along, across)."""
    root, bow, fold, tip = EARS[side]; s = np.linspace(0, 1, nu)[:, None]; P = [np.array(q, float) for q in (root, bow, fold, tip)]
    seg = np.array([0, 0.34, 0.60, 1.0]); path = np.stack([curve(seg, [p[k] for p in P], s[:, 0]) for k in range(3)], 1)
    turn = smooth(0.25, 0.75, s); fwd = unit(np.array([0.55, 0.0, -0.80]) * (1 - turn) + np.array([0.62, -0.80 * side, -0.05]) * turn)      # the root cups forward, the hanging part faces out and front
    along = unit(np.gradient(path, axis=0)); across = unit(fwd - along * (along * fwd).sum(1, keepdims=True)); out = unit(np.cross(across, along)) * side
    half = curve([0, 0.25, 0.55, 0.85, 1.0], [0.022, 0.026, 0.024, 0.012, 0.0015], s[:, 0]); t = np.linspace(-1, 1, nv); cup = curve([0, 0.4, 1], [0.95, 0.35, 0.12], s[:, 0])
    return path[:, None] + across[:, None] * (half[:, None] * t)[..., None] + out[:, None] * (half[:, None] * cup[:, None] * (0.5 - t ** 2))[..., None], out
# root, highest bow, over the fold, tip; her two ears sit a little differently in IMG_5290
EARS = {1: ((-0.070, 0.036, 0.012), (-0.066, 0.068, 0.021), (-0.050, 0.089, 0.013), (-0.030, 0.097, -0.018)),
        -1: ((-0.070, -0.036, 0.010), (-0.064, -0.068, 0.012), (-0.044, -0.088, 0.000), (-0.024, -0.093, -0.030))}
