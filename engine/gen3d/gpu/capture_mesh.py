"""Fine capture build (Capture page, "Fine build"): the measured part after COLMAP, run INSIDE the pod by pod_colmap.py.

pod_colmap.py solves the cameras from every capture photo and fuses PatchMatch depth into points. This module then
  1. finds the printed size sheets (host/public/capture/marker.html, ArUco DICT_4X4_50, 70 mm squares) in the photos,
     triangulates their corners with the solved cameras and fits them to the printed layout: true size, the floor and
     which way is up. No sheet: up comes from the phone (held upright all round the orbit) and the size is left to the
     app (typical height or length), reported as scale_by 'none'.
  2. keeps only the subject: drops points floating in front of what other photos saw (smeared edges), then keeps
     what is inside the orbit, above the floor, and in the cut-out masks for a person.
  3. turns the points into a closed surface (Poisson), trims what the photos never saw (low density, then anything
     farther than a few point spacings from a measured point), keeps the target triangle
     count, and writes mesh.glb: metres, Y up, the subject's front (the photo the phone took facing it) toward +Z,
     standing on y = 0, centred, colours from the photos as vertex colours (unlit, so the photo light is not lit twice).
It is sent inside the job archive (runpod_run.pack_raw) rather than as pod code, which travels in the pod's settings.
Also: make_masks() cuts a person out of each photo before fusion (torchvision DeepLabV3, weights from pytorch.org).
"""
import json, os, struct
import numpy as np

SIDE_M = 0.070
CENTRES_MM = [(-45, -60), (45, -60), (45, 60), (-45, 60)]   # must match tools/make_marker_sheet.py
DICT = 'DICT_4X4_50'


def sheet_points(mid):
    """Printed corners of marker `mid` (OpenCV order TL, TR, BR, BL) in its sheet's frame, metres; and the sheet number."""
    sheet, k = divmod(int(mid), 4)
    cx, cy = CENTRES_MM[k]; h = SIDE_M * 500
    pts = np.array([[cx - h, cy - h], [cx + h, cy - h], [cx + h, cy + h], [cx - h, cy + h]], float) / 1000.
    return sheet, np.c_[pts, np.zeros(4)]


def triangulate(Ps, uvs):
    """Linear (DLT) triangulation of one point seen by 3x4 projection matrices Ps at pixels uvs."""
    A = []
    for P, (u, v) in zip(Ps, uvs):
        A.append(u * P[2] - P[0]); A.append(v * P[2] - P[1])
    _, _, Vt = np.linalg.svd(np.array(A))
    X = Vt[-1]
    return X[:3] / X[3]


def reproj(P, X):
    x = P @ np.r_[X, 1.]
    return x[:2] / x[2], x[2]


def similarity(A, B):
    """Umeyama: s, R, t with B ~ s R A + t (A, B: n x 3). Works for coplanar A (the sheet) with n >= 3."""
    ma, mb = A.mean(0), B.mean(0); a, b = A - ma, B - mb
    U, S, Vt = np.linalg.svd(b.T @ a / len(A))
    D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt)) or 1.
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / ((a ** 2).sum() / len(A))
    return s, R, mb - s * R @ ma


def cam_pose(im):
    cfw = im.cam_from_world
    cfw = cfw() if callable(cfw) else cfw
    M = np.asarray(cfw.matrix())
    return M[:, :3], M[:, 3]


def find_sheets(rec, img_dir, names, log=print):
    """Size, floor and up from the printed sheets seen in the (undistorted, pinhole) photos of reconstruction `rec`."""
    import cv2
    det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, DICT)), cv2.aruco.DetectorParameters())
    try:
        p = det.getDetectorParameters(); p.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX; det.setDetectorParameters(p)
    except Exception:
        pass
    by_name = {i.name: i for i in rec.images.values()}
    obs = {}          # (marker id, corner) -> [(P, uv)]
    centres = []; seen = {}
    for n in names:
        im = by_name.get(n)
        if im is None:
            continue
        g = cv2.imread(os.path.join(img_dir, n), 0)
        if g is None:
            continue
        corners, ids, _ = det.detectMarkers(g)
        R, t = cam_pose(im)
        centres.append(-R.T @ t)
        if ids is None:
            continue
        K = np.asarray(rec.cameras[im.camera_id].calibration_matrix())
        P = K @ np.c_[R, t]
        for c, mid in zip(corners, ids.ravel()):
            if mid > 7:            # only the printed sheets' ids (0-3 sheet A, 4-7 sheet B)
                continue
            seen[int(mid)] = seen.get(int(mid), 0) + 1
            for k in range(4):
                obs.setdefault((int(mid), k), []).append((P, c[0][k].astype(float)))
    out = {'found': False, 'photos_with_markers': seen}
    pts = {}
    for key, o in obs.items():
        if len(o) < 2:
            continue
        Ps = [q[0] for q in o]; uvs = [q[1] for q in o]
        X = triangulate(Ps, uvs)
        err = np.array([np.linalg.norm(reproj(P, X)[0] - uv) for P, uv in o])
        keep = err < max(3.0, np.median(err) * 3)
        if keep.sum() >= 2 and keep.sum() < len(o):
            X = triangulate([Ps[i] for i in np.where(keep)[0]], [uvs[i] for i in np.where(keep)[0]])
        if keep.sum() >= 2 and all(reproj(Ps[i], X)[1] > 0 for i in np.where(keep)[0]):
            pts[key] = X
    fits = []
    for sheet in (0, 1):
        keys = [k for k in pts if k[0] // 4 == sheet]
        if len({k[0] for k in keys}) < 1 or len(keys) < 4:
            continue
        A = np.array([sheet_points(m)[1][k] for m, k in keys]); B = np.array([pts[k] for k in keys])
        s, R, t = similarity(A, B)
        res = B - (s * (R @ A.T).T + t)
        rms_mm = float(np.sqrt((res ** 2).sum(1).mean()) / s * 1000)
        normal = R @ np.array([0., 0., 1.])
        cc = np.mean(centres, 0) if centres else t + normal
        if normal @ (cc - t) < 0:
            normal = -normal          # the cameras are above the floor
        markers = sorted({k[0] for k in keys})
        log('size sheet %s: markers %s, %d corners, %.2f mm fit, %.4f world units per metre' % ('AB'[sheet], markers, len(keys), rms_mm, s))
        if rms_mm > 6:
            log('size sheet %s ignored: corners do not fit the printed layout (%.1f mm)' % ('AB'[sheet], rms_mm)); continue
        fits.append({'sheet': 'AB'[sheet], 'markers': markers, 'corners': len(keys), 'rms_mm': round(rms_mm, 2),
                     'units_per_m': float(s), 'normal': normal, 'origin': t, 'w': len(keys) / max(rms_mm, 0.3)})
    if not fits:
        return out
    w = np.array([f['w'] for f in fits])
    upm = float(np.exp((w * np.log([f['units_per_m'] for f in fits])).sum() / w.sum()))
    nrm = sum(f['w'] * f['normal'] for f in fits); nrm /= np.linalg.norm(nrm)
    out.update(found=True, units_per_m=upm, up=nrm, floor_point=fits[0]['origin'],
               sheets=[{k: v for k, v in f.items() if k not in ('normal', 'origin', 'w')} for f in fits])
    if len(fits) == 2:
        out['sheets_agree_pct'] = round(abs(fits[0]['units_per_m'] / fits[1]['units_per_m'] - 1) * 100, 2)
    return out


def orbit(rec):
    """Camera centres, the phone's mean up direction, and the point all the cameras look at (least squares)."""
    C, U, F = [], [], []
    for im in rec.images.values():
        R, t = cam_pose(im)
        C.append(-R.T @ t); U.append(-R[1]); F.append(R[2])
    C, U, F = map(np.array, (C, U, F))
    A = np.zeros((3, 3)); b = np.zeros(3)
    for c, f in zip(C, F):
        M = np.eye(3) - np.outer(f, f); A += M; b += M @ c
    centre = np.linalg.lstsq(A, b, rcond=None)[0]
    up = U.mean(0); up /= np.linalg.norm(up)
    return C, up, centre


def srgb_to_linear(c):
    c = c.astype(np.float64) / 255.
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def write_glb(path, V, F, N=None, C=None, name='capture'):
    """Minimal glTF 2.0 binary: one mesh, float positions/normals, linear vertex colours (u16), u32 indices, unlit."""
    V = np.ascontiguousarray(V, np.float32); F = np.ascontiguousarray(F, np.uint32)
    chunks, views, accs = [], [], []
    off = 0

    def add(arr, target, comp, typ, count, norm=False, mm=False):
        nonlocal off
        b = arr.tobytes(); pad = (-len(b)) % 4
        views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': target})
        a = {'bufferView': len(views) - 1, 'componentType': comp, 'count': count, 'type': typ}
        if norm:
            a['normalized'] = True
        if mm:
            a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        accs.append(a); chunks.append(b + b'\0' * pad); off += len(b) + pad
        return len(accs) - 1

    attrs = {'POSITION': add(V, 34962, 5126, 'VEC3', len(V), mm=True)}
    if N is not None:
        Nn = np.asarray(N, np.float32); Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-8)
        attrs['NORMAL'] = add(np.ascontiguousarray(Nn), 34962, 5126, 'VEC3', len(V))
    if C is not None:
        lin = np.clip(np.round(srgb_to_linear(np.asarray(C)) * 65535), 0, 65535).astype(np.uint16)
        attrs['COLOR_0'] = add(np.ascontiguousarray(lin), 34962, 5123, 'VEC3', len(V), norm=True)
    ind = add(F.reshape(-1), 34963, 5125, 'SCALAR', F.size)
    gl = {'asset': {'version': '2.0', 'generator': 'ModelForge capture_mesh.py'},
          'extensionsUsed': ['KHR_materials_unlit'], 'scene': 0, 'scenes': [{'nodes': [0]}],
          'nodes': [{'mesh': 0, 'name': name}],
          'materials': [{'name': 'photo colours', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': 1},
                         'extensions': {'KHR_materials_unlit': {}}}],
          'meshes': [{'name': name, 'primitives': [{'attributes': attrs, 'indices': ind, 'material': 0, 'mode': 4}]}],
          'buffers': [{'byteLength': off}], 'bufferViews': views, 'accessors': accs}
    js = json.dumps(gl, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    bin_ = b''.join(chunks)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(bin_), 0x004E4942)); f.write(bin_)


def frame(rec, job, sheets, log=print):
    """World -> model transform: (origin, 3x3 rows = model x, y, z axes in world, metres per world unit or None)."""
    C, cam_up, centre = orbit(rec)
    up = sheets['up'] if sheets.get('found') else cam_up
    if sheets.get('found') and float(up @ cam_up) < 0.5:
        log('the size sheet is not flat on the floor (%.0f deg from the phone up); using the phone up' % np.degrees(np.arccos(np.clip(up @ cam_up, -1, 1))))
        up = cam_up
    flat = lambda v: (v - (v @ up) * up)
    names = {i.name: i for i in rec.images.values()}
    front = job.get('front')
    if front in names:
        R, t = cam_pose(names[front]); fc = -R.T @ t
    else:
        fc = C[0]
    z = flat(fc - centre); z /= np.linalg.norm(z)
    x = np.cross(up, z)
    m_per_unit = 1. / sheets['units_per_m'] if sheets.get('found') else None
    return centre, np.array([x, up, z]), m_per_unit, C


def read_depth_map(path):
    """COLMAP depth map (.bin: 'w&h&c&' header, float32, column-major) -> h x w array."""
    with open(path, 'rb') as f:
        hdr = b''
        while hdr.count(b'&') < 3:
            hdr += f.read(1)
        w, h, c = map(int, hdr.split(b'&')[:3])
        a = np.fromfile(f, np.float32)
    return np.transpose(a.reshape((w, h, c), order='F'), (1, 0, 2))[:, :, 0]


def free_space(P, rec, depth_dir, log=print, tol=0.05, min_bad=3, share=0.3, win=7):
    """Points that float in air (2026-12-08, pink slide): where a rim meets the floor behind it, PatchMatch blends the
    two depths and fusion keeps smeared sheets of points hanging off the edges ("curtains"). A real surface point is
    never well IN FRONT of what another photo saw through it; a floating point is, in many photos.
    Real depth maps are noisy and thin things (a strap) shrink at their edges, so the first version (2% and any 2
    photos, 2026-12-08 a2 rebuild) ate the strap and the edges. Now: each map is compared by its NEAREST depth in a
    win x win window (a point at an edge is not judged by the background beside it), it must be tol (5%) in front,
    and that in at least min_bad photos AND share of the photos whose maps have a depth there.
    Even so a thin part that some maps miss (the background shows through it there) is judged floating, so this is OFF
    unless the job asks for it (job 'free_space': true); the curtains are handled by trim_far, which only removes
    surface with no measured point under it."""
    import cv2
    bad = np.zeros(len(P), np.int16); seen_by = np.zeros(len(P), np.int16); maps = 0
    for im in rec.images.values():
        f = os.path.join(depth_dir, im.name + '.geometric.bin')
        if not os.path.exists(f):
            continue
        D = read_depth_map(f); h, w = D.shape; maps += 1
        Dn = cv2.erode(np.where(D > 0, D, np.float32(np.inf)).astype(np.float32), np.ones((win, win), np.uint8))   # nearest depth nearby
        Dn[~np.isfinite(Dn)] = 0
        cam = rec.cameras[im.camera_id]; pr = list(cam.params)
        fx, fy, cx, cy = pr[:4] if len(pr) >= 4 else (pr[0], pr[0], pr[1], pr[2])
        sx, sy = w / cam.width, h / cam.height
        R, t = cam_pose(im)
        for a in range(0, len(P), 2_000_000):
            X = P[a:a + 2_000_000] @ R.T + t; z = X[:, 2]
            ok = z > 1e-9; zz = np.where(ok, z, 1.)
            u = np.round((fx * X[:, 0] / zz + cx) * sx).astype(np.int64); v = np.round((fy * X[:, 1] / zz + cy) * sy).astype(np.int64)
            ok &= (u >= 2) & (u < w - 2) & (v >= 2) & (v < h - 2)
            d = np.zeros(len(X), np.float32); d[ok] = Dn[v[ok], u[ok]]
            has = ok & (d > 0)
            seen_by[a:a + 2_000_000] += has.astype(np.int16)
            bad[a:a + 2_000_000] += (has & (z < d * (1 - tol))).astype(np.int16)
    drop = (bad >= min_bad) & (bad >= share * np.maximum(seen_by, 1))
    keep = ~drop
    log('free space: %d of %d points float in front of what other photos saw (%d depth maps), removed' % (drop.sum(), len(P), maps))
    return keep, {'removed': int(drop.sum()), 'points': int(len(P)), 'depth_maps': maps, 'tol': tol, 'min_bad': min_bad, 'share': share, 'win': win}


def cameras_model_frame(rec, A, b):
    """Every solved photo's camera in the finished model's frame (2026-12-10): model point Y = A X + b for a world point
    X (A = scale x rotation). Kept in meta.json so the CPU finishing step (engine/gen3d/scan_finish.py) can look at each
    model point in the original photos (same pixels COLMAP solved: no EXIF turn, original lens distortion)."""
    s = float(np.cbrt(np.linalg.det(A))); M = A / s
    out = []
    for im in sorted(rec.images.values(), key=lambda i: i.name):
        R, t = cam_pose(im); cam = rec.cameras[im.camera_id]
        Rc = R @ M.T; tc = s * t - Rc @ b
        model = cam.model.name if hasattr(cam.model, 'name') else str(cam.model)
        out.append({'name': im.name, 'model': model, 'w': int(cam.width), 'h': int(cam.height),
                    'params': [round(float(v), 8) for v in cam.params], 'R': [round(float(v), 9) for v in Rc.ravel()], 't': [round(float(v), 7) for v in tc]})
    return out


def depth_support(V, Nrm, cams, depth_dir, spacing, log=print, min_through=3, cos_min=0.3, max_cut=0.3):
    """Fog check with the depth maps (2026-12-10, centrepiece): for each finished-model point, each photo whose depth map
    has a value where the point lands either AGREES (the map saw a surface at the point's depth, within 2.5 point
    spacings) or SEES THROUGH it (the map saw something clearly farther away: the point is in front of the wall behind
    it, i.e. it is not there). Webbing between needles and halos round thin parts are seen through and never agreed
    with. A point is removed only when no photo at all agrees with it and at least min_through photos see through it,
    so a thin part that only a few maps caught stays (the slide's strap lesson, 2026-12-08). cams: undistorted PINHOLE
    cameras in the model's frame (cameras_model_frame of the dense workspace), depth maps in world units x cam scale."""
    agree = np.zeros(len(V), np.int16); through = np.zeros(len(V), np.int16); maps = 0
    for cam in cams:
        f = os.path.join(depth_dir, cam['name'] + '.geometric.bin')
        if not os.path.exists(f):
            continue
        D = read_depth_map(f) * cam['scale']; h, w = D.shape; maps += 1
        R = np.asarray(cam['R']).reshape(3, 3); t = np.asarray(cam['t']); C = -R.T @ t
        fx, fy, cx, cy = cam['params'][:4]; sx, sy = w / cam['w'], h / cam['h']
        X = V @ R.T + t; z = X[:, 2]; zz = np.where(z > 1e-9, z, 1.)
        u = np.round((fx * X[:, 0] / zz + cx) * sx - 0.5).astype(np.int64); v = np.round((fy * X[:, 1] / zz + cy) * sy - 0.5).astype(np.int64)
        dirs = V - C; dirs /= np.maximum(np.linalg.norm(dirs, axis=1, keepdims=True), 1e-12)
        ok = (z > 0) & (u >= 0) & (u < w) & (v >= 0) & (v < h) & (np.abs((Nrm * dirs).sum(1)) > cos_min)
        d = np.zeros(len(V), np.float32); d[ok] = D[v[ok], u[ok]]
        has = ok & (d > 0); tol = 2.5 * spacing + 0.002 * z
        agree += (has & (np.abs(d - z) < tol)).astype(np.int16)
        through += (has & (d > z + 2 * tol)).astype(np.int16)
    fog = (agree == 0) & (through >= min_through)
    rep = {'depth_maps': maps, 'points': int(len(V)), 'fog_points': int(fog.sum()), 'unsupported': int((agree == 0).sum())}
    log('depth support: %d of %d points seen through by %d+ depth maps and agreed by none (%d maps)' % (fog.sum(), len(V), min_through, maps))
    return fog, rep


def trim_far(mesh, pc, size, job, log=print):
    """Deletes the surface Poisson invented: every vertex farther from the measured points than a few point spacings
    (at least 0.5% of the subject's size; job 'trim_gap' overrides, in the mesh's units). Returns what it did."""
    import open3d as o3d
    sp = float(np.median(np.asarray(pc.compute_nearest_neighbor_distance())))
    # 2026-12-10 (centrepiece): 4 spacings / 0.5% of the size kept surface 7.6 mm from any point, which spanned
    # membranes between pine needles (the cloudy edges). 2.5 spacings / 0.2%: Poisson may bridge noise, not gaps.
    gap = float(job.get('trim_gap') or max(float(job.get('trim_spacings', 2.5)) * sp, float(job.get('trim_frac', 0.002)) * size))
    vp = o3d.geometry.PointCloud(mesh.vertices)
    d = np.asarray(vp.compute_point_cloud_distance(pc))
    far = d > gap
    n0 = len(mesh.triangles)
    mesh.remove_vertices_by_mask(far)
    log('trim: %d of %d vertices farther than %.4f from any point removed (%d -> %d triangles)' % (far.sum(), len(d), gap, n0, len(mesh.triangles)))
    return {'gap': round(gap, 5), 'spacing': round(sp, 5), 'vertices_removed': int(far.sum()), 'vertices': int(len(d))}


def finish(rec, ply_points, job, meta, out_path, log=print, img_dir=None, depth_dir=None, cam_rec=None):
    """Points (P world, N, C uint8) of the fused capture -> mesh.glb. Fills meta['capture_mesh'].
    depth_dir: COLMAP's stereo/depth_maps, for the free-space check (rec must be the undistorted workspace's).
    cam_rec: the solve on the original photos (same world frame); its cameras go into meta['cameras_model_frame']."""
    import open3d as o3d
    P, N, Cc = ply_points
    if depth_dir and os.path.isdir(depth_dir) and job.get('free_space', False):   # OFF by default since the a2 rebuild (see free_space)
        fk, meta['free_space'] = free_space(np.asarray(P, np.float64), rec, depth_dir, log, float(job.get('free_space_tol', 0.05)), int(job.get('free_space_min_bad', 3)), float(job.get('free_space_share', 0.3)))
        P, N, Cc = P[fk], N[fk], Cc[fk]
    sheets = find_sheets(rec, img_dir, sorted(i.name for i in rec.images.values()), log) if img_dir else {'found': False}
    centre, Rm, mpu, cams = frame(rec, job, sheets, log)
    s = mpu or 1.0
    Q = ((P - centre) @ Rm.T) * s                    # model axes, metres when the sheet was found
    camQ = ((cams - centre) @ Rm.T) * s
    horiz = np.hypot(camQ[:, 0], camQ[:, 2])
    r = 0.8 * float(np.median(horiz))
    mode = job.get('mode', 'person')
    if sheets.get('found'):
        floor = float(((sheets['floor_point'] - centre) @ Rm[1]) * s)
    else:
        inside = np.hypot(Q[:, 0], Q[:, 2]) < r
        floor = float(np.percentile(Q[inside, 1], 0.5 if mode in ('person', 'object') else 1.0)) if inside.any() else float(Q[:, 1].min())
    Q[:, 1] -= floor; camQ[:, 1] -= floor
    top = float(camQ[:, 1].max()) + 0.6 * r
    lift = (0.006 if mpu else 0.004 * float(np.percentile(Q[:, 1], 99))) if mode in ('person', 'object') else -0.01 * (1 if mpu else r)
    keep = (np.hypot(Q[:, 0], Q[:, 2]) < r) & (Q[:, 1] > lift) & (Q[:, 1] < top)
    Nk = N[keep].astype(np.float64) / (127. if N.dtype == np.int8 else 1.)
    Q, Nm, Cc = Q[keep], Nk @ Rm.T, Cc[keep]
    log('capture: %d of %d points kept (orbit radius %.2f %s, floor from %s)' % (keep.sum(), len(P), r, 'm' if mpu else 'units', 'the sheet' if sheets.get('found') else 'the lowest points'))
    if len(Q) < 2000:
        raise RuntimeError('too few points on the subject (%d): the photos did not overlap enough' % len(Q))
    pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Q))
    pc.normals = o3d.utility.Vector3dVector(Nm); pc.colors = o3d.utility.Vector3dVector(Cc / 255.)
    size = float(np.ptp(Q, 0).max())
    pc = pc.voxel_down_sample(size / float(job.get('voxel_div', 3000)))   # 1500 until 2026-12-10: kept 0.5M of 3.6M points
    pc, _ = pc.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.5)
    if not np.abs(np.asarray(pc.normals)).sum():
        pc.estimate_normals(); pc.orient_normals_towards_camera_location(np.array([0., size, 0.]))
    depth = int(job.get('poisson_depth', 10))
    mesh, dens = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc, depth=depth, scale=1.05, linear_fit=False)
    dens = np.asarray(dens)
    mesh.remove_vertices_by_mask(dens < np.quantile(dens, float(job.get('trim_quantile', 0.03))))
    bb = pc.get_axis_aligned_bounding_box(); pad = size * 0.01
    mesh = mesh.crop(o3d.geometry.AxisAlignedBoundingBox(bb.min_bound - pad, bb.max_bound + pad))
    # 2026-12-08 (pink slide): Poisson closes the surface, so where no photo saw anything (the underside on the floor,
    # inside a strap) it hangs long smeared sheets like curtains. Keep only surface close to measured points.
    gap = trim_far(mesh, pc, size, job, log)
    tri_c, n_c, _ = mesh.cluster_connected_triangles(); tri_c = np.asarray(tri_c); n_c = np.asarray(n_c)
    if len(n_c):
        mesh.remove_triangles_by_mask(n_c[tri_c] < 0.05 * n_c.max()); mesh.remove_unreferenced_vertices()
    want = int(min(max(int(job.get('faces') or 300000), 10000), 400000))
    if len(mesh.triangles) > want:
        mesh = mesh.simplify_quadric_decimation(want)
    mesh.remove_degenerate_triangles(); mesh.remove_unreferenced_vertices(); mesh.compute_vertex_normals()
    V = np.asarray(mesh.vertices); F = np.asarray(mesh.triangles)
    drop = max(0.0, float(V[:, 1].min())) if mode in ('person', 'object') else 0.0
    V[:, 1] -= drop
    A = s * Rm; b = -s * (Rm @ centre) - np.array([0.0, floor + drop, 0.0])
    try:   # where each photo was, in the model's frame (for the photo-checked finishing step on the CPU)
        meta['cameras_model_frame'] = cameras_model_frame(cam_rec or rec, A, b)
    except Exception as e:
        log('cameras not kept: %s' % str(e)[:200])
    col = np.clip(np.asarray(mesh.vertex_colors) * 255, 0, 255) if mesh.has_vertex_colors() else None
    # 2026-12-10: fog (surface the depth maps see straight through) removed, unless the job turns it off
    if depth_dir and os.path.isdir(depth_dir) and job.get('depth_support', True):
        try:
            dc = cameras_model_frame(rec, A, b)
            for c in dc:
                c['scale'] = s
            fog, meta['depth_support'] = depth_support(V, np.asarray(mesh.vertex_normals), dc, depth_dir, float(gap['spacing']), log)
            bad = fog[F].sum(1) >= 2
            if bad.mean() <= 0.3 and bad.any():
                F = F[~bad]; used = np.zeros(len(V), bool); used[F.ravel()] = True
                rm = -np.ones(len(V), np.int64); rm[used] = np.arange(used.sum())
                V, F = V[used], rm[F]; col = col[used] if col is not None else None
                Nv = np.asarray(mesh.vertex_normals)[used]
                meta['depth_support']['faces_removed'] = int(bad.sum())
            else:
                Nv = np.asarray(mesh.vertex_normals); meta['depth_support']['faces_removed'] = 0
            mesh = None
        except Exception as e:
            log('depth support skipped: %s' % str(e)[:200]); meta['depth_support'] = {'error': str(e)[:200]}
    write_glb(out_path, V, F, np.asarray(mesh.vertex_normals) if mesh is not None else Nv, col)
    dims = np.ptp(V, 0)
    meta['capture_mesh'] = {'triangles': int(len(F)), 'vertices': int(len(V)), 'dims': [round(float(d), 3) for d in dims],
                            'units': 'm' if mpu else 'relative', 'poisson_depth': depth, 'points_used': int(len(pc.points)), 'trim': gap}
    meta['scale_by'] = 'marker' if mpu else 'none'
    meta['size_sheets'] = {k: v for k, v in sheets.items() if k not in ('up', 'floor_point', 'units_per_m')}
    log('capture mesh: %d triangles, %.2f x %.2f x %.2f %s' % (len(F), dims[0], dims[1], dims[2], 'm' if mpu else 'units'))
    return meta['capture_mesh']


def make_masks(img_dir, feat_dir, fuse_dir, mode, log=print):
    """Feature masks: whole photo (the room helps the camera solve). Fusion masks: the person for 'person' captures
    (torchvision DeepLabV3 'person' class, largest blob, widened), else the whole photo (cropped by the orbit later)."""
    import cv2
    os.makedirs(feat_dir, exist_ok=True); os.makedirs(fuse_dir, exist_ok=True)
    names = sorted(f for f in os.listdir(img_dir) if f.endswith('.jpg'))
    seg = None
    if mode == 'person':
        try:
            import torch, torchvision
            from torchvision.models.segmentation import deeplabv3_resnet101, DeepLabV3_ResNet101_Weights
            net = deeplabv3_resnet101(weights=DeepLabV3_ResNet101_Weights.DEFAULT).eval()
            dev = 'cuda' if torch.cuda.is_available() else 'cpu'; net = net.to(dev)
            mean = torch.tensor([0.485, 0.456, 0.406], device=dev)[:, None, None]; std = torch.tensor([0.229, 0.224, 0.225], device=dev)[:, None, None]

            def seg(im):
                h, w = im.shape[:2]; k = 1024 / max(h, w)
                sm = cv2.resize(im, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)[:, :, ::-1].copy()
                x = (torch.from_numpy(sm).to(dev).permute(2, 0, 1).float() / 255 - mean) / std
                with torch.no_grad():
                    o = net(x[None])['out'][0]
                return (o.argmax(0) == 15).cpu().numpy().astype(np.uint8)
        except Exception as e:
            log('person cut-out unavailable (%s); using whole photos' % str(e)[:200]); seg = None
    people = 0
    for n in names:
        im = cv2.imread(os.path.join(img_dir, n)); h, w = im.shape[:2]
        full = np.full((h, w), 255, np.uint8)
        cv2.imwrite(os.path.join(feat_dir, n.replace('.jpg', '.png')), full)
        m = full
        if seg is not None:
            sm = seg(im)
            k, lab, st, _ = cv2.connectedComponentsWithStats(sm, 8)
            if k > 1:
                big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
                sm = np.isin(lab, [i for i in range(1, k) if st[i, cv2.CC_STAT_AREA] >= 0.3 * st[big, cv2.CC_STAT_AREA]]).astype(np.uint8)
                m = cv2.resize(sm * 255, (w, h), interpolation=cv2.INTER_LINEAR)
                m = cv2.dilate((m > 127).astype(np.uint8), np.ones((15, 15), np.uint8)) * 255
                people += 1
        cv2.imwrite(os.path.join(fuse_dir, n.replace('.jpg', '.png')), m)
    log('masks: %d photos, person cut out in %d' % (len(names), people))
    return people
