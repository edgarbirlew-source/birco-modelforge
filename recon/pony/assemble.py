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
P.build(B)
blib.export(out); print('wrote', out)
