"""Clipboard with a test checklist (KEV-553): hardboard, sprung steel clip, two sheets of paper. Letter size, lying flat, clip at the back.
x across, top edge at +Y, z up. Units mm."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED, HAND = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf", f"{F}/PermanentMarker-Regular.ttf"
BOARD = mat("kraft", "6b4226", rough=0.55); EDGE = mat("edge", "4a2c18", rough=0.8); PAPER = mat("paper", "d9d7cf", rough=0.92); INK = mat("ink", "24262a", rough=0.8); GREY = mat("grey", "8c9096", rough=0.9); TICK = mat("tick", "1c8f46", rough=0.7); PEN = mat("pen", "264a9c", rough=0.7)
STEEL = mat("steel", "c6c9cd", metal=1.0, rough=0.24); DARK = mat("well", "0b0b0c", rough=0.8); RUB = mat("rubber", "1c1c1e", rough=0.8)
W, D, T = 229.0, 318.0, 3.2
b = prism("+z", (0, 0, 0), rrect(W, D, 9, 8), T, BOARD, 0.6, 2); cut(b, disc("+z", (0, D / 2 - 7, -2), 3.4, 9, EDGE, 0, 28))
for x in (-1, 1):
    for y in (-1, 1): disc("-z", (x * 100, y * 144, 0.02), 4, 0.6, RUB, 0.2, 20)
def sheet(w, d, cx, cy, turn, z, curl):
    """A sheet of paper with a slight lift at its near corners."""
    n, m = 18, 24; c, s = math.cos(turn), math.sin(turn); bm = bmesh.new(); V = []
    for i in range(n + 1):
        row = []
        for j in range(m + 1):
            u, v = -w / 2 + w * i / n, -d / 2 + d * j / m; near = max(0, (-v - d * 0.28) / (d * 0.22)); lift = curl * near ** 2 * (0.35 + 0.65 * max(0, u / (w / 2)) ** 2); row.append(bm.verts.new((cx + u * c - v * s, cy + u * s + v * c, z + lift)))
        V.append(row)
    for i in range(n):
        for j in range(m): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    for v in bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary])["geom"]:
        if isinstance(v, bmesh.types.BMVert): v.co.z -= 0.45
    bm.normal_update(); return _obj(bm, PAPER, angle=50, recalc=False)
PW, PD, PY = 212.0, 276.0, -8.0
sheet(PW, PD, 1.2, PY + 0.5, 0.012, T + 0.55, 0); sheet(PW, PD, -0.6, PY, -0.004, T + 1.15, 0)
Z = T + 1.3; top = PY + PD / 2
def say(s, size, x, y, m=INK, font=MED, align="LEFT", turn=0.0): label(s, size, m, "+z", (x, y, Z), turn, font=font, align=align)
def bar(x0, x1, y, h, m, z=0.12): box(x0, x1, y - h / 2, y + h / 2, Z - 0.1, Z + z, m, 0)
say("TEST PLAN", 17, -92, top - 47, INK, BOLD); say("Release 2.4", 10, 92, top - 45, GREY, MED, "RIGHT"); bar(-92, 92, top - 56, 1.1, INK)
rows = [("Loads in under 2 s", 1), ("Works on Android", 1), ("Survives bad wifi", 1), ("Undo undoes it", 1), ("Dog walks on keyboard", 0)]
for i, (s, done) in enumerate(rows):
    y = top - 82 - i * 33
    for a in ((-92, -78, y + 7, 0.9), (-92, -78, y - 7, 0.9)): bar(*a, INK)
    for x in (-92, -78): box(x - 0.45, x + 0.45, y - 7.4, y + 7.4, Z - 0.1, Z + 0.12, INK, 0)
    say(s, 13, -68, y - 0.2); bar(-68, 92, y - 14, 0.5, GREY)
    if done:                                                   # marker tick, a little different each time
        r = random.Random(i + 4); j = lambda: r.uniform(-1.2, 1.2); p = [Vector((-91 + j(), y + 1 + j(), 0)), Vector((-85.5 + j() * 0.5, y - 5.5 + j() * 0.5, 0)), Vector((-73 + j(), y + 12 + j(), 0))]; w = 1.5; bm = bmesh.new()
        d1, d2 = (p[1] - p[0]).normalized(), (p[2] - p[1]).normalized(); n1, n2 = Vector((-d1.y, d1.x, 0)), Vector((-d2.y, d2.x, 0)); mi = (n1 + n2).normalized() * w * 1.25; Q = [p[0] + n1 * w * 0.7, p[1] + mi, p[2] + n2 * w * 0.45, p[2] - n2 * w * 0.45, p[1] - mi, p[0] - n1 * w * 0.7]; V = [bm.verts.new((q.x, q.y, Z + 0.3)) for q in Q]; bm.faces.new((V[0], V[5], V[4], V[1])); bm.faces.new((V[1], V[4], V[3], V[2])); _obj(bm, TICK, recalc=False)
say("ask Zoë", 13, 50, top - 82 - 4 * 33 + 2, PEN, HAND, "LEFT", 0.07)
# ---- clip: base plate, sprung jaw with rolled ends, wire lever
CY = D / 2 - 22
prism("+z", (0, CY + 5, T), rrect(118, 26, 3, 5), 1.4, STEEL, 0.4)
sec = [(-23, 2.2), (-21, 1.3), (-18, 2.4), (-13, 6.2), (-6, 9.6), (2, 10.6), (9, 9.2), (13, 5.6), (14, 1.8)]
def shell(x): e = max(0, (abs(x) - 46) / 10); k = 1 - 0.25 * e * e; return [(x, CY + y, T + 0.6 + z * k) for y, z in sec] + [(x, CY + y * 0.96, T + 0.6 + max(0.4, z * k - 1.1)) for y, z in sec[::-1]]
loft([shell(-56 + 112 * i / 28) for i in range(29)], STEEL, 40)
for s in (-1, 1): lathe("+z", (s * 34, CY + 2, T + 10.6), [(4.4, 0), (4.4, 0.8), (3.4, 1.8), (0, 2.1)], STEEL, 28)
for s in (-1, 1): tube([(s * 40, CY + 8, T + 6), (s * 42, CY + 24, T + 11), (s * 30, CY + 29, T + 13), (0, CY + 29, T + 13)], 1.7, STEEL, 12, 24)
finish("clipboard", arg("--out"), arg("--renders"), cull=True)
