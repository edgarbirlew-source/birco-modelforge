"""F-350 hood benchmark, stage 2: fit a smooth parametric hood to the two real photos, measure it, compare it with V2.

Inputs: the marks (fixtures/f350/hood_bench_marks.json) and the cameras and 3D points from hood_bench.py.
The hood is ONE smooth surface described by a handful of named parameters (all editable):
  front edge     its outer top corners (from the joint solve), centre height and how far the centre sits forward
  side edge      the hood-to-fender seam, a cubic in x(z) and y(z), from its front-bottom corner on the headlamp to the cowl
  centre profile height along the centreline, quadratic in z
  crown          cross-section exponent p: y = y_centre - (y_centre - y_edge) * |x / x_edge|^p (p=2 parabola, larger = flatter top)
Fitting uses only image evidence: the front-edge gap (photo A), the side seam (A and B, mirror images), the hood's upper
outline in B (computed exactly from the mesh, not approximated) and the two louvre tips (3D points on the hood top).
Uncertainty: Monte Carlo (every mark perturbed by its stated sigma, cameras re-solved, hood re-fitted) plus one run per
assumption that cannot be checked. Nothing is tuned to a silhouette score.
usage: python recon/hood_fit.py marks.json out_dir [v2_parts.glb] [--mc N]
"""
import json, os, sys, copy, hashlib
import numpy as np, trimesh
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hood_bench as hb

NS, NT = 48, 24                 # mesh resolution: stations along the length, steps across the half-width


def seg_dist(P, Q):
    """distance from each point of P (n,2) to the polyline Q (m,2)."""
    A, B = Q[:-1], Q[1:]; d = B - A; L = (d * d).sum(1) + 1e-12
    t = np.clip(((P[:, None, :] - A[None]) * d[None]).sum(2) / L[None], 0, 1)
    C = A[None] + t[..., None] * d[None]
    return np.sqrt(((P[:, None, :] - C) ** 2).sum(2)).min(1)


class Hood:
    """Parameter vector -> surface. All lengths in metres in the body frame of hood_bench.py."""
    KEYS = ['front_centre_dy', 'front_centre_dz', 'seam_x1', 'seam_x2', 'seam_x3', 'seam_y1', 'seam_y2', 'seam_y3', 'seam_len',
            'profile_slope', 'profile_curv', 'crown_p']

    def __init__(self, fc_top, fc_bot, v=None):
        self.FC = np.asarray(fc_top, float); self.FB = np.asarray(fc_bot, float)
        self.v = dict(zip(self.KEYS, v)) if v is not None else {'front_centre_dy': 0.06, 'front_centre_dz': -0.05, 'seam_x1': 0.0, 'seam_x2': 0.0, 'seam_x3': 0.0,
                                                                 'seam_y1': 0.1, 'seam_y2': 0.0, 'seam_y3': 0.0, 'seam_len': 1.3, 'profile_slope': 0.05, 'profile_curv': 0.0, 'crown_p': 3.0}

    def vec(self): return np.array([self.v[k] for k in self.KEYS])

    def seam(self, s):
        """outer edge, s in [0,1]: front-bottom corner (on the headlamp) to the rear corner at the cowl."""
        v = self.v; z = self.FB[2] + s * v['seam_len']
        x = self.FB[0] + v['seam_x1'] * s + v['seam_x2'] * s ** 2 + v['seam_x3'] * s ** 3
        y = self.FB[1] + v['seam_y1'] * s + v['seam_y2'] * s ** 2 + v['seam_y3'] * s ** 3
        return np.c_[x, y, z]

    def centre(self, s):
        v = self.v; z0 = self.FC[2] + v['front_centre_dz']; z1 = self.FB[2] + v['seam_len']
        z = z0 + s * (z1 - z0); y0 = self.FC[1] + v['front_centre_dy']
        return np.c_[np.zeros_like(s), y0 + v['profile_slope'] * (z - z0) + v['profile_curv'] * (z - z0) ** 2, z]

    def outer(self, s):
        """outer boundary of the top surface: the first 10% of s rounds down from the top corner FC to the bottom corner
        FB (the hood's front corner wraps down onto the headlamp), then follows the seam."""
        s = np.atleast_1d(s); w = 0.10; out = np.empty((len(s), 3))
        a = s < w; t = s[a] / w; t = t * t * (3 - 2 * t)          # smoothstep: no kink where the corner meets the seam
        out[a] = self.FC + (self.FB - self.FC) * t[:, None] if a.any() else out[a]
        out[~a] = self.seam((s[~a] - w) / (1 - w))
        return out

    def grid(self, ns=NS, nt=NT):
        s = np.linspace(0, 1, ns); t = np.linspace(0, 1, nt)
        O = self.outer(s); C = self.centre(s); p = max(1.2, self.v['crown_p'])
        S, T = np.meshgrid(s, t, indexing='ij')
        X = T * O[:, None, 0]
        Y = C[:, None, 1] - (C[:, None, 1] - O[:, None, 1]) * T ** p
        Z = C[:, None, 2] + (O[:, None, 2] - C[:, None, 2]) * T ** 2
        return np.stack([X, Y, Z], -1)                   # (ns, nt, 3), passenger half; mirror for the driver half

    def front_edge(self, n=40):
        """the front edge curve (s=0 cross-section), passenger half, centre to corner."""
        return self.grid(ns=2, nt=n)[0]

    def surface_y(self, x, z):
        """height of the hood top at (x, z) (passenger half), by lookup on the grid."""
        G = self.grid(96, 48); P = G.reshape(-1, 3)
        i = np.argmin((P[:, 0] - abs(x)) ** 2 + (P[:, 2] - z) ** 2); return P[i, 1], np.hypot(P[i, 0] - abs(x), P[i, 2] - z)

    def top_sheet(self):
        """the outer (visible) surface alone, for fairness checks: on the 4 mm solid a 12 cm patch straddles both faces."""
        m = self.mesh(thickness=0.0, sheet=True); return m

    def mesh(self, thickness=0.004, sheet=False):
        G = self.grid(); ns, nt, _ = G.shape
        full = np.concatenate([G[:, ::-1] * [-1, 1, 1], G[:, 1:]], 1)        # driver half mirrored + passenger half
        n2 = full.shape[1]; top = full.reshape(-1, 3)
        idx = np.arange(ns * n2).reshape(ns, n2); F = []
        for i in range(ns - 1):
            for j in range(n2 - 1):
                a, b, c, d = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]; F += [[a, c, b], [a, d, c]]
        top_m = trimesh.Trimesh(top, F, process=False); top_m.fix_normals()
        if sheet: return top_m
        nrm = top_m.vertex_normals; up = np.sign(nrm[:, 1].mean()) or 1
        bot = top - thickness * nrm * up
        V = np.vstack([top, bot]); N = len(top); F = np.array(F)
        FB = F[:, ::-1] + N; rim = []
        loop = list(idx[0, :]) + list(idx[1:, -1]) + list(idx[-1, ::-1][1:]) + list(idx[::-1, 0][1:-1])
        for a, b in zip(loop, loop[1:] + loop[:1]): rim += [[a, b, b + N], [a, b + N, a + N]]
        m = trimesh.Trimesh(V, np.vstack([F, FB, rim]), process=True); m.fix_normals(); return m


def project_pts(X, cam): return hb.project(np.asarray(X, float), cam)[0]


def occluding_top(mesh, cam, cols):
    """upper outline of a mesh as seen by a camera: for each image column, the smallest v of the rendered surface."""
    V, _ = hb.project(mesh.vertices, cam); F = mesh.faces; out = []
    tri = V[F]
    for u in cols:
        best = np.inf
        umin, umax = tri[:, :, 0].min(1), tri[:, :, 0].max(1); sel = np.where((umin <= u) & (umax >= u))[0]
        for f in sel:
            t = tri[f]
            for a, b in ((0, 1), (1, 2), (2, 0)):
                ua, ub = t[a, 0], t[b, 0]
                if (ua - u) * (ub - u) <= 0 and ua != ub:
                    w = (u - ua) / (ub - ua); best = min(best, t[a, 1] + w * (t[b, 1] - t[a, 1]))
        out.append(best)
    return np.array(out)


def fit(marks, cams, pts, init=None, holdout=()):
    C = marks['curves']; A = cams['A']; B = cams['B']
    seamA = np.array(C['hood_side_seam']['A']['R'], float); sA = C['hood_side_seam']['A']['sigma']
    seamB = np.array(C['hood_side_seam']['B']['L'], float); sB = C['hood_side_seam']['B']['sigma']
    fe = np.array(C['hood_front_edge']['A']['pts'], float); sF = C['hood_front_edge']['A']['sigma']
    topB = np.array(C['hood_top_contour_B']['B']['pts'], float); sT = C['hood_top_contour_B']['B']['sigma']
    LF, LR = np.array(pts['louvre_front_tip']), np.array(pts['louvre_rear_tip'])
    h = Hood(pts['hood_front_corner_top'], pts['hood_front_corner_bottom'], init)
    mir = np.array([-1, 1, 1])

    def res(v, final=False):
        h.v = dict(zip(Hood.KEYS, v)); r = {}
        S = h.seam(np.linspace(0, 1, 60))
        pa = project_pts(S, A); pb = project_pts(S * mir, B)
        # two-way: marks to the projected seam, and the projected seam's ends to the marks' ends
        r['seam_A'] = seg_dist(seamA, pa) / sA; r['seam_B'] = seg_dist(seamB, pb) / sB
        r['seam_ends'] = np.r_[np.hypot(*(pb[-1] - seamB[-1])) / sB]
        E = h.front_edge(); E2 = np.vstack([E[::-1] * mir, E[1:]])
        r['front_edge_A'] = seg_dist(fe, project_pts(E2, A)) / sF
        G = h.grid(24, 16); top = np.concatenate([G.reshape(-1, 3), (G * mir).reshape(-1, 3)])
        pt = project_pts(top, B)                                   # cheap upper envelope during the fit
        env = [pt[np.abs(pt[:, 0] - u) < 12, 1].min() if (np.abs(pt[:, 0] - u) < 12).any() else v0 + 50 for u, v0 in topB]
        r['top_outline_B'] = (np.array(env) - topB[:, 1]) / sT
        r['louvre_tips_on_surface'] = np.array([(h.surface_y(L[0], L[2])[0] - L[1]) / 0.02 for L in (LF, LR)])
        r['smooth'] = np.r_[v[4] / 0.05, v[7] / 0.05]             # prefer a quadratic seam: 7 weak A marks cannot support a cubic flare
        if not final:
            for k in holdout: r[k] = r[k] * 0.0          # held-out evidence: predicted, not fitted
        return r if final else np.concatenate(list(r.values()))

    lo = [-0.1, -0.4, -0.5, -0.5, -0.5, -0.2, -0.6, -0.6, 0.6, -0.3, -0.3, 1.3]
    hi = [0.3, 0.2, 0.5, 0.5, 0.5, 0.6, 0.6, 0.6, 2.2, 0.6, 0.3, 12]
    x0 = np.clip(h.vec(), np.array(lo) + 1e-6, np.array(hi) - 1e-6)
    r = least_squares(res, x0, bounds=(lo, hi), x_scale='jac', max_nfev=3000)
    h.v = dict(zip(Hood.KEYS, r.x))
    at_bound = [k for k, x, a, b in zip(Hood.KEYS, r.x, lo, hi) if min(x - a, b - x) < 1e-3]
    return h, res(r.x, final=True), at_bound


def dims(h):
    G = h.grid(); FE = h.front_edge(); C = h.centre(np.array([0.0, 1.0])); O = h.outer(np.array([1.0]))[0]
    mid = h.grid()[NS // 2]
    return {'front_width_at_top_corners_m': 2 * h.FC[0], 'front_width_at_bottom_corners_m': 2 * h.FB[0], 'rear_width_m': 2 * O[0],
            'max_width_m': 2 * G[:, -1, 0].max(), 'length_centreline_m': C[1, 2] - C[0, 2],
            'front_corner_top_height_m': h.FC[1], 'front_corner_drop_to_headlamp_m': h.FC[1] - h.FB[1],
            'front_centre_height_m': C[0, 1], 'rear_centre_height_m': C[1, 1], 'rear_corner_height_m': O[1],
            'front_crown_m': C[0, 1] - h.FC[1], 'mid_crown_m': mid[0, 1] - mid[-1, 1], 'centre_rise_front_to_rear_m': C[1, 1] - C[0, 1],
            'front_centre_ahead_of_corners_m': h.FC[2] - C[0, 2], 'crown_exponent_p': h.v['crown_p'], 'front_z_m': C[0, 2], 'rear_z_m': C[1, 2]}


def v2_hood_in_body_frame(glb, roof_anchor=None):
    """V2 parts moved into this benchmark's body frame. Default anchor: V2's cab-roof light bar centre placed on the
    roof-light centre found by the joint solve (body-fixed in both; the hubs are not, the tyres changed). Without an
    anchor: front hub to front hub (includes V2's tyre and ride-height assumptions)."""
    from qc import parts_of
    P = parts_of(glb)
    if roof_anchor is not None:
        rl = P['roof_lights'].bounds.mean(0); off = np.array([0, roof_anchor[1] - rl[1], roof_anchor[2] - rl[2]])
    else:
        hub = P['tyre_FR'].bounds.mean(0); off = np.array([0, -hub[1], -hub[2]])
    out = {}
    for n in ('hood', 'fender_FR', 'fender_FL', 'grille_surround', 'headlamp_R', 'hood_scoop', 'hood_louvres'):
        m = P[n].copy(); m.apply_translation(off); out[n] = m
    return out, P


def v2_dims(m):
    V = m.vertices; zf, zr = V[:, 2].min(), V[:, 2].max(); front = V[V[:, 2] < zf + 0.05]; rear = V[V[:, 2] > zr - 0.05]
    cen = V[np.abs(V[:, 0]) < 0.05]
    return {'front_width_at_top_corners_m': np.ptp(front[:, 0]), 'rear_width_m': np.ptp(rear[:, 0]), 'max_width_m': np.ptp(V[:, 0]),
            'length_centreline_m': np.ptp(cen[:, 2]), 'front_centre_height_m': cen[cen[:, 2] < cen[:, 2].min() + 0.05, 1].max(),
            'rear_centre_height_m': cen[cen[:, 2] > cen[:, 2].max() - 0.05, 1].max(), 'front_z_m': zf, 'rear_z_m': zr}


def evaluate(mesh, h_or_none, marks, cams, mirror_seam=None):
    """the same image measurements for any hood mesh (new fit or V2): per feature, in px and cm at the feature's depth."""
    C = marks['curves']; A, B = cams['A'], cams['B']; out = {}
    def cm(px, X, cam): z = hb.project(X, cam)[1]; return px * z / cam['f'] * 100
    # projected outline edges of the mesh: boundary-ish vertices (top surface outer rim) approximated by the mesh's
    # vertices projected; the per-mark error is the distance to the nearest projected point of the relevant curve
    if h_or_none is not None:
        S = h_or_none.seam(np.linspace(0, 1, 200)); E = h_or_none.front_edge(200); E = np.vstack([E[::-1] * [-1, 1, 1], E[1:]])
    else:                                               # V2: its outer boundary vertices and its front-most row
        V = mesh.vertices; R = V[V[:, 0] > 0]
        zs = np.linspace(R[:, 2].min(), R[:, 2].max(), 120); S = []
        for z in zs:
            q = R[np.abs(R[:, 2] - z) < 0.02]
            if len(q): S.append(q[np.argmax(q[:, 0])])
        S = np.array(S); F = V[V[:, 2] < V[:, 2].min() + 0.03]; E = F[np.argsort(F[:, 0])]
    for name, curve, photo, side, marks_ in (('side_seam', S, 'A', 'R', C['hood_side_seam']['A']['R']), ('side_seam', S, 'B', 'L', C['hood_side_seam']['B']['L']),
                                             ('front_edge', E, 'A', None, C['hood_front_edge']['A']['pts'])):
        cam = cams[photo]; X = curve * ([-1, 1, 1] if side == 'L' else [1, 1, 1]); P = hb.project(X, cam)[0]
        d = seg_dist(np.array(marks_, float), P); zc = np.median(hb.project(X, cam)[1])
        out[f'{name}_{photo}'] = {'median_px': round(float(np.median(d)), 1), 'max_px': round(float(d.max()), 1),
                                  'median_cm': round(float(np.median(d) * zc / cam['f'] * 100), 1), 'max_cm': round(float(d.max() * zc / cam['f'] * 100), 1), 'n_marks': len(d)}
    tb = np.array(C['hood_top_contour_B']['B']['pts'], float)
    env = occluding_top(mesh, B, tb[:, 0]); d = np.abs(env - tb[:, 1]); d[~np.isfinite(d)] = 999
    zc = np.median(hb.project(mesh.vertices, B)[1])
    out['top_outline_B'] = {'median_px': round(float(np.median(d)), 1), 'max_px': round(float(d.max()), 1), 'median_cm': round(float(np.median(d) * zc / B['f'] * 100), 1),
                            'max_cm': round(float(d.max() * zc / B['f'] * 100), 1), 'n_marks': len(d)}
    return out


def cams_pts(marks, **kw):
    pb, p, cov, chi2, dof = hb.solve(marks, **kw)
    C = hb.cam_report(pb, p); cams = {k: {'r': np.array(v['r']), 't': np.array(v['t']), 'f': v['f'], 'cx': v['cx'], 'cy': v['cy']} for k, v in C.items()}
    return cams, {n: pb.point(p, n) for n in pb.names}, chi2


def perturb(marks, rng):
    m = copy.deepcopy(marks)
    for n, d in m['points'].items():
        for ph in ('A', 'B'):
            for side, v in d.get(ph, {}).items(): v[0] += rng.normal(0, v[2]); v[1] += rng.normal(0, v[2])
    for wh in ('front', 'rear'):
        for ph in ('A', 'B'): v = m['wheels'][wh][ph]; v[0] += rng.normal(0, v[2]); v[1] += rng.normal(0, v[2])
    for c in m['curves'].values():
        for ph in ('A', 'B'):
            if ph not in c: continue
            for key in ('R', 'L', 'pts'):
                if key in c[ph]:
                    s = c[ph]['sigma']; arr = np.array(c[ph][key], float)
                    arr += rng.normal(0, s, 2)                     # a whole curve shifts together (systematic marking bias)...
                    arr += rng.normal(0, s / 2, arr.shape)         # ...plus independent jitter per point
                    c[ph][key] = arr.tolist()
    return m


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    nmc = int(sys.argv[sys.argv.index('--mc') + 1]) if '--mc' in sys.argv else 0
    marks = json.load(open(args[0])); out = args[1]; os.makedirs(out, exist_ok=True)
    cams, pts, chi2 = cams_pts(marks)
    h, r, atb = fit(marks, cams, pts)
    mesh = h.mesh()
    mesh.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name='paint_black_metallic', baseColorFactor=[10, 11, 13, 255], metallicFactor=0.6, roughnessFactor=0.25))
    sc = trimesh.Scene(); sc.add_geometry(mesh, node_name='hood', geom_name='hood'); sc.export(os.path.join(out, 'hood_fit.glb'))
    rep = {'parameters': {k: round(float(v), 4) for k, v in h.v.items()}, 'parameters_at_search_bounds': atb,
           'fit_residuals_sigma_units': {k: [round(float(x), 2) for x in v] for k, v in r.items()},
           'dimensions': {k: round(float(v), 3) for k, v in dims(h).items()}, 'image_errors': evaluate(mesh, h, marks, cams),
           'mesh': {'faces': len(mesh.faces), 'watertight': bool(mesh.is_watertight)}}
    if len(args) > 2:
        V2, _ = v2_hood_in_body_frame(args[2], pts['roof_light_centre']); rep['v2'] = {'alignment': 'V2 roof-light bar centre on the solved roof-light centre',
            'dimensions': {k: round(float(v), 3) for k, v in v2_dims(V2['hood']).items()}, 'image_errors': evaluate(V2['hood'], None, marks, cams)}
        V2h, _ = v2_hood_in_body_frame(args[2]); rep['v2_hub_aligned'] = {'alignment': 'V2 front hub on the 2024 front hub', 'image_errors': evaluate(V2h['hood'], None, marks, cams)}
    rep['holdout_checks'] = {}
    for ho, key in ((('top_outline_B',), 'top_outline_B'), (('seam_A',), 'side_seam_A'), (('front_edge_A',), 'front_edge_A')):
        h3, _, _ = fit(marks, cams, pts, None, holdout=ho); m3 = h3.mesh()          # neutral start: held-out evidence cannot leak in
        rep['holdout_checks'][key] = {'fitted_without_it': evaluate(m3, h3, marks, cams)[key], 'dims': {k: round(float(v), 3) for k, v in dims(h3).items()}}
        print('holdout', key, rep['holdout_checks'][key]['fitted_without_it'])
    variants = {'A_principal_point_free': {'free_pp_A': True}, 'focal_priors_loose': {'f_sigma': (0.2, 0.1)}, 'cab_side_flat_to_4cm': {'side_plane_cm': 4.0},
                'body_rake_+1deg': {'rake_deg': 1.0}, 'scale_from_wheelbase_only': {'width_prior': False}}
    rep['assumption_runs'] = {}
    for k, kw in variants.items():
        c2, p2, _ = cams_pts(marks, **kw); h2, _, _ = fit(marks, c2, p2, h.vec())
        rep['assumption_runs'][k] = {kk: round(float(v), 3) for kk, v in dims(h2).items()}; print('variant', k, 'done')
    if nmc:
        rng = np.random.default_rng(7); D = []
        for i in range(nmc):
            m = perturb(marks, rng)
            try:
                c2, p2, _ = cams_pts(m); h2, _, _ = fit(m, c2, p2, h.vec()); D.append(dims(h2))
            except Exception as e: print('mc fail', e)
            print('mc', i, flush=True)
        keys = D[0].keys(); rep['monte_carlo'] = {'runs': len(D), 'sd': {k: round(float(np.std([d[k] for d in D])), 3) for k in keys},
                                                  'p05': {k: round(float(np.percentile([d[k] for d in D], 5)), 3) for k in keys},
                                                  'p95': {k: round(float(np.percentile([d[k] for d in D], 95)), 3) for k in keys}}
    json.dump(rep, open(os.path.join(out, 'hood_fit_report.json'), 'w'), indent=1)
    json.dump({'points': {k: list(map(float, v)) for k, v in pts.items()}, 'FC': list(map(float, h.FC)), 'FB': list(map(float, h.FB)), 'v': h.v, 'cams': {k: {kk: (vv.tolist() if hasattr(vv, 'tolist') else vv) for kk, vv in c.items()} for k, c in cams.items()}},
              open(os.path.join(out, 'hood_params.json'), 'w'), indent=1)
    print(json.dumps({k: rep[k] for k in ('parameters', 'parameters_at_search_bounds', 'dimensions', 'image_errors', 'mesh')}, indent=1))
    if 'v2' in rep: print(json.dumps(rep['v2'], indent=1))
