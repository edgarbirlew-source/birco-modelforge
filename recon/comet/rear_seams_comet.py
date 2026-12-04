"""Comet v3.3: trunk-lid seam and body/bumper break cut as real grooves with the shared cutter tools/vehicles/rear_seams.py
(spec tools/vehicles/rear_seams_specs/comet63_v1.json), then a light tidy so the game copy stays under 100k triangles.

  python3 recon/comet/rear_seams_comet.py in.glb out.glb --step=0.016 [--report r.json]

--step  path spacing in metres (the shared tool samples every 4 mm; 16 mm on the game copy, 8 mm on the master keeps the
        boolean from adding ~15k triangles while the grooves stay continuous - checked in close-ups).
After the cut, only faces within 3 cm of a groove (never the groove walls/rim) get a 2 deg limited dissolve to merge the
boolean's slivers, and zero-area islands the cut leaves on the deck lip are deleted (orphan gate).
Tried and dropped: a crease cut into the chrome rear blade the same way came out dashed (the low-poly channel bumper has
several surfaces at that height), so the crease waits for the bumper profile itself."""
import os, sys, json, math, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SPEC = os.path.join(ROOT, 'tools/vehicles/rear_seams_specs/comet63_v1.json')

if '--stage' not in sys.argv:
    a = sys.argv[1:]; src, out = a[0], a[1]
    step = float(([x[7:] for x in a if x.startswith('--step=')] or ['0.016'])[0])
    rep = a[a.index('--report') + 1] if '--report' in a else None
    spec = ([x[7:] for x in a if x.startswith('--spec=')] or [SPEC])[0]
    tmp = tempfile.mkdtemp(); cut = os.path.join(tmp, 'cut.glb'); r = os.path.join(tmp, 'r.json')
    env = dict(os.environ, RS_STEP=str(step))
    subprocess.check_call([sys.executable, __file__, '--stage', 'cut', src, spec, cut, '--report', r], env=env)
    subprocess.check_call([sys.executable, __file__, '--stage', 'tidy', src, cut, out])
    if rep:
        R = json.load(open(r)); R['in'], R['out'], R['step_m'] = src, out, step
        R['tidy'] = json.load(open(out + '.tidy.json')); os.remove(out + '.tidy.json')
        json.dump(R, open(rep, 'w'), indent=1)
    sys.exit(0)

stage = sys.argv[sys.argv.index('--stage') + 1]
if stage == 'cut':
    sys.path.insert(0, os.path.join(ROOT, 'tools/vehicles'))
    import rear_seams as RS
    STEP = float(os.environ.get('RS_STEP', '0.004')); _r = RS.resample
    RS.resample = lambda P, step: _r(P, max(step, STEP))
    i = sys.argv.index('--stage'); sys.argv = [sys.argv[0]] + sys.argv[i + 2:]
    RS.main()
    sys.exit(0)

# tidy
import bpy, bmesh
from mathutils.kdtree import KDTree
orig, src, out = sys.argv[-3], sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src, merge_vertices=False)
OURS = set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=orig, merge_vertices=False)       # v3.5: the uncut skin, kept as the shading-normal source
NSRC = {}
for o in [o for o in bpy.context.scene.objects if o not in OURS]:
    base = o.name.split('.')[0]
    if o.type == 'MESH' and base in ('body_shell', 'deck_lip'): mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.name = 'nsrc_' + base; NSRC[base] = o
    else: bpy.data.objects.remove(o)
log = {}
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or o.name not in ('body_shell', 'deck_lip'): continue     # (nsrc_* are skipped)
    bm = bmesh.new(); bm.from_mesh(o.data); n0 = len(bm.faces); dead = []
    if o.name == 'deck_lip':                       # zero-area islands left by the cut
        bm.faces.ensure_lookup_table(); seen = set()
        for f in bm.faces:
            if f.index in seen: continue
            comp = [f]; seen.add(f.index); st = [f]
            while st:
                g = st.pop()
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen: seen.add(h.index); comp.append(h); st.append(h)
            if sum(x.calc_area() for x in comp) < 5e-5: dead += comp
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    gi = [i for i, m in enumerate(o.data.materials) if m and 'shut_gap' in m.name]
    gv = [v.co.copy() for f in bm.faces if f.material_index in gi for v in f.verts]
    if gv:
        kd = KDTree(len(gv))
        for i, c in enumerate(gv): kd.insert(c, i)
        kd.balance()
        fs = [f for f in bm.faces if f.material_index not in gi and kd.find(f.calc_center_median())[2] < 0.03]
        vs = [v for v in {v for f in fs for v in f.verts} if not any(f.material_index in gi for f in v.link_faces)]
        es = [e for e in {e for f in fs for e in f.edges} if not any(f.material_index in gi for f in e.link_faces)]
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(2.0), verts=vs, edges=es, delimit={'MATERIAL'})
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    if gi:
        # v3.5: where two grooves meet at a lid corner the cut can leave a small island of one material (paint, groove
        # floor) inside another. The orphan gate splits each material's surface on its own across shared edges, so a piece
        # under 5 cm2 takes the material of the surface it sits in; a speck touching nothing (under 0.05 cm2) goes
        key = lambda v: tuple(round(c, 5) for c in v.co); nj = nd = 0
        for _pass in range(4):
            bm.faces.ensure_lookup_table(); par = list(range(len(bm.faces))); first = {}; owners = {}
            def fnd(i):
                while par[i] != i: par[i] = par[par[i]]; i = par[i]
                return i
            for f in bm.faces:
                for e in f.edges:
                    ek = frozenset((key(e.verts[0]), key(e.verts[1]))); owners.setdefault(ek, []).append(f)
                    k = (ek, f.material_index)
                    if k in first: par[fnd(f.index)] = fnd(first[k])
                    else: first[k] = f.index
            area = {}
            for f in bm.faces: r = fnd(f.index); area[r] = area.get(r, 0) + f.calc_area()
            small = {}
            for f in bm.faces:
                r = fnd(f.index)
                if area[r] < 5e-4: small.setdefault(r, []).append(f)
            if not small: break
            gone = []
            for r, comp in small.items():
                nb = [h for f in comp for e in f.edges for h in owners[frozenset((key(e.verts[0]), key(e.verts[1])))]
                      if h.material_index != f.material_index and area[fnd(h.index)] >= 5e-4]
                if nb:
                    m = max(set(h.material_index for h in nb), key=lambda i: sum(h.material_index == i for h in nb))
                    for f in comp: f.material_index = m
                    nj += len(comp)
                elif area[r] < 5e-6: gone += comp
            if gone: bmesh.ops.delete(bm, geom=gone, context='FACES'); nd += len(gone)
        log['_islands'] = {o.name: {'joined_faces': nj, 'specks_removed': nd}}
    log[o.name] = {'faces_before': n0, 'faces_after': len(bm.faces), 'sliver_faces_removed': len(dead)}
    keep = [v.index for v in bm.verts if not any(f.material_index in gi for f in v.link_faces)]
    bm.to_mesh(o.data); bm.free()
    if o.name in NSRC and gi:
        # v3.5 (Edgar 2026-11-29: a jagged spot on the trunk): the dissolve + retriangulation leaves long thin triangles beside
        # the grooves whose averaged normals break the reflections up; the paint away from the groove walls takes the shading
        # normals of the uncut skin it was cut from, so reflections run straight up to the gap
        vg = o.vertex_groups.new(name='paint'); vg.add(keep, 1.0, 'REPLACE')
        md = o.modifiers.new('nrm', 'DATA_TRANSFER'); md.object = NSRC[o.name]; md.use_loop_data = True
        md.data_types_loops = {'CUSTOM_NORMAL'}; md.loop_mapping = 'POLYINTERP_NEAREST'; md.vertex_group = 'paint'
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier='nrm')
        if 'paint' in o.vertex_groups: o.vertex_groups.remove(o.vertex_groups['paint'])
        log[o.name]['normals_from_uncut'] = len(keep)
for o in NSRC.values():
    bpy.data.objects.remove(o)
for m in list(bpy.data.materials):          # the source's material copies (name.001) must not reach the export
    if m.users == 0: bpy.data.materials.remove(m)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
json.dump(log, open(out + '.tidy.json', 'w'))
