"""Assemble a customized truck from a recipe (birco-truck-recipe/1) and export a game-ready GLB.

python engine/customize/assemble.py RECIPE.json OUT.glb REPORT.json [--renders DIR]

Order: load the frozen base -> materials (paint, rims) -> decals -> accessories at their mounts
-> lift/tyres (node transforms only) -> checks -> export. The base meshes are never edited:
the report proves it by re-hashing every base mesh against the base manifest.
"""
import bpy, bmesh, sys, os, json, math, re
from mathutils import Vector, Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from engine.customize import kit

GAME_STEER_DEG = 25.8  # car-game src/game.js carState: steer = steerS * 0.45 rad
args = [a for a in sys.argv[1:] if not a.startswith('--')]
recipe_path, out_glb, report_path = args[:3]
renders = sys.argv[sys.argv.index('--renders') + 1] if '--renders' in sys.argv else None
R = kit.load_json(recipe_path)
assert R.get('schema') == 'birco-truck-recipe/1', 'not a birco-truck-recipe/1 file'
P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)

def g2b(v):  # glTF (x, y up, z back) -> Blender (x, y fwd, z up)
    return Vector((v[0], -v[2], v[1]))

def b2g(v):
    return [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]

rep = {'schema': 'birco-truck-build-report/1', 'recipe': os.path.relpath(recipe_path, ROOT), 'recipe_id': R['id'], 'checks': {}, 'notes': []}
chk = rep['checks']
def check(name, ok, **info):
    chk[name] = {'pass': bool(ok), **info}

# ---- 1) base
kit.reset()
base_file = P(R['base']['file'])
manifest = kit.load_json(os.path.splitext(base_file)[0] + '.base.json')
check('base_file_matches_recipe', kit.sha256_file(base_file) == manifest['file_sha256'] and manifest['version'] == R['base']['version']
      and manifest['base_geometry_hash'] == R['base']['base_geometry_hash'],
      base=manifest['id'], version=manifest['version'], base_geometry_hash=manifest['base_geometry_hash'])
kit.import_glb(base_file)
ob = {o.name: o for o in bpy.context.scene.objects}
body, wheels = ob['body'], {k: ob['wheel_' + k] for k in ('FL', 'FR', 'RL', 'RR')}
for wn in wheels.values():
    wn.rotation_mode = 'XYZ'   # the glTF importer uses quaternions; steering below turns about Z
base_mesh_names = set(manifest['mesh_hashes'])
body_meshes = [o for o in body.children if o.type == 'MESH']
mounts = {o['birco_mount']: o for o in bpy.context.scene.objects if o.type == 'EMPTY' and 'birco_mount' in o.keys()}

# ---- 2) materials (paint, rims): values only, geometry untouched
def principled(name):
    m = bpy.data.materials.get(name)
    return m, (m.node_tree.nodes.get('Principled BSDF') if m and m.use_nodes else None)
for name, spec in {**{'paint_body': R['paint']['body']}, **R.get('materials', {})}.items():
    m, b = principled(name)
    if not b:
        rep['notes'].append(f'material {name} not in base'); continue
    if b.inputs['Base Color'].is_linked:   # a texture would carry photo light; recipes use clean colours
        for l in list(b.inputs['Base Color'].links):
            m.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value = kit.srgb_to_linear(spec['srgb']) + (1.0,)
    b.inputs['Metallic'].default_value = spec.get('metallic', 0.0)
    b.inputs['Roughness'].default_value = spec.get('roughness', 0.5)
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = spec.get('clearcoat', 0.0)
paint_tex = [n for n in principled('paint_body')[0].node_tree.nodes if n.type == 'TEX_IMAGE']
check('paint_has_no_photo_texture', not paint_tex, textures_on_paint=len(paint_tex))

# ---- 3) decals: vector text, conformed to the panel 1.5 mm proud, children of the body
bvh_body = kit.bvh_of(body_meshes)
FACING = {'L': Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))), 'R': Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))),
          'rear': Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))}
NORMAL = {'L': Vector((-1, 0, 0)), 'R': Vector((1, 0, 0)), 'rear': Vector((0, -1, 0))}
decal_objs, decal_stats = [], {}
for d in R.get('decals', []):
    bpy.ops.object.text_add(location=(0, 0, 0)); t = bpy.context.active_object
    t.data.body = d['text']; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = 1.0
    t.data.resolution_u = 6; t.data.fill_mode = 'FRONT'
    bpy.ops.object.convert(target='MESH'); t = bpy.context.active_object; t.name = 'decal_' + d['id']
    lo, hi = kit.world_bounds([t]); s = d['height_m'] / max(1e-6, hi.y - lo.y)
    me = t.data; me.transform(Matrix.Scale(s, 4))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
    lo, hi = Vector((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), 0)), Vector((max(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts), 0))
    step = 0.008   # cut long fill triangles so the text can follow curved panels
    for ax, (a, b) in ((Vector((1, 0, 0)), (lo.x, hi.x)), (Vector((0, 1, 0)), (lo.y, hi.y))):
        x = a + step
        while x < b:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=ax * x, plane_no=ax); x += step
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    M = FACING[d['side']].to_4x4(); n = NORMAL[d['side']]
    c = g2b(d['centre_gltf'])
    me.transform(M)
    gaps, miss = [], 0
    for v in me.vertices:
        p = c + v.co
        hit = bvh_body.ray_cast(p + n * 0.15, -n, 0.4)
        if hit[0] is None:
            miss += 1; v.co = p; continue
        v.co = hit[0] + n * d.get('proud_m', 0.0015)
    for v in me.vertices:
        loc, nrm, idx, dist = bvh_body.find_nearest(v.co); gaps.append(dist)
    mat = kit.material('decal_' + d['id'], d['srgb'], 0.0, d.get('roughness', 0.45))
    me.materials.clear(); me.materials.append(mat)
    t.parent = body
    decal_objs.append(t)
    decal_stats[d['id']] = {'tris': kit.tris(t), 'verts_off_panel': miss, 'gap_mm_min': round(min(gaps) * 1000, 2), 'gap_mm_max': round(max(gaps) * 1000, 2)}
check('decals_on_panel', all(s['verts_off_panel'] == 0 and 0.5 <= s['gap_mm_min'] and s['gap_mm_max'] <= 3.0 for s in decal_stats.values()),
      limit='every vertex 0.5-3.0 mm from the panel', decals=decal_stats)

# ---- 4) accessories at named mounts
acc_lib = {os.path.splitext(f)[0]: kit.load_json(os.path.join(ROOT, 'engine/customize/accessories', f))
           for f in os.listdir(os.path.join(ROOT, 'engine/customize/accessories')) if f.endswith('.json')}
acc_report = {}
for a in R.get('accessories', []):
    spec = acc_lib[a['id']]
    assert spec['version'] == a['version'], f"{a['id']}: recipe wants {a['version']}, library has {spec['version']}"
    mount = mounts[a['mount']]
    assert a['mount'] == spec['mount'], f"{a['id']} mounts on {spec['mount']}, not {a['mount']}"
    new = kit.import_glb(P(spec['file']))
    root = [o for o in new if o.type == 'EMPTY' and o.parent is None][0]
    root.location = mount.matrix_world.translation + g2b(a.get('offset_m', [0, 0, 0]))
    bpy.context.view_layer.update()
    kit.parent_keep(root, body)
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    info = {'mount': a['mount'], 'origin_gltf': b2g(root.matrix_world.translation), 'tris': sum(kit.tris(o) for o in meshes)}
    feet = [o for o in meshes if '_foot_' in o.name]
    if feet:   # stretch each foot so its sole sits on the roof
        info['feet'] = {}
        for f in feet:
            sole = f.matrix_world.translation
            hit = bvh_body.ray_cast(sole + Vector((0, 0, 0.3)), Vector((0, 0, -1)), 1.0)
            dz = sole.z - hit[0].z - 0.0005   # sole 0.5 mm above the paint (no coplanar faces)
            foot_h = f.dimensions.z
            f.scale.z = (foot_h + dz) / foot_h; f.location.z -= dz
            bpy.context.view_layer.update()
            info['feet'][f.name] = {'roof_below_mm': round(dz * 1000, 1)}
    bpy.context.view_layer.update()
    bvh_acc = kit.bvh_of(meshes)
    overl = len(bvh_acc.overlap(bvh_body))
    gaps = []
    for o in (feet or meshes):
        vs = kit.world_verts(o)
        lowest = min(v.z for v in vs)
        gaps += [bvh_body.find_nearest(v)[3] for v in vs if v.z < lowest + 0.002]
    per = {}
    for o in body_meshes:
        n = len(bvh_acc.overlap(kit.bvh_of([o])))
        if n:
            per[o.name] = n
    info['intersections_by_body_part'] = per
    info['contact_gap_mm'] = round(min(gaps) * 1000, 2) if gaps else None
    info['body_intersections'] = overl
    acc_report[a['id']] = info
    a['_root'] = root
for k, v in acc_report.items():
    tol = acc_lib[k]['seat_gap_max_mm']
    check(f'accessory_{k}_seated', v['contact_gap_mm'] is not None and v['contact_gap_mm'] <= tol, limit_mm=tol, note=acc_lib[k].get('seat_note', ''),
          **{x: v[x] for x in ('contact_gap_mm', 'mount')})
    check(f'accessory_{k}_no_clipping', v['body_intersections'] == 0, intersecting_triangle_pairs=v['body_intersections'], by_part=v['intersections_by_body_part'])

# ---- 5) clearance helper (tyre vs body, accessories and decals included)
def clearance(tag):
    bpy.context.view_layer.update()
    obst = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not re.match(r'^wheel_', o.name)]
    bvh_b = kit.bvh_of(obst)
    out = {}
    for k, wn in wheels.items():
        tyres = [o for o in wn.children if o.type == 'MESH' and 'tyre' in o.name]
        rims = [o for o in wn.children if o.type == 'MESH' and 'tyre' not in o.name]
        states = [('straight', 0)] + ([('game_lock_L', GAME_STEER_DEG), ('game_lock_R', -GAME_STEER_DEG), ('lock35_L', 35), ('lock35_R', -35)] if k[0] == 'F' else [])
        res = {}
        rz0 = wn.rotation_euler.z
        for nm, deg in states:
            wn.rotation_euler.z = rz0 + math.radians(deg); bpy.context.view_layer.update()
            bvh_t = kit.bvh_of(tyres)
            inter = len(bvh_t.overlap(bvh_b))
            d = min(bvh_b.find_nearest(v)[3] for o in tyres for v in kit.world_verts(o, 3))
            hit_parts = {o.name: n for o in obst if (n := len(bvh_t.overlap(kit.bvh_of([o]))))} if inter else {}
            res[nm] = {'min_gap_mm': round(d * 1000, 1), 'intersections': inter, 'intersecting_parts': hit_parts}
        wn.rotation_euler.z = rz0; bpy.context.view_layer.update()
        hub = len(kit.bvh_of(rims).overlap(bvh_b)) if rims else 0
        res['hub_contact_info'] = {'rim_hub_vs_body_pairs': hub, 'note': 'rim/hub against the axle and underbody: expected contact, not counted'}
        out[k] = res
    return out
rep['clearance_before_lift'] = clearance('stock')

# ---- 6) lift / tyres / spacers: node transforms only
lift = R.get('lift')
r0 = manifest['wheels']['FL']['radius_m']
under0 = min(kit.world_bounds([o])[0].z for o in body_meshes if 'steel_underbody' not in o.name)
if lift:
    spec = acc_lib[lift['id']]['params']
    for p in ('lift_in', 'tire_diameter_in', 'tire_width_scale', 'track_spacer_mm'):
        v = lift.get(p, spec[p]['default'])
        assert spec[p]['min'] <= v <= spec[p]['max'], f'{p}={v} outside {spec[p]["min"]}..{spec[p]["max"]}'
    r1 = lift['tire_diameter_in'] * kit.IN / 2
    k = r1 / r0
    body.location.z += lift['lift_in'] * kit.IN + (r1 - r0)
    for key, wn in wheels.items():
        wn.scale = (lift.get('tire_width_scale', 1.0), k, k)   # local X = axle: width and diameter are separate
        wn.location.z = r1
        wn.location.x += math.copysign(lift.get('track_spacer_mm', 0) / 1000, wn.location.x)
    bpy.context.view_layer.update()
    under1 = min(kit.world_bounds([o])[0].z for o in body_meshes if 'steel_underbody' not in o.name)
    want = lift['lift_in'] * kit.IN + (r1 - r0)
    got = under1 - under0
    check('ride_height_change', abs(got - want) <= 0.25 * kit.IN, expected_in=round(want / kit.IN, 3), measured_in=round(got / kit.IN, 3), limit_in=0.25,
          tyre_diameter_in={'from': round(2 * r0 / kit.IN, 2), 'to': lift['tire_diameter_in']})
rep['clearance_after_lift'] = clearance('lifted')
def worst(cl, states=None):
    return min(v['min_gap_mm'] for w in cl.values() for s, v in w.items() if 'min_gap_mm' in v and (states is None or s in states))
def inters(cl, states=None):
    return sum(v['intersections'] for w in cl.values() for s, v in w.items() if 'intersections' in v and (states is None or s in states))
game_states = ('straight', 'game_lock_L', 'game_lock_R')
check('tyre_clearance_game_lock', inters(rep['clearance_after_lift'], game_states) == 0 and worst(rep['clearance_after_lift'], game_states) >= 10,
      limit='no intersection and >= 10 mm gap, straight and at the game lock (25.8 deg)',
      worst_gap_mm=worst(rep['clearance_after_lift'], game_states), worst_gap_mm_stock=worst(rep['clearance_before_lift'], game_states))
check('tyre_clearance_35deg_info', inters(rep['clearance_after_lift']) == 0,
      note='informational: real-truck lock; the game never steers past 25.8 deg', worst_gap_mm=worst(rep['clearance_after_lift']))

# ---- 7) base unchanged + budgets
now = {o.name: kit.mesh_hash(o) for o in bpy.context.scene.objects if o.name in base_mesh_names}
changed = [n for n in base_mesh_names if now.get(n) != manifest['mesh_hashes'][n]]
check('base_meshes_unchanged', not changed and len(now) == len(base_mesh_names), changed=changed, base_meshes=len(base_mesh_names))
bpy.context.scene['birco'] = {'kind': 'truck_build', 'recipe': R['id'], 'base': manifest['id'], 'base_version': manifest['version']}
kit.export_glb(out_glb)

# ---- 8) measure the exported file (what the game actually receives)
import pygltflib
g = pygltflib.GLTF2().load(out_glb)
def prim_tris(p):
    return (g.accessors[p.indices].count if p.indices is not None else g.accessors[p.attributes.POSITION].count) // 3
node_tris, prims, mats_used = {}, 0, set()
def walk(i, wheel=None):
    n = g.nodes[i]; w = wheel or (n.name if re.match(r'^wheel_(FL|FR|RL|RR)$', n.name or '') else None)
    if n.mesh is not None:
        for p in g.meshes[n.mesh].primitives:
            node_tris[w or 'body'] = node_tris.get(w or 'body', 0) + prim_tris(p)
            mats_used.add(p.material)
        global prims; prims += len(g.meshes[n.mesh].primitives)
    for c in n.children or []:
        walk(c, w)
for r in g.scenes[g.scene or 0].nodes:
    walk(r)
img_bytes = sum(g.bufferViews[im.bufferView].byteLength for im in (g.images or []) if im.bufferView is not None)
size = os.path.getsize(out_glb)
perf = {'file_bytes': size, 'file_mb': round(size / 1048576, 2), 'triangles_total': sum(node_tris.values()), 'triangles_by_game_part': node_tris,
        'gltf_primitives': prims, 'materials': len(mats_used), 'textures': len(g.textures or []), 'texture_bytes': img_bytes,
        'game_draw_calls_estimate': 1 + 4,
        'game_draw_calls_note': 'car-game parseGLB merges every non-wheel node into one body part and each wheel_* subtree into one part: 1 body + 4 wheels'}
rep['performance'] = perf
check('game_file_budget', size <= 15 * 1048576, limit_mb=15, file_mb=perf['file_mb'])
check('game_body_tri_budget', node_tris.get('body', 0) <= 60000, limit=60000, body=node_tris.get('body', 0))
check('game_wheel_tri_budget', all(node_tris.get('wheel_' + k, 0) <= 7000 for k in wheels), limit=7000, **{k: node_tris.get('wheel_' + k, 0) for k in wheels})
check('no_compression_extensions', not (g.extensionsRequired or []), required=g.extensionsRequired or [])
check('four_wheel_nodes', all(any(n.name == 'wheel_' + k for n in g.nodes) for k in wheels))
brand = [n.name for n in g.nodes if re.search(r'badge|oval|logo', n.name or '', re.I)]
check('no_brand_mark_parts', not brand, found=brand, removed=[x['part'] for x in manifest['removed_brand_marks']])
rep['accessories'] = acc_report
rep['resolved'] = {
    'mounts_gltf_after_lift': {k: b2g(o.matrix_world.translation) for k, o in mounts.items()},
    'accessory_origins_gltf': {a['id']: b2g(a['_root'].matrix_world.translation) for a in R.get('accessories', [])},
    'wheel_centres_gltf': {k: b2g(w.matrix_world.translation) for k, w in wheels.items()},
    'overall_height_m': round(kit.world_bounds([o for o in bpy.context.scene.objects if o.type == 'MESH'])[1].z, 4),
}
rep['output'] = {'glb': os.path.relpath(out_glb, ROOT), 'sha256': kit.sha256_file(out_glb)}
rep['pass'] = all(v['pass'] for k, v in chk.items() if not k.endswith('_info'))
kit.save_json(report_path, rep)
print('BUILD', json.dumps({'pass': rep['pass'], 'failed': [k for k, v in chk.items() if not v['pass']], 'perf': perf}))

# ---- 9) optional renders
if renders:
    os.makedirs(renders, exist_ok=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = 1400, 860
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.78, 0.82, 0.88, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sun.rotation_euler = (0.75, 0.15, 2.3); sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=40); fl = bpy.context.active_object; fl.data.materials.append(kit.material('floor', '#9a9c9e', 0, 0.8))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    tag = os.path.splitext(os.path.basename(out_glb))[0]
    for nm, loc, tgt, lens in [('front34', (6.2, 7.0, 2.4), (0, 0.3, 1.0), 45), ('rear34', (-6.0, -7.5, 2.8), (0, -0.3, 1.0), 45),
                               ('side', (-11.0, 0, 1.2), (0, 0, 1.0), 50), ('wheel_FL_lock', (-3.0, 5.2, 0.9), (-0.95, 2.2, 0.55), 40)]:
        cam.location = loc; cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        if nm == 'wheel_FL_lock':
            wheels['FL'].rotation_euler.z += math.radians(GAME_STEER_DEG)
        sc.render.filepath = os.path.join(renders, f'{tag}_{nm}.png'); bpy.ops.render.render(write_still=True)
        if nm == 'wheel_FL_lock':
            wheels['FL'].rotation_euler.z -= math.radians(GAME_STEER_DEG)
