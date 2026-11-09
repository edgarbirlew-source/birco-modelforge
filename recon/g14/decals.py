"""G14 decals (roundels, numbers, logos) painted from the ONE photo that sees each decal best.

The summed paint votes blur a decal: a small error in the body's depth shifts it a little differently in every photo,
and a roundel with a number inside is lost in the average. A decal is found in each fitted photo as a compact light
blob in the photo's palette classes (the palette's white, holes filled, so the number inside belongs to it). Every
texel that falls inside a decal in some photo takes its colour from the photo that sees it most face-on among those,
and only two colours are allowed inside a decal: the palette's white and its darkest entry (the number). The colours
are palette entries, never photo pixels (rule 3); the photo only says which of the two goes where.
"""
import os
import numpy as np, cv2
from ..g9 import paint as PT

MIN_FRAC = 0.004      # decal area, as a share of the car's area in the photo
OPEN = 0.08          # opening disc, as a share of sqrt(car area)
CLOSE = 0.08         # closing disc across the number strokes
MAX_CHROM = 0.1      # share of coloured pixels allowed inside a decal
MIN_DARK = 0.3       # share of dark neutral pixels (the number)
SOLID = 0.88          # filled area / convex hull area


def decal_masks(L, body):
    # decal white straight from Lab (the palette's white class also takes in sunlit light paint)
    w = (L[..., 0] > 72) & (np.hypot(L[..., 1], L[..., 2]) < 14) & body
    w = cv2.morphologyEx(w.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    # the number splits the white disc into pieces: close across its strokes (about 6 % of the car's size)
    k = int(CLOSE * np.sqrt(body.sum())) | 1
    w = cv2.morphologyEx(w, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) & body.astype(np.uint8)
    cs, _ = cv2.findContours(w, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); w = np.zeros_like(w)
    cv2.drawContours(w, cs, -1, 1, -1)                     # holes filled: the number inside belongs to the decal
    # a roundel is a thick disc: open with a disc of about half its size to cut off the thin white stripes it touches
    k2 = int(OPEN * np.sqrt(body.sum())) | 1
    w = cv2.morphologyEx(w, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k2, k2)))
    cs, _ = cv2.findContours(w, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); out = np.zeros(w.shape, bool); A = body.sum(); C = np.hypot(L[..., 1], L[..., 2])
    for c in cs:
        a = cv2.contourArea(c)
        if a < MIN_FRAC * A: continue
        if a / max(1.0, cv2.contourArea(cv2.convexHull(c))) < SOLID: continue
        m = np.zeros_like(w); cv2.drawContours(m, [c], -1, 1, -1); m = m.astype(bool)
        # a roundel is white and black only (no wheel spokes, no coloured plate text), with the number a good share of it
        if (C[m] > 25).mean() > MAX_CHROM or ((L[..., 0] < 35) & (C < 20))[m].mean() < MIN_DARK: continue
        out |= m
    return out


def override(views, V, F, X, f, tl, pal, cen, cmap):
    pal = np.asarray(pal); C = np.hypot(pal[:, 1], pal[:, 2])
    wi = int(np.argmax(np.where(C < 12, pal[:, 0], -1))); dk = int(pal[:, 0].argmin())
    Nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Nf /= np.maximum(np.linalg.norm(Nf, axis=1, keepdims=True), 1e-12)
    best = np.zeros(len(X)); lab = np.full(len(X), -1)
    for v in views:
        Lab = PT.lab(v['img']); cls = PT.classify(Lab, cen, cmap)
        D = decal_masks(Lab, v['mask'])
        if not D.any(): continue
        idx, q, wgt = PT._view_samples(v, V, F, Nf, X, f, cen, cmap)
        inside = D[q[:, 1], q[:, 0]]; idx, q, wgt = idx[inside], q[inside], wgt[inside]
        better = wgt > best[idx]; idx, q, wgt = idx[better], q[better], wgt[better]
        c = cls[q[:, 1], q[:, 0]]
        # inside a decal: the darkest entry where the photo is dark (the number), the white elsewhere
        dark = (c >= 0) & (pal[np.maximum(c, 0), 0] < 40)
        best[idx] = wgt; lab[idx] = np.where(dark, dk, wi)
        print('decals', v['name'], 'texels', int(len(idx)), flush=True)
    out = tl.copy(); m = lab >= 0; out[m] = lab[m]
    print('decal texels', int(m.sum()), flush=True)
    return out


def _components(D):
    n, cc = cv2.connectedComponents(D.astype(np.uint8))
    return [cc == i for i in range(1, n)]


def vector(views, V, F, X, f, tl, pal, cen, cmap, glyph_l=40):
    """clean roundels: each decal becomes ONE flat disc on the body, painted white, with its number taken from the
    single photo that sees that decal best (never a mix of photos, which is what smeared it). The disc is placed where
    the photos agree on it in 3D; the number is read from the best photo through the disc's own outline in that
    photo, so a small camera error moves disc and number together instead of tearing them apart."""
    from ..g9 import geom as G
    pal = np.asarray(pal); C = np.hypot(pal[:, 1], pal[:, 2])
    wi = int(np.argmax(np.where(C < 12, pal[:, 0], -1))); dk = int(pal[:, 0].argmin())
    Nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Nf /= np.maximum(np.linalg.norm(Nf, axis=1, keepdims=True), 1e-12)
    span = np.ptp(V, 0).max(); cands = []
    for v in views:
        Lab = PT.lab(v['img']); D = decal_masks(Lab, v['mask'])
        if not D.any(): continue
        idx, q, wgt = PT._view_samples(v, V, F, Nf, X, f, cen, cmap)
        cv_ = G.cam_centre(v['cam'])
        for m in _components(D):
            ins = m[q[:, 1], q[:, 0]]
            if ins.sum() < 50: continue
            P = X[idx[ins]]; c = np.median(P, 0)
            near = idx[ins][np.linalg.norm(P - c, axis=1) < 0.03 * span]
            n = Nf[f[near]].mean(0) if len(near) else Nf[f[idx[ins]]].mean(0); n /= np.linalg.norm(n)
            cos = float(np.dot(n, (cv_ - c) / np.linalg.norm(cv_ - c)))
            cands.append(dict(view=v, Lab=Lab, m=m, c=c, n=n, score=m.sum() * cos ** 2, cos=cos))
    # one decal = the candidates (from all photos) whose 3D centres agree
    groups = []
    for k in sorted(cands, key=lambda k: -k['score']):
        g = next((g for g in groups if np.linalg.norm(g[0]['c'] - k['c']) < 0.08 * span and np.dot(g[0]['n'], k['n']) > 0.7), None)
        (g.append(k) if g is not None else groups.append([k]))
    out = tl.copy(); report = []; painted = []
    for g in groups:
        b = g[0]; v = b['view']
        if len(g) < 2 or b['cos'] < 0.5: continue          # seen once, or only from the side: not trusted
        c = np.median([k['c'] for k in g], 0); n = b['n']
        up = np.array([0, 0, 1.0]) if abs(n[2]) < 0.7 else np.array([-1.0, 0, 0])   # side: upright; bonnet: reads from the front
        bb = up - np.dot(up, n) * n; bb /= np.linalg.norm(bb); t = np.cross(bb, n)
        # the photo's view of the disc plane at the best view's own centre: unit steps along t and b in pixels
        cb = b['c']; d = 0.01 * span
        p0, p1, p2 = G.project(v['cam'], np.array([cb, cb + d * t, cb + d * bb]), v['size'])[0]
        J = np.c_[(p1 - p0) / d, (p2 - p0) / d]
        ys, xs = np.nonzero(b['m']); ec = np.array([xs.mean(), ys.mean()])
        R = np.sqrt(b['m'].sum() / (np.pi * abs(np.linalg.det(J))))
        # the number: dark pixels of the best photo, smoothed so its edges are clean curves
        dark = cv2.GaussianBlur(((b['Lab'][..., 0] < glyph_l)).astype(np.float32), (0, 0), 2.0) > 0.5
        rel = X - c; u = rel @ t; w = rel @ bb; h = rel @ n
        disc = u ** 2 + w ** 2 < R ** 2; hh = np.abs(h) < 0.5 * R; nn = (Nf[f] @ n) > 0.5
        print('disc texels', int(disc.sum()), 'near plane', int((disc & hh).sum()), 'facing', int((disc & hh & nn).sum()),
              'h pct', np.percentile(h[disc], [5, 50, 95]).round(2), flush=True)
        sel = disc & hh & nn
        pp = ec + np.c_[u[sel], w[sel]] @ J.T; qi = np.clip(np.round(pp).astype(int), 0, [v['size'][0] - 1, v['size'][1] - 1])
        lab_ = np.where(dark[qi[:, 1], qi[:, 0]] & b['m'][qi[:, 1], qi[:, 0]], dk, wi)
        out[np.nonzero(sel)[0]] = lab_; painted.append(np.nonzero(sel)[0])
        report.append(dict(view=v['name'], photos=len(g), centre=np.round(c, 2).tolist(), radius=round(float(R), 2), texels=int(sel.sum())))
        print('roundel', report[-1], flush=True)
    return out, report, (np.concatenate(painted) if painted else np.zeros(0, int))
