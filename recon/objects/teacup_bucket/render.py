"""Blender renders of the teacup bucket at each photo's solved camera (incl. spin) + six views. Run with python (bpy)."""
import bpy, json, os, sys, math, mathutils, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fit as bf

rep = json.load(open(f'{HERE}/work/fit/fit.json')); OUT = f'{HERE}/out/renders'; os.makedirs(OUT, exist_ok=True)
SAMPLES = int(os.environ.get('SAMPLES', 32))


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{HERE}/out/teacup_bucket.glb')
    root = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(root)
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH':
            for p in o.data.polygons: p.use_smooth = True
            if o.parent is None: o.parent = root
    scn = bpy.context.scene
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.75, 0.78, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
    for rot, e in (((0.8, 0.1, 0.5), 2.6), ((1.1, 0, -2.4), 0.9)):
        ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; ld.angle = 0.3; lo = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo); lo.rotation_euler = rot
    bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0, 0, 0)); pl = bpy.context.active_object
    m = bpy.data.materials.new('table'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.25, 0.18, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6; pl.data.materials.append(m)
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
    scn.render.threads_mode = 'FIXED'; scn.render.threads = 3
    vt = [i.identifier for i in scn.view_settings.bl_rna.properties['view_transform'].enum_items]
    scn.view_settings.view_transform = 'AgX' if 'AgX' in vt else 'Filmic'
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); scn.collection.objects.link(co); scn.camera = co
    return scn, co, cd, root


def place(co, cd, R, C, f_px, w):
    M = mathutils.Matrix([list(R[0]), list(-R[1]), list(-R[2])]).transposed()
    co.matrix_world = mathutils.Matrix.Translation(mathutils.Vector(np.asarray(C) / 1000.0)) @ M.to_4x4()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = f_px * 36.0 / w; cd.clip_start = 0.005; cd.clip_end = 30


def render(scn, path, w, h):
    scn.render.resolution_x, scn.render.resolution_y = w, h; scn.render.resolution_percentage = 100
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    scn, co, cd, root = setup()
    # glTF import puts the mm-frame model rotated 180 deg about Z (see build.to_gltf); undo it, then apply spin
    for n, cam in rep['cams'].items():
        root.rotation_euler = (0, 0, math.pi + math.radians(cam.get('spin', 0.0)))
        R, t, C = bf.ft.look_at(cam['az'], cam['el'], cam['d'], cam['roll'], np.array([cam['tx'], cam['ty'], cam['tz']]))
        place(co, cd, R, C, cam['f'], 1000); render(scn, f'{OUT}/{n}_render.png', 1000, 750)
    root.rotation_euler = (0, 0, math.pi)
    H = rep['H_assumed_mm']; tgt = np.array([0, 0, H * 0.75])
    for name, (az, el) in {'front': (-90, 0), 'right': (0, 0), 'back': (90, 0), 'left': (180, 0), 'top': (-90, 89.9), 'persp': (-60, 25)}.items():
        R, t, C = bf.ft.look_at(az, el, 1500.0, 0, tgt)
        place(co, cd, R, C, 1500.0 * 600 / 380, 600); render(scn, f'{OUT}/view_{name}.png', 600, 600)
    print('RENDERED')
