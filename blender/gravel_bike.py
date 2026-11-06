"""Procedural gravel bike modelled on Kevan's Santa Cruz Stigmata (no logos).

Run headless:
  blender -b -P blender/gravel_bike.py -- --out public/models/gravel-bike.glb --renders blender/renders

Frame points were measured off the side-profile product photo (Stigmata, gloss
sage), scaled so the 700x45 tire is 0.72 m across. Units are metres. The bike
sits in the X-Z plane: X forward, Z up, bottom bracket at the origin, drive
side at -Y (so a camera at -Y sees the same view as the photo). The glTF
exporter converts to three.js Y-up.
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = arg("--out", "gravel-bike.glb")
RENDERS = arg("--renders", "")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- materials ----------
def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

def mat(name, hexcol, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(hexcol), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

M = {
    "paint": mat("Frame_SageLuster", "b5b093", 0.15, 0.22),
    "black": mat("Black_Gloss", "151515", 0.0, 0.3),
    "matte": mat("Black_Matte", "1d1d1d", 0.0, 0.75),
    "rubber": mat("Tire", "1a1a1a", 0.0, 0.9),
    "alloy": mat("Alloy", "b8b8b8", 1.0, 0.28),
    "dark": mat("Alloy_Dark", "3c3c3c", 1.0, 0.35),
    "red": mat("Accent_Red", "d0202a", 0.0, 0.4),
}

# ---------- helpers ----------
objs = []
def add(o, material, name):
    o.name = name
    o.data.materials.append(M[material])
    objs.append(o)
    return o

def tube(a, b, r1, r2=None, material="paint", name="tube", verts=28, flat=1.0):
    """Tapered tube from a to b. flat < 1 squashes it sideways (oval section)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r1 if r2 is None else r2,
                                    depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.scale = (1, flat, 1) if abs(d.y) < 1e-6 else (1, 1, 1)
    bpy.ops.object.shade_smooth()
    return add(o, material, name)

def disc(center, radius, depth, material, name, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=center, rotation=(math.pi / 2, 0, 0))
    return add(bpy.context.object, material, name)

def ring(center, R, r, material, name, lateral=1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=18,
                                     location=center, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    o.scale = (1, 1, lateral)  # local Z is lateral after the rotation
    bpy.ops.object.shade_smooth()
    return add(o, material, name)

def blob(center, scale, material, name):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=center, segments=32, ring_count=16)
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
    cu.resolution_u = 16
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
    bpy.ops.object.shade_smooth()
    return add(o, material, name)

def V(x, z, y=0.0):
    return Vector((x, y, z))

def lerp(a, b, t):
    return a + (b - a) * t

# ---------- key points, measured from the photo ----------
BB = V(0, 0)
REAR = V(-0.427, 0.064)
FRONT = V(0.680, 0.064)
ST_TOP = V(-0.172, 0.536)          # seat clamp
HT_TOP = V(0.450, 0.606)
HA = math.radians(70.5)
AXIS = Vector((-math.cos(HA), 0, math.sin(HA)))   # steering axis, pointing up
HT_BOT = HT_TOP - AXIS * 0.185
TT_FRONT = HT_TOP - AXIS * 0.03
TT_REAR = V(-0.154, 0.480)
SS_JOIN = V(-0.140, 0.425)
DT_FRONT = HT_TOP - AXIS * 0.16
WHEEL_R = 0.361

# ---------- frame ----------
tube(BB + V(0.01, 0.01), DT_FRONT, 0.036, 0.034, name="DownTube", flat=0.85)
tube(BB, ST_TOP, 0.023, 0.0175, name="SeatTube")
tube(TT_FRONT, TT_REAR + V(-0.01, 0.004), 0.023, 0.017, name="TopTube", flat=0.8)
tube(HT_BOT - AXIS * 0.012, HT_TOP + AXIS * 0.006, 0.028, 0.023, name="HeadTube")
tube(BB, lerp(BB, DT_FRONT, 0.10), 0.0345, 0.034, material="black", name="BB_Guard", flat=0.86)
tube((0, -0.044, 0), (0, 0.044, 0), 0.027, material="black", name="BottomBracket")
tube(ST_TOP - (ST_TOP - BB).normalized() * 0.03, ST_TOP + (ST_TOP - BB).normalized() * 0.005,
     0.020, material="black", name="SeatCollar")
for s, side in ((-1, "Drive"), (1, "NonDrive")):
    tube(V(-0.02, 0.006, s * 0.040), V(REAR.x + 0.01, REAR.z, s * 0.064), 0.018, 0.011,
         material="black", name=f"ChainStay_{side}", flat=0.75)
    tube(V(SS_JOIN.x - 0.008, SS_JOIN.z, s * 0.022), V(REAR.x + 0.012, REAR.z + 0.012, s * 0.062),
         0.012, 0.0085, name=f"SeatStay_{side}")
    blob(V(REAR.x, REAR.z, s * 0.066), (0.020, 0.006, 0.022), "black", f"Dropout_{side}")

# ---------- fork (short-travel suspension, black) ----------
steer_top = HT_TOP + AXIS * 0.055
tube(HT_BOT, steer_top, 0.0165, material="black", name="Steerer")
crown = HT_BOT - AXIS * 0.025
leg_len = (crown.z - FRONT.z) / AXIS.z
for s, side in ((-1, "Drive"), (1, "NonDrive")):
    foot = V(FRONT.x, FRONT.z, s * 0.058)
    top = foot + AXIS * leg_len
    tube(top, top - AXIS * 0.12, 0.0165, material="dark", name=f"Stanchion_{side}")
    tube(top - AXIS * 0.10, foot - AXIS * 0.012, 0.024, 0.019, material="black", name=f"ForkLower_{side}")
    tube(V(crown.x, crown.z, s * 0.01), top + AXIS * 0.01, 0.022, material="black", name=f"CrownArm_{side}")
arch = V(FRONT.x, FRONT.z) + AXIS * (leg_len - 0.14) + Vector((0.018, 0, 0))
tube(arch + Vector((0, -0.058, 0)), arch + Vector((0, 0.058, 0)), 0.011, material="black", name="ForkArch")

# ---------- wheels ----------
def wheel(c, label, rear=False):
    ring(c, WHEEL_R - 0.025, 0.025, "rubber", f"Tire_{label}", lateral=0.92)
    ring(c, WHEEL_R - 0.052, 0.011, "matte", f"Rim_{label}", lateral=1.4)
    disc(c, 0.020, 0.11, "dark", f"Axle_{label}", 24)
    disc(c, 0.024, 0.07, "black", f"Hub_{label}", 24)
    for i in range(24):
        a = i * 2 * math.pi / 24
        s = 1 if i % 2 else -1
        hub = c + Vector((0.026 * math.cos(a + 0.6 * s), s * 0.032, 0.026 * math.sin(a + 0.6 * s)))
        rim = c + Vector(((WHEEL_R - 0.058) * math.cos(a), s * 0.005, (WHEEL_R - 0.058) * math.sin(a)))
        tube(hub, rim, 0.0011, material="dark", name=f"Spoke_{label}_{i:02d}", verts=6)
    # brake rotor on the non-drive side
    disc(c + Vector((0, 0.046, 0)), 0.080, 0.002, "alloy", f"Rotor_{label}", 64)
    disc(c + Vector((0, 0.047, 0)), 0.048, 0.003, "black", f"RotorCarrier_{label}", 24)
    cal = c + Vector((-0.055 if rear else -0.06, 0.054, 0.055 if rear else 0.05))
    blob(cal, (0.032, 0.012, 0.018), "black", f"Caliper_{label}")
    # red rim marker at the bottom, like the photo
    blob(c + Vector((0, -0.032, -(WHEEL_R - 0.05))), (0.010, 0.002, 0.004), "red", f"Marker_{label}")
wheel(FRONT, "Front")
wheel(REAR, "Rear", rear=True)

# ---------- drivetrain (1x, drive side = -Y) ----------
for k in range(12):   # wide-range cassette, biggest cog inboard
    disc(REAR + Vector((0, -0.020 - k * 0.0036, 0)), 0.068 - k * 0.0050, 0.0018, "alloy", f"Cog_{k:02d}", 40)
disc(V(0, 0, -0.060), 0.085, 0.004, "black", "Chainring", 64)
disc(V(0, 0, -0.064), 0.045, 0.010, "black", "CrankSpider", 24)
CRANK = 0.170
for s, ang, side in ((-1, math.radians(-5), "Drive"), (1, math.radians(175), "NonDrive")):
    end = V(CRANK * math.cos(ang), CRANK * math.sin(ang), s * 0.078)
    tube(V(0, 0, s * 0.068), end, 0.013, 0.010, material="black", name=f"Crank_{side}", flat=0.6)
    bpy.ops.mesh.primitive_cube_add(size=1, location=end + Vector((0, s * 0.05, 0)))
    o = bpy.context.object
    o.scale = (0.075, 0.07, 0.014)
    add(o, "matte", f"Pedal_{side}")
# rear derailleur hanging below the cassette
der_top = REAR + Vector((0.005, -0.072, -0.02))
der_low = REAR + Vector((0.025, -0.072, -0.115))
blob(der_top + Vector((-0.01, 0, -0.01)), (0.022, 0.012, 0.030), "black", "Derailleur_Body")
tube(der_top, der_low, 0.012, 0.010, material="black", name="Derailleur_Cage", flat=0.5)
disc(der_top + Vector((0.005, 0, -0.03)), 0.012, 0.008, "dark", "Pulley_Upper", 16)
disc(der_low, 0.012, 0.008, "dark", "Pulley_Lower", 16)
tube(V(0, 0.085, -0.060), REAR + Vector((0, -0.06, 0.066)), 0.0035, material="dark", name="Chain_Top", verts=8)
tube(V(0, -0.085, -0.060), der_low + Vector((0, 0.012, -0.012)), 0.0035, material="dark", name="Chain_Bottom", verts=8)

# ---------- cockpit ----------
tube(HT_TOP, HT_TOP + AXIS * 0.035, 0.022, material="black", name="Spacers")
stem_base = HT_TOP + AXIS * 0.050
BAR = V(0.565, 0.657)
tube(stem_base, BAR, 0.017, 0.015, material="black", name="Stem")
tube(stem_base - AXIS * 0.02, stem_base + AXIS * 0.02, 0.020, material="black", name="StemClamp")
tube(BAR + Vector((0, -0.20, 0)), BAR + Vector((0, 0.20, 0)), 0.0125, material="black", name="BarTops")
tube(BAR + Vector((0, -0.025, 0)), BAR + Vector((0, 0.025, 0)), 0.0165, material="black", name="BarClamp")
for s, side in ((-1, "Drive"), (1, "NonDrive")):
    xz = [(0.565, 0.657, 0.200), (0.605, 0.662, 0.205), (0.640, 0.640, 0.212), (0.652, 0.595, 0.222),
          (0.636, 0.556, 0.232), (0.598, 0.544, 0.240), (0.570, 0.545, 0.242)]
    path([(x, s * y, z) for x, z, y in xz], 0.0125, "black", f"Drop_{side}")
    hood = V(0.622, 0.675, s * 0.207)
    blob(hood, (0.040, 0.016, 0.022), "matte", f"Hood_{side}")
    blob(hood + Vector((0.030, 0, 0.022)), (0.010, 0.011, 0.014), "matte", f"HoodHorn_{side}")
    tube(hood + Vector((0.028, 0, -0.005)), hood + Vector((0.040, 0, -0.090)), 0.007, 0.005,
         material="black", name=f"Lever_{side}", flat=0.5)

# seat post (dropper) and saddle
post_top = V(-0.192, 0.700)
tube(ST_TOP, post_top, 0.0155, material="black", name="DropperPost")
tube(post_top, post_top + V(0, 0.012), 0.019, material="black", name="DropperHead")
blob(V(-0.225, 0.728), (0.105, 0.068, 0.020), "matte", "Saddle_Rear")
blob(V(-0.125, 0.725), (0.075, 0.030, 0.016), "matte", "Saddle_Nose")
tube(V(-0.27, 0.715), V(-0.09, 0.714), 0.004, material="dark", name="SaddleRails")

# ---------- export ----------
root = bpy.data.objects.new("GravelBike", None)
scene.collection.objects.link(root)
for o in objs:
    o.parent = root
    o.matrix_parent_inverse = Matrix.Identity(4)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_apply=True, export_yup=True)
print("EXPORTED", OUT, len(objs), "objects")

# ---------- preview renders ----------
if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    w = bpy.data.worlds.new("W"); scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*srgb("e4e4e4"), 1)
    bg.inputs[1].default_value = 1.0
    for loc, e in (((1.5, -3, 3), 700), ((-2.5, -2, 1.5), 300), ((0, 3, 2), 300)):
        ld = bpy.data.lights.new("L", "AREA"); ld.energy = e; ld.size = 3
        lo = bpy.data.objects.new("L", ld); lo.location = loc
        scene.collection.objects.link(lo)
        lo.rotation_euler = (Vector((0.12, 0, 0.3)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_d = bpy.data.cameras.new("C")
    cam = bpy.data.objects.new("C", cam_d); scene.collection.objects.link(cam); scene.camera = cam
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 875, 656
    target = Vector((0.127, 0, 0.36))
    views = (("side", (0.127, -5, 0.36), True), ("three_quarter", (2.0, -2.6, 1.0), False),
             ("rear_three_quarter", (-2.2, -2.4, 1.1), False))
    for name, loc, ortho in views:
        cam_d.type = "ORTHO" if ortho else "PERSP"
        cam_d.ortho_scale = 2.2
        cam_d.lens = 50
        cam.location = loc
        cam.rotation_euler = (target - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDERS, f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", scene.render.filepath)
