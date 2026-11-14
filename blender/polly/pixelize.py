"""Turn the raw renders into 16-bit-style pixel layers.

blender -b -P pixelize.py -- OUTDIR
- one shared palette (k-means, 40 colours) across all layers, so they read as one scene
- hard alpha (no soft edges)
- dark outline around each layer's silhouette, plus darkened pixels at strong
  light/dark edges inside it, the way 16-bit artists line shapes
Writes OUTDIR/px_<layer>.png
"""
import bpy, sys, os
import numpy as np

OUT = sys.argv[sys.argv.index('--') + 1]
LAYERS = ['outside', 'room', 'fore']
K = 40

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
    d = ((rgb[..., None, :] - cent) ** 2).sum(-1)
    return d.argmin(-1)

for l, im in imgs.items():
    h, w, _ = im.shape
    alpha = im[..., 3] > .5
    idx = nearest(im[..., :3])
    out = np.zeros((h, w, 4), np.float32)
    out[..., :3] = cent[idx]; out[..., 3] = alpha
    L = lum[idx]
    # inner edge lines: a pixel noticeably brighter than its right/lower neighbour gets darkened
    edge = np.zeros((h, w), bool)
    for dy, dx in ((0, 1), (1, 0)):
        nb = np.roll(np.roll(L, -dy, 0), -dx, 1)
        na = np.roll(np.roll(alpha, -dy, 0), -dx, 1)
        edge |= (nb - L > .22) & na
    darker = cent[idx] * .62
    out[..., :3] = np.where(edge[..., None], cent[nearest(darker)], out[..., :3])
    # silhouette outline (layers drawn over others)
    if l != 'room' or True:
        ring = np.zeros((h, w), bool)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ring |= np.roll(np.roll(alpha, dy, 0), dx, 1)
        ring &= ~alpha
        ink = np.array([.17, .13, .12, 1.0], np.float32)
        out[ring] = ink
    save(out, os.path.join(OUT, f'px_{l}.png'))
    print('wrote', l)
