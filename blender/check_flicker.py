"""Finds surfaces that flicker on the site (KEV-553): different parts facing the same way, nearly touching, so the
screen cannot decide which is in front. Compression rounds positions (0.04 mm on the cinema
camera, 0.01 mm on a small piece), so it reports layers closer than twice that.
  Blender -b -P blender/check_flicker.py -- drone     (a name from blender/models; run from the repo root)"""
import sys, os, traceback, collections, random
sys.path.insert(0, os.path.abspath("blender/models")); import kit
from mathutils import Vector; from mathutils.bvhtree import BVHTree
name = sys.argv[-1]; src = os.path.abspath(f"blender/models/{name}.py"); orig = kit._obj
def rec(*a, **k):
    o = orig(*a, **k); l = [f.lineno for f in traceback.extract_stack() if f.filename == src]; o["line"] = l[0] if l else 0; return o
kit._obj = rec
def fin(*a, **k):
    V, F, own = [], [], []
    for n, o in enumerate(kit.PARTS):
        b = len(V); V.extend(v.co.copy() for v in o.data.vertices)
        for p in o.data.polygons: F.append([b + i for i in p.vertices]); own.append((n, o["line"], o.data.materials[0].name))
    T = BVHTree.FromPolygons(V, F); r = random.Random(5); lo = [min(v[i] for v in V) for i in range(3)]; hi = [max(v[i] for v in V) for i in range(3)]; R = (Vector(hi) - Vector(lo)).length
    near = max(0.02, 2 * max(hi[i] - lo[i] for i in range(3)) / 16384)      # twice the rounding step for this size of model
    c = collections.Counter(); at = {}; tot = 0
    for _ in range(500000):
        d = Vector([r.gauss(0, 1) for _ in range(3)]).normalized(); o = Vector([r.uniform(lo[i], hi[i]) for i in range(3)]) - d * R * 1.2
        h = T.ray_cast(o, d)
        if h[0] is None or h[1].dot(d) > -0.25: continue
        tot += 1; h2 = T.ray_cast(h[0] + d * 1e-4, d, 0.3 / max(0.25, -h[1].dot(d)))
        if h2[0] is None: continue
        a, b = own[h[2]], own[h2[2]]
        gap = (h2[0] - h[0]).length * -h[1].dot(d)
        if a[0] != b[0] and h[1].dot(h2[1]) > 0.98 and gap < near: k = (a[1:], b[1:]); c[k] += 1; at[k] = [round(x) for x in h[0]] + [round(gap, 3)]
    print("MODEL", name, "samples", tot, "flicker-prone", sum(c.values()))
    for k, n in c.most_common(16): print("MODEL  ", k, n, at[k])
kit.finish = fin; sys.argv[sys.argv.index("--") + 1:] = ["--out", "/dev/null"]
exec(compile(open(src).read(), src, "exec"), {"__name__": "m", "__file__": src})
