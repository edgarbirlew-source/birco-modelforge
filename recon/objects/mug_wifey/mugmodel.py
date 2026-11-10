"""Parametric hand-thrown mug: rounded-square body (superellipse loft) + swept D-handle.

Units: millimetres. Frame: counter plane z=0, mug axis = z, handle on +x, lettering faces -y.
Everything here is generic for "mug-like" objects (R7): no photo pixels, only numbers.
"""
import numpy as np

# Shape parameter vector (fit from silhouettes). Defaults are starting guesses only.
SHAPE_KEYS = ['H', 'a', 'b', 'n', 'taper', 'bulge', 'rb',            # body
              'zt', 'zb', 'L', 'rc', 'hw', 'ht', 'lean', 'tk']      # handle
SHAPE0 = dict(H=110., a=44., b=44., n=3.2, taper=0.0, bulge=0.02, rb=8.,
              zt=88., zb=30., L=40., rc=12., hw=17., ht=12., lean=0.0, tk=0.0)
BOUNDS = dict(H=(70, 160), a=(30, 60), b=(30, 60), n=(2.0, 6.0), taper=(-0.25, 0.25), bulge=(-0.08, 0.12), rb=(2, 20),
              zt=(50, 140), zb=(10, 90), L=(20, 70), rc=(4, 40), hw=(8, 30), ht=(5, 24), lean=(-0.3, 0.3), tk=(-0.6, 0.6))
WALL = 6.0       # wall thickness, not observable in silhouettes -> fixed, reported as assumption
RIM_R = 3.0      # rim roundover radius (assumption)


def as_dict(v):
    return dict(zip(SHAPE_KEYS, map(float, v))) if not isinstance(v, dict) else v


def se_ring(a, b, n, th):
    c, s = np.cos(th), np.sin(th)
    return np.stack([a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)], -1)


def body_scale(p, z):
    """Radial scale of the outer wall at height z (taper, bulge, base fillet inset)."""
    H = p['H']; t = z / H
    s = 1 + p['taper'] * (t - 0.5) + p['bulge'] * np.sin(np.pi * t)
    rb = p['rb']; inset = np.where(z < rb, rb - np.sqrt(np.maximum(rb ** 2 - (rb - z) ** 2, 0)), 0.0)
    return s, inset


def body_outer_xy(p, z, th):
    s, inset = body_scale(p, np.atleast_1d(z))
    ring = se_ring(p['a'], p['b'], p['n'], th)
    r = np.linalg.norm(ring, axis=-1)
    k = (r * s[:, None] - inset[:, None]) / np.maximum(r, 1e-9)
    return ring[None] * k[..., None]


def _grid_faces(nz, nt, off=0, flip=False):
    i, j = np.meshgrid(np.arange(nz - 1), np.arange(nt), indexing='ij')
    a = off + i * nt + j; b = off + i * nt + (j + 1) % nt; c = a + nt; d = b + nt
    f = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([a, d, c], -1).reshape(-1, 3)])
    return f[:, ::-1] if flip else f


def body_mesh(p, nz=40, nt=96):
    p = as_dict(p); H = p['H']; th = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    # outer wall: dense near the base fillet
    zo = np.unique(np.concatenate([p['rb'] * (1 - np.cos(np.linspace(0, np.pi / 2, 8))), np.linspace(p['rb'], H - RIM_R, nz)]))
    out = body_outer_xy(p, zo, th)
    V = [np.concatenate([out, np.broadcast_to(zo[:, None, None], out.shape[:2] + (1,))], -1).reshape(-1, 3)]
    F = [_grid_faces(len(zo), nt)]
    # rim roundover: half-torus from outer wall to inner wall
    top = body_outer_xy(p, np.array([H - RIM_R]), th)[0]
    rr = np.linalg.norm(top, axis=-1, keepdims=True); u = top / rr
    phis = np.linspace(0, np.pi, 9)[1:]
    rim = [np.concatenate([top - u * (WALL / 2) * (1 - np.cos(ph)),
                           np.full((nt, 1), H - RIM_R + RIM_R * np.sin(ph))], -1) for ph in phis]
    V.append(np.concatenate(rim)); F.append(_grid_faces(len(phis) + 1, nt, off=(len(zo) - 1) * nt))
    # inner wall: offset inwards by WALL, down to inner floor at z = 8 mm
    zi = np.linspace(H - RIM_R, 10.0, nz)
    inner = body_outer_xy(p, zi, th); ri = np.linalg.norm(inner, axis=-1, keepdims=True)
    inner = inner * (ri - WALL) / ri
    base_inner = len(np.concatenate(V))
    V.append(np.concatenate([inner, np.broadcast_to(zi[:, None, None], inner.shape[:2] + (1,))], -1).reshape(-1, 3))
    # connect last rim ring to first inner ring
    F.append(_grid_faces(2, nt, off=base_inner - nt))
    F.append(_grid_faces(nz, nt, off=base_inner))
    # inner floor (slightly rounded into wall) and outer foot: fan caps
    last_in = base_inner + (nz - 1) * nt
    c_in = len(np.concatenate(V)); V.append(np.array([[0, 0, 8.0]]))
    j = np.arange(nt); F.append(np.stack([last_in + j, last_in + (j + 1) % nt, np.full(nt, c_in)], -1))
    c_out = c_in + 1; V.append(np.array([[0, 0, 0.0]]))
    F.append(np.stack([(j + 1) % nt, j, np.full(nt, c_out)], -1))
    return np.concatenate(V).astype(np.float64), np.concatenate(F).astype(np.int64)


def handle_path(p, m=64):
    """Rounded-rectangle D path in the xz plane, starting/ending 4 mm inside the body wall."""
    p = as_dict(p)
    zt, zb, rc = p['zt'], min(p['zb'], p['zt'] - 2 * p['rc'] - 2), p['rc']
    xt = body_outer_xy(p, np.array([zt]), np.array([0.0]))[0, 0, 0] - 4
    xb = body_outer_xy(p, np.array([zb]), np.array([0.0]))[0, 0, 0] - 4
    xo = max(xt, xb) + 4 + p['L']
    lean = p['lean']                                  # outer upright leans (top further out if >0)
    xo_t, xo_b = xo + lean * (zt - zb) / 2, xo - lean * (zt - zb) / 2
    corners = [(xt, zt), (xo_t, zt), (xo_b, zb), (xb, zb)]
    pts = []
    def seg(a, b, k):
        for t in np.linspace(0, 1, k, endpoint=False): pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    # fillet the two outer corners with radius rc
    P0, P1, P2, P3 = map(np.array, corners)
    d01 = (P1 - P0) / np.linalg.norm(P1 - P0); d12 = (P2 - P1) / np.linalg.norm(P2 - P1); d23 = (P3 - P2) / np.linalg.norm(P3 - P2)
    A1, B1 = P1 - d01 * rc, P1 + d12 * rc; A2, B2 = P2 - d12 * rc, P2 + d23 * rc
    seg(P0, A1, m // 4)
    for t in np.linspace(0, 1, m // 8, endpoint=False):     # quadratic bezier corner
        pts.append(tuple((1 - t) ** 2 * A1 + 2 * (1 - t) * t * P1 + t ** 2 * B1))
    seg(B1, A2, m // 4)
    for t in np.linspace(0, 1, m // 8, endpoint=False):
        pts.append(tuple((1 - t) ** 2 * A2 + 2 * (1 - t) * t * P2 + t ** 2 * B2))
    seg(B2, P3, m // 4); pts.append(tuple(P3))
    return np.array(pts)


def handle_mesh(p, m=64, k=24):
    p = as_dict(p); P = handle_path(p, m)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([T[:, 1], -T[:, 0]], -1)           # in-plane normal
    th = np.linspace(0, 2 * np.pi, k, endpoint=False)
    cs = se_ring(p['ht'] / 2, p['hw'] / 2, 4.0, th)  # rounded-rect section: (in-plane, y)
    # in-plane thickness tapers along the path: top bar x(1+tk) -> bottom bar x(1-tk)
    s = np.linspace(1 + p.get('tk', 0.0), 1 - p.get('tk', 0.0), len(P))[:, None]
    V = np.zeros((len(P), k, 3))
    V[..., 0] = P[:, None, 0] + N[:, None, 0] * cs[None, :, 0] * s
    V[..., 2] = P[:, None, 1] + N[:, None, 1] * cs[None, :, 0] * s
    V[..., 1] = cs[None, :, 1]
    V = V.reshape(-1, 3); F = _grid_faces(len(P), k, flip=True)
    # end caps
    j = np.arange(k); n0 = len(V); V = np.concatenate([V, P[[0, -1]][:, [0, 0, 1]] * [1, 0, 1]])
    F = np.concatenate([F, np.stack([(j + 1) % k, j, np.full(k, n0)], -1),
                        np.stack([(len(P) - 1) * k + j, (len(P) - 1) * k + (j + 1) % k, np.full(k, n0 + 1)], -1)])
    return V, F


def mug_mesh(p, lo=False):
    if lo:
        vb, fb = body_mesh(p, nz=16, nt=48); vh, fh = handle_mesh(p, m=40, k=12)
    else:
        vb, fb = body_mesh(p); vh, fh = handle_mesh(p)
    return np.concatenate([vb, vh]), np.concatenate([fb, fh + len(vb)])
