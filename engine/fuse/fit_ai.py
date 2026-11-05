"""Stage 1 of the C10 fuse pipeline (owner spec 2026-11-05 03:38Z): put the AI mesh and the hand-built parts in one frame.

1a  rigid ICP of the hand-built candidate onto the AI mesh, scale locked (and, for the record, scale free); the
    alignment error is reported in mm.
1b  fallback (the AI mesh is +8% over the published length, so snapping parts to it would fail the 1% scale test and
    move them off the photo marks): the AI surface is bent onto the hand-built surface by a smoothed displacement field
    (each AI vertex pulled to the nearest hand-built surface, the field smoothed over the AI mesh so it stays one
    connected, fold-free sheet). Where the hand-built parts leave a gap the AI sheet bridges it, which is what the
    coverage map and the bridge patches use.
Output is in the candidate's record frame.

usage: python -m engine.fuse.fit_ai AI.glb CANDIDATE.glb OUT_DIR
"""
import sys, os, json
import numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree


def lap(mesh):
    e = mesh.edges_unique; n = len(mesh.vertices)
    A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    return diags(1 / deg) @ A


def target_points(cand, n=600000):
    pts, nr = trimesh.sample.sample_surface_even(cand, n, seed=3)
    return pts, cand.face_normals[nr]


def bend(ai, cand, iters=int(os.environ.get("FIT_ITERS", 26)), smooth0=60, smooth1=float(os.environ.get("FIT_SMOOTH1", 2)), reach=0.35):
    P, PN = target_points(cand); kd = cKDTree(P)
    W = lap(ai); V = ai.vertices.copy(); hist = []
    for it in range(iters):
        m = trimesh.Trimesh(V, ai.faces, process=False); vn = m.vertex_normals
        d, k = kd.query(V); D = P[k] - V
        ok = d < reach
        D[~ok] = 0
        s = int(round(smooth0 * (smooth1 / smooth0) ** (it / max(iters - 1, 1))))
        w = ok.astype(float)
        for _ in range(s):                         # smoothed field: neighbours fill where no target is in reach
            D = W @ D; w = W @ w
        D = D / np.maximum(w, 1e-3)[:, None] * np.minimum(w * 4, 1)[:, None]
        V = V + D
        hist.append(dict(iter=it, smooth=s, median_mm=round(1000 * float(np.median(d)), 1), p90_mm=round(1000 * float(np.percentile(d, 90)), 1)))
    d, _ = kd.query(V)
    return V, hist, d


def main(ai_p, cand_p, out):
    os.makedirs(out, exist_ok=True)
    ai = trimesh.load(ai_p, force='mesh'); ai.merge_vertices()
    cand = trimesh.load(cand_p, force='mesh')
    pb, _ = trimesh.sample.sample_surface_even(cand, 30000, seed=0)
    rep = {}
    for sc in (False, True):
        M0 = np.eye(4); M0[:3, 3] = ai.bounds.mean(0) - cand.bounds.mean(0)
        M, _, _ = trimesh.registration.icp(pb, ai, initial=M0, threshold=1e-6, max_iterations=60, reflection=False, scale=sc)
        d = trimesh.proximity.closest_point(ai, trimesh.transform_points(pb, M))[1]
        rep['icp_scale_free' if sc else 'icp_scale_locked'] = dict(
            scale=round(float(np.cbrt(abs(np.linalg.det(M[:3, :3])))), 4), median_mm=round(1000 * float(np.median(d)), 1),
            p90_mm=round(1000 * float(np.percentile(d, 90)), 1))
        if not sc: Mr = M
    ext = ai.extents; rep['ai_extent_m'] = dict(zip('xyz', np.round(ext, 3).tolist()))
    # the AI mesh into the candidate's frame (rigid, scale locked), then bent onto the candidate
    ai.apply_transform(np.linalg.inv(Mr))
    ai.export(os.path.join(out, 'ai_rigid.glb'))
    V, hist, d = bend(ai, cand)
    fit = trimesh.Trimesh(V, ai.faces, process=False)
    fit.export(os.path.join(out, 'ai_fitted.glb'))
    rep['bend'] = hist; rep['fitted_to_candidate_mm'] = dict(median=round(1000 * float(np.median(d)), 1),
                                                             p90=round(1000 * float(np.percentile(d, 90)), 1))
    tri = fit.triangles; e = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    rep['fitted_degenerate_faces'] = int((e < 1e-10).sum())
    json.dump(rep, open(os.path.join(out, 'fit_ai.json'), 'w'), indent=1); print(json.dumps(rep)[:1500])


if __name__ == '__main__':
    main(*sys.argv[1:4])
