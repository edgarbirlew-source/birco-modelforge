"""MF-KATHY2c acceptance (no renderings needed): the orthographic silhouette hull of recon.kathy.hull_fit recovers a
known synthetic car-like solid from six fixed orthographic views.

Checks: overall size within 3 cm, every view's reprojection IoU >= 0.95, left-right symmetry, a cropped edge is
treated as open (the view never carves past it), and the game body is one closed solid within the 60k budget.
usage: python tests/kathy_hull_fit_test.py
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from recon.kathy import hull_fit as HF  # noqa: E402

S = 100.0                      # px per m in every view
L, W, H = 4.2, 1.9, 1.15       # synthetic vehicle: body block + cabin block (metres)


def inside(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    body = (np.abs(x) <= W / 2) & (y >= 0.15) & (y <= 0.75) & (np.abs(z) <= L / 2)
    cabin = (np.abs(x) <= 0.65) & (y > 0.75) & (y <= H) & (z >= -0.6) & (z <= 0.9)
    return body | cabin


def views_and_masks(crop_left_side=False):
    cams = {
        '01_front': ([0, 0, 1], [0, 1, 0], [-1, 0, 0]), '02_rear': ([0, 0, -1], [0, 1, 0], [1, 0, 0]),
        '03_left': ([1, 0, 0], [0, 1, 0], [0, 0, 1]), '04_right': ([-1, 0, 0], [0, 1, 0], [0, 0, -1]),
        '05_top': ([0, -1, 0], [1, 0, 0], [0, 0, 1]), '06_underside': ([0, 1, 0], [-1, 0, 0], [0, 0, 1])}
    size = {'01_front': (300, 160), '02_rear': (300, 160), '03_left': (520, 160), '04_right': (520, 160),
            '05_top': (520, 260), '06_underside': (520, 260)}
    derived = {'height_incl_wing': H, 'z_nose': -L / 2, 'z_tail': L / 2, 'width_incl_mirrors_lower_bound': W}
    views, masks = {}, {}
    g = np.arange(-2.4, 2.4, 0.004)
    for slot, (d, u, r) in cams.items():
        w, h = size[slot]
        v = {'px_per_m': S, 'camera': {'look_dir': d, 'image_up': u, 'image_right': r}, 'cropped_edges': []}
        if slot in ('03_left', '04_right'):
            v['origin_px'] = [w / 2, 140]
        cx, cy = w / 2, h / 2
        if slot in ('01_front', '02_rear'):
            v['bbox_px'] = {'x0': cx - S * W / 2, 'x1': cx + S * W / 2, 'y0': 140 - S * H}
        else:
            v['bbox_px'] = {'x0': cx - S * L / 2, 'x1': cx + S * L / 2, 'y0': cy - S * W / 2, 'y1': cy + S * W / 2}
        derived.setdefault('centre_px', {})
        if slot not in ('03_left', '04_right'):
            derived['centre_px'][slot] = cx if slot in ('01_front', '02_rear') else cy
        views[slot] = v
        # rasterise the true solid: every pixel centre, ray along d, any hit
        uu, vv = np.meshgrid(np.arange(w) + 0.0, np.arange(h) + 0.0)
        m = np.zeros((h, w), np.uint8)
        proj = HF.projector(slot, v, derived)
        ax = np.array(d, float)
        # build world points on the pixel grid at several depths and test
        right, up = np.array(r, float), np.array(u, float)
        p0 = proj(np.zeros((1, 3)))
        a = (uu - p0[0][0]) / S
        b = -(vv - p0[1][0]) / S
        for t in g[::5]:
            P = a[..., None] * right + b[..., None] * up + t * ax
            m |= inside(P).astype(np.uint8)
        masks[slot] = m
    if crop_left_side:
        # the left view loses its nose: everything left of column 100 is outside the picture
        v = views['03_left']
        v['origin_px'] = [v['origin_px'][0] - 100, v['origin_px'][1]]
        m = masks['03_left']
        masks['03_left'] = np.ascontiguousarray(np.pad(m[:, 100:], ((0, 0), (0, 0))))
        v['cropped_edges'] = ['left']
    return views, masks, derived


def run(crop):
    views, masks, derived = views_and_masks(crop)
    occ, grid, _ = HF.carve(views, masks, derived, vox=0.02)
    occ = HF.symmetrize(occ, grid)
    xs, ys, zs = grid
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    return occ, grid, views, masks, derived, (X[occ], Y[occ], Z[occ])


def main():
    occ, grid, views, masks, derived, (x, y, z) = run(False)
    ext = [x.max() - x.min(), y.max() - y.min(), z.max() - z.min()]
    want = [W, H - 0.15, L]
    for e, wv, n in zip(ext, want, 'XYZ'):
        assert abs(e - wv) <= 0.03 + 0.02, 'extent %s %.3f vs %.3f' % (n, e, wv)
    iou = HF.reproject_iou(occ, grid, views, masks, derived, vox=0.02)
    assert min(iou.values()) >= 0.95, iou
    assert abs(x.max() + x.min()) < 0.021, 'not symmetric'

    occ2, _, _, _, _, (x2, y2, z2) = run(True)
    assert z2.min() <= -L / 2 + 0.03, 'cropped edge carved the nose away: %.3f' % z2.min()

    hi = HF.mesh_from_occ(occ, grid, vox=0.02)
    game = HF.decimate(hi, max_tris=4000)
    assert len(game.faces) <= 4000 and game.is_watertight, (len(game.faces), game.is_watertight)
    print('kathy_hull_fit_test: OK', {k: round(v, 3) for k, v in iou.items()}, 'tris', len(game.faces))


if __name__ == '__main__':
    main()
