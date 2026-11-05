"""Fold-safe deformation of panel meshes (general: no vehicle names, coordinates or sizes).

Lesson from the F-350 (defect register F350-D003/D004/D007): C6 moved the upper cab front with a displacement field
that ramps over a few centimetres. Where a sloped panel crosses that ramp, a vertex further up the ramp overtakes
its neighbour and the faces fold back on themselves (knife edges along the cowl, pillars, roof edge and the front
door glass). The coarse mesh hid part of it; a finer mesh followed the field and folded more.

`displace` applies a per-vertex displacement and then removes every fold the displacement created by smoothing the
displacement itself (never the geometry) around the folded edges, a few rings at a time, until no new fold is left.
Large-scale moves (where the field is smooth) are kept exactly; only the local shear that folds faces is relaxed.
Pinned vertices keep their full displacement (for example points that must stay on photo marks)."""
import numpy as np
import trimesh

FOLD_DEG = 160.0


def _dihedral(V, F, adj, adj_edges):
    m = trimesh.Trimesh(V, F, process=False)
    n = m.face_normals
    c = np.clip((n[adj[:, 0]] * n[adj[:, 1]]).sum(1), -1, 1)
    return np.degrees(np.arccos(c))


def displace(mesh, D, pinned=None, max_rounds=40, rings=2, sweeps=6):
    """mesh: welded trimesh (shared vertices); D: (n, 3) displacement. Returns (new mesh, log)."""
    V0 = np.asarray(mesh.vertices, float); F = np.asarray(mesh.faces)
    adj = mesh.face_adjacency; ae = mesh.face_adjacency_edges
    a0 = _dihedral(V0, F, adj, ae)
    pinned = np.zeros(len(V0), bool) if pinned is None else np.asarray(pinned, bool)
    nb = [[] for _ in range(len(V0))]
    for a, b in mesh.edges_unique:
        nb[a].append(b); nb[b].append(a)
    nb = [np.array(x, int) for x in nb]
    D = np.asarray(D, float).copy(); moved = np.linalg.norm(D, axis=1) > 0
    log = dict(rounds=0, folds_first=None, folds_left=None, vertices_relaxed=0)
    relaxed = np.zeros(len(V0), bool)
    for r in range(max_rounds):
        a1 = _dihedral(V0 + D, F, adj, ae)
        new = (a1 > FOLD_DEG) & (a1 > a0 + 1.0)
        if log['folds_first'] is None: log['folds_first'] = int(new.sum())
        if not new.any(): log['folds_left'] = 0; break
        sel = np.zeros(len(V0), bool); sel[ae[new].ravel()] = True; sel[F[adj[new].ravel()].ravel()] = True
        for _ in range(rings + r // 8):             # widen the relaxed band if a fold keeps coming back
            grow = sel.copy()
            for v in np.where(sel)[0]: grow[nb[v]] = True
            sel = grow
        sel &= moved & ~pinned
        relaxed |= sel
        idx = np.where(sel)[0]
        if not len(idx):                            # every vertex at the fold is pinned: nothing left to relax
            log['folds_left'] = int(new.sum()); log['rounds'] = r + 1; break
        for _ in range(sweeps):
            D[idx] = np.array([D[nb[v]].mean(0) if len(nb[v]) else D[v] for v in idx])
        log['rounds'] = r + 1
    else:
        a1 = _dihedral(V0 + D, F, adj, ae); log['folds_left'] = int(((a1 > FOLD_DEG) & (a1 > a0 + 1.0)).sum())
    log['vertices_relaxed'] = int(relaxed.sum())
    out = trimesh.Trimesh(V0 + D, F, process=False)
    if hasattr(mesh.visual, 'material'): out.visual = trimesh.visual.TextureVisuals(material=mesh.visual.material)
    return out, log
