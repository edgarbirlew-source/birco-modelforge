# F40 clean parts from Edgar's close-ups (rear panel recess + mesh, four round lamps, triple exhaust, reflectors, quarter louvres)
# Blender coords: nose +Y, rear -Y, up +Z. Measurements from refs/f40/rear.jpg (0.00292 m/px) and side.jpg (0.00343 m/px).
import sys, math, bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
IN, OUT = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
root = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY'][0]
body = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('wheel')]
def bvh_all():
    bm = bmesh.new()
    for o in body:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); m = bpy.data.meshes.new('t'); t.to_mesh(m); bm.from_mesh(m); t.free()
    return BVHTree.FromBMesh(bm)
def mat(name, rgb, rough=0.4, metal=0.0, emit=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 0.6
    return m
M_MESH = mat('mech_mesh', (0.02, 0.02, 0.02), 0.6); M_BLACK = mat('trim_black', (0.015, 0.015, 0.015), 0.45)
M_RED = mat('light_tail', (0.55, 0.02, 0.02), 0.15, emit=(0.4, 0.0, 0.0)); M_AMBER = mat('light_indicator', (0.85, 0.32, 0.02), 0.15, emit=(0.5, 0.15, 0.0))
M_CHROME = mat('chrome', (0.8, 0.8, 0.8), 0.12, 1.0); M_REFL = mat('light_reflector', (0.5, 0.03, 0.02), 0.2)
def add(name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = False
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.parent = root
    ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
    for c in ca.data: c.color = (1, 1, 1, 1)
    return ob
bvh = bvh_all()
def rear_y(x, z):
    h = bvh.ray_cast(Vector((x, -6, z)), Vector((0, 1, 0)))
    return h[0].y if h[0] else None
LZ = 0.642
def half_w(y, z):
    hs = [bvh.ray_cast(Vector((sx * 3, y, z)), Vector((-sx, 0, 0)))[0] for sx in (-1, 1)]
    return min(abs(h.x) for h in hs if h) if all(hs) else None
HW = half_w(-2.0, LZ) or 0.983; KX = min(1.0, (HW - 0.012) / 0.983)
print('rear half width at lamps', round(HW, 3), 'x factor', round(KX, 3))
# 1. tail panel recess: push everything in the panel box forward to a flat plane
PX, PZ0, PZ1 = 0.873 * KX, 0.505, 0.765
ys = [rear_y(x, z) for x in np.linspace(-0.7, 0.7, 15) for z in np.linspace(0.55, 0.72, 6)]
ys = [y for y in ys if y is not None]; YP = float(np.percentile(ys, 85)) + 0.01  # plane just inside most of the surface
for o in body:
    me = o.data; mw = o.matrix_world; inv = mw.inverted(); moved = 0
    for v in me.vertices:
        w = mw @ v.co
        if abs(w.x) < PX and PZ0 < w.z < PZ1 and w.y < YP + 0.02 and w.y > YP - 0.25:
            w.y = YP + 0.018; v.co = inv @ w; moved += 1
    if moved: print('recess', o.name, moved)
# 2. mesh panel at the plane (black frame + fine mesh grid of thin bars)
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
for v in bm.verts: v.co = Vector((v.co.x * PX, YP + 0.004, (PZ0 + PZ1) / 2 + v.co.y * (PZ1 - PZ0) / 2))
add('tail_panel_mesh', bm, M_MESH)
bm = bmesh.new()
for i in range(26):  # horizontal mesh bars
    z = PZ0 + 0.01 + i * (PZ1 - PZ0 - 0.02) / 25
    r = bmesh.ops.create_cube(bm, size=1.0); [setattr(v, 'co', Vector((v.co.x * 2 * PX * 0.98, YP - 0.002 + v.co.y * 0.006, z + v.co.z * 0.003))) for v in r['verts']]
add('tail_panel_bars', bm, M_BLACK)
bm = bmesh.new()  # frame around the panel
for (x0, x1, z0, z1) in [(-PX, PX, PZ1 - 0.012, PZ1 + 0.004), (-PX, PX, PZ0 - 0.004, PZ0 + 0.012), (-PX - 0.004, -PX + 0.012, PZ0, PZ1), (PX - 0.012, PX + 0.004, PZ0, PZ1)]:
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']: v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), YP - 0.004 + v.co.y * 0.02, (z0 + z1) / 2 + v.co.z * (z1 - z0)))
add('tail_panel_frame', bm, M_BLACK)
# 3. four round lamps: outer amber, inner red (r 0.076 lens, black bezel ring)
def disc(bm, x, z, r, y, depth, seg=40):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r * 0.96, depth=depth)
    bmesh.ops.rotate(bm, verts=res['verts'], cent=Vector((0, 0, 0)), matrix=__import__('mathutils').Matrix.Rotation(math.radians(90), 3, 'X'))
    bmesh.ops.translate(bm, verts=res['verts'], vec=Vector((x, y, z)))
LZ = 0.642
bm_r = bmesh.new(); bm_a = bmesh.new(); bm_b = bmesh.new()
for sx in (-1, 1):
    disc(bm_r, sx * 0.565 * KX, LZ, 0.072, YP - 0.012, 0.03); disc(bm_a, sx * 0.752 * KX, LZ, 0.072, YP - 0.012, 0.03)
    for xc in (0.565, 0.752): disc(bm_b, sx * xc * KX, LZ, 0.082, YP - 0.004, 0.02)
add('lamp_tail', bm_r, M_RED); add('lamp_indicator_rear', bm_a, M_AMBER); add('lamp_tail_bezel', bm_b, M_BLACK)
# 4. triple exhaust in an oval black surround, centre z 0.298
EZ = 0.298; ye = rear_y(0, EZ) or (YP - 0.03)
bm = bmesh.new(); res = bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=1.0)
for v in bm.verts: v.co = Vector((v.co.x * 0.155, ye - 0.006, EZ + v.co.y * 0.055))
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.01)
add('exhaust_surround', bm, M_BLACK)
bm = bmesh.new()
for xc in (-0.088, 0.0, 0.088):
    res = bmesh.ops.create_cone(bm, cap_ends=False, segments=28, radius1=0.036, radius2=0.036, depth=0.12)
    bmesh.ops.rotate(bm, verts=res['verts'], cent=Vector((0, 0, 0)), matrix=__import__('mathutils').Matrix.Rotation(math.radians(90), 3, 'X'))
    bmesh.ops.translate(bm, verts=res['verts'], vec=Vector((xc, ye + 0.03, EZ)))
add('exhaust_tips', bm, M_CHROME)
# 5. rear reflectors
bm = bmesh.new()
for sx in (-1, 1):
    yr = rear_y(sx * 0.70, 0.339) or ye
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']: v.co = Vector((sx * 0.70 + v.co.x * 0.14, yr - 0.004 + v.co.y * 0.012, 0.339 + v.co.z * 0.058))
add('reflector_rear', bm, M_REFL)
# 6a. repaint: lower rear bumper is body colour on the real car (texture shading made it dark)
pb = [o for o in body if o.name.startswith('body_shell')][0]; pm = pb.data.materials[0]
for o in body:
    if not o.name.startswith('trim_black'): continue
    me = o.data
    if pm.name not in [m.name for m in me.materials]: me.materials.append(pm)
    k = [m.name for m in me.materials].index(pm.name); mw = o.matrix_world
    for p in me.polygons:
        c = mw @ p.center
        if c.y < -1.85 and 0.10 < c.z < 0.50 and not (abs(c.x) < 0.17 and abs(c.z - 0.298) < 0.07): p.material_index = k
        if c.y < -1.6 and c.z > 0.80: p.material_index = k   # wing and deck edges are paint
# 6b. louvre recess: push the quarter skin in by 18 mm where the slots are
for o in body:
    mw = o.matrix_world; inv = mw.inverted()
    for v in o.data.vertices:
        w = mw @ v.co
        if -2.10 < w.y < -1.90 and 0.53 < w.z < 0.75 and abs(w.x) > 0.6:
            w.x -= math.copysign(0.018, w.x); v.co = inv @ w
bvh = bvh_all()
# 6. quarter louvres: six vertical slots on each rear quarter (side photo: 1.90-2.09 m behind... Y -1.904..-2.093, z 0.53-0.745)
bm = bmesh.new()
for sx in (-1, 1):
    for i in range(6):
        y = -1.915 - i * 0.034; zc = 0.638
        h = bvh.ray_cast(Vector((sx * 2.0, y, zc)), Vector((-sx, 0, 0)))
        if not h[0]: continue
        xs = h[0].x
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r['verts']: v.co = Vector((xs + sx * (v.co.x * 0.016 + 0.006), y + v.co.y * 0.012, zc + v.co.z * 0.20))
add('louvres_quarter', bm, M_BLACK)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True)
tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH': o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
print('YP', round(YP, 3), 'TRIS', tris)
