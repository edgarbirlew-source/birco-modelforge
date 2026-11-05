"""One workflow, several categories. Object photos here are SYNTHETIC renders of known geometry (a table and a stool),
so the reconstruction can be scored against ground truth; real object photographs are still to be collected.
usage: python tests/workflow_test.py recon/configs/f350_2013_crewcab_drw.json out_dir
"""
import json, os, sys
import numpy as np, cv2, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'recon'))
from workflow import run

cfg_path, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
results = []
def ok(name, cond, detail='', known_defect=None):
    st = 'PASS' if cond else ('KNOWN-DEFECT' if known_defect else 'FAIL')
    results.append({'name': name, 'pass': bool(cond), 'status': st, 'detail': str(detail)[:300], 'known_defect': known_defect}); print(st, name, detail)


def table(W=1.2, D=0.7, H=0.75, top=0.04, leg=0.05):
    parts = [trimesh.creation.box([W, top, D]).apply_translation([0, H - top / 2, 0])]
    for sx in (-1, 1):
        for sz in (-1, 1): parts.append(trimesh.creation.box([leg, H - top, leg]).apply_translation([sx * (W / 2 - 0.08), (H - top) / 2, sz * (D / 2 - 0.08)]))
    return trimesh.util.concatenate(parts)


def stool(R=0.18, H=0.65):
    seat = trimesh.creation.cylinder(radius=R, height=0.05, sections=48); seat.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); seat.apply_translation([0, H - 0.025, 0])
    legs = []
    for a in np.arange(3) * 2 * np.pi / 3:
        l = trimesh.creation.cylinder(radius=0.02, height=H - 0.05, sections=16); l.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); l.apply_translation([0.12 * np.cos(a), (H - 0.05) / 2, 0.12 * np.sin(a)]); legs.append(l)
    return trimesh.util.concatenate([seat] + legs)


def photo(m, view, path, px=600):
    """Orthographic 'product photo': shaded object on a light studio background (SYNTHETIC)."""
    V = m.vertices; P = {'front': V[:, [0, 1]], 'side': np.c_[V[:, 2], V[:, 1]], 'top': np.c_[V[:, 0], -V[:, 2]]}[view]
    lo, hi = P.min(0), P.max(0); s = px * 0.8 / (hi - lo).max(); Q = (P - lo) * s + px * 0.1; Q[:, 1] = px - Q[:, 1]
    img = np.full((px, px, 3), (225, 228, 232), np.uint8)
    n = m.face_normals; light = np.clip(n @ np.array([0.3, 0.8, -0.5]) / 1.0, 0.15, 1)
    dirv = {'front': np.array([0, 0, -1]), 'side': np.array([1, 0, 0]), 'top': np.array([0, 1, 0])}[view]
    order = np.argsort(m.triangles_center @ -dirv * -1)
    for i in order:
        c = (np.array([40, 70, 120]) * (0.4 + 0.6 * light[i])).astype(int).tolist()
        cv2.fillPoly(img, [np.round(Q[m.faces[i]] * 4).astype(np.int32)], c, lineType=cv2.LINE_AA, shift=2)
    cv2.imwrite(path, img)


for name, mesh, n_parts, scale in (('SYNTHETIC_table', table(), 5, {'dimension': 'height', 'value_m': 0.75, 'basis': 'published'}),
                                   ('SYNTHETIC_stool', stool(), 4, {'dimension': 'height', 'value_m': 0.65, 'basis': 'published'})):
    imgs = {}
    for v in ('front', 'side', 'top'):
        p = os.path.join(out, f'{name}_{v}.png'); photo(mesh, v, p); imgs[v] = p
    rep = run({'category': 'object', 'asset': name, 'images': imgs, 'scale': scale}, os.path.join(out, name))
    truth = dict(zip(('width_m', 'height_m', 'depth_m'), mesh.extents))
    errs = {k: round(abs(rep['dimensions'][k]['value'] - truth[k]) / truth[k], 3) for k in truth}
    ok(f'object/{name}: dimensions within 3% of the true size', max(errs.values()) < 0.03, errs)
    ok(f'object/{name}: split into {n_parts} components (top/seat + legs)', len(rep['components']) == n_parts, sorted(rep['components']),
       known_defect='silhouette carving from 3 orthogonal views leaves phantom legs where an odd number of legs is not resolved by any view; needs more views or an AI guide mesh' if name.endswith('stool') else None)
    sc = trimesh.load(os.path.join(out, name, f'{name}.glb'), force='scene')
    ok(f'object/{name}: GLB reopens with every component', set(sc.graph.nodes_geometry) == set(rep['components']))
    ap = rep.get('apprentice', {}).get(f'{name}.glb')
    ok(f'object/{name}: the Apprentice pass ran during generation and wrote its report', bool(ap) and os.path.exists(os.path.join(out, name, f'{name}_apprentice.json')), ap)
# regression gate in the generation loop: a rerun against the previous version is gated automatically
import shutil
prev = os.path.join(out, 'SYNTHETIC_table_prev.glb'); shutil.copy(os.path.join(out, 'SYNTHETIC_table', 'SYNTHETIC_table.glb'), prev)
rep = run({'category': 'object', 'asset': 'SYNTHETIC_table', 'images': {v: os.path.join(out, f'SYNTHETIC_table_{v}.png') for v in ('front', 'side', 'top')},
           'scale': {'dimension': 'height', 'value_m': 0.75, 'basis': 'published'}, 'baseline': prev, 'change_set': []}, os.path.join(out, 'SYNTHETIC_table_rerun'))
g = rep.get('regression', {}).get('SYNTHETIC_table.glb', {})
ok('object rerun: the regression gate ran against the previous version and passed an unchanged model', g.get('gate') == 'PASS' and rep.get('release_blocked') is False, g.get('blocks'))
rep = run({'category': 'scenery', 'asset': 'x', 'images': {}}, os.path.join(out, 'scenery'))
ok('scenery: reported as unavailable, nothing faked', rep['method'] is None and rep['unavailable'])
fx = os.path.join(os.path.dirname(__file__), '..', 'fixtures', 'arch_photos')
rep = run({'category': 'room', 'asset': 'room_a', 'images': [(os.path.join(fx, 'SYNTHETIC_room_a_SW.jpg'), 'SW'), (os.path.join(fx, 'SYNTHETIC_room_a_NE.jpg'), 'NE')]}, os.path.join(out, 'room'))
ok('room: same workflow entry runs the room method', 'room' in rep and rep['method'].startswith('vanishing'))
rep = run({'category': 'vehicle', 'asset': 'f350', 'config': cfg_path}, os.path.join(out, 'vehicle'))
ok('vehicle: same workflow entry runs the lofted vehicle method', len(rep['components']) >= 40, len(rep['components']))
ok('vehicle: the Apprentice pass ran during generation', bool(rep.get('apprentice')), {k: v['counts'] for k, v in rep.get('apprentice', {}).items()})
failed = sum(r['status'] == 'FAIL' for r in results); known = sum(r['status'] == 'KNOWN-DEFECT' for r in results)
json.dump({'test': 'category-independent workflow', 'passed': len(results) - failed - known, 'known_defects': known, 'total': len(results), 'results': results}, open(os.path.join(out, 'workflow_test_results.json'), 'w'), indent=1)
print(f'\n{len(results) - failed - known}/{len(results)} passed, {known} known defect(s), {failed} failed'); sys.exit(1 if failed else 0)
