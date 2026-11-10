"""Put Kevan's lever scan into bike coordinates (left side) and save it as a reference for measuring and checking.

    blender -b -P blender/tools/lever_scan_prep.py -- <lever-full.usdz> <out_dir>

Writes <out_dir>/lever_scan.npz (verts in bike coordinates, triangles, a part label per triangle: 0 bar, 1 hood,
2 blade, 3 paddle, 4 lever body) and four orthographic pictures of the textured scan (scan_out/in/front/top.png).
The scan is only a ruler: nothing from it ships in the model. Alignment and part boundaries are the ones worked out
on 2026-11-09 (tops levelled 4.5 degrees, turned 180 degrees about Z, bar 44 cm centre to centre at the hoods).
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import intersect_point_line

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = a[0], a[1]
os.makedirs(OUT, exist_ok=True)

CL = [Vector(p) for p in [
    (0.0687, 0.09, 0.1060), (0.0687, 0.08, 0.1067), (0.0704, 0.06, 0.1077), (0.0719, 0.04, 0.1111), (0.0726, 0.02, 0.1136),
    (0.0649, -0.0073, 0.1141), (0.060, -0.0126, 0.1117), (0.054, -0.0173, 0.1099), (0.0445, -0.0232, 0.1063),
    (0.0291, -0.0276, 0.0896), (0.0184, -0.0339, 0.0722), (0.0187, -0.0359, 0.0656), (0.0208, -0.0391, 0.0547),
    (0.0255, -0.0428, 0.0448), (0.0345, -0.0459, 0.0344), (0.0448, -0.0481, 0.0267), (0.0547, -0.0495, 0.0231),
    (0.0646, -0.0499, 0.0208), (0.0732, -0.0507, 0.0203), (0.095, -0.052, 0.019)]]
R_BAR = 0.0205

def d_bar(p):
    best = 9.0
    for p0, p1 in zip(CL, CL[1:]):
        _, t = intersect_point_line(p, p0, p1)
        best = min(best, (p - p0.lerp(p1, min(max(t, 0.0), 1.0))).length)
    return best

def part_of(p):
    if d_bar(p) < R_BAR:
        return 0
    if (p.z < 0.093 and p.x < -0.035) or (p.z < 0.075 and p.x < -0.015):
        xb = -0.0413 + (-0.0466 + 0.0413) * (p.z - 0.0184) / (0.0694 - 0.0184)
        return 3 if (0.022 < p.z < 0.071 and p.x > xb) else 2
    if p.x < -0.040 and p.z < min(0.130, 0.1325 - 1.017 * (p.x + 0.070)):
        return 4 if p.z > 0.100 else 2
    return 1

R = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.radians(4.5), 4, "X")
P_TOP, P_CLAMP = Vector((0.0649, -0.0073, 0.1141)), Vector((0.0291, -0.0276, 0.0896))
pt, pc = R @ P_TOP, R @ P_CLAMP
T = Matrix.Translation((0.500 - pt.x, 0.220 - pc.y, 0.6476 - pt.z)) @ R

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=SRC)
src = next(o for o in bpy.data.objects if o.type == "MESH")
src.data.transform(src.matrix_world.copy())
src.parent = None
src.matrix_basis = Matrix.Identity(4)
me = src.data
me.calc_loop_triangles()
cls_poly = [part_of(f.center) for f in me.polygons]
me.transform(T)
verts = np.array([v.co[:] for v in me.vertices], dtype=np.float32)
tris = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int32)
cls = np.array([cls_poly[t.polygon_index] for t in me.loop_triangles], dtype=np.int8)
np.savez_compressed(os.path.join(OUT, "lever_scan.npz"), verts=verts, tris=tris, cls=cls,
                    bar=np.array([(T @ p)[:] for p in CL], dtype=np.float32),
                    pivot=np.array((T @ Vector((-0.0536, 0.0, 0.1096)))[:]), hinge=np.array((T @ Vector((-0.0434, 0.0, 0.069)))[:]))
print("verts", len(verts), "tris", len(tris), "per part", {k: int((cls == k).sum()) for k in range(5)})
print("bbox", verts.min(0), verts.max(0))

sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "TEXTURE"
sc.render.resolution_x = sc.render.resolution_y = 1000
sc.render.film_transparent = False
cd = bpy.data.cameras.new("C"); cd.type = "ORTHO"; cd.ortho_scale = 0.20
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
c = Vector(((verts[:, 0].min() + verts[:, 0].max()) / 2, 0.222, (verts[:, 2].min() + verts[:, 2].max()) / 2))
print("view centre", c[:], "ortho scale 0.20 m over 1000 px")
for name, d in (("out", (0, 1, 0)), ("in", (0, -1, 0)), ("front", (1, 0, 0)), ("top", (0, 0, 1))):
    d = Vector(d)
    cam.location = c + d * 2
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"scan_{name}.png")
    bpy.ops.render.render(write_still=True)
