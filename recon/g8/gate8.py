"""G8 gates for issues #66, #68 and #70. Each gate writes one JSON file with a top-level "pass" that
tools/publish_check.py reads (rule R4: a failing gate means not published).

  reference_match.json (#66)  spec-scaled outline overlap with Kathy's reference sheet, side / front / rear / top,
                              each >= 0.95 (recon.g8.sheet8), with overlay images
  smoothness.json (#70)       third-difference roughness of the body skin along both surface directions, p95, must not
                              exceed the current best (G6) by more than 10 % (R3); zebra (isophote) renders of the hood,
                              roof and deck for the visual check
  dimensions.json (#68)       body-only size (skin, no mirrors / wheels) and overall size (whole GLB) reported
                              separately; body L, W, H and WB within 1 % of spec, tracks within 0.5 in

Everything here works from the fitted shape and the built GLB, nothing GT40-specific beyond the spec numbers (R7).

usage: python -m recon.g8.gate8 FIT_JSON GLB SHEET_DIR OUT_DIR
"""
import sys, os, json
import numpy as np

SPEC = dict(length=164.5, width=70.0, height=40.5, wheelbase=95.0, track_f=57.5, track_r=58.5)
REF_MIN = 0.95
SMOOTH_TOL = 1.10


def body_from_fit(fit):
    from ..g7 import run7 as R7
    b, _, _ = R7.g7_body(fit); return b


def dimensions(fit, b, glb_V=None):
    from .shape8 import dims
    sh = fit['shape']; d = dims(b, sh)
    body = {'length': d['length'], 'width': d['width'], 'height': d['height'], 'wheelbase': sh['wb'],
            'track_f': sh['tr_f'], 'track_r': sh['tr_r']}
    gates = []
    for k in ('length', 'width', 'height', 'wheelbase'):
        err = (body[k] - SPEC[k]) / SPEC[k]
        gates.append({'gate': f'body {k} within 1 %', 'value_in': round(body[k], 2), 'spec_in': SPEC[k],
                      'error_pct': round(100 * err, 2), 'pass': abs(err) <= 0.01})
    for k in ('track_f', 'track_r'):
        gates.append({'gate': f'{k} within 0.5 in', 'value_in': round(body[k], 2), 'spec_in': SPEC[k],
                      'error_in': round(body[k] - SPEC[k], 2), 'pass': abs(body[k] - SPEC[k]) <= 0.5})
    res = {'issue': 68, 'body_only_in': {k: round(v, 2) for k, v in body.items()}, 'gates': gates}
    if glb_V is not None:        # glb_V: {'body': body parts only, 'all': whole model}, model frame, metres
        for key, V in (('body_mesh_in', glb_V['body']), ('overall_in', glb_V['all'])):
            ext = (V.max(0) - V.min(0)) / 0.0254
            res[key] = {'length': round(float(ext[0]), 2), 'width': round(float(ext[1]), 2), 'height_above_ground': round(float(V[:, 2].max() / 0.0254), 2)}
        bm = res['body_mesh_in']      # the built mesh is what ships: its body must be on spec too
        for k, kk in (('length', 'length'), ('width', 'width'), ('height', 'height_above_ground')):
            err = (bm[kk] - SPEC[k]) / SPEC[k]
            gates.append({'gate': f'built body mesh {k} within 1 %', 'value_in': bm[kk], 'spec_in': SPEC[k],
                          'error_pct': round(100 * err, 2), 'pass': abs(err) <= 0.01})
    res['pass'] = all(g['pass'] for g in gates)
    return res


def _skin(b, ns, nu):
    from ..gt40_body import build
    ST, _ = build.grid(b, ns, nu); P = b.eval(ST[:, 0], ST[:, 1]).reshape(ns + 1, nu, 3)
    Ps = np.gradient(P, axis=0); Pu = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) / 2
    N = np.cross(Ps, Pu); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
    if N[..., 2].mean() < 0: N = -N
    return P.reshape(-1, 3), N.reshape(-1, 3)


def zebra(b, out, ns=1100, nu=1300, grid=0.2, period=0.08, tag=''):
    """Top-down isophote zebra: stripe = sign(sin(2 pi * n_x / period)), n_x the fore-aft normal component, the
    reflection of a row of strip lights across the car. Z-buffered on a `grid`-inch raster; a lump or a fold breaks
    the stripes, a fair surface keeps them continuous."""
    import cv2
    P, N = _skin(b, ns, nu)
    up = N[:, 2] > 0.15; P, N = P[up], N[up]
    x0, y0 = P[:, 0].min() - 2, P[:, 1].min() - 2
    W = int((P[:, 0].max() + 2 - x0) / grid) + 1; H = int((P[:, 1].max() + 2 - y0) / grid) + 1
    ix = ((P[:, 0] - x0) / grid).astype(int); iy = ((P[:, 1] - y0) / grid).astype(int)
    o = np.argsort(P[:, 2]); zb = np.full((H, W), -1e9); val = np.zeros((H, W), np.float32); has = np.zeros((H, W), bool)
    s = (np.sin(2 * np.pi * (N[:, 0] + 0.35 * N[:, 1]) / period) > 0).astype(np.float32)
    shade = 0.55 + 0.45 * N[:, 2]
    zb[iy[o], ix[o]] = P[o, 2]; val[iy[o], ix[o]] = (0.15 + 0.85 * s[o]) * shade[o]; has[iy[o], ix[o]] = True
    val = cv2.morphologyEx(val, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    img = np.where(has | (val > 0), val, 0.92)
    img = (255 * np.clip(img, 0, 1)).astype(np.uint8)     # rows y, cols x
    img = img.T[::-1, ::-1]                                                    # nose up, left side on the left
    img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    big = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    cv2.putText(big, f'zebra {tag}, top view (nose up)', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 200), 2)
    cv2.imwrite(os.path.join(out, f'zebra{tag}_top.png'), big)
    # crops: hood, roof, deck (fractions of the length from the nose)
    Hh = big.shape[0]; crops = {'hood': (0.0, 0.30), 'roof': (0.38, 0.62), 'deck': (0.65, 1.0)}
    for k, (a, c) in crops.items():
        cv2.imwrite(os.path.join(out, f'zebra{tag}_{k}.png'), big[int(a * Hh):int(c * Hh)])
    return [f'zebra{tag}_top.png'] + [f'zebra{tag}_{k}.png' for k in crops]


def zebra_side(b, out, ns=1100, nu=1300, grid=0.2, period=0.08, tag=''):
    """Side isophote zebra (left side, nose to the left): stripes from the vertical normal component; shows the
    flanks, sills and haunches, which the top view cannot."""
    import cv2
    P, N = _skin(b, ns, nu)
    sd = N[:, 1] > 0.15; P, N = P[sd], N[sd]
    x0, z0 = P[:, 0].min() - 2, P[:, 2].min() - 2
    W = int((P[:, 0].max() + 2 - x0) / grid) + 1; H = int((P[:, 2].max() + 2 - z0) / grid) + 1
    ix = ((P[:, 0] - x0) / grid).astype(int); iz = ((P[:, 2] - z0) / grid).astype(int)
    o = np.argsort(P[:, 1]); val = np.full((H, W), 0.92, np.float32)
    st = (np.sin(2 * np.pi * (N[:, 2] + 0.35 * N[:, 0]) / period) > 0).astype(np.float32)
    val[iz[o], ix[o]] = (0.15 + 0.85 * st[o]) * (0.55 + 0.45 * N[o, 1])
    img = (255 * np.clip(val, 0, 1)).astype(np.uint8)[::-1, ::-1]               # z up, nose left
    big = cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGR)
    cv2.putText(big, f'zebra {tag}, left side (nose left)', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 200), 2)
    cv2.imwrite(os.path.join(out, f'zebra{tag}_side.png'), big); return f'zebra{tag}_side.png'


def smoothness(b, out):
    from .shape8 import roughness, g6_body
    r = roughness(b); r6 = roughness(g6_body())
    gates = [{'gate': f'roughness {d} p95 <= G6 x {SMOOTH_TOL}', 'value_in': r[k], 'g6_in': r6[k],
              'limit_in': round(r6[k] * SMOOTH_TOL, 4), 'pass': r[k] <= r6[k] * SMOOTH_TOL}
             for d, k in (('along length', 's_p95_in'), ('round section', 'u_p95_in'))]
    imgs = zebra(b, out) + [zebra_side(b, out)]; b6 = g6_body(); zebra(b6, out, tag='_g6'); zebra_side(b6, out, tag='_g6')
    return {'issue': 70, 'roughness': r, 'roughness_g6': r6, 'gates': gates, 'zebra': imgs,
            'pass': all(g['pass'] for g in gates)}


def reference(V, F, sheet_dir, out):
    from .sheet8 import reference_match
    r = reference_match(V, F, sheet_dir, os.path.join(out, 'reference_match.jpg'))
    gates = [{'gate': f'{v} outline overlap >= {REF_MIN}', 'iou': r[v]['overlap'], 'pass': r[v]['overlap'] >= REF_MIN}
             for v in ('side', 'front', 'rear', 'top')]
    return {'issue': 66, 'sheet': 'Kathy reference sheet, spec-scaled (L 164.5, W 70.0, H 40.5)', 'gates': gates,
            'line_checks': 'pending: needs the high-resolution clean orthographic sheet (issue #66, needs-kathy)',
            'pass': all(g['pass'] for g in gates)}


def load_glb(path):
    import trimesh
    s = trimesh.load(path, force='scene'); m = s.to_geometry()
    fr = lambda V: np.asarray(V)[:, [0, 2, 1]] * [1, -1, 1]       # glTF y-up -> model frame z-up
    body = [trimesh.transform_points(s.geometry[g].vertices, s.graph[n][0]) for n in s.graph.nodes_geometry
            for g in [s.graph[n][1]] if g.startswith('body_')]
    return fr(m.vertices), np.asarray(m.faces), fr(np.vstack(body))


def main():
    fit_p, glb, sheet_dir, out = sys.argv[1:5]; os.makedirs(out, exist_ok=True)
    fit = json.load(open(fit_p)); b = body_from_fit(fit)
    V, F, Vb = load_glb(glb)
    res = {'dimensions.json': dimensions(fit, b, {'body': Vb, 'all': V}), 'smoothness.json': smoothness(b, out),
           'reference_match.json': reference(V / 0.0254, F, sheet_dir, out)}
    for n, r in res.items():
        json.dump(r, open(os.path.join(out, n), 'w'), indent=1)
        print(n, 'PASS' if r['pass'] else 'FAIL', [(g['gate'], g.get('value_in', g.get('iou'))) for g in r['gates'] if not g['pass']])


if __name__ == '__main__':
    main()
