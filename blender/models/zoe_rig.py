# Zoë's joints (KEV-562). Takes the approved Meshy model, turns it to the game's axes and size, and works out which
# joints carry each point. Run: Blender -b -P blender/models/zoe_rig.py -- IN.glb blender/master/zoe-rigged.glb
# then node scripts/slim-zoe.mjs, which makes the small files the site loads.
# The input and the full build stay off the public repo; the small files are in it, all rights reserved (CONTENT-LICENSE.md). Game units: nose +x, up +y, her right side +z, paws on y = 0. The joints carry
# the names zoe-rig.ts uses, so the approved walk and run drive her unchanged.
#
# Her fur is solid, so points can't simply follow the nearest joint: a lock hanging by a leg would tear. Instead a
# smooth body is wrapped round her (VOXEL), the joints are worked out on that, and every lock moves with the body
# under it.
import json, os, struct, sys, tempfile
import bmesh, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zoe_eyes, zoe_fur, zoe_mouth

SRC, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
SCALE, YAW, FLOOR = 0.66, 0.039, 0.5768                     # she stands a little crooked in the file; YAW straightens her
VOXEL, SOFTEN, COMB, BIG = 0.014, 6, 60, 10                      # BIG: the heat method fails on small shapes
A = lambda *v: np.array(v, float)

# ---- joints, in the file's own size (multiplied by SCALE below)
J = {"body": A(0, 0, 0), "spine": A(-0.10, 0.72, 0), "chest": A(0.16, 0.72, 0), "neck": A(0.42, 0.78, 0), "head": A(0.62, 0.98, 0),
     **{n: A(x, y, 0) for n, x, y in (("tail", -0.46, 0.76), ("tail2", -0.56, 0.785), ("tail3", -0.65, 0.835), ("tail4", -0.72, 0.91), ("tail5", -0.775, 0.99), ("tail6", -0.815, 1.06))}}
PARENT = {"body": None, "spine": "body", "chest": "spine", "neck": "chest", "head": "neck", "earL": "head", "earR": "head", "tail": "body", **{f"tail{i}": f"tail{i - 1}".replace("tail1", "tail") for i in range(2, 7)}}
END = {"body": A(-0.46, 0.72, 0), "spine": J["chest"], "chest": J["neck"], "neck": J["head"], "head": A(0.90, 0.92, 0), "tail": J["tail2"], **{f"tail{i}": J[f"tail{i + 1}"] for i in range(2, 6)}, "tail6": A(-0.85, 1.13, 0)}
START = {"body": J["spine"]}                                # the body's own joint is on the floor; it carries her hips
for s, z, back in (("L", -1, -0.02), ("R", 1, 0)):
    J["ear" + s] = A(0.66, 1.09, 0.10 * z); END["ear" + s] = A(0.68, 1.01, 0.18 * z)
    knee, hock, paw = (0.155, 0.155, 0.182) if s == "R" else (-0.125, -0.108, -0.130)
    J.update({f"front{s}Blade": A(0.36, 0.76, 0.09 * z), f"front{s}": A(0.46, 0.58, 0.128 * z), f"front{s}2": A(0.375, 0.41, 0.128 * z), f"front{s}3": A(0.42 + back, 0.15, 0.128 * z), f"front{s}Pad": A(0.475 + back, 0.045, 0.128 * z),
              f"hind{s}": A(-0.35, 0.66, 0.01 + 0.095 * z), f"hind{s}2": A(-0.20, 0.42, knee), f"hind{s}3": A(-0.385 + back / 2, 0.20, hock), f"hind{s}Pad": A(-0.330 + back, 0.045, paw)})
    for l, up in (("front", f"front{s}Blade"), ("hind", "body")):
        k = f"{l}{s}"
        PARENT.update({k: up, k + "2": k, k + "3": k + "2", k + "Pad": k + "3"})
        END.update({k: J[k + "2"], k + "2": J[k + "3"], k + "3": J[k + "Pad"], k + "Pad": J[k + "Pad"] + A(0.05, -0.02, 0)})
    PARENT[f"front{s}Blade"] = "chest"; END[f"front{s}Blade"] = J[f"front{s}"]
NAMES = []                                                  # parents first
while len(NAMES) < len(PARENT): NAMES += [n for n, p in PARENT.items() if n not in NAMES and (p is None or p in NAMES)]

# ---- read the file as it is, so its picture and surface stay exactly as approved
raw = open(SRC, "rb").read(); size = struct.unpack_from("<I", raw, 12)[0]
doc = json.loads(raw[20:20 + size]); source = raw[28 + size:]; blob = bytearray(source)
prim = doc["meshes"][0]["primitives"][0]
def read(i, kind, width):
    a = doc["accessors"][i]; v = doc["bufferViews"][a["bufferView"]]; assert v.get("byteStride", 0) in (0, np.dtype(kind).itemsize * width)
    return np.frombuffer(source, kind, a["count"] * width, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, width)
P0 = read(prim["attributes"]["POSITION"], "<f4", 3); N0 = read(prim["attributes"]["NORMAL"], "<f4", 3)
F = read(prim["indices"], {5125: "<u4", 5123: "<u2"}[doc["accessors"][prim["indices"]]["componentType"]], 1).reshape(-1, 3).astype(int)
c, s = np.cos(YAW), np.sin(YAW)
def turn(v): x, y, z = v[:, 2], v[:, 1], -v[:, 0]; return np.stack([x * c - z * s, y, x * s + z * c], 1)
P, N = turn(P0) + A(0, FLOOR, 0), turn(N0)
print("SIZE", P.min(0).round(3), P.max(0).round(3), "points", len(P), "triangles", len(F))

# ---- the smooth body, and how strongly each joint holds it (Blender's heat method)
bpy.ops.wm.read_factory_settings(use_empty=True); link = bpy.context.scene.collection.objects.link
m = bpy.data.meshes.new("skin"); m.from_pydata(P.tolist(), [], F.tolist()); o = bpy.data.objects.new("skin", m); link(o)
mod = o.modifiers.new("wrap", "REMESH"); mod.mode = "VOXEL"; mod.voxel_size = VOXEL
wrap = bpy.data.objects.new("wrap", bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))); link(wrap)
bm = bmesh.new(); bm.from_mesh(wrap.data); left, shells = set(bm.verts), []
while left:                                                 # drop loose bits and hollows inside her; keep her outside
    todo = [left.pop()]; shell = list(todo)
    while todo: near = {e.other_vert(v) for v in todo for e in v.link_edges} & left; left -= near; todo = list(near); shell += todo
    shells.append(shell)
shells.sort(key=len); print("SHELLS", [len(x) for x in shells[::-1]][:8])
bmesh.ops.delete(bm, geom=[v for x in shells[:-1] for v in x], context="VERTS")
for v in bm.verts: v.co *= BIG
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(wrap.data); bm.free()
arm = bpy.data.objects.new("arm", bpy.data.armatures.new("arm")); link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
for n in NAMES: b = arm.data.edit_bones.new(n); b.head, b.tail = START.get(n, J[n]) * BIG, END[n] * BIG
bpy.ops.object.mode_set(mode="OBJECT"); wrap.select_set(True); arm.select_set(True); bpy.ops.object.parent_set(type="ARMATURE_AUTO")
w = np.zeros((len(wrap.data.vertices), len(NAMES))); col = {g.index: NAMES.index(g.name) for g in wrap.vertex_groups}
for v in wrap.data.vertices:
    for g in v.groups: w[v.index, col[g.group]] = g.weight
print("HELD BY NOTHING", int((w.sum(1) < 1e-4).sum()), "of", len(w))
E = np.array([e.vertices[:] for e in wrap.data.edges]); deg = np.bincount(E.ravel(), minlength=len(w))[:, None]
for _ in range(SOFTEN):
    t = zoe_fur.around(w, E); w = 0.5 * w + 0.5 * t / np.maximum(deg, 1)

# ---- every point follows the nearest place on the smooth body
Q = np.array([v.co[:] for v in wrap.data.vertices]) / BIG; polys = []
for f in wrap.data.polygons: v = f.vertices[:]; polys += [(v[0], v[i], v[i + 1]) for i in range(1, len(v) - 1)]
tree, polys = BVHTree.FromPolygons(Q.tolist(), polys), np.array(polys)
hits = [tree.find_nearest(Vector(p)) for p in P]; H = np.array([h[0][:] for h in hits]); T = polys[[h[2] for h in hits]]
print("FARTHEST FROM THE SMOOTH BODY", round(max(h[3] for h in hits), 4))
a, b, d = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]; area = lambda u, v: np.linalg.norm(np.cross(u, v), axis=1)
bary = np.stack([area(b - H, d - H), area(a - H, d - H), area(a - H, b - H)], 1) + 1e-12; bary /= bary.sum(1, keepdims=True)
W = (w[T] * bary[..., None]).sum(1)
# Neighbours in the fur share their joints, or the fringe frays when she stretches. Points split for the picture count as one.
_, one = np.unique(np.round(P * 20000).astype(int), axis=0, return_inverse=True); one = one.ravel(); K = one.max() + 1
X = zoe_fur.summed(K, one, W); X /= np.bincount(one)[:, None]
fe = one[F]; fe = np.unique(np.sort(np.concatenate([fe[:, :2], fe[:, 1:], fe[:, ::2]]), axis=1), axis=0); deg = np.bincount(fe.ravel(), minlength=K)[:, None]
for _ in range(COMB):
    t = zoe_fur.around(X, fe); X = 0.4 * X + 0.6 * t / np.maximum(deg, 1)
W = X[one]
# ---- her solid clumps come off and soft hair is rooted instead (zoe_fur.py)
image = doc["images"][doc["textures"][doc["materials"][prim["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]; v = doc["bufferViews"][image["bufferView"]]
packet = source[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]; packet = packet[packet.index(b"<x:xmpmeta"):packet.index(b"</x:xmpmeta>") + 12].decode()
assert "AIGenerated" in packet; doc["asset"]["extras"] = {"xmp": packet}    # Meshy's label saying AI made this; its terms say it must stay
doc["asset"]["copyright"] = "(c) 2026 Kevan Barsky, all rights reserved"
pic = bpy.data.images.new("coat", 1, 1); pic.pack(data=source[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]], data_len=v["byteLength"]); pic.source = "FILE"
wide, high = pic.size; px = np.empty(wide * high * 4, np.float32); pic.pixels.foreach_get(px); px = px.reshape(high, wide, 4)[::-1, :, :3].copy(); uv = read(prim["attributes"]["TEXCOORD_0"], "<f4", 2) % 1
zoe_fur.marks(P, F, uv, px); image_out = px.copy()
seen = px[(uv[:, 1] * high).astype(int).clip(0, high - 1), (uv[:, 0] * wide).astype(int).clip(0, wide - 1)]; print("PICTURE", wide, high, seen.mean(0).round(2))
def held(p):
    h = [tree.find_nearest(Vector(q)) for q in p]; H = np.array([x[0][:] for x in h]); T = polys[[x[2] for x in h]]; a, b, d = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]
    k = np.stack([area(b - H, d - H), area(a - H, d - H), area(a - H, b - H)], 1) + 1e-12; return (w[T] * (k / k.sum(1, keepdims=True))[..., None]).sum(1)
# ---- the painted eyes make way for real ones with lids (zoe_eyes.py); all of it rides on her head
stay, LIDS, LIDN, LIDUV, LIDF, LIDPIC, BALLS = zoe_eyes.make(P, N, F, uv, px)
for c, _, _ in BALLS.values():                              # her neck may not pull the skin off the lids
    k = 1 - zoe_eyes.smooth(0.055, 0.105, np.linalg.norm(P - c, axis=1))[:, None]; W = W * (1 - k) + np.eye(len(NAMES))[NAMES.index("head")] * k
whole = zoe_fur.Surface(P, F)
def exact(p):
    H, T, k = whole.near(p); u = zoe_fur.take(uv, T, k); split = np.ptp(uv[T], axis=1).max(1) > 0.3; u[split] = uv[T[split, 0]]    # a triangle over the picture's edge
    return H, px[(u[:, 1] * high).astype(int).clip(0, high - 1), (u[:, 0] * wide).astype(int).clip(0, wide - 1)]
P, N, W, PAINT = zoe_fur.grow(P, N, F, W, NAMES, J, held, seen, exact, SCALE, OUT.replace("-rigged.glb", "-coat.bin"), zoe_mouth.give)
# ---- her lips are cut apart and there's a real mouth behind them (zoe_mouth.py); the jaw is one more joint
P, N, F, W, PAINT, UV, MOUTH, MOUTHN, MOUTHF, MOUTHC, JAW = zoe_mouth.make(P, N, F[stay], W, PAINT, read(prim["attributes"]["TEXCOORD_0"], "<f4", 2).astype(float))
NAMES.append("jaw"); PARENT["jaw"] = "head"; J["jaw"] = zoe_mouth.HINGE
top = np.argsort(-W, 1)[:, :4]; tw = np.take_along_axis(W, top, 1); tw /= tw.sum(1, keepdims=True)
q = np.round(tw * 255).astype(int); q[:, 0] += 255 - q.sum(1)

# ---- write
def add(data, kind, comp, target=34962, **more):
    while len(blob) % 4: blob.append(0)
    doc["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": data.nbytes, **({"target": target} if target else {})}); blob.extend(data.tobytes())
    doc["accessors"].append({"bufferView": len(doc["bufferViews"]) - 1, "componentType": comp, "count": len(data), "type": kind, **more}); return len(doc["accessors"]) - 1
G = (P * SCALE).astype("<f4"); at = {n: J[n] * SCALE for n in NAMES}
prim["attributes"].update(POSITION=add(G, "VEC3", 5126, min=G.min(0).tolist(), max=G.max(0).tolist()), NORMAL=add(N.astype("<f4"), "VEC3", 5126), JOINTS_0=add(top.astype("u1"), "VEC4", 5121), WEIGHTS_0=add(q.astype("u1"), "VEC4", 5121, normalized=True), _PAINT=add(np.round(PAINT * 255).astype("u1"), "VEC4", 5121, normalized=True), TEXCOORD_0=add(UV.astype("<f4"), "VEC2", 5126))
prim["attributes"].pop("TANGENT", None)
prim["indices"] = add(F.astype("<u4").ravel(), "SCALAR", 5125, 34963)
lid = [((v - J["head"]) * SCALE).astype("<f4") for v in LIDS]; ends = lambda v: dict(min=v.min(0).tolist(), max=v.max(0).tolist())
whole_pic = bpy.data.images.new("marked", wide, high); whole_pic.pixels.foreach_set(np.concatenate([image_out, np.ones((high, wide, 1), np.float32)], 2)[::-1].astype(np.float32).ravel())
with tempfile.TemporaryDirectory() as d: whole_pic.filepath_raw = d + "/coat.png"; whole_pic.file_format = "PNG"; whole_pic.save(); png = np.frombuffer(open(d + "/coat.png", "rb").read(), "u1")
while len(blob) % 4: blob.append(0)
doc["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(png)}); blob.extend(png.tobytes()); image.clear(); image.update(bufferView=len(doc["bufferViews"]) - 1, mimeType="image/png")    # her picture with its new marks
pic = bpy.data.images.new("lids", LIDPIC.shape[1], LIDPIC.shape[0], alpha=True); pic.alpha_mode = "CHANNEL_PACKED"; pic.pixels.foreach_set(LIDPIC[::-1].astype(np.float32).ravel())
with tempfile.TemporaryDirectory() as d: pic.filepath_raw = d + "/lids.png"; pic.file_format = "PNG"; pic.save(); png = np.frombuffer(open(d + "/lids.png", "rb").read(), "u1")
while len(blob) % 4: blob.append(0)
doc["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(png)}); blob.extend(png.tobytes())
doc["images"].append({"bufferView": len(doc["bufferViews"]) - 1, "mimeType": "image/png"}); doc["textures"].append({"source": len(doc["images"]) - 1}); doc["materials"].append({"name": "lids", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.8, "baseColorTexture": {"index": len(doc["textures"]) - 1}}})
doc["meshes"].append({"name": "lids", "extras": {"targetNames": ["half", "shut"]}, "primitives": [{"material": len(doc["materials"]) - 1, "indices": add(LIDF.astype("<u2").ravel(), "SCALAR", 5123, 34963),
    "attributes": {"POSITION": add(lid[0], "VEC3", 5126, **ends(lid[0])), "NORMAL": add(LIDN[0].astype("<f4"), "VEC3", 5126), "TEXCOORD_0": add(LIDUV[:, :2].astype("<f4"), "VEC2", 5126), "_SHUT": add(LIDUV[:, 2:].astype("<f4"), "VEC2", 5126)},
    "targets": [{"POSITION": add(lid[k] - lid[0], "VEC3", 5126, **ends(lid[k] - lid[0])), "NORMAL": add((LIDN[k] - LIDN[0]).astype("<f4"), "VEC3", 5126)} for k in (1, 2)]}]})
doc["materials"].append({"name": "mouth", "doubleSided": True, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.5}})
inside = (MOUTH * SCALE).astype("<f4"); hold = np.zeros((len(JAW), 4)); hold[:, 1] = np.round(JAW * 255); hold[:, 0] = 255 - hold[:, 1]
doc["meshes"].append({"name": "mouth", "primitives": [{"material": len(doc["materials"]) - 1, "indices": add(MOUTHF.astype("<u2").ravel(), "SCALAR", 5123, 34963),
    "attributes": {"POSITION": add(inside, "VEC3", 5126, **ends(inside)), "NORMAL": add(MOUTHN.astype("<f4"), "VEC3", 5126), "COLOR_0": add(np.c_[MOUTHC, np.ones(len(MOUTHC))].astype("<f4"), "VEC4", 5126),
        "JOINTS_0": add(np.tile(np.array([NAMES.index("head"), NAMES.index("jaw"), 0, 0], "u1"), (len(JAW), 1)), "VEC4", 5121), "WEIGHTS_0": add(hold.astype("u1"), "VEC4", 5121, normalized=True)}}]})
inv = np.tile(np.eye(4), (len(NAMES), 1, 1)); inv[:, 3, :3] = [-at[n] for n in NAMES]
nodes = [{"name": n, "translation": (at[n] - (at[PARENT[n]] if PARENT[n] else 0)).tolist()} for n in NAMES]
for i, n in enumerate(NAMES):
    kids = [k for k, x in enumerate(NAMES) if PARENT[x] == n]
    if kids: nodes[i]["children"] = kids
own = [{"name": "lids", "mesh": len(doc["meshes"]) - 2}] + [{"name": "eye" + k, "translation": ((c - J["head"]) * SCALE).tolist(), "extras": {"radius": r * SCALE, "gaze": g.tolist()}} for k, (c, g, r) in BALLS.items()]
nodes[NAMES.index("head")].setdefault("children", []).extend(range(len(nodes) + 1, len(nodes) + 1 + len(own)))
doc["nodes"] = nodes + [{"name": "zoe", "mesh": 0, "skin": 0}] + own + [{"name": "mouth", "mesh": len(doc["meshes"]) - 1, "skin": 0}]; doc["scenes"] = [{"nodes": [0, len(nodes), len(doc["nodes"]) - 1]}]; doc["scene"] = 0
doc["skins"] = [{"joints": list(range(len(NAMES))), "inverseBindMatrices": add(inv.reshape(-1, 16).astype("<f4"), "MAT4", 5126, None)}]
while len(blob) % 4: blob.append(0)
doc["buffers"][0]["byteLength"] = len(blob); js = json.dumps(doc, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
open(OUT, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(blob)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
print("DONE", OUT, round((28 + len(js) + len(blob)) / 1e6, 1), "MB; joints", len(NAMES))
