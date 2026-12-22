"""Terrestrial laser scanner (KEV-553), after the Surphaser 100HSX: ribbed blue housing split by an open slot, a mirror drum spinning
in the slot, and a separate base with the controls. Units mm. 381 long, 120 deep, 219 high without the handle (maker's brochure).
Three parts stay separate for animation (KEV-557): BASE (still), HOUSING (turns about z), DRUM (a child of the housing, turns about x).
Other sizes are worked out from the perspective in the maker's and dealers' photos (reference/surphaser), about +-3 mm. No logo.
Guesses: the housing's back (copied from the front, no photo), the red strip's mount, the base's back and underside. Front faces -Y."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
from mathutils import Matrix
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/Barlow-Medium.ttf"); BOLD = FONT.replace("Medium", "Bold")
BLUE = mat("body", "2b6385", rough=0.5); GREY = mat("satin", "9aa5a9", rough=0.55); FRAME = mat("silver", "959da1", metal=0.45, rough=0.42)
BLACK = mat("lens", "141517", rough=0.5); PANEL = mat("panel", "0c0d0f", rough=0.3); GRIP = mat("grip", "17181a", rough=0.5); WELL = mat("well", "050506", rough=0.9)
STEEL = mat("steel", "c2c5c9", metal=1.0, rough=0.28); GOLD = mat("gold", "cfa35c", metal=1.0, rough=0.3); RED = mat("red", "c8201c", rough=0.45); LEDC = mat("led", "c9ced2", rough=0.2, coat=0.5)
YELLOW = mat("yellow", "ffd400", rough=0.45); INK = mat("ink", "15130c", rough=0.6); PRINT = mat("print", "c9ccd0", rough=0.6); MIRROR = mat("mirror", "8f99ab", metal=1.0, rough=0.06)
CLEAR, COATED = lens_glass()
next(n for n in COATED.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.6      # a strong coating: it colours the whole window

L, W, H = 381.0, 120.0, 162.0; BH, GAP = 49.0, 8.0; Z0 = BH + GAP; ZM = Z0 + H / 2           # housing length, depth, height; base height; housing's underside and middle
SX = 36.0; FLOOR = Z0 + 27                                                                        # half the slot, and its floor
DX, DZ = 0.0, Z0 + 92                                                                             # centre of the mirror drum
BARREL = [(-50, 20), (-43, 33), (-25, 46.5), (0, 52), (25, 46.5), (43, 33), (50, 20)]; FLAT = 40.5
def r_at(x): return next(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in zip(BARREL, BARREL[1:]) if x <= b[0])
GROUPS = {}
def group(name, start, pivot, parent=None): GROUPS[name] = (PARTS[start:], pivot, parent)
def sect(g=0.0, r=15.0): return rrect(W - 2 * g, H - 2 * g, r - g, 8)                          # the housing's cross-section, g smaller all round
def hexagon(r): return [(r * math.cos(TAU * (i + 0.5) / 6), r * math.sin(TAU * (i + 0.5) / 6)) for i in range(6)]
def screw(axis, c, r=2.2):
    """Low button-head screw with a hex socket."""
    f = frame(axis, c); cut(lathe(axis, c, [(0, -1.2), (r, -1.2), (r, 0.3), (r * 0.88, 0.62), (r * 0.6, 0.8), (0, 0.8)], STEEL, 28), prism(axis, f(0, 0, -0.5), hexagon(r * 0.5), 5, WELL, 0))
    prism(axis, f(0, 0, -0.75), hexagon(r * 0.49), 0.3, WELL, 0)
def sunk_screw(axis, c, r=4.0):
    """Countersunk socket screw: returns the cutter for its seat; the head sits a hair below the surface."""
    f = frame(axis, c); d = r * 0.62
    cut(lathe(axis, c, [(0, -d - 0.4), (r - d - 0.15, -d - 0.4), (r - 0.4, -0.35), (r - 0.7, -0.15), (0, -0.15)], STEEL, 36), prism(axis, f(0, 0, -1.9), hexagon(r * 0.46), 5, WELL, 0))
    prism(axis, f(0, 0, -2.15), hexagon(r * 0.45), 0.3, WELL, 0)
    return lathe(axis, c, [(0, -d - 0.5), (r - d, -d - 0.5), (r + 0.1, 0.1), (r + 0.1, 3), (0, 3)], FRAME, 36)

# ===== HOUSING =====
n0 = len(PARTS)
END = L / 2 - 3.5                                                                                  # where the blue skin meets the silver rim
RZ0, RZ1 = Z0 + 30, Z0 + 87                                                                      # the ribbed band
skin = prism("+x", (-END, 0, ZM), sect(), 2 * END, BLUE, 0)
cuts = [box(-SX, SX, -90, 90, FLOOR, Z0 + H + 20, BLUE, 0), lathe("+x", (-57, 0, DZ), [(0, 0), (57.6, 0), (57.6, 114), (0, 114)], BLUE, 72)]
for s in (-1, 1): cuts.append(prism("+x", (END - 14 if s > 0 else -END - 1, 0, ZM), sect(3.4), 15, BLUE, 0))
for s in (-1, 1):
    for x0, x1 in ((-END - 2, -SX - 2), (SX + 2, END + 2)): cuts.append(box(x0, x1, s * 60 - 4, s * 60 + 4, RZ0, RZ1, BLUE, 0))
cut(skin, *cuts)

VENTS = (-69.0, 136.0); PITCH = 3.75
def ribbed(x0, x1, s):
    """Flat ribs with narrow grooves between, a hair proud of the paint; slots cut through where the round vent is."""
    n = round((x1 - x0) / PITCH); p = (x1 - x0) / n; top, low = 60.35, 59.35; pts = []
    for i in range(n):
        a = x0 + i * p; pts += [(a + 0.35, low), (a + 0.62, top), (a + p - 0.62, top), (a + p - 0.35, low)]
    pts = [(x0, low)] + pts + [(x1, low), (x1, 57), (x0, 57)]
    o = prism("+z", (0, 0, RZ0), [(x, s * y) for x, y in pts], RZ1 - RZ0, GREY, 0)
    for v in VENTS:
        if not x0 < v < x1: continue
        k0 = round((v - x0) / p); cs = []
        for k in range(k0 - 3, k0 + 3):
            c = x0 + (k + 0.5) * p; h = math.sqrt(max(0, 11.8 ** 2 - (c - x0 - k0 * p) ** 2)); cs.append(box(c - 1.3, c + 1.3, s * 58.5 - 5, s * 58.5 + 5, (RZ0 + RZ1) / 2 - h, (RZ0 + RZ1) / 2 + h, GREY, 0))
        cut(o, *cs); disc("-y" if s < 0 else "+y", (x0 + k0 * p, s * 57.6, (RZ0 + RZ1) / 2), 13, 0.4, WELL, 0.1, 32)
for s in (-1, 1): ribbed(-END, -SX, s); ribbed(SX, END, s)

# slot lining: two black walls that stand just proud of the paint, a round dish in each for the drum, and a floor with a sloped lip
def wall(x0, x1, dish, deep):
    w = prism("+x", (x0, 0, ZM), sect(-0.9, 15), x1 - x0, BLACK, 0.5, 2)
    cut(w, lathe("+x", (x0 - 5, 0, DZ), [(0, 0), (56, 0), (56, 14), (0, 14)], BLACK, 72), box(x0 - 1, x1 + 1, -90, 90, Z0 - 5, FLOOR - 0.5, BLACK, 0))
    lathe("+x" if dish < 0 else "-x", (dish * (SX + deep), 0, DZ), [(0, 0), (57.3, 0), (57.3, deep - 0.3), (56.3, deep - 0.3), (55.9, deep - 2.5), (50, 2.5), (0, 2.5)], BLACK, 72, 32)
wall(-SX - 0.6, -SX + 3, -1, 18); wall(SX - 3, SX + 0.6, 1, 18)
def section(pts, x0, x1, m, bevel=0.4): return prism("+x", (x0, 0, 0), pts, x1 - x0, m, bevel, 2)
section([(-61, FLOOR - 3), (61, FLOOR - 3), (61, FLOOR + 0.6), (55.5, FLOOR + 3.4), (-55.5, FLOOR + 3.4), (-61, FLOOR + 0.6)], -SX + 2.8, SX - 2.8, BLACK)
def arc(r0, r1, a0, a1, n=16): return [(r * math.cos(math.radians(a)), DZ + r * math.sin(math.radians(a))) for r, a0_, a1_ in ((r0, a0, a1), (r1, a1, a0)) for a in [a0_ + (a1_ - a0_) * i / n for i in range(n + 1)]]
section(arc(54.0, 55.6, 229, 311), 4, SX - 2.8, BLACK, 0.2)                                       # curved shelf under the drum
section(arc(53.95, 55.65, 225.5, 229.1, 3), 4, SX - 2.8, RED, 0.2)                                    # and its red front edge
prism("-y", (0, 9, 0), [(-33.2, FLOOR + 3), (33.2, FLOOR + 3)] + [(x, DZ - r_at(x - DX) - 2.2) for x in (33.2, 25, 0, -25, -33.2)], 8, BLACK, 0.2)      # web under the drum, shaped to it, so no light comes through
for q in ("+x", "-x"): lathe(q, (-52.5 if q == "+x" else 52.5, 0, DZ), [(17, 0), (17, 4), (0, 4)], BLACK, 40)                                      # bearings the drum turns in

def rounded(pts, radii, n=6):
    """Polygon with its corners rounded."""
    out = []
    for i, (p, r) in enumerate(zip(pts, radii)):
        p, a, b = Vector(p), Vector(pts[i - 1]), Vector(pts[(i + 1) % len(pts)]); u, v = (a - p).normalized(), (b - p).normalized()
        if r <= 0: out.append(tuple(p)); continue
        t0, t1 = p + u * r, p + v * r
        out += [tuple(t0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + t1 * t * t) for t in (k / n for k in range(n + 1))]
    return out
for s in (-1, 1):                                                                                  # cast end caps: a rim, a sunk face, and a deeper channel round the raised panel
    ax = "+x" if s > 0 else "-x"
    cut(prism(ax, (s * (END - 0.05), 0, ZM), sect(-0.4, 15), 3.55, FRAME, 1.0, 3), prism(ax, (s * (END - 3), 0, ZM), sect(4.6), 12, FRAME, 0))
    tray = prism(ax, (s * (END - 13.5), 0, ZM), sect(3.5), 13.8, FRAME, 0)
    f0 = 75 - H / 2; w, t = W / 2 - 4.6, H / 2 - 4.6                                              # shoulder height; half-width and top of the pocket
    chan = rounded([(-w, f0), (-w, t), (w, t), (w, f0), (39, f0), (39, 62), (-39, 62), (-39, f0)], [4, 10, 10, 4, 4, 6, 6, 4])
    cut(tray, prism(ax, (s * (END - 3.2), 0, ZM), sect(4.6), 10, FRAME, 0), prism(ax, (s * (END - 10.5), 0, ZM), chan, 20, FRAME, 0))
    cut(tray, *[sunk_screw(ax, (s * (END - 3.2), y, Z0 + 78)) for y in (-27, 27)], sunk_screw(ax, (s * (END - 10.5), 0, Z0 + 149.5), 3.2))
    f = lambda u, v, w_=0.0, s=s: (s * (END - 3.2 + w_), s * u, v)                                    # warning label, low on the face
    c = (s * (END - 3.25), -14 if s > 0 else 14, Z0 + 28); prism(ax, c, rrect(52, 26, 1.2, 3), 0.3, INK, 0); prism(ax, (c[0] + s * 0.2, c[1], c[2]), rrect(49.4, 23.4, 0.6, 2), 0.3, YELLOW, 0)
    for k, (q, z) in enumerate((("LASER LIGHT", 3.4), ("AVOID DIRECT EYE EXPOSURE", 3.0), ("CLASS 3R LASER PRODUCT", 3.4), ("PER IEC/EN 60825-1", 2.4))): label(q, z, INK, ax, (c[0] + s * 0.65, c[1], c[2] + 7.8 - k * 5.2), font=BOLD)

def sticker():
    """Yellow laser triangle with its LASER APERTURE strip."""
    c = (-151, -60.05, Z0 + 113); f = frame("-y", c)
    outer = rounded([(-19.5, -12), (-19.5, -19.5), (19.5, -19.5), (19.5, -12), (2.2, 20.5), (-2.2, 20.5)], [1, 1, 1, 1, 2, 2], 3); prism("-y", c, outer, 0.3, YELLOW, 0)
    tri = lambda k: rounded([(-17.4 * k, -10.4 * k + 1 - k), (17.4 * k, -10.4 * k + 1 - k), (0, 19 * k)], [1.6] * 3, 3)
    prism("-y", (c[0], -60.25, c[2]), tri(1.0), 0.25, INK, 0); prism("-y", (c[0], -60.4, c[2]), tri(0.84), 0.25, YELLOW, 0)
    y = -60.55; o = (c[0], y, c[2] - 1.6)
    star = [((6.4 if i % 4 == 0 else 4.6) * math.cos(TAU * i / 32) if i % 2 == 0 else 1.7 * math.cos(TAU * i / 32), (6.4 if i % 4 == 0 else 4.6) * math.sin(TAU * i / 32) if i % 2 == 0 else 1.7 * math.sin(TAU * i / 32)) for i in range(32)]
    prism("-y", o, star, 0.2, INK, 0); prism("-y", (o[0] + 4.6, y, o[2]), rrect(9, 0.8, 0.2, 2), 0.2, INK, 0)
    label("LASER APERTURE", 3.6, INK, "-y", (c[0], -60.5, c[2] - 15.9), font=BOLD)
sticker()
for x in (-118, 118):
    for s in (-1, 1): screw("-y" if s < 0 else "+y", (x, s * 60, Z0 + 18), 2.0)

def handle():
    """A solid arch across the top, front to back."""
    x, top, half, r = 50.0, Z0 + H, 40.0, 14.0; rise = 34.0; path = [(-half, -3), (-half, 0), (-half, rise - r)]
    path += [(-half + r - r * math.cos(a), rise - r + r * math.sin(a)) for a in (math.pi / 2 * i / 8 for i in range(1, 9))]
    path += [(-y, z) for y, z in reversed(path)]; rings = []
    for i, (y, z) in enumerate(path):
        a, b = Vector(path[max(0, i - 1)]), Vector(path[min(len(path) - 1, i + 1)]); d = (b - a).normalized(); nrm = Vector((-d.y, d.x))
        rings.append([(x + u, y + nrm.x * v, top + z + nrm.y * v) for u, v in rrect(17, 10, 3.8, 5)])
    loft(rings, GRIP, 40)
    for s in (-1, 1): prism("+z", (x, s * half, top - 0.5), rrect(19, 12, 4.6, 5), 1.3, GRIP, 0.4, 2)
handle()
lathe("+z", (0, 0, BH - 0.5), [(0, 0), (54, 0), (54, 3), (52, 3.4), (52, 4.4), (54, 4.8), (54, GAP + 1.5), (0, GAP + 1.5)], BLACK, 72)                # turntable
group("housing", n0, (0, 0, 0))

# ===== DRUM: a stepped barrel about x with one flat cut for the coated window; built facing front, then rolled up a little =====
n0 = len(PARTS)
shell = lathe("+x", (DX, 0, DZ), [(0, -50)] + [(r, x) for x, r in BARREL] + [(0, 50)], BLACK, 96, 12)
xe = next(x / 100 for x in range(0, 5000) if r_at(x / 100) <= FLAT)
def opening(k, n=14):
    """Outline of the flat cut, k times its size: this is where the barrel's steps give the window its corners."""
    up = [(xe * math.sin(math.pi / 2 * i / n), math.sqrt(max(0, r_at(xe * math.sin(math.pi / 2 * i / n)) ** 2 - FLAT ** 2))) for i in range(-n, n + 1)]
    return [(u * k, v * k) for u, v in up] + [(u * k, -v * k) for u, v in reversed(up[1:-1])]
cut(shell, box(DX - 60, DX + 60, -70, -FLAT, DZ - 60, DZ + 60, BLACK, 0), prism("-y", (DX, 18, DZ), opening(0.94), 80, BLACK, 0))
m0 = Vector((DX, 0, DZ)); a = math.radians(45); u, v = Vector((math.cos(a), math.sin(a), 0)), Vector((0, 0, 1))                  # the mirror itself, at 45 degrees behind the window
nn = u.cross(v); nn = nn if nn.y < 0 else -nn
bm = bmesh.new(); vs = [bm.verts.new(m0 + Vector((0, 3, 0)) + u * 25 * math.cos(TAU * i / 48) + v * 25 * math.sin(TAU * i / 48)) for i in range(48)]; fc = bm.faces.new(vs); fc.normal_update()
if fc.normal.dot(nn) < 0: fc.normal_flip()
_obj(bm, MIRROR, recalc=False)
def window():
    """Coated glass, tinted rose in the middle and blue-violet toward the edge."""
    out = opening(0.955); bm = bmesh.new(); cols = []; R = []
    for k in (1.0, 0.86, 0.7, 0.5, 0.25):
        R.append([bm.verts.new((DX + p * k, -FLAT + 0.5, DZ + q * k)) for p, q in out])
        for p, q in out: t = k * k; w = 0.5 + 0.5 * q / 33 * k; cols.append(tuple((1 - t) * c0 + t * c1 for c0, c1 in zip(srgb("e79a9c" if w > 0.5 else "d183b4"), srgb("5a62d8"))))
    n = len(out)
    for A, B in zip(R, R[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(R[-1]); bm.normal_update()
    for fa in bm.faces:
        if fa.normal.y > 0: fa.normal_flip()
    o = _obj(bm, COATED, recalc=False); c = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, q in enumerate(cols): c.data[i].color = (*q, 1)
window()
roll = Matrix.Translation(m0) @ Matrix.Rotation(math.radians(-35), 4, "X") @ Matrix.Translation(-m0)                       # look up by 35 degrees
for o in PARTS[n0:]: o.data.transform(roll)
group("drum", n0, (DX, 0, DZ), "housing")

# ===== BASE =====
n0 = len(PARTS)
BW, BD = 205.0, 130.0; F = -BD / 2
case = prism("-y", (0, BD / 2, BH / 2), rrect(BW, BH, 9, 6), BD, BLUE, 0.8, 2)
seam = [box(s * (BW / 2) - 0.8, s * (BW / 2) + 0.8, -80, 80, 23.6, 24.6, BLUE, 0) for s in (-1, 1)]
cut(case, prism("-y", (0, F + 3, BH / 2), rrect(BW - 6, BH - 6, 6.5, 6), 10, BLUE, 0), prism("+y", (0, -F - 3, BH / 2), rrect(BW - 6, BH - 6, 6.5, 6), 10, BLUE, 0), *seam)
P = F + 1.6                                                                                       # face of the black control panel
prism("-y", (0, F + 4, BH / 2), rrect(BW - 6.1, BH - 6.1, 6.4, 6), 2.4, PANEL, 0.3, 1); prism("+y", (0, -F - 4, BH / 2), rrect(BW - 6.1, BH - 6.1, 6.4, 6), 2.4, BLACK, 0.3, 1)
def button(x, z):                                                                                 # rubber-capped push button with a pale dot
    lathe("-y", (x, P, z), [(8.4, -0.5), (8.4, 1.0), (7.9, 1.6), (6.6, 1.9), (6.3, 4.4), (5.6, 5.8), (3.6, 6.9), (1.2, 7.2), (0, 7.2)], GRIP, 36, 40); disc("-y", (x, P - 7.1, z), 0.9, 0.3, PRINT, 0.05, 14)
def socket(x, z, r):                                                                              # round push-pull connector: nut with two flats, keyed shell, gold contacts
    lathe("-y", (x, P, z), [(r, -0.5), (r, 1.8), (r - 0.5, 2.3), (r * 0.72, 2.3), (r * 0.7, 3.6), (r * 0.62, 3.6), (r * 0.6, 0.4), (0, 0.4)], STEEL, 36); disc("-y", (x, P - 0.3, z), r * 0.5, 1.4, GOLD, 0.2, 24)
    for k in range(4): disc("-y", (x + r * 0.26 * math.cos(TAU * (k + 0.5) / 4), P - 1.6, z + r * 0.26 * math.sin(TAU * (k + 0.5) / 4)), r * 0.09, 0.4, WELL, 0.05, 8)
    for s in (-1, 1): prism("-y", (x + s * r * 0.86, P - 2.2, z), rrect(r * 0.16, r * 0.5, 0.2, 2), 0.25, WELL, 0)
def lamp(x, z): lathe("-y", (x, P, z), [(1.9, -0.4), (1.9, 0.5), (1.6, 0.8), (1.5, 1.2), (0.9, 1.7), (0, 1.9)], LEDC, 18, 50)
for x in (-87, 44, 63.5, 83.5): button(x, 32 if x < 0 else 28.5)
socket(-66, 32, 6.0); socket(-50, 32, 7.0)
for x in (29, 36, 43, 88): lamp(x, 12.6)
prism("-y", (64.5, P - 0.02, 12.8), rrect(25, 5.6, 1.2, 4), 0.5, GRIP, 0.15, 1); prism("-y", (64.5, P - 0.5, 12.8), rrect(22, 2.8, 0.6, 3), 0.12, WELL, 0)                    # memory card slot
for q, x, z in (("ON/OFF", -87, 20), ("USB", -66, 20), ("POWER", -50, 20), ("SCAN", 44, 39.6), ("ABORT", 63.5, 39.6), ("PARK", 83.5, 39.6)): label(q, 3.0, PRINT, "-y", (x, P - 0.12, z), font=FONT)
for q, x in (("CONNECT", 27.5), ("ERROR", 34.5), ("READY", 41.5), ("MEDIA", 86.5)): label(q, 1.9, PRINT, "-y", (x, P - 0.12, 10.2), -math.pi / 4, align="RIGHT", font=FONT)
for x in (-82, 82):
    for y in (F + 9, -F - 9): screw("+z", (x, y, BH), 1.9)
br = prism("+x", (BW / 2 - 0.5, 43, 25), rounded([(-19, -14), (21.5, -14), (21.5, 14), (-13, 14), (-19, 4)], [2, 2, 2, 3, 3], 4), 3.6, BLACK, 0.6, 2)                                  # battery bracket on the right side
for y in (32, 56): screw("+x", (BW / 2 + 3.0, y, 25), 1.8)
disc("-z", (0, 0, 1.0), 50, 1.6, BLACK, 0.4, 64)                                                    # tripod plate, just proud of the underside
group("base", n0, (0, 0, 0))

V = (("site", (0.0, -0.62, 0.78)), ("maker", (0.62, -1, 0.24)), ("dealer", (0.4, -1, 0.18)), ("front", (0, -1, 0.03)), ("end", (1, -0.35, 0.12)), ("left", (-1, -0.5, 0.2)), ("rear", (0.6, 1, 0.35)), ("under", (0.5, -0.7, -0.7)),
     ("drum", (0.55, -1, 0.35), (0, -30, DZ - 12), 68), ("mirror", (0.05, -1, 0.5), (8, -40, DZ + 12), 45), ("panelr", (0.2, -1, 0.3), (60, F, 24), 45), ("panell", (0.1, -1, 0.3), (-65, F, 26), 42),
     ("sticker", (-0.1, -1, 0.1), (-148, -60, Z0 + 95), 40), ("vent", (0.3, -1, 0.15), (136, -60, Z0 + 58), 32), ("plate", (1, -0.4, 0.15), (190, 0, ZM), 85), ("screw", (1, -0.3, 0.25), (187, -27, Z0 + 78), 14), ("grip", (0.6, -0.9, 0.5), (50, 0, Z0 + H + 12), 50))
finish("scanner", arg("--out"), arg("--renders"), views=V, cull=True, groups=GROUPS)
