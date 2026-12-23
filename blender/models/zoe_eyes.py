# Zoë's eyes (KEV-562), called by zoe_rig.py. The Meshy model has them painted on skin made of a few big triangles, so
# they can't close. Here a round patch at each eye is cut out and replaced by a fine one with a real opening and lids that
# slide shut over a ball (src/scenes/zoe-meshy.ts makes the ball itself). The patch wears her own picture, with the
# painted eye covered by dark fur.
# Sizes are the Meshy file's own; nose +x, up +y, her right side +z. In a patch: a runs to her nose, b up, h out of her.
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = lambda *v: np.array(v, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def smooth(a, b, x): t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

EYES = {"R": (A(0.7986, 1.0160, 0.0745), 1), "L": (A(0.8050, 1.0155, -0.0545), -1)}      # the middle of each painted pupil
BALL, WIDE, UP, DOWN = 0.0220, 0.0160, 0.0116, 0.0130      # radius of the ball; half the opening's width; its height above and below
LID, CUT, EDGE = 0.0011, 0.022, 0.037                      # thickness of a lid; skin this near goes; the patch reaches this far, under what stays
HALF, GRID, PIXELS, ROUND, RINGS = 0.040, 200, 384, 96, 22   # half the width we look at, and places looked at; pixels in the picture; points round the opening, and outwards
SHUT = 0.62                                                # where the lids meet, as a share of the lower half
DARK = A(0.060, 0.052, 0.050)

def blur(v, s):
    k = np.exp(-0.5 * (np.arange(-int(3 * s), int(3 * s) + 1) / s) ** 2); k /= k.sum(); n = len(k) // 2
    for ax in (0, 1): v = np.apply_along_axis(lambda r: np.convolve(np.pad(r, n, mode="edge"), k, "valid"), ax, v)
    return v

def make(P, N, F, UV, px):
    """px: her picture, top row first. Returns which triangles stay, the patches, their picture (open above, shut below, solid where the shut one shows), and where the balls go."""
    high, wide = px.shape[:2]; mid = P[F].mean(1); near = np.where((mid[:, 0] > 0.6) & (mid[:, 1] > 0.85))[0]; tree = BVHTree.FromPolygons(P.tolist(), F[near].tolist())
    keep = np.ones(len(F), bool); patches, pictures, balls = [], [], {}; rng = np.random.default_rng(11)
    for i, (side, (at, z)) in enumerate(EYES.items()):
        out = unit(A(1, 0.05, 0.75 * z)); nose = unit(np.cross(A(0, 1, 0), out)) * z; up = unit(A(0, 1, 0) - out * out[1])
        # ---- the surface as it is, seen straight on: height, normal and colour
        line = np.linspace(-HALF, HALF, GRID); b, a = np.meshgrid(line, line, indexing="ij"); start = at + a[..., None] * nose + b[..., None] * up + out * 0.2
        spot, which = np.zeros((GRID * GRID, 3)), np.zeros(GRID * GRID, int); way = Vector(-out)
        for k, s in enumerate(start.reshape(-1, 3)):
            hit = tree.ray_cast(Vector(s), way, 0.4); assert hit[0] is not None, "nothing under the eye patch"
            spot[k], which[k] = hit[0][:], near[hit[2]]
        T = F[which]; p, q, r = (P[T[:, j]] for j in range(3)); area = lambda u, v: np.linalg.norm(np.cross(u, v), axis=1)
        w = np.stack([area(q - spot, r - spot), area(p - spot, r - spot), area(p - spot, q - spot)], 1) + 1e-12; w /= w.sum(1, keepdims=True); mix = lambda V: (V[T] * w[..., None]).sum(1)
        t = mix(UV) * A(wide, high) - 0.5; x0, y0 = np.floor(t).astype(int).T; fx, fy = (t - np.floor(t)).T[..., None]; get = lambda x, y: px[y.clip(0, high - 1), x.clip(0, wide - 1)]
        col = ((get(x0, y0) * (1 - fx) + get(x0 + 1, y0) * fx) * (1 - fy) + (get(x0, y0 + 1) * (1 - fx) + get(x0 + 1, y0 + 1) * fx) * fy).reshape(GRID, GRID, 3)
        raw = ((spot - at) @ out).reshape(GRID, GRID); nrm = unit(mix(N)).reshape(GRID, GRID, 3); far = np.hypot(a, b)
        def ask(V, a, b):
            x, y = ((np.stack([a, b]) + HALF) / (2 * HALF) * (GRID - 1)).clip(0, GRID - 1.001); x0, y0 = x.astype(int), y.astype(int); fx, fy = x - x0, y - y0
            if V.ndim == 3: fx, fy = fx[..., None], fy[..., None]
            return (V[y0, x0] * (1 - fx) + V[y0, x0 + 1] * fx) * (1 - fy) + (V[y0 + 1, x0] * (1 - fx) + V[y0 + 1, x0 + 1] * fx) * fy
        # ---- the ball sits where the painted one bulges
        dome = lambda a, b: np.sqrt(np.maximum(BALL ** 2 - a ** 2 - b ** 2, 0)); disc = far < 0.011; deep = np.median((raw - dome(a, b))[disc]) - 0.0004
        soft = blur(raw, 0.0016 / (line[1] - line[0])); calm = smooth(0.0165, 0.0215, far); skin = soft + (raw - soft) * calm
        def height(a, b):
            h, d = ask(skin, a, b), deep + dome(a, b) + LID; d = np.where(np.hypot(a, b) < BALL * 0.985, d, -1); k = 0.0012; m = np.clip(0.5 + 0.5 * (d - h) / k, 0, 1); return h + (d - h) * m + k * m * (1 - m)
        # ---- the patch: rings from the edge of the lids outwards, open, half shut and shut
        turn = np.arange(ROUND) / ROUND * 2 * np.pi; c, s = np.cos(turn), np.sin(turn); tall = np.where(s > 0, UP, DOWN); tilt = -0.0012 * c                      # inner corner a little lower
        ea, eb = WIDE * c, tall * np.sign(s) * np.abs(s) ** 1.25 + tilt; share = (np.arange(RINGS) / (RINGS - 1)) ** 1.35
        ga, gb = ea + (EDGE * c - ea) * share[:, None], eb + (EDGE * s - eb) * share[:, None]
        meet = -SHUT * DOWN * np.abs(s) ** 1.25 + tilt; slide = (meet - eb) * (1 - share[:, None]) ** 2.2; sink = 0.0007 * smooth(0.0205, 0.024, np.hypot(ga, gb))
        shapes = []
        for shut in (0, 0.5, 1):
            y = gb + slide * shut; ball = deep + dome(ga, y); hug = smooth(0.40, 0.0, share)[:, None]; h = height(ga, y) - sink; h = h * (1 - hug) + (ball + LID) * hug      # lids lie on the ball
            rim = h[:1] - LID * 0.5, ball[:1] - LID; lean = np.where(s > 0, -1, 1) * np.abs(s) * 0.00035       # the edge rolls in to the ball
            x3, y3, h3 = np.concatenate([ga[:1], ga[:1], ga]), np.concatenate([y[:1] + lean, y[:1] + lean, y]), np.concatenate([rim[1], rim[0], h])
            assert (h3[0] < deep + dome(x3[0], y3[0]) - 0.0003).all(), "a gap between lid and ball"
            pos = at + x3[..., None] * nose + y3[..., None] * up + h3[..., None] * out
            around = np.roll(pos, -1, 1) - np.roll(pos, 1, 1); away = np.gradient(pos, axis=0); n = unit(np.cross(away, around)) * (1 if z > 0 else -1); n *= np.sign((n[-8:] @ out).mean())
            old = unit(ask(nrm, ga, gb)); k = smooth(0.0175, 0.0225, np.hypot(ga, gb))[..., None]; n[2:] = unit(n[2:] * (1 - k) + old * k); shapes.append((pos.reshape(-1, 3), n.reshape(-1, 3)))
        R = RINGS + 2; k = np.arange((R - 1) * ROUND).reshape(R - 1, ROUND); l = np.roll(k, -1, 1); quads = np.concatenate([np.stack([k, l, l + ROUND], -1), np.stack([k, l + ROUND, k + ROUND], -1)]).reshape(-1, 3)
        p, q, r = (shapes[0][0][quads[:, j]] for j in range(3))
        if (np.cross(q - p, r - p) @ out).mean() < 0: quads = quads[:, ::-1]
        # ---- its picture: the painted eye goes under dark fur that thins out into hers
        fine = np.linspace(-HALF, HALF, PIXELS); b, a = np.meshgrid(fine, fine, indexing="ij"); far = np.hypot(a, b); col = ask(col, a, b)
        ang = np.arctan2(b, a); reach = 1 / np.sqrt((np.cos(ang) / (WIDE + 0.0035)) ** 2 + (np.sin(ang) / np.where(b > 0, UP + 0.0080, DOWN + 0.0025)) ** 2); lash = 0.0010 * np.interp(ang, np.linspace(-np.pi, np.pi, 241), rng.normal(size=241))
        hair = np.interp(ang, np.linspace(-np.pi, np.pi, 361), rng.random(361)); over = smooth(0.0045, 0.0, far + lash - reach)[..., None]; col = col * (1 - over) + DARK * (0.75 + 0.75 * hair)[..., None] * over
        col = col * (1 - 0.35 * smooth(0.0050, 0.0015, far - reach + 0.0040))[..., None]
        # ---- and how the lids look shut: short hairs running back from her nose, and the dark line where they meet
        def strands(wide, long, tip):                       # noise drawn out along the hairs
            v = rng.random((256, 256)); x, y = (a * np.cos(tip) + b * np.sin(tip)) / long + 90, (b * np.cos(tip) - a * np.sin(tip)) / wide + 128; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = smooth(0, 1, x - x0), smooth(0, 1, y - y0)
            g = lambda i, j: v[(y0 + j) % 256, (x0 + i) % 256]; return (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy
        n = 0.5 * strands(0.00045, 0.0045, 0.45) + 0.3 * strands(0.0008, 0.0060, 0.30) + 0.2 * strands(0.0030, 0.0060, 0.4); n = smooth(0.30, 0.78, n)[..., None]
        bend = np.sqrt(np.clip(1 - (a / WIDE) ** 2, 0, 1)); seam = -SHUT * DOWN * bend ** 1.25 - 0.0012 * a / WIDE; off = np.abs(b - seam); taper = smooth(WIDE * 1.12, WIDE * 0.7, np.abs(a))
        coat = DARK * 1.1 + (A(0.40, 0.375, 0.36) - DARK) * n * (0.35 + 0.65 * smooth(0.0005, 0.0060, off))[..., None]; coat = coat * (1 - 0.9 * smooth(0.0011, 0.0003, off) * taper)[..., None]
        edge = 1 / np.sqrt((np.cos(ang) / (WIDE + 0.0030)) ** 2 + (np.sin(ang) / np.where(b > 0, UP + 0.0030, DOWN + 0.0015)) ** 2); show = smooth(0.0030, -0.0030, far + lash - edge)
        rgba = lambda c, alpha: np.concatenate([c, np.broadcast_to(alpha, c.shape[:2])[..., None]], -1)[::-1]
        pictures.append(np.concatenate([rgba(col, 1.0), rgba(coat, show)], 0))
        def place(y, row):                                  # where a point looks in the picture: open above, shut below
            f = lambda v: (v / HALF * (PIXELS - 1) / PIXELS + 1) / 2; x3, y3 = np.concatenate([ga[:1], ga[:1], ga]), np.concatenate([y[:1], y[:1], y]); return np.stack([(f(x3) + i) / len(EYES), (1 - f(y3) + row) / 2], -1).reshape(-1, 2)
        uv = np.concatenate([place(gb, 0), place(gb + slide, 1)], 1)
        patches.append((shapes, uv, quads))
        rel = P - at; flat = rel - (rel @ out)[:, None] * out; inside = (np.linalg.norm(flat, axis=1) < CUT) & (np.abs(rel @ out) < 0.03); keep &= ~inside[F].any(1)
        balls[side] = (at + deep * out, unit(A(1, 0.05, 0.50 * z)), BALL); print("EYE", side, "ball sits", round(deep + BALL, 4), "from the painted one; triangles cut", int(inside[F].any(1).sum()))
    count = 0; V, NN, UVs, I = [[], [], []], [[], [], []], [], []
    for shapes, uv, quads in patches:
        for j in range(3): V[j].append(shapes[j][0]); NN[j].append(shapes[j][1])
        UVs.append(uv); I.append(quads + count); count += len(uv)
    return keep, [np.concatenate(v) for v in V], [np.concatenate(n) for n in NN], np.concatenate(UVs), np.concatenate(I), np.concatenate(pictures, 1), balls
