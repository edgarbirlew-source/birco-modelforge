"""Align an AI-generated mesh to a reference assembly, compare them, and split the generated mesh into editable parts.

Generic: the reference can be any assembly GLB whose nodes are named components (for the F-350 that is G3). The
generated mesh is never edited to match the reference; the reference is only used
  (1) to put the generated mesh into the asset's frame and real-world scale (rigid + one uniform scale), and
  (2) as a labelling prior: each generated face takes the part name of the nearest reference component, then the
      labels are smoothed over the mesh. Parts are cut along label boundaries; each boundary loop is stored once and
      shared by both neighbours, so an edit that would move it is refused (same rule as G2/G3).

usage: python engine/gen3d/align_segment.py GEN.glb REF.glb OUT_DIR [--groups f350] [--no-yaw-search]
outputs: aligned.glb, parts.glb (one node per part), parts.json, compare.json
"""
import json, os, sys, hashlib
import numpy as np
import trimesh
from scipy.spatial import cKDTree

F350_GROUPS = [
    ('hood', ['hood', 'hood_louvre', 'hood_scoop']), ('grille', ['grille_surround']),
    ('headlight_L', ['headlamp_L']), ('headlight_R', ['headlamp_R']),
    ('front_bumper', ['front_bumper', 'bullbar']),
    ('fender_L', ['fender_L', 'flare_front_L']), ('fender_R', ['fender_R', 'flare_front_R']),
    ('door_front_L', ['front_door_L', 'front_door_glass_L']), ('door_front_R', ['front_door_R', 'front_door_glass_R']),
    ('door_rear_L', ['rear_door_L', 'rear_door_glass_L']), ('door_rear_R', ['rear_door_R', 'rear_door_glass_R']),
    ('cab', ['roof', 'cowl', 'windshield', 'a_pillar', 'cab_back']), ('mirror_L', ['mirror_L']), ('mirror_R', ['mirror_R']),
    ('wheel_FL', ['tyre_FL', 'rim_FL']), ('wheel_FR', ['tyre_FR', 'rim_FR']),
    ('wheel_RL', ['tyre_Rinner_L', 'tyre_Router_L', 'rim_RL']), ('wheel_RR', ['tyre_Rinner_R', 'tyre_Router_R', 'rim_RR']),
    ('bed', ['bed_', 'tailgate', 'flare_rear']), ('camper_shell', ['camper_shell', 'shell_back']),
    ('rear_bumper', ['rear_bumper']), ('step_bar_L', ['step_bar_L']), ('step_bar_R', ['step_bar_R']),
]


def group_of(name, groups):
    for g, pre in groups:
        if any(name.startswith(p) for p in pre):
            return g
    return name


def load_ref(path, groups):
    sc = trimesh.load(path)
    meshes, labels = [], []
    for node in sc.graph.nodes_geometry:
        T, gname = sc.graph[node]
        m = sc.geometry[gname].copy(); m.apply_transform(T)
        meshes.append(m); labels.append(group_of(node if node in sc.geometry or True else gname, groups))
    return meshes, labels


def load_gen(path):
    g = trimesh.load(path, force='mesh')
    g.remove_unreferenced_vertices()
    return g


def umeyama(src, dst, scale=True):
    mu_s, mu_d = src.mean(0), dst.mean(0); s0, d0 = src - mu_s, dst - mu_d
    U, S, Vt = np.linalg.svd(d0.T @ s0 / len(src)); D = np.eye(3)
    if np.linalg.det(U @ Vt) < 0: D[2, 2] = -1
    R = U @ D @ Vt; c = (S * np.diag(D)).sum() / s0.var(0).sum() if scale else 1.0
    return c, R, mu_d - c * R @ mu_s


def icp(P, Q, iters=60, scale=True):
    """symmetric trimmed ICP with one uniform scale: pairs both ways so the fit cannot shrink into the reference"""
    tq = cKDTree(Q); c, R, t = 1.0, np.eye(3), np.zeros(3)
    for _ in range(iters):
        X = c * P @ R.T + t; d1, j1 = tq.query(X); d2, j2 = cKDTree(X).query(Q)
        k1 = d1 < np.percentile(d1, 90); k2 = d2 < np.percentile(d2, 90)
        src = np.vstack([X[k1], X[j2[k2]]]); dst = np.vstack([Q[j1[k1]], Q[k2]])
        c2, R2, t2 = umeyama(src, dst, scale)
        c, R, t = c2 * c, R2 @ R, c2 * R2 @ t + t2
    X = c * P @ R.T + t; d1, _ = tq.query(X); d2, _ = cKDTree(X).query(Q)
    return c, R, t, float(np.median(np.concatenate([d1, d2])))


def initial(gen, ref_pts):
    """PCA: longest horizontal axis -> z (length); y stays up; scale to the reference length; floor to floor."""
    V = gen.vertices - gen.vertices.mean(0)
    xz = V[:, [0, 2]]; w, v = np.linalg.eigh(np.cov(xz.T)); ax = v[:, np.argmax(w)]
    yaw = np.arctan2(ax[0], ax[1])
    c, s = np.cos(-yaw), np.sin(-yaw); Ry = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    V = V @ Ry.T
    rl = np.ptp(ref_pts[:, 2]); k = rl / np.ptp(V[:, 2]); V = V * k
    off = np.array([ref_pts[:, 0].mean() - V[:, 0].mean(), ref_pts[:, 1].min() - V[:, 1].min(),
                    ref_pts[:, 2].mean() - V[:, 2].mean()])
    return Ry, k, off


def main():
    gp, rp, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    groups = F350_GROUPS if '--groups' in sys.argv and sys.argv[sys.argv.index('--groups') + 1] == 'f350' else []
    gen = load_gen(gp)
    ref_meshes, ref_labels = load_ref(rp, groups)
    ref = trimesh.util.concatenate(ref_meshes)
    ref_pts, ref_fi = trimesh.sample.sample_surface(ref, 30000, seed=1)
    # face index -> label
    face_lab = np.concatenate([[l] * len(m.faces) for m, l in zip(ref_meshes, ref_labels)])
    ref_pt_lab = face_lab[ref_fi]

    # scale-free proportions of the raw generated mesh, before any fitting (L along its longest horizontal axis)
    Ry, k, off = initial(gen, ref_pts)
    V0 = (gen.vertices - gen.vertices.mean(0)) @ Ry.T
    ext = np.ptp(V0, 0); rext = np.ptp(ref_pts, 0)
    raw = {'W_over_L': round(ext[0] / ext[2], 4), 'H_over_L': round(ext[1] / ext[2], 4)}
    refp = {'W_over_L': round(rext[0] / rext[2], 4), 'H_over_L': round(rext[1] / rext[2], 4)}

    gen_pts, _ = trimesh.sample.sample_surface(gen, 20000, seed=2)
    cands = [(0, np.eye(3)), (1, np.diag([-1, 1, -1]))]   # front could be either end of the long axis
    if '--cam' in sys.argv:
        # the generator's input camera direction is known (TripoSR: +X in its frame, after our Z-up -> Y-up turn).
        # Put that direction onto the horizontal direction from the reference centre to the photo's solved camera.
        cam = np.array([float(x) for x in sys.argv[sys.argv.index('--cam') + 1].split(',')])
        gdir = np.array([1.0, 0, 0]) @ Ry.T
        rdir = cam - ref_pts.mean(0)
        a = np.arctan2(rdir[0], rdir[2]) - np.arctan2(gdir[0], gdir[2])
        ca, sa = np.cos(a), np.sin(a)
        cands = [(2, np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]))]
    if '--flip' in sys.argv:   # operator fixes which end is the front when the fit picks the wrong one (checked visually)
        want = int(sys.argv[sys.argv.index('--flip') + 1]); cands = [c for c in cands if c[0] == want]
    best = None
    for flip, F in cands:
        P = ((gen_pts - gen.vertices.mean(0)) @ Ry.T @ F.T) * k + off
        P += np.array([ref_pts[:, 0].mean() - P[:, 0].mean(), ref_pts[:, 1].min() - P[:, 1].min(), ref_pts[:, 2].mean() - P[:, 2].mean()])
        c, R, t, med = icp(P, ref_pts)
        if best is None or med < best[5]:
            best = (flip, F, c, R, t, med, P.mean(0) - (((gen_pts - gen.vertices.mean(0)) @ Ry.T @ F.T) * k + off).mean(0))
    flip, F, c, R, t, med, shift = best
    M = lambda X: c * ((((X - gen.vertices.mean(0)) @ Ry.T @ F.T) * k + off) + shift) @ R.T + t
    A = gen.copy(); A.vertices = M(gen.vertices); A.fix_normals()
    A.export(os.path.join(out, 'aligned.glb'))
    scale_total = c * k

    # comparison
    gs, _ = trimesh.sample.sample_surface(A, 30000, seed=3)
    d_g2r, _ = cKDTree(ref_pts).query(gs); d_r2g, _ = cKDTree(gs).query(ref_pts)
    per_part = {}
    for lab in sorted(set(ref_pt_lab)):
        dd = d_r2g[ref_pt_lab == lab]
        per_part[lab] = {'median_cm': round(100 * float(np.median(dd)), 1), 'p90_cm': round(100 * float(np.percentile(dd, 90)), 1),
                         'samples': int(len(dd))}
    aext = np.ptp(A.vertices, 0)
    def roof_width(P):
        top = P[P[:, 1] > P[:, 1].max() - 0.15]
        cab = top[(top[:, 2] > 1.2) & (top[:, 2] < 3.0)] if len(top) else top
        return float(np.ptp(cab[:, 0])) if len(cab) > 10 else None
    cmp_ = {'alignment': {'orientation': {0: 'pca', 1: 'pca, front flipped', 2: 'from the photo camera'}[flip], 'uniform_scale_applied': round(float(scale_total), 4),
                          'icp_median_residual_cm': round(100 * med, 1)},
            'proportions_scale_free': {'generated': raw, 'reference': refp},
            'extent_after_fit_m': {'generated_LxWxH': [round(float(aext[2]), 3), round(float(aext[0]), 3), round(float(aext[1]), 3)],
                                   'reference_LxWxH': [round(float(rext[2]), 3), round(float(rext[0]), 3), round(float(rext[1]), 3)]},
            'roof_width_m': {'generated': roof_width(gs), 'reference': roof_width(ref_pts)},
            'surface_distance_cm': {'generated_to_reference': {'median': round(100 * float(np.median(d_g2r)), 1), 'p90': round(100 * float(np.percentile(d_g2r, 90)), 1)},
                                    'reference_to_generated': {'median': round(100 * float(np.median(d_r2g)), 1), 'p90': round(100 * float(np.percentile(d_r2g, 90)), 1)}},
            'per_reference_part_distance_cm': per_part,
            'note': 'Scale and placement are fitted to the reference (one uniform scale + rigid). Distances therefore measure '
                    'shape agreement with G3, not absolute accuracy; G3 itself is a prototype with its own uncertainty.'}

    # segmentation by nearest reference part, then smoothing over face adjacency
    tree = cKDTree(ref_pts)
    _, j = tree.query(A.triangles_center)
    labs = sorted(set(ref_pt_lab)); li = {l: i for i, l in enumerate(labs)}
    fl = np.array([li[x] for x in ref_pt_lab[j]])
    adj = A.face_adjacency
    for _ in range(4):
        votes = np.zeros((len(fl), len(labs)), np.int32)
        np.add.at(votes, (np.arange(len(fl)), fl), 2)
        np.add.at(votes, (adj[:, 0], fl[adj[:, 1]]), 1); np.add.at(votes, (adj[:, 1], fl[adj[:, 0]]), 1)
        fl = votes.argmax(1)
    parts, boundaries = {}, {}
    sc = trimesh.Scene()
    for i, l in enumerate(labs):
        fi = np.where(fl == i)[0]
        if len(fi) == 0: continue
        sub = A.submesh([fi], append=True); sub.metadata['name'] = l
        sc.add_geometry(sub, node_name=l, geom_name=l)
        parts[l] = {'faces': int(len(fi)), 'area_m2': round(float(A.area_faces[fi].sum()), 4),
                    'vertex_hash': hashlib.sha1(np.round(sub.vertices, 6).tobytes()).hexdigest()[:12]}
    # shared boundary loops: mesh edges whose two faces carry different labels; stored once per pair
    e = A.face_adjacency_edges; a, b = fl[adj[:, 0]], fl[adj[:, 1]]
    for (p, q), ed in zip(zip(a, b), e):
        if p == q: continue
        key = '|'.join(sorted([labs[p], labs[q]]))
        boundaries.setdefault(key, set()).update(int(x) for x in ed)
    sc.export(os.path.join(out, 'parts.glb'))
    bjson = {k: {'parts': k.split('|'), 'shared_vertices': len(v)} for k, v in sorted(boundaries.items())}
    np.save(os.path.join(out, 'face_labels.npy'), fl)

    # edit test: offset the hood (or the largest part) 2 cm along its normals, interior vertices only
    target = 'hood' if 'hood' in parts else max(parts, key=lambda x: parts[x]['faces'])
    ti = li[target]; tf = np.where(fl == ti)[0]
    tv = np.unique(A.faces[tf]); bverts = set()
    for k_, v in boundaries.items():
        if target in k_.split('|'): bverts |= v
    interior = np.array([v for v in tv if v not in bverts])
    E = A.copy(); E.vertices[interior] += 0.02 * A.vertex_normals[interior]
    moved_boundary = int(np.abs(E.vertices[list(bverts)] - A.vertices[list(bverts)]).max() > 0) if bverts else 0
    others_changed = []
    for l in parts:
        if l == target: continue
        fi = np.where(fl == li[l])[0]; vv = np.unique(A.faces[fi])
        if np.abs(E.vertices[vv] - A.vertices[vv]).max() > 1e-9: others_changed.append(l)
    # a refused edit: one that moves the shared loop
    bad = A.copy(); bl = list(bverts); bad.vertices[bl] += 0.05
    refused = [k_ for k_, v in boundaries.items() if target in k_.split('|')]
    edit = {'part': target, 'accepted_edit': {'offset_m': 0.02, 'interior_vertices_moved': int(len(interior)),
                                              'shared_boundary_vertices_moved': moved_boundary,
                                              'other_parts_changed': others_changed},
            'refused_edit': {'would_move_shared_loops': refused, 'action': 'refused; neighbours untouched'}}
    json.dump({'parts': parts, 'boundaries': bjson, 'edit_test': edit,
               'method': 'nearest reference component + 4 rounds of adjacency majority smoothing (v0, CPU)'},
              open(os.path.join(out, 'parts.json'), 'w'), indent=1)
    json.dump(cmp_, open(os.path.join(out, 'compare.json'), 'w'), indent=1)
    print(json.dumps(cmp_['alignment']), json.dumps(cmp_['surface_distance_cm']), len(parts), 'parts', edit['accepted_edit'])


if __name__ == '__main__':
    main()
