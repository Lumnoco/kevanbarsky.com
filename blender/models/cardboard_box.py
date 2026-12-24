"""Upside-down shipping box with Zoë hiding under it (KEV-573): a nod to the stealth games where a cardboard box is a disguise. Units mm.
520 long, 380 deep, 330 tall, open underneath. The long side faces -Y; the end with the hand hole, where she looks out, faces +X.
Everything printed on it is ours: no names, logos, or artwork from any game.
Moving parts: `carton`, on it `face` and on that `eyes`; `leg-0` to `leg-3` (front near, front far, back near, back far); and `bang`, the red "!"."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf"
L, D, H, T = 520.0, 380.0, 330.0, 6.0
X, Y = L / 2, D / 2
CARD = mat("kraft", "b98c5a", rough=0.9); CREASE = mat("crease", "8a6238", rough=0.95); INK = mat("ink", "33271c", rough=0.85); TAPE = mat("packtape", "a8763c", rough=0.28)
DARK = mat("dark", "0b0a09", rough=1.0)
FUR = mat("fur", "242327", rough=0.95); WHITE = mat("whitefur", "e9e5dd", rough=0.95); COPPER = mat("copperfur", "a4683a", rough=0.95)
IRIS = mat("iris", "8a4e1e", rough=0.12); PUPIL = mat("pupil", "070606", rough=0.08); GLINT = mat("glint", "ffffff", rough=0.3, glow=0.8)
RED = mat("bang", "d3281c", rough=0.45, glow=0.35)

def blob(c, r, m, seg=20, n=10):
    """A stretched ball: radii r = (x, y, z)."""
    o = lathe("+z", (0, 0, 0), [(math.sin(math.pi * i / n) if 0 < i < n else 0, -math.cos(math.pi * i / n)) for i in range(n + 1)], m, seg, angle=80)
    for v in o.data.vertices: v.co = Vector((c[0] + v.co.x * r[0], c[1] + v.co.y * r[1], c[2] + v.co.z * r[2]))
    return o
def take(n0): return PARTS[n0:]

# ---- the carton: thin walls, a hand hole in each end, a taped seam on top
HOLE, HZ = rrect(196, 66, 30, 8), 222.0
shell = box(-X, X, -Y, Y, 0, H, CARD, 3.0, 3)
cut(shell, box(-X + T, X - T, -Y + T, Y - T, -20, H - T, CARD, 0), prism("+x", (X - 30, 0, HZ), HOLE, 60, CARD, 0), prism("-x", (-X + 30, 0, HZ), HOLE, 60, CARD, 0))
for s, ax in ((1, "+x"), (-1, "-x")):                          # it is dark in there: a black hood behind each hole
    hood = box(min(s * (X - T - 1), s * (X - 92)), max(s * (X - T - 1), s * (X - 92)), -128, 128, HZ - 88, HZ + 74, DARK, 0)
    cut(hood, box(min(s * (X + 20), s * (X - 88)), max(s * (X + 20), s * (X - 88)), -124, 124, HZ - 84, HZ + 70, DARK, 0))
box(-X + 4, X - 4, -0.8, 0.8, H - 1, H + 0.25, CREASE, 0)      # where the two flaps meet
box(-X - 0.5, X + 0.5, -27, 27, H - 1, H + 0.7, TAPE, 0.3, 1)
for s in (-1, 1): box(min(s * (X - 1), s * (X + 0.7)), max(s * (X - 1), s * (X + 0.7)), -27, 27, H - 46, H + 0.6, TAPE, 0.3, 1)

def arrows(axis, c, k):                                        # two arrows over a line: this way up
    f = frame(axis, c)
    for u in (-0.27, 0.27): prism(axis, f(u * k, 0, 0), [(-0.07 * k, -0.34 * k), (0.07 * k, -0.34 * k), (0.07 * k, 0.1 * k), (0.2 * k, 0.1 * k), (0, 0.46 * k), (-0.2 * k, 0.1 * k), (-0.07 * k, 0.1 * k)], 0.35, INK, 0)
    prism(axis, c, [(-0.5 * k, -0.5 * k), (0.5 * k, -0.5 * k), (0.5 * k, -0.42 * k), (-0.5 * k, -0.42 * k)], 0.35, INK, 0)
for ax, s in (("-y", -1), ("+y", 1)):
    y = s * (Y + 0.4); a = -s                                  # a: which way the words run
    label("TOSSBOX", 118, INK, ax, (0, y, 196), font=BOLD, bold=0.8)
    label("CONTENTS: NOT A DOG", 35, INK, ax, (a * -212, y, 78), align="LEFT", font=BOLD)
    arrows(ax, (a * 184, y - s * 0.3, 80), 62)
for ax, s in (("+x", 1), ("-x", -1)): label("DO NOT LOOK", 40, INK, ax, (s * (X + 0.4), 0, 104), font=BOLD); label("INSIDE", 40, INK, ax, (s * (X + 0.4), 0, 62), font=BOLD)
carton = take(0); n0 = len(PARTS)

# ---- Zoë's face, just behind the hole: black fur, white blaze, copper brows, brown eyes
FX = X - 38
blob((FX, 0, HZ - 4), (26, 92, 52), FUR, 32, 16)
blob((FX + 5, 0, HZ - 4), (23.5, 13, 50), WHITE, 20, 14)
for s in (-1, 1):
    blob((FX + 12, s * 37, HZ + 22), (13, 13, 7), COPPER)
    blob((FX + 6, s * 62, HZ - 24), (15, 20, 17), COPPER)
face = take(n0); n0 = len(PARTS)
for s in (-1, 1):
    blob((FX + 16, s * 36, HZ), (13, 17, 16), IRIS, 24, 14)
    blob((FX + 22, s * 36, HZ), (9, 10, 10), PUPIL, 20, 12)
    blob((FX + 30, s * 36 - 5, HZ + 5), (2.2, 3.2, 3.2), GLINT, 12, 8)
eyes = take(n0); n0 = len(PARTS)

# ---- four legs, whole ones: at rest the box hides them
legs = {}
for i, (x, y) in enumerate(((150, -92), (150, 92), (-150, -92), (-150, 92))):
    def ring(z, rx, ry, dx=0): return [(x + dx + rx * math.cos(TAU * k / 18), y + ry * math.sin(TAU * k / 18), z) for k in range(18)]
    loft([ring(12, 21, 20), ring(30, 19, 18), ring(52, 18, 17), ring(66, 20, 19)], WHITE, 80)
    loft([ring(62, 20.5, 19.5), ring(90, 20, 19), ring(112, 23, 21)], COPPER, 80)
    loft([ring(108, 23.5, 21.5), ring(150, 28, 25), ring(200, 34, 30)], FUR, 80)
    blob((x + 8, y, 15), (30, 25, 15), WHITE, 24, 12)
    for u, k in ((-17, 0), (-6, 7), (6, 7), (17, 0)): blob((x + 29 + k, y + u, 10.5), (13, 6.6, 10.5), WHITE, 14, 10)
    legs[f"leg-{i}"] = (take(n0), (x, y, 190), None); n0 = len(PARTS)

# ---- the "!": round, so it looks the same from every side
BZ = H + 26
lathe("+z", (0, 0, BZ), [(0, 0), (9, 1.5), (15, 8), (16.5, 16), (15, 24), (9, 30.5), (0, 32)], RED, 32, 60)
lathe("+z", (0, 0, BZ + 40), [(0, 0), (8, 0.5), (10, 3), (18.5, 84), (17, 89), (12, 91), (0, 91.5)], RED, 32, 50)
bang = take(n0)
finish("cardboard-box", arg("--out"), arg("--renders"), views=(("site", (0.65, -0.75, 0.1)), ("end", (1, -0.2, 0.25)), ("top", (0.5, -0.6, 0.8))), cull=True,
       groups={"carton": (carton, (0, 0, 0), None), "face": (face, (FX, 0, HZ), "carton"), "eyes": (eyes, (FX + 16, 0, HZ), "face"), **legs, "bang": (bang, (0, 0, BZ), None)})
