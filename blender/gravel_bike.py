"""Procedural gravel bike, inspired by Kevan's Santa Cruz Stigmata (no logos).

Run headless:
  blender -b -P blender/gravel_bike.py -- --out public/models/gravel-bike.glb --renders blender/renders

Units are metres. Bike sits in the X-Z plane (X forward, Z up, Y lateral);
the glTF exporter converts to three.js Y-up. Bottom bracket is at the origin.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = arg("--out", "gravel-bike.glb")
RENDERS = arg("--renders", "")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- materials ----------
def mat(name, rgb, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

M = {
    "paint": mat("Frame_Sage", srgb("b8b597"), 0.1, 0.25),   # gloss sage
    "black": mat("Black_Gloss", srgb("141414"), 0.0, 0.3),
    "matte": mat("Black_Matte", srgb("1c1c1c"), 0.0, 0.7),
    "rubber": mat("Tire", srgb("161616"), 0.0, 0.9),
    "alloy": mat("Alloy", srgb("b0b0b0"), 1.0, 0.3),
    "dark": mat("Alloy_Dark", srgb("3a3a3a"), 1.0, 0.35),
    "gold": mat("Stanchion", srgb("c9c6be"), 1.0, 0.15),
    "red": mat("Accent_Red", srgb("c8202a"), 0.0, 0.4),
}

# ---------- helpers ----------
objs = []
def add(o, material, name):
    o.name = name
    o.data.materials.append(M[material])
    objs.append(o)
    return o

def tube(a, b, r1, r2=None, material="paint", name="tube", verts=24):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2 if r2 is not None else r1,
                                    depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    bpy.ops.object.shade_smooth()
    return add(o, material, name)

def disc(center, radius, depth, material, name, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=center, rotation=(math.pi / 2, 0, 0))
    return add(bpy.context.object, material, name)

def torus(center, R, r, material, name, scale_y=1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=72, minor_segments=16,
                                     location=center, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    o.scale = (1, 1, scale_y)  # local Z = lateral after rotation
    bpy.ops.object.shade_smooth()
    return add(o, material, name)

def ball(center, r, material, name, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=center, segments=24, ring_count=12)
    o = bpy.context.object
    o.scale = scale
    bpy.ops.object.shade_smooth()
    return add(o, material, name)

def path(points, r, material, name):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1)
    sp.use_endpoint_u = True
    sp.order_u = 3
    o = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.object
    o.select_set(False)
    return add(o, material, name)

def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))

# ---------- geometry (size M-ish) ----------
BB = (0.0, 0.0, 0.0)
REAR = (-0.425, 0.0, 0.072)
FRONT = (0.625, 0.0, 0.072)
ST_TOP = (-0.135, 0.0, 0.47)
HT_TOP = (0.385, 0.0, 0.595)
ha = math.radians(70.5)
HT_BOT = (HT_TOP[0] + 0.145 * math.cos(ha), 0.0, HT_TOP[2] - 0.145 * math.sin(ha))
SS_JOIN = lerp(BB, ST_TOP, 0.80)          # seat stays meet the seat tube below the top tube
TT_FRONT = lerp(HT_TOP, HT_BOT, 0.18)
CS_Y, SS_Y = 0.068, 0.062

# frame
tube(BB, HT_BOT, 0.030, 0.026, name="DownTube")
tube(BB, ST_TOP, 0.022, 0.016, name="SeatTube")
tube(TT_FRONT, ST_TOP, 0.019, 0.015, name="TopTube")
tube(lerp(HT_TOP, HT_BOT, -0.12), lerp(HT_TOP, HT_BOT, 1.06), 0.024, 0.029, name="HeadTube")
for s in (1, -1):
    tube((BB[0] - 0.03, s * 0.035, BB[2] + 0.01), (REAR[0], s * CS_Y, REAR[2]), 0.016, 0.010,
         material="black", name=f"ChainStay_{'R' if s > 0 else 'L'}")
    tube((SS_JOIN[0] - 0.01, s * 0.022, SS_JOIN[2]), (REAR[0] + 0.01, s * SS_Y, REAR[2] + 0.01), 0.011, 0.008,
         name=f"SeatStay_{'R' if s > 0 else 'L'}")
tube((0, -0.045, 0), (0, 0.045, 0), 0.026, material="black", name="BottomBracket")
# black lower down tube section like the reference two-tone
tube(BB, lerp(BB, HT_BOT, 0.42), 0.0312, 0.0305, material="black", name="DownTube_Guard")

# suspension fork (short travel, black lowers, silver stanchions)
axis = (Vector(HT_TOP) - Vector(HT_BOT)).normalized()
crown = Vector(HT_BOT) - axis * 0.035
tube(crown - axis * 0.0, Vector(HT_TOP) + axis * 0.03, 0.017, material="dark", name="Steerer")
tube((crown.x - 0.01, -0.06, crown.z), (crown.x + 0.01, 0.06, crown.z), 0.022, material="black", name="ForkCrown")
for s in (1, -1):
    top = Vector((crown.x, s * 0.055, crown.z))
    stan_end = top - axis * 0.13
    tube(top, stan_end, 0.016, material="gold", name=f"Stanchion_{'R' if s > 0 else 'L'}")
    tube(stan_end + axis * 0.03, Vector((FRONT[0], s * 0.055, FRONT[2])), 0.021, 0.016, material="black",
         name=f"ForkLower_{'R' if s > 0 else 'L'}")
tube((stan_end.x - 0.01, -0.055, stan_end.z - 0.02), (stan_end.x - 0.01, 0.055, stan_end.z - 0.02),
     0.012, material="black", name="ForkArch")

# wheels
def wheel(c, label, cassette=False):
    cx, _, cz = c
    torus(c, 0.336, 0.026, "rubber", f"Tire_{label}", scale_y=0.95)
    torus(c, 0.312, 0.010, "matte", f"Rim_{label}", scale_y=1.6)
    disc(c, 0.022, 0.10, "dark", f"Hub_{label}")
    for i in range(24):
        a = i * 2 * math.pi / 24
        side = 1 if i % 2 else -1
        hub = (cx + 0.018 * math.cos(a + 0.5), side * 0.035, cz + 0.018 * math.sin(a + 0.5))
        rim = (cx + 0.305 * math.cos(a), side * 0.006, cz + 0.305 * math.sin(a))
        tube(hub, rim, 0.0012, material="dark", name=f"Spoke_{label}_{i:02d}", verts=6)
    disc((cx, -0.045, cz), 0.080, 0.003, "alloy", f"Rotor_{label}")
    disc((cx, -0.045, cz), 0.050, 0.0035, "dark", f"RotorSpider_{label}")
    disc((cx + (-0.06 if cassette else 0.06), -0.055, cz + 0.06), 0.022, 0.03, "black", f"Caliper_{label}", 16)
    if cassette:
        for k in range(10):
            disc((cx, 0.020 + k * 0.0038, cz), 0.022 + k * 0.0055, 0.0022, "alloy", f"Cog_{k}", 32)
wheel(FRONT, "Front")
wheel(REAR, "Rear", cassette=True)

# drivetrain (1x)
disc((0, 0.058, 0), 0.090, 0.004, "black", "Chainring", 64)
disc((0, 0.060, 0), 0.040, 0.008, "black", "Spider", 5)
crank = 0.170
for s, ang in ((1, math.radians(-60)), (-1, math.radians(120))):
    end = (crank * math.cos(ang), s * 0.080, crank * math.sin(ang))
    tube((0, s * 0.070, 0), end, 0.012, 0.009, material="black", name=f"Crank_{'R' if s > 0 else 'L'}")
    pedal = Vector(end) + Vector((0, s * 0.045, 0))
    bpy.ops.mesh.primitive_cube_add(size=1, location=pedal)
    o = bpy.context.object
    o.scale = (0.09, 0.07, 0.018)
    add(o, "matte", f"Pedal_{'R' if s > 0 else 'L'}")
# chain: top and bottom runs plus wraps
top_f, top_r = (0.0, 0.058, 0.090), (REAR[0], 0.058, REAR[2] + 0.050)
bot_f, bot_r = (0.0, 0.058, -0.090), (REAR[0] + 0.04, 0.058, REAR[2] - 0.08)
tube(top_f, top_r, 0.004, material="dark", name="Chain_Top", verts=8)
tube(bot_f, bot_r, 0.004, material="dark", name="Chain_Bottom", verts=8)
# derailleur
der = (REAR[0] + 0.01, 0.075, REAR[2] - 0.08)
tube((REAR[0], 0.07, REAR[2]), der, 0.010, material="black", name="Derailleur_Cage")
disc(der, 0.018, 0.012, "black", "Derailleur_Pulley", 16)
disc((REAR[0] - 0.01, 0.075, REAR[2] - 0.005), 0.020, 0.025, "black", "Derailleur_Body", 16)

# cockpit
st_dir = (Vector(ST_TOP) - Vector(BB)).normalized()
tube(Vector(ST_TOP) - st_dir * 0.02, Vector(ST_TOP) + st_dir * 0.03, 0.019, material="black", name="SeatClamp")
post_top = Vector(ST_TOP) + st_dir * 0.215
tube(ST_TOP, post_top, 0.0155, material="black", name="DropperPost")
tube(Vector(ST_TOP) + st_dir * 0.05, Vector(ST_TOP) + st_dir * 0.12, 0.0135, material="gold", name="DropperStanchion")
saddle_c = post_top + Vector((0.01, 0, 0.035))
ball(saddle_c + Vector((0.02, 0, 0)), 0.1, "matte", "Saddle", scale=(1.2, 0.6, 0.22))
ball(saddle_c + Vector((0.13, 0, -0.008)), 0.05, "matte", "SaddleNose", scale=(1.3, 0.55, 0.32))
tube(post_top, saddle_c - Vector((0, 0, 0.01)), 0.008, material="dark", name="SaddleRails")

stem_base = Vector(HT_TOP) + axis * 0.045
stem_dir = Vector((math.cos(math.radians(-6)), 0, math.sin(math.radians(-6))))
bar_c = stem_base + stem_dir * 0.09
tube(stem_base - axis * 0.01, stem_base + axis * 0.03, 0.019, material="black", name="Spacers")
tube(stem_base, bar_c, 0.016, 0.014, material="black", name="Stem")
tube((bar_c.x, -0.17, bar_c.z), (bar_c.x, 0.17, bar_c.z), 0.0125, material="black", name="BarTops")
# flared drops: forward reach, down, back to the hoods
for s in (1, -1):
    y0, y1 = s * 0.17, s * 0.215
    pts = [
        (bar_c.x, y0, bar_c.z),
        (bar_c.x + 0.07, s * 0.18, bar_c.z + 0.005),
        (bar_c.x + 0.095, s * 0.19, bar_c.z - 0.04),
        (bar_c.x + 0.075, s * 0.205, bar_c.z - 0.10),
        (bar_c.x + 0.02, y1, bar_c.z - 0.125),
        (bar_c.x - 0.04, y1, bar_c.z - 0.12),
    ]
    path(pts, 0.0125, "black", f"Drop_{'R' if s > 0 else 'L'}")
    hood = Vector((bar_c.x + 0.085, s * 0.185, bar_c.z + 0.01))
    tube(hood - Vector((0.02, 0, 0.005)), hood + Vector((0.055, 0, 0.012)), 0.017, 0.013,
         material="matte", name=f"Hood_{'R' if s > 0 else 'L'}")
    tube(hood + Vector((0.03, 0, 0.0)), hood + Vector((0.035, s * 0.005, -0.08)), 0.006,
         material="black", name=f"Lever_{'R' if s > 0 else 'L'}")
# small red accent: valve caps like the reference rims
for c, lab in ((FRONT, "F"), (REAR, "R")):
    ball((c[0], 0, c[2] - 0.30), 0.006, "red", f"Valve_{lab}")

# ---------- join into one object per material-ish group, export ----------
root = bpy.data.objects.new("GravelBike", None)
scene.collection.objects.link(root)
for o in objs:
    o.parent = root
    o.matrix_parent_inverse = Matrix.Identity(4)

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=False,
                          export_apply=True, export_yup=True)
print("EXPORTED", OUT, len(objs), "objects")

# ---------- preview renders ----------
if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    w = bpy.data.worlds.new("W"); scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.055, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    for loc, e in (((2, -3, 3), 900), ((-3, 2, 2), 400), ((0, 3, 1), 300)):
        ld = bpy.data.lights.new("L", "AREA"); ld.energy = e; ld.size = 2
        lo = bpy.data.objects.new("L", ld); lo.location = loc
        scene.collection.objects.link(lo)
        lo.rotation_euler = (Vector((0.1, 0, 0.35)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_d = bpy.data.cameras.new("C"); cam_d.lens = 50
    cam = bpy.data.objects.new("C", cam_d); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1200, 800
    target = Vector((0.1, 0, 0.32))
    for name, loc in (("side", (0.1, 3.2, 0.35)), ("three_quarter", (2.2, 2.3, 1.0)), ("front", (3.0, -0.4, 0.8))):
        cam.location = loc
        cam.rotation_euler = (target - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDERS, f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", scene.render.filepath)
