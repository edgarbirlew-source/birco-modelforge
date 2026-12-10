"""Photo-checked scan finishing (Fine builds), on the CPU: no GPU, no cost. Runs after every Fine build and from the
Uploads "Finish again (free)" button.

Edgar 2026-12-10 on the coffee-table centrepiece (72 photos, "best one yet"): "How do we get rid of the cloudy white
edges and can we get more detailed?" and "I want the software to do it and a plan in place for future models".
What made the cloudy edges (build 20261210T004315Z-8bf8e1, pod meta):
  * the Poisson surface was kept up to 7.6 mm away from any measured point (trim gap = 4 point spacings), so between
    the needles of a branch it spanned a membrane: the branch became a fuzzy slab instead of needles;
  * that membrane and the fattened needle edges took their colour from points that had caught the white wall and
    mantle behind the needles (fused point colours are averages over many photos), then Poisson blended the colours and
    the smoothing step blurred them again.
This step uses the photos themselves as the judge, which works on any scanned object:
  1. mesh_smooth_fill.smooth_fill: crumbs off, small gaps patched, Taubin smoothing, but now no point moves more than
     a few times the measured surface noise (thin parts such as needles, straps and fingers keep their shape);
  2. every vertex is projected into every photo that really sees it (a ray from the camera reaches it first, it faces
     the camera, it is inside the frame) and its colour is read there. Photos are evened out for exposure;
  3. photo agreement: a real surface point looks the same in the photos that see it; a point of "fog" (surface that
     is not really there: webbing, a halo round thin parts, a patch over a see-through gap) shows whatever is behind
     it, so the photos disagree. Faces whose corners the photos disagree on are removed (not if that would remove a
     big share of the model: a shiny or moving subject makes every photo disagree, and then nothing is cut);
  4. colours come from the photos that agree, best views first (no blur), so edges and berries stay crisp; points no
     photo saw keep the smoothed colour;
  5. quality numbers (photo agreement, fog left, colour detail, thin parts kept, unseen surface) and the gate that
     says whether the scan is complete; before/after pictures.
Cameras: the pod writes them into meta.json (capture_mesh.cameras_model_frame, since 2026-12-10). Builds made before
that have none: the photos are solved again here (pycolmap SIFT on the CPU), placed with the printed size sheets and
fitted onto the model (ICP). If neither works the step falls back to the plain smoothing (mesh_smooth_fill) and says so.
Run: python scan_finish.py raw.glb out.glb --photos DIR [--meta meta.json] [--report r.json] [--previews p.jpg]
     [--before model.glb]  (before: what the previews compare against; default the raw scan)
"""
import argparse, json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'gpu'))
import mesh_smooth_fill as msf            # noqa: E402
from capture_mesh import write_glb       # noqa: E402

# Quality gate (provisional, set 2026-12-10 from the centrepiece and slide; see docs/SCAN_QUALITY_PLAN.md)
GATE = {'agreement_min': 0.60, 'fog_max_pct': 8.0, 'thin_kept_min_pct': 85.0, 'unseen_max_pct': 25.0}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- cameras
def project(cam, X):
    """COLMAP camera (model frame) -> pixel u, v (COLMAP convention: pixel centres at +0.5) and depth z."""
    R = np.asarray(cam['R'], float).reshape(3, 3); t = np.asarray(cam['t'], float)
    Xc = X @ R.T + t; z = Xc[:, 2]
    zz = np.where(z > 1e-9, z, 1e-9); x = Xc[:, 0] / zz; y = Xc[:, 1] / zz
    p = list(cam['params']); m = cam['model']
    if m == 'SIMPLE_PINHOLE':
        fx = fy = p[0]; cx, cy = p[1:3]; k = []
    elif m == 'PINHOLE':
        fx, fy, cx, cy = p[:4]; k = []
    elif m == 'SIMPLE_RADIAL':
        fx = fy = p[0]; cx, cy = p[1:3]; k = [p[3]]
    elif m == 'RADIAL':
        fx = fy = p[0]; cx, cy = p[1:3]; k = p[3:5]
    elif m == 'OPENCV':
        fx, fy, cx, cy = p[:4]; k = p[4:8]
    else:
        raise ValueError('camera model %s not handled' % m)
    if k:
        r2 = x * x + y * y
        rad = 1 + k[0] * r2 + (k[1] * r2 * r2 if len(k) > 1 else 0)
        dx = dy = 0
        if len(k) == 4:
            p1, p2 = k[2], k[3]
            dx = 2 * p1 * x * y + p2 * (r2 + 2 * x * x); dy = p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
        x, y = x * rad + dx, y * rad + dy
    return fx * x + cx, fy * y + cy, z


def centre_of(cam):
    R = np.asarray(cam['R'], float).reshape(3, 3)
    return -R.T @ np.asarray(cam['t'], float)


def solve_cameras(photo_dir, names, V, job, work):
    """Builds made before cameras were kept: solve the photos again (SIFT, CPU), find the size sheets, put the cameras
    in the model's frame (capture_mesh.frame, same as the pod), then fit the solved points onto the model (ICP)."""
    import pycolmap, open3d as o3d
    import capture_mesh as cm
    os.makedirs(work, exist_ok=True)
    db = os.path.join(work, 'db.db'); sp = os.path.join(work, 'sparse'); os.makedirs(sp, exist_ok=True)
    if os.path.exists(db):
        os.remove(db)
    t0 = time.time()
    eo = pycolmap.FeatureExtractionOptions() if hasattr(pycolmap, 'FeatureExtractionOptions') else None
    so = pycolmap.SiftExtractionOptions()
    for k, v in (('max_image_size', 2000), ('max_num_features', 8192)):
        try:
            setattr(so, k, v)
        except AttributeError:
            pass
    ro = pycolmap.ImageReaderOptions(); ro.camera_model = 'OPENCV'
    kw = dict(database_path=db, image_path=photo_dir, image_names=names, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro)
    try:
        if eo is not None:
            eo.sift = so; eo.max_image_size = 2000; eo.num_threads = -1; eo.use_gpu = False
            pycolmap.extract_features(extraction_options=eo, device=pycolmap.Device.cpu, **kw)
        else:
            pycolmap.extract_features(sift_options=so, device=pycolmap.Device.cpu, **kw)
    except TypeError:
        pycolmap.extract_features(db, photo_dir, image_names=names, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro, sift_options=so)
    log('solve: features %.0f s' % (time.time() - t0))
    t1 = time.time()
    try:
        pycolmap.match_exhaustive(db, device=pycolmap.Device.cpu)
    except TypeError:
        pycolmap.match_exhaustive(db)
    log('solve: matching %.0f s' % (time.time() - t1))
    t1 = time.time()
    o = pycolmap.IncrementalPipelineOptions(); o.min_model_size = 3
    recs = pycolmap.incremental_mapping(db, photo_dir, sp, options=o)
    if not recs:
        raise RuntimeError('the photos did not solve again on the CPU')
    rec = recs[max(recs, key=lambda k: recs[k].num_reg_images())]
    log('solve: %d of %d photos placed, %d points, %.2f px, %.0f s' % (rec.num_reg_images(), len(names), rec.num_points3D(), rec.compute_mean_reprojection_error(), time.time() - t1))
    sheets = cm.find_sheets(rec, photo_dir, sorted(i.name for i in rec.images.values()), log=log)
    centre, Rm, mpu, _ = cm.frame(rec, job, sheets, log=log)
    s = mpu or 1.0
    P = np.array([p.xyz for p in rec.points3D.values()])
    Q = ((P - centre) @ Rm.T) * s
    if sheets.get('found'):
        Q[:, 1] -= float(((sheets['floor_point'] - centre) @ Rm[1]) * s)
    # the model: bounding box and points for the fit
    lo, hi = V.min(0), V.max(0); size = float(np.linalg.norm(hi - lo))
    if not sheets.get('found'):          # no sheet: scale and place by the subject's extent (rough; ICP refines)
        inn = np.hypot(Q[:, 0], Q[:, 2]) < np.percentile(np.hypot(Q[:, 0], Q[:, 2]), 30)
        ext = np.ptp(Q[inn], 0).max() if inn.sum() > 50 else np.ptp(Q, 0).max()
        k = float(np.ptp(V, 0).max() / max(ext, 1e-9)); Q *= k; s *= k
    tgt = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(V))
    best = None
    for dy in np.linspace(-0.1, 0.1, 9) * (hi[1] - lo[1]):      # the pod also dropped the model onto y = 0
        A = np.eye(4); A[1, 3] = dy
        Qs = Q + [0, dy, 0]
        inside = np.all((Qs > lo - 0.05 * size) & (Qs < hi + 0.05 * size), 1)
        if inside.sum() < 200:
            continue
        src = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Q[inside]))
        reg = None
        for th in (0.03 * size, 0.01 * size, 0.004 * size):
            reg = o3d.pipelines.registration.registration_icp(src, tgt, th, A if reg is None else reg.transformation,
                                                              o3d.pipelines.registration.TransformationEstimationPointToPoint(with_scaling=not sheets.get('found')))
        d = np.asarray(src.transform(reg.transformation).compute_point_cloud_distance(tgt))
        score = float(np.median(d))
        if best is None or score < best[0]:
            best = (score, reg.transformation.copy(), float(np.mean(d < 0.004 * size)))
    if best is None:
        raise RuntimeError('the solved photos did not overlap the model')
    med, T, share = best
    log('solve: fitted onto the model, median distance %.2f mm, %.0f%% of points within %.1f mm' % (med * 1000, share * 100, 0.004 * size * 1000))
    if med > 0.004 * size or share < 0.3:
        raise RuntimeError('the solved photos did not fit the model (median %.1f mm)' % (med * 1000))
    sc = float(np.cbrt(np.linalg.det(T[:3, :3]))); Ri = T[:3, :3] / sc
    # model point Y = sc * Ri * (s * Rm (X - centre) - floor) + ti  ->  Y = A X + b
    A = sc * s * (Ri @ Rm)
    b = T[:3, 3] + sc * (Ri @ (-s * Rm @ centre - ([0, float(((sheets['floor_point'] - centre) @ Rm[1]) * s), 0] if sheets.get('found') else 0)))
    cams = cm.cameras_model_frame(rec, A, b)
    info = {'how': 'solved again on the CPU', 'photos_placed': rec.num_reg_images(), 'photos': len(names), 'sheets': bool(sheets.get('found')),
            'fit_median_mm': round(med * 1000, 2), 'fit_share': round(share, 3), 'seconds': round(time.time() - t0)}
    return cams, info


# ---------------------------------------------------------------- photo evidence
def load_photo(path, long_side):
    import cv2
    im = cv2.imread(path, cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)   # COLMAP reads the stored pixels, no EXIF turn
    if im is None:
        return None, 1.0
    h, w = im.shape[:2]; s = min(1.0, long_side / max(h, w))
    if s < 1:
        im = cv2.resize(im, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
    return im[:, :, ::-1].astype(np.float32) / 255., s


def evidence(V, F, N, cams, photo_dir, long_side=2000, cos_min=0.25):
    """For every vertex and every photo that sees it: the photo's colour there and a weight (how head-on and how near).
    Returns S (nv, nc, 3) float16 colours (NaN = not seen), W (nv, nc) weights, names."""
    import cv2, open3d as o3d
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.core.Tensor(V.astype(np.float32)), o3d.core.Tensor(F.astype(np.uint32)))
    edge = float(np.median(np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1)))
    size = float(np.linalg.norm(np.ptp(V, 0)))
    eps = max(3 * edge, 0.0015 * size)
    S = np.full((len(V), len(cams), 3), np.nan, np.float16); W = np.zeros((len(V), len(cams)), np.float32)
    used = []
    for k, cam in enumerate(cams):
        im, s = load_photo(os.path.join(photo_dir, cam['name']), long_side)
        if im is None:
            continue
        if abs(im.shape[1] / s - cam['w']) > 2 or abs(im.shape[0] / s - cam['h']) > 2:
            log('photo %s is %dx%d, its camera says %dx%d: skipped' % (cam['name'], im.shape[1] / s, im.shape[0] / s, cam['w'], cam['h'])); continue
        C = centre_of(cam)
        u, v, z = project(cam, V)
        ok = (z > 0) & (u > 1) & (v > 1) & (u < cam['w'] - 2) & (v < cam['h'] - 2)
        d = V - C; dist = np.linalg.norm(d, axis=1); dirs = d / np.maximum(dist[:, None], 1e-12)
        cosv = -(N * dirs).sum(1)
        ok &= cosv > cos_min
        idx = np.where(ok)[0]
        if not len(idx):
            continue
        rays = np.hstack([np.repeat(C[None], len(idx), 0), dirs[idx]]).astype(np.float32)
        hit = scene.cast_rays(o3d.core.Tensor(rays))['t_hit'].numpy()
        vis = hit > dist[idx] - eps
        idx = idx[vis]
        mx = ((u[idx] - 0.5) * s).astype(np.float32); my = ((v[idx] - 0.5) * s).astype(np.float32)
        col = np.empty((len(idx), 3), np.float32)
        for a in range(0, len(idx), 30000):   # cv2.remap takes at most 32767 rows (centrepiece, 2026-12-10)
            col[a:a + 30000] = cv2.remap(im, mx[a:a + 30000, None], my[a:a + 30000, None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).reshape(-1, 3)
        S[idx, k] = col
        W[idx, k] = (cosv[idx] ** 2) / np.maximum(dist[idx], 1e-6) ** 2
        used.append(cam['name'])
    W /= max(float(np.percentile(W[W > 0], 90)) if (W > 0).any() else 1.0, 1e-12)
    log('photos: %d used, vertices seen by a median of %d photos' % (len(used), int(np.median((W > 0).sum(1)))))
    return S, W, used


def consensus(S, W, tau=0.08, top=8):
    """Per vertex: the colour most of the (weighted) photos agree on, and how much of the weight agrees with it.
    Candidates are the best `top` views; the winner has the most weight within tau (sRGB distance)."""
    nv, nc = W.shape
    col = np.full((nv, 3), np.nan); agree = np.full(nv, np.nan); nseen = (W > 0).sum(1); agree_n = np.full(nv, np.nan)
    for a in range(0, nv, 4000):
        Sa = S[a:a + 4000].astype(np.float32); Wa = W[a:a + 4000]
        order = np.argsort(-Wa, 1)[:, :top]
        cand = np.take_along_axis(Sa, order[..., None], 1)                      # (b, top, 3)
        dd = np.linalg.norm(cand[:, :, None, :] - Sa[:, None, :, :], axis=3)    # (b, top, nc)
        inn = (dd < tau) & (Wa[:, None, :] > 0)
        sup = (inn * Wa[:, None, :]).sum(2)
        sup = np.where(np.isnan(cand[..., 0]), -1, sup)
        best = sup.argmax(1)
        m = inn[np.arange(len(best)), best]                                     # (b, nc) the agreeing photos
        w2 = np.where(m, Wa, 0) ** 2
        tot = Wa.sum(1)
        c = np.nansum(np.where(m[..., None], Sa, 0) * w2[..., None], 1) / np.maximum(w2.sum(1), 1e-12)[:, None]
        has = (tot > 0) & (sup[np.arange(len(best)), best] > 0)
        col[a:a + 4000][has] = c[has]
        agree[a:a + 4000][has] = (sup[np.arange(len(best)), best] / np.maximum(tot, 1e-12))[has]
        agree_n[a:a + 4000][has] = (m.sum(1) / np.maximum((Wa > 0).sum(1), 1))[has]
    return col, agree, nseen, agree_n


def even_exposure(S, W, col, rounds=2):
    """Phones change exposure from photo to photo: scale each photo's colours so they match the agreed colours."""
    gains = np.ones((S.shape[1], 3))
    for _ in range(rounds):
        for k in range(S.shape[1]):
            m = (W[:, k] > 0) & ~np.isnan(col[:, 0])
            if m.sum() < 200:
                continue
            s = S[m, k].astype(np.float32)
            g = np.median(col[m], 0) / np.maximum(np.median(s, 0), 1e-3)
            g = np.clip(g, 0.6, 1.6); gains[k] *= g
            S[m, k] = np.clip(s * g, 0, 1).astype(np.float16)
            S[~m, k] = np.where(np.isnan(S[~m, k]), S[~m, k], np.clip(S[~m, k].astype(np.float32) * g, 0, 1)).astype(np.float16)
        col = consensus(S, W)[0]
    return S, gains


# ---------------------------------------------------------------- quality
def colour_detail(C, F):
    ptr, idx = msf.neighbours(F, len(C))
    return float(np.median(np.linalg.norm(C - msf.ring_mean(C, ptr, idx), axis=1)))


def thickness(V, F, N, scene=None):
    """How thick the model is at each vertex: distance along the inward normal to the other side (inf if none)."""
    import open3d as o3d
    if scene is None:
        scene = o3d.t.geometry.RaycastingScene(); scene.add_triangles(o3d.core.Tensor(V.astype(np.float32)), o3d.core.Tensor(F.astype(np.uint32)))
    off = 1e-4 * float(np.linalg.norm(np.ptp(V, 0)))
    rays = np.hstack([V - N * off, -N]).astype(np.float32)
    return scene.cast_rays(o3d.core.Tensor(rays))['t_hit'].numpy()


def render(V, F, C, views, size=480):
    """Unlit vertex colours with a little shading, from a few directions around the model (no GPU, ray casting)."""
    import open3d as o3d
    scene = o3d.t.geometry.RaycastingScene(); scene.add_triangles(o3d.core.Tensor(V.astype(np.float32)), o3d.core.Tensor(F.astype(np.uint32)))
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    out = []
    for eye, at, fov in views:
        f = at - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
        t = np.tan(np.radians(fov) / 2)
        ys, xs = np.mgrid[0:size, 0:size]
        dx = ((xs + 0.5) / size * 2 - 1) * t; dy = (1 - (ys + 0.5) / size * 2) * t
        d = f[None, None] + dx[..., None] * r + dy[..., None] * u; d /= np.linalg.norm(d, axis=2, keepdims=True)
        rays = np.concatenate([np.broadcast_to(eye, d.shape), d], 2).reshape(-1, 6).astype(np.float32)
        a = scene.cast_rays(o3d.core.Tensor(rays))
        pid = a['primitive_ids'].numpy(); uv = a['primitive_uvs'].numpy(); hit = pid != scene.INVALID_ID
        img = np.tile(np.array([0.13, 0.16, 0.21]), (len(pid), 1))
        p = pid[hit]; w1, w2 = uv[hit, 0], uv[hit, 1]
        c = C[F[p, 0]] * (1 - w1 - w2)[:, None] + C[F[p, 1]] * w1[:, None] + C[F[p, 2]] * w2[:, None]
        sh = np.abs((fn[p] * rays[hit, 3:]).sum(1))
        img[hit] = c * (0.72 + 0.28 * sh)[:, None]
        out.append((np.clip(img.reshape(size, size, 3), 0, 1) * 255).astype(np.uint8))
    return out


def preview_sheet(path, before, after, labels=('Before', 'After')):
    """Before (top row) and after (bottom row) from the same views, as one JPEG."""
    import cv2
    Vb, Fb, Cb = before; Va, Fa, Ca = after
    lo, hi = Va.min(0), Va.max(0); c = (lo + hi) / 2; R = float(np.linalg.norm(hi - lo))
    top = np.array([c[0], lo[1] + 0.8 * (hi[1] - lo[1]), c[2]])
    views = [(c + np.array([0.0, 0.25, 1.0]) * 1.3 * R, c, 45), (c + np.array([1.0, 0.25, 0.0]) * 1.3 * R, c, 45),
             (c + np.array([-0.7, 0.35, -0.7]) * 1.3 * R, c, 45), (top + np.array([0.35, 0.15, 0.6]) * 0.55 * R, top, 40)]
    rows = []
    for (V, F, C), lab in zip((before, after), labels):
        ims = render(V, F, C, views)
        row = np.hstack(ims)[:, :, ::-1].copy()
        cv2.putText(row, lab, (12, 36), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2, cv2.LINE_AA)
        rows.append(row)
    cv2.imwrite(path, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])


def remove_floor(V, F, C, band=0.02):
    """An object or person stands on y = 0 (the printed sheet or the lowest points). The table or floor under it often
    comes along as a flat round patch (Dr Pepper bottle, 2026-12-10). Removed: faces in the bottom band (2% of the
    height, at least 5 mm, at most 2 cm) that face straight up and reach out past the object's own outline above the
    band. Anything under the object's own outline stays (its base)."""
    h = float(np.ptp(V[:, 1])); top = float(V[:, 1].min()) + float(np.clip(band * h, 0.005, 0.02))
    cen = V[F].mean(1)
    above = V[:, 1] > top + 0.5 * (top - V[:, 1].min())
    if above.sum() < 50:
        return V, F, C, {'faces': 0}
    from scipy.spatial import cKDTree
    # how far each low face is, sideways, from the object above the band
    tree = cKDTree(V[above][:, [0, 2]]); dside, _ = tree.query(cen[:, [0, 2]])
    # in the band and out past the object's outline: floor whatever its facing (its torn rim stands up)
    bad = (cen[:, 1] < top) & (dside > max(0.02 * h, 0.004))
    if not bad.any() or bad.mean() > 0.8:
        return V, F, C, {'faces': 0}
    F2 = F[~bad]; used = np.zeros(len(V), bool); used[F2.ravel()] = True
    rm = -np.ones(len(V), np.int64); rm[used] = np.arange(used.sum())
    return V[used], rm[F2], C[used], {'faces': int(bad.sum()), 'band_m': round(top - float(V[:, 1].min()), 4)}


# ---------------------------------------------------------------- the step
def finish(V, F, C, photo_dir=None, meta=None, job=None, work='/tmp/scan_finish', fog_level=0.5, fog_rel=0.75, min_views=5,
           max_trim=0.30, smooth_args=None):
    """raw scan -> (V, F, N, C, report). Without photos or cameras it is the plain smoothing step."""
    import open3d as o3d
    t0 = time.time()
    rep = {'version': 2}
    size = float(np.linalg.norm(np.ptp(V, 0)))
    if (job or {}).get('mode', 'object') in ('object', 'person'):
        V, F, C, rep['floor_removed'] = remove_floor(V, F, C)
    # 1. smoothing that keeps detail (noise-capped), crumbs, small gaps (see-through ones are judged by the photos below)
    # loose pieces are judged by the photos below (a berry or a needle tip can be a separate piece): only dust goes here
    S1, F1, N1, C1, srep = msf.smooth_fill(V, F, C, **{'island': 0.0005, **(smooth_args or {})}, log=lambda *a: None)
    rep['smooth'] = srep
    cams, cinfo = None, None
    names = sorted(f for f in os.listdir(photo_dir) if f.lower().endswith('.jpg')) if photo_dir and os.path.isdir(photo_dir) else []
    if names and meta and meta.get('cameras_model_frame'):
        cams = [c for c in meta['cameras_model_frame'] if c['name'] in names]; cinfo = {'how': 'kept by the GPU build', 'photos_placed': len(cams), 'photos': len(names)}
    elif names:
        try:
            cams, cinfo = solve_cameras(photo_dir, names, V, job or (meta or {}).get('job', {}), work)
        except Exception as e:
            cinfo = {'how': 'not available', 'error': str(e)[:300]}
            log('photo check skipped:', e)
    rep['cameras'] = cinfo or {'how': 'not available', 'error': 'no photos'}
    if not cams:
        Co, fl = msf.clean_colours(C1, F1)
        rep['photo_check'] = False
        rep['quality'] = {'photo_check': False}
        rep['complete'] = {'ok': False, 'why': ['the photos could not be used to check the model (%s)' % rep['cameras'].get('error', 'no cameras')]}
        return S1, F1, N1, Co, rep
    # 2-3. photo evidence on the smoothed model, exposure evened out, agreement
    S, W, used = evidence(S1, F1, N1, cams, photo_dir)
    col = consensus(S, W)[0]
    S, gains = even_exposure(S, W, col)
    col, _, nseen, agree = consensus(S, W)     # agreement: the share of the photos that see a point and agree on it
    seen = nseen >= 1; judged = nseen >= min_views
    # fog is a patch, not a single point: judge each point with its neighbours (two rings), which steadies the count
    ptr, idx = msf.neighbours(F1, len(S1))
    ag = np.where(judged, agree, np.nan)[:, None]
    for _ in range(2):
        ag = np.where(np.isnan(ag), ag, np.nan_to_num(msf.ring_mean(np.nan_to_num(ag, nan=0.0), ptr, idx) / np.maximum(msf.ring_mean((~np.isnan(ag)).astype(float), ptr, idx), 1e-9), nan=0.0))
    agree = np.where(judged, ag[:, 0], agree)
    # fog: far below what this model's surface typically gets (real photos never agree perfectly: light, blur, fit)
    typical = float(np.nanmedian(agree[judged])) if judged.any() else 1.0
    fog_cut = min(fog_level, fog_rel * typical)
    rep['fog_cut'] = round(fog_cut, 3)
    fog = judged & (agree < fog_cut)
    rep['fog_before_pct'] = round(100 * fog.sum() / max(judged.sum(), 1), 2)
    rep['agreement_before'] = round(float(np.nanmedian(agree[judged])), 3) if judged.any() else None
    # thin parts the photos agree are real (for the "kept" check after)
    th = thickness(S1, F1, N1)
    thin_cut = max(0.004, 0.004 * size) if (meta or {}).get('scale_by') == 'marker' else 0.004 * size
    real_thin = (th < thin_cut) & judged & (agree >= 0.5)
    # 3. remove fog: faces with two or more fog corners, unless that would take a big share (shiny / moving subject)
    bad = fog[F1].sum(1) >= 2
    trimmed = False
    if bad.mean() <= max_trim:
        keepF = F1[~bad]; trimmed = True
    else:
        keepF = F1
        log('photo check: %.0f%% of the faces disagree with the photos; nothing cut (shiny or moving subject?)' % (100 * bad.mean()))
    rep['fog_faces_removed'] = int(bad.sum()) if trimmed else 0
    # small loose pieces: kept when the photos agree they are real (a berry, a needle tip), else removed as crumbs
    tl, nc = msf.pieces(keepF, len(S1))
    ag_v = np.where(judged, agree, np.nan)
    pa = np.full(len(nc), np.nan)
    if len(keepF):
        vt = np.repeat(tl, 3); av = ag_v[keepF.ravel()]; ok_ = ~np.isnan(av)
        sm = np.bincount(vt[ok_], av[ok_], minlength=len(nc)); ct = np.bincount(vt[ok_], minlength=len(nc))
        pa = np.where(ct > 0, sm / np.maximum(ct, 1), np.nan)
    real_piece = (nc >= 30) & (np.nan_to_num(pa, nan=0.0) >= max(fog_cut + 0.15, 0.75 * typical))
    small = (nc[tl] < 0.01 * nc.max()) & ~real_piece[tl]
    rep['pieces'] = {'kept_small_real': int(((nc < 0.01 * nc.max()) & real_piece & (nc > 0)).sum()), 'crumbs_removed': int(len(np.unique(tl[small])))}
    keepF = keepF[~small]
    used_v = np.zeros(len(S1), bool); used_v[keepF.ravel()] = True
    remap = -np.ones(len(S1), np.int64); remap[used_v] = np.arange(used_v.sum())
    V2, F2 = S1[used_v], remap[keepF]
    # 4. colours from the photos that agree; unseen points keep the smoothed colour (flecks fixed)
    Cs, _ = msf.clean_colours(C1, F1, blur=1)
    C2 = np.where(np.isnan(col[:, :1]), Cs, col)[used_v]
    thin_kept = real_thin[used_v].sum() / max(real_thin.sum(), 1)
    N2 = msf.vertex_normals(V2, F2)
    a2, j2, s2 = agree[used_v], judged[used_v], seen[used_v]
    q = {'photo_check': True, 'photos_used': len(used),
         'agreement': round(float(np.nanmedian(a2[j2])), 3) if j2.any() else None,
         'fog_pct': round(100 * float((j2 & (a2 < fog_cut)).sum()) / max(j2.sum(), 1), 2),
         'fog_before_pct': rep['fog_before_pct'],
         'colour_detail_before': round(colour_detail(C1, F1) * 1000, 2), 'colour_detail': round(colour_detail(C2, F2) * 1000, 2),
         'thin_parts': int(real_thin.sum()), 'thin_kept_pct': round(100 * float(thin_kept), 1),
         'unseen_pct': round(100 * float((~s2).sum()) / max(len(s2), 1), 1),
         'exposure_gain_range': [round(float(gains.min()), 2), round(float(gains.max()), 2)]}
    rep['quality'] = q
    why = []
    if q['agreement'] is None or q['agreement'] < GATE['agreement_min']:
        why.append('the photos agree with the model only %s (needs %.2f)' % (q['agreement'], GATE['agreement_min']))
    if q['fog_pct'] > GATE['fog_max_pct']:
        why.append('%.1f%% of the surface is still fog (needs %.0f%% or less)' % (q['fog_pct'], GATE['fog_max_pct']))
    if real_thin.sum() >= 50 and q['thin_kept_pct'] < GATE['thin_kept_min_pct']:
        why.append('only %.0f%% of the thin parts were kept (needs %.0f%%)' % (q['thin_kept_pct'], GATE['thin_kept_min_pct']))
    if q['unseen_pct'] > GATE['unseen_max_pct']:
        why.append('%.0f%% of the surface was seen by no photo (needs %.0f%% or less)' % (q['unseen_pct'], GATE['unseen_max_pct']))
    rep['complete'] = {'ok': not why, 'why': why, 'gate': GATE}
    rep['out'] = {'vertices': int(len(V2)), 'triangles': int(len(F2)), 'dims_m': [round(float(d), 4) for d in np.ptp(V2, 0)]}
    rep['seconds'] = round(time.time() - t0)
    return V2, F2, N2, C2, rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--photos', default=''); ap.add_argument('--meta', default='')
    ap.add_argument('--report', default=''); ap.add_argument('--previews', default=''); ap.add_argument('--before', default='')
    ap.add_argument('--work', default='/tmp/scan_finish')
    ap.add_argument('--fog', type=float, default=0.5)
    a = ap.parse_args()
    V, F, C = msf.read_glb(a.src)
    meta = json.load(open(a.meta)) if a.meta and os.path.exists(a.meta) else None
    Vo, Fo, No, Co, rep = finish(V, F, C, a.photos or None, meta, (meta or {}).get('job'), a.work, fog_level=a.fog)
    try:   # what is still open underneath and elsewhere, on the finished model (2026-12-10, low lap / turned-over capture)
        rep['openings'] = msf.openings(Vo, Fo)
    except Exception as e:
        rep['openings_error'] = str(e)[:200]
    if (meta or {}).get('flip'):
        rep['flip'] = meta['flip']
    write_glb(a.dst, Vo, Fo, No, np.clip(Co, 0, 1) * 255, name='finished')
    if a.previews:
        try:
            before = msf.read_glb(a.before) if a.before else (V, F, C)
            preview_sheet(a.previews, before, (Vo, Fo, Co))
            rep['previews'] = True
        except Exception as e:
            rep['previews'] = 'failed: %s' % str(e)[:200]
    log(json.dumps(rep))
    if a.report:
        json.dump(rep, open(a.report, 'w'), indent=1)


if __name__ == '__main__':
    main()
