"""PCIe data centre graphics card (KEV-562), after the NVIDIA H200 NVL: two slots wide, 267 x 111 mm, no fans (the server's own fans
blow through it). Lies on its black side, gold face up: ribbed edge to the front, bracket at the right. Modelled standing on the edge that
goes in the slot (bracket at -x, gold face to -Y), and laid down at the end.
Units mm; no logos or maker names. Proportions and details from NVIDIA's, PNY's, and Lenovo Press's product photos."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
GOLD = mat("champagne", "cdb899", metal=0.7, rough=0.34); LIP = mat("champagnelip", "a58d6c", metal=1.0, rough=0.3)
SLATE = mat("slate", "17191c", metal=0.35, rough=0.46); SEAM = mat("seam", "060607", rough=0.8); INSIDE = mat("well", "08080a", rough=0.85)
FIN = mat("fin", "3b3d40", metal=0.9, rough=0.4); STEEL = mat("steel", "b4b6b8", metal=1.0, rough=0.3); SCREW = mat("screw", "1c1d20", metal=0.9, rough=0.32)
PCB = dull(mat("pcbblack", "0c0f0d", rough=0.45), 0.25); CONTACT = mat("contact", "d0a44c", metal=1.0, rough=0.28); PLUG = dull(mat("plug", "0d0d0e", rough=0.55), 0.2)

X0, X1 = -132.0, 134.0; F, M, BK = -20.0, 4.5, 18.0               # front of the gold cover, where the black side starts, its back
Z0, Z1 = 9.0, 111.0                                              # under and over the cover

def quads(m, rects, angle=30):
    bm = bmesh.new()
    for r in rects: bm.faces.new([bm.verts.new(p) for p in r])
    return _obj(bm, m, angle=angle, recalc=False)
def run_y(outline, y0, y1, m, bevel=0.0, angle=30):
    """An (x, z) outline pushed from y0 back to y1."""
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in outline]; b = [bm.verts.new((x, y1, z)) for x, z in outline]; n = len(a)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    return _obj(bm, m, bevel, 2, angle)

# ---- the gold cover: a sheet folded over the top and bottom, ribbed across both folds
N = 106; P = (X1 - X0) / N; D = 0.75
def edge(z, s):
    """The ribbed edge from left to right; s = which way is out. Four points a rib: rounded tops, narrow grooves."""
    out = []
    for i in range(N):
        x = X0 + i * P
        out += [(x + P * 0.10, z - s * D), (x + P * 0.24, z - s * D * 0.12), (x + P * 0.5, z), (x + P * 0.76, z - s * D * 0.12), (x + P * 0.90, z - s * D)]
    return out
T = 1.4
run_y([(X0, Z1 - D)] + edge(Z1, 1) + [(X1, Z1 - D), (X1, Z1 - 3), (X0, Z1 - 3)], F + T, M, GOLD, angle=50)      # over the top
low = [(x, z + (2.6 if 14 < x < 31 else 0)) for x, z in edge(Z0, -1)]                                            # and underneath, with its small step
run_y([(X0, Z0 + D + 2)] + [(X0, Z0 + D)] + low + [(X1, Z0 + D), (X1, Z0 + 5), (X0, Z0 + 5)], F + T, M, GOLD, angle=50)
run_y([(X0, Z1 - D)] + edge(Z1, 1) + [(X1, Z1 - D), (X1, Z0 + D)] + low[::-1] + [(X0, Z0 + D)], F, F + T, GOLD, angle=50)   # the broad face

# ---- the black side: circuit board, frame, and backplate
box(X0, X1, M, BK, Z0 + 1, Z1 - 0.6, SLATE, 0.7, 2)
quads(SEAM, [[(a, y0, Z1 - 0.56), (b, y0, Z1 - 0.56), (b, y1, Z1 - 0.56), (a, y1, Z1 - 0.56)] for a, b in ((-104, -62), (-52, -10), (0, 42)) for y0, y1 in ((8.0, 8.35), (14.6, 14.95))]
      + [[(a - 0.17, 8.0, Z1 - 0.56), (a + 0.17, 8.0, Z1 - 0.56), (a + 0.17, 14.95, Z1 - 0.56), (a - 0.17, 14.95, Z1 - 0.56)] for a in (-104, -62, -52, -10, 0, 42)])   # caps over the three bridge sockets
for x in (-122, -78, -20, 38, 82, 124):                           # backplate screws
    for z in (18, 102):
        disc("+y", (x, BK - 0.2, z), 2.7, 0.9, SCREW, 0.3, 20); prism("+y", (x, BK + 0.66, z), [(1.15 * math.cos(TAU * i / 6), 1.15 * math.sin(TAU * i / 6)) for i in range(6)], 0.08, SEAM, 0)
for x, z in ((-48, 40), (8, 40), (-48, 84), (8, 84)): disc("+y", (x, BK - 0.2, z), 3.4, 1.1, STEEL, 0.4, 20)     # the four round the processor

# ---- cooling fins, seen through the bracket and the open far end
box(X0 + 14, X1 - 9, F + T, M, Z0 + 4, Z1 - 3, INSIDE, 0)
for i in range(40):
    z = Z0 + 6 + i * (Z1 - Z0 - 11) / 39
    box(X1 - 9.2, X1 - 2.2, F + T, M, z - 0.22, z + 0.22, FIN, 0); box(X0 + 5, X0 + 14.2, F + T, M, z - 0.22, z + 0.22, FIN, 0)
box(X1 - 4, X1 + 0.6, 6.4, 16.2, 62, 86, PLUG, 0.5)               # power socket, at the far end
quads(SEAM, [[(X1 + 0.64, y - 1.05, z - 1.05), (X1 + 0.64, y + 1.05, z - 1.05), (X1 + 0.64, y + 1.05, z + 1.05), (X1 + 0.64, y - 1.05, z + 1.05)] for i in range(6) for y, z in ((9.0, 66.2 + 3 * i), (12.0, 66.2 + 3 * i))])

# ---- the bracket
W = 1.0; BX = X0 - W
zb, zt = 24.0, 101.0; y0, y1 = -15.5, 3.4                          # its window
for a in ((F, y0, Z0, 113.0), (y1, BK, Z0, 113.0), (y0, y1, Z0, zb), (y0, y1, zt, 113.0)): box(BX, X0, *a, STEEL, 0)
for i in range(17):                                               # grille
    z = zb + (i + 0.5) * (zt - zb) / 17
    box(BX + 0.1, X0 + 5.5, y0 - 0.5, y1 + 0.5, z - 0.38, z + 0.38, SCREW, 0)
for a in ((y0 - 0.9, y0, zb, zt), (y1, y1 + 0.9, zb, zt)): box(BX - 0.25, BX + 0.2, *a, LIP, 0.1, 1)
for y in (-17.2, 5.6):
    for z in (19.5, 105.5): disc("-x", (BX + 0.1, y, z), 2.5, 1.1, SCREW, 0.35, 20)
def plate_x(outline, x0, x1, m):
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in outline]; b = [bm.verts.new((x1, y, z)) for y, z in outline]; n = len(a)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return _obj(bm, m, 0.15, 1)
plate_x([(F + 1.2, Z0 + 0.3), (F + 1.2, -4), (F + 3.6, -6.5), (F + 3.6, -11), (F + 12.5, -11), (F + 12.5, -6.5), (F + 16, -2.5), (F + 22, -2.5), (F + 25.5, -6.5), (F + 25.5, -11), (F + 34.4, -11), (F + 34.4, -6.5), (BK - 1.2, -4), (BK - 1.2, Z0 + 0.3)], BX, X0, STEEL)   # two tongues
bm = bmesh.new()                                                  # the lip that screws to the case, bent outwards
o = [(X0, F), (X0, BK), (BX - 11, BK), (BX - 11, BK - 5), (BX - 6.8, BK - 6.2), (BX - 6.8, BK - 9.4), (BX - 11, BK - 10.6), (BX - 11, F + 15), (BX - 6.8, F + 13.8), (BX - 6.8, F + 10.6), (BX - 11, F + 9.4), (BX - 11, F)]
a = [bm.verts.new((x, y, 113)) for x, y in o]; b = [bm.verts.new((x, y, 114)) for x, y in o]
bm.faces.new(a); bm.faces.new(b[::-1])
for i in range(len(o)): bm.faces.new((a[i], a[(i + 1) % len(o)], b[(i + 1) % len(o)], b[i]))
_obj(bm, STEEL, 0.15, 1)

# ---- the edge that goes in the slot
PY0, PY1 = 7.6, 9.2; E0 = -112.0
def tongue(x0, x1, z0=0.0): run_y([(x0, Z0 + 3), (x0, z0 + 1), (x0 + 0.8, z0), (x1 - 0.8, z0), (x1, z0 + 1), (x1, Z0 + 3)], PY0, PY1, PCB)
tongue(E0, E0 + 11.6); tongue(E0 + 13.5, E0 + 85.0)
run_y([(E0 + 87, Z0 + 3), (E0 + 87, 3), (E0 + 89, 2), (E0 + 99, 2), (E0 + 99, 5.4), (E0 + 95, 5.4), (E0 + 95, Z0 + 3)], PY0, PY1, PCB)      # the hook that locks it in
c = [E0 + 0.95 + i for i in range(11)] + [E0 + 14.4 + i for i in range(71)]
quads(CONTACT, [[(x - 0.36, PY0 - 0.04, 0.9), (x + 0.36, PY0 - 0.04, 0.9), (x + 0.36, PY0 - 0.04, 5.4), (x - 0.36, PY0 - 0.04, 5.4)] for x in c] + [[(x + 0.36, PY1 + 0.04, 0.9), (x - 0.36, PY1 + 0.04, 0.9), (x - 0.36, PY1 + 0.04, 5.4), (x + 0.36, PY1 + 0.04, 5.4)] for x in c])

from mathutils import Matrix
LAY = Matrix(((-1, 0, 0, 0), (0, 0, -1, 51), (0, -1, 0, BK + 0.86), (0, 0, 0, 1)))
for p in PARTS: p.matrix_world = LAY @ p.matrix_world
bpy.context.view_layer.update()
for p in PARTS:
    bpy.ops.object.select_all(action="DESELECT"); p.select_set(True); bpy.context.view_layer.objects.active = p; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
finish("graphics-card", arg("--out"), arg("--renders"), cull=True, views=(("site", (0.4, -0.8, 0.4)), ("bracket", (0.8, -0.6, 0.35), (132, 0, 20), 75)))
