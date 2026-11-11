"""G4 even UV layout for the body atlas (square texels, no stretching, no pinched poles).

G2/G3 used the surface parameters directly as UVs: u (round the section) across the atlas, s (nose -> tail) down it.
That gives 2:1 texels everywhere and a pole at each end: the flat Kamm tail panel and the flat nose face are the
last rings of the section shrinking to a point, so their texels fan out radially and stretch (a checker shows rays).

G4 layout, one square atlas (N x N):
  * main chart  - the body from the nose face edge to the tail panel edge, re-spaced by arc length in both
                  directions so a texel is the same size (t x t inches) everywhere it can be.
  * tail chart  - the Kamm tail panel, projected flat (it is a plane, x = const): exact, no stretch.
  * nose chart  - the flat nose face, projected flat the same way.
A face belongs to an end chart when all its corners lie on that end panel (within 0.25 in of the tail plane, 0.1 in of the nose plane); the
rounded edges belong to the main chart. Vertices shared by faces of two charts are duplicated (a UV seam, same position
and normal, so it never shows in shading). Every texel is painted from the 3D surface point it maps to, so stripe and
roundel edges are as straight as the vector outline they come from.
"""
import numpy as np


class Layout:
    def __init__(self, b, N=8192, pad=8, n=600):
        self.b, self.N, self.pad = b, N, pad
        xt, xn = b.x_tail, b.x_nose
        self.x_cap_t = xt + 0.25; self.x_cap_n = xn - 0.1            # the flat end panels (their rounded edges stay in the main chart)
        s = np.linspace(0, 1, 4001); uu = np.linspace(0, 1, 9)
        X = np.stack([b.eval(s, np.full_like(s, u))[:, 0] for u in uu])
        # main chart s-range: from where the tail panel turns 45 deg (earliest over u, minus a margin) to the nose
        self.s_lo = max(0.0, float(s[(X <= self.x_cap_t).any(0)].max()) - 0.004)
        self.s_hi = min(1.0, float(s[(X >= self.x_cap_n).any(0)].min()) + 0.004)
        self.s_t_end = float(s[(X <= self.x_cap_t + 0.6).any(0)].max())          # cap sample range (incl. padding)
        self.s_n_end = float(s[(X >= self.x_cap_n - 0.6).any(0)].min())
        # arc-length re-spacing of the main chart
        S = np.linspace(self.s_lo, self.s_hi, n); U = np.linspace(0, 1, n + 1)
        SS, UU = np.meshgrid(S, U, indexing='ij'); P = b.eval(SS.ravel(), UU.ravel()).reshape(n, n + 1, 3)
        cu = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1).mean(0))]      # along u, mean over s
        cs = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1).mean(1))]      # along s, mean over u
        self.U_knots, self.Ucum = U, cu; self.S_knots, self.Scum = S, cs
        # end charts: plane coordinates (y, z) of the cap samples
        self.caps = {}
        for name, s0, s1 in (('tail', 0.0, self.s_t_end), ('nose', self.s_n_end, 1.0)):
            Sc = np.linspace(s0, s1, 260); Uc = np.linspace(0, 1, 721); A, B = np.meshgrid(Sc, Uc, indexing='ij')
            Pc = b.eval(A.ravel(), B.ravel()); su = np.c_[A.ravel(), B.ravel()]
            keep = (Pc[:, 0] <= self.x_cap_t + 0.15) if name == 'tail' else (Pc[:, 0] >= self.x_cap_n - 0.15)   # flat-projectable part only
            Pc, su = Pc[keep], su[keep]
            self.caps[name] = {'P': Pc, 'su': su, 'lo': Pc[:, 1:].min(0), 'hi': Pc[:, 1:].max(0)}
        # texel size: everything fits one square atlas
        p = pad
        capw = sum(c['hi'][0] - c['lo'][0] for c in self.caps.values()); caph = max(c['hi'][1] - c['lo'][1] for c in self.caps.values())
        self.t = max(cu[-1] / (N - 2 * p), (cs[-1] + caph) / (N - 4 * p), capw / (N - 4 * p))
        self.Wm, self.Hm = int(np.ceil(cu[-1] / self.t)), int(np.ceil(cs[-1] / self.t))
        self.main_rect = (p, p, self.Wm, self.Hm)                                         # x0, y0, w, h (pixels)
        x0, y0 = p, p + self.Hm + 2 * p
        for name in ('tail', 'nose'):
            c = self.caps[name]; w, h = np.ceil((c['hi'] - c['lo']) / self.t).astype(int)
            c['rect'] = (x0, y0, int(w), int(h)); x0 += int(w) + 2 * p

    # ---- forward: surface (s, u) / point -> atlas pixel (float, column x, row y) --------------------------------------
    def main_px(self, s, u):
        x0, y0, w, h = self.main_rect
        a = np.interp(u, self.U_knots, self.Ucum) / self.t
        # extrapolate s linearly past the chart ends (only the padding is reached)
        c = np.interp(s, self.S_knots, self.Scum)
        lo, hi = self.S_knots[[0, -1]]; d0 = (self.Scum[1] - self.Scum[0]) / (self.S_knots[1] - self.S_knots[0])
        d1 = (self.Scum[-1] - self.Scum[-2]) / (self.S_knots[-1] - self.S_knots[-2])
        c = np.where(s < lo, (s - lo) * d0, np.where(s > hi, self.Scum[-1] + (s - hi) * d1, c))
        return np.c_[x0 + a, y0 + (self.Scum[-1] - c) / self.t]                            # row 0 side = nose (like G3)

    def cap_px(self, name, P):
        c = self.caps[name]; x0, y0, w, h = c['rect']
        q = (np.asarray(P)[:, 1:] - c['lo']) / self.t
        return np.c_[x0 + q[:, 0], y0 + (h - q[:, 1])]                                    # z up = row up

    def chart_of_points(self, P):
        x = np.asarray(P)[:, 0]
        return np.where(x <= self.x_cap_t, 1, np.where(x >= self.x_cap_n, 2, 0))          # 0 main, 1 tail, 2 nose

    def pixel(self, s, u, P):
        """Atlas pixel for surface points, choosing each point's own chart."""
        ch = self.chart_of_points(P); out = self.main_px(s, u)
        for k, name in ((1, 'tail'), (2, 'nose')):
            m = ch == k
            if m.any(): out[m] = self.cap_px(name, P[m])
        return out

    # ---- mesh UVs ----------------------------------------------------------------------------------------------------
    def mesh_uv(self, V, F, st):
        """Chart per face (end chart only when all 3 corners are on that end panel), vertices duplicated on chart
        borders. Returns (src index per new vertex, new faces, uv (trimesh convention: v up))."""
        ch_v = self.chart_of_points(V); valid = (st[:, 0] >= 0) & (st[:, 1] >= 0)
        fc = np.zeros(len(F), int)
        for k in (1, 2): fc[(ch_v[F] == k).all(1)] = k
        key = F * 3 + fc[:, None]; uniq, inv = np.unique(key.ravel(), return_inverse=True)
        src = uniq // 3; chart = uniq % 3
        s, u = np.where(valid[src], st[src, 0], 0.5), np.where(valid[src], st[src, 1], 0.5)
        px = self.main_px(s, u)
        for k, name in ((1, 'tail'), (2, 'nose')):
            m = chart == k
            if m.any(): px[m] = self.cap_px(name, V[src[m]])
        uv = np.c_[px[:, 0] / self.N, 1 - px[:, 1] / self.N]
        uv[~valid[src]] = 0.0
        return src, inv.reshape(F.shape), uv

    # ---- inverse: atlas pixels -> surface (s, u) for painting ------------------------------------------------------
    def texel_su(self, rows, cols):
        """rows, cols: float pixel centres (same shape). Returns (s, u, used) - used marks texels inside a chart
        (others are padding/unused and get the nearest chart value)."""
        rows, cols = np.asarray(rows, float), np.asarray(cols, float)
        s = np.full(rows.shape, 0.5); u = np.full(rows.shape, 0.5); used = np.zeros(rows.shape, bool)
        x0, y0, w, h = self.main_rect; p = self.pad
        m = (cols >= x0 - p) & (cols < x0 + w + p) & (rows >= y0 - p) & (rows < y0 + h + p)
        if m.any():
            a = np.clip((cols[m] - x0) * self.t, 0, self.Ucum[-1]); c = np.clip(self.Scum[-1] - (rows[m] - y0) * self.t, 0, self.Scum[-1])
            u[m] = np.interp(a, self.Ucum, self.U_knots); s[m] = np.interp(c, self.Scum, self.S_knots)
            used[m] = (cols[m] >= x0) & (cols[m] < x0 + w) & (rows[m] >= y0) & (rows[m] < y0 + h)
        for name in ('tail', 'nose'):
            c = self.caps[name]; x0, y0, w, h = c['rect']
            m = (cols >= x0 - p) & (cols < x0 + w + p) & (rows >= y0 - p) & (rows < y0 + h + p)
            if not m.any(): continue
            yz = np.c_[c['lo'][0] + (cols[m] - x0) * self.t, c['lo'][1] + (h - (rows[m] - y0)) * self.t]
            if 'ip' not in c:
                from scipy.spatial import Delaunay, cKDTree
                from scipy.interpolate import LinearNDInterpolator
                Q, k = np.unique(np.round(c['P'][:, 1:], 5), axis=0, return_index=True)
                su = c['su'][k]; w = 2 * np.pi * su[:, 1]              # u is periodic: interpolate it as an angle
                c['ip'] = LinearNDInterpolator(Delaunay(Q), np.c_[su[:, 0], np.cos(w), np.sin(w)]); c['kd'] = cKDTree(c['P'][:, 1:])
            r3 = c['ip'](yz); r = np.c_[r3[:, 0], np.mod(np.arctan2(r3[:, 2], r3[:, 1]) / (2 * np.pi), 1.0)]
            bad = ~np.isfinite(r).all(1)
            if bad.any(): r[bad] = c['su'][c['kd'].query(yz[bad])[1]]
            r = self._refine(r, yz)
            s[m], u[m] = r[:, 0], r[:, 1]
            # inside the chart: on the end panel itself
            Pm = self.b.eval(r[:, 0], r[:, 1]); onp = self.chart_of_points(Pm) == (1 if name == 'tail' else 2)
            used[m] = ~bad & onp & (np.abs(Pm[:, 1:] - yz).max(1) < 2 * self.t)
        return s, u, used

    def _refine(self, r, yz, it=4, h=1e-5):
        """Gauss-Newton on (s, u) so the surface point lands exactly on the texel's (y, z)."""
        r = r.copy()
        for _ in range(it):
            f = self.b.eval(r[:, 0], r[:, 1])[:, 1:] - yz
            fs = (self.b.eval(np.clip(r[:, 0] + h, 0, 1), r[:, 1])[:, 1:] - self.b.eval(np.clip(r[:, 0] - h, 0, 1), r[:, 1])[:, 1:]) / (2 * h)
            fu = (self.b.eval(r[:, 0], np.mod(r[:, 1] + h, 1))[:, 1:] - self.b.eval(r[:, 0], np.mod(r[:, 1] - h, 1))[:, 1:]) / (2 * h)
            det = fs[:, 0] * fu[:, 1] - fs[:, 1] * fu[:, 0]; ok = np.abs(det) > 1e-9
            d_s = np.where(ok, (fu[:, 1] * f[:, 0] - fu[:, 0] * f[:, 1]) / np.where(ok, det, 1), 0)
            d_u = np.where(ok, (-fs[:, 1] * f[:, 0] + fs[:, 0] * f[:, 1]) / np.where(ok, det, 1), 0)
            step = np.clip(np.c_[d_s, d_u], -0.01, 0.01)
            r = np.c_[np.clip(r[:, 0] - step[:, 0], 0, 1), np.mod(r[:, 1] - step[:, 1], 1)]
        return r

    def describe(self):
        return {'atlas_px': self.N, 'texel_in': round(float(self.t), 4), 'main_rect_px': list(map(int, self.main_rect)),
                'tail_rect_px': list(map(int, self.caps['tail']['rect'])), 'nose_rect_px': list(map(int, self.caps['nose']['rect'])),
                'main_s_range': [round(self.s_lo, 4), round(self.s_hi, 4)], 'end_panel_split': 'points within 0.25 in (tail) or 0.1 in (nose) of the end plane'}


def checker_gate(b, L, n=500, R=None):
    """Texel shape over the painted body, measured from the layout itself: for surface points on every panel, the
    3D length of one texel step along the atlas rows and columns. Even mapping = square (aspect ~1), unsheared
    (angle ~90 deg), same size everywhere (scale near the median)."""
    rng = np.random.default_rng(1)
    s = rng.uniform(0.002, 0.998, n * 40); u = rng.uniform(0, 1, n * 40)
    P = b.eval(s, u); px = L.pixel(s, u, P)
    # step one texel along x and y in the atlas, back to the surface
    rows = {}
    def surf(cols, rws):
        ss, uu, used = L.texel_su(rws, cols); return b.eval(ss, uu), used
    P0, u0 = surf(px[:, 0], px[:, 1]); Px, ux = surf(px[:, 0] + 1, px[:, 1]); Py, uy = surf(px[:, 0], px[:, 1] + 1)
    ok = u0 & ux & uy
    if R is not None:                                 # paint only: skip glass, lamps, grilles, wheels-well cut-outs
        from . import build
        N = build.surface_normals(b, s, u)
        for k in ('windshield', 'side_glass', 'rear_glass', 'headlamp', 'driving_lamp', 'taillight', 'grille', 'rear_grille', 'nose_slot'):
            if k in R: ok &= R[k](P, N) >= 0.5
    a, c = Px - P0, Py - P0; la, lc = np.linalg.norm(a, axis=1), np.linalg.norm(c, axis=1)
    ok &= (la > 1e-6) & (lc > 1e-6)
    a, c, la, lc = a[ok], c[ok], la[ok], lc[ok]; ch = L.chart_of_points(P[ok])
    aspect = np.maximum(la, lc) / np.minimum(la, lc); ang = np.degrees(np.arccos(np.clip(np.abs((a * c).sum(1)) / (la * lc), 0, 1)))
    scale = np.sqrt(la * lc) / L.t
    for k, name in ((0, 'main'), (1, 'tail panel'), (2, 'nose face')):
        m = ch == k
        if not m.any(): continue
        rows[name] = {'samples': int(m.sum()), 'aspect_p50': round(float(np.median(aspect[m])), 3), 'aspect_p99': round(float(np.percentile(aspect[m], 99)), 3),
                      'angle_min_p1_deg': round(float(np.percentile(ang[m], 1)), 1), 'scale_p1': round(float(np.percentile(scale[m], 1)), 3),
                      'scale_p99': round(float(np.percentile(scale[m], 99)), 3)}
    passed = all(r['aspect_p99'] <= 1.7 and r['angle_min_p1_deg'] >= 55 and 0.6 <= r['scale_p1'] and r['scale_p99'] <= 1.6 for r in rows.values())
    return {'gate': 'checker test: even paint mapping on every panel (square, unsheared texels of one size; no stretch)', 'pass': bool(passed),
            'rows': rows, 'texel_in': round(float(L.t), 4),
            'limits': '99 % of painted texels on each chart: aspect <= 1.7, angle >= 55 deg (1st pct), size 0.6x-1.6x the atlas texel. G3 layout for comparison: aspect 2.06 median, 46.8 at the 99th pct (rays on the tail panel and nose face)'}
