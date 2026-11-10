"""Blender (bpy) renders of the mug GLB: each photo's solved camera, plus a 6-view sheet.
usage: python render.py            (needs out/mug_wifey.glb and work/fit/fit.json)
"""
import bpy, json, os, sys, math, mathutils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fit as ft

rep = json.load(open(f'{HERE}/work/fit/fit.json'))
OUT = f'{HERE}/out/renders'; os.makedirs(OUT, exist_ok=True)


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{HERE}/out/mug_wifey.glb')
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            for p in o.data.polygons: p.use_smooth = True
            for m in o.data.materials:
                if m and m.name.startswith('glaze'):
                    b = m.node_tree.nodes['Principled BSDF']
                    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.6; b.inputs['Coat Roughness'].default_value = 0.05
    scn = bpy.context.scene
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.8, 0.82, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
    for rot, e in (((0.8, 0.1, 0.5), 3.0), ((1.1, 0, -2.4), 1.0)):
        ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; ld.angle = 0.3; lo = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo); lo.rotation_euler = rot
    # dark counter so the white glaze reads like the photos
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 0, 0))
    pl = bpy.context.active_object; mat = bpy.data.materials.new('counter'); mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.03, 0.03, 0.035, 1)
    mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.25
    pl.data.materials.append(mat)
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 32; scn.render.threads_mode = "FIXED"; scn.render.threads = 3; scn.cycles.use_denoising = True
    scn.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scn.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); scn.collection.objects.link(co); scn.camera = co
    return scn, co, cd


def place(co, cd, R, C, f_px, w, h):
    # R rows: cam x(right), y(down), z(fwd) in mm world (Z up) -> Blender camera: -Z fwd, +Y up
    M = mathutils.Matrix([list(R[0]), list(-R[1]), list(-R[2])]).transposed()
    co.matrix_world = mathutils.Matrix.Translation(mathutils.Vector(C / 1000.0)) @ M.to_4x4()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = f_px * 36.0 / w
    cd.clip_start = 0.005; cd.clip_end = 20


def render(scn, path, w, h):
    scn.render.resolution_x, scn.render.resolution_y = w, h; scn.render.resolution_percentage = 100
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    scn, co, cd = setup()
    for n, cam in rep['cams'].items():
        R, t, C = ft.look_at(cam['az'], cam['el'], cam['d'], cam['roll'], np.array([cam['tx'], cam['ty'], cam['tz']]))
        place(co, cd, R, C, cam['f'], ft.W, ft.Hh)
        render(scn, f'{OUT}/{n}_render.png', ft.W, ft.Hh)
    # six views (ortho-ish long lens) for inspection
    H = rep['shape']['H']; tgt = np.array([10.0, 0, H / 2])
    views = {'front': (-90, 0), 'back': (90, 0), 'left': (180, 0), 'right': (0, 0), 'top': (-90, 89.9), 'persp': (-60, 25)}
    for name, (az, el) in views.items():
        d = 900.0
        R, t, C = ft.look_at(az, el, d, 0, tgt)
        place(co, cd, R, C, 900.0 * 600 / 210, 600, 600)
        render(scn, f'{OUT}/view_{name}.png', 600, 600)
    print('RENDERED')
