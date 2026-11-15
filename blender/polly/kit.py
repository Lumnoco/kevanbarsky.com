"""Shared helpers for Polly's level sets (KEV-431): materials, primitives, camera and layer renders.

Units are metres. X runs along the level, Y is depth (camera at -Y looking +Y), Z is up, and the
playfield (where Polly runs) is Y=0. 1 px = 1.5 cm, and the floor line Y=0, Z=0 lands on pixel row 150.
"""
import bpy, math, os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

PX = 0.015
H_PX = 180
FLOOR_ROW = 150
TILT = math.radians(10)

cols = {}
_idx = [0]


def reset(layers):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cols.clear()
    for name in layers:
        c = bpy.data.collections.new(name); sc.collection.children.link(c); cols[name] = c
    return sc


def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, hexrgb, rough=0.8, emit=0.0, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    rgb = srgb(hexrgb)
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1)
        b.inputs['Emission Strength'].default_value = emit
    return m


def checker(name, a, b2, scale, rough=0.6):
    """A tiled material (floor tiles, wall tiles) from Blender's checker texture."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, a, rough)
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    chk = nt.nodes.new('ShaderNodeTexChecker'); chk.inputs['Scale'].default_value = scale
    geo = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(geo.outputs['Position'], chk.inputs['Vector'])
    chk.inputs['Color1'].default_value = (*srgb(a), 1); chk.inputs['Color2'].default_value = (*srgb(b2), 1)
    nt.links.new(chk.outputs['Color'], b.inputs['Base Color'])
    return m


def stripes(name, a, b2, scale, frac=0.35):
    """Vertical wallpaper stripes."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, a)
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    wave = nt.nodes.new('ShaderNodeTexWave'); wave.inputs['Scale'].default_value = scale
    wave.bands_direction = 'X'; geo = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(geo.outputs['Position'], wave.inputs['Vector'])
    wave.inputs['Distortion'].default_value = 0.0
    profiles = [i.identifier for i in wave.bl_rna.properties['wave_profile'].enum_items]
    if 'SAW' in profiles: wave.wave_profile = 'SAW'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*srgb(a), 1); ramp.color_ramp.elements[1].color = (*srgb(b2), 1)
    ramp.color_ramp.interpolation = 'CONSTANT'; ramp.color_ramp.elements[1].position = frac
    nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m


def _place(o, col, m):
    o.data.materials.append(m)
    _idx[0] += 1; o.pass_index = _idx[0]
    for c in o.users_collection: c.objects.unlink(o)
    cols[col].objects.link(o)
    return o


def box(col, name, x0, x1, y0, y1, z0, z1, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object; o.name = name
    o.scale = ((x1 - x0), (y1 - y0), (z1 - z0))
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = bevel; bv.segments = 2
    return _place(o, col, m)


def sphere(col, name, loc, r, m, sub=2, squash=1.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale.z = squash
    return _place(o, col, m)


def cyl(col, name, loc, r, h, m, verts=16, r2=None, rot=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc)
    o = bpy.context.active_object; o.name = name
    if rot: o.rotation_euler = rot
    return _place(o, col, m)


def wall(col, x0, x1, y, z1, m, holes=(), thick=0.1):
    """A back wall from x0 to x1 with rectangular holes [(hx0, hx1, hz0, hz1)] cut out (windows, doors)."""
    x = x0
    for (hx0, hx1, hz0, hz1) in sorted(holes):
        if hx0 > x: box(col, 'wall', x, hx0, y, y + thick, 0, z1, m)
        if hz0 > 0: box(col, 'wall_b', hx0, hx1, y, y + thick, 0, hz0, m)
        if hz1 < z1: box(col, 'wall_t', hx0, hx1, y, y + thick, hz1, z1, m)
        x = hx1
    if x < x1: box(col, 'wall', x, x1, y, y + thick, 0, z1, m)


def light_area(name, loc, energy, size, hexrgb, rot=(math.radians(-80), 0, 0)):
    o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA'))
    o.data.energy = energy; o.data.size = size; o.data.color = srgb(hexrgb)
    o.location = loc; o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o)
    return o


def light_point(name, loc, energy, hexrgb, radius=0.1):
    o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'POINT'))
    o.data.energy = energy; o.data.color = srgb(hexrgb); o.data.shadow_soft_size = radius
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    return o


def setup_render(samples=64, world='#8fa3c0', world_strength=0.45):
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
    cam.rotation_euler = (math.pi / 2 - TILT, 0, 0)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (*srgb(world), 1); bg.inputs['Strength'].default_value = world_strength
    try: sc.render.engine = 'CYCLES'
    except TypeError as e: print('engine', e)
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.filter_width = 0.01            # no anti-aliasing blur: crisp pixels
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.resolution_y, sc.render.resolution_percentage = H_PX, 100
    return cam


def frame(cam, x0, w_px):
    """Point the camera at a strip starting at level x0 (metres), w_px pixels wide, floor on row 150."""
    sc = bpy.context.scene
    width = w_px * PX
    cam.data.ortho_scale = width
    sc.render.resolution_x = w_px
    cam.location = (x0 + width / 2, -8, 1.5)
    for _ in range(4):
        bpy.context.view_layer.update()
        v = world_to_camera_view(sc, cam, Vector((x0 + width / 2, 0, 0)))
        target = 1 - FLOOR_ROW / H_PX
        cam.location.z += (v.y - target) * (width * H_PX / w_px) / math.cos(TILT)


def render_layer(out, layer, members):
    sc = bpy.context.scene; vl = bpy.context.view_layer
    for name in cols:
        vl.layer_collection.children[name].exclude = name not in members
    sc.render.filepath = os.path.join(out, f'raw_{layer}.png')
    bpy.ops.render.render(write_still=True)
    print('rendered', layer, sc.render.resolution_x)
