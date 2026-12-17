"""charkit loft: ring tables -> closed-form surface grids, clean per-part UV islands, texel -> 3D maps. Pure numpy.
Units cm, x = character left, y up, z forward. Rings are horizontal (super)ellipses: dict(y, cx, cz, a, b [, rot, nose=[amp, sigma]])."""
import numpy as np

PHASE = -np.pi / 2   # column 0 sits at the back of every part, so UV seams are hidden behind the character

def sm(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

class Loft:
    def __init__(s, d):
        s.d = d; s.name = d['name']; s.layer = d['layer']; s.skin_as = d.get('skin_as', d['name']); s.N = d['N']; s.e = d.get('e', 2.0)
        s.density = d.get('density', 9.0); s.paint = d.get('paint', s.name)
        s.rings = d.get('rings'); s.P = None
        if d.get('kind') == 'hair_cap': s.P = None
    # ---- geometry ----
    def grid(s):
        N = s.N; R = len(s.rings); P = np.zeros((R, N + 1, 3)); s.ring_c = np.zeros((R, 2)); s.ring_rot = np.zeros(R)
        t = np.linspace(0, 2 * np.pi, N + 1) + PHASE; ex = 2.0 / s.e
        ct = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex; st = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex
        for i, r in enumerate(s.rings):
            rot = r.get('rot', 0.0); cr, sr = np.cos(rot), np.sin(rot)
            x = r['cx'] + r['a'] * ct * cr + r['b'] * st * sr; z = r['cz'] - r['a'] * ct * sr + r['b'] * st * cr
            if 'nose' in r and r['nose'][0] > 0:
                amp, sg = r['nose']; z = z + amp * np.exp(-((x - r['cx']) / sg) ** 2) * np.clip(st, 0, 1) ** 1.5
            P[i, :, 0] = x; P[i, :, 1] = r['y']; P[i, :, 2] = z; s.ring_c[i] = (r['cx'], r['cz']); s.ring_rot[i] = rot
        for dn in s.d.get('dents', []):     # [axis 0/2, side +-1, cy, cw, ry, rw, depth]: a dish pressed into one face (ear bowl)
            ax, sd, cy, cw, ry, rw, dep = dn; ow = 2 if ax == 0 else 0; cen = np.array([r['cx'] if ax == 0 else r['cz'] for r in s.rings])[:, None]
            on = (np.sign(P[..., ax] - cen) == sd); g = np.exp(-((P[..., 1] - cy) / ry) ** 2 - ((P[..., ow] - cw) / rw) ** 2) * on
            P[..., ax] -= sd * dep * g
        s.P = P; return P
    def finish(s):
        P = s.P; R, N1, _ = P.shape; s.R, s.N1 = R, N1
        if not hasattr(s, 'ring_c'): s.ring_c = P[:, :-1, [0, 2]].mean(axis=1); s.ring_rot = np.zeros(R)
        s.normals(); s.circ = np.linalg.norm(P[:, 1:] - P[:, :-1], axis=2).sum(axis=1)
        s.circ_uv = s.circ.copy(); ok_ = np.where(s.circ > 0.5)[0]
        for i_ in np.where(s.circ <= 0.5)[0]: s.circ_uv[i_] = s.circ[ok_[np.argmin(np.abs(ok_ - i_))]]      # a pole row is unrolled as wide as its neighbour, so the cap triangles are not sheared
        d = np.linalg.norm(P[1:] - P[:-1], axis=2).mean(axis=1); s.vcum = np.concatenate([[0], np.cumsum(d)])
        return s
    def normals(s):
        P = s.P; R, N1, _ = P.shape
        dk = np.zeros_like(P); di = np.zeros_like(P)
        dk[:, :-1] = np.roll(P[:, :-1], -1, 1) - np.roll(P[:, :-1], 1, 1); dk[:, -1] = dk[:, 0]
        di[1:-1] = P[2:] - P[:-2]; di[0] = P[1] - P[0]; di[-1] = P[-1] - P[-2]
        n = np.cross(dk, di); ln = np.linalg.norm(n, axis=2, keepdims=True)
        c = P[:, :-1].mean(axis=1, keepdims=True); out = P - c; out[..., 1] = 0
        sg = np.sign((n * out).sum(axis=2, keepdims=True)); sg[sg == 0] = 1
        n = n * sg / np.maximum(ln, 1e-9); bad = ln[..., 0] < 1e-6
        for i in range(R):
            if bad[i].all(): n[i] = np.array([0, 1 if i > R / 2 else -1, 0.0])
        s.Nrm = n
    def tris(s):
        R, N1 = s.R, s.N1; T = []
        for i in range(R - 1):
            for k in range(N1 - 1):
                a, b, c, d = i * N1 + k, i * N1 + k + 1, (i + 1) * N1 + k + 1, (i + 1) * N1 + k
                T += [(a, b, c), (a, c, d)]
        T = np.array(T); F = s.P.reshape(-1, 3); q = F[T]
        ar = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1)
        T = T[ar > 1e-7]; q = F[T]; nn = s.Nrm.reshape(-1, 3)[T].sum(axis=1)
        sc = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * nn).sum(axis=1)
        # winding must be uniform inside a ring band (a crest where the smooth normals cancel must not flip single triangles): vote per band, carry the neighbour's sign when undecided
        band = (T // N1).min(axis=1); sign = {}; prev = 1
        for b in range(R - 1):
            m = band == b; v = sc[m].sum() if m.any() else 0.0; tot = np.abs(sc[m]).sum() if m.any() else 0.0
            if tot > 0 and abs(v) > 0.25 * tot: prev = 1 if v > 0 else -1
            sign[b] = prev
        flip = np.array([sign[b] < 0 for b in band]); T[flip] = T[flip][:, [0, 2, 1]]; return T
    # ---- UV island (unrolled rows: a row is as wide as its circumference, so texel density stays even) ----
    def island(s, d=None):
        d = d or s.density; s.dens = d
        s.w = int(np.ceil(s.circ_uv.max() * d)); s.h = int(np.ceil(s.vcum[-1] * d)); s.w = max(s.w, 8); s.h = max(s.h, 8)
        return s.w, s.h
    def uv_px(s):
        k = np.arange(s.N1)[None, :] / (s.N1 - 1); x = s.w / 2 + (k - 0.5) * s.circ_uv[:, None] * s.dens
        y = np.repeat((s.vcum * s.dens)[:, None], s.N1, axis=1); return np.stack([x, y], axis=2)
    # ---- texel -> 3D ----
    def texels(s, g, ss=1):
        """sample grid for the padded island (w+2g, h+2g) at ss x resolution: returns dict of arrays"""
        d = s.dens * ss; W = (s.w + 2 * g) * ss; H = (s.h + 2 * g) * ss
        px, py = np.meshgrid((np.arange(W) + 0.5) / ss - g, (np.arange(H) + 0.5) / ss - g)
        vv = np.clip(py / s.dens, 0, s.vcum[-1]); iff = np.interp(vv, s.vcum, np.arange(s.R)); circ = np.interp(iff, np.arange(s.R), s.circ_uv)
        N = s.N1 - 1; wpx = circ * s.dens
        kf = np.where(wpx > 1.0, (px - s.w / 2) / np.maximum(wpx, 1.0) * N + N / 2.0, N / 2.0); kfw = np.mod(kf, N)
        i0 = np.clip(np.floor(iff).astype(int), 0, s.R - 2); k0 = np.clip(np.floor(kfw).astype(int), 0, N - 1); fi = (iff - i0)[..., None]; fk = (kfw - k0)[..., None]
        def B(A): return (A[i0, k0] * (1 - fi) * (1 - fk) + A[i0, k0 + 1] * (1 - fi) * fk + A[i0 + 1, k0] * fi * (1 - fk) + A[i0 + 1, k0 + 1] * fi * fk)
        Pt = B(s.P); Nt = B(s.Nrm); Nt /= np.maximum(np.linalg.norm(Nt, axis=2, keepdims=True), 1e-9)
        rc = np.stack([np.interp(iff, np.arange(s.R), s.ring_c[:, 0]), np.interp(iff, np.arange(s.R), s.ring_c[:, 1])], axis=2); rot = np.interp(iff, np.arange(s.R), s.ring_rot)
        return dict(P=Pt, N=Nt, y=Pt[..., 1], tt=kf / N, ss=vv / max(s.vcum[-1], 1e-6), rc=rc, rot=rot, vv=vv, iff=iff, aa=0.5 / d, dens=d, W=W, H=H)

# ---------- charts: every part is cut into a few conformally flattened bands (LSCM), so UV stretch and texel density stay inside the gate limits ----------
import scipy.sparse as sp, scipy.sparse.linalg as spl

def lscm(P3, T, nv):
    """least-squares conformal map of the triangles T (indices into P3, nv vertices) to the plane. returns (nv,2) in cm-like units"""
    q = P3[T]; e1 = q[:, 1] - q[:, 0]; e2 = q[:, 2] - q[:, 0]; l1 = np.linalg.norm(e1, axis=1) + 1e-12; y2 = np.linalg.norm(np.cross(e1, e2), axis=1) / l1; x2 = (e1 * e2).sum(1) / l1
    z1 = np.zeros(len(T), complex); z2 = l1.astype(complex); z3 = x2 + 1j * y2; dT = l1 * y2; w = 1.0 / np.sqrt(np.maximum(dT, 1e-12))
    Wc = [z3 - z2, z1 - z3, z2 - z1]; m = len(T); rows = np.arange(m)
    Mr = sp.csr_matrix((np.concatenate([(Wc[j].real * w) for j in range(3)]), (np.tile(rows, 3), np.concatenate([T[:, j] for j in range(3)]))), shape=(m, nv))
    Mi = sp.csr_matrix((np.concatenate([(Wc[j].imag * w) for j in range(3)]), (np.tile(rows, 3), np.concatenate([T[:, j] for j in range(3)]))), shape=(m, nv))
    used = np.unique(T); p1 = used[np.argmin(P3[used, 1])]; p2 = used[np.argmax(np.linalg.norm(P3[used] - P3[p1], axis=1))]; D = np.linalg.norm(P3[p2] - P3[p1])
    A = sp.vstack([sp.hstack([Mr, -Mi]), sp.hstack([Mi, Mr])]).tocsc(); free = np.array([i for i in range(2 * nv) if (i % nv) in set(used) and (i % nv) not in (p1, p2)])
    fixed = {p1: (0.0, 0.0), p2: (D, 0.0)}; x = np.zeros(2 * nv)
    for k, (u, v) in fixed.items(): x[k] = u; x[nv + k] = v
    pin = np.zeros(2 * nv); pin[[p1, p2]] = [fixed[p1][0], fixed[p2][0]]; pin[[nv + p1, nv + p2]] = [fixed[p1][1], fixed[p2][1]]
    b = -(A @ pin); Af = A[:, free]; sol = spl.spsolve((Af.T @ Af + 1e-9 * sp.eye(len(free))).tocsc(), Af.T @ b); x[free] = sol
    return np.stack([x[:nv], x[nv:]], axis=1), used

def _tri_metrics(P3, uv, T):
    q = P3[T]; e1 = q[:, 1] - q[:, 0]; e2 = q[:, 2] - q[:, 0]; l1 = np.linalg.norm(e1, axis=1) + 1e-12; cr = np.linalg.norm(np.cross(e1, e2), axis=1); area = cr / 2
    M3 = np.zeros((len(T), 2, 2)); M3[:, 0, 0] = l1; M3[:, 0, 1] = (e1 * e2).sum(1) / l1; M3[:, 1, 1] = cr / l1
    u1 = uv[T[:, 1]] - uv[T[:, 0]]; u2 = uv[T[:, 2]] - uv[T[:, 0]]; M2 = np.stack([np.stack([u1[:, 0], u2[:, 0]], 1), np.stack([u1[:, 1], u2[:, 1]], 1)], 1)
    ok = area > 0.05; J = M2[ok] @ np.linalg.inv(M3[ok]); s = np.linalg.svd(J, compute_uv=False); _tri_metrics.det = np.linalg.det(J); _tri_metrics.area = area[ok]
    return area[ok], s[:, 0] / np.maximum(s[:, 1], 1e-9), np.sqrt(s[:, 0] * s[:, 1])

def _wq(v, w, q):
    o = np.argsort(v); c = np.cumsum(w[o]); return float(v[o][min(np.searchsorted(c, q * c[-1]), len(v) - 1)])

class Chart:
    """a band of rows [i0, i1] of a part, its own UV island, with a texel -> surface sampler"""
    def __init__(s, parent, i0, i1, Tall, k0=0, k1=None):
        s.parent = parent; s.i0, s.i1 = i0, i1; s.name = parent.name; s.layer = parent.layer; s.paint = parent.paint; s.skin_as = parent.skin_as
        k1 = parent.N1 - 1 if k1 is None else k1; s.k0, s.k1 = k0, k1; s.N1 = k1 - k0 + 1; s.R = i1 - i0 + 1; s.full = (k0 == 0 and k1 == parent.N1 - 1)
        s.P = parent.P[i0:i1 + 1, k0:k1 + 1]; s.Nrm = parent.Nrm[i0:i1 + 1, k0:k1 + 1]; pn = parent.N1
        rr, kk = Tall // pn, Tall % pn; sel = (rr.min(axis=1) >= i0) & (rr.min(axis=1) < i1) & (kk.min(axis=1) >= k0) & (kk.max(axis=1) <= k1)
        s.T = ((rr[sel] - i0) * s.N1 + (kk[sel] - k0))
    def solve_rows(s, dens):
        """rectangular unroll: every ring is a straight row as wide as its circumference (exact for tubes, cheap in atlas area)"""
        if not s.full: raise ValueError('partial')
        par = s.parent; s.dens = dens; k = np.arange(s.N1)[None, :] / (s.N1 - 1); ci = par.circ_uv[s.i0:s.i1 + 1]; wd = ci.max() * dens
        x = wd / 2 + (k - 0.5) * ci[:, None] * dens; y = np.repeat(((par.vcum[s.i0:s.i1 + 1] - par.vcum[s.i0]) * dens)[:, None], s.N1, axis=1); s.uv = np.stack([x, y], axis=2); s.mode = 'rows'
        s.w = max(int(np.ceil(wd)), 8); s.h = max(int(np.ceil(y.max())), 8); return s
    def solve_cone(s, dens):
        """conical development: rings become circular arcs around the cone apex (exact for cones and flat rings, which rows cannot unroll)"""
        if not s.full: raise ValueError('partial')
        par = s.parent; ci = par.circ_uv[s.i0:s.i1 + 1].astype(float); v = (par.vcum[s.i0:s.i1 + 1] - par.vcum[s.i0]).astype(float)
        if len(v) < 2: raise ValueError('cone needs two rings')
        b, a = np.polyfit(v, ci, 1); al = abs(b)
        if al < 0.3: raise ValueError('cylindrical'); 
        rho = (a + b * v) / al
        if rho.min() <= 0.05 * rho.max() or al > 2 * np.pi * 1.02: raise ValueError('no apex')
        k = np.arange(s.N1)[None, :] / (s.N1 - 1); ph = (k - 0.5) * al; x = rho[:, None] * np.sin(ph) * dens; y = rho[:, None] * np.cos(ph) * dens
        uv = np.stack([x, y], axis=2); uv = uv - uv.reshape(-1, 2).min(axis=0); s.uv = uv; s.dens = dens; s.mode = 'cone'
        s.w = max(int(np.ceil(uv[..., 0].max())), 8); s.h = max(int(np.ceil(uv[..., 1].max())), 8); return s
    def solve_unfold(s, dens):
        """exact development of a one-ring-wide strip: triangles are laid out edge to edge (isometric for every developable strip, e.g. flat collar rims)"""
        P3 = s.P.reshape(-1, 3); nv = len(P3); T = s.T; pos = np.full((nv, 2), np.nan); E = {}
        for ti, t in enumerate(T):
            for a, b in ((0, 1), (1, 2), (2, 0)): E.setdefault((min(t[a], t[b]), max(t[a], t[b])), []).append(ti)
        t0 = T[0]; d01 = np.linalg.norm(P3[t0[1]] - P3[t0[0]]); d02 = np.linalg.norm(P3[t0[2]] - P3[t0[0]]); d12 = np.linalg.norm(P3[t0[2]] - P3[t0[1]])
        x2 = (d01 ** 2 + d02 ** 2 - d12 ** 2) / (2 * d01); y2 = np.sqrt(max(d02 ** 2 - x2 ** 2, 0)); pos[t0[0]] = (0, 0); pos[t0[1]] = (d01, 0); pos[t0[2]] = (x2, y2)
        done = {0}; stack = [0]
        while stack:
            ti = stack.pop()
            for a, b in ((0, 1), (1, 2), (2, 0)):
                va, vb = T[ti][a], T[ti][b]; vc = [v for v in T[ti] if v != va and v != vb][0]
                for tj in E[(min(va, vb), max(va, vb))]:
                    if tj in done: continue
                    vd = [v for v in T[tj] if v != va and v != vb][0]; A, B = pos[va], pos[vb]; ab = B - A; L = np.linalg.norm(ab); u = ab / L; n = np.array([-u[1], u[0]])
                    da = np.linalg.norm(P3[vd] - P3[va]); db = np.linalg.norm(P3[vd] - P3[vb]); xx = (da ** 2 - db ** 2 + L ** 2) / (2 * L); yy = np.sqrt(max(da ** 2 - xx ** 2, 0)); side = -np.sign(np.dot(pos[vc] - A, n)) or 1.0
                    if np.isnan(pos[vd, 0]): pos[vd] = A + u * xx + n * yy * side
                    done.add(tj); stack.append(tj)
        used = np.unique(T); uv = pos.copy()
        if np.isnan(uv[used]).any(): raise ValueError('unfold failed')
        c0 = uv[used]; best = (1e18, 0.0)
        for ang in np.radians(np.arange(0, 90, 1.5)):
            ca, sa = np.cos(ang), np.sin(ang); q = c0 @ np.array([[ca, -sa], [sa, ca]]).T; ar = np.ptp(q[:, 0]) * np.ptp(q[:, 1])
            if ar < best[0]: best = (ar, ang)
        ca, sa = np.cos(best[1]), np.sin(best[1]); uv = (uv @ np.array([[ca, -sa], [sa, ca]]).T) * dens; uv[np.isnan(uv)] = 0
        uv = uv - uv[used].min(axis=0); s.uv = uv.reshape(s.R, s.N1, 2); s.dens = dens; s.mode = 'unfold'; ext = uv[used].max(axis=0); s.w = max(int(np.ceil(ext[0])), 8); s.h = max(int(np.ceil(ext[1])), 8); return s
    def solve(s, dens):
        s.mode = 'lscm'
        P3 = s.P.reshape(-1, 3); nv = len(P3); uv, used = lscm(P3, s.T, nv)
        # rotate to the minimum-area bounding box (tight atlas packing); painters sample surface data, so orientation is free
        c0 = uv[used]; best = (1e18, 0.0)
        for ang in np.radians(np.arange(0, 90, 1.5)):
            ca, sa = np.cos(ang), np.sin(ang); q = c0 @ np.array([[ca, -sa], [sa, ca]]).T; ar = np.ptp(q[:, 0]) * np.ptp(q[:, 1])
            if ar < best[0]: best = (ar, ang)
        ang = best[1]; ca, sa = np.cos(ang), np.sin(ang); uv = uv @ np.array([[ca, -sa], [sa, ca]]).T
        area, st, dn = _tri_metrics(P3, uv, s.T); s.dens = dens; k = dens / max(_wq(dn, area, 0.5), 1e-9); uv = uv * k
        # vertices outside every good triangle (pole copies) borrow the nearest used vertex of their row
        un = np.setdiff1d(np.arange(nv), used)
        for v in un:
            r0 = v // s.N1; cand = used[used // s.N1 == r0]; cand = cand if len(cand) else used; uv[v] = uv[cand[np.argmin(np.abs((cand % s.N1) - (v % s.N1)))]]
        uv = uv - uv[used].min(axis=0); s.uv = uv.reshape(s.R, s.N1, 2); ext = uv[used].max(axis=0)
        s.w = max(int(np.ceil(ext[0])), 8); s.h = max(int(np.ceil(ext[1])), 8)
        return s
    def rot90(s):
        """proper 90 degree turn of the island (x,y) -> (y, w - x)"""
        u = s.uv.copy(); s.uv = np.stack([u[..., 1], s.w - u[..., 0]], axis=2); s.w, s.h = s.h, s.w; return s
    def mask(s, g):
        """pixel coverage of the island (triangles) dilated by the gutter, in a (h+2g, w+2g) frame"""
        import cv2
        m = np.zeros((s.h + 2 * g, s.w + 2 * g), np.uint8); U = s.uv.reshape(-1, 2) + g
        for t in s.T: cv2.fillConvexPoly(m, np.round(U[t] * 8).astype(np.int32), 1, shift=3)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1, 2 * g + 1)); return cv2.dilate(m, k).astype(bool)
    def metrics(s):
        P3 = s.P.reshape(-1, 3); uv = s.uv.reshape(-1, 2) / s.dens; area, st, dn = _tri_metrics(P3, uv * 1.0, s.T)
        return area, st, dn * s.dens
    def uv_px(s): return s.uv
    def tris(s): return s.T
    def texels(s, g, ss=1):
        from scipy import ndimage
        d = s.dens * ss; W = (s.w + 2 * g) * ss; H = (s.h + 2 * g) * ss; par = s.parent
        iffg = np.repeat(np.arange(s.R)[:, None] + s.i0, s.N1, axis=1).astype(np.float64); kf = np.repeat(np.arange(s.k0, s.k1 + 1)[None, :], s.R, axis=0).astype(np.float64)
        A = np.concatenate([s.P, s.Nrm, iffg[..., None], kf[..., None]], axis=2).reshape(-1, 8); U = (s.uv.reshape(-1, 2) + g) * ss - 0.5
        out = np.zeros((H, W, 8)); cov = np.zeros((H, W), bool)
        for t in s.T:
            xs = U[t, 0]; ys = U[t, 1]; x0, x1 = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), W - 1); y0, y1 = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), H - 1)
            if x1 < x0 or y1 < y0: continue
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.0, np.arange(y0, y1 + 1) + 0.0)
            l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den; l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den; l2 = 1 - l0 - l1
            m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            if not m.any(): continue
            val = l0[..., None] * A[t[0]] + l1[..., None] * A[t[1]] + l2[..., None] * A[t[2]]; sub = out[y0:y1 + 1, x0:x1 + 1]; sc = cov[y0:y1 + 1, x0:x1 + 1]; sub[m] = val[m]; sc[m] = True
        if not cov.any(): raise RuntimeError('empty chart ' + s.name)
        idx = ndimage.distance_transform_edt(~cov, return_distances=False, return_indices=True); out = out[idx[0], idx[1]]
        Pt = out[..., 0:3]; Nt = out[..., 3:6]; Nt = Nt / np.maximum(np.linalg.norm(Nt, axis=2, keepdims=True), 1e-9); iff = out[..., 6]; kfv = out[..., 7]; Rg = par.R; N = par.N1 - 1
        vv = np.interp(iff, np.arange(Rg), par.vcum)
        rc = np.stack([np.interp(iff, np.arange(Rg), par.ring_c[:, 0]), np.interp(iff, np.arange(Rg), par.ring_c[:, 1])], axis=2); rot = np.interp(iff, np.arange(Rg), par.ring_rot)
        return dict(P=Pt, N=Nt, y=Pt[..., 1], tt=kfv / N, ss=vv / max(par.vcum[-1], 1e-6), rc=rc, rot=rot, vv=vv, iff=iff, aa=0.5 / d, dens=d, W=W, H=H)

LIM_ST95, LIM_STMAX, LIM_D = 1.30, 2.0, (0.80, 1.28)
def overlap(c):
    """sum of island triangle areas / union of their raster (>1 means the island lies on itself)"""
    import cv2
    U = c.uv.reshape(-1, 2) * 1.0; sc = 1.0 if c.dens >= 6 else 2.0; m = np.zeros((int(c.uv[..., 1].max() * sc) + 4, int(c.uv[..., 0].max() * sc) + 4), np.uint8)
    for t in c.T: cv2.fillConvexPoly(m, np.round(U[t] * sc * 8).astype(np.int32), 1, shift=3)
    a = U[c.T]; ar = np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])).sum() / 2 * sc * sc
    return ar / max(float(m.sum()), 1.0)
def make_charts(part, dens):
    cs = _make_charts(part, dens)
    if getattr(part, 'post_P', None) is not None:      # displaced after UV cutting: move the vertices, keep the UVs, refresh every chart's views
        part.P[...] = part.post_P; part.normals(); part.post_P = None
        for c in cs: c.P = part.P[c.i0:c.i1 + 1, c.k0:c.k1 + 1]; c.Nrm = part.Nrm[c.i0:c.i1 + 1, c.k0:c.k1 + 1]
    return cs

def _make_charts(part, dens):
    """cut the part into the fewest row bands whose LSCM flattening keeps stretch and texel density inside the limits"""
    Tall = part.tris(); R = part.R; charts = []; i0 = 0
    def ok(c):
        area, st, dn = c.metrics()
        if len(area) == 0: return True
        if overlap(c) > 1.04: return False
        dt = _tri_metrics.det; ar = _tri_metrics.area; fl = min(ar[dt > 0].sum(), ar[dt <= 0].sum()) / max(ar.sum(), 1e-9)
        if fl > 0.002: return False
        if dn.min() < 0.6 * _wq(dn, area, 0.5) or dn.max() > 1.7 * _wq(dn, area, 0.5): return False   # no pinched or ballooned corners (area-weighted tests hide them)                      # folded island (flipped triangles) would overlap itself
        med = _wq(dn, area, 0.5); return _wq(st, area, 0.95) <= LIM_ST95 and st.max() <= LIM_STMAX and _wq(dn, area, 0.05) >= LIM_D[0] * med and _wq(dn, area, 0.95) <= LIM_D[1] * med
    while i0 < R - 1:
        def mk(a, b):
            c = Chart(part, a, b, Tall).solve_rows(dens)
            if ok(c): return [c], True
            try:
                c = Chart(part, a, b, Tall).solve_cone(dens)
                if ok(c): return [c], True
            except ValueError: pass
            if b - a == 1:
                try:
                    c3 = Chart(part, a, b, Tall).solve_unfold(dens)
                    if ok(c3): return [c3], True
                except ValueError: pass
            c2 = Chart(part, a, b, Tall).solve(dens)
            if ok(c2): return [c2], True
            if b - a > 1: return [c2], False
            # a single ring strip that will not flatten whole: cut it into column segments
            for nseg in (2, 3, 4, 6, 8, 12):
                edges = np.round(np.linspace(0, part.N1 - 1, nseg + 1)).astype(int); cs = [Chart(part, a, b, Tall, int(e0), int(e1)).solve(dens) for e0, e1 in zip(edges[:-1], edges[1:])]
                if all(ok(q) for q in cs): return cs, True
            return cs, False
        best = mk(i0, i0 + 1)[0]; i1 = i0 + 1
        while i1 < R - 1:
            c, good = mk(i0, i1 + 1)
            if not good: break
            best = c; i1 += 1
        charts += best; i0 = i1
    for k, c in enumerate(charts): c.index = k
    return charts

# ---------- special builders ----------
def interp_rows(rings, y):
    ys = np.array([r['y'] for r in rings]); o = np.argsort(ys); ys = ys[o]
    g = lambda k: np.interp(y, ys, np.array([r[k] for r in rings])[o])
    return g('cx'), g('cz'), g('a'), g('b')

def hair_cap(d, skull_rings):
    """hair shell: outer surface = fitted head silhouette, lower edge follows a hairline that varies around the head, rim tucks onto the skull"""
    outer = d['outer']; N = d['N']; Rh = d['rows']; e = d.get('e', 2.35)
    y_top = max(r['y'] for r in outer); ex = 2.0 / e
    t = np.linspace(0, 2 * np.pi, N + 1) + PHASE; ct = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex; st = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex
    psi = np.degrees(np.abs(((t - np.pi / 2 + np.pi) % (2 * np.pi)) - np.pi)); hl = np.array(d['hairline'])
    yh = np.interp(psi, hl[:, 0], hl[:, 1])
    front = np.clip(1 - psi / 55.0, 0, 1)
    sx = np.sign(np.cos(t)); wl = sm((psi - 5.0) / 6.0) * (1 - sm((psi - 36.0) / 8.0)) * (sx < 0)
    yh = yh * (1 - wl) + d.get('fringe_left_y', 108.7) * wl      # measured sheet: the fringe sweeps over the left brow side down to y 109.6
    yh = yh - 1.1 * front * np.abs(np.sin(psi * np.pi / 180 * 7.0)) * sm(front * 2)       # fringe: hair locks hang to different lengths
    front_c = sm(1 - psi / 70.0)
    ys_sk = np.array([r['y'] for r in skull_rings]); sk_top = ys_sk.max()
    def ell(rings, y, pole_y):
        cx, cz, a, b = interp_rows(rings, np.minimum(y, pole_y)); return cx, cz, a, b
    rows = []
    n_rows = Rh + 2; P = np.zeros((n_rows, N + 1, 3))
    for j in range(n_rows):
        # row 0: tuck row under the hairline, row 1: hairline, then up to the crown
        if j == 0: s_ = -0.05
        else: s_ = (j - 1) / (n_rows - 2)
        y = yh + (y_top - yh) * np.clip(s_, 0, 1) ** 0.85 - (0.55 if j == 0 else 0.0)
        ocx, ocz, oa, ob = ell(outer, y, y_top); scx, scz, sa, sb = ell(skull_rings, y, sk_top)
        # the skull is zero beyond its crown; keep the shell outside it
        sa = np.where(y > sk_top, 0.0, sa); sb = np.where(y > sk_top, 0.0, sb)
        # outer ellipse extents must contain the skull plus clearance
        xl = np.minimum(ocx - oa, scx - sa - 0.6); xr = np.maximum(ocx + oa, scx + sa + 0.6); zb = np.minimum(ocz - ob, scz - sb - 0.6); zf = np.maximum(ocz + ob, scz + sb + 0.6)
        if np.any(y >= y_top - 1e-6): pass
        top = (y >= y_top - 0.25)
        oa2 = np.where(top, oa, (xr - xl) / 2); ocx2 = np.where(top, ocx, (xr + xl) / 2); ob2 = np.where(top, ob, (zf - zb) / 2); ocz2 = np.where(top, ocz, (zf + zb) / 2)
        ox = ocx2 + oa2 * ct; oz = ocz2 + ob2 * st; sx = scx + sa * ct; sz = scz + sb * st
        tau = sm(s_ / d.get('rim_ramp', 0.09)) if j > 0 else 0.0     # a longer ramp rounds the lower edge in onto the head (no helmet rim)
        tau = np.maximum(tau, 0.06 + d.get('front_floor', 0.62) * front_c) if j > 0 else tau     # a lower floor lets the fringe come down onto the forehead (no visor)
        # hair locks: gentle outward waves in the outer surface
        wob = 0.32 * np.sin(7 * t + 9 * s_) * np.sin(3 * t + 2.0 + 4 * s_) * sm(s_ / 0.35) * (1 - sm((s_ - 0.9) / 0.1))
        x = sx + (ox - sx) * tau; z = sz + (oz - sz) * tau
        rad = np.hypot(x - ocx2, z - ocz2) + 1e-9; x = x + wob * (x - ocx2) / rad; z = z + wob * (z - ocz2) / rad
        P[j, :, 0] = x; P[j, :, 1] = y; P[j, :, 2] = z
    if d.get('curl_bump'):     # tight curls: round lumps pushed out of the hair surface (3D cellular noise, so the shell stays closed and seamless)
        cell, amp = d['curl_bump']; f1, _, _ = cells3(P, cell); lump = np.clip(1 - f1 / 0.62, 0, 1) ** 0.7
        c = np.stack([L_c for L_c in P[:, :-1, :].mean(axis=1)], 0); rad = P - c[:, None, :]; rad[..., 1] *= 0.35; rad /= np.maximum(np.linalg.norm(rad, axis=2, keepdims=True), 1e-9)
        jj = np.arange(n_rows); fade = (np.clip((jj - 1) / 2.0, 0, 1) * np.clip((n_rows - 1 - jj) / 3.0, 0, 1))[:, None]; Pb = P + rad * (amp * lump * fade)[..., None]; Pb[:, -1] = Pb[:, 0]
        if d.get('bump_after_uv'):     # UVs are cut on the smooth shell, then the curls are pushed out (small lumps would shatter the charts)
            L = Loft(dict(d, rings=None)); L.P = P; L.ring_c = P[:, :-1, [0, 2]].mean(axis=1); L.ring_rot = np.zeros(n_rows); L.finish(); L.post_P = Pb; return L
        P = Pb
    L = Loft(dict(d, rings=None)); L.P = P; L.ring_c = P[:, :-1, [0, 2]].mean(axis=1); L.ring_rot = np.zeros(n_rows); return L.finish()

def cells3(P, size, seed=0.0):
    """3D cellular noise: distance to the nearest and second-nearest jittered feature point (in cells), and the offset to the nearest one (cm)"""
    q = P / size; base = np.floor(q); best = np.full(q.shape[:-1], 9.0); second = best.copy(); vec = np.zeros(q.shape)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + np.array([dx, dy, dz]); h = np.sin(c @ np.array([127.1, 311.7, 74.7]) + seed) * 43758.5453
                j = np.stack([h - np.floor(h), np.sin(h) * 0.5 + 0.5, np.cos(h * 1.7) * 0.5 + 0.5], -1); off = q - (c + 0.15 + 0.7 * j); dd = np.linalg.norm(off, axis=-1)
                closer = dd < best; second = np.where(closer, best, np.minimum(second, dd)); vec = np.where(closer[..., None], off * size, vec); best = np.minimum(best, dd)
    return best, second, vec

class SweepLoft(Loft):
    """a tube swept along a 3D path (mustache, straps): normals point away from the path, not away from a vertical axis"""
    def normals(s):
        Loft.normals(s); P = s.P; out = P - s.centre[:, None, :]
        sg = np.sign((s.Nrm * out).sum(axis=2, keepdims=True)); sg[sg == 0] = 1; s.Nrm = s.Nrm * sg

def sweep(d):
    """kind 'sweep': path = [[x, y, z, w, t], ...] (cm; w, t = half width / half thickness of the elliptic profile), up = hint for the width axis.
    The first and last points should carry w = t = 0 so the tube closes."""
    path = np.array(d['path'], float); N = d['N']; up = np.array(d.get('up', [0, 1, 0]), float); n = len(path)
    C = path[:, :3]; T = np.gradient(C, axis=0); ln = np.linalg.norm(T, axis=1)
    for i in np.where(ln < 1e-6)[0]: T[i] = T[i + 1] if i + 1 < n and ln[i + 1] > 1e-6 else T[i - 1]     # repeated end points (tube caps) borrow the neighbour's direction
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    t = np.linspace(0, 2 * np.pi, N + 1) + PHASE; P = np.zeros((n, N + 1, 3))
    for i in range(n):
        bx = up - np.dot(up, T[i]) * T[i]; bx /= max(np.linalg.norm(bx), 1e-9); by = np.cross(T[i], bx)
        P[i] = C[i] + path[i, 3] * np.cos(t)[:, None] * bx + path[i, 4] * np.sin(t)[:, None] * by
    L = SweepLoft(dict(d, rings=None)); L.P = P; L.centre = C; L.ring_c = C[:, [0, 2]]; L.ring_rot = np.zeros(n); return L.finish()

def grid_part(d):
    """kind 'grid': explicit rows of closed rings, d['grid'] = [row][k] = [x, y, z] (ring not repeated), d['centre'] = [row] = [x, y, z].
    For pieces that must follow a surface exactly (broad shoulder straps laid on the body)."""
    G = np.array(d['grid'], float); P = np.concatenate([G, G[:, :1]], axis=1); C = np.array(d['centre'], float)
    L = SweepLoft(dict(d, rings=None, N=G.shape[1])); L.P = P; L.centre = C; L.ring_c = C[:, [0, 2]]; L.ring_rot = np.zeros(len(P)); return L.finish()

def _ring_pt(rings, y, t, e, off):
    cx, cz, a, b = interp_rows(rings, y); ex = 2.0 / e
    ct = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex; st = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex
    return cx + (a + off) * ct, cz + (b + off) * st

def shell(d, base):
    """kind 'shell': a garment over the base part's rings, offset outward, from y0 up to a top edge that varies around the body (top = [[psi_deg, y], ...], psi 0 = front, 180 = back).
    Both edges tuck back onto the body, so the garment has a rolled rim and no open edge to look into."""
    N = d['N']; rows = d['rows']; off = d['offset']; e = base.get('e', 2.0); rings = base['rings']
    t = np.linspace(0, 2 * np.pi, N + 1) + PHASE; psi = np.degrees(np.abs(((t - np.pi / 2 + np.pi) % (2 * np.pi)) - np.pi)); tp = np.array(d['top'], float)
    ytop = np.interp(psi, tp[:, 0], tp[:, 1])
    if 'bottom' in d: bp = np.array(d['bottom'], float); y0 = np.interp(psi, bp[:, 0], bp[:, 1])     # a lower edge that also varies around the body
    else: y0 = d['y0']
    if d.get('no_tuck'):     # 'band' use: a piece of the body itself (no garment rim), e.g. the skin that shows above a top's neckline
        R = rows; P = np.zeros((R, N + 1, 3)); sp_ = d.get('spacing', 1.0)
        for j in range(R):
            s_ = (j / (R - 1)) ** sp_; y = y0 + (ytop - y0) * s_; x, z = _ring_pt(rings, y, t, e, off); P[j, :, 0] = x; P[j, :, 1] = y; P[j, :, 2] = z
        L = Loft(dict(d, rings=None)); L.P = P; L.ring_c = P[:, :-1, [0, 2]].mean(axis=1); L.ring_rot = np.zeros(R); return L.finish()
    R = rows + 4; P = np.zeros((R, N + 1, 3)); tuck = d.get('tuck', 0.08)
    for j in range(R):
        if j == 0: y, o = y0 - 0.35, tuck
        elif j == R - 1: y, o = ytop + 0.3, tuck
        else:
            s_ = (j - 1) / (R - 3); y = y0 + (ytop - y0) * s_; o = off
        x, z = _ring_pt(rings, y, t, e, o); P[j, :, 0] = x; P[j, :, 1] = y; P[j, :, 2] = z
    L = Loft(dict(d, rings=None)); L.P = P; L.ring_c = P[:, :-1, [0, 2]].mean(axis=1); L.ring_rot = np.zeros(R); return L.finish()

def build(spec):
    parts = {p['name']: p for p in spec['parts']}; out = []
    heads = None
    for p in spec['parts']:
        k = p.get('kind')
        if k in ('hair_cap', 'shell'): continue
        if k == 'sweep': out.append(sweep(p)); continue
        if k == 'grid': out.append(grid_part(p)); continue
        L = Loft(p); L.grid(); L.finish(); out.append(L)
    for p in spec['parts']:
        if p.get('kind') == 'hair_cap': out.append(hair_cap(p, parts[p['skull_part']]['rings']))
        if p.get('kind') == 'shell': out.append(shell(p, p['base'] if 'base' in p else parts[p['base_part']]))
    return out
