"""C10 pass/fail tests (owner spec 2026-11-05 03:38Z). Every result carries the measured number; nothing is PASS
without one.

  coverage     gap points over 10 mm on the AI surface, intentional openings excluded (engine/fuse/coverage.py)
  seams        each named seam: gap 3-6 mm (median over the seam), overlap no deeper than 1 mm
  floating     every part within 2 mm of another part (its parent or mount)
  mesh health  open boundary edges, non-manifold edges, inconsistent winding (flipped normals), per part
  scale        length, wheelbase, width, height vs published 2013 F-350 crew cab DRW figures (1 %)

usage: python -m engine.fuse.tests CANDIDATE.glb OUT.json [AI_FITTED.glb]
"""
import sys, json
import numpy as np, trimesh
sys.path.insert(0, '.')
from engine.apprentice import geom

# published 2013 F-350 XL 4x4 crew cab long bed DRW (auto123.com; see memory modelforge-f350-root-causes), metres
SPEC = dict(length=6.680, width=2.437, height=2.029, wheelbase=4.368)
SPEC_SRC = 'auto123.com 2013 F-350 XL 4x4 crew cab long bed DRW: L 6680, W 2437, H 2029, WB 4368 mm'

# named seams: (A parts, B parts, region in the record frame x+ passenger, y up, z+ rear). A is measured against B.
def _side(s):
    return lambda V: s * V[:, 0] > 0
SEAMS = {}
for sd, s in (('L', -1), ('R', 1)):
    SEAMS[f'hood_to_fender_{sd}'] = (['hood_0'], [f'fender_top_{sd}_0'], lambda V, s=s: (s * V[:, 0] > 0.5) & (V[:, 1] > 0.8))
    SEAMS[f'headlamp_opening_{sd}'] = ([f'light_head_{sd}_0'], [f'fender_top_{sd}_0', 'hood_0', 'grille_shroud_0', f'body_lamp_close_{sd}'],
                                       lambda V, s=s: (s * V[:, 0] > 0.55) & (V[:, 1] > 0.7))
    SEAMS[f'a_pillar_{sd}'] = (['windshield_glass'], ['body_3cd43a', 'windshield_seal'], lambda V, s=s: (s * V[:, 0] > 0.6) & (V[:, 1] > 1.1))
    SEAMS[f'mirror_mount_{sd}'] = ([f'mirror_{sd}_7'], ['body_3cd43a', 'door_trim', 'window_frames'], lambda V, s=s: s * V[:, 0] > 0.8)
    SEAMS[f'rocker_to_step_{sd}'] = ([n for n in ('step_L_d3fd6a', 'step_R_b69783') if n[5] == sd], ['body_3cd43a', 'body_a74ea7', 'door_trim', 'underside'],
                                     lambda V, s=s: s * V[:, 0] > 0.7)
    SEAMS[f'bumper_to_fender_{sd}'] = (['bumper_F_0'], [f'flare_F{sd}', 'body_3cd43a', f'body_fender_close_{sd}'],
                                       lambda V, s=s: (s * V[:, 0] > 0.85) & (V[:, 2] > -0.75))
    SEAMS[f'quarter_glass_{sd}'] = ([f'quarter_glass_{sd}', 'cab_glass'], ['body_3cd43a', 'window_frames', 'door_trim'],
                                    lambda V, s=s: (s * V[:, 0] > 0.8) & (V[:, 2] < 1.1))
SEAMS['hood_to_grille'] = (['hood_0'], ['grille_shroud_0', 'grille_0'], lambda V: (np.abs(V[:, 0]) < 0.6) & (V[:, 2] < -0.55))
SEAMS['cowl_to_windshield'] = (['windshield_glass'], ['body_3cd43a', 'windshield_seal', 'hood_0'], lambda V: (np.abs(V[:, 0]) < 0.6) & (V[:, 1] < 1.1))
SEAMS['roof_to_windshield'] = (['windshield_glass'], ['body_3cd43a', 'windshield_seal'], lambda V: (np.abs(V[:, 0]) < 0.6) & (V[:, 1] > 1.4))

NEAR = 0.025          # a point of A belongs to the seam when B is within 25 mm
SKIP_FLOAT = ('wheel_',)   # wheels hang on axles (not modelled as parts); checked by the scale test instead


def signed_to(B, P):
    """distance from P to mesh B, negative where P is behind B's surface (inside B, overlap)."""
    c, d, fi = trimesh.proximity.closest_point(B, P)
    n = B.face_normals[fi]
    s = np.sign(((P - c) * n).sum(1)); s[s == 0] = 1
    return d * s


def seam(parts, A, B, region, n=6000):
    A = [parts[a].welded for a in A if a in parts]; B = [parts[b].welded for b in B if b in parts]
    if not A or not B: return dict(status='FAIL', reason='part missing')
    Am = trimesh.util.concatenate(A); Bm = trimesh.util.concatenate(B)
    P, _ = trimesh.sample.sample_surface_even(Am, n, seed=1)
    P = P[region(P)]
    if not len(P): return dict(status='FAIL', reason='no A surface in the seam region')
    _, d, _ = trimesh.proximity.closest_point(Bm, P)
    k = d < NEAR
    if k.sum() < 10:
        return dict(status='FAIL', points=int(k.sum()), nearest_mm=round(1000 * float(d.min()), 1),
                    reason='the parts do not meet: nearest approach %.1f mm' % (1000 * d.min()))
    sd = signed_to(Bm, P[k])
    gap = 1000 * float(np.median(np.clip(sd, 0, None)))
    over = 1000 * float(max(0.0, -sd.min()))
    ok = 3.0 <= gap <= 6.0 and over <= 1.0
    return dict(status='PASS' if ok else 'FAIL', points=int(k.sum()), gap_median_mm=round(gap, 1),
                overlap_max_mm=round(over, 1), overlap_p95_mm=round(1000 * float(max(0, -np.percentile(sd, 5))), 1))


def floating(parts, root='body_3cd43a', touch=0.002):
    """contact graph: two parts touch when they come within 2 mm. A part floats when no chain of touching parts leads
    from it to the body (a mirror glued to its own arm but not to the door still floats)."""
    names = [n for n in parts if not n.startswith(SKIP_FLOAT) and len(parts[n].welded.faces)]
    pts = {}
    for n in names:
        m = parts[n].welded
        P, _ = trimesh.sample.sample_surface_even(m, 600, seed=2)
        pts[n] = np.vstack([P, m.vertices[:: max(1, len(m.vertices) // 600)]])
    near = {n: {} for n in names}
    for i, n in enumerate(names):
        bb = parts[n].welded.bounds
        for o in names[i + 1:]:
            ob = parts[o].welded.bounds
            if np.any(ob[0] > bb[1] + 0.1) or np.any(ob[1] < bb[0] - 0.1): continue
            d1 = trimesh.proximity.closest_point(parts[o].welded, pts[n])[1].min()
            d2 = trimesh.proximity.closest_point(parts[n].welded, pts[o])[1].min()
            d = float(min(d1, d2)); near[n][o] = d; near[o][n] = d
    seen, todo = {root}, [root]
    while todo:
        a = todo.pop()
        for b, d in near[a].items():
            if d <= touch and b not in seen: seen.add(b); todo.append(b)
    bad = {}
    for n in names:
        if n in seen: continue
        cand = {o: d for o, d in near[n].items() if o in seen}
        o = min(cand, key=cand.get) if cand else None
        bad[n] = dict(nearest_attached=o, gap_to_attached_mm=round(1000 * cand[o], 1) if o else None)
    return dict(status='PASS' if not bad else 'FAIL', parts=len(names), floating=len(bad), floating_parts=bad,
                rule='every part joins the body through a chain of parts that touch (2 mm or closer); wheels hang on axles and are checked by scale')


def health(parts):
    rows, tot = {}, dict(open_edges=0, nonmanifold_edges=0, winding_inconsistent_parts=0)
    for n, p in parts.items():
        m = p.welded
        e = np.sort(m.edges, 1); u, c = np.unique(e, axis=0, return_counts=True)
        r = dict(open_edges=int((c == 1).sum()), nonmanifold_edges=int((c > 2).sum()), winding_consistent=bool(m.is_winding_consistent))
        rows[n] = r; tot['open_edges'] += r['open_edges']; tot['nonmanifold_edges'] += r['nonmanifold_edges']
        tot['winding_inconsistent_parts'] += int(not r['winding_consistent'])
    ok = tot['open_edges'] == 0 and tot['nonmanifold_edges'] == 0 and tot['winding_inconsistent_parts'] == 0
    worst = sorted(rows.items(), key=lambda kv: -(kv[1]['open_edges'] + kv[1]['nonmanifold_edges']))[:12]
    return dict(status='PASS' if ok else 'FAIL', **tot, worst=dict(worst))


def scale(parts):
    allv = np.vstack([p.welded.vertices for n, p in parts.items()])
    body = np.vstack([p.welded.vertices for n, p in parts.items() if not n.startswith(('mirror_', 'antenna'))])
    wf = [parts[n].welded.bounds.mean(0) for n in parts if n.startswith(('wheel_FL_0', 'wheel_FR_0'))]
    wr = [parts[n].welded.bounds.mean(0) for n in parts if n.startswith(('wheel_RL_0', 'wheel_RR_0', 'wheel_RL_2', 'wheel_RR_2'))]
    got = dict(length=float(np.ptp(allv[:, 2])), width=float(np.ptp(body[:, 0])), height=float(np.ptp(allv[:, 1])),
               wheelbase=float(np.mean([w[2] for w in wr]) - np.mean([w[2] for w in wf])))
    rows = {}
    for k, v in SPEC.items():
        e = 100 * (got[k] - v) / v
        rows[k] = dict(measured_mm=round(1000 * got[k]), spec_mm=round(1000 * v), error_pct=round(e, 2), status='PASS' if abs(e) <= 1 else 'FAIL')
    fx = [w[0] for w in wf]; rx = sorted(w[0] for w in wr)
    rows['track_front'] = dict(measured_mm=round(1000 * (max(fx) - min(fx))), status='NOT CHECKED',
                               reason='no published 2013 track figure in hand; not invented')
    return dict(status='PASS' if all(r['status'] == 'PASS' for r in rows.values() if r['status'] != 'NOT CHECKED') else 'FAIL',
                spec_source=SPEC_SRC, width_note='width without mirrors', **rows)


def main(cand, out, ai=None):
    parts, _ = geom.load(cand)
    res = dict(candidate=cand)
    if ai:
        from engine.fuse import coverage
        cv = coverage.run(ai, cand, out.replace('.json', '_coverage.json'))
        n = int(cv.get('gap_points', -1))
        res['coverage'] = dict(status='PASS' if n == 0 else 'FAIL', gap_points=n, samples=cv.get('points'),
                               by_pair=dict(list(cv.get('gaps_by_part_pair', {}).items())[:12]))
    res['seams'] = {k: seam(parts, *v) for k, v in SEAMS.items()}
    res['seams_summary'] = dict(passed=sum(r['status'] == 'PASS' for r in res['seams'].values()), total=len(SEAMS))
    res['floating'] = floating(parts)
    res['mesh_health'] = health(parts)
    res['scale'] = scale(parts)
    json.dump(res, open(out, 'w'), indent=1, default=float)
    for k in ('coverage', 'floating', 'mesh_health', 'scale'):
        if k in res: print(k, res[k]['status'], {a: b for a, b in res[k].items() if a not in ('floating_parts', 'worst', 'by_pair', 'status')})
    for k, v in res['seams'].items(): print(' seam', k, v)


if __name__ == '__main__':
    main(*sys.argv[1:4])
