"""Camera solving from vehicle-only features (COLMAP via pycolmap).

SIFT keypoints are extracted only where the per-image feature mask is set (subject vehicle, eroded). COLMAP masks
remove keypoints before matching, so background (house, garage, other vehicles, trees, driveway, shadows) cannot
contribute a correspondence. Matching is exhaustive with ratio + cross-check, two-view geometry is verified by
RANSAC, and incremental mapping with bundle adjustment gives poses. Every registered image reports its mean
reprojection error and number of observations; a confidence grade is derived from those.
After the solve, every keypoint that took part in a 3D point is re-checked against the vehicle mask and against
the bounding boxes of excluded objects, and the count of background correspondences is reported (must be 0).
"""
import os, shutil, sqlite3
import numpy as np, cv2


def write_inputs(work, items):
    """items: [(name, src_path, feature_mask)] -> work/images, work/masks (COLMAP: mask file = image name + .png)."""
    for d in ('images', 'masks'): os.makedirs(os.path.join(work, d), exist_ok=True)
    for name, src, fm in items:
        shutil.copyfile(src, os.path.join(work, 'images', name))
        cv2.imwrite(os.path.join(work, 'masks', name + '.png'), fm.astype(np.uint8) * 255)


def grade(err, nobs):
    if err is None: return 'unregistered'
    if err < 1.0 and nobs >= 300: return 'high'
    if err < 2.0 and nobs >= 100: return 'medium'
    return 'low'


def solve(work, max_features=16000, seed=0):
    import pycolmap
    pycolmap.set_random_seed(seed)
    db = os.path.join(work, 'db.db'); sp = os.path.join(work, 'sparse')
    for p in (db,): os.path.exists(p) and os.remove(p)
    shutil.rmtree(sp, ignore_errors=True); os.makedirs(sp)
    ro = pycolmap.ImageReaderOptions(); ro.mask_path = os.path.join(work, 'masks'); ro.camera_model = 'SIMPLE_RADIAL'
    eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = max_features; eo.sift.peak_threshold = 0.004
    eo.use_gpu = False; eo.num_threads = os.cpu_count()
    pycolmap.extract_features(db, os.path.join(work, 'images'), camera_mode=pycolmap.CameraMode.PER_IMAGE,
                              reader_options=ro, extraction_options=eo, device=pycolmap.Device.cpu)
    mo = pycolmap.FeatureMatchingOptions(); mo.use_gpu = False; mo.sift.cross_check = True; mo.sift.max_ratio = 0.8
    pycolmap.match_exhaustive(db, matching_options=mo, device=pycolmap.Device.cpu)
    opts = pycolmap.IncrementalPipelineOptions(); opts.min_model_size = 3
    opts.mapper.init_min_num_inliers = 30; opts.mapper.abs_pose_min_num_inliers = 15
    recs = pycolmap.incremental_mapping(db, os.path.join(work, 'images'), sp, options=opts)
    pairs = two_view_stats(db)
    return recs, pairs


def two_view_stats(db):
    con = sqlite3.connect(db); names = dict(con.execute('select image_id, name from images'))
    out = []
    for pid, rows, cfg in con.execute('select pair_id, rows, config from two_view_geometries'):
        i2 = pid % 2147483647; i1 = (pid - i2) // 2147483647
        out.append({'a': names.get(i1), 'b': names.get(i2), 'inliers': int(rows), 'config': int(cfg)})
    raw = {}
    for pid, rows in con.execute('select pair_id, rows from matches'):
        i2 = pid % 2147483647; i1 = (pid - i2) // 2147483647; raw[(names.get(i1), names.get(i2))] = int(rows)
    for o in out: o['raw_matches'] = raw.get((o['a'], o['b']), 0)
    kp = dict(con.execute('select image_id, rows from keypoints')); con.close()
    return {'pairs': sorted(out, key=lambda o: -o['inliers']), 'keypoints': {names[k]: v for k, v in kp.items()}}


def report(rec, masks, excluded_boxes):
    """Per-image pose report + background-correspondence audit for one reconstruction."""
    imgs = {}; bg_total = 0
    for iid, im in rec.images.items():
        if not im.has_pose: continue
        cam = rec.cameras[im.camera_id]; errs = []; bg = 0; m = masks[im.name]
        boxes = excluded_boxes.get(im.name, [])
        for p2 in im.points2D:
            if not p2.has_point3D(): continue
            p3 = rec.points3D[p2.point3D_id]; proj = cam.img_from_cam(im.cam_from_world() * p3.xyz)
            errs.append(float(np.linalg.norm(proj - p2.xy)))
            x, y = int(round(p2.xy[0])), int(round(p2.xy[1]))
            inside = 0 <= y < m.shape[0] and 0 <= x < m.shape[1] and m[y, x]
            in_box = any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)
            if not inside or in_box: bg += 1
        bg_total += bg
        c = im.cam_from_world().inverse().translation if callable(getattr(im, 'cam_from_world', None)) else None
        e = float(np.mean(errs)) if errs else None
        imgs[im.name] = {'registered': True, 'n_obs': len(errs), 'reproj_mean_px': round(e, 3) if e is not None else None,
                         'reproj_p90_px': round(float(np.percentile(errs, 90)), 3) if errs else None,
                         'background_correspondences': bg, 'confidence': grade(e, len(errs)),
                         'focal_px': round(float(cam.params[0]), 1), 'center_world': [round(float(v), 4) for v in c]}
    return imgs, bg_total
