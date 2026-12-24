# Zoë's portrait studio (KEV-563): the hairs from strands.py, her skin, wet eyes, nose leather, whiskers and light, in Cycles.
# Run: Blender -b -P blender/hyper/scene.py -- DIR OUT.png SHOT [key=value ...]   (SHOT: a name in SHOTS)
# Measured sizes: guard hair 65-100 microns, undercoat 45-55, cornea 15-17 mm across. Metres; nose +x, up +z, her right side -y.
import math, os, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--") + 1:]; DIR, OUT, SHOT = a[:3]; OPT = dict(x.split("=", 1) for x in a[3:]); opt = lambda k, d: type(d)(OPT.get(k, d))
SCALE = 0.66; T0 = time.time(); say = lambda *x: print("SCENE", f"{time.time() - T0:.0f}s", *x, flush=True); rng = np.random.default_rng(3)
V = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * SCALE       # the file's axes to Blender's
def smooth(a, b, x): t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
lin = lambda c: np.where(np.asarray(c) <= 0.04045, np.asarray(c) / 12.92, ((np.asarray(c) + 0.055) / 1.055) ** 2.4)
# camera place, what it looks at, lens mm, f-stop, width, height
SHOTS = {"face": ((1.52, -0.10, 0.72), (0.52, 0.0, 0.645), 85, 5.6, 1200, 1500), "three": ((1.35, -0.85, 0.72), (0.46, -0.01, 0.62), 85, 5.6, 1200, 1500),
         "side": ((-0.15, -3.3, 0.80), (-0.02, 0, 0.33), 70, 5.6, 1800, 1350), "hero": ((1.9, -1.9, 0.50), (0.02, 0, 0.38), 65, 5.6, 1800, 1300),
         "eye": ((0.95, -0.24, 0.72), (0.525, -0.045, 0.668), 100, 11, 1200, 900), "body": ((2.7, -2.5, 0.62), (0.0, 0, 0.37), 70, 4.5, 1800, 1300), "port": ((1.75, -0.75, 0.70), (0.44, -0.06, 0.575), 85, 4.0, 1200, 1500), "nose": ((0.98, -0.12, 0.66), (0.585, 0, 0.60), 100, 11, 1200, 900), "back": ((-1.8, -2.0, 0.8), (-0.05, 0, 0.42), 65, 8, 1500, 1200)}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; link = sc.collection.objects.link
bpy.ops.import_scene.gltf(filepath=DIR + "/zoe-rigged.glb"); ob = {o.name: o for o in bpy.data.objects}; say("in", {k: o.type for k, o in ob.items()})

# ---- small helpers for materials
class Mat:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def n(s, kind, props={}, **ins):
        x = s.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items(): setattr(x, k, v)
        for k, v in ins.items(): s.put(x, k.replace("_", " "), v)
        return x
    def put(s, x, k, v):
        i = x.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else x.inputs[k]
        if isinstance(v, tuple) and hasattr(v[0], "outputs"): s.t.links.new(v[0].outputs[v[1]], i)
        elif hasattr(v, "outputs"): s.t.links.new(v.outputs[0], i)
        else: i.default_value = v
    def ramp(s, fac, stops, interp="EASE"):
        r = s.n("ValToRGB", Fac=fac); e = r.color_ramp.elements; r.color_ramp.interpolation = interp
        while len(e) < len(stops): e.new(0.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1) if len(c) == 3 else c
        return r
    def end(s, shader, disp=None): s.put(s.out, "Surface", shader); return s.m

# ---- her hair
def hair_material():
    m = Mat("hair"); at = m.n("Attribute", {"attribute_type": "GEOMETRY", "attribute_name": "tint"}); tip = m.n("Attribute", {"attribute_type": "GEOMETRY", "attribute_name": "tips"}); info = m.n("HairInfo")
    f = m.n("MapRange", {"interpolation_type": "SMOOTHSTEP"}, Value=(info, "Intercept"), **{"From_Min": 0.25, "From_Max": 1.0}); mix = m.n("MixRGB", Fac=f, Color1=(at, "Color"), Color2=(tip, "Color"))
    h = m.n("BsdfHairPrincipled", {"parametrization": "COLOR"}, Color=mix, Roughness=opt("rough", 0.32), Coat=0.0, IOR=1.55, Offset=math.radians(2.5)); m.put(h, "Radial Roughness", opt("radial", 0.42)); m.put(h, "Random Roughness", 0.25)
    return m.end(h)
HAIR = hair_material()
def hairs(name, pts, tint, tips, radius):
    n, k = pts.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.attributes["position"].data.foreach_set("vector", pts.astype(np.float32).ravel())
    r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); ts = np.linspace(0, 1, k); prof = np.interp(ts, [0, 0.15, 0.6, 1], [0.75, 1, 0.85, 0.06]); r.data.foreach_set("value", (radius[:, None] * prof).astype(np.float32).ravel())
    for key, v in (("tint", tint), ("tips", tips)): x = c.attributes.new(key, "FLOAT_COLOR", "CURVE"); x.data.foreach_set("color", np.c_[v, np.ones(n)].astype(np.float32).ravel())
    o = bpy.data.objects.new(name, c); link(o); c.materials.append(HAIR); return o
# ---- pose: turn her neck and head; hairs follow the same joints as the skin
import json, struct
raw = open(DIR + "/zoe-rigged.glb", "rb").read(); doc = json.loads(raw[20:20 + struct.unpack_from("<I", raw, 12)[0]]); NAMES = [doc["nodes"][i]["name"] for i in doc["skins"][0]["joints"]]; arm = ob["Armature"]
if "Icosphere" in ob: bpy.data.objects.remove(ob["Icosphere"])
rest = {n: arm.matrix_world @ arm.pose.bones[n].matrix for n in NAMES}
def bend(n, yaw=0, pitch=0, roll=0):
    """Degrees about the world's axes, at the joint: yaw to her right (-y) is negative, pitch up is negative, roll tips her head."""
    b = arm.pose.bones[n]; at = Matrix.Translation(b.head); b.matrix = at @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "Y") @ Matrix.Rotation(math.radians(roll), 4, "X") @ at.inverted() @ b.matrix; bpy.context.view_layer.update()
TURN, NOD, TILT = opt("yaw", 0.0), opt("pitch", 0.0), opt("roll", 0.0)
bend("chest", TURN * 0.10, NOD * 0.12); bend("neck", TURN * 0.38, NOD * 0.80, TILT * 0.3); bend("head", TURN * 0.52, NOD * opt("chin", 0.08), TILT * 0.7)
for i, n in enumerate(("tail", "tail2", "tail3", "tail4")): bend(n, 0, opt("wag", 11.0) * (1, 1, 0.7, 0.2)[i])
if opt("jaw", 0.0): bend("jaw", 0, opt("jaw", 0.0))
MOVE = np.array([(arm.matrix_world @ arm.pose.bones[n].matrix @ rest[n].inverted()) for n in NAMES])
def posed(p, joint, weight):
    out = np.empty_like(p)
    for a in range(0, len(p), 100000): i = slice(a, a + 100000); M = np.einsum("ij,ijkl->ikl", weight[i], MOVE[joint[i]]); out[i] = np.einsum("ikl,ijl->ijk", M[:, :3, :3], p[i]) + M[:, None, :3, 3]
    return out
def skull(p):
    """The file's skull is flat on top; hers is gently round (IMG_5290)."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; q = p.copy(); q[..., 1] += opt("dome", 0.011) * np.exp(-((x - 0.655) / 0.105) ** 2 - (z / 0.088) ** 2) * smooth(1.03, 1.10, y); return q
for o in (ob["zoe"],): me = o.data; p = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", p); p = p.reshape(-1, 3); q = skull(np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1) / SCALE); me.vertices.foreach_set("co", V(q).astype(np.float32).ravel()); me.update()
LUM = np.array([0.3, 0.59, 0.11])
def tinted(col, kind, r, low, wisp=None, lock=None):
    """From the coat's painted colour to single hairs. Blue merle is not blue hair: it is pale, grey and black hairs side by side."""
    n = len(col); c = np.clip(col, 0, 1); rust = smooth(0.13, 0.24, c[:, 0] - c[:, 2])[:, None]; c = c * (1 - rust * np.array([0.05, 0.11, 0.19])); tan = rust * (smooth(0.62, 0.50, low) * (kind < 5) + (kind == 6) * 1.0)[:, None]; c = c * (1 - tan) + (np.array([0.60, 0.465, 0.325]) * np.clip(rng.normal(1, 0.16, n), 0.55, 1.4)[:, None]) * tan; l = c @ LUM; sat = np.ptp(c, axis=1); grey = smooth(0.17, 0.09, sat) * smooth(0.80, 0.66, l) * smooth(0.10, 0.17, l); u = rng.random(n)
    if wisp is not None: q = rng.random(n); u = np.where(q < 0.42, rng.random(wisp.max() + 1)[wisp], np.where(q < 0.62, rng.random(lock.max() + 1)[lock], u))      # wisps go dark or pale together, so it streaks
    want = np.clip((l - 0.12) / 0.62, 0, 1); want = want + 0.55 * (smooth(0.12, 0.52, want) - want); dark = u < np.clip(1.02 - 0.98 * want, 0.22, 0.96); pick = np.where(dark, rng.uniform(0.07, 0.19, n), np.clip(l * 0.76 + rng.normal(0.0, 0.10, n), 0.15, 0.76))
    ash = pick[:, None] * np.array([0.94, 1.0, 1.075]); base = c * (1 + rng.normal(0, 0.085, n))[:, None]; g = grey[:, None]; out = base * (1 - g) + ash * g; out = out * np.where(l < 0.2, 0.62, 1)[:, None]; out = np.clip(out, 0.02, 0.87); pale = smooth(0.72, 0.85, l)[:, None]; out = out * (1 - pale * rng.uniform(0, 0.13, n)[:, None] * np.array([0.8, 1.0, 1.35]))
    tip = out.copy(); warm = (sat > 0.17) & (l > 0.25); tip[warm] = np.clip(tip[warm] * 1.12, 0, 0.93)
    plume = kind == 2; tip[plume] = np.clip(out[plume] * 0.62 + np.array([0.80, 0.765, 0.70]) * 0.38, 0, 0.9)                                            # silver ends on the plume (IMG_5182)
    under = kind == 1; out[under] = out[under] * 0.72 + np.array([0.62, 0.61, 0.60]) * 0.28 * np.minimum(1, l[under] * 2)[:, None]
    return lin(out), lin(tip)

def load(name, thick):
    z = np.load(f"{DIR}/{name}.npz"); keep = np.ones(len(z["kind"]), bool); p, k = z["pts"], z["kind"]
    if opt("share", 1.0) < 1: keep &= rng.random(len(k)) < opt("share", 1.0)
    p, k, c = p[keep], k[keep], z["col"][keep]
    if NOD > 30 and name == "body": q = p[:, 0]; nape = smooth(0.30, 0.38, q[:, 0]) * smooth(0.80, 0.90, q[:, 1]) * smooth(0.11, 0.07, np.abs(q[:, 2])); p = p[:, :1] + (p - p[:, :1]) * (1 - 0.62 * nape)[:, None, None]      # a bent neck lays this hair flat
    t, tp = tinted(c, k, p[:, 0], p[:, 0, 1], *((z["wisp"][keep], z["lock"][keep]) if "wisp" in z else ())); micron = np.select([k == 1, k == 2, k >= 5], [50.0, 85.0, 62.0], 80.0) * rng.uniform(0.8, 1.2, len(k)); say(name, len(k), "hairs"); return hairs(name, posed(V(skull(p)), z["joint"][keep], z["weight"][keep]), t, tp, micron * 0.5e-6 * thick)
if opt("hair", 1): load("body", opt("thick", 1.7)); load("face", opt("facethick", 1.35))

# ---- whiskers, brow hairs and lashes: single stiff hairs on her head
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models")); import zoe_eyes
def stiff():
    me = ob["zoe"].data; me.calc_loop_triangles(); P = np.array([v.co[:] for v in me.vertices]); P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1) / SCALE; T = np.array([t.vertices[:] for t in me.loop_triangles]); tree = BVHTree.FromPolygons(P.tolist(), T.tolist()); ts = np.linspace(0, 1, 14); paths, cols, rad = [], [], []
    def one(start, aim, way, long, drop, micron, col):
        hit = tree.ray_cast(Vector(start), Vector(aim))
        if hit[0] is None: return
        p, n = np.array(hit[0]), np.array(hit[1]); n = n if n @ np.array(aim) < 0 else -n; d = unit(unit(np.array(way, float)) + 0.55 * n); side = rng.normal(size=3) * 0.10; q = p - 0.001 * n + long * (d * ts[:, None] + (np.array([-0.35, -drop, 0]) + side) * ts[:, None] ** 2 * 0.5); paths.append(q); cols.append(col); rad.append(micron)
    pale, dark = (0.86, 0.84, 0.80), (0.07, 0.06, 0.06)
    for s in (1, -1):
        for row, y in enumerate((0.897, 0.909, 0.921, 0.933)):
            for x in np.linspace(0.800, 0.862, 6) + row * 0.002: x, yy = x + rng.normal(0, 0.003), y + rng.normal(0, 0.002); one((x, yy, 0.3 * s), (0, 0, -s), (-0.45, 0.10 - 0.18 * (3 - row), s), rng.uniform(0.045, 0.105) * np.interp(x, [0.80, 0.865], [1.1, 0.6]), rng.uniform(0.2, 0.9), 200, pale if rng.random() < 0.72 else dark)
        for at, z in zoe_eyes.EYES.values():
            if z != s: continue
            for i in range(6): one((at[0] - 0.005 + rng.normal(0, 0.006) + 0.3, at[1] + 0.034 + rng.normal(0, 0.003), at[2] + (i - 2.5) * 0.004), (-1, 0, 0), (0.5, 1, 0.5 * s), rng.uniform(0.028, 0.055), 0.5, 150, dark)
            o = unit(np.array([1, 0.05, 0.75 * s])); nose = unit(np.cross([0, 1, 0], o)) * s; up = unit(np.array([0, 1, 0]) - o * o[1]); c, _ = CENTRE[s]
            for t in np.linspace(0.12, 0.90, 80):
                th = math.pi * t + rng.normal(0, 0.01); a, b = zoe_eyes.WIDE * math.cos(th), zoe_eyes.UP * math.sin(th) ** 1.25 - 0.0012 * math.cos(th); b = b - opt("lid", 0.30) * 0.35 * b; h = math.sqrt(max(zoe_eyes.BALL ** 2 - a * a - b * b, 0)) + 0.0009; p = c + a * nose + b * up + h * o
                d = unit(o * 0.9 + up * 0.25 + nose * a * 30 - np.array([0.2, 0, 0])); L = rng.uniform(0.005, 0.0095) * math.sin(th) ** 0.4; paths.append(p + L * (d * ts[:, None] + (-up * 0.2 + up * 0.75 * ts[:, None]) * ts[:, None] * 0.6)); cols.append(dark); rad.append(75)
        for i in range(7): one((0.79 + rng.normal(0, 0.015) + 0.02 * i / 7, 0.80, (0.022 + 0.004 * i) * s * 0.7), (0, 1, 0), (-0.25, -1, 0.3 * s), rng.uniform(0.02, 0.045), 0.2, 130, pale if i % 2 else dark)
    p = np.array(paths); head = NAMES.index("head"); j = np.full((len(p), 4), head); w = np.tile([1.0, 0, 0, 0], (len(p), 1)); c = lin(np.array(cols)); hairs("stiff", posed(V(p), j, w).astype(np.float32), c, c, np.array(rad) * 0.5e-6); say("stiff hairs", len(p))
CENTRE = {}
_h = np.array(rest["head"].translation); CENTRE.update({z: (np.array([_h[0], _h[2], -_h[1]]) / SCALE + np.array(next(x for x in doc["nodes"] if x["name"] == "eye" + s)["translation"]) / SCALE, 0) for s, z in (("R", 1), ("L", -1))})
stiff()

# ---- skin: her own picture, darkened where hair covers it, so gaps read as shade
skin = ob["zoe"]; image = next(i for i in bpy.data.images if i.size[0] >= 2048)
m = Mat("skin"); tex = m.n("TexImage", {"image": image}); paint = m.n("Attribute", {"attribute_name": "_PAINT"}); mix = m.n("MixRGB", Fac=(paint, "Alpha"), Color1=(tex, "Color"), Color2=(paint, "Color")); hsv = m.n("HueSaturation", Color=mix, Value=0.55, Saturation=0.9)
geo = m.n("TexCoord"); x = m.n("SeparateXYZ", Vector=(geo, "Object"))
bw = m.n("RGBToBW", Color=(tex, "Color")); black = m.n("MapRange", Value=bw, **{"From_Min": 0.05, "From_Max": 0.022}); front = m.n("MapRange", Value=(x, "X"), **{"From_Min": 0.566, "From_Max": 0.573}); high = m.n("MapRange", Value=(x, "Z"), **{"From_Min": 0.578, "From_Max": 0.584})
nose = m.n("Math", {"operation": "MULTIPLY"}, i0=black, i1=front); nose = m.n("Math", {"operation": "MULTIPLY"}, i0=nose, i1=high)
warp = m.n("TexNoise", Vector=(geo, "Object"), Scale=260.0); wv = m.n("MixRGB", Fac=0.0016, Color1=(geo, "Object"), Color2=(warp, "Color")); cell = m.n("TexVoronoi", {"feature": "SMOOTH_F1"}, Vector=wv, Scale=820.0, Smoothness=0.35); fine = m.n("TexNoise", Vector=(geo, "Object"), Scale=2600.0)
dome = m.n("Math", {"operation": "MULTIPLY_ADD"}, i0=(cell, "Distance"), i1=-1.0, i2=1.0); add = m.n("Math", {"operation": "MULTIPLY_ADD"}, i0=(fine, "Fac"), i1=0.15, i2=dome); bump = m.n("Bump", Height=add, Strength=0.55, Distance=0.00035)
leather = m.n("BsdfPrincipled", Roughness=0.36, Normal=bump, IOR=1.45); m.put(leather, "Base Color", (0.0085, 0.0078, 0.0082, 1)); m.put(leather, "Coat Weight", 0.45); m.put(leather, "Coat Roughness", 0.16); m.put(leather, "Coat Normal", bump); ao = m.n("AmbientOcclusion", Distance=0.012); hole = m.n("MapRange", {"interpolation_type": "SMOOTHSTEP"}, Value=(ao, "AO"), **{"From_Min": 0.35, "From_Max": 0.75}); m.put(leather, "Coat Weight", m.n("Math", {"operation": "MULTIPLY"}, i0=hole, i1=0.5)); m.put(leather, "Specular IOR Level", m.n("Math", {"operation": "MULTIPLY"}, i0=hole, i1=0.5)); m.put(leather, "Base Color", m.n("MixRGB", Fac=hole, Color1=(0.001, 0.0008, 0.0008, 1), Color2=(0.011, 0.0098, 0.0100, 1)))
hide = m.n("BsdfPrincipled", Roughness=0.7); m.put(hide, "Base Color", hsv); skin.data.materials.clear(); skin.data.materials.append(m.end(m.n("MixShader", Fac=nose, i1=leather, i2=hide) if False else m.n("MixShader", Fac=nose, i1=hide, i2=leather)))
lids = ob["lids"]; pic = lids.data.materials[0].node_tree; pic = next(n.image for n in pic.nodes if n.type == "TEX_IMAGE"); m = Mat("lids"); t = m.n("TexImage", {"image": pic}); h = m.n("HueSaturation", Color=(t, "Color"), Value=0.6); b = m.n("BsdfPrincipled", Roughness=0.55); m.put(b, "Base Color", h); m.put(b, "Specular IOR Level", 0.3); m.put(b, "Coat Weight", 0.0); lids.data.materials.clear(); lids.data.materials.append(m.end(b))
if lids.data.shape_keys: lids.data.shape_keys.key_blocks["half"].value = opt("lid", 0.36)
if "mouth" in ob:
    m = Mat("mouth"); c = m.n("Attribute", {"attribute_name": "COLOR_0"}); c = m.n("VertexColor") if False else c; b = m.n("BsdfPrincipled", Roughness=0.25); m.put(b, "Base Color", c); m.put(b, "Subsurface Weight", 0.15); m.put(b, "Subsurface Scale", 0.004); ob["mouth"].data.materials.clear(); ob["mouth"].data.materials.append(m.end(b))

# ---- her nose, sculpted fine (nose.py)
def new_nose():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import nose as sculpt
    me = ob["zoe"].data; P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3); P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1) / SCALE; F = np.empty(len(me.polygons) * 3, np.int32); me.polygons.foreach_get("vertices", F); F = F.reshape(-1, 3)
    uv = np.empty(len(F) * 6, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2) % 1; wide, high = image.size; px = np.empty(wide * high * 4, np.float32); image.pixels.foreach_get(px); px = px.reshape(high, wide, 4)[..., :3]
    k = (P[F][:, :, 0].min(1) > 0.83) & (P[F][:, :, 1].min(1) > 0.86); v, q, deep, edge = sculpt.make(P, F[k], uv[k], px); head = Matrix(MOVE[NAMES.index("head")].tolist()); me.vertices.foreach_set("co", V(sculpt.sink(P, edge)).astype(np.float32).ravel()); me.update()
    n = bpy.data.meshes.new("nose"); n.from_pydata(V(v).tolist(), [], q.tolist()); n.polygons.foreach_set("use_smooth", [True] * len(q)); n.attributes.new("deep", "FLOAT", "POINT").data.foreach_set("value", deep.astype(np.float32)); o = bpy.data.objects.new("nose", n); link(o); o.matrix_world = head
    m = Mat("leather"); co = m.n("TexCoord"); warp = m.n("TexNoise", Vector=(co, "Object"), Scale=300.0); wv = m.n("MixRGB", {"blend_type": "ADD"}, Fac=0.0011, Color1=(co, "Object"), Color2=(warp, "Color")); cell = m.n("TexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=wv, Scale=900.0); fine = m.n("TexNoise", Vector=(co, "Object"), Scale=3800.0, Detail=3.0); big = m.n("TexNoise", Vector=(co, "Object"), Scale=140.0, Detail=3.0)
    dome = m.n("MapRange", {"interpolation_type": "SMOOTHERSTEP"}, Value=(cell, "Distance"), **{"From_Min": 0.0, "From_Max": 0.34}); h = m.n("Math", {"operation": "MULTIPLY_ADD"}, i0=(fine, "Fac"), i1=0.16, i2=dome); at = m.n("Attribute", {"attribute_name": "deep"}); shut = m.n("MapRange", Value=(at, "Fac"), **{"From_Min": 0.25, "From_Max": 0.85, "To_Min": 1.0, "To_Max": 0.0})
    bump = m.n("Bump", Height=h, Strength=1.0, Distance=opt("pebble", 0.00034)); rough = m.n("MapRange", Value=(big, "Fac"), **{"From_Min": 0.3, "From_Max": 0.7, "To_Min": 0.26, "To_Max": 0.44}); b = m.n("BsdfPrincipled", Roughness=rough, Normal=bump, IOR=1.45)
    col = m.n("MixRGB", Fac=dome, Color1=(0.0045, 0.0040, 0.0042, 1), Color2=(0.0190, 0.0170, 0.0172, 1)); col = m.n("MixRGB", Fac=shut, Color1=(0.0008, 0.0005, 0.0005, 1), Color2=col); m.put(b, "Base Color", col); m.put(b, "Coat Weight", m.n("Math", {"operation": "MULTIPLY"}, i0=shut, i1=0.35)); m.put(b, "Coat Roughness", 0.14); m.put(b, "Coat Normal", bump); m.put(b, "Specular IOR Level", m.n("Math", {"operation": "MULTIPLY"}, i0=shut, i1=0.55)); n.materials.append(m.end(b)); say("nose", len(q))
new_nose()
if os.path.exists(DIR + "/under.npz"):
    z = np.load(DIR + "/under.npz"); n = bpy.data.meshes.new("under"); f = z["tri"][z["keep"][z["tri"]].all(1)]; n.from_pydata(posed(V(skull(z["pts"]))[:, None], z["joint"], z["weight"])[:, 0].tolist(), [], f.tolist()); n.attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[lin(z["col"]) * 0.6, np.ones(len(z["col"]))].astype(np.float32).ravel())
    me = skin.data; al = np.empty(len(me.vertices) * 4, np.float32); at = me.attributes["_PAINT"]; at.data.foreach_get("color" if at.data_type != "FLOAT_VECTOR" else "vector", al); hid = al.reshape(-1, 4)[:, 3] > 0.97; vy = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", vy); hid &= vy.reshape(-1, 3)[:, 2] / SCALE > 0.16
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); gone = [f for f in bm.faces if all(hid[v.index] for v in f.verts)]; say("covered skin removed", len(gone)); bmesh.ops.delete(bm, geom=gone, context="FACES"); bm.to_mesh(me); bm.free()
    m = Mat("under"); b = m.n("BsdfDiffuse", Color=(m.n("Attribute", {"attribute_name": "tint"}), "Color")); n.materials.append(m.end(b)); link(bpy.data.objects.new("under", n))

# ---- eyes: a white ball with a sunken iris, and a clear wet cornea in front of it
bpy.context.view_layer.update()
def lathe(name, prof, mat, seg=128, out=False):
    pr = np.array(prof); g = np.linspace(0, 2 * np.pi, seg, endpoint=False); v = np.stack([pr[:, None, 0] * np.cos(g), pr[:, None, 0] * np.sin(g), np.repeat(pr[:, 1:2], seg, 1)], -1).reshape(-1, 3); n = len(pr)
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]; f = f if out else [q[::-1] for q in f]; me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.materials.append(mat); o = bpy.data.objects.new(name, me); link(o); return o
def eye_materials(R, I):
    m = Mat("iris"); co = m.n("TexCoord"); s = m.n("SeparateXYZ", Vector=(co, "Object")); r = m.n("VectorMath", {"operation": "LENGTH"}, i0=m.n("CombineXYZ", X=(s, "X"), Y=(s, "Y"))); r = m.n("Math", {"operation": "DIVIDE"}, i0=(r, "Value"), i1=I); ang = m.n("Math", {"operation": "ARCTAN2"}, i0=(s, "Y"), i1=(s, "X"))
    ring = m.n("CombineXYZ", X=m.n("Math", {"operation": "COSINE"}, i0=ang), Y=m.n("Math", {"operation": "SINE"}, i0=ang), Z=m.n("Math", {"operation": "MULTIPLY"}, i0=r, i1=0.22)); fib = m.n("TexNoise", Vector=ring, Scale=22.0, Detail=6.0, Roughness=0.65); big = m.n("TexNoise", Vector=ring, Scale=3.2, Detail=3.0)
    wob = m.n("Math", {"operation": "MULTIPLY_ADD"}, i0=(fib, "Fac"), i1=0.10, i2=m.n("Math", {"operation": "ADD"}, i0=r, i1=-0.05)); pupil = opt("pupil", 0.50)
    base = m.ramp(wob, [(0, (0.0, 0.0, 0.0)), (pupil - 0.012, (0, 0, 0)), (pupil + 0.03, (0.030, 0.0095, 0.0035)), (0.68, (0.105, 0.031, 0.0085)), (0.84, (0.070, 0.019, 0.0055)), (0.94, (0.012, 0.005, 0.003)), (1.0, (0.006, 0.004, 0.0035))], "LINEAR")
    f = m.ramp((fib, "Fac"), [(0.28, (0.30, 0.27, 0.25)), (0.72, (1.75, 1.6, 1.45))], "LINEAR"); c = m.n("MixRGB", {"blend_type": "MULTIPLY"}, Fac=1.0, Color1=base, Color2=f); c = m.n("MixRGB", {"blend_type": "MULTIPLY"}, Fac=0.5, Color1=c, Color2=m.ramp((big, "Fac"), [(0.3, (0.55, 0.5, 0.5)), (0.7, (1.4, 1.4, 1.4))]))
    out = m.n("MapRange", Value=r, **{"From_Min": 1.0, "From_Max": 1.10}); vein = m.n("TexNoise", Vector=(co, "Object"), Scale=420.0, Detail=5.0); wh = m.ramp((vein, "Fac"), [(0.35, (0.050, 0.018, 0.011)), (0.6, (0.105, 0.060, 0.042))]); c = m.n("MixRGB", Fac=out, Color1=c, Color2=wh)
    b = m.n("BsdfPrincipled", Roughness=0.45, Normal=m.n("Bump", Height=(fib, "Fac"), Strength=0.5, Distance=0.0004)); m.put(b, "Specular IOR Level", 0.0); m.put(b, "Base Color", m.n("MixRGB", {"blend_type": "MULTIPLY"}, Fac=1.0, Color1=c, Color2=(0.62, 0.70, 0.80, 1))); iris = m.end(b)
    m = Mat("cornea"); g = m.n("BsdfGlass", Roughness=0.0, IOR=1.376); tr = m.n("BsdfTransparent"); lp = m.n("LightPath"); thru = m.n("Math", {"operation": "MAXIMUM"}, i0=(lp, "Is Shadow Ray"), i1=(lp, "Is Diffuse Ray")); return iris, m.end(m.n("MixShader", Fac=thru, i1=g, i2=tr))
for s in "LR":
    e = ob["eye" + s]; R = e["radius"]; g = Vector(e["gaze"]); at = e.matrix_world.translation.copy(); way = (e.matrix_world.to_3x3() @ Vector((g[0], g[1], g[2]))).normalized() if False else (Matrix(MOVE[NAMES.index("head")].tolist()).to_3x3() @ Vector((1, -0.66 if s == "R" else 0.66, 0.05))).normalized()
    see = (Vector(SHOTS[SHOT][0]) - at).normalized(); ang = way.angle(see); way = way.slerp(see, min(1, math.radians(opt("dart", 9.0)) / max(ang, 1e-3))).normalized(); I = opt("iris", 0.0122 * SCALE)
    iris, cornea = eye_materials(R, I); q = np.linspace(0, 1, 60); lim = math.sqrt(R * R - I * I)
    inner = [(1e-6, lim - 0.0022)] + [(I * t, lim - 0.0022 + 0.0016 * t ** 3) for t in q[1:]] + [(R * 0.985 * math.sin(t), R * 0.985 * math.cos(t)) for t in np.linspace(math.asin(I / R) + 0.02, 2.4, 40)]
    front = [(R * math.sin(t) + 0 * t, R * math.cos(t) + 0.0013 * float(smooth(1.18 * I, 0.55 * I, R * math.sin(t)))) for t in np.linspace(1e-4, 2.4, 160)]
    turn = way.to_track_quat("Z", "Y").to_matrix().to_4x4()
    for o in (lathe("ball" + s, inner, iris), lathe("cornea" + s, front, cornea)): o.matrix_world = Matrix.Translation(at) @ turn
say("eyes at", [tuple(round(v, 3) for v in ob["eye" + s].matrix_world.translation) for s in "LR"])

# ---- light and place
def world(path, turn, power):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputWorld"); bg = t.nodes.new("ShaderNodeBackground"); en = t.nodes.new("ShaderNodeTexEnvironment"); mp = t.nodes.new("ShaderNodeMapping"); co = t.nodes.new("ShaderNodeTexCoord")
    en.image = bpy.data.images.load(path); mp.inputs["Rotation"].default_value[2] = math.radians(turn); bg.inputs["Strength"].default_value = power
    for x, y in ((co.outputs["Generated"], mp.inputs[0]), (mp.outputs[0], en.inputs[0]), (en.outputs[0], bg.inputs[0]), (bg.outputs[0], o.inputs[0])): t.links.new(x, y)
stock = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world"); hdri = opt("hdri", "forest"); world(hdri if "/" in hdri else f"{stock}/{hdri}.exr", opt("turn", 0.0), opt("sky", 1.0))
def lamp(name, at, to, size, watts, col): l = bpy.data.lights.new(name, "AREA"); l.size = size; l.energy = watts; l.color = col; o = bpy.data.objects.new(name, l); link(o); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
lamp("key", (2.2, -1.8, 2.4), (0.3, 0, 0.45), 1.1, opt("key", 90.0), (1, 0.95, 0.88)); lamp("rim", (-1.8, 1.6, 2.0), (0, 0, 0.5), 0.7, opt("rim", 70.0), (1, 0.93, 0.82))
def meadow():
    """Short autumn grass round her paws, thinning with distance; the lighting picture carries on behind it."""
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, 0)); m = Mat("ground"); co = m.n("TexCoord"); a = m.n("TexNoise", Vector=(co, "Object"), Scale=1.6, Detail=8.0); c = m.ramp((a, "Fac"), [(0.35, (0.070, 0.095, 0.022)), (0.65, (0.125, 0.140, 0.042))]); b = m.n("BsdfDiffuse", Color=c); bpy.context.object.data.materials.append(m.end(b))
    n = int(opt("grass", 420000)); eye = np.array(SHOTS[SHOT][0]); d = 26.0 * rng.random(n) ** 2.6; t = rng.uniform(0, 2 * np.pi, n); x, y = d * np.cos(t), d * np.sin(t); ok = np.hypot(x - eye[0], y - eye[1]) > 0.9; x, y, d = x[ok], y[ok], d[ok]; n = len(x)
    lump = np.sin(x * 5.1 + 1.3 * np.sin(y * 3.7)) * np.sin(y * 4.3 + 1.1 * np.sin(x * 2.9)); tall = np.clip(rng.gamma(5, 0.0085, n) * (1 + 0.35 * lump), 0.012, 0.16) * opt("tall", 1.0); near = np.hypot(np.clip(np.abs(x) - 0.30, 0, 9), np.clip(np.abs(y) - 0.12, 0, 9)); tall *= 0.36 + 0.64 * smooth(0.0, 0.3, near)
    ts = np.linspace(0, 1, 5); lean = rng.normal(0, 0.55, (n, 2)) + np.array([0.18, 0.1]); curl = rng.normal(0, 0.5, (n, 2)); p = np.empty((n, 5, 3), np.float32); p[..., 0] = x[:, None] + tall[:, None] * (lean[:, :1] * ts + curl[:, :1] * ts ** 2 * 0.7); p[..., 1] = y[:, None] + tall[:, None] * (lean[:, 1:] * ts + curl[:, 1:] * ts ** 2 * 0.7); p[..., 2] = tall[:, None] * (ts - 0.18 * ts ** 2) - 0.002
    dry = (rng.random(n) < 0.20 + 0.10 * lump)[:, None]; g = np.array([0.075, 0.125, 0.022]) * rng.uniform(0.55, 1.35, (n, 1)) * np.array([1, 1, 1]) + rng.uniform(0, 0.05, (n, 1)) * np.array([1, 0.5, 0]); col = np.where(dry, np.array([0.30, 0.235, 0.115]) * rng.uniform(0.6, 1.2, (n, 1)), g)
    m = Mat("grass"); at = m.n("Attribute", {"attribute_name": "tint"}); b = m.n("BsdfPrincipled", Roughness=0.5); m.put(b, "Base Color", (at, "Color")); tr = m.n("BsdfTranslucent", Color=(at, "Color")); o = hairs("grass", p, col, col, rng.uniform(0.0007, 0.0014, n) * (1 + 0.30 * d)); o.data.materials.clear(); o.data.materials.append(m.end(m.n("MixShader", Fac=0.35, i1=b, i2=tr)))
if opt("fill", 0.0): w = Vector(SHOTS[SHOT][0]); f = Vector(SHOTS[SHOT][1]); lamp("fill", w + (w - f).normalized() * 0.5 + Vector((0, 0.35, 0.75)), f, 0.75, opt("fill", 0.0), (1, 0.95, 0.88))      # a white card by the camera: the glint in her eyes
if opt("ground", 1): meadow()
# ---- camera and render
at, to, mm, stop, w, h = SHOTS[SHOT]; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); link(cam); sc.camera = cam; cam.location = at; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = mm; cam.data.clip_start = 0.01
focus = Vector(to) if SHOT in ("back", "nose") else ob["eyeR"].matrix_world.translation; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = stop; cam.data.dof.focus_distance = max(0.05, (focus - Vector(at)).dot((Vector(to) - Vector(at)).normalized()) - 0.008)
r = sc.render; r.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
for d in pr.devices: d.use = d.type == "METAL"
cy = sc.cycles; cy.device = "GPU"; cy.samples = opt("spp", 96); cy.use_adaptive_sampling = True; cy.adaptive_threshold = opt("noise", 0.02); cy.use_denoising = bool(opt("denoise", 1)); cy.max_bounces = 24; cy.transmission_bounces = 16; cy.glossy_bounces = 12; cy.diffuse_bounces = 4; cy.transparent_max_bounces = 16; cy.sample_clamp_indirect = 8
sc.cycles_curves.shape = "RIBBONS"; sc.cycles_curves.subdivisions = 2; z = opt("size", 1.0); r.resolution_x, r.resolution_y, r.resolution_percentage = int(w * z), int(h * z), 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = opt("look", "AgX - Medium High Contrast"); sc.view_settings.exposure = opt("ev", 0.0); sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = opt("wb", 6500.0); r.filepath = OUT; r.image_settings.file_format = "PNG"
if "crop" in OPT: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = map(float, OPT["crop"].split(","))     # from the bottom left, 0 to 1
if "save" in OPT: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OPT["save"], compress=True)
say("render"); bpy.ops.render.render(write_still=True); say("done", OUT)
