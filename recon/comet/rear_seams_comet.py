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
    tmp = tempfile.mkdtemp(); cut = os.path.join(tmp, 'cut.glb'); r = os.path.join(tmp, 'r.json')
    env = dict(os.environ, RS_STEP=str(step))
    subprocess.check_call([sys.executable, __file__, '--stage', 'cut', src, SPEC, cut, '--report', r], env=env)
    subprocess.check_call([sys.executable, __file__, '--stage', 'tidy', cut, out])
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
src, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src, merge_vertices=False)
log = {}
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or o.name not in ('body_shell', 'deck_lip'): continue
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
    log[o.name] = {'faces_before': n0, 'faces_after': len(bm.faces), 'sliver_faces_removed': len(dead)}
    bm.to_mesh(o.data); bm.free()
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
json.dump(log, open(out + '.tidy.json', 'w'))
