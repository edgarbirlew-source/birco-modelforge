"""Quality gates for the GT40 candidate. Every gate returns PASS/FAIL with the measured evidence."""
import numpy as np, trimesh
import manifold3d as mf
from shapely.geometry import LineString
from . import body as B, wheels as WH, build, sil

IN = 0.0254


def _welded(full):
    m = full.copy(); m.merge_vertices(merge_tex=True, merge_norm=True); return m


def holes(full, wheel_meshes):
    m = _welded(full)
    edges = m.edges_sorted; _, cnt = np.unique(edges, axis=0, return_counts=True)
    open_edges = int((cnt == 1).sum()); nonmanifold = int((cnt > 2).sum())
    wt = [bool(w.is_watertight) for w in wheel_meshes]
    ok = m.is_watertight and open_edges == 0 and nonmanifold == 0 and all(wt)
    return {'gate': 'no holes', 'pass': bool(ok), 'body_watertight': bool(m.is_watertight), 'open_edges': open_edges,
            'non_manifold_edges': nonmanifold, 'wheels_watertight': wt, 'euler_number': int(m.euler_number)}


def floating(full, P, wheel_meshes):
    m = _welded(full); comps = m.split(only_watertight=False)
    # every part must share boundary vertices with at least one other part
    pos = {k: set(map(tuple, np.round(p['vertices'], 5))) for k, p in P.items()}
    lonely = [k for k in pos if not any(pos[k] & pos[o] for o in pos if o != k)]
    wc = [len(w.split(only_watertight=False)) for w in wheel_meshes]
    ok = len(comps) == 1 and not lonely and all(c == 1 for c in wc)
    return {'gate': 'no floating pieces', 'pass': bool(ok), 'body_components': len(comps), 'parts_not_attached': lonely,
            'wheel_components': wc, 'approved_separate_solids': '4 wheel assemblies (mounted at the hub centres)'}


def overlaps(b, full, fid, P, wheel_meshes):
    # (a) no face belongs to two parts
    allf = np.concatenate([p['faces_global'] for p in P.values()]); dup = len(allf) - len(np.unique(allf))
    # (b) the loft cannot fold: every cross-section is a simple curve, and the section centre-line is monotone in x
    xs = np.linspace(b.xa, b.xb, 400); H = b.half_section(xs); bad = 0
    for i in range(len(xs)):
        y, z = H[i, :, 0], H[i, :, 1]; ring = np.r_[np.c_[y, z], np.c_[-y[::-1], z[::-1]]]
        if not LineString(ring).is_simple: bad += 1
    # (c) wheels vs body: intersection volume and minimum gap (inches)
    body = mf.Manifold(mf.Mesh(vert_properties=_welded(full).vertices.astype(np.float32), tri_verts=_welded(full).faces.astype(np.uint32)))
    inter, gaps = [], []
    for w in wheel_meshes:
        wm = mf.Manifold(mf.Mesh(vert_properties=w.vertices.astype(np.float32), tri_verts=w.faces.astype(np.uint32)))
        inter.append(float((body ^ wm).volume())); gaps.append(float(body.min_gap(wm, 5.0)))
    ok = dup == 0 and bad == 0 and max(inter) == 0 and min(gaps) >= 0.04       # >= 1 mm
    return {'gate': 'no overlapping surfaces', 'pass': bool(ok), 'faces_in_two_parts': int(dup),
            'self_crossing_sections': bad, 'sections_checked': len(xs),
            'wheel_body_intersection_in3': inter, 'wheel_body_min_gap_in': [round(g, 3) for g in gaps],
            'note': 'glass, lamps, grilles and louvres are cut from the one body surface and share their edge vertices '
                    'with the paint, so the surfaces meet with zero gap and zero overlap by construction'}


def symmetry(full, wheel_meshes, tol_in=0.04):
    from scipy.spatial import cKDTree
    m = _welded(full); V = m.vertices; Vm = V * [1, -1, 1]
    t = cKDTree(V); d, _ = t.query(Vm)
    W = np.array([w.vertices.mean(0) for w in wheel_meshes])
    wd = [float(np.linalg.norm(W[0] * [1, -1, 1] - W[1])), float(np.linalg.norm(W[2] * [1, -1, 1] - W[3]))]
    ok = np.percentile(d, 99.9) <= tol_in and max(wd) < 1e-6
    return {'gate': 'left/right symmetric', 'pass': bool(ok), 'mirror_vertex_dist_in': {'p50': float(np.median(d)), 'p99_9': float(np.percentile(d, 99.9)), 'max': float(d.max())},
            'wheel_pair_mirror_error_in': wd, 'tolerance_in': tol_in,
            'note': 'geometry only; the projected livery is intentionally not mirrored (the #6 roundels and logos read correctly on each side)'}


def measurements(full, P, wheel_meshes, tol_pct=3.0):
    paint_parts = [p['vertices'] for k, p in P.items() if k not in ('mirror', 'mirror_glass', 'exhaust')]
    V = np.concatenate(paint_parts); lo, hi = V.min(0), V.max(0)
    C = {k: w.bounds.mean(0) for k, w in zip(WH.specs(), wheel_meshes)}
    meas = {'length': hi[0] - lo[0], 'width': hi[1] - lo[1], 'height': hi[2],
            'wheelbase': (C['FL'][0] + C['FR'][0]) / 2 - (C['RL'][0] + C['RR'][0]) / 2,
            'track_front': C['FL'][1] - C['FR'][1], 'track_rear': C['RL'][1] - C['RR'][1]}
    spec = {'length': B.L, 'width': B.W, 'height': B.H, 'wheelbase': B.WB, 'track_front': B.TRACK_F, 'track_rear': B.TRACK_R}
    rows = {k: {'measured_in': round(float(meas[k]), 2), 'spec_in': spec[k], 'diff_pct': round(100 * (meas[k] - spec[k]) / spec[k], 2)} for k in spec}
    allv = np.concatenate([full.vertices] + [w.vertices for w in wheel_meshes])
    rows['width_incl_mirrors'] = {'measured_in': round(float(np.ptp(allv[:, 1])), 2), 'spec_in': None, 'diff_pct': None}
    rows['length_incl_exhaust_tips'] = {'measured_in': round(float(np.ptp(allv[:, 0])), 2), 'spec_in': None, 'diff_pct': None}
    ok = all(abs(r['diff_pct']) <= tol_pct for k, r in rows.items() if r['diff_pct'] is not None)
    return {'gate': 'measurements within 3% of spec', 'pass': bool(ok), 'rows': rows,
            'basis': 'length/width/height from the body parts (mirrors and exhaust tips excluded, listed separately); wheelbase and tracks from the wheel solids\' centres'}


def silhouettes(full, wheel_meshes, views, shell_spec_m, tol_pct=3.0, scale=0.5):
    from .fit import clip
    m = full.copy(); m.vertices = m.vertices * IN
    W = trimesh.util.concatenate(wheel_meshes); W.vertices = W.vertices * IN
    asm = trimesh.util.concatenate([m, W])
    rows = []
    for v in views:
        a_full = sil.raster(asm, v, scale); t_full = sil.raster(shell_spec_m, v, scale)
        a = sil.raster(clip(asm), v, scale); t = sil.raster(clip(shell_spec_m), v, scale)
        pm = cv2_resize(v['mask'], a.shape)
        od = sil.outline_dev(a, t); od_photo = sil.outline_dev(a_full, pm)
        rows.append({'file': v['file'], 'pos': v['pos'], 'outline_dev_vs_shell_pct': round(od['mean_pct'], 2),
                     'outline_dev_vs_shell_p90_pct': round(od['p90_pct'], 2),
                     'iou_vs_shell_above_sill': round(sil.iou(a, t), 3), 'iou_vs_shell_full': round(sil.iou(a_full, t_full), 3),
                     'outline_dev_vs_photo_pct': round(od_photo['mean_pct'], 2), 'iou_vs_photo': round(sil.iou(a_full, pm), 3),
                     'pass': od['mean_pct'] <= tol_pct})
    ok = all(r['pass'] for r in rows)
    return {'gate': 'silhouette within 3% of the shell, all 8 positions (12 photos)', 'pass': bool(ok), 'rows': rows,
            'metric': 'mean distance between the candidate outline and the shell outline in each solved photo camera, as % '
                      'of the shell\'s projected length; both clipped below z = 4 in (the shell is filled to the ground under '
                      'the car). IoU and the deviation from the photo masks are reported alongside for information.'}


def cv2_resize(mask, shape):
    import cv2
    return cv2.resize(mask.astype(np.uint8), (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST) > 0
