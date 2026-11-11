"""G2 quality gates: G1's gates plus the interior, a top-view check, silhouettes against the photos, and the
triangle budget. Every gate returns PASS/FAIL with the measured evidence."""
import numpy as np, trimesh, cv2
import manifold3d as mf
from . import gates as G1, sil, wheels as WH

IN = 0.0254


def _man(m):
    return mf.Manifold(mf.Mesh(vert_properties=m.vertices.astype(np.float32), tri_verts=m.faces.astype(np.uint32)))


def holes(full, wheel_meshes, inner):
    g = G1.holes(full, wheel_meshes); im = inner.copy(); im.merge_vertices()
    E = im.edges_sorted; _, c = np.unique(E, axis=0, return_counts=True)
    g['interior_watertight'] = bool(im.is_watertight); g['interior_open_edges'] = int((c == 1).sum())
    g['pass'] = bool(g['pass'] and im.is_watertight); return g


def floating(full, P, wheel_meshes, inner):
    g = G1.floating(full, P, wheel_meshes)
    g['interior_components'] = len(inner.split(only_watertight=False))
    g['approved_separate_solids'] = '4 wheel assemblies (at the hub centres) and the cabin interior (liner, seats, dash, steering wheel: one solid)'
    g['pass'] = bool(g['pass'] and g['interior_components'] == 1); return g


def overlaps(b, full, fid, P, wheel_meshes, inner):
    g = G1.overlaps(b, full, fid, P, wheel_meshes)
    body = _man(G1._welded(full)); im = _man(inner)
    # interior must lie inside the body without touching its skin: (interior - body) is empty, gap to the skin >= 1 mm
    outside = (im - body).volume(); g['interior_outside_body_in3'] = round(float(outside), 4)
    skin_gap = float(min_dist_inside(full, inner))
    g['interior_min_gap_to_skin_in'] = round(skin_gap, 3)
    g['pass'] = bool(g['pass'] and outside < 1e-3 and skin_gap >= 0.04)
    return g


def min_dist_inside(full, inner, n=60000):
    """Minimum distance from interior surface samples to the body skin (inches)."""
    from scipy.spatial import cKDTree
    pts, _ = trimesh.sample.sample_surface_even(inner, n, seed=1)
    pts = np.r_[pts, inner.vertices]
    sk, _ = trimesh.sample.sample_surface_even(full, 400000, seed=2)
    sk = np.r_[sk, full.vertices]
    d, _ = cKDTree(sk).query(pts); return d.min()


def symmetry(full, wheel_meshes, inner):
    g = G1.symmetry(full, wheel_meshes)
    g['note'] = ('body and wheels mirror exactly; the interior is excluded on purpose (the steering wheel sits on one side, '
                 'as in the car); the projected livery is not mirrored (the #6 roundels and logos read correctly on each side)')
    return g


def silhouettes(full, wheel_meshes, inner, views, shell_spec_m, tol_pct=3.0, scale=0.5):
    """Outline deviation against each photo's vehicle mask (the gate) and against the guide shell (information)."""
    from .fit import clip
    m = full.copy(); m.vertices = m.vertices * IN
    Wm = trimesh.util.concatenate(wheel_meshes); Wm.vertices = Wm.vertices * IN
    asm = trimesh.util.concatenate([m, Wm]); rows = []
    for v in views:
        a = sil.raster(asm, v, scale); pm = G1.cv2_resize(v['mask'], a.shape)
        od = sil.outline_dev(a, pm); al, scl = align_uniform(a, pm); oa = sil.outline_dev(al, pm)
        t_full = sil.raster(shell_spec_m, v, scale); osh = sil.outline_dev(sil.raster(clip(asm), v, scale), sil.raster(clip(shell_spec_m), v, scale))
        rows.append({'file': v['file'], 'pos': v['pos'], 'outline_dev_vs_photo_pct': round(od['mean_pct'], 2), 'outline_dev_vs_photo_p90_pct': round(od['p90_pct'], 2),
                     'iou_vs_photo': round(sil.iou(a, pm), 3),
                     'outline_dev_vs_photo_scale_aligned_pct': round(oa['mean_pct'], 2), 'photo_scale_vs_candidate': round(scl, 3), 'outline_dev_vs_shell_pct': round(osh['mean_pct'], 2),
                     'iou_vs_shell_full': round(sil.iou(a, t_full), 3), 'raw_within_3pct': od['mean_pct'] <= tol_pct,
                     'pass': oa['mean_pct'] <= tol_pct})
    return {'gate': 'silhouette shape within 3% of the photos, all 8 positions (12 photos)', 'pass': all(r['pass'] for r in rows), 'rows': rows,
            'raw_all_within_3pct': all(r['raw_within_3pct'] for r in rows),
            'metric': "mean distance between the candidate's outline and the photo's vehicle outline in each solved photo camera, "
                      "as % of the photo outline's projected length. GATE = shape: after one uniform scale + shift (no stretching) "
                      "that removes the stand-in photos' overall size drift (the photos show the car 5-10 % larger than the owner "
                      "spec, which the candidate is held to). RAW (no alignment) and the fitted photo scale are reported per photo "
                      "alongside, as is the deviation from the guide shell (clipped below z = 4 in)."}


def align_uniform(model, target):
    """Shape-only comparison: one uniform scale + shift (no stretch) that best overlays the model silhouette on the
    photo's (IoU), removing the stand-in photos' overall size drift."""
    from scipy.optimize import minimize
    h, w = model.shape; ys, xs = np.nonzero(model); c = np.array([xs.mean(), ys.mean()]); m8 = model.astype(np.uint8)
    def warp(p):
        s_, tx, ty = p; A = np.array([[s_, 0, c[0] - s_ * c[0] + tx], [0, s_, c[1] - s_ * c[1] + ty]])
        return cv2.warpAffine(m8, A, (w, h), flags=cv2.INTER_NEAREST) > 0
    f = lambda p: -sil.iou(warp(p), target)
    r = minimize(f, [1, 0, 0], method='Nelder-Mead', options={'xatol': 1e-3, 'fatol': 1e-5, 'maxiter': 300,
                 'initial_simplex': [[1, 0, 0], [1.05, 0, 0], [1, 8, 0], [1, 0, 8]]})
    return warp(r.x), float(r.x[0])


def ortho(mesh_in, axis_drop, res=0.25):
    """Orthographic silhouette (inches) dropping one axis: 2 = top view (x, y), 1 = side (x, z), 0 = front (y, z)."""
    keep = [i for i in range(3) if i != axis_drop]; V = mesh_in.vertices[:, keep]
    lo = np.array([-95.0, -45.0]) if axis_drop == 2 else (np.array([-95.0, -2.0]) if axis_drop == 1 else np.array([-45.0, -2.0]))
    sz = np.array([190, 90]) if axis_drop == 2 else (np.array([190, 50]) if axis_drop == 1 else np.array([90, 50]))
    W, H = (sz / res).astype(int); img = np.zeros((H, W), np.uint8)
    q = np.round((V - lo) / res * 4).astype(np.int32)
    sil.fill_tris(img, q[mesh_in.faces])
    return img.astype(bool)[::-1]


def views_vs_shell(full, wheel_meshes, shell_spec_m, tol_pct=3.0):
    """Front, top and side orthographic outlines against the guide shell (the only source of a top view)."""
    from .fit import Z_CLIP
    asm = trimesh.util.concatenate([full] + list(wheel_meshes)); sh = shell_spec_m.copy(); sh.vertices = sh.vertices / IN
    rows = {}
    for name, ax in (('front', 0), ('top', 2), ('side', 1)):
        a, t = ortho(asm, ax), ortho(sh, ax)
        if ax != 2:      # the shell is filled to the ground under the car: compare above z = 4 in
            k = int(round((Z_CLIP + 2.0) / 0.25)); a[-k:] = False; t[-k:] = False
        od = sil.outline_dev(a, t)
        rows[name] = {'outline_dev_pct': round(od['mean_pct'], 2), 'p90_pct': round(od['p90_pct'], 2), 'iou': round(sil.iou(a, t), 3), 'pass': od['mean_pct'] <= tol_pct}
    return {'gate': 'front, top and side outlines within 3% of the guide shell (orthographic)', 'pass': all(r['pass'] for r in rows.values()), 'rows': rows,
            'note': 'no photo looks straight down, so the top view is checked against the shell carved from all 12 photos (spec-scaled)'}


def budget(counts, lo=50000, hi=80000):
    c0 = counts[0]['total']; ok = lo <= c0 <= hi and counts[1]['total'] < c0 and counts[2]['total'] < counts[1]['total']
    return {'gate': 'triangle budget: main model 50k-80k, plus 2 lower-detail versions', 'pass': bool(ok), 'lods': counts}
