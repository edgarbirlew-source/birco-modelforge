"""G14 smooth base body: few controls, smooth by construction, any vehicle type.

The body is a star-shaped closed surface around a centre point. A ray direction is
    d(u, phi) = (A cos u, B sin u sin phi, C sin u cos phi),   u in [0, pi] (tail -> nose), phi in [0, pi] (top -> bottom)
and the surface point is  centre + exp(g(u, phi)) * d(u, phi). The log-scale field
    g(u, phi) = sum_m c_m(u) cos(m phi) * (1 if m == 0 else sin u)
uses a cubic B-spline in u (KU controls) for each cosine term (M + 1 terms). Cosines in phi make the left and right
halves mirror images and the centre line smooth; the sin u factor keeps the nose and tail tips single points.
With KU = 16 and M = 8 that is 144 numbers for the whole body: no lattice, so no short-wave wrinkles can form.
The base body for a vehicle type (types.json) is a few profile curves; it is turned into the same 144 numbers by a
least-squares fit, so every type starts from the same smooth family and the photo fit moves only those numbers.
"""
import json, os
import numpy as np, torch

T = torch.float64
HERE = os.path.dirname(__file__)


def bspline_basis(n_ctrl, t):
    """clamped cubic B-spline basis on [0, 1], n_ctrl controls, evaluated at t (array) -> (len(t), n_ctrl)"""
    k = 3; inner = np.linspace(0, 1, n_ctrl - k + 1); kn = np.r_[[0] * k, inner, [1] * k]
    t = np.clip(np.asarray(t, float), 0, 1 - 1e-12)
    B = np.zeros((len(t), len(kn) - 1))
    for i in range(len(kn) - 1): B[:, i] = (kn[i] <= t) & (t < kn[i + 1])
    for d in range(1, k + 1):
        Bn = np.zeros((len(t), len(kn) - 1 - d))
        for i in range(len(kn) - 1 - d):
            a = kn[i + d] - kn[i]; b = kn[i + d + 1] - kn[i + 1]
            if a > 0: Bn[:, i] += (t - kn[i]) / a * B[:, i]
            if b > 0: Bn[:, i] += (kn[i + d + 1] - t) / b * B[:, i + 1]
        B = Bn
    return B


class SmoothBody:
    def __init__(self, spec, KU=16, M=8, NU=181, NP=61, axis='x', centre=None, abc=None, regular=1):
        """axis 'x': the poles are the nose and tail tips (step 1). axis 'z': the poles are straight up and straight down
        (step 2 pieces: the lower body's poles sit under the cabin and under the floor, both hidden; the cabin's top pole
        is the middle of the roof). regular: term m gets the factor sin(u)^min(m, regular), so the surface stays smooth
        through a pole (1 keeps the step 1 surface)."""
        self.spec = spec; self.KU, self.M = KU, M; self.axis = axis
        L, W, H = spec['length'], spec['width'], spec['height']
        self.centre = np.array([0.0, 0.0, 0.45 * H]) if centre is None else np.asarray(centre, float)
        self.abc = np.array([L / 2, W / 2, 0.55 * H]) if abc is None else np.asarray(abc, float)
        # u spacing denser near the tips (nose and tail faces need resolution), phi uniform
        s = np.linspace(0, 1, NU); u = np.pi * (s - np.sin(2 * np.pi * s) / (2 * np.pi) * 0.6) if axis == 'x' else np.pi * s
        phi = np.linspace(0, np.pi, NP)
        self.u, self.phi = u, phi
        Bu = bspline_basis(KU, u / np.pi)                                   # (NU, KU)
        cm = np.stack([np.cos(m * phi) for m in range(M + 1)], 1)           # (NP, M+1)
        su = np.sin(u)
        # basis tensor: g[i, j] = sum_k sum_m C[k, m] Bu[i, k] cm[j, m] f_m(u_i)
        self.Bu = torch.tensor(Bu, dtype=T); self.cm = torch.tensor(cm, dtype=T)
        fm = np.ones((NU, M + 1))
        for m in range(1, M + 1): fm[:, m] = su ** min(m, regular)
        self.fm = torch.tensor(fm, dtype=T)
        A, B, C = self.abc
        U, P = np.meshgrid(u, phi, indexing='ij')
        if axis == 'x':
            D = np.stack([A * np.cos(U), B * np.sin(U) * np.sin(P), C * np.sin(U) * np.cos(P)], -1)  # (NU, NP, 3), y >= 0
        else:   # u from straight up (0) to straight down (pi), phi from the nose (0) round the left side to the tail (pi)
            D = np.stack([A * np.sin(U) * np.cos(P), B * np.sin(U) * np.sin(P), C * np.cos(U)], -1)
        self.D = torch.tensor(D, dtype=T)
        self.C = torch.zeros((KU, M + 1), dtype=T, requires_grad=True)
        self.F = self._faces(NU, NP)

    def _faces(self, NU, NP):
        """grid on the left half (y >= 0) and its mirror; the two halves share the centre-line rows phi = 0 and pi"""
        idx = np.arange(NU * NP).reshape(NU, NP); F = []
        for i in range(NU - 1):
            for j in range(NP - 1):
                a, b, c, d = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
                F += [[a, b, c], [a, c, d]]
        F = np.array(F)
        # mirror half: new vertices for interior phi columns (j = 1 .. NP-2); centre-line columns are shared
        mid = np.arange(NU * NP).reshape(NU, NP)
        self.mirror_src = mid[:, 1:-1].ravel(); off = NU * NP
        mmap = mid.copy(); mmap[:, 1:-1] = off + np.arange(NU * (NP - 2)).reshape(NU, NP - 2)
        Fm = mmap.ravel()[F][:, ::-1]
        F = np.concatenate([F, Fm])
        # tips: each tip row is one point repeated; drop the degenerate faces
        V = np.arange(NU * NP + NU * (NP - 2))
        tip = np.zeros(len(V), bool)
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        return F

    def g(self, C=None):
        C = self.C if C is None else C
        cu = self.Bu @ C                                                    # (NU, M+1)
        return (cu * self.fm) @ self.cm.T                                   # (NU, NP)

    def vertices(self, C=None):
        P = torch.tensor(self.centre, dtype=T) + torch.exp(self.g(C))[..., None] * self.D   # (NU, NP, 3)
        P = P.reshape(-1, 3)
        Pm = P[torch.as_tensor(self.mirror_src)] * torch.tensor([1.0, -1.0, 1.0], dtype=T)
        return torch.cat([P, Pm])

    def smooth(self):
        """bending of each cosine term along u, plus more weight on high phi orders (rounder sections)"""
        d2 = torch.diff(self.C, n=2, dim=0)
        wm = torch.tensor([1.0 + 0.25 * m * m for m in range(self.M + 1)], dtype=T)
        return ((d2 ** 2) * wm).mean() + ((self.C[:, 2:] ** 2) * wm[2:]).mean() * 0.02

    # ------------------------------------------------------------ base body for a vehicle type
    def from_type(self, vtype):
        """least-squares fit of the 144 numbers to the type's profile curves (types.json), sampled as ray distances"""
        P = json.load(open(os.path.join(HERE, 'types.json')))[vtype]
        L, W, H = self.spec['length'], self.spec['width'], self.spec['height']
        occ, axes = type_solid(P, L, W, H)
        target = ray_lengths(occ, axes, self.centre, self.D.numpy())          # (NU, NP) scale s along each ray
        return self.from_g(np.log(np.maximum(target, 0.05)))

    def from_g(self, g):
        """least-squares controls for a log-scale field g sampled on this body's (u, phi) grid"""
        # solve g = Bu C (cm * fm)^T in least squares (with a little bending penalty)
        NU, NP = g.shape; K = self.KU * (self.M + 1)
        Bu = self.Bu.numpy(); cm = self.cm.numpy(); fm = self.fm.numpy()
        Amat = np.einsum('ik,jm,im->ijkm', Bu, cm, fm).reshape(NU * NP, K)
        D2 = np.diff(np.eye(self.KU), 2, axis=0); R = np.kron(D2, np.eye(self.M + 1)) * 0.3
        sol, *_ = np.linalg.lstsq(np.vstack([Amat, R]), np.r_[g.ravel(), np.zeros(len(R))], rcond=None)
        with torch.no_grad(): self.C.copy_(torch.tensor(sol.reshape(self.KU, self.M + 1), dtype=T))
        return self


def type_solid(P, L, W, H, step=0.75):
    """voxel solid from the profile curves: lower body (rounded box, bottom -> belt) + greenhouse (belt -> top, tapering
    from the belt width to the roof width), stations interpolated along the length"""
    xs = np.arange(-L / 2 - 2, L / 2 + 2, step); ys = np.arange(0, W / 2 + 2, step); zs = np.arange(0, H + 2, step)
    t = (xs + L / 2) / L; inside_x = (t >= 0) & (t <= 1)
    f = {k: np.interp(np.clip(t, 0, 1), P['x'], P[k]) for k in ('top', 'belt', 'bottom', 'half_w', 'roof_w')}
    X, Y, Z = np.meshgrid(np.arange(len(xs)), ys, zs, indexing='ij')
    top = f['top'][X] * H; belt = np.minimum(f['belt'][X] * H, top); bot = f['bottom'][X] * H
    hw = f['half_w'][X] * W / 2; rw = f['roof_w'][X] * hw
    r = 0.12 * H   # corner rounding of the lower body
    lower = (Z >= bot) & (Z <= belt) & (Y <= hw - np.maximum(0, r - np.minimum(Z - bot, belt - Z)) * 0.6)
    a = np.clip((Z - belt) / np.maximum(top - belt, 1e-6), 0, 1)
    upper = (Z > belt) & (Z <= top) & (Y <= hw + (rw - hw) * a - 0.4 * r * a ** 4)
    occ = (lower | upper) & inside_x[X]
    return occ, (xs, ys, zs)


def ray_lengths(occ, axes, centre, D, smax=1.6, n=400):
    """scale s at which each ray centre + s d leaves the solid (last inside sample along the ray)"""
    xs, ys, zs = axes; step = xs[1] - xs[0]
    s = np.linspace(0.02, smax, n)
    P = centre + s[None, None, :, None] * D[:, :, None, :]                  # (NU, NP, n, 3)
    ix = np.round((P[..., 0] - xs[0]) / step).astype(int); iy = np.round((np.abs(P[..., 1]) - ys[0]) / step).astype(int)
    iz = np.round((P[..., 2] - zs[0]) / step).astype(int)
    ok = (ix >= 0) & (iy >= 0) & (iz >= 0) & (ix < len(xs)) & (iy < len(ys)) & (iz < len(zs))
    ins = np.zeros(ok.shape, bool); ins[ok] = occ[ix[ok], iy[ok], iz[ok]]
    last = np.where(ins.any(-1), n - 1 - np.argmax(ins[..., ::-1], -1), 0)
    return s[last]
