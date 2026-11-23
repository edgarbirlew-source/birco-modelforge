"""MF-KATHY2e acceptance (no renderings needed): recon.kathy.hull_fit.lateral_lock puts X = 0 on each un-anchored
view's mirror axis and fits a lateral-only scale, so a view registered off-centre is pulled back onto its axis and a
view whose rendering is wider than its px_per_m says gets the right lateral scale.

Checks on the synthetic car of tests/kathy_hull_fit_test.py:
  * a +6 px lateral registration error is removed (offset 0) and every locked view's IoU >= 0.95 and above the
    off-centre IoU;
  * the front rendering stretched 4 % sideways about its axis is recovered as lateral scale 1.04 +- 0.01.
usage: python tests/kathy_lateral_lock_test.py
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from recon.kathy import hull_fit as HF  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kathy_hull_fit_test as T  # noqa: E402


def stretch_cols(m, cx, k):
    h, w = m.shape
    src = np.round(cx + (np.arange(w) - cx) / k).astype(int)
    ok = (src >= 0) & (src < w)
    out = np.zeros_like(m)
    out[:, ok] = m[:, src[ok]]
    return out


def main():
    occ, grid, views, masks, derived, _ = T.run(False)
    derived['mirror_axis_px'] = dict(derived['centre_px'])
    derived['register'] = {s: [1.0, 0.0, 0.0] for s in HF.LATERAL_INDEX}
    for slot, i in HF.LATERAL_INDEX.items():
        derived['register'][slot][i] = 6.0
    off = HF.reproject_iou(occ, grid, views, masks, derived, vox=0.02)
    dd, res = HF.lateral_lock(occ, grid, views, masks, derived, vox=0.02)
    for slot, i in HF.LATERAL_INDEX.items():
        reg = dd['register'][slot]
        assert reg[i] == 0.0, (slot, reg)
        assert abs(reg[3] - 1.0) <= 0.01, (slot, reg)
        assert res[slot][1] >= 0.95 and res[slot][1] > off[slot], (slot, res[slot], off[slot])

    masks2 = dict(masks)
    masks2['01_front'] = stretch_cols(masks['01_front'], derived['centre_px']['01_front'], 1.04)
    derived['register'] = {s: [1.0, 0.0, 0.0] for s in HF.LATERAL_INDEX}
    dd2, res2 = HF.lateral_lock(occ, grid, views, masks2, derived, vox=0.02)
    k = dd2['register']['01_front'][3]
    assert abs(k - 1.04) <= 0.01, k
    print('kathy_lateral_lock_test: OK', {s: r[1] for s, r in res.items()}, 'stretched front k', k)


if __name__ == '__main__':
    main()
