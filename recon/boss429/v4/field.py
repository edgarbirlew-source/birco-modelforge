"""Build a smooth 3D warp field that moves the v3 skin onto the photo build's surface (boss429 v4)."""
import sys, json; sys.path.insert(0, '/home/claude/b4/v4')
from common import *
from scipy.ndimage import gaussian_filter, map_coordinates
SRC = sys.argv[1] if len(sys.argv) > 1 else V3
OUT = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/b4/v4/field.npz'
SIG = [float(s) for s in (sys.argv[3] if len(sys.argv) > 3 else '0.12,0.07,0.045,0.03').split(',')]
p = photo(); WM = 0.059                         # photo wheel midpoint -> v3 wheel midpoint (0)
p.vertices[:, 1] -= WM
import os
TAU = int(os.environ.get('TAUBIN', '0'))
if TAU: trimesh.smoothing.filter_taubin(p, lamb=0.5, nu=-0.53, iterations=TAU); p.fix_normals()
AN = float(os.environ.get('ANISO', '1'))   # smoothing along the car (y) is AN times the cross-section smoothing
pq = trimesh.proximity.ProximityQuery(p)
P = parts(SRC)
skin = trimesh.util.concatenate([m for n, m in P.items() if n.startswith('body_shell') and 'floor' not in n])
X = skin.vertices; Nx = skin.vertex_normals
sel = np.arange(0, len(X), 3); X = X[sel]; Nx = Nx[sel]
W = [(0.745, 1.370, 0.32), (0.745, -1.373, 0.32)]
keep = Nx[:, 2] > -0.4
for wx, wy, wz in W: keep &= ~((np.hypot(X[:, 1] - wy, X[:, 2] - wz) < 0.37) & (np.abs(X[:, 0]) > 0.55))
keep &= ~((np.abs(X[:, 0]) < 0.45) & (X[:, 1] > 0.85) & (X[:, 1] < 1.85) & (Nx[:, 2] > 0.5))   # hood scoop: a separate part
X = X[keep]; Nx = Nx[keep]
X = np.vstack([X, X * [-1, 1, 1]]); Nx = np.vstack([Nx, Nx * [-1, 1, 1]])     # both sides: the field comes out symmetric
lo = np.array([-1.3, -2.9, -0.2]); h = 0.02; shp = np.ceil((np.array([1.3, 2.9, 1.6]) - lo) / h).astype(int) + 1
F = np.zeros((3,) + tuple(shp))
def sample(F, Q):
    g = ((Q - lo) / h).T
    return np.stack([map_coordinates(F[k], g, order=1, mode='nearest') for k in range(3)], 1)
INCH = 0.0254
for s in SIG:
    Y = X + sample(F, X)
    cp, d, tid = pq.on_surface(Y)
    ok = (np.einsum('ij,ij->i', Nx, p.face_normals[tid]) > 0.3) & (d < 0.20)
    R = (cp - Y); R[~ok] = 0
    # mirror the photo residual so both sides agree: average R at a point with R at its mirror
    n2 = len(X) // 2; Rm = R.copy(); Rm[:n2] = 0.5 * (R[:n2] + R[n2:] * [-1, 1, 1]); Rm[n2:] = Rm[:n2] * [-1, 1, 1]
    okm = ok[:n2] | ok[n2:]; okm = np.r_[okm, okm]
    gi = np.round((X - lo) / h).astype(int)
    acc = np.zeros((4,) + tuple(shp))
    for k in range(3): np.add.at(acc[k], tuple(gi.T), Rm[:, k] * okm)
    np.add.at(acc[3], tuple(gi.T), okm.astype(float))
    sg = (s / h, AN * s / h, s / h)
    B = [gaussian_filter(a, sg, mode='constant') for a in acc]
    den = B[3] + B[3].max() * 0.02
    for k in range(3): F[k] += B[k] / den
    print(f'sigma {s:.3f}: median {np.median(d)/INCH:.2f} in, p95 {np.percentile(d,95)/INCH:.2f} in, ok {ok.mean():.2f}', flush=True)
Y = X + sample(F, X); cp, d, _ = pq.on_surface(Y)
print(f'final: median {np.median(d)/INCH:.2f} in, p95 {np.percentile(d,95)/INCH:.2f} in')
np.savez(OUT, F=F.astype(np.float32), lo=lo, h=h, wm=WM)
