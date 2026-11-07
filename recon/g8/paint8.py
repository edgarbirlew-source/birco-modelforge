"""Clean-paint gate (issue #67, rule R2): the base-colour atlas must be solid colours plus sharp vector decals.

Measured on the base-colour atlas (no AO / normal), against the G3 atlas (the clean-paint reference):
  palette_coverage   share of painted texels within 14 RGB levels of one of the palette colours (k-means, 10 colours);
                     photo texels or baked shade fall outside it. Must be >= G3's minus 0.5 %
  panel_std          per-colour standard deviation of the texels assigned to it (RGB levels); shade patterns or glare
                     raise it. Must be <= G3's + 10 %
  specks_per_mpx     colour islands under 24 texels per million painted texels (ragged photo-vote edges leave them).
                     Must be <= G3's x 1.5 (and <= 5 when G3 has none)
  edge_ratio         decal boundary length / sqrt(decal area); a streaky, wobbly edge is longer. Must be <= G3's x 1.15
The thresholds come from the reference atlas, so the gate holds for any car built on the vector livery path (R7).

Shade patterns baked into the paint's occlusion map (F1: the lumpy G7 skin baked blotches into it) are measured on
the GLB's body_paint material against the current best (G6): ao_blotch = p95 of |AO - AO blurred 12 px| over the
painted UV area, must be <= G6's x 1.15.

usage: python -m recon.g8.paint8 ATLAS_BASE G3_ATLAS OUT_JSON [GLB REF_GLB]
"""
import sys, json
import numpy as np, cv2

K = 10; NEAR = 14.0


def merge(C, X):
    """k-means splits one flat colour into near-duplicate centres; merge centres closer than NEAR (weighted)."""
    w = np.bincount(np.linalg.norm(X[:, None] - C[None], axis=-1).argmin(1), minlength=len(C)).astype(float)
    C = [c for c in C]; w = list(w)
    while True:
        best = None
        for i in range(len(C)):
            for j in range(i + 1, len(C)):
                dd = np.linalg.norm(C[i] - C[j])
                if dd < NEAR and (best is None or dd < best[0]): best = (dd, i, j)
        if best is None: break
        _, i, j = best; wi, wj = w[i], w[j]
        C[i] = (C[i] * wi + C[j] * wj) / max(1.0, wi + wj); w[i] = wi + wj; del C[j]; del w[j]
    return np.array(C, np.float32)


def stats(path, max_px=2048):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 4: alpha = im[..., 3] > 0; im = im[..., :3]
    else: alpha = np.ones(im.shape[:2], bool)
    s = max_px / max(im.shape[:2])
    if s < 1:
        im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
        alpha = cv2.resize(alpha.astype(np.uint8), None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST) > 0
    painted = alpha & (im.sum(-1) > 0)          # empty atlas space is black / transparent
    X = im[painted].astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    sub = X[np.random.default_rng(0).choice(len(X), min(len(X), 200000), replace=False)]
    _, _, C = cv2.kmeans(sub, K, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    C = merge(C, sub)
    d = np.linalg.norm(X[:, None, :] - C[None], axis=-1); lab = d.argmin(1); dmin = d.min(1)
    cov = float((dmin <= NEAR).mean())
    big = [k for k in range(len(C)) if (lab == k).mean() > 0.01]
    std = float(np.mean([X[(lab == k) & (dmin <= 3 * NEAR)].std(0).mean() for k in big]))
    L = np.full(im.shape[:2], -1, np.int32); L[painted] = lab
    specks = 0; edge = 0.0; area = 0
    dom = np.bincount(lab).argmax()
    for k in big:
        m = (L == k).astype(np.uint8)
        n, cc, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        specks += int((st[1:, cv2.CC_STAT_AREA] < 24).sum())
        if k != dom:
            cs, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            edge += sum(cv2.arcLength(c, True) for c in cs if cv2.contourArea(c) >= 24); area += int(m.sum())
    mpx = painted.sum() / 1e6
    return {'palette_coverage': round(cov, 4), 'panel_std': round(std, 2), 'specks_per_mpx': round(specks / mpx, 1),
            'edge_ratio': round(edge / max(1.0, np.sqrt(area)), 2), 'painted_mpx': round(float(mpx), 2),
            'palette_bgr': np.round(C[big]).astype(int).tolist()}


def gate(atlas, ref):
    a, r = stats(atlas), stats(ref)
    gates = [
        {'gate': 'palette coverage (no photo texels)', 'value': a['palette_coverage'], 'limit': round(r['palette_coverage'] - 0.005, 4),
         'pass': bool(a['palette_coverage'] >= r['palette_coverage'] - 0.005)},
        {'gate': 'per-colour variance (no shade / glare)', 'value': a['panel_std'], 'limit': round(r['panel_std'] * 1.1, 2),
         'pass': bool(a['panel_std'] <= r['panel_std'] * 1.1)},
        {'gate': 'specks (ragged photo-vote edges)', 'value': a['specks_per_mpx'], 'limit': max(5.0, round(r['specks_per_mpx'] * 1.5, 1)),
         'pass': bool(a['specks_per_mpx'] <= max(5.0, r['specks_per_mpx'] * 1.5))},
        {'gate': 'decal edge length (sharp, straight edges)', 'value': a['edge_ratio'], 'limit': round(r['edge_ratio'] * 1.15, 2),
         'pass': bool(a['edge_ratio'] <= r['edge_ratio'] * 1.15)}]
    return {'issue': 67, 'atlas': atlas, 'reference': ref, 'candidate': a, 'g3': r, 'gates': gates, 'pass': bool(all(g['pass'] for g in gates))}


def ao_blotch(glb, size=2048):
    import trimesh
    sc = trimesh.load(glb, force='scene'); g = sc.geometry['body_paint']; m = g.visual.material
    ao = np.asarray(m.occlusionTexture.convert('RGB'))[..., 0].astype(np.float32)
    ao = cv2.resize(ao, (size, size), interpolation=cv2.INTER_AREA)
    uv = np.asarray(g.visual.uv) % 1.0; T = uv[g.faces]
    mask = np.zeros((size, size), np.uint8)
    pts = np.round(np.c_[T[..., 0].ravel() * size, (1 - T[..., 1].ravel()) * size]).astype(np.int32).reshape(-1, 3, 2)
    for t in pts: cv2.fillConvexPoly(mask, t, 1)        # one by one: fillPoly on a list drops shared-edge regions
    mask = cv2.erode(mask, np.ones((9, 9), np.uint8)) > 0
    hp = np.abs(ao - cv2.GaussianBlur(ao, (0, 0), 12))
    return round(float(np.percentile(hp[mask], 95)), 2)


if __name__ == '__main__':
    res = gate(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 5:
        a, r = ao_blotch(sys.argv[4]), ao_blotch(sys.argv[5])
        res['gates'].append({'gate': 'no baked shade blotches (occlusion map)', 'value': a, 'g6': r, 'limit': round(r * 1.15, 2),
                             'pass': bool(a <= r * 1.15)})
        res['pass'] = bool(all(g['pass'] for g in res['gates']))
    json.dump(res, open(sys.argv[3], 'w'), indent=1)
    print('PASS' if res['pass'] else 'FAIL', [(g['gate'], g['value'], g['limit']) for g in res['gates']])
