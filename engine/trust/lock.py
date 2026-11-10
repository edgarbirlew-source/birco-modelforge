"""Protect accepted geometry during local edits.

An edit declares its SCOPE (part-name patterns, and/or boxes in the model frame). Everything outside the scope is
accepted geometry and must come out of the edit unchanged.

Part level (any GLB, `check_parts`): every part outside the scope must still exist and be geometrically identical
(hash of its world-space vertices at 0.1 mm and its faces); parts added or removed outside the scope are flagged too.

Vertex level (same-topology meshes, e.g. a fitted body re-fitted locally, `enforce`): vertices outside the editable
region are put back exactly on the accepted surface; a blend band (default 30 mm) around the region eases the edit into
the locked surface so no step appears. Fit loops call `enforce` after every step, so a local fix can never drift the
rest of an accepted body. `check_vertices` reports the largest move outside the region.

    python -m engine.trust.lock BASE.glb NEW.glb --scope 'hood*,grille*' [OUT.json]
"""
import os, sys, json, fnmatch, hashlib
import numpy as np


def part_hash(m, q=1e-4):
    v = np.round(np.asarray(m.vertices) / q).astype(np.int64)
    return hashlib.sha1(v.tobytes() + np.asarray(m.faces, np.int64).tobytes()).hexdigest()[:12]


def check_parts(base_glb, new_glb, scope, tol_mm=0.1):
    from .anchors import parts
    A, B = parts(base_glb), parts(new_glb); ins = lambda n: any(fnmatch.fnmatch(n, s) for s in scope)
    changed, removed, added, same, scoped = [], [], [], 0, []
    for n, m in A.items():
        if ins(n): scoped.append(n); continue
        if n not in B: removed.append(n); continue
        if part_hash(m) == part_hash(B[n]): same += 1; continue
        mv = None
        if len(m.vertices) == len(B[n].vertices): mv = float(np.abs(B[n].vertices - m.vertices).max() * 1000)
        if mv is not None and mv <= tol_mm: same += 1; continue
        row = dict(part=n, max_move_mm=None if mv is None else round(mv, 2), note='topology changed' if mv is None else 'vertices moved')
        if mv is None: row.update(surface_change(m, B[n], tol_mm))
        if mv is None and row['moved_share'] == 0: same += 1; continue
        changed.append(row)
    for n in B:
        if n not in A and not ins(n): added.append(n)
    return dict(base=os.path.basename(base_glb), candidate=os.path.basename(new_glb), scope=list(scope),
                protected_parts=len(A) - len(scoped), unchanged=same, changed_outside_scope=changed,
                removed_outside_scope=removed, added_outside_scope=added, parts_in_scope=len(scoped),
                pass_=not (changed or removed or added))


def surface_change(a, b, tol_mm=0.1, n=4000):
    """two versions of a part with different topology: how far the old surface is from the new one (and back), and the
    box (glTF metres) of the old surface that moved more than tol_mm"""
    import trimesh
    pa, _ = trimesh.sample.sample_surface(a, n, seed=1); pb, _ = trimesh.sample.sample_surface(b, n, seed=2)
    from .dist import Surface
    Sb, Sa = Surface(b), Surface(a)
    da = Sb.dist(pa) * 1000; db = Sa.dist(pb) * 1000
    floor = max(tol_mm, 1.5 * Sb.spacing_m * 1000)        # sampled distances below the sample spacing are noise
    mv = da > floor
    return dict(old_to_new_max_mm=round(float(da.max()), 2), new_to_old_max_mm=round(float(db.max()), 2),
                moved_share=round(float(mv.mean()), 4), noise_floor_mm=round(floor, 2),
                moved_box_m=None if not mv.any() else [pa[mv].min(0).round(3).tolist(), pa[mv].max(0).round(3).tolist()])


def region_mask(V, boxes=(), ids=None, part_of_vertex=None, scope=()):
    """editable vertices: inside any box ((lo xyz), (hi xyz)) or belonging to a part matching the scope"""
    V = np.asarray(V, float); m = np.zeros(len(V), bool)
    for lo, hi in boxes: m |= np.all((V >= lo) & (V <= hi), 1)
    if part_of_vertex is not None and scope:
        m |= np.array([any(fnmatch.fnmatch(p, s) for s in scope) for p in part_of_vertex])
    if ids is not None: m[np.asarray(ids)] = True
    return m


def enforce(V_accepted, V_edit, editable, band=0.03):
    """Return V_edit with every vertex outside `editable` restored to the accepted position; vertices within `band`
    (model units) of the editable region keep a share of the edit that falls smoothly from 1 to 0."""
    from scipy.spatial import cKDTree
    V0 = np.asarray(V_accepted, float); V1 = np.asarray(V_edit, float); e = np.asarray(editable, bool)
    if not e.any(): return V0.copy()
    d, _ = cKDTree(V0[e]).query(V0[~e]); w = np.zeros(len(V0)); w[e] = 1.0
    t = np.clip(1 - d / band, 0, 1) if band > 0 else np.zeros_like(d); w[~e] = t * t * (3 - 2 * t)
    return V0 + (V1 - V0) * w[:, None]


def check_vertices(V_accepted, V_edit, editable, band=0.03, tol=1e-4):
    from scipy.spatial import cKDTree
    V0 = np.asarray(V_accepted, float); V1 = np.asarray(V_edit, float); e = np.asarray(editable, bool)
    far = ~e
    if e.any() and band > 0:
        d, _ = cKDTree(V0[e]).query(V0); far = d > band
    mv = np.linalg.norm(V1 - V0, axis=1)
    return dict(locked_vertices=int(far.sum()), max_move_locked=float(mv[far].max()) if far.any() else 0.0,
                moved_locked=int((mv[far] > tol).sum()), pass_=bool(not far.any() or mv[far].max() <= tol))


if __name__ == '__main__':
    a = sys.argv[1:]; sc = a[a.index('--scope') + 1].split(',') if '--scope' in a else []
    r = check_parts(a[0], a[1], sc)
    rest = [x for x in a[2:] if x != '--scope' and x != ','.join(sc)]
    if rest: json.dump(r, open(rest[0], 'w'), indent=1)
    print(json.dumps({k: r[k] for k in r if k not in ('changed_outside_scope',)}, indent=1)[:3000]); print('changed outside scope:', len(r['changed_outside_scope']))
