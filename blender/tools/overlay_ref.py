# Side-view accuracy check: renders an orthographic silhouette of the built bike and
# draws its outline (red) over a reference photo, aligned on the two axles.
# Usage: blender -b blender/master/gravel_bike_master.blend -P blender/tools/overlay_ref.py -- <out_dir> <ref.png>
# The axle pixel positions below (rR, rF) are for santacruz-side-purple-3000.png; re-measure for other photos.
import bpy, sys, numpy as np, math
from mathutils import Vector
S = sys.argv[sys.argv.index("--") + 1]
REF = sys.argv[sys.argv.index("--") + 2]
sc = bpy.context.scene
names = [o.name for o in sc.objects if o.type == "MESH"]
print("OBJS", len(names), [n for n in names if any(k in n.lower() for k in ("tire", "wheel", "hub", "rim"))][:20])
def center(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return sum(bb, Vector()) / 8, bb
tires = [o for o in sc.objects if o.type == "MESH" and "tire" in o.name.lower()]
cs = sorted([center(o)[0] for o in tires], key=lambda v: v.x)
R, F = cs[0], cs[-1]
print("REAR", R, "FRONT", F)
for o in sc.objects:
    if o.type == "MESH" and max(o.dimensions) > 2.5:
        print("HIDE", o.name); o.hide_render = True
W, H = 2400, 1600
mid = (R + F) / 2 + Vector((0, 0, 0.15))
cam_d = bpy.data.cameras.new("OV"); cam_d.type = "ORTHO"; cam_d.ortho_scale = 2.4
cam = bpy.data.objects.new("OV", cam_d); sc.collection.objects.link(cam)
cam.location = (mid.x, mid.y - 8, mid.z); cam.rotation_euler = (math.pi / 2, 0, 0)
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "FLAT"; sc.display.shading.color_type = "SINGLE"
sc.display.shading.single_color = (0, 0, 0)
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.filepath = S + "/sil.png"; sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
bpy.ops.render.render(write_still=True)
px = lambda p: np.array([(p.x - mid.x) / 2.4 * W + W / 2, H / 2 - (p.z - mid.z) / 2.4 * W])
mR, mF = px(R), px(F)
print("model px", mR, mF)
sil = bpy.data.images.load(S + "/sil.png"); a = np.array(sil.pixels[:]).reshape(H, W, 4)[::-1, :, 3]
ref = bpy.data.images.load(REF); rw, rh = ref.size
r = np.array(ref.pixels[:]).reshape(rh, rw, 4)[::-1, :, :3].mean(2)
rR, rF = np.array([705.0, 1195.0]), np.array([2290.0, 1163.0])
# similarity map model px -> ref px
zm, zr = complex(*(mF - mR)), complex(*(rF - rR))
k = zr / zm
ys, xs = np.mgrid[0:H, 0:W]
z = (xs - mR[0]) + 1j * (ys - mR[1])
w = z * k + complex(*rR)
u = np.clip(np.real(w).astype(int), 0, rw - 1); v = np.clip(np.imag(w).astype(int), 0, rh - 1)
g = r[v, u]
out = np.stack([g, g, g], -1) * 0.85 + 0.15
edge = (a > 0.5) & ~((np.roll(a, 2, 0) > 0.5) & (np.roll(a, -2, 0) > 0.5) & (np.roll(a, 2, 1) > 0.5) & (np.roll(a, -2, 1) > 0.5))
fill = a > 0.5
out[fill] = out[fill] * 0.7 + np.array([0.0, 0.25, 0.6]) * 0.3
out[edge] = [1, 0, 0]
img = bpy.data.images.new("ov", W, H)
img.pixels = np.concatenate([out[::-1], np.ones((H, W, 1))], -1).ravel()
img.filepath_raw = S + "/overlay.png"; img.file_format = "PNG"; img.save()
print("scale ref/model", abs(k), "rot deg", math.degrees(np.angle(k)))
