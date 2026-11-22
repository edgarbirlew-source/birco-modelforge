"""MF-KATHY2c3 acceptance (no renderings needed): recon.kathy.detail_fit finds a dark opening enclosed by body paint
in a side and a top view of a synthetic car and cuts it as a pocket of the assumed depth, mirrored on both sides,
without changing any front/side/plan outline cell. A bright hole (a lamp) and a large dark hole (glass) are left alone.
usage: python tests/kathy_detail_fit_test.py
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from recon.kathy import detail_fit as DF  # noqa: E402
from recon.kathy.hull_fit import symmetry_axis  # noqa: E402

V = 0.01
xs = np.arange(-0.9, 0.9 + 1e-9, V)
ys = np.arange(0.0, 1.2 + 1e-9, V)
zs = np.arange(-2.1, 2.1 + 1e-9, V)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
occ = (np.abs(X) <= 0.855) & (Y >= 0.145) & (Y <= 1.005) & (np.abs(Z) <= 2.005)   # half-voxel margins: exact grid
S = 100.0
W, H = 480, 160
BLUE, GREY = (200, 60, 20), (203, 203, 203)


def side_proj(slot, v, d):         # looking at the +X face: u = z, v from the ground up
    return lambda P: (W / 2 + S * P[..., 2], 140 - S * P[..., 1])


def top_proj(slot, v, d):          # looking down: u = z, v = -x
    return lambda P: (W / 2 + S * P[..., 2], 90 - S * P[..., 0])


def proj(slot, v, d):
    return top_proj(slot, v, d) if slot == '05_top' else side_proj(slot, v, d)


def paint(rect):
    im = np.zeros((H if rect != 'top' else 180, W, 3), np.uint8)
    im[:] = GREY
    return im


side = paint('side')
side[40:126, 40:441] = BLUE                       # body from y 0.14..1.0, z -2..2
side[60:100, 300:340] = (20, 20, 20)              # dark opening: y 0.4..0.8, z 0.6..1.0 -> side intake
side[60:100, 100:220] = (70, 70, 70)              # glass: too large (120 px wide... but area > limit) -> left alone
side[110:118, 60:80] = (240, 240, 240)            # lamp: bright -> left alone
top = np.zeros((180, W, 3), np.uint8)
top[:] = GREY
top[5:176, 40:441] = BLUE                         # x -0.85..0.85
top[30:50, 90:120] = (15, 15, 15)                 # vent at x 0.4..0.6, z -1.5..-1.2 (only this side drawn)
ims = {'03_left': side, '04_right': side, '05_top': top}
views = {k: {} for k in ims}

new, rep = DF.detail_fit(occ, (xs, ys, zs), views, ims, {}, proj)
pk = occ & ~new
assert rep['outline_cells_changed'] == {'front': 0, 'side': 0, 'plan': 0}, rep['outline_cells_changed']
assert len(rep['openings_found']['03_left']) == 1, rep['openings_found']['03_left']
assert len(rep['openings_found']['05_top']) == 1, rep['openings_found']['05_top']
mj = np.clip(np.round((-xs - xs[0]) / V).astype(int), 0, len(xs) - 1)
assert (pk == pk[mj]).all(), 'pockets not mirrored'
# side intake: at y 0.6, z 0.8 the +X surface moves in by the assumed depth
j, k = int(round((0.6 - ys[0]) / V)), int(round((0.8 - zs[0]) / V))
surf = xs[np.nonzero(new[:, j, k])[0].max()]
dep = 0.85 - surf
assert abs(dep - DF.DEPTH_ASSUMED['side_intake_m']) <= 0.015, 'side pocket depth %.3f' % dep
# glass region (z -1.4..-0.2) untouched
k2 = int(round((-0.8 - zs[0]) / V))
assert new[:, j, k2].sum() == occ[:, j, k2].sum(), 'glass was cut'
# top vent mirrored: x +0.5 and x -0.5 at z -1.35 both lowered by the vent depth
for x in (0.5, -0.5):
    i, k3 = int(round((x - xs[0]) / V)), int(round((-1.35 - zs[0]) / V))
    t = ys[np.nonzero(new[i, :, k3])[0].max()]
    assert abs((1.0 - t) - DF.DEPTH_ASSUMED['top_vent_m']) <= 0.015, 'top vent depth at x=%.1f: %.3f' % (x, 1.0 - t)
# the mirror axis of a symmetric image is its middle
sym = np.zeros((180, W, 3), np.uint8)
sym[:] = GREY
sym[20:160, 40:441] = BLUE
sym[40:60, 100:130] = (15, 15, 15)
sym[120:140, 100:130] = (15, 15, 15)
assert abs(symmetry_axis(sym, 0) - 89.5) <= 0.5, symmetry_axis(sym, 0)
print('kathy_detail_fit_test: OK', {'pocket_voxels': rep['pocket_voxels'], 'side_depth_m': round(float(dep), 3)})
