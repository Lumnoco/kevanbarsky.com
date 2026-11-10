"""Trace SRAM's head-on HS2 rotor product photo into outlines the build can use.

  blender -b -P blender/tools/trace_rotor.py -- reference/stigmata/rotor/hs2-160-cl.png 160 blender/parts/hs2_160.json [debug.png]

The photo is a straight-on render with an alpha channel. Pixels are split into steel (bright: braking track, arms,
hex ring), paint (dark: the recessed fins) and holes (transparent: windows, slots, bore). Printed logos are removed
by morphological opening/closing. Each region's boundary is followed pixel-exactly, smoothed and simplified, and
written in millimetres from the rotor centre (u to the right, v up, as seen in the photo). No pixels are stored.
"""
import bpy, sys, json, math
import numpy as np

src, dia, out = sys.argv[sys.argv.index("--") + 1:][:3]
dbg = sys.argv[sys.argv.index("--") + 4] if len(sys.argv) > sys.argv.index("--") + 4 else None
dia = float(dia)
im = bpy.data.images.load(src)
W, H = im.size
px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]      # row 0 at the top
alpha, lum = px[:, :, 3], px[:, :, :3].mean(2)
A = alpha > 0.5

def disc(r):
    return [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if dy * dy + dx * dx <= r * r + 1]
def dilate(m, r):
    o = np.zeros_like(m)
    for dy, dx in disc(r):
        o |= np.roll(np.roll(m, dy, 0), dx, 1)
    return o
def erode(m, r):
    return ~dilate(~m, r)
def opening(m, r):
    return dilate(erode(m, r), r)
def closing(m, r):
    return erode(dilate(m, r), r)

ys, xs = np.nonzero(A)
r_px = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2 + 0.5
cx0, cy0 = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
# centre: centroid of the transparent bore in the middle
yy, xx = np.mgrid[0:H, 0:W]
bore = (~A) & ((xx - cx0) ** 2 + (yy - cy0) ** 2 < (0.2 * r_px) ** 2)
cx, cy = xx[bore].mean(), yy[bore].mean()
rr = np.hypot(xx - cx, yy - cy)
r_px = rr[A].max()
mm = dia / 2 / r_px
print(f"size {W}x{H} centre {cx:.1f},{cy:.1f} radius {r_px:.1f}px  {mm:.4f} mm/px")
print("lum percentiles inside alpha", np.percentile(lum[A], [5, 25, 50, 75, 95]).round(3))

thr = 0.5 * (np.percentile(lum[A], 20) + np.percentile(lum[A], 80))
steel = A & (lum > thr)
steel = closing(opening(steel, 4), 5) & A        # drop white print on the paint, fill dark print/rivet rings on the steel
steel &= rr > 24.0 / mm                          # the black carrier and lockring in the middle are modelled separately
paint = A & ~steel & (rr > 30.0 / mm)
paint = opening(paint, 3)
paint_fat = dilate(paint, 3) & A & (rr > 29.0 / mm)   # tuck the fins a little under the steel so no gap shows

def loops(mask):
    m = np.zeros((H + 2, W + 2), bool); m[1:-1, 1:-1] = mask
    nxt = {}
    def add(a, b):
        nxt.setdefault(a, []).append(b)
    for y, x in zip(*np.nonzero(m & ~np.roll(m, 1, 0))):      # outside above
        add((x, y), (x + 1, y))
    for y, x in zip(*np.nonzero(m & ~np.roll(m, -1, 0))):     # outside below
        add((x + 1, y + 1), (x, y + 1))
    for y, x in zip(*np.nonzero(m & ~np.roll(m, 1, 1))):      # outside left
        add((x, y + 1), (x, y))
    for y, x in zip(*np.nonzero(m & ~np.roll(m, -1, 1))):     # outside right
        add((x + 1, y), (x + 1, y + 1))
    out_ = []
    while nxt:
        start = next(iter(nxt))
        loop, cur, prev = [start], start, None
        while True:
            c = nxt[cur]
            if len(c) == 1 or prev is None:
                b = c.pop(0)
            else:                                              # saddle corner: keep turning the same way
                d0 = (cur[0] - prev[0], cur[1] - prev[1])
                c.sort(key=lambda q: d0[0] * (q[1] - cur[1]) - d0[1] * (q[0] - cur[0]))
                b = c.pop(0)
            if not c:
                del nxt[cur]
            prev, cur = cur, b
            if cur == start:
                break
            loop.append(cur)
        out_.append(np.array(loop, float) - 1.0)
    return out_

def tidy(loop, tol=0.35):
    if len(loop) < 24:
        return None
    p = loop.copy()
    for _ in range(3):                                         # take the pixel staircase out
        p = (np.roll(p, 2, 0) + 2 * np.roll(p, 1, 0) + 3 * p + 2 * np.roll(p, -1, 0) + np.roll(p, -2, 0)) / 9
    area = 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))
    if area < 60:
        return None
    def dp(a, b):                                              # Douglas-Peucker between indices a..b
        if b <= a + 1:
            return []
        d = p[b % len(p)] - p[a]
        n = np.hypot(*d)
        seg = p[a + 1:b] - p[a]
        dist = np.abs(seg[:, 0] * d[1] - seg[:, 1] * d[0]) / n if n > 1e-9 else np.hypot(seg[:, 0], seg[:, 1])
        k = int(dist.argmax())
        if dist[k] < tol:
            return []
        return dp(a, a + 1 + k) + [a + 1 + k] + dp(a + 1 + k, b)
    h = len(p) // 2
    idx = [0] + dp(0, h) + [h] + dp(h, len(p))
    q = p[idx]
    return [[round((x - cx) * mm, 3), round((cy - y) * mm, 3)] for x, y in q]

sys.setrecursionlimit(100000)
res = {"diameter_mm": dia, "mm_per_px": round(mm, 5)}
for name, mask in (("steel", steel), ("paint", paint_fat)):
    ls = [t for t in (tidy(l) for l in loops(mask)) if t]
    res[name] = ls
    print(name, "loops", len(ls), "points", sum(len(l) for l in ls))
json.dump(res, open(out, "w"), separators=(",", ":"))
print("wrote", out)
if dbg:
    v = np.zeros((H, W, 4), np.float32); v[:, :, 3] = 1
    v[steel] = (0.8, 0.8, 0.8, 1); v[paint_fat & ~steel] = (0.8, 0.2, 0.2, 1)
    o = bpy.data.images.new("dbg", W, H); o.pixels = v[::-1].ravel()
    o.filepath_raw = dbg; o.file_format = "PNG"; o.save()
