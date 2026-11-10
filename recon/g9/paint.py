"""G9 step 4: clean vector livery from photo votes (generic; rule R2: photos give colours and decal positions only).

1. palette  car pixels of the fitted photos (inside the cut-outs) clustered in Lab (k-means, 12). Clusters that differ
            only in lightness (same hue and chroma within 10 Lab units: one paint lit and in shade) are merged; each
            paint's colour is the median of its pixels between the 40th and 85th lightness percentile (lit, not
            glare). Specular glare (L > 92, chroma < 8) is never a paint.
2. votes    every atlas texel's 3-D point is projected into each fitted photo where it is visible (depth test against
            the photo's own z-buffer, surface facing the camera, cos > 0.35) and votes for the palette entry of that
            pixel, weighted by cos and by 1 / distance. Glare pixels abstain.
3. clean    per UV chart: mode filter (radius 3 texels) twice, then islands under 400 texels (~9 in^2) are merged
            into their surroundings. The atlas holds only the palette colours: solid paint, sharp decal edges, no
            photo pixels, no baked shading or occlusion (#67).
"""
import os
import numpy as np, cv2
from scipy import ndimage as ndi
from . import geom as G

GLARE_L, GLARE_C = 92.0, 8.0


def lab(img_bgr):
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB).astype(np.float32) * [100 / 255, 1, 1] - [0, 128, 128]


def palette(views, k=12, per=40000, seed=0):
    rng = np.random.default_rng(seed); px = []
    for v in views:
        L = lab(v['img'])[v['mask']]; px.append(L[rng.choice(len(L), min(per, len(L)), replace=False)])
    X = np.concatenate(px).astype(np.float32)
    chroma = np.hypot(X[:, 1], X[:, 2]); glare = (X[:, 0] > GLARE_L) & (chroma < GLARE_C)
    Y = X[~glare]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.2)
    _, lbl, cen = cv2.kmeans((Y * [0.5, 1, 1]).astype(np.float32), k, None, crit, 4, cv2.KMEANS_PP_CENTERS)
    cen = cen / [0.5, 1, 1]; lbl = lbl[:, 0]
    # merge clusters that are the same paint in light and shade (close in a, b; achromatic ones by lightness band)
    groups = list(range(k))
    def find(i):
        while groups[i] != i: i = groups[i]
        return i
    for i in range(k):
        for j in range(i + 1, k):
            ci, cj = np.hypot(*cen[i, 1:]), np.hypot(*cen[j, 1:])
            same = np.hypot(*(cen[i, 1:] - cen[j, 1:])) < 10 and min(ci, cj) > 12        # chromatic: hue + chroma
            same |= max(ci, cj) < 8 and abs(cen[i, 0] - cen[j, 0]) < 18 and min(cen[i, 0], cen[j, 0]) > 55   # whites / greys
            same |= max(ci, cj) < 8 and max(cen[i, 0], cen[j, 0]) < 30                     # blacks
            if same: groups[find(j)] = find(i)
    roots = sorted(set(find(i) for i in range(k)))
    pal = []; members = []
    for r in roots:
        idx = [i for i in range(k) if find(i) == r]; P = Y[np.isin(lbl, idx)]
        lo, hi = np.percentile(P[:, 0], [40, 85]); Q = P[(P[:, 0] >= lo) & (P[:, 0] <= hi)]
        pal.append(np.median(Q if len(Q) > 50 else P, 0)); members.append(dict(clusters=idx, share=round(float(len(P) / len(Y)), 4)))
    return np.array(pal), members, cen, np.array([roots.index(find(i)) for i in range(k)])


def classify(L, cen, cmap):
    """per pixel -> palette index (via the k-means centres), -1 for glare."""
    d = ((L[..., None, :] * [0.5, 1, 1] - (cen * [0.5, 1, 1])[None]) ** 2).sum(-1)
    lab_i = cmap[np.argmin(d, -1)]
    chroma = np.hypot(L[..., 1], L[..., 2]); lab_i[(L[..., 0] > GLARE_L) & (chroma < GLARE_C)] = -1
    return lab_i


def lab_to_rgb(p):
    q = (np.array(p) + [0, 128, 128]) / [100 / 255, 1, 1]
    return cv2.cvtColor(np.clip(q, 0, 255).astype(np.uint8)[None, None], cv2.COLOR_LAB2RGB)[0, 0]


def texel_points(V, F, uv, res):
    """3-D point, face and barycentric for every covered texel of a res x res atlas."""
    fid = np.full((res, res), -1, np.int32)
    P = uv[F] * res
    for i, t in enumerate(P):
        cv2.fillConvexPoly(fid, np.round(t * 16).astype(np.int32), int(i), lineType=cv2.LINE_8, shift=4)
    ys, xs = np.nonzero(fid >= 0); f = fid[ys, xs]
    q = np.stack([xs + 0.5, ys + 0.5], 1); t = P[f]
    v0, v1, v2 = t[:, 0], t[:, 1], t[:, 2]
    den = (v1[:, 1] - v2[:, 1]) * (v0[:, 0] - v2[:, 0]) + (v2[:, 0] - v1[:, 0]) * (v0[:, 1] - v2[:, 1])
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    w0 = ((v1[:, 1] - v2[:, 1]) * (q[:, 0] - v2[:, 0]) + (v2[:, 0] - v1[:, 0]) * (q[:, 1] - v2[:, 1])) / den
    w1 = ((v2[:, 1] - v0[:, 1]) * (q[:, 0] - v2[:, 0]) + (v0[:, 0] - v2[:, 0]) * (q[:, 1] - v2[:, 1])) / den
    w = np.clip(np.stack([w0, w1, 1 - w0 - w1], 1), 0, 1); w /= w.sum(1, keepdims=True)
    X = (V[F[f]] * w[:, :, None]).sum(1)
    return ys, xs, f, X, fid


def depth_buffer(cam, V, F, size):
    uv, z = G.project(cam, V, size)
    ids = G.raster_mesh(uv, z, F, size, ids=True)
    return ids, z


OCCLUDERS = None    # (V, F) of solids that hide paint but carry none (e.g. the spec tyres, G9_VOTE_TYRES in build)


def _view_samples(v, V, F, Nf, X, f, cen, cmap):
    """texels this view sees face-on: (idx, pixel xy (float), weight), and the view's palette class image"""
    cam = v['cam']; size = v['size']
    if OCCLUDERS is not None:
        # a texel behind a tyre must not take the tyre's black (step 14, issue #76: dark smears round the arches)
        Vo, Fo = OCCLUDERS
        ids, zv = depth_buffer(cam, np.vstack([V, Vo]), np.vstack([F, Fo + len(V)]), size)
        ids = np.where(ids >= len(F), -1, ids); zv = zv[:len(V)]
    else:
        ids, zv = depth_buffer(cam, V, F, size)
    p, z = G.project(cam, X, size)
    q = np.round(p).astype(int); ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < size[0]) & (q[:, 1] < size[1])
    C = G.cam_centre(cam); vd = C - X; dist = np.linalg.norm(vd, axis=1); cosv = (Nf[f] * vd).sum(1) / dist
    ok &= cosv > 0.35
    idx = np.nonzero(ok)[0]
    seen = ids[q[idx, 1], q[idx, 0]]
    # visible if the z-buffer shows a face at about the texel's depth
    zf = zv[F[np.maximum(seen, 0)]].mean(1)
    vis = (seen >= 0) & (np.abs(zf - z[idx]) < 2.0)
    idx = idx[vis]
    # face-on views resolve paint best; a higher power trusts them over oblique views (whose small camera errors
    # smear decal edges)
    wgt = cosv[idx] ** float(os.environ.get('G9_VOTE_COSPOW', 1)) * (100.0 / dist[idx])
    return idx, q[idx], wgt


def _classes(v, cen, cmap):
    if '_cls' not in v: v['_cls'] = classify(lab(v['img']), cen, cmap).astype(np.int16)
    return v['_cls']


def _align(v, idx, q, L0, cen, cmap, tiles=(6, 4), frac=0.012, step=3):
    """local 2-D shifts that line this view's paint up with the consensus labels L0 (texels idx at pixels q).
    A small body depth error shifts decals differently in each view; summing misaligned views erases a roundel.
    The projected car is split into tiles; each tile takes the shift (within +-frac of the image width) whose pixel
    classes agree best with L0, counting every colour equally (so a roundel or stripe counts as much as the body
    colour). Returns per-texel shifted pixels."""
    cls = _classes(v, cen, cmap); h, w = cls.shape; R = max(3, int(frac * w))
    x0, y0 = q.min(0); x1, y1 = q.max(0) + 1
    tx = np.minimum(((q[:, 0] - x0) * tiles[0]) // max(1, x1 - x0), tiles[0] - 1)
    ty = np.minimum(((q[:, 1] - y0) * tiles[1]) // max(1, y1 - y0), tiles[1] - 1)
    tile = tx * tiles[1] + ty; out = q.copy(); offs = [(dx, dy) for dx in range(-R, R + 1, step) for dy in range(-R, R + 1, step)]
    lab0 = L0[idx]
    for t in np.unique(tile):
        m = np.nonzero(tile == t)[0]
        if len(m) < 200: continue
        lt = lab0[m]; cnt = np.bincount(lt, minlength=L0.max() + 1).astype(float)
        if (cnt > 0.05 * len(m)).sum() < 2: continue          # one colour only: nothing to line up
        wt = 1.0 / np.maximum(cnt[lt], 1)
        best, bd = -1, (0, 0)
        for dx, dy in offs:
            qx = np.clip(q[m, 0] + dx, 0, w - 1); qy = np.clip(q[m, 1] + dy, 0, h - 1)
            sc = (wt * (cls[qy, qx] == lt)).sum()
            if sc > best: best, bd = sc, (dx, dy)
        sc0 = (wt * (cls[q[m, 1], q[m, 0]] == lt)).sum()
        if best > 1.05 * sc0:
            out[m, 0] = np.clip(q[m, 0] + bd[0], 0, w - 1); out[m, 1] = np.clip(q[m, 1] + bd[1], 0, h - 1)
    return out


def vote(views, V, F, Nf, uv, res, cen, cmap, npal):
    ys, xs, f, X, fid = texel_points(V, F, uv, res)
    samples = [(v,) + _view_samples(v, V, F, Nf, X, f, cen, cmap) for v in views]
    rounds = 1 + int(os.environ.get('G9_VOTE_ALIGN', 0))
    for r in range(rounds):
        votes = np.zeros((len(X), npal), np.float32)
        if r > 0: L0 = votes_prev.argmax(1)
        for v, idx, q, wgt in samples:
            if r > 0: q = _align(v, idx, q, L0, cen, cmap)
            lab_pix = _classes(v, cen, cmap)[q[:, 1], q[:, 0]].astype(int)
            w_ = wgt
            gw = float(os.environ.get('G9_GLARE_W', 0))
            if gw > 0:
                # bright white paint in full sun looks like glare. A glare pixel votes for the palette's white at a
                # reduced weight: real white paint is white in every view, a highlight only in one
                Cc = np.hypot(cen[:, 1], cen[:, 2]); wi = cmap[np.argmax(np.where(Cc < 12, cen[:, 0], -1))]
                g = lab_pix < 0; lab_pix = np.where(g, wi, lab_pix); w_ = np.where(g, gw * w_, w_)
            good = lab_pix >= 0
            np.add.at(votes, (idx[good], lab_pix[good]), w_[good])
        votes_prev = votes
    for v in views: v.pop('_cls', None)
    return ys, xs, f, votes, fid


def clean(label, fid, F_chart, rad=3, min_island=400, npal=8):
    """mode filter within charts, then small islands merged into the surrounding majority."""
    chart = np.where(fid >= 0, F_chart[np.maximum(fid, 0)], -1)
    lab_ = label.copy()
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rad + 1, 2 * rad + 1)).astype(np.float32)
    for _ in range(2):
        best = None; bestv = None
        for c in range(npal):
            s = cv2.filter2D(((lab_ == c) & (chart >= 0)).astype(np.float32), -1, k, borderType=cv2.BORDER_CONSTANT)
            if best is None: best, bestv = np.zeros_like(lab_), s
            else: m = s > bestv; best[m] = c; bestv = np.maximum(bestv, s)
        lab_ = np.where(lab_ >= 0, best, lab_)
    for c in range(npal):
        n, cc, st, _ = cv2.connectedComponentsWithStats((lab_ == c).astype(np.uint8), 8)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] >= min_island: continue
            m = cc == i; ring = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~m & (lab_ >= 0)
            if ring.any():
                vals = lab_[ring]; lab_[m] = np.bincount(vals[vals >= 0], minlength=npal).argmax()
    return lab_


def blur_votes(ys, xs, chart, votes, res, sigma):
    """Gaussian-smooth each palette channel of the per-texel votes, one chart at a time (no bleed across seams)."""
    out = votes.copy(); k = int(3 * sigma) * 2 + 1
    for c in np.unique(chart):
        sel = chart == c
        y, x = ys[sel], xs[sel]; y0, x0 = y.min(), x.min(); h, w = y.max() - y0 + 1, x.max() - x0 + 1
        m = np.zeros((h, w), np.float32); m[y - y0, x - x0] = 1
        mb = cv2.GaussianBlur(m, (k, k), sigma, borderType=cv2.BORDER_CONSTANT)
        for j in range(votes.shape[1]):
            g = np.zeros((h, w), np.float32); g[y - y0, x - x0] = votes[sel, j]
            gb = cv2.GaussianBlur(g, (k, k), sigma, borderType=cv2.BORDER_CONSTANT)
            out[sel, j] = gb[y - y0, x - x0] / np.maximum(mb[y - y0, x - x0], 1e-6)
    return out
