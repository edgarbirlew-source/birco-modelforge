"""Whole-truck prototype acceptance tests T1-T8 (from docs/WHOLE_OBJECT_ARCHITECTURE.md). Passing these does NOT
approve the model: T7 needs the owner's visual review, and nothing here certifies dimensions.

T1 synthetic recovery   project a known landmark set through cameras like A and B, add marking noise, re-solve from
                        the neutral start, compare with the truth (solver check, not real-truck validation)
T2 real hold-outs       hide one photo's observation of each two-view landmark, predict it, and check that the miss
                        lies inside the predicted 90% region for at least 90% of the cases
T3 interfaces           every shared curve: gap <= 2 mm from each side; no penetration between neighbours; every pair of
                        touching body panels has a named interface
T4 edit propagation     an in-tolerance hood edit is accepted and changes the hood only; a seam-widening edit is refused
                        and no neighbour moves
T5 per-photo reprojection, split by evidence class (measured landmarks: median <= 1.5 cm)
T6 COLMAP CPU control   re-reads evidence/sfm_control/control_result.json (run 2026-11-02; not re-run here)
T7 configuration checklist: each item present and traced to photo marks, or marked unknown (owner review required)
T8 regression           runs the earlier suites when --regression is given (else reported as not run)
T9 provenance           every reported dimension traced or flagged; fails on any AI-derived basis (recon/provenance_check.py; standalone: tests/provenance_test.py)
usage: python tests/whole_truck_test.py fixtures/f350/global_marks.json g1_record.json out_dir [--regression] [--g3]
       (--g3: test the G3 visual-fidelity assembly built from global_marks_g3.json; thresholds are the same)
"""
import json, os, sys, copy, hashlib, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'recon'))
import global_solve as gs, g2_assembly as g2
G3 = '--g3' in sys.argv
if G3:
    import g3_assembly as g3
ASM = g3.Assembly3 if G3 else g2.Assembly
from hood_bench import project, mirror
from qc import contacts

marks_p, rec_p, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
marks = json.load(open(marks_p)); rec = json.load(open(rec_p))
results = []


def ok(tid, name, cond, detail='', status=None):
    st = status or ('PASS' if cond else 'FAIL'); results.append({'test': tid, 'name': name, 'status': st, 'detail': detail})
    print(st, tid, name, json.dumps(detail)[:300])


# ------------------------------------------------------------------ T1
g, p, cov, chi2, _ = gs.solve(marks)
truth = {n: g.point(p, n) for n in g.names}; C = g.cams(p); W = g.wheels(p)
rng = np.random.default_rng(7); ov = {}
for ph, kind, i, side, u, v, s in g.obs:
    X = mirror(truth[g.names[i]], side if side != 'C' else 'R') if kind == 'pt' else mirror(W[ph][('front', 'rear')[i]], side)
    (uv,), _ = project(X[None], C[ph]); key = (ph, g.names[i] if kind == 'pt' else ('front', 'rear')[i] + '_wheel_hub', side)
    ov[key] = list(uv + rng.normal(0, s, 2))
gS, pS, covS, _, _ = gs.solve(marks, override_px=ov)
err = {n: float(np.linalg.norm(gS.point(pS, n) - truth[n]) * 100) for n in g.names}
two = [n for n in g.names if g.evidence(n) == 'two_views']; one = [n for n in g.names if g.evidence(n) == 'one_view_assumption']
sd = {n: float(np.sqrt(np.trace(covS[gS.ptidx[n]:gS.ptidx[n] + (2 if n in gS.centre else 3)] [:, gS.ptidx[n]:gS.ptidx[n] + (2 if n in gS.centre else 3)])) * 100) for n in g.names}
cover = np.mean([err[n] <= 2.5 * sd[n] for n in g.names])
ok('T1', 'synthetic recovery: two-view landmarks within 2 cm median of the truth', np.median([err[n] for n in two]) <= 2.0,
   {'median_two_view_cm': round(float(np.median([err[n] for n in two])), 2), 'max_two_view_cm': round(max(err[n] for n in two), 1),
    'median_one_view_cm': round(float(np.median([err[n] for n in one])), 2) if one else None, 'share_within_2.5_sigma': round(float(cover), 2)})
ok('T1', 'synthetic recovery: one-view points carry larger stated uncertainty than two-view points (flagged, not passed off as measured)',
   np.median([sd[n] for n in one]) > np.median([sd[n] for n in two]), {'median_sigma_one_view_cm': round(float(np.median([sd[n] for n in one])), 1), 'median_sigma_two_view_cm': round(float(np.median([sd[n] for n in two])), 1)})

ch = os.environ.get('T1_CHAR')
if ch and os.path.exists(ch):
    c = json.load(open(ch))
    ok('T1', 'characterisation (not a pass): zero-noise recovery and spread over noise seeds; the 2 cm threshold is unchanged',
       True, {'zero_noise_median_cm': round(c['zero_noise']['median_cm'], 2), **c['summary']}, status='REPORTED')

# ------------------------------------------------------------------ T2
rows = []
for n in two:
    for ph in ('A', 'B'):
        gH, pH, covH, _, _ = gs.solve(marks, p0=p, holdout={(ph, n)})
        X = gH.point(pH, n); k = gH.ptidx[n]; d = 2 if n in gH.centre else 3; Cp = covH[k:k + d, k:k + d]
        for side, (u, v, s) in marks['points'][n][ph].items():
            cam = gH.cams(pH)[ph]; f = lambda Y: project(mirror(Y, side if side != 'C' else 'R')[None], cam)[0][0]
            J = np.zeros((2, d)); base = f(X)
            for j in range(d):
                dX = np.zeros(3); dX[(1 + j) if d == 2 else j] = 1e-4; J[:, j] = (f(X + dX) - base) / 1e-4
            S = J @ Cp @ J.T + np.eye(2) * s ** 2; e = base - [u, v]; m2 = float(e @ np.linalg.solve(S, e))
            z = project(mirror(X, side if side != 'C' else 'R')[None], cam)[1][0]
            rows.append({'point': n, 'photo': ph, 'side': side, 'miss_px': round(float(np.hypot(*e)), 1), 'miss_cm': round(float(np.hypot(*e) * z / cam['f'] * 100), 1),
                         'inside_90': m2 <= 4.605, 'r90_px': round(float(np.sqrt(4.605 * np.linalg.eigvalsh(S).max())), 1)})
inf = [r for r in rows if r['r90_px'] <= 150]            # a held-out view leaves some points nearly free: those predictions say little
share = np.mean([r['inside_90'] for r in inf]) if inf else 0.0
ok('T2', 'real-photo hold-outs: miss inside the predicted 90% region for >= 90% of informative held-out observations (90% radius <= 150 px)', share >= 0.9 and len(inf) >= 20,
   {'share_inside_informative': round(float(share), 2), 'informative_cases': len(inf), 'uninformative_cases': len(rows) - len(inf),
    'share_inside_all': round(float(np.mean([r['inside_90'] for r in rows])), 2), 'median_miss_cm_informative': float(np.median([r['miss_cm'] for r in inf])) if inf else None,
    'worst': sorted(rows, key=lambda r: -r['miss_cm'])[:5]})
json.dump(rows, open(os.path.join(out, 't2_holdouts.json'), 'w'), indent=1)

# ------------------------------------------------------------------ T3
asm = ASM(marks, rec, config='A').build(); M = asm.meshes(); ic = asm.interface_check(M)
worst = max(v['max_gap_mm'] for v in ic.values())
ok('T3', 'every shared interface curve: gap <= 2 mm from both components', worst <= 2.0, {k: v['max_gap_mm'] for k, v in ic.items()})
panels = {n: M[n][0] for n in list(asm.surfaces) + ['hood'] if not n.startswith('flare')}
named = {frozenset(v[:2]) for v in asm.interfaces().values()}
touch = []
names = sorted(panels)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        A, B = panels[a], panels[b]
        if (A.bounds[0] > B.bounds[1] + 0.003).any() or (B.bounds[0] > A.bounds[1] + 0.003).any(): continue
        import trimesh
        d = trimesh.proximity.ProximityQuery(B).signed_distance(A.vertices[:: max(1, len(A.vertices) // 600)])
        if np.abs(d).min() < 0.002: touch.append((a, b))
Gs = {n: v[0] for n, v in asm.surfaces.items()}; Gs['hood'] = asm.hood_lattice()
keyed = {n: {tuple(np.round(q, 6)) for q in g.reshape(-1, 3)} for n, g in Gs.items()}
corner = [f'{a}|{b}' for a, b in touch if frozenset((a, b)) not in named and len(keyed[a] & keyed[b]) == 1]
unnamed = [f'{a}|{b}' for a, b in touch if frozenset((a, b)) not in named and len(keyed[a] & keyed[b]) != 1]
ok('T3', 'every pair of touching body panels shares a named interface curve (corner-only contacts listed, not counted)', not unnamed,
   {'touching_pairs': len(touch), 'named_interfaces': len(named), 'corner_contacts': corner, 'touching_without_named_interface': unnamed})
pen = [x for x in contacts(panels) if x['max_depth_mm'] > 4.0]
ok('T3', 'no penetration deeper than the 4 mm panel-thickness tolerance between body panels', not pen, pen[:8])

# ------------------------------------------------------------------ T4
def hsh(m): return hashlib.sha1(np.round(m.vertices, 6).tobytes() + m.faces.tobytes()).hexdigest()
before = {n: hsh(v[0]) for n, v in M.items()}
small = g2.edit_hood(asm, {'front_centre_dy': 0.0015})
big = g2.edit_hood(asm, {'seam_x1': 0.05})
ok('T4', 'in-tolerance hood edit (front centre +1.5 mm) is accepted', small['accepted'], small['interface_motion_mm'])
ok('T4', 'seam-widening hood edit (+5 cm) is refused with the violated interfaces named', (not big['accepted']) and big['violations'], big['violations'])
asm2 = asm.with_hood(small['hood']); M2 = asm2.meshes()
after = {n: hsh(v[0]) for n, v in M2.items()}
ic2 = asm2.interface_check(M2)
ok('T4', 'after the accepted edit every shared curve still meets the edited hood within 2 mm', max(v['max_gap_mm'] for v in ic2.values()) <= 2.0,
   {k: v['max_gap_mm'] for k, v in ic2.items() if 'hood' in k})
changed = sorted(n for n in before if before[n] != after[n])
ok('T4', 'the accepted edit changes the hood (and its children) only; photo-verified neighbours do not move',
   changed and all(n == 'hood' or n.startswith('hood_') for n in changed), changed)
ok('T4', 'the refused edit leaves the hood itself unchanged', big['hood'] is asm.hood, '')

# ------------------------------------------------------------------ T5
res = rec['fit']['residuals']; ev = {n: v['evidence'] for n, v in rec['points'].items()}
by = {}
for r in res:
    cls = ev.get(r['point'], 'wheel_hub'); by.setdefault((r['photo'], cls), []).append(r)
summ = {f'{ph}/{cls}': {'n': len(v), 'median_px': float(np.median([x['err_px'] for x in v])), 'median_cm': float(np.median([x['err_cm'] for x in v])),
                         'max_cm': float(max(x['err_cm'] for x in v))} for (ph, cls), v in sorted(by.items())}
meas = [x['err_cm'] for (ph, cls), v in by.items() if cls == 'two_views' for x in v]
ok('T5', 'landmarks seen in both photos reproject with median <= 1.5 cm on each photo', all(summ[k]['median_cm'] <= 1.5 for k in summ if k.endswith('two_views')), summ)
ok('T5', 'one-view (inferred) landmarks reported separately, not counted as measured; a single observation fits itself exactly, so its zero error is not evidence', True,
   {k: v for k, v in summ.items() if 'one_view' in k}, status='REPORTED')

# ------------------------------------------------------------------ T6
cr = json.load(open(os.path.join(ROOT, 'evidence/sfm_control/control_result.json')))
ok('T6', 'COLMAP CPU control (synthetic; not real-truck validation): 30/30, < 0.5 px, < 2 cm', cr['registered'] == 30 and cr['reproj_px'] < 0.5 and cr['cam_err_median_m'] < 0.02, cr)

# ------------------------------------------------------------------ T7
P = rec['points']
check = [('crew cab, four doors', ['front_door_R', 'rear_door_R'], ['front_door_handle', 'rear_door_handle', 'b_pillar_gap_at_handle']),
         ('dual rear wheels (DRW) and dually flares', ['tyre_Router_R', 'tyre_Rinner_R', 'flare_rear_R'], ['rear_flare_side_marker', 'rear_mudflap_front_bottom']),
         ('camper shell (2024 configuration)', ['camper_shell'], ['shell_window_front_top', 'shell_window_rear_bottom']),
         ('front end: grille, headlamps', ['grille_surround', 'headlamp_R'], ['grille_opening_top_corner', 'headlamp_inner_top', 'ford_oval_centre']),
         ('aftermarket front bumper / bull bar', ['front_bumper'] + (['bullbar'] if G3 else []), ['bumper_top_rear_end', 'bumper_top_front_corner', 'bullbar_top_corner']),
         ('hood louvres (vents)', ['hood_louvre_R1', 'hood_louvre_L4'], ['louvre_front_tip', 'louvre_rear_tip']),
         ('hood scoop', ['hood_scoop'], []),
         ('front fenders and flares', ['fender_R', 'flare_front_R'], ['crease_at_headlamp_rear', 'front_flare_top', 'fender_badge_text_centre']),
         ('roof and cab roof lights', ['roof'], ['roof_light_centre', 'roof_light_outer']),
         ('windshield and side glass', ['windshield', 'front_door_glass_R', 'rear_door_glass_R'], ['windshield_top_corner', 'front_window_rear_top']),
         ('tow mirrors', ['mirror_R', 'mirror_L'], ['mirror_head_top_rear', 'mirror_head_bottom_rear']),
         ('running boards', ['step_bar_R'], ['step_bar_front_end', 'step_bar_rear_end']),
         ('bed and tailgate', ['bed_side_R', 'tailgate'], ['bed_rail_front_top', 'taillight_top']),
         ('rear bumper', ['rear_bumper'], [])]
if G3: check.append(('wheels: rims on the tyres (2024 silver)', ['rim_FR', 'rim_RR'], []))
items = []
for name, comps, pts in check:
    present = all(c in M for c in comps); traced = [n for n in pts if n in P]
    state = 'present, traced to photo marks' if present and traced else ('present, NOT traced (inferred or unknown)' if present else 'MISSING')
    items.append({'item': name, 'components': comps, 'traced_landmarks': {n: P[n]['evidence'] for n in traced}, 'state': state,
                  'component_evidence': {c: rec_e for c in comps if c in M for rec_e in [asm.record()['components'][c]['evidence_share']]}})
ok('T7', 'configuration checklist: every item present (traced or marked inferred/unknown); owner visual approval still required',
   all(i['state'] != 'MISSING' for i in items), [(i['item'], i['state']) for i in items], status='PASS (owner review pending)' if all(i['state'] != 'MISSING' for i in items) else 'FAIL')
json.dump(items, open(os.path.join(out, 't7_configuration_checklist.json'), 'w'), indent=1)
if G3:
    bB = ASM(marks, rec, config='B').build(); MB = bB.meshes()
    sep = {'shell_only_in_2024': 'camper_shell' in M and 'camper_shell' not in MB,
           'rim_material_2024_vs_2026': [M['rim_FR'][2], MB['rim_FR'][2]],
           'tyre_radius_front_cm_2024_vs_2026': [round(asm.r_tyre['front'] * 100, 1), round(bB.r_tyre['front'] * 100, 1)],
           'tyre_radius_rear_cm_2024_vs_2026': [round(asm.r_tyre['rear'] * 100, 1), round(bB.r_tyre['rear'] * 100, 1)]}
    ok('T7', 'configurations kept apart: shell only in 2024, silver rims 2024 / black 2026, tyre sizes from each own photo',
       sep['shell_only_in_2024'] and sep['rim_material_2024_vs_2026'] == ['chrome', 'black'], sep)

# ------------------------------------------------------------------ T9 (MF-T22)
from provenance_check import check as prov_check
pv, ps = prov_check(asm.record(), rec)
ok('T9', 'every reported dimension traces to a photo-measured landmark or is flagged inferred/unknown; no AI-derived basis (MF-R003)', not pv, {**ps, 'violations_list': pv[:8]})

# ------------------------------------------------------------------ T8
if '--regression' in sys.argv:
    py = sys.executable; cfg = os.path.join(ROOT, 'recon/configs/f350_2013_crewcab_drw.json'); reg = {}
    for t in ('recon_loft_test.py', 'recon_hull_test.py', 'workflow_test.py', 'inference_mock_test.py'):
        r = subprocess.run([py, os.path.join(HERE, t), cfg, os.path.join(out, 'reg_' + t[:-3])], capture_output=True, text=True, cwd=ROOT, timeout=3000)
        last = [l for l in r.stdout.splitlines() if 'passed' in l.lower()][-1:] or r.stdout.splitlines()[-1:]
        reg[t] = {'exit': r.returncode, 'summary': last[0] if last else r.stderr[-300:]}
    hb = os.path.join(ROOT, 'fixtures/f350/hood_bench_marks.json'); v2 = os.environ.get('V2_GLB')
    if v2 and os.path.exists(v2):
        cams = os.path.join(out, 'reg_hood_cams'); fit = os.path.join(out, 'reg_hood_fit')
        subprocess.run([py, os.path.join(ROOT, 'recon/hood_bench.py'), hb, cams], capture_output=True, cwd=ROOT, timeout=1200)
        subprocess.run([py, os.path.join(ROOT, 'recon/hood_fit.py'), hb, fit, v2], capture_output=True, cwd=ROOT, timeout=3000)
        r = subprocess.run([py, os.path.join(HERE, 'hood_bench_test.py'), hb, fit, v2, os.path.join(out, 'reg_hood_test')], capture_output=True, text=True, cwd=ROOT, timeout=1200)
        reg['hood_bench_test.py'] = {'exit': r.returncode, 'summary': (r.stdout.strip().splitlines() or [''])[-1]}
    else: reg['hood_bench_test.py'] = {'exit': None, 'summary': 'not run: set V2_GLB to the V2 parts GLB'}
    three = os.environ.get('THREE_DIR'); shots = os.environ.get('SHOTS', '/tmp/shots'); os.makedirs(shots, exist_ok=True)
    node_args = {'studio.test.mjs': ['studio', three, shots], 'arch_room.test.mjs': [], 'photo_room.test.mjs': [],
                 'ppm_design.test.mjs': ['.', three, shots]}
    for t, a in node_args.items():
        if None in a: reg[t] = {'exit': None, 'summary': 'not run: set THREE_DIR to a three.js package folder'}; continue
        r = subprocess.run(['node', os.path.join(HERE, t)] + a, capture_output=True, text=True, cwd=ROOT, timeout=1200)
        last = [l for l in r.stdout.splitlines() if 'passed' in l.lower()][-1:] or [r.stderr.strip()[-200:]]
        reg[t] = {'exit': r.returncode, 'summary': last[0][:200]}
    subprocess.run(['git', 'checkout', '--', 'evidence/arch_photo/results.json'], cwd=ROOT, capture_output=True)  # timestamp-only rewrite
    # failures that origin/main 5d3c6e7 already shows with identical output (checked 2026-11-02): not caused by this work
    BASE = {'recon_loft_test.py': '15/17 passed', 'photo_room.test.mjs': '61/62 passed'}
    for t, v in reg.items():
        v['pre_existing_on_main'] = v['exit'] not in (0, None) and BASE.get(t) == v['summary'].strip()
    new_fail = [t for t, v in reg.items() if v['exit'] not in (0, None) and not v['pre_existing_on_main']]
    ok('T8', 'no new regression: every earlier suite passes or fails exactly as on origin/main', not new_fail and any(v['exit'] == 0 for v in reg.values()), reg)
    pre = {t: v['summary'] for t, v in reg.items() if v['pre_existing_on_main']}
    if pre: ok('T8', 'pre-existing failures on main (not fixed by this work)', True, pre, status='REPORTED')
else:
    ok('T8', 'regression suites', False, 'not run (pass --regression)', status='NOT RUN')

fails = [r for r in results if r['status'] == 'FAIL']
json.dump({'test': 'whole-truck prototype T1-T8 (not an approval)', 'results': results, 'failed': len(fails)}, open(os.path.join(out, 'whole_truck_test_results.json'), 'w'), indent=1)
print(f"\n{sum(r['status'].startswith('PASS') for r in results)} pass, {len(fails)} fail, {sum(r['status'] in ('REPORTED', 'NOT RUN') for r in results)} reported/not run")
sys.exit(1 if fails else 0)
