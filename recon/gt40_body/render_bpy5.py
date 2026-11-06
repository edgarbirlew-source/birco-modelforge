"""G5 renders (Blender Cycles, CPU): render_bpy4's daylight / photo set-ups plus switchable lamps and night.

Job keys on top of render_bpy4's:
  lamps   {head, tail, brake, turn, gauges: bool}: lamp materials (glTF extras "lamp") glow; headlamps and driving
          lamps also throw spot lights forward onto the ground, tail / brake / turn lamps a small coloured light
  night   dark sky, no sun, the ground lit only by the car's own lamps
  dusk    low daylight (sky and sun at a fifth) so a lit lamp reads against the daylit car
usage: python -m recon.gt40_body.render_bpy5 GLB OUT_DIR JOBS.json SAMPLES
"""
import sys, json, os, math
import bpy
from mathutils import Vector
from .render_bpy import place_photo_camera, place_orbit
from .render_bpy4 import base_setup, world_sky, world_photo


def _bsdf(mat):
    if not mat or not mat.use_nodes: return None
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': return n
    return None


def set_lamps(lamps):
    for mat in bpy.data.materials:
        circ = mat.get('lamp')
        if circ is None: continue
        b = _bsdf(mat)
        if b is None: continue
        glow = list(mat.get('glow', [1, 1, 1])); s_on = float(mat.get('strength_on', 1.0))
        s = 0.0
        if circ == 'head' and lamps.get('head'): s = s_on
        if circ == 'tail':
            if lamps.get('brake'): s = float(mat.get('brake_strength', 4 * s_on))
            elif lamps.get('tail'): s = s_on
        if circ == 'turn' and lamps.get('turn'): s = s_on
        if circ == 'gauges' and lamps.get('gauges'): s = s_on
        b.inputs['Emission Color'].default_value = (glow[0], glow[1], glow[2], 1.0)
        b.inputs['Emission Strength'].default_value = s
        if circ == 'gauges':                        # the dial texture itself glows
            tex = b.inputs['Base Color'].links[0].from_node if b.inputs['Base Color'].links else None
            if tex is not None:
                mat.node_tree.links.new(tex.outputs[0], b.inputs['Emission Color'])


def _centre(name_prefix):
    out = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(name_prefix):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; out.append(sum(bb, Vector()) / 8.0)
    return out


def lamp_lights(lamps, sc):
    for o in [o for o in bpy.data.objects if o.name.startswith('lamplight_')]: bpy.data.objects.remove(o, do_unlink=True)
    def add(name, kind, loc, energy, col, rot=None, size=None):
        ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = col
        if kind == 'SPOT': ld.spot_size = math.radians(size or 55); ld.spot_blend = 0.45
        ld.shadow_soft_size = 0.03
        o = bpy.data.objects.new(name, ld); o.location = loc; sc.collection.objects.link(o)
        if rot is not None: o.rotation_euler = rot
    if lamps.get('head'):
        for i, p in enumerate(_centre('headlamp_bulb') + _centre('driving_lamp_bulb')):
            # spot along +x (forward), tipped 7 deg down: Blender spots shine along local -Z; -83 deg about y turns -Z to (0.99, 0, -0.12)
            add(f'lamplight_head{i}', 'SPOT', p + Vector((0.08, 0, 0)), 1400.0, (1.0, 0.95, 0.85), rot=(0.0, math.radians(-83.0), 0.0), size=52)   # local -Z -> (cos 7, 0, -sin 7)
    red = lamps.get('tail') or lamps.get('brake')
    for i, p in enumerate(_centre('taillight_bulb')):
        if red: add(f'lamplight_tail{i}', 'POINT', p + Vector((-0.12, 0, -0.03)), 18.0 if lamps.get('brake') else 4.0, (1.0, 0.05, 0.02))
        if lamps.get('turn'): add(f'lamplight_turn{i}', 'POINT', p + Vector((-0.12, 0, 0.05)), 8.0, (1.0, 0.4, 0.0))


def world_night(sc, sun):
    nt = sc.world.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (0.010, 0.013, 0.025, 1); bg.inputs[1].default_value = 0.35
    nt.links.new(bg.outputs[0], out.inputs[0]); sun.energy = 0.0
    sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -0.5


def apply_tint(sc, sun, tint):
    """White balance of the photo scene's light (sun colour and environment multiplied by `tint`), set by the
    photoreal step from the white areas of the car (roundels, lettering), like a photographer's grey card."""
    if not tint: sun.color = (1, 1, 1); return
    nt = sc.world.node_tree; bg = nt.nodes['Background']; src = bg.inputs[0].links[0].from_socket
    mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
    mul.inputs[2].default_value = (tint[0], tint[1], tint[2], 1)
    nt.links.new(src, mul.inputs[1]); nt.links.new(mul.outputs[0], bg.inputs[0]); sun.color = tuple(tint)


def main():
    glb, out, jobs = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
    samples = int(sys.argv[4]) if len(sys.argv) > 4 else 48
    plates = json.load(open(os.path.join(out, 'plates.json'))) if os.path.exists(os.path.join(out, 'plates.json')) else {}
    os.makedirs(out, exist_ok=True)
    sc, co, sun, so, ground = base_setup(glb, samples)
    # car glass lets light into the cabin: without this Cycles treats sun light through refractive glass as a caustic
    # (filtered away), so the cabin stays black behind clear glass
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(ms.material and ms.material.name in ('glass', 'glass_cover') for ms in o.material_slots):
            o.visible_shadow = False
    for j in jobs:
        photo = 'K' in j
        if photo and j['name'] in plates:
            world_photo(sc, sun, so, plates[j['name']]['plate'], plates[j['name']].get('env_strength', 1.0), plates[j['name']].get('sky_strength', 0.35), plates[j['name']].get('sun_yaw', 200.0))
            ground.is_shadow_catcher = True; sc.view_settings.exposure = plates[j['name']].get('exposure', 0.0)
            apply_tint(sc, sun, plates[j['name']].get('tint'))
        elif j.get('night'):
            world_night(sc, sun); ground.is_shadow_catcher = False; sun.color = (1, 1, 1)
        else:
            world_sky(sc, sun, so); ground.is_shadow_catcher = False; sun.color = (1, 1, 1)
            if j.get('dusk'):
                sun.energy *= 0.2; sc.world.node_tree.nodes['Background'].inputs[1].default_value *= 0.2; sc.view_settings.exposure += 1.6
        lamps = j.get('lamps', {}); set_lamps(lamps); lamp_lights(lamps, sc)
        (place_photo_camera if photo else place_orbit)(sc, co, j)
        if 'scale' in j: sc.render.resolution_percentage = int(100 * j['scale'])
        sc.cycles.samples = j.get('samples', samples)
        sc.render.filepath = os.path.join(out, j['name'] + '.png'); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
