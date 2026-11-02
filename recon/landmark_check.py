"""Feature-placement check against a real photo: where do the model's grille, lamps, hood corner, wheels, doors and
mirror land in the photograph?

Photo points come from a landmark file (marked by eye, with their stated uncertainty). Model points are found on the
named components by an extreme-point rule (for example the grille surround's top corner nearest the camera). Two cameras:
  silhouette  the camera photo_fit.py solved from the outline only;
  landmarks   the same focal length, pose re-solved from the landmarks themselves (PnP), so residuals show shape errors
              rather than a camera that the outline pulled sideways.
Each residual is given in pixels and converted to metres at that point's distance. The vertical component is reported
separately because 'hood too high' is a vertical error. These are estimates: the photo points are hand-marked.
usage: python recon/landmark_check.py model.glb fit.json landmarks.json out.json
"""
import json, sys, os
import numpy as np, cv2, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from photo_fit import camera, project
from qc import parts_of

# landmark -> (part, direction to maximise). x+ = passenger side (the near side in the 2024 photo), y up, z- = front.
RULES = {
    'grille_top_near': ('grille_surround', (1, 1, -0.3)), 'grille_top_far': ('grille_surround', (-1, 1, -0.3)),
    'grille_bottom_near': ('grille_surround', (1, -1, -0.3)),
    'headlamp_top_outer': ('headlamp_R', (1, 1, 0.2)), 'headlamp_bottom_inner': ('headlamp_R', (-1, -1, -0.3)),
    'headlamp_bottom_outer': ('headlamp_R', (1, -1, -0.3)), 'hood_front_corner': (('hood', 'fender_FR'), 'front_outer'),   # the real hood is full width; measure the body corner
    'front_wheel_centre': ('tyre_FR', None), 'rear_wheel_centre': ('tyre_RR', None), 'mirror_centre': ('mirror_R', None),
    'front_door_front_top': ('door_FR', (1, 1, -1)), 'rear_door_rear_top': ('door_RR', (1, 1, 1)),
    'cap_window_front_bottom': ('cap_glass', (1, -1, -1)),
}


def model_point(parts, part, d):
    if isinstance(part, tuple):
        ms = [parts[p] for p in part if p in parts]
        if not ms: return None
        m = trimesh.util.concatenate(ms)
    else:
        m = parts.get(part)
    if m is None: return None
    if d is None:
        c = m.bounds.mean(0); c[0] = m.bounds[1, 0]; return c                         # outer face centre (wheels, mirror)
    v = m.vertices
    if d == 'front_outer':                                                          # the leading edge's outer end
        f = v[v[:, 2] < v[:, 2].min() + 0.10]; f = f[f[:, 1] > f[:, 1].max() - 0.08]; return f[np.argmax(f[:, 0])]
    d = np.asarray(d, float)
    return v[np.argmax(v @ d)]


def residuals(P3, uv, p, W, H):
    C, Rm, f, _ = camera(p, W, H)
    q, z = project(P3, p, W, H); r = q - uv
    return q, r, z, f


def pnp(P3, uv, p, W, H):
    C, Rm, f, (cx, cy) = camera(p, W, H)
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]], float)
    # our camera: x right, y up, looking +fwd; OpenCV: x right, y down, z forward
    R0 = np.stack([Rm[0], -Rm[1], Rm[2]]); rvec, _ = cv2.Rodrigues(R0); tvec = -R0 @ C
    ok, rvec, tvec = cv2.solvePnP(P3.astype(np.float64), uv.astype(np.float64), K, None, rvec, tvec, useExtrinsicGuess=True, flags=cv2.SOLVEPNP_ITERATIVE)
    q, _ = cv2.projectPoints(P3.astype(np.float64), rvec, tvec, K, None); q = q[:, 0]
    R, _ = cv2.Rodrigues(rvec); z = (P3 @ R.T + tvec.ravel())[:, 2]
    return q, q - uv, z, f


def run(glb, fitp, lmp):
    parts = parts_of(glb); fit = json.load(open(fitp)); L = json.load(open(lmp))
    W, H = fit['blender']['resolution']; p = list(fit['camera'].values())
    names, P3, uv = [], [], []
    for k, (part, d) in RULES.items():
        if k not in L['points_px']: continue
        x = model_point(parts, part, d)
        if x is None: continue
        names.append(k); P3.append(x); uv.append(L['points_px'][k])
    P3 = np.array(P3); uv = np.array(uv, float)
    out = {'model': os.path.basename(glb), 'photo_basis': L['basis'], 'landmarks': len(names), 'cameras': {}}
    for cam, fn in (('silhouette', residuals), ('landmarks', pnp)):
        q, r, z, f = fn(P3, uv, p, W, H)
        m_per_px = z / f
        rows = {n: {'model_px': np.round(q[i], 1).tolist(), 'photo_px': uv[i].tolist(), 'err_px': round(float(np.linalg.norm(r[i])), 1),
                    'err_m': round(float(np.linalg.norm(r[i]) * m_per_px[i]), 3),
                    'vertical_m': round(float(-r[i, 1] * m_per_px[i]), 3)} for i, n in enumerate(names)}   # + = model point sits higher than the photo
        e = np.array([v['err_m'] for v in rows.values()])
        out['cameras'][cam] = {'median_err_m': round(float(np.median(e)), 3), 'max_err_m': round(float(e.max()), 3), 'points': rows}
    return out


if __name__ == '__main__':
    glb, fitp, lmp, outp = sys.argv[1:5]
    R = run(glb, fitp, lmp); json.dump(R, open(outp, 'w'), indent=1)
    for cam, c in R['cameras'].items():
        print(cam, 'median', c['median_err_m'], 'm  max', c['max_err_m'], 'm')
        for n, v in c['points'].items(): print('   %-26s %5.1f px  %6.3f m  vertical %+.3f m' % (n, v['err_px'], v['err_m'], v['vertical_m']))
