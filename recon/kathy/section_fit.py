"""MF-KATHY2c2: section-shape fit for the outline hull (step 6b of the GT40 method).

The orthographic silhouette hull (recon.kathy.hull_fit) is the LARGEST solid that matches all six outlines, so its
cross-sections are boxy: every station is a rectangle clipped by the front/rear outline. A real body is rounded
(tumblehome over the cabin, rolled shoulders, rounded nose and tail). This step rounds each station's section with
a G7 smooth section curve and keeps only what the renderings still need:

  * Every connected part of a station's section (body, wing, mirror...) gets its own superellipse section curve
    |x/a|^n + |(y-yc)/b|^n <= 1, fitted to that part's extent. The upper half uses exponent n (fitted); the lower
    half keeps a flat-floor exponent (FLOOR_N), because the floor of a car is flat.
  * n is chosen per part, roundest first (N_STEPS), and accepted only if the six outlines stay explained: no cell of
    the front/rear projection (x, y), the side projection (y, z) or the plan projection (x, z) that the hull covers
    may become empty (front/rear cells must keep MIN_DEPTH stations of depth, else the mesh smoothing erases
    them; parts are found with one-voxel carve cracks closed), beyond a tolerance of TOL_CELLS cells per part. Cells are voxel cells (~1 px at Kathy's scale).
  * The result is still left-right symmetric (the curve is symmetric about x = 0 for parts that straddle it, and
    mirrored parts get mirrored curves because the hull is symmetric and parts are processed in mirror pairs).

What this cannot recover: anything the outlines do not show. Concave detail inside the outline (side intakes,
bonnet scoops, the wing's aerofoil camber) is invisible to silhouettes; it is carried by the texture bake (MF-KATHY2d)
and is reported here as not fitted. G7 rule: the renderings are the authority; nothing here invents a shape.
"""
import numpy as np

N_MIN = float(__import__('os').environ.get('MF_SECTION_NMIN', '3.4'))
N_STEPS_ALL = (2.0, 2.4, 2.8, 3.4, 4.2, 5.5, 8.0)
N_STEPS = tuple(n for n in N_STEPS_ALL if n >= N_MIN)   # roundest first; a box is n -> inf
FLOOR_N = 6.0
TOL_CELLS = 2
MIN_DEPTH = int(__import__('os').environ.get('MF_SECTION_MIN_DEPTH', '10'))   # stations that must keep covering a front/rear cell
MIN_PART_CELLS = 12
CLOSE_ITERS = 2
SIDE_DEPTH = int(__import__('os').environ.get('MF_SECTION_SIDE_DEPTH', '1'))   # side/plan cells: one voxel; a
# deeper rule keeps full-height fins at the section's outer edge, which the renderings do not show


def _curve(xx, yy, a, b, yc, n):
    t = (yy - yc) / b
    nn = np.where(t > 0, n, FLOOR_N)
    return (np.abs(xx / a) ** nn + np.abs(t) ** nn) <= 1.0 + 1e-9


def section_fit(occ, grid, n_min=None, min_depth=None):
    """Round every station's section. Returns (new occ, report dict). n_min: roundest exponent allowed (default
    N_MIN); min_depth: depth a front/side/plan cell keeps (default MIN_DEPTH)."""
    steps = tuple(n for n in N_STEPS_ALL if n >= (N_MIN if n_min is None else n_min))
    depth = MIN_DEPTH if min_depth is None else min_depth
    from scipy import ndimage
    xs, ys, zs = grid
    occ = occ.copy()
    front = occ.sum(2).astype(np.int32)      # (x, y): stations covering each front/rear cell
    # a cell kept by a one-voxel sliver is erased again by the mesh smoothing, so a front/rear cell must stay covered
    # by min(its hull depth, MIN_DEPTH) stations
    need = np.minimum(front, depth)
    nx, ny, nz = occ.shape
    X2, Y2 = np.meshgrid(xs, ys, indexing='ij')
    filled_before, filled_after, chosen = [], [], []
    viol_total = 0
    for k in range(nz):
        S = occ[:, :, k]
        if not S.any():
            continue
        # parts are found on the section with one-voxel cracks closed (the hull carries thin carve lines from
        # outline seams; a crack must not split the body into a core and thin outer slabs rounded on their own)
        lab, n = ndimage.label(ndimage.binary_closing(S, np.ones((3, 3), bool), iterations=CLOSE_ITERS) | S)
        if n == 0:
            continue
        new = S.copy()
        for p in range(1, n + 1):
            P = (lab == p) & S
            cnt = int(P.sum())
            if cnt < MIN_PART_CELLS:
                continue
            ix, iy = np.nonzero(P)
            x0, x1 = xs[ix.min()], xs[ix.max()]
            y0, y1 = ys[iy.min()], ys[iy.max()]
            straddles = x0 < 0 < x1
            if straddles:
                xc = 0.0
                a = max(abs(x0), abs(x1)) + 0.5 * (xs[1] - xs[0])
            else:
                xc = 0.5 * (x0 + x1)
                a = 0.5 * (x1 - x0) + 0.5 * (xs[1] - xs[0])
            b = 0.5 * (y1 - y0) + 0.5 * (ys[1] - ys[0])
            yc = 0.5 * (y0 + y1)
            rows_p = P.any(0)          # side cells (y) this part covers at this station
            cols_p = P.any(1)          # plan cells (x)
            rows_other = (new & ~P).any(0)
            cols_other = (new & ~P).any(1)
            # a mirror part (x < 0) uses the mirrored curve of its partner: same a, b, yc, n by construction of
            # the symmetric hull, so fitting it independently gives the same n.
            best = None
            for nexp in steps:
                keep = P & _curve(X2 - xc, Y2, a, b, yc, nexp)
                if not keep.any():
                    continue
                lost = P & ~keep
                v = 0
                # side (y) and plan (x) cells keep min(hull depth, SIDE_DEPTH) voxels at this station
                rows_left = keep.sum(0) + (new & ~P).sum(0)
                cols_left = keep.sum(1) + (new & ~P).sum(1)
                v += int((rows_p & (rows_left < np.minimum(S.sum(0), SIDE_DEPTH))).sum())
                v += int((cols_p & (cols_left < np.minimum(S.sum(1), SIDE_DEPTH))).sum())
                fl = front - lost
                v += int(((fl < need) & lost).sum())
                if v <= TOL_CELLS:
                    best = (nexp, keep, lost, v)
                    break
            filled_before.append(cnt / max(1, (np.ptp(ix) + 1) * (np.ptp(iy) + 1)))
            if best is None:
                chosen.append(None)
                filled_after.append(filled_before[-1])
                continue
            nexp, keep, lost, v = best
            viol_total += v
            front -= lost.astype(np.int32)
            new[P] = keep[P]
            chosen.append(nexp)
            filled_after.append(int(keep.sum()) / max(1, (np.ptp(ix) + 1) * (np.ptp(iy) + 1)))
        occ[:, :, k] = new
    occ = occ & occ[::-1] if np.allclose(xs, -xs[::-1], atol=1e-6) else occ
    ns = [c for c in chosen if c is not None]
    rep = {
        'method': 'per-station superellipse section curves (upper half fitted, flat floor n=%.1f), accepted only '
                  'if no front/side/plan outline cell empties (tolerance %d cells per part)' % (FLOOR_N, TOL_CELLS),
        'parts_fitted': len(ns), 'parts_left_boxy': len(chosen) - len(ns),
        'n_min': steps[0], 'min_depth': depth,
        'exponent_hist': {str(s): int(sum(1 for c in ns if c == s)) for s in steps},
        'section_fill_mean_before': round(float(np.mean(filled_before)), 4) if filled_before else None,
        'section_fill_mean_after': round(float(np.mean(filled_after)), 4) if filled_after else None,
        'outline_cells_given_up': int(viol_total),
        'not_fitted': 'concave detail inside the outline is not visible in any outline; side intakes and bonnet '
                      'vents are cut from the shading by recon.kathy.detail_fit (MF-KATHY2c3)',
    }
    return occ, rep
