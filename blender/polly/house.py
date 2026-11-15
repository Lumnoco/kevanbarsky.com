"""Polly level 1, bath time: the house as one long set, rendered as pixel layers (KEV-431).

blender -b -P house.py -- OUTDIR [samples]
Grew out of the living-room pilot (living_room.py). Six rooms of 9.6 m (640 px) each, left to right:
bathroom, hallway, living room (the pilot), dining room, kitchen, mudroom with the dog door.
Writes OUTDIR/raw_<layer>.png:
  room     3840×180  walls, furniture and floor; scrolls 1:1 with the playfield
  outside  640×180   yard seen through the windows; tiles seamlessly, scrolls at 0.3
  fore     4720×180  props in front of Polly; scrolls at 1.25
"""
import bpy, math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import box, sphere, cyl, mat, checker, stripes, wall, PX

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]
SAMPLES = int(args[1]) if len(args) > 1 else 64
os.makedirs(OUT, exist_ok=True)
random.seed(7)
SEC = 640 * PX                  # 9.6 m per room
ROOM_PX = 6 * 640               # 3840 px
LEN = ROOM_PX * PX              # 57.6 m
OUT_PX = 640                    # outside tile
FORE_PX = 4720                  # 1.25 × (3840 - 320) + 320
WY = 2.0                        # back wall
H = 3.2                         # ceiling height

kit.reset(['outside', 'room', 'floor', 'fore'])
trim = mat('trim', '#efe6d4', 0.5)
legm = mat('legs', '#2e2620', .5)
wood = mat('wood', '#7a5236', .6)
brass = mat('brass', '#b8913f', .3, metal=1)

# ---------------- outside: one 9.6 m tile, objects repeated across the seam ----------------
OW = OUT_PX * PX
box('outside', 'sky', -2, OW + 2, 7, 7.1, -1, 6, mat('sky', '#9ec6dc', emit=1.0))
def tiled(fn, x, *a):
    for k in (-1, 0, 1): fn(x + k * OW, *a)
def tree(x, i):
    sphere('outside', 'tree', (x, 5.5, 1.7 + (i % 3) * .2), .65 + (i % 2) * .2, mat(f'leaf{i%3}', ['#557f45', '#648f4f', '#48703d'][i % 3], .9))
for i in range(11): tiled(tree, i * OW / 11 + (i % 3) * .15, i)
def fence(x):
    box('outside', 'fence', x, x + .3, 4.5, 4.55, 0, 1.2, mat('fence', '#b59c78'))
for i in range(24): tiled(fence, i * OW / 24)
def neighbour(x):
    box('outside', 'nhouse', x, x + 3.2, 6.2, 6.4, 0, 2.6, mat('nhouse', '#8c9aa2'))
    box('outside', 'nroof', x - .2, x + 3.4, 6.1, 6.5, 2.6, 2.9, mat('nroof', '#5a4a44'))
    box('outside', 'nwin', x + .5, x + 1.2, 6.15, 6.2, 1.2, 1.9, mat('nwin', '#d9c88a', emit=.4))
tiled(neighbour, 3.0)
box('outside', 'lawn', -2, OW + 2, 3, 6.6, -0.2, 0.05, mat('lawn', '#6f9550'))

# ---------------- room shell ----------------
def crown_base(x0, x1):
    box('room', 'baseboard', x0, x1, WY - .06, WY, 0, .12, trim, .01)
    box('room', 'crown', x0, x1, WY - .08, WY, 2.95, 3.05, trim, .01)

def doorway(x):
    """An open doorway between two rooms: a casing that stands proud of both walls."""
    box('room', 'jamb', x - .12, x + .12, WY - .25, WY, 0, H, mat('jamb', '#6a4a32', .6))
    box('room', 'casing', x - .2, x + .2, WY - .28, WY - .22, 2.25, 2.4, trim, .01)

def window(x0, x1, z0, z1):
    for (a, c, d, e) in [(x0 - .08, x0, z0 - .08, z1 + .08), (x1, x1 + .08, z0 - .08, z1 + .08),
                         (x0 - .08, x1 + .08, z1, z1 + .08), (x0 - .15, x1 + .15, z0 - .1, z0)]:
        box('room', 'wframe', a, c, WY - .06, WY, d, e, trim, .01)
    box('room', 'mullion_v', (x0 + x1) / 2 - .025, (x0 + x1) / 2 + .025, WY - .03, WY, z0, z1, trim)
    box('room', 'mullion_h', x0, x1, WY - .03, WY, (z0 + z1) / 2 - .025, (z0 + z1) / 2 + .025, trim)

def frame_art(x, z, w, h, art):
    box('room', 'frame', x, x + w, WY - .04, WY, z, z + h, mat('frame', '#4a3426', .5), .01)
    box('room', 'art', x + .05, x + w - .05, WY - .045, WY - .04, z + .05, z + h - .05, mat('art' + art, art))
    box('room', 'art_hill', x + .05, x + w - .05, WY - .046, WY - .045, z + .05, z + h * .45, mat('arth' + art, art, .9))

def planks(x0, x1, tones, seed):
    rnd = random.Random(seed)
    for row in range(14):
        y0 = -2.5 + row * .32
        x = x0 - rnd.uniform(0, 1)
        while x < x1:
            L = rnd.uniform(.9, 1.6)
            a, b = max(x, x0), min(x + L, x1)
            if b - a > .05:
                tone = rnd.choice(tones)
                box('floor', 'plank', a + .004, b - .004, y0 + .004, y0 + .32 - .004, -.02, 0, mat('plank' + tone, tone, .55))
            x += L
    box('floor', 'gaps', x0, x1, -2.6, WY, -.03, -.021, mat('gap', '#4a2f1a'))

def tiles(x0, x1, a, b, scale, name):
    box('floor', name, x0, x1, -2.6, WY, -.02, 0, checker(name, a, b, scale, .4))

# ======== 0. bathroom (0 – 9.6) ========
B = 0.0
wall_tile = checker('bathtile', '#4f7f86', '#5a8b91', 8, .35)
paint_b = mat('bathpaint', '#9fb3ae')
wall('room', B - 1, B + SEC, WY, 1.3, wall_tile)
wall('room', B - 1, B + SEC, WY + .01, H, paint_b, holes=[(B + 6.2, B + 7.2, 1.8, 2.5)])
box('room', 'tilecap', B - 1, B + SEC, WY - .04, WY, 1.28, 1.34, trim, .01)
window(B + 6.2, B + 7.2, 1.8, 2.5)
box('room', 'frost', B + 6.2, B + 7.2, WY + .05, WY + .06, 1.8, 2.5, mat('frost', '#c9dde0', emit=.6))
crown_base(B - 1, B + SEC)
# clawfoot tub with shower curtain
tubm = mat('tub', '#c9c6bd', .3)
box('room', 'tub', B + .8, B + 2.9, 1.2, 1.9, .14, .62, tubm, .12)
box('room', 'tub_rim', B + .75, B + 2.95, 1.15, 1.95, .58, .66, tubm, .04)
for x in (B + .95, B + 2.65): box('room', 'tubfoot', x, x + .1, 1.3, 1.4, 0, .16, brass, .02)
box('room', 'curtain_rod', B + .7, B + 3.0, 1.5, 1.53, 2.2, 2.23, brass)
cur = stripes('showercurtain', '#c76a4f', '#e0a37f', 6, .5)
for k in range(9):
    box('room', 'curtain', B + .7 + k * .09, B + .7 + k * .09 + .085, 1.45 - (k % 2) * .03, 1.5, .9, 2.2, cur, .02)
box('room', 'faucet', B + 2.6, B + 2.7, 1.7, 1.8, .66, .95, brass, .01)
# pedestal sink, mirror
porc = mat('porcelain', '#d6d3ca', .3)
cyl('room', 'sink_ped', (B + 4.2, 1.75, .4), .1, .8, porc, r2=.16)
box('room', 'sink', B + 3.85, B + 4.55, 1.5, 1.95, .8, .95, porc, .05)
box('room', 'mirror_f', B + 3.85, B + 4.55, WY - .04, WY, 1.4, 2.3, mat('mirrorf', '#8a6a3a', .4), .02)
box('room', 'mirror', B + 3.92, B + 4.48, WY - .045, WY - .04, 1.47, 2.23, mat('mirror', '#a8c2c6', .1, metal=.6))
# toilet
box('room', 'tank', B + 5.2, B + 5.75, 1.75, 1.98, .45, .85, porc, .04)
box('room', 'bowl', B + 5.25, B + 5.7, 1.3, 1.8, .1, .45, porc, .08)
box('room', 'seat', B + 5.22, B + 5.73, 1.25, 1.8, .42, .48, mat('seat', '#e6e1d6', .4), .03)
# towel rack with towels, shelf with bottles
box('room', 'rack', B + 7.6, B + 8.9, WY - .1, WY - .07, 1.5, 1.53, brass)
for i, c in enumerate(['#e0b04a', '#5b7fa8', '#e7e2d6']):
    box('room', f'towel{i}', B + 7.65 + i * .42, B + 8.0 + i * .42, WY - .12, WY - .06, .85 - i * .05, 1.53, mat('towel' + c, c, .95), .03)
box('room', 'shelf_b', B + 7.6, B + 8.9, WY - .2, WY, 2.0, 2.04, wood)
for i in range(5):
    cyl('room', 'bottle', (B + 7.75 + i * .26, WY - .1, 2.04 + .1 + (i % 2) * .03), .05, .2 + (i % 2) * .06,
        mat('btl' + str(i % 3), ['#d77fa6', '#5fb1ac', '#e6c25a'][i % 3], .3))
box('room', 'bathmat', B + 1.0, B + 2.8, -.4, .9, 0, .012, stripes('bathmat', '#6f8fb0', '#8fb0cf', 14, .5))
tiles(B - 1, B + SEC, '#7c8c8f', '#6c7c80', 3, 'bathfloor')

# ======== 1. hallway (9.6 – 19.2) ========
Hh = SEC
doorway(Hh)
sage = mat('sage', '#93a083')
wall('room', Hh, Hh + SEC, WY, H, sage)
box('room', 'wains_h', Hh, Hh + SEC, WY - .03, WY, 0, .9, mat('wainsh', '#dcd3c2', .6))
box('room', 'rail_h', Hh, Hh + SEC, WY - .06, WY, .9, .95, trim, .01)
crown_base(Hh, Hh + SEC)
door = mat('door', '#8a6440', .55)
for x in (Hh + 1.2, Hh + 6.0):
    box('room', 'doorcase', x - .1, x + 1.0, WY - .05, WY, 0, 2.15, trim, .01)
    box('room', 'door', x, x + .9, WY - .07, WY - .04, 0, 2.05, door, .01)
    for zz in (.25, 1.15):
        box('room', 'doorpanel', x + .12, x + .78, WY - .08, WY - .07, zz, zz + .7, mat('doorp', '#7a5636', .55), .01)
    cyl('room', 'knob', (x + .78, WY - .1, 1.0), .035, .05, brass, rot=(math.pi / 2, 0, 0))
for (x, z, w, h, art) in [(Hh + 2.6, 1.4, .45, .55, '#b98466'), (Hh + 3.25, 1.55, .6, .42, '#6f93a6'), (Hh + 4.1, 1.35, .4, .5, '#8aa070'),
                          (Hh + 7.6, 1.5, .55, .45, '#c9a35a')]:
    frame_art(x, z, w, h, art)
# coat hooks with a leash, a console table with a bowl, a radiator
box('room', 'hookrail', Hh + 8.2, Hh + 9.2, WY - .05, WY, 1.6, 1.7, wood, .01)
box('room', 'leash', Hh + 8.4, Hh + 8.44, WY - .08, WY - .06, .9, 1.62, mat('leash', '#c4402f'))
box('room', 'jacket', Hh + 8.75, Hh + 9.1, WY - .14, WY - .06, .85, 1.62, mat('jacketcoat', '#4f5d6e', .9), .05)
box('room', 'console', Hh + 3.0, Hh + 4.4, 1.6, 1.95, .72, .77, wood, .01)
for x in (Hh + 3.05, Hh + 4.3): box('room', 'console_leg', x, x + .05, 1.65, 1.7, 0, .72, wood)
cyl('room', 'bowl', (Hh + 3.5, 1.78, .8), .12, .07, mat('bowl', '#3f6f8a', .4), r2=.08)
cyl('room', 'vase', (Hh + 4.05, 1.78, .9), .06, .26, mat('vase', '#d4b27a', .4))
sphere('room', 'vase_flowers', (Hh + 4.05, 1.78, 1.1), .12, mat('flowers', '#d2612a', .9), squash=.8)
rad = mat('radiator', '#cfcac0', .5)
for i in range(10): box('room', 'rad', Hh + .1 + i * .08, Hh + .16 + i * .08, 1.82, 1.92, .12, .7, rad, .01)
planks(Hh, Hh + SEC, ['#8f6038', '#94653d', '#8a5c35'], 11)
box('floor', 'runner', Hh + .4, Hh + SEC - .4, -.5, .7, 0, .012, stripes('runner', '#4f5f7f', '#7a4a3f', 10, .3))

# ======== 2. living room (19.2 – 28.8): the pilot room ========
Lr = 2 * SEC
doorway(Lr)
paper = stripes('wallpaper', '#cdae80', '#dfc39a', 1.2)
WX0, WX1, WZ0, WZ1 = Lr + .9, Lr + 2.3, 1.05, 2.15
wall('room', Lr, Lr + SEC, WY, H, paper, holes=[(WX0, WX1, WZ0, WZ1)])
window(WX0, WX1, WZ0, WZ1)
cur = mat('curtain', '#b85f43', 0.95)
for side, x in (('l', WX0 - .45), ('r', WX1 + .1)):
    for k in range(4):
        box('room', f'curtain_{side}{k}', x + k * .09, x + k * .09 + .08, WY - .12 - (k % 2) * .03, WY - .08, 0.95, 2.35, cur, .02)
box('room', 'rod', WX0 - .55, WX1 + .55, WY - .14, WY - .1, 2.35, 2.38, brass)
wains = mat('wainscot', '#a87c50', 0.6)
box('room', 'wainscot', Lr, Lr + SEC, WY - .03, WY, 0, .85, wains)
for i in range(int(SEC / .6)):
    x = Lr + i * .6
    if WX0 - .2 < x + .3 < WX1 + .2: continue
    box('room', f'panel{i}', x + .06, x + .54, WY - .05, WY - .03, .14, .74, mat('panel', '#986c42', .6), .008)
box('room', 'chair_rail', Lr, Lr + SEC, WY - .06, WY, .85, .9, trim, .01)
crown_base(Lr, Lr + SEC)
for (x, z, w, h, art) in [(Lr + 3.0, 1.35, .7, .5, '#6f93a6'), (Lr + 3.85, 1.45, .35, .45, '#d9a07e'), (Lr + 6.4, 1.4, .55, .42, '#7f9a63')]:
    frame_art(x, z, w, h, art)
fr = mat('frame', '#4a3426', .5)
cyl('room', 'clock', (Lr + 5.2, WY - .03, 2.05), .17, .04, fr, rot=(math.pi / 2, 0, 0))
cyl('room', 'clockface', (Lr + 5.2, WY - .055, 2.05), .14, .02, trim, rot=(math.pi / 2, 0, 0))
# gray couch (from the photos)
fab, fab2 = mat('couch', '#7d8b86', .95), mat('couch_cush', '#8d9b96', .95)
CX0, CX1 = Lr + 2.7, Lr + 5.0
box('room', 'couch_base', CX0, CX1, 1.0, 1.9, .12, .42, fab, .04)
box('room', 'couch_back', CX0, CX1, 1.65, 1.95, .42, .95, fab, .06)
box('room', 'arm_l', CX0 - .05, CX0 + .2, 1.0, 1.95, .12, .65, fab, .06)
box('room', 'arm_r', CX1 - .2, CX1 + .05, 1.0, 1.95, .12, .65, fab, .06)
cw = (CX1 - CX0 - .4) / 3
for i in range(3):
    x = CX0 + .2 + i * cw
    box('room', f'seat{i}', x + .01, x + cw - .01, 1.02, 1.68, .42, .56, fab2, .05)
    box('room', f'backc{i}', x + .02, x + cw - .02, 1.5, 1.68, .56, .9, fab2, .06)
for x in (CX0 + .05, CX1 - .1): box('room', 'couch_leg', x, x + .05, 1.05, 1.1, 0, .12, legm)
for i, colr in enumerate(['#c45a28', '#d9c49a']):
    box('room', f'pillow{i}', CX0 + .25 + i * 1.5, CX0 + .6 + i * 1.5, 1.45, 1.55, .56, .86, mat('pil' + colr, colr, .95), .06)
box('room', 'blanket', CX1 - .25, CX1 + .07, 0.98, 1.6, .3, .68, mat('blanket', '#ddd6ca', .95), .05)
# floor lamp (shade glows; the code adds a flicker)
cyl('room', 'lamp_pole', (Lr + 5.45, 1.6, .8), .015, 1.6, brass)
cyl('room', 'lamp_base', (Lr + 5.45, 1.6, .02), .15, .04, brass)
cyl('room', 'lamp_shade', (Lr + 5.45, 1.6, 1.6), .26, .32, mat('shade', '#f0d9a8', emit=1.2), r2=.17)
# tan leather chair (from the photos)
lea, lea2 = mat('leather', '#a86d37', .45), mat('leather_hi', '#b97f45', .4)
LX0, LX1 = Lr + 5.9, Lr + 6.9
box('room', 'chair_base', LX0, LX1, 1.0, 1.85, .14, .45, lea, .05)
box('room', 'chair_back', LX0 + .05, LX1 - .05, 1.55, 1.9, .45, 1.15, lea, .08)
box('room', 'chair_arm_l', LX0 - .06, LX0 + .14, 1.0, 1.85, .14, .7, lea2, .07)
box('room', 'chair_arm_r', LX1 - .14, LX1 + .06, 1.0, 1.85, .14, .7, lea2, .07)
box('room', 'chair_seat', LX0 + .14, LX1 - .14, 1.03, 1.6, .45, .58, lea2, .05)
for x in (LX0 + .05, LX1 - .1): box('room', 'chair_leg', x, x + .05, 1.1, 1.15, 0, .14, legm)
# bookshelf
SX0, SX1 = Lr + 7.6, Lr + 8.8
box('room', 'shelf_back', SX0, SX1, 1.85, 1.9, 0, 2.0, wood)
for x in (SX0, SX1 - .04): box('room', 'shelf_side', x, x + .04, 1.55, 1.9, 0, 2.0, wood)
bookc = ['#8c3b3b', '#2f5d7c', '#c9a850', '#46704a', '#d8d2c4', '#5b4a7a', '#b8592c', '#2e2e34']
for s in range(5):
    z = .05 + s * .39
    box('room', f'shelf{s}', SX0, SX1, 1.55, 1.9, z - .03, z, wood)
    x = SX0 + .05
    while x < SX1 - .12:
        w = random.uniform(.03, .07); h = random.uniform(.2, .32)
        if random.random() < .12: x += .08; continue
        box('room', 'book', x, x + w, 1.6, 1.84, z, z + h, mat('book' + str(random.randrange(8)), random.choice(bookc), .7))
        x += w + .005
sphere('room', 'shelf_plant', (SX0 + .3, 1.7, 2.12), .16, mat('leaf0', '#557f45'), squash=.8)
cyl('room', 'shelf_pot', (SX0 + .3, 1.7, 2.04), .08, .1, mat('pot', '#b85f43', .8))
box('room', 'dogbed', Lr + 1.0, Lr + 1.9, 1.2, 1.9, 0, .16, mat('dogbed', '#6f829b', .95), .07)
box('room', 'dogbed_in', Lr + 1.1, Lr + 1.8, 1.3, 1.8, .1, .18, mat('dogbed_in', '#d8cfbd', .95), .06)
planks(Lr, Lr + SEC, ['#93613a', '#8d5c36', '#9a6942', '#865632'], 3)
rug = checker('rug', '#7e3935', '#955244', 18, .95)
box('floor', 'rug', Lr + 2.4, Lr + 5.4, -.2, 1.3, 0, .012, rug)
box('floor', 'rug_border', Lr + 2.35, Lr + 5.45, -.25, 1.35, 0, .008, mat('rugb', '#cfbc93', .95))

# ======== 3. dining room (28.8 – 38.4) ========
D = 3 * SEC
doorway(D)
green = stripes('dinepaper', '#7f9a86', '#8ca792', 1.6, .5)
DW0, DW1 = D + 3.6, D + 6.0
wall('room', D, D + SEC, WY, H, green, holes=[(DW0, DW1, 1.0, 2.3)])
window(DW0, DW1, 1.0, 2.3)
box('room', 'mullion_v2', D + 4.4 - .025, D + 4.4 + .025, WY - .03, WY, 1.0, 2.3, trim)
box('room', 'mullion_v3', D + 5.2 - .025, D + 5.2 + .025, WY - .03, WY, 1.0, 2.3, trim)
box('room', 'wains_d', D, D + SEC, WY - .03, WY, 0, .85, wains)
box('room', 'rail_d', D, D + SEC, WY - .06, WY, .85, .9, trim, .01)
crown_base(D, D + SEC)
# dining table and chairs, pendant light
box('room', 'table', D + 3.4, D + 6.2, .9, 1.7, .72, .78, wood, .02)
for x in (D + 3.5, D + 6.05): box('room', 'table_leg', x, x + .07, 1.0, 1.07, 0, .72, wood)
for x in (D + 3.7, D + 4.6, D + 5.5):
    box('room', 'chair_seat_d', x, x + .45, 1.5, 1.9, .44, .48, mat('dchair', '#5e3f28', .6), .01)
    box('room', 'chair_back_d', x, x + .45, 1.86, 1.9, .48, 1.0, mat('dchair', '#5e3f28', .6), .01)
    for xx in (x + .02, x + .39): box('room', 'chair_leg_d', xx, xx + .04, 1.55, 1.6, 0, .44, mat('dchair', '#5e3f28', .6))
cyl('room', 'fruitbowl', (D + 4.8, 1.3, .82), .18, .08, mat('fbowl', '#d8d2c4', .4), r2=.12)
for i, c in enumerate(['#c4402f', '#e0b04a', '#7f9a3a']):
    sphere('room', 'fruit', (D + 4.68 + i * .12, 1.3, .9), .06, mat('fruit' + c, c, .5))
cyl('room', 'pend_cord', (D + 4.8, 1.3, 2.75), .008, .9, legm)
cyl('room', 'pendant', (D + 4.8, 1.3, 2.2), .1, .22, mat('pendant', '#f0d9a8', emit=1.2), r2=.32)
# sideboard with a plant, a tall plant in the corner, picture
box('room', 'sideboard', D + .8, D + 2.8, 1.5, 1.95, .1, .85, wood, .02)
for i in range(3): box('room', 'sb_door', D + .88 + i * .64, D + 1.44 + i * .64, 1.49, 1.5, .18, .78, mat('sbdoor', '#6e4a30', .55), .01)
cyl('room', 'sb_pot', (D + 1.3, 1.75, .97), .1, .22, mat('pot', '#b85f43', .8))
for k in range(5):
    sphere('room', 'sb_leaf', (D + 1.3 + (k - 2) * .07, 1.75, 1.15 + (k % 2) * .12), .1, mat('leaf1', '#648f4f'), squash=.7)
frame_art(D + 1.4, 1.45, .8, .55, '#c9a35a')
cyl('room', 'tallpot', (D + 8.6, 1.6, .25), .22, .5, mat('tallpot', '#d6d3ca', .4), r2=.18)
for k in range(8):
    a = k / 8 * math.tau
    sphere('room', 'tallleaf', (D + 8.6 + math.cos(a) * .22, 1.6 + math.sin(a) * .1, 1.0 + (k % 3) * .18), .2 + (k % 2) * .05,
           mat('leaf2' if k % 2 else 'leaf1', '#48703d' if k % 2 else '#648f4f'), squash=.7)
planks(D, D + SEC, ['#93613a', '#8d5c36', '#9a6942'], 5)
box('floor', 'dinerug', D + 3.0, D + 6.6, -.1, 1.9, 0, .012, stripes('dinerug', '#4f6a7a', '#c9b48a', 4, .8))

# ======== 4. kitchen (38.4 – 48) ========
K = 4 * SEC
doorway(K)
kwall = mat('kwall', '#d3c4a0')
back = checker('backsplash', '#6a9a9a', '#7aaaa8', 14, .3)
KW0, KW1 = K + 4.2, K + 5.6
wall('room', K, K + SEC, WY, H, kwall, holes=[(KW0, KW1, 1.45, 2.3)])
box('room', 'splash', K, K + SEC, WY - .02, WY, .92, 1.45, back)
window(KW0, KW1, 1.45, 2.3)
crown_base(K, K + SEC)
cab = mat('cabinet', '#5f7a6a', .5)
cab2 = mat('cabinet2', '#557060', .5)
counter = mat('counter', '#c8c0b0', .3)
# lower cabinets + counter (sink under the window), stove, fridge, upper cabinets
box('room', 'lower', K + .6, K + 7.0, 1.4, 1.98, 0, .86, cab, .01)
for i in range(10):
    x = K + .66 + i * .64
    box('room', 'cabdoor', x, x + .58, 1.39, 1.4, .12, .8, cab2, .01)
    box('room', 'pull', x + .26, x + .32, 1.37, 1.39, .7, .72, brass)
box('room', 'kick', K + .6, K + 7.0, 1.45, 1.5, 0, .1, legm)
box('room', 'counter', K + .55, K + 7.05, 1.35, 1.98, .86, .92, counter, .01)
box('room', 'sink_k', K + 4.5, K + 5.3, 1.5, 1.85, .88, .925, mat('ksink', '#8a9294', .2, metal=.7))
cyl('room', 'tap', (K + 4.9, 1.9, 1.05), .02, .26, mat('chrome', '#b0b8ba', .2, metal=1))
box('room', 'stove', K + 1.6, K + 2.4, 1.36, 1.98, 0, .9, mat('stove', '#d6d3ca', .3), .01)
box('room', 'oven', K + 1.68, K + 2.32, 1.35, 1.36, .15, .62, mat('ovenglass', '#2e2e34', .2))
cyl('room', 'kettle', (K + 2.0, 1.65, 1.0), .11, .16, mat('kettle', '#c4402f', .3), r2=.07)
box('room', 'hood', K + 1.5, K + 2.5, 1.6, 2.0, 2.05, 2.3, mat('hood', '#a8b0b2', .3, metal=.5), .01)
for x0 in (K + .6, K + 2.6):
    box('room', 'upper', x0, x0 + 1.5 if x0 > K + 1 else x0 + .9, 1.7, 1.98, 1.75, 2.7, cab, .01)
box('room', 'upper2', K + 5.8, K + 7.0, 1.7, 1.98, 1.75, 2.7, cab, .01)
box('room', 'fridge', K + 7.3, K + 8.3, 1.25, 1.98, 0, 2.15, mat('fridge', '#c9c6bd', .25), .03)
box('room', 'fridge_split', K + 7.3, K + 8.3, 1.24, 1.25, 1.4, 1.42, legm)
box('room', 'fridge_h', K + 8.15, K + 8.19, 1.2, 1.24, .6, 1.3, mat('chrome', '#b0b8ba', .2, metal=1))
for i, c in enumerate(['#e0b04a', '#c4402f', '#5b7fa8']):
    box('room', 'magnet', K + 7.5 + i * .2, K + 7.6 + i * .2, 1.23, 1.24, 1.6 + (i % 2) * .15, 1.7 + (i % 2) * .15, mat('mag' + c, c))
box('room', 'drawing', K + 7.55, K + 7.95, 1.235, 1.24, 1.5, 1.85, mat('drawing', '#ece6d8'))
# water + food bowls on the floor
for i, c in enumerate(['#3f6f8a', '#c4402f']):
    cyl('room', 'dogbowl', (K + 8.7 + i * .35, 1.0, .04), .13, .08, mat('dbowl' + c, c, .4), r2=.1)
cyl('room', 'mug_k', (K + 3.2, 1.6, .97), .045, .1, mat('mugw', '#ece6d8', .3))
cyl('room', 'canister', (K + 6.3, 1.75, 1.05), .08, .26, mat('canister', '#d8c49a', .4))
cyl('room', 'canister2', (K + 6.55, 1.75, 1.02), .07, .2, mat('canister', '#d8c49a', .4))
tiles(K, K + SEC, '#a89a80', '#7a7268', 1.6, 'kfloor')

# ======== 5. mudroom with the back door (48 – 57.6) ========
M = 5 * SEC
doorway(M)
mud = mat('mudwall', '#a7ab9a')
DX0, DX1 = M + 7.4, M + 8.4           # back door; the dog door is cut into its foot
DOG0, DOG1, DOGH = M + 7.65, M + 8.15, .55
wall('room', M, LEN + 1, WY, H, mud, holes=[(DX0, DX1, 0, 2.1)])
box('room', 'beadboard', M, LEN + 1, WY - .03, WY, 0, 1.0, stripes('beadboard', '#d8d2c4', '#c4beb0', 12, .85))
box('room', 'rail_m', M, LEN + 1, WY - .06, WY, 1.0, 1.05, trim, .01)
crown_base(M, LEN + 1)
bdoor = mat('backdoor', '#3f5f7a', .5)
box('room', 'door_l', DX0, DOG0, WY - .02, WY + .02, 0, 2.1, bdoor)
box('room', 'door_r', DOG1, DX1, WY - .02, WY + .02, 0, 2.1, bdoor)
box('room', 'door_m', DOG0, DOG1, WY - .02, WY + .02, DOGH, 2.1, bdoor)
box('room', 'door_glass', DX0 + .15, DX1 - .15, WY - .03, WY - .02, 1.3, 1.95, mat('doorglass', '#b6d0dc', .1, emit=.4))
dfm = mat('dogframe', '#2e2e34', .4)        # a frame only: the flap is drawn in code, and swings to show the yard
box('room', 'dogdoor_l', DOG0 - .05, DOG0, WY - .05, WY - .02, 0, DOGH + .05, dfm)
box('room', 'dogdoor_r', DOG1, DOG1 + .05, WY - .05, WY - .02, 0, DOGH + .05, dfm)
box('room', 'dogdoor_t', DOG0 - .05, DOG1 + .05, WY - .05, WY - .02, DOGH, DOGH + .05, dfm)
box('room', 'doorcase_m', DX0 - .12, DX1 + .12, WY - .06, WY, 2.1, 2.22, trim, .01)
box('room', 'doorcase_l', DX0 - .12, DX0, WY - .06, WY, 0, 2.1, trim, .01)
box('room', 'doorcase_r', DX1, DX1 + .12, WY - .06, WY, 0, 2.1, trim, .01)
cyl('room', 'door_knob', (DX0 + .12, WY - .06, 1.0), .035, .05, brass, rot=(math.pi / 2, 0, 0))
# washer + dryer, bench with boots, coat hooks
for i, c in enumerate(['#d6d3ca', '#cfcbc0']):
    x = M + .8 + i * .75
    box('room', 'appliance', x, x + .7, 1.3, 1.95, 0, .9, mat('appl' + c, c, .3), .03)
    cyl('room', 'porthole', (x + .35, 1.29, .45), .2, .02, mat('port', '#5a6a72', .2, metal=.5), rot=(math.pi / 2, 0, 0))
box('room', 'laundry_shelf', M + .7, M + 2.4, 1.65, 1.95, 1.5, 1.54, wood)
for i in range(3):
    box('room', 'detergent', M + .85 + i * .45, M + 1.1 + i * .45, 1.7, 1.85, 1.54, 1.85, mat('det' + str(i), ['#d2612a', '#5b7fa8', '#e0b04a'][i], .4), .02)
box('room', 'bench', M + 3.6, M + 5.6, 1.5, 1.95, .42, .48, wood, .01)
for x in (M + 3.65, M + 5.5): box('room', 'bench_leg', x, x + .06, 1.55, 1.9, 0, .42, wood)
for i, c in enumerate(['#3a4a3a', '#7a4a2f', '#c4402f']):
    x = M + 3.8 + i * .6
    box('room', 'boot', x, x + .14, 1.6, 1.8, 0, .32, mat('boot' + c, c, .5), .02)
    box('room', 'boot_toe', x + .14, x + .26, 1.6, 1.8, 0, .1, mat('boot' + c, c, .5), .02)
box('room', 'hooks_m', M + 3.6, M + 5.6, WY - .05, WY, 1.75, 1.85, wood, .01)
for i, c in enumerate(['#4f5d6e', '#b8913f', '#6a7f55']):
    box('room', 'coat', M + 3.75 + i * .65, M + 4.25 + i * .65, WY - .16, WY - .06, 1.0, 1.82, mat('coat' + c, c, .9), .06)
box('room', 'basket_m', M + 6.0, M + 6.8, 1.5, 1.9, 0, .4, mat('wicker', '#a8844a', .9), .03)
tiles(M, LEN + 1, '#6f6a64', '#5f5a55', 2.5, 'slate')
box('floor', 'doormat', DX0 - .3, DX1 + .3, .3, 1.6, 0, .012, mat('doormat', '#8a6a3a', .95))

# ---------------- foreground props, in fore-strip coordinates (scroll ×1.25) ----------------
# Close to the camera and low (rows ~148–180), so they pass in front of Polly's feet but never hide
# an obstacle.
FY = -2.3
def fx(level_x):  # where to put a prop so it passes the screen near this level x
    return level_x * 1.25
pot = mat('fpot', '#a8593a', .8)
def fern(x):
    cyl('fore', 'fern_pot', (x, FY, .14), .17, .28, pot, r2=.13)
    for k in range(9):
        a = k / 9 * math.tau
        sphere('fore', f'fern{k}', (x + math.cos(a) * .2, FY + math.sin(a) * .07, .36 + abs(math.sin(a * 1.3)) * .16),
               .14, mat('fern' + str(k % 2), ['#3a6236', '#46713f'][k % 2], .9), squash=.6)
def stool(x):
    box('fore', 'stool_top', x, x + .45, FY - .2, FY + .2, .34, .4, wood, .02)
    for xx in (x + .03, x + .37): box('fore', 'stool_leg', xx, xx + .05, FY - .05, FY + .05, 0, .34, wood)
def hamper(x):
    cyl('fore', 'hamper', (x, FY, .18), .22, .36, mat('hamper', '#a8844a', .9), r2=.19)
    box('fore', 'hamper_towel', x - .24, x + .1, FY - .1, FY + .1, .33, .42, mat('towelf', '#e0b04a', .95), .04)
def boots(x):
    for i, c in enumerate(['#3a4a3a', '#3a4a3a']):
        box('fore', 'fboot', x + i * .2, x + i * .2 + .12, FY - .08, FY + .08, 0, .3, mat('boot' + c, c, .5), .02)
        box('fore', 'fboot_toe', x + i * .2 + .12, x + i * .2 + .22, FY - .08, FY + .08, 0, .09, mat('boot' + c, c, .5), .02)
def ottoman(x):
    box('fore', 'ottoman', x, x + .6, FY - .25, FY + .25, .06, .36, mat('ottoman', '#7a4a3f', .9), .05)
    for xx in (x + .04, x + .52): box('fore', 'ott_leg', xx, xx + .04, FY - .02, FY + .02, 0, .06, legm)
def bucket(x):
    cyl('fore', 'ustand', (x, FY, .17), .13, .34, mat('ustand', '#3f5f7a', .4))
    for k, c in enumerate(['#c4402f', '#2e2e34']):
        cyl('fore', 'umb', (x - .04 + k * .08, FY, .45), .025, .3, mat('umb' + c, c, .6))
# Each sits in a calm gap between obstacles (level px / 66.7), so it never covers one as she jumps it.
hamper(fx(10.35)); boots(fx(14.0)); fern(fx(19.95)); stool(fx(23.55)); ottoman(fx(29.4)); fern(fx(34.05))
stool(fx(38.7)); bucket(fx(45.7)); boots(fx(48.0)); fern(fx(54.0))

# ---------------- lights: kept low so the window light never blows out ----------------
sc = bpy.context.scene
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 1.1; sun.data.color = kit.srgb('#fff0d8'); sun.data.angle = math.radians(10)
sun.rotation_euler = (math.radians(55), math.radians(-35), math.radians(-20)); sc.collection.objects.link(sun)
kit.light_area('win_living', ((WX0 + WX1) / 2, WY + .4, 1.8), 35, 1.4, '#dff0ff')
kit.light_area('win_dining', ((DW0 + DW1) / 2, WY + .4, 1.8), 45, 2.2, '#dff0ff')
kit.light_area('win_kitchen', ((KW0 + KW1) / 2, WY + .4, 2.0), 30, 1.4, '#dff0ff')
kit.light_area('win_bath', (B + 6.7, WY + .3, 2.2), 20, 1.0, '#e6f4f4')
kit.light_area('door_back', ((DX0 + DX1) / 2, WY + .5, 1.2), 25, 1.0, '#dff0ff')
kit.light_point('lamp_glow', (Lr + 5.45, 1.5, 1.45), 25, '#ffd9a0', .2)
kit.light_point('pendant_glow', (D + 4.8, 1.3, 2.05), 30, '#ffd9a0', .2)
for i in range(6):
    kit.light_point(f'ceiling{i}', (i * SEC + SEC / 2, -1.0, 2.9), 60, '#fff3e0', 1.5)

cam = kit.setup_render(SAMPLES)
kit.frame(cam, 0, ROOM_PX)
kit.render_layer(OUT, 'room', {'room', 'floor'})
kit.frame(cam, 0, OUT_PX)
kit.render_layer(OUT, 'outside', {'outside'})
kit.frame(cam, 0, FORE_PX)
kit.render_layer(OUT, 'fore', {'fore'})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'house.blend'))
print('done')
