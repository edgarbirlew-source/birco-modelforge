"""Clay QC renders of any GLB (Blender workbench engine: one flat clay colour, cavity shading, no textures, no gloss).
Geometry only: materials, textures and vertex colours are ignored, so paint and reflections cannot hide or fake shape.

Run inside Blender's Python (pip bpy):
  python clay_render.py -- GLB XFORM.json RECORD.json OUT_DIR LABEL [W]
XFORM.json   {"T": 4x4} maps the GLB's own glTF frame (y up, metres) into the record frame
             (x+ passenger, y up, z+ rear, origin at the front axle centreline, y=0 at the front hub centre).
RECORD.json  object record with solved photo cameras (cameras.<id>: f_px, cx, cy, r, t, image_size); may be '-'.
Env: CLOSE=1 adds close-ups (close_<name>); WIRE=1 draws every edge on the clay (wireframe on clay); ONLY_CLOSE=1
skips the 7 views and the photo cameras.
Writes OUT_DIR/LABEL_<view>.png for the 7 review views (front, rear, driver, passenger, top, front34, rear34) and
OUT_DIR/LABEL_cam<id>.png (transparent background, the photo's exact size) for each solved photo camera.
"""
import bpy, sys, json, math, os
import numpy as np, mathutils

a = sys.argv[sys.argv.index('--') + 1:]
glb, xf, recp, out, label = a[:5]; W = int(a[5]) if len(a) > 5 else 1400
os.makedirs(out, exist_ok=True)
C = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])   # record/glTF (y up) -> Blender (z up)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
T = np.array(json.load(open(xf))['T'], float)
Mb = C @ T @ np.linalg.inv(C)            # importer already did C; apply T in record terms
root = bpy.data.objects.new('qc_root', None); bpy.context.scene.collection.objects.link(root)
for o in list(bpy.context.scene.objects):
    if o.parent is None and o is not root:
        o.parent = root
root.matrix_world = mathutils.Matrix(Mb.tolist())
bpy.context.view_layer.update()
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
V = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; ext = hi - lo
print('BOUNDS_BLENDER', lo.round(3).tolist(), hi.round(3).tolist())

scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading
sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.62, 0.60, 0.56)
sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
sh.show_object_outline = True; sh.object_outline_color = (0.1, 0.1, 0.1)
sh.show_specular_highlight = False
scn.display.render_aa = '8'
scn.render.image_settings.file_format = 'PNG'; scn.render.image_settings.color_mode = 'RGBA'
cd = bpy.data.cameras.new('qc_cam'); co = bpy.data.objects.new('qc_cam', cd); scn.collection.objects.link(co); scn.camera = co


def look(pos, tgt):
    co.location = mathutils.Vector(pos)
    co.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


def shoot(name, transparent=False):
    scn.render.film_transparent = transparent
    scn.render.filepath = os.path.join(out, f'{label}_{name}.png')
    bpy.ops.render.render(write_still=True)


# 7 review views. Blender axes: x = record x (passenger +), y = -record z (front +y), z = up.
L = max(ext) * 1.15
views = {
    'front': ((ctr[0], hi[1] + 12, ctr[2]), 'O'), 'rear': ((ctr[0], lo[1] - 12, ctr[2]), 'O'),
    'driver': ((lo[0] - 12, ctr[1], ctr[2]), 'O'), 'passenger': ((hi[0] + 12, ctr[1], ctr[2]), 'O'),
    'top': ((ctr[0], ctr[1] + 1e-3, hi[2] + 12), 'O'),
    'front34': ((ctr[0] + 0.62 * L, ctr[1] + 0.75 * L, ctr[2] + 0.30 * L), 'P'),
    'rear34': ((ctr[0] - 0.62 * L, ctr[1] - 0.75 * L, ctr[2] + 0.30 * L), 'P'),
}
for n, (p, kind) in ({} if (os.environ.get('ONLY_CLOSE') or os.environ.get('ONLY_VIEWS')) else views).items():
    scn.render.resolution_x, scn.render.resolution_y = W, int(W * 0.62)
    cd.shift_x = cd.shift_y = 0
    if kind == 'O':
        cd.type = 'ORTHO'; cd.ortho_scale = max(ext) * 1.08
    else:
        cd.type = 'PERSP'; cd.lens = 50; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'
    look(p, ctr); shoot(n)

# close-ups (record frame: camera position -> target), perspective 35 mm; light grazes panels so waviness shows
CLOSE = {'grille': ((0.7, 0.75, -3.4), (0.0, 0.6, -0.85)), 'headlamp': ((1.7, 0.85, -2.3), (0.85, 0.65, -0.7)),
         'hood': ((1.9, 2.3, -1.9), (0.2, 0.95, -0.2)), 'door_side': ((2.2, 0.9, -1.4), (1.0, 0.7, 1.9)),
         'roof': ((1.6, 2.9, 0.1), (0.0, 1.5, 1.6)), 'shell': ((2.6, 1.9, 6.8), (0.6, 1.2, 3.8)),
         'rear_duals': ((2.7, 0.35, 6.1), (1.2, 0.0, 4.38)), 'front_arch': ((2.5, 0.55, -0.4), (1.1, 0.3, 0.0)),
         'front_corner': ((-2.0, 1.1, -2.6), (-0.8, 0.55, -0.75)), 'bumper': ((0.9, 0.25, -3.3), (0.0, 0.35, -1.0)),
         'rear_arch': ((3.0, 0.8, 4.0), (1.0, 0.25, 4.38)), 'windshield': ((0.9, 2.6, -1.8), (0.0, 1.35, 0.7)),
         'lamps_front': ((0.0, 0.75, -3.6), (0.0, 0.62, -0.7)), 'lamp_R': ((1.5, 0.75, -1.9), (0.85, 0.62, -0.62)),
         'front34_R': ((4.2, 2.0, -3.9), (0.2, 0.7, 1.0)), 'front34_L': ((-4.2, 2.0, -3.9), (-0.2, 0.7, 1.0)),
         'rear34_L': ((-3.6, 2.3, 9.0), (0.0, 0.8, 3.4)), 'shell_top': ((0.01, 4.6, 4.1), (0.0, 1.0, 4.1)),
         'lamp_L': ((-1.5, 0.75, -1.9), (-0.85, 0.62, -0.62)), 'lamp_top_R': ((1.7, 1.35, -1.7), (0.8, 0.78, -0.55)),
         'rail_R': ((2.4, 1.3, 4.1), (0.95, 0.97, 4.1)), 'rail_L': ((-2.4, 1.3, 4.1), (-0.95, 0.97, 4.1)),
         'shell_front_R': ((2.0, 1.4, 1.9), (0.9, 1.05, 2.9)), 'shell_front_L': ((-2.0, 1.4, 1.9), (-0.9, 1.05, 2.9)),
         # fixed whole-truck validation cameras (record frame, not fitted to each model's bounding box), so
         # different candidates are compared through exactly the same camera
         'v_front': ((0.0, 0.95, -7.2), (0.0, 0.8, -0.6)), 'v_front34': ((5.6, 2.4, -5.2), (0.0, 0.8, 1.4)),
         'v_side': ((11.5, 1.0, 2.25), (0.0, 0.9, 2.25)), 'v_rear34': ((-5.6, 2.6, 10.6), (0.0, 0.8, 2.6)),
         'v_top': ((0.01, 13.5, 2.25), (0.0, 0.0, 2.25)),
         # C6 close-ups of the owner-marked areas (windshield, A-pillars, roof trim, cab/shell gap, flare ends, mirrors)
         'ws_front': ((0.0, 1.75, -2.2), (0.0, 1.22, 0.8)), 'ws_34_R': ((2.0, 1.9, -1.0), (0.35, 1.22, 0.85)),
         'ws_34_L': ((-2.0, 1.9, -1.0), (-0.35, 1.22, 0.85)), 'ws_top': ((0.01, 3.6, 0.6), (0.0, 1.2, 0.8)),
         'roof_R': ((2.3, 2.3, 0.4), (0.7, 1.45, 1.6)), 'cab_shell_R': ((2.3, 1.7, 2.85), (0.6, 1.2, 2.85)),
         'cab_shell_top': ((0.01, 3.6, 2.85), (0.0, 1.2, 2.85)), 'cab_shell_L': ((-2.3, 1.7, 2.85), (-0.6, 1.2, 2.85)),
         'flare_R_rear': ((2.4, 0.75, 1.3), (1.05, 0.40, 0.45)), 'flare_L_rear': ((-2.4, 0.75, 1.3), (-1.05, 0.40, 0.45)),
         'mirror_R': ((2.4, 1.45, -0.3), (1.12, 1.0, 0.85)), 'mirror_R_back': ((2.2, 1.6, 2.6), (1.12, 1.0, 0.85)),
         'mirror_L': ((-2.4, 1.45, -0.3), (-1.12, 1.0, 0.85)), 'lamp_top_L': ((-1.7, 1.35, -1.7), (-0.8, 0.78, -0.55)),
         'lamp_low_R': ((1.6, 0.42, -1.9), (0.82, 0.45, -0.6)), 'lamp_low_L': ((-1.6, 0.42, -1.9), (-0.82, 0.45, -0.6)),
         'apillar_R': ((1.9, 1.7, 0.25), (0.86, 1.33, 1.0)), 'apillar_L': ((-1.9, 1.7, 0.25), (-0.86, 1.33, 1.0)),
         # defect register (DEF-xxx) areas: running boards, underbody, roof corners, door/window, bumper corners
         'step_R': ((2.3, 0.35, -0.2), (0.95, -0.02, 1.8)), 'step_L': ((-2.3, 0.35, -0.2), (-0.95, -0.02, 1.8)),
         'step_R_low': ((2.0, -0.32, 1.75), (0.9, 0.05, 1.75)), 'under_R': ((2.7, -0.36, 2.4), (0.2, 0.0, 2.4)),
         'under_rear': ((1.4, -0.34, 7.2), (0.3, 0.0, 4.6)), 'under_front': ((1.2, -0.34, -2.6), (0.2, 0.0, -0.3)),
         'roof_FR': ((1.8, 2.2, -0.2), (0.8, 1.45, 1.1)), 'roof_FL': ((-1.8, 2.2, -0.2), (-0.8, 1.45, 1.1)),
         'roof_RR': ((1.9, 2.1, 3.7), (0.8, 1.42, 2.6)), 'roof_RL': ((-1.9, 2.1, 3.7), (-0.8, 1.42, 2.6)),
         'door_win_R': ((2.7, 1.3, 1.7), (0.98, 1.1, 1.7)), 'door_win_L': ((-2.7, 1.3, 1.7), (-0.98, 1.1, 1.7)),
         'bumper_corner_R': ((2.0, 0.6, -2.2), (1.05, 0.25, -0.75)), 'bumper_corner_L': ((-2.0, 0.6, -2.2), (-1.05, 0.25, -0.75)),
         # C7 rejection (2026-11-05): hood scoop and vents, mirror mounts, matched before/after
         'hood_top': ((0.01, 3.4, -0.15), (0.0, 0.95, -0.15)), 'front_full': ((0.0, 1.0, -5.0), (0.0, 0.72, -0.6)), 'hood_34_R': ((2.0, 1.9, -2.4), (0.1, 0.95, -0.2)),
         'hood_34_L': ((-2.0, 1.9, -2.4), (-0.1, 0.95, -0.2)), 'hood_side_L': ((-2.6, 1.15, -0.1), (-0.3, 1.0, -0.1)),
         'mirror_L_back': ((-2.2, 1.6, 2.6), (-1.12, 1.0, 0.85)), 'mirror_R_mount': ((1.6, 1.25, 0.2), (1.05, 0.98, 0.78)),
         'mirror_L_mount': ((-1.6, 1.25, 0.2), (-1.05, 0.98, 0.78)),
         # C13 (2026-11-05 13:48Z): the owner's five angles for the hood / fender tops and the rear arches
         'c13_hood_driver': ((-1.75, 1.40, -1.75), (-0.72, 0.86, -0.40)), 'c13_hood_passenger': ((1.75, 1.40, -1.75), (0.72, 0.86, -0.40)),
         'c13_hood_front': ((0.0, 1.30, -2.7), (0.0, 0.88, -0.45)), 'c13_arch_side': ((3.2, 0.55, 4.38), (1.0, 0.35, 4.38)),
         'c13_arch_close': ((2.1, 0.95, 3.55), (1.05, 0.42, 4.30)), 'c13_arch_rear': ((1.1, 0.45, 7.6), (1.0, 0.40, 4.4)),
         'c13_arch_34': ((3.0, 0.6, 6.4), (1.0, 0.38, 4.4)),
         'c13_cowl_corner': ((-1.30, 1.75, -0.20), (-0.86, 0.98, 0.50)),
         # C14 (2026-11-05 16:19Z): hood / fender / headlamp 3-way corners, front view as INTACT - FRONT, side, top
         'c14_corner_driver': ((-1.75, 1.20, -1.55), (-0.86, 0.80, -0.58)), 'c14_corner_passenger': ((1.75, 1.20, -1.55), (0.86, 0.80, -0.58)),
         'c14_front': ((0.0, 1.20, -4.6), (0.0, 0.95, -0.6)), 'c14_side_L': ((-4.2, 0.95, -0.05), (-0.9, 0.85, -0.05)),
         'c14_top': ((0.01, 4.2, -0.15), (0.0, 0.95, -0.15)), 'c14_fender_low_R': ((1.9, 0.80, -0.9), (0.98, 0.66, -0.20)), 'c14_front34_L': ((-2.3, 1.75, -2.6), (-0.2, 0.90, -0.15))}
if os.environ.get('CLOSE_ONLY'):   # comma list: render only these close-ups
    CLOSE = {k: v for k, v in CLOSE.items() if k in os.environ['CLOSE_ONLY'].split(',')}
if os.environ.get('HIDE_MAT'):
    # e.g. HIDE_MAT=lens_clear,glass: hide clear covers to inspect what is behind them (labelled as such)
    keys = os.environ['HIDE_MAT'].split(',')
    for o in meshes:
        if any(k in (sl.material.name if sl.material else '') for sl in o.material_slots for k in keys): o.hide_render = True
if os.environ.get('WIRE'):
    # wireframe on clay: a Wireframe modifier keeps the clay faces and adds every edge as a thin dark strip
    # (second material slot), so faceting and edge flow show
    sh.color_type = 'MATERIAL'
    clay = bpy.data.materials.new('qc_clay'); clay.diffuse_color = (0.62, 0.60, 0.56, 1)
    ink = bpy.data.materials.new('qc_ink'); ink.diffuse_color = (0.06, 0.06, 0.08, 1)
    for d in {o.data for o in meshes}:
        d.materials.clear(); d.materials.append(clay); d.materials.append(ink)
        for pl in d.polygons: pl.material_index = 0
    for o in meshes:
        md = o.modifiers.new('wire', 'WIREFRAME'); md.thickness = float(os.environ.get('WIRE_T', '0.0025'))
        md.use_replace = False; md.material_offset = 1; md.use_even_offset = False   # even offset spikes at needle triangles
    sh.show_object_outline = False
if os.environ.get('CLOSE'):
    rb = lambda p: (p[0], -p[2], p[1])
    for n, (p, t) in CLOSE.items():
        scn.render.resolution_x, scn.render.resolution_y = W, int(W * 0.66)
        cd.type = 'PERSP'; cd.lens = 35; cd.sensor_width = 36; cd.shift_x = cd.shift_y = 0
        look(rb(p), rb(t)); shoot('close_' + n)

# solved photo cameras
if recp != '-' and not os.environ.get('ONLY_CLOSE'):
    cams = json.load(open(recp)).get('cameras', {})
    for cid, c in cams.items():
        w, h = c['image_size']
        rv = np.array(c['r'], float); th = np.linalg.norm(rv)
        k = rv / th if th else rv
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        R = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K           # Rodrigues, world(record) -> OpenCV cam
        o = -R.T @ np.array(c['t'], float)
        Mrec = R.T @ np.diag([1, -1, -1])                                        # Blender cam axes in record frame
        M = np.eye(4); M[:3, :3] = C[:3, :3] @ Mrec; M[:3, 3] = C[:3, :3] @ o
        co.matrix_world = mathutils.Matrix(M.tolist())
        cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
        cd.lens = c['f_px'] * 36 / w
        cd.shift_x = -(c['cx'] - w / 2) / w; cd.shift_y = (c['cy'] - h / 2) / w
        scn.render.resolution_x, scn.render.resolution_y = int(w), int(h)
        shoot('cam' + cid, transparent=True)
print('DONE', out, label)
