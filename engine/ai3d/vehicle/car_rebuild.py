# usage: python3 car_rebuild.py -- finished.glb raw.glb out.glb [TOTAL_TRIS=260000]
# Viewer rebuild of a finished CCC car from its raw Rodin scan. The finished car (car_fit.py) is torn along its old
# UV islands (about half its edges are open), which shows as seams that don't line up once it is shaded smooth.
# The raw scan is closed (every edge has two faces), so this rebuilds every part from it instead:
#  - lines the raw scan up with the finished car (same transform as car_fit.py / car_smooth.py, checked)
#  - decimates the scan once to TOTAL_TRIS (edge collapse keeps it closed and keeps its UVs; same texture atlas)
#  - gives each scan face the part (body or one of the four wheels) and material class of the nearest finished face,
#    then tidies stray single-face labels, and splits it into the same named parts with the wheels' pivots kept
# Run car_paint.py on the result for the clearcoat paint, wrinkle smoothing and normals.
import bpy, bmesh, sys, math
from collections import Counter
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]
FIN, RAW, OUT = a[0], a[1], a[2]; TOTAL = int(a[3]) if len(a) > 3 else 260000
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=FIN)
parts = [o for o in bpy.data.objects if o.type == 'MESH']
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=RAW, merge_vertices=True)
rs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
for o in bpy.context.selected_objects: o.select_set(False)
for o in rs: o.select_set(True)
bpy.context.view_layer.objects.active = rs[0]
if len(rs) > 1: bpy.ops.object.join()
R = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def bbox(objs):
    mn = V((1e9,) * 3); mx = -mn
    for o in objs:
        for v in o.data.vertices: g = o.matrix_world @ v.co; mn = V(map(min, mn, g)); mx = V(map(max, mx, g))
    return mn, mx
fmn, fmx = bbox(parts); rmn, rmx = bbox([R])
L = fmx.y - fmn.y; s = L / (rmx.y - rmn.y); c = V(((rmn.x + rmx.x) / 2, (rmn.y + rmx.y) / 2, rmn.z))
R.data.transform(Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(-c)); R.data.update()
# finished parts as world-space BVHs, with each triangle's material name
trees = []
for o in parts:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.faces.ensure_lookup_table()
    trees.append((o, BVHTree.FromBMesh(bm), [o.data.materials[f.material_index].name for f in bm.faces])); bm.free()
bm = bmesh.new(); bm.from_mesh(R.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)  # the importer leaves copies at UV seams; weld them (UVs stay per corner)
bm.to_mesh(R.data); rv = BVHTree.FromBMesh(bm); bm.free()
d = sorted(rv.find_nearest(o.matrix_world @ v.co)[3] for o in parts for v in list(o.data.vertices)[::7])
print('ALIGN median %.4f m  p95 %.4f m  (L %.3f)' % (d[len(d) // 2], d[int(len(d) * .95)], L))
if d[len(d) // 2] > 0.01: raise SystemExit('raw scan does not line up with the finished car')
# one decimation of the closed scan
for o in bpy.context.selected_objects: o.select_set(False)
R.select_set(True); bpy.context.view_layer.objects.active = R
n0 = len(R.data.polygons)
if n0 > TOTAL:
    m = R.modifiers.new('dec', 'DECIMATE'); m.ratio = TOTAL / n0; m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier='dec')
bm = bmesh.new(); bm.from_mesh(R.data); bmesh.ops.triangulate(bm, faces=bm.faces); bm.faces.ensure_lookup_table()
print('RAW %d -> %d tris, open edges %d' % (n0, len(bm.faces), sum(1 for e in bm.edges if len(e.link_faces) != 2)))
# label every face: nearest finished part, and that face's material class
names = sorted({n for _, _, mats in trees for n in mats})
part_of, mat_of = [], []
for f in bm.faces:
    p = f.calc_center_median(); best = None
    for i, (o, t, mats) in enumerate(trees):
        h = t.find_nearest(p)
        if h[0] is not None and (best is None or h[3] < best[0]): best = (h[3], i, mats[h[2]])
    part_of.append(best[1]); mat_of.append(best[2])
for lab in (part_of, mat_of):  # a face whose neighbours all agree on something else takes their label
    for _ in range(2):
        new = list(lab)
        for f in bm.faces:
            nb = [lab[g.index] for e in f.edges for g in e.link_faces if g is not f]
            if nb:
                k, n = Counter(nb).most_common(1)[0]
                if k != lab[f.index] and n >= 2 and n == len(nb): new[f.index] = k
        lab[:] = new
# the finished car sorted faces by texture colour, so the scan's painted-on highlights and shadows on the body came out
# as small trim/misc patches inside the paint. A small patch that is mostly ringed by paint and is not dark in the
# texture and is blue like the paint or a near-white highlight (grey glass, black vents, red lights stay) goes back to paint.
img = next(n.image for m in bpy.data.materials if m.name == 'paint_body' for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
W, H = img.size; PX = img.pixels[:]
uvl = bm.loops.layers.uv.active
def rgb(f):
    u = sum(l[uvl].uv[0] for l in f.loops) / 3; v = sum(l[uvl].uv[1] for l in f.loops) / 3
    x = min(W - 1, max(0, int((u % 1) * W))); y = min(H - 1, max(0, int((v % 1) * H))); i = (y * W + x) * 4
    return PX[i], PX[i + 1], PX[i + 2]
AREA_MAX, RING, DARK = 0.3, 0.4, 0.06
absorbed = 0
for _ in range(3):
    seen = set()
    for f in bm.faces:
        if f.index in seen or mat_of[f.index] == 'paint_body' or trees[part_of[f.index]][0].name != 'body': continue
        k = mat_of[f.index]; comp = [f]; seen.add(f.index); q = [f]
        while q:
            g = q.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and mat_of[h.index] == k and part_of[h.index] == part_of[f.index]:
                        seen.add(h.index); comp.append(h); q.append(h)
        area = sum(g.calc_area() for g in comp)
        if area > AREA_MAX: continue
        ids = {g.index for g in comp}
        ring = [mat_of[h.index] for g in comp for e in g.edges for h in e.link_faces if h.index not in ids]
        if not ring or sum(r == 'paint_body' for r in ring) / len(ring) < RING: continue
        # paint-like only: blue like the body, or a near-white baked highlight; grey glass, black vents and red lights stay
        r_, g_, b_ = (sum(rgb(g)[i] * g.calc_area() for g in comp) / area for i in range(3))
        L_ = 0.2126 * r_ + 0.7152 * g_ + 0.0722 * b_
        if L_ < DARK or not (b_ > 1.6 * r_ and b_ > 1.25 * g_ or L_ > 0.45): continue
        for g in comp: mat_of[g.index] = 'paint_body'
        absorbed += len(comp)
print('PAINT patches absorbed: %d faces' % absorbed)
# split into the named parts, each with the finished part's pivot and material slots
mats = {m.name: m for m in bpy.data.materials if m.name in names}
out_objs = []
for i, (o, _, _) in enumerate(trees):
    b2 = bm.copy(); b2.faces.ensure_lookup_table()
    bmesh.ops.delete(b2, geom=[f for f in b2.faces if part_of[f.index] != i], context='FACES')
    slots = [n for n in names if any(mat_of[j] == n for j in range(len(mat_of)) if part_of[j] == i)]
    b2.faces.ensure_lookup_table()
    keep = [j for j in range(len(part_of)) if part_of[j] == i]
    for f, j in zip(b2.faces, keep): f.material_index = slots.index(mat_of[j])
    b2.transform(o.matrix_world.inverted())
    me = bpy.data.meshes.new(o.name + '_new'); b2.to_mesh(me); b2.free()
    for n in slots: me.materials.append(mats[n])
    ob = bpy.data.objects.new(o.name + '_new', me); ob.matrix_world = o.matrix_world.copy(); bpy.context.scene.collection.objects.link(ob)
    print('PART %-14s %6d tris  %s' % (o.name, len(me.polygons), ', '.join('%s %d' % (n, sum(1 for j in keep if mat_of[j] == n)) for n in slots)))
    out_objs.append((o.name, ob))
bm.free()
for o in parts + [R]: bpy.data.objects.remove(o)
for m in list(bpy.data.materials):
    if m.users == 0: bpy.data.materials.remove(m)
for n, ob in out_objs: ob.name = n; ob.data.name = n
for o in bpy.context.selected_objects: o.select_set(False)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_animations=False,
                          export_skins=False, export_morph=False, export_normals=True, export_tangents=False, export_draco_mesh_compression_enable=False)
print('WROTE', OUT)
