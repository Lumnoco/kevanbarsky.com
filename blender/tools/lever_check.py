"""Build the modelled lever on its own, measure it against the scan and render quick views (about 5 s).

    blender -b -P blender/tools/lever_check.py -- <lever_scan.npz from lever_scan_prep.py> <out_dir>

Prints triangle counts and, per part, how far the scan's surface lies from the model (median / 90th / 95th
percentile, mm), then writes chk_side.png, chk_front34.png, chk_rear34.png and chk_pull.png (blade pulled 15
degrees, shift lever pushed its 4 mm travel) to <out_dir>.
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lever

a = sys.argv[sys.argv.index("--") + 1:]
NPZ, OUT = a[0], a[1]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MESHES = {}
def B(name, material):
    if name not in MESHES:
        MESHES[name] = bmesh.new()
    return MESHES[name]
piv, hinge = lever.build(B, 1, "L")
COL = {"Hoods": (0.30, 0.30, 0.31, 1), "LeverBody": (0.10, 0.10, 0.11, 1), "BrakeLever_L": (0.17, 0.17, 0.19, 1),
       "ShiftPaddle_L": (0.07, 0.07, 0.07, 1)}
objs, total = {}, 0
for name, bm in MESHES.items():
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me)
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.color = COL[name]
    objs[name] = o
    tris = sum(len(p.vertices) - 2 for p in me.polygons); total += tris
    print(f"{name:14s} triangles {tris}")
print("lever total triangles", total)

d = np.load(NPZ)
P = d["verts"].astype(float)[d["tris"]].mean(1); C = d["cls"]
dg = bpy.context.evaluated_depsgraph_get()
trees = {k: BVHTree.FromObject(o, dg) for k, o in objs.items()}
def dist(pts, names):
    out = []
    for p in pts:
        out.append(min(trees[n_].find_nearest(Vector(p))[3] for n_ in names))
    return np.array(out) * 1000
for label, k, names, keep in (("hood", 1, ["Hoods", "LeverBody"], lambda L: L[:, 0] > -85), ("body", 4, ["LeverBody", "Hoods", "BrakeLever_L"], None),
                              ("blade", 2, ["BrakeLever_L", "LeverBody", "ShiftPaddle_L"], None), ("paddle", 3, ["ShiftPaddle_L", "BrakeLever_L"], None)):
    pts = P[C == k]
    if keep is not None:      # the scan's hood runs into the taped bar at the rear; leave that part out
        r = pts - np.array(lever.ORIGIN)
        L = np.stack([r @ np.array(lever.EX), r @ np.array(lever.N), r @ np.array(lever.EZ)], -1) * 1000
        pts = pts[keep(L)]
    pts = pts[:: max(1, len(pts) // 4000)]
    dd = dist(pts, names)
    print(f"scan {label:6s} -> model: median {np.median(dd):.2f} mm, p90 {np.percentile(dd, 90):.2f}, p95 {np.percentile(dd, 95):.2f}  (n {len(dd)})")

sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "MATCAP"; sh.color_type = "OBJECT"; sh.show_cavity = True; sh.cavity_type = "BOTH"
sc.render.resolution_x = sc.render.resolution_y = 900
sc.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("C"); cd.type = "ORTHO"; cd.ortho_scale = 0.19
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
ctr = lever.P(1, -38, -6, -48)
ex, n, ez = lever.EX, lever.N, lever.EZ
def shot(name, dirv):
    dirv = dirv.normalized()
    cam.location = ctr + dirv * 1.5
    z = (-dirv); x = z.cross(ez).normalized(); y = x.cross(z)        # camera looks along z with the lever's up as up
    cam.rotation_euler = Matrix((x, y, -z)).transposed().to_euler()
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
shot("chk_side", n)
shot("chk_front34", ex * 1.0 + n * 0.7 + ez * 0.25)
shot("chk_rear34", ex * -0.8 - n * 1.0 + ez * 0.35)
shot("chk_front", ex)
# articulation: blade about the lever's lateral axis at the pivot, paddle about its fore-aft axis at the hinge
def rot_about(o, p, axis, deg):
    o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-p) @ o.matrix_world
rot_about(objs["ShiftPaddle_L"], hinge, ex, -lever.SHIFT_DEG)      # left lever: negative is inboard
for k in ("BrakeLever_L", "ShiftPaddle_L"):
    rot_about(objs[k], piv, n, 15)
shot("chk_pull", n)
shot("chk_pull_rear", ex * -0.9 - n * 0.8 + ez * 0.15)
