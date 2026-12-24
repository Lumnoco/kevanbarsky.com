# Bare clay head through the photo's own camera, beside the photo and laid over it (KEV-563).
# Run: Blender -b -P blender/hyper/check.py -- IMG_5290.jpeg OUT.png [size=700] [step=0.0012]
import math, os, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import head as H, match
a = sys.argv[sys.argv.index("--") + 1:]; PHOTO, OUT = a[:2]; O = dict(x.split("=", 1) for x in a[2:]); T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; size = int(O.get("size", 700)); step = float(O.get("step", 0.0012))
def add(name, p, q, col, rough=0.6, M=None):
    me = bpy.data.meshes.new(name); me.from_pydata(p.tolist(), [], q.tolist()); me.polygons.foreach_set("use_smooth", [True] * len(q)); m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; me.materials.append(m); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
add("head", *H.mesh(H.head, (-0.17, 0, -0.17), (0.11, 0.09, 0.075), step), (0.55, 0.5, 0.46)); add("nose", *H.mesh(H.nose, (0.078, 0, -0.045), (0.115, 0.024, 0.0), 0.0004), (0.03, 0.03, 0.03), 0.35)
for s in (1, -1):
    g, _ = H.ear(s); n, m = g.shape[:2]; add(f"ear{s}", g.reshape(-1, 3), np.array([(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]), (0.45, 0.33, 0.3))
    for nm, off, r, c in (("ball", 0, H.BALL, (0.5, 0.45, 0.4)), ("iris", 0.0003, H.BALL, (0.25, 0.08, 0.02)), ("pupil", 0.0005, H.BALL, (0, 0, 0))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=r, location=H.EYE * (1, s, 1)); o = bpy.context.object; o.name = nm
        if nm != "ball":
            look = Vector(match.camera()[0] - H.EYE * (1, s, 1)).normalized(); o.location += look * (r * (0.42 if nm == "iris" else 0.72)); o.scale = [0.0068 / r if nm == "iris" else 0.0035 / r] * 2 + [0.62 if nm == "iris" else 0.345]; o.rotation_euler = look.to_track_quat("Z", "Y").to_euler()
        mt = bpy.data.materials.new(nm); mt.use_nodes = True; b = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.1; o.data.materials.append(mt)
print("CHECK built", round(time.time() - T0), flush=True)
cam, W, Ht = match.blender_camera(bpy, sc, O.get("view", "photo"))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.35, 0.37, 0.4, 1)
l = bpy.data.lights.new("k", "AREA"); l.energy = 9; l.size = 0.4; o = bpy.data.objects.new("k", l); sc.collection.objects.link(o); o.location = (0.35, 0.45, 0.65); o.rotation_euler = (-Vector(o.location)).to_track_quat("-Z", "Y").to_euler()
r = sc.render; r.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
for d in p.devices: d.use = d.type == "METAL"
sc.cycles.device = "GPU"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = size, int(size * Ht / W); r.filepath = OUT; bpy.ops.render.render(write_still=True)
if O.get("view", "photo") == "photo": match.beside(bpy, PHOTO, OUT, OUT.replace(".png", "-vs.jpg"))
print("CHECK done", round(time.time() - T0), flush=True)
