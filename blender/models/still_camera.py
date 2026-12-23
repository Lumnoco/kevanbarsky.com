"""Medium-format SLR after the Mamiya 645 Pro with the AE prism finder FE401. No brand marks.

  blender -b -P blender/models/still_camera.py -- --out OUT.glb [--renders DIR]
Dimensions (mm) measured off side/front/top photos, scaled by the lens's 70 mm diameter.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from mathutils import Matrix

BODY = mat("satin", "1d1e20", rough=0.36)                       # satin black paint, close to smooth (see grain.ts)
PRISM = mat("satin2", "222326", rough=0.33)
RUBBER = mat("rubber", "17181a", rough=0.62)                    # the seam only
GRIP = mat("grip", "17181a", rough=0.55)                        # dials, buttons, grip rings: smooth, no grain
LENS = mat("lens", "242528", rough=0.4)                         # lens barrel: next to no texture (see grain.ts)
CHROME = mat("chrome", "d5d7da", metal=1, rough=0.2)
GLASS = mat("glass", "0a0713", rough=0.04, coat=1.0)
CLEAR, OPTIC = lens_glass()
SLEEVE = mat("sleeve", "25272a", rough=0.6)                      # paler ring edges down inside the lens
WHITE = mat("white", "e9e9e6", rough=0.6)
ORANGE = mat("orange", "e8a33a", rough=0.6)
BLUE = mat("blue", "33508f", rough=0.42)

GREY = mat("grey", "8d9094", rough=0.55)
GOLD = mat("gold", "d9b45a", metal=1, rough=0.25)
STEEL = mat("steel", "9da0a4", metal=1, rough=0.38)
RED = mat("red", "a8231c", rough=0.3)
GREEN = mat("green", "3f9d57", rough=0.6)
FONT = "blender/fonts/Barlow-Medium.ttf"
WELL = mat("well", "08090a", rough=0.8)

def stadium(w, h, seg=8): return rrect(w, h, min(w, h) / 2 - 0.01, seg)
def dshape(w, h, flip=1):
    """Thumb scoop: square-ish at one end, round at the other (flip picks which)."""
    r = h / 2 - 0.05; q = 3.2; out = []
    for cx, cy, rr, a0 in ((w / 2 - r, h / 2 - r, r, 0), (-w / 2 + q, h / 2 - q, q, 90), (-w / 2 + q, -h / 2 + q, q, 180), (w / 2 - r, -h / 2 + r, r, 270)):
        for i in range(9): a = math.radians(a0 + 90 * i / 8); out.append((flip * (cx + rr * math.cos(a)), cy + rr * math.sin(a)))
    return out

# ---- body and film back
# The 645 Pro's body: pinched at the waist, flaring at the foot, soft front corners. Measured off the review's side view.
front_y = curve([(0, -64.5), (26, -64.5), (34, -62.6), (46, -60.4), (60, -60.8), (76, -62), (88, -62)])
left_x = curve([(0, 50.5), (24, 50.5), (31, 48.5), (88, 48.5)])
def body_ring(z, inset):
    y0, y1, x0, x1 = front_y(z)[0] + inset, 5.2 - inset, -48.5 + inset, left_x(z)[0] - inset
    pts = []
    for cx, cy, r, a0 in ((x1, y1, 1.5, 0), (x0, y1, 1.5, 90), (x0, y0, 8, 180), (x1, y0, 8, 270)):
        r = max(r - inset, 0.4); ox = cx - r if cx > 0 else cx + r; oy = cy - r if cy > 0 else cy + r
        for i in range(9): a = math.radians(a0 + 90 * i / 8); pts.append((ox + r * math.cos(a), oy + r * math.sin(a), z))
    return pts
q = [math.radians(90 * i / 5) for i in range(6)]
body = loft([body_ring(5 - 5 * math.cos(a), 5 - 5 * math.sin(a)) for a in q] + [body_ring(5 + 78 * i / 26, 0) for i in range(1, 26)]
            + [body_ring(83 + 5 * math.sin(a), 5 - 5 * math.cos(a)) for a in q], BODY)
cut(body, scoop("+x", (48.5, -48.6, 34), stadium(12.2, 6.9), 0.9, BODY, slope=0.95),
    scoop("+x", (48.5, -49.9, 47), stadium(9.4, 9.3), 1.0, BODY, slope=0.9))
back = hull([(x, y, z) for x, y in ((-48.5, 6.2), (48.5, 6.2), (48.5, 62), (-43, 62), (-48.5, 53)) for z in (0.5, 88)], BODY, 4.5, 4)
cut(back, scoop("+x", (48.5, 28.5, 61.5), dshape(31, 19), 2.6, BODY), scoop("-x", (-48.5, 27, 62), dshape(31, 19, -1), 2.6, BODY))
box(-46.5, 46.5, 4, 8, 2, 86, RUBBER, 0)                      # the seam between them
door = box(-46, 46, 60, 65, 6, 80, PRISM, 1.6)                  # film back door, with the memo clip in its sunken panel
cut(door, scoop("+y", (0, 65, 43), rrect(62, 46, 4), 1.4, PRISM, slope=0.96))
for u, v, w, h in ((-15.5, 0, 3, 31), (0, -14, 28, 3), (0, 14, 28, 3), (15.5, 0, 3, 31)): prism("+y", (u, 63.4, 43 + v), rrect(w, h, 0.8), 1.3, PRISM, 0.3)
prism("+y", (0, 63.4, 43), rrect(28, 25, 1), 0.35, GRIP, 0.1)
for i in range(7): box(48.2, 48.75, 12 + i * 6.6, 15.1 + i * 6.6, 2.7, 3.2, GREY, 0)

CUSHION = mat("cushion", "151617", rough=0.5)                  # the eyepiece: smooth rubber, no grain on the site

# ---- prism finder
CX = 2                                                         # the finder sits a little to one side
# After photos of the FE401: an upright skirt, side faces leaning in to a crisp crease that climbs from the front corners to the neck,
# and a gently arched top. The first row is the front plate's own outline, so the two run together with only a thin seam.
#               y    skirt half-width, crease half-width, seam z, crease z, crown z, foot z, crease softness
shape = curve([(-54, 37.5, 36.3, 100.5, 106.6, 109, 86.5, 1.2), (-48, 37.5, 35.4, 100.5, 108.4, 112.4, 86.5, 1.3), (-30, 37.5, 32.4, 100.5, 113.2, 120.4, 86.5, 1.7),
               (-12, 37.5, 28.9, 100.5, 118.4, 127, 86.5, 2.4), (0, 37.5, 26.9, 100.5, 121.6, 129.8, 86.5, 3), (2, 37.2, 26.6, 100.4, 122, 130.1, 86.6, 3.2),
               (4.5, 34, 26.3, 100.3, 122.5, 130.5, 87.6, 3.4), (7, 30, 26, 100.2, 123, 130.8, 88.8, 4.5), (10, 27.9, 25.8, 100, 123.4, 131, 89.2, 4.5), (14, 27.2, 25.7, 99.8, 123.8, 131.2, 89.2, 4.5),
               (24, 27, 25.6, 99.5, 123.4, 131.2, 89.2, 4.5), (34, 27, 25.5, 99.5, 121.6, 130.6, 89.2, 4.5), (47, 27, 25.4, 99.5, 118.3, 127.6, 89.2, 4.5), (62, 26.8, 25.2, 99.5, 116.2, 122.6, 89.2, 4.5)])
MODE, EV = (13.7, 34.2), (-11.7, 35)                           # the two dials on top
def finder_ring(y, inset=0):
    wb, wc, zs, zc, zt, z0, soft = shape(y); wb -= inset; wc -= inset; zc -= inset; zt -= inset; z0 += inset
    arch = lambda x: zt - (zt - zc) * (x / wc) ** 2.2
    P = [(0, z0), (wb, z0), (wb, zs), (wc, zc), (wc - soft, arch(wc - soft))]; half = [(0, z0)]
    for k, d, n in ((1, 1.2, 2), (2, 0.8, 2), (3, soft, 6)):    # round each corner with a small curve
        A, C, D = Vector(P[k - 1]), Vector(P[k]), Vector(P[k + 1])
        a = C + (A - C).normalized() * min(d, (A - C).length * 0.49); b = D if k == 3 else C + (D - C).normalized() * min(d, (D - C).length * 0.49)
        for i in range(n + 1): t = i / n; half.append(tuple(a * (1 - t) ** 2 + C * 2 * t * (1 - t) + b * t * t))
    half += [((wc - soft) * (1 - i / 11), arch((wc - soft) * (1 - i / 11))) for i in range(1, 12)]
    out = [(CX + x, y, z) for x, z in half] + [(CX - x, y, z) for x, z in half[-2:0:-1]]
    def dish(q):                                               # the crown swells under the ribbed dial and dips to seat the lower one
        r = math.hypot(q[0] - EV[0], y - EV[1]); t = min(max((16 - r) / 6, 0), 1); t = t * t * (3 - 2 * t)
        if q[2] > 118: q = (q[0], y, q[2] + (max(q[2], 130) - q[2]) * t)
        r = math.hypot(q[0] - MODE[0], y - MODE[1]); t = min(max((17 - r) / 6.5, 0), 1); t = t * t * (3 - 2 * t)
        return (q[0], y, q[2] + (min(q[2], 127.3) - q[2]) * t) if q[2] > 118 else q
    return [dish(q) for q in out]
def visor_ring(inset, y=None, k=1.0):
    """Front plate: the finder's first outline carried forward. y None = on its nearly flat face, which rolls back a little at the top."""
    out = []
    for x, _, z in finder_ring(-54):
        x = CX + (x - CX) * k * (1 - inset / 37.5); z = 98.5 + (z - 98.5) * k * (1 - inset / 12)
        out.append((x, y if y is not None else -67 + 0.012 * max(z - 96, 0) ** 2, z))
    return out
def edge(a): return [(x, y + 2 * (1 - math.sin(a)), z) for x, y, z in visor_ring(2 * (1 - math.cos(a)))]
loft([visor_ring(2, None, k) for k in (0.05, 0.35, 0.7)] + [edge(math.radians(90 - 18 * i)) for i in range(6)] + [visor_ring(0, -54.6), visor_ring(0.5, -54.3), visor_ring(0.5, -53)], PRISM)
steps = [-53.7 + 5.37 * i for i in range(10)] + [0, 1.5, 2.6, 3.6, 4.6, 5.6, 6.8, 8.2, 10, 12] + [14 + 1.8 * i for i in range(21)] + [53, 57, 61]
loft([finder_ring(-54, 0.5)] + [finder_ring(y) for y in steps] + [finder_ring(62, 1)], PRISM)
# eyecup: the window sits low, in a notch open at the bottom
def cushion_ring(y, inset, foot, top):
    """The finder's own end outline with softer corners: foot and top are their radii."""
    wb, wc, _, zc, zt, z0, _ = shape(62); arch = lambda x: zt - (zt - zc) * (x / wc) ** 2.2
    P = [(0, z0), (wb, z0), (wc, zc), (wc - top, arch(wc - top))]; half = [(0, z0)]
    for k, d in ((1, foot), (2, top)):
        A, C, D = Vector(P[k - 1]), Vector(P[k]), Vector(P[k + 1])
        a = C + (A - C).normalized() * d; b = D if k == 2 else C + (D - C).normalized() * d
        for i in range(9): t = i / 8; half.append(tuple(a * (1 - t) ** 2 + C * 2 * t * (1 - t) + b * t * t))
    half += [((wc - top) * (1 - i / 9), arch((wc - top) * (1 - i / 9))) for i in range(1, 10)]
    mid = (z0 + zt) / 2; kx, kz = 1 - inset / wb, 1 - inset / ((zt - z0) / 2)
    return [(CX + x * kx, y, mid + (z - mid) * kz) for x, z in half] + [(CX - x * kx, y, mid + (z - mid) * kz) for x, z in half[-2:0:-1]]
# it plugs into the finder's end and swells back out to the same outline, leaving only a thin seam; then a soft rolled edge and a dished face
roll = [cushion_ring(70.3 + 5.2 * math.sin(a), 5.2 * (1 - math.cos(a)), 4.5, 8) for a in (math.radians(11.25 * i) for i in range(9))]
cup = loft([cushion_ring(60.5, 2.4, 2, 5), cushion_ring(61.9, 1, 2, 5), cushion_ring(62.3, 0, 2, 5), cushion_ring(62.9, -0.35, 2.4, 5.4), cushion_ring(66, -0.3, 3.4, 6.6)] + roll +
           [cushion_ring(75.35, 6.6, 4.5, 8), cushion_ring(74.8, 9, 4.5, 8), cushion_ring(74.4, 12, 4.5, 8)], CUSHION)
cut(cup, scoop("+y", (2, 76, 95.4), rrect(29.5, 24, 4), 8.5, CUSHION, slope=0.95))
prism("+y", (2, 67.4, 97.8), rrect(24.5, 17.6, 2.5), 2.2, GRIP, 0.6)
prism("+y", (2, 69.5, 97.2), rrect(17, 13.6, 0.8), 0.35, GLASS, 0.1)
# exposure compensation dial: tall and ribbed. Metering dial: a smooth low disc with a raised pointer.
T = 130.3                                                      # where the ribbed dial starts
knurl("+z", (*EV, T), 10.8, 0.8, 34, 0, 4.4, GRIP)
lathe("+z", (*EV, T), [(9.8, -8), (9.8, 0.6)], GRIP, 40)          # collar down into the dome
lathe("+z", (*EV, T), [(9.2, 4), (8.9, 4.7), (0, 4.7)], GRIP, 48)
M = 127.6
lathe("+z", (*MODE, M), [(7.6, -5), (7.6, 0.4), (8.7, 0.5), (9.3, 1), (9.3, 2.7), (8.8, 3.2), (0, 3.2)], GRIP, 56)
hull([(MODE[0] + sx * w, MODE[1] + y, M + z) for sx in (-1, 1) for y, w, z in ((2.2, 0.9, 3), (2.6, 0.8, 4.2), (12.2, 1.5, 4.9), (12.6, 1.6, 1.4), (9, 1.6, 1.4))], GRIP, 0.4, 2)
top = lambda s, size, m, x, y, z, turn=0.0: label(s, size, m, "+z", (x, y, z), math.pi + turn, font=FONT, bold=0.04)
Z1, Z2 = T + 4.76, M + 3.26
top("AUTO A-S", 2.4, WHITE, MODE[0] - 0.9, MODE[1] - 0.2, Z2); top("AV", 2.4, WHITE, MODE[0] - 4.4, MODE[1] - 5, Z2, -0.7); top("SP", 2.4, WHITE, MODE[0] - 4.6, MODE[1] + 4.6, Z2, 0.7)
# exposure compensation, measured off the top photo: each number reads in toward the button, third-stop dots and +/- marks outside
for k in range(-9, 10):
    a = k * 0.352 / 3; at = lambda r: (EV[0] + r * math.cos(a), EV[1] + r * math.sin(a), Z1)
    if k % 3 == 0:
        label(str(abs(k) // 3), 2.3, WHITE, "+z", at(6.1), math.pi - a, font="blender/fonts/Barlow-Medium.ttf", bold=0.04)
    if k % 3 or k == 0: disc("+z", at(7.8), 0.13, 0.04, WHITE, 0, 8)
    else: label("+" if k < 0 else "-", 1.7, WHITE, "+z", at(7.6), math.pi - a, font="blender/fonts/Barlow-Medium.ttf", bold=0.04)
lathe("+z", (*EV, T + 4.6), [(4, 0), (4, 1.6), (3.4, 2.2), (1.8, 1.9), (0, 1.8)], GRIP, 36)
def crown(x, y):                                               # height of the finder's top at a point
    r = sorted((q for q in finder_ring(y) if q[2] > 110)); k = next(k for k in range(1, len(r)) if r[k][0] >= x); a, b = r[k - 1], r[k]
    return a[2] + (b[2] - a[2]) * (x - a[0]) / max(b[0] - a[0], 1e-6)
text("I", 3, WHITE, lambda u, v: (1.9 + v, 34.3 + u * 1.6, crown(1.9 + v, 34.3 + u * 1.6) + 0.14), (0, 0, 1), font=FONT, bold=0.05)      # index between the dials
def shutter_switch():
    """Closes the eyepiece against stray light: a ribbed oval tab in a rounded slot (rear photo of the sister finder), lying on the sloping top."""
    n0 = len(PARTS); q = lambda w, h, z, x=0: [(x + u, v, z) for u, v in stadium(w, h)]
    loft([q(9.9, 5.3, -0.6), q(9.9, 5.3, 0.1), q(9.5, 4.9, 0.32), q(8.9, 4.3, 0.32), q(8.7, 4.1, 0.2), q(8.7, 4.1, -0.6), q(9.9, 5.3, -0.6)], PRISM, caps=(False, False))      # slot rim
    prism("+z", (0, 0, -0.6), stadium(8.8, 4.2), 0.68, WELL, 0)
    tx = -1.5                                                  # slid to one end: open
    loft([q(5.4, 3.7, -0.3, tx), q(5.4, 3.7, 1.35, tx), q(5.25, 3.55, 1.6, tx), q(4.8, 3.1, 1.75, tx)], GRIP)
    for k in range(-2, 3):
        x = k * 0.86; h = math.sqrt(1.7 ** 2 - max(abs(x) - 0.85, 0) ** 2) - 0.2
        hull([(tx + x + a, b, z) for z, a_ in ((1.6, 0.27), (2.15, 0.16)) for a in (-a_, a_) for b in (-h, h)], GRIP, 0.07, 1)
    y = 56.6; z = crown(CX, y); m = Matrix.Translation((CX, y, z)) @ Matrix.Rotation(math.atan2(crown(CX, y + 2) - crown(CX, y - 2), 4), 4, "X")
    for o in PARTS[n0:]: o.data.transform(m)
shutter_switch()
for x, a in ((39.5, "+x"), (-35.5, "-x")):                    # finder release catches: ribbed sliders
    sx = 1 if a == "+x" else -1
    prism(a, (x - sx * 2, -0.8, 92.6), rrect(8.6, 9.4, 2), 2.6, PRISM, 0.5)
    ribs(a, (x + sx * 0.5, -0.8, 92.6), 7, 7.6, 4, "u", GRIP, 1.1)

# ---- shutter speed dial on its round pedestal, and the film speed dial
lathe("+z", (-47, -20, 72), [(0, 0), (7, 0), (11.6, 4), (11.6, 16), (8, 16)], BODY, 48)
knurl("+z", (-47, -20, 88), 12.4, 0.9, 40, 0.4, 7.4, GRIP)
lathe("+z", (-47, -20, 88), [(11, 7), (10.6, 8), (4.4, 8), (4, 7.5), (0, 7.5)], GRIP, 56)
for i, s in enumerate(["1000", "500", "250", "125", "60", "30", "15", "8", "4", "2", "1", "B"]):
    a = TAU * i / 12
    top(s, 2.3, ORANGE if s in ("60", "B") else WHITE, -47 + 7.6 * math.sin(a), -20 - 7.6 * math.cos(a), 96.06, -a)
box(-36.8, -34.6, -34, -33.2, 88, 88.2, WHITE, 0)
lathe("+z", (-43, -39, 88), [(3, -2), (3, 1.2), (2.5, 1.7), (0, 1.4)], PRISM, 28)      # dial lock button
knurl("+z", (-24.8, 39.8, 85.9), 13, 0.7, 48, 0, 2.6, GRIP)
lathe("+z", (-24.8, 39.8, 85.9), [(11.8, 2.4), (11.5, 2.9), (0, 2.9)], GRIP, 48)
for i, s in enumerate(["400", "200", "100", "50", "25"]):
    a = (i - 2) * 0.5
    top(s, 2.0, WHITE, -24.8 - 9 * math.cos(a), 39.8 + 9 * math.sin(a), 88.86, a)
box(-40, -39, 39.3, 40.3, 88, 88.15, WHITE, 0)

# ---- film advance crank (drum with a fold-flat handle), after the drawings in the camera's manual
K = (-48.5, -29, 50)
lathe("-x", K, [(21.5, 0), (21.5, 3), (20.6, 3.8), (20.6, 11), (19.4, 12.6), (0, 12.6)], BODY, 72)
def turned(pts, a=0.09): return [(u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)) for u, v in pts]
f = frame("-x", K); n0 = len(PARTS)
for sgn in (1, -1):                                            # the two ribbed rails the handle folds between
    c = f(-sgn * 7.4 * math.sin(0.09), sgn * 7.4 * math.cos(0.09), 12)
    prism("-x", c, turned(rrect(41, 3.4, 1.5)), 5, PRISM, 0.7)
    for i in range(16):
        u = -17 + i * 2.27
        if abs(u) < 5: continue
        prism("-x", c + Vector((-4.9, 0, 0)), turned([(u - 0.45, -1.1), (u + 0.45, -1.1), (u + 0.45, 1.1), (u - 0.45, 1.1)]), 0.6, GRIP, 0)
along = lambda u, w: f(u * math.cos(0.09), u * math.sin(0.09), w)
prism("-x", along(-1, 12.5), turned(rrect(40, 10.2, 3)), 0.2, GRIP, 0)      # the bed under the handle, seen once it is folded out (crank AC401 photo)
disc("-x", along(-17.5, 12.6), 4.2, 0.2, WELL, 0, 32)                       # the well its knob rests in
for u in (-7, 1): disc("-x", along(u, 12.6), 1.5, 0.35, STEEL, 0.1, 16)
CRANK = PARTS[n0:]; n0 = len(PARTS)                            # turns on the drum, which is plain and round
prism("-x", f(1.5, 0.1, 12), turned(rrect(46, 10.6, 3)), 6.2, BODY, 1.2, 3)
prism("-x", f(1.5, 0.1, 18.1), turned(rrect(40, 7, 2)), 0.5, GRIP, 0.3)
disc("-x", f(-17.5, -1.5, 18.1), 1.5, 0.9, CHROME, 0.3, 20)
lathe("+x", along(-16, 12.2), [(3.4, 0), (3.4, 6.6), (2.9, 7.2), (1.7, 7.2)], GRIP, 32)      # the knob you wind with, on the hidden side while folded
lathe("+x", along(-16, 12.2), [(1.75, 7.1), (0, 7.1)], CHROME, 24)
HANDLE = PARTS[n0:]                                            # folds out over its front end, half a turn (manual p. 21)
prism("-x", f(0, -22.6, 1), rrect(10, 5, 2), 4, PRISM, 0.8)    # crank lock lever, under the drum
box(-49, -48, -29.5, -28.5, 72, 75, WHITE, 0)

def lug(axis, c):                                              # neck strap lug: collar, neck and domed button
    lathe(axis, c, [(4.9, 0), (4.9, 1), (4.3, 1.5), (2.9, 1.6), (2.9, 3.4), (4, 3.8), (4, 5), (3.3, 5.8), (1.6, 6.2), (0, 6.3)], CHROME, 36)
lug("-x", (-48.4, -2.5, 32)); lug("+x", (48.4, -5.2, 44.2))
def lever(axis, c, length, tip):                               # a turning lever: round boss with two finger wings
    lathe(axis, c, [(5, 0), (5, 0.9), (4.6, 1.3), (0, 1.3)], GRIP, 36)
    g = frame(axis, c)
    for sgn in (1, -1): prism(axis, g(sgn * (length / 4 + 0.7), 0, 1), stadium(length / 2 - 0.8, 2.7, 5), 2.2, PRISM, 0.5)
    disc(axis, g(-length / 2 + 1.6, 0, 3.1), 0.75, 0.2, tip, 0.05, 12)
lever("-x", (-48.4, -8, 13), 13, WHITE)
label("MULTI", 2.0, ORANGE, "-x", (-48.56, -19, 13))

# ---- film back, right side: film speed window and advance knob
prism("-x", (-48.3, 35, 80), rrect(12, 5, 1), 0.6, PRISM, 0.2)
prism("-x", (-48.8, 35, 80), rrect(9, 3, 0.5), 0.2, WHITE, 0)
knurl("-x", (-48.3, 26, 25), 15, 0.8, 48, 0, 4.8, GRIP)
lathe("-x", (-48.3, 26, 25), [(13.4, 4.6), (13, 5.4), (10.5, 5.4), (9.8, 4.8), (0, 4.8)], PRISM, 56)

# ---- left side
X = 48.5
shoe = box(X - 0.5, X + 4.2, -46.4, -20, 56.5, 83.8, PRISM, 1, 2)          # flash shoe
cut(shoe, scoop("+x", (X + 4.2, -29.6, 70.1), [(-10.6, -11.6), (12, -11.6), (12, 11.6), (-10.6, 11.6)], 2.9, PRISM, slope=1))
for z0, z1 in ((77, 81.4), (58.8, 63.2)):
    box(X + 3.4, X + 4.5, -40.1, -20.6, z0, z1, CHROME, 0.3)
prism("+x", (X + 1.2, -26.6, 70.2), stadium(14, 7.6), 0.8, GRIP, 0.2)
box(X + 1.9, X + 2.3, -29, -20.4, 69.6, 70.8, CHROME, 0.1, 1)
lathe("+x", (X + 1.9, -30.5, 70.2), [(2.3, 0), (2.3, 0.8), (1.9, 1.2), (0, 1.3)], CHROME, 28)
for y in (-40.4, -21.6): box(X + 1.2, X + 3.6, y, y + 0.8, 64.5, 66, CHROME, 0.2, 1)

S1 = (X - 0.9, -49.9, 47)                                       # flash sync socket: nested rings round a pin
lathe("+x", S1, [(4, 0), (4, 2.2), (3.5, 2.6), (3, 2.6), (2.8, 1)], CHROME, 36)
lathe("+x", S1, [(2.9, 1), (1.9, 1), (1.8, 2), (1.3, 2), (1.2, 0.8)], WELL, 28)
lathe("+x", S1, [(1.25, 0.8), (0.6, 0.8), (0.6, 1.8), (0, 1.9)], GOLD, 20)
for a in (math.pi / 2, -math.pi / 2): prism("+x", (X + 1.5, -49.9, 47 + 3.5 * math.sin(a)), rrect(1, 1.4, 0.2, 2), 0.35, WELL, 0)

lever("+x", (X - 0.1, -28.4, 44.2), 14.6, WHITE)               # mirror lock-up
label("M.UP", 2.5, ORANGE, "+x", (X + 0.06, -38.6, 51.8))
box(X - 0.2, X + 0.12, -33.6, -32, 51, 52.6, ORANGE, 0); box(X - 0.2, X + 0.12, -38, -36.6, 43.7, 45.1, WHITE, 0)

prism("+x", (X - 0.9, -49.9, 34), stadium(8, 6), 1.5, GRIP, 0.3)          # lens release slider
ribs("+x", (X + 0.5, -49.9, 34), 6.2, 4.6, 6, "v", GRIP, 0.6)

D = 50.5                                                        # battery door on the bulge: smooth half, ribbed half
prism("+x", (D - 1, -37, 14.8), rrect(6.6, 13.4, 0.8), 1.35, PRISM, 0.25)
prism("+x", (D - 1, -30.4, 14.8), rrect(6.2, 14.4, 0.8), 1.6, PRISM, 0.25); ribs("+x", (D + 0.5, -30.4, 14.8), 5, 12, 9, "v", GRIP, 0.5)
for z in (9.5, 17.5): prism("-x", (-48, -43, z), stadium(32, 5), 1.5, BODY, 0.7, 3)   # two finger ridges low on the other side

# dark slide, in its shooting place (manual p. 17): drawn, and parked in the storage slot at the back edge of the film holder.
# The slot it came out of stands empty behind the body, marked by white lines.
box(48.2, 48.56, 6.5, 7.9, 13, 76, WELL, 0)
for y in (6.1, 8.1): box(48.2, 48.58, y, y + 0.26, 13, 76, WHITE, 0)
SY = 56.6
for y in (SY - 1.5, SY + 0.7): box(48, 49.3, y, y + 0.8, 8.5, 75.5, PRISM, 0.25)      # the slot's two lips
box(48.2, 48.8, SY - 0.8, SY + 0.8, 8.5, 75.5, WELL, 0)
box(48.3, 51, SY - 0.25, SY + 0.25, 11.5, 72.5, STEEL, 0)       # the slide itself, showing between slot and handle
grip = [(1.4, 0), (1.4, 64), (-4.2, 64), (-4.6, 63), (-4.6, 50), (-4.1, 48), (-2.4, 45.4), (-2, 43.5), (-2, 20.5), (-2.4, 18.6), (-4.1, 16), (-4.6, 14), (-4.6, 1), (-4.2, 0)]
prism("+x", (50.6, SY, 10), grip, 2.8, BLUE, 0.8, 3)            # handle: wide ends, slim waist

for y0, z1, side in ((19.6, 87, 1), (45.6, 84.8, -1)):         # film back latches: gridded button over a ribbed slide
    prism("+x", (X - 0.3, y0, z1 - 2.5), rrect(9.4, 5, 1.2), 1.7, GRIP, 0.5)
    for i in range(4):
        for j in range(3): prism("+x", (X + 1.35, y0 - 3 + i * 2, z1 - 4.1 + j * 1.6), rrect(1.4, 1, 0.3, 2), 0.45, GRIP, 0.15, 1)
    prism("+x", (X - 0.3, y0, z1 - 9.7), rrect(8.2, 7.8, 0.8), 1.5, PRISM, 0.4)
    ribs("+x", (X + 1.1, y0 + side * 1.2, z1 - 9.7), 5, 6, 6, "u", GRIP, 0.6)
    ax, az = y0 - side * 2.7, z1 - 9.7
    prism("+x", (X + 1.15, ax, az), [(-0.25, -0.5), (0.25, -0.5), (0.25, 2.4), (-0.25, 2.4)], 0.15, WHITE, 0)
    prism("+x", (X + 1.15, ax, az), [(0, -2.4), (0.95, -0.7), (-0.95, -0.7)], 0.15, WHITE, 0)

# ---- front controls
F = -64.5
LED = mat("led", "7a1512", rough=0.15, coat=1)
R = (-32.8, F, 12)                                              # shutter release: neck, ribbed lock collar, dished button
lathe("-y", R, [(6.2, -3), (6.2, 1.8)], WELL, 40)
knurl("-y", R, 7.2, 0.6, 24, 1.5, 5, GRIP, 0.5)
lathe("-y", R, [(5.5, 4.98), (5.2, 5.25), (4.9, 5), (4.8, 3)], GRIP, 48)
lathe("-y", R, [(4.6, 3), (4.6, 4.4), (4.2, 4.8), (3.4, 4.6), (1.8, 4.35), (0, 4.3)], PRISM, 48)
disc("-y", (R[0] + 4.3, F - 4.95, R[2] + 4.3), 0.5, 0.12, WHITE, 0.03, 14)      # the collar's pointer
box(-33.3, -31.1, F - 0.12, F + 0.5, 19.8, 22, WHITE, 0)
disc("-y", (-26.2, F, 18.2), 1.05, 0.12, RED, 0.03, 20)
def clock(cx, cz, r, w):                                        # self-timer mark: an open ring with a hand in the gap
    arc = [math.radians(155 + 290 * i / 20) for i in range(21)]
    prism("-y", (cx, F + 0.3, cz), [(r * math.cos(a), r * math.sin(a)) for a in arc] + [((r - w) * math.cos(a), (r - w) * math.sin(a)) for a in arc[::-1]], 0.42, ORANGE, 0)
    d = Vector((math.cos(math.radians(122)), math.sin(math.radians(122)))); n = Vector((-d.y, d.x)) * w / 2
    prism("-y", (cx, F + 0.3, cz), [tuple(q) for q in (-d * 0.2 - n, d * r * 1.05 - n, d * r * 1.05 + n, -d * 0.2 + n)], 0.42, ORANGE, 0)
clock(-39.6, 18.8, 1.4, 0.36)
lathe("-y", (-36.8, F, 25), [(1.75, -0.5), (1.75, 0.3), (1.4, 0.35)], WELL, 28)
lathe("-y", (-36.8, F, 25), [(1.4, 0), (1.3, 0.5), (0.8, 0.85), (0, 1)], LED, 28)
prism("-y", (-38, front_y(80)[0] + 0.6, 80), rrect(5.8, 2.6, 0.8), 0.75, LED, 0.12)           # red window under the front plate
label("PRO", 2.7, WHITE, "-y", (-32.6, front_y(75.6)[0] - 0.08, 75.6), font=FONT, bold=0.05)
Q = (37.6, F, 11.6)                                             # battery check button
lathe("-y", Q, [(4.3, -3), (4.3, 0.5), (3.9, 0.8), (3.3, 0.8), (3.1, 0.2)], PRISM, 40)
lathe("-y", Q, [(2.9, 0), (2.9, 1.2), (2.5, 1.6), (0, 1.35)], GRIP, 36)
label("B.C.", 2.6, ORANGE, "-y", (38.2, F - 0.08, 18.6), font=FONT, bold=0.05)
# f-stop linkage: a silver arm hangs from the finder's front plate and ends in a pin; the fork on the lens's aperture ring carries it round.
LX, LZ, TURN = 4, 47.4, 0.245                                  # lens centre, and how far round the ring the fork sits
def on_ring(u, v): r = 35 + v; return (LX + r * math.sin(TURN) + u * math.cos(TURN), LZ + r * math.cos(TURN) - u * math.sin(TURN))
fork = [(-7.5, -1.6), (-4, 1.6), (-3, 3.9), (-1.7, 3.9), (-1.35, 2.4)] + [(1.35 * math.cos(a), 2.4 + 1.35 * math.sin(a)) for a in (math.radians(180 + 30 * i) for i in range(1, 6))] + [(1.35, 2.4), (1.7, 3.9), (3, 3.9), (4, 1.6), (7.5, -1.6)]
prism("-y", (0, -63.2, 0), [on_ring(u, v) for u, v in fork], 1.7, LENS, 0.2)
px, pz = on_ring(0, 2.5)
lathe("-y", (px, -62.8, pz), [(1.15, 0), (1.15, 4.7), (0.9, 5), (0.35, 5), (0.3, 4.8), (0, 4.8)], CHROME, 24)
prism("-y", (0, -65.1, 0), [(px - 3.4, 88.6), (px - 1.45, pz + 0.2)] + [(px + 1.45 * math.cos(a), pz + 1.45 * math.sin(a)) for a in (math.radians(200 + 28 * i) for i in range(6))] + [(px + 1.45, pz + 0.3), (px + 2, 88.6)], 0.9, CHROME, 0.15)
box(px - 12, px + 12, -64.9, -62.6, 86.3, 87.2, WELL, 0)        # the track it travels in, under the plate

# ---- 80 mm lens. w runs from the body face (y = -62) toward the front.
L = (4, -62, 47.4)
lathe("-y", L, [(37, -4), (37, 0.9), (36.4, 1.5), (33, 1.5)], PRISM, 80)       # lens mount collar on the pinched front
knurl("-y", L, 35.4, 0.8, 80, 1.5, 5, LENS)
lathe("-y", L, [(34.4, 4), (34.2, 6.6), (33.5, 7), (33.5, 13)], LENS, 72)
knurl("-y", L, 35.2, 1.1, 60, 7, 13, GRIP)
lathe("-y", L, [(34, 13), (32.6, 13.4), (32.6, 18.4), (33.5, 18.8), (33.5, 25.5)], LENS, 72)
knurl("-y", L, 35, 1.2, 72, 25, 37, GRIP)
lathe("-y", L, [(33.6, 37), (35, 37.3), (35, 41.4), (34.4, 42), (32.2, 42), (31.8, 40.5), (30.6, 40.5)], LENS, 72)
lathe("-y", L, [(30.7, 40.5), (30.6, 37.6), (22.5, 36.6)], LENS, 72)
lathe("-y", L, [(22.6, 36.6), (22, 35), (20.6, 35), (20.2, 32.5), (19, 32.5), (18.6, 31)], LENS, 64)
lathe("-y", L, [(18.8, 30.6), (16, 32.6), (11, 34.6), (5.5, 35.6), (0, 35.9)], CLEAR, 48, angle=60)
lathe("-y", L, [(18.7, 31), (17.6, 28.6), (17.2, 28.6), (16.6, 25), (16.2, 25), (15.8, 21)], WELL, 48)          # dark stepped tube behind it
lathe("-y", L, [(15.9, 21.2), (15, 15)], WELL, 40); lathe("-y", L, [(15.1, 15), (12.9, 14.4), (12.7, 12.4)], SLEEVE, 40)          # and on past the coated element
lathe("-y", L, [(12.8, 12.4), (12, 8.5)], WELL, 40); dome("-y", L, 12.2, 8.5, 2, CLEAR, 36, 6)
lathe("-y", L, [(12.1, 8.5), (11, 3)], WELL, 36); lathe("-y", L, [(11.1, 3), (9, 2.6), (8.8, 1.4)], SLEEVE, 36); lathe("-y", L, [(8.9, 1.4), (8.6, 0.4), (0, 0.4)], WELL, 32)
glass = lathe("-y", L, [(16 * math.cos(i / 14 * math.pi / 2) if i < 14 else 0, 21.2 + 3.2 * math.sin(i / 14 * math.pi / 2)) for i in range(15)], OPTIC, 56, angle=60)
def coated(p):
    """Soft reflections as in the front photo: violet toward the top, pale grey-green below. (centre x, z, size, colour)"""
    out = Vector((0.006, 0.005, 0.010)); x, z = p.x - L[0], p.z - L[2]
    for cx, cz, sx, sz, col in ((1, 8.5, 7.5, 3.6, (0.11, 0.045, 0.17)), (-1, -2, 7, 5, (0.05, 0.075, 0.07)), (2, -9, 6, 3, (0.03, 0.08, 0.09)), (-7, 4, 4, 5, (0.05, 0.02, 0.09))):
        out += Vector(col) * math.exp(-((x - cx) / sx) ** 2 - ((z - cz) / sz) ** 2)
    return out * 0.5 * (1 - (math.hypot(x, z) / 16) ** 6)
_c = glass.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
for v in glass.data.vertices: _c.data[v.index].color = (*coated(v.co), 1)

def barrel(w, r):
    return lambda u, v: (L[0] - r * math.sin(u / r), L[1] - w - v, L[2] + r * math.cos(u / r))
out = lambda p: Vector((p.x - L[0], 0, p.z - L[2]))
def scale_row(labels, w, r, size, m, step, start):
    for i, s in enumerate(labels):
        u0 = start + i * step
        b = barrel(w, r)
        text(s, size, m, lambda u, v: b(u + u0, v), out, res=1)
scale_row(["3", "3.5", "4", "5", "7", "10", "20", "∞"], 23.6, 33.62, 3, ORANGE, 8.4, -40)
scale_row(["1", "1.1", "1.2", "1.5", "2", "3", "5", "∞"], 20.4, 33.62, 3, WHITE, 8.4, -40)
scale_row(["22", "16", "11", "8", "5.6", "4", "2.8"], 10.6 + 5.2, 32.72, 2.8, WHITE, 6.5, -19.5)

def around(s, size, m, w, r, u0):
    b = barrel(w, r); text(s, size, m, lambda u, v: b(u + u0, v), out, res=2)
around("80mm", 3, GREEN, 16.1, 32.72, -30)
for i in range(-3, 4):                                         # depth-of-field ticks
    b = barrel(18.2, 32.72); w = 0.5 if i else 0.8
    text("|", 2.2, WHITE if i else RED, lambda u, v: b(u + i * 2.6, v), out, res=1)
g = frame("-y", L)                                             # red lens alignment dot
disc("-x", (L[0] - 32.3, L[1] - 16, L[2] - 2), 1.5, 1.4, RED, 0.4, 20)

def round_text(s, r, a0, size, m):
    # wrap a straight string round the front ring, reading clockwise from angle a0 (0 = top)
    text(s, size, m, lambda u, v: (L[0] + (r + v) * math.sin(a0 + u / r), L[1] - (37.6 - (30.6 - r - v) * 0.12) - 0.1, L[2] + (r + v) * math.cos(a0 + u / r)), (0, -1, 0), res=3)
round_text("80 mm   1:2.8", 26.6, 0.0, 3.4, WHITE)
round_text("LENS  MADE  IN  JAPAN", 26.6, math.pi, 3.0, WHITE)

finish("still-camera", arg("--out"), arg("--renders"), cull=True, groups={"still-camera": ([o for o in PARTS if o not in CRANK + HANDLE], (0, 0, 0), None), "crank": (CRANK, K, "still-camera"), "crank-handle": (HANDLE, along(14, 15.1), "crank")}, views=(("site", (0.0, -0.62, 0.78)), ("quarter", (0.6, -0.75, 0.38)), ("crank", (-0.75, -0.6, 0.35)), ("left", (1, -0.12, 0.3)),
    ("shop", (0.62, -0.75, 0.42), (2, 8, 110), 72), ("profile", (1, 0, 0.02), (2, 8, 110), 72), ("rear", (0.35, 1, 0.35), (2, 40, 95), 75), ("switch", (0.3, 0.8, 0.9), (2, 60, 122), 17), ("cushion", (-0.6, 0.9, 0.3), (2, 66, 106), 48), ("slide", (1, 0.75, 0.3), (40, 40, 48), 62),
    ("back", (0.4, 1, 0.25)), ("dials", (0.15, 0.7, 1), (2, 38, 128), 30), ("link", (0.35, -1, 0.12), (12, -66, 84), 16), ("linktop", (0.1, -0.8, 0.5), (8, -68, 84), 28)))
