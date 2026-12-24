"""Self-healing cutting mat the Film pieces sit on (KEV-553). Lies flat, 1120 x 940 mm, top at z = 3.6. Units mm.
Generic: a centimetre ruler on all four sides, a 20 mm grid with heavier lines every 100 mm, and angle guides."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts/Barlow-Medium.ttf")
W, D, T = 1120.0, 940.0, 3.6
MATTE = mat("matte", "1b5d4a", rough=0.82);
FINE = mat("fine", "2f7560", rough=0.8); LINE = mat("line", "57a68b", rough=0.8); PRINT = mat("print", "cfe6dc", rough=0.75); SCAR = mat("scar", "2b6d59", rough=0.95)
prism("+z", (0, 0, 0), rrect(W, D, 14, 8), T, MATTE, 0.8, 3)
GX, GY, STEP = 500, 400, 20                                    # half size of the ruled area
Z = T
def strips(rects, m, z):
    """Many flat strips as one part; each is (x0, y0, x1, y1, half width)."""
    bm = bmesh.new()
    for x0, y0, x1, y1, w in rects:
        a, b = Vector((x0, y0, 0)), Vector((x1, y1, 0)); d = (b - a).normalized(); n = Vector((-d.y, d.x, 0)) * w
        bm.faces.new([bm.verts.new(q + Vector((0, 0, z))) for q in (a - n, b - n, b + n, a + n)])
    return _obj(bm, m, recalc=False)
fine, line, tick = [], [], []
for x in range(-GX, GX + 1, STEP): (line if x % 100 == 0 else fine).append((x, -GY, x, GY, 0.95 if x % 100 == 0 else 0.45))
for y in range(-GY, GY + 1, STEP): (line if y % 100 == 0 else fine).append((-GX, y, GX, y, 0.95 if y % 100 == 0 else 0.45))
for a in (30, 45, 60):                                         # angle guides from the lower left corner of the grid
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); L = min(2 * GX / c, 2 * GY / s); line.append((-GX, -GY, -GX + L * c, -GY + L * s, 0.6))
strips(fine, FINE, Z + 0.35); strips(line, LINE, Z + 0.7)
for x in range(-GX, GX + 1, 10):
    n = 15 if x % 100 == 0 else 10 if x % 50 == 0 else 6
    for s in (-1, 1): tick.append((x, s * (GY + 5), x, s * (GY + 5 + n), 0.8 if n > 6 else 0.5))
for y in range(-GY, GY + 1, 10):
    n = 15 if y % 100 == 0 else 10 if y % 50 == 0 else 6
    for s in (-1, 1): tick.append((s * (GX + 5), y, s * (GX + 5 + n), y, 0.8 if n > 6 else 0.5))
strips(tick, PRINT, Z + 0.7)
def num(s, x, y): label(s, 17, PRINT, "+z", (x, y, Z + 0.7), font=FONT)
for i in range(11):
    for s in (-1, 1): num(str(i * 10), -GX + i * 100, s * (GY + 34))
for i in range(1, 9):
    for s in (-1, 1): num(str(i * 10), s * (GX + 34), -GY + i * 100)
for a, r in ((30, 150), (45, 150), (60, 150)): label(f"{a}\u00b0", 13, PRINT, "+z", (-GX + r * math.cos(math.radians(a)) + 9, -GY + r * math.sin(math.radians(a)) - 9, Z + 0.75), font=FONT)
rnd = random.Random(8); cuts = []                              # knife marks: most follow the grid, a few wander
for i in range(46):
    L = rnd.uniform(25, 150); a = rnd.choice((0, 0, 90, 90, rnd.uniform(0, 180))) + rnd.uniform(-1.2, 1.2); x, y = rnd.uniform(-370, 370), rnd.uniform(-370, 280)
    cuts.append((x, y, x + L * math.cos(math.radians(a)), y + L * math.sin(math.radians(a)), rnd.uniform(0.2, 0.42)))
strips(cuts, SCAR, Z + 1.05)
finish("cutting-mat", arg("--out"), arg("--renders"))
