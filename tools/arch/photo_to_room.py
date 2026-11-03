"""Single-view metrology: rectangular room box + door/window rectangles from interior photo(s). No neural nets.

Usage:  python3 tools/arch/photo_to_room.py IMAGE:CORNER [IMAGE:CORNER ...] [--out result.json] [--debug DIR]
  CORNER is the room corner the photo was taken from (SW, SE, NE or NW), looking across the room at the opposite
  corner, so the two far walls are in frame end to end. It is user input that only fixes the compass labels.

Pipeline per photo: LSD line segments -> 3 orthogonal vanishing points (Manhattan world, RANSAC, joint refine of
focal length and rotation; principal point assumed at the image centre, square pixels) -> room box up to scale with
the camera height as the unit (floor-wall, ceiling-wall and corner lines fitted to image gradients) -> far walls
rectified, door and window rectangles found as regions that differ from the wall paint -> metric scale from ONE
reference: the door height, ASSUMED to be the US standard 6'-8". A second photo without a door is scaled through the
dimensions it shares with the first. Cross-check: the scale an ASSUMED 8 ft ceiling would give.
Output (feet, plan frame of domains/arch/room.mjs, offsets from the plan origin) is rounded to 1 in with error estimates.
"""
import argparse, json, math, os, sys
import warnings
import cv2, numpy as np
warnings.filterwarnings('ignore', message='All-NaN slice')
from scipy.optimize import least_squares, minimize

DOOR_H_FT = 80 / 12          # 6'-8" (assumed standard)
PIX_SIGMA = 1.0              # assumed edge localisation error, px (1 sigma)
EDGE_MIN = 2.0               # min. edge contrast (grey levels/px, weakest side) for an opening rectangle
DIFF_MIN = 35.0              # min. colour difference from the wall paint model (8-bit Lab units) for an opening pixel
ROT = {'SW': ((1, 0), (0, 1)), 'NE': ((-1, 0), (0, -1)), 'SE': ((0, -1), (1, 0)), 'NW': ((0, 1), (-1, 0))}  # plan(x,y) = M @ (a,b)


# ------------------------------------------------------------------ 1. segments and vanishing points
def segments(gray):
    L = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(gray)[0].reshape(-1, 4)
    ln = np.hypot(L[:, 2] - L[:, 0], L[:, 3] - L[:, 1])
    return L[ln > 0.015 * max(gray.shape)], ln[ln > 0.015 * max(gray.shape)]


def vp_err(seg, mid, u, v):
    """sin of the angle between each segment and the ray from its midpoint to vanishing point v (homogeneous)."""
    v = v / np.linalg.norm(v)
    d = v[:2][None, :] - v[2] * mid
    return np.abs(u[:, 0] * d[:, 1] - u[:, 1] * d[:, 0]) / (np.linalg.norm(d, axis=1) + 1e-12)


def Kmat(f, c): return np.array([[f, 0, c[0]], [0, f, c[1]], [0, 0, 1.0]])


def rodrigues(w): return cv2.Rodrigues(np.asarray(w, float))[0]


def vanishing(seg, ln, c, rng, iters=3000, thr=math.sin(math.radians(1.5))):
    mid = (seg[:, :2] + seg[:, 2:]) / 2 - c
    u = (seg[:, 2:] - seg[:, :2]) / ln[:, None]
    P = np.c_[seg[:, :2] - c, np.ones(len(seg))]; Q = np.c_[seg[:, 2:] - c, np.ones(len(seg))]
    lines = np.cross(P, Q)
    pool = np.argsort(-ln)[:300]
    best = (-1, None)
    for _ in range(iters):
        i = rng.choice(pool, 4, replace=False)
        v1, v2 = np.cross(lines[i[0]], lines[i[1]]), np.cross(lines[i[2]], lines[i[3]])
        if abs(v1[2]) < 1e-9 or abs(v2[2]) < 1e-9: continue
        v1, v2 = v1 / v1[2], v2 / v2[2]
        f2 = -(v1[0] * v2[0] + v1[1] * v2[1])
        if not (0.2 * c[0]) ** 2 < f2 < (4 * c[0]) ** 2: continue
        K = Kmat(math.sqrt(f2), (0, 0)); Ki = np.linalg.inv(K)
        d1 = Ki @ v1; d1 /= np.linalg.norm(d1); d2 = Ki @ v2; d2 -= d1 * (d1 @ d2); d2 /= np.linalg.norm(d2)
        vs = [K @ d for d in (d1, d2, np.cross(d1, d2))]
        e = np.min([vp_err(seg, mid, u, v) for v in vs], axis=0)
        score = ln[e < thr].sum()
        if score > best[0]: best = (score, (math.sqrt(f2), np.c_[d1, d2, np.cross(d1, d2)]))
    f, R = best[1]

    def resid(p):
        K = Kmat(math.exp(p[3]), (0, 0)); Rr = rodrigues(p[:3]) @ R
        errs = np.array([vp_err(seg, mid, u, K @ Rr[:, k]) for k in range(3)])
        k = np.argmin(errs, axis=0); e = errs[k, np.arange(len(seg))]
        return np.where(e < 2 * thr, e, 0) * np.sqrt(ln)
    sol = least_squares(resid, np.r_[0, 0, 0, math.log(f)], loss='soft_l1', f_scale=thr * 5)
    f, R = math.exp(sol.x[3]), rodrigues(sol.x[:3]) @ R
    K = Kmat(f, (0, 0))
    errs = np.array([vp_err(seg, mid, u, K @ R[:, k]) for k in range(3)])
    inl = [(np.argmin(errs, 0) == k) & (errs.min(0) < thr) for k in range(3)]
    # world axes in camera coordinates (x right, y down, z forward): up, a = forward-right, b = forward-left
    cols = [R[:, k] for k in range(3)]
    kz = int(np.argmax([abs(v[1]) for v in cols])); up = cols[kz] * (-1 if cols[kz][1] > 0 else 1)
    hz = [cols[k] * (1 if cols[k][2] > 0 else -1) for k in range(3) if k != kz]
    a, b = sorted(hz, key=lambda v: -v[0])
    if np.cross(a, b) @ up < 0: raise RuntimeError('vanishing points do not form a right-handed frame')
    return f, np.c_[a, b, up], dict(f_px=f, inliers=[int(m.sum()) for m in inl], segments=len(seg))


# ------------------------------------------------------------------ 2. room box from image gradients
class View:
    def __init__(self, img, f, R):
        self.img, self.h, self.w = img, img.shape[0], img.shape[1]
        self.K = Kmat(f, ((self.w - 1) / 2, (self.h - 1) / 2)); self.R = R
        g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2)
        self.gx, self.gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8

    def proj(self, X):
        Xc = np.atleast_2d(X) @ self.R.T
        p = Xc @ self.K.T
        return p[:, :2] / p[:, 2:3], Xc[:, 2]

    def samples(self, P, Q):
        """Pixel-spaced samples of the projection of 3D segment PQ (clipped to the front and to the image)."""
        P, Q = np.asarray(P, float), np.asarray(Q, float)
        zP, zQ = (P @ self.R.T)[2], (Q @ self.R.T)[2]
        if zP < 0.05 and zQ < 0.05: return np.zeros((0, 2)), None
        if zP < 0.05: P = P + (Q - P) * (0.05 - zP) / (zQ - zP)
        if zQ < 0.05: Q = Q + (P - Q) * (0.05 - zQ) / (zP - zQ)
        (p, q), _ = self.proj(np.array([P, Q]))
        n = int(min(np.hypot(*(q - p)), 6000))
        if n < 2: return np.zeros((0, 2)), None
        t = np.linspace(0, 1, n)[:, None]; s = p + (q - p) * t
        s = s[(s[:, 0] > 2) & (s[:, 0] < self.w - 3) & (s[:, 1] > 2) & (s[:, 1] < self.h - 3)]
        d = (q - p) / np.hypot(*(q - p))
        return s, np.array([-d[1], d[0]])

    def values(self, P, Q):
        s, nrm = self.samples(P, Q)
        if len(s) == 0: return np.zeros(0)
        X, Y = s[:, 0].astype(np.float32)[None], s[:, 1].astype(np.float32)[None]
        return np.abs(cv2.remap(self.gx, X, Y, cv2.INTER_LINEAR)[0] * nrm[0] + cv2.remap(self.gy, X, Y, cv2.INTER_LINEAR)[0] * nrm[1])

    def support(self, P, Q):
        g = self.values(P, Q); return float(g.sum()), len(g)

    def mean(self, P, Q):
        g = self.values(P, Q); return float(g.mean()) if len(g) else 0.0

    def robust(self, P, Q, k=4):
        """Edge evidence that holds along the WHOLE segment: the weakest of k chunk medians. A door head or a light
        spot supports part of a line; a room corner supports all of it."""
        g = self.values(P, Q)
        if len(g) < 4 * k: return 0.0
        return float(min(np.median(c) for c in np.array_split(g, k)))


BIG = 60.0


def box_edges(x0, x1, y0, y1, hc):
    F, C = -1.0, hc
    return [((x1, y0, F), (x1, y1, F)), ((x1, y0, C), (x1, y1, C)), ((x0, y1, F), (x1, y1, F)), ((x0, y1, C), (x1, y1, C)),
            ((x1, y1, F), (x1, y1, C)), ((x1, y0, F), (x1, y0, C)), ((x0, y1, F), (x0, y1, C)),
            ((-BIG, y0, F), (x1, y0, F)), ((-BIG, y0, C), (x1, y0, C)), ((x0, -BIG, F), (x0, y1, F)), ((x0, -BIG, C), (x0, y1, C))]


def box_score(v, p):
    """Sum over the box edges of the mean edge strength along each edge: an edge that runs off the photo or past a
    corner loses score, so the refinement cannot shrink the box onto a few strong lines."""
    return sum(v.mean(P, Q) for P, Q in box_edges(*p))


def peaks(vals, k=4):
    i = [j for j in range(1, len(vals) - 1) if vals[j] >= vals[j - 1] and vals[j] >= vals[j + 1]]
    return sorted(i, key=lambda j: -vals[j])[:k]


def fit_box(v):
    """Camera at the origin, floor at z = -1 (camera height = 1 unit). Far walls x = x1 (a-wall), y = y1 (b-wall);
    near walls x = x0 < 0, y = y0 < 0; ceiling z = hc. The camera is inside, so segments from 0 to x1 / y1 lie on walls."""
    grid = np.geomspace(0.4, 10, 500)
    fx = [v.support((x, -BIG, -1), (x, BIG, -1))[0] for x in grid]      # floor line of the a-wall (x = const)
    fy = [v.support((-BIG, y, -1), (BIG, y, -1))[0] for y in grid]      # floor line of the b-wall (y = const)
    hgrid = np.geomspace(0.15, 3, 300)
    best = (-1, None)
    for i in peaks(fx, 5):
        for j in peaks(fy, 5):
            x1, y1 = grid[i], grid[j]
            fl = v.robust((x1, 0, -1), (x1, y1, -1)) + v.robust((0, y1, -1), (x1, y1, -1))
            hs = [v.robust((x1, 0, h), (x1, y1, h)) + v.robust((0, y1, h), (x1, y1, h)) + v.robust((x1, y1, -1), (x1, y1, h)) for h in hgrid]
            k = int(np.argmax(hs))
            if fl + hs[k] > best[0]: best = (fl + hs[k], (x1, y1, hgrid[k]))
    x1, y1, hc = best[1]
    # near walls: a side corner is where the far wall's floor and ceiling lines stop (edge evidence on the wall side,
    # none past it) and where a full-height vertical edge stands. A door or window edge on a near wall gives the
    # vertical but not the stop.
    def corner(e):            # e(t, z) -> 3D point at parameter t along the far wall's base line, height z
        def sc(t, d=0.12):
            st = sum(v.mean(e(t, z), e(t + d, z)) - v.mean(e(t - d, z), e(t, z)) for z in (-1, hc))
            return st + min(st, v.robust(e(t, -1), e(t, hc)))
        return sc
    ng = -np.geomspace(0.02, 4, 400)
    sy, sx = corner(lambda t, z: (x1, t, z)), corner(lambda t, z: (t, y1, z))
    y0 = ng[int(np.argmax([sy(t) for t in ng]))]
    x0 = ng[int(np.argmax([sx(t) for t in ng]))]
    p0 = np.array([x0, x1, y0, y1, hc])
    sol = minimize(lambda q: -box_score(v, p0 * np.exp(q)) + 1e3 * max(0, np.abs(q).max() - 0.05), np.zeros(5), method='Nelder-Mead',
                   options=dict(xatol=1e-5, fatol=1e-7, maxiter=2000, initial_simplex=np.vstack([np.zeros(5), np.eye(5) * 0.004])))
    return tuple(p0 * np.exp(sol.x)), -sol.fun


def px_sigma(v, P, Q, dP, eps=1e-3):
    """1-px edge error -> parameter error: how far the projected edge moves per unit change of the parameter."""
    s0, n = v.samples(P, Q)
    if len(s0) < 2: return float('inf')
    (p0, q0), _ = v.proj(np.array([P, Q]))
    (p1, q1), _ = v.proj(np.array([np.add(P, np.multiply(dP, eps)), np.add(Q, np.multiply(dP, eps))]))
    mv = abs(((p1 + q1) / 2 - (p0 + q0) / 2) @ n) / eps
    return PIX_SIGMA / max(mv, 1e-9)


def visible(v, X):
    p, z = v.proj(np.array([X]))
    return bool(z[0] > 0 and 0 <= p[0, 0] < v.w and 0 <= p[0, 1] < v.h)


# ------------------------------------------------------------------ 3. openings on the far walls
def wall_openings(v, box, debug=None, tag=''):
    x0, x1, y0, y1, hc = box
    r = max(60.0, 0.4 * v.K[0, 0])  # rectified px per unit (camera height), about the photo's own resolution
    out = []
    for wall, (lo, hi), plane in (('a', (y0, y1), lambda s, z: np.stack([np.full_like(s, x1), s, z], -1)),
                                  ('b', (x0, x1), lambda s, z: np.stack([s, np.full_like(s, y1), z], -1))):
        nw, nh = int((hi - lo) * r), int((hc + 1) * r)
        S, Z = np.meshgrid(lo + (np.arange(nw) + 0.5) / r, hc - (np.arange(nh) + 0.5) / r)
        p, z = v.proj(plane(S, Z).reshape(-1, 3))
        mx, my = p[:, 0].reshape(nh, nw).astype(np.float32), p[:, 1].reshape(nh, nw).astype(np.float32)
        rect = cv2.remap(v.img, mx, my, cv2.INTER_LINEAR, borderValue=(0, 0, 0))
        ok = (mx > 1) & (mx < v.w - 2) & (my > 1) & (my < v.h - 2) & (z.reshape(nh, nw) > 0)
        lab = cv2.cvtColor(rect, cv2.COLOR_BGR2LAB).astype(np.float32)
        # wall paint model: row median (paint by height: light falls off toward floor and ceiling) plus a smooth
        # left-right trend fitted on pixels that look like paint
        labm = np.where(ok[..., None], lab, np.nan)
        base = np.nan_to_num(np.nanmedian(labm, axis=1, keepdims=True), nan=0.0)
        for _ in range(2):
            res = lab - base
            good = ok & (np.linalg.norm(res, axis=2) < DIFF_MIN / 2)
            col = np.nan_to_num(np.nanmedian(np.where(good[..., None], res, np.nan), axis=0, keepdims=True), nan=0.0)
            col = cv2.GaussianBlur(col, (0, 0), 0.3 * r)
            base = np.nan_to_num(np.nanmedian(np.where(good[..., None], lab - col, np.nan), axis=1, keepdims=True), nan=0.0) + col
        dist = np.linalg.norm(lab - base, axis=2).reshape(-1)
        m = ((dist.reshape(nh, nw) > DIFF_MIN) & ok).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)   # fill holes: glass that looks like paint
        m = cv2.drawContours(np.zeros_like(m), cs, -1, 1, cv2.FILLED)
        if debug: cv2.imwrite(os.path.join(debug, f'{tag}_wall_{wall}.jpg'), np.hstack([rect, cv2.cvtColor(m * 255, cv2.COLOR_GRAY2BGR)]))
        n, lbl, st, _ = cv2.connectedComponentsWithStats(m)
        for i in range(1, n):
            cx, cy, cw, ch, area = st[i]
            if area < 0.04 * r * r or cw < 0.2 * r or ch < 0.2 * r: continue   # < ~1 sq ft
            if cx <= 2 or cx + cw >= nw - 2 or cy <= 2: continue                            # cut by a corner/ceiling
            if not ok[cy:cy + ch, cx:cx + cw].all(): continue                              # not fully in the photo
            s0, s1 = lo + cx / r, lo + (cx + cw) / r
            zt, zb = hc - cy / r, hc - (cy + ch) / r
            door = zb < -1 + 0.12
            if door: zb = -1.0
            if area < 0.5 * cw * ch: continue
            out.append(dict(wall=wall, kind='door' if door else 'window', s=[s0, s1], z=[zb, zt]))
    # refine each rectangle edge on the photo itself (sub-pixel line support), +-3 rectified px
    for o in out:
        P = (lambda s, z: (x1, s, z)) if o['wall'] == 'a' else (lambda s, z: (s, y1, z))
        (s0, s1), (zb, zt) = o['s'], o['z']
        def best(f, c):
            g = np.linspace(c - 3 / r, c + 3 / r, 61)
            return float(g[int(np.argmax([f(t) for t in g]))])
        s0 = best(lambda t: v.support(P(t, zb), P(t, zt))[0] / max(1, v.support(P(t, zb), P(t, zt))[1]), s0)
        s1 = best(lambda t: v.support(P(t, zb), P(t, zt))[0] / max(1, v.support(P(t, zb), P(t, zt))[1]), s1)
        zt = best(lambda t: v.support(P(s0, t), P(s1, t))[0] / max(1, v.support(P(s0, t), P(s1, t))[1]), zt)
        if o['kind'] == 'window': zb = best(lambda t: v.support(P(s0, t), P(s1, t))[0] / max(1, v.support(P(s0, t), P(s1, t))[1]), zb)
        dS = (0, 1, 0) if o['wall'] == 'a' else (1, 0, 0)
        sides = [(P(s0, zb), P(s0, zt)), (P(s1, zb), P(s1, zt)), (P(s0, zt), P(s1, zt))] + ([(P(s0, zb), P(s1, zb))] if o['kind'] == 'window' else [])
        o['edge'] = min(v.robust(a, b) for a, b in sides)
        o.update(s=[s0, s1], z=[zb, zt], sig_s=max(px_sigma(v, P(s0, zb), P(s0, zt), dS), px_sigma(v, P(s1, zb), P(s1, zt), dS)),
                 sig_z=px_sigma(v, P(s0, zt), P(s1, zt), (0, 0, 1)))
    return [o for o in out if o['edge'] >= EDGE_MIN]   # soft blobs (light spots, stains) have no crisp rectangle


# ------------------------------------------------------------------ 4. one photo -> box + openings (camera-height units)
def analyse(path, corner, debug=None, seed=0):
    img = cv2.imread(path)
    if img is None: raise SystemExit('cannot read ' + path)
    h, w = img.shape[:2]; c = np.array([(w - 1) / 2, (h - 1) / 2])
    seg, ln = segments(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    f, R, vpinfo = vanishing(seg, ln, c, np.random.default_rng(seed))
    v = View(img, f, R)
    box, sc = fit_box(v)
    x0, x1, y0, y1, hc = box
    sig = dict(x1=px_sigma(v, (x1, y0, -1), (x1, y1, -1), (1, 0, 0)), y1=px_sigma(v, (x0, y1, -1), (x1, y1, -1), (0, 1, 0)),
               x0=px_sigma(v, (x0, y1, -1), (x0, y1, hc), (1, 0, 0)), y0=px_sigma(v, (x1, y0, -1), (x1, y0, hc), (0, 1, 0)),
               hc=px_sigma(v, (x0, y1, hc), (x1, y1, hc), (0, 0, 1)))
    vis = dict(x0=visible(v, (x0, y1, -1)) or visible(v, (x0, y1, hc)), y0=visible(v, (x1, y0, -1)) or visible(v, (x1, y0, hc)))
    ops = wall_openings(v, box, debug, os.path.splitext(os.path.basename(path))[0])
    if debug:
        d = img.copy()
        for P, Q in box_edges(*box):
            s, _ = v.samples(P, Q)
            for p in s[::2].astype(int): d[p[1], p[0]] = (0, 0, 255)
        for o in ops:
            P = (lambda s, z: (x1, s, z)) if o['wall'] == 'a' else (lambda s, z: (s, y1, z))
            q, _ = v.proj(np.array([P(o['s'][0], o['z'][0]), P(o['s'][1], o['z'][0]), P(o['s'][1], o['z'][1]), P(o['s'][0], o['z'][1])]))
            cv2.polylines(d, [q.astype(np.int32)], True, (0, 255, 0), 2)
        cv2.imwrite(os.path.join(debug, os.path.splitext(os.path.basename(path))[0] + '_fit.jpg'), d, [cv2.IMWRITE_JPEG_QUALITY, 80])
    # map the box frame (a, b) to the plan frame with the corner the photo was taken from
    M = np.array(ROT[corner], float)
    ext = M @ np.array([[x0, x1, x0, x1], [y0, y0, y1, y1]])
    t = -ext.min(1)
    Wd, Dd = (x1 - x0, y1 - y0) if corner in ('SW', 'NE') else (y1 - y0, x1 - x0)
    sW, sD = (math.hypot(sig['x0'], sig['x1']), math.hypot(sig['y0'], sig['y1']))
    if corner not in ('SW', 'NE'): sW, sD = sD, sW
    visW, visD = (vis['x0'], vis['y0']) if corner in ('SW', 'NE') else (vis['y0'], vis['x0'])
    plan_ops = []
    for o in ops:
        pts = [(x1, s) if o['wall'] == 'a' else (s, y1) for s in o['s']]
        pp = [M @ np.array(p) + t for p in pts]
        Wp, Dp = ext.max(1) - ext.min(1)
        mid = (pp[0] + pp[1]) / 2
        side = min((('W', abs(mid[0])), ('E', abs(mid[0] - Wp)), ('S', abs(mid[1])), ('N', abs(mid[1] - Dp))), key=lambda e: e[1])[0]
        k = 0 if side in 'SN' else 1
        a_, b_ = sorted([pp[0][k], pp[1][k]])
        far = M @ np.array([x1, y1]) + t                      # the far corner: always in frame, so offsets hang off it
        s_hi = y1 if o['wall'] == 'a' else x1
        plan_ops.append(dict(kind=o['kind'], wall=side, width=b_ - a_, height=o['z'][1] - o['z'][0], sill=o['z'][0] + 1,
                             dist_far=s_hi - o['s'][1], far_is_origin=bool(abs(far[k]) < 1e-6),
                             sig=dict(dist_far=o['sig_s'], width=math.sqrt(2) * o['sig_s'], height=o['sig_z'], sill=o['sig_z'])))
    return dict(file=os.path.basename(path), corner=corner, image_size=[w, h], vp=vpinfo, box_score=sc,
                units='camera height', W=Wd, D=Dd, H=hc + 1, sig=dict(W=sW, D=sD, H=sig['hc']), visible=dict(W=visW, D=visD),
                openings=plan_ops)


# ------------------------------------------------------------------ 5. metric scale, fusion, rounding
def rnd_in(ft): return int(round(ft * 12))


def conf(err, val):
    r = err / max(val, 1e-9)
    return 'high' if r <= 0.015 else 'medium' if r <= 0.04 else 'low'


def q(val_ft, err_ft, basis='estimated_from_photo'):
    e = max(1, math.ceil(err_ft * 12 - 1e-9))
    return dict(ft=rnd_in(val_ft) / 12, in_=rnd_in(val_ft), err_in=e, confidence=conf(e / 12, val_ft), basis=basis)


def fuse(views):
    doors = [(i, o) for i, v in enumerate(views) for o in v['openings'] if o['kind'] == 'door']
    if not doors:
        hint = '; '.join(f"{v['file']}: W {v['W'] * 8 / v['H']:.1f} ft, D {v['D'] * 8 / v['H']:.1f} ft if the ceiling were 8 ft" for v in views)
        raise SystemExit('no door found in any photo: no metric scale reference (the 6\'-8" door height is the only one used). '
                         'Unscaled cross-check only: ' + hint)
    scale = [None] * len(views); rel = [None] * len(views)
    for i, o in doors:
        if scale[i] is None: scale[i] = DOOR_H_FT / o['height']; rel[i] = o['sig']['height'] / o['height']
    ref = next(i for i in range(len(views)) if scale[i])
    for i, v in enumerate(views):   # photos without a door: scale from the dimensions shared with the reference photo
        if scale[i] is None:
            keys = [k for k in ('W', 'D', 'H') if v['visible'].get(k, True) and views[ref]['visible'].get(k, True)]
            du = np.array([v[k] for k in keys]); dr = np.array([views[ref][k] * scale[ref] for k in keys])
            scale[i] = float(du @ dr / (du @ du)); rel[i] = math.hypot(rel[ref], float(np.std(du * scale[i] / dr - 1)) + 0.005)
    dims = {}
    for k in ('W', 'D', 'H'):
        ests = [(v[k] * s, math.hypot(v['sig'][k] * s, v[k] * s * r)) for v, s, r in zip(views, scale, rel) if v['visible'].get(k, True)]
        if not ests: dims[k] = None; continue
        val = float(np.mean([e[0] for e in ests]))
        err = max(math.sqrt(sum(e[1] ** 2 for e in ests)) / len(ests), float(np.std([e[0] for e in ests])) if len(ests) > 1 else 0)
        dims[k] = q(val, err)
    ops = []
    for (v, s, r) in zip(views, scale, rel):
        for o in v['openings']:
            vals = {k: (o[k] * s, math.hypot(o['sig'][k] * s, o[k] * s * r)) for k in ('dist_far', 'width', 'height', 'sill')}
            if o['far_is_origin']: off = vals['dist_far']
            else:
                L = dims['W' if o['wall'] in 'SN' else 'D']
                off = (L['in_'] / 12 - vals['dist_far'][0] - vals['width'][0], math.hypot(L['err_in'] / 12, vals['dist_far'][1], vals['width'][1]))
            ops.append(dict(kind=o['kind'], wall=o['wall'], source=v['file'], offset=q(*off), **{k: q(*vals[k]) for k in ('width', 'height', 'sill')}))
    for o in ops:
        if o['kind'] == 'door':
            o['sill'] = dict(ft=0.0, in_=0, err_in=0, confidence='high', basis='assumed', note='door bottom at the floor')
            if abs(o['height']['in_'] - 80) <= 1: o['height'].update(basis='assumed', note='scale reference: standard 6\'-8" door height')
    H8 = [8 / v['H'] for v in views]   # cross-check: the scale an assumed 8 ft ceiling would give
    cross = dict(assumption="ceiling height 8'-0\" (ASSUMED, cross-check only)",
                 W_ft=float(np.mean([v['W'] * c for v, c in zip(views, H8) if v['visible']['W']])) if any(v['visible']['W'] for v in views) else None,
                 D_ft=float(np.mean([v['D'] * c for v, c in zip(views, H8) if v['visible']['D']])) if any(v['visible']['D'] for v in views) else None,
                 H_ft=8.0, door_height_ft=[o['height'] * H8[i] for i, o in doors],
                 ratio_to_door_basis=float(np.mean([c / s for c, s in zip(H8, scale)])))
    return dims, ops, scale, rel, cross


def to_json(x):
    if isinstance(x, dict): return {('in' if k == 'in_' else k): to_json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [to_json(v) for v in x]
    if isinstance(x, (np.floating, np.integer)): return x.item()
    return x


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('photos', nargs='+', help='IMAGE:CORNER, CORNER in SW SE NE NW')
    ap.add_argument('--out'); ap.add_argument('--debug')
    a = ap.parse_args(argv)
    if a.debug: os.makedirs(a.debug, exist_ok=True)
    views = []
    for spec in a.photos:
        path, corner = spec.rsplit(':', 1)
        if corner not in ROT: raise SystemExit('corner must be SW, SE, NE or NW')
        views.append(analyse(path, corner, a.debug))
    dims, ops, scale, rel, cross = fuse(views)
    res = dict(schema='birco-photo-room-0.1', method='single-view metrology (LSD, Manhattan vanishing points, box fit to image gradients, wall rectification)',
               units='ft', frame='ppm-plan-ft', offset_ref='plan-origin', rounding='values rounded to 1 in; err_in is a 1-sigma estimate from a 1 px edge error and the scale-reference error',
               W=dims['W'], D=dims['D'], H=dims['H'], openings=ops,
               scale_basis=dict(reference='door height', value_ft=DOOR_H_FT, value='6\'-8"', basis='assumed', confidence='medium',
                                note='Standard US interior door height, ASSUMED. If the door is really 7\'-0", every dimension is about 5% too small.',
                                ft_per_unit=scale, rel_sigma=rel, cross_check_8ft_ceiling=cross),
               assumptions=['rectangular room, walls plumb and square (Manhattan world)', 'principal point at the image centre, square pixels, no lens distortion',
                            'photo taken from the stated corner with both far walls in frame', 'openings are the regions that differ from the wall paint; trim and casing are not modelled'],
               views=[{k: v[k] for k in ('file', 'corner', 'image_size', 'vp', 'box_score', 'W', 'D', 'H', 'sig', 'visible')} for v in views])
    out = json.dumps(to_json(res), indent=1)
    if a.out: open(a.out, 'w').write(out)
    else: print(out)


if __name__ == '__main__':
    main(sys.argv[1:])
