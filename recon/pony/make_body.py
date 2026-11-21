"""usage: python3 -m recon.pony.make_body <car> out.npz [step]
Builds the sculpted body of one car and writes the decimated, material-split surface for the Blender assembly."""
import sys, time, importlib, numpy as np
from .field import Grid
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
parts = decimate_regions(v, f, mats, S.get('tris', 70000))
np.savez_compressed(out, **{f'v_{k}': p[1] for k, p in enumerate(parts)}, **{f'f_{k}': p[2] for k, p in enumerate(parts)},
                    names=np.array([p[0] for p in parts]))
print('regions', [(p[0], len(p[2])) for p in parts], 'total', sum(len(p[2]) for p in parts), round(time.time() - t0, 1), 's')
