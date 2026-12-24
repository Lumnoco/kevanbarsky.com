"""Modern 8 1/2 inch dressmaking shears (KEV-553), after a Japanese 5000-series pattern, unmarked: satin stainless blades with a wide
ground bevel, one-piece soft black moulded handles, knurled pivot washer with a domed cap (nut side underneath).
Outlines traced from the maker's straight-on photo, scaled to 216 mm overall; thicknesses are estimates (no edge-on photo found).
Lying closed on the desk, front face up: blades along +x, the cutting line is x, z is up, pivot at the origin. Round thumb bow at -y,
long finger bow at +y (a right-handed pair). FRONT_UP = False turns it over (finger bow to -y, nut side up). Units mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils import Matrix
from mathutils.geometry import delaunay_2d_cdt
FRONT_UP = True
STEEL = mat("steel", "aeaaa2", metal=1.0, rough=0.38); GROUND = mat("ground", "aab0b8", metal=1.0, rough=0.25)
NICKEL = mat("nickel", "d0ccc2", metal=1.0, rough=0.27); DARK = mat("well", "23221f", metal=0.4, rough=0.65)
SOFT = dull(mat("prism", "0b0b0c", rough=0.55), 0.22); LIP = dull(mat("grip", "0b0b0c", rough=0.4), 0.28)
# ---- photo pixels (maker's picture, 1300 px) -> mm: pivot at (557, 798), tip at (47, 818), 1214 px = 216 mm
S = 216 / 1214; TH = -math.atan2(-20, -510)
def mm(px, py): u, v = px - 557, 798 - py; return ((u * math.cos(TH) - v * math.sin(TH)) * S, (u * math.sin(TH) + v * math.cos(TH)) * S)
HALF, FIELD, T = 5.6, 4.6, 2.6                                   # handle: highest lip and flat face above mid-plane; one blade's thickness
MID = -0.1 + HALF                                                # both handles sit on the desk; blades meet at this height

# ---- blades: top one (runs to the thumb bow) z MID..MID+T, under one (to the finger bow) MID-T..MID
# each blade as three runs in photo pixels: spine (tip -> into the handle), back (handle -> where the grind starts), cutting edge
def P(s): return [tuple(map(float, p.split(","))) for p in s.split()]
SPINE_T = P("47,819 82,829.5 120,837 170,843 245,847 320,847 410,843 515,840 565,836 605,831 630,815 665,785 702,745 732,709")
BACK_T = P("760,665 730,640 690,671 652,712 615,739 565,751 515,754")
EDGE_T = P("47,819 57,815 75,806 120,793 195,780 270,775 345,770 410,764 515,754")
RIDGE_T = P("47,819.3 75,825 120,833.5 195,813 270,806 345,802 410,799 452,797 485,787 502,773 515,754")
SPINE_U = P("47,818 57,813 70,797 95,787 145,780 245,770 320,765 410,760 515,751 580,750 640,749 700,742 740,734 766,730")
BACK_U = P("765,778 740,806 690,830 650,835 580,838 515,842")
EDGE_U = P("47,818 80,826 120,833 170,840 245,846 320,848 410,845 515,842")
RIDGE_U = P("47,817.6 75,808 120,801 195,796 270,801 345,804 410,806 452,809 485,818 502,830 515,842")
def spline(px, step=2.0):
    """A smooth run through measured points (Catmull-Rom), in mm."""
    q = [Vector(mm(*p)) for p in px]; q = [q[0] * 2 - q[1]] + q + [q[-1] * 2 - q[-2]]; out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        L = (c - b).length; n = max(1, round(L / step)); m1, m2 = (c - a) / 2, (d - b) / 2
        m1, m2 = (m * min(1, L / (m.length or 1)) for m in (m1, m2))           # no loops where the spacing changes
        for i in range(n):
            t = i / n; out.append(tuple(b * (2 * t**3 - 3 * t * t + 1) + m1 * (t**3 - 2 * t * t + t) + c * (3 * t * t - 2 * t**3) + m2 * (t**3 - t * t)))
    return out + [tuple(q[-2])]
def at_x(line, x):
    if x <= line[0][0]: return line[0][1]
    for (a, b), (c, d) in zip(line, line[1:]):
        if a <= x <= c: return b + (d - b) * (x - a) / ((c - a) or 1)
    return line[-1][1]
def inside(p, poly):
    x, y = p; n = False
    for (a, b), (c, d) in zip(poly, poly[1:] + poly[:1]):
        if (b > y) != (d > y) and x < a + (c - a) * (y - b) / (d - b): n = not n
    return n
def taper(x): return T if x < 25 else max(1.15, T - (T - 1.15) * (x - 25) / 66)     # full thickness at the pivot, thinner to the tip (mm)
def blade(spine, back_run, edge, ridge, up):
    """One blade: flat face with its wide ground bevel, seen from above for the top one, from below for the under one."""
    E = sorted(spline(edge)); R = sorted(spline(ridge))
    xs = sorted({round(p[0], 3) for p in E + R})
    ep = [(x, at_x(E, x)) for x in xs]; rp = [(x, at_x(R, x)) for x in xs]
    round_ = spline(spine) + spline(back_run)                             # xs run pivot -> tip
    flat = round_ + rp[1:-1]; full = round_ + ep[1:-1]
    face = lambda x: MID + taper(x) if up else MID - taper(x)
    back = MID + 0.01 if up else MID - 0.01
    def poly(pts, zf, m, facing):
        bm = bmesh.new(); vs = [bm.verts.new((x, y, zf(x))) for x, y in pts]; f = bm.faces.new(vs); bm.normal_update()
        if f.normal.z * facing < 0: f.normal_flip()
        bmesh.ops.triangulate(bm, faces=bm.faces); return _obj(bm, m, angle=30, recalc=False)
    d = 1 if up else -1
    poly(flat, face, STEEL, d)
    drop = lambda x: taper(x) - 0.55                                        # edge stands 0.55 mm proud of the inner face
    bm = bmesh.new(); a = [bm.verts.new((x, y, face(x))) for x, y in rp]; b = [bm.verts.new((x, y, face(x) - d * drop(x))) for x, y in ep]
    for i in range(len(xs) - 1):
        f = bm.faces.new((a[i], b[i], b[i + 1], a[i + 1])); f.normal_update()
        if f.normal.z * d < 0: f.normal_flip()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001); _obj(bm, GROUND, angle=30, recalc=False)
    # inner face, then the walls round the whole outline
    poly(full, lambda x: back, STEEL, -d)
    def wall(pts, top):
        area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(full, full[1:] + full[:1]))
        bm = bmesh.new()
        for p, q in zip(pts, pts[1:]):
            vs = [bm.verts.new((p[0], p[1], back)), bm.verts.new((q[0], q[1], back)), bm.verts.new((q[0], q[1], top(q[0]))), bm.verts.new((p[0], p[1], top(p[0])))]
            f = bm.faces.new(vs); f.normal_update(); n = Vector((q[1] - p[1], p[0] - q[0], 0)) * (1 if area > 0 else -1)
            if f.normal.dot(n) < 0: f.normal_flip()
        _obj(bm, STEEL, angle=60, recalc=False)
    wall(round_ + [ep[0]], face)
    wall(ep, lambda x: face(x) - d * drop(x))
blade(SPINE_T, BACK_T, EDGE_T, RIDGE_T, True); OVER = PARTS[:]; blade(SPINE_U, BACK_U, EDGE_U, RIDGE_U, False)

# ---- handles: one soft moulding each, shaped by distance from its outline and its opening
THUMB = P("925,417 955,410 976,410 995,418 1022,439 1042,460 1059,483 1072,507 1084,537 1087,560 1083,571 1072,583 1045,599 999,620 948,635 943,645 946,651 943,656.6 920,656.6 912,646 904,644 887,646 865,651 840,659 808,671 776,689 747,705 732,710 722,702 704,686 689,666 698,652 752,588 815,494 846,461 865,446 890,431")
THUMB_HOLE = P("914,452 943,455 959,462 972,471 982,483 992,505 995,522 994,541 990,554 981,570 970,582 957,591 930,601 897,604 869,600 857,589 849,551 848,530 849,520 853,504 868,480 893,458")
FINGER = P("943,658.4 949,666 958,671 968,671 1045,654 1156,625 1172,622 1191,622 1218,631 1241,651 1249,664 1255,681 1256,710 1252,725 1244,741 1213,777 1179,802 1131,827 1081,848 1023,867 943,884 881,890 817,890 791,885 775,878 747,859 723,848 694,840 653,836 653,816 663,798 688,771 719,745 732,736 748,727 800,710 902,686 917,675 920,658.4")
FINGER_HOLE = P("1158,654 1177,654 1198,665 1209,680 1214,695 1213,718 1208,729 1184,758 1163,773 1095,807 1021,834 961,848 914,855 874,858 833,857 803,849 787,834 779,802 783,775 791,763 801,755 830,744 846,741 937,727 991,714 1047,694 1102,676")
def smooth(pts, step, passes):
    """Even points along a closed outline, lightly smoothed so tracing jitter doesn't show."""
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        a, b = Vector(a), Vector(b); n = max(1, round((b - a).length / step)); out += [a.lerp(b, i / n) for i in range(n)]
    for _ in range(passes): out = [(out[i - 1] + out[i] * 2 + out[(i + 1) % len(out)]) / 4 for i in range(len(out))]
    return out
def seg_d(p, a, b):
    ab = b - a; t = max(0, min(1, (p - a).dot(ab) / (ab.length_squared or 1))); return (p - a - ab * t).length
def dist(p, loop): return min(seg_d(p, a, b) for a, b in zip(loop, loop[1:] + loop[:1]))
def rnd_(d, R): k = 1 - min(max(d, 0), R) / R; return math.sqrt(max(0, 1 - k * k))
def handle(out_px, hole_px, collar, peak, entry):
    O = smooth([mm(*p) for p in out_px], 0.9, 6); H = smooth([mm(*p) for p in hole_px], 0.9, 24)
    ent = [Vector(mm(*p)) for p in entry]                                  # the end face the steel goes into: crisper
    W = collar                                                            # raised lip round the opening, shallow groove, flat face
    lip_h = curve([(0, 1.5), (0.45, peak - 0.85), (1.05, peak - 0.2), (1.8, peak), (W - 1.0, FIELD + 0.45), (W, FIELD - 0.2), (W + 1.2, FIELD)])
    def height(p):
        do, dh = dist(p, O), dist(p, H)
        k = max(0, min(1, (min(seg_d(p, a, b) for a, b in zip(ent, ent[1:])) - 0.5) / 2.5))
        e, R = 3.3 + (1.7 - 3.3) * k, 1.3 + (3.4 - 1.3) * k
        return e + (lip_h(dh)[0] - e) * rnd_(do, R)
    pts = [p for p in O] + [p for p in H]; nb = len(pts)
    lines = {0.3, 0.75, 1.35, 2.2}
    def offsets(loop, ds, other):
        area = sum(a.x * b.y - b.x * a.y for a, b in zip(loop, loop[1:] + loop[:1]))
        for d in ds:
            for i in range(len(loop)):
                t = (loop[(i + 1) % len(loop)] - loop[i - 1]).normalized(); n = Vector((-t.y, t.x)) * (1 if area > 0 else -1)
                if other: n = -n
                q = loop[i] + n * d
                if inside(q, [tuple(v) for v in O]) and not inside(q, [tuple(v) for v in H]) and dist(q, loop) > d * 0.93 and dist(q, O if other else H) > 0.18 and all((q - r).length > 0.22 for r in pts[nb:]): pts.append(q)
    offsets(H, [0.2, 0.45, 0.75, 1.1, 1.8, 2.6, collar - 1.0, collar - 0.5, collar, collar + 0.6, collar + 1.2], True)
    offsets(O, [0.3, 0.8, 1.6, 2.6, 3.4], False)
    lo = Vector((min(p.x for p in O), min(p.y for p in O))); hi = Vector((max(p.x for p in O), max(p.y for p in O)))
    Ot, Ht = [tuple(v) for v in O], [tuple(v) for v in H]
    y = lo.y
    while y < hi.y:
        x = lo.x
        while x < hi.x:
            q = Vector((x, y))
            if inside(q, Ot) and not inside(q, Ht) and dist(q, O) > 3.8 and dist(q, H) > 1.2 and all((q - r).length > 1.1 for r in pts[nb:]): pts.append(q)
            x += 1.8
        y += 1.8
    nO, nH = len(O), len(H)
    edges = [(i, (i + 1) % nO) for i in range(nO)] + [(nO + i, nO + (i + 1) % nH) for i in range(nH)]
    V, E, F, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
    F = [f for f in F if (lambda c: inside(c, Ot) and not inside(c, Ht))(tuple(sum((V[i] for i in f), Vector((0, 0))) / 3))]
    hs = [height(v) for v in V]; dh = [dist(v, H) for v in V]
    def normal(q, s, e=0.3):                                             # shade from the height itself, not from the triangles
        x, y = q; g = Vector(((height(Vector((x + e, y))) - height(Vector((x - e, y)))) / (2 * e), (height(Vector((x, y + e))) - height(Vector((x, y - e)))) / (2 * e)))
        if g.length > 2.5: g *= 2.5 / g.length
        return Vector((-g.x, -g.y, s)).normalized()
    for s in (1, -1):
        for lip in (False, True):
            bm = bmesh.new(); vs = [bm.verts.new((v.x, v.y, MID + s * h)) for v, h in zip(V, hs)]
            for f in F:
                if (sum(dh[i] for i in f) / 3 < collar) != lip: continue
                face = bm.faces.new([vs[i] for i in f]); face.normal_update()
                if face.normal.z * s < 0: face.normal_flip()
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
            o = _obj(bm, LIP if lip else SOFT, angle=50, recalc=False)
            o.data.normals_split_custom_set_from_vertices([normal((v.co.x, v.co.y), s) for v in o.data.vertices])
    for loop, hole in ((O, False), (H, True)):                             # side walls: one soft swell from face to face
        area = sum(a.x * b.y - b.x * a.y for a, b in zip(loop, loop[1:] + loop[:1])); hl = [height(p) for p in loop]; rings = []
        ns = []
        for i in range(len(loop)):
            t = (loop[(i + 1) % len(loop)] - loop[i - 1]).normalized(); ns.append(Vector((t.y, -t.x)) * (1 if area > 0 else -1) * (-1 if hole else 1))   # out of the plastic
        steps = [1, 0.7, 0.35, 0, -0.35, -0.7, -1]; swell = 0.3
        for t in steps: rings.append([(p.x + n.x * swell * (1 - t * t), p.y + n.y * swell * (1 - t * t), MID + t * h) for p, n, h in zip(loop, ns, hl)])
        bm = bmesh.new(); R = [[bm.verts.new(q) for q in r] for r in rings]
        for a, b in zip(R, R[1:]):
            for i in range(len(loop)):
                j = (i + 1) % len(loop); face = bm.faces.new((a[i], a[j], b[j], b[i])); face.normal_update()
                if Vector((face.normal.x, face.normal.y)).dot(ns[i] + ns[j]) < 0: face.normal_flip()
        o = _obj(bm, LIP if hole else SOFT, angle=180, recalc=False); n = len(loop)
        o.data.normals_split_custom_set_from_vertices([Vector((ns[k % n].x, ns[k % n].y, 0.4 * steps[k // n])).normalized() for k in range(n * len(steps))])     # meets the faces' own shading at both edges
n0 = len(PARTS); handle(THUMB, THUMB_HOLE, 5.2, HALF, [(689, 666), (704, 686), (722, 702), (732, 710)])
OVER += PARTS[n0:]
handle(FINGER, FINGER_HOLE, 3.9, HALF - 0.2, [(653, 816), (663, 798), (688, 771), (719, 745)])

# ---- pivot: coin-edged washer both sides; domed cap in front, ringed nut with a centre punch behind
def washer(axis, z):
    f = frame(axis, (0, 0, z)); n = 56; bm = bmesh.new(); R = []
    for r, w, rib in ((6.35, -0.05, 0), (6.3, 0.45, 0), (6.0, 0.72, 1), (4.75, 0.82, 1), (4.45, 0.55, 0), (4.0, 0.55, 0)):
        R.append([bm.verts.new(f(r * math.cos(TAU * i / (2 * n)), r * math.sin(TAU * i / (2 * n)), w - (0.24 if rib and i % 2 else 0))) for i in range(2 * n)])
    for a, b in zip(R, R[1:]):
        for i in range(2 * n): j = (i + 1) % (2 * n); bm.faces.new((a[i], a[j], b[j], b[i]))
    _obj(bm, NICKEL, angle=25, recalc=False)
n0 = len(PARTS); washer("+z", MID + T); OVER += PARTS[n0:]; washer("-z", MID - T); n0 = len(PARTS)
lathe("+z", (0, 0, MID + T), [(4.3, 0), (4.15, 1.15), (3.85, 1.6), (3.0, 1.98), (1.7, 2.24), (0, 2.32)], NICKEL, 48, 40); OVER += PARTS[n0:]
nut = lathe("-z", (0, 0, MID - T), [(4.3, 0), (4.2, 0.85), (3.85, 1.15), (2.7, 1.15), (2.45, 0.75), (2.1, 0.75), (1.85, 1.25), (1.0, 1.25), (0.7, 0.8), (0, 0.8)], NICKEL, 48, 30)
disc("-z", (0, 0, MID - T - 0.8), 0.45, 0.12, DARK, 0.05, 20)
cut(nut, box(-2.85, -2.15, -5, 5, MID - T - 3, MID - T - 0.45, DARK, 0))        # the screwdriver slot, cut beside the centre

if not FRONT_UP:                                                    # turned over about the cutting line, back onto the desk
    lo = min((o.matrix_world @ v.co).z for o in PARTS for v in o.data.vertices); hi = max(v.co.z for o in PARTS for v in o.data.vertices)
    for o in PARTS: o.data.transform(Matrix.Translation((0, 0, lo + hi)) @ Matrix.Rotation(math.pi, 4, "X"))
jx, jy = mm(712, 690)
# the two halves turn on the pivot (KEV-557): `over` ends in the round thumb bow, `under` in the long finger bow
finish("shears", arg("--out"), arg("--renders"), cull=True, groups={"over": (OVER, (0, 0, 0), None), "under": ([o for o in PARTS if o not in OVER], (0, 0, 0), None)}, views=(("top", (0, -0.001, 1)), ("site", (0.0, -0.62, 0.78)), ("side", (0.05, -1, 0.1)), ("pivot", (0.15, -0.55, 0.8), (0, 0, 8), 17),
    ("joint", (-0.1, -0.5, 0.8), (jx, jy, 7), 24), ("under", (0, -0.001, -1)), ("low", (-0.7, -0.6, 0.35)), ("bows", (-0.05, -0.35, 0.9), (-90, -25, 8), 46), ("nut", (0.1, -0.3, -0.95), (0, 0, 2), 11), ("tip", (0.1, -0.35, 0.9), (68, 0, 6), 24)))
