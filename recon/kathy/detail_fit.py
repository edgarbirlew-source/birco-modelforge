"""MF-KATHY2c3: concave detail inside the outline (side intakes, bonnet vents) for the outline hull.

Silhouettes cannot show a recess, but Kathy's renderings shade it: a side intake or a bonnet vent is a dark opening
fully enclosed by body paint. This step finds those openings in the side and top renderings and cuts each one into
the hull as a shallow pocket, straight in from the visible surface along the view direction.

Detection (per view, G7 rule: the renderings are the authority for WHERE a recess is):
  * paint mask = saturated pixels of the body colour (hue of the paint, read from the largest saturated region);
  * candidates = holes in the paint mask (connected, not touching the image edge);
  * a candidate is a recess when it is dark (mean V <= DARK_V), its area is POCKET_AREA_PX, and its bbox is at most
    POCKET_MAX_PX on each side. Glass (the side window, the canopy) is larger and lighter and is left alone; small
    bright holes (lamps, badges) are left alone.
  * the region is eroded by RIM_PX so a rim of body stays round every pocket.

Depth (NOT visible in any view): ASSUMED per kind, see DEPTH_ASSUMED, and reported as assumed. The pocket is cut
from the outermost voxel of each column inward by that depth, never through the whole body (at least MIN_WALL_VOX
voxels stay behind it), so no outline changes. Any front/side/plan outline cell that a pocket would empty is put
back (the six outlines stay explained exactly as before).

Wing aerofoil: the side view IS the wing's section (the wing runs across the car), so the carve already cuts the
aerofoil profile from the side outline; this step measures it and reports it, it does not invent camber.

Left-right symmetric: openings found in the left and right views are mirrored onto both sides.
"""
import numpy as np

DARK_V = 62
POCKET_AREA_PX = (150, 2500)
POCKET_MAX_PX = 60
RIM_PX = 1
MIN_WALL_VOX = 6
DEPTH_ASSUMED = {'side_intake_m': 0.15, 'top_vent_m': 0.06}
PAINT_S_MIN, PAINT_V_MIN = 90, 60


def recess_regions(im):
    """Return (list of region masks (h, w) bool, list of stats dicts) for dark openings enclosed by body paint."""
    import cv2
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    sat = (hsv[..., 1] > PAINT_S_MIN) & (hsv[..., 2] > PAINT_V_MIN)
    if not sat.any():
        return [], []
    hue = int(np.median(hsv[..., 0][sat]))
    d = np.abs(hsv[..., 0].astype(int) - hue)
    d = np.minimum(d, 180 - d)
    paint = (sat & (d <= 20)).astype(np.uint8)
    paint = cv2.morphologyEx(paint, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(1 - paint, 4)
    h, w = paint.shape
    regions, stats = [], []
    for i in range(1, n):
        x, y, ww, hh, a = [int(t) for t in st[i]]
        if x == 0 or y == 0 or x + ww >= w or y + hh >= h:
            continue
        if not (POCKET_AREA_PX[0] <= a <= POCKET_AREA_PX[1]) or max(ww, hh) > POCKET_MAX_PX:
            continue
        m = lab == i
        v = float(hsv[..., 2][m].mean())
        if v > DARK_V:
            continue
        if RIM_PX:
            m = cv2.erode(m.astype(np.uint8), np.ones((2 * RIM_PX + 1,) * 2, np.uint8)) > 0
        if m.sum() < 20:
            continue
        regions.append(m)
        stats.append({'bbox_px': [x, y, ww, hh], 'area_px': a, 'mean_v': round(v, 1)})
    return regions, stats


def _columns(occ, grid, proj, region):
    """Boolean (nx, ny, nz) of voxels whose projection falls inside the region."""
    xs, ys, zs = grid
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    P = np.stack([X[occ], Y[occ], Z[occ]], -1)
    u, v = proj(P)
    h, w = region.shape
    ui, vi = np.round(u).astype(int), np.round(v).astype(int)
    k = (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h)
    hit = np.zeros(len(P), bool)
    hit[k] = region[vi[k], ui[k]]
    out = np.zeros(occ.shape, bool)
    out[occ] = hit
    return out


def _cut_from_surface(occ, cand, axis, sign, depth_vox):
    """Remove the outermost `depth_vox` occupied voxels (along axis, from the `sign` side) of every column that has a
    candidate voxel at its surface; a wall of at least MIN_WALL_VOX voxels stays."""
    o = np.moveaxis(occ, axis, -1)
    c = np.moveaxis(cand, axis, -1)
    if sign < 0:
        o, c = o[..., ::-1], c[..., ::-1]
    n = o.shape[-1]
    idx = np.arange(n)
    has = o.any(-1)
    last = np.where(has, n - 1 - np.argmax(o[..., ::-1], -1), -1)           # outermost occupied index
    first = np.where(has, np.argmax(o, -1), n)
    surf_c = np.take_along_axis(c, np.clip(last, 0, n - 1)[..., None], -1)[..., 0] & has
    thick = last - first + 1
    d = np.minimum(depth_vox, np.maximum(thick - MIN_WALL_VOX, 0))
    rm = surf_c[..., None] & (idx > (last - d)[..., None]) & (idx <= last[..., None]) & o
    if sign < 0:
        rm = rm[..., ::-1]
    return np.moveaxis(rm, -1, axis)


def detail_fit(occ, grid, views, ims, derived, projector):
    """Cut recess pockets. Returns (new occ, report)."""
    xs, ys, zs = grid
    vox = float(xs[1] - xs[0])
    occ = occ.copy()
    before = {'front': occ.any(2), 'side': occ.any(0), 'plan': occ.any(1)}
    removed = np.zeros(occ.shape, bool)
    mj = np.clip(np.round((-xs - xs[0]) / vox).astype(int), 0, len(xs) - 1)   # index of each column's mirror
    found = {}
    by_kind = {0: np.zeros(occ.shape, bool), 1: np.zeros(occ.shape, bool)}
    jobs = (('03_left', 0, 'side_intake_m'), ('04_right', 0, 'side_intake_m'), ('05_top', 1, 'top_vent_m'))
    for slot, axis, kind in jobs:
        regions, stats = recess_regions(ims[slot])
        found[slot] = stats
        proj = projector(slot, views[slot], derived)
        dv = int(round(DEPTH_ASSUMED[kind] / vox))
        for reg, stt in zip(regions, stats):
            cand = _columns(occ, grid, proj, reg)
            if axis == 0:
                cand = cand | cand[mj]               # mirror the opening onto the other side
                rm = _cut_from_surface(occ, cand, 0, +1, dv) | _cut_from_surface(occ, cand, 0, -1, dv)
            else:
                rm = _cut_from_surface(occ, cand, 1, +1, dv)
            removed |= rm
            by_kind[axis] |= rm
            X = np.nonzero(rm)
            stt['pocket_voxels'] = int(rm.sum())
            stt['candidate_voxels'] = int(cand.sum())
            if rm.any():
                stt['pocket_bounds_m'] = [[round(float(g[i].min()), 3), round(float(g[i].max()), 3)] for g, i in zip(grid, X)]
    removed = (removed | removed[mj]) & occ  # a pocket on one side is cut on the other side too (top vents)
    new = occ & ~removed
    # put back every voxel of an outline cell a pocket would empty (outlines stay exactly as the hull had them)
    restored = 0
    for name, ax in (('front', 2), ('side', 0), ('plan', 1)):
        lost = before[name] & ~new.any(ax)
        if lost.any():
            back = removed & np.expand_dims(lost, ax)
            back = (back | back[mj]) & removed
            restored += int(back.sum())
            new |= back
    pockets = occ & ~new
    rep = {
        'method': 'dark openings enclosed by body paint in the side and top renderings, cut as pockets from the '
                  'surface inward along the view direction; depth assumed; outlines kept',
        'depth_assumed_m': DEPTH_ASSUMED,
        'openings_found': found,
        'pocket_voxels': int(pockets.sum()), 'pocket_volume_m3': round(float(pockets.sum()) * vox ** 3, 4),
        'voxels_restored_for_outlines': restored,
        '_pockets': {'side': ((by_kind[0] | by_kind[0][mj]) & pockets, occ), 'top': ((by_kind[1] | by_kind[1][mj]) & pockets, occ)},
        'outline_cells_changed': {n: int((before[n] != new.any(a)).sum()) for n, a in (('front', 2), ('side', 0), ('plan', 1))},
    }
    return new, rep


def wing_section(mask_side, view, derived):
    """Measure the rear wing's aerofoil from the side outline: chord and max thickness (metres) of the part of the
    outline above the roof line behind the cabin. Reported only; the carve already uses this outline."""
    s = view['px_per_m']
    ox, oy = view['origin_px']
    h, w = mask_side.shape
    m = mask_side > 0
    # wing = rows above the highest body row at the car's rear third that is NOT the wing; take the top band of the
    # outline whose columns are disconnected from the body below (a gap row exists under them)
    best = None
    for c in range(w):
        col = np.nonzero(m[:, c])[0]
        if len(col) < 2:
            continue
        gaps = np.nonzero(np.diff(col) > 1)[0]
        if len(gaps) and col[gaps[0]] < oy - 0.9 * s:
            th = col[gaps[0]] - col[0] + 1
            best = best or []
            best.append((c, int(col[0]), int(th)))
    if not best:
        return {'found': False}
    cs = [b[0] for b in best]
    return {'found': True, 'length_along_car_m': round((max(cs) - min(cs) + 1) / s, 3),
            'tallest_column_m': round(max(b[2] for b in best) / s, 3),
            'top_y_m': round((oy - min(b[1] for b in best)) / s, 3),
            'note': 'rough: the part of the side outline standing clear of the body (wing with its endplate and '
                    'mounts); the carve already shapes the wing from this outline, nothing is invented'}
