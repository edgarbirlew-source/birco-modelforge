"""C11 pass/fail tests (owner spec 2026-11-05 11:18Z): the cab glass area rebuilt from curves. Every result carries
its measured number; nothing is PASS without one.

  smoothness   windshield outer skin: largest angle between neighbouring triangles (a kink or fold shows up here),
               plus the zebra render (engine/fuse/zebra_render.py) for the eye
  symmetry     each left part against its right part mirrored (two-way largest distance), limit 1 mm
  gaps         visible gap from each glass edge to the pillar / frame (the gap as seen square to the glass), 5-7 mm,
               spread (max - min) shown, and no overlap: no glass vertex inside the pillar or frame solid
  no-AI zone   every face whose centre lies in the zone, counted by the source tag of its part (mesh extras.source)
  mirror       the housing is one connected piece; distance from the housing to the door sail (mount), limit 2 mm

usage: python -m engine.fuse.tests_c11 C11.glb OUT.json [C10.glb]
"""
import sys, json, struct
import numpy as np, trimesh
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
sys.path.insert(0, '.'); sys.path.insert(0, 'engine/hardsurface')
from engine.apprentice import geom
import f350_c11 as B


def sources(glb):
    b = open(glb, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    mesh_src = {m['name']: (m.get('extras') or {}).get('source', 'untagged') for m in j['meshes']}
    return {nd['name']: mesh_src.get(j['meshes'][nd['mesh']]['name'], 'untagged') for nd in j['nodes'] if 'mesh' in nd}


def smoothness(m, crease=30.0):
    """largest neighbour angle over the windshield skin (edges sharper than `crease` are the 5 mm edge wall)"""
    w = m.copy(); w.merge_vertices(merge_tex=True, merge_norm=True)
    a = np.degrees(w.face_adjacency_angles)
    skin = a[a < crease]
    return dict(max_neighbour_angle_deg=round(float(skin.max()), 2), p99_deg=round(float(np.percentile(skin, 99)), 2),
                edges=int(len(skin)), edge_wall_creases=int((a >= crease).sum()))


def hausdorff(a, b):
    pa, _ = trimesh.sample.sample_surface_even(a, 4000, seed=3); pb, _ = trimesh.sample.sample_surface_even(b, 4000, seed=3)
    pa = np.vstack([pa, a.vertices]); pb = np.vstack([pb, b.vertices])
    d1 = trimesh.proximity.closest_point(b, pa)[1].max(); d2 = trimesh.proximity.closest_point(a, pb)[1].max()
    return 1000 * float(max(d1, d2))


def mirrored(m):
    V = np.asarray(m.vertices).copy(); V[:, 0] *= -1
    return trimesh.Trimesh(V, np.asarray(m.faces)[:, ::-1], process=False)


def visible_gap(P, N, Bm, reach=0.06):
    """gap from each glass edge point P (normal N) to mesh Bm as seen square to the glass: Bm's triangles near P are
    projected on the glass tangent plane and the 2D distance from P to them is measured (0 = covered)."""
    out = []
    for p, n in zip(P, N):
        n = n / np.linalg.norm(n); a = np.cross(n, [0, 1, 0]); a = a if np.linalg.norm(a) > 0.1 else np.cross(n, [1, 0, 0])
        a /= np.linalg.norm(a); b = np.cross(n, a)
        T = Bm.triangles; c = T.mean(1); k = np.linalg.norm(c - p, axis=1) < reach
        if not k.any(): out.append(np.nan); continue
        polys = [Polygon([((q - p) @ a, (q - p) @ b) for q in t]) for t in T[k]]
        polys = [g.buffer(0) for g in polys if g.area > 1e-12]
        out.append(1000 * unary_union(polys).distance(Point(0, 0)) if polys else np.nan)
    return np.array(out)


def gap_row(name, P, N, Bm, glass):
    g = visible_gap(P, N, Bm); g = g[~np.isnan(g)]
    inside = int(Bm.contains(glass.vertices).sum()) if Bm.is_watertight else None
    if not len(g): return dict(status='FAIL', reason='no %s surface within 60 mm of the edge' % name)
    ok = 5.0 <= g.min() and g.max() <= 7.0 and inside == 0
    return dict(status='PASS' if ok else 'FAIL', points=int(len(g)), min_mm=round(float(g.min()), 1), median_mm=round(float(np.median(g)), 1),
                max_mm=round(float(g.max()), 1), spread_mm=round(float(g.max() - g.min()), 1), glass_vertices_inside=inside)


def main(glb, out, before=None):
    parts, _ = geom.load(glb); W = {n: p.welded for n, p in parts.items()}
    res = dict(candidate=glb)
    # 1. smoothness
    res['smoothness'] = dict(C11=smoothness(parts['windshield_glass'].mesh))
    if before:
        pb, _ = geom.load(before); res['smoothness']['C10'] = smoothness(pb['windshield_glass'].mesh)
    s = res['smoothness']['C11']; s['status'] = 'PASS' if s['max_neighbour_angle_deg'] <= 2.0 else 'FAIL'
    s['rule'] = 'no neighbour angle over 2 degrees on the glass skin (a crease or fold); zebra render for the eye'
    # 2. symmetry
    sym = {}
    for L in ('a_pillar_L', 'door_glass_L', 'door_frame_L', 'beltline_L', 'door_sail_L', 'mirror_L', 'mirror_L_glass', 'mirror_L_lens', 'cab_interior_L'):
        R = L.replace('_L', '_R')
        d = hausdorff(W[L], mirrored(W[R])); sym[L[:-2] if L.endswith('_L') else L.replace('_L', '')] = dict(max_mm=round(d, 3), status='PASS' if d <= 1.0 else 'FAIL')
    for n in ('windshield_glass', 'windshield_frit', 'roof_header', 'cowl_panel'):
        d = hausdorff(W[n], mirrored(W[n])); sym[n + ' (self)'] = dict(max_mm=round(d, 3), status='PASS' if d <= 1.0 else 'FAIL')
    res['symmetry'] = dict(status='PASS' if all(r['status'] == 'PASS' for r in sym.values()) else 'FAIL', parts=sym)
    # 3. gaps (edge points are the build curves, which are vertices of the exported glass)
    f, n0 = B.ws_surface(); vs = np.linspace(0.04, 0.96, 40)
    gaps = {}
    for sd, u in (('L', 0.0), ('R', 1.0)):
        P = np.array([f(u, v) for v in vs]); N = np.array([B.K.normal(f, u, v) for v in vs])
        gaps[f'windshield_to_pillar_{sd}'] = gap_row('pillar', P, N, W[f'a_pillar_{sd}'], W['windshield_glass'])
    _, E, Rr = B.pillar_left(f, n0)
    c_lo, c_hi, d_f, d_r, Rz = B.door_outline(Rr)
    vk = (B.KNEE_Y - B.BELT_Y) / (B.DOOR_TOP_Y - B.BELT_Y)
    edges = dict(top=[c_hi(u) for u in np.linspace(0.08, 0.92, 30)], rear=[d_r(v) for v in np.linspace(0.08, 0.92, 24)],
                 front_bar=[d_f(v) for v in np.linspace(0.1 * vk, 0.9 * vk, 12)], front_pillar=[d_f(v) for v in np.linspace(vk + 0.08, 0.92, 20)])
    for sd, s_ in (('L', 1), ('R', -1)):
        for k, pts in edges.items():
            P = np.array([B.door_map(z, y, w=-B.DOOR_INSET) for z, y in pts]); P[:, 0] *= s_
            N = np.tile([-1.0 * s_, 0, 0], (len(P), 1))
            tgt = W[f'a_pillar_{sd}'] if k == 'front_pillar' else W[f'door_frame_{sd}']
            gaps[f'door_glass_{k}_{sd}'] = gap_row('frame', P, N, tgt, W[f'door_glass_{sd}'])
    res['gaps'] = dict(status='PASS' if all(r['status'] == 'PASS' for r in gaps.values()) else 'FAIL', edges=gaps,
                       rule='visible gap 5-7 mm along the whole edge, no glass vertex inside the pillar or frame')
    # 4. no-AI zone
    src = sources(glb); per = {}
    for n, m in W.items():
        k = B.in_zone(m.triangles_center)
        if k.any(): per[n] = dict(source=src.get(n, 'untagged'), faces_in_zone=int(k.sum()))
    by = {}
    for n, r in per.items(): by[r['source']] = by.get(r['source'], 0) + r['faces_in_zone']
    ai = by.get('ai', 0) + by.get('untagged', 0)
    res['no_ai_zone'] = dict(status='PASS' if ai == 0 else 'FAIL', faces_by_source=by, parts=per,
                             note="source tags: curve = built in C11 from edge curves; hand = earlier hand-built candidate geometry (C5-C10 code); ai = from the TripoSR/AI mesh")
    # 5. mirror
    mir = {}
    for sd in ('L', 'R'):
        h = W[f'mirror_{sd}']; comps = len(h.split(only_watertight=False))
        P, _ = trimesh.sample.sample_surface_even(h, 20000, seed=4)
        d = trimesh.proximity.closest_point(W[f'door_sail_{sd}'], P)[1].min()
        mir[sd] = dict(housing_pieces=comps, gap_to_sail_mm=round(1000 * float(d), 2),
                       status='PASS' if comps == 1 and d <= 0.002 else 'FAIL')
    res['mirror'] = dict(status='PASS' if all(r['status'] == 'PASS' for r in mir.values()) else 'FAIL', sides=mir)
    json.dump(res, open(out, 'w'), indent=1, default=float)
    for k in ('smoothness', 'symmetry', 'gaps', 'no_ai_zone', 'mirror'):
        r = res[k]; print(k, r.get('status', r.get('C11', {}).get('status')))
    print(json.dumps(res['smoothness'])); print(json.dumps(res['mirror']))
    for k, v in res['gaps']['edges'].items(): print(' gap', k, v)
    for k, v in res['symmetry']['parts'].items(): print(' sym', k, v)
    print(' zone', res['no_ai_zone']['faces_by_source'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
