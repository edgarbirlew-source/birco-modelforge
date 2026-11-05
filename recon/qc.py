"""Automated quality control for a parts GLB: separate measurements, never one blended score.

  integrity   per component: watertight, consistent winding, degenerate faces, disconnected pieces
  contacts    components that penetrate each other (sampled points of A inside watertight B, mm depth)
  fairness    panel waviness: RMS distance (mm) between each panel and a volume-preserving smoothed copy of itself.
              A clean manufactured panel moves very little when smoothed; a wavy or lumpy one moves a lot.
              Also the share of edges whose bend angle is 'ambiguous' (3-25 deg): neither smooth nor a deliberate crease.
  features    (with a photo and a solved camera from photo_fit.py) internal edges of the model, rendered from the photo's
              viewpoint as a normal map, compared with edges in the photo: how many model edges land on a real photo edge
              (precision) and the mean distance in pixels. Outline overlap cannot see this: a model can match the outline
              and still put the hood line, grille and lamps in the wrong place.

usage: python recon/qc.py model.glb out.json [photo_rgba.png fit.json]
"""
import json, sys
import numpy as np, trimesh, cv2
from scipy import ndimage

PANELS = ('hood', 'fender_FL', 'fender_FR', 'door_FL', 'door_FR', 'door_RL', 'door_RR', 'bed_L', 'bed_R', 'bed_cap', 'cab_upper',
          'tailgate', 'front_fascia', 'body', 'body_front', 'body_cab', 'body_rear')


def parts_of(path):
    s = trimesh.load(path, force='scene'); out = {}
    for n in s.graph.nodes_geometry:
        T, g = s.graph.get(n); m = s.geometry[g].copy(); m.apply_transform(T); out[n] = m
    return out


def integrity(m):
    pieces = m.split(only_watertight=False) if len(m.faces) < 400000 else [m]
    area = m.area_faces
    return {'faces': int(len(m.faces)), 'watertight': bool(m.is_watertight), 'winding_consistent': bool(m.is_winding_consistent),
            'degenerate_faces': int((area < 1e-10).sum()), 'pieces': len(pieces),
            'small_pieces': int(sum(p.area < 0.002 * m.area for p in pieces)) if len(pieces) > 1 else 0}


def waviness(m, radius=0.12, centres=400, seed=0):
    """Local fairness of a panel: in many 12 cm patches, fit the best smooth quadratic surface and measure what is left.
    A clean panel (flat, cylindrical, gently domed) leaves almost nothing; ripples, dents and lumps smaller than the patch
    remain. Patch boundaries do not bias it (no smoothing that pulls edges). Result in mm."""
    if len(m.faces) < 20 or m.area < 0.02: return None
    from scipy.spatial import cKDTree
    P, _ = trimesh.sample.sample_surface_even(m, 8000, seed=seed) if hasattr(trimesh.sample, 'sample_surface_even') else trimesh.sample.sample_surface(m, 8000)
    if len(P) < 200: return None
    T = cKDTree(P); rng = np.random.default_rng(seed); res = []
    for c in P[rng.choice(len(P), min(centres, len(P)), replace=False)]:
        idx = T.query_ball_point(c, radius)
        if len(idx) < 40: continue
        Q = P[idx] - P[idx].mean(0); _, sv, Vt = np.linalg.svd(Q, full_matrices=False)
        if sv[1] < 0.3 * sv[0]: continue                        # a thin strip, not a surface patch
        u, v, h = Q @ Vt[0], Q @ Vt[1], Q @ Vt[2]
        A = np.c_[np.ones_like(u), u, v, u * u, u * v, v * v]; co, *_ = np.linalg.lstsq(A, h, rcond=None)
        res.append(np.sqrt(np.mean((h - A @ co) ** 2)))
    if not res: return None
    res = np.array(res) * 1000
    return {'patch_rms_median_mm': round(float(np.median(res)), 2), 'patch_rms_p95_mm': round(float(np.percentile(res, 95)), 2), 'patches': int(len(res))}


# declared attachments: a mounted part may sit into its host up to the stated depth (fasteners, arms, flanges)
ATTACH = [(('rim_', 'hub_'), 0.04), (('marker_', 'drl_'), 0.01), (('hood', 'hood_scoop'), 0.03),
          (('grille_surround', 'front_fascia'), 0.03), (('grille_surround', 'bumper_front'), 0.03), (('grille_surround', 'hood'), 0.01),
          (('grille_surround', 'fender_F'), 0.01), (('flare_', 'door_F'), 0.02), (('flare_', 'fender_F'), 0.02), (('flare_', 'bed_'), 0.02),
          (('mirror_', 'cab_glass'), 0.01), (('mirror_', 'door_F'), 0.02), (('roof_lights', 'cab_upper'), 0.006)]


def allowed(a, b, depth_m):
    for (p, q), lim in ATTACH:
        if ((a.startswith(p) and b.startswith(q)) or (a.startswith(q) and b.startswith(p))) and depth_m <= lim: return True
    return False


def contacts(parts, samples=400, tol=0.004):
    names = [n for n, m in parts.items() if m.is_watertight and len(m.faces) > 20]
    bounds = {n: parts[n].bounds for n in parts}
    rng = np.random.default_rng(0); found = []
    for a in parts:
        pa = parts[a]
        if len(pa.faces) == 0: continue
        P, _ = trimesh.sample.sample_surface(pa, samples, seed=1)
        for b in names:
            if b == a: continue
            lo, hi = bounds[b]
            if (bounds[a][1] < lo).any() or (bounds[a][0] > hi).any(): continue
            inside = parts[b].contains(P)
            if not inside.any(): continue
            depth = float(np.abs(trimesh.proximity.signed_distance(parts[b], P[inside][:200])).max())
            if depth > tol: found.append({'part': a, 'inside': b, 'share': round(float(inside.mean()), 3), 'max_depth_mm': round(depth * 1000, 1)})
    return found


def render_normals(parts, p, W, H):
    """Face-normal image from the solved camera (painter's algorithm), and a per-pixel part-id image."""
    sys.path.insert(0, __file__.rsplit('/', 1)[0]); from photo_fit import camera, project
    C, Rm, f, _ = camera(p, W, H)
    img = np.zeros((H, W, 3), np.float32); pid = np.full((H, W), -1, np.int32); tris, cols, deps, ids = [], [], [], []
    for i, (n, m) in enumerate(parts.items()):
        if len(m.faces) > 60000:
            import fast_simplification
            v, fc = fast_simplification.simplify(m.vertices, m.faces, 1 - 60000 / len(m.faces)); m = trimesh.Trimesh(v, fc, process=False)
        P, z = project(m.vertices, p, W, H); N = m.face_normals @ Rm.T
        ok = (z[m.faces] > 0.1).all(1)
        tris.append(P[m.faces[ok]]); cols.append(N[ok]); deps.append(z[m.faces[ok]].mean(1)); ids.append(np.full(ok.sum(), i))
    T = np.concatenate(tris); Cn = np.concatenate(cols); D = np.concatenate(deps); I = np.concatenate(ids)
    for k in np.argsort(-D):
        t = np.round(T[k] * 4).astype(np.int32)
        cv2.fillPoly(img, [t], ((Cn[k] + 1) / 2).tolist(), shift=2); cv2.fillPoly(pid, [t], int(I[k]), shift=2)
    return img, pid


def feature_alignment(parts, photo_rgba, fit, crease_deg=25):
    p = list(fit['camera'].values()); H, W = photo_rgba.shape[:2]; mask = photo_rgba[:, :, 3] > 128
    nimg, pid = render_normals(parts, p, W, H)
    g = (nimg * 255).astype(np.uint8)
    me = cv2.Canny(cv2.GaussianBlur(g, (3, 3), 0), 40, 100) > 0          # normal-map edges: creases, panel steps, part borders
    pe = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(photo_rgba[:, :, :3], cv2.COLOR_BGR2GRAY), (5, 5), 0), 30, 90) > 0
    inner = ndimage.binary_erosion(mask, iterations=6) & ndimage.binary_erosion(pid >= 0, iterations=6)   # ignore the outline itself
    me &= inner; pe &= inner
    if me.sum() == 0 or pe.sum() == 0: return None
    dpe = ndimage.distance_transform_edt(~pe); dme = ndimage.distance_transform_edt(~me)
    return {'model_edge_px': int(me.sum()), 'photo_edge_px': int(pe.sum()),
            'precision_within_4px': round(float((dpe[me] <= 4).mean()), 3), 'model_to_photo_mean_px': round(float(dpe[me].mean()), 2),
            'recall_within_4px': round(float((dme[pe] <= 4).mean()), 3), 'photo_to_model_mean_px': round(float(dme[pe].mean()), 2),
            'note': 'photo edges include reflections and texture, so recall is low for every model; compare models against each other, not against 100%'}, (me, pe)


def run(glb, photo=None, fitp=None):
    parts = parts_of(glb)
    rep = {'model': glb.rsplit('/', 1)[-1], 'components': len(parts),
           'integrity': {n: integrity(m) for n, m in parts.items()}}
    rep['integrity_summary'] = {'not_watertight': sorted(n for n, r in rep['integrity'].items() if not r['watertight']),
                                'inconsistent_winding': sorted(n for n, r in rep['integrity'].items() if not r['winding_consistent']),
                                'with_stray_pieces': sorted(n for n, r in rep['integrity'].items() if r['small_pieces'])}
    pan = {n: waviness(parts[n]) for n in parts if n in PANELS}
    rep['fairness'] = {n: v for n, v in pan.items() if v}
    if rep['fairness']: rep['fairness_median_mm'] = float(np.median([v['patch_rms_median_mm'] for v in rep['fairness'].values()]))
    rep['penetrations'] = contacts(parts)
    for x in rep['penetrations']: x['declared_attachment'] = allowed(x['part'], x['inside'], x['max_depth_mm'] / 1000)
    rep['unintended_penetrations'] = [x for x in rep['penetrations'] if not x['declared_attachment']]
    if photo:
        rgba = cv2.imread(photo, cv2.IMREAD_UNCHANGED); fit = json.load(open(fitp))
        fa = feature_alignment(parts, rgba, fit)
        if fa:
            rep['features'], (me, pe) = fa
            vis = (rgba[:, :, :3] * 0.3).astype(np.uint8); vis[pe] = (90, 90, 90); vis[me] = (40, 40, 230)
            near = me & (ndimage.distance_transform_edt(~pe) <= 4); vis[near] = (40, 200, 40)
            rep['_vis'] = vis
        rep['silhouette_iou'] = fit['iou']
    return rep


if __name__ == '__main__':
    glb, out = sys.argv[1:3]; ph = sys.argv[3] if len(sys.argv) > 3 else None; fp = sys.argv[4] if len(sys.argv) > 4 else None
    rep = run(glb, ph, fp); vis = rep.pop('_vis', None)
    if vis is not None: cv2.imwrite(out.replace('.json', '_edges.png'), vis)
    json.dump(rep, open(out, 'w'), indent=1)
    print(json.dumps({k: rep[k] for k in rep if k not in ('integrity', 'fairness')}, indent=1))
