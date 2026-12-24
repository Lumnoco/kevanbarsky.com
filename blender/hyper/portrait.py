# Zoë's head, finished: skin, coat, wet eyes, nose, whiskers, window light, through the camera of IMG_5290 (KEV-563).
# Run: Blender -b -P blender/hyper/portrait.py -- IMG_5290.jpeg OUT.png [share=1 size=900 spp=64 ev=0 view=photo save=FILE.blend]
import math, os, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import head as H, match, coat
from head import smooth, unit
a = sys.argv[sys.argv.index("--") + 1:]; PHOTO, OUT = a[:2]; O = dict(x.split("=", 1) for x in a[2:]); opt = lambda k, d: type(d)(O.get(k, d)); T0 = time.time(); say = lambda *x: print("ZOE", f"{time.time() - T0:.0f}s", *x, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; link = sc.collection.objects.link; rng = np.random.default_rng(11)
class Mat:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def n(s, kind, props={}, inputs={}, **ins):
        x = s.t.nodes.new("ShaderNode" + kind); [setattr(x, k, v) for k, v in props.items()]; [s.put(x, k, v) for k, v in {**inputs, **ins}.items()]; return x
    def put(s, x, k, v):
        i = x.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else x.inputs[k]
        if isinstance(v, tuple) and hasattr(v[0], "outputs"): s.t.links.new(v[0].outputs[v[1]], i)
        elif hasattr(v, "outputs"): s.t.links.new(v.outputs[0], i)
        else: i.default_value = v
    def math(s, op, x, y, z=0.0): return s.n("Math", {"operation": op}, i0=x, i1=y, i2=z)
    def range(s, v, a, b, c=0.0, d=1.0): return s.n("MapRange", {"interpolation_type": "SMOOTHSTEP"}, {"From Min": a, "From Max": b, "To Min": c, "To Max": d}, Value=v)
    def end(s, shader): s.put(s.out, "Surface", shader); return s.m
def solid(name, p, q, mat, cols={}):
    me = bpy.data.meshes.new(name); me.from_pydata(p.tolist(), [], q.tolist()); me.polygons.foreach_set("use_smooth", [True] * len(q)); me.materials.append(mat); [me.attributes.new(k, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[v, np.ones(len(v))].astype(np.float32).ravel()) for k, v in cols.items()]; o = bpy.data.objects.new(name, me); link(o); return o
def hairs(name, pts, col, radius, mat):
    n, k = pts.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.attributes["position"].data.foreach_set("vector", pts.astype(np.float32).ravel()); r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", (radius[:, None] * np.interp(np.linspace(0, 1, k), [0, .15, .6, 1], [.75, 1, .85, .08])).astype(np.float32).ravel()); c.attributes.new("tint", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[col, np.ones(n)].astype(np.float32).ravel()); c.materials.append(mat); o = bpy.data.objects.new(name, c); link(o); return o
m = Mat("hair"); HAIR = m.end(m.n("BsdfHairPrincipled", {"parametrization": "COLOR"}, {"Radial Roughness": 0.45, "Random Roughness": 0.25}, Color=(m.n("Attribute", {"attribute_name": "tint"}), "Color"), Roughness=0.34, IOR=1.55, Offset=math.radians(2.5)))
m = Mat("skin"); SKIN = m.end(m.n("BsdfPrincipled", {}, {"Base Color": (m.n("Attribute", {"attribute_name": "tint"}), "Color"), "Roughness": 0.42, "Specular IOR Level": 0.4}))
m = Mat("leather"); co = m.n("TexCoord"); warp = m.n("TexNoise", Vector=(co, "Object"), Scale=300.0); wv = m.n("MixRGB", {"blend_type": "ADD"}, Fac=0.0011, Color1=(co, "Object"), Color2=(warp, "Color")); cell = m.n("TexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=wv, Scale=900.0); fine = m.n("TexNoise", Vector=(co, "Object"), Scale=3800.0, Detail=3.0); dome = m.range((cell, "Distance"), 0.0, 0.34); bump = m.n("Bump", Height=m.math("MULTIPLY_ADD", (fine, "Fac"), 0.16, dome), Strength=0.7, Distance=0.00020)
shut = m.range((m.n("AmbientOcclusion", Distance=0.006), "AO"), 0.25, 0.7); LEATHER = m.end(m.n("BsdfPrincipled", {}, {"Base Color": m.n("MixRGB", Fac=shut, Color1=(0.001, 0.0008, 0.0008, 1), Color2=m.n("MixRGB", Fac=dome, Color1=(0.0035, 0.0032, 0.0034, 1), Color2=(0.0105, 0.0095, 0.0097, 1))), "Coat Weight": m.math("MULTIPLY", shut, 0.12), "Coat Roughness": 0.25, "Specular IOR Level": m.math("MULTIPLY", shut, 0.32)}, Roughness=0.45, Normal=bump))

photo = coat.Photo(bpy, PHOTO); step = 0.0008
def body():
    p, q = H.mesh(lambda *g: H.head(*g, lids=False), (-0.30, 0, -0.42), (-0.03, 0.12, 0.075), 0.003); p2, q2 = H.mesh(H.head, (-0.036, 0, -0.10), (0.112, 0.075, 0.066), step); return np.concatenate([p, p2]), np.concatenate([q, q2 + len(p)])
P, Q = body(); F = np.concatenate([Q[:, :3], Q[:, [0, 2, 3]]]); ears = {s: H.ear(s) for s in (1, -1)}; say("skin", len(P))
C = coat.grow(P, F, ears, photo, opt("share", 1.0), say=say); np.savez(OUT.replace(".png", ".npz"), col=C["col"], root=C["root"]) if opt("keep", 0) else None
LUM = np.array([.3, .59, .11]); col = C["col"]; l = (col @ LUM)[:, None]; 
def around(v, k): s = np.zeros((len(v), v.shape[1])); np.add.at(s, k, v); return (s / np.maximum(np.bincount(k, minlength=len(v)), 1)[:, None])[k]
soft = around(col, C["lock"]); col = np.clip(soft + (col - soft) * np.where(C["ear"] > 0.4, 0.45, opt("crisp", 1.25))[:, None], 0.004, 1); n_ = len(col); wl = rng.normal(0, 1, n_)[C["wisp"]]; col = col * np.exp((0.20 + 0.35 * C["ear"]) * wl)[:, None]; col = col * (1 - 0.74 * C["ear"] * (np.ptp(col, axis=1) < 0.15))[:, None]; l = (col @ LUM)[:, None]; col = l + (col - l) * opt("sat", 0.98); tan = smooth(0.40, 0.75, (col[:, 0] - col[:, 2]) / np.maximum(l[:, 0], 0.05))[:, None]; col = np.clip(np.clip(col, 0, 1) * np.maximum(l, 0.01) ** (opt("gamma", 1.28) - 1) * (1 + tan * (np.array([1.03, 0.92, 0.98]) - 1)) * opt("gain", 1.12) * np.clip(rng.normal(1, 0.20, (len(col), 1)), 0.45, 1.6), 0.006, 0.86); L = C["length"]
hairs("coat", C["pts"], col, 0.5e-6 * np.interp(L, [0.004, 0.015, 0.05], [58, 74, 88]) * rng.uniform(0.75, 1.2, len(L)) * opt("thick", 1.7), HAIR)
# skin under it: a darker version of the hair above; black at her lids and lips
pick = rng.permutation(len(L))[:40000]; T = coat.tree(C["root"][pick]); sk = col[pick][coat.near(T, P)] * 0.62; dark = np.zeros(len(P))
for s in (1, -1): dark = np.maximum(dark, smooth(0.0180, 0.0158, np.linalg.norm(P - H.EYE * (1, s, 1), axis=1)))
dark = np.maximum(dark, smooth(0.0060, 0.0030, np.abs(P[:, 2] - H.lipline(P[:, 0]))) * (P[:, 0] > 0.015)); dark = np.maximum(dark, (P[:, 2] < H.lipline(P[:, 0])) * (P[:, 2] > H.lipline(P[:, 0]) - 0.0095) * smooth(0.060, 0.066, P[:, 0]) * smooth(0.021, 0.017, np.abs(P[:, 1]))); dark = np.maximum(dark, (((P - H.NOSE) / (0.014, 0.0172, 0.0145)) ** 2).sum(1) < 1); sk = sk * (1 - dark[:, None]) + np.array([0.012, 0.0095, 0.009]) * dark[:, None]
solid("skin", P, Q, SKIN, {"tint": sk}); solid("nose", *H.mesh(H.nose, (0.078, 0, -0.045), (0.115, 0.024, 0.0), 0.00028), LEATHER)
for s, (g, _) in ears.items(): n, k = g.shape[:2]; solid("ear", g.reshape(-1, 3), np.array([(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(n - 1) for j in range(k - 1)]), SKIN, {"tint": np.tile([0.03, 0.026, 0.026], (n * k, 1))})
say("skin coloured")

# ---- eyes: iris sunk behind a clear wet cornea
CAM = match.camera()[0]
def lathe(name, prof, mat, M, flip):
    pr = np.array(prof); seg = 128; g = np.linspace(0, 2 * np.pi, seg, endpoint=False); v = np.stack([pr[:, None, 0] * np.cos(g), pr[:, None, 0] * np.sin(g), np.repeat(pr[:, 1:2], seg, 1)], -1).reshape(-1, 3); f = np.array([(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(pr) - 1) for j in range(seg)]); o = solid(name, v, f[:, ::-1] if flip else f, mat); o.matrix_world = M
R, I = H.BALL, opt("iris", 0.0086); lim = math.sqrt(R * R - I * I)
m = Mat("iris"); co = m.n("TexCoord"); s = m.n("SeparateXYZ", Vector=(co, "Object")); r = m.n("VectorMath", {"operation": "LENGTH"}, i0=m.n("CombineXYZ", X=(s, "X"), Y=(s, "Y"))); r = m.math("DIVIDE", (r, "Value"), I); ang = m.math("ARCTAN2", (s, "Y"), (s, "X")); ring = m.n("CombineXYZ", X=m.math("COSINE", ang, 0), Y=m.math("SINE", ang, 0), Z=m.math("MULTIPLY", r, 0.22)); fib = m.n("TexNoise", Vector=ring, Scale=22.0, Detail=6.0, Roughness=0.65)
wob = m.math("MULTIPLY_ADD", (fib, "Fac"), 0.10, m.math("ADD", r, -0.05)); rp = m.n("ValToRGB", Fac=wob); e = rp.color_ramp.elements; st = [(0, (0, 0, 0)), (0.44, (0.003, 0.004, 0.006)), (0.48, (0.055, 0.018, 0.008)), (0.70, (0.17, 0.056, 0.021)), (0.86, (0.12, 0.036, 0.014)), (0.95, (0.03, 0.011, 0.006)), (1.0, (0.012, 0.008, 0.007))]
while len(e) < len(st): e.new(0.5)
for q, (x, c) in zip(e, st): q.position = x; q.color = (*c, 1)
f = m.range((fib, "Fac"), 0.25, 0.75, 0.32, 1.15); c = m.n("MixRGB", {"blend_type": "MULTIPLY"}, Fac=1.0, Color1=rp, Color2=f); c = m.n("MixRGB", Fac=m.range(r, 1.0, 1.12), Color1=c, Color2=(0.045, 0.026, 0.022, 1)); IRIS = m.end(m.n("BsdfPrincipled", {}, {"Base Color": c, "Specular IOR Level": 0.0}, Roughness=0.5))
m = Mat("cornea"); lp = m.n("LightPath"); CORNEA = m.end(m.n("MixShader", Fac=m.math("MAXIMUM", (lp, "Is Shadow Ray"), (lp, "Is Diffuse Ray")), i1=m.n("BsdfGlass", Roughness=0.0, IOR=1.376), i2=m.n("BsdfTransparent")))
for s in (1, -1):
    at = H.EYE * (1, s, 1); way = Vector(unit(unit(CAM - at) + np.array([0, 0.03 * s, 0.03]))); M = Matrix.Translation(at) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4(); t = np.linspace(0, 1, 60)
    lathe("ball", [(1e-6, lim - 0.0020)] + [(I * x, lim - 0.0020 + 0.0014 * x ** 3) for x in t[1:]] + [(R * 0.985 * math.sin(x), R * 0.985 * math.cos(x)) for x in np.linspace(math.asin(I / R) + 0.02, 2.4, 40)], IRIS, M, True); lathe("cornea", [(R * math.sin(x), R * math.cos(x) + 0.0011 * float(smooth(1.15 * I, 0.5 * I, R * math.sin(x)))) for x in np.linspace(1e-4, 2.4, 160)], CORNEA, M, False)

# ---- whiskers, brow bristles, lashes
def stiff():
    ts = np.linspace(0, 1, 14)[:, None]; paths, cols, rad = [], [], []; pale, black = (0.75, 0.72, 0.66), (0.012, 0.010, 0.010); G = coat.down()
    def one(p, d, L, um, c, sag=0.25): p = np.array(p, float)[None]; [p.__iadd__(-coat.lean(p) * coat.sdf(p)[:, None]) for _ in range(4)]; q = p[0] + L * (unit(np.array(d, float)) * ts + (G * sag + rng.normal(size=3) * 0.12) * ts ** 2); paths.append(q); cols.append(c); rad.append(um)
    for s in (1, -1):
        for row in range(3):
            for x in np.linspace(0.054, 0.088, 5): one((x + rng.normal(0, 0.0015), 0.026 * s, -0.024 - 0.0070 * row + rng.normal(0, 0.0012) + rng.normal(0, 0.001)), (-0.35 + rng.normal(0, 0.22), s, 0.05 - 0.22 * row + rng.normal(0, 0.15)), rng.uniform(0.018, 0.052) * np.interp(x, [0.052, 0.088], [1.1, 0.6]), 115, pale if rng.random() < 0.75 else black)
        for i in range(6): one((0.002 + rng.normal(0, 0.003), (0.024 + 0.0022 * i) * s, 0.022), (0.7, 0.4 * s, 0.9), rng.uniform(0.018, 0.034), 110, black)
        for i in range(9): one((0.078 + rng.normal(0, 0.008), rng.uniform(0.002, 0.016) * s, -0.063), (0.3, 0.4 * s, -1), rng.uniform(0.008, 0.022), 95, pale)
        E, Mi = H.EYE * (1, s, 1), np.array([1, s, 1])
        for t in np.linspace(0.10, 0.92, 70):
            th = math.pi * t; aa, bb = H.WIDE * math.cos(th), H.HIGH * (1 - abs(math.cos(th)) ** 2.3); oo = math.sqrt(max((R + 0.0023) ** 2 - aa * aa - bb * bb, 0)); p = E + (aa * H.AA + bb * H.BB + oo * H.LOOK) * Mi; d = (H.LOOK * 0.8 + H.BB * 0.55 + H.AA * aa * 25) * Mi; LL = rng.uniform(0.003, 0.0060); paths.append(p + LL * (unit(d) * ts + H.BB * Mi * 0.25 * ts ** 2)); cols.append(black); rad.append(62)
    hairs("stiff", np.array(paths), np.array(cols), np.array(rad) * 0.5e-6, HAIR)
stiff()

# ---- the room: big soft window above and in front, warm floor far below
G = Vector(coat.down()); cam, W, Ht = match.blender_camera(bpy, sc, opt("view", "photo"))
def lamp(name, at, size, watts, c): l = bpy.data.lights.new(name, "AREA"); l.shape = "DISK"; l.size = size; l.energy = watts; l.color = c; o = bpy.data.objects.new(name, l); link(o); o.location = at; o.rotation_euler = (Vector((0, 0, -0.03)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
Rm = match.camera()[1]; right, dn, fw = (Vector(v) for v in Rm); up = -G; lamp("window", up * 1.0 - fw * 1.0 + right * opt("side", 0.35), 0.9, opt("key", 40.0), (1, 0.945, 0.86)); lamp("fill", -fw * 1.3 + dn * 0.25 + right * 0.2, 0.9, opt("fill", 11.0), (1, 0.97, 0.93)); lamp("small", Vector(CAM) + up * 0.42 - right * 0.10, 0.10, opt("glint", 1.2), (1, 1, 1))
bpy.data.objects["fill"].visible_transmission = bpy.data.objects["fill"].visible_glossy = False
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (1.0, 0.975, 0.93, 1); bg.inputs[1].default_value = opt("sky", 0.38)
m = Mat("floor"); co = m.n("TexCoord"); mp = m.n("Mapping", Vector=(co, "Object")); mp.inputs["Scale"].default_value = (5.0, 22.0, 1); n1 = m.n("TexNoise", Vector=mp, Scale=2.2, Detail=8.0, Roughness=0.7); fl = m.n("MixRGB", Fac=m.range((n1, "Fac"), 0.35, 0.68), Color1=(0.20, 0.155, 0.110, 1), Color2=(0.40, 0.335, 0.26, 1))
bpy.ops.mesh.primitive_plane_add(size=8); o = bpy.context.object; o.data.materials.append(m.end(m.n("BsdfPrincipled", {}, {"Base Color": fl}, Roughness=0.6))); xa = (right - G * right.dot(G)).normalized(); M = Matrix((xa, (-G).cross(xa), -G)).transposed().to_4x4(); M.translation = G * 0.52; o.matrix_world = M
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = opt("fstop", 14.0); cam.data.dof.focus_distance = float((np.array([0.02, 0, 0]) - CAM) @ Rm[2]); cam.data.dof.aperture_fstop *= cam.data.lens / 48
r = sc.render; r.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
for d in pr.devices: d.use = d.type == "METAL"
cy = sc.cycles; cy.device = "GPU"; cy.samples = opt("spp", 48); cy.adaptive_threshold = opt("noise", 0.03); cy.use_denoising = True; cy.max_bounces = 20; cy.transmission_bounces = 12; cy.glossy_bounces = 10; cy.sample_clamp_indirect = 8; sc.cycles_curves.shape = "RIBBONS"; sc.cycles_curves.subdivisions = 2
z = opt("size", 900); r.resolution_x, r.resolution_y = z, int(z * Ht / W); sc.view_settings.view_transform = opt("tone", "Standard"); sc.view_settings.exposure = opt("ev", 0.35); r.filepath = OUT; r.image_settings.file_format = "PNG"
if "crop" in O: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = map(float, O["crop"].split(","))
if "save" in O: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(O["save"]), compress=True)
say("render"); bpy.ops.render.render(write_still=True)
if opt("view", "photo") == "photo" and "crop" not in O: match.beside(bpy, PHOTO, OUT, OUT.replace(".png", "-vs.jpg"))
say("done")
