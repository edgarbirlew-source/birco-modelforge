"""quick per-photo outline overlap of a fit (body + spec wheels) against the cut-outs (fitted photos only)"""
import sys, json, numpy as np
from ..g9 import geom as G, solve as SV, export as X
SPEC = SV.SPEC


def run(photo_dir, mask_dir, fit_dir):
    z = np.load(fit_dir + '/fit_mesh.npz'); V, F = z['V'], z['F']; cams = json.load(open(fit_dir + '/fit.json'))['cameras']
    Vs, Fs, off = [V], [F], len(V)
    for _, Vw, Fw, *_ in X.wheels(SPEC, np.array([0, 0, 0])): Vs.append(Vw); Fs.append(Fw + off); off += len(Vw)
    V = np.concatenate(Vs); F = np.concatenate(Fs); out = {}
    for n, c in sorted(cams.items()):
        _, m = SV.load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0])
        uv, zz = G.project(np.asarray(c['cam'] if isinstance(c, dict) else c, float), V, size)
        sil = G.raster_mask_fast(uv, zz, F, size) > 0
        out[n] = round(float(G.iou_in_frame(sil, m)), 4)
    return out


if __name__ == '__main__':
    r = run(*sys.argv[1:4]); print(json.dumps(r)); print('min', min(r.values()), 'mean', round(float(np.mean(list(r.values()))), 4))
