"""Turn the raw renders into 16-bit-style pixel layers.

blender -b -P pixelize.py -- OUTDIR [layer ...] [--tile layer,...]
(default layers: outside room fore; default tiled: outside)
- one shared palette (k-means, 48 colours) across all layers, so they read as one scene
- hard alpha (no soft edges)
- dark outline around each layer's silhouette, plus darkened pixels at strong
  light/dark edges inside it, the way 16-bit artists line shapes
Writes OUTDIR/px_<layer>.png
"""
import bpy, sys, os
import numpy as np

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
TILE = {'outside'}
if '--tile' in ARGS:
    i = ARGS.index('--tile'); TILE = set(ARGS[i + 1].split(',')); ARGS = ARGS[:i] + ARGS[i + 2:]
LAYERS = ARGS[1:] or ['outside', 'room', 'fore']
K = 48

def load(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]   # top row first
    bpy.data.images.remove(im)
    return a

def save(a, path):
    h, w, _ = a.shape
    im = bpy.data.images.new('o', w, h, alpha=True)
    im.pixels = a[::-1].ravel().tolist()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)

imgs = {l: load(os.path.join(OUT, f'raw_{l}.png')) for l in LAYERS}
# Blender loads PNG as sRGB-encoded floats already in display space for byte images
samples = np.concatenate([im[im[..., 3] > .5][:, :3] for im in imgs.values()])
rng = np.random.default_rng(1)
pts = samples[rng.choice(len(samples), min(len(samples), 40000), replace=False)]
cent = pts[rng.choice(len(pts), K, replace=False)]
for _ in range(25):
    d = ((pts[:, None, :] - cent[None]) ** 2).sum(-1)
    lab = d.argmin(1)
    for k in range(K):
        m = pts[lab == k]
        if len(m): cent[k] = m.mean(0)
lum = cent @ np.array([.299, .587, .114])
print('palette', len(cent))

def nearest(rgb):
    # in chunks: a whole 3840-px strip at once would need an h×w×K×3 array
    flat = rgb.reshape(-1, 3); out = np.empty(len(flat), np.int64)
    for i in range(0, len(flat), 65536):
        d = ((flat[i:i + 65536, None, :] - cent[None]) ** 2).sum(-1)
        out[i:i + 65536] = d.argmin(-1)
    return out.reshape(rgb.shape[:-1])

def shift(a, dy, dx, wrap):
    """a shifted by (dy, dx); off the edge is empty (or wraps round, for tiling layers)."""
    if wrap: return np.roll(np.roll(a, dy, 0), dx, 1)
    out = np.zeros_like(a); h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out

for l, im in imgs.items():
    h, w, _ = im.shape
    wrap = l in TILE
    hot = ((im[..., :3].max(-1) > .95) & (im[..., 3] > .5)).mean()
    print(f'{l}: {hot:.2%} near-white pixels')
    alpha = im[..., 3] > .5
    idx = nearest(im[..., :3])
    out = np.zeros((h, w, 4), np.float32)
    out[..., :3] = cent[idx]; out[..., 3] = alpha
    L = lum[idx]
    # inner edge lines: a pixel noticeably brighter than its right/lower neighbour gets darkened
    edge = np.zeros((h, w), bool)
    for dy, dx in ((0, 1), (1, 0)):
        nb = shift(L, -dy, -dx, wrap)
        na = shift(alpha, -dy, -dx, wrap)
        edge |= (nb - L > .22) & na
    darker = cent[idx] * .62
    out[..., :3] = np.where(edge[..., None], cent[nearest(darker)], out[..., :3])
    # silhouette outline (layers drawn over others)
    if True:
        ring = np.zeros((h, w), bool)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ring |= shift(alpha, dy, dx, wrap)
        ring &= ~alpha
        ink = np.array([.17, .13, .12, 1.0], np.float32)
        out[ring] = ink
    save(out, os.path.join(OUT, f'px_{l}.png'))
    print('wrote', l)
