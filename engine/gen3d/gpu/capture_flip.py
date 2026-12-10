"""Turned-over second capture of an object (Capture page "Flip it over", 2026-12-10).

Edgar: "Why doesn't it ask for under? ... That way most of the product is covered." An object standing on a table never
shows the side it stands on (the pink slide's sole and the coffee-table centrepiece's base stayed open). The Capture page
lets the owner turn the object over on the same spot, by the same printed size sheet, and walk round it again. Those
photos arrive in img_flip/.

Why two solves and not one: COLMAP assumes nothing in the photos moves. Between the two captures the object moved and
the room did not, so one camera solve would put the object in two places at once. Each capture is solved, measured and
meshed on its own (pod_colmap.run with tag '_flip' writes mesh_flip.glb), both at true size from the size sheet, and
then this module lines the two shapes up by the sides both of them saw:
  1. candidates: feature matching (FPFH + RANSAC) plus 72 starting turns (upside down, on either side, every 30 degrees
     round), each refined by point-to-plane ICP; the best overlap wins, then a fine ICP;
  2. checks: enough overlap and a small fit error, else the second capture is NOT used and the report says why;
     a near-tie between two different turns (a plain round object) is reported as 'ambiguous';
  3. only what the first capture did not see is taken from the second (points farther than a few point spacings from
     the first surface: the underside, the lower rim), so the measured standing surface is never replaced;
  4. one closed surface again (Poisson, the same trims as capture_mesh.finish) -> mesh.glb.
No size sheet in both captures = no merge (the two could not be matched at the same size); reported honestly.
"""
import json, os, shutil, struct
import numpy as np


def read_glb(path):
    """The mesh capture_mesh.write_glb writes: V (n,3), F (m,3), N (n,3) or None, C sRGB 0..255 (n,3) or None."""
    b = open(path, 'rb').read()
    jl = struct.unpack_from('<I', b, 12)[0]
    gl = json.loads(b[20:20 + jl]); bin_ = b[20 + jl + 8:]
    comp = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
    ncomp = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}

    def acc(i):
        a = gl['accessors'][i]; v = gl['bufferViews'][a['bufferView']]
        dt = comp[a['componentType']]; k = ncomp[a['type']]
        arr = np.frombuffer(bin_, dt, count=a['count'] * k, offset=v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], k)
        return arr.astype(np.float64) / np.iinfo(dt).max if a.get('normalized') else arr
    p = gl['meshes'][0]['primitives'][0]; at = p['attributes']
    V = acc(at['POSITION']).astype(np.float64); F = acc(p['indices']).reshape(-1, 3).astype(np.int64)
    N = acc(at['NORMAL']).astype(np.float64) if 'NORMAL' in at else None
    C = None
    if 'COLOR_0' in at:
        c = np.clip(acc(at['COLOR_0'])[:, :3], 0, 1)
        C = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055) * 255   # linear -> sRGB
    return V, F, N, C


def _rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def start_turns():
    """Turned over = upside down or on one of its four sides (or, oddly, still upright), at any turn round:
    6 tilts x 12 turns of 30 degrees."""
    tilts = [np.eye(3), _rot((1, 0, 0), 180), _rot((1, 0, 0), 90), _rot((1, 0, 0), -90), _rot((0, 0, 1), 90), _rot((0, 0, 1), -90)]
    return [_rot((0, 1, 0), yaw) @ T for T in tilts for yaw in range(0, 360, 30)]


def _angle_deg(Ra, Rb):
    return float(np.degrees(np.arccos(np.clip((np.trace(Ra.T @ Rb) - 1) / 2, -1, 1))))


def align(A, B, log=print):
    """Rigid transform (4x4) taking point cloud B (the turned-over capture, open3d) onto A, both at true size.
    Returns (T, report)."""
    import open3d as o3d
    reg = o3d.pipelines.registration
    size = float(np.linalg.norm(A.get_max_bound() - A.get_min_bound()))
    vc = size / 60.
    a, b = A.voxel_down_sample(vc), B.voxel_down_sample(vc)
    for p in (a, b):
        p.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=vc * 3, max_nn=30))
    ca, cb = a.get_center(), b.get_center()
    feat = lambda p: reg.compute_fpfh_feature(p, o3d.geometry.KDTreeSearchParamHybrid(radius=vc * 6, max_nn=100))
    fa, fb = feat(a), feat(b)
    starts = []
    for seed in range(3):
        try:
            o3d.utility.random.seed(seed)
        except Exception:
            pass
        r = reg.registration_ransac_based_on_feature_matching(
            b, a, fb, fa, True, vc * 1.5, reg.TransformationEstimationPointToPoint(False), 3,
            [reg.CorrespondenceCheckerBasedOnEdgeLength(0.9), reg.CorrespondenceCheckerBasedOnDistance(vc * 1.5)],
            reg.RANSACConvergenceCriteria(100000, 0.999))
        starts.append(('features', np.asarray(r.transformation)))
    for R in start_turns():
        T = np.eye(4); T[:3, :3] = R; T[:3, 3] = ca - R @ cb
        starts.append(('turn', T))
    tried = []
    for how, T0 in starts:
        r = reg.registration_icp(b, a, vc * 2.5, T0, reg.TransformationEstimationPointToPlane(), reg.ICPConvergenceCriteria(max_iteration=40))
        r = reg.registration_icp(b, a, vc * 1.2, r.transformation, reg.TransformationEstimationPointToPlane(), reg.ICPConvergenceCriteria(max_iteration=40))
        tried.append((float(r.fitness), -float(r.inlier_rmse), how, np.asarray(r.transformation)))
    tried.sort(key=lambda t: (round(t[0], 3), t[1]), reverse=True)
    best = tried[0]
    # a different turn that fits almost as well: the shape alone cannot tell them apart (a plain round bowl)
    rival = next((t for t in tried[1:] if _angle_deg(t[3][:3, :3], best[3][:3, :3]) > 15), None)
    ambiguous = bool(rival and rival[0] >= best[0] - 0.02)
    # fine: full density, then colour where both have it (separates a round object's turn by its print or pattern)
    vf = size / 300.
    fa2, fb2 = A.voxel_down_sample(vf), B.voxel_down_sample(vf)
    for p in (fa2, fb2):
        p.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=vf * 4, max_nn=30))
    r = reg.registration_icp(fb2, fa2, vf * 3, best[3], reg.TransformationEstimationPointToPlane(), reg.ICPConvergenceCriteria(max_iteration=60))
    T, used_colour = np.asarray(r.transformation), False
    if fa2.has_colors() and fb2.has_colors():
        try:
            rc = reg.registration_colored_icp(fb2, fa2, vf * 2, T, reg.TransformationEstimationForColoredICP(),
                                              reg.ICPConvergenceCriteria(relative_fitness=1e-6, relative_rmse=1e-6, max_iteration=40))
            if rc.fitness >= r.fitness * 0.95 and _angle_deg(np.asarray(rc.transformation)[:3, :3], T[:3, :3]) < 10:
                T, r, used_colour = np.asarray(rc.transformation), rc, True
        except Exception as e:
            log('colour fit skipped: %s' % str(e)[:120])
    ev = reg.evaluate_registration(fb2, fa2, vf * 3, T)
    rep = {'overlap': round(float(ev.fitness), 3), 'fit_mm': round(float(ev.inlier_rmse) * 1000, 2), 'start': best[2],
           'turn_deg': round(_angle_deg(np.eye(3), T[:3, :3]), 1), 'ambiguous': ambiguous, 'colour_fit': used_colour,
           'candidates': len(tried)}
    log('turned-over capture lined up: overlap %.2f, fit %.2f mm, turned %.0f deg (%s)%s' % (
        rep['overlap'], rep['fit_mm'], rep['turn_deg'], best[2], ', AMBIGUOUS' if ambiguous else ''))
    return T, rep


def merge(up_path, flip_path, out_path, job, log=print, min_overlap=0.3, max_fit=0.006):
    """mesh.glb of the standing capture + mesh_flip.glb of the turned-over one -> one surface at out_path.
    Both must be in metres (size sheet found in both). Returns the report; report['merged'] False = out_path untouched."""
    import open3d as o3d
    import capture_mesh
    Va, Fa, Na, Ca = read_glb(up_path)
    Vb, Fb, Nb, Cb = read_glb(flip_path)

    def cloud(V, N, C):
        p = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(V))
        if N is not None:
            p.normals = o3d.utility.Vector3dVector(N)
        if C is not None:
            p.colors = o3d.utility.Vector3dVector(np.clip(C / 255., 0, 1))
        return p
    A, B = cloud(Va, Na, Ca), cloud(Vb, Nb, Cb)
    size = float(np.linalg.norm(np.ptp(Va, 0)))
    T, rep = align(A, B, log)
    rep['merged'] = False
    if rep['overlap'] < min_overlap or rep['fit_mm'] > max_fit * 1000 * max(size, 0.05) / 0.3:
        rep['why_not'] = ('the two captures did not line up well enough (%.0f%% of the turned-over surface matched, fit %.1f mm): '
                          'the underside was left open rather than guessed' % (rep['overlap'] * 100, rep['fit_mm']))
        log(rep['why_not']); return rep
    Bt = (Vb @ T[:3, :3].T) + T[:3, 3]
    Nbt = Nb @ T[:3, :3].T if Nb is not None else None
    # only what the standing capture did not see
    sp = float(np.median(np.asarray(A.compute_nearest_neighbor_distance())))
    gap = max(3.0 * sp, 0.004 * size)
    d = np.asarray(o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Bt)).compute_point_cloud_distance(A))
    new = d > gap
    rep['points_added'] = int(new.sum()); rep['gap_mm'] = round(gap * 1000, 2)
    log('turned-over capture adds %d of %d points (farther than %.1f mm from the standing capture)' % (new.sum(), len(Bt), gap * 1000))
    if new.sum() < 50:
        rep['why_not'] = 'the turned-over capture saw nothing the standing one had not already seen'
        log(rep['why_not']); return rep
    P = np.vstack([Va, Bt[new]])
    Nm = np.vstack([Na if Na is not None else np.zeros_like(Va), Nbt[new] if Nbt is not None else np.zeros((int(new.sum()), 3))])
    C = np.vstack([Ca if Ca is not None else np.full_like(Va, 180.), Cb[new] if Cb is not None else np.full((int(new.sum()), 3), 180.)])
    pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P))
    pc.normals = o3d.utility.Vector3dVector(Nm); pc.colors = o3d.utility.Vector3dVector(np.clip(C / 255., 0, 1))
    if not np.abs(Nm).sum():
        pc.estimate_normals(); pc.orient_normals_consistent_tangent_plane(20)
    depth = int(job.get('poisson_depth', 10))
    mesh, dens = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc, depth=depth, scale=1.05, linear_fit=False)
    dens = np.asarray(dens)
    mesh.remove_vertices_by_mask(dens < np.quantile(dens, float(job.get('trim_quantile', 0.03))))
    bb = pc.get_axis_aligned_bounding_box(); pad = size * 0.01
    mesh = mesh.crop(o3d.geometry.AxisAlignedBoundingBox(bb.min_bound - pad, bb.max_bound + pad))
    rep['trim'] = capture_mesh.trim_far(mesh, pc, float(np.ptp(P, 0).max()), job, log)
    tri_c, n_c, _ = mesh.cluster_connected_triangles(); tri_c = np.asarray(tri_c); n_c = np.asarray(n_c)
    if len(n_c):
        mesh.remove_triangles_by_mask(n_c[tri_c] < 0.05 * n_c.max()); mesh.remove_unreferenced_vertices()
    want = int(min(max(int(job.get('faces') or 300000), 10000), 400000))
    if len(mesh.triangles) > want:
        mesh = mesh.simplify_quadric_decimation(want)
    mesh.remove_degenerate_triangles(); mesh.remove_unreferenced_vertices(); mesh.compute_vertex_normals()
    V = np.asarray(mesh.vertices); F = np.asarray(mesh.triangles)
    shift = float(V[:, 1].min()); V[:, 1] -= shift   # stands on y = 0 (the underside now has points)
    rep['floor_shift_m'] = shift
    col = np.clip(np.asarray(mesh.vertex_colors) * 255, 0, 255) if mesh.has_vertex_colors() else None
    capture_mesh.write_glb(out_path, V, F, np.asarray(mesh.vertex_normals), col)
    rep['merged'] = True
    rep['dims'] = [round(float(x), 3) for x in np.ptp(V, 0)]
    rep['triangles'] = int(len(F))
    log('merged surface: %d triangles, %.3f x %.3f x %.3f m' % (len(F), *rep['dims']))
    return rep


def run_both(run, job, meta, JD, OUT, log=print, status=lambda *a, **k: None):
    """pod_colmap's capture build with a turned-over second set: the standing capture as always (its failure fails the
    build), then the turned-over one and the merge (their failure only leaves the underside open, and says why)."""
    run(job, meta)
    flip = {'photos': len([f for f in os.listdir(JD + '/img_flip') if f.endswith('.jpg')]), 'merged': False}
    meta['flip'] = flip
    if not os.path.exists(OUT + '/mesh.glb'):
        return
    shutil.copyfile(OUT + '/mesh.glb', OUT + '/mesh_standing.glb')
    root = os.path.dirname(OUT)
    shutil.rmtree(os.path.join(root, 'work', 'dense'), ignore_errors=True)   # the first capture's depth maps: done with, free the disk
    m2 = {}
    try:
        status('second capture (turned over): solving, depth, surface')
        j2 = dict(job); j2.pop('front', None); j2.pop('holdout', None)
        run(j2, m2, img_dir=JD + '/img_flip', tag='_flip')
        flip['registered'] = len(m2.get('registered') or []); flip['scale_by'] = m2.get('scale_by')
        flip['dims'] = (m2.get('capture_mesh') or {}).get('dims')
        if meta.get('scale_by') != 'marker' or m2.get('scale_by') != 'marker':
            flip['why_not'] = ('the size sheet was not found in %s, so the two captures cannot be matched at the same size; the underside was left open'
                               % ('either capture' if meta.get('scale_by') != 'marker' and m2.get('scale_by') != 'marker' else 'the standing capture' if meta.get('scale_by') != 'marker' else 'the turned-over capture'))
            log(flip['why_not']); return
        status('lining the two captures up and filling in the underside')
        rep = merge(OUT + '/mesh_standing.glb', OUT + '/mesh_flip.glb', OUT + '/mesh_merged.glb', job, log)
        flip.update(rep)
        if rep.get('merged'):
            shutil.copyfile(OUT + '/mesh_merged.glb', OUT + '/mesh.glb')
            sh = np.array([0.0, rep.get('floor_shift_m', 0.0), 0.0])   # the photos' cameras follow the model down/up (X_cam = R Y + t)
            for c in meta.get('cameras_model_frame') or []:
                c['t'] = [round(float(v), 7) for v in np.asarray(c['t']) + np.asarray(c['R']).reshape(3, 3) @ sh]
            meta['capture_mesh'] = {**(meta.get('capture_mesh') or {}), 'dims': rep['dims'], 'triangles': rep['triangles'], 'standing_dims': (meta.get('capture_mesh') or {}).get('dims')}
    except Exception as e:
        flip['why_not'] = 'the turned-over capture could not be used: ' + str(e).split('\n')[0][:300]
        log(flip['why_not'])
