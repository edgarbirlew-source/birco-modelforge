"""MF-KATHY2c2 acceptance (no renderings needed): section_fit rounds a boxy outline hull toward the true rounded
solid without changing any of its three orthographic outlines.

Truth: a car-like solid with a rounded (superellipse n=2.5) cross-section, length 4.2 m, width 1.9 m, height 1.1 m.
Its outline hull (the largest solid with the same front, side and plan outlines) has boxy sections. section_fit must
(1) keep every front/side/plan outline cell (tolerance 1 %), (2) move the volume toward the truth by at least half the
hull's excess, (3) stay left-right symmetric.
usage: python tests/kathy_section_fit_test.py
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from recon.kathy.section_fit import section_fit  # noqa: E402

V = 0.02
xs = np.arange(-1.0, 1.0 + 1e-9, V)
ys = np.arange(0.0, 1.3 + 1e-9, V)
zs = np.arange(-2.2, 2.2 + 1e-9, V)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
L, W, H, FLOOR = 4.2, 1.9, 1.1, 0.12
taper = np.clip(1.0 - (np.abs(Z) / (L / 2)) ** 4, 0, 1)          # nose and tail narrow and drop
a = (W / 2) * (0.55 + 0.45 * taper)
top = FLOOR + (H - FLOOR) * (0.45 + 0.55 * taper)
b = 0.5 * (top - FLOOR)
yc = FLOOR + b
t = (Y - yc) / np.maximum(b, 1e-6)
truth = (np.abs(Z) <= L / 2) & (np.abs(X / a) ** 2.5 + np.abs(t) ** np.where(t > 0, 2.5, 6.0) <= 1.0)

pf, ps, pp = truth.any(2), truth.any(0), truth.any(1)
hull = pf[:, :, None] & ps[None, :, :] & pp[:, None, :]
assert (hull >= truth).all()

fit, rep = section_fit(hull, (xs, ys, zs), n_min=2.4, min_depth=1)   # voxel test: no mesh smoothing to guard
for name, before, after in (('front', pf, fit.any(2)), ('side', ps, fit.any(0)), ('plan', pp, fit.any(1))):
    lost = int((before & ~after).sum())
    assert lost <= 0.01 * before.sum(), '%s outline lost %d of %d cells' % (name, lost, before.sum())
vt, vh, vf = truth.sum(), hull.sum(), fit.sum()
assert vf >= 0.97 * vt, 'section fit cut into the true solid: %d vs %d' % (vf, vt)
assert (vh - vf) >= 0.5 * (vh - vt), 'not rounded enough: hull %d fit %d truth %d' % (vh, vf, vt)
assert (fit == fit[::-1]).all(), 'not symmetric'
print('kathy_section_fit_test: OK', {'truth': int(vt), 'hull': int(vh), 'fit': int(vf),
      'fill_before': rep['section_fill_mean_before'], 'fill_after': rep['section_fill_mean_after']})
