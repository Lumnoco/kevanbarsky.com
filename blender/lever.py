"""SRAM Rival eTap AXS HRD shift-brake lever, modelled clean (no scan geometry ships).

Kevan's photogrammetry scan is only the ruler here. The lever is drawn in its own frame (x forward along the hood,
y outboard, z up, millimetres, origin near the blade pivot) and placed on the bike by the rigid frame fitted to the
scan (PCA of the scanned lever: rolled 21.8 degrees outboard on the flared bar, yawed 2.2 degrees).

Where each number comes from:
  - side outlines (hood top and belly, chin, blade front and rear edges, paddle outline): the silhouette of SRAM's
    side product photo (reference/stigmata/lever/sram-rival-d1/cleverleftsides.png), registered to the scan's side
    silhouette (6.6 px/mm, IoU 0.87); hood top nudged 1 mm toward the scan where the two disagree.
  - lateral widths of the hood and body: the scan, per station.
  - blade and paddle widths/thicknesses: ESTIMATES (the scan fuses blade and paddle); replace with caliper values.
  - blade pivot and paddle hinge: estimates, needed only for animation.
blender/tools/lever_scan_prep.py puts the scan in bike coordinates; blender/tools/lever_check.py measures this model
against it.
"""
import bmesh, math
from mathutils import Vector, Matrix

TAU = 2 * math.pi
# lever frame on the bike (left side), from the scan
ORIGIN = Vector((0.6192, 0.2113, 0.6506))
N = Vector((0.0357, 0.9279, 0.3712)).normalized()                 # outboard
EX = Vector((0.9994, -0.0331, -0.0133)); EX = (EX - N * EX.dot(N)).normalized()   # forward
EZ = EX.cross(N)                                                  # up

# ---- hood + body envelope ("head"), stations along x: outer surface of the rubber hood
TOP = [(-104, 7.8), (-100, 7.8), (-92, 6.5), (-80, 5.2), (-68, 4.0), (-60, 3.5), (-48, 3.9), (-40, 5.6), (-36, 7.5),
       (-32, 9.9), (-28, 13.5), (-24, 18.5), (-20, 25.0), (-16, 32.0), (-12, 36.5), (-8, 38.0), (-4, 38.3), (4, 38.3),
       (8, 37.2), (12, 34.0), (16, 30.0), (20, 25.5), (24, 20.5), (26.5, 16.5)]
BOT = [(-104, 4.0), (-100, -5.5), (-96, -12.5), (-92, -19.5), (-88, -26.5), (-84, -31.0), (-80, -33.5), (-76, -36.8),
       (-72, -39.0), (-68, -39.5), (-64, -39.2), (-60, -38.8), (-56, -38.2), (-52, -37.0), (-48, -35.5), (-44, -34.2),
       (-40, -32.5), (-36, -30.8), (-32, -29.0), (-28, -26.0), (-24, -24.0), (-20, -23.5), (-12, -22.7), (-4, -21.7),
       (0, -21.5), (4, -20.0), (8, -16.0), (12, -10.0), (16, -2.0), (20, 6.0), (24, 10.5), (26.5, 12.5)]
YLO = [(-104, -27.5), (-88, -28.5), (-72, -29.0), (-64, -28.6), (-60, -27.9), (-52, -26.7), (-44, -26.1), (-36, -25.2),
       (-28, -25.1), (-20, -25.0), (-12, -24.0), (-4, -22.4), (4, -21.4), (12, -19.3), (16, -18.1), (20, -16.0),
       (24, -11.9), (26.5, -9.0)]
YHI = [(-104, 12.5), (-88, 14.0), (-72, 14.8), (-64, 14.8), (-60, 14.5), (-52, 12.8), (-44, 10.6), (-36, 9.1),
       (-28, 9.2), (-20, 10.8), (-12, 12.7), (-4, 13.1), (4, 12.4), (12, 11.0), (16, 9.8), (20, 7.7), (24, 4.6),
       (26.5, 2.0)]
ET = [(-104, 2.6), (-60, 3.2), (-30, 3.0), (-12, 3.8), (10, 4.2), (26.5, 3.0)]      # section squareness, top half
EB = [(-104, 2.2), (-40, 2.2), (-20, 2.6), (10, 3.0), (26.5, 2.6)]                  # bottom half
RUBBER = 0.6                 # the hood stands this far outside the envelope, the body this far inside
HEM = (0.0, -4.6, 0.8)       # the hood's lower front edge over the body: z = -4.6 + 0.8 x (side view)

# ---- brake blade, stations down z: (z, rear x, front x, lateral half-width)
BLADE = [(-10, -13.0, 9.0, 11.0), (-15, -17.0, 7.6, 11.0), (-20, -20.0, 5.5, 10.8), (-25, -21.5, 3.8, 10.5),
         (-30, -14.2, 3.0, 10.2), (-35, -10.5, 3.0, 9.8), (-40, -8.0, 3.5, 9.5), (-45, -7.5, 4.0, 9.3),
         (-50, -7.8, 4.5, 9.2), (-55, -8.5, 4.8, 9.1), (-60, -8.8, 5.0, 9.0), (-70, -9.4, 4.8, 8.8),
         (-80, -10.0, 3.5, 8.5), (-90, -10.6, 2.0, 8.1), (-100, -11.2, 0.2, 7.6), (-110, -11.8, -1.2, 7.2),
         (-115, -11.8, -1.2, 7.0), (-120, -10.5, -0.5, 6.8), (-125, -8.0, 1.2, 6.3), (-130, -5.0, 4.5, 5.6),
         (-135, -1.5, 6.0, 4.2), (-138, 2.0, 5.5, 2.5)]
BLADE_Y = -6.2               # blade centre, lateral (the hood is centred about -6.5 in this frame)
# ---- shift lever: a separate full-length lever (SRAM service manual, reference/stigmata/lever/manual-shift-lever.png).
# Its arm nests in a channel in the back of the brake blade, from a hinge under the hood down to the paddle, a flat
# plate standing rearward of the blade with its broad face outboard. It moves with the blade under braking and
# swings about its top toward the bike's centreline to shift: about SHIFT_TRAVEL at the paddle (it only presses a
# button). PADDLE_GAP keeps the plate clear of the blade's rear edge. Plate outline in the side view (x, z).
PADDLE_GAP = 1.6
PADDLE_REAR = [(-13.0, -62.0), (-24.0, -70.0), (-29.5, -73.5), (-31.5, -77.0), (-31.8, -80.0), (-30.8, -90.0),
               (-29.6, -100.0), (-28.0, -103.5), (-24.0, -106.5), (-17.5, -110.5)]
PADDLE_Y = (0.3, 3.8)        # the scan puts the plate's face near the blade's outboard edge
ARM_Z = (-16.0, -113.0)      # arm from the hinge to the bottom of the paddle
ARM_HW = 3.2                 # arm half-width, lateral
CHANNEL = 3.2                # depth of the blade's rear channel
SHIFT_TRAVEL = 4.0           # mm inboard at the paddle
PIVOT = (2.0, BLADE_Y, -7.0)       # blade pivot, just below the hood's hem
HINGE = (-6.5, BLADE_Y, -16.0)     # shift lever hinge at the top of its arm, under the hood
SHIFT_DEG = math.degrees(math.atan2(SHIFT_TRAVEL, 85.0 + HINGE[2]))   # swing about the lever's fore-aft axis (paddle centre at z -85)

def cinterp(tab, x, col=1):
    """Smooth (Catmull-Rom) interpolation through a table of (x, value, ...) rows; x may run up or down."""
    if tab[0][0] > tab[-1][0]:
        tab = tab[::-1]
    n = len(tab)
    if x <= tab[0][0]:
        return tab[0][col]
    if x >= tab[-1][0]:
        return tab[-1][col]
    for i in range(n - 1):
        x0, y0, x1, y1 = tab[i][0], tab[i][col], tab[i + 1][0], tab[i + 1][col]
        if x0 <= x <= x1:
            lin = (y1 - y0) / (x1 - x0)
            m0 = (y1 - tab[i - 1][col]) / (x1 - tab[i - 1][0]) if i > 0 else lin
            m1 = (tab[i + 2][col] - y0) / (tab[i + 2][0] - x0) if i + 2 < n else lin
            h, t = x1 - x0, (x - x0) / (x1 - x0)
            return ((2 * t ** 3 - 3 * t ** 2 + 1) * y0 + (t ** 3 - 2 * t ** 2 + t) * h * m0
                    + (-2 * t ** 3 + 3 * t ** 2) * y1 + (t ** 3 - t ** 2) * h * m1)

def P(side, x, y, z):
    """Lever frame (mm) -> bike coordinates (m); side +1 is the left lever, -1 its mirror."""
    v = ORIGIN + (EX * x + N * y + EZ * z) * 0.001
    return Vector((v.x, side * v.y, v.z))

def D(side, x, y, z):
    v = EX * x + N * y + EZ * z
    return Vector((v.x, side * v.y, v.z))

def frame(side):
    """Rotation whose columns are the lever's forward, pivot (local Y) and up axes on the bike, right-handed."""
    ex, ez = D(side, 1, 0, 0), D(side, 0, 0, 1)
    y = D(side, 0, 1, 0) * (1 if side > 0 else -1)
    return Matrix((ex, y, ez)).transposed()

def head(x, grow=0.0):
    zt, zb = cinterp(TOP, x) + grow, cinterp(BOT, x) - grow
    zt = max(zt, zb + 1.0)
    ylo, yhi = cinterp(YLO, x) - grow, cinterp(YHI, x) + grow
    return (ylo + yhi) / 2, (yhi - ylo) / 2, (zt + zb) / 2, (zt - zb) / 2, cinterp(ET, x), cinterp(EB, x)

def head_y(x, z, flank, grow=0.0):
    """Lateral position of the head's surface at side-view point (x, z); flank +1 outboard, -1 inboard."""
    yc, hw, zc, hh, et, eb = head(x, grow)
    e = et if z >= zc else eb
    f = min(abs(z - zc) / hh, 0.999)
    return yc + flank * hw * (1 - f ** e) ** (1 / e)

def se(t, e):
    c, s = math.cos(t), math.sin(t)
    return math.copysign(abs(c) ** (2 / e), c), math.copysign(abs(s) ** (2 / e), s)

def loft(bm, rows):
    """rows: rings of Vectors, all the same length; ends closed with centre fans."""
    n = len(rows[0])
    vs = [[bm.verts.new(p) for p in r] for r in rows]
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    for ring in (vs[0], vs[-1]):
        c = bm.verts.new(sum((v.co for v in ring), Vector()) / n)
        for i in range(n):
            bm.faces.new((ring[i], ring[(i + 1) % n], c))

def head_rows(side, x0, x1, step, n, grow):
    rows, k = [], int(round((x1 - x0) / step))
    for i in range(k + 1):
        x = x0 + (x1 - x0) * i / k
        yc, hw, zc, hh, et, eb = head(x, grow)
        ring = []
        for j in range(n):
            t = TAU * j / n
            cy, cz = se(t, et if math.sin(t) >= 0 else eb)
            ring.append(P(side, x, yc + cy * hw, zc + cz * hh))
        rows.append(ring)
    return rows

def tube(bm, a, b, r, seg=10):
    d = (b - a).normalized()
    u = d.orthogonal().normalized(); v = d.cross(u)
    loft(bm, [[c + (u * math.cos(TAU * i / seg) + v * math.sin(TAU * i / seg)) * r for i in range(seg)] for c in (a, b)])

def ridge(bm, pts, nrm, half_w, h):
    """Low triangular ridge along a polyline lying on a surface (pts) with outward normals (nrm)."""
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        sd = t.cross(nrm[i]).normalized() * half_w
        k = 0.0 if i in (0, len(pts) - 1) else 1.0            # fade out at both ends
        rows.append([bm.verts.new(q) for q in (p - sd - nrm[i] * 0.0002, p + nrm[i] * h * k - nrm[i] * 0.0002 * (1 - k),
                                               p + sd - nrm[i] * 0.0002)])
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((a[1], a[2], b[2], b[1]))

def chaikin(pts, it=2):
    for _ in range(it):
        out = []
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            out += [(0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]), (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])]
        pts = out
    return pts

def inside(poly, x, z):
    c = False
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
            c = not c
    return c

def hem_z(x):
    return HEM[1] + HEM[2] * (x - HEM[0])

def build_hood(bm, side):
    t = bmesh.new()
    loft(t, head_rows(side, -104.0, 26.5, 2.0, 40, RUBBER))
    # cut the sleeve open along the hem so the glossy body shows below it at the front, then close the cut
    no = D(side, HEM[2], 0, -1).normalized()
    res = bmesh.ops.bisect_plane(t, geom=t.verts[:] + t.edges[:] + t.faces[:], plane_co=P(side, HEM[0], 0, HEM[1]),
                                 plane_no=no, clear_outer=True)
    cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.triangle_fill(t, use_beauty=True, edges=cut)
    # diagonal grip ribs on both flanks (SRAM's hood texture), as low ridges following the surface. They lean up and
    # rearward at 55 degrees and fill a band below the smooth nose cap and above a V-shaped lower edge (side photo).
    tan = math.tan(math.radians(55))
    def upper(x):
        return min(cinterp(TOP, x) - 3.5, 12.5 + (20.0 - x) * 0.32)
    def lower(x):
        lo = 11.5 + (x - 20.0) * 0.553 if x > -37.0 else -20.0 + (-37.0 - x) * 0.30
        return max(lo, hem_z(x) + 2.0)
    for flank in (1, -1):
        c = -95.0
        while c < 45.0:
            pts, nrm = [], []
            for i in range(-12, 16):
                z = i * 2.2
                x = c - z / tan
                if not (-78.0 <= x <= 20.0 and lower(x) <= z <= upper(x)):
                    continue
                y = head_y(x, z, flank, RUBBER)
                fx = (head_y(x + 0.5, z, flank, RUBBER) - head_y(x - 0.5, z, flank, RUBBER))
                fz = (head_y(x, z + 0.5, flank, RUBBER) - head_y(x, z - 0.5, flank, RUBBER))
                pts.append(P(side, x, y, z))
                nrm.append(D(side, -fx * flank, flank, -fz * flank).normalized())
            if len(pts) >= 3:
                ridge(t, pts, nrm, 0.0005, 0.00035)
            c += 3.3
    me_tmp = __import__("bpy").data.meshes.new("tmp_hood")
    t.to_mesh(me_tmp); t.free()
    bm.from_mesh(me_tmp)
    __import__("bpy").data.meshes.remove(me_tmp)

def build_body(bm, side):
    loft(bm, head_rows(side, -30.0, 26.5, 2.0, 32, -RUBBER))
    # pivot pin, showing as a round head on each side of the body
    x, _, z = PIVOT
    tube(bm, P(side, x, head_y(x, z, -1, -RUBBER) - 0.5, z), P(side, x, head_y(x, z, 1, -RUBBER) + 0.5, z), 0.0024, 16)

def sstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)

def arm_rear(z):
    """Rear edge of the blade where the shift arm runs; above the blade's waist the arm carries straight on up."""
    return cinterp(BLADE, z, 1) if z <= -40 else -8.2 + (z + 40) * 0.02

def build_blade(bm, side, n=32, step=2.5):
    rows, z = [], BLADE[0][0]
    while z >= BLADE[-1][0] - 1e-6:
        xr, xf, hw = cinterp(BLADE, z, 1), cinterp(BLADE, z, 2), cinterp(BLADE, z, 3)
        xm, hl = (xr + xf) / 2, max((xf - xr) / 2, 1.2)
        groove = sstep(-30, -40, z) * sstep(-124, -114, z) * min(CHANNEL, hl * 1.1)     # channel for the shift arm
        ring = []
        for i in range(n):
            cx, cy = se(TAU * i / n, 2.6)
            x = xm + cx * hl
            if cx < 0:
                x += groove * sstep(0.66, 0.44, abs(cy))
            ring.append(P(side, x, BLADE_Y + cy * hw, z))
        rows.append(ring)
        z -= step
    loft(bm, rows)

def build_paddle(bm, side):
    front = [(cinterp(BLADE, z, 1) - PADDLE_GAP, z) for z in (-111.5, -104.0, -96.0, -88.0, -80.0, -72.0, -65.0, -59.0)]
    poly = chaikin(PADDLE_REAR + front, 2)
    y0, y1 = PADDLE_Y
    b = 0.5                                                   # edge bevel, mm
    cx, cz = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    inset = [(cx + (x - cx) * 0.97, cz + (z - cz) * 0.97) for x, z in poly]
    rings = [[P(side, x, y, z) for x, z in pl] for pl, y in ((inset, y0), (poly, y0 + b), (poly, y1 - b), (inset, y1))]
    loft(bm, rings)
    # the arm: nested in the blade's channel, standing a little proud of it; prouder along the plate so they join
    rows, n, k = [], 16, 28
    for i in range(k + 1):
        z = ARM_Z[0] + (ARM_Z[1] - ARM_Z[0]) * i / k
        proud = 1.0 + 1.6 * sstep(-52, -60, z)
        xr_, xf_ = arm_rear(z) - proud, arm_rear(z) + CHANNEL - 0.5
        hw = min(ARM_HW, 0.42 * cinterp(BLADE, z, 3) - 0.4) * (0.6 + 0.4 * sstep(0, 0.1, min(i, k - i) / k))
        ring = []
        for j in range(n):
            cx_, cy_ = se(TAU * j / n, 3.5)
            ring.append(P(side, (xr_ + xf_) / 2 + cx_ * (xf_ - xr_) / 2, BLADE_Y + cy_ * hw, z))
        rows.append(ring)
    loft(bm, rows)
    # a web behind the blade's rear face carries the plate from the arm (1 mm clear of the blade)
    rows = []
    for i in range(13):
        z = -62.0 - 47.0 * i / 12
        xc, f = arm_rear(z) - 1.9, 0.5 + 0.5 * sstep(0, 0.12, min(i, 12 - i) / 12)
        ring = []
        for j in range(12):
            cx_, cy_ = se(TAU * j / 12, 4.0)
            ring.append(P(side, xc + cx_ * 0.9, -2.75 + cy_ * 3.75 * f, z))
        rows.append(ring)
    loft(bm, rows)
    tube(bm, P(side, -21.0, y0 + 0.2, -79.0), P(side, -21.0, y0 - 1.2, -79.0), 0.0016, 12)      # function button, inboard face
    # grip ribs on the outboard face
    a = math.radians(-25)
    dx, dz = math.cos(a), math.sin(a)
    for k in range(-4, 6):
        ox, oz = cx - dz * 4.2 * k, cz + dx * 4.2 * k
        ss = [s * 0.5 for s in range(-60, 61) if inside(poly, ox + dx * s * 0.5, oz + dz * s * 0.5)]
        if len(ss) > 12:
            s0, s1 = min(ss) + 2.5, max(ss) - 2.5
            pts = [P(side, ox + dx * (s0 + (s1 - s0) * i / 4), y1, oz + dz * (s0 + (s1 - s0) * i / 4)) for i in range(5)]
            ridge(bm, pts, [D(side, 0, 1, 0)] * 5, 0.0006, 0.0004)

def build(B, side, tag):
    """Add one lever to the build's meshes. Returns (blade pivot, paddle hinge) in bike coordinates."""
    build_hood(B("Hoods", "hood"), side)
    build_body(B("LeverBody", "carbon"), side)
    build_blade(B(f"BrakeLever_{tag}", "lever_blade"), side)
    build_paddle(B(f"ShiftPaddle_{tag}", "paddle"), side)
    return P(side, *PIVOT), P(side, *HINGE)
