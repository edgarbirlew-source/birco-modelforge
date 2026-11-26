# Supercar clean-up (Edgar 2026-11-26: "I just needed it cleaned up"): same mesh, same shape, same paint.
# v7's "full paint" pass moved about 37k faces from trim to paint, so the headlamps, front intakes, grille, splitter, sills and
# diffuser became blue paint with dark blotches left in them (the scan's dark texels). This puts those faces back the way the
# design renderings and v6 have them: every v8 paint face that v6 had as trim or lamp goes back to its v6 class, drawn with
# v6's original texture (material trim_restored / light_tail). Paint, glass, wheels and the paint shop setup stay v8's.
# usage: python3 restore_trim.py v8.glb v6.glb out.glb
import sys, bpy, numpy as np
from mathutils.kdtree import KDTree
a = sys.argv[1:] if '--' not in sys.argv else sys.argv[sys.argv.index('--') + 1:]
V8, V6, OUT = a[0], a[1], a[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=V6)
o6 = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('q_quantized') and 'wheel' not in o.name][0]
cls6 = {}; kd = KDTree(len(o6.data.polygons)); M6 = o6.matrix_world
for p in o6.data.polygons: kd.insert(M6 @ p.center, p.index)
kd.balance()
mat6 = [o6.data.materials[p.material_index].name for p in o6.data.polygons]
tex6 = next(n.image for n in o6.data.materials[[m.name for m in o6.data.materials].index('satin_trim')].node_tree.nodes if n.type == 'TEX_IMAGE')
# neutral (grey) copy: trim and lamps keep their light and dark detail but no blue, so a repaint never leaves old blue on them
W6, H6 = tex6.size; px6 = np.array(tex6.pixels[:], dtype=np.float32).reshape(-1, 4)
Y = px6[:, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32); px6[:, 0] = px6[:, 1] = px6[:, 2] = Y * 0.9
grey = bpy.data.images.new('texture_trim_neutral', W6, H6); grey.pixels[:] = px6.ravel(); grey.pack(); tex6 = grey
names6 = set(bpy.data.objects.keys())
bpy.ops.import_scene.gltf(filepath=V8)
new = [o for o in bpy.data.objects if o.name not in names6]
o8 = [o for o in new if o.type == 'MESH' and o.name.startswith('q_body')][0]
paint = next(m for m in o8.data.materials if m.name.startswith('paint_body'))
# the restored trim material: v8's satin trim settings with v6's original texture
trim8 = next(m for m in o8.data.materials if m.name.startswith('satin_trim'))
tr = trim8.copy(); tr.name = 'trim_restored'
for n in tr.node_tree.nodes:
    if n.type == 'TEX_IMAGE': n.image = tex6
o8.data.materials.append(tr); ti = len(o8.data.materials) - 1
li = next(i for i, m in enumerate(o8.data.materials) if m.name.startswith('light_tail'))
# light_tail in v8 uses the shared 2048 texture (v8 paint texture); restored lamp faces read the v6 texture through trim_restored
WHEELS = []
for w in [o for o in new if o.name.startswith('wheel_') and o.type == 'EMPTY' or (o.name.startswith('wheel_') and o.parent is None)]:
    c = w.matrix_world.translation; WHEELS.append((c.y, c.z))
WHEELS = WHEELS or [(1.267, 0.39), (-1.437, 0.39)]; ARCH = float(a[3]) if len(a) > 3 else 0.60; ROUNDS = int(a[4]) if len(a) > 4 else 3
print('wheels', [(round(y, 2), round(z, 2)) for y, z in WHEELS])
M8 = o8.matrix_world; moved = {'satin_trim': 0, 'light_tail': 0}; far = 0
for p in o8.data.polygons:
    if o8.data.materials[p.material_index] != paint: continue
    co, i6, d = kd.find(M8 @ p.center)
    if d > 1e-3: far += 1; continue
    m6 = mat6[i6].split('.')[0]
    c = M8 @ p.center
    # wheel-arch lips stay paint: v6 had them dark only from baked shadow, and restored they read as a ragged black rim
    if any(abs(c.x) > 0.70 and (c.y - wy) ** 2 + (c.z - wz) ** 2 < ARCH ** 2 for wy, wz in WHEELS): continue
    if m6 in ('satin_trim', 'light_tail'):
        p.material_index = ti; moved[m6] += 1
# tidy the border: a face follows the area-weighted majority of itself and its neighbours (paint vs restored), so the
# split runs along clean edges instead of a triangle sawtooth; only faces that were paint in v8 can change
me = o8.data; co = np.array([v.co[:] for v in me.vertices]); kv = np.unique(np.round(co * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
cand = [p.index for p in me.polygons if me.materials[p.material_index] in (paint, tr)]
cs = set(cand); ef = {}
for i in cand:
    vs = [kv[v] for v in me.polygons[i].vertices]
    for k in range(len(vs)): ef.setdefault(tuple(sorted((vs[k], vs[k - 1]))), []).append(i)
nb = {i: set() for i in cand}
for fs in ef.values():
    for x in fs:
        nb[x].update(y for y in fs if y != x)
ar = {i: me.polygons[i].area for i in cand}; lab = {i: me.polygons[i].material_index == ti for i in cand}
for r in range(ROUNDS):
    new_ = {i: (ar[i] * (1 if lab[i] else -1) + sum(ar[j] * (1 if lab[j] else -1) for j in nb[i])) > 0 for i in cand}
    print('tidy round', r, 'changed', sum(new_[i] != lab[i] for i in cand)); lab = new_
pi_ = next(i for i, m in enumerate(me.materials) if m == paint)
for i in cand: me.polygons[i].material_index = ti if lab[i] else pi_
print('restored after tidy', sum(lab.values()))
print('restored from paint:', moved, 'unmatched', far, 'of', len(o8.data.polygons))
for o in list(bpy.data.objects):
    if o.name in names6: bpy.data.objects.remove(o)
for coll in (bpy.data.meshes, bpy.data.materials):
    for d in list(coll):
        if d.users == 0: coll.remove(d)
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials):
    for d in coll:
        if d.name.endswith('.001'): d.name = d.name[:-4]
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92, export_animations=False,
                          export_skins=False, export_morph=False, export_normals=True, export_tangents=False, export_extras=True)
print('WROTE', OUT)
