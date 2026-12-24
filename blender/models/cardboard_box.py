"""Upside-down shipping box with Zoë hiding under it (KEV-573): a nod to the stealth games where a cardboard box is a disguise. Units mm.
520 long, 380 deep, 330 tall, open underneath. The long side faces -Y; the end with the hand hole, where she looks out, faces +X.
Everything printed on it is ours: no names, logos, or artwork from any game.
Moving parts: `carton`, on it `face` and on that `lids`, `lids-shut`, `eye-left`, and `eye-right`; `leg-0` to `leg-3` (front near, front far, back near, back far); and `bang`, the red "!"."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
L, D, H, T = 520.0, 380.0, 330.0, 6.0
X, Y = L / 2, D / 2
CARD = mat("kraft", "b98c5a", rough=0.9); CREASE = mat("crease", "8a6238", rough=0.95); INK = mat("ink", "33271c", rough=0.85); TAPE = mat("packtape", "a8763c", rough=0.28)
DARK = mat("dark", "0b0a09", rough=1.0)
SKIN, EYE = mat("zoefur", "ffffff", rough=0.95), mat("zoeeye", "ffffff", rough=0.22)
for m in (SKIN, EYE):                                          # their colours are on their points
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); c = nt.nodes.new("ShaderNodeVertexColor"); c.layer_name = "Color"; nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
RED = mat("bang", "d3281c", rough=0.45, glow=0.35)

def take(n0): return PARTS[n0:]

# ---- the carton: thin walls, a hole in each end big enough for a dog's nose, a taped seam on top. Black inside, as it is dark in there
HOLE, HZ = rrect(176, 134, 46, 10), 209.0
shell = box(-X, X, -Y, Y, 0, H, CARD, 3.0, 3)
cut(shell, box(-X + T, X - T, -Y + T, Y - T, -20, H - T, CARD, 0), prism("+x", (X - 30, 0, HZ), HOLE, 60, CARD, 0), prism("-x", (-X + 30, 0, HZ), HOLE, 60, CARD, 0))
shell.data.materials.append(DARK)
for q in shell.data.polygons:
    if abs(q.center.x) < X - T + 0.1 and abs(q.center.y) < Y - T + 0.1 and 1 < q.center.z < H - T + 0.1: q.material_index = len(shell.data.materials) - 1
box(-X + 4, X - 4, -0.8, 0.8, H - 1, H + 0.25, CREASE, 0)      # where the two flaps meet
box(-X - 0.5, X + 0.5, -27, 27, H - 1, H + 0.7, TAPE, 0.3, 1)
for s in (-1, 1): box(min(s * (X - 1), s * (X + 0.7)), max(s * (X - 1), s * (X + 0.7)), -27, 27, H - 32, H + 0.6, TAPE, 0.3, 1)

def arrows(axis, c, k):                                        # two arrows over a line: this way up
    f = frame(axis, c)
    for u in (-0.27, 0.27): prism(axis, f(u * k, 0, 0), [(-0.07 * k, -0.34 * k), (0.07 * k, -0.34 * k), (0.07 * k, 0.1 * k), (0.2 * k, 0.1 * k), (0, 0.46 * k), (-0.2 * k, 0.1 * k), (-0.07 * k, 0.1 * k)], 0.35, INK, 0)
    prism(axis, c, [(-0.5 * k, -0.5 * k), (0.5 * k, -0.5 * k), (0.5 * k, -0.42 * k), (-0.5 * k, -0.42 * k)], 0.35, INK, 0)
for ax, s in (("-y", -1), ("+y", 1)):
    y = s * (Y + 0.4); a = -s                                  # a: which way the words run
    label("TOSSBOX", 118, INK, ax, (0, y, 196), font=BOLD, bold=0.8)
    label("CONTENTS: NOT A DOG", 35, INK, ax, (a * -212, y, 78), align="LEFT", font=BOLD)
    arrows(ax, (a * 184, y - s * 0.3, 80), 62)
for ax, s in (("+x", 1), ("-x", -1)): label("DO NOT LOOK", 36, INK, ax, (s * (X + 0.4), 0, 98), font=BOLD); label("INSIDE", 36, INK, ax, (s * (X + 0.4), 0, 60), font=BOLD)
carton = take(0); n0 = len(PARTS)

# ---- Zoë herself (Kevan: use the real model): her face, eyelids, and lower legs, cut out of the approved build that zoe_rig.py makes
import numpy as np
SEEN = np.array((0.64, -0.76, 0.1))                            # where the page looks from
SIZE = 740.0                                                   # mm per game unit: 0.8 of her true size, so she fits
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "../master/zoe-rigged.glb"))
new = [o for o in bpy.data.objects if o not in before]; her = {o.name.split(".")[0]: o for o in new}
def linear(c): return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
def picture_of(o):
    im = next(n for n in o.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE").image; w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    def look(uv):
        x, y = np.clip(uv[:, 0] * w - 0.5, 0, w - 1.001), np.clip(uv[:, 1] * h - 0.5, 0, h - 1.001); i, k = x.astype(int), y.astype(int); a, b = (x - i)[:, None], (y - k)[:, None]
        return px[k, i] * (1 - a) * (1 - b) + px[k, i + 1] * a * (1 - b) + px[k + 1, i] * (1 - a) * b + px[k + 1, i + 1] * a * b
    return look
def values(at, n):
    w = {"FLOAT_COLOR": 4, "BYTE_COLOR": 4, "QUATERNION": 4, "FLOAT_VECTOR": 3, "FLOAT2": 2}[at.data_type]; v = np.empty(n * w, np.float32)
    at.data.foreach_get("color" if "COLOR" in at.data_type else "value" if at.data_type == "QUATERNION" else "vector", v); return v.reshape(n, w)
def read_mesh(o, key=None):
    me = o.data; n = len(me.vertices); co = np.array([v.co[:] for v in (o.data.shape_keys.key_blocks[key].data if key else me.vertices)]); M = np.array(o.matrix_world)
    corner = np.array([l.vertex_index for l in me.loops]); luv = np.empty(len(corner) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", luv); uv = np.zeros((n, 2)); uv[corner] = luv.reshape(-1, 2)
    no = np.zeros((n, 3)); np.add.at(no, corner, np.array([c.vector[:] for c in me.corner_normals])); no = no @ M[:3, :3].T
    return co @ M[:3, :3].T + M[:3, 3], no / np.maximum(np.linalg.norm(no, axis=1, keepdims=True), 1e-9), uv, [tuple(q.vertices) for q in me.polygons]
def part_of(P, N, C, F, keep, m, place):
    """The faces whose points are all in `keep`, in millimetres, with a colour on every point."""
    if N is not None: keep = keep & (N @ SEEN > -0.45)        # her far side never shows, so it stays home
    F = [f for f in F if all(keep[i] for i in f)]; used = sorted({i for f in F for i in f}); to = {i: k for k, i in enumerate(used)}
    me = bpy.data.meshes.new("part"); me.from_pydata([place(P[i]) for i in used], [], [[to[i] for i in f] for f in F]); me.materials.append(m)
    for q in me.polygons: q.use_smooth = True
    if N is not None: me.normals_split_custom_set([N[used[l.vertex_index]].tolist() for l in me.loops])
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([C[used], np.ones((len(used), 1))], 1).astype(np.float32).ravel()); me.color_attributes.active_color = ca
    o = bpy.data.objects.new("part", me); bpy.context.collection.objects.link(o); PARTS.append(o); return o

zoe = her["zoe"]; P, N, UV, FACES = read_mesh(zoe)
paint, skin = values(zoe.data.attributes["_PAINT"], len(P)), picture_of(zoe)
def coat(uv, paint): c = linear(skin(uv)[:, :3]); return c * (1 - paint[:, 3:]) + np.clip(paint[:, :3], 0, 1) ** 2.2 * paint[:, 3:]
C = coat(UV, paint)     # skin that is under hair in the game takes the hair's colour
names = [g.name for g in zoe.vertex_groups]; joint = np.array([names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in zoe.data.vertices])
eyeZ, eyeX = 0.6697, 0.5158
OUT = 130.0                                                    # she waits this far back in the dark; boxMove in object-moves.ts brings her forward
FX, FZ = X - 14 - OUT, HZ + 38                                 # where the middle of her eyes goes: at the wall once she is out, near the top of the hole
at = lambda p: (FX + (p[0] - eyeX) * SIZE, p[1] * SIZE, FZ + (p[2] - eyeZ) * SIZE)
part_of(P, N, C, FACES, np.isin(joint, ["head", "jaw", "earL", "earR", "neck", "chest", "frontLBlade", "frontRBlade"]) & (P[:, 0] > 0.33) & (P[:, 2] > 0.42), SKIN, at)      # with enough of her neck that the cut stays out of sight
face = take(n0); n0 = len(PARTS)
lids = her["lids"]; look = picture_of(lids); shut_uv = values(lids.data.attributes["_SHUT"], len(lids.data.vertices))[:, :2]; keys = [k.name for k in lids.data.shape_keys.key_blocks]; print("MODEL lids", keys)
def lid(key, closed):
    p, n, uv, f = read_mesh(lids, key); c = look(uv)
    if closed: over = look(np.stack([shut_uv[:, 0], 1 - shut_uv[:, 1]], 1)); c = c[:, :3] * (1 - over[:, 3:]) + over[:, :3] * over[:, 3:]
    part_of(p, n if not closed else None, linear(c[:, :3]), f, np.ones(len(p), bool), SKIN, at); return take(n0)
lids_open = lid(keys[0], False); n0 = len(PARTS); lids_shut = lid(keys[-1], True); n0 = len(PARTS)

def iris(d):                                                   # the same rings as irisPicture() in zoe-meshy.ts; d: 0 the middle, 1 the edge of the ball
    r = d * 307.0                                              # that picture's pixels
    ring = lambda stops: np.array([np.interp(r, [s_[0] for s_ in stops], [srgb(s_[1])[k] for s_ in stops]) for k in range(3)])
    c = ring([(0, "3f1f10"), (60, "3f1f10"), (118, "63361d"), (170, "7a4526"), (192, "4a2614"), (206, "1d0e08"), (216, "4a3a34"), (270, "86756d"), (333, "54423d")])
    return c * (1 - np.interp(r, [86, 105, 134], [1, 0.82, 0])) + np.array(srgb("060302")) * np.interp(r, [86, 105, 134], [1, 0.82, 0])
eyes = {}
for side in ("L", "R"):
    e = her["eye" + side]; rad = e["radius"]; c = np.array(e.matrix_world.translation); g = e["gaze"]; g = Vector((g[0], -g[2], g[1])).normalized()
    u = Vector((0, 0, 1)).cross(g).normalized(); v = g.cross(u); pts, cols, faces = [c + np.array(g) * rad], [iris(0)], []; rings, seg = 22, 36
    for i in range(1, rings + 1):
        a = i / rings * 1.75
        for k in range(seg):
            t = TAU * k / seg; pts.append(c + rad * np.array(g * math.cos(a) + (u * math.cos(t) + v * math.sin(t)) * math.sin(a))); d = min(1.08, math.sin(min(a, math.pi / 2)) + max(0, a - math.pi / 2)); cols.append(iris(d) * (1 - 0.75 * max(0, min(1, (math.sin(a) * math.sin(t) - 0.12) / 0.5))))      # the upper lid's shadow
            faces.append((0, 1 + k, 1 + (k + 1) % seg) if i == 1 else (1 + (i - 2) * seg + k, 1 + (i - 1) * seg + k, 1 + (i - 1) * seg + (k + 1) % seg, 1 + (i - 2) * seg + (k + 1) % seg))
    pts, cols = np.array(pts), np.array(cols); part_of(pts, (pts - c) / rad, cols, faces, np.ones(len(pts), bool), EYE, at)
    eyes[side] = (take(n0), at(c)); n0 = len(PARTS)

def finer(keep, times):
    """Her points and faces where `keep`, each triangle cut in four, so the colours on the points are as fine as her picture."""
    f = np.array([q for q in FACES if all(keep[i] for i in q)]); used, f = np.unique(f, return_inverse=True); f = f.reshape(-1, 3); v = np.concatenate([P[used], N[used], UV[used], paint[used]], 1)
    for _ in range(times):
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); e, at_ = np.unique(e, axis=0, return_inverse=True); a, b, c = at_.reshape(3, -1) + len(v)
        v = np.concatenate([v, (v[e[:, 0]] + v[e[:, 1]]) / 2]); f = np.concatenate([np.stack(t, 1) for t in ((f[:, 0], a, c), (f[:, 1], b, a), (f[:, 2], c, b), (a, b, c))])
    n = v[:, 3:6]; return v[:, :3], n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), coat(v[:, 6:8], v[:, 8:]), [tuple(t) for t in f.tolist()]
def strands(p):
    """-1 to 1: streaks running down the leg, a few mm wide and a few cm long, leaning a little so they don't line up."""
    a = np.arctan2(p[:, 1] - np.round(p[:, 1].mean()), p[:, 0] - p[:, 0].mean()); z = p[:, 2]
    return (np.sin(a * 17 + z * 0.10 + 1.7 * np.sin(z * 0.13 + a * 3)) + np.sin(a * 29 - z * 0.17 + 2.1 * np.sin(z * 0.09 + a * 5)) + np.sin(a * 11 + z * 0.31)) / 3
legs = {}                                                      # as she stands, moved back a little so her toes stay inside
for i, leg in enumerate(("frontR", "frontL", "hindR", "hindL")):
    mine = np.array([j.startswith(leg) and not j.endswith("Blade") for j in joint])
    place = lambda p: ((p[0] - 0.045) * SIZE, p[1] * SIZE, p[2] * SIZE)
    p, n, c, f = finer(mine & (P[:, 2] < 0.18), 1)
    shade = np.interp(p[:, 2] * SIZE, [0, 14, 45, 95], [0.5, 0.88, 0.76, 0.34]) * np.interp(n[:, 2], [-1, 0.1], [0.55, 1])     # darker up under the box, at the floor, and on undersides
    hair = np.interp(p[:, 2] * SIZE, [28, 60], [0, 1]) * strands(p * SIZE)      # short fur above the toes, where the game has real hair
    part_of(p + n * (hair * 1.1 / SIZE)[:, None], n, c * (shade * (1 + 0.2 * hair))[:, None], f, np.ones(len(p), bool), SKIN, place)
    foot = P[mine & (P[:, 2] < 0.03)].mean(0); legs[f"leg-{i}"] = (take(n0), (*place(foot)[:2], 190), None); n0 = len(PARTS)
for o in new: bpy.data.objects.remove(o)

# ---- the "!": round, so it looks the same from every side
BZ = H + 52
lathe("+z", (0, 0, BZ), [(0, 0), (9, 1.5), (15, 8), (16.5, 16), (15, 24), (9, 30.5), (0, 32)], RED, 32, 60)
lathe("+z", (0, 0, BZ + 40), [(0, 0), (8, 0.5), (10, 3), (18.5, 84), (17, 89), (12, 91), (0, 91.5)], RED, 32, 50)
bang = take(n0)
finish("cardboard-box", arg("--out"), arg("--renders"), views=(("site", (0.65, -0.75, 0.1)), ("end", (1, -0.2, 0.25)), ("face", (0.9, -0.55, 0.1), (X, 0, HZ), 120), ("below", (0.65, -0.75, -0.35))), keep=("zoefur", "zoeeye"),
       groups={"carton": (carton, (0, 0, 0), None), "face": (face, (FX, 0, FZ), "carton"), "lids": (lids_open, (FX, 0, FZ), "face"), "lids-shut": (lids_shut, (FX, 0, FZ), "face"),
               "eye-left": (*eyes["L"], "face"), "eye-right": (*eyes["R"], "face"), **legs, "bang": (bang, (0, 0, BZ), None)})
