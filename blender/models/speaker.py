"""Two-way studio monitor (KEV-553), generic: 5 inch paper-cone woofer, soft-dome tweeter in a waveguide, rear port. Units mm.
185 wide, 285 high, 222 deep plus knobs. Front faces -Y.
Back plate laid out after a real 5 inch monitor's rear panel (Yamaha HS5 photos, no lettering copied). Socket sizes from the makers'
drawings: Neutrik XLR A series (22 cutout, screws 19.8 x 19.8), Schurter 6200 inlet with fuse drawer (44 x 34 flange, screws 36 apart)."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
import bmesh
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/Barlow-Medium.ttf")
CAB = mat("vinyl", "1d1e21", rough=0.6); BAF = mat("satin", "202125", rough=0.5); TRIM = mat("lens", "141518", rough=0.42); SUR = mat("surround", "0f1012", rough=0.7)
CONE = mat("cone", "c4c3bd", rough=0.72); CAP = mat("cap", "bbbab4", rough=0.6); DOME = mat("dome", "17181b", rough=0.38); STEEL = mat("steel", "b9bcc1", metal=1.0, rough=0.32); BLACKM = mat("blackmetal", "17181a", metal=0.7, rough=0.42)
WELL = mat("well", "060607", rough=0.85); PRINT = mat("print", "c9ccd0", rough=0.6); LED = mat("led", "e9f4ff", rough=0.4, glow=1.6); RUBBER = mat("rubber", "17181a", rough=0.85); GOLD = mat("gold", "caa65a", metal=1.0, rough=0.3)
W, H, D = 185.0, 285.0, 222.0; F = -D / 2; TW, WF = 214.0, 84.0       # heights of the tweeter and woofer centres
Z0 = 3.0
# ---- cabinet and a baffle with generously rounded edges
cab = prism("+y", (0, F + 12, Z0 + H / 2), rrect(W, H, 5, 4), D - 12, CAB, 2.5, 3)
cut(cab, disc("-y", (0, F + 48, WF), 66, 60, CAB, 0, 72), disc("-y", (0, F + 40, TW), 43, 60, CAB, 0, 72), disc("+y", (0, D / 2 - 41, 232), 23.5, 60, CAB, 0, 64))
def rr(g, y, r): return [(u, y, Z0 + H / 2 + v) for u, v in rrect(W - 2 * g, H - 2 * g, r, 8)]
baf = loft([rr(0.8, F + 13.2, 5), rr(0.8, F + 11.8, 5), rr(0, F + 11.4, 5)] + [rr(11 * (1 - math.cos(a)), F + 11 * (1 - math.sin(a)), 5 + 5 * (1 - math.cos(a))) for a in (math.radians(9 * i) for i in range(1, 11))], BAF, 40)
cut(baf, disc("-y", (0, F + 20, WF), 66, 40, WELL, 0, 72), disc("-y", (0, F + 20, TW), 43, 40, WELL, 0, 72))
for s in (-1, 1): lathe("-z", (s * 66, F + 40, Z0), [(9, 0), (9, 2.4), (8, 3), (0, 3)], RUBBER, 28); lathe("-z", (s * 66, D / 2 - 30, Z0), [(9, 0), (9, 2.4), (8, 3), (0, 3)], RUBBER, 28)
def hexbolt(x, z, r, y, turn=0.3):
    s = lathe("-y", (x, y, z), [(r, 0), (r, 1.1), (r * 0.88, 1.7), (0, 1.8)], BLACKM, 28)
    cut(s, prism("-y", (x, y - 0.6, z), [(r * 0.5 * math.cos(turn + TAU * i / 6), r * 0.5 * math.sin(turn + TAU * i / 6)) for i in range(6)], 3, WELL, 0))
    prism("-y", (x, y - 0.6, z), [(r * 0.49 * math.cos(turn + TAU * i / 6), r * 0.49 * math.sin(turn + TAU * i / 6)) for i in range(6)], 0.08, WELL, 0)
# ---- woofer: trim ring, half-roll surround, paper cone with faint press rings, dust cap
c = (0, F, WF); a = lambda t0, t1, n: [t0 + (t1 - t0) * i / n for i in range(n + 1)]
lathe("-y", c, [(66.5, -14), (72.6, -0.2), (72.6, 1.6), (71.4, 2.6), (66.8, 2.8), (65, 1.6), (64.4, -1.2), (63.4, -1.6)], TRIM, 96, 32)
n0 = len(PARTS); lathe("-y", c, [(63.6, -1.5), (62.6, -1.3)] + [(56.4 + 5.9 * math.cos(t), -1.0 + 5.4 * math.sin(t)) for t in a(0, math.pi, 12)] + [(50, -1.6), (49.2, -2.2)], SUR, 96, 60)
SURROUND = PARTS[n0:]; n0 = len(PARTS)                          # stretches between the frame and the cone: speakerMove in object-moves.ts bends it
cone = []
for i in range(25):
    t = i / 24; r = 49.6 - 31.6 * t; cone.append((r, -2.1 - 21 * t ** 0.88 + (0.28 if i in (5, 6, 11, 12, 17, 18) else 0)))
lathe("-y", c, cone, CONE, 96, 60)
lathe("-y", c, [(19.4, -24.0), (19.2, -22.4)] + [(18.8 * math.cos(t), -22.2 + 7.4 * math.sin(t)) for t in a(0, math.pi / 2, 12)], CAP, 72, 60)
lathe("-y", c, [(20.6, -23.4), (20.1, -21.9), (19.2, -21.8), (18.7, -22.4)], SUR, 72, 60)
WOOFER = PARTS[n0:]                                             # moves in and out along its axis (KEV-557)
for i in range(4): q = math.radians(45 + 90 * i); hexbolt(68.9 * math.cos(q), WF + 68.9 * math.sin(q), 2.6, F - 2.6, 0.3 + i)
# ---- tweeter: shallow waveguide, dome, guard
c = (0, F, TW)
guide = curve([(43.6, 0.4), (41, 0.9), (34, -2.2), (26, -7.4), (19.5, -12.2), (15.6, -13.6)][::-1])
lathe("-y", c, [(48.4, -0.2), (48.4, 1.4), (47.4, 2.0), (44.4, 2.0)] + [(r, guide(r)[0] + 0.2) for r in a(43.4, 15.6, 22)] + [(15.2, -14.4)], TRIM, 96, 40)
lathe("-y", c, [(16, -14.4)] + [(14.2 + 1.5 * math.cos(t), -13.9 + 1.3 * math.sin(t)) for t in a(0, math.pi, 8)] + [(12.6, -14.2)], SUR, 64, 60)
lathe("-y", c, [(12.7, -14.4)] + [(12.6 * math.cos(t), -14 + 7.6 * math.sin(t)) for t in a(0, math.pi / 2, 12)], DOME, 64, 60)
for i in range(3):                                             # three slim guard arms
    q = math.radians(90 + 120 * i); d, e = (math.cos(q), math.sin(q)), (-math.sin(q), math.cos(q)); hull([(d[0] * r + e[0] * w, F - y, TW + d[1] * r + e[1] * w) for r, y in ((22, -9.4), (20, -8.6), (4, -3.4), (4, -4.6), (21, -11)) for w in (-0.9, 0.9)], TRIM, 0.3)
lathe("-y", c, [(5.2, -5.0), (5.4, -3.9), (4.6, -3.1), (0, -2.9)], TRIM, 32)
for i in range(4): q = math.radians(45 + 90 * i); hexbolt(46.2 * math.cos(q), TW + 46.2 * math.sin(q), 1.7, F - 1.9, 0.8 + i)
# ---- front light and a small plate (no brand)
prism("-y", (66, F - 0.05, 19), rrect(9, 2.2, 1.1), 0.5, LED, 0.1)
# ---- back: reflex port, amplifier plate with fins, controls, sockets
B = D / 2
lathe("+y", (0, B, 232), [(33, 0), (33, 1.6), (31, 2.4), (28, 1.6), (24, -3), (22, -10), (21.4, -40)], TRIM, 64, 45); lathe("+y", (0, B - 40, 232), [(21.4, 0), (0, 0)], WELL, 32)
# Back plate coordinates: u = to the right as seen from behind (world -x), z = height, w = out from the cabinet's back face.
S = 2.9                                                        # the plate's outer surface
def at(u, z, w=S): return (-u, B + w, z)
NICKEL, PLATE, MOULD, STICK, INK, FOIL = STEEL, BLACKM, TRIM, CAP, DOME, TRIM       # shared, so the back adds no draw calls
plate = prism("+y", (0, B - 0.1, 100), rrect(164, 182, 4), S + 0.1, PLATE, 0.6)
def hole(u, z, outline, depth, m=WELL, extra=()):              # a real recess: through the plate (and any part given) into the cabinet
    for t in (plate, cab) + tuple(extra): cut(t, prism("+y", at(u, z, -depth), outline, depth + 9, m, 0))
def ring(r, n=36, du=0, dz=0): return [(du + r * math.cos(TAU * i / n), dz + r * math.sin(TAU * i / n)) for i in range(n)]
def rect(u0, u1, v0, v1): return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
def cross_screw(u, z, r, w=S, turn=0.4):                       # pan head with a real cross slot
    s = lathe("+y", at(u, z, w), [(r, -0.1), (r, 0.55), (r * 0.82, 1.2), (r * 0.45, 1.45), (0, 1.5)], BLACKM, 24, 40)
    for a in (turn, turn + math.pi / 2):
        d, e = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        cut(s, prism("+y", at(u, z, w + 0.55), [(d[0] * r * i + e[0] * r * j, d[1] * r * i + e[1] * r * j) for i, j in ((-0.66, -0.14), (0.66, -0.14), (0.66, 0.14), (-0.66, 0.14))], 2, WELL, 0))
def words(t, size, u, z, w=S + 0.12, m=PRINT, align="CENTER", bold=0.0): label(t, size, m, "+y", at(u, z, w), font=FONT, res=1, align=align, bold=bold)
def flat(u0, u1, z0, z1, w=S + 0.12, m=PRINT):                 # a printed bar: one face
    text_face([at(u0, z0, w), at(u1, z0, w), at(u1, z1, w), at(u0, z1, w)], m)
def text_face(pts, m):
    bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in pts]); bm.normal_update()
    if bm.faces[:][0].normal.y < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    _obj(bm, m, recalc=False)
def stroke(a, b, t=0.45, w=S + 0.12, m=PRINT):                 # a printed line from a to b, (u, z)
    dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz); ex, ez = -dz / L * t / 2, dx / L * t / 2
    text_face([at(a[0] + ex, a[1] + ez, w), at(b[0] + ex, b[1] + ez, w), at(b[0] - ex, b[1] - ez, w), at(a[0] - ex, a[1] - ez, w)], m)
def frame_lines(u0, u1, z0, z1, t=0.45):
    for a, b in (((u0, z0), (u1, z0)), ((u1, z0), (u1, z1)), ((u1, z1), (u0, z1)), ((u0, z1), (u0, z0))): stroke(a, b, t)
# ---- XLR input: nickel flange with two screwed ears, deep annular slot, moulded insert with keyway and three contacts, push latch
XU, XZ = 40.0, 135.0
hole(XU, XZ, ring(10.6, 48), 14)
lathe("+y", at(XU, XZ, 0), [(12.5, S - 0.1), (12.5, S + 0.8), (11.9, S + 1.3), (10.4, S + 1.3), (9.9, S + 0.9), (9.7, S - 1), (9.7, -11), (0, -11)], NICKEL, 64, 40)
ins = prism("+y", at(XU, XZ, -11.2), ring(8.1, 48), S + 11.8, MOULD, 0.45)      # a flat n-gon face, so the cuts shade cleanly
PINS = ((-4.05, 0.0, "2"), (4.05, 0.0, "1"), (0.0, -4.05, "3"))
for du, dz, n in PINS: cut(ins, prism("+y", at(XU + du, XZ + dz, -7), ring(1.55, 20), 12, WELL, 0))
cut(ins, prism("+y", at(XU, XZ, -5), rect(-1.3, 1.3, 5.6, 10), 12, WELL, 0))                  # keyway
for du, dz, n in PINS:
    lathe("+y", at(XU + du, XZ + dz, 0), [(1.55, S - 2.6), (1.5, S - 0.9), (1.0, S - 0.9), (0.85, S - 3.4)], NICKEL, 20)     # the sprung contact inside
    words(n, 2.5, XU + du * 1.02 + (0 if du else 2.7), XZ + dz + (2.9 if du else -0.6), S + 0.68)
for sx, sz in ((-1, 1), (1, -1)):
    eu, ez = sx * 9.9, sz * 9.9; base = math.atan2(sz, sx)
    prism("+y", at(XU, XZ, S - 0.05), [(11.2 * math.cos(base - 0.62), 11.2 * math.sin(base - 0.62))] + [(eu + 3.7 * math.cos(base - 1.75 + 3.5 * i / 12), ez + 3.7 * math.sin(base - 1.75 + 3.5 * i / 12)) for i in range(13)] + [(11.2 * math.cos(base + 0.62), 11.2 * math.sin(base + 0.62))], 1.05, NICKEL, 0.35)
    cross_screw(XU + eu, XZ + ez, 2.5, S + 1.0, 0.3 + sx)
prism("+y", at(XU, XZ, S + 0.9), [(-3.0, 8.3), (3.0, 8.3), (3.0, 10.2), (5.0, 11.3), (5.0, 13.6), (3.6, 14.8), (-3.6, 14.8), (-5.0, 13.6), (-5.0, 11.3), (-3.0, 10.2)], 2.5, NICKEL, 0.6)
words("PUSH", 2.7, XU, XZ + 12.5, S + 3.52, INK, bold=0.04)
# ---- 1/4 inch jack: washer, hex nut, threaded bush, metal lip, a bore you can see down with its tip spring
JU, JZ = 40.0, 108.0
hole(JU, JZ, ring(4.6), 15)
lathe("+y", at(JU, JZ, 0), [(8.9, S - 0.1), (8.9, S + 0.5), (8.4, S + 0.85), (5.5, S + 0.85)], NICKEL, 48)
lathe("+y", at(JU, JZ, 0), [(8.2, S + 0.8), (8.2, S + 2.9), (7.4, S + 3.4), (5.4, S + 3.4)], NICKEL, 6, 30)
lathe("+y", at(JU, JZ, 0), [(5.8, S + 0.8), (5.8, S + 3.8), (5.35, S + 4.0), (5.8, S + 4.3), (5.8, S + 4.7), (5.35, S + 4.9), (5.8, S + 5.2), (5.4, S + 5.6), (4.5, S + 5.6)], MOULD, 40, 40)
lathe("+y", at(JU, JZ, 0), [(4.5, S + 5.6), (4.3, S + 5.9), (3.5, S + 5.9), (3.25, S + 5.4), (3.25, S + 3.6)], NICKEL, 40, 40)
lathe("+y", at(JU, JZ, 0), [(3.25, S + 3.6), (3.25, -3), (3.6, -3.4), (3.6, -12), (0, -12)], WELL, 32, 40)
hull([at(JU + du, JZ + dz, w) for du, dz, w in ((-0.9, -3.2, -1), (0.9, -3.2, -1), (-0.9, -1.8, 2), (0.9, -1.8, 2), (-0.9, -3.2, -9), (0.9, -3.2, -9))], GOLD, 0.2)
# ---- level knob with its printed scale
KU, KZ = 40.0, 166.0
lathe("+y", at(KU, KZ, 0), [(8.6, S - 0.1), (8.6, S + 0.9), (8, S + 1.3), (0, S + 1.3)], MOULD, 48)
knurl("+y", at(KU, KZ, 0), 7.4, 0.8, 18, S + 1.3, S + 8.6, MOULD)
lathe("+y", at(KU, KZ, 0), [(6.9, S + 7), (6.9, S + 10.4), (6.1, S + 11.2), (0, S + 11.3)], MOULD, 48, 40)
PT = math.radians(90 + 27)                                     # pointer: between +4 and MIN
stroke((KU + 1.6 * math.cos(PT), KZ + 1.6 * math.sin(PT)), (KU + 6.2 * math.cos(PT), KZ + 6.2 * math.sin(PT)), 1.1, S + 11.45)
c_, s_ = math.cos(PT), math.sin(PT)                            # the white line carries on down the side
hull([at(KU + c_ * r - s_ * t, KZ + s_ * r + c_ * t, w) for r in (6.5, 7.6) for t in (-0.5, 0.5) for w in (S + 2, S + 8.7)], PRINT, 0)
text_face([at(KU - 1.3, KZ + 14.0, S + 0.12), at(KU + 1.3, KZ + 14.0, S + 0.12), at(KU, KZ + 12.0, S + 0.12)], PRINT)
for i in range(11):
    q = math.radians(-135 + 27 * i + 90); r1 = 12.4 if i % 5 == 0 and i != 5 else 11.6
    stroke((KU + 9.8 * math.cos(q), KZ + 9.8 * math.sin(q)), (KU + r1 * math.cos(q), KZ + r1 * math.sin(q)), 0.55)
words("+4dB", 3.4, KU, KZ + 17); words("MIN", 3.4, KU - 13.5, KZ - 11); words("-10dB", 3.4, KU + 14.5, KZ - 11); words("LEVEL", 4.2, KU + 23, KZ)
words("1", 4.4, 59, XZ); words("INPUT", 4.6, 63.5, 121.5); words("2", 4.4, 59, JZ)
# ---- two three-way slide switches, each in a slot cut through the plate
for z, name, vals in ((87.0, "ROOM\nCONTROL", ("0", "-2dB", "-4dB")), (72.5, "HIGH\nTRIM", ("+2dB", "0", "-2dB"))):
    hole(52, z, rect(-2.1, 2.1, -4.8, 4.8), 5)
    box(-53.7, -50.3, B - 2, B + S + 3.0, z + 0.2, z + 3.2, MOULD, 0.4)
    for i in range(3): box(-53.4, -50.6, B + S + 2.9, B + S + 3.4, z + 0.55 + i * 0.95, z + 1.0 + i * 0.95, MOULD, 0.1, 1)
    words(name, 3.5, 36, z)
    for i, t in enumerate(vals):
        dz = 4.3 * (1 - i); stroke((55.6, z + dz * 0.7), (58.2, z + dz), 0.35); stroke((58.2, z + dz), (59.6, z + dz), 0.35); words(t, 3.0, 60.6, z + dz, align="LEFT")
frame_lines(18, 74, 65, 189); stroke((18, 150), (74, 150)); stroke((18, 97), (74, 97))
# ---- rocker power switch: snap-in bezel, well, and a rocker with its "on" end pressed in
RU, RZ = 45.0, 55.0
hole(RU, RZ, rect(-9.3, 9.3, -6.3, 6.3), 7)
bez = prism("+y", at(RU, RZ, S - 0.05), rrect(22, 16, 1.6), 1.9, MOULD, 0)
cut(bez, prism("+y", at(RU, RZ, 0), rect(-9.2, 9.2, -6.2, 6.2), 9, WELL, 0))
rw = lambda u: S + 4.4 - (u + 8.6) * 3.7 / 17.2                 # the rocker's face: "off" end up, "on" end pressed in
hull([at(RU + du, RZ + dz, w) for dz in (-5.7, 5.7) for du, w in ((-8.6, -1), (8.6, -1), (-8.6, rw(-8.6)), (8.6, rw(8.6)))], MOULD, 0.7)
text_face([at(RU + 4.6 + 1.1 * math.cos(TAU * i / 12), RZ + 1.1 * math.sin(TAU * i / 12), rw(4.6 + 1.1 * math.cos(TAU * i / 12)) + 0.12) for i in range(12)], PRINT)
for i in range(20):                                            # printed circle (off) and bar (on) beside it
    a, b = TAU * i / 20, TAU * (i + 1) / 20
    stroke((RU - 15 + 1.7 * math.cos(a), RZ + 1.7 * math.sin(a)), (RU - 15 + 1.7 * math.cos(b), RZ + 1.7 * math.sin(b)), 0.55)
flat(RU + 14.6, RU + 15.4, RZ - 2.1, RZ + 2.1)
# ---- mains inlet with fuse drawer (screw-on): deep shroud, three blades, pull-out drawer with its pry notch
IU, IZ = 45.0, 28.0
CAV = [(-12, -3.1), (12, -3.1), (12, 8.6), (6.8, 14.1), (-6.8, 14.1), (-12, 8.6)]
FL = [(-13.7, 17), (13.7, 17), (15.6, 15.8), (21.4, 4.2), (22, 2), (22, -2), (21.4, -4.2), (15.6, -15.8), (13.7, -17), (-13.7, -17), (-15.6, -15.8), (-21.4, -4.2), (-22, -2), (-22, 2), (-21.4, 4.2), (-15.6, 15.8)]
inlet = prism("+y", at(IU, IZ, S - 0.05), FL, 2.55, MOULD, 0.7)
hole(IU, IZ, CAV, 16.5, MOULD, (inlet,))
cut(inlet, prism("+y", at(IU, IZ, S + 0.9), rect(-12.3, 12.3, -14.6, -4.3), 5, WELL, 0))
prism("+y", at(IU, IZ, S + 0.8), [(-11.8, -14.1), (11.8, -14.1), (11.8, -4.8), (4.2, -4.8), (4.2, -6.6), (-4.2, -6.6), (-4.2, -4.8), (-11.8, -4.8)], 1.25, TRIM, 0.35)
words("T1AL 250V", 2.6, IU, IZ - 10.6, S + 2.17)
for du, dz in ((-7.0, 2.4), (7.0, 2.4), (0.0, 6.4)):
    hull([at(IU + du + a * 0.9, IZ + dz + b * 2.0, w) for a, b, w in ((-1, -1, -16), (1, -1, -16), (1, 1, -16), (-1, 1, -16), (-1, -1, -1.6), (1, -1, -1.6), (1, 1, -1.6), (-1, 1, -1.6), (-0.45, -0.75, -0.4), (0.45, -0.75, -0.4), (0.45, 0.75, -0.4), (-0.45, 0.75, -0.4))], NICKEL, 0.15, 1)
for sx in (-1, 1):
    cut(inlet, lathe("+y", at(IU + sx * 18, IZ, S + 1.0), [(1.8, 0), (3.2, 1.55), (3.2, 4), (0, 4)], MOULD, 24))       # countersinks
    cross_screw(IU + sx * 18, IZ, 2.9, S + 1.05, 0.2 * sx)
words("AC IN", 4.0, 71, IZ + 16)
# ---- the printed left half: header, the two response charts, serial sticker, rating label
words("POWERED MONITOR", 6.2, -70, 182, align="LEFT", bold=0.08); words("TWO-WAY ACTIVE SYSTEM", 3.6, -70, 173.5, align="LEFT")
for z0, name, hz, rows in ((133.0, "ROOM CONTROL", "500Hz", ("0dB", "-2dB", "-4dB")), (101.0, "HIGH TRIM", "2kHz", ("+2dB", "0dB", "-2dB"))):
    words(name, 3.8, -48, z0 + 21.5, align="LEFT"); words(hz, 3.0, -31, z0 - 3.5)
    frame_lines(-62, -12, z0, z0 + 17, 0.35)
    for u in (-48, -38, -28, -20): stroke((u, z0), (u, z0 + 17), 0.25)
    for i, t in enumerate(rows): z = z0 + 13 - 4.5 * i; stroke((-62, z), (-12, z), 0.25); words(t, 2.8, -63.5, z, align="RIGHT")
    for i in range(3):
        if z0 > 120: z = z0 + 13 - 4.5 * i; stroke((-58, z0 + 4 + 0.5 * (2 - i)), (-40, z), 0.55); stroke((-40, z), (-12, z), 0.55)
        else: z = z0 + 13 - 4.5 * i; stroke((-62, z0 + 8.5), (-34, z0 + 8.5), 0.55); stroke((-34, z0 + 8.5), (-18, z), 0.55); stroke((-18, z), (-12, z), 0.55)
prism("+y", at(-42, 85, S - 0.05), rrect(38, 8, 0.8), 0.2, STICK, 0)
words("SER No. 004217", 4.0, -42, 85, S + 0.3, INK, bold=0.05)
prism("+y", at(-33, 43, S - 0.05), rrect(74, 56, 1.5), 0.2, FOIL, 0)
W2 = S + 0.3
words("POWERED MONITOR  2 x 35 W", 3.6, -66, 66, W2, align="LEFT", bold=0.04); words("100-240 V ~  50/60 Hz  45 W", 3.3, -66, 59.5, W2, align="LEFT")
stroke((-66, 55), (0, 55), 0.35, W2)
words("CAUTION: RISK OF ELECTRIC SHOCK.\nDO NOT REMOVE THE BACK PANEL.\nREFER SERVICING TO QUALIFIED STAFF.\nTHIS APPARATUS MUST BE EARTHED.", 2.8, -66, 43, W2, align="LEFT")
for i, t in enumerate((0.9, 0.4, 0.4, 1.4, 0.4, 0.9, 1.4, 0.4, 0.4, 0.9, 0.4, 1.4, 0.9, 0.4, 1.4, 0.4, 0.9, 0.4, 0.4, 1.4, 0.9, 0.4)):    # barcode
    u = -66 + i * 1.75; flat(u, u + t * 0.8, 19, 27, W2)
words("MADE TO ORDER", 3.0, -10, 23, W2)
for u in (-77, 77):
    for z in (14, 72, 130, 186): cross_screw(u, z, 3.1, S, 0.5 + z * 0.1 + u)
for z in (14, 186): cross_screw(6, z, 3.1, S, z * 0.07)
V = (("site", (0.0, -0.62, 0.78)), ("quarter", (0.6, -0.75, 0.38)), ("left", (1, -0.12, 0.3)),
     ("back", (0, 1, 0.08)), ("rear", (-0.55, 0.8, 0.35)),
     ("xlr", (-0.3, 1, 0.2), (-XU, B, XZ), 21), ("jack", (-0.4, 1, 0.25), (-JU, B, JZ), 15), ("controls", (-0.3, 1, 0.3), (-45, B, 160), 40),
     ("switches", (-0.3, 1, 0.3), (-48, B, 80), 30), ("power", (-0.35, 1, 0.4), (-IU, B, 40), 40), ("label", (0, 1, 0.1), (36, B, 65), 60))
finish("speaker", arg("--out"), arg("--renders"), views=V, cull=True, groups={"speaker": ([o for o in PARTS if o not in WOOFER + SURROUND], (0, 0, 0), None),
    "woofer": (WOOFER, (0, F, WF), "speaker"), "surround": (SURROUND, (0, F, WF), "speaker")})
