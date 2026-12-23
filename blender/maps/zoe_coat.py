# Zoë's coat, read off Kevan's photos (KEV-562): her right side from IMG_0976 (standing), her left from
# IMG_5067 (lying on her right side). Matching points pin each photo to the model's side view; between them the
# picture is stretched smoothly. Only brightness and "how copper" are kept, at 4 mm steps, not the photo.
#   Blender -b -P blender/maps/zoe_coat.py -- PHOTO_FOLDER     (writes blender/maps/zoe-coat.json)
# The photos stay local (reference/zoe in the main checkout); the small map is committed so the model can be rebuilt.
import bpy, sys, os, json, base64
import numpy as np
src = sys.argv[sys.argv.index("--") + 1]
X0, X1, Y0, Y1, STEP = -0.38, 0.38, 0.22, 0.76, 0.004
# photo pixel (on a 1400-wide copy) -> model x, y
SIDES = {
    "right": ("IMG_0976.jpg", [
        ((440, 290), (-0.27, 0.535)), ((690, 297), (-0.03, 0.56)), ((900, 340), (0.15, 0.575)), ((1040, 440), (0.235, 0.655)),
        ((1125, 545), (0.29, 0.75)), ((985, 720), (0.31, 0.40)), ((930, 610), (0.21, 0.42)), ((1010, 620), (0.29, 0.52)), ((750, 640), (0.12, 0.29)),
        ((620, 600), (-0.05, 0.29)), ((590, 555), (-0.105, 0.33)), ((318, 480), (-0.31, 0.42)), ((480, 500), (-0.20, 0.41)),
        ((530, 640), (-0.145, 0.29)), ((375, 640), (-0.27, 0.27)), ((700, 450), (0.02, 0.43))]),
    "left": ("IMG_5067.jpg", [
        ((395, 250), (0.29, 0.72)), ((450, 235), (0.235, 0.645)), ((560, 200), (0.15, 0.575)), ((800, 158), (-0.03, 0.56)), ((1040, 200), (-0.20, 0.55)),
        ((1205, 330), (-0.29, 0.50)), ((1230, 470), (-0.31, 0.42)), ((980, 440), (-0.18, 0.41)), ((872, 430), (-0.10, 0.35)),
        ((800, 530), (-0.03, 0.28)), ((885, 575), (-0.13, 0.28)), ((700, 470), (0.10, 0.31)), ((480, 400), (0.22, 0.46)),
        ((400, 500), (0.31, 0.38)), ((540, 570), (0.18, 0.27)), ((1085, 555), (-0.25, 0.28))]),
}
def warp(pairs):
    px = np.array([p for p, _ in pairs], float); m = np.array([q for _, q in pairs], float)
    U = lambda r2: np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-12)), 0)          # thin plate
    n = len(m); K = U(((m[:, None] - m[None]) ** 2).sum(-1)) + np.eye(n) * 2e-4
    P = np.c_[np.ones(n), m]; A = np.block([[K, P], [P.T, np.zeros((3, 3))]])
    w = np.linalg.solve(A, np.r_[px, np.zeros((3, 2))])
    return lambda q: U(((q[:, None] - m[None]) ** 2).sum(-1)) @ w[:n] + np.c_[np.ones(len(q)), q] @ w[n:]
xs, ys = np.arange(X0, X1, STEP), np.arange(Y0, Y1, STEP)
grid = np.array([(x, y) for y in ys for x in xs]); out = {"x0": X0, "y0": Y0, "step": STEP, "w": len(xs), "h": len(ys)}
for side, (name, pairs) in SIDES.items():
    im = bpy.data.images.load(os.path.join(src, name)); W, H = im.size
    a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(H, W, 4)[::-1, :, :3]   # sRGB, top row first
    f = warp(pairs); acc = 0
    for dx in (-0.33, 0, 0.33):                                                       # average a 3 x 3 patch per cell
        for dy in (-0.33, 0, 0.33):
            p = f(grid + [dx * STEP, dy * STEP]) * (W / 1400)
            acc = acc + a[np.clip(p[:, 1].astype(int), 0, H - 1), np.clip(p[:, 0].astype(int), 0, W - 1)]
    c = acc / 9; lum = c @ [0.3, 0.59, 0.11]; warm = np.clip((c[:, 0] - c[:, 2]) / np.maximum(c.max(1), 0.05), 0, 1)
    for k, v in (("lum", lum), ("warm", warm)): out[side + "_" + k] = base64.b64encode((np.clip(v, 0, 1) * 255).astype(np.uint8).tobytes()).decode()
    if len(sys.argv) > sys.argv.index("--") + 2:                                      # a look at the result
        o = bpy.data.images.new(side, len(xs), len(ys)); o.pixels.foreach_set(np.c_[c, np.ones(len(c))].astype(np.float32).ravel())
        o.filepath_raw = os.path.join(sys.argv[-1], f"coat-{side}.png"); o.file_format = "PNG"; o.save()
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "zoe-coat.json"), "w"))
print("COAT", len(xs), len(ys))
