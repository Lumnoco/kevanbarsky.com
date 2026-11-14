"""Polly level 2, nail trim: a rainy Seattle sidewalk as one long set, rendered as pixel layers (KEV-431).

blender -b -P street.py -- OUTDIR [samples]
Six stretches of 9.6 m (640 px), left to right: the front steps of home, a residential street with
parked cars, the bus stop, the coffee shop, more storefronts, and the café patio where she hides.
Writes OUTDIR/raw_<layer>.png:
  room     3840×180  storefronts, street and the wet sidewalk; scrolls 1:1 (transparent sky)
  outside  960×180   overcast sky, hills, skyline and the Space Needle; tiles, scrolls at 0.15
  fore     4720×180  low props in front of Polly (hydrant, planters); scrolls at 1.25
"""
import bpy, math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import box, sphere, cyl, mat, checker, stripes, wall, PX

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]
SAMPLES = int(args[1]) if len(args) > 1 else 64
os.makedirs(OUT, exist_ok=True)
random.seed(11)
SEC = 640 * PX
ROOM_PX, OUT_PX, FORE_PX = 3840, 960, 4720
LEN = ROOM_PX * PX
FY = 2.6                       # building fronts (back of the sidewalk)

kit.reset(['outside', 'room', 'floor', 'fore'])
trim = mat('trim', '#d8d2c4', .5)
dark = mat('dark', '#2e3236', .5)
metal = mat('metal', '#6a7378', .35, metal=.6)
glass = mat('glass', '#3e4e58', .1)
warm = mat('warmwin', '#a8803f', emit=.35)          # lit shop interiors, kept dim so they don't blow out
shelfc = ['#7a4a3a', '#c9a850', '#2f5d7c', '#46704a', '#d8d2c4', '#8c3b3b']

# ---------------- far: overcast sky, hills, water, skyline, Space Needle (one 14.4 m tile) ----------------
# Orthographic, so far things are just placed where they should sit on screen: row r is at
# Z ≈ (150 - r) / 66.7 m. Only the hillside stretch (stretch 2) shows the sky.
OW = OUT_PX * PX
def tiled(fn, x, *a):
    for k in (-1, 0, 1): fn(x + k * OW, *a)
box('outside', 'sky', -2, OW + 2, 1.0, 1.1, -2, 8, mat('sky', '#a9b3b5', emit=.55))
for i, c in enumerate(['#c4cccb', '#cdd3d1']):   # cloud bands
    box('outside', 'cloud', -2, OW + 2, .9, .95, 1.55 + i * .35, 1.68 + i * .35, mat('cloud' + c, c, emit=.6))
def hill(x, r, c):
    sphere('outside', 'hill', (x, .8, .3), r, mat('hill' + c, c, .95), sub=3, squash=.45)
for i in range(6):
    tiled(hill, i * OW / 6 + 1.0, 1.7 + (i % 2) * .4, ['#7f8f8c', '#889792'][i % 2])
box('outside', 'water', -2, OW + 2, .6, .65, 0, .74, mat('sound', '#6f8790', .3))
def tower(x, w, h, c):
    box('outside', 'bldg', x, x + w, .4, .45, .5, .5 + h, mat('bldg' + c, c, .8))
for i in range(10):
    tiled(tower, 6.2 + i * .32, .26, .25 + (i * 37 % 7) * .08, ['#6f7d80', '#66757a', '#788684'][i % 3])
def needle(x):
    nm = mat('needle', '#5f6d6e', .6)
    for dx in (-.06, .06):                       # the tapered legs
        cyl('outside', 'leg', (x + dx, .3, 1.15), .03, 1.3, nm, verts=6, r2=.015)
    cyl('outside', 'saucer', (x, .3, 1.83), .2, .05, nm, verts=24, r2=.14)
    cyl('outside', 'halo', (x, .3, 1.78), .15, .04, nm, verts=24)
    cyl('outside', 'spire', (x, .3, 2.05), .012, .4, nm, verts=6)
tiled(needle, 4.5)
box('outside', 'shore', -2, OW + 2, .2, .25, 0, .5, mat('shore', '#56655f', .9))

# ---------------- the sidewalk (the playfield) ----------------
conc = [mat('conc' + c, c, .22) for c in ('#8e9294', '#878b8e', '#93979a')]   # wet: low roughness
for row in range(4):
    y0 = -2.6 + row * .9
    x = -1.0
    i = 0
    while x < LEN + 1:
        box('floor', 'slab', x + .01, x + 1.19, y0 + .01, y0 + .89, -.03, 0, conc[(row + i) % 3])
        x += 1.2; i += 1
box('floor', 'joints', -1, LEN + 1, -2.7, FY, -.05, -.031, mat('joint', '#5a5e61'))
box('floor', 'back_strip', -1, LEN + 1, 1.0, FY, -.02, 0, mat('backwalk', '#7f8386', .3))

def lamp(x, y=1.2):
    cyl('room', 'lamp_pole', (x, y, 1.9), .05, 3.8, dark, verts=10)
    box('room', 'lamp_arm', x, x + .5, y - .03, y + .03, 3.7, 3.75, dark)
    cyl('room', 'lamp_head', (x + .5, y, 3.62), .14, .14, dark, r2=.08)
    cyl('room', 'lamp_glow', (x + .5, y, 3.54), .1, .03, mat('lampglow', '#ffe2a6', emit=2.0))
def tree(x, y=1.3):
    cyl('room', 'trunk', (x, y, 1.0), .08, 2.0, mat('trunk', '#4a3a2e', .8), verts=8)
    for k in range(5):
        sphere('room', 'canopy', (x + (k - 2) * .28, y + (k % 2) * .1, 2.3 + (k % 3) * .25), .55 - (k % 2) * .1,
               mat('canopy' + str(k % 2), ['#4f6b45', '#5a7a4c'][k % 2], .9), squash=.85)
    box('room', 'tree_grate', x - .45, x + .45, y - .45, y + .45, 0, .01, dark)
def storefront(x0, x1, wallm, awning=None, sign=None, door_at=None, upper=2):
    box('room', 'facade', x0, x1, FY, FY + .2, 0, 3.6 + upper * 1.4, wallm)
    box('room', 'base', x0, x1, FY - .04, FY, 0, .35, mat('base', '#4a4e52', .6))
    wx0 = x0 + .25
    while wx0 < x1 - .9:                                     # shop windows, warm inside
        w = min(1.6, x1 - .25 - wx0)
        if door_at is not None and wx0 <= door_at < wx0 + w:
            box('room', 'door', door_at, door_at + .9, FY - .03, FY, 0, 1.95, mat('sdoor', '#3a2a22', .5))
            box('room', 'doorglass', door_at + .15, door_at + .75, FY - .035, FY - .03, .9, 1.8, warm)
            wx0 = door_at + 1.05; continue
        box('room', 'shopwin_frame', wx0, wx0 + w, FY - .05, FY, .35, 1.8, dark)
        box('room', 'shopwin', wx0 + .06, wx0 + w - .06, FY - .055, FY - .05, .41, 1.74, warm)
        box('room', 'shopwin_bar', wx0, wx0 + w, FY - .07, FY - .05, 1.38, 1.42, dark)
        for zz in (.75, 1.1):                                 # a display shelf of goods in the window
            box('room', 'wshelf', wx0 + .1, wx0 + w - .1, FY - .2, FY - .06, zz - .03, zz, dark)
            xx = wx0 + .14
            while xx < wx0 + w - .2:
                ww = random.uniform(.06, .16); hh = random.uniform(.08, .2)
                box('room', 'goods', xx, xx + ww, FY - .18, FY - .08, zz, zz + hh, mat('goods' + str(int(xx * 7) % 6), shelfc[int(xx * 7) % 6], .6))
                xx += ww + random.uniform(.03, .12)
        wx0 += w + .2
    for k in range(upper):                                   # upper-floor windows
        z = 3.9 + k * 1.4
        xx = x0 + .4
        while xx < x1 - .7:
            box('room', 'upwin', xx, xx + .6, FY - .03, FY, z, z + .9, glass if (int(xx * 3) + k) % 3 else warm)
            box('room', 'sill', xx - .05, xx + .65, FY - .08, FY, z - .06, z, trim)
            xx += 1.0
    box('room', 'cornice', x0 - .05, x1 + .05, FY - .15, FY, 3.6 + upper * 1.4 - .2, 3.6 + upper * 1.4, trim)
    if awning:
        aw = stripes('awn' + awning[0], awning[0], awning[1], 4, .5)
        box('room', 'awning', x0 + .1, x1 - .1, FY - .7, FY, 1.95, 2.05, aw)
        box('room', 'awning_lip', x0 + .1, x1 - .1, FY - .72, FY - .66, 1.8, 2.05, aw)
    if sign:
        box('room', 'signboard', x0 + .5, x0 + .5 + sign[1], FY - .06, FY, 3.0, 3.45, mat('sign' + sign[0], sign[0], .5))

# ======== 0. home: front steps (0 – 9.6) ========
siding = stripes('siding', '#5d6f7a', '#53646e', 9, .82)  # lap siding: thin dark lines
box('room', 'house', -1, 7.2, FY + .6, FY + .8, 0, 6.5, siding)
box('room', 'house_trim_l', -1, -.85, FY + .55, FY + .6, 0, 6.5, trim)
box('room', 'house_trim_r', 7.05, 7.2, FY + .55, FY + .6, 0, 6.5, trim)
box('room', 'porch', .8, 4.6, FY - .9, FY + .6, 0, .9, mat('porch', '#6a5444', .6))
for k in range(3):                                        # the front steps
    box('room', 'step', 2.0, 3.4, FY - .9 - (k + 1) * .3, FY - .9 - k * .3, 0, .9 - (k + 1) * .3 + .3, mat('stepw', '#7a6250', .6))
for x in (.9, 4.4):
    box('room', 'porch_post', x, x + .15, FY - .85, FY - .7, .9, 3.4, trim)
box('room', 'porch_roof', .6, 4.8, FY - 1.1, FY + .6, 3.4, 3.55, mat('roofp', '#3e4448', .6))
box('room', 'front_door', 2.3, 3.2, FY + .55, FY + .6, .9, 3.0, mat('frontdoor', '#8a3b2f', .5))
box('room', 'door_glass', 2.5, 3.0, FY + .54, FY + .55, 2.2, 2.8, warm)
box('room', 'porch_light', 3.35, 3.5, FY + .5, FY + .55, 2.3, 2.55, mat('porchl', '#ffe2a6', emit=2.0))
for (wx, wz) in ((.9, 1.4), (4.9, 1.4), (1.0, 4.2), (3.4, 4.2), (5.4, 4.2)):
    box('room', 'hwin_f', wx - .06, wx + 1.06, FY + .5, FY + .55, wz - .06, wz + 1.36, trim)
    box('room', 'hwin', wx, wx + 1.0, FY + .49, FY + .5, wz, wz + 1.3, warm if wx < 2 else glass)
box('room', 'gutter', -1, 7.2, FY + .4, FY + .6, 6.4, 6.55, trim)
for k in range(6):                                         # hedge along the front yard
    sphere('room', 'hedge', (5.0 + k * .45, FY - .6, .45), .4, mat('hedge', '#3f5a3a', .9), squash=.9)
for k in range(7):
    box('room', 'fence', 7.4 + k * .3, 7.55 + k * .3, FY - .8, FY - .75, 0, .9, mat('picket', '#d8d2c4', .6))
box('room', 'fence_rail', 7.4, 9.5, FY - .82, FY - .78, .6, .66, mat('picket', '#d8d2c4', .6))
cyl('room', 'mailbox_post', (.3, .9, .55), .04, 1.1, dark, verts=6)
box('room', 'mailbox', .1, .55, .75, 1.05, 1.1, 1.35, mat('mailbox', '#2f4a3a', .5), .03)
box('room', 'lawn0', -1, 9.6, 1.0, FY + .6, 0, .03, mat('lawn', '#5f7a4a', .9))
lamp(8.8)

# ======== 1. hillside view: parked cars, a guardrail, the city beyond (9.6 – 19.2) ========
R = SEC
box('room', 'road', R, R + SEC, 1.2, 3.6, -.12, -.1, mat('asphalt', '#4a4e52', .25))
box('room', 'curb', R, R + SEC, 1.0, 1.2, -.12, 0, mat('curb', '#9a9e9f', .5))
for k in range(int(SEC / 2.6)):
    box('room', 'lane', R + .2 + k * 2.6, R + 1.4 + k * 2.6, 3.0, 3.1, -.1, -.095, mat('lane', '#cfc9a0', .5))
def car(x, c, y=2.0):
    body = mat('car' + c, c, .2, metal=.3)
    box('room', 'car_body', x, x + 4.2, y - .8, y + .8, .3, 1.0, body, .12)
    box('room', 'car_cabin', x + 1.0, x + 3.2, y - .7, y + .7, 1.0, 1.5, body, .12)
    box('room', 'car_glass', x + 1.15, x + 3.05, y - .72, y - .7, 1.05, 1.44, mat('carglass', '#2c3a44', .05))
    for wx in (x + .8, x + 3.4):
        cyl('room', 'wheel', (wx, y - .8, .32), .32, .2, mat('tire', '#1d1f22', .7), rot=(math.pi / 2, 0, 0))
        cyl('room', 'hub', (wx, y - .9, .32), .15, .02, metal, rot=(math.pi / 2, 0, 0))
    box('room', 'tail', x - .02, x + .05, y - .6, y - .3, .7, .85, mat('taillight', '#c4402f', emit=.6))
car(R + .4, '#7a2f2a')                     # one car, so the view stays open
for k in range(int(SEC / 1.2) + 1):                          # guardrail at the top of the hill
    box('room', 'rail_post', R + k * 1.2, R + k * 1.2 + .08, 3.7, 3.78, -.12, .55, metal)
box('room', 'rail', R, R + SEC, 3.68, 3.8, .4, .55, metal)
tree(R + 4.9)
lamp(R + 9.0)
cyl('room', 'hydrant', (R + 1.8 - .2, .9, .32), .1, .55, mat('hydrant', '#c4a43a', .4), verts=10)

# ======== 2. bus stop (19.2 – 28.8) ========
Bs = 2 * SEC
brick = checker('brick', '#7a4a3a', '#6f4234', 9, .7)
storefront(Bs, Bs + 4.6, brick, awning=('#2f4a5a', '#d8d2c4'), sign=('#d8c49a', 2.2), door_at=Bs + 3.4)
storefront(Bs + 4.8, Bs + SEC, mat('stucco', '#a89a80', .8), awning=('#7a2f2a', '#d8c49a'), door_at=Bs + 5.2, upper=1)
SH0 = Bs + 5.4
box('room', 'shelter_roof', SH0, SH0 + 3.2, .9, 2.2, 2.4, 2.5, metal)
for x in (SH0, SH0 + 3.1):
    box('room', 'shelter_post', x, x + .08, 2.05, 2.15, 0, 2.4, metal)
box('room', 'shelter_back', SH0 + .1, SH0 + 3.1, 2.1, 2.12, .3, 2.3, mat('shelterglass', '#9fb6c0', .05))
box('room', 'ad_panel', SH0 + 2.2, SH0 + 3.05, 2.06, 2.1, .4, 2.1, mat('adpanel', '#c9a03a', emit=.15))
box('room', 'bench_seat', SH0 + .3, SH0 + 2.0, 1.75, 2.05, .45, .5, mat('benchw', '#6a5444', .6))
for x in (SH0 + .4, SH0 + 1.85): box('room', 'bench_leg', x, x + .05, 1.85, 1.95, 0, .45, metal)
cyl('room', 'busstop_pole', (SH0 - .6, 1.1, 1.4), .03, 2.8, metal, verts=8)
box('room', 'busstop_sign', SH0 - .85, SH0 - .35, 1.08, 1.12, 2.3, 2.75, mat('bussign', '#2f6f4a', .5))
lamp(Bs + 2.0)
cyl('room', 'trash', (Bs + 4.6, 1.5, .45), .25, .9, mat('trashc', '#2f4a3a', .5), verts=12)

# ======== 3. the coffee shop (28.8 – 38.4) ========
C = 3 * SEC
cafe = mat('cafegreen', '#2f4a3e', .6)
storefront(C, C + 6.4, cafe, awning=('#2f6f4a', '#e8e2d4'), door_at=C + 2.6, upper=2)
# a neon coffee-cup sign hangs in the window (the code makes it flicker)
box('room', 'cafe_sign', C + 4.0, C + 4.7, FY - .3, FY - .26, 1.15, 1.6, mat('cafesignbg', '#1f2a25', .5))
box('room', 'cafe_sign_cup', C + 4.12, C + 4.5, FY - .31, FY - .3, 1.2, 1.5, mat('cupneon', '#e8b07a', emit=.8))
storefront(C + 6.6, C + SEC, mat('stucco2', '#8e8070', .8), awning=('#5a4a7a', '#d8d2c4'), door_at=C + 8.0, upper=1)
box('room', 'aframe_a', C + 1.4, C + 2.0, 1.2, 1.25, 0, 1.0, mat('chalk', '#22282a', .8), .02)
box('room', 'aframe_t', C + 1.45, C + 1.95, 1.19, 1.2, .2, .9, mat('chalktext', '#d8d2c4', .8))
for k in range(2):
    cyl('room', 'planter', (C + .5 + k * 5.6, 1.7, .3), .3, .6, mat('planterc', '#5a5e61', .6), verts=12)
    sphere('room', 'planter_bush', (C + .5 + k * 5.6, 1.7, .8), .38, mat('canopy0', '#4f6b45', .9), squash=.8)
lamp(C + 7.4)

# ======== 4. more storefronts (38.4 – 48) ========
S = 4 * SEC
storefront(S, S + 4.8, mat('redbrick', '#8a4a3a', .7), awning=('#c4612f', '#e8d3a6'), sign=('#e8d3a6', 2.6), door_at=S + 3.6)
storefront(S + 5.0, S + SEC, mat('blueclad', '#4f6274', .7), awning=('#2f4a5a', '#c9d2d6'), door_at=S + 5.3, upper=3)
for k in range(4):                                          # bike rack + a bike
    box('room', 'rack', S + 1.2 + k * .35, S + 1.25 + k * .35, 1.5, 1.6, 0, .75, metal)
box('room', 'bike_frame', S + 1.0, S + 2.2, 1.45, 1.5, .55, .62, mat('bike', '#c4402f', .3))
for wx in (S + 1.1, S + 2.1):
    cyl('room', 'bikewheel', (wx, 1.4, .33), .32, .03, mat('tire', '#1d1f22', .7), rot=(math.pi / 2, 0, 0))
cyl('room', 'newsbox', (S + 4.95, 1.6, .5), .01, .01, metal)
box('room', 'newsbox', S + 4.7, S + 5.1, 1.4, 1.75, 0, 1.0, mat('newsbox', '#2f6f8a', .4), .02)
tree(S + 7.8)
lamp(S + 3.0)

# ======== 5. the café patio (48 – 57.6) ========
P = 5 * SEC
storefront(P, LEN + 1, mat('cafecream', '#b8a888', .8), awning=('#7a2f2a', '#e8d3a6'), door_at=P + 1.0, upper=1)
box('room', 'patio_deck', P + 2.0, LEN + 1, .9, FY, 0, .04, mat('deck', '#7a5a42', .6))
for k in range(12):                                         # patio fence
    box('room', 'pfence', P + 2.0 + k * .65, P + 2.06 + k * .65, .9, .95, 0, .9, dark)
box('room', 'pfence_rail', P + 2.0, LEN + 1, .88, .97, .85, .92, dark)
for t in range(3):                                          # tables with closed umbrellas
    tx = P + 3.0 + t * 2.2
    cyl('room', 'table', (tx, 1.9, .74), .4, .04, metal, verts=16)
    cyl('room', 'table_leg', (tx, 1.9, .37), .03, .74, metal, verts=8)
    cyl('room', 'umb_pole', (tx, 1.9, 1.5), .02, 1.6, metal, verts=6)
    cyl('room', 'umb_closed', (tx, 1.9, 1.95), .1, .8, mat('umbc', ['#2f6f4a', '#7a2f2a', '#2f4a5a'][t], .7), r2=.02)
    for dx in (-.55, .55):
        box('room', 'pchair', tx + dx - .2, tx + dx + .2, 1.95, 2.25, .45, .5, metal)
        box('room', 'pchair_back', tx + dx - .2, tx + dx + .2, 2.2, 2.25, .5, .95, metal)
box('room', 'heater', P + 8.8, P + 9.0, 1.6, 1.8, 0, 2.2, metal)
cyl('room', 'heater_top', (P + 8.9, 1.7, 2.25), .3, .1, metal, r2=.1)
for k in range(16):                                         # string lights
    x = P + 2.0 + k * .5
    z = 1.98 - .12 * math.sin(math.pi * ((k % 8) / 8))
    sphere('room', 'bulb', (x, 1.4, z), .04, mat('bulb', '#ffe2a6', emit=1.5), sub=1)
box('room', 'string_wire', P + 2.0, LEN, 1.39, 1.41, 1.97, 1.99, dark)

# ---------------- fore (×1.25), low and in the gaps ----------------
FYF = -2.3
def fx(level_px): return level_px * PX * 1.25
def hydrant(x):
    cyl('fore', 'fhydrant', (x, FYF, .22), .1, .44, mat('hydrant', '#c4a43a', .4), verts=10)
    cyl('fore', 'fhydrant_cap', (x, FYF, .47), .07, .08, mat('hydrant', '#c4a43a', .4), verts=10)
def planter(x):
    box('fore', 'fplanter', x - .3, x + .3, FYF - .2, FYF + .2, 0, .3, mat('fplanter', '#5a5e61', .6), .02)
    for k in range(4):
        sphere('fore', 'fbush', (x - .2 + k * .14, FYF, .38), .14, mat('canopy1', '#5a7a4c', .9), squash=.8)
def bollard(x):
    cyl('fore', 'bollard', (x, FYF, .22), .07, .44, dark, verts=10)
for lx, fn in ((560, hydrant), (1180, planter), (1700, bollard), (2280, planter), (2600, hydrant), (3120, planter), (3460, bollard)):
    fn(fx(lx))

# ---------------- lights: overcast and wet ----------------
sc = bpy.context.scene
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = .9; sun.data.color = kit.srgb('#dfe7ee'); sun.data.angle = math.radians(40)
sun.rotation_euler = (math.radians(35), math.radians(-20), math.radians(-15)); sc.collection.objects.link(sun)
for i in range(7):
    kit.light_point(f'street{i}', (i * 9.6 + 1.0, -1.5, 4.0), 120, '#dfe7ee', 3.0)

cam = kit.setup_render(SAMPLES, world='#a6b0b4', world_strength=.9)
kit.frame(cam, 0, ROOM_PX)
kit.render_layer(OUT, 'room', {'room', 'floor'})
kit.frame(cam, 0, OUT_PX)
kit.render_layer(OUT, 'outside', {'outside'})
kit.frame(cam, 0, FORE_PX)
kit.render_layer(OUT, 'fore', {'fore'})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'street.blend'))
print('done')
