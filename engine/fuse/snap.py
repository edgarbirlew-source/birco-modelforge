"""Stages 4 and 5 of the C10 fuse pipeline.

4 snap: where the coverage map shows a gap between two hand-built parts, each part's edge region next to the gap is
  stretched toward the gap along the fitted AI surface: every vertex within REACH of the part's nearest gap points
  moves toward them, by a weight that tapers to zero over REACH (so the change runs out over several edge loops and
  the inner surface away from the edge is untouched), capped at CAP per round, through the fold-safe move
  (deform.displace). Three rounds, the gap set recomputed each round.
5 fill: gaps still over the threshold after snapping are cut out of the fitted AI surface (its faces nearest the gap
  points, grown by one ring), given a 3 mm thickness toward the inside, and added as named bridge parts carrying the
  material of the part they join.
Hidden parts (underside, well liners, exhaust) and wheels are never moved; their gaps are filled only.

usage: python -m engine.fuse.snap AI_FITTED.glb CANDIDATE.glb OUT.glb REPORT.json
"""
import sys, json, os
import numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
sys.path.insert(0, '.')
from engine.apprentice import geom
from engine.fuse import coverage as cov
sys.path.insert(0, 'engine/hardsurface')
from deform import displace
import parts as PP

REACH, CAP, ROUNDS = 0.08, 0.04, 3
NOMOVE = ('underside', 'well_liner', 'exhaust', 'wheel_', 'badges', 'light_head', 'grille_')
# body panels only: a gap counts for snapping and bridging only when BOTH nearest parts are panels. Elsewhere the AI
# mesh is solid where the truck is open (between mirror arms, between rocker and step bar, behind the bull bar, under
# the body, wheel wells): first run (C10a) bridged those and glued crumpled AI blobs into them. Mounts are stage 6.
PANEL = ('body_', 'hood_0', 'fender_top_', 'flare_F', 'grille_shroud', 'grille_0', 'lamp_surround', 'light_head_L_0',
         'light_head_L_1', 'light_head_R_0', 'light_head_R_1', 'bumper_F_0', 'bumper_F_upstand', 'window_frames',
         'windshield_', 'cab_glass', 'door_trim', 'fender_RL', 'fender_RR', 'bridge_')


def gaps(ai, parts):
    Q, fi = trimesh.sample.sample_surface_even(ai, cov.N, seed=7)
    names, d, bn, d2, sn = cov.nearest_parts(parts, Q)
    nm = np.array(names + ['none']); near = nm[bn]; sec = nm[sn]
    excl = np.array([n.startswith(cov.SKIP) for n in near])
    for zc in (0.0, 4.375): excl |= np.hypot(Q[:, 1], Q[:, 2] - zc) < 0.45
    excl |= np.array([n.startswith(cov.OPENING) or 'glass' in n for n in near])
    fn = ai.face_normals[fi]; excl |= (fn[:, 1] < -0.3) & (Q[:, 1] < 0.6) | (Q[:, 1] < 0.12)
    panel = np.array([a.startswith(PANEL) and b.startswith(PANEL) for a, b in zip(near, sec)])
    g = (1000 * d > cov.GAP_MM) & ~excl & panel
    return Q, fi, g, near, sec, d


def snap_round(ai, parts, log):
    Q, fi, g, near, sec, d = gaps(ai, parts)
    moved = {}
    for n, p in list(parts.items()):
        if n.startswith(NOMOVE): continue
        G = Q[g & ((near == n) | (sec == n))]
        if len(G) == 0: continue
        m = p.welded; V = np.asarray(m.vertices)
        dg, k = cKDTree(G).query(V)
        w = np.clip(1 - dg / REACH, 0, 1); w = w * w * (3 - 2 * w)
        if not (w > 0).any(): continue
        vec = G[k] - V; L = np.linalg.norm(vec, axis=1, keepdims=True)
        vec = vec / np.maximum(L, 1e-9) * np.minimum(L, CAP)
        D = vec * w[:, None]
        new, lg = displace(m, D, rings=2)
        new = geom.with_material(new, p.mesh) if hasattr(geom, 'with_material') else new
        p.set_mesh(new); moved[n] = dict(vertices=int((w > 0).sum()), max_move_mm=round(1000 * float(np.linalg.norm(D, axis=1).max()), 1),
                                         folds_left=lg['folds_left'])
    log.append(dict(gap_points_before=int(g.sum()), parts_moved=moved))


def fill(ai, parts, log):
    Q, fi, g, near, sec, d = gaps(ai, parts)
    G = np.where(g)[0]
    out = []
    if not len(G): return out
    pairs = cKDTree(Q[G]).query_pairs(0.06, output_type='ndarray')
    A = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(G), len(G)))
    nc, lab = connected_components(A, directed=False)
    fadj = ai.face_adjacency
    for c in range(nc):
        idx = G[lab == c]
        if len(idx) < 2: continue
        faces = set(fi[idx].tolist())
        # faces of the AI sheet under the gap: those whose centre is within 4 cm of a gap point, grown by one ring
        ctr = ai.triangles_center; kd = cKDTree(Q[idx])
        bb0, bb1 = Q[idx].min(0) - 0.05, Q[idx].max(0) + 0.05
        cand = np.where(np.all((ctr > bb0) & (ctr < bb1), 1))[0]
        dd, _ = kd.query(ctr[cand]); faces |= set(cand[dd < 0.04].tolist())
        fs = np.array(sorted(faces))
        ring = fadj[np.isin(fadj, fs).any(1)].ravel(); fs = np.unique(np.r_[fs, ring])
        sub = ai.submesh([fs], append=True)
        if len(sub.faces) < 2: continue
        # 3 mm thick bridge: the sheet and a copy 3 mm inward, joined at the rim
        sub.merge_vertices()
        trimesh.smoothing.filter_taubin(sub, lamb=0.5, nu=-0.53, iterations=40)   # AI noise out of the patch
        vn = sub.vertex_normals
        inner = sub.copy(); inner.vertices = sub.vertices - vn * 0.003; inner.invert()
        rim = trimesh.grouping.group_rows(sub.edges_sorted, require_count=1)
        e = sub.edges[rim]; nv = len(sub.vertices)
        side = np.vstack([np.c_[e[:, 0], e[:, 1], e[:, 1] + nv], np.c_[e[:, 0], e[:, 1] + nv, e[:, 0] + nv]])
        br = trimesh.Trimesh(np.vstack([sub.vertices, inner.vertices]), np.vstack([sub.faces, inner.faces + nv, side]), process=True)
        br.fix_normals()
        host = max(set(near[idx]), key=list(near[idx]).count); other = max(set(sec[idx]), key=list(sec[idx]).count)
        nm = f'bridge_{host}__{other}_{c}'
        mat = parts[host].mesh.visual.material if host in parts and hasattr(parts[host].mesh.visual, 'material') else None
        if mat is not None: br.visual = trimesh.visual.TextureVisuals(material=mat)
        parts[nm] = geom.Part(nm, br)
        out.append(dict(part=nm, joins=[host, other], gap_points=int(len(idx)), faces=int(len(br.faces)),
                        max_gap_mm=round(1000 * float(d[idx].max()), 1), centre=np.round(Q[idx].mean(0), 3).tolist()))
    return out


def main(ai_p, cand_p, out_p, rep_p):
    ai = trimesh.load(ai_p, force='mesh')
    parts, scene = geom.load(cand_p)
    log = dict(snap=[], fill=None)
    for r in range(ROUNDS): snap_round(ai, parts, log['snap'])
    log['fill'] = fill(ai, parts, log)
    geom.save(parts, scene, out_p)
    json.dump(log, open(rep_p, 'w'), indent=1, default=float)
    print(json.dumps(dict(snap=[dict(gap_points_before=s['gap_points_before'], parts=len(s['parts_moved'])) for s in log['snap']],
                          bridges=len(log['fill']))))


if __name__ == '__main__':
    main(*sys.argv[1:5])
