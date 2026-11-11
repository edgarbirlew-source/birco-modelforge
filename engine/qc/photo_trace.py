"""Photo trace: 3D points from pixels picked on the owner's two photos, through the G3 solved cameras.
usage: python photo_trace.py TRACE_SPEC.json RECORD.json OUT.json
Each spec entry has a name, the pixels and a method:
  tri   - the passenger-side point is picked in photo A and its mirror (driver side) in photo B; least-squares
          triangulation with x -> -x symmetry. Reports the reprojection residual in each photo (px).
  anchors - named construction points (with their evidence) that only define planes, e.g. an inferred bumper plan.
  plane - one photo only: the camera ray through the pixel meets a plane given by three already-solved points
          (names of earlier entries or G3 record points). The plane carries the depth, so the result is one-view.
Pixels are original-photo pixels. Photo B shows the driver side, so B pixels are of the mirrored point.
Evidence tags in OUT: M = two-view triangulation, M1 = one photo on a plane through measured points.
"""
import sys, json
import numpy as np, cv2
from scipy.optimize import least_squares

spec, recp, outp = sys.argv[1:4]
R = json.load(open(recp)); C = R['cameras']; S = json.load(open(spec))


def K(c): return np.array([[c['f_px'], 0, c['cx']], [0, c['f_px'], c['cy']], [0, 0, 1.]])


def proj(cid, P):
    c = C[cid]; p, _ = cv2.projectPoints(np.asarray(P, float).reshape(-1, 3), np.array(c['r']), np.array(c['t']), K(c), None)
    return p.reshape(-1, 2)


def ray(cid, px):
    c = C[cid]; Rm, _ = cv2.Rodrigues(np.array(c['r'])); t = np.array(c['t'])
    o = -Rm.T @ t; d = Rm.T @ np.linalg.solve(K(c), [px[0], px[1], 1.]); return o, d / np.linalg.norm(d)


pts = {k: np.array(v['xyz_m']) for k, v in R['points'].items()}; out = {}
for k, v in S.get('anchors', {}).items(): pts[k] = np.array(v['xyz_m'], float)   # stated construction points (e.g. an inferred plane)
for e in S['points']:
    if e['method'] == 'tri':
        pa, pb = np.array(e['A'], float), np.array(e['B'], float)
        f = lambda X: np.r_[proj('A', X)[0] - pa, proj('B', [-X[0], X[1], X[2]])[0] - pb]
        r = least_squares(f, e.get('x0', [0.8, 0.6, -0.6])); X = r.x; res = np.abs(f(X)).reshape(2, 2).max(1)
        out[e['name']] = dict(xyz_m=X.round(4).tolist(), evidence='M', residual_px=dict(A=round(float(res[0]), 1), B=round(float(res[1]), 1)),
                              px=dict(A=e['A'], B=e['B']), what=e.get('what', ''))
    else:
        a, b, c = [pts[n] if n in pts else np.array(out[n]['xyz_m']) for n in e['plane']]
        if e['cam'] == 'B': a, b, c = [p * [-1, 1, 1] for p in (a, b, c)]
        n = np.cross(b - a, c - a); n /= np.linalg.norm(n)
        Xs = []
        for px in (e['px'] if isinstance(e['px'][0], list) else [e['px']]):
            o, d = ray(e['cam'], px); s = (n @ a - n @ o) / (n @ d); X = o + s * d
            Xs.append((X * [-1, 1, 1] if e['cam'] == 'B' else X).round(4).tolist())
        out[e['name']] = dict(xyz_m=Xs if len(Xs) > 1 else Xs[0], evidence='M1', cam=e['cam'], plane=e['plane'], px=e['px'], what=e.get('what', ''))
    pts[e['name']] = np.array(out[e['name']]['xyz_m']) if not isinstance(out[e['name']]['xyz_m'][0], list) else np.array(out[e['name']]['xyz_m'][0])
json.dump(dict(record=recp, note=S.get('note', ''), points=out), open(outp, 'w'), indent=1)
for k, v in out.items():
    print(k, v['evidence'], v['xyz_m'] if not isinstance(v['xyz_m'][0], list) else f"{len(v['xyz_m'])} pts", v.get('residual_px', ''))
