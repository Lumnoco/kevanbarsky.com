"""Pilot A: Polly level 1 living room, modelled in Blender and rendered as pixel layers.

blender -b -P living_room.py -- OUTDIR
Writes OUTDIR/raw_<layer>.png (RGBA) and OUTDIR/idx_<layer>.exr (object index) for:
  outside (seen through the window), room (wall + furniture), floor, fore (foreground props).
Metres; X along the level, Y depth (camera at -Y looking +Y), Z up. Playfield (where Polly runs) is Y=0.
"""
import bpy, math, random, sys, os
from mathutils import Vector

OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)
random.seed(7)
W_PX, H_PX, PX = 640, 180, 0.015          # 1 px = 1.5 cm
WIDTH = W_PX * PX                          # 9.6 m of level

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
cols = {}
for name in ('outside', 'room', 'floor', 'fore'):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); cols[name] = c

_idx = [0]
def mat(name, rgb, rough=0.8, emit=0.0, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1)
        b.inputs['Emission Strength'].default_value = emit
    return m

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def box(col, name, x0, x1, y0, y1, z0, z1, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object; o.name = name
    o.scale = ((x1 - x0), (y1 - y0), (z1 - z0))
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = bevel; bv.segments = 2
    o.data.materials.append(m)
    _idx[0] += 1; o.pass_index = _idx[0]
    for c in o.users_collection: c.objects.unlink(o)
    cols[col].objects.link(o)
    return o

def sphere(col, name, loc, r, m, sub=2, squash=1.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale.z = squash
    o.data.materials.append(m)
    _idx[0] += 1; o.pass_index = _idx[0]
    for c in o.users_collection: c.objects.unlink(o)
    cols[col].objects.link(o)
    return o

def cyl(col, name, loc, r, h, m, verts=16, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc)
    o = bpy.context.active_object; o.name = name
    o.data.materials.append(m)
    _idx[0] += 1; o.pass_index = _idx[0]
    for c in o.users_collection: c.objects.unlink(o)
    cols[col].objects.link(o)
    return o

# ---------------- outside (through the window) ----------------
box('outside', 'sky', -2, WIDTH + 2, 7, 7.1, -1, 6, mat('sky', srgb('#a9d2e8'), emit=1.2))
for i in range(14):
    x = -1 + i * 0.9 + random.uniform(-.2, .2)
    sphere('outside', f'tree{i}', (x, 5.5, 1.6 + random.uniform(-.2, .5)), random.uniform(.6, .9),
           mat(f'leaf{i%3}', srgb(['#5f8a4c', '#6f9a56', '#507a43'][i % 3]), 0.9), sub=2)
for i in range(30):
    box('outside', f'fence{i}', -1 + i * 0.4, -1 + i * 0.4 + 0.3, 4.5, 4.55, 0, 1.2, mat('fence', srgb('#c9b08a')))
box('outside', 'lawn', -2, WIDTH + 2, 3, 6, -0.2, 0.05, mat('lawn', srgb('#7da15a')))

# ---------------- room: back wall with a window hole ----------------
WY = 2.0
wall = mat('wallpaper', srgb('#e6c79a'))
# wallpaper stripes via a wave texture
nt = wall.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
wave = nt.nodes.new('ShaderNodeTexWave'); wave.inputs['Scale'].default_value = 1.2
wave.bands_direction = 'X'; geo = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(geo.outputs['Position'], wave.inputs['Vector'])
wave.inputs['Distortion'].default_value = 0.0
wave.wave_profile = 'SAW' if 'SAW' in [i.identifier for i in wave.bl_rna.properties['wave_profile'].enum_items] else wave.wave_profile
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (*srgb('#d9b783'), 1); ramp.color_ramp.elements[1].color = (*srgb('#ecd2a8'), 1)
ramp.color_ramp.interpolation = 'CONSTANT'; ramp.color_ramp.elements[1].position = 0.35
nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])

WX0, WX1, WZ0, WZ1 = 0.9, 2.3, 1.05, 2.15
box('room', 'wall_l', -1, WX0, WY, WY + .1, 0, 3.2, wall)
box('room', 'wall_r', WX1, WIDTH + 1, WY, WY + .1, 0, 3.2, wall)
box('room', 'wall_b', WX0, WX1, WY, WY + .1, 0, WZ0, wall)
box('room', 'wall_t', WX0, WX1, WY, WY + .1, WZ1, 3.2, wall)
trim = mat('trim', srgb('#f7efe0'), 0.5)
for (a, c, d, e) in [(WX0 - .08, WX0, WZ0 - .08, WZ1 + .08), (WX1, WX1 + .08, WZ0 - .08, WZ1 + .08),
                     (WX0 - .08, WX1 + .08, WZ1, WZ1 + .08), (WX0 - .15, WX1 + .15, WZ0 - .1, WZ0)]:
    box('room', 'wframe', a, c, WY - .06, WY, d, e, trim, .01)
box('room', 'mullion_v', (WX0 + WX1) / 2 - .025, (WX0 + WX1) / 2 + .025, WY - .03, WY, WZ0, WZ1, trim)
box('room', 'mullion_h', WX0, WX1, WY - .03, WY, (WZ0 + WZ1) / 2 - .025, (WZ0 + WZ1) / 2 + .025, trim)
# curtains
cur = mat('curtain', srgb('#c96a4a'), 0.95)
for side, x in (('l', WX0 - .45), ('r', WX1 + .1)):
    for k in range(4):
        box('room', f'curtain_{side}{k}', x + k * .09, x + k * .09 + .08, WY - .12 - (k % 2) * .03, WY - .08, 0.95, 2.35, cur, .02)
box('room', 'rod', WX0 - .55, WX1 + .55, WY - .14, WY - .1, 2.35, 2.38, mat('brass', srgb('#b8913f'), .3, metal=1))

# wainscot + baseboard + crown
wood = mat('wainscot', srgb('#b98a5a'), 0.6)
box('room', 'wainscot', -1, WIDTH + 1, WY - .03, WY, 0, .85, wood)
for i in range(int((WIDTH + 2) / .6)):
    x = -1 + i * .6
    box('room', f'panel{i}', x + .06, x + .54, WY - .05, WY - .03, .14, .74, mat('panel', srgb('#a87a4c'), .6), .008)
box('room', 'chair_rail', -1, WIDTH + 1, WY - .06, WY, .85, .9, trim, .01)
box('room', 'baseboard', -1, WIDTH + 1, WY - .06, WY, 0, .12, trim, .01)
box('room', 'crown', -1, WIDTH + 1, WY - .08, WY, 2.95, 3.05, trim, .01)

# picture frames + clock
frame = mat('frame', srgb('#4a3426'), .5)
for (x, z, w, h, art) in [(3.0, 1.35, .7, .5, '#6f93a6'), (3.85, 1.45, .35, .45, '#d9a07e'), (6.4, 1.4, .55, .42, '#7f9a63')]:
    box('room', 'frame', x, x + w, WY - .04, WY, z, z + h, frame, .01)
    box('room', 'art', x + .05, x + w - .05, WY - .045, WY - .04, z + .05, z + h - .05, mat('art' + art, srgb(art)))
    box('room', 'art_hill', x + .05, x + w - .05, WY - .046, WY - .045, z + .05, z + h * .45, mat('arth' + art, srgb(art), .9))
cyl('room', 'clock', (5.2, WY - .03, 2.05), .17, .04, frame).rotation_euler.x = math.pi / 2
cyl('room', 'clockface', (5.2, WY - .055, 2.05), .14, .02, trim).rotation_euler.x = math.pi / 2

# gray couch (from the photos)
fab, fab2, legm = mat('couch', srgb('#86948f'), .95), mat('couch_cush', srgb('#97a5a0'), .95), mat('legs', srgb('#2e2620'), .5)
CX0, CX1 = 2.7, 5.0
box('room', 'couch_base', CX0, CX1, 1.0, 1.9, .12, .42, fab, .04)
box('room', 'couch_back', CX0, CX1, 1.65, 1.95, .42, .95, fab, .06)
box('room', 'arm_l', CX0 - .05, CX0 + .2, 1.0, 1.95, .12, .65, fab, .06)
box('room', 'arm_r', CX1 - .2, CX1 + .05, 1.0, 1.95, .12, .65, fab, .06)
n = 3; cw = (CX1 - CX0 - .4) / n
for i in range(n):
    x = CX0 + .2 + i * cw
    box('room', f'seat{i}', x + .01, x + cw - .01, 1.02, 1.68, .42, .56, fab2, .05)
    box('room', f'backc{i}', x + .02, x + cw - .02, 1.5, 1.68, .56, .9, fab2, .06)
for x in (CX0 + .05, CX1 - .1):
    box('room', 'couch_leg', x, x + .05, 1.05, 1.1, 0, .12, legm)
for i, colr in enumerate(['#d2612a', '#e8d3a6']):
    box('room', f'pillow{i}', CX0 + .25 + i * 1.5, CX0 + .6 + i * 1.5, 1.45, 1.55, .56, .86, mat('pil' + colr, srgb(colr), .95), .06)
# blanket draped on the arm
box('room', 'blanket', CX1 - .25, CX1 + .07, 0.98, 1.6, .3, .68, mat('blanket', srgb('#efe9df'), .95), .05)

# floor lamp
cyl('room', 'lamp_pole', (5.45, 1.6, .8), .015, 1.6, mat('brass', srgb('#b8913f')))
cyl('room', 'lamp_base', (5.45, 1.6, .02), .15, .04, mat('brass', srgb('#b8913f')))
cyl('room', 'lamp_shade', (5.45, 1.6, 1.6), .26, .32, mat('shade', srgb('#f6e3b8'), emit=2.5), r2=.17)

# tan leather chair (from the photos)
lea, lea2 = mat('leather', srgb('#b5773d'), .45), mat('leather_hi', srgb('#c98d4f'), .4)
LX0, LX1 = 5.9, 6.9
box('room', 'chair_base', LX0, LX1, 1.0, 1.85, .14, .45, lea, .05)
box('room', 'chair_back', LX0 + .05, LX1 - .05, 1.55, 1.9, .45, 1.15, lea, .08)
box('room', 'chair_arm_l', LX0 - .06, LX0 + .14, 1.0, 1.85, .14, .7, lea2, .07)
box('room', 'chair_arm_r', LX1 - .14, LX1 + .06, 1.0, 1.85, .14, .7, lea2, .07)
box('room', 'chair_seat', LX0 + .14, LX1 - .14, 1.03, 1.6, .45, .58, lea2, .05)
for x in (LX0 + .05, LX1 - .1):
    box('room', 'chair_leg', x, x + .05, 1.1, 1.15, 0, .14, legm)

# bookshelf full of books
shelf = mat('shelf', srgb('#7a5236'), .6)
SX0, SX1 = 7.6, 8.8
box('room', 'shelf_back', SX0, SX1, 1.85, 1.9, 0, 2.0, shelf)
for x in (SX0, SX1 - .04):
    box('room', 'shelf_side', x, x + .04, 1.55, 1.9, 0, 2.0, shelf)
bookc = ['#8c3b3b', '#2f5d7c', '#d6b45a', '#46704a', '#e8e2d4', '#5b4a7a', '#c4612f', '#2e2e34']
for s in range(5):
    z = .05 + s * .39
    box('room', f'shelf{s}', SX0, SX1, 1.55, 1.9, z - .03, z, shelf)
    x = SX0 + .05
    while x < SX1 - .12:
        w = random.uniform(.03, .07); h = random.uniform(.2, .32)
        if random.random() < .12:
            x += .08; continue
        box('room', 'book', x, x + w, 1.6, 1.84, z, z + h, mat('book' + str(random.randrange(8)), srgb(random.choice(bookc)), .7))
        x += w + .005
sphere('room', 'shelf_plant', (SX0 + .3, 1.7, 2.12), .16, mat('leaf0', srgb('#5f8a4c')), squash=.8)
cyl('room', 'shelf_pot', (SX0 + .3, 1.7, 2.04), .08, .1, mat('pot', srgb('#c96a4a'), .8))

# side table + mug + dog bed
box('room', 'table_top', 7.05, 7.45, 1.4, 1.8, .55, .59, shelf, .01)
box('room', 'table_leg', 7.22, 7.28, 1.55, 1.65, 0, .55, shelf)
cyl('room', 'mug', (7.2, 1.6, .64), .04, .09, mat('mugw', srgb('#f4f1ea'), .3))
box('room', 'dogbed', 1.0, 1.9, 1.2, 1.9, 0, .16, mat('dogbed', srgb('#7c8fa8'), .95), .07)
box('room', 'dogbed_in', 1.1, 1.8, 1.3, 1.8, .1, .18, mat('dogbed_in', srgb('#ebe2d0'), .95), .06)

# ---------------- floor: planks + rug ----------------
for row in range(14):
    y0 = -2.5 + row * .32
    x = -1 - random.uniform(0, 1)
    while x < WIDTH + 1:
        L = random.uniform(.9, 1.6)
        tone = random.choice(['#a06e40', '#9a683b', '#a8774a', '#93613a'])
        box('floor', 'plank', x + .004, x + L - .004, y0 + .004, y0 + .32 - .004, -.02, 0, mat('plank' + tone, srgb(tone), .55))
        x += L
box('floor', 'gaps', -2, WIDTH + 2, -2.6, 2.0, -.03, -.021, mat('gap', srgb('#4a2f1a')))
rug = mat('rug', srgb('#8c3f3a'), .95)
nt = rug.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
chk = nt.nodes.new('ShaderNodeTexChecker'); chk.inputs['Scale'].default_value = 18
chk.inputs['Color1'].default_value = (*srgb('#8c3f3a'), 1); chk.inputs['Color2'].default_value = (*srgb('#a65a47'), 1)
nt.links.new(chk.outputs['Color'], b.inputs['Base Color'])
box('floor', 'rug', 2.4, 5.4, -.2, 1.3, 0, .012, rug)
box('floor', 'rug_border', 2.35, 5.45, -.25, 1.35, 0, .008, mat('rugb', srgb('#e2cfa4'), .95))

# ---------------- foreground props (in front of the playfield) ----------------
FY = -1.0
pot = mat('fpot', srgb('#b8643f'), .8)
cyl('fore', 'fern_pot', (4.3, FY, .22), .24, .44, pot, r2=.19)
for k in range(9):
    a = k / 9 * math.tau
    sphere('fore', f'fern{k}', (4.3 + math.cos(a) * .28, FY + math.sin(a) * .1, .6 + abs(math.sin(a * 1.3)) * .35),
           .2, mat('fern' + str(k % 2), srgb(['#3f6b3a', '#4f7d45'][k % 2]), .9), squash=.6)
box('fore', 'stool_top', 8.6, 9.1, FY - .2, FY + .2, .62, .68, shelf, .02)
for x in (8.63, 9.02):
    box('fore', 'stool_leg', x, x + .05, FY - .05, FY + .05, 0, .62, shelf)

# ---------------- camera + lights ----------------
cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'; cam_d.ortho_scale = WIDTH
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
TILT = math.radians(10)
cam.rotation_euler = (math.pi / 2 - TILT, 0, 0)
cam.location = (WIDTH / 2, -8, 1.5)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W_PX, H_PX, 100
# put the playfield floor line (Y=0, Z=0) at pixel row 150 from the top
from bpy_extras.object_utils import world_to_camera_view
for _ in range(4):
    bpy.context.view_layer.update()
    v = world_to_camera_view(sc, cam, Vector((WIDTH / 2, 0, 0)))
    target = 1 - 150 / H_PX
    cam.location.z += (v.y - target) * (WIDTH * H_PX / W_PX) / math.cos(TILT)

sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 2.0; sun.data.color = srgb('#fff0d8'); sun.data.angle = math.radians(8)
sun.rotation_euler = (math.radians(55), math.radians(-35), math.radians(-20)); sc.collection.objects.link(sun)
win = bpy.data.objects.new('winlight', bpy.data.lights.new('winlight', 'AREA'))
win.data.energy = 90; win.data.size = 1.4; win.data.color = srgb('#dff0ff')
win.location = ((WX0 + WX1) / 2, WY + .4, 1.8); win.rotation_euler = (math.radians(-80), 0, 0); sc.collection.objects.link(win)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (*srgb('#8fa3c0'), 1); bg.inputs['Strength'].default_value = 0.5

# ---------------- render settings ----------------
try: sc.render.engine = 'CYCLES'
except TypeError as e: print('engine', e)
sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.cycles.filter_width = 0.01           # no anti-aliasing blur: crisp pixels
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
vl = bpy.context.view_layer
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'

# 3 parallax layers: outside (through the window), room (wall + furniture + floor), fore
LAYERS = {'outside': {'outside'}, 'room': {'room', 'floor'}, 'fore': {'fore'}}
for layer, members in LAYERS.items():
    for name in cols:
        vl.layer_collection.children[name].exclude = name not in members
    sc.render.filepath = os.path.join(OUT, f'raw_{layer}.png')
    bpy.ops.render.render(write_still=True)
    print('rendered', layer)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'living_room.blend'))
print('done')
