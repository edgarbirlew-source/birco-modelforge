"""T1 characterisation: is the synthetic-recovery miss a solver defect or the marking noise the two photos allow?
Runs the same synthetic set-up as tests/whole_truck_test.py T1 (truth = current solution, cameras like A and B, noise =
each mark's stated sigma_px) for (a) zero noise, (b) many noise seeds, and splits each error into a common shift of the
whole truck (frame/origin error: where the front hub is) and the remaining shape error between landmarks.
The T1 threshold itself (2 cm median, two-view points, absolute) is not changed.
usage: python recon/t1_characterize.py fixtures/f350/global_marks.json out.json [n_seeds]
"""
import json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import global_solve as gs
from hood_bench import project, mirror

marks = json.load(open(sys.argv[1])); out = sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 20
g, p, cov, chi2, _ = gs.solve(marks)
truth = {n: g.point(p, n) for n in g.names}; C = g.cams(p); W = g.wheels(p)
two = [n for n in g.names if g.evidence(n) == 'two_views']


def synth(scale):
    rng = np.random.default_rng(scale[1]); ov = {}
    for ph, kind, i, side, u, v, s in g.obs:
        X = mirror(truth[g.names[i]], side if side != 'C' else 'R') if kind == 'pt' else mirror(W[ph][('front', 'rear')[i]], side)
        (uv,), _ = project(X[None], C[ph]); key = (ph, g.names[i] if kind == 'pt' else ('front', 'rear')[i] + '_wheel_hub', side)
        ov[key] = list(uv + rng.normal(0, s * scale[0], 2))
    gS, pS, covS, _, _ = gs.solve(marks, override_px=ov)
    E = np.array([gS.point(pS, n) - truth[n] for n in two])
    shift = E.mean(0); shape = E - shift
    # best similarity (scale about the centroid) after the shift: how much is a size error
    T = np.array([truth[n] for n in two]); Tc = T - T.mean(0)
    k = float((shape * Tc).sum() / (Tc * Tc).sum())
    rest = shape - k * Tc
    return {'median_cm': float(np.median(np.linalg.norm(E, axis=1)) * 100), 'shift_cm': (shift * 100).round(2).tolist(),
            'median_after_shift_cm': float(np.median(np.linalg.norm(shape, axis=1)) * 100),
            'size_error_pct': round(k * 100, 2), 'median_after_shift_and_size_cm': float(np.median(np.linalg.norm(rest, axis=1)) * 100)}

res = {'zero_noise': synth((0.0, 0)), 'seed7_as_in_T1': synth((1.0, 7)), 'seeds': [synth((1.0, s)) for s in range(100, 100 + N)]}
m = np.array([r['median_cm'] for r in res['seeds']]); ms = np.array([r['median_after_shift_cm'] for r in res['seeds']])
mss = np.array([r['median_after_shift_and_size_cm'] for r in res['seeds']])
res['summary'] = {'n_seeds': N, 'median_two_view_cm': {'p10': round(float(np.percentile(m, 10)), 2), 'median': round(float(np.median(m)), 2), 'p90': round(float(np.percentile(m, 90)), 2)},
                  'share_of_seeds_meeting_2cm': round(float(np.mean(m <= 2.0)), 2),
                  'after_removing_common_shift_cm': round(float(np.median(ms)), 2), 'after_shift_and_size_cm': round(float(np.median(mss)), 2),
                  'size_error_pct_abs_median': round(float(np.median([abs(r['size_error_pct']) for r in res['seeds']])), 2)}
json.dump(res, open(out, 'w'), indent=1); print(json.dumps(res['zero_noise'])); print(json.dumps(res['seed7_as_in_T1'])); print(json.dumps(res['summary']))
