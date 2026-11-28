"""usage: python3 -m recon.pony.make_body <car> out.npz [step]
Builds the sculpted body of one car and writes the decimated, material-split surface for the Blender assembly."""
import os, sys, time, importlib, numpy as np
from .field import Grid, Pts
from .mesh import face_normals, taubin, smooth_borders, decimate_regions

car, out = sys.argv[1], sys.argv[2]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 0.011
M = importlib.import_module(f'recon.pony.body_{car}'); S = M.SPEC; t0 = time.time()
G = Grid(S['L'], S['W'], S['H'], step=step)
F = M.field(G).astype(np.float32)
v, f = G.mesh(F); print('mc', len(v), len(f), round(time.time() - t0, 1), 's')
v = taubin(v, f, it=6)
n = face_normals(v, f); c = v[f].mean(1)
mats = M.classify(c, n)
v = smooth_borders(v, f, mats, it=10)
parts = decimate_regions(v, f, mats, int(os.environ.get('MF_TRIS') or S.get('tris', 70000)))


def fld(P): return M.field(Pts(P[:, 0], P[:, 1], P[:, 2])).astype(float)


def grad(P, h=0.0015):
    g = np.zeros_like(P)
    for a in range(3):
        d = np.zeros(3); d[a] = h; g[:, a] = (fld(P + d) - fld(P - d)) / (2 * h)
    return g


def project(P):
    """pull vertices back onto the exact surface (decimation and smoothing leave them off it) and take the normal
    from the field gradient, so reflections run smooth however the triangles fall"""
    P = P.copy()
    for _ in range(3):
        F = fld(P); g = grad(P); gg = np.maximum((g * g).sum(1), 1e-6); st = np.clip(F / gg, -0.004, 0.004)
        P -= st[:, None] * g
    g = grad(P); n = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    return P, n


parts = [(nm, *project(vv), ff) for nm, vv, ff in parts]
np.savez_compressed(out, **{f'v_{k}': p[1] for k, p in enumerate(parts)}, **{f'n_{k}': p[2] for k, p in enumerate(parts)}, **{f'f_{k}': p[3] for k, p in enumerate(parts)},
                    names=np.array([p[0] for p in parts]))
print('regions', [(p[0], len(p[3])) for p in parts], 'total', sum(len(p[3]) for p in parts), round(time.time() - t0, 1), 's')
