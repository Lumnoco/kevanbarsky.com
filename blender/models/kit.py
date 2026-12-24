"""Shared helpers for the realistic site objects (KEV-553).

Units are millimetres while modelling; finish() scales to metres. Blender axes: the object's
front faces -Y, up is +Z (glTF: front +Z, up +Y). Everything is modelled by us; downloaded
photos in reference/ are for measuring only.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector

TAU = 2 * math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
PARTS = []

def arg(name, default=None):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return a[a.index(name) + 1] if name in a else default

def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

def mat(name, hexcol, metal=0.0, rough=0.5, coat=0.0, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*srgb(hexcol), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.03
    if glow:
        b.inputs["Emission Color"].default_value = (*srgb(hexcol), 1)
        b.inputs["Emission Strength"].default_value = glow
    return m

def _obj(bm, m, bevel=0, seg=2, angle=30, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("part")
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("part", me)
    bpy.context.collection.objects.link(o)
    me.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, seg, "ANGLE", math.radians(25)
        b.harden_normals = True
        bpy.ops.object.modifier_apply(modifier="b")
    PARTS.append(o)
    return o

def hull(pts, m, bevel=1.0, seg=2):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    r = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=list({e for e in r["geom_interior"] + r["geom_unused"] if isinstance(e, bmesh.types.BMVert)}), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=bm.verts, edges=bm.edges)
    return _obj(bm, m, bevel, seg)

def box(x0, x1, y0, y1, z0, z1, m, bevel=1.0, seg=2):
    return hull([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], m, bevel, seg)

def frame(axis, c):
    """(u, v, w) -> world: w runs along the axis's outward direction, centred at c."""
    c = Vector(c)
    U, V, W = {
        "-y": ((1, 0, 0), (0, 0, 1), (0, -1, 0)), "+y": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
        "+x": ((0, 1, 0), (0, 0, 1), (1, 0, 0)), "-x": ((0, -1, 0), (0, 0, 1), (-1, 0, 0)),
        "+z": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "-z": ((1, 0, 0), (0, -1, 0), (0, 0, -1)),
    }[axis]
    U, V, W = Vector(U), Vector(V), Vector(W)
    return lambda u, v, w: c + U * u + V * v + W * w

def curve(keys):
    """Smooth curve through (t, value, value...) rows; returns t -> list of values."""
    def at(t):
        t = min(max(t, keys[0][0]), keys[-1][0])
        i = next(k for k in range(len(keys) - 1) if t <= keys[k + 1][0]); a, b = keys[i], keys[i + 1]
        h = b[0] - a[0]; s = (t - a[0]) / h; res = []
        for j in range(1, len(a)):
            def slope(k):                                      # flat at turning points, so the curve never overshoots
                if k in (0, len(keys) - 1): return (b[j] - a[j]) / h
                l = (keys[k][j] - keys[k - 1][j]) / (keys[k][0] - keys[k - 1][0]); r = (keys[k + 1][j] - keys[k][j]) / (keys[k + 1][0] - keys[k][0])
                return 0 if l * r <= 0 else 2 * l * r / (l + r)
            res.append(a[j] * (1 + 2 * s) * (1 - s) ** 2 + slope(i) * h * s * (1 - s) ** 2 + b[j] * s * s * (3 - 2 * s) + slope(i + 1) * h * s * s * (s - 1))
        return res
    return at

def loft(rings, m, angle=40, caps=(True, True)):
    """A closed skin through matching rings of points, capped at both ends (or only where caps says)."""
    bm = bmesh.new(); R = [[bm.verts.new(q) for q in r] for r in rings]; n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if caps[0]: bm.faces.new(R[0])
    if caps[1]: bm.faces.new(R[-1])
    return _obj(bm, m, angle=angle)

def lathe(axis, c, profile, m, seg=64, angle=30):
    """Spin (radius, w) points round the axis; w grows outward. Radius 0 closes an end."""
    f, bm = frame(axis, c), bmesh.new()
    rings = []
    for r, w in profile:
        if r < 1e-6: rings.append([bm.verts.new(f(0, 0, w))])
        else: rings.append([bm.verts.new(f(r * math.cos(TAU * i / seg), r * math.sin(TAU * i / seg), w)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
            else: bm.faces.new((a[i], a[j], b[j], b[i]))
    # Profiles are drawn from the back outward, so this winding already faces out.
    return _obj(bm, m, angle=angle, recalc=False)

def lens_glass():
    """(clear, coated): see-through lens glass. models.ts keeps the reflections of both at full strength; coated takes its faint
    tint from a per-point colour called Col. Put dark steps and a deeper element behind them, or the lens looks like a lid."""
    clear = mat("frontglass", "0a100e", rough=0.04, coat=0.4); coated = mat("innerglass", "ffffff", metal=0.75, rough=0.05, coat=0.2)
    for m, alpha in ((clear, 0.16), (coated, 0.1)): next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = alpha
    t = coated.node_tree; a = t.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"
    t.links.new(a.outputs["Color"], next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return clear, coated

def dull(m, spec=0.15):
    """Cut a material's mirror-like shine, for screens that must stay readable under the lights."""
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = spec; return m

def picture(verts, faces, colors, m=[]):
    """A flat image made of coloured points (linear RGB), blended between them. All pictures share one material."""
    if not m:
        p = dull(mat("picture", "ffffff", rough=0.5)); t = p.node_tree; a = t.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"
        t.links.new(a.outputs["Color"], next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]); m.append(p)
    bm = bmesh.new(); V = [bm.verts.new(v) for v in verts]
    for f in faces: bm.faces.new([V[i] for i in f])
    o = _obj(bm, m[0], recalc=False); c = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, q in enumerate(colors): c.data[i].color = (*q, 1)
    return o

def dome(axis, c, r, w, bulge, m, seg=40, n=7):
    """A lens element: edge radius r at depth w, bowed outward by bulge."""
    return lathe(axis, c, [(r * math.cos(i / n * math.pi / 2) if i < n else 0, w + bulge * math.sin(i / n * math.pi / 2)) for i in range(n + 1)], m, seg, angle=60)

def disc(axis, c, r, h, m, ch=0.4, seg=40):
    return lathe(axis, c, [(r, 0), (r, h - ch), (r - ch, h), (0, h)], m, seg)

def prism(axis, c, outline, h, m, bevel=0.5, seg=2):
    f, bm = frame(axis, c), bmesh.new()
    a = [bm.verts.new(f(u, v, 0)) for u, v in outline]
    b = [bm.verts.new(f(u, v, h)) for u, v in outline]
    n = len(a)
    bm.faces.new(a); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return _obj(bm, m, bevel, seg)

def rrect(w, h, r, seg=6):
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out

def knurl(axis, c, r, depth, n, w0, w1, m, duty=0.55):
    """A gripped ring: n raised ribs, with small chamfers so the edges catch light."""
    f, bm = frame(axis, c), bmesh.new()
    rings = []
    for w, inset in ((w0, 0.5), (w0 + 0.5, 0), (w1 - 0.5, 0), (w1, 0.5)):
        ring = []
        for i in range(n):
            for frac, rr in ((0.06, r), (duty - 0.06, r), (duty + 0.06, r - depth), (0.94, r - depth)):
                a = TAU * (i + frac) / n
                ring.append(bm.verts.new(f((rr - inset) * math.cos(a), (rr - inset) * math.sin(a), w)))
        rings.append(ring)
    k = 4 * n
    for a, b in zip(rings, rings[1:]):
        for i in range(k): bm.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i]))
    inner = [bm.verts.new(f((r - depth - 2) * math.cos(TAU * i / k), (r - depth - 2) * math.sin(TAU * i / k), w1)) for i in range(k)]
    for i in range(k): bm.faces.new((rings[-1][i], rings[-1][(i + 1) % k], inner[(i + 1) % k], inner[i]))
    back = [bm.verts.new(f((r - depth - 2) * math.cos(TAU * i / k), (r - depth - 2) * math.sin(TAU * i / k), w0)) for i in range(k)]
    for i in range(k): bm.faces.new((rings[0][(i + 1) % k], rings[0][i], back[i], back[(i + 1) % k]))      # close both ends: an open one is a see-through slit on the site
    return _obj(bm, m, angle=20, recalc=False)

def knurl_lean(axis, c, r, depth, n, w0, w1, m, duty=0.55):
    """knurl() with a third fewer points: only the rib tops keep their end chamfers, not the grooves between."""
    f, bm, e = frame(axis, c), bmesh.new(), 0.5
    def at(i, frac, rr, w): a = TAU * (i + frac) / n; return bm.verts.new(f(rr * math.cos(a), rr * math.sin(a), w))
    tops = [[[at(i, k, rr, w) for rr, w in ((r - e, w0), (r, w0 + e), (r, w1 - e), (r - e, w1))] for k in (0.06, duty - 0.06)] for i in range(n)]
    lows = [[[at(i, k, r - depth, w) for w in (w0, w1)] for k in (duty + 0.06, 0.94)] for i in range(n)]
    inner = [at(i, 0.06, r - depth - 2, w1) for i in range(n)]; back = [at(i, 0.06, r - depth - 2, w0) for i in range(n)]
    for i in range(n):
        (a, b), (c0, d), nxt = tops[i], lows[i], tops[(i + 1) % n][0]
        for k in range(3): bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
        bm.faces.new((b[0], c0[0], c0[1], b[3], b[2], b[1]))
        bm.faces.new((c0[0], d[0], d[1], c0[1]))
        bm.faces.new((d[0], *nxt, d[1]))
        bm.faces.new((a[3], b[3], c0[1], d[1], nxt[3], inner[(i + 1) % n], inner[i]))
        bm.faces.new((b[0], a[0], back[i], back[(i + 1) % n], nxt[0], d[0], c0[0]))
    return _obj(bm, m, angle=20, recalc=False)

def text(s, size, m, place, normal, align="CENTER", res=2, font=None, bold=0.0):
    """Flat lettering: place(u, v) -> world; normal = the way it should face (or a function of position). bold: thicken strokes, mm."""
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.resolution_u = s, size, align, "CENTER", res
    cu.offset = bold
    if font: cu.font = bpy.data.fonts.load(os.path.abspath(font), check_existing=True)
    o = bpy.data.objects.new("t", cu)
    bpy.context.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts: v.co = Vector(place(v.co.x, v.co.y))
    bm.normal_update()
    want = normal if callable(normal) else (lambda p: Vector(normal))
    flip = [x for x in bm.faces if x.normal.dot(want(x.calc_center_median())) < 0]
    if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    for mi in bm.faces: mi.material_index = 0
    return _obj(bm, m, recalc=False)

def cut(target, *cutters):
    """Carve shapes out of a part (recesses, wells), then re-smooth it."""
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True); bpy.context.view_layer.objects.active = target
    for c in cutters:
        m = target.modifiers.new("c", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", c
        bpy.ops.object.modifier_apply(modifier="c")
        PARTS.remove(c); bpy.data.objects.remove(c)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    m = target.modifiers.new("n", "WEIGHTED_NORMAL"); m.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier="n")
    return target

def scoop(axis, c, outline, depth, m, slope=0.86, floor=None):
    """A cutter with sloped walls: `outline` at the surface, shrunk by `slope` (or `floor`) at the bottom."""
    f, bm = frame(axis, c), bmesh.new()
    cu = sum(p[0] for p in outline) / len(outline); cv = sum(p[1] for p in outline) / len(outline)
    small = floor or [(cu + (u - cu) * slope, cv + (v - cv) * slope) for u, v in outline]
    rings = [[bm.verts.new(f(u, v, w)) for u, v in o] for o, w in ((small, -depth), (outline, 0), (outline, 3))]
    n = len(outline)
    bm.faces.new(rings[0]); bm.faces.new(rings[2])
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return _obj(bm, m)

def ribs(axis, c, w, h, n, along, m, height=0.5, duty=0.55):
    """n raised grip ribs filling a w x h patch. along="v": ribs run up; "u": ribs run across."""
    span = w if along == "v" else h
    for i in range(n):
        o = (i + 0.5) / n * span - span / 2
        t = span / n * duty
        rect = [(o - t / 2, -h / 2), (o + t / 2, -h / 2), (o + t / 2, h / 2), (o - t / 2, h / 2)] if along == "v" else [(-w / 2, o - t / 2), (w / 2, o - t / 2), (w / 2, o + t / 2), (-w / 2, o + t / 2)]
        prism(axis, c, rect, height, m, 0.18, 1)

def label(s, size, m, axis, c, turn=0.0, res=2, align="CENTER", bold=0.0, font=None):
    """Flat lettering on a face, reading upright from outside; turn is clockwise radians."""
    f = frame(axis, c); ct, st = math.cos(turn), math.sin(turn)
    n = f(0, 0, 1) - f(0, 0, 0)
    return text(s, size, m, lambda u, v: f(u * ct + v * st, -u * st + v * ct, 0), n, align, res, font, bold)

def tube(pts, r, m, seg=10, n=28):
    """A cable: a round tube along a smooth curve through the four Bezier points."""
    P = [Vector(p) for p in pts]; bm = bmesh.new(); rings = []; side = None
    for i in range(n + 1):
        t = i / n; k = 1 - t
        c = P[0] * k ** 3 + P[1] * 3 * k * k * t + P[2] * 3 * k * t * t + P[3] * t ** 3
        d = ((P[1] - P[0]) * k * k + (P[2] - P[1]) * 2 * k * t + (P[3] - P[2]) * t * t).normalized()
        side = (side - d * side.dot(d)).normalized() if side else d.orthogonal().normalized()
        up = d.cross(side)
        rings.append([bm.verts.new(c + (side * math.cos(TAU * j / seg) + up * math.sin(TAU * j / seg)) * r) for j in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for j in range(seg): bm.faces.new((a[j], a[(j + 1) % seg], b[(j + 1) % seg], b[j]))
    return _obj(bm, m, angle=60)

def wear(p0, p1, n1, n2, r, m, seed, size=1.0, gap=9.0):
    """Paint rubbed through along a rounded edge: ragged bare patches that hug the bevel.
    p0-p1 is the sharp corner line, n1 and n2 the two faces' outward directions, r the bevel radius."""
    import random
    rnd = random.Random(seed); p0, p1, n1, n2 = map(Vector, (p0, p1, n1, n2)); L = (p1 - p0).length; d = (p1 - p0) / L
    bm, at = bmesh.new(), rnd.uniform(0, gap)
    while at < L - 2:
        ln = min(rnd.choice((2, 3, 4, 7, 14)) * size * rnd.uniform(0.7, 1.3), L - at); k = max(3, int(ln / 1.2)); prev = None
        for i in range(k + 1):
            f = max(0, math.sin(math.pi * i / k)) ** 0.6; mid = math.pi / 4 + rnd.uniform(-0.12, 0.12); half = 0.03 + f * rnd.uniform(0.14, 0.42)
            row = [bm.verts.new(p0 + d * (at + ln * i / k) - (n1 + n2) * r + (n1 * math.cos(mid + half * s) + n2 * math.sin(mid + half * s)) * (r + 0.14)) for s in (-1, -0.33, 0.33, 1)]
            if prev:
                for a in range(3): bm.faces.new((prev[a], prev[a + 1], row[a + 1], row[a]))
            prev = row
        at += ln + rnd.expovariate(1 / gap)
    bm.normal_update()
    flip = [x for x in bm.faces if x.normal.dot(n1 + n2) < 0]
    if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    return _obj(bm, m, recalc=False)

def drop_hidden(o, dirs=80, shots=3000000):
    """Delete faces no outside viewer can see, from any angle (parts buried in other parts).
    1. From points across each face, look outward: if every line of sight is blocked, it is a candidate.
    2. Independent check: fire rays inward from all round, and keep any candidate one of them lands on.
    Surfaces are one-sided on the site, so only a face turned toward the viewer blocks the view, and clear glass never does. Units: mm."""
    import random
    from mathutils.bvhtree import BVHTree
    me = o.data; V = [v.co.copy() for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
    tree, rnd, golden = BVHTree.FromPolygons(V, F), random.Random(1), math.pi * (3 - 5 ** 0.5)
    glassy = [any(n.type == "BSDF_PRINCIPLED" and n.inputs["Alpha"].default_value < 1 for n in m.node_tree.nodes) for m in me.materials]
    clear = [glassy[p.material_index] for p in me.polygons]
    def sphere(n):
        for i in range(n):
            z = 1 - (2 * i + 1) / n; s = math.sqrt(1 - z * z); yield Vector((s * math.cos(golden * i), s * math.sin(golden * i), z))
    D = list(sphere(dirs)); rnd.shuffle(D)
    def seen(q, n):
        for d in D:
            if d.dot(n) <= 0.01: continue
            p = q
            for _ in range(80):
                hit, hn, k, _d = tree.ray_cast(p, d)
                if hit is None: return True
                if hn.dot(d) > 0 and not clear[k]: break
                p = hit + d * 0.002
            else: return True
        return False
    hidden = set()
    for k, f in enumerate(F):
        pts = [V[i] for i in f]; c = sum(pts, Vector()) / len(pts); n = me.polygons[k].normal
        if n.length < 0.5: continue
        spots = [c]
        for a, b in zip(pts, pts[1:] + pts[:1]):               # a spot about every 5 mm, and close to each corner and edge
            spots += [c.lerp(a, 0.95), c.lerp((a + b) / 2, 0.95)]
            m = min(6, int(max((a - c).length, (b - a).length) / 5))
            spots += [c + (a - c) * (i / (m + 1)) + (b - a) * (j / (m + 1)) for i in range(1, m + 1) for j in range(i)]
        if len(f) > 4: spots = [q for q in spots if (tree.find_nearest(q, 0.01)[0] is not None)]     # odd outlines: stay on the face
        if not any(seen(q + n * 0.01, n) for q in spots): hidden.add(k)
    lo = Vector([min(v[i] for v in V) for i in range(3)]); hi = Vector([max(v[i] for v in V) for i in range(3)]); mid, R = (lo + hi) / 2, (hi - lo).length / 2
    back = set()
    for d in sphere(shots):
        aim = Vector([rnd.uniform(lo[i], hi[i]) for i in range(3)]); p = aim - d * R * 2.2
        for _ in range(80):
            hit, hn, k, _d = tree.ray_cast(p, d)
            if hit is None: break
            if hn.dot(d) < 0:
                if k in hidden: back.add(k)
                if not clear[k]: break
            p = hit + d * 0.002
    hidden -= back
    # Rebuild from the kept faces, carrying the exact shading over.
    keep = [k for k in range(len(F)) if k not in hidden]; used = sorted({i for k in keep for i in F[k]}); new = {i: j for j, i in enumerate(used)}
    nm = [me.corner_normals[l].vector.copy() for k in keep for l in me.polygons[k].loop_indices]
    out = bpy.data.meshes.new(me.name); out.from_pydata([V[i] for i in used], [], [[new[i] for i in F[k]] for k in keep])
    for x in me.materials: out.materials.append(x)
    for q, k in zip(out.polygons, keep): q.material_index, q.use_smooth = me.polygons[k].material_index, True
    for ca in me.color_attributes:
        assert ca.domain == "POINT"
        cb = out.color_attributes.new(ca.name, ca.data_type, "POINT")
        for j, i in enumerate(used): cb.data[j].color = ca.data[i].color
    out.normals_split_custom_set(nm); o.data = out
    print(f"MODEL hidden: removed {len(hidden)} of {len(F)} faces, {len(back)} put back by the outside check")

def keep_colors(path, only=("optic", "innerglass", "picture", "visorinner")):
    """Blender writes per-point colours for every material once one part has them; drop the empty ones
    (they add size and would turn the other parts black). The compress step removes the leftover data."""
    import json, struct
    d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; g = json.loads(d[20:20 + n])
    for me in g["meshes"]:
        for p in me["primitives"]:
            if g["materials"][p["material"]]["name"] not in only: p["attributes"].pop("COLOR_0", None)
    j = json.dumps(g, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); rest = d[20 + n:]
    open(path, "wb").write(struct.pack("<4sII", b"glTF", 2, 20 + len(j) + len(rest)) + struct.pack("<I4s", len(j), b"JSON") + j + rest)

def finish(name, out, renders=None, views=(("site", (0.0, -0.62, 0.78)), ("quarter", (0.6, -0.75, 0.38)), ("crank", (-0.75, -0.6, 0.35)), ("left", (1, -0.12, 0.3))), samples=int(arg("--samples", "16")), cull=False, groups=None, images=False, keep=()):
    """Join, trim, scale to metres, and export. images keeps the coordinates a picture file needs (the monitor's screen). groups keeps moving parts apart, for animation:
    {name: (parts, pivot in mm, parent name or None[, place])}, parents first. `place` (a Matrix, mm) moves and tips a node, with all it holds,
    from where its parts were modelled to where it belongs on its parent. Each becomes a named node whose origin is its pivot,
    and each is trimmed on its own, so nothing another part was hiding goes missing once it moves. The named node is an empty
    with the mesh inside it, because the compress step recentres any node that holds a mesh and nothing else."""
    made, nodes = {}, {}
    for part, (objs, pivot, parent, *place) in (groups or {name: (list(PARTS), (0, 0, 0), None)}).items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.name = o.data.name = part
        if cull and arg("--draft") is None: drop_hidden(o)
        o.scale = (0.001,) * 3
        bpy.ops.object.transform_apply(scale=True)
        # Merge duplicate material slots, so each material is one draw call.
        bpy.ops.object.material_slot_remove_unused()
        made[part] = o
    all_ = list(made.values()); pts = [v.co for o in all_ for v in o.data.vertices]
    tris = sum(len(p.vertices) - 2 for o in all_ for p in o.data.polygons); mats = {m.name: m for o in all_ for m in o.data.materials}
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    print(f"MODEL {name}: {tris} tris, {len(mats)} materials, min {[round(x*1000,1) for x in lo]} max {[round(x*1000,1) for x in hi]} mm")
    for part, (_, pivot, parent, *place) in (groups or {}).items():
        o = made[part]; at = Vector(pivot) / 1000; up = Vector(groups[parent][1]) / 1000 if parent else Vector()
        for v in o.data.vertices: v.co -= at
        o.name = o.data.name = part + "-mesh"
        e = nodes[part] = bpy.data.objects.new(part, None); bpy.context.collection.objects.link(e)
        e.location = at - up; o.parent = e
        if parent: e.parent = nodes[parent]
        if place: t, r, _s = place[0].decompose(); e.rotation_mode = "QUATERNION"; e.location, e.rotation_quaternion = t / 1000 - up, r
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for o in all_ + list(nodes.values()): o.select_set(True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_apply=True, export_texcoords=images)
    keep_colors(out, ("optic", "innerglass", "picture", "visorinner", *keep))
    if any(len(g) > 3 for g in (groups or {}).values()):         # measure again, with everything in its place
        pts = [o.matrix_world @ v.co for o in all_ for v in o.data.vertices]; lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
        print(f"MODEL {name}, in place: min {[round(x*1000,1) for x in lo]} max {[round(x*1000,1) for x in hi]} mm")
    if renders: preview(mats.values(), lo, hi, renders, name, views, samples)

def preview(mats, lo, hi, folder, name, views, samples):
    s = bpy.context.scene
    os.makedirs(folder, exist_ok=True)
    for m in mats:                                         # the site draws only the front of each face, so do the same here
        nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
        mix, geo, clear = (nt.nodes.new(k) for k in ("ShaderNodeMixShader", "ShaderNodeNewGeometry", "ShaderNodeBsdfTransparent"))
        nt.links.new(geo.outputs["Backfacing"], mix.inputs[0]); nt.links.new(src, mix.inputs[1]); nt.links.new(clear.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = samples, True
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "METAL"; p.get_devices()
        for d in p.devices: d.use = True
        s.cycles.device = "GPU"
    except Exception as e: print("CPU render:", e)
    s.render.resolution_x = s.render.resolution_y = int(arg("--size", "600"))
    s.view_settings.view_transform = "AgX"
    c = (Vector(lo) + Vector(hi)) / 2; R = (Vector(hi) - Vector(lo)).length / 2
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.35, 0.37, 0.4, 1)
    bpy.ops.mesh.primitive_plane_add(size=R * 40, location=(c.x, c.y, lo[2]))
    fl = bpy.context.object; g = mat("floor", "2f6f5b", rough=0.8); fl.data.materials.append(g)
    for d, size, power in (((-0.7, -0.5, 1.2), 1.6, 60), ((1.2, -0.3, 0.7), 1.2, 22), ((0, 1.2, 0.9), 1.6, 40)):
        l = bpy.data.lights.new("a", "AREA"); l.size = size * R * 2; l.energy = power * (R * 4) ** 2
        lo_ = bpy.data.objects.new("a", l); s.collection.objects.link(lo_)
        lo_.location = c + Vector(d) * R * 4
        lo_.rotation_euler = (c - lo_.location).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("c"); cd.lens = 70; cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam
    cd.clip_start = 0.001
    only = arg("--only", "").split(",")                        # e.g. --only site,rear for a quick look
    for vn, d, *near in [v for v in views if only == [""] or v[0] in only]:                                 # (name, direction[, centre mm, radius mm]) for a close-up
        at, rad = (Vector(near[0]) / 1000, near[1] / 1000) if near else (c, R)
        fl.hide_render = d[2] < 0                              # looking up from below: lift the floor away
        cam.location = at + Vector(d).normalized() * rad * 3.7
        cam.rotation_euler = (at - cam.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = os.path.join(os.path.abspath(folder), f"{name}-{vn}.png")
        bpy.ops.render.render(write_still=True)
