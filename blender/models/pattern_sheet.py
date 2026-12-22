"""Kraft pattern paper the Tinker pieces sit on (KEV-553): a printed bag pattern, 1120 x 940 mm, top at z = 2. Units mm.
The pattern is the pouch in bag.py: front panel with seam allowance, notches, grain line, pocket and base placement."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); MED, HAND = f"{F}/Barlow-Medium.ttf", f"{F}/PermanentMarker-Regular.ttf"
PAPER = mat("kraft", "b08a5e", rough=0.92); INK = mat("ink", "4a3521", rough=0.9); SEAM = mat("seam", "7d5c3c", rough=0.9); FAINT = mat("faint", "9c784f", rough=0.92); PENCIL = mat("pencil", "2f4f86", rough=0.9)
W, D, T = 1120.0, 940.0, 2.0
prism("+z", (0, 0, 0), rrect(W, D, 5, 4), T, PAPER, 0.5, 2)
def strips(lines, m, w, z):
    bm = bmesh.new()
    for a, b in lines:
        a, b = Vector((*a, 0)), Vector((*b, 0)); d = (b - a).normalized(); n = Vector((-d.y, d.x, 0)) * w / 2; bm.faces.new([bm.verts.new(q + Vector((0, 0, T + z))) for q in (a - n, b - n, b + n, a + n)])
    return _obj(bm, m, recalc=False)
def dash(pts, on, off):
    out = []
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); L = (b - a).length; n = max(1, round(L / (on + off)))
        for i in range(n): out.append((a.lerp(b, i / n), a.lerp(b, i / n + on / (on + off) / n)))
    return out
def solid(pts): return list(zip(pts, pts[1:]))
strips([((x, -440), (x, 440)) for x in range(-540, 541, 60)] + [((-540, y), (540, y)) for y in range(-420, 421, 60)], FAINT, 0.7, 0.35)      # drafting grid
def panel(g, r=46):                                            # the pouch front: square foot, rounded shoulders
    x, y0, y1 = 505 - g, -418 + g, 418 - g; r = r - g * 0.4
    return [(x, y0), (x, y1 - r)] + [(x - r + r * math.cos(a), y1 - r + r * math.sin(a)) for a in (math.pi / 2 * i / 10 for i in range(1, 11))] + [(-x + r + r * math.cos(a), y1 - r + r * math.sin(a)) for a in (math.pi / 2 * (1 + i / 10) for i in range(11))] + [(-x, y0), (x, y0)]
strips(solid(panel(0)), INK, 3.0, 0.7); strips(dash(panel(24), 13, 8), SEAM, 2.0, 0.7)
for x in (-250, 0, 250): strips([((x, -418), (x, -396)), ((x, 418), (x, 396))], INK, 3.0, 1.05)
for y in (-130, 170): strips([((-505, y), (-483, y)), ((505, y), (483, y))], INK, 3.0, 1.05)
strips([((455, -170), (455, 90))], INK, 2.2, 0.7)              # grain line
for s, y in ((1, 90), (-1, -170)): prism("+z", (0, 0, T + 0.05), [(455, y + s * 14), (448, y - s * 4), (462, y - s * 4)], 0.65, INK, 0)
strips(dash([(-400, 56), (400, 56)], 26, 12), SEAM, 1.8, 0.7)
def say(s, size, x, y, m=INK, turn=0.0, font=MED, align="CENTER"): label(s, size, m, "+z", (x, y, T + 0.75), turn, font=font, align=align)
say("FRONT PANEL", 30, 0, 24); say("CUT 1 SHELL + 1 LINING", 17, 0, -4); say("10 mm SEAM ALLOWANCE", 13, 0, -26, SEAM); say("GRAIN", 14, 440, -40, INK, -math.pi / 2); say("POCKET PLACEMENT", 12, -330, 68, SEAM); say("1 / 6", 15, -462, 380)
say("add 5 mm here", 22, 292, 24, PENCIL, -0.06, HAND)
finish("pattern-sheet", arg("--out"), arg("--renders"))
