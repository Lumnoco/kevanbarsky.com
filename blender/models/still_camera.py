"""Medium-format SLR after the Mamiya 645 Pro/Super with AE prism finder. No brand marks.

  blender -b -P blender/models/still_camera.py -- --out OUT.glb [--renders DIR]
Dimensions (mm) measured off side/front/top photos, scaled by the lens's 70 mm diameter.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

BODY = mat("body", "26272a", rough=0.42)
PRISM = mat("prism", "2e2f33", rough=0.34)
RUBBER = mat("rubber", "17181a", rough=0.62)
CHROME = mat("chrome", "d5d7da", metal=1, rough=0.2)
GLASS = mat("glass", "0a0713", rough=0.04, coat=1.0)
COATING = mat("coating", "4a2a78", metal=0.85, rough=0.08, coat=1.0)
WHITE = mat("white", "e9e9e6", rough=0.6)
ORANGE = mat("orange", "e8a33a", rough=0.6)
BLUE = mat("blue", "33508f", rough=0.42)

# ---- body and film back
box(-48.5, 48.5, -62, 5.2, 0, 88, BODY, 3, 3)
box(-48.5, 48.5, 6.2, 62, 0.5, 88, BODY, 4, 3)
box(-46.5, 46.5, 4, 8, 2, 86, RUBBER, 0)                      # the seam between them
box(-46, 46, 60, 65, 6, 80, PRISM, 1.6)                       # film back door
prism("-y", (0, -61.5, 44), [(-42, -42), (42, -42), (46, -30), (46, 34), (36, 42), (-36, 42), (-46, 34), (-46, -30)], 3, BODY, 1)
# right shoulder: carries the shutter dial and the winding crank
box(-58, -46, -48, 2, 16, 87.5, BODY, 2.5, 3)

# ---- prism finder
box(-37, 41, -65.5, -51, 88, 106, PRISM, 2, 3)                # front plate (the name goes here on the real one)
box(-33, 37, -66.1, -64, 92, 102.5, BODY, 0.4)
box(-36, 40, -52, 6, 88, 106, PRISM, 1.2)
hull([(-36, -52, 105), (40, -52, 105), (-36, 6, 105), (40, 6, 105), (-26, 2, 131), (30, 2, 131), (-28, 6, 131), (32, 6, 131)], PRISM, 1.5, 3)
box(-29, 33, 4, 63, 91.5, 131, PRISM, 3, 3)
box(-25, 29, 60, 75, 91, 120, RUBBER, 4, 3)                   # eyecup
box(-25.5, 29.5, 20, 58, 130, 133.5, PRISM, 1.2)
for x, y, r in ((16, 43, 10.8), (-9.5, 42, 10)):
    knurl("+z", (x, y, 133), r, 0.7, 40, 0, 4.2, RUBBER)
    disc("+z", (x, y, 133), r - 1.6, 4.8, BODY)
box(15.2, 16.8, 34.5, 39.5, 137.7, 138, WHITE, 0)
disc("+z", (-9.5, 42, 137), 4.2, 2.2, RUBBER)
for x, a in ((40, "+x"), (-36, "-x")):                        # finder release catches
    for i in range(4): box(*sorted((x, x + (1.6 if a == "+x" else -1.6))), -5 + i * 2, -4 + i * 2, 91.5, 99, RUBBER, 0.3, 1)

# ---- shutter speed dial and film speed dial
knurl("+z", (-47, -20, 88), 12, 0.8, 44, 0, 7, RUBBER)
disc("+z", (-47, -20, 88), 10.3, 7.6, BODY)
for i, s in enumerate(["1000", "500", "250", "125", "60", "30", "15", "8", "4", "2", "1", "B"]):
    a = TAU * i / 12
    ca, sa = math.cos(a), math.sin(a)
    text(s, 2.5, ORANGE if s in ("60", "B") else WHITE, lambda u, v: (-47 - (8 + v) * sa - u * ca, -20 - (8 + v) * ca + u * sa, 95.75), (0, 0, 1), res=1)
knurl("+z", (-30, 40, 87.5), 11, 0.7, 40, 0, 2.8, RUBBER)
box(-53, -48, -44, -39, 87, 89, CHROME, 0.6)

# ---- winding crank, folded, on the right side
lathe("-x", (-57.5, -22, 44), [(15, 0), (15, 3), (14, 4), (0, 4)], PRISM, 48)
knurl("-x", (-61, -22, 44), 12.5, 0.7, 40, 0, 4, RUBBER)
disc("-x", (-61, -22, 44), 10.5, 4.6, BODY)
prism("-x", (-65.5, -22, 33), rrect(9, 32, 4.4), 2.6, PRISM, 0.7)
disc("-x", (-68, -22, 44), 2.4, 1, CHROME)
lathe("-x", (-68, -22, 22), [(2.4, 0), (2.4, 1), (4.2, 2), (4.6, 9), (3.6, 10.5), (0, 10.5)], RUBBER, 28)

# ---- film back, right side: thumb recess frame and advance knob
prism("-x", (-48.3, 27, 62), rrect(31, 20, 8), 1, PRISM, 0.5)
prism("-x", (-49.1, 27, 62), rrect(27, 16, 6.5), 0.5, RUBBER, 0.2)
knurl("-x", (-48, 26, 25), 15, 0.7, 52, 0, 4.5, RUBBER)
disc("-x", (-48, 26, 25), 13, 5, PRISM)

# ---- left side: flash shoe, sockets, mirror lock-up, battery cover, latches
box(47, 52, -43, -19.5, 56.5, 83, PRISM, 0.8)
for z in (59.5, 77): box(51.5, 53.6, -41.5, -20.5, z, z + 3.6, CHROME, 0.4)
disc("+x", (51.8, -30.5, 70), 2.4, 0.8, CHROME)
lathe("+x", (48, -50, 47), [(4.2, 0), (4.2, 1.6), (3.4, 2), (2.8, 2), (2.8, 0.6), (0, 0.6)], CHROME, 32)
disc("+x", (48, -28.6, 45), 4.6, 2, PRISM)
prism("+x", (50, -28.6, 45), rrect(15, 3, 1.4), 1.6, RUBBER, 0.4)
lathe("+x", (48, -5.4, 45), [(3.4, 0), (3.4, 2.5), (5, 3), (5, 5.4), (4.2, 6), (0, 6)], CHROME, 32)
prism("+x", (48.2, -50, 34), rrect(10, 6, 2.9), 1.2, RUBBER, 0.3)
prism("+x", (48.2, -27, 14.5), rrect(54, 20, 9.8), 1.5, PRISM, 0.7)
prism("+x", (49.4, -33, 14.5), rrect(12, 14, 1.5), 1, RUBBER, 0.3)
box(47.5, 50.6, 6, 9, 13, 76, BLUE, 0.6)
prism("+x", (48.2, 29, 62), rrect(31, 20, 7), 1, PRISM, 0.5)
prism("+x", (49, 29, 62), rrect(27, 16, 5.5), 0.5, RUBBER, 0.2)
for y in (20, 46):
    for i in range(3): box(48, 50.4, y - 4, y + 4, 78 + i * 2.6, 79.8 + i * 2.6, RUBBER, 0.3, 1)

# ---- front controls
lathe("-y", (-32, -64, 13), [(7, 0), (7, 2), (6, 3), (5, 3), (4.8, 1.6), (4.2, 3.4), (0, 3.9)], PRISM, 36)
disc("-y", (39, -64, 12), 4.4, 2.2, RUBBER)
disc("-y", (-37, -64, 25), 1.6, 0.7, mat("led", "7a1512", rough=0.2, coat=1))

# ---- 80 mm lens. w runs from the body face (y = -62) toward the front.
L = (4, -62, 47.4)
knurl("-y", L, 40, 0.8, 90, 1.5, 5, BODY)
lathe("-y", L, [(38, 4), (37, 7), (33.5, 7.5), (33.5, 13)], BODY, 72)
knurl("-y", L, 35.2, 1.1, 60, 7, 13, RUBBER)
lathe("-y", L, [(34, 13), (32.6, 13.4), (32.6, 18.4), (33.5, 18.8), (33.5, 25.5)], BODY, 72)
knurl("-y", L, 35, 1.2, 72, 25, 37, RUBBER)
lathe("-y", L, [(33.6, 37), (35, 37.3), (35, 41.4), (34.4, 42), (32.2, 42), (31.8, 40.5), (30.6, 40.5)], BODY, 72)
lathe("-y", L, [(30.7, 40.5), (30.6, 37.6), (22.5, 36.6)], PRISM, 72)
lathe("-y", L, [(22.6, 36.6), (22, 35), (20.6, 35), (20.2, 32.5), (19, 32.5), (18.6, 31)], BODY, 64)
lathe("-y", L, [(18.8, 30.6), (16, 32.6), (11, 34.6), (5.5, 35.6), (0, 35.9)], GLASS, 56, angle=60)
lathe("-y", L, [(10.5, 34.86), (8, 35.35), (4, 35.85), (0, 36)], COATING, 40, angle=60)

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

def round_text(s, r, a0, size, m):
    # wrap a straight string round the front ring, reading clockwise from angle a0 (0 = top)
    text(s, size, m, lambda u, v: (L[0] + (r + v) * math.sin(a0 + u / r), L[1] - (37.6 - (30.6 - r - v) * 0.12) - 0.1, L[2] + (r + v) * math.cos(a0 + u / r)), (0, -1, 0), res=3)
round_text("80 mm   1:2.8", 26.6, 0.0, 3.4, WHITE)
round_text("LENS  MADE  IN  JAPAN", 26.6, math.pi, 3.0, WHITE)

finish("still-camera", arg("--out"), arg("--renders"))
