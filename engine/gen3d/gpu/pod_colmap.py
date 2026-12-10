"""Runs INSIDE a RunPod GPU pod: measured photogrammetry (no AI shape) from every photo of a job, at full resolution.

Steps: SuperPoint + LightGlue matching on every pair of photos (keypoints only on the object, from the masks),
COLMAP incremental camera solve (pycolmap-cuda12), undistortion, COLMAP PatchMatch depth for every registered photo
at full resolution, then fusion twice:
  fused_build  - only the build photos (holdout photos are never used as depth sources for them), for the honest test
  fused_all    - every registered photo, holdouts included, for the delivered model
Served on :8000 like pod_job.py: status.json, log.txt, meta.json, sparse.tgz, fused_build.npz, fused_all.npz.
The job arrives in chunks (PUT /job.part?i=I&n=N&t=TOKEN) because the RunPod proxy limits one request to 100 MB.
"""
import io, json, os, subprocess, sys, tarfile, threading, time, traceback, http.server, itertools, struct, urllib.parse

LOCAL = os.environ.get('POD_LOCAL_TEST') == '1'   # CPU dry run on a laptop: SIFT stands in for SuperPoint, no PatchMatch
ROOT = os.environ.get('POD_ROOT', '')
OUT = ROOT + '/out'
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
STATUS = {'step': 'starting', 'state': 'running', 't': 0}
JD = ROOT + '/job'
PARTS = ROOT + '/parts'
os.makedirs(PARTS, exist_ok=True)


def log(msg):
    with open(os.path.join(OUT, 'log.txt'), 'a') as f:
        f.write('[%7.1f] %s\n' % (time.time() - T0, msg))


def status(step, state='running', **kw):
    STATUS.update(step=step, state=state, t=round(time.time() - T0, 1), **kw)
    json.dump(STATUS, open(os.path.join(OUT, 'status.json'), 'w'))
    log('STATUS %s %s' % (state, step))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=OUT, **k)

    def log_message(self, *a):
        pass

    def do_PUT(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        tok = os.environ.get('JOB_TOKEN', '')
        if u.path != '/job.part' or not tok or q.get('t') != tok or os.path.exists(JD + '.ready'):
            self.send_response(403); self.end_headers(); return
        n = int(self.headers.get('Content-Length', '0'))
        data = self.rfile.read(n) if 0 < n < 99_000_000 else b''
        if not data:
            self.send_response(400); self.end_headers(); return
        i, tot = int(q['i']), int(q['n'])
        p = os.path.join(PARTS, '%03d' % i)
        open(p + '.tmp', 'wb').write(data); os.replace(p + '.tmp', p)
        if len(os.listdir(PARTS)) == tot and all(os.path.exists(os.path.join(PARTS, '%03d' % k)) for k in range(tot)):
            with open(ROOT + '/job.tgz', 'wb') as f:
                for k in range(tot):
                    f.write(open(os.path.join(PARTS, '%03d' % k), 'rb').read())
            open(JD + '.ready', 'w').write('ok')
        self.send_response(200); self.end_headers(); self.wfile.write(b'ok')


def serve():
    http.server.ThreadingHTTPServer(('0.0.0.0', 8000), Handler).serve_forever()


def sh(cmd):
    log('$ ' + cmd)
    p = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log(p.stdout[-3000:])
    if p.returncode:
        raise RuntimeError('command failed (%d): %s' % (p.returncode, cmd))


def watchdog(limit_s):
    time.sleep(limit_s)
    log('watchdog: lifetime limit reached, removing this pod')
    subprocess.run('runpodctl remove pod "$RUNPOD_POD_ID"', shell=True)


def read_ply(path):
    # COLMAP fused.ply: binary little endian, x y z nx ny nz (float) red green blue (uchar)
    with open(path, 'rb') as f:
        n = 0; props = []
        while True:
            line = f.readline().decode().strip()
            if line.startswith('element vertex'):
                n = int(line.split()[-1])
            elif line.startswith('property'):
                props.append(line.split()[1:])
            elif line == 'end_header':
                break
        import numpy as np
        size = {'float': '<f4', 'double': '<f8', 'uchar': 'u1', 'int': '<i4', 'uint': '<u4'}
        dt = np.dtype([(p[1], size[p[0]]) for p in props if p[0] != 'list'])
        return np.frombuffer(f.read(n * dt.itemsize), dtype=dt, count=n)


def save_points(ply, out, cap):
    import numpy as np
    v = read_ply(ply)
    P = np.stack([v['x'], v['y'], v['z']], 1).astype(np.float32)
    N = np.stack([v['nx'], v['ny'], v['nz']], 1) if 'nx' in v.dtype.names else np.zeros_like(P)
    C = np.stack([v['red'], v['green'], v['blue']], 1).astype(np.uint8)
    n0 = len(P)
    if n0 > cap:
        sel = np.random.default_rng(0).choice(n0, cap, replace=False); P, N, C = P[sel], N[sel], C[sel]
    np.savez_compressed(out, P=P, N=np.clip(np.round(N * 127), -127, 127).astype(np.int8), C=C, n_total=n0)
    return n0


def check_solved(job, photos, registered, points):
    """Stops a capture build before the long depth step when the photos did not line up (2026-12-10): a plain, shiny or
    see-through subject gives the matcher nothing to hold on to, and 40 minutes of GPU would only make a broken model."""
    if not job.get('capture_mode'):
        return
    share = float(job.get('min_registered_share', 0.4))
    if registered < max(8, share * photos) or points < int(job.get('min_sparse_points', 500)):
        raise RuntimeError('FEATURELESS: only %d of %d photos lined up (%d matched points). The subject probably has too little '
                           'surface detail (plain, shiny or see-through) or the photos overlap too little. Lay a newspaper or '
                           'patterned cloth under it, add a few strips of tape, avoid direct sun, and walk round more slowly.'
                           % (registered, photos, points))


def cache_gb(job):
    """Depth-map cache for PatchMatch and fusion, in GB: up to 48, but never more than 40%% of the memory the pod has free,
    so a big capture on a small pod slows down instead of being killed for running out of memory (2026-12-10)."""
    want = float(job.get('cache_gb', 48))
    try:
        free_kb = next(int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemAvailable:'))
        return max(4.0, min(want, 0.4 * free_kb / 1048576.0))
    except Exception:
        return want


def run(job, meta, img_dir=None, tag=''):
    """img_dir/tag (2026-12-10): a second capture of the same object turned over (img_flip/, tag '_flip') is solved
    and meshed on its own, into mesh_flip.glb; capture_flip.py then lines the two up. Defaults = the one capture."""
    import numpy as np, cv2
    import pycolmap
    meta['pycolmap'] = pycolmap.__version__; meta['pycolmap_cuda'] = bool(getattr(pycolmap, 'has_cuda', False))
    log('pycolmap %s cuda %s' % (pycolmap.__version__, meta['pycolmap_cuda']))
    if LOCAL:
        sift = cv2.SIFT_create(4000); bf = cv2.BFMatcher(cv2.NORM_L2)
        def extract(gs):
            k, d = sift.detectAndCompute((gs * 255).astype(np.uint8), None)
            return np.array([q.pt for q in k], np.float32).reshape(-1, 2), d
        def subset(f, keep):
            return f[keep]
        def match(da, db):
            r = bf.knnMatch(da, db, k=2)
            return np.array([[m[0].queryIdx, m[0].trainIdx] for m in r if len(m) == 2 and m[0].distance < 0.75 * m[1].distance], np.uint32).reshape(-1, 2)
        free = lambda: None
    else:
        import torch
        try:
            meta['device'] = torch.cuda.get_device_name(0)
        except Exception as e:   # torch may not know a new GPU; only the matching step needs it
            meta['device'] = 'torch cannot use this GPU: %s' % str(e)[:80]
            if not os.path.isdir(JD + '/sparse'):
                raise
        if not meta['pycolmap_cuda']:
            raise RuntimeError('pycolmap was installed without CUDA; PatchMatch needs it')
        from lightglue import SuperPoint, LightGlue
        if os.path.isdir(JD + '/sparse'):
            ext = lg = None
        else:
            ext = SuperPoint(max_num_keypoints=int(job.get('max_keypoints', 8192)),
                         detection_threshold=float(job.get('sp_threshold', 0.0005))).eval().cuda()
            lg = LightGlue(features='superpoint', depth_confidence=-1, width_confidence=-1, filter_threshold=0.1).eval().cuda()
        def extract(gs):
            with torch.no_grad():
                f = ext.extract(torch.from_numpy(gs)[None].cuda())
            return f['keypoints'][0].cpu().numpy(), f
        def subset(f, keep):
            idx = torch.from_numpy(np.where(keep)[0]).cuda()
            return {'keypoints': f['keypoints'][:, idx], 'keypoint_scores': f['keypoint_scores'][:, idx],
                    'descriptors': f['descriptors'][:, idx], 'image_size': f['image_size']}
        def match(fa, fb):
            with torch.no_grad():
                r = lg({'image0': fa, 'image1': fb})
            return r['matches'][0].cpu().numpy().astype(np.uint32)
        def free():
            torch.cuda.empty_cache()
    img_dir = img_dir or JD + '/img'; mask_dir = JD + '/mask' + tag; W = ROOT + '/work' + tag; os.makedirs(W, exist_ok=True)
    fuse_masks = mask_dir
    if job.get('capture_mode'):
        # Capture page fine build: features on the whole photo (the room helps the solve), fusion only on the subject
        import capture_mesh
        status('cutting the subject out of each photo' + (' (turned over)' if tag else ''))
        capture_mesh.make_masks(img_dir, mask_dir, JD + '/fmask' + tag, job.get('mode', 'person'), log)
        fuse_masks = JD + '/fmask' + tag
    names = sorted(f for f in os.listdir(img_dir) if f.endswith('.jpg'))
    hold = set(n if n.endswith('.jpg') else n + '.jpg' for n in job.get('holdout', []))
    meta['photos'] = len(names); meta['holdout'] = sorted(hold)

    if os.path.isdir(JD + '/sparse'):
        # cameras given by the job (a checked solve): skip matching and solving, go straight to depth
        best_dir = JD + '/sparse'
        reg = sorted(i.name for i in pycolmap.Reconstruction(best_dir).images.values())
        meta['cameras'] = 'given by the job'; meta['registered'] = reg; meta['not_registered'] = sorted(set(names) - set(reg))
        return dense(job, meta, np, cv2, pycolmap, names, hold, img_dir, fuse_masks, W, best_dir, reg, tag)

    # ---- 1. features: SuperPoint on the object (mask dilated), at job['sp_long_side'] px ----
    status('features on %d photos' % len(names))
    t = time.time()
    side = int(job.get('sp_long_side', 3200))
    feats = {}; kps_full = {}
    for n in names:
        im = cv2.imread(os.path.join(img_dir, n)); H, Wd = im.shape[:2]
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.
        g = np.clip(g / max(np.percentile(g, 99), 1e-3), 0, 1)              # exposure normalised (P33 is dark)
        s = side / max(H, Wd); gs = cv2.resize(g, (round(Wd * s), round(H * s)), interpolation=cv2.INTER_AREA)
        m = cv2.imread(os.path.join(mask_dir, n.replace('.jpg', '.png')), 0)
        m = cv2.dilate((m > 0).astype(np.uint8), np.ones((81, 81), np.uint8))
        kp, f = extract(gs); kp = kp / s
        keep = m[np.clip(kp[:, 1].astype(int), 0, H - 1), np.clip(kp[:, 0].astype(int), 0, Wd - 1)] > 0
        feats[n] = subset(f, keep)
        kps_full[n] = (kp[keep] + 0.5).astype(np.float32)   # COLMAP pixel centres are at +0.5
        log('%s %d keypoints on the object' % (n, int(keep.sum())))
    meta['features_s'] = round(time.time() - t, 1)

    # ---- 2. LightGlue on every pair ----
    status('matching every pair')
    t = time.time()
    db_path = W + '/db.db'
    if os.path.exists(db_path):
        os.remove(db_path)
    pycolmap.Database.open(db_path).close()          # import_images needs the database file to exist
    ro = pycolmap.ImageReaderOptions(); ro.camera_model = 'OPENCV'
    pycolmap.import_images(db_path, img_dir, pycolmap.CameraMode.AUTO, names, ro)
    D = pycolmap.Database.open(db_path)
    ids = {im.name: im.image_id for im in D.read_all_images()}
    for n in names:
        D.write_keypoints(ids[n], kps_full[n])
    pairs = []; stat = {}
    for a, b in itertools.combinations(names, 2):
        mm = match(feats[a], feats[b])
        if len(mm) >= 15:
            D.write_matches(ids[a], ids[b], mm); pairs.append('%s %s' % (a, b)); stat['%s-%s' % (a[:3], b[:3])] = int(len(mm))
    D.close()
    open(W + '/pairs.txt', 'w').write('\n'.join(pairs))
    tv = pycolmap.TwoViewGeometryOptions(); tv.ransac.max_error = 4.0
    pycolmap.verify_matches(db_path, W + '/pairs.txt', tv)
    meta['matching_s'] = round(time.time() - t, 1); meta['pairs_with_matches'] = len(pairs)
    json.dump(stat, open(OUT + '/raw_matches%s.json' % tag, 'w'))
    del feats; free()

    # ---- 3. camera solve ----
    status('solving cameras')
    t = time.time()
    sp = W + '/sparse'; os.makedirs(sp, exist_ok=True)
    o = pycolmap.IncrementalPipelineOptions(); o.min_model_size = 3
    o.mapper.abs_pose_min_num_inliers = 12; o.mapper.abs_pose_min_inlier_ratio = 0.15
    o.mapper.init_min_num_inliers = 50; o.mapper.init_min_tri_angle = 6; o.mapper.filter_min_tri_angle = 1.0
    o.mapper.abs_pose_max_error = 8; o.triangulation.min_angle = 1.0
    recs = pycolmap.incremental_mapping(db_path, img_dir, sp, options=o)
    models = []
    for k, r in recs.items():
        models.append({'id': int(k), 'photos': sorted(i.name for i in r.images.values()), 'points': r.num_points3D(),
                       'reproj_px': round(r.compute_mean_reprojection_error(), 3)})
        log('model %s: %d photos %d points %.3f px' % (k, r.num_reg_images(), r.num_points3D(), r.compute_mean_reprojection_error()))
    meta['models'] = models; meta['solve_s'] = round(time.time() - t, 1)
    best = max(recs, key=lambda k: recs[k].num_reg_images()); rec = recs[best]
    best_dir = W + '/best'; os.makedirs(best_dir, exist_ok=True); rec.write(best_dir)
    with tarfile.open(OUT + '/sparse%s.tgz' % tag, 'w:gz') as tf:
        for k in recs:
            tf.add(os.path.join(sp, str(k)), arcname='sparse/%s' % k)
        tf.add(db_path, arcname='db.db')
    reg = sorted(i.name for i in rec.images.values())
    meta['registered'] = reg; meta['not_registered'] = sorted(set(names) - set(reg))
    check_solved(job, len(names), len(reg), rec.num_points3D())
    return dense(job, meta, np, cv2, pycolmap, names, hold, img_dir, fuse_masks, W, best_dir, reg, tag)


def dense(job, meta, np, cv2, pycolmap, names, hold, img_dir, mask_dir, W, best_dir, reg, tag=''):

    # ---- 4. undistort photos and masks ----
    status('undistorting %d photos' % len(reg))
    dn = W + '/dense'
    uo = pycolmap.UndistortCameraOptions(); uo.max_image_size = -1
    pycolmap.undistort_images(dn, best_dir, img_dir, output_type='COLMAP', undistort_options=uo)
    mimg = W + '/maskimg'; os.makedirs(mimg, exist_ok=True)
    for n in reg:
        m = cv2.imread(os.path.join(mask_dir, n.replace('.jpg', '.png')), 0)
        cv2.imwrite(os.path.join(mimg, n), cv2.merge([m, m, m]), [cv2.IMWRITE_JPEG_QUALITY, 100])
    mdn = W + '/maskdense'
    pycolmap.undistort_images(mdn, best_dir, mimg, output_type='COLMAP', undistort_options=uo)
    fmask = W + '/fmask'; os.makedirs(fmask, exist_ok=True)
    for n in reg:
        m = cv2.imread(os.path.join(mdn, 'images', n), 0)
        m = cv2.dilate((m > 127).astype(np.uint8), np.ones((9, 9), np.uint8)) * 255
        cv2.imwrite(os.path.join(fmask, n + '.png'), m)

    # ---- 5. depth for every registered photo, full resolution ----
    urec = pycolmap.Reconstruction(dn + '/sparse')
    by_name = {i.name: i for i in urec.images.values()}
    pts = {n: set(p.point3D_id for p in by_name[n].points2D if p.has_point3D()) for n in reg}
    nsrc = int(job.get('num_sources', 20))
    ctr = np.median(np.array([p.xyz for p in urec.points3D.values()]), 0)
    vdir = {}
    for n in reg:
        c = by_name[n].projection_center(); v = ctr - c; vdir[n] = v / np.linalg.norm(v)
    lines = []
    for n in reg:
        cand = [m for m in reg if m != n and (n in hold or m not in hold)]   # build photos never see a holdout
        if job.get('source_mode') == 'angle':
            # given cameras: the photos' view directions onto the object, not shared points, pick the sources
            # (most similar view first, but at least min_tri_deg apart so depth can be triangulated)
            ang = {m: np.degrees(np.arccos(np.clip(vdir[n] @ vdir[m], -1, 1))) for m in cand}
            cand = [m for m in cand if float(job.get('min_tri_deg', 4)) <= ang[m] <= float(job.get('max_view_deg', 60))]
            src = sorted(cand, key=lambda m: ang[m])[:nsrc]
        else:
            cand.sort(key=lambda m: -len(pts[n] & pts[m]))
            src = [m for m in cand[:nsrc] if len(pts[n] & pts[m]) >= 10]
        if src:
            lines += [n, ', '.join(src)]
    cfg = dn + '/stereo/patch-match.cfg'
    open(cfg, 'w').write('\n'.join(lines) + '\n')
    po = pycolmap.PatchMatchOptions()
    po.max_image_size = int(job.get('mvs_max_image_size', -1)); po.geom_consistency = True; po.filter = True
    po.window_radius = 5; po.num_iterations = 5; po.cache_size = cache_gb(job); meta['cache_gb'] = round(po.cache_size, 1); po.gpu_index = '0'
    po.filter_min_num_consistent = 2
    # cameras solved at 2000 px are good to ~1 px there = ~2 px here, so the 1 px consistency defaults are too strict
    po.geom_consistency_max_cost = float(job.get('geom_max_cost_px', 3.0))
    po.filter_geom_consistency_max_cost = float(job.get('geom_max_cost_px', 3.0))
    status('depth maps (%d photos, full resolution)' % (len(lines) // 2))
    t = time.time()
    if LOCAL:
        log('local test: PatchMatch needs CUDA, stopping after its config'); json.dump(meta, open(OUT + '/meta.json', 'w'), indent=1)
        return
    pycolmap.patch_match_stereo(dn, options=po)
    meta['patch_match_s'] = round(time.time() - t, 1)
    dm = sorted(os.listdir(dn + '/stereo/depth_maps'))
    meta['depth_maps'] = len(dm)
    have = set(lines[0::2])
    have = [n for n in reg if n in have and os.path.exists(dn + '/stereo/depth_maps/%s.geometric.bin' % n)]
    meta['no_depth'] = sorted(set(reg) - set(have)); reg = have

    # ---- 6. fusion: build photos only, then all photos ----
    fo = pycolmap.StereoFusionOptions(); fo.mask_path = fmask; fo.min_num_pixels = int(job.get('fuse_min_pixels', 3))
    fo.max_reproj_error = float(job.get('fuse_reproj_px', 4.0)); fo.max_depth_error = float(job.get('fuse_depth_err', 0.02))
    fo.max_normal_error = float(job.get('fuse_normal_deg', 25)); fo.max_image_size = -1; fo.cache_size = cache_gb(job)
    fused = {}
    cap = job.get('capture_mode')
    for tag, use in ((('build', [n for n in reg if n not in hold]),) if not cap else ()) + (('all', reg),):
        status('fusing %s (%d photos)' % (tag, len(use)))
        t = time.time()
        open(dn + '/stereo/fusion.cfg', 'w').write('\n'.join(use) + '\n')
        ply = W + '/fused_%s.ply' % tag
        fr = pycolmap.stereo_fusion(ply, dn, input_type='geometric', options=fo, output_type='ply')
        if not os.path.exists(ply):
            log('fusion wrote no PLY; exporting its points instead (no normals)'); fr.export_PLY(ply)
        if cap:   # a private capture: the points stay on the pod, only the finished model comes back
            v = read_ply(ply); n0 = len(v)
        else:
            n0 = save_points(ply, OUT + '/fused_%s.npz' % tag, int(job.get('max_points', 4_000_000)))
        fused[tag] = {'photos': len(use), 'points': int(n0), 's': round(time.time() - t, 1)}
        log('fused %s: %d points' % (tag, n0))
    meta['fused'] = fused
    if cap:
        import capture_mesh
        status('making the surface (%d points)' % fused['all']['points'])
        P = np.stack([v['x'], v['y'], v['z']], 1).astype(np.float64)
        N = np.stack([v['nx'], v['ny'], v['nz']], 1).astype(np.float64) if 'nx' in v.dtype.names else np.zeros_like(P)
        C = np.stack([v['red'], v['green'], v['blue']], 1).astype(np.uint8)
        capture_mesh.finish(urec, (P, N, C), job, meta, OUT + '/mesh%s.glb' % tag, log, img_dir=dn + '/images', depth_dir=dn + '/stereo/depth_maps',
                            cam_rec=pycolmap.Reconstruction(best_dir))
        return
    # the filtered depth maps themselves, cropped to each photo's cut-out box, float16, so fusion can be redone off the pod
    status('packing depth maps')
    def read_map(path):
        with open(path, 'rb') as f:
            hdr = b''
            while hdr.count(b'&') < 3:
                hdr += f.read(1)
            w, h, c = map(int, hdr.split(b'&')[:3])
            a = np.fromfile(f, np.float32)
        return np.transpose(a.reshape((w, h, c), order='F'), (1, 0, 2)).squeeze()
    part, size, k, index = {}, 0, 0, {}
    for n in reg:
        d = read_map(dn + '/stereo/depth_maps/%s.geometric.bin' % n)
        m = cv2.imread(os.path.join(fmask, n + '.png'), 0)
        ys, xs = np.nonzero(m > 0)
        if len(xs) == 0:
            continue
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        part[n] = d[y0:y1, x0:x1].astype(np.float16); part[n + '|box'] = np.array([x0, y0, x1, y1]); index[n] = k
        size += part[n].nbytes
        if size > 70_000_000:
            np.savez_compressed(OUT + '/depth_part%d.npz' % k, **part); part, size, k = {}, 0, k + 1
    if part:
        np.savez_compressed(OUT + '/depth_part%d.npz' % k, **part); k += 1
    meta['depth_parts'] = k; meta['depth_index'] = index
    # cameras of the undistorted workspace (PINHOLE), so depth/points can be checked against the photos later
    with tarfile.open(OUT + '/dense_sparse.tgz', 'w:gz') as tf:
        tf.add(dn + '/sparse', arcname='dense_sparse')


def main():
    threading.Thread(target=serve, daemon=True).start()
    threading.Thread(target=watchdog, args=(int(os.environ.get('MAX_POD_S', '5400')),), daemon=True).start()
    meta = {}
    try:
        status('waiting for job upload')
        t = time.time()
        while not os.path.exists(JD + '.ready'):
            if time.time() - t > 1200:
                raise RuntimeError('no job was uploaded within 20 minutes')
            time.sleep(2)
        os.makedirs(JD, exist_ok=True)
        tarfile.open(ROOT + '/job.tgz', mode='r:gz').extractall(JD)
        job = json.load(open(JD + '/job.json'))
        if job.get('capture_mode'):
            sys.path.insert(0, JD)   # capture_mesh.py (and capture_flip.py) travel inside the job archive
        status('installing pycolmap-cuda12 + LightGlue')
        if LOCAL:
            run(job, meta); status('local test finished', 'done'); return
        # libSM/libGL are needed by the pycolmap wheel; torch must stay the image's own build (LightGlue's deps once
        # pulled torch 2.0.1 over it), so it is pinned with a constraints file and LightGlue goes in without deps
        sh('apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libsm6 libice6 libxext6 libgl1 libglib2.0-0 > /dev/null')
        sh('python -c "import torch,torchvision;print(\'torch==\'+torch.__version__.split(\'+\')[0]);print(\'torchvision==\'+torchvision.__version__.split(\'+\')[0])" > /tmp/pins.txt; cat /tmp/pins.txt')
        sh('pip install -q -c /tmp/pins.txt "pycolmap-cuda12==4.2.1" "kornia==0.7.3" "opencv-python-headless==4.10.0.84"')
        sh('pip install -q --no-deps git+https://github.com/cvg/LightGlue.git')
        if job.get('capture_mode'):   # surface making: open3d (needs EGL/gomp; same recipe as pod_2dgs.py)
            sh('DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libegl1 libgomp1 libusb-1.0-0 libx11-6 > /dev/null')
            sh('echo "numpy<2" >> /tmp/pins.txt; pip install -q --ignore-installed blinker; pip install -q -c /tmp/pins.txt open3d')
            sh('python -c "import open3d, torchvision; print(open3d.__version__)"')
        sh('python -c "import pycolmap, torch, lightglue, cv2; print(pycolmap.__version__, pycolmap.has_cuda, torch.__version__, torch.cuda.is_available())"')
        if job.get('capture_mode') and os.path.isdir(JD + '/img_flip'):
            import capture_flip   # an object turned over: two solves, lined up (2026-12-10)
            capture_flip.run_both(run, job, meta, JD, OUT, log, status)
        else:
            run(job, meta)
        meta['pod_total_s'] = round(time.time() - T0, 1)
        json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
        status('finished', 'done')
    except Exception:
        log(traceback.format_exc())
        meta['pod_total_s'] = round(time.time() - T0, 1)
        json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
        status('error', 'failed', error=traceback.format_exc()[-2000:])
    while True:
        time.sleep(30)


if __name__ == '__main__':
    main()
