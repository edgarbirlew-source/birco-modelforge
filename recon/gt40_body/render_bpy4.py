"""G4 photoreal renders (Blender Cycles, CPU).

Two lighting set-ups:
  * orbit / close-up jobs: physical sky (Nishita) + sun, concrete ground, Standard view transform (sRGB, like the photos).
  * photo jobs ("light the car with the owner's own photo scene"): the photo with the car painted out (OpenCV
    inpainting of the dilated vehicle mask) becomes both the background plate and the environment light
    (equirectangular, so the reflections in the paint and glass carry the photo's colours: trees, house, driveway)
    from the horizon down, a daylight sky dome above 25 deg, plus a sun; the ground is a shadow catcher so the car casts soft shadows onto the photo's ground.
    The car is rendered with a transparent film and laid over the plate. Exposure is matched to the photo first
    with a quick low-sample render (the paint's median brightness), as a photographer matches exposure.

usage: python -m recon.gt40_body.render_bpy4 GLB OUT_DIR JOBS.json SAMPLES [PHOTO_DIR REPORT_JSON]
"""
import sys, json, os, math
import numpy as np
import bpy
from mathutils import Matrix, Vector
from .render_bpy import place_photo_camera, place_orbit


def base_setup(glb, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8; sc.cycles.glossy_bounces = 4
    try: sc.view_settings.view_transform = 'AgX'
    except Exception: sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'None'
    cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    sun = bpy.data.lights.new('sun', 'SUN'); sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0)); g = bpy.context.object
    mat = bpy.data.materials.new('ground'); mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Base Color'].default_value = (0.30, 0.29, 0.27, 1); bsdf.inputs['Roughness'].default_value = 0.85
    g.data.materials.append(mat)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    return sc, co, sun, so, g


def world_sky(sc, sun, so):
    nt = sc.world.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(52); sky.sun_rotation = math.radians(135); sky.sun_intensity = 0.0
    except Exception: pass
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = 0.55
    sun.energy = 2.2; sun.angle = math.radians(1.5); so.rotation_euler = (math.radians(38), 0, math.radians(135 + 90))
    sc.render.film_transparent = False
    # Standard (display sRGB) like the owner photos: AgX rolls bright saturated paint (Gulf blue, orange) off to pastel
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = -2.7
    gm = bpy.data.materials.get('ground')
    if gm: gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.19, 0.18, 1)


def world_photo(sc, sun, so, plate_path, strength=1.0, sky_strength=0.35, sun_yaw=200.0):
    """Environment = the photo plate around the horizon and below (so reflections carry the photo's colours) and a
    daylight sky dome above 25 deg elevation (the photos are taken outdoors in daylight: the open sky is what lights
    the top of the car; the plate's top rows are trees and house fronts, not the sky)."""
    nt = sc.world.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(plate_path)
    sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(76); sky.sun_rotation = math.radians(200); sky.sun_intensity = 0.0
    except Exception: pass
    skym = nt.nodes.new('ShaderNodeMixRGB'); skym.blend_type = 'MULTIPLY'; skym.inputs[0].default_value = 1.0
    skym.inputs[2].default_value = (sky_strength, sky_strength, sky_strength, 1)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = math.sin(math.radians(12)); mr.inputs['From Max'].default_value = math.sin(math.radians(25))
    mix = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(sky.outputs[0], skym.inputs[1]); nt.links.new(mr.outputs[0], mix.inputs[0])
    nt.links.new(env.outputs[0], mix.inputs[1]); nt.links.new(skym.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = strength
    sun.energy = 2.6; sun.angle = math.radians(6); so.rotation_euler = (math.radians(14), 0, math.radians(sun_yaw))   # high, soft sun: the photos' car shadows fall straight under it
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'          # the photos are display-referred sRGB: match them 1:1


def main():
    glb, out, jobs = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
    samples = int(sys.argv[4]) if len(sys.argv) > 4 else 48
    plates = json.load(open(os.path.join(out, 'plates.json'))) if os.path.exists(os.path.join(out, 'plates.json')) else {}
    os.makedirs(out, exist_ok=True)
    sc, co, sun, so, ground = base_setup(glb, samples)
    for j in jobs:
        photo = 'K' in j
        if photo and j['name'] in plates:
            world_photo(sc, sun, so, plates[j['name']]['plate'], plates[j['name']].get('env_strength', 1.0), plates[j['name']].get('sky_strength', 0.35), plates[j['name']].get('sun_yaw', 200.0))
            ground.is_shadow_catcher = True
            sc.view_settings.exposure = plates[j['name']].get('exposure', 0.0)
        else:
            world_sky(sc, sun, so); ground.is_shadow_catcher = False
        (place_photo_camera if photo else place_orbit)(sc, co, j)
        if 'scale' in j: sc.render.resolution_percentage = int(100 * j['scale'])
        sc.cycles.samples = j.get('samples', samples)
        sc.render.filepath = os.path.join(out, j['name'] + '.png'); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
