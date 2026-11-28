"""Boss 429 v4 warp, structured: the photo build sets, at each length station y and height z, the body's half-width scale
sx(y,z), its height shift dz(y,z) and a fore-aft shift dy(y,z). Nothing depends on x except the width scaling, so a panel's
cross-section keeps its clean crowned shape and the field cannot copy the photo mesh's small lumps."""
import sys, os; sys.path.insert(0, '/home/claude/b4/v4')
from common import *
from scipy.ndimage import gaussian_filter, map_coordinates
SRC, OUT = sys.argv[1], sys.argv[2]
SIG = [tuple(float(a) for a in s.split('/')) for s in sys.argv[3].split(',')]     # each step: sigma_y/sigma_z in metres
p = photo(); WM = 0.059; p.vertices[:, 1] -= WM
TAU = int(os.environ.get('TAUBIN', '20'))
if TAU: trimesh.smoothing.filter_taubin(p, lamb=0.5, nu=-0.53, iterations=TAU); p.fix_normals()
pq = trimesh.proximity.ProximityQuery(p)
P = parts(SRC)
skin = trimesh.util.concatenate([m for n, m in P.items() if n.startswith('body_shell') and 'floor' not in n])
X = skin.vertices[::2]; Nx = skin.vertex_normals[::2]
keep = Nx[:, 2] > -0.4
for wy in (1.370, -1.373): keep &= ~((np.hypot(X[:, 1] - wy, X[:, 2] - 0.32) < 0.37) & (np.abs(X[:, 0]) > 0.55))
keep &= ~((np.abs(X[:, 0]) < 0.45) & (X[:, 1] > 0.85) & (X[:, 1] < 1.85) & (Nx[:, 2] > 0.5))   # hood scoop is its own part
X = X[keep]; Nx = Nx[keep]
lo2 = np.array([-2.9, -0.2]); h = 0.02; sh2 = np.ceil((np.array([2.9, 1.6]) - lo2) / h).astype(int) + 1
SX = np.zeros(sh2); DY = np.zeros(sh2); DZ = np.zeros(sh2)
def s2(A, Q): return map_coordinates(A, ((Q - lo2) / h).T, order=1, mode='nearest')
def disp(Q):
    yz = Q[:, 1:]; return np.c_[Q[:, 0] * s2(SX, yz), s2(DY, yz), s2(DZ, yz)]
INCH = 0.0254
gi = np.round((X[:, 1:] - lo2) / h).astype(int)
for sy, sz in SIG:
    Y = X + disp(X); cp, d, tid = pq.on_surface(Y)
    ok = (np.einsum('ij,ij->i', Nx, p.face_normals[tid]) > 0.3) & (d < 0.20)
    R = cp - Y
    # least squares per cell: x residual -> width scale (weight x^2), y residual only where the surface faces fore/aft
    wx = ok * Nx[:, 0] ** 2 * X[:, 0] ** 2; wy = ok * Nx[:, 1] ** 2; wz = ok * Nx[:, 2] ** 2
    def splat(v, w):
        a = np.zeros(sh2); b = np.zeros(sh2); np.add.at(a, tuple(gi.T), v * w); np.add.at(b, tuple(gi.T), w)
        g = (sy / h, sz / h); A = gaussian_filter(a, g); B = gaussian_filter(b, g); return A / (B + B.max() * 0.01)
    # project the residual on the normal so a sideways surface does not drag height and vice versa
    rn = np.einsum('ij,ij->i', R, Nx)
    SX += splat(rn * Nx[:, 0] / np.where(np.abs(X[:, 0]) > 0.05, X[:, 0], 1e9), wx / (Nx[:, 0] ** 2 + 1e-9) * Nx[:, 0] ** 2)
    DY += splat(rn * Nx[:, 1] / np.maximum(Nx[:, 1] ** 2, 1e-3) * (Nx[:, 1] ** 2 > 0.2), wy)
    DZ += splat(rn * Nx[:, 2] / np.maximum(Nx[:, 2] ** 2, 1e-3) * (Nx[:, 2] ** 2 > 0.2), wz)
    print(f'step {sy:.2f}/{sz:.2f}: median {np.median(d)/INCH:.2f} in, p95 {np.percentile(d,95)/INCH:.2f} in', flush=True)
Y = X + disp(X); cp, d, _ = pq.on_surface(Y); print(f'final: median {np.median(d)/INCH:.2f} in, p95 {np.percentile(d,95)/INCH:.2f} in')
lo = np.array([-1.3, -2.9, -0.2]); shp = np.ceil((np.array([1.3, 2.9, 1.6]) - lo) / h).astype(int) + 1
gx = lo[0] + h * np.arange(shp[0])
F = np.stack([gx[:, None, None] * SX[None], np.broadcast_to(DY[None], tuple(shp)), np.broadcast_to(DZ[None], tuple(shp))])
np.savez(OUT, F=F.astype(np.float32), lo=lo, h=h, wm=WM)
