"""GT40 user test set: missing-angle workflow, vehicle-only camera solving, wheel detection, reconstruction.

    python recon/photoset/run_gt40.py INPUT_DIR OUT_DIR [--treat-missing 07]

With all eight positions present the run is COMPLETE and nothing is mirrored; with a side missing it is PARTIAL and
that side is inferred from the mirrored opposite side plus the corner views (labelled per face). Retakes named
..._NN_<view>_v2.png supersede the earlier shot of that position.

INPUT_DIR holds the renamed copies (21_gt40_user_NN[b]_<view>.png). Inputs are read only and hashed; nothing is
written next to them. OUT_DIR must not exist yet (earlier runs are never overwritten).
"""
import argparse, glob, json, os, sys, time
import numpy as np, cv2, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from photoset import slots, segment, wheels, cameras, pose, render

ROOT = os.path.dirname(os.path.dirname(HERE))
SPEC = json.load(open(os.path.join(ROOT, 'fixtures', 'gt40', 'accepted_dimensions.json')))
IN = 0.0254
COL = {'observed': (150, 160, 172), 'right_flank_oblique_plus_mirror': (232, 170, 40), 'right_flank_mirror_only': (210, 60, 50), 'unobserved': (90, 90, 96)}


def dims_m():
    d = {k: v['value_in'] * IN for k, v in SPEC['accepted'].items()}
    return {'length_m': d['length'], 'width_m': d['width'], 'height_m': d['height'], 'wheelbase_m': d['wheelbase'],
            'track_m': SPEC['published']['track']['value_in'] * IN,
            'wheel_center_height_m': SPEC['assumed']['wheel_center_height']['value_in'] * IN,
            'hub_offset_m': SPEC['assumed']['hub_offset']['value_in'] * IN}


def carve(views, D, res=0.025, tol_frac=0.012, slack=1, mirror=True, margin=1.05):
    """Silhouette carving. A voxel survives if it projects inside the (slightly dilated) vehicle mask in every view that
    sees it, allowing `slack` misses for the real views (AI stand-ins drift 5-10% between views). With mirror=True each
    view also constrains the mirrored voxel (owner instruction: right side = mirrored left + corner views), with its own
    `slack` allowance. Direct views (front, rear, left) get no slack: they define the profile. The carving volume is
    the accepted L x W x H envelope plus `margin`, so the hull cannot grow past the spec by more than that."""
    L, W, H = D['length_m'], D['width_m'], D['height_m']
    xs = np.arange(-margin * L / 2, margin * L / 2 + res, res); ys = np.arange(-margin * W / 2, margin * W / 2 + res, res); zs = np.arange(0, margin * H + res, res)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij'); P = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    occ = np.ones(len(P), bool); seen_all = np.zeros(len(P), np.int16)
    for Q in ([P, P * [1, -1, 1]] if mirror else [P]):
        seen = np.zeros(len(P), np.int16); inside = np.zeros(len(P), np.int16); hard = np.ones(len(P), bool)
        for v in views:
            w, h = v['size']; m = cv2.dilate(v['mask'].astype(np.uint8), np.ones((2 * int(tol_frac * w) + 1,) * 2, np.uint8)) > 0
            uv, z = pose.project(Q, v['K'], v['R'], v['t']); u = np.round(uv[:, 0]).astype(int); vv = np.round(uv[:, 1]).astype(int)
            inb = (z > 0) & (u >= 0) & (u < w) & (vv >= 0) & (vv < h)
            seen += z > 0; ins = np.zeros(len(P), bool); ins[inb] = m[vv[inb], u[inb]]   # whole car in frame: off-frame = outside
            inside += ins
            if v['pos'] in ('01', '03', '05', '07'): hard &= ins
        occ &= (seen >= 2) & (inside >= seen - slack) & hard; seen_all += seen
    seen = seen_all
    return occ.reshape(X.shape), (xs, ys, zs), seen.reshape(X.shape)


def to_mesh(occ, axes, res):
    from skimage import measure
    from scipy import ndimage
    f = ndimage.gaussian_filter(occ.astype(float), 1.0)
    v, fa, _, _ = measure.marching_cubes(np.pad(f, 1), 0.5)
    v = (v - 1) * res + np.array([axes[0][0], axes[1][0], axes[2][0]])
    m = trimesh.Trimesh(v, fa[:, ::-1], process=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    parts = m.split(only_watertight=False); return max(parts, key=lambda p: len(p.faces)) if len(parts) else m


def provenance(mesh, views, right_inferred=True):
    n = mesh.face_normals; c = mesh.triangles_center; lab = np.array(['unobserved'] * len(c), dtype=object)
    seen_by = [[] for _ in c]
    for v in views:
        d = v['C'] - c; d /= np.linalg.norm(d, axis=1)[:, None]; vis = (n * d).sum(1) > 0.2
        for i in np.nonzero(vis)[0]: seen_by[i].append(v['pos'])
    for i in range(len(c)):
        right_flank = right_inferred and c[i, 1] < 0 and n[i, 1] < -0.5
        if right_flank:
            lab[i] = 'right_flank_oblique_plus_mirror' if any(p in ('06', '08') for p in seen_by[i]) else 'right_flank_mirror_only'
        elif seen_by[i]: lab[i] = 'observed'
    return lab, seen_by


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--treat-missing', default='')
    a = ap.parse_args()
    if os.path.exists(a.out): sys.exit(f'{a.out} exists: refusing to overwrite an earlier run')
    os.makedirs(a.out); t0 = time.time(); D = dims_m(); log = {'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    files = sorted(glob.glob(os.path.join(a.inp, '*.png')) + glob.glob(os.path.join(a.inp, '*.jp*g')))
    withhold = {os.path.basename(f): 'owner instruction 2026-11-05: treat position %s as missing for this test' % slots.parse(f)[0]
                for f in files if slots.parse(f) and slots.parse(f)[0] in a.treat_missing.split(',')}
    S = slots.validate(files, exclude=withhold); cover = slots.sides_covered(S)
    # mirror only when a flank has no direct view (owner instruction for the missing-07 case); a full set is not mirrored
    right_inferred = cover['right']['state'] != 'observed'; use_mirror = right_inferred or cover['left']['state'] != 'observed'
    # 1-2. segmentation + wheels per processed photo
    photos = []
    for pid in S['positions_present']:
        for r in S['slots'][pid]:
            sg = segment.segment(r['path'])
            if not sg['ok']: photos.append({'file': r['file'], 'pos': pid, 'rejected': sg['reason']}); continue
            wd = wheels.detect(r['path'], sg, pos=pid)
            photos.append({'file': r['file'], 'path': r['path'], 'pos': pid, 'seg': sg, 'wheels': wd, 'size': sg['size']})
    # 3a. feature correspondences (vehicle-only) + audit
    work = os.path.join(a.out, 'colmap'); cameras.write_inputs(work, [(p['file'], p['path'], p['seg']['feature_mask']) for p in photos if 'seg' in p])
    recs, pairs = cameras.solve(work)
    bg_audit = audit_keypoints(os.path.join(work, 'db.db'), {p['file']: p for p in photos if 'seg' in p})
    # 3b. model-based camera solve
    views = []
    for p in photos:
        if 'seg' not in p: continue
        acc = [w for w in p['wheels']['wheels'] if w['accepted']]
        s = pose.solve(p['pos'], acc, p['seg']['mask'], D, p['size'])
        views.append({'file': p['file'], 'pos': p['pos'], 'mask': p['seg']['mask'], 'size': p['size'], **s})
    W3 = pose.wheel_points(D); wobs = {p['file']: [w['center'] for w in p['wheels']['wheels'] if w['accepted']] for p in photos if 'seg' in p}
    for it in range(2):
        occ, axes, _ = carve(views, D, mirror=use_mirror)
        pts = np.c_[[g.ravel() for g in np.meshgrid(*axes, indexing='ij')]].T[occ.ravel()]
        for v in views:
            ob = np.array(wobs[v['file']][:len(v['wheel_identity'])]); w3 = np.array([W3[k] for k in v['wheel_identity']])
            x, i0, i1 = pose.refine_with_hull(v, v['mask'], pts, v['size'], ob if len(ob) else None, w3)
            K, R, t, C = pose.camera(x, v['size']); v.update(params=[float(q) for q in x], K=K, R=R, t=t, C=C, iou_after=float(i1))
            if it == 0: v['iou_before'] = float(i0)
    occ, axes, seen = carve(views, D, mirror=use_mirror); occ_nomirror, _, _ = carve(views, D, mirror=False)
    for v in views:
        W3 = pose.wheel_points(D); acc = [w['center'] for p in photos if p['file'] == v['file'] for w in p['wheels']['wheels'] if w['accepted']]
        if v['wheel_identity']:
            pr = pose.project(np.array([W3[k] for k in v['wheel_identity']]), v['K'], v['R'], v['t'])[0]
            v['wheel_reproj_px'] = [float(e) for e in np.linalg.norm(pr - np.array(acc[:len(pr)]), axis=1)]
        v['reproj_mean_px'] = float(np.mean(v['wheel_reproj_px'])) if v['wheel_reproj_px'] else None
        v['reproj_pct_width'] = None if v['reproj_mean_px'] is None else 100 * v['reproj_mean_px'] / v['size'][0]
        v['confidence'] = ('high' if v['iou_after'] > 0.85 and v['reproj_pct_width'] < 1.5 else
                           'medium' if v['iou_after'] > 0.75 and v['reproj_pct_width'] < 3 else 'low')
    corr = check_correspondences(os.path.join(work, 'db.db'), {v['file']: v for v in views})
    # 4. reconstruction + measurement + provenance
    res = 0.025; mesh = to_mesh(occ, axes, res)
    ext = mesh.bounds[1] - mesh.bounds[0]
    meas = {'length': ext[0] / IN, 'width': ext[1] / IN, 'height': mesh.bounds[1][2] / IN}; pm = photo_measurements(photos)
    wb_side = side_wheelbase(photos)
    lab, seen_by = provenance(mesh, views, right_inferred)
    complete = S['complete'] and all(any(v['pos'] == pid for v in views) for pid in slots.BY_ID)
    glb = 'gt40_reconstruction.glb' if complete else 'gt40_partial_reconstruction.glb'
    # final model sized to the accepted spec (per-axis), provenance kept per face
    sc = np.array([SPEC['accepted']['length']['value_in'] * IN / ext[0], SPEC['accepted']['width']['value_in'] * IN / ext[1], SPEC['accepted']['height']['value_in'] * IN / ext[2]])
    final = mesh.copy(); final.vertices = (final.vertices - [mesh.bounds.mean(0)[0], mesh.bounds.mean(0)[1], mesh.bounds[0][2]]) * sc
    rgb = np.array([COL[l] for l in lab], np.uint8)
    final.visual.face_colors = np.c_[rgb, np.full(len(rgb), 255, np.uint8)]
    final.metadata['extras'] = {'asset': 'gt40_user_test' if complete else 'gt40_user_test_partial',
                                'status': 'COMPLETE - all 8 positions observed' if complete else 'PARTIAL - right side needs retake',
                                'provenance_counts': {k: int((lab == k).sum()) for k in COL}}
    final.export(os.path.join(a.out, glb))
    np.save(os.path.join(a.out, 'face_provenance.npy'), lab.astype('U40'))
    renders(final, rgb, a.out, right_inferred); overlays(views, mesh, a.out); renders_vs_photos(views, mesh, rgb, a.out)
    flags = photo_flags(S, photos, views, corr, pm)
    # report
    def strip(v): return {k: (np.round(np.asarray(x), 4).tolist() if isinstance(x, np.ndarray) else x) for k, x in v.items() if k not in ('mask',)}
    rep = {
        'run': {**log, 'seconds': round(time.time() - t0, 1), 'inputs': a.inp, 'treat_missing': a.treat_missing},
        'status': 'COMPLETE' if complete else 'PARTIAL', 'completion_claimed': complete, 'mirrored': use_mirror,
        'slots': {k: v for k, v in S.items() if k != 'slots'}, 'sides': cover, 'photo_flags': flags,
        'measured_vs_spec': measured_vs_spec(pm),
        'segmentation': [{'file': p['file'], 'subject': p['seg']['subject'], 'excluded_instances': p['seg']['excluded_instances'],
                          'vehicle_frac': round(p['seg']['mask_frac'], 3), 'feature_frac': round(p['seg']['feature_frac'], 3)} for p in photos if 'seg' in p],
        'wheels': [{'file': p['file'], 'accepted': [{k: w[k] for k in ('center', 'tire_box', 'rim_box', 'confidence', 'ambiguous', 'flags', 'center_method')} for w in p['wheels']['wheels'] if w['accepted']],
                    'ambiguous_not_accepted': [{k: w[k] for k in ('center', 'tire_box', 'confidence', 'flags')} for w in p['wheels']['wheels'] if not w['accepted']],
                    'rejected': p['wheels']['rejected']} for p in photos if 'seg' in p],
        'feature_correspondences': {'keypoints': pairs['keypoints'], 'pairs_ransac_verified': [q for q in pairs['pairs'] if q['inliers'] > 0],
                                    'colmap_models': len(recs), 'background_audit': bg_audit, 'pose_consistency_check': corr},
        'cameras': [strip({k: v[k] for k in ('file', 'pos', 'params', 'C', 'wheel_identity', 'identity_cost_ratio_second_best', 'wheel_reproj_px', 'reproj_mean_px', 'reproj_pct_width', 'outline_extreme_err_px', 'iou_before', 'iou_after', 'confidence')}) for v in views],
        'measurement_in': {'photo_ratios': pm,
                           'hull_extents_before_sizing': {'basis': 'carved hull, metric scale from the wheelbase through the camera solve; carving volume = spec envelope + 5%, so it cannot exceed spec by more', 'length': meas['length'], 'width': meas['width'], 'height': meas['height']},
                           'wheelbase': SPEC['accepted']['wheelbase']['value_in'],
                           'wheelbase_from_side_views_length_anchored': wb_side,
                           'width_without_mirroring': (lambda m_: (m_.bounds[1] - m_.bounds[0])[1] / IN)(to_mesh(occ_nomirror, axes, res))},
        'spec_in': {k: v['value_in'] for k, v in SPEC['accepted'].items()},
        'final_model': {'file': glb, 'sized_to_spec': True, 'axis_scale': sc.tolist(),
                        'faces': int(len(final.faces)), 'provenance_faces': {k: int((lab == k).sum()) for k in COL},
                        'unverified_regions': ('all right-flank faces (orange: mirrored left side + 06/08 oblique silhouettes; red: mirror only)' if right_inferred
                                               else 'none on the flanks: every side has a direct view; faces that no camera sees (underside) stay labelled unobserved')},
    }
    json.dump(rep, open(os.path.join(a.out, 'report.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: rep[k] for k in ('status', 'measurement_in', 'spec_in')}, indent=1, default=float))
    print('cameras', [(c['file'][13:-4], c['wheel_identity'], [round(e) for e in c['wheel_reproj_px']], round(c['iou_after'], 2), c['confidence']) for c in rep['cameras']])


def audit_keypoints(db, photos):
    """Every stored keypoint (COLMAP drops masked ones at extraction) is checked against the vehicle mask and the boxes of
    excluded objects. Matches can only use stored keypoints, so a 0 here means 0 background correspondences."""
    import sqlite3
    con = sqlite3.connect(db); names = dict(con.execute('select image_id, name from images')); out = {}; tot = 0
    for iid, rows, cols, data in con.execute('select image_id, rows, cols, data from keypoints'):
        k = np.frombuffer(data, np.float32).reshape(rows, cols)[:, :2]; p = photos[names[iid]]; m = p['seg']['mask']
        xi = np.clip(k[:, 0].astype(int), 0, m.shape[1] - 1); yi = np.clip(k[:, 1].astype(int), 0, m.shape[0] - 1)
        boxes = [d['bbox'] for d in p['seg']['excluded_instances']]
        inbox = np.zeros(len(k), bool)
        for b in boxes: inbox |= (k[:, 0] >= b[0]) & (k[:, 0] <= b[2]) & (k[:, 1] >= b[1]) & (k[:, 1] <= b[3]) & ~m[yi, xi]
        bg = int((~m[yi, xi]).sum() + inbox.sum()); tot += bg
        out[names[iid]] = {'keypoints': int(rows), 'outside_vehicle_mask': int((~m[yi, xi]).sum()), 'on_excluded_objects': int(inbox.sum())}
    con.close(); return {'per_image': out, 'background_keypoints_total': tot, 'background_correspondences_total': tot}


def check_correspondences(db, views, thr_frac=0.02):
    """RANSAC-verified matches re-checked against the solved poses: Sampson distance to the pose-implied epipolar
    geometry. Pairs whose inliers mostly fail are reported as false (e.g. left/right look-alike livery)."""
    import sqlite3
    con = sqlite3.connect(db); names = dict(con.execute('select image_id, name from images'))
    kps = {iid: np.frombuffer(d, np.float32).reshape(r, c)[:, :2] for iid, r, c, d in con.execute('select image_id, rows, cols, data from keypoints')}
    out = []
    for pid, rows, data in con.execute('select pair_id, rows, data from two_view_geometries where rows > 0'):
        i2 = pid % 2147483647; i1 = (pid - i2) // 2147483647; a, b = names[i1], names[i2]
        if a not in views or b not in views: continue
        M = np.frombuffer(data, np.uint32).reshape(rows, 2); x1 = kps[i1][M[:, 0]]; x2 = kps[i2][M[:, 1]]
        va, vb = views[a], views[b]; Rr = vb['R'] @ va['R'].T; tr = vb['t'] - Rr @ va['t']
        tx = np.array([[0, -tr[2], tr[1]], [tr[2], 0, -tr[0]], [-tr[1], tr[0], 0]])
        F = np.linalg.inv(vb['K']).T @ tx @ Rr @ np.linalg.inv(va['K'])
        h1 = np.c_[x1, np.ones(len(x1))]; h2 = np.c_[x2, np.ones(len(x2))]
        Fx1 = (F @ h1.T).T; Ftx2 = (F.T @ h2.T).T; num = (h2 * Fx1).sum(1) ** 2
        samp = np.sqrt(num / (Fx1[:, 0] ** 2 + Fx1[:, 1] ** 2 + Ftx2[:, 0] ** 2 + Ftx2[:, 1] ** 2))
        thr = thr_frac * va['size'][0]; ok = int((samp < thr).sum())
        out.append({'a': a, 'b': b, 'ransac_inliers': int(rows), 'consistent_with_poses': ok, 'rejected_as_outliers': int(rows) - ok,
                    'median_sampson_px': round(float(np.median(samp)), 1), 'pair_verdict': 'consistent' if ok >= 0.5 * rows else 'rejected (inconsistent with solved poses)'})
    con.close(); return sorted(out, key=lambda o: -o['ransac_inliers'])


def photo_measurements(photos):
    """Proportions measured in the direct views, anchored on the accepted 95.0 in wheelbase.
    Side views (03, 03b, 07): length, height and wheelbase in pixels (wheel centres from the detector, extents from the
    vehicle mask). Front/rear views (01, 01b, 05): width/height ratio, converted with the side-view height."""
    WB = SPEC['accepted']['wheelbase']['value_in']; side, fr = {}, {}
    for p in photos:
        if 'seg' not in p: continue
        ys, xs = np.nonzero(p['seg']['mask']); acc = [w for w in p['wheels']['wheels'] if w['accepted']]
        if p['pos'] in ('03', '07') and len(acc) == 2:
            wbpx = abs(acc[1]['center'][0] - acc[0]['center'][0]); k = WB / wbpx
            ground = max(w['tire_box'][3] for w in acc)          # tyre contact from the detector, not the mask (shadows)
            side[p['file']] = {'length': round((xs.max() - xs.min()) * k, 1), 'height': round((ground - ys.min()) * k, 1), 'wb_px': round(wbpx, 1)}
        if p['pos'] in ('01', '05') and acc:
            ground = max(w['tire_box'][3] for w in acc)
            fr[p['file']] = {'width_over_height': round((xs.max() - xs.min()) / (ground - ys.min()), 4)}
    Hm = np.mean([v['height'] for v in side.values()]) if side else None
    Hs = SPEC['accepted']['height']['value_in']
    for v in fr.values():
        v['width'] = round(v['width_over_height'] * Hm, 1) if Hm else None
        v['width_at_spec_height'] = round(v['width_over_height'] * Hs, 1)
    agg = lambda d, k: (round(float(np.mean([v[k] for v in d.values()])), 1), round(float(np.min([v[k] for v in d.values()])), 1), round(float(np.max([v[k] for v in d.values()])), 1)) if d else None
    return {'side_views': side, 'front_rear_views': fr, 'length': agg(side, 'length'), 'height': agg(side, 'height'), 'width': agg(fr, 'width'),
            'width_at_spec_height': agg(fr, 'width_at_spec_height'),
            'notes': ['wheelbase is the scale anchor (95.0 in by definition); length/height come from its ratio in the side views',
                      'front/rear width includes the door mirrors where they stick out of the body outline (01, 01b)',
                      'perspective is ignored in these ratios; the side photos are near-orthographic but not exactly']}


def measured_vs_spec(pm):
    sp = {k: v['value_in'] for k, v in SPEC['accepted'].items()}; out = {}
    for k in ('length', 'width', 'height'):
        if pm[k]: out[k] = {'measured_in': pm[k][0], 'range_in': [pm[k][1], pm[k][2]], 'spec_in': sp[k], 'diff_pct': round(100 * (pm[k][0] - sp[k]) / sp[k], 1)}
    if pm.get('width_at_spec_height'):
        w = pm['width_at_spec_height']; out['width']['at_spec_height'] = {'measured_in': w[0], 'range_in': [w[1], w[2]], 'diff_pct': round(100 * (w[0] - sp['width']) / sp['width'], 1),
            'basis': 'front/rear width/height ratio x the accepted 40.5 in height, so side-view height drift does not carry into width'}
    wbs = [SPEC['accepted']['length']['value_in'] * v['wb_px'] / (v['length'] / sp['wheelbase'] * v['wb_px']) for v in pm['side_views'].values()]
    out['wheelbase'] = {'measured_in': round(float(np.mean(wbs)), 1), 'range_in': [round(min(wbs), 1), round(max(wbs), 1)], 'spec_in': sp['wheelbase'],
                        'diff_pct': round(100 * (np.mean(wbs) - sp['wheelbase']) / sp['wheelbase'], 1),
                        'basis': 'length-anchored: spec length x (wheelbase px / length px) in the side views (the other rows are wheelbase-anchored)'}
    return out


def photo_flags(S, photos, views, corr, pm, drift_pct=10.0):
    sp = {k: v['value_in'] for k, v in SPEC['accepted'].items()}; fl = []
    for r in S['files_withheld']: fl.append({'file': r['file'], 'state': 'WITHHELD', 'why': r['reason']})
    for m in S['missing']: fl.append({'file': f"position {m['id']} ({m['name']})", 'state': 'MISSING', 'why': 'no photo for this position; ' + m['retake_request']})
    for p in photos:
        if 'rejected' in p: fl.append({'file': p['file'], 'state': 'REJECTED', 'why': p['rejected']}); continue
        amb = [w for w in p['wheels']['wheels'] if w['ambiguous']]
        for w in amb: fl.append({'file': p['file'], 'state': 'FLAGGED', 'why': f"ambiguous wheel detection (conf {w['confidence']:.2f}; {', '.join(w['flags'])}); not used for the camera solve" if not w['accepted'] else f"wheel accepted but flagged: {', '.join(w['flags'])}"})
    for v in views:
        if v['confidence'] != 'high': fl.append({'file': v['file'], 'state': 'FLAGGED', 'why': f"camera confidence {v['confidence']}: wheel reprojection {v['reproj_mean_px']:.0f}px ({v['reproj_pct_width']:.1f}% of width), silhouette IoU {v['iou_after']:.2f}"})
    for f, m in pm['side_views'].items():
        for k in ('length', 'height'):
            d = 100 * (m[k] - sp[k]) / sp[k]
            if abs(d) > drift_pct: fl.append({'file': f, 'state': 'FLAGGED', 'why': f'{k} {m[k]} in vs spec {sp[k]} ({d:+.1f}%): proportion drift above {drift_pct:.0f}%'})
    for f, m in pm['front_rear_views'].items():
        d = 100 * (m['width'] - sp['width']) / sp['width']
        if abs(d) > drift_pct: fl.append({'file': f, 'state': 'FLAGGED', 'why': f"width {m['width']} in vs spec {sp['width']} ({d:+.1f}%): proportion drift above {drift_pct:.0f}%"})
    for c in corr:
        if c['pair_verdict'].startswith('rejected'):
            fl.append({'file': f"{c['a']} <-> {c['b']}", 'state': 'MATCHES REJECTED', 'why': f"{c['rejected_as_outliers']} of {c['ransac_inliers']} RANSAC-verified matches contradict the solved poses (median {c['median_sampson_px']}px off the epipolar line); likely causes: the two flanks carry the same '6' roundel and Gulf badge, and view-to-view drift in the AI stand-ins"})
    return fl


def side_wheelbase(photos):
    """WB measured in the near-orthographic side photos as a fraction of the vehicle's length, times the spec length."""
    out = {}
    for p in photos:
        if p['pos'] not in ('03', '07') or 'seg' not in p: continue
        acc = [w for w in p['wheels']['wheels'] if w['accepted']]
        if len(acc) != 2: continue
        ys, xs = np.nonzero(p['seg']['mask']); lpx = xs.max() - xs.min(); wbpx = abs(acc[1]['center'][0] - acc[0]['center'][0])
        out[p['file']] = round(SPEC['accepted']['length']['value_in'] * wbpx / lpx, 2)
    return out


AZ = [('01 front', 0), ('02 front-left', 45), ('03 left', 90), ('04 rear-left', 135), ('05 rear', 180), ('06 rear-right', -135), ('07 right', -90), ('08 front-right', -45)]


def renders(mesh, rgb, out, right_inferred=True):
    from PIL import ImageDraw
    tiles = []
    for name, az in AZ:
        a = np.radians(az); C = np.array([9.5 * np.cos(a), 9.5 * np.sin(a), 2.4])
        im = render.render(mesh, rgb, C, [0, 0, 0.45]); d = ImageDraw.Draw(im); d.text((10, 8), name, fill=(20, 20, 20))
        if right_inferred and 'right' in name: d.text((10, 24), 'right side: INFERRED (mirror + corner views), retake needed', fill=(180, 30, 30))
        tiles.append(im)
    W, H = tiles[0].size; sheet = __import__('PIL').Image.new('RGB', (W * 4, H * 2 + 40), (255, 255, 255)); d = ImageDraw.Draw(sheet)
    for i, t in enumerate(tiles): sheet.paste(t, ((i % 4) * W, (i // 4) * H))
    y = H * 2 + 12; x = 10
    for k, c in COL.items(): d.rectangle([x, y, x + 16, y + 16], fill=c); d.text((x + 22, y + 3), k.replace('_', ' '), fill=(0, 0, 0)); x += 300
    sheet.save(os.path.join(out, 'renders_8_angles.jpg'), quality=88)


def renders_vs_photos(views, mesh, rgb, out, tw=560, th=315):
    """For each of the eight positions: the primary photo next to a render of the reconstruction from that photo's
    solved camera. A missing position gets a blank photo tile with its retake request and a nominal-azimuth render."""
    from PIL import Image, ImageDraw
    by = {}
    for v in sorted(views, key=lambda v: v['file']): by.setdefault(v['pos'], v)
    pairs = []
    for pid, (name, az) in zip(sorted(slots.BY_ID), AZ):
        v = by.get(pid)
        if v:
            ph = Image.open(os.path.join(out, 'colmap', 'images', v['file'])).convert('RGB')
            rd = render.render_cam(mesh, rgb, v['K'], v['R'], v['t'], tuple(v['size']))
            cap = f"{v['file'][13:-4]}: camera {v['confidence']}, silhouette IoU {v['iou_after']:.2f}"
        else:
            ph = Image.new('RGB', (tw, th), (235, 235, 235)); a_ = np.radians(az)
            rd = render.render(mesh, rgb, [9.5 * np.cos(a_), 9.5 * np.sin(a_), 2.4], [0, 0, 0.45], (tw, th))
            cap = 'NO PHOTO: ' + slots.BY_ID[pid][4]
        ph = ph.resize((tw, th)); rd = rd.resize((tw, th))
        for im_, lab_ in ((ph, 'photo'), (rd, 'reconstruction, same camera' if v else 'reconstruction, nominal view')):
            d = ImageDraw.Draw(im_); d.rectangle([0, 0, tw, 20], fill=(255, 255, 255)); d.text((6, 4), f'{name} | {lab_}', fill=(0, 0, 0))
        d = ImageDraw.Draw(ph); d.rectangle([0, th - 20, tw, th], fill=(255, 255, 255)); d.text((6, th - 16), cap[:95], fill=(0, 0, 0))
        pairs.append((ph, rd))
    sheet = Image.new('RGB', (tw * 4 + 30, th * 4 + 15), 'white')
    for i, (ph, rd) in enumerate(pairs):
        x = (i % 2) * (2 * tw + 30); y = (i // 2) * (th + 5); sheet.paste(ph, (x, y)); sheet.paste(rd, (x + tw, y))
    sheet.save(os.path.join(out, 'renders_vs_photos.jpg'), quality=88)


def overlays(views, mesh, out):
    from PIL import Image, ImageDraw
    tiles = []
    for v in sorted(views, key=lambda v: v['file']):
        img = cv2.imread(os.path.join(out, 'colmap', 'images', v['file'])); w, h = v['size']
        uv, z = pose.project(mesh.vertices, v['K'], v['R'], v['t']); sil = np.zeros((h, w), np.uint8)
        for f in mesh.faces: cv2.fillConvexPoly(sil, np.round(uv[f]).astype(np.int32), 1)
        cnt, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(img, cnt, -1, (0, 255, 255), 3)
        mc, _ = cv2.findContours(v['mask'].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(img, mc, -1, (255, 0, 255), 2)
        W3 = pose.wheel_points({'wheelbase_m': 95 * IN, 'track_m': 55 * IN, 'wheel_center_height_m': 13 * IN, 'hub_offset_m': 3 * IN})
        for k, p in W3.items():
            q = pose.project(np.array([p]), v['K'], v['R'], v['t'])[0][0]; cv2.drawMarker(img, tuple(int(c) for c in q), (0, 0, 255), cv2.MARKER_CROSS, 30, 3)
        iou = (sil & v['mask']).sum() / max(1, (sil | v['mask']).sum())
        cv2.putText(img, f"{v['file'][13:-4]}  IoU {iou:.2f}  wheel err {v['reproj_mean_px'] or 0:.0f}px  {v['confidence']}", (20, 50), 0, 1.4, (255, 255, 255), 4)
        tiles.append(Image.fromarray(cv2.cvtColor(cv2.resize(img, (640, 360)), cv2.COLOR_BGR2RGB)))
    cols = 3; rows = (len(tiles) + cols - 1) // cols; sheet = Image.new('RGB', (640 * cols, 360 * rows), 'white')
    for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * 640, (i // cols) * 360))
    sheet.save(os.path.join(out, 'camera_fit_overlays.jpg'), quality=85)


if __name__ == '__main__':
    main()
