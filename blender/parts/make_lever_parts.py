"""Build blender/parts/lever_scan_parts.blend from Kevan's photogrammetry scan of his SRAM Force AXS lever.

    blender -b -P blender/parts/make_lever_parts.py -- <lever-full.usdz> <out.blend> [bar.json]

The scan (Apple Object Capture, real scale, Z up) holds the hood, brake blade, shift paddle and a length of taped
bar. Its shape is a LEFT lever (outboard is -Y, nose -X, SRAM logos read correctly), so the parts are stored on the
bike's left; gravel_bike.py mirrors them for the right.

Steps: segment faces into bar / hood / blade / paddle by position (the bar by distance to its traced centreline;
blade and paddle are fused in the scan, split by a slanted plane along the blade's rear edge); drop the bar; move to
bike coordinates (level the bar tops, turn 180 degrees about Z, tops at the stem clamp, bar 44 cm c-c at the hoods);
make each part watertight (solidify 1.2 mm, voxel remesh 0.45 mm, smooth, decimate). Origins sit on the blade
pivot and paddle hinge (estimated from the scan). bar.json gets the scanned bar centreline in bike coordinates
(left side), which gravel_bike.py uses for the bar-tape path so the hood clamps onto the real bend.
"""
import bpy, bmesh, sys, json, math
from mathutils import Matrix, Vector
from mathutils.geometry import intersect_point_line

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = a[0], a[1]
BAR_JSON = a[2] if len(a) > 2 else None

# bar centreline in scan coordinates: circle fits on the tops, tube-centre clusters on the bend and drop
CL = [Vector(p) for p in [
    (0.0687, 0.09, 0.1060), (0.0687, 0.08, 0.1067), (0.0704, 0.06, 0.1077), (0.0719, 0.04, 0.1111), (0.0726, 0.02, 0.1136),
    (0.0649, -0.0073, 0.1141), (0.060, -0.0126, 0.1117), (0.054, -0.0173, 0.1099), (0.0445, -0.0232, 0.1063),
    (0.0291, -0.0276, 0.0896), (0.0184, -0.0339, 0.0722), (0.0187, -0.0359, 0.0656), (0.0208, -0.0391, 0.0547),
    (0.0255, -0.0428, 0.0448), (0.0345, -0.0459, 0.0344), (0.0448, -0.0481, 0.0267), (0.0547, -0.0495, 0.0231),
    (0.0646, -0.0499, 0.0208), (0.0732, -0.0507, 0.0203), (0.095, -0.052, 0.019)]]
R_BAR = 0.0205          # taped bar radius is ~15-18 mm on the scan; a little margin catches the tape surface

def d_bar(p):
    best = 9.0
    for p0, p1 in zip(CL, CL[1:]):
        _, t = intersect_point_line(p, p0, p1)
        best = min(best, (p - p0.lerp(p1, min(max(t, 0.0), 1.0))).length)
    return best

def part_of(p):   # 0 bar, 1 hood, 2 blade, 3 paddle, 4 lever body
    if d_bar(p) < R_BAR:
        return 0
    if (p.z < 0.093 and p.x < -0.035) or (p.z < 0.075 and p.x < -0.015):
        xb = -0.0413 + (-0.0466 + 0.0413) * (p.z - 0.0184) / (0.0694 - 0.0184)    # blade's rear edge
        return 3 if (0.022 < p.z < 0.071 and p.x > xb) else 2
    # the glossy lever body under the nose belongs to the blade: the rubber hood only covers it from above, its
    # lower edge running diagonally from the nose tip down and back to where the blade leaves the hood
    # (traced on the scan texture; matches SRAM's product photos)
    # (the part above the blade pivot is the fixed lever body, under the hood; below it the blade swings)
    if p.x < -0.040 and p.z < min(0.130, 0.1325 - 1.017 * (p.x + 0.070)):
        return 4 if p.z > 0.100 else 2
    return 1

# ---- scan -> bike (left side). Tops levelled (the scan lay on a table, tops ~4.5 deg off level), nose to +X.
R = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.radians(4.5), 4, "X")
P_TOP, P_CLAMP = Vector((0.0649, -0.0073, 0.1141)), Vector((0.0291, -0.0276, 0.0896))
pt, pc = R @ P_TOP, R @ P_CLAMP
T = Matrix.Translation((0.500 - pt.x, 0.220 - pc.y, 0.6476 - pt.z)) @ R
# tops land at x 0.500 (the model's bar sweeps from the 0.483 stem clamp to ~0.50 here) and z 0.6476 (stem clamp);
# the bar bend under the hood clamp sits at y 0.22 (44 cm bar, centre to centre at the hoods)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=SRC)
src = next(o for o in bpy.data.objects if o.type == "MESH")
mw = src.matrix_world.copy()
src.parent = None
src.data.transform(mw)
src.matrix_basis = Matrix.Identity(4)
for o in list(bpy.data.objects):
    if o != src:
        bpy.data.objects.remove(o)

PARTS = {1: ("LeverHood_L", 36000), 4: ("LeverBody_L", 8000), 2: ("BrakeLever_L", 14000), 3: ("ShiftPaddle_L", 9000)}
cls = [part_of(f.center) for f in src.data.polygons]
print("faces per part", {k: cls.count(k) for k in range(5)})

def build(k, name, target):
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if cls[f.index] != k], context="FACES")
    # drop small islands (scan crumbs, slivers left at the cut lines)
    seen, small = set(), []
    for f in bm.faces:
        if f in seen:
            continue
        isl, stack = [], [f]
        seen.add(f)
        while stack:
            g = stack.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen:
                        seen.add(h); stack.append(h)
        if len(isl) < 300:
            small += isl
    bmesh.ops.delete(bm, geom=small, context="FACES")
    bm.transform(T)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    s = o.modifiers.new("Solid", "SOLIDIFY"); s.thickness = 0.0012; s.offset = -1.0; s.use_even_offset = True
    r = o.modifiers.new("Remesh", "REMESH"); r.mode = "VOXEL"; r.voxel_size = 0.00045; r.adaptivity = 0.0
    c = o.modifiers.new("Smooth", "CORRECTIVE_SMOOTH"); c.use_only_smooth = True; c.factor = 0.5; c.iterations = 6
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)      # triangles; the target is in triangles
    if n > target:
        d = o.modifiers.new("Dec", "DECIMATE"); d.ratio = target / n
        bpy.ops.object.modifier_apply(modifier="Dec")
    o.data.materials.append(bpy.data.materials.get(name.split("_")[0]) or bpy.data.materials.new(name.split("_")[0]))
    print(name, "faces", n, "->", len(o.data.polygons))
    return o

objs = {k: build(k, *v) for k, v in PARTS.items()}

def mean_y(o, test):
    ys = [v.co.y for v in o.data.vertices if test(v.co)]
    return sum(ys) / len(ys)

# pivots: blade pivot just below the hood's lower edge, ~65% of the way from the nose tip (Kevan marked it on
# SRAM's photo); paddle hinge at the paddle's top edge (estimate)
blade_piv = T @ Vector((-0.0536, 0.0, 0.1096))
blade_piv.y = mean_y(objs[2], lambda c: c.z > blade_piv.z - 0.025)
hinge = T @ Vector((-0.0434, 0.0, 0.069))
hinge.y = mean_y(objs[3], lambda c: c.z > hinge.z - 0.008)
for k, p in ((1, blade_piv), (4, blade_piv), (2, blade_piv), (3, hinge)):
    o = objs[k]
    o.data.transform(Matrix.Translation(-p))
    o.matrix_basis = Matrix.Translation(p)
    print(o.name, "origin", tuple(round(x, 4) for x in p))
bpy.data.objects.remove(src)
for blk in (bpy.data.materials, bpy.data.images):     # the scan's texture stays out of the parts file
    for d_ in list(blk):
        if not d_.users or d_.name == "Texture" or blk is bpy.data.images:
            blk.remove(d_)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)

if BAR_JSON:
    pts = [T @ p for p in CL[4:-1]]
    json.dump([[round(c, 4) for c in p] for p in pts], open(BAR_JSON, "w"))
    print("bar path", [tuple(round(c, 4) for c in p) for p in pts])
