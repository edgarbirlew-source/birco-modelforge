"""Teacup candy bucket: lathe (revolve) profile body + rim lip + pivot lugs + strap handle.

Units mm, z up, axis = z. Face decal centre at -y (front), handle pivots on +-x.
SIZE IS NOT MEASURED: there is no scale object in the photos. H_ASSUMED sets the overall height; every
other number is a ratio fitted from the photos. Replace H_ASSUMED once a scale reference exists.
"""
import numpy as np

H_ASSUMED = 190.0          # foot-to-rim height, mm (placeholder, unverified)
K = 22                     # profile samples, foot bottom -> rim top
ZS = np.linspace(0, 1, K)  # fractional heights


def default_profile():
    """Starting radii (fraction of H): flared foot, narrow neck, round-bottomed bowl flaring to rim."""
    z = ZS
    r = np.where(z < 0.22, 0.36 - (0.36 - 0.24) * (z / 0.22),                       # foot cone
                 0.24 + 0.24 * np.sqrt(np.clip((z - 0.22) / 0.30, 0, 1)) + 0.10 * np.clip((z - 0.52) / 0.48, 0, 1))
    return r


def lathe(r_frac, nt=128, H=H_ASSUMED):
    """Outer surface of revolution + flat bottom + open top (inside wall offset 2.5 mm)."""
    z = ZS * H; r = np.asarray(r_frac) * H
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    V = [np.stack([r[:, None] * c, r[:, None] * s, np.broadcast_to(z[:, None], (len(z), nt))], -1).reshape(-1, 3)]
    ri = np.maximum(r[::-1] - 2.5, 1.0); zi = z[::-1]
    V.append(np.stack([ri[:, None] * c, ri[:, None] * s, np.broadcast_to(zi[:, None], (len(z), nt))], -1).reshape(-1, 3))
    n = len(z)
    def grid(off, rows):
        i, j = np.meshgrid(np.arange(rows - 1), np.arange(nt), indexing='ij')
        a = off + i * nt + j; b = off + i * nt + (j + 1) % nt
        return np.concatenate([np.stack([a, b, b + nt], -1).reshape(-1, 3), np.stack([a, b + nt, a + nt], -1).reshape(-1, 3)])
    F = [grid(0, n), grid(n * nt, n)]
    # join outer top ring to inner top ring
    j = np.arange(nt); a = (n - 1) * nt + j; b = (n - 1) * nt + (j + 1) % nt; c2 = n * nt + j; d = n * nt + (j + 1) % nt
    F.append(np.concatenate([np.stack([a, b, d], -1), np.stack([a, d, c2], -1)]))
    # bottom caps
    V.append(np.array([[0, 0, 0.0], [0, 0, z[0] + 1.0]])); cb = 2 * n * nt
    F.append(np.stack([(j + 1) % nt, j, np.full(nt, cb)], -1))
    F.append(np.stack([2 * n * nt - nt + j, 2 * n * nt - nt + (j + 1) % nt, np.full(nt, cb + 1)], -1))
    return np.concatenate(V), np.concatenate(F)


def torus_ring(R, z, rmin, rmaj_scale=1.0, nt=128, k=12):
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False); ph = np.linspace(0, 2 * np.pi, k, endpoint=False)
    T, P = np.meshgrid(th, ph, indexing='ij')
    rr = R + rmin * np.cos(P)
    V = np.stack([rr * np.cos(T), rr * np.sin(T), z + rmin * 1.4 * np.sin(P)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nt), np.arange(k), indexing='ij')
    a = i * k + j; b = ((i + 1) % nt) * k + j; c = ((i + 1) % nt) * k + (j + 1) % k; d = i * k + (j + 1) % k
    F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
    return V, F


def handle_strap(r_frac, h_frac=0.62, width=16.0, thick=2.5, H=H_ASSUMED, m=60):
    """Flat bail strap: semi-ellipse in the xz plane from pivot (-R,top) over to (+R,top), rising h_frac*H."""
    R = r_frac[-1] * H + 3.0; zt = H - 6.0; hh = h_frac * H
    t = np.linspace(np.pi, 0, m)
    P = np.stack([R * np.cos(t), np.zeros(m), zt + hh * np.sin(t)], -1)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.cross(T, [0, 1.0, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True)
    Y = np.array([0, 1.0, 0])
    corners = [(-thick / 2, -width / 2), (thick / 2, -width / 2), (thick / 2, width / 2), (-thick / 2, width / 2)]
    V = np.concatenate([P + N * a + Y * b for a, b in corners])  # 4 rails of m points
    F = []
    for r in range(4):
        o0, o1 = r * m, ((r + 1) % 4) * m
        for i in range(m - 1):
            F += [[o0 + i, o1 + i, o1 + i + 1], [o0 + i, o1 + i + 1, o0 + i + 1]]
    return V, np.array(F)


def lugs(r_frac, H=H_ASSUMED):
    """Two small pivot bosses on the rim at +-x."""
    out_V, out_F = [], []
    R = r_frac[-1] * H
    for sx in (-1, 1):
        th = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        ring = np.stack([np.zeros(16), 7 * np.cos(th), H - 6 + 7 * np.sin(th)], -1)
        a = ring + [sx * (R - 1), 0, 0]; b = ring + [sx * (R + 6), 0, 0]
        o = sum(len(v) for v in out_V)
        V = np.concatenate([a, b, [[sx * (R + 6), 0, H - 6]]])
        F = []
        for i in range(16):
            j = (i + 1) % 16
            F += [[o + i, o + j, o + 16 + j], [o + i, o + 16 + j, o + 16 + i], [o + 16 + i, o + 16 + j, o + 32]]
        out_V.append(V); out_F.append(np.array(F))
    return np.concatenate(out_V), np.concatenate(out_F)


def foot_rim(r_frac, H=H_ASSUMED):
    return torus_ring(r_frac[0] * H - 1.5, 3.0, 3.0)   # broad yellow foot band (t1 close-up)


def top_rim(r_frac, H=H_ASSUMED):
    return torus_ring(r_frac[-1] * H + 0.5, H - 2.5, 4.0)   # broad lip, ~11 mm tall (t1 close-up)
