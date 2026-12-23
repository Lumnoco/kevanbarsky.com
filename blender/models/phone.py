"""Smartphone lying face up (KEV-553), after the iPhone 17 Pro in its orange finish; no logo or lettering. A 3D model viewer is open. Units mm.
71.9 x 150 x 8.75, long side along y, top at +Y, z up, full-width camera bar underneath. Antenna bands are slices of the frame itself, so they
follow its curve; buttons sit in real slots; the lower right one is recessed in a sloped surround. The screen lies under its own sheet of glass,
which is level with the frame. Positions read off photos in reference/phone (Wikimedia Commons, iFixit); the recessed button's is a guess to about 5 mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
def lit(n, h, g=0.06): return dull(mat("s" + n, h, rough=0.5, glow=g))
FRAME = mat("satin", "f78d55", metal=0.7, rough=0.36); BACK = mat("backglass", "ee8347", rough=0.4); BEZEL = mat("bezel", "050506", rough=0.3); BAND = mat("antenna", "b85c33", rough=0.5); WELL = mat("well", "050506", rough=0.8); LENS = mat("lensglass", "0a0c14", rough=0.05, coat=1.0); RING = mat("ring", "fb9a63", metal=0.75, rough=0.22)
W, L, T = 71.9, 150.0, 8.75; Z0 = 3.4                          # the bump lifts the body off the desk
def R(g, z, r=11.5): return [(x, y, Z0 + z) for x, y in rrect(W - 2 * g, L - 2 * g, r - g, 14)]
CAP = mat("capglass", "bd6236", rough=0.25); POLISH = mat("polish", "ffb285", metal=0.9, rough=0.2)
SKIN = [R(1.4, 0.0), R(0.5, 0.35), R(0.08, 1.2), R(0, 2.2), R(0, 6.55), R(0.08, 7.55), R(0.5, 8.4), R(1.0, 8.65), R(1.6, 8.65), R(1.7, 8.5), R(1.7, 7.6)]     # and down into the tray the screen sits in
frame_ = loft(SKIN, FRAME, 32)
MID, BOT = Z0 + 4.375, -L / 2
# ---- antenna bands: a slab is cut out of the frame and the same slice of the same shape goes back in another material
def slab(axis, side, at, w):
    a, b = at - w / 2, at + w / 2; o, i = side * 80, side * ((W if axis == "x" else L) / 2 - 1.5)
    return box(min(o, i), max(o, i), a, b, Z0 - 1, Z0 + 11, FRAME, 0) if axis == "x" else box(a, b, min(o, i), max(o, i), Z0 - 1, Z0 + 11, FRAME, 0)
BANDS = [("x", s, y) for s in (1, -1) for y in (-59.7, 58.8)]
def slice_of(b):
    """Only the part of a fresh copy of the frame that lies inside the slab."""
    o, k = loft(SKIN, BAND, 32), slab(*b, 1.12); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("i", "BOOLEAN"); m.operation, m.solver, m.object = "INTERSECT", "EXACT", k; bpy.ops.object.modifier_apply(modifier="i"); PARTS.remove(k); bpy.data.objects.remove(k)
    o.data.materials.clear(); o.data.materials.append(BAND)
    for q in o.data.polygons: q.material_index = 0
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
for b in BANDS: slice_of(b)
cuts = [slab(*b, 1.2) for b in BANDS]                          # the leftover hairline each side reads as the joint
# ---- buttons: each in its own slot with a dark gap round it
def side(s): return "+x" if s > 0 else "-x"
def key(s, y0, y1):                                            # stands a little proud
    c, h = (y0 + y1) / 2, y1 - y0; at = lambda d: (s * (W / 2 + d), c, MID)
    cuts.append(prism(side(s), at(-1.0), rrect(h + 0.36, 3.06, 1.5, 8), 3, FRAME, 0)); prism(side(s), at(-1.05), rrect(h + 0.6, 3.3, 1.6, 8), 0.1, WELL, 0)
    prism(side(s), at(-0.98), rrect(h, 2.7, 1.33, 8), 1.4, FRAME, 0.22, 3)
key(1, 16.5, 33); key(-1, 41.5, 47.8); key(-1, 26.5, 36.7); key(-1, 13, 23.2)
def camera_key(c=-21.0, h=17.0, w=2.6):
    """Touch-sensitive button set below the frame's surface, in a polished sloped surround."""
    at = lambda d: (W / 2 + d, c, MID); big, small = rrect(h + 1.7, w + 1.7, (w + 1.7) / 2 - 0.01, 10), rrect(h + 0.3, w + 0.3, (w + 0.3) / 2 - 0.01, 10)
    cuts.append(prism("+x", at(-1.0), big, 2, FRAME, 0))
    f, bm = frame("+x", at(0)), bmesh.new(); lip = rrect(h + 1.76, w + 1.76, (w + 1.76) / 2 - 0.01, 10)                    # polished lining: tucked under the frame's edge, down the slope, then straight in
    Q = [[bm.verts.new(f(u, v, d)) for u, v in o] for o, d in ((lip, -0.03), (small, -0.42), (small, -1.0))]; n = len(lip)
    for A, C in zip(Q, Q[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], C[(i + 1) % n], C[i]))
    bm.normal_update()
    if sum(q.normal.x for q in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    _obj(bm, POLISH, angle=50, recalc=False)
    prism("+x", at(-1.05), rrect(h + 0.6, w + 0.6, 1.55, 8), 0.1, WELL, 0); prism("+x", at(-0.98), rrect(h, w, w / 2 - 0.01, 10), 0.66, CAP, 0.12, 2)      # its face is 0.32 below the frame
camera_key()
# ---- bottom edge: charging port, its two screws, speaker and microphone holes
def hole(x, w, h, r, d): cuts.append(prism("-y", (x, BOT + d, MID), rrect(w, h, r, 8), d + 1, FRAME, 0)); prism("-y", (x, BOT + d + 0.08, MID), rrect(w + 0.2, h + 0.2, r, 8), 0.12, WELL, 0)
hole(0, 9.0, 3.1, 1.5, 1.4); prism("-y", (0, BOT + 1.35, MID), rrect(6.6, 0.75, 0.3, 3), 0.9, WELL, 0.1, 1)
for x in [s * (12.3 + 2.3 * i) for s in (-1, 1) for i in range(6)]: cuts.append(disc("-y", (x, BOT + 0.9, MID), 0.72, 2, FRAME, 0, 16)); disc("-y", (x, BOT + 0.98, MID), 0.85, 0.12, WELL, 0.01, 16)
for x in (-7.0, 7.0): cuts.append(disc("-y", (x, BOT + 0.5, MID), 0.8, 2, FRAME, 0, 20)); disc("-y", (x, BOT + 0.6, MID), 0.72, 0.3, RING, 0.08, 20); disc("-y", (x, BOT + 0.32, MID), 0.3, 0.08, WELL, 0.005, 6)
cut(frame_, *cuts)
prism("-z", (0, -22.3, Z0 + 0.2), rrect(64, 96.8, 8.5, 12), 0.27, BACK, 0.06, 1)                    # glass panel set into the metal back
# ---- under the glass: a black border with the screen set lower inside it, then the glass over everything
GLASS = mat("frontglass", "05070a", rough=0.03); next(n for n in GLASS.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.05
border = loft([R(1.75, 7.62), R(1.75, 8.4)], BEZEL, 40); cut(border, prism("+z", (0, 0, Z0 + 7.7), rrect(W - 5.6, L - 5.6, 9.1, 14), 3, BEZEL, 0))
loft([R(1.78, 8.42), R(1.78, 8.55), R(1.84, 8.62), R(1.95, 8.65), R(3.0, 8.65)], GLASS, 60, caps=(False, True))
# ---- camera bar across the back: three lenses on one side, flash, microphone, and depth sensor on the other
def P(g, z): return [(x, y + 51.0, z) for x, y in rrect(64.6 - 2 * g, 40.4 - 2 * g, 10.5 - g, 12)]
loft([P(-1.0, Z0 + 0.05), P(-0.5, Z0 - 0.1), P(-0.1, Z0 - 0.5), P(0, Z0 - 1.2), P(0.25, Z0 - 1.55), P(0.7, Z0 - 1.7)], FRAME, 50)
for x, y in ((21.7, 60.7), (21.7, 41.6), (4.2, 51.2)):
    c = (x, y, Z0 - 1.6); lathe("-z", c, [(7.7, 0), (7.7, 1.45), (7.4, 1.75), (6.95, 1.8), (6.85, 1.4)], RING, 56); lathe("-z", c, [(6.9, 1.5), (0, 1.5)], LENS, 40)
    lathe("-z", c, [(4.6, 1.54), (3.0, 1.54)], BEZEL, 36); lathe("-z", c, [(2.2, 1.56), (0, 1.56)], WELL, 28)
disc("-z", (-22.3, 60.7, Z0 - 1.65), 3.4, 0.2, mat("flash", "e9e2cf", rough=0.35), 0.1, 32); disc("-z", (-22.3, 51.1, Z0 - 1.65), 0.5, 0.12, WELL, 0.02, 14); disc("-z", (-22.3, 41.4, Z0 - 1.65), 3.4, 0.2, LENS, 0.1, 32)
# ---- screen
S = Z0 + 7.85; SW, SH = W - 5.4, L - 5.4; LV = 0.035
def shape(pts, m, k): prism("+z", (0, 0, S + (k - 1) * LV), pts, LV + 0.02, m, 0)
def rr(cx, cy, w, h, r, m, k, seg=6): shape([(cx + x, cy + y) for x, y in rrect(w, h, r, seg)], m, k)
def say(s, size, x, y, m, k, font=MED, align="CENTER"): label(s, size, m, "+z", (x, y, S + (k - 1) * LV + 0.02), font=font, align=align)
SKY = [lit(f"sky{i}", h) for i, h in enumerate(("101a33", "14213f", "19294c", "1f325a"))]; WHITE = lit("white", "d9dde6", 0.12); DIM = lit("dim", "7f8ba6"); GRID = lit("grid", "2c4270"); BLUE = lit("blue", "2f72e4", 0.12); ISLE = dull(mat("isle", "010102", rough=0.4), 0.02)
rr(0, 0, SW, SH, 9.2, SKY[0], 1, 12)
for i, (w, h) in enumerate(((60, 84), (48, 66), (34, 46))): shape([(w / 2 * math.cos(TAU * j / 44), 10 + h / 2 * math.sin(TAU * j / 44)) for j in range(44)], SKY[i + 1], 2 + i)
def line(a, b, w, m, k): a, b = Vector(a), Vector(b); d = (b - a).normalized(); n = Vector((-d.y, d.x)) * w / 2; shape([tuple(q) for q in (a - n, b - n, b + n, a + n)], m, k)
for i in range(7):                                             # floor grid the model stands on
    t = i / 6; line((-30 + 30 * t, -10 - 15 * t), (30 * t, 5 - 15 * t), 0.35, GRID, 5); line((30 - 30 * t, -10 - 15 * t), (-30 * t, 5 - 15 * t), 0.35, GRID, 5)
# the model: an isometric block bunny's stand-in, three stacked cubes shaded from the upper left
TOPC, LEFTC, RIGHTC = lit("ctop", "f0a08e", 0.1), lit("cleft", "e0674f", 0.1), lit("cright", "a63f2c", 0.1); TOPB, LEFTB, RIGHTB = lit("btop", "a9cbf7", 0.1), lit("bleft", "5f97e8", 0.1), lit("bright", "3264b5", 0.1)
def cube(cx, cy, a, mats, k):
    c, s = a * math.cos(math.pi / 6), a * 0.5
    shape([(cx - c, cy + s), (cx, cy), (cx + c, cy + s), (cx, cy + 2 * s)], mats[0], k); shape([(cx - c, cy + s), (cx - c, cy + s - a), (cx, cy - a), (cx, cy)], mats[1], k); shape([(cx, cy), (cx, cy - a), (cx + c, cy + s - a), (cx + c, cy + s)], mats[2], k)
N0 = len(PARTS); cube(-10.4, 4, 12, (TOPC, LEFTC, RIGHTC), 6); cube(10.4, 4, 12, (TOPC, LEFTC, RIGHTC), 6); cube(0, -2, 12, (TOPC, LEFTC, RIGHTC), 7); cube(0, 16, 12, (TOPB, LEFTB, RIGHTB), 8); BLOCKS = PARTS[N0:]      # turned on the site by phoneMove in object-moves.ts, which draws them from the same sizes
say("10:24", 6.4, -22, SH / 2 - 9, WHITE, 5, BOLD)
for i in range(4): rr(14.4 + i * 1.7, SH / 2 - 7.8 + i * 0.35, 1.15, 1.6 + i * 0.7, 0.3, WHITE, 5, 2)
rr(26.4, SH / 2 - 7.2, 7, 3.4, 1.1, WHITE, 5, 4); rr(26.4, SH / 2 - 7.2, 6, 2.4, 0.7, SKY[0], 6, 3); rr(25.5, SH / 2 - 7.2, 3.8, 1.8, 0.5, WHITE, 7, 3)
rr(0, SH / 2 - 7.2, 20, 5.8, 2.9, ISLE, 5, 10)
for r_, m_, k_ in ((1.75, dull(mat("isle2", "06070b", rough=0.3), 0.03), 6), (1.05, dull(mat("isle3", "10182c", rough=0.2), 0.1), 7), (0.45, ISLE, 8)): shape([(7 + r_ * math.cos(TAU * j / 28), SH / 2 - 7.2 + r_ * math.sin(TAU * j / 28)) for j in range(28)], m_, k_)      # front camera, inside the pill
say("Building blocks", 6.8, 0, SH / 2 - 24, WHITE, 5, BOLD); say("Drag to turn it", 4.2, 0, SH / 2 - 31, DIM, 5)
rr(0, -46, 44, 11.5, 5.75, BLUE, 5, 10); say("View in your room", 4.8, 0, -46, WHITE, 8, BOLD); say("12 MB  -  60 fps", 3.8, 0, -58, DIM, 5)
rr(0, -SH / 2 + 3.4, 23, 1.1, 0.55, WHITE, 5, 4)
V = (("site", (0.0, -0.62, 0.78)), ("right", (1, -0.35, 0.4)), ("ckey", (1, -0.25, 0.35), (W / 2, -21, MID), 12), ("band", (0.9, -0.5, 0.45), (W / 2 - 2, -59.7, MID), 9), ("bottom", (0.1, -1, 0.25), (0, BOT, MID), 30), ("isle", (0.2, -0.7, 0.6), (4, SH / 2 - 7, S), 15), ("keys", (-1, -0.3, 0.4), (-W / 2, 30, MID), 24), ("back", (-0.4, -0.7, -0.8)))
finish("phone", arg("--out"), arg("--renders"), views=V, cull=True, groups={
    "phone": ([o for o in PARTS if o not in BLOCKS], (0, 0, 0), None), "blocks": (BLOCKS, (0, 0, S), "phone")})
