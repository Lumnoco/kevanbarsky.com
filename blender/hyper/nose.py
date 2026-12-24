# Zoë's nose leather (KEV-563), sculpted over the file's plain one, which has two pinholes. What a dog's has: comma-shaped
# nostrils with a slit running out to the side (the alar fold), a groove down the middle (philtrum), and a skin of small
# raised domes about a millimetre across. Sizes are the Meshy file's own; nose +x, up +y, her right side +z.
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def smooth(a, b, x): t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
C, MID = np.array([0.888, 0.918, 0.010]), 0.0105            # where the rays meet; the middle of her nose
def blur(v, s):
    k = np.exp(-0.5 * (np.arange(-int(3 * s), int(3 * s) + 1) / s) ** 2); k /= k.sum(); n = len(k) // 2
    for ax in (0, 1): v = np.apply_along_axis(lambda r: np.convolve(np.pad(r, n, mode="edge"), k, "valid"), ax, v)
    return v
def line(y, z, pts):
    """Distance to a bent line, and how far along it (0 to 1)."""
    best, along = np.full(y.shape, 9.0), np.zeros(y.shape); pts = np.array(pts, float)
    for i in range(len(pts) - 1):
        a, s = pts[i], pts[i + 1] - pts[i]; t = np.clip(((y - a[0]) * s[0] + (z - a[1]) * s[1]) / (s @ s), 0, 1); d = np.hypot(y - a[0] - t * s[0], z - a[1] - t * s[1]); k = d < best; best[k] = d[k]; along[k] = ((i + t) / (len(pts) - 1))[k]
    return best, along
def make(P, F, UV, px, na=420, ne=340):
    """P, F: the skin; UV: per triangle corner; px: her picture, bottom row first. Returns points, quads and how deep each point is carved (0 to 1)."""
    tree = BVHTree.FromPolygons(P.tolist(), F.tolist()); az, el = np.radians(np.linspace(-105, 105, na)), np.radians(np.linspace(-72, 82, ne)); E, A = np.meshgrid(el, az, indexing="ij")
    D = np.stack([np.cos(E) * np.cos(A), np.sin(E), np.cos(E) * np.sin(A)], -1); R = np.zeros(E.shape); dark = np.zeros(E.shape); h, w = px.shape[:2]
    for i in np.ndindex(E.shape):
        hit = tree.ray_cast(Vector(C + D[i] * 0.13), Vector(-D[i]))
        if hit[0] is None: R[i] = 0.03; continue
        p = np.array(hit[0]); R[i] = (p - C) @ D[i]; t = P[F[hit[2]]]; a = [np.linalg.norm(np.cross(t[(k + 1) % 3] - p, t[(k + 2) % 3] - p)) for k in range(3)]; uv = (np.array(a)[:, None] * UV[hit[2]]).sum(0) / sum(a)
        dark[i] = px[int(uv[1] * h) % h, int(uv[0] * w) % w] @ np.array([0.3, 0.59, 0.11]) < 0.24
    raw = R.copy(); wide = blur(R, 9); pit = smooth(0.0002, 0.0016, wide - R); base = blur(np.where(wide - R > 0.0004, wide, R), 3.0)      # the pinholes are filled
    pt = C + D * base[..., None]; y, z = pt[..., 1], pt[..., 2] - MID; a = np.abs(z)
    mask = blur(dark, 5); mask = smooth(0.30, 0.62, mask) * smooth(0.880, 0.888, y) * smooth(0.862, 0.872, pt[..., 0]); mask = blur(mask, 2)
    # ---- carve
    hole = np.hypot((a - 0.0172) / 0.0070, (y - 0.9270 + 0.25 * (a - 0.0172)) / 0.0062); d, t = line(y, a, [(0.9235, 0.0205), (0.9190, 0.0262), (0.9165, 0.0312), (0.9172, 0.0352)]); slit = d / (0.0021 * (1 - 0.65 * t)); near = np.minimum(hole, 0.75 + 0.25 * slit)
    deep = np.maximum(smooth(1.08, 0.45, hole), 0.55 * smooth(1.25, 0.25, slit)); d, t = line(y, a, [(0.9290, 0), (0.8800, 0)]); groove = smooth(0.0021, 0.0002, d) * smooth(0, 0.18, t)
    rim = np.exp(-((np.minimum(hole, 0.5 + 0.5 * slit) - 1.35) / 0.28) ** 2) * smooth(0.905, 0.913, y); wing = np.exp(-((y - 0.932) / 0.012) ** 2 - ((a - 0.0270) / 0.0075) ** 2); cheek = np.exp(-((y - 0.907) / 0.0090) ** 2 - ((a - 0.0145) / 0.0100) ** 2)
    lift = 0.0009 * rim + 0.0016 * wing + 0.0011 * cheek - 0.0026 * groove - 0.0150 * deep
    r = base + lift * mask + (0.0006 * mask - 0.0016 * (1 - mask)); V = C + D * r[..., None]
    k = np.arange(ne * na).reshape(ne, na); q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4); q = q[mask.ravel()[q].max(1) > 0.03]
    return V.reshape(-1, 3), q, np.clip(deep + 0.5 * groove, 0, 1).ravel(), mask
def sink(P, mask):
    """Her old nose, drawn back out of the way of the new nostrils."""
    ne, na = mask.shape; v = P - C; d = unit(v); az, el = np.degrees(np.arctan2(d[:, 2], d[:, 0])), np.degrees(np.arcsin(d[:, 1])); i, j = ((el + 72) / 154 * (ne - 1)).round().astype(int), ((az + 105) / 210 * (na - 1)).round().astype(int)
    ok = (i >= 0) & (i < ne) & (j >= 0) & (j < na) & (np.linalg.norm(v, axis=1) < 0.09) & (P[:, 0] > 0.86); m = np.zeros(len(P)); m[ok] = smooth(0.55, 0.95, mask[i[ok], j[ok]]); return P - d * (0.021 * m)[:, None]
