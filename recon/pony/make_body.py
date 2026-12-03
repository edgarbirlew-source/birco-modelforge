"""usage: python3 -m recon.pony.make_body <car> out.npz [step]
Builds the sculpted body of one car and writes the decimated, material-split surface for the Blender assembly."""
import os, sys, time, importlib, numpy as np
from .field import Grid, Pts
from .mesh import face_normals, taubin, smooth_borders, decimate_regions, split_levelset, border_loops

car, out = sys.argv[1], sys.argv[2]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 0.011
M = importlib.import_module(f'recon.pony.body_{car}'); S = M.SPEC; t0 = time.time()
G = Grid(S['L'], S['W'], S['H'], step=step)
if os.environ.get('MF_SLAB'):       # 2026-12-03: field in slabs along the car, so fine steps fit in memory
    F = np.empty(G.U.shape, np.float32); n_ = int(os.environ['MF_SLAB'])
    for i0 in range(0, len(G.u), n_):
        F[i0:i0 + n_] = M.field(Pts(G.U[i0:i0 + n_], G.Y[i0:i0 + n_], G.Z[i0:i0 + n_]))
else:
    F = M.field(G).astype(np.float32)
v, f = G.mesh(F); print('mc', len(v), len(f), round(time.time() - t0, 1), 's')
v = taubin(v, f, it=int(os.environ.get('MF_TAUBIN') or S.get('taubin', 6)))
fixed = None
Bo = getattr(M, 'B', None)
if Bo is not None and Bo.K.get('exact_glass', True):   # 2026-11-28: cut the skin exactly on the window outlines (Edgar: trim misaligned)
    v, f, g_ = split_levelset(v, f, Bo.glass_level(v)); fixed = np.abs(g_) < 1e-12
if Bo is not None and Bo.K.get('exact_openings', False):   # 2026-11-29: same exact cut on grille, intake, lamp and vent outlines
    for li in range(len(Bo.opening_levels(v[:1]))):
        nv0 = len(v); v, f, go = split_levelset(v, f, Bo.opening_levels(v)[li])
        fixed = np.r_[fixed, np.zeros(len(v) - nv0, bool)] if fixed is not None else np.zeros(len(v), bool)
        fixed |= np.abs(go) < 1e-12
groups = None
if Bo is not None and Bo.K.get('crease_cut', False):    # 2026-11-28: triangle edges on the shoulder and side creases (crisp edges)
    for li in range(2):
        nv0 = len(v); v, f, gc = split_levelset(v, f, Bo.crease_levels(v)[li])
        fixed = np.r_[fixed, np.zeros(len(v) - nv0, bool)] if fixed is not None else np.zeros(len(v), bool)
        fixed |= np.abs(gc) < 1e-12
    groups = np.stack([l > 0 for l in Bo.crease_levels(v[f].mean(1))], 1).astype(int) @ (1 << np.arange(2))
n = face_normals(v, f); c = v[f].mean(1)
mats = M.classify(c, n)
v = smooth_borders(v, f, mats, it=10, fixed=fixed)
gm = mats if groups is None else np.array([f'{m}#{g}' if m in ('paint_gloss', 'carbon_charcoal') else m for m, g in zip(mats, groups)], dtype=object)
parts = decimate_regions(v, f, gm, int(os.environ.get('MF_TRIS') or S.get('tris', 70000)), S.get('region_w'))
mg = {}
for nm, vv, ff in parts:            # put the crease groups back together per material
    b = nm.split('#')[0]
    if b in mg: V0, F0 = mg[b]; mg[b] = (np.vstack([V0, vv]), np.vstack([F0, ff + len(V0)]))
    else: mg[b] = (vv, ff)
def _weld(vv, ff):
    _, first, inv = np.unique(np.round(vv / 1e-6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    ff = inv.reshape(-1)[ff]; ff = ff[(ff[:, 0] != ff[:, 1]) & (ff[:, 1] != ff[:, 2]) & (ff[:, 0] != ff[:, 2])]
    return vv[first], ff
parts = [(b, *_weld(vv, ff)) for b, (vv, ff) in mg.items()]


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
trims = []                       # window outlines: the glass region's border loops (the trim tube follows them exactly)
for nm, vv, nn, ff in parts:
    if nm == 'glass_tinted':
        trims = [(vv[l], nn[l]) for l in border_loops(vv, ff)]
np.savez_compressed(out, **{f'trim_v_{k}': t[0] for k, t in enumerate(trims)}, **{f'trim_n_{k}': t[1] for k, t in enumerate(trims)},
                    **{f'v_{k}': p[1] for k, p in enumerate(parts)}, **{f'n_{k}': p[2] for k, p in enumerate(parts)}, **{f'f_{k}': p[3] for k, p in enumerate(parts)},
                    names=np.array([p[0] for p in parts]))
print('regions', [(p[0], len(p[3])) for p in parts], 'total', sum(len(p[3]) for p in parts), round(time.time() - t0, 1), 's')
