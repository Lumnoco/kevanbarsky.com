"""Apple 27 inch Studio Display on the tilt-adjustable stand (KEV-553), no logo, no lettering. The sales demo is on screen,
Zoë two ways: left of the divider a blocky video stream, right the crisp model. Sizes: Apple's tech specs (62.3 wide, 47.8 high, 16.8 deep, cm),
the rest measured off Apple's size drawings (back and side), ports picture and hinge close-up (reference/monitor/).
Panel leans back 11 degrees (the real tilt runs -5 to +25). Front faces -Y, z up. Units mm."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
import numpy as np
from mathutils import Matrix
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
def lit(n, h, g=0.1): return dull(mat("s" + n, h, rough=0.45, glow=g))
ALU = mat("aluminium", "d9dadc", metal=0.85, rough=0.42)           # bead-blasted silver aluminium: body and stand
CAP = mat("steel", "c4c6c9", metal=1.0, rough=0.24); BEZEL = dull(mat("bezel", "050506", rough=0.4), 0.1); PLUG = mat("rubber", "131314", rough=0.7)
DEEP = mat("well", "08080a", rough=0.7); VENT = mat("ventwall", "3b3d41", metal=0.7, rough=0.55); LINER = mat("liner", "2b2c2f", metal=0.8, rough=0.4)
GLASS = mat("frontglass", "020303", rough=0.05); next(n for n in GLASS.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.07
LENS = mat("lens", "0a1220", metal=0.3, rough=0.08, coat=0.6); RING = mat("grip", "1d1e22", rough=0.45)

# ---- the display, drawn upright: front glass at y = FY, then tilted about the hinge. 362 high, its foot gap 116
W, H, D = 623.0, 362.0, 20.0; SW, SH = 596.7, 335.7; BOT = 116.0; CZ = BOT + H / 2     # lit area 596.7 x 335.7: a 13.15 border all round
HY, HZ, HR = 13.3, 207.0, 10.3; FY = HY - 31.0; BY = FY + D                             # hinge axis 11 behind the back face
TILT = Matrix.Translation((0, HY, HZ)) @ Matrix.Rotation(math.radians(-11), 4, "X") @ Matrix.Translation((0, -HY, -HZ))
def rr(w, h, r, y): return [(x, y, CZ + z) for x, z in rrect(w, h, r, 8)]
body = loft([rr(W - 6, H - 6, 2.5, BY), rr(W - 2, H - 2, 4.3, BY - 0.6), rr(W, H, 5, BY - 2.2), rr(W, H, 5, FY + 1.1), rr(W - 0.6, H - 0.6, 4.7, FY + 0.45), rr(W - 2.0, H - 2.0, 4.0, FY + 0.3)], ALU, 40, (True, False))
loft([rr(W - 2.0, H - 2.0, 4.0, FY + 0.3), rr(W - 2.5, H - 2.5, 3.8, FY)], BEZEL, 30, (False, True))          # thin alloy lip, then black glass to the edge

# vents: a perforated strip let into the top and bottom faces, 3 staggered rows of hex holes (the real one is finer; this many stays light), each a real little pit
VX, VY0, VY1 = 303.0, BY - 11.8, BY - 4.0
cut(body, *[box(-VX, VX, VY0, VY1, z - 1.5, z + 1.5, ALU, 0) for z in (BOT, BOT + H)])
def vent(z, up):
    """The strip at height z whose face looks up (+1) or down (-1)."""
    NR, P, HO = 3, 3.0, 1.05; rh = (VY1 - VY0) / NR; n = int(2 * VX / P) - 1; bm = bmesh.new(); V = {}
    def v(x, y, d=0.0):
        k = (round(x, 3), round(y, 3), d)
        if k not in V: V[k] = bm.verts.new((x, y, z - up * d))
        return V[k]
    def face(q, m):
        f = bm.faces.new(q); f.normal_update(); f.material_index = m
        if f.normal.z * up < 0: f.normal_flip()
    E = VX + 0.3; ys = [VY0 - 0.3] + [VY0 + rh * j for j in range(1, NR)] + [VY1 + 0.3]; lines = [{round(-E, 3), round(E, 3)} for _ in ys]
    cells = []; R = lambda *q: {round(x, 3) for x in q}
    for j in range(NR):
        x0 = -n * P / 2 + (P / 4 if j % 2 else -P / 4)
        for i in range(n):
            a = x0 + i * P; cells.append((j, a)); lines[j] |= R(a, a + P / 2, a + P); lines[j + 1] |= R(a, a + P / 2, a + P)
    for j, a in cells:
        cx, cy = a + P / 2, VY0 + rh * (j + 0.5)
        out = [v(cx, ys[j + 1]), v(a, ys[j + 1]), v(a, ys[j]), v(cx, ys[j]), v(a + P, ys[j]), v(a + P, ys[j + 1])]
        hexa = [v(cx + HO * math.cos(math.radians(90 + 60 * k)), cy + HO * math.sin(math.radians(90 + 60 * k)), 0.001) for k in range(6)]
        for k in range(6): face((out[k], out[(k + 1) % 6], hexa[(k + 1) % 6], hexa[k]), 0)
        deep = v(cx, cy, 1.1)
        for k in range(6): face((hexa[k], hexa[(k + 1) % 6], deep), 1)
    for j in range(NR):                                          # the plain ends of each row
        x0 = -n * P / 2 + (P / 4 if j % 2 else -P / 4)
        for lo, hi in ((-E, x0), (x0 + n * P, E)):
            top = sorted(x for x in lines[j + 1] if lo - 0.01 <= x <= hi + 0.01); bot = sorted(x for x in lines[j] if lo - 0.01 <= x <= hi + 0.01)
            face([v(x, ys[j]) for x in bot] + [v(x, ys[j + 1]) for x in reversed(top)], 0)
    o = kit._obj(bm, ALU, recalc=False); o.data.materials.append(VENT)
vent(BOT + 0.15, -1); vent(BOT + H - 0.15, 1)

# back: four USB-C ports 15.2 apart, 27 above the bottom edge (the two Thunderbolt ones nearest the middle), a dot under the last
def stad(w, h, x, z, y): return [(x + u, y, z + v) for u, v in rrect(w, h, w / 2 - 0.02, 6)]
PZ = BOT + 27.0; PORTS = (218.8, 203.6, 188.4, 173.2)
for px in PORTS:
    cut(body, loft([stad(3.5, 9.3, px, PZ, y) for y in (BY - 7, BY + 3)], ALU))
    loft([stad(4.0, 9.8, px, PZ, BY + 0.11), stad(3.3, 9.1, px, PZ, BY + 0.12), stad(3.0, 8.8, px, PZ, BY - 0.5)], LINER, 30, (False, False))
    bm_in = loft([stad(3.0, 8.8, px, PZ, BY - 0.5), stad(2.9, 8.7, px, PZ, BY - 6)], DEEP, 30, (False, True))
    for p in bm_in.data.polygons: p.flip()
    box(px - 0.4, px + 0.4, BY - 6, BY - 1.2, PZ - 3.3, PZ + 3.3, LINER, 0.25, 1)            # the tongue
lathe("+y", (PORTS[-1], BY, PZ - 8.4), [(0.75, -0.2), (0.7, 0.12), (0, 0.12)], DEEP, 16)
lathe("+y", (0, BY, BOT + H - 9), [(0.7, -0.2), (0.65, 0.12), (0, 0.12)], DEEP, 12)          # microphone pinhole
# no power plug or recess: a plug with no cord looked wrong through the stand's cable hole, so the back is left flat there (Kevan, 2026-12-22)
# hinge tongue into the back
box(-58, 58, BY - 0.8, BY + 3.0, HZ - 6, HZ + 6, ALU, 1.0)
# front camera in the middle of the top border, with its tiny green-light window beside it
TOPZ = BOT + H - 6.6
lathe("-y", (0, FY, TOPZ), [(3.0, -0.1), (2.9, 0.35), (2.0, 0.4), (1.8, 0.2), (0, 0.2)], RING, 32)
dome("-y", (0, FY, TOPZ), 1.5, 0.25, 0.45, LENS, 24, 5)
lathe("-y", (9, FY, TOPZ), [(0.8, -0.1), (0.75, 0.2), (0, 0.2)], RING, 16)
# the glass over everything
loft([rr(W - 2.5, H - 2.5, 3.8, FY), rr(W - 2.7, H - 2.7, 3.7, FY - 1.25)], GLASS, 30, (False, True))   # walled, so no slit under it
S = FY - 0.15; LV = 0.14
def shape(pts, m, k): prism("-y", (0, S - (k - 1) * LV, CZ), pts, LV + 0.03, m, 0)
def rect(x0, x1, z0, z1, m, k): shape([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], m, k)
WHITE = lit("white", "d4d7dc", 0.2); BAR = lit("bar", "0c1424")
# the picture: Zoë, looking straight out, so the divider runs down the middle of her face (KEV-559). Taken from her own model by scripts/shoot-monitor.mjs
PIC = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../maps/monitor-zoe.webp")); PIC.pack()
SCREEN = dull(mat("screen", "ffffff", rough=0.5)); tr = SCREEN.node_tree; tex = tr.nodes.new("ShaderNodeTexImage"); tex.image = PIC
uvs = tr.nodes.new("ShaderNodeUVMap"); uvs.uv_map = "UVMap"; tr.links.new(uvs.outputs["UV"], tex.inputs["Vector"])      # by name: joining the parts leaves no default
tr.links.new(tex.outputs["Color"], next(n for n in tr.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); f = bm.faces.new([bm.verts.new((x * SW / 2, S - LV, CZ + z * SH / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
for l, q in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = q
kit._obj(bm, SCREEN, recalc=False)
# left, over it: the same picture as a starved video stream, one colour per block
PW, PH = PIC.size; px = np.empty(PW * PH * 4, np.float32); PIC.pixels.foreach_get(px); px = px.reshape(PH, PW, 4)[:, :, :3]     # bottom row first
px = np.where(px > 0.04045, ((px + 0.055) / 1.055) ** 2.4, px / 12.92)
NX, NZ = 20, 22; V, Fc, Q = [], [], []
for i in range(NX):
    for j in range(NZ):
        x0, x1, z0, z1 = -SW / 2 + SW / 2 * i / NX, -SW / 2 + SW / 2 * (i + 1) / NX, -SH / 2 + SH * j / NZ, -SH / 2 + SH * (j + 1) / NZ
        tot = px[round(PH * j / NZ):round(PH * (j + 1) / NZ), round(PW / 2 * i / NX):round(PW / 2 * (i + 1) / NX)].mean((0, 1))
        w = 1 + (((i // 2) * 7 + (j // 2) * 5) % 5 - 2) * 0.05; n = len(V); V += [(a, S - 2 * LV, CZ + b) for a, b in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]; Q += [tuple(float(c) for c in tot * w)] * 4; Fc.append((n, n + 1, n + 2, n + 3))
BLOCKY = [picture(V, Fc, Q)]; N0 = len(PARTS)
# white, with a navy edge so it shows against her white blaze
circle = lambda r: [(r * math.cos(TAU * j / 40), 8 + r * math.sin(TAU * j / 40)) for j in range(40)]
rect(-2.8, 2.8, -SH / 2, SH / 2, BAR, 3); rect(-1.6, 1.6, -SH / 2, SH / 2, WHITE, 4); shape(circle(16.6), BAR, 5); shape(circle(15), WHITE, 6)
for s in (-1, 1): shape([(s * 10, 8), (s * 3.6, 8 + s * 5.4), (s * 3.6, 8 - s * 5.4)], BAR, 7)
DIVIDER = PARTS[N0:]
for x, s, w in ((-SW / 2 + 16, "VIDEO", 84), (SW / 2 - 16 - 84, "MODEL", 84)):
    shape([(x + w / 2 + a, SH / 2 - 31 + b) for a, b in rrect(w, 30, 15, 8)], BAR, 3); label(s, 18, WHITE, "-y", (x + w / 2, S - 4 * LV, CZ + SH / 2 - 31), font=BOLD)
for o in kit.PARTS: o.data.transform(TILT)

# ---- the stand: one bent aluminium blade, 151.6 wide and 9.4 thick, rolled round the hinge at the top, on a flat foot
A = math.radians(13.85); d, n = Vector((math.sin(A), -math.cos(A))), Vector((math.cos(A), math.sin(A))); h = Vector((HY, HZ))
def on(off, t): return h + n * off + d * t
def quad(a, c, b, k=8): return [a * (1 - t) ** 2 + c * 2 * t * (1 - t) + b * t * t for t in (i / k for i in range(k + 1))]
TOP = 7.35                                                   # the leg flares out a hair above the foot top (7.2), so the two never share a plane
tf = (h.y - 1.9 * n.y - TOP) / -d.y; tr = (h.y + 7.5 * n.y - TOP) / -d.y; cf, cr = on(-1.9, tf), on(7.5, tr)
a0, a1 = on(7.5, math.sqrt(HR ** 2 - 7.5 ** 2)) - h, on(-1.9, math.sqrt(HR ** 2 - 1.9 ** 2)) - h
t0 = math.atan2(a0.y, a0.x); t1 = math.atan2(a1.y, a1.x) % TAU
side = [Vector((cf.x - 7.7, 6.6))] + quad(Vector((cf.x - 7.7, TOP)), cf, on(-1.9, tf - 7.7))
side += [h + Vector((math.cos(t0 + (t1 - t0) * i / 40), math.sin(t0 + (t1 - t0) * i / 40))) * HR for i in range(40, -1, -1)]
side += quad(on(7.5, tr - 6.3), cr, Vector((cr.x + 6.3, TOP))) + [Vector((cr.x + 6.3, 6.6))]
leg = prism("+x", (-75.8, 0, 0), [(p.x, p.y) for p in side], 151.6, ALU, 0.8, 2)
cut(leg, prism("-y", (0, 100, 136), rrect(40, 60, 19.9, 12), 95, ALU, 0))                  # the oval cable hole
for s in (-1, 1):                                            # hinge end caps: a fine groove, then a brushed disc that catches light in wedges
    ax = "+x" if s > 0 else "-x"; c = (s * 75.8, HY, HZ)
    lathe(ax, c, [(8.9, -0.3), (8.7, 0.3), (8.3, 0.3)], CAP, 48); lathe(ax, c, [(8.3, 0.3), (8.0, 0.1), (7.7, 0.1), (7.5, 0.5)], LINER, 48)
    fr, bm = frame(ax, c), bmesh.new(); mid = bm.verts.new(fr(0, 0, 0.75))
    ring = [bm.verts.new(fr(7.5 * math.cos(TAU * i / 48), 7.5 * math.sin(TAU * i / 48), 0.5 + 0.42 * math.cos(3 * TAU * i / 48) + 0.08 * (i % 2))) for i in range(48)]
    for i in range(48): bm.faces.new((ring[i], ring[(i + 1) % 48], mid))
    kit._obj(bm, CAP, angle=50, recalc=False)
FC, FD = 9.3, 168.0                                   # foot: 152 x 168, front edge 57 ahead of the glass
prism("+z", (0, FC, 1.2), rrect(152, FD, 7, 8), 6.0, ALU, 2.2, 3); prism("+z", (0, FC, 0), rrect(144, FD - 8, 4, 6), 1.25, PLUG, 0)
def at(x, y, z): p = TILT @ Vector((x, y, z)); return (p.x, p.y, p.z)
finish("monitor", arg("--out"), arg("--renders"), views=(("site", (0.0, -0.62, 0.78)), ("front", (0.0, -1, 0.03)), ("back", (-0.55, 0.75, 0.3)),
    ("behind", (0.0, 1, 0.02)), ("side", (-1, 0, 0.0)), ("ports", (-0.25, 1, 0.12), at(196, BY, PZ), 40), ("vent", (-0.35, 0.55, -0.75), at(-270, BY - 6, BOT), 48),
    ("hinge", (-0.8, 0.6, 0.15), (-40, 25, 175), 95), ("camera", (0.1, -1, 0.1), at(0, FY, TOPZ), 22)), cull=False, images=True, groups={
    "monitor": ([o for o in PARTS if o not in BLOCKY + DIVIDER], (0, 0, 0), None), "blocky": (BLOCKY, (0, 0, 0), "monitor"),
    "divider": (DIVIDER, (0, 0, 0), "monitor")})
