"""Prepare a frozen, debadged, game-ready truck base from a source model + base profile.

python engine/customize/prep_base.py engine/customize/bases/base_truck_01.json OUT_DIR

Writes OUT_DIR/<id>.glb, OUT_DIR/<id>.base.json (mount points, wheel data, mesh hashes, removals)
and OUT_DIR/accessories/<acc>.glb for parts split off as accessories (e.g. the camper shell).
The source file is never modified.
"""
import bpy, re, sys, os, json, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine.customize import kit

prof_path, out_dir = sys.argv[1], sys.argv[2]
P = kit.load_json(prof_path)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = os.path.join(ROOT, P['source']['file'])
kit.reset()
objs = [o for o in kit.import_glb(src) if o.type == 'MESH']
for o in objs:  # bake import transforms into world-space meshes, no parents
    mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = kit.Matrix.Identity(4)
log = {'removed_brand_marks': [], 'split_accessories': {}, 'source_sha256': kit.sha256_file(src)}
src_tris = sum(kit.tris(o) for o in objs)

# 1) remove manufacturer marks (logged by name)
for pat, why in P['remove_brand_marks'].items():
    for o in [o for o in objs if re.search(pat, o.name)]:
        log['removed_brand_marks'].append({'part': o.name, 'what': why, 'tris': kit.tris(o)})
        objs.remove(o); bpy.data.objects.remove(o)

# 2) wheels: group parts, find centres (Blender: x right, y forward(nose +Y), z up)
wheels = {}
for k, pat in P['wheels'].items():
    parts = [o for o in objs if re.search(pat, o.name)]
    lo, hi = kit.world_bounds(parts)
    wheels[k] = {'parts': parts, 'centre': (lo + hi) / 2, 'radius': (hi.z - lo.z) / 2, 'width': hi.x - lo.x}
    for o in parts:
        objs.remove(o)
r0 = sum(w['radius'] for w in wheels.values()) / 4
yf = (wheels['FL']['centre'].y + wheels['FR']['centre'].y) / 2
yr = (wheels['RL']['centre'].y + wheels['RR']['centre'].y) / 2
zc = sum(w['centre'].z for w in wheels.values()) / 4
shift = Vector((0, -(yf + yr) / 2, r0 - zc))          # origin midway between axles, ground at z=0
allm = objs + [o for w in wheels.values() for o in w['parts']]
for o in allm:
    o.data.transform(kit.Matrix.Translation(shift))
for w in wheels.values():
    w['centre'] = w['centre'] + shift

# 2b) base correction (logged): underside faces inside the rear tyre envelope are removed. C15's underside
# shell runs through the inner dual tyres (found by the pilot's clearance check, 2026-11-09).
log['corrections'] = []
for cut in P.get('wheel_tub_cuts', []):
    tgt = [o for o in objs if re.search(cut['part'], o.name)]
    for k in cut['wheels']:
        w = wheels[k]; c = w['centre']; rr = w['radius'] * cut['radius_scale'] + cut['margin_m']
        x0, x1 = c.x - w['width'] / 2 - cut['margin_m'], c.x + w['width'] / 2 + cut['margin_m']
        for o in tgt:
            bm = kit.bmesh.new(); bm.from_mesh(o.data)
            kill = [f for f in bm.faces if x0 <= f.calc_center_median().x <= x1 and
                    math.hypot(f.calc_center_median().y - c.y, f.calc_center_median().z - c.z) <= rr]
            n = len(kill); kit.bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
            log['corrections'].append({'part': o.name, 'wheel': k, 'faces_removed': n, 'envelope_radius_m': round(rr, 4),
                                       'why': 'underside shell passed through the inner dual tyre (pre-existing in C15)'})

for cut in P.get('liner_inner_gap', []):   # widen rear arch liners outward-anchored so the inner wall clears the inner dual
    for o in [o for o in objs if re.search(cut['part'], o.name)]:
        lo_o, hi_o = kit.world_bounds([o]); left = (lo_o.x + hi_o.x) < 0
        w = wheels['RL' if left else 'RR']; inner_face = w['centre'].x + (w['width'] / 2 if left else -w['width'] / 2)
        anchor = lo_o.x if left else hi_o.x; inner = hi_o.x if left else lo_o.x
        gap0 = abs(inner - inner_face); target = cut['gap_m']
        if gap0 < target:
            new_inner = inner_face + (target if left else -target)
            f = (new_inner - anchor) / (inner - anchor)
            o.data.transform(kit.Matrix.Translation((anchor, 0, 0)) @ kit.Matrix.Diagonal((f, 1, 1, 1)) @ kit.Matrix.Translation((-anchor, 0, 0)))
            log['corrections'].append({'part': o.name, 'inner_wall_gap_mm': {'from': round(gap0 * 1000, 1), 'to': round(target * 1000, 1)},
                                       'x_scale_about_outer_edge': round(f, 4), 'why': 'rear tyres were 3-5 mm from the arch liner at the closest point (pilot clearance check); pre-existing in C15'})

# 3) split accessories off the base
acc_objs = {}
for acc, pats in P.get('split_accessories', {}).items():
    acc_objs[acc] = [o for o in objs if any(re.search(p, o.name) for p in pats)]
    for o in acc_objs[acc]:
        objs.remove(o)
    log['split_accessories'][acc] = [o.name for o in acc_objs[acc]]
for acc, rules in P.get('split_by_region', {}).items():   # one source part shared by base and accessory: cut by position
    for rule in rules:
        for o in [o for o in objs if re.search(rule['part'], o.name)]:
            cut_y = -(rule['gltf_z_min'] + (-shift.y))   # glTF z (source frame) -> Blender y after the shift
            twin = o.copy(); twin.data = o.data.copy(); twin.name = o.name + '_' + acc; bpy.context.scene.collection.objects.link(twin)
            for ob_, keep_rear in ((o, False), (twin, True)):
                bm = kit.bmesh.new(); bm.from_mesh(ob_.data)
                kill = [f for f in bm.faces if (f.calc_center_median().y < cut_y) != keep_rear]
                kit.bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(ob_.data); bm.free()
            acc_objs.setdefault(acc, []).append(twin)
            log['split_accessories'].setdefault(acc, []).append(f"{o.name} (faces behind glTF z {rule['gltf_z_min']} m in the source frame)")

# 4) game LOD: planar dissolve, then collapse to budget (body total, per wheel)
def lod(parts, budget):
    for o in parts:
        bpy.context.view_layer.objects.active = o
        m = o.modifiers.new('pl', 'DECIMATE'); m.decimate_type = 'DISSOLVE'
        m.angle_limit = math.radians(P['game_lod']['planar_dissolve_deg']); m.delimit = {'MATERIAL', 'SEAM', 'SHARP'}
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='pl')
        bm = kit.bmesh.new(); bm.from_mesh(o.data); kit.bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    total = sum(kit.tris(o) for o in parts)
    if total > budget:  # proportional collapse, small parts (<300 tris) kept whole
        big = [o for o in parts if kit.tris(o) >= 300]; small = total - sum(kit.tris(o) for o in big)
        ratio = (budget - small) / max(1, total - small)
        for o in big:
            kit.decimate_to(o, max(300, int(kit.tris(o) * ratio)))
    return sum(kit.tris(o) for o in parts)
body_tris = lod(objs, P['game_lod']['body_max_tris'])
for w in wheels.values():
    lod(w['parts'], P['game_lod']['wheel_max_tris'])

# 5) materials: paint gets the game's paint name, rims a recipe-addressable name
def rename_mats(parts, olds, new):
    for o in parts:
        for i, m in enumerate(o.data.materials):
            if m and m.name.split('.')[0] in olds:
                if new not in bpy.data.materials:
                    m.copy().name = new
                o.data.materials[i] = bpy.data.materials[new]
rename_mats(objs + [o for v in acc_objs.values() for o in v], P['paint_materials'], 'paint_body')
rename_mats([o for w in wheels.values() for o in w['parts']], P['wheel_rim_materials'], 'wheel_rim')

# 6) merge by material (fewer draw calls), build the node tree
root = kit.empty(P['id'], (0, 0, 0), extras={'birco_base': P['id'], 'birco_version': P['version']})
body = kit.empty('body', (0, 0, 0), root)
merged_body = []
mats = {}
for o in objs:
    mats.setdefault(o.data.materials[0].name if o.data.materials else 'none', []).append(o)
for mn, parts in sorted(mats.items()):
    j = kit.join(parts, 'body_' + mn.split('.')[0]); kit.parent_keep(j, body); merged_body.append(j)
wheel_nodes = {}
for k, w in wheels.items():
    wn = kit.empty('wheel_' + k, w['centre'], root)
    groups = {}
    for o in w['parts']:
        groups.setdefault(o.data.materials[0].name if o.data.materials else 'none', []).append(o)
    for mn, parts in sorted(groups.items()):
        j = kit.join(parts, f'wheel_{k}_' + mn.split('.')[0])
        kit.set_origin(j, w['centre']); kit.parent_keep(j, wn)
    wheel_nodes[k] = wn

# 7) mount points from the geometry (raycasts on the base body)
bvh = kit.bvh_of(merged_body)
lo, hi = kit.world_bounds(merged_body)
def probe_y(gz):  # glTF z (nose -Z) -> Blender y after the shift
    return -gz + shift.y
mounts = {}
y_roof = probe_y(P['mounts']['roof']['probe_gltf_z']); z_roof = kit.raycast_down(bvh, 0, y_roof)
mounts['roof'] = (0, y_roof, z_roof.z)
y_bed = probe_y(P['mounts']['bed']['probe_gltf_z']); z_bed = kit.raycast_down(bvh, 0, y_bed, z_top=1.2)
mounts['bed'] = (0, y_bed, z_bed.z)
fb = [o for o in merged_body if 'bumper' in o.name]
blo, bhi = kit.world_bounds(fb)
mounts['bumper_F'] = (0, bhi.y, (blo.z + bhi.z) / 2)
mounts['hitch'] = (0, lo.y, 0.5)
mnodes = {k: kit.empty('mount_' + k, v, body, {'birco_mount': k}) for k, v in mounts.items()}
for k, wn in wheel_nodes.items():
    kit.empty('mount_hub_' + k, wn.location, wn, {'birco_mount': 'hub_' + k})
under = min((kit.world_bounds([o])[0].z for o in merged_body if 'steel_underbody' not in o.name), default=0)
ride = {'ground_to_body_bottom_m': round(under, 4), 'wheel_radius_m': round(r0, 4)}
kit.empty('mount_suspension', (0, 0, r0), body, {'birco_mount': 'suspension', 'ride_height_m': ride['ground_to_body_bottom_m']})

# 8) accessories split off: origin at their mount, exported alone
acc_out = {}
for acc, parts in acc_objs.items():
    if not parts:
        continue
    pm = {}
    for o in parts:
        pm.setdefault(o.data.materials[0].name, []).append(o)
    an = kit.empty('acc_' + acc, mounts['bed'], extras={'birco_accessory': acc, 'birco_mount': 'bed'})
    for mn, ps in sorted(pm.items()):
        j = kit.join(ps, f'acc_{acc}_' + mn.split('.')[0]); kit.set_origin(j, mounts['bed']); kit.parent_keep(j, an)
    an.location = (0, 0, 0)
    kids = list(an.children)
    p = os.path.join(out_dir, 'accessories', acc + '.glb')
    kit.export_glb(p, [an] + kids)
    acc_out[acc] = {'file': os.path.relpath(p, out_dir), 'tris': sum(kit.tris(c) for c in kids), 'mount': 'bed'}
    for c in kids:
        bpy.data.objects.remove(c)
    bpy.data.objects.remove(an)

# 9) hashes + export
bpy.context.scene['birco'] = {'kind': 'truck_base', 'id': P['id'], 'version': P['version']}
glb = os.path.join(out_dir, P['id'] + '.glb')
kit.export_glb(glb)
body_tris_final = sum(kit.tris(o) for o in merged_body)
wheel_tris_final = {k: sum(kit.tris(c) for c in wn.children if c.type == 'MESH') for k, wn in wheel_nodes.items()}
# hashes are taken from the exported file as the game and assembler will read it
kit.reset(); kit.import_glb(glb)
hashes = {o.name: kit.mesh_hash(o) for o in bpy.context.scene.objects if o.type == 'MESH'}
wb = yf - yr
manifest = {
    'schema': 'birco-base/1', 'id': P['id'], 'version': P['version'], 'class': P['class'], 'status': P['status'],
    'source': P['source'] | {'sha256': log['source_sha256']},
    'file': os.path.basename(glb), 'file_sha256': kit.sha256_file(glb), 'bytes': os.path.getsize(glb),
    'axes': 'glTF Y-up, metres, nose -Z, ground y=0, origin midway between axles',
    'dims_m': {'L': round(hi.y - lo.y, 4), 'W_body': round(hi.x - lo.x, 4), 'H': round(hi.z, 4), 'wheelbase': round(wb, 4)},
    'wheels': {k: {'centre_gltf': [round(w['centre'].x, 4), round(w['centre'].z, 4), round(-w['centre'].y, 4)],
                   'radius_m': round(w['radius'], 4), 'width_m': round(w['width'], 4), 'dual': k[0] == 'R'} for k, w in wheels.items()},
    'mounts_gltf': {k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in mounts.items()},
    'ride': ride,
    'tris': {'source_total': src_tris, 'body': body_tris_final, 'wheels': wheel_tris_final},
    'mesh_hashes': hashes, 'base_geometry_hash': kit.combined_hash(hashes),
    'removed_brand_marks': log['removed_brand_marks'], 'corrections': log['corrections'], 'accessories_split': acc_out,
}
kit.save_json(os.path.join(out_dir, P['id'] + '.base.json'), manifest)
print('BASE', json.dumps({k: manifest[k] for k in ('dims_m', 'tris', 'bytes', 'mounts_gltf')}))
