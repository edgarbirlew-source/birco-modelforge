"""Whole-truck integrity tests, run on every candidate from C13 on (owner process rule 2026-11-05 13:48Z).
Any FAIL blocks the candidate.

  overlap  no two surfaces from different parts may cross each other or sit closer than 1 mm, except at defined
           seams (engine/fuse/integrity_seams.json: pairs of parts that are meant to touch, each with a reason).
           Crossing: every edge of part A is cast as a segment against part B (and B's edges against A); a hit
           inside the segment means the surfaces cross. Closeness: vertices, edge mid-points and face centres of
           A inside the shared box are measured to B (exact closest point); under 1 mm counts.
  orphan   no disconnected piece under 50 cm2 anywhere on the truck unless its part is on the approved list
           (same JSON file, each entry with a reason). A piece = one connected component of a part (shared
           vertices after welding).

usage: python -m engine.fuse.integrity CANDIDATE.glb OUT.json
"""
import sys, json, fnmatch, os
import numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, '.')
from engine.apprentice import geom

TOUCH = 0.001          # closer than 1 mm = overlap
ORPHAN_AREA = 0.005    # 50 cm2
RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'integrity_seams.json')


def load_rules(path=RULES):
    r = json.load(open(path))
    return r['seams'], r['approved_small']


def _match(name, pat):
    return fnmatch.fnmatchcase(name, pat)


def seam_ok(a, b, seams):
    for s in seams:
        p, q = s['pair']
        if (_match(a, p) and _match(b, q)) or (_match(a, q) and _match(b, p)): return s
    return None


CHUNK = 4000


def _ray(m):
    try:
        from trimesh.ray.ray_pyembree import RayMeshIntersector
        return RayMeshIntersector(m)
    except Exception:
        return trimesh.ray.ray_triangle.RayMeshIntersector(m)


def crossings(A, B, box):
    """count edges of A (inside box) that pass through B's surface, and return the crossing points"""
    E = A.edges_unique; V = A.vertices; p0 = V[E[:, 0]]; p1 = V[E[:, 1]]
    k = np.all((np.minimum(p0, p1) <= box[1]) & (np.maximum(p0, p1) >= box[0]), axis=1)
    if not k.any(): return np.zeros((0, 3))
    p0, p1 = p0[k], p1[k]; d = p1 - p0; L = np.linalg.norm(d, axis=1); ok = L > 1e-9
    p0, d, L = p0[ok], d[ok] / L[ok, None], L[ok]
    TB = B.vertices[B.faces]; kb = np.all((TB.min(1) <= box[1]) & (TB.max(1) >= box[0]), axis=1)
    if not kb.any(): return np.zeros((0, 3))
    if not kb.all(): B = trimesh.Trimesh(B.vertices, B.faces[kb], process=False)   # only B's triangles in the shared box can be crossed
    R = _ray(B); out = []
    for s in range(0, len(p0), CHUNK):          # in chunks: one call with every edge of a 300k-triangle part ran the container out of memory
        q0, qd, qL = p0[s:s + CHUNK], d[s:s + CHUNK], L[s:s + CHUNK]
        loc, ri, _ = R.intersects_location(q0, qd, multiple_hits=True)
        if not len(ri): continue
        t = ((loc - q0[ri]) * qd[ri]).sum(1)
        out.append(loc[(t > 1e-6) & (t < qL[ri] - 1e-6)])
    return np.vstack(out) if out else np.zeros((0, 3))


def closeness(A, B, box, tree_B):
    P = np.vstack([A.vertices, A.triangles_center, A.vertices[A.edges_unique].mean(1)])
    P = P[np.all((P >= box[0]) & (P <= box[1]), axis=1)]
    if not len(P): return np.zeros((0, 3)), np.zeros(0)
    dk, _ = tree_B.query(P, distance_upper_bound=0.02)
    P = P[np.isfinite(dk)]
    if not len(P): return np.zeros((0, 3)), np.zeros(0)
    d = np.concatenate([trimesh.proximity.closest_point(B, P[s:s + CHUNK])[1] for s in range(0, len(P), CHUNK)])   # chunked, as above
    return P[d < TOUCH], d[d < TOUCH]


def overlap_test(W, seams):
    names = sorted(W); bb = {n: W[n].bounds for n in names}
    trees = {}
    def tree(n):
        if n not in trees:
            m = W[n]; pts = np.vstack([m.vertices, m.triangles_center, trimesh.sample.sample_surface_even(m, min(200000, max(2000, int(m.area / 4e-5))), seed=1)[0]])
            trees[n] = cKDTree(pts)
        return trees[n]
    rows, seam_rows = [], []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            lo = np.maximum(bb[a][0], bb[b][0]) - TOUCH; hi = np.minimum(bb[a][1], bb[b][1]) + TOUCH
            if np.any(lo > hi): continue
            box = (lo, hi)
            x = np.vstack([crossings(W[a], W[b], box), crossings(W[b], W[a], box)])
            c1, _ = closeness(W[a], W[b], box, tree(b)); c2, _ = closeness(W[b], W[a], box, tree(a))
            n_close = len(c1) + len(c2)
            if not len(x) and not n_close: continue
            allp = np.vstack([x, c1, c2])
            r = dict(a=a, b=b, crossing_points=int(len(x)), points_under_1mm=int(n_close),
                     where=[round(float(v), 3) for v in allp.mean(0)], extent_m=[round(float(v), 3) for v in (allp.max(0) - allp.min(0))])
            s = seam_ok(a, b, seams)
            if s: r['seam'] = s['reason']; seam_rows.append(r)
            else: rows.append(r)
    return dict(status='PASS' if not rows else 'FAIL', failing_pairs=len(rows), seam_pairs=len(seam_rows),
                rule='surfaces of different parts may not cross or sit closer than 1 mm, except at the defined seams',
                failures=sorted(rows, key=lambda r: -(r['crossing_points'] + r['points_under_1mm'])), seams=seam_rows)


def orphan_test(W, approved):
    rows, ok = [], []
    for n in sorted(W):
        m = W[n]
        comps = m.split(only_watertight=False)
        for c in comps:
            if c.area >= ORPHAN_AREA: continue
            r = dict(part=n, area_cm2=round(c.area * 1e4, 2), faces=int(len(c.faces)), centre=[round(float(v), 3) for v in c.bounds.mean(0)])
            app = next((a for a in approved if _match(n, a['part'])), None)
            if app: r['approved'] = app['reason']; ok.append(r)
            else: rows.append(r)
    return dict(status='PASS' if not rows else 'FAIL', orphans=len(rows), approved_small_pieces=len(ok),
                rule='no disconnected piece under 50 cm2 unless its part is on the approved list',
                failures=rows, approved=ok)


def run(glb, rules=RULES):
    parts, _ = geom.load(glb); W = {n: p.welded for n, p in parts.items()}
    seams, approved = load_rules(rules)
    return dict(candidate=glb, overlap=overlap_test(W, seams), orphan=orphan_test(W, approved))


if __name__ == '__main__':
    res = run(sys.argv[1]); json.dump(res, open(sys.argv[2], 'w'), indent=1)
    o, r = res['overlap'], res['orphan']
    print('overlap', o['status'], 'failing pairs', o['failing_pairs'], 'seam pairs', o['seam_pairs'])
    for f in o['failures'][:60]: print('  ', f['a'], '<>', f['b'], 'cross', f['crossing_points'], 'under1mm', f['points_under_1mm'], f['where'], f['extent_m'])
    print('orphan', r['status'], 'orphans', r['orphans'], 'approved', r['approved_small_pieces'])
    from collections import Counter
    print('  ', Counter(f['part'] for f in r['failures']).most_common(40))
