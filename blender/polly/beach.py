"""Polly level 3, brushing: a Puget Sound beach as one long set, rendered as pixel layers (KEV-431).

blender -b -P beach.py -- OUTDIR [samples]
Six stretches of 9.6 m (640 px), left to right: the path down the bluff, the driftwood logs, the tide
line, open sand with a fire ring, more driftwood, and the open sand where Zoë waits for the finale.
The sky is drawn in code (overcast turning to sunset as she goes), so no layer has one.
Writes OUTDIR/raw_<layer>.png:
  room     3840×180  bluff, logs, rocks and the sand; scrolls 1:1 (transparent above)
  outside  960×180   the Sound, islands and the Olympics; tiles, scrolls at 0.15
  fore     4720×180  dune grass and stones in front of Polly; scrolls at 1.25
"""
import bpy, math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import box, sphere, cyl, mat, checker, PX

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]
SAMPLES = int(args[1]) if len(args) > 1 else 64
os.makedirs(OUT, exist_ok=True)
random.seed(23)
SEC = 640 * PX
ROOM_PX, OUT_PX, FORE_PX = 3840, 960, 4720
LEN = ROOM_PX * PX
WATER_Y = 2.4                          # where the sand meets the Sound (row ~122)

kit.reset(['outside', 'room', 'floor', 'fore'])
drift = [mat('drift' + c, c, .8) for c in ('#b8a890', '#a89880', '#c4b49a')]
rock = [mat('rock' + c, c, .7) for c in ('#6f6a64', '#5f5a55', '#7f7a70')]
grass = [mat('grass' + c, c, .9) for c in ('#8a8a4f', '#6f7a45', '#a09a5f')]

# ---------------- far: the Sound, islands, the Olympics (one 14.4 m tile, no sky) ----------------
# Orthographic: row r sits at Z ≈ (150 - r) / 66.7 m. The water runs from the beach up to the
# horizon on row ~58; the code paints the sky above and the waves at the shore.
OW = OUT_PX * PX
def tiled(fn, x, *a):
    for k in (-1, 0, 1): fn(x + k * OW, *a)
box('outside', 'water', -2, OW + 2, .5, .55, -1, 1.38, mat('sound', '#6a8c95', .25))
def mountain(x, h, w):
    m = mat('olympics', '#8d9aa6', .9)
    # flat in depth: with the camera tilted, any depth would show up as height
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=w, radius2=0, depth=h, location=(x, .9, 1.38 + h / 2 - .02))
    o = bpy.context.active_object; o.rotation_euler.z = math.pi / 4; o.scale.y = .03; kit._place(o, 'outside', m)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=w * .3, radius2=0, depth=h * .3, location=(x, .85, 1.38 + h * .85 - .02))
    o = bpy.context.active_object; o.rotation_euler.z = math.pi / 4; o.scale.y = .03; kit._place(o, 'outside', mat('snow', '#dfe3e6', .9))
for i in range(11):                                   # the Olympics: low and hazy on the horizon
    tiled(mountain, i * OW / 11 + .4, .2 + (i * 3 % 4) * .07, .45 + (i % 3) * .15)
def island(x, w):
    o = sphere('outside', 'island', (x, .7, 1.38), w, mat('island', '#465b56', .95), sub=3, squash=.06)
    o.scale.y = .02                                   # flat in depth, a low dark line on the horizon
tiled(island, 2.5, 2.6); tiled(island, 9.8, 1.8)

# ---------------- sand (the playfield) ----------------
sand = checker('sand', '#c9b48c', '#c2ad86', .7, .95)
box('floor', 'sand', -1, LEN + 1, -2.7, WATER_Y - .5, -.02, 0, sand)
box('floor', 'wetsand', -1, LEN + 1, WATER_Y - .5, WATER_Y + .2, -.025, -.005, mat('wetsand', '#9a8a6c', .15))
for i in range(260):                                         # pebbles and shells
    x = random.uniform(-1, LEN + 1); y = random.uniform(-2.6, WATER_Y - .2)
    sphere('floor', 'pebble', (x, y, 0), random.uniform(.02, .05), random.choice(rock + [mat('shell', '#e8dfcf', .6)]), sub=1, squash=.5)

def log(x, y, L, r, z=None, ang=0.0):
    cyl('room', 'log', (x + L / 2, y, (z if z is not None else r)), r, L, random.choice(drift), verts=10, rot=(0, math.pi / 2, ang))
def grass_clump(col, x, y, n=7, h=.45):
    for k in range(n):
        a = (k - n / 2) * .12
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + k * .03, y, h / 2))
        o = bpy.context.active_object; o.scale = (.02, .02, h * random.uniform(.7, 1.1)); o.rotation_euler.y = a
        bpy.ops.object.transform_apply(scale=True); kit._place(o, col, random.choice(grass))
def boulder(x, y, r):
    sphere('room', 'boulder', (x, y, r * .5), r, random.choice(rock), sub=2, squash=.7)

# ======== 0. the path down the bluff (0 – 9.6) ========
bluff = mat('bluff', '#7a6a50', .9)
# the bluff: a grassy mound the path comes down from
sphere('room', 'bluff', (-1.0, 2.2, -1.6), 4.2, mat('bluffgrass', '#5f7a45', .9), sub=4, squash=.85)
sphere('room', 'bluff_face', (-.6, 1.6, -1.9), 4.0, bluff, sub=4, squash=.8)
for k in range(8):                                           # wooden stairs down
    box('room', 'stair', 2.0 + k * .45, 2.5 + k * .45, .3, .9, 0, max(.1, 1.7 - k * .22), mat('stairw', '#6a5040', .7))
for k in range(9):
    cyl('room', 'rope_post', (1.6 + k * .7, .25, .5), .04, 1.0, mat('post', '#5a4636', .8), verts=6)
box('room', 'rope', 1.6, 7.2, .23, .27, .85, .88, mat('rope', '#c9b48c', .9))
cyl('room', 'madrona', (.6, 1.8, 2.6), .1, 2.2, mat('madrona', '#8a3b2a', .7), verts=8)     # a madrona on the bluff
for k in range(5):
    sphere('room', 'madrona_leaf', (.2 + k * .25, 1.8, 3.6 + (k % 2) * .25), .4, mat('madleaf', '#3f5a3a', .9), squash=.8)
for x in (3.6, 5.0, 6.4, 8.2):
    grass_clump('room', x, 1.4)
box('room', 'beach_sign', 8.6, 9.2, .6, .64, .9, 1.3, mat('signboard', '#2f4a3a', .6))
cyl('room', 'sign_post', (8.9, .62, .45), .03, .9, mat('post', '#5a4636', .8), verts=6)

# ======== 1. the driftwood logs (9.6 – 19.2) ========
D = SEC
for k in range(7):
    log(D + k * 1.3 - .3, 1.2 + (k % 3) * .3, random.uniform(2.0, 3.2), random.uniform(.18, .3), ang=random.uniform(-.15, .15))
for k in range(4):
    log(D + .8 + k * 2.2, 1.0, random.uniform(1.6, 2.4), .16, z=.48, ang=random.uniform(-.2, .2))
for k in range(5):
    cyl('room', 'stick', (D + random.uniform(0, SEC), random.uniform(.5, 1.6), .03), .03, random.uniform(.4, .9), random.choice(drift), verts=6,
        rot=(0, math.pi / 2, random.uniform(0, math.pi)))
for x in (D + 2.5, D + 7.0):
    grass_clump('room', x, 1.9, 6, .35)

# ======== 2. the tide line (19.2 – 28.8) ========
T = 2 * SEC
for k in range(9):                                           # seaweed in a ragged line
    box('room', 'kelp', T + k * 1.05, T + k * 1.05 + random.uniform(.4, .8), 1.6, 1.75, 0, .015, mat('kelp', '#3a4a2a', .6))
for (x, r) in ((T + 1.5, .35), (T + 1.9, .22), (T + 5.2, .5), (T + 5.8, .3), (T + 8.4, .28)):
    boulder(x, 1.6, r)
box('room', 'tidepool', T + 3.0, T + 4.2, 1.2, 1.8, -.01, .002, mat('tidepool', '#5f8590', .1))
for k in range(4):
    sphere('room', 'barnacle', (T + 5.2 + (k - 1.5) * .15, 1.4, .4 + (k % 2) * .08), .03, mat('barnacle', '#d8d2c4', .7), sub=1)

# ======== 3. open sand with a fire ring (28.8 – 38.4) ========
O = 3 * SEC
for k in range(10):
    a = k / 10 * math.tau
    sphere('room', 'firering', (O + 3.0 + math.cos(a) * .5, 1.3 + math.sin(a) * .25, .1), .12, random.choice(rock), sub=1, squash=.8)
for k in range(3):
    cyl('room', 'charred', (O + 3.0, 1.3, .06), .03, .5, mat('charred', '#2e2622', .8), verts=6, rot=(0, math.pi / 2, k * 1.0))
box('room', 'picnic_top', O + 6.0, O + 7.8, 1.2, 1.9, .72, .78, mat('picnic', '#7a5a42', .7), .01)
for y in (1.0, 2.1):
    box('room', 'picnic_seat', O + 6.0, O + 7.8, y - .12, y + .12, .42, .46, mat('picnic', '#7a5a42', .7), .01)
for x in (O + 6.2, O + 7.5):
    box('room', 'picnic_leg', x, x + .08, 1.2, 1.9, 0, .72, mat('picnic', '#7a5a42', .7))
log(O + 8.5, 1.6, 2.2, .25)
grass_clump('room', O + 1.0, 1.9, 5, .3)

# ======== 4. more driftwood, a log bench (38.4 – 48) ========
M = 4 * SEC
for k in range(5):
    log(M + k * 1.9, 1.4 + (k % 2) * .4, random.uniform(1.8, 2.8), random.uniform(.2, .32), ang=random.uniform(-.1, .1))
log(M + 3.0, .9, 2.0, .2, z=.42)
boulder(M + 7.8, 1.7, .4)
for x in (M + 1.2, M + 6.0):
    grass_clump('room', x, 2.0, 5, .3)

# ======== 5. open sand where Zoë waits (48 – 57.6) ========
Z = 5 * SEC
boulder(Z + 1.5, 1.8, .3)
log(Z + 3.0, 1.9, 1.6, .18)
for k in range(6):
    box('room', 'kelp', Z + 5 + k * .7, Z + 5.4 + k * .7, 1.7, 1.8, 0, .015, mat('kelp', '#3a4a2a', .6))

# ---------------- fore (×1.25), low, in the gaps ----------------
FYF = -2.3
def fx(level_px): return level_px * PX * 1.25
def fgrass(x): grass_clump('fore', x, FYF, 8, .35)
def fstone(x): sphere('fore', 'fstone', (x, FYF, .08), .16, random.choice(rock), sub=2, squash=.6)
for lx, fn in ((300, fstone), (900, fstone), (1500, fstone), (2150, fstone), (2700, fstone), (3150, fstone)):  # stones only: grass read as a brush
    fn(fx(lx))

# ---------------- light: soft overcast from the west (the code warms it toward sunset) ----------------
sc = bpy.context.scene
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 1.4; sun.data.color = kit.srgb('#f2e6d4'); sun.data.angle = math.radians(25)
sun.rotation_euler = (math.radians(50), math.radians(30), math.radians(20)); sc.collection.objects.link(sun)

cam = kit.setup_render(SAMPLES, world='#a9b4b8', world_strength=.8)
kit.frame(cam, 0, ROOM_PX)
kit.render_layer(OUT, 'room', {'room', 'floor'})
kit.frame(cam, 0, OUT_PX)
kit.render_layer(OUT, 'outside', {'outside'})
kit.frame(cam, 0, FORE_PX)
kit.render_layer(OUT, 'fore', {'fore'})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'beach.blend'))
print('done')
