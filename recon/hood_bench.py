"""F-350 hood benchmark, stage 1: recover both real photos' cameras and the 3D positions of marked body points.

Method (no AI, no invented dimensions):
  * Two real photos of the same truck: A (2024, passenger front three-quarter) and B (2026, driver side).
  * Left/right symmetry: a passenger-side point seen in A and the same driver-side point seen in B are one 3D point
    (x, y, z) and its mirror (-x, y, z). That links the two photos even though they show opposite sides.
  * Focal length from EXIF (23 mm-equivalent, diagonal convention, both phones) as a prior, not a fixed value.
  * Scale from the published wheelbase (only along the length; wheel height and track change between the two
    configurations, so each photo gets its own wheel height and track).
  * Joint least-squares bundle adjustment; every residual is divided by the mark's stated sigma, so the reported
    uncertainties follow from the marking uncertainty (Gauss-Newton covariance), plus a sensitivity run on the
    assumptions that cannot be checked (A's principal point, the focal priors).

Body frame: x+ passenger side, y up, z+ toward the rear. Origin: front axle line (z=0), centreline (x=0), and y=0 at the
A-configuration front hub centre. Units: metres.
usage: python recon/hood_bench.py fixtures/f350/hood_bench_marks.json out_dir
"""
import json, os, sys
import numpy as np, cv2
from scipy.optimize import least_squares

DIAG_35MM = 43.27


def focal_prior(eq_mm, w, h):
    return eq_mm * np.hypot(w, h) / DIAG_35MM


def project(X, cam):
    R, _ = cv2.Rodrigues(np.asarray(cam['r'], float))
    Xc = X @ R.T + cam['t']
    return np.c_[cam['f'] * Xc[:, 0] / Xc[:, 2] + cam['cx'], cam['f'] * Xc[:, 1] / Xc[:, 2] + cam['cy']], Xc[:, 2]


def mirror(X, side):
    X = np.array(X, float)
    if side == 'L': X[..., 0] *= -1
    return X


class Problem:
    """Unknowns: per camera r(3) t(3) f(1) [cx cy for A if free]; per body point x y z (centre points: y z);
    per photo: front and rear hub height and half-track (z fixed by the wheelbase)."""

    def __init__(self, marks, free_pp_A=False, f_sigma=(0.08, 0.03), ppA=None, side_plane_cm=1.5, rake_deg=0.0, rake_sigma_cm=4.0, width_prior=True, use_rake_tie=True):
        self.m = marks; self.wb = marks['scale']['wheelbase_m']
        self.sizes = {k: v['size'] for k, v in marks['photos'].items()}
        # focal prior from the sensor frame the photo came from: A is a crop of a 4000x3000 frame (ExifImageWidth 2916 and
        # the S23's 4:3 sensor), so its pixel focal length is that of the full frame; looser sigma because a resize is possible
        self.fprior = {k: focal_prior(23, *marks['photos'][k].get('frame', self.sizes[k])) for k in self.sizes}
        self.fsig = {'A': f_sigma[0], 'B': f_sigma[1]}
        self.free_pp_A = free_pp_A
        self.ppA = ppA if ppA is not None else (self.sizes['A'][0] / 2, self.sizes['A'][1] / 2)
        self.names = list(marks['points'])
        # structural prior (stated, not measured): the cab side at handle height is flat along the length, so these
        # points share one half-width within side_plane_cm. Without it the two views cannot separate width from depth.
        self.plane = [n for n in marks.get('priors', {}).get('cab_side_plane', [])]
        self.plane_sig = side_plane_cm / 100
        # scale needs one more tie: with each hub free across the width, any scene scale fits the wheelbase. Assumption
        # (stated): in each photo the rear hub sits at the front hub's height in the body frame, i.e. body rake relative to
        # the axles is rake_deg (default 0) within rake_sigma_cm. Sensitivity runs at +/-1 degree.
        # second, independent scale source: published overall width without mirrors (79.9 in, SRW crew cab; the DRW
        # shares cab and front fenders). The cab door skin at handle height is taken as 3 +/- 3 cm inside that half-width.
        wp = marks.get('priors', {}).get('cab_side_half_width_m')
        self.width = (wp['value'], wp['sigma']) if (wp and width_prior) else None
        self.use_rake = use_rake_tie
        self.rake = np.tan(np.radians(rake_deg)) * self.wb; self.rake_sig = rake_sigma_cm / 100
        self.obs = []                                      # (photo, kind, index, side, u, v, sigma)
        for i, n in enumerate(self.names):
            for ph in ('A', 'B'):
                for side, (u, v, s) in marks['points'][n].get(ph, {}).items():
                    self.obs.append((ph, 'pt', i, side, u, v, s))
        for j, wh in enumerate(('front', 'rear')):
            for ph in ('A', 'B'):
                u, v, s = marks['wheels'][wh][ph]; self.obs.append((ph, 'wheel', j, 'R' if ph == 'A' else 'L', u, v, s))
        self.centre = [n for n in self.names if all(list(marks['points'][n][p].keys()) == ['C'] for p in ('A', 'B') if p in marks['points'][n])]

    # ---- parameter vector layout
    def layout(self):
        L = {}; k = 0
        for ph in ('A', 'B'):
            L[ph] = k; k += 7 + (2 if (ph == 'A' and self.free_pp_A) else 0)
        L['pts'] = k
        self.ptidx = {}
        for n in self.names:
            self.ptidx[n] = k; k += 2 if n in self.centre else 3
        L['wheels'] = k; k += 2 * 2 * 2 - 1     # per photo: front y, rear y, half-track front, half-track rear; A front y = 0 (gauge)
        self.L = L; self.n = k; return k

    def cams(self, p):
        out = {}
        for ph in ('A', 'B'):
            k = self.L[ph]; c = {'r': p[k:k + 3], 't': p[k + 3:k + 6], 'f': p[k + 6]}
            if ph == 'A' and self.free_pp_A: c['cx'], c['cy'] = p[k + 7], p[k + 8]
            elif ph == 'A': c['cx'], c['cy'] = self.ppA
            else: c['cx'], c['cy'] = self.sizes['B'][0] / 2, self.sizes['B'][1] / 2
            out[ph] = c
        return out

    def point(self, p, n):
        k = self.ptidx[n]
        return np.array([0.0, p[k], p[k + 1]]) if n in self.centre else p[k:k + 3].copy()

    def wheels(self, p):
        k = self.L['wheels']; w = p[k:k + 7]
        # A: front y fixed 0; rear y, track f, track r ; B: front y, rear y, track f, track r
        A = {'front': np.array([w[1], 0.0, 0.0]), 'rear': np.array([w[2], w[0], self.wb])}
        B = {'front': np.array([w[5], w[3], 0.0]), 'rear': np.array([w[6], w[4], self.wb])}
        return {'A': A, 'B': B}

    def residuals(self, p, detail=False):
        C = self.cams(p); W = self.wheels(p); res = []; rows = []
        for ph, kind, i, side, u, v, s in self.obs:
            if kind == 'pt': X = mirror(self.point(p, self.names[i]), side if side != 'C' else 'R')
            else: X = mirror(W[ph][('front', 'rear')[i]], side)
            (uv,), (z,) = project(X[None], C[ph])
            r = (uv - [u, v]) / s; res += list(r)
            if detail: rows.append((ph, kind, i, side, uv, z, C[ph]['f'], (u, v), s))
        for ph in ('A', 'B'):
            res.append((C[ph]['f'] / self.fprior[ph] - 1) / self.fsig[ph])
        if self.use_rake:
            for ph in ('A', 'B'):
                res.append((W[ph]['rear'][1] - W[ph]['front'][1] - self.rake) / self.rake_sig)
        if self.plane:
            xs = [self.point(p, n)[0] for n in self.plane]; xm = np.mean(xs)
            res += [(x - xm) / self.plane_sig for x in xs]
            if self.width: res.append((xm - self.width[0]) / self.width[1])
        if self.free_pp_A:                                  # very weak prior: principal point within the frame
            res += [(C['A']['cx'] - self.sizes['A'][0] / 2) / 1500, (C['A']['cy'] - self.sizes['A'][1] / 2) / 1500]
        return (np.array(res), rows) if detail else np.array(res)


def initial(pb):
    pb.layout(); p = np.zeros(pb.n)
    guess = {'hood_front_corner_top': (0.82, 0.95, -0.95), 'hood_front_corner_bottom': (0.85, 0.80, -0.92),
             'crease_at_headlamp_rear': (0.92, 0.78, -0.65), 'louvre_front_tip': (0.55, 1.05, -0.25),
             'louvre_rear_tip': (0.6, 1.08, 0.2), 'ford_oval_centre': (0, 0.55, -1.05), 'powerstroke_badge_centre': (1.0, 0.45, 0.95),
             'front_door_handle': (1.0, 0.6, 1.75), 'b_pillar_gap_at_handle': (1.0, 0.6, 1.85), 'rear_door_handle': (1.0, 0.6, 2.65),
             'rear_door_rear_edge': (1.0, 0.6, 2.75), 'roof_light_outer': (0.6, 1.6, 1.1), 'roof_light_inner': (0.3, 1.62, 1.1),
             'roof_light_centre': (0.0, 1.62, 1.1)}
    for n in pb.names:
        k = pb.ptidx[n]; g = guess[n]
        if n in pb.centre: p[k:k + 2] = g[1:]
        else: p[k:k + 3] = g
    k = pb.L['wheels']; p[k:k + 7] = [0.0, 0.95, 1.15, 0.05, 0.05, 0.95, 1.15]
    W = pb.wheels(p)
    for ph in ('A', 'B'):
        obj, img = [], []
        for o in pb.obs:
            if o[0] != ph: continue
            X = mirror(pb.point(p, pb.names[o[2]]), o[3] if o[3] != 'C' else 'R') if o[1] == 'pt' else mirror(W[ph][('front', 'rear')[o[2]]], o[3])
            obj.append(X); img.append(o[4:6])
        f = pb.fprior[ph]; c = (pb.ppA if ph == 'A' else (pb.sizes['B'][0] / 2, pb.sizes['B'][1] / 2))
        K = np.array([[f, 0, c[0]], [0, f, c[1]], [0, 0, 1]])
        ok, r, t = cv2.solvePnP(np.array(obj), np.array(img, float), K, None, flags=cv2.SOLVEPNP_SQPNP)
        k = pb.L[ph]; p[k:k + 3] = r.ravel(); p[k + 3:k + 6] = t.ravel(); p[k + 6] = f
        if ph == 'A' and pb.free_pp_A: p[k + 7:k + 9] = c
    return p


def bounds(pb):
    """Search region only (not information): body points inside a truck-sized box, hubs outboard of the centreline.
    Without it the optimiser can collapse every point onto the camera centres, which fits any marks."""
    lo = np.full(pb.n, -np.inf); hi = np.full(pb.n, np.inf)
    for n in pb.names:
        k = pb.ptidx[n]
        if n in pb.centre: lo[k:k + 2], hi[k:k + 2] = (-1.0, -1.8), (2.5, 3.6)
        else: lo[k:k + 3], hi[k:k + 3] = (0.05, -1.0, -1.8), (1.4, 2.5, 3.6)
    k = pb.L['wheels']; lo[k:k + 7] = [-0.5, 0.5, 0.5, -0.5, -0.5, 0.5, 0.5]; hi[k:k + 7] = [0.5, 1.5, 1.5, 0.5, 0.5, 1.5, 1.5]
    return lo, hi


def solve(marks, **kw):
    pb = Problem(marks, **kw); p0 = initial(pb); lo, hi = bounds(pb); p0 = np.clip(p0, lo + 1e-6, hi - 1e-6)
    r = least_squares(pb.residuals, p0, method='trf', bounds=(lo, hi), x_scale='jac', max_nfev=20000)
    act = [i for i in range(pb.n) if np.isfinite(lo[i]) and (abs(r.x[i] - lo[i]) < 1e-4 or abs(r.x[i] - hi[i]) < 1e-4)]
    if act: print('  WARNING: parameters at search bounds:', act)
    J = r.jac; dof = max(1, len(r.fun) - len(r.x))
    cov = np.linalg.pinv(J.T @ J)                            # residuals are already in sigma units
    chi2 = float(r.fun @ r.fun)
    return pb, r.x, cov, chi2, dof


def point_report(pb, p, cov):
    out = {}
    for n in pb.names:
        k = pb.ptidx[n]; d = 2 if n in pb.centre else 3
        sd = np.sqrt(np.diag(cov)[k:k + d])
        X = pb.point(p, n)
        out[n] = {'xyz_m': [round(float(v), 3) for v in X],
                  'sigma_cm': [round(float(v) * 100, 1) for v in ([0.0] + list(sd) if d == 2 else sd)]}
    return out


def residual_table(pb, p):
    _, rows = pb.residuals(p, detail=True); out = []
    for ph, kind, i, side, uv, z, f, obs, s in rows:
        name = pb.names[i] if kind == 'pt' else f'{("front", "rear")[i]}_wheel_hub'
        e = np.subtract(uv, obs); out.append({'photo': ph, 'point': name, 'side': side, 'marked_px': list(obs), 'model_px': [round(float(v), 1) for v in uv],
                                              'err_px': round(float(np.hypot(*e)), 1), 'err_cm_at_depth': round(float(np.hypot(*e) * z / f * 100), 1),
                                              'sigma_px': s, 'depth_m': round(float(z), 2)})
    return out


def cam_report(pb, p):
    C = pb.cams(p); out = {}
    for ph, c in C.items():
        R, _ = cv2.Rodrigues(np.asarray(c['r'], float)); pos = -R.T @ c['t']
        out[ph] = {'f_px': round(float(c['f']), 1), 'f_prior_px': round(float(pb.fprior[ph]), 1), 'principal_point': [round(float(c['cx'])), round(float(c['cy']))],
                   'position_m': [round(float(v), 3) for v in pos], 'r': [float(v) for v in c['r']], 't': [float(v) for v in c['t']], 'cx': float(c['cx']), 'cy': float(c['cy']), 'f': float(c['f'])}
    return out


if __name__ == '__main__':
    marks = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    runs = {}
    base = solve(marks)
    for label, kw in [('base', {}), ('A_principal_point_free', {'free_pp_A': True}), ('focal_priors_loose', {'f_sigma': (0.2, 0.1)}),
                      ('A_pp_shift_+400x', {'ppA': (1458 + 400, 795)}), ('A_pp_shift_-400x', {'ppA': (1458 - 400, 795)}),
                      ('A_pp_shift_+400y', {'ppA': (1458, 795 + 400)}), ('cab_side_flat_to_4cm', {'side_plane_cm': 4.0}),
                      ('body_rake_+1deg_rear_high', {'rake_deg': 1.0}), ('body_rake_-1deg', {'rake_deg': -1.0}),
                      ('scale_from_wheelbase_only', {'width_prior': False})]:
        pb, p, cov, chi2, dof = solve(marks, **kw)
        runs[label] = {'chi2': round(chi2, 1), 'dof': dof, 'rms_sigma': round(float(np.sqrt(chi2 / max(1, len(pb.obs) * 2))), 2),
                       'cameras': cam_report(pb, p), 'points': point_report(pb, p, cov), 'wheels': {ph: {k: [round(float(x), 3) for x in v] for k, v in w.items()} for ph, w in pb.wheels(p).items()},
                       'residuals': residual_table(pb, p)}
        print(f'{label:28s} chi2={chi2:7.1f} dof={dof} fA={runs[label]["cameras"]["A"]["f_px"]} fB={runs[label]["cameras"]["B"]["f_px"]}')
    json.dump(runs, open(os.path.join(out, 'hood_bench_cameras.json'), 'w'), indent=1)
    b = runs['base']
    for n, v in b['points'].items(): print(f'{n:28s} {v["xyz_m"]}  1sigma cm {v["sigma_cm"]}')
    for r in b['residuals']: print(f'{r["photo"]} {r["point"]:28s} {r["side"]} err {r["err_px"]:6.1f}px ({r["err_cm_at_depth"]} cm)  sigma {r["sigma_px"]}')
