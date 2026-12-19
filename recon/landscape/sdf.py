"""Signed-distance modelling for natural forms (rocks, cliffs, caves, logs): build an SDF on a grid, mesh it with
marching cubes, simplify per LOD. A closed, watertight surface every time (no open shells, no poking pieces), and
arches, overhangs and hollows come for free. numpy + scikit-image + fast-simplification.
"""
import os, sys
import numpy as np
from skimage.measure import marching_cubes
import fast_simplification
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scenery'))
from scnlib import vnoise3, fbm  # noqa: E402  (same noise as the approved rocks v2)
from glbx import vertex_normals  # noqa: E402


# ------------------------------------------------------------------ primitives (p: (n,3))
def sphere(p, c, r): return np.linalg.norm(p - c, axis=1) - r


def ellipsoid(p, c, r):
    q = (p - c) / np.asarray(r, float); k0 = np.linalg.norm(q, axis=1); k1 = np.linalg.norm(q / np.asarray(r, float), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def box(p, c, h, r=0.0, R=None):
    q = p - c
    if R is not None: q = q @ np.asarray(R)
    q = np.abs(q) - (np.asarray(h, float) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def capsule(p, a, b, r):
    a, b = np.asarray(a, float), np.asarray(b, float); pa = p - a; ba = b - a
    h = np.clip(pa @ ba / (ba @ ba), 0, 1)
    rr = r(h) if callable(r) else r
    return np.linalg.norm(pa - h[:, None] * ba, axis=1) - rr


def cone_y(p, base, h, r0, r1):
    """tapered round column along +y from base (r0 at base, r1 at top)"""
    q = p - np.asarray(base, float); t = np.clip(q[:, 1] / h, 0, 1)
    rad = r0 + (r1 - r0) * t
    d_side = np.hypot(q[:, 0], q[:, 2]) - rad
    d_cap = np.maximum(-q[:, 1], q[:, 1] - h)
    return np.maximum(d_side * .85, d_cap)


def hex_prism_y(p, c, r, y0, y1):
    q = p - np.asarray(c, float); x, z = np.abs(q[:, 0]), np.abs(q[:, 2])
    d2 = np.maximum(x * .866025 + z * .5, z) - r
    return np.maximum(d2, np.maximum(y0 - p[:, 1], p[:, 1] - y1))


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k): return -smin(-a, -b, k)


def rot_y(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot(axis, a):
    axis = np.asarray(axis, float); axis = axis / np.linalg.norm(axis); x, y, z = axis; c, s = np.cos(a), np.sin(a); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def fracture(d, p, c, rng, n, depth, soft, ext):
    """cut n flat fracture planes into a shape (flat broken faces with slightly worn edges)"""
    for _ in range(n):
        th = rng.uniform(0, 2 * np.pi); ph = np.arccos(rng.uniform(-.75, .9))
        nn = np.array([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)])
        reach = np.abs(nn) @ np.asarray(ext, float)
        off = reach * (depth + rng.uniform(0, .18))
        d = smax(d, (p - c) @ nn - off, soft * reach)
    return d


# ------------------------------------------------------------------ meshing
def mesh_sdf(fn, lo, hi, step):
    """fn(points (n,3)) -> sdf; returns vertices (m,3), faces (k,3) (outward, counter-clockwise)"""
    lo = np.asarray(lo, float) - step * 2; hi = np.asarray(hi, float) + step * 2
    n = np.ceil((hi - lo) / step).astype(int) + 1
    xs = [lo[i] + np.arange(n[i]) * step for i in range(3)]
    X, Y, Z = np.meshgrid(*xs, indexing='ij')
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    out = np.empty(len(P))
    B = 400_000
    for i in range(0, len(P), B): out[i:i + B] = fn(P[i:i + B])
    vol = out.reshape(n)
    vol[0, :, :] = vol[-1, :, :] = vol[:, 0, :] = vol[:, -1, :] = vol[:, :, 0] = vol[:, :, -1] = abs(vol).max()  # closed at the box edges
    V, F, _, _ = marching_cubes(vol, 0.0, spacing=(step, step, step), allow_degenerate=False)
    V = V + lo
    # With negative SDF samples inside, scikit-image's default faces already wind outward.
    return V.astype(np.float64), F.astype(np.int64)


def simplify(V, F, tris):
    if len(F) <= tris: return V, F
    red = 1 - tris / len(F)
    V2, F2 = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int32), target_reduction=red, agg=7)
    return V2.astype(np.float64), F2.astype(np.int64)


def smooth(V, F, it=1, lam=.5):
    for _ in range(it):
        S = np.zeros_like(V); c = np.zeros(len(V))
        for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
            np.add.at(S, F[:, a], V[F[:, b]]); np.add.at(c, F[:, a], 1)
        V = V + (S / np.maximum(c, 1)[:, None] - V) * lam
    return V


def cavity(V, F, N, scale):
    """>0 in crevices, <0 on ridges (for darker cracks and worn light edges)"""
    S = np.zeros_like(V); c = np.zeros(len(V))
    for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
        np.add.at(S, F[:, a], V[F[:, b]]); np.add.at(c, F[:, a], 1)
    m = S / np.maximum(c, 1)[:, None]
    for _ in range(2):  # widen the neighbourhood
        S = np.zeros_like(V)
        for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)): np.add.at(S, F[:, a], m[F[:, b]])
        m = S / np.maximum(c, 1)[:, None]
    return np.clip(np.einsum('ij,ij->i', m - V, N) / scale, -1, 1)


def lods(fn, lo, hi, step, tris, smooth_it=1):
    """mesh once at grid step, simplify to each triangle budget; returns list of (V, F, N)"""
    V, F = mesh_sdf(fn, lo, hi, step)
    if smooth_it: V = smooth(V, F, smooth_it, .35)
    out = []
    for t in tris:
        v, f = simplify(V, F, t)
        if len(f) > t and out:
            # Dense slabs can stall when decimating directly from the marching-cubes mesh.
            # A verified higher LOD is a more stable starting point for the next budget.
            v, f = simplify(out[-1][0], out[-1][1], t)
        if len(f) > t:
            raise ValueError(f'LOD budget {t} reached only {len(f)} triangles')
        out.append((v, f, vertex_normals(v, f)))
    return out
