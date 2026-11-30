"""C15 pass/fail tests (owner spec 2026-11-05 17:10Z). Every result carries its measured number.

The C14 tests still apply to the hood, fenders and headlamps (engine/fuse/tests_c14.py); C15 changes what they are
measured against:
  * the headlamps sit LAMP_RECESS (55 mm) behind the hood front face, their top tucked 4.5 mm under the hood's underside
    (flat top then the shoulder roll) instead of a level top under the front edge line;
  * the grille is the new extruded grille_0 (C14 measured the hood gap to the old grille_shroud_0);
  * the louvres are angled (owner spec C15 item 1) instead of parallel to the centreline.

  0 integrity     overlap and orphan tests (engine/fuse/integrity.py); any FAIL blocks the candidate
  1 straightness  shoulder and shut lines, fender top edges, hood front edge (C14 rules); headlamp top: the flat part of
                  the front edge (per side and across both) and the outer top edge, front to rear
  2 section       constant hood section every 100 mm (C14 rule, C15 insert cut-outs left out)
  3 gaps          hood-fender, hood-headlamp (lamp top under the hood), headlamp-fender, hood-grille, headlamp-grille:
                  3-6 mm
  4 reflection    hood normal along each column (C14 rule)
  5 corners       3-way hood / fender / headlamp corners (C14 rule; the recessed lamp is still the only third part)
  6 inserts       scoop inside the centre panel flat; louvres between the centre ramp and the shoulder line, all at the
                  spec angle, left and right mirrored
  7 symmetry      every C15 part pair, right vs mirrored left, Hausdorff <= 1 mm (lettering and lamp mount pins reported)
  8 silhouette    engine/fuse/silhouette.py and engine/fuse/tyre_fit.py results at the photo camera (passed in)
  9 no AI         every new part tagged 'curve'

usage: python -m engine.fuse.tests_c15 C15.glb OUT.json [SILHOUETTE.json TYREFIT.json]
"""
import sys, json
import numpy as np, trimesh
sys.path.insert(0, '.'); sys.path.insert(0, 'engine/hardsurface')
from engine.apprentice import geom
from engine.fuse import integrity as IT
from engine.fuse.tests_c11 import sources, hausdorff, mirrored
from engine.fuse import tests_c14 as T14
import f350_c14_front as FR
import f350_c15 as C15                                       # applies the C15 inserts to FR (cut_fields, louvres, scoop)

ZL = FR.Z_F + C15.LAMP_RECESS                                # headlamp front face
LIM_GAP = (0.003, 0.006)


def lamp_flat_top_front(L):
    """front edge of the lamp top's flat part (inboard of the shoulder line), at the lamp face"""
    yt = float(FR.y0(ZL)) - FR.T - FR.GAP
    k = (np.abs(L[:, 2] - ZL) < 1e-5) & (np.abs(L[:, 1] - yt) < 1e-5); return L[k]


def lamp_side_top(L, s):
    k = (np.abs(s * L[:, 0] - FR.A_S) < 1e-5) & (np.abs(L[:, 1] - FR.lamp_top(L[:, 2])) < 1e-5); return L[k]


def straightness(W):
    out = {}; h = W['hood_0'].vertices
    z0, z1 = FR.Z_F + FR.NOSE_R + 0.002, FR.Z_REAR - 0.002
    for s, sd in ((-1, 'L'), (1, 'R')):
        out[f'shoulder_line_{sd}'] = T14.straight_row(T14.column_points(h, FR.A_F, s, z0, z1), 'hood top at the start of the shoulder roll, front edge to cowl')
        out[f'shut_line_{sd}'] = T14.straight_row(T14.column_points(h, FR.A_S, s, FR.Z_F - 1e-3, FR.Z_REAR + 1e-3, top=False),
                                                  'hood edge (end of the roll) on the side, front corner to cowl')
        f = W[f'fender_top_{sd}'].vertices
        k = (np.abs(s * f[:, 0] - FR.A_S) < 2e-4) & (np.abs(f[:, 1] - FR.y_shut(f[:, 2]) + FR.GAP) < 2e-4)
        out[f'fender_top_edge_{sd}'] = T14.straight_row(f[k], 'fender top edge under the shut line, lamp to door')
        L = W[f'light_head_{sd}_0'].vertices
        out[f'lamp_top_front_edge_{sd}'] = T14.straight_row(lamp_flat_top_front(L), 'headlamp top front edge, flat part (inner edge to the shoulder line)')
        out[f'lamp_top_side_edge_{sd}'] = T14.straight_row(lamp_side_top(L, s), 'headlamp top outer edge, front to rear')
    fr = h[np.abs(h[:, 2] - FR.Z_F) < 1e-5]; pts = []
    for x in np.unique(np.round(fr[:, 0], 5)):
        q = fr[np.abs(fr[:, 0] - x) < 1e-5]; pts.append(q[np.argmin(q[:, 1])])
    pts = np.array(pts)
    r = T14.straight_row(pts, 'hood front edge (bottom of the front face), corner to corner over grille and both lamps')
    r['level_mm'] = round(1000 * float(np.ptp(pts[:, 1])), 3); out['front_edge'] = r
    both = np.vstack([lamp_flat_top_front(W[f'light_head_{sd}_0'].vertices) for sd in 'LR'])
    out['lamp_tops_across'] = T14.straight_row(both, 'both headlamp top front edges (flat parts) as one line')
    out['status'] = 'PASS' if all(v['status'] == 'PASS' for v in out.values() if isinstance(v, dict)) else 'FAIL'
    out['rule'] = 'best straight 3D line through the sampled points; largest deviation under 2 mm'
    return out


def gaps(W):
    out = {}; hood = W['hood_0']; hv = hood.vertices
    for s, sd in ((-1, 'L'), (1, 'R')):
        E = T14.column_points(hv, FR.A_S, s, FR.Z_FF, FR.Z_REAR - 0.001, top=False)
        out[f'hood_to_fender_{sd}'] = T14.stat(trimesh.proximity.closest_point(W[f'fender_top_{sd}'], E)[1])
        out[f'hood_to_fender_{sd}']['along'] = 'shut line, fender front to hood rear edge'
        L = W[f'light_head_{sd}_0'].vertices
        top = np.vstack([L[(np.abs(L[:, 2] - ZL) < 1e-5) & (L[:, 1] > FR.lamp_top(ZL) - 1e-4)], lamp_side_top(L, s)])
        out[f'hood_to_headlamp_{sd}'] = T14.stat(trimesh.proximity.closest_point(hood, top)[1])
        out[f'hood_to_headlamp_{sd}']['along'] = 'lamp top front profile (flat top and roll, under the hood) and top outer edge, vertices'
        k = (np.abs(L[:, 2] - FR.Z_LR) < 1e-5) & (s * L[:, 0] >= FR.A_S - 1e-4) & (L[:, 1] >= FR.Y_FB - 1e-4)
        out[f'headlamp_to_fender_{sd}'] = T14.stat(trimesh.proximity.closest_point(W[f'fender_top_{sd}'], L[k])[1])
        out[f'headlamp_to_fender_{sd}']['along'] = 'lamp rear edge on the side (shut line to y 0.74) to the fender front end'
        gb = W['grille_0'].bounds
        k = (np.abs(s * L[:, 0] - FR.X_LI) < 1e-5) & (L[:, 2] <= gb[1][2] + 1e-6) & (L[:, 1] <= gb[1][1] + 1e-6) & (L[:, 1] >= gb[0][1] - 1e-6)
        out[f'headlamp_to_grille_{sd}'] = T14.stat(trimesh.proximity.closest_point(W['grille_0'], L[k])[1])
        out[f'headlamp_to_grille_{sd}']['along'] = 'lamp inner edge vertices beside the grille frame side (within its depth and height)'
    straight = C15.P.G['half_w'] - 0.045                                      # the grille frame's top is straight to here (45 mm corner radius)
    fr = hv[np.abs(hv[:, 2] - FR.Z_F) < 1e-5]; fr = fr[np.abs(fr[:, 0]) <= straight]; pts = []
    for x in np.unique(np.round(fr[:, 0], 5)):
        q = fr[np.abs(fr[:, 0] - x) < 1e-5]; pts.append(q[np.argmin(q[:, 1])])
    out['hood_to_grille'] = T14.stat(trimesh.proximity.closest_point(W['grille_0'], np.array(pts))[1])
    out['hood_to_grille']['along'] = f'hood front edge vertices over the grille frame\'s straight top (|x| <= {straight:.3f}; outboard of it the frame corner rounds away from the hood) to the grille frame top'
    out['status'] = 'PASS' if all(v['status'] == 'PASS' for v in out.values() if isinstance(v, dict)) else 'FAIL'
    out['rule'] = 'closest distance, every listed point, 3-6 mm'
    return out


def corners(W):
    out = {}
    for s, sd in ((-1, 'L'), (1, 'R')):
        for key, c in ((f'front_corner_{sd}', np.array([s * FR.A_S, FR.Y_NOSE, FR.Z_F])),
                       (f'side_3way_corner_{sd}', np.array([s * FR.A_S, float(FR.y_shut(FR.Z_LR)), FR.Z_LR + FR.GAP / 2]))):
            near = {}
            for n, m in W.items():
                b = m.bounds
                if np.any(b[1] < c - 0.06) or np.any(b[0] > c + 0.06): continue
                d = trimesh.proximity.closest_point(m, c[None])[1][0]
                if d < 0.06: near[n] = round(1000 * float(d), 1)
            bad = [n for n in near if not n.startswith(('hood_0', f'fender_top_{sd}', f'light_head_{sd}_'))]
            out[key] = dict(point=[round(float(v), 4) for v in c], parts_within_60mm_mm=near, other_parts=bad, status='PASS' if not bad else 'FAIL')
    out['status'] = 'PASS' if all(v['status'] == 'PASS' for v in out.values() if isinstance(v, dict)) else 'FAIL'
    out['rule'] = 'only the hood, that side fender top and that side headlamp within 60 mm of the corner point'
    return out


def plan_axis_deg(v):
    """angle (deg) of a part's plan long axis from the centreline (z axis), signed toward +|x| rearward"""
    P = v[:, [0, 2]] - v[:, [0, 2]].mean(0); u = np.linalg.svd(P, full_matrices=False)[2][0]
    if u[1] < 0: u = -u
    return float(np.degrees(np.arctan2(abs(u[0]), u[1]))), u


def inserts(W):
    out = {}; c1, c2 = FR.W_C / 2 - FR.RAMP, FR.W_C / 2 + FR.RAMP
    sc = W['hood_scoop'].vertices; a = np.abs(sc[:, 0])
    out['scoop'] = dict(abs_x_max=round(float(a.max()), 4), width_m=round(float(np.ptp(sc[:, 0])), 3), z=[round(float(sc[:, 2].min()), 3), round(float(sc[:, 2].max()), 3)],
                        height_mm=round(1000 * C15.SC['h'], 1), centre_panel_flat_to=round(c1, 4), margin_to_ramp_mm=round(1000 * float(c1 - a.max()), 1),
                        status='PASS' if a.max() < c1 else 'FAIL')
    rows = []; spec = C15.LV['angle_deg']
    for sd, s in (('L', -1), ('R', 1)):
        for i in range(1, C15.LV['n'] + 1):
            v = W[f'hood_vent_{sd}{i}'].vertices; aa = s * v[:, 0]; ang, _ = plan_axis_deg(v)
            rows.append(dict(part=f'hood_vent_{sd}{i}', abs_x=[round(float(aa.min()), 4), round(float(aa.max()), 4)],
                             to_shoulder_line_mm=round(1000 * float(FR.A_F - aa.max()), 1), to_centre_ramp_mm=round(1000 * float(aa.min() - c2), 1),
                             long_axis_from_centreline_deg=round(ang, 2)))
    ok = all(r['to_shoulder_line_mm'] > 0 and r['to_centre_ramp_mm'] > 0 and abs(r['long_axis_from_centreline_deg'] - spec) < 1.0 for r in rows)
    out['louvres'] = dict(parts=rows, spec_angle_deg=spec, status='PASS' if ok else 'FAIL',
                          rule=f'each louvre on the flat top (between the centre panel ramp and the shoulder line), long axis {spec} deg from the centreline within 1 deg')
    out['status'] = 'PASS' if out['scoop']['status'] == out['louvres']['status'] == 'PASS' else 'FAIL'
    return out


SYM = dict(hood=('hood_0', 'hood_0'), fender_tops=('fender_top_L', 'fender_top_R'), scoop=('hood_scoop', 'hood_scoop'),
           louvres=('hood_vent_L', 'hood_vent_R'), headlamps=('light_head_L_', 'light_head_R_'), hinges=('hood_hinge_L', 'hood_hinge_R'),
           grille_frame_bars_insert=(('grille_0', 'grille_1', 'grille_2', 'grille_3'),) * 2,
           bumper=(('bumper_F_0', 'bumper_F_hoop', 'bumper_F_mount'),) * 2, front_wheels=('wheel_FL_', 'wheel_FR_'), rear_wheels=('wheel_RL_', 'wheel_RR_'),
           front_flares=('flare_FL', 'flare_FR'), rear_flares=('flare_RL', 'flare_RR'), arch_liners=('arch_liner_FL', 'arch_liner_FR'),
           steps=('step_L', 'step_R'), door_badges=('badge__emblem__badges_c15_door_L', 'badge__emblem__badges_c15_door_R'),
           grille_oval=(('badge__emblem__grille_5', 'badge__emblem__grille_6'),) * 2)
SYM_REPORTED = dict(lettering='grille_4 (SUPER DUTY), grille_7 (Ford script) and the F-350 fender badges read the right way on '
                              'both sides, so they are not mirror images', lamp_mount_pins='built against each side\'s own C13 body, '
                              'which is not exactly symmetric (C14 report)')


def pick(W, key):
    if isinstance(key, tuple): return [n for n in key if n in W]
    return [n for n in W if n == key or (n.startswith(key) and key.endswith(('_', 'L', 'R')) and not n.startswith('hood_vent') or
                                          n.startswith(key) and key.startswith('hood_vent') and not n.endswith('_mesh'))]


def symmetry(W):
    out = {}
    for k, (l, r) in SYM.items():
        nl, nr = pick(W, l), pick(W, r)
        if k in ('front_flares', 'rear_flares', 'steps'):                      # the part plus its bolts / tread
            nl = [n for n in W if n.startswith(l)]; nr = [n for n in W if n.startswith(r)]
        ml, mr = T14.cat(W, nl), T14.cat(W, nr)
        out[k] = dict(left=len(nl), right=len(nr), mm=round(hausdorff(ml, mirrored(mr)), 3))
    worst = max(v['mm'] for v in out.values())
    return dict(pairs=out, worst_mm=worst, reported_not_tested=SYM_REPORTED, status='PASS' if worst <= 1.0 else 'FAIL',
                rule='right side vs left side mirrored, Hausdorff (4000 surface samples + vertices each way), at most 1 mm')


def main(glb, out, sil=None, tyre=None):
    parts, _ = geom.load(glb); W = {n: p.welded for n, p in parts.items()}
    integ = IT.run(glb)
    res = dict(candidate=glb, integrity=dict(overlap=dict((k, integ['overlap'][k]) for k in ('status', 'failing_pairs', 'seam_pairs', 'failures')),
                                             orphan=dict((k, integ['orphan'][k]) for k in ('status', 'orphans', 'approved_small_pieces', 'failures'))))
    res['integrity']['status'] = 'PASS' if integ['overlap']['status'] == integ['orphan']['status'] == 'PASS' else 'FAIL'
    res['straightness'] = straightness(W); res['constant_section'] = T14.section_test(W); res['gaps'] = gaps(W)
    res['reflection'] = T14.reflection(W); res['corners'] = corners(W); res['inserts'] = inserts(W); res['symmetry'] = symmetry(W)
    if sil:
        S = json.load(open(sil)); T = json.load(open(tyre)) if tyre else None
        rows = {k: dict(status=v['status'], mean_pct=v.get('mean_pct'), p90_pct=v.get('p90_pct'), mean_px=v.get('mean_px'), size_px=v.get('size_px'))
                for k, v in S['groups'].items()}
        if T: rows['tyre_size'] = dict(status=T['status'], diff_pct=T['diff_pct'], fitted_R_m=T['fitted_R_m'], model_R_m=T['model_R_m'])
        res['silhouette'] = dict(rule=S['rule'], groups=rows, status='PASS' if all(v['status'] == 'PASS' for v in rows.values()) else 'FAIL')
    src = sources(glb); by = {}
    for n, s in src.items(): by[s] = by.get(s, 0) + 1
    def _bare(n):
        if n.startswith('badge__'):
            rest = n[7:]; kind, sep, original = rest.partition('__')
            return original if sep else rest
        return n
    new = [n for n in src if _bare(n).startswith(('hood_', 'fender_top_', 'light_head_', 'wheel_', 'grille_', 'bumper_F', 'step_', 'flare_F', 'arch_liner',
                                         'badges_c15', 'lamp_mount_'))]
    res['no_ai'] = dict(parts_by_source=by, item_parts={n: src[n] for n in new},
                        status='PASS' if by.get('ai', 0) == 0 and all(src[n] == 'curve' for n in new) else 'FAIL')
    keys = [k for k in ('integrity', 'straightness', 'constant_section', 'gaps', 'reflection', 'corners', 'inserts', 'symmetry', 'silhouette', 'no_ai') if k in res]
    res['blocked'] = res['integrity']['status'] != 'PASS'
    res['all_pass'] = all(res[k]['status'] == 'PASS' for k in keys)
    json.dump(res, open(out, 'w'), indent=1, default=float)
    for k in keys: print(k, res[k]['status'])


if __name__ == '__main__':
    main(*sys.argv[1:5])
