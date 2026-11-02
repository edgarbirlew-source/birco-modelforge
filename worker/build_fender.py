"""ModelForge geometry worker: build the fender_FL subdivision master in Blender (headless).

Usage:  python build_fender.py cage.json out_dir [--render]
Input:  cage.json from geometry/export_cage.mjs (quad cage, crease rows, params, sockets, JS preview grid).
Output: out_dir/fender_FL_master.glb   (SubD level 2 applied + 0.9 mm solidify, named node, sockets, extras)
        out_dir/fender_FL_cage.glb     (editable low-poly quad cage, creases as attribute)
        out_dir/worker_report.json     (counts, manifold check, extents, JS-vs-Blender parity, hashes, timings)
        out_dir/six_view_*.png         (with --render; Cycles CPU)
Blender is used as a separate process (GPL program, our scripts and data are ours).
"""
import sys, json, time, math, hashlib, os
import bpy, bmesh
from mathutils import Vector
from mathutils.kdtree import KDTree

t0 = time.time()
args = [a for a in sys.argv[1:] if not a.startswith('--')]
cage_path, out = args[0], args[1]
render = '--render' in sys.argv
os.makedirs(out, exist_ok=True)
C = json.load(open(cage_path))
G, creases = C['cage'], set(C['creaseRows'])
n, m = len(G), len(G[0])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# glTF is Y-up; Blender is Z-up. The exporter converts +Y-up on export, so build in Blender axes:
# blender (x, y, z) = (gx, -gz, gy)
def b(P): return (P[0], -P[2], P[1])

mesh = bpy.data.meshes.new('fender_FL_cage')
verts = [b(G[i][j]) for i in range(n) for j in range(m)]
faces = []
for i in range(n - 1):
    for j in range(m - 1):
        a, bb, c, d = i*m+j, (i+1)*m+j, (i+1)*m+j+1, i*m+j+1
        faces.append((a, d, c, bb))
mesh.from_pydata(verts, [], faces)
mesh.update()
crease = mesh.attributes.new('crease_edge', 'FLOAT', 'EDGE')
nc = 0
for e in mesh.edges:
    v0, v1 = e.vertices
    i0, j0 = divmod(v0, m); i1, j1 = divmod(v1, m)
    if j0 == j1 and j0 in creases:
        crease.data[e.index].value = 1.0; nc += 1
vcrease = mesh.attributes.new('crease_vert', 'FLOAT', 'POINT')
for i, j in C['corners']:
    vcrease.data[i*m+j].value = 1.0
obj = bpy.data.objects.new('fender_FL', mesh)
scene.collection.objects.link(obj)

# material (separate record in ModelForge; this is only the export binding)
mat = bpy.data.materials.new('paint_fender_FL')
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.022, 1)
bsdf.inputs['Metallic'].default_value = 0.6
bsdf.inputs['Roughness'].default_value = 0.35
for k in ('Coat Weight', 'Clearcoat'):
    if k in bsdf.inputs: bsdf.inputs[k].default_value = 1.0; break
mesh.materials.append(mat)
for p in mesh.polygons: p.use_smooth = True

# export the cage itself (editable master)
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'fender_FL_cage.glb'), export_format='GLB', use_selection=True, export_extras=True, export_apply=False)

sub = obj.modifiers.new('SubD', 'SUBSURF')
sub.levels = sub.render_levels = 2
sub.boundary_smooth = 'PRESERVE_CORNERS'
sub.use_limit_surface = False          # parity with the browser preview (same refinement points)
sub.use_creases = True

# parity: evaluated SubD (before thickness) vs the JS preview grid
dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg).to_mesh()
kd = KDTree(len(ev.vertices))
for k, v in enumerate(ev.vertices): kd.insert(v.co, k)
kd.balance()
dists = [kd.find(Vector(b(P)))[2] for col in C['preview_grid'] for P in col]
parity = {'js_points': len(dists), 'blender_points': len(ev.vertices), 'max_mm': round(max(dists)*1000, 3), 'mean_mm': round(sum(dists)/len(dists)*1000, 4)}
obj.evaluated_get(dg).to_mesh_clear()

sol = obj.modifiers.new('Thickness', 'SOLIDIFY')
sol.thickness = 0.0009; sol.offset = 1.0; sol.use_even_offset = True

# apply to a copy for checks and export
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
bm = bmesh.new(); bm.from_mesh(me)
nonman = sum(1 for e in bm.edges if not e.is_manifold)
tris = sum(len(f.verts) - 2 for f in bm.faces)
quads = sum(1 for f in bm.faces if len(f.verts) == 4)
xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
q = sorted((round(v.co.x*1000), round(v.co.y*1000), round(v.co.z*1000)) for v in bm.verts)
geom_hash = hashlib.sha256(json.dumps(q).encode()).hexdigest()
bm.free()

# extras on the node (component identity survives GLB round trip)
obj['birco_component'] = C['component']['id']
obj['birco_schema'] = 'birco-component/1'
obj['birco_version'] = 'g1'
obj['birco_geom_hash'] = geom_hash
obj['birco_status'] = 'draft'
obj['birco_reference_status'] = 'blueprint derived from AI render; not owner-verified'

for s in C['sockets']:
    e = bpy.data.objects.new(s['name'], None)
    e.empty_display_size = 0.03
    e.location = b(s['pos'])
    e['birco_socket'] = True; e['accepts'] = ','.join(s['accepts'])
    scene.collection.objects.link(e); e.parent = obj

bpy.ops.object.select_all(action='SELECT')
glb = os.path.join(out, 'fender_FL_master.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_extras=True, export_apply=True)

report = {
    'schema': 'modelforge-worker-report/1', 'component': C['component']['id'], 'blender': bpy.app.version_string,
    'cage': {'quads': len(faces), 'verts': len(verts), 'crease_edges': nc},
    'master': {'tris': tris, 'quads': quads, 'non_manifold_edges': nonman,
               'extent_m': {'x': round(max(xs)-min(xs), 4), 'z_len': round(max(ys)-min(ys), 4), 'height': round(max(zs)-min(zs), 4)},
               'geom_hash_1mm': geom_hash, 'glb_bytes': os.path.getsize(glb)},
    'parity_js_vs_blender_level2': parity,
    'build_seconds': round(time.time()-t0, 2),
}

if render:
    t1 = time.time()
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 24
    scene.render.resolution_x, scene.render.resolution_y = 480, 360
    world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.57, 0.6, 1)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3
    sun.rotation_euler = (math.radians(50), 0, math.radians(30)); scene.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam
    cen = Vector(((max(xs)+min(xs))/2, (max(ys)+min(ys))/2, (max(zs)+min(zs))/2))
    views = {'front': (0, -1, 0), 'rear': (0, 1, 0), 'left_driver': (-1, 0, 0), 'right_inner': (1, 0, 0), 'top': (0, 0, 1), 'persp': (-1, -0.8, 0.6)}
    for name, d in views.items():
        dv = Vector(d).normalized()
        if name == 'persp': cam.data.type = 'PERSP'; cam.data.lens = 50; cam.location = cen + dv*4.2
        else: cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.9; cam.location = cen + dv*4
        up = Vector((0, 1, 0)) if name == 'top' else Vector((0, 0, 1))
        cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y' if name != 'top' else 'Y').to_euler() if name != 'top' else (0, 0, 0)
        if name != 'top':
            cam.rotation_euler = (cen - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(out, f'six_view_{name}.png')
        bpy.ops.render.render(write_still=True)
    report['render_seconds'] = round(time.time()-t1, 1)

json.dump(report, open(os.path.join(out, 'worker_report.json'), 'w'), indent=1)
print(json.dumps(report, indent=1))
