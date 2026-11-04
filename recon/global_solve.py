"""G1: one global camera and landmark solve for the whole F-350, from the two real owner photos.

This generalises recon/hood_bench.py (which it leaves untouched) from 14 hood-area points to every marked landmark on
the truck, and writes ONE versioned object record that holds the cameras, 3D points, their covariance, the scale
priors, the stated assumptions and where every number came from.

Body frame (same as hood_bench): x+ passenger side, y up, z+ toward the rear; origin on the centreline at the front
axle, y=0 at the 2024 (photo A) front hub centre. Metres.

Evidence classes reported for every point:
  two_views            seen in A and in B (left/right symmetry links the opposite sides)
  one_view_symmetric   seen in one photo only, but on both sides of the truck (mirror stereo)
  one_view_assumption  seen in one photo on one side only: its depth along the viewing ray comes from a stated
                       assumption (listed in priors.assumptions), so it is inferred, not measured
usage: python recon/global_solve.py fixtures/f350/global_marks.json out_dir
"""
import json, os, sys, hashlib, datetime
import numpy as np, cv2
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(__file__))
from hood_bench import project, mirror, focal_prior

HB_INIT = {'hood_front_corner_top': (0.6, 0.88, -0.67), 'hood_front_corner_bottom': (0.65, 0.79, -0.66),
           'crease_at_headlamp_rear': (0.92, 0.80, -0.37), 'louvre_front_tip': (0.49, 0.98, -0.12), 'louvre_rear_tip': (0.72, 0.97, 0.2),
           'ford_oval_centre': (0, 0.58, -0.87), 'powerstroke_badge_centre': (0.99, 0.53, 0.8), 'front_door_handle': (0.98, 0.73, 1.75),
           'b_pillar_gap_at_handle': (0.98, 0.72, 1.85), 'rear_door_handle': (0.98, 0.72, 2.65), 'rear_door_rear_edge': (0.98, 0.72, 2.75),
           'roof_light_outer': (0.6, 1.6, 1.1), 'roof_light_inner': (0.3, 1.62, 1.1), 'roof_light_centre': (0.0, 1.62, 1.1)}
PHOTOS = ('A', 'B')


class Global:
    def __init__(self, marks, f_sigma=(0.08, 0.03), side_plane_cm=1.5, rake_deg=0.0, rake_sigma_cm=4.0, width_prior=True,
                 drop=(), assumption_scale=1.0, ppA=None, holdout=(), override_px=None):
        self.m = marks; self.wb = marks['scale']['wheelbase_m']
        self.sizes = {k: v['size'] for k, v in marks['photos'].items()}
        self.fprior = {k: focal_prior(23, *marks['photos'][k].get('frame', self.sizes[k])) for k in self.sizes}
        self.fsig = dict(zip(PHOTOS, f_sigma))
        self.pp = {'A': ppA or (self.sizes['A'][0] / 2, self.sizes['A'][1] / 2), 'B': (self.sizes['B'][0] / 2, self.sizes['B'][1] / 2)}
        self.names = [n for n in marks['points'] if n not in drop]
        pr = marks.get('priors', {})
        self.plane = [n for n in pr.get('cab_side_plane', []) if n in self.names]; self.plane_sig = side_plane_cm / 100
        wp = pr.get('cab_side_half_width_m'); self.width = (wp['value'], wp['sigma']) if (wp and width_prior) else None
        self.rake = np.tan(np.radians(rake_deg)) * self.wb; self.rake_sig = rake_sigma_cm / 100
        self.assume = [a for a in pr.get('assumptions', []) if a['point'] in self.names and a.get('same_as', a['point']) in self.names]
        self.ascale = assumption_scale
        self.obs = []
        for i, n in enumerate(self.names):
            for ph in PHOTOS:
                for side, (u, v, s) in marks['points'][n].get(ph, {}).items():
                    if (ph, n) in holdout: continue                # held-out evidence: predicted, not fitted
                    if override_px and (ph, n, side) in override_px: u, v = override_px[(ph, n, side)]
                    self.obs.append((ph, 'pt', i, side, u, v, s))
        for j, wh in enumerate(('front', 'rear')):
            for ph in PHOTOS:
                u, v, s = marks['wheels'][wh][ph]
                if override_px and (ph, wh + '_wheel_hub', 'R' if ph == 'A' else 'L') in override_px: u, v = override_px[(ph, wh + '_wheel_hub', 'R' if ph == 'A' else 'L')]
                self.obs.append((ph, 'wheel', j, 'R' if ph == 'A' else 'L', u, v, s))
        self.centre = [n for n in self.names if all(set(marks['points'][n][p]) == {'C'} for p in PHOTOS if p in marks['points'][n])]
        k = 0; self.L = {}
        for ph in PHOTOS: self.L[ph] = k; k += 7
        self.ptidx = {}
        for n in self.names: self.ptidx[n] = k; k += 2 if n in self.centre else 3
        self.L['wheels'] = k; k += 7; self.n = k

    def evidence(self, n):
        d = self.m['points'][n]; ph = [p for p in PHOTOS if p in d]
        if len(ph) == 2: return 'two_views'
        if n in self.centre: return 'one_view_centreline'
        return 'one_view_symmetric' if len(d[ph[0]]) == 2 else 'one_view_assumption'

    def cams(self, p):
        return {ph: {'r': p[self.L[ph]:self.L[ph] + 3], 't': p[self.L[ph] + 3:self.L[ph] + 6], 'f': p[self.L[ph] + 6],
                     'cx': self.pp[ph][0], 'cy': self.pp[ph][1]} for ph in PHOTOS}

    def point(self, p, n):
        k = self.ptidx[n]
        return np.array([0.0, p[k], p[k + 1]]) if n in self.centre else p[k:k + 3].copy()

    def wheels(self, p):
        w = p[self.L['wheels']:self.L['wheels'] + 7]
        return {'A': {'front': np.array([w[1], 0.0, 0.0]), 'rear': np.array([w[2], w[0], self.wb])},
                'B': {'front': np.array([w[5], w[3], 0.0]), 'rear': np.array([w[6], w[4], self.wb])}}

    def residuals(self, p, detail=False):
        C = self.cams(p); W = self.wheels(p); res = []; rows = []
        for ph, kind, i, side, u, v, s in self.obs:
            X = mirror(self.point(p, self.names[i]), side if side != 'C' else 'R') if kind == 'pt' else mirror(W[ph][('front', 'rear')[i]], side)
            (uv,), (z,) = project(X[None], C[ph]); res += list((uv - [u, v]) / s)
            if detail: rows.append((ph, kind, i, side, uv, z, C[ph]['f'], (u, v), s))
        for ph in PHOTOS: res.append((C[ph]['f'] / self.fprior[ph] - 1) / self.fsig[ph])
        for ph in PHOTOS: res.append((W[ph]['rear'][1] - W[ph]['front'][1] - self.rake) / self.rake_sig)
        if self.plane:
            xs = [self.point(p, n)[0] for n in self.plane]; xm = np.mean(xs); res += [(x - xm) / self.plane_sig for x in xs]
            if self.width: res.append((xm - self.width[0]) / self.width[1])
        for a in self.assume:
            ref = self.point(p, a['same_as'])[a['axis']] if 'same_as' in a else a['value']
            res.append((self.point(p, a['point'])[a['axis']] - ref) / (a['sigma_m'] * self.ascale))
        return (np.array(res), rows) if detail else np.array(res)

    def initial(self):
        p = np.zeros(self.n)
        for n in self.names:
            g = self.m['points'][n].get('init') or HB_INIT[n]; k = self.ptidx[n]
            if n in self.centre: p[k:k + 2] = g[1:]
            else: p[k:k + 3] = g
        p[self.L['wheels']:self.L['wheels'] + 7] = [0.0, 0.95, 1.15, 0.05, 0.05, 0.95, 1.15]
        W = self.wheels(p)
        for ph in PHOTOS:
            obj, img = [], []
            for o in self.obs:
                if o[0] != ph: continue
                obj.append(mirror(self.point(p, self.names[o[2]]), o[3] if o[3] != 'C' else 'R') if o[1] == 'pt' else mirror(W[ph][('front', 'rear')[o[2]]], o[3]))
                img.append(o[4:6])
            f = self.fprior[ph]; K = np.array([[f, 0, self.pp[ph][0]], [0, f, self.pp[ph][1]], [0, 0, 1]])
            ok, r, t = cv2.solvePnP(np.array(obj), np.array(img, float), K, None, flags=cv2.SOLVEPNP_SQPNP)
            k = self.L[ph]; p[k:k + 3] = r.ravel(); p[k + 3:k + 6] = t.ravel(); p[k + 6] = f
        return p

    def bounds(self):
        lo = np.full(self.n, -np.inf); hi = np.full(self.n, np.inf)
        for n in self.names:
            k = self.ptidx[n]
            if n in self.centre: lo[k:k + 2], hi[k:k + 2] = (-1.2, -1.8), (2.5, 6.5)
            else: lo[k:k + 3], hi[k:k + 3] = (0.05, -1.2, -1.8), (1.6, 2.5, 6.5)
        k = self.L['wheels']; lo[k:k + 7] = [-0.5, 0.5, 0.5, -0.5, -0.5, 0.5, 0.5]; hi[k:k + 7] = [0.5, 1.5, 1.5, 0.5, 0.5, 1.5, 1.5]
        return lo, hi


def solve(marks, p0=None, **kw):
    g = Global(marks, **kw); lo, hi = g.bounds(); p0 = np.clip(g.initial() if p0 is None else p0, lo + 1e-6, hi - 1e-6)
    r = least_squares(g.residuals, p0, method='trf', bounds=(lo, hi), x_scale='jac', max_nfev=40000)
    at = [i for i in range(g.n) if np.isfinite(lo[i]) and (abs(r.x[i] - lo[i]) < 1e-4 or abs(r.x[i] - hi[i]) < 1e-4)]
    cov = np.linalg.pinv(r.jac.T @ r.jac)
    return g, r.x, cov, float(r.fun @ r.fun), at


def cam_record(g, p):
    out = {}
    for ph, c in g.cams(p).items():
        R, _ = cv2.Rodrigues(np.asarray(c['r'], float)); pos = -R.T @ c['t']
        out[ph] = {'f_px': float(c['f']), 'f_prior_px': float(g.fprior[ph]), 'cx': float(c['cx']), 'cy': float(c['cy']), 'r': [float(v) for v in c['r']],
                   't': [float(v) for v in c['t']], 'position_m': [round(float(v), 3) for v in pos], 'image_size': g.sizes[ph],
                   'photo': g.m['photos'][ph]['file'], 'drive_id': g.m['photos'][ph]['drive_id'], 'configuration': g.m['photos'][ph]['config']}
    return out


def residual_rows(g, p):
    _, rows = g.residuals(p, detail=True); out = []
    for ph, kind, i, side, uv, z, f, obs, s in rows:
        e = float(np.hypot(*np.subtract(uv, obs)))
        out.append({'photo': ph, 'point': g.names[i] if kind == 'pt' else ('front', 'rear')[i] + '_wheel_hub', 'side': side, 'marked_px': list(obs),
                    'model_px': [round(float(v), 1) for v in uv], 'err_px': round(e, 1), 'err_cm': round(e * z / f * 100, 2), 'sigma_px': s})
    return out


def record(marks, g, p, cov, chi2, runs):
    pts = {}
    for n in g.names:
        k = g.ptidx[n]; d = 2 if n in g.centre else 3; C = cov[k:k + d, k:k + d]
        if d == 2: C = np.pad(C, ((1, 0), (1, 0)))
        X = g.point(p, n)
        dev = {lab: float(np.linalg.norm(np.subtract(r['points'][n], X))) for lab, r in runs.items() if n in r['points']}
        sens = max((v for lab, v in dev.items() if lab != 'scale_from_wheelbase_only'), default=0.0)
        mk = marks['points'][n]
        pts[n] = {'xyz_m': [round(float(v), 4) for v in X], 'cov_m2': np.round(C, 7).tolist(),
                  'sigma_cm': [round(float(np.sqrt(max(C[i, i], 0))) * 100, 1) for i in range(3)],
                  'assumption_sensitivity_cm': round(sens * 100, 1), 'scale_source_swing_cm': round(dev.get('scale_from_wheelbase_only', 0.0) * 100, 1), 'evidence': g.evidence(n), 'what': mk.get('what', ''),
                  'configuration': mk.get('config', 'body'), 'observations': {ph: mk[ph] for ph in PHOTOS if ph in mk},
                  'assumptions': [a for a in g.assume if a['point'] == n], 'centreline': n in g.centre}
    W = g.wheels(p)
    rec = {'record': 'modelforge.object/f350', 'version': 'g1-' + datetime.date.today().isoformat() + '-' + hashlib.sha1(json.dumps(marks, sort_keys=True).encode()).hexdigest()[:8],
           'status': 'prototype (not approved)', 'frame': 'x+ passenger, y up, z+ rear; origin centreline at front axle, y=0 at the 2024 front hub centre; metres',
           'sources': {'photos': marks['photos'], 'marks_file': 'fixtures/f350/global_marks.json', 'synthetic_or_manufacturer_images_used': False},
           'cameras': cam_record(g, p), 'points': pts,
           'wheels_per_configuration': {ph: {k: [round(float(x), 4) for x in v] for k, v in w.items()} for ph, w in W.items()},
           'scale_priors': {'wheelbase_m': marks['scale'], 'cab_side_half_width_m': marks['priors'].get('cab_side_half_width_m')},
           'structural_priors': {'cab_side_plane': g.plane, 'cab_side_plane_sigma_cm': g.plane_sig * 100, 'body_rake_deg': 0.0, 'rake_sigma_cm': g.rake_sig * 100},
           'assumptions': g.assume, 'curves': {k: v for k, v in marks['curves'].items()},
           'candidates_not_visible': marks.get('candidates_not_visible', []),
           'fit': {'chi2': round(chi2, 1), 'n_obs_px': 2 * len(g.obs), 'n_params': g.n, 'residuals': residual_rows(g, p)},
           'sensitivity_runs': {lab: {'chi2': r['chi2']} for lab, r in runs.items()}}
    ev = {}
    for n, v in pts.items(): ev.setdefault(v['evidence'], []).append(n)
    rec['evidence_summary'] = {k: sorted(v) for k, v in ev.items()}
    return rec


VARIANTS = [('focal_priors_loose', {'f_sigma': (0.2, 0.1)}), ('A_pp_shift_+400x', {'ppA': (1458 + 400, 795)}), ('A_pp_shift_-400x', {'ppA': (1458 - 400, 795)}),
            ('cab_side_flat_to_4cm', {'side_plane_cm': 4.0}), ('body_rake_+1deg', {'rake_deg': 1.0}), ('body_rake_-1deg', {'rake_deg': -1.0}),
            ('scale_from_wheelbase_only', {'width_prior': False}), ('assumptions_x2_looser', {'assumption_scale': 2.0}),
            ('without_step_bars', {'drop': ('step_bar_front_end', 'step_bar_rear_end')})]


def run(marks):
    g, p, cov, chi2, at = solve(marks)
    runs = {}
    for lab, kw in VARIANTS:
        g2, p2, _, c2, _ = solve(marks, **kw)
        runs[lab] = {'chi2': round(c2, 1), 'points': {n: [float(v) for v in g2.point(p2, n)] for n in g2.names}}
    rec = record(marks, g, p, cov, chi2, runs); rec['fit']['parameters_at_search_bounds'] = at
    return rec


if __name__ == '__main__':
    marks = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    rec = run(marks); json.dump(rec, open(os.path.join(out, 'f350_object_g1.json'), 'w'), indent=1)
    print('chi2', rec['fit']['chi2'], 'obs', rec['fit']['n_obs_px'], 'params', rec['fit']['n_params'], 'at bounds', rec['fit']['parameters_at_search_bounds'])
    for c, v in rec['cameras'].items(): print(c, 'f', round(v['f_px']), 'pos', v['position_m'])
    for n, v in rec['points'].items(): print(f"{n:32s} {v['evidence']:20s} {v['xyz_m']}  sd cm {v['sigma_cm']}  sens {v['assumption_sensitivity_cm']}")
    worst = sorted(rec['fit']['residuals'], key=lambda r: -r['err_px'] / r['sigma_px'])[:12]
    for r in worst: print('  worst', r['photo'], r['point'], r['side'], r['err_px'], 'px', r['err_cm'], 'cm sigma', r['sigma_px'])
