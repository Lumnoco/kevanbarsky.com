"""Bent-handle tailor's shears, 10 inch (KEV-553), generic: polished hollow-ground blades, enamelled bows, brass pivot screw.
Lying closed on the desk: blades point along +x, the cutting line is x, z is up. The pivot is the origin. Units mm."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
STEEL = mat("steel", "c6c8cb", metal=1.0, rough=0.2); GROUND = mat("ground", "d4d6d8", metal=1.0, rough=0.34); ENAMEL = mat("enamel", "15161a", rough=0.28, coat=0.5); BRASS = mat("brass", "b88f4a", metal=1.0, rough=0.27); WELL = mat("well", "0a0a0b", rough=0.8)
L = 136.0
def blade(sign, z0, under):
    """One blade. sign: which side its spine is on; the section goes spine - ridge - ground bevel - edge."""
    at = curve([(-26, 9, 1.0, 3.4), (-15, 12.6, -2.6, 4.2), (-8, 14.0, -4.0, 4.6), (12, 14.0, -4.2, 4.3), (60, 11.2, -3.2, 3.6), (105, 6.6, -1.9, 2.7), (128, 2.9, -0.9, 1.9), (L, 0.7, -0.2, 1.1)])
    body, bev = [], []
    for i in range(37):
        x = -26 + (L + 26) * i / 36; sp, ed, th = at(x); r = sp * 0.36; k = min(1, sp / 6)                       # spine y, cutting edge y, thickness, ridge y
        if under: sec = [(sp, z0 + 0.2), (sp - 0.5 * k, z0), (ed + 0.1, z0), (ed, z0 + th * 0.55), (r, z0 + th), (sp - 0.7 * k, z0 + th), (sp, z0 + th - 0.5)]
        else: sec = [(sp, z0 + 0.4), (sp - 0.4 * k, z0), (ed + 0.1, z0), (ed, z0 + 0.45), (r, z0 + th), (sp - 0.9 * k, z0 + th), (sp, z0 + th - 0.7)]
        body.append([(x, sign * y, z) for y, z in sec]); bev.append([(x, sign * y, z + 0.16) for y, z in ((ed + 0.1, sec[3][1]), (r - 0.15, z0 + th))])
    o = loft(body, STEEL, 24); bm = bmesh.new(); R = [[bm.verts.new(p) for p in q] for q in bev[6:]]
    for a, b in zip(R, R[1:]): bm.faces.new((a[0], b[0], b[1], a[1]))
    bm.normal_update(); flip = [f for f in bm.faces if f.normal.z < 0]
    if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    for v in bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary])["geom"]:
        if isinstance(v, bmesh.types.BMVert): v.co.z -= 0.4
    _obj(bm, GROUND, angle=60, recalc=False); return o
blade(-1, 3.0, True); blade(1, 7.7, False)
def sweep(path, size, m, closed=False, seg=18):
    """Skin an oval section along a path. size(t) -> (half width in plan, half height); path(t) -> (x, y, z)."""
    n = 56 if closed else 26; bm = bmesh.new(); rings = []
    for i in range(n if closed else n + 1):
        t = i / n; e = 1e-3; p = Vector(path(t)); d = (Vector(path((t + e) % 1 if closed else min(1, t + e))) - Vector(path((t - e) % 1 if closed else max(0, t - e)))).normalized()
        side = Vector((-d.y, d.x, 0)).normalized(); up = d.cross(side); up = up if up.z > 0 else -up; a, b = size(t)
        rings.append([bm.verts.new(p + side * a * math.copysign(abs(math.cos(q)) ** 0.85, math.cos(q)) + up * b * math.copysign(abs(math.sin(q)) ** 0.85, math.sin(q))) for q in (TAU * j / seg for j in range(seg))])
    pairs = list(zip(rings, rings[1:] + (rings[:1] if closed else [])))[: None if closed else n]
    for a, b in pairs:
        for j in range(seg): bm.faces.new((a[j], a[(j + 1) % seg], b[(j + 1) % seg], b[j]))
    if not closed: bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return _obj(bm, m, angle=60)
def bow(cx, cy, rx, ry, z, turn, thick):
    """A finger ring: thicker on the outside, thinner where the shank joins."""
    c, s = math.cos(turn), math.sin(turn)
    def path(t):
        q = TAU * t; u = rx * math.copysign(abs(math.cos(q)) ** 0.86, math.cos(q)); v = ry * math.copysign(abs(math.sin(q)) ** 0.86, math.sin(q)); return (cx + u * c - v * s, cy + u * s + v * c, z + 1.2 * math.cos(q))
    return sweep(path, lambda t: (thick * (1 + 0.12 * math.cos(TAU * t + math.pi)), thick * 1.18), ENAMEL, True)
def shank(pts, size): at = curve([(i / (len(pts) - 1), *p) for i, p in enumerate(pts)]); w = curve([(i / (len(size) - 1), *p) for i, p in enumerate(size)]); return sweep(lambda t: at(t), lambda t: w(t), ENAMEL)
# finger bow (long, near side) belongs to the upper blade; thumb bow (round, far side) to the lower one
shank([(-11, 5.0, 10.0), (-30, 3.0, 10.4), (-46, -9, 10.8), (-59.5, -18.5, 10.4)], [(9.7, 3.1), (7.4, 4.6), (6.0, 5.6), (5.0, 5.6)])
shank([(-11, -5.0, 5.4), (-30, -1.5, 6.4), (-44, 12, 7.6), (-55.5, 22.5, 8.6)], [(9.7, 3.1), (7.4, 4.4), (5.8, 5.4), (4.8, 5.4)])
bow(-100, -23.5, 41, 21.5, 9.4, 0.10, 4.7); bow(-82, 28.5, 27.5, 19.5, 7.6, -0.16, 4.6)
# ---- pivot: slotted brass screw on a steel washer, nut underneath
lathe("+z", (0, 0, 11.6), [(9.6, -2.6), (9.6, 0.6), (8.8, 1.0), (0, 1.0)], STEEL, 48)
s = lathe("+z", (0, 0, 12.5), [(7.4, -0.5), (7.4, 1.5), (6.7, 2.4), (3, 2.9), (0, 3.0)], BRASS, 48, 25); q = 0.5
cut(s, prism("+z", (0, 0, 14.1), [(u * math.cos(q) - v * math.sin(q), u * math.sin(q) + v * math.cos(q)) for u, v in ((-9, -0.75), (9, -0.75), (9, 0.75), (-9, 0.75))], 4, WELL, 0))
prism("+z", (0, 0, 14.12), [(a * math.cos(q) - b * math.sin(q), a * math.sin(q) + b * math.cos(q)) for a, b in ((-6.8, -0.7), (6.8, -0.7), (6.8, 0.7), (-6.8, 0.7))], 0.1, WELL, 0)
lathe("-z", (0, 0, 3.0), [(8.4, -0.6), (8.4, 2.6), (7.4, 3.1), (0, 3.1)], BRASS, 6)
# ---- wear: enamel worn to bright metal where the bows meet the desk is skipped; hairline scratches on the flats instead
rnd = random.Random(3); bm = bmesh.new()
for _ in range(26):
    x = rnd.uniform(4, 96); y = rnd.uniform(6.2, 10.5) * (1 - x / 190); ln, t = rnd.uniform(4, 16), rnd.uniform(-0.12, 0.12); w = 0.05
    z = 7.7 + curve([(12, 4.3), (60, 3.6), (105, 2.7)])(x + ln / 2)[0] + 0.12; bm.faces.new([bm.verts.new((x + a * ln, y + a * ln * t + b * w, z)) for a, b in ((0, 0), (0.5, -1), (1, 0), (0.5, 1))])
_obj(bm, GROUND, recalc=False)
finish("shears", arg("--out"), arg("--renders"), cull=True)
