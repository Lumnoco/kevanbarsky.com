# Finds where the camera was in IMG_5290 from points on her face (KEV-563). The photo's lens is known: 48 mm equivalent on 3024 x 4032.
import numpy as np
FOCAL, FULL = 48 * np.hypot(3024, 4032) / np.hypot(36, 24), (3024, 4032)
CROP = (350, 700, 2300, 2000)                                   # the part of the photo we work in: left, top, wide, high
K = 2300 / 1400
# where each point sits on her (metres, see head.py) and in the 1400-wide crop of the photo
MARKS = [((0.0005, 0.0350, 0.001), (851, 400)), ((0.0005, -0.0350, 0.001), (451, 437)), ((0.0930, 0.0172, -0.0205), (752, 690)), ((0.0930, -0.0172, -0.0205), (513, 702)),
         ((0.0890, 0, -0.0055), (632, 606)), ((0.1000, 0, -0.0355), (640, 812)), ((0.0960, 0, -0.0540), (652, 905))]
def rot(w):
    t = np.linalg.norm(w)
    if t < 1e-9: return np.eye(3)
    k = w / t; S = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(t) * S + (1 - np.cos(t)) * S @ S
START = np.array([[0, 1, 0], [0, 0, -1], [-1, 0, 0]], float)      # looking straight at her: right is her left, down is down, depth away from the lens
def see(q, p): c = np.asarray(p) @ (rot(q[:3]) @ START).T + q[3:]; return np.stack([(FOCAL * c[..., 0] / c[..., 2] + FULL[0] / 2 - CROP[0]) / K, (FOCAL * c[..., 1] / c[..., 2] + FULL[1] / 2 - CROP[1]) / K], -1), c[..., 2]
_q = None
def solve(say=False):
    global _q
    if _q is None:
        P, U = np.array([m[0] for m in MARKS]), np.array([m[1] for m in MARKS], float); q = np.array([0.4, 0, 0, 0, 0, 0.6]); f = lambda q: (see(q, P)[0] - U).ravel(); lam = 1.0
        for _ in range(300):
            e = f(q); J = np.stack([(f(q + d) - e) / 1e-6 for d in np.eye(6) * 1e-6], 1); s = np.linalg.solve(J.T @ J + lam * np.diag(np.diag(J.T @ J)), -J.T @ e)
            if (f(q + s) ** 2).sum() < (e ** 2).sum(): q = q + s; lam = max(lam / 3, 1e-9)
            else: lam *= 4
        _q = q; print("MATCH camera", camera()[0].round(3), "misses (px)", (see(q, P)[0] - U).round(0).tolist(), flush=True)
    return _q
def camera(): q = solve(); R = rot(q[:3]) @ START; return -R.T @ q[3:], R
def pixels(p): return see(solve(), p)
def blender_camera(bpy, sc, view="photo"):
    from mathutils import Matrix, Vector
    at, R = camera(); cd = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", cd); sc.collection.objects.link(o); sc.camera = o; cd.clip_start = 0.01; W, H = CROP[2:]
    if view == "photo":
        M = np.eye(4); M[:3, :3] = np.stack([R[0], -R[1], -R[2]], 1); M[:3, 3] = at; o.matrix_world = Matrix(M.tolist()); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36; cd.lens = FOCAL * 36 / W
        cd.shift_x = (FULL[0] / 2 - CROP[0] - W / 2) / W * -1; cd.shift_y = (FULL[1] / 2 - CROP[1] - H / 2) / W
    else:
        o.location, to = {"side": ((-0.01, 1.1, -0.02), (-0.01, 0, -0.02)), "front": ((1.1, 0, 0.0), (0, 0, -0.02)), "three": ((0.8, 0.75, 0.10), (0.0, 0, -0.02)), "top": ((-0.0, 0.001, 1.1), (0, 0, 0))}[view]; o.rotation_euler = (Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler(); cd.lens = 110
    return o, W, H
def beside(bpy, photo, ours, out):
    """Photo, ours, and the two blended."""
    def px(path, size=None):
        i = bpy.data.images.load(path); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(h, w, 4)
    b = px(ours); h, w = b.shape[:2]; a = px(photo); l, t, W, H = CROP; a = a[FULL[1] - t - H:FULL[1] - t, l:l + W]; yy = ((np.arange(h) + 0.5) * H / h).astype(int); xx = ((np.arange(w) + 0.5) * W / w).astype(int); a = a[yy][:, xx]; s = np.concatenate([a, b, a * 0.5 + b * 0.5], 1); s[..., 3] = 1
    o = bpy.data.images.new("vs", s.shape[1], h); o.pixels.foreach_set(s.astype(np.float32).ravel()); o.filepath_raw = out; o.file_format = "JPEG"; o.save()
