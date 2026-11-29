# v21: lamp bezels (ring tubes swept round the lamp outlines) folded into little tabs at the sharp lamp ends, where the outline
# turns tighter than the tube radius. Rebuild each bezel from its centreline with the tube radius cut to 0.6x the local turn
# radius there (smoothly), 12 sides.   python3 fixbezel.py parts_in.npz parts_out.npz
import numpy as np, sys
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
P = dict(np.load(sys.argv[1]))
for k in [k[:-2] for k in P if k.startswith('bezel') and k.endswith('_V')]:
    V = P[k + '_V']; M = len(V) // 8; R8 = V.reshape(M, 8, 3); C = R8.mean(1)
    rad = np.linalg.norm(R8[:, 0] - C, axis=1).mean()
    N = (R8[:, 0] - C) / rad; B = (R8[:, 2] - C) / rad
    T = np.roll(C, -1, 0) - np.roll(C, 1, 0); ds = np.linalg.norm(T, axis=1) / 2; T /= np.linalg.norm(T, axis=1)[:, None]
    dT = np.linalg.norm(np.roll(T, -1, 0) - np.roll(T, 1, 0), axis=1) / 2; kap = dT / np.maximum(ds, 1e-9); Rc = 1 / np.maximum(kap, 1e-9)
    rr = np.minimum(rad, 0.6 * Rc); rr = minimum_filter1d(rr, 9, mode='wrap'); rr = gaussian_filter1d(rr, 3, mode='wrap'); rr = np.clip(rr, 0.35 * rad, rad)
    # centre stays on the surface side the same: keep the tube's bottom on the old bottom
    base = C - N * rad; Cn = base + N * rr[:, None]
    ns = 12; a = 2 * np.pi * np.arange(ns) / ns
    Vn = (Cn[:, None, :] + rr[:, None, None] * (np.cos(a)[None, :, None] * N[:, None, :] + np.sin(a)[None, :, None] * B[:, None, :])).reshape(-1, 3)
    Fl = []
    for i in range(M):
        for j in range(ns):
            a0, b0 = i * ns + j, i * ns + (j + 1) % ns; c0, d0 = ((i + 1) % M) * ns + j, ((i + 1) % M) * ns + (j + 1) % ns; Fl += [(a0, c0, d0), (a0, d0, b0)]
    Fl = np.array(Fl); fn = np.cross(Vn[Fl[:, 1]] - Vn[Fl[:, 0]], Vn[Fl[:, 2]] - Vn[Fl[:, 0]]); cc = Vn[Fl].mean(1) - Cn[np.arange(len(Fl)) // (2 * ns)]
    if np.einsum('ij,ij->i', fn, cc).mean() < 0: Fl = Fl[:, ::-1]
    P[k + '_V'] = Vn; P[k + '_F'] = Fl
    print(k, 'rad mm %.1f' % (rad * 1e3), 'tightest turn mm %.1f' % (Rc.min() * 1e3), 'thinned rings', int((rr < rad * 0.98).sum()))
np.savez(sys.argv[2], **P)
