"""Fast part check: build the bike only up to a section marker and render a few close-up views (about 30-60 s).

  blender -b -P blender/tools/part_check.py -- --until drivetrain --out /tmp/chk \
      --shot "crown=(FRONT.x+0.6,0,FRONT.z+0.45);(FRONT.x-0.19,0,FRONT.z+0.38);-0.30" --hide Tire,Spokes

--until NAME   stop before the "# ===== NAME" section of gravel_bike.py (wheels, drivetrain, cockpit, assemble)
--shot         name=camera;target;lens   (expressions see the build's names; a negative lens is an ortho scale in m)
--hide A,B     hide objects whose names start with these prefixes
--samples N    Cycles samples (default 24);  --res N  square picture size (default 900)
--save         also save <out>/part_check.blend
"""
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
until, out = opt("--until", "drivetrain"), opt("--out")
shots = [argv[i + 1] for i, a in enumerate(argv) if a == "--shot"]
hide = tuple(h for h in (opt("--hide", "") or "").split(",") if h)
samples, res = int(opt("--samples", "24")), int(opt("--res", "900"))

root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
path = os.path.join(root, "blender", "gravel_bike.py")
src = open(path).read()
cut = src.index("# ============================================================ " + until)
sys.argv = [sys.argv[0], "--"]            # the build sees no arguments
ns = {"__file__": path, "__name__": "__main__"}
exec(compile(src[:cut], path, "exec"), ns)
scene = bpy.context.scene
for name, (bm, material) in ns["MESHES"].items():
    ns["BIKE"].append(ns["obj_from_bm"](name, bm, material))
for o in ns["BIKE"]:
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(38))
    if o.name.startswith(hide):
        o.hide_render = True
ns["log"]("built until", until, "objects", len(ns["BIKE"]))

w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.85, 0.85, 0.85, 1); bg.inputs[1].default_value = 0.9
for rot, e in (((0.9, 0.2, 0.6), 2.5), ((1.1, -0.3, -2.4), 1.2)):
    ld = bpy.data.lights.new("S", "SUN"); ld.energy = e; ld.angle = 0.3
    lo = bpy.data.objects.new("S", ld); lo.rotation_euler = rot; scene.collection.objects.link(lo)
scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception as ex:
    print("GPU setup failed", ex)
scene.cycles.samples = samples; scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = res
cam_d = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cam_d)
scene.collection.objects.link(cam); scene.camera = cam
cam_d.clip_start, cam_d.clip_end = 0.005, 50
for s in shots:
    name, spec = s.split("=", 1)
    loc, tgt, lens = (eval(p, ns) for p in spec.split(";"))
    cam_d.type = "ORTHO" if lens < 0 else "PERSP"
    cam_d.ortho_scale = abs(lens); cam_d.lens = abs(lens)
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
    ns["log"]("shot", name)
if "--save" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "part_check.blend"))
