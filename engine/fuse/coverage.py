"""Stage 2 of the C10 fuse pipeline: coverage of the (fitted) AI surface by the hand-built parts.

At least 50,000 points are sampled evenly on the AI surface. A point farther than GAP_MM from every hand-built part is a
gap. Gap points are clustered (6 cm links) and each cluster is named by its two nearest parts (the pair whose joint is
open). Points near the wheels/tyres are excluded (the AI tyres are replaced, never used), and so are points whose nearest
part is window glass or a grille opening, and the underbody (open on the real truck: frame rails and axles;
the AI mesh closes it with a blob) - all intentional openings.

usage: python -m engine.fuse.coverage AI_FITTED.glb CANDIDATE.glb OUT.json [heat.ply]
"""
import sys, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
sys.path.insert(0, '.')
from engine.apprentice import geom

GAP_MM = 10.0
N = 60000
SKIP = ('wheel_',)
MOUNT = ('mirror_', 'step_', 'bumper_F_1', 'bumper_F_2', 'bumper_F_3', 'light_cab', 'antenna', 'wiper_', 'underside',
         'well_liner', 'exhaust', 'camper_shell', 'shell_glass')
OPENING = ('grille_1', 'grille_2', 'grille_8', 'grille_9', 'grille_10')


def nearest_parts(parts, Q):
    names, best, second, bn, sn = [], np.full(len(Q), np.inf), np.full(len(Q), np.inf), np.full(len(Q), -1), np.full(len(Q), -1)
    for i, (n, p) in enumerate(parts.items()):
        names.append(n); m = p.welded
        if len(m.faces) == 0: continue
        bb = m.bounds; pad = 0.25
        sel = np.all((Q > bb[0] - pad) & (Q < bb[1] + pad), axis=1)
        if not sel.any(): continue
        _, d, _ = trimesh.proximity.closest_point(m, Q[sel])
        idx = np.where(sel)[0]
        better = d < best[idx]
        sec_upd = ~better & (d < second[idx])
        second[idx[better]] = best[idx[better]]; sn[idx[better]] = bn[idx[better]]
        best[idx[better]] = d[better]; bn[idx[better]] = i
        second[idx[sec_upd]] = d[sec_upd]; sn[idx[sec_upd]] = i
    return names, best, bn, second, sn


def run(ai_p, cand_p, out_p, heat_p=None):
    ai = trimesh.load(ai_p, force='mesh')
    parts, _ = geom.load(cand_p)
    Q, fi = trimesh.sample.sample_surface_even(ai, N, seed=7)
    if len(Q) < 50000:
        Q2, f2 = trimesh.sample.sample_surface(ai, 50000 - len(Q) + 1000, seed=8); Q = np.vstack([Q, Q2]); fi = np.r_[fi, f2]
    names, d, bn, d2, sn = nearest_parts(parts, Q)
    nm = np.array(names + ['none'])
    near = nm[bn]
    wheel = np.array([n.startswith(SKIP) for n in near])
    # also skip points inside the tyre envelope (radius 0.42 m around each axle)
    for zc in (0.0, 4.375):
        r = np.hypot(Q[:, 1], Q[:, 2] - zc); wheel |= r < 0.45
    opening = np.array([n.startswith(OPENING) or 'glass' in n for n in near])
    # the underbody is open on the real truck (frame rails, axles); the AI mesh closes it with a blob: not a gap
    fn = ai.face_normals[fi]
    under = (fn[:, 1] < -0.3) & (Q[:, 1] < 0.6) | (Q[:, 1] < 0.12)
    opening |= under
    dm = 1000 * d
    # mounts (mirrors, step bars, bull bar, cab lights, wipers, antenna) are open on the truck between the part and
    # the body; the AI mesh fills that space. Those points belong to the mount check (no floating parts), not here.
    mount = np.array([a.startswith(MOUNT) or b.startswith(MOUNT) for a, b in zip(near, nm[sn])])
    opening |= mount
    gap = (dm > GAP_MM) & ~wheel & ~opening
    res = dict(points=int(len(Q)), excluded_wheels=int(wheel.sum()), excluded_openings=int(opening.sum()),
               gap_threshold_mm=GAP_MM, gap_points=int(gap.sum()),
               distance_mm=dict(median=round(float(np.median(dm[~wheel])), 1), p90=round(float(np.percentile(dm[~wheel], 90)), 1)))
    G = np.where(gap)[0]; clusters = []
    if len(G):
        pairs = cKDTree(Q[G]).query_pairs(0.06, output_type='ndarray')
        A = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(G), len(G)))
        nc, lab = connected_components(A, directed=False)
        for c in range(nc):
            idx = G[lab == c]
            a, b = near[idx], nm[sn[idx]]
            pair = sorted([max(set(a), key=list(a).count), max(set(b), key=list(b).count)])
            clusters.append(dict(pair=pair, points=int(len(idx)), area_cm2=round(len(idx) * ai.area / len(Q) * 1e4, 1),
                                 max_mm=round(float(dm[idx].max()), 1), centre=np.round(Q[idx].mean(0), 3).tolist()))
    clusters.sort(key=lambda c: -c['area_cm2'])
    by_pair = {}
    for c in clusters:
        k = ' / '.join(c['pair']); e = by_pair.setdefault(k, dict(clusters=0, points=0, area_cm2=0.0, max_mm=0.0))
        e['clusters'] += 1; e['points'] += c['points']; e['area_cm2'] = round(e['area_cm2'] + c['area_cm2'], 1); e['max_mm'] = max(e['max_mm'], c['max_mm'])
    res['gaps_by_part_pair'] = dict(sorted(by_pair.items(), key=lambda kv: -kv[1]['area_cm2']))
    res['gap_clusters'] = clusters
    json.dump(res, open(out_p, 'w'), indent=1)
    if heat_p:
        # per-vertex colour: green < 3 mm, yellow at 10 mm, red >= 30 mm; grey = excluded
        vd = np.full(len(ai.vertices), np.nan)
        kd = cKDTree(Q); _, k = kd.query(ai.vertices); vd = dm[k]; ex = (wheel | opening)[k]
        t = np.clip((vd - 3) / 27, 0, 1)
        col = np.stack([np.clip(2 * t, 0, 1), np.clip(2 - 2 * t, 0, 1), np.zeros_like(t)], 1)
        col[ex] = 0.55
        h = ai.copy(); h.visual = trimesh.visual.ColorVisuals(h, vertex_colors=(np.c_[col, np.ones(len(col))] * 255).astype(np.uint8))
        h.export(heat_p)
    return res


if __name__ == '__main__':
    r = run(*sys.argv[1:5]); print(json.dumps({k: v for k, v in r.items() if k != 'gap_clusters'})[:2500])
