"""Automated mesh validation for a multi-part GLB. Per part (node group): triangles, boundary edges and loops
(with perimeter), non-manifold edges, duplicate and degenerate faces, winding consistency, closed-volume sign (flipped
normals), and pairwise interpenetration of closed parts (sampled). Writes JSON + CSV.
usage: python mesh_audit.py IN.glb OUT_PREFIX
A boundary loop is listed with its perimeter and centre so it can be classified: an intentional panel edge (a single-
sided panel's outline) versus an unintended hole. Nothing is changed in the model."""
import sys, json, csv, re, numpy as np, trimesh
from collections import defaultdict

src, outp = sys.argv[1:3]
s = trimesh.load(src)
groups = defaultdict(list)
for n in s.graph.nodes_geometry:
    T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T)
    # topology is judged on positions: vertices split only for normals/UVs (shading seams) are welded first
    m = trimesh.Trimesh(m.vertices.copy(), m.faces.copy(), process=False); m.merge_vertices(digits_vertex=6)
    k = re.sub(r'_[0-9a-f]{6}$', '', n); k = re.sub(r'_\d+$', '', k)
    for w in ('wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'):
        if n.startswith(w): k = w
    groups[k].append((n, m))


def loops(m):
    """boundary loops: list of (n_edges, perimeter, centre)"""
    e = m.edges_sorted; idx = trimesh.grouping.group_rows(e, require_count=1)
    if not len(idx): return []
    be = e[idx]; adj = defaultdict(list)
    for a, b in be: adj[a].append(b); adj[b].append(a)
    seen = set(); out = []
    for a, b in be:
        if (a, b) in seen: continue
        comp = set(); stack = [a]
        while stack:
            v = stack.pop()
            if v in comp: continue
            comp.add(v); stack += adj[v]
        ce = [(x, y) for x, y in be if x in comp]
        for x, y in ce: seen.add((x, y))
        per = float(sum(np.linalg.norm(m.vertices[x] - m.vertices[y]) for x, y in ce))
        out.append((len(ce), round(per, 3), m.vertices[list(comp)].mean(0).round(3).tolist()))
    return out


rows = []; rep = {}
for k, items in sorted(groups.items()):
    tot = dict(part=k, meshes=len(items), tris=0, boundary_edges=0, loops=0, small_loops=0, nonmanifold_edges=0, dup_faces=0,
               degenerate=0, winding_ok=True, closed_meshes=0, inverted_closed=0)
    lp = []
    for n, m in items:
        tot['tris'] += len(m.faces)
        e = m.edges_sorted; cnt = trimesh.grouping.group_rows(e, require_count=1)
        tot['boundary_edges'] += len(cnt)
        uniq, inv, c = np.unique(e, axis=0, return_inverse=True, return_counts=True); tot['nonmanifold_edges'] += int((c > 2).sum())
        fs = np.sort(m.faces, 1); _, fc = np.unique(fs, axis=0, return_counts=True); tot['dup_faces'] += int((fc > 1).sum())
        tot['degenerate'] += int((m.area_faces < 1e-10).sum())
        if not m.is_winding_consistent: tot['winding_ok'] = False
        if m.is_watertight:
            tot['closed_meshes'] += 1
            if m.volume < 0: tot['inverted_closed'] += 1
        L = loops(m); lp += [dict(mesh=n, edges=a, perimeter_m=b, centre=c) for a, b, c in L]
    tot['loops'] = len(lp); tot['small_loops'] = sum(1 for l in lp if l['perimeter_m'] < 0.3)
    rows.append(tot); rep[k] = dict(summary=tot, boundary_loops=sorted(lp, key=lambda l: -l['perimeter_m'])[:40])

# pairwise interpenetration between closed meshes of different parts (sampled surface points inside the other part)
closed = [(k, n, m) for k, items in groups.items() for n, m in items if m.is_watertight and len(m.faces) > 20]
pen = []
for i, (ka, na, ma) in enumerate(closed):
    for kb, nb, mb in closed[i + 1:]:
        if ka == kb: continue
        if not np.all(ma.bounds[0] < mb.bounds[1]) or not np.all(mb.bounds[0] < ma.bounds[1]): continue
        best = None
        for (xa, ya, mx), (xb, yb, my) in (((ka, na, ma), (kb, nb, mb)), ((kb, nb, mb), (ka, na, ma))):   # both directions:
            p, _ = trimesh.sample.sample_surface_even(mx, 300, seed=1)                                        # the result does not
            try:                                                                                              # depend on part order
                inside = my.contains(p)
            except Exception:
                continue
            frac = float(inside.mean())
            if frac > 0.02:
                _, d, _ = trimesh.proximity.closest_point(my, p[inside])   # how deep the inside samples sit
                r = dict(a=ya, b=yb, frac_a_inside_b=round(frac, 3), max_depth_mm=round(float(d.max()) * 1000, 1),
                         kind='seated contact (<= 12 mm)' if d.max() <= 0.012 else 'intersection')
                if best is None or r['max_depth_mm'] > best['max_depth_mm']: best = r
        if best: pen.append(best)
json.dump(dict(source=src, parts=rep, interpenetrations=pen), open(outp + '.json', 'w'), indent=1)
with open(outp + '.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
T = {k: sum(r[k] for r in rows) for k in ('tris', 'boundary_edges', 'loops', 'small_loops', 'nonmanifold_edges', 'dup_faces', 'degenerate', 'inverted_closed')}
print(json.dumps(dict(parts=len(rows), **T, winding_bad=[r['part'] for r in rows if not r['winding_ok']], interpenetrations=len(pen))))
