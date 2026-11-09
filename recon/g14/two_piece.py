"""G14 step 2: the base body in two smooth swept pieces that meet at a crease.

Step 1 (one star-shaped surface) rang at sharp features and a richer star-shaped field went lumpy wherever the photo
outlines do not reach (the fit only sees outlines, and a Fourier field is free in between). Here each piece is a sweep:
a smooth cross-section moved along the length, and every number that shapes the section is a smooth curve along the
length (a cubic B-spline with K controls). A sweep cannot form a dimple or a bulge that is not in those few curves,
so the panels stay fair by construction.

Section at length station s (half, y >= 0; theta 0 = top centre, pi/2 = widest point, pi = bottom centre):
  upper half  y = w e |sin|^(2/nt) (1 - tumble |cos|^(2/nt)),  z = zw + (zt - zw) e |cos|^(2/nt) + crown (y / w e)^2 |cos|^(2/nt)
  lower half  y = w e |sin|^(2/nb),                             z = zw - (zw - zb) e |cos|^(2/nb)
  zt top, zb bottom, zw height of the widest point, w half width, nt / nb squareness of the top and bottom
  (2 = round, larger = boxier), tumble = how much the sides lean in towards the top, crown = how far the middle of the
  top's shoulders stand above (> 0) or below (< 0) the straight line from centre to edge, and peak does the same
  further outboard (fender peaks over the wheels, haunches).
  e(s) = (1 - |2 s - 1|^q)^(1/q) closes the ends; q (front and rear separately) is how blunt the nose and tail are.
Pieces
  lower   the body below the shoulder plus the hood and deck, the full length.
  cabin   the greenhouse over the cabin stations, its bottom buried in the lower body.
The visible body is the boolean union, so where the pieces cross (windscreen base, cabin sides on the shoulder) is a
sharp crease and each panel stays smooth. Both start from the vehicle type's profile curves (types.json): the same
code serves every type, nothing is GT40-only.
"""
import json, os
import numpy as np, torch
from .body import bspline_basis, HERE

T = torch.float64
CABIN_MIN = 0.15      # stations where the top rises this far (fraction of height) above the shoulder carry a cabin
SINK = 0.12           # the cabin reaches this far (fraction of height) below the shoulder, buried in the lower body
INSET = 0.92          # the cabin's base sits inboard of the shoulder (fraction of the half width)
CURVES = ('zt', 'zb', 'zw', 'w', 'nt', 'nb', 'tumble', 'crown', 'peak')


def grid_faces(NS, NT):
    """half grid (y >= 0) plus its mirror; the centre-line columns (theta 0 and pi) are shared"""
    idx = np.arange(NS * NT).reshape(NS, NT); F = []
    for i in range(NS - 1):
        for j in range(NT - 1):
            a, b, c, d = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
            F += [[a, b, c], [a, c, d]]
    F = np.array(F); src = idx[:, 1:-1].ravel()
    mmap = idx.copy(); mmap[:, 1:-1] = NS * NT + np.arange(NS * (NT - 2)).reshape(NS, NT - 2)
    F = np.concatenate([F, mmap.ravel()[F][:, ::-1]])
    return F, src


class Sweep:
    def __init__(self, x0, x1, K=12, NS=161, NT=61, J=0):
        self.x0, self.x1, self.K, self.NS, self.NT, self.J = x0, x1, K, NS, NT, J
        t = np.linspace(0, 1, NS); s = 0.5 - 0.5 * np.cos(np.pi * t)          # denser at the ends
        self.s = torch.tensor(s, dtype=T); self.B = torch.tensor(bspline_basis(K, s), dtype=T)
        th = np.linspace(0, np.pi, NT); self.c = torch.tensor(np.cos(th), dtype=T); self.sn = torch.tensor(np.sin(th), dtype=T)
        self.C = {k: torch.zeros(K, dtype=T, requires_grad=True) for k in CURVES}
        self.q = torch.tensor([3.0, 3.0], dtype=T, requires_grad=True)      # rear, front bluntness
        # step 4: a smooth offset of the section outline along its own outward direction, r(s, theta) =
        # sum_k sum_j R[k, j] B_k(s) cos(j theta): low orders only, so it bends the section (fender tops that run to the
        # nose, rounder lower corners) without adding ripples
        self.R = torch.zeros((K, J + 1), dtype=T, requires_grad=True)
        self.cj = torch.tensor(np.stack([np.cos(j * th) for j in range(J + 1)], 1), dtype=T)
        self.F, self.src = grid_faces(NS, NT)
        self.nv = NS * NT + len(self.src)

    @property
    def params(self): return list(self.C.values()) + [self.q] + ([self.R] if self.J else [])

    def set_curve(self, k, xs, vals):
        """least-squares controls for a curve given at stations xs (inches along the length)"""
        s = np.clip((np.asarray(xs) - self.x0) / (self.x1 - self.x0), 0, 1); Bm = bspline_basis(self.K, s)
        R = np.diff(np.eye(self.K), 2, axis=0) * 0.5
        sol, *_ = np.linalg.lstsq(np.vstack([Bm, R]), np.r_[vals, np.zeros(len(R))], rcond=None)
        with torch.no_grad(): self.C[k].copy_(torch.tensor(sol, dtype=T))

    def vertices(self):
        f = {k: self.B @ v for k, v in self.C.items()}
        q = torch.clamp(self.q, 1.5, 12.0); u = torch.abs(2 * self.s - 1)
        qq = torch.where(self.s > 0.5, q[1], q[0])
        e = torch.clamp(1 - u ** qq, min=0) ** (1 / qq)
        x = self.x0 + self.s * (self.x1 - self.x0)
        w = torch.clamp(f['w'], min=0.5) * e; zw = f['zw']
        nt = torch.clamp(f['nt'], 1.5, 12.0); nb = torch.clamp(f['nb'], 1.5, 12.0)
        c = self.c[None]; sn = self.sn[None]
        up = (c >= 0)
        pc_t = (c ** 2 + 1e-9) ** (1 / nt[:, None]); ps_t = (sn ** 2 + 1e-9) ** (1 / nt[:, None])
        pc_b = (c ** 2 + 1e-9) ** (1 / nb[:, None]); ps_b = (sn ** 2 + 1e-9) ** (1 / nb[:, None])
        yu = w[:, None] * ps_t * (1 - f['tumble'][:, None] * pc_t)
        zu = zw[:, None] + ((f['zt'] - zw) * e)[:, None] * pc_t + f['crown'][:, None] * e[:, None] * ps_t ** 2 * pc_t \
             + f['peak'][:, None] * e[:, None] * ps_t ** 6 * pc_t
        yl = w[:, None] * ps_b
        zl = zw[:, None] - ((zw - torch.minimum(f['zb'], zw - 0.5)) * e)[:, None] * pc_b
        # a section must not fold through itself: the top half stays above the widest point, the bottom half below
        live = (e > 0.05)[:, None]
        self._fold = (torch.relu(zw[:, None] + 0.3 * e[:, None] - zu) * up * live).pow(2).mean() * 100 \
                     + (torch.relu(zl - zw[:, None]) * (~up) * live).pow(2).mean() * 100
        y = torch.where(up, yu, yl); z = torch.where(up, zu, zl)
        if self.J:
            r = (self.B @ self.R) @ self.cj.T * e[:, None].clamp(min=0) ** 0.5          # (NS, NT)
            dy, dz = y, z - zw[:, None]; n = torch.sqrt(dy ** 2 + dz ** 2 + 1e-6)
            y = y + r * dy / n; z = z + r * dz / n
        P = torch.stack([x[:, None].expand_as(y), y, z], -1).reshape(-1, 3)
        Pm = P[torch.as_tensor(self.src)] * torch.tensor([1.0, -1.0, 1.0], dtype=T)
        return torch.cat([P, Pm])

    def smooth(self, H):
        """bending of every curve along the length (inches, scaled by the body height; shape exponents by their own size)"""
        r = 0
        for k, v in self.C.items():
            sc = 1.0 if k in ('nt', 'nb', 'tumble') else H
            r = r + (torch.diff(v, 2) / sc).pow(2).mean()
        if self.J:
            wj = torch.tensor([1.0 + j * j for j in range(self.J + 1)], dtype=T)
            r = r + ((torch.diff(self.R, 2, dim=0) / H).pow(2) * wj).mean() * 4 + ((self.R / H).pow(2) * wj).mean() * 0.5
        return r

    def state(self): return {k: v.detach().numpy() for k, v in self.C.items()} | {'q': self.q.detach().numpy(), 'R': self.R.detach().numpy()}

    def load(self, st):
        """a fit with a different number of controls along the length is resampled (control i sits at about i/(K-1) of
        the length on a clamped B-spline), so a finer body can start from a coarser fit"""
        def fit_len(a, n):
            a = np.asarray(a, float)
            if a.shape[0] == n: return a
            u0 = np.linspace(0, 1, a.shape[0]); u1 = np.linspace(0, 1, n)
            return np.stack([np.interp(u1, u0, c) for c in a.reshape(a.shape[0], -1).T], 1).reshape((n,) + a.shape[1:])
        with torch.no_grad():
            for k in self.C:
                if k in st: self.C[k].copy_(torch.tensor(fit_len(st[k], self.C[k].shape[0]), dtype=T))
            self.q.copy_(torch.tensor(st['q'], dtype=T))
            if 'R' in st:
                R = fit_len(st['R'], self.R.shape[0])
                if R.shape == tuple(self.R.shape): self.R.copy_(torch.tensor(R, dtype=T))


def profile(vtype, spec, n=400):
    P = json.load(open(os.path.join(HERE, 'types.json')))[vtype]
    L, W, H = spec['length'], spec['width'], spec['height']
    t = np.linspace(0, 1, n); f = {k: np.interp(t, P['x'], P[k]) for k in ('top', 'belt', 'bottom', 'half_w', 'roof_w')}
    return (t - 0.5) * L, f


class TwoPieceBody:
    def __init__(self, spec, vtype, K=12, Kc=10, NS=161, NT=61, J=0):
        self.spec, self.vtype = spec, vtype
        L, W, H = spec['length'], spec['width'], spec['height']
        x, f = profile(vtype, spec); cab = (f['top'] - f['belt']) > CABIN_MIN
        self.J = J; self.lower = Sweep(-L / 2, L / 2, K, NS, NT, J)
        cx0, cx1 = x[cab].min(), x[cab].max(); pad = 0.08 * (cx1 - cx0)
        self.cabin = Sweep(cx0 - pad, cx1 + pad, Kc, NS, NT)
        self.pieces = (self.lower, self.cabin); self.split = self.lower.nv
        self.F = np.concatenate([self.lower.F, self.cabin.F + self.split])
        self.piece_faces = (np.arange(len(self.lower.F)), np.arange(len(self.lower.F), len(self.F)))

    @property
    def params(self): return self.lower.params + self.cabin.params

    def vertices(self): return torch.cat([b.vertices() for b in self.pieces])

    def smooth(self): return sum(b.smooth(self.spec['height']) + getattr(b, '_fold', 0) for b in self.pieces) + self.inside()

    def inside(self, margin=0.5):
        """the cabin's base must stay inside the lower body's width (a cabin wider than the body is not a greenhouse,
        and where the two surfaces only touch the union is not a clean solid)"""
        lo, cb = self.lower, self.cabin
        xc = cb.x0 + cb.s * (cb.x1 - cb.x0); sl = ((xc - lo.x0) / (lo.x1 - lo.x0)).clamp(0, 1)
        Bl = torch.tensor(bspline_basis(lo.K, sl.detach().numpy()), dtype=T)
        q = torch.clamp(lo.q, 1.5, 12.0); u = torch.abs(2 * sl - 1); qq = torch.where(sl > 0.5, q[1], q[0])
        wl = torch.clamp(Bl @ lo.C['w'], min=0.5) * torch.clamp(1 - u ** qq, min=0) ** (1 / qq)
        qc = torch.clamp(cb.q, 1.5, 12.0); uc = torch.abs(2 * cb.s - 1); qqc = torch.where(cb.s > 0.5, qc[1], qc[0])
        wc = torch.clamp(cb.B @ cb.C['w'], min=0.5) * torch.clamp(1 - uc ** qqc, min=0) ** (1 / qqc)
        return torch.relu(wc - (wl - margin)).pow(2).mean()

    def from_type(self):
        L, W, H = self.spec['length'], self.spec['width'], self.spec['height']
        x, f = profile(self.vtype, self.spec)
        top, belt, bot, hw = f['top'] * H, f['belt'] * H, f['bottom'] * H, f['half_w'] * W / 2; rw = f['roof_w'] * hw
        lo, cb = self.lower, self.cabin
        zt = np.minimum(top, belt + CABIN_MIN * H)
        for k, v in (('zt', zt), ('zb', bot), ('zw', bot + 0.6 * (np.minimum(belt, zt) - bot)), ('w', hw),
                     ('nt', np.full_like(x, 3.0)), ('nb', np.full_like(x, 4.0)), ('tumble', np.full_like(x, 0.05)), ('crown', np.zeros_like(x)), ('peak', np.zeros_like(x))):
            lo.set_curve(k, x, v)
        m = (x >= cb.x0) & (x <= cb.x1); xc = x[m]
        base = INSET * hw[m]
        for k, v in (('zt', top[m]), ('zb', belt[m] - SINK * H - 2.0), ('zw', belt[m] - SINK * H), ('w', base),
                     ('nt', np.full_like(xc, 3.0)), ('nb', np.full_like(xc, 2.0)), ('tumble', np.clip(1 - rw[m] / base, 0, 0.8)),
                     ('crown', np.zeros_like(xc)), ('peak', np.zeros_like(xc))):
            cb.set_curve(k, xc, v)
        with torch.no_grad(): lo.q.copy_(torch.tensor([3.0, 3.0], dtype=T)); cb.q.copy_(torch.tensor([6.0, 6.0], dtype=T))
        return self

    def resampled(self, NS, NT):
        b = TwoPieceBody(self.spec, self.vtype, self.lower.K, self.cabin.K, NS, NT, self.J)
        b.lower.load(self.lower.state()); b.cabin.load(self.cabin.state()); return b

    def save(self, path, V, F):
        st = {f'lower_{k}': v for k, v in self.lower.state().items()} | {f'cabin_{k}': v for k, v in self.cabin.state().items()}
        np.savez_compressed(path, V=V, F=F, vtype=self.vtype, K=self.lower.K, Kc=self.cabin.K, **st)

    def load(self, z):
        self.lower.load({k[6:]: z[k] for k in z.files if k.startswith('lower_')})
        self.cabin.load({k[6:]: z[k] for k in z.files if k.startswith('cabin_')})


def union(Vs, Fs):
    """boolean union of the welded pieces (manifold3d): the crease where they meet is exact, nothing buried is kept"""
    import manifold3d as M3
    from .fit import weld
    out = None
    for V, F in zip(Vs, Fs):
        V, F = weld(V, F)
        m = M3.Manifold(M3.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32)))
        out = m if out is None else out + m
    mm = out.to_mesh()
    return np.asarray(mm.vert_properties[:, :3], float), np.asarray(mm.tri_verts, np.int64)
