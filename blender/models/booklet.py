"""Open documentation booklet (KEV-553): stapled A5, blue cover, pages rising from the fold. Units mm.
Spine along y at x = 0, left page { } and a code sample, right page the quick start. Lying flat, z up."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _obj
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts"); BOLD, MED, MONO = f"{F}/Barlow-Bold.ttf", f"{F}/Barlow-Medium.ttf", f"{F}/ShareTechMono-Regular.ttf"
COVER = mat("satin2", "1f5fd0", rough=0.5); PAPER = mat("paper", "dcdad2", rough=0.92); EDGE = mat("pages", "bdb9ad", rough=0.95); INK = mat("ink", "24262a", rough=0.8); GREY = mat("grey", "777c84", rough=0.9); BLUE = mat("blue", "1f5fd0", rough=0.8); CODE = mat("codebg", "1b2130", rough=0.85)
GREEN = mat("codegreen", "62c98b", rough=0.8); WHITE = mat("codewhite", "d5d9e2", rough=0.8); CORAL = mat("coral", "e0674f", rough=0.8); STEEL = mat("steel", "b9bcc0", metal=1.0, rough=0.3)
W, D = 148.0, 210.0
def rise(x, k=1.0):
    """Height of the page above the table: dips into the fold, swells, then falls to the open edge."""
    t = min(1, abs(x) / W); return 1.2 + k * (9.2 * (1 - math.exp(-t * 9)) * (1 - t) ** 0.85 + 2.6 * (1 - math.exp(-t * 9)))
NX = [0, 0.8, 2, 4, 7, 11, 16, 23, 32, 44, 58, 74, 90, 106, 122, 136, W]
def slab(side, x_out, y_half, top, bot, m):
    xs = [min(x, x_out) for x in NX]; rows = []
    for x in xs: rows.append([(side * x, -y_half, bot(x)), (side * x, y_half, bot(x)), (side * x, y_half, top(x)), (side * x, -y_half, top(x))])
    return loft(rows, m, 30)
for s in (-1, 1):
    slab(s, W + 3, D / 2 + 2.5, lambda x: 1.2, lambda x: 0.0, COVER)
    for k in range(4): slab(s, W - 0.4 - k * 0.7, D / 2 - 0.1 * k, lambda x, k=k: rise(x, 0.42 + 0.16 * k), lambda x, k=k: 1.0 if k == 0 else rise(x, 0.26 + 0.16 * k) + 0.05, EDGE)
    slab(s, W - 3.0, D / 2 - 0.4, lambda x: rise(x) + 0.12, lambda x: rise(x, 0.92), PAPER)
def on(x): return rise(x) + 0.12
def drape(o, lift):
    """Lay a flat piece on the curved page."""
    for v in o.data.vertices: v.co.z = on(v.co.x) + lift + (0.06 if v.co.z > 0.5 else 0)
    return o
def say(s, size, x, y, m=INK, font=MED, align="LEFT"):
    for ch, cx in place(s, size, x, font, align): drape(label(ch, size, m, "+z", (cx, y, 0), font=font, align="LEFT"), 0.12)
import bpy
FONTS = {}
def place(s, size, x, font, align):
    """Word by word, so each word follows the bend of the page."""
    def width(t):
        c = bpy.data.curves.new("w", "FONT"); c.body = t; c.size = size; c.font = FONTS.setdefault(font, bpy.data.fonts.load(font)); o = bpy.data.objects.new("w", c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); w = o.dimensions.x; bpy.data.objects.remove(o); return w
    out, pre = [], ""
    total = width(s); x0 = x - (total if align == "RIGHT" else total / 2 if align == "CENTER" else 0)
    for w in s.split(" "):
        if w: out.append((w, x0 + (width(pre + "|") - width("|") if pre else 0)))
        pre += w + " "
    return out
def panel(x0, x1, y0, y1, m, lift):
    n = max(1, int(abs(x1 - x0) / 5)); bm = bmesh.new(); V = [[bm.verts.new((x0 + (x1 - x0) * i / n, y, on(x0 + (x1 - x0) * i / n) + lift)) for y in (y0, y1)] for i in range(n + 1)]
    for a, b in zip(V, V[1:]): bm.faces.new((a[0], b[0], b[1], a[1]))
    return _obj(bm, m, angle=60, recalc=False)
# ---- left page
say("{ }", 74, -76, 46, BLUE, BOLD, "CENTER"); say("Build something", 15, -76, 4, INK, BOLD, "CENTER")
panel(-128, -24, -76, -14, CODE, 0.16)
for i, (s, m, dx) in enumerate((("import { open }", WHITE, 0), ("const it = open()", WHITE, 0), ("it.show('bunny')", GREEN, 0), ("// that's it", GREY, 0))):
    for ch, cx in place(s, 9.5, -121 + dx, MONO, "LEFT"): drape(label(ch, 9.5, m, "+z", (cx, -26 - i * 13, 0), font=MONO, align="LEFT"), 0.32)
say("2", 8, -126, -94, GREY)
# ---- right page
say("Quick start", 19, 24, 78, INK, BOLD); panel(24, 126, 65.2, 66.4, BLUE, 0.16)
for i, (h, t) in enumerate((("Install it", "One line. Copy, paste, done."), ("Point it at a model", "Any format you already have."), ("Share the link", "Phone, headset, or browser."))):
    y = 47 - i * 36; say(str(i + 1), 20, 26, y - 4, CORAL, BOLD); say(h, 12, 44, y, INK, BOLD); say(t, 7.6, 44, y - 12, GREY)
panel(24, 126, -72.6, -72, GREY, 0.16); say("Stuck? Ask a human.", 8, 24, -82, GREY); say("3", 8, 126, -94, GREY, MED, "RIGHT")
for s, z, y, m, f in (("{ }", 60, 28, WHITE, BOLD), ("Docs", 20, -14, WHITE, BOLD), ("Read me first", 10, -34, WHITE, MED)): label(s, z, m, "-z", (-(W + 3) / 2, y, -0.08), math.pi, font=f)      # front cover, seen from below
for y in (-58, 58): tube([(0, y - 6, 1.9), (0, y - 5.6, 2.6), (0, y + 5.6, 2.6), (0, y + 6, 1.9)], 0.45, STEEL, 8, 12)      # staples in the fold
finish("booklet", arg("--out"), arg("--renders"), cull=True)
