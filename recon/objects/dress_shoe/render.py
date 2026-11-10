"""Blender renders of the shoe at every photo's solved camera + six views (python with bpy)."""
import bpy, json, os, sys, math, mathutils, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shoefit as sf

rep = json.load(open(f'{HERE}/work/last/last.json' if os.environ.get('BODY', 'last') == 'last' else f'{HERE}/work/fit/fit.json')); info = json.load(open(f'{HERE}/out/dress_shoe.json'))
OUT = f'{HERE}/out/renders'; os.makedirs(OUT, exist_ok=True); SAMPLES = int(os.environ.get('SAMPLES', 24))
centre = np.array(rep['centre'])


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{HERE}/out/dress_shoe.glb')
    root = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(root)
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH':
            for p in o.data.polygons: p.use_smooth = True
            if o.parent is None: o.parent = root
    # glTF (built from the mm frame: +offset, *k, axes) -> back to the fitting frame, in metres, so photo cameras apply
    k = info['scale_to_assumed']; off = mathutils.Vector(info['offset_mm']) / 1000.0
    Rf = mathutils.Matrix(info['frame_R']).transposed().to_4x4(); org = mathutils.Vector(info['frame_origin']) / 1000.0
    root.matrix_world = mathutils.Matrix.Translation(org) @ Rf @ mathutils.Matrix.Translation(-off) @ mathutils.Matrix.Scale(1.0 / k, 4) @ mathutils.Matrix.Rotation(-math.pi / 2, 4, 'Z')
    scn = bpy.context.scene
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.35, 0.35, 0.37, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
    for rot, e in (((0.8, 0.1, 0.5), 2.8), ((1.1, 0, -2.4), 1.0), ((2.6, 0, 1.0), 0.6)):
        ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; ld.angle = 0.3; lo = bpy.data.objects.new('s', ld); scn.collection.objects.link(lo); lo.rotation_euler = rot
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
    scn.render.threads_mode = 'FIXED'; scn.render.threads = 3; scn.render.film_transparent = True
    vt = [i.identifier for i in scn.view_settings.bl_rna.properties['view_transform'].enum_items]
    scn.view_settings.view_transform = 'AgX' if 'AgX' in vt else 'Filmic'
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); scn.collection.objects.link(co); scn.camera = co
    return scn, co, cd


def place(co, cd, R, C, f_px, w):
    M = mathutils.Matrix([list(R[0]), list(-R[1]), list(-R[2])]).transposed()
    co.matrix_world = mathutils.Matrix.Translation(mathutils.Vector(np.asarray(C) / 1000.0)) @ M.to_4x4()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = f_px * 36.0 / w; cd.clip_start = 0.005; cd.clip_end = 30


def render(scn, path, w, h):
    scn.render.resolution_x, scn.render.resolution_y = w, h; scn.render.resolution_percentage = 100
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    scn, co, cd = setup()
    only = os.environ.get('ONLY')
    for n, cam in rep['cams'].items():
        if only and n not in only.split(','): continue
        R, C = sf.cam_RC(cam, centre); place(co, cd, R, C, cam['f'], sf.W); render(scn, f'{OUT}/{n}_render.png', sf.W, sf.H)
    if not only:
        for name, (az, el) in {'outer': (-90, 5), 'inner': (90, 5), 'front': (0, 10), 'back': (180, 10), 'top': (-90, 85), 'persp': (-50, 30)}.items():
            cam = dict(az=az, el=el, roll=0, d=1100.0, a=0, b=0, f=1500.0)
            R, C = sf.cam_RC(cam, centre); place(co, cd, R, C, 1500.0, 600); render(scn, f'{OUT}/view_{name}.png', 600, 600)
    print('RENDERED')
