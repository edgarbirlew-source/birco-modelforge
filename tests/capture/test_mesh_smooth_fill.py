"""Scan finishing step (engine/gen3d/mesh_smooth_fill.py) on a synthetic slide: an open-bottomed shell with depth noise,
two gaps punched in the top, white flecks, a loose crumb, and a thin strap (a 4 mm tube arching over it).
Checks: gaps closed, the underside left open, crumb gone, flecks gone, strap kept, size kept, nothing moved far.
Needs numpy and scipy only. Run: python3 tests/capture/test_mesh_smooth_fill.py
"""
import os, sys, tempfile, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine', 'gen3d'))
import mesh_smooth_fill as msf
from capture_mesh import write_glb

rng = np.random.default_rng(1)


def grid(nu, nv, fn, wrap_u=False):
    u, v = np.meshgrid(np.linspace(0, 1, nu, endpoint=not wrap_u), np.linspace(0, 1, nv), indexing='ij')
    V = fn(u.ravel(), v.ravel()); F = []
    for i in range(nu if wrap_u else nu - 1):
        for j in range(nv - 1):
            a, b = i * nv + j, ((i + 1) % nu) * nv + j
            F += [[a, b, b + 1], [a, b + 1, a + 1]]
    return V, np.array(F)


# shell: upper half of an ellipsoid 200 x 40 x 90 mm (u = round, v = from the rim up to the top)
def shell(u, v):
    th, ph = 2 * np.pi * u, (1 - v) * np.pi / 2 * 0.98
    return np.c_[0.1 * np.cos(th) * np.cos(ph), 0.04 * np.sin(ph), 0.045 * np.sin(th) * np.cos(ph)]
Vs, Fs = grid(160, 40, shell, wrap_u=True)
# strap: 4 mm tube arching 25 mm over the shell's top, its feet inside the shell
def strap(u, v):   # u = round the tube, v = along it
    t = (v - 0.5) * np.pi * 0.8; c = np.c_[np.zeros_like(t), 0.02 + 0.045 * np.cos(t), 0.042 * np.sin(t)]
    a = 2 * np.pi * u
    return c + np.c_[0.004 * np.cos(a), 0.004 * np.sin(a) * np.cos(t), -0.004 * np.sin(a) * np.sin(t)]
Vt, Ft = grid(12, 60, strap, wrap_u=True)
V = np.r_[Vs, Vt]; F = np.r_[Fs, Ft + len(Vs)]
V = V + rng.normal(0, 0.0006, V.shape)                       # 0.6 mm depth noise
C = np.tile([0.92, 0.45, 0.55], (len(V), 1)); fl = rng.random(len(V)) < 0.01; C[fl] = 1.0
GAPS = (np.array([0.05, 0.035, 0.0]), np.array([-0.055, 0.033, 0.01]))
for c in GAPS:   # two 14 mm gaps in the top
    F = F[np.linalg.norm(V[F].mean(1) - c, axis=1) > 0.007]
n = len(V); V = np.r_[V, [0.16, 0, 0] + rng.normal(0, 0.002, (12, 3))]; C = np.r_[C, np.zeros((12, 3))]   # crumb
F = np.r_[F, np.c_[np.arange(n, n + 10), np.arange(n + 1, n + 11), np.arange(n + 2, n + 12)]]

D = tempfile.mkdtemp(prefix='mf-smooth-')
write_glb(D + '/in.glb', V, F, None, C * 255)
V0, F0, C0 = msf.read_glb(D + '/in.glb')
assert np.allclose(V0, V, atol=1e-6) and np.abs(C0 - C).max() < 0.01, 'GLB read back'
Vo, Fo, No, Co, rep = msf.smooth_fill(V0, F0, C0, log=lambda *a: None)
write_glb(D + '/out.glb', Vo, Fo, No, Co * 255)
print(rep)

assert rep['crumbs_removed']['pieces'] == 1 and Vo[:, 0].max() < 0.11, 'crumb removed'
loops = msf.boundary_loops(Fo)
for g in GAPS:
    assert not any(np.linalg.norm(Vo[l].mean(0) - g) < 0.015 for l in loops), 'gap at %s closed' % g
spans = sorted(float(np.ptp(Vo[l], 0).max()) for l in loops)
assert spans and spans[-1] > 0.15, 'the underside (rim, 200 mm across) is still open'
from scipy.spatial import cKDTree
top = cKDTree(Vo).query([[0, 0.069, 0]])[0]
assert top.max() < 0.003, 'strap top still there (%.1f mm)' % (top.max() * 1000)
mid = Vt.reshape(12, 60, 3).mean(0)                    # strap centre line
inner = cKDTree(Vo).query(mid[5:-5])[0]
assert (inner < 0.0065).all(), 'strap not shrunk or eaten (worst %.1f mm from its centre line)' % (inner.max() * 1000)
d0, d1 = np.ptp(V0[:n], 0), np.ptp(Vo, 0)
assert (np.abs(d1 - d0) / d0 < 0.04).all(), 'size kept: %s vs %s' % (d0, d1)
assert rep['smoothing']['moved_mm_p99'] < 3.0, 'nothing moved far'
assert rep['roughness_mm']['after'] < 0.5 * rep['roughness_mm']['before'], 'clearly smoother: %s' % rep['roughness_mm']
import json; gl = json.loads(open(D + '/out.glb', 'rb').read()[20:20 + int.from_bytes(open(D + '/out.glb', 'rb').read()[12:16], 'little')])
assert gl['materials'][0]['doubleSided'] is True, 'both sides of the skin show (no see-through from inside)'
lum = Co @ [0.2126, 0.7152, 0.0722]
assert (lum > 0.85).sum() == 0, 'white flecks gone'
assert np.abs(np.linalg.norm(No, axis=1) - 1).max() < 1e-3
op = rep['openings']
assert op['underside_open'] and op['underside_open_pct'] > 50 and op['underside_openings'] >= 1, 'the open underside is reported: %s' % op
# a closed underside (the turned-over capture filled it) is reported as closed
import trimesh
ball = trimesh.creation.icosphere(3, 0.1)
assert msf.openings(np.asarray(ball.vertices, float), np.asarray(ball.faces))['underside_open'] is False, 'a closed shape is not reported open'
print('ok: mesh_smooth_fill', D)
