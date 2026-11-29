# F40 front clean parts from Edgar's front photo (refs/f40/front.jpg, 0.00311 m/px, centre x 384, ground y 378):
# corner lamp units (dark clear cover, amber indicator outboard, round lamp inboard), lower centre grille, outer lower ducts,
# hood NACA-style vents. Every part is a grid that follows the body surface (raycast from the front / top), set into a recess.
# Blender coords: nose +Y, up +Z.  usage: python3 stage3_f40_front.py in.glb out.glb
import sys, math, bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
IN, OUT = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
root = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY'][0]
body = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] in ('body_shell', 'trim_black')]
def bvh_all():
    bm = bmesh.new()
    for o in body:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); m = bpy.data.meshes.new('t'); t.to_mesh(m); bm.from_mesh(m); t.free()
    return BVHTree.FromBMesh(bm)
def mat(name, rgb, rough=0.4, metal=0.0, emit=None, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 0.6
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
    return m
M_BLACK = mat('trim_black', (0.015, 0.015, 0.015), 0.45); M_MESH = mat('mech_mesh', (0.012, 0.012, 0.012), 0.85)
M_AMBER = mat('light_indicator', (0.85, 0.32, 0.02), 0.15, emit=(0.5, 0.15, 0.0)); M_CHROME = mat('chrome', (0.8, 0.8, 0.8), 0.12, 1.0)
M_HEAD = mat('lamp_head_lens', (0.55, 0.56, 0.58), 0.08, 0.6)
M_COVER = mat('glass_lamp_cover', (0.01, 0.01, 0.012), 0.55, alpha=0.12)
def add(name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = False
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.parent = root
    ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
    for c in ca.data: c.color = (1, 1, 1, 1)
    return ob
bvh = bvh_all()
def front_y(x, z):
    h = bvh.ray_cast(Vector((x, 6, z)), Vector((0, -1, 0)))
    return h[0].y if h[0] else None
def half_w(y, z):
    hs = [bvh.ray_cast(Vector((sx * 3, y, z)), Vector((-sx, 0, 0)))[0] for sx in (-1, 1)]
    return min(abs(h.x) for h in hs if h) if all(hs) else None
YN = max(front_y(0, z) or -9 for z in np.linspace(0.2, 0.5, 7))   # nose tip
# the photo's widths are at the front corners; scale x by the model's half-width just behind the lamps
# the photo build put bluish 'glass' faces where its texture was dark at the lamp corners: drop them below the windscreen
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] == 'glass']:
    bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world
    dead = [f for f in bm.faces if (lambda c: c.y > YN - 0.75 and c.z < 0.66)(mw @ f.calc_center_median())]
    print('front glass faces removed', len(dead)); bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); bm.free()
HWF = half_w(YN - 0.45, 0.45) or 0.983; KX = min(1.05, (HWF - 0.01) / 0.983)
print('nose y', round(YN, 3), 'front half width', round(HWF, 3), 'x factor', round(KX, 3))
PX = 0.00311
def X(px): return (px - 384) * PX * KX
def Z(py): return (378 - py) * PX
def conform(bm, x0, x1, z0, z1, off, nx=10, nz=4, ray=front_y):
    """grid over [x0,x1]x[z0,z1] laid on the front surface, offset `off` along +Y (negative = into the car)"""
    vs = {}
    for i in range(nx + 1):
        for k in range(nz + 1):
            x = x0 + (x1 - x0) * i / nx; z = z0 + (z1 - z0) * k / nz; y = ray(x, z)
            vs[i, k] = bm.verts.new(Vector((x, (y if y is not None else YN - 0.3) + off, z)))
    for i in range(nx):
        for k in range(nz): bm.faces.new((vs[i, k], vs[i + 1, k], vs[i + 1, k + 1], vs[i, k + 1]))
    return vs
def recess(x0, x1, z0, z1, depth):
    """push body skin inside the box back by `depth` so parts sit in a real opening, not on top of the paint"""
    n = 0
    for o in body:
        mw = o.matrix_world; inv = mw.inverted()
        for v in o.data.vertices:
            w = mw @ v.co
            if x0 < w.x < x1 and z0 < w.z < z1 and w.y > YN - 0.9:
                fy = front_y(w.x, w.z)
                if fy is not None and abs(w.y - fy) < 0.03: w.y -= depth; v.co = inv @ w; n += 1
    return n
# --- boxes measured on the photo (px), mirrored about the centre line
LAMP = (105, 200, 198, 248); GRILLE = (222, 550, 275, 312); DUCT = (120, 180, 278, 312)
boxes = []
for sx in (-1, 1):
    a, b = sorted((sx * abs(X(LAMP[0])), sx * abs(X(LAMP[1])))); boxes.append(('lamp', a, b, Z(LAMP[3]), Z(LAMP[2])))
    a, b = sorted((sx * abs(X(DUCT[0])), sx * abs(X(DUCT[1])))); boxes.append(('duct', a, b, Z(DUCT[3]), Z(DUCT[2])))
boxes.append(('grille', X(GRILLE[0]), X(GRILLE[1]), Z(GRILLE[3]), Z(GRILLE[2])))
# sample the surface before any recess so covers sit flush with the original skin
skin = {}
for nm, x0, x1, z0, z1 in boxes:
    skin[(nm, round(x0, 3))] = None
bm_cover = bmesh.new(); bm_house = bmesh.new(); bm_grille = bmesh.new(); bm_gbars = bmesh.new()
for nm, x0, x1, z0, z1 in boxes:
    if nm == 'lamp': conform(bm_cover, x0, x1, z0, z1, 0.002, 10, 4)
for nm, x0, x1, z0, z1 in boxes:
    d = 0.035 if nm == 'lamp' else 0.045
    print('recess', nm, round(x0, 3), round(x1, 3), round(z0, 3), round(z1, 3), recess(x0 - 0.004, x1 + 0.004, z0 - 0.004, z1 + 0.004, d))
bvh = bvh_all()
for nm, x0, x1, z0, z1 in boxes:
    if nm == 'lamp': conform(bm_house, x0, x1, z0, z1, 0.001, 10, 4)
    else:
        conform(bm_grille, x0, x1, z0, z1, 0.003, 16 if nm == 'grille' else 4, 3)
        for k in range(7):  # horizontal mesh bars
            z = z0 + 0.008 + k * (z1 - z0 - 0.016) / 6
            for i in range(16 if nm == 'grille' else 4):
                xa = x0 + (x1 - x0) * i / (16 if nm == 'grille' else 4); xb = x0 + (x1 - x0) * (i + 1) / (16 if nm == 'grille' else 4)
                ya, yb = front_y(xa, z), front_y(xb, z)
                if ya is None or yb is None: continue
                q = [bm_gbars.verts.new(Vector(p)) for p in ((xa, ya + 0.010, z - 0.003), (xb, yb + 0.010, z - 0.003), (xb, yb + 0.010, z + 0.003), (xa, ya + 0.010, z + 0.003))]
                bm_gbars.faces.new(q)
add('lamp_front_housing', bm_house, mat('lamp_housing_black', (0.01, 0.01, 0.01), 0.85)); add('grille_front_lower', bm_grille, M_MESH); add('grille_front_bars', bm_gbars, M_BLACK)
# lamp inserts: amber indicator outboard (photo 110-160 px), round lamp inboard (165-195 px, r ~0.045 m)
bm_a = bmesh.new(); bm_h = bmesh.new(); bm_c = bmesh.new()
for sx in (-1, 1):
    xa0, xa1 = sorted((sx * abs(X(112)), sx * abs(X(160))))
    conform(bm_a, xa0, xa1, Z(242), Z(206), 0.004, 4, 2)
    xc = sx * abs(X(180)); zc = Z(224); yc = front_y(xc, zc)
    for bmx, r, dy, seg in ((bm_c, 0.046, 0.003, 32), (bm_h, 0.034, 0.006, 32)):
        res = bmesh.ops.create_circle(bmx, cap_ends=True, segments=seg, radius=r)
        bmesh.ops.rotate(bmx, verts=res['verts'], cent=Vector((0, 0, 0)), matrix=Matrix.Rotation(math.radians(90), 3, 'X'))
        bmesh.ops.translate(bmx, verts=res['verts'], vec=Vector((xc, yc + dy, zc)))
add('lamp_indicator_front', bm_a, mat('light_indicator_front', (0.42, 0.13, 0.01), 0.2)); add('lamp_head_reflector', bm_c, M_CHROME); add('lamp_head', bm_h, M_HEAD)
add('lamp_front_cover', bm_cover, M_COVER)
# hood vents: black triangular NACA-style ducts at photo x 278-312 / 462-496, ~0.10 m long, recessed 12 mm
def top_z(x, y):
    h = bvh.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))
    return h[0].z if h[0] else None
ZV = Z(150); bm_v = bmesh.new()
for sx in (-1, 1):
    xc = sx * abs(X(295)); yv = None
    for y in np.linspace(YN, YN - 1.2, 240):
        z = top_z(xc, y)
        if z is not None and z >= ZV: yv = y; break
    if yv is None: continue
    tri = [(xc - 0.055, yv), (xc + 0.055, yv), (xc, yv - 0.14)]
    for (x, y) in [(xc - 0.055, yv), (xc + 0.055, yv), (xc, yv - 0.14)]:
        pass
    # recess skin inside the triangle
    for o in body:
        mw = o.matrix_world; inv = mw.inverted()
        for v in o.data.vertices:
            w = mw @ v.co
            t = (yv - w.y) / 0.14
            if 0 <= t <= 1 and abs(w.x - xc) < 0.055 * (1 - t) and abs(w.z - (top_z(w.x, w.y) or -9)) < 0.03: w.z -= 0.012; v.co = inv @ w
    vs = [bm_v.verts.new(Vector((x, y, (top_z(x, y) or ZV) - 0.008))) for (x, y) in tri]
    bm_v.faces.new(vs)
add('vents_hood', bm_v, M_BLACK)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True)
tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH': o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
print('TRIS', tris)
