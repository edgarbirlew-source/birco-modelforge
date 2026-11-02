"""Render SYNTHETIC interior 'photos' of rectangular rooms with known dimensions (ground truth for photo_to_room.py).

Usage:  python3 tools/arch/render_room_photo.py [out_dir] [--samples N] [--only room_id]
Needs Blender's Python module: pip install bpy   (Cycles on CPU; no GPU needed)

Units are feet. Plan frame as in domains/arch/room.mjs: x along the south wall, y toward the north, z up; interior
faces of the walls at x=0, x=W, y=0, y=D. Offsets use 'plan-origin' (S/N walls measured along +x from the west
corner, E/W walls along +y from the south corner). These images are SYNTHETIC test renders, not photographs.
"""
import json, math, os, sys
import bpy
from mathutils import Vector, Matrix

DOOR = (3.0, 80 / 12)  # 3'-0" x 6'-8"
ROOMS = [
    dict(id='room_a', W=11, D=13, H=8.5, floor=(0.26, 0.15, 0.07), wall=(0.72, 0.70, 0.64),
         door=dict(wall='N', offset=2.0), window=dict(wall='E', offset=4.5, width=4, height=4, sill=3),
         views=['SW', 'NE']),
    dict(id='room_b', W=14, D=16, H=9, floor=(0.17, 0.17, 0.16), wall=(0.62, 0.66, 0.56),
         door=dict(wall='E', offset=9.5), window=dict(wall='N', offset=5, width=5, height=4.5, sill=2.75),
         views=['SW', 'NE']),
    dict(id='room_c', W=10, D=12, H=8, floor=(0.32, 0.20, 0.10), wall=(0.75, 0.72, 0.66),
         door=dict(wall='S', offset=1.5), window=dict(wall='W', offset=4, width=3, height=4, sill=3),
         views=['NE', 'SW']),
    # STRESS case (expected to be harder): furniture against the far walls hides parts of the floor lines, a rug, a
    # bookcase whose vertical edges compete with the corners
    dict(id='room_d_clutter', W=12, D=15, H=8, floor=(0.30, 0.19, 0.10), wall=(0.70, 0.66, 0.58), stress=True,
         door=dict(wall='N', offset=7.5), window=dict(wall='E', offset=6, width=3, height=4, sill=3),
         clutter=[((8.8, 1.0, 0, 12, 6.5, 2.7), (0.18, 0.22, 0.30)), ((1.5, 14.0, 0, 4.5, 15, 6.0), (0.35, 0.22, 0.12)),
                  ((3.0, 4.0, 0, 8.0, 10.0, 0.04), (0.45, 0.10, 0.08)), ((5.0, 6.0, 0, 7.0, 8.0, 1.5), (0.25, 0.15, 0.08))],
         views=['SW', 'NE']),
]
T = 0.45                     # wall thickness used for the render geometry (not measured by the pipeline)
EYE = 5.0                    # camera height, ft
RES = tuple(int(v * float(os.environ.get('RENDER_SCALE', '1'))) for v in (1600, 1200))
LENS, SENSOR = 12.0, 36.0    # 12 mm on a 36 mm sensor: an ultra-wide phone lens (about 113 deg horizontal)
CORNER_POS = {'SW': lambda W, D: (0.9, 0.9), 'NE': lambda W, D: (W - 0.9, D - 0.9),
              'SE': lambda W, D: (W - 0.9, 0.9), 'NW': lambda W, D: (0.9, D - 0.9)}
OPP = {'SW': 'NE', 'NE': 'SW', 'SE': 'NW', 'NW': 'SE'}


def mat(name, color, rough=0.6, noise=0.0, planks=False, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if noise or planks:
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = (*[c * (1 - noise) for c in color], 1); ramp.color_ramp.elements[1].color = (*[min(1, c * (1 + noise)) for c in color], 1)
        nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
        if planks:  # plank seams along x every 0.6 ft: a wave texture darkens a thin band
            wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'; wv.inputs['Scale'].default_value = 0.27
            wv.inputs['Distortion'].default_value = 0; nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
            mr = nt.nodes.new('ShaderNodeValToRGB'); mr.color_ramp.elements[0].position = 0.015; mr.color_ramp.elements[0].color = (0.7, 0.7, 0.7, 1)
            mr.color_ramp.elements[1].position = 0.03; mr.color_ramp.elements[1].color = (1, 1, 1, 1)
            nt.links.new(wv.outputs['Fac'], mr.inputs['Fac'])
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
            nt.links.new(ramp.outputs['Color'], mix.inputs[6]); nt.links.new(mr.outputs['Color'], mix.inputs[7])
            nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        else:
            nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 1.0
    return m


def glass():
    m = bpy.data.materials.new('glass'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED': nt.nodes.remove(n)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.85, 0.9, 0.95, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.12
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return m


def box(name, x0, y0, z0, x1, y1, z1, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.active_object; o.name = name; o.scale = (x1 - x0, y1 - y0, z1 - z0)
    bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m)
    return o


def wall_rect(side, W, D, s0, s1, z0, z1, inset0=0.0, inset1=T):
    """Box along a wall interior face from s0..s1 (plan-origin offset), pushed outward from inset0 to inset1."""
    if side == 'S': return (s0, -inset1, z0, s1, -inset0, z1)
    if side == 'N': return (s0, D + inset0, z0, s1, D + inset1, z1)
    if side == 'W': return (-inset1, s0, z0, -inset0, s1, z1)
    return (W + inset0, s0, z0, W + inset1, s1, z1)


def openings(r):
    d, w = r['door'], r['window']
    return [dict(kind='door', wall=d['wall'], offset=d['offset'], width=DOOR[0], height=DOOR[1], sill=0.0),
            dict(kind='window', wall=w['wall'], offset=w['offset'], width=w['width'], height=w['height'], sill=w['sill'])]


def build(r):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    W, D, H = r['W'], r['D'], r['H']
    m_wall = mat('wall', r['wall'], 0.85, noise=0.04); m_floor = mat('floor', r['floor'], 0.45, noise=0.15, planks=True)
    m_ceil = mat('ceil', (0.8, 0.8, 0.79), 0.9, noise=0.02); m_door = mat('door', (0.20, 0.10, 0.04), 0.5, noise=0.1)
    m_frame = mat('frame', (0.12, 0.12, 0.13), 0.4); m_knob = mat('knob', (0.7, 0.7, 0.68), 0.25); m_out = mat('ground', (0.25, 0.35, 0.18), 0.9)
    box('floor', -T, -T, -0.4, W + T, D + T, 0, m_floor)
    box('ceiling', -T, -T, H, W + T, D + T, H + 0.4, m_ceil)
    box('ground_out', -60, -60, -0.6, 60, 60, -0.5, m_out)
    ops = openings(r)
    for side in 'SNEW':
        L = W if side in 'SN' else D
        holes = sorted([o for o in ops if o['wall'] == side], key=lambda o: o['offset'])
        s = -T
        for o in holes:
            a, b, z0, z1 = o['offset'], o['offset'] + o['width'], o['sill'], o['sill'] + o['height']
            box(f'wall_{side}', *wall_rect(side, W, D, s, a, 0, H), m_wall)
            if z0 > 0: box(f'wall_{side}', *wall_rect(side, W, D, a, b, 0, z0), m_wall)
            box(f'wall_{side}', *wall_rect(side, W, D, a, b, z1, H), m_wall)
            s = b
            fw = 2 / 12
            if o['kind'] == 'door':  # closed leaf set 1/2 in behind the interior face, with a knob
                box('door', *wall_rect(side, W, D, a + 0.01, b - 0.01, 0.02, z1 - 0.01, 0.04, 0.19), m_door)
                ks = b - 0.25 if side in 'SE' else a + 0.25
                box('knob', *wall_rect(side, W, D, ks - 0.08, ks + 0.08, 3.0, 3.16, -0.2, 0.04), m_knob)
            else:  # dark frame flush with the interior face, glass in the middle
                for (p, q, u, v) in [(a, a + fw, z0, z1), (b - fw, b, z0, z1), (a, b, z0, z0 + fw), (a, b, z1 - fw, z1), ((a + b) / 2 - fw / 2, (a + b) / 2 + fw / 2, z0, z1)]:
                    box('wframe', *wall_rect(side, W, D, p, q, u, v, 0.0, 0.25), m_frame)
                box('glass', *wall_rect(side, W, D, a + fw, b - fw, z0 + fw, z1 - fw, 0.12, 0.13), glass())
        box(f'wall_{side}', *wall_rect(side, W, D, s, L + T, 0, H), m_wall)
    for i, (bx, col) in enumerate(r.get('clutter', [])): box(f'clutter{i}', *bx, mat(f'clutter{i}', col, 0.7, noise=0.08))
    # light: a ceiling panel off-centre (so the walls take different shades) and a sky world
    bpy.ops.object.light_add(type='AREA', location=(W * 0.4, D * 0.45, H - 0.05)); li = bpy.context.active_object
    li.data.size = 2.0; li.data.energy = 450
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 30)); sun = bpy.context.active_object
    sun.data.energy = 2.0; sun.rotation_euler = (math.radians(55), 0, math.radians(30))
    world = bpy.data.worlds.new('sky'); bpy.context.scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.85, 1.0, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9


def camera(r, corner):
    W, D, H = r['W'], r['D'], r['H']
    cx, cy = CORNER_POS[corner](W, D)
    # aim at the bisector of the two far side corners so that both far walls are in frame end to end
    far = {'SW': [(W, 0), (0, D)], 'NE': [(0, D), (W, 0)], 'SE': [(0, 0), (W, D)], 'NW': [(W, D), (0, 0)]}[corner]
    a1 = math.atan2(far[0][1] - cy, far[0][0] - cx); a2 = math.atan2(far[1][1] - cy, far[1][0] - cx)
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi; yaw = a1 + da / 2
    pitch, roll = math.radians(-3.0), math.radians(0.8)
    fwd = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
    q = fwd.to_track_quat('-Z', 'Y') @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()
    bpy.ops.object.camera_add(location=(cx, cy, EYE)); cam = bpy.context.active_object
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
    cam.data.lens = LENS; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = SENSOR
    bpy.context.scene.camera = cam
    return dict(corner=corner, location_ft=[cx, cy, EYE], yaw_deg=math.degrees(yaw), pitch_deg=math.degrees(pitch), roll_deg=math.degrees(roll),
                lens_mm=LENS, sensor_mm=SENSOR, f_px=LENS / SENSOR * RES[0], resolution=list(RES),
                spread_deg=abs(math.degrees(da)))


def render(out, samples, only):
    os.makedirs(out, exist_ok=True)
    gt = dict(schema='birco-photo-gt-0.1', SYNTHETIC=True,
              note='SYNTHETIC test renders made with Blender Cycles by tools/arch/render_room_photo.py, saved as JPEG quality 90. Not photographs of real rooms.',
              units='ft', frame='ppm-plan-ft', offset_ref='plan-origin', door_size_ft=list(DOOR), rooms=[])
    prev = os.path.join(out, 'ground_truth.json')
    if only and os.path.exists(prev): gt = json.load(open(prev))
    for r in ROOMS:
        if only and r['id'] != only: continue
        entry = dict(id=r['id'], W=r['W'], D=r['D'], H=r['H'], stress=bool(r.get('stress')), openings=openings(r), views=[])
        for corner in r['views']:
            build(r); cam = camera(r, corner)
            sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
            sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
            sc.view_settings.view_transform = 'AgX' if 'AgX' in [v.identifier for v in type(sc.view_settings).bl_rna.properties['view_transform'].enum_items] else 'Filmic'
            sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90   # phones save JPEG
            fn = f"SYNTHETIC_{r['id']}_{corner}.jpg"; sc.render.filepath = os.path.join(out, fn)
            bpy.ops.render.render(write_still=True)
            entry['views'].append(dict(file=fn, **cam)); print('rendered', fn, flush=True)
        gt['rooms'] = [x for x in gt['rooms'] if x['id'] != r['id']] + [entry]
    gt['rooms'].sort(key=lambda x: x['id'])
    json.dump(gt, open(prev, 'w'), indent=1)


if __name__ == '__main__':
    args = sys.argv[1:]
    samples = int(args[args.index('--samples') + 1]) if '--samples' in args else 48
    only = args[args.index('--only') + 1] if '--only' in args else None
    pos = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] not in ('--samples', '--only'))]
    render(pos[0] if pos else os.path.join(os.path.dirname(__file__), '..', '..', 'fixtures', 'arch_photos'), samples, only)
