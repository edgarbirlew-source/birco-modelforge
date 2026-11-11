"""G10 step 2a: structure from motion on the fitted photos (pycolmap: SIFT inside the grown car cut-out,
exhaustive matching, incremental mapping, one camera per photo with its own focal + k1). The hold-out photos are
not used. The reconstruction is in COLMAP's arbitrary frame; recon.g10.align moves it to the car frame.

usage: python -m recon.g10.sfm PHOTO_DIR MASK_DIR HOLDOUT_JSON OUT_DIR
"""
import os, sys, json, glob, shutil
import numpy as np, cv2


def run(photo_dir, mask_dir, holdout_json, out):
    import pycolmap
    held = set(f[:-4] for f in json.load(open(holdout_json))['holdout'].values())
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(photo_dir, '*.jpg')) if os.path.basename(p)[:-4] not in held)
    img_dir = os.path.join(out, 'images'); m_dir = os.path.join(out, 'masks')
    for d in (img_dir, m_dir): os.makedirs(d, exist_ok=True)
    for n in names:
        dst = os.path.join(img_dir, n + '.jpg')
        if not os.path.exists(dst): shutil.copy(os.path.join(photo_dir, n + '.jpg'), dst)
        m = cv2.imread(os.path.join(mask_dir, 'full_' + n + '.png'), 0)
        if m is None: m = cv2.imread(os.path.join(mask_dir, 'body_' + n + '.png'), 0)
        m = cv2.dilate((m > 127).astype(np.uint8) * 255, np.ones((25, 25), np.uint8))
        cv2.imwrite(os.path.join(m_dir, n + '.jpg.png'), m)
    db = os.path.join(out, 'database.db')
    if os.path.exists(db): os.remove(db)
    ro = pycolmap.ImageReaderOptions(); ro.mask_path = m_dir; ro.camera_model = 'SIMPLE_RADIAL'
    eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 16000; eo.sift.estimate_affine_shape = False
    eo.sift.domain_size_pooling = True; eo.max_image_size = 2048; eo.num_threads = 4
    pycolmap.extract_features(db, img_dir, camera_mode=pycolmap.CameraMode.PER_IMAGE, reader_options=ro, extraction_options=eo)
    mo = pycolmap.FeatureMatchingOptions(); mo.guided_matching = True; mo.num_threads = 4
    pycolmap.match_exhaustive(db, matching_options=mo)
    sp = os.path.join(out, 'sparse'); os.makedirs(sp, exist_ok=True)
    opts = pycolmap.IncrementalPipelineOptions(); opts.min_model_size = 3
    opts.mapper.init_min_num_inliers = 50; opts.mapper.abs_pose_min_num_inliers = 15
    recs = pycolmap.incremental_mapping(db, img_dir, sp, options=opts)
    for k, r in recs.items():
        print('model', k, 'images', sorted(im.name for im in r.images.values()), 'points', len(r.points3D),
              'mean reproj', round(r.compute_mean_reprojection_error(), 3), flush=True)


if __name__ == '__main__':
    run(*sys.argv[1:5])
