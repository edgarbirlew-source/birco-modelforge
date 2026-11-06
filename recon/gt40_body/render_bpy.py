"""Cycles (CPU) renders of the GT40 GLB, from orbit cameras or from the solved photo cameras.

usage: python -m recon.gt40_body.render_bpy GLB OUT_DIR JOBS.json
JOBS.json: [{"name": ..., "size": [w, h], "K": 3x3, "R": 3x3, "t": 3 (metres, vehicle frame)} | {"name", "size", "orbit": [az_deg, el_deg, dist_m]}]
"""
import sys, json, os, math
import numpy as np
import bpy
from mathutils import Matrix, Vector


def setup(glb, samples=48):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'; sc.view_settings.exposure = -1.6
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(55); sky.sun_rotation = math.radians(140); sky.sun_intensity = 0.15
    except Exception: pass
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.25
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 2.2; sun.angle = math.radians(3)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(38), 0, math.radians(140))
    # ground: shadow catcher-ish light grey plane
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); g = bpy.context.object
    mat = bpy.data.materials.new('ground'); mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Base Color'].default_value = (0.42, 0.41, 0.39, 1); bsdf.inputs['Roughness'].default_value = 0.9
    g.data.materials.append(mat)
    cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    return sc, co, g


def place_photo_camera(sc, co, job):
    w, h = job['size']; K = np.array(job['K']); R = np.array(job['R']); t = np.array(job['t'])
    C = -R.T @ t
    cam = co.data; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36.0
    cam.lens = K[0, 0] * 36.0 / w
    cam.shift_x = -(K[0, 2] - w / 2) / w; cam.shift_y = (K[1, 2] - h / 2) / w
    cam.clip_start = 0.05; cam.clip_end = 200
    right, down, fwd = R[0], R[1], R[2]
    M = np.stack([right, -down, -fwd], 1)            # blender camera axes as columns
    co.matrix_world = Matrix([[*M[0], C[0]], [*M[1], C[1]], [*M[2], C[2]], [0, 0, 0, 1]])
    sc.render.resolution_x, sc.render.resolution_y = int(w), int(h); sc.render.resolution_percentage = 100


def place_orbit(sc, co, job):
    az, el, d = job['orbit']; w, h = job['size']; tgt = Vector(job.get('target', (0, 0, 0.5)))
    a, e = math.radians(az), math.radians(el)
    co.location = tgt + Vector((d * math.cos(e) * math.cos(a), d * math.cos(e) * math.sin(a), d * math.sin(e)))
    co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
    co.data.lens = job.get('lens', 50); co.data.sensor_width = 36; co.data.shift_x = co.data.shift_y = 0
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100


def main():
    glb, out, jobs = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
    samples = int(sys.argv[4]) if len(sys.argv) > 4 else 48
    os.makedirs(out, exist_ok=True)
    sc, co, ground = setup(glb, samples)
    for j in jobs:
        (place_photo_camera if 'K' in j else place_orbit)(sc, co, j)
        if 'scale' in j: sc.render.resolution_percentage = int(100 * j['scale'])
        sc.render.filepath = os.path.join(out, j['name'] + '.png'); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
