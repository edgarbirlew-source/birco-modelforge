"""quick overlap check of a fit (fit_mesh.npz + fit.json cameras) before building: per-photo in-frame overlap of the
fitted shape plus spec wheels against the body cut-out.

usage: python -m recon.g10.quick PHOTO_DIR MASK_DIR FIT_DIR
"""
import os, sys, json
import numpy as np
from ..g9 import geom as G, solve as SV, export as X


def run(photo_dir, mask_dir, fit_dir):
    z = np.load(os.path.join(fit_dir, 'fit_mesh.npz')); V, F = z['V'], z['F']
    Vs, Fs, off = [V], [F], len(V)
    for _, Vw, Fw, *_ in X.wheels(SV.SPEC, np.array([150, 150, 150])):
        Vs.append(Vw); Fs.append(Fw + off); off += len(Vw)
    V = np.concatenate(Vs); F = np.concatenate(Fs)
    cams = json.load(open(os.path.join(fit_dir, 'fit.json')))['cameras']; out = {}
    for n in sorted(cams):
        _, m = SV.load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0])
        uv, zz = G.project(np.asarray(cams[n]['cam']), V, size)
        out[n] = round(G.iou_in_frame(G.raster_mask_fast(uv, zz, F, size).astype(bool), m), 4)
        print(n, out[n], flush=True)
    print('min', min(out.values()), 'mean', round(float(np.mean(list(out.values()))), 4))


if __name__ == '__main__':
    run(*sys.argv[1:4])
