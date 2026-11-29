"""usage: python3 -m recon.pony.assemble <car> body.npz out.glb
Loads the sculpted body regions and adds the car's parts (recon/pony/parts_<car>.py), then exports the game GLB."""
import sys, importlib, numpy as np
from . import blib

car, npz, out = sys.argv[1], sys.argv[2], sys.argv[3]
B = importlib.import_module(f'recon.pony.body_{car}'); P = importlib.import_module(f'recon.pony.parts_{car}')
blib.setup(); P.materials()
d = np.load(npz, allow_pickle=True); L = B.SPEC['L']
for k, nm in enumerate(d['names']):
    V_, F_ = d[f'v_{k}'], np.asarray(d[f'f_{k}'])
    T_ = V_[F_]; A_ = 0.5 * np.linalg.norm(np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]), axis=1)
    F_, A_ = F_[A_ > 1e-8], A_[A_ > 1e-8]    # polish 2026-11-28: no zero-area slivers left by the decimation (orphan test)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    E_ = np.r_[F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]
    nc_, lab_ = connected_components(coo_matrix((np.ones(len(E_)), (E_[:, 0], E_[:, 1])), shape=(len(V_), len(V_))), directed=False)
    ca_ = np.bincount(lab_[F_[:, 0]], weights=A_, minlength=nc_)
    F_ = F_[ca_[lab_[F_[:, 0]]] >= 5e-3]     # and no loose crumbs under 50 cm2 (the orphan rule)
    blib.from_arrays('body' if nm == 'paint_gloss' else f'body_{nm}', V_, F_, str(nm), L, n=d[f'n_{k}'] if f'n_{k}' in d else None)
k_ = 0; import bmesh as _bm; from mathutils import Vector as _Vec
tb_ = _bm.new()
while f'trim_v_{k_}' in d:        # window trim on the exact glass outline (make_body cuts the skin on it)
    Pt, Nt = d[f'trim_v_{k_}'], d[f'trim_n_{k_}']; k_ += 1
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[Pt, Pt[:1]], axis=0), axis=1))]
    keep_ = [0]
    for i in range(1, len(Pt)):
        if seg[i] - seg[keep_[-1]] >= 0.015: keep_.append(i)      # 2026-11-29 (Edgar close-ups): 4 cm steps showed as kinked corners
    Q_, N_ = Pt[keep_], Nt[keep_]
    for _ in range(3):      # even out the loop so the tube does not dip in and out of the skin (dashes along the belt)
        # mf21 (Edgar's corner close-ups: glass poked out in a point below the trim): Taubin pairs (shrink then grow)
        # instead of plain averaging, which pulled every corner inward and left the cut's corner uncovered
        for f_ in (0.5, -0.53):
            Q_ = Q_ + f_ * (0.5 * (np.roll(Q_, 1, 0) + np.roll(Q_, -1, 0)) - Q_)
        N_ = 0.5 * N_ + 0.25 * (np.roll(N_, 1, 0) + np.roll(N_, -1, 0))
    N_ = N_ / np.maximum(np.linalg.norm(N_, axis=1, keepdims=True), 1e-9)
    Q_ = Q_ + N_ * 0.0036
    path = [(q[1], L / 2 - q[0], q[2]) for q in Q_]; path.append(path[0])
    blib.tube(tb_, path, 0.0075, 8, 0, caps=False)
if k_: blib.obj('trim_windows', tb_, ['trim_black_gloss'])
P.build(B)
blib.export(out); print('wrote', out)
