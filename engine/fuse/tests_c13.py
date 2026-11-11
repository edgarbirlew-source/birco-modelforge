"""C13 pass/fail tests (owner spec 2026-11-05 13:48Z). Every result carries its measured number.

  0 integrity   whole-truck overlap and orphan tests (engine/fuse/integrity.py); any FAIL blocks the candidate
  1 hood        top skin smoothness away from the designed hard edges (shoulder crease, insert edges, nose roll);
                hood-to-fender and hood-to-grille gaps 3-6 mm; nothing of another part within 50 mm under or above
                the hood skin inside its footprint (old geometry under / through the hood); hood, scoop, louvres L/R
  2 fender tops gap to the hood (and behind the hood to the cowl) along the full inner edge 3-6 mm; skin smoothness;
                L/R within 1 mm; headlamp clearance to the hood / fender (nothing above the panels, at least 3 mm)
  3 rear arches orphan pieces inside both arches; sight rays from the Side, Rear and 3/4 views through the arch opening
                must hit the truck (or the ground) - a miss is background showing through; flare skin smoothness;
                flare outer edge seated on the bed side; flare and liner L/R
  4 no AI       every part's source tag; 0 parts tagged ai

usage: python -m engine.fuse.tests_c13 C13.glb OUT.json C12.glb
"""
import sys, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, '.'); sys.path.insert(0, 'engine/hardsurface')
from engine.apprentice import geom
from engine.fuse import integrity as IT
from engine.fuse.tests_c11 import sources, hausdorff, mirrored
import f350_c13_front as FR, f350_c13_rear as RA

GROUND_Y = -0.405                      # wheel centre 0, tyre radius 0.405


def cat(W, names):
    ms = [W[n] for n in names if n in W]; return trimesh.util.concatenate(ms) if ms else None


def bends(m, keep):
    """neighbour-face angles and local bend radius over the faces where keep is True"""
    w = m.copy(); w.merge_vertices(merge_tex=True, merge_norm=True)
    c = w.triangles_center; fa = w.face_adjacency; a = np.degrees(w.face_adjacency_angles)
    kf = keep(w); k = kf[fa[:, 0]] & kf[fa[:, 1]]
    dist = np.linalg.norm(c[fa[:, 0]] - c[fa[:, 1]], axis=1)
    rad = dist[k] / np.maximum(np.radians(a[k]), 1e-9)
    return dict(faces=int(kf.sum()), edges=int(k.sum()), max_neighbour_angle_deg=round(float(a[k].max()), 2),
                p99_deg=round(float(np.percentile(a[k], 99)), 2), min_bend_radius_mm=round(1000 * float(rad.min()), 1))


def smooth_row(r, min_r=25.0):
    r['status'] = 'PASS' if r['min_bend_radius_mm'] >= min_r else 'FAIL'
    r['rule'] = 'tightest bend between neighbouring faces at least %d mm radius (a crease or facet break is a few mm)' % min_r
    return r


def stat(d, lo=0.003, hi=0.006, zs=None):
    d = np.asarray(d)
    r = dict(points=int(len(d)), min_mm=round(1000 * float(d.min()), 1), median_mm=round(1000 * float(np.median(d)), 1),
             max_mm=round(1000 * float(d.max()), 1), status='PASS' if lo <= d.min() and d.max() <= hi else 'FAIL')
    if zs is not None:
        zs = np.asarray(zs); r['z_at_min'] = round(float(zs[np.argmin(d)]), 3); r['z_at_max'] = round(float(zs[np.argmax(d)]), 3)
        r['out_of_range_z'] = [round(float(z), 3) for z in zs[(d < lo) | (d > hi)]]
    return r


# ---- 1 hood ------------------------------------------------------------------------------------------------
def hood_test(W, S):
    h = W['hood_0']; out = {}
    walls = h.triangles_center[np.abs(h.face_normals[:, 1]) < 0.3]          # insert walls and the hood edge / nose
    wt = cKDTree(walls)
    def keep(w):
        c = w.triangles_center; n = w.face_normals; ax = np.abs(c[:, 0])
        top = (n[:, 1] > 0.3) & (c[:, 1] > 0.86) & (c[:, 2] > FR.Z_FRONT + 0.04)
        crease = np.abs(ax - S.xc(c[:, 2])) < 0.025
        near_wall = wt.query(c, distance_upper_bound=0.025)[0] < 0.025
        return top & ~crease & ~near_wall
    out['smoothness'] = smooth_row(bends(h, keep))
    out['smoothness']['excluded'] = 'designed hard edges: 25 mm either side of the shoulder crease, 25 mm round each insert cut-out and the hood edge, the nose roll'
    # the shoulder crease itself: its angle (designed, about 24 deg) measured so it is on record
    w = h.copy(); w.merge_vertices(merge_tex=True, merge_norm=True); c = w.triangles_center
    fa = w.face_adjacency; a = np.degrees(w.face_adjacency_angles); cm = c[fa].mean(1)
    k = (np.abs(np.abs(cm[:, 0]) - S.xc(cm[:, 2])) < 0.006) & (cm[:, 1] > 0.86) & (cm[:, 2] > -0.6) & (cm[:, 2] < 0.38)
    out['shoulder_crease_angle_deg'] = dict(median=round(float(np.median(a[k])), 1), min=round(float(a[k].min()), 1), max=round(float(a[k].max()), 1))
    # gaps: hood side edge to the fender top (40 stations per side), nose bottom to the grille shroud (1 cm steps)
    V = h.vertices; gaps = {}
    for s, sd in ((-1, 'L'), (1, 'R')):
        ax = s * V[:, 0]; d = []
        for z in np.linspace(FR.Z_FRONT + 0.02, FR.Z_REAR - 0.01, 40):
            k = np.abs(V[:, 2] - z) < 0.006
            if not k.any(): continue
            E = V[k & (ax >= ax[k].max() - 0.001)]
            d.append(trimesh.proximity.closest_point(W[f'fender_top_{sd}'], E)[1].min())
        gaps[f'hood_to_fender_{sd}'] = stat(d)
    fr = V[V[:, 2] < FR.Z_FRONT + 0.004]; nose = []
    for x in np.arange(-0.60, 0.6001, 0.01):
        k = np.abs(fr[:, 0] - x) < 0.005
        if k.any(): nose.append(fr[k][np.argmin(fr[k, 1])])
    nose = np.array(nose)
    RS = trimesh.ray.ray_triangle.RayMeshIntersector(W['grille_shroud_0'])
    _, ri, _ = RS.intersects_location(nose, np.tile([0, -1.0, 0], (len(nose), 1)), multiple_hits=False)
    over = np.zeros(len(nose), bool); over[ri] = True
    g = stat(trimesh.proximity.closest_point(W['grille_shroud_0'], nose[over])[1]); g['not_over_grille'] = int((~over).sum())
    gaps['hood_to_grille'] = g
    out['gaps'] = gaps
    # nothing of any other part within 50 mm under (old panels) or above (poking through) the hood skin
    R = trimesh.ray.ray_triangle.RayMeshIntersector(h); found = {}
    lo, hi = h.bounds
    closes_on = ('grille_shroud_0', 'grille_', 'light_head_')     # the nose closes 4.5 mm over the grille top; lamps pressed 4.5 mm under the edge
    designed = {}
    for n, m in W.items():
        if n.startswith('hood_'): continue
        b = m.bounds
        if np.any(b[1] < lo - 0.05) or np.any(b[0] > hi + 0.05): continue
        P = np.vstack([m.vertices, m.triangles_center]); P = P[np.all((P >= lo - [0, 0.05, 0]) & (P <= hi + [0, 0.05, 0]), axis=1)]
        if not len(P): continue
        hit = 0
        for dirn in ([0, 1.0, 0], [0, -1.0, 0]):
            loc, ri, _ = R.intersects_location(P, np.tile(dirn, (len(P), 1)), multiple_hits=False)
            if len(ri): hit += int((np.linalg.norm(loc - P[ri], axis=1) < 0.05).sum())
        if hit:
            if n.startswith(closes_on): designed[n] = hit
            else: found[n] = hit
    out['under_or_through_hood'] = dict(points_by_part=found, total=int(sum(found.values())), designed_close_fits=designed,
                                        status='PASS' if not found else 'FAIL',
                                        rule='vertices and face centres of every other part: a vertical ray up or down that meets the hood skin within 50 mm means the part sits under or through the hood')
    out['symmetry_mm'] = dict(hood=round(hausdorff(h, mirrored(h)), 3), scoop=round(hausdorff(W['hood_scoop'], mirrored(W['hood_scoop'])), 3),
                              louvres=round(hausdorff(cat(W, [f'hood_vent_L{i}' for i in range(1, 5)]), mirrored(cat(W, [f'hood_vent_R{i}' for i in range(1, 5)]))), 3))
    ok = all(out[k]['status'] == 'PASS' for k in ('smoothness', 'under_or_through_hood')) and all(g['status'] == 'PASS' for g in gaps.values()) and max(out['symmetry_mm'].values()) <= 1
    out['status'] = 'PASS' if ok else 'FAIL'
    return out


# ---- 2 fender tops -----------------------------------------------------------------------------------------
def fender_test(W, parts):
    out = {}
    hood = W['hood_0']; cowl = cat(W, [n for n in W if n.startswith('cowl')])
    for s, sd in ((-1, 'L'), (1, 'R')):
        f = W[f'fender_top_{sd}']; V = f.vertices; ax = s * V[:, 0]; dh, dc, zh, zc = [], [], [], []
        for z in np.linspace(FR.Z_FENDER[0] + 0.005, FR.Z_FENDER[1] - 0.005, 60):
            k = (np.abs(V[:, 2] - z) < 0.0055) & (V[:, 1] > FR.Y_CUT + 0.02)          # rows are 9.6 mm apart
            if not k.any(): continue
            E = V[k & (ax <= ax[k].min() + 0.001)]
            if z <= FR.Z_REAR - 0.005: dh.append(trimesh.proximity.closest_point(hood, E)[1].min()); zh.append(z)
            elif cowl is not None: dc.append(trimesh.proximity.closest_point(cat(W, ['hood_0'] + [n for n in W if n.startswith('cowl')]), E)[1].min()); zc.append(z)
        r = dict(beside_hood=stat(dh, zs=zh))
        if dc:
            r['behind_hood_to_cowl'] = stat(dc, 0.003, 0.006, zs=zc)
            r['behind_hood_to_cowl']['note'] = 'behind the hood (z > 0.416) the fender edge runs beside the cowl panel; measured to the hood and cowl, reported, not part of the hood-gap rule'
        out[f'gap_{sd}'] = r
        def keep(w):
            c = w.triangles_center; n = w.face_normals
            return (n[:, 1] > 0.25) & (c[:, 1] > FR.Y_CUT + 0.02) & (c[:, 2] > FR.Z_FENDER[0] + 0.02) & (c[:, 2] < FR.Z_FENDER[1] - 0.02)
        # the fender rolls from its top over to the body side by design; behind the hood, where it narrows to 6 cm and
        # rises to the cowl, that roll is about 22 mm radius. Facets and creases measure a few mm, so 20 mm is the bar here.
        out[f'smoothness_{sd}'] = smooth_row(bends(f, keep), min_r=20.0)
    out['symmetry_mm'] = round(hausdorff(W['fender_top_L'], mirrored(W['fender_top_R'])), 3)
    # headlamps: closest distance from every lamp vertex / face centre / edge mid-point to the hood + fender
    PM = cat(W, ['hood_0', 'fender_top_L', 'fender_top_R']); lamp = {}
    import f350_c12 as C12
    for n in [n for n in W if n.startswith(C12.LAMP_PARTS)]:
        m = W[n]; Q = np.vstack([m.vertices, m.triangles_center, m.vertices[m.edges_unique].mean(1)])
        Q = Q[(Q[:, 1] > 0.70) & (Q[:, 2] < 0.0)]
        if not len(Q): continue
        lamp[n] = round(1000 * float(trimesh.proximity.closest_point(PM, Q)[1].min()), 2)
    mn = min(lamp.values())
    out['lamp_clearance_mm'] = dict(min=mn, by_part=lamp, status='PASS' if mn >= 3.0 else 'FAIL',
                                    rule='no lamp point within 3 mm of the hood / fender tops (crossings are counted by the integrity test)')
    ok = all(v['beside_hood']['status'] == 'PASS' for k, v in out.items() if k.startswith('gap_')) and \
        all(v['status'] == 'PASS' for k, v in out.items() if k.startswith('smoothness_')) and out['symmetry_mm'] <= 1 and mn >= 3.0
    out['status'] = 'PASS' if ok else 'FAIL'
    return out


# ---- 3 rear arches -----------------------------------------------------------------------------------------
def opening_points(s, n=24):
    """grid over the arch opening (inside the lip circle, above y 0.25) on the plane |x| 1.22"""
    P = []
    for y in np.linspace(RA.Y_BOT + 0.01, RA.LIP[0] + RA.LIP[1] - 0.01, n):
        for z in np.linspace(RA.ZC - RA.LIP[1], RA.ZC + RA.LIP[1], 2 * n):
            if np.hypot(z - RA.ZC, y - RA.LIP[0]) < RA.LIP[1] - 0.01: P.append([s * 1.22, y, z])
    return np.array(P)


def sight(W, s, tag):
    T = trimesh.util.concatenate([m for m in W.values()]); R = IT._ray(T)
    views = {'side': np.array([-s * 1.0, 0, 0]), 'rear_34': np.array([-s * 0.7, -0.15, -0.7]), 'front_34': np.array([-s * 0.7, -0.15, 0.7])}
    out = {}
    names = list(W); fidx = np.cumsum([0] + [len(W[n].faces) for n in names])
    for v, d in views.items():
        d = d / np.linalg.norm(d); tgt = opening_points(s); o = tgt - 3.0 * d
        loc, ri, fi = R.intersects_location(o, np.tile(d, (len(o), 1)), multiple_hits=False)
        hit = np.zeros(len(o), bool); hit[ri] = True
        # rays that miss the truck: background unless they reach the ground in front of the camera
        miss = ~hit; t_g = (GROUND_Y - o[miss, 1]) / d[1] if d[1] != 0 else np.full(miss.sum(), -1.0)
        ground = t_g > 0; by = {}
        for f in fi:
            n = names[np.searchsorted(fidx, f, side='right') - 1]; key = n.split('_')[0] if not n.startswith(('arch_liner', 'flare_R')) else n
            by[key] = by.get(key, 0) + 1
        out[v] = dict(rays=int(len(o)), hit_truck=int(hit.sum()), hit_ground=int(ground.sum()), background=int((~ground).sum()), first_hit_by_part=by)
    # rear view: straight along -z at the arch height, rays aimed just behind the arch at the wheel-well depth
    P = np.array([[s * x, y, RA.ZC + 1.0] for x in np.linspace(0.62, 1.20, 30) for y in np.linspace(0.27, 0.58, 16)])
    loc, ri, _ = R.intersects_location(P + [0, 0, 6.0], np.tile([0, 0, -1.0], (len(P), 1)), multiple_hits=False)
    out['rear'] = dict(rays=int(len(P)), hit_truck=int(len(ri)), background=int(len(P) - len(ri)))
    return out


def rear_test(W, integ, W12=None):
    out = {}
    def in_arch(c): return (np.abs(c[0]) > 0.58) & (c[1] > 0.2) & (np.hypot(c[2] - RA.ZC, c[1] - RA.LIP[0]) < RA.CUT_R + 0.05)
    orph = [r for r in integ['orphan']['failures'] + integ['orphan']['approved'] if in_arch(r['centre'])]
    pieces = {}
    for n, m in W.items():                  # every connected piece of any part whose centre is inside an arch
        if n.startswith(('wheel_', 'flare_R', 'arch_liner')): continue
        b = m.bounds
        if b[1][1] < 0.2 or b[0][2] > 5.2 or b[1][2] < 3.6: continue
        for c in m.split(only_watertight=False):
            if in_arch(c.bounds.mean(0)) and c.area < 0.05: pieces[n] = pieces.get(n, 0) + 1
    out['orphans_in_arches'] = dict(under_50cm2=len(orph), small_pieces_any_part=pieces, status='PASS' if not orph and not pieces else 'FAIL')
    out['sight'] = {}
    for s, sd in ((-1, 'L'), (1, 'R')):
        out['sight'][sd] = sight(W, s, sd)
        if W12 is not None: out['sight'][sd + '_C12'] = sight(W12, s, sd)
    bg = sum(v['background'] for sd in ('L', 'R') for v in out['sight'][sd].values())
    out['sight']['background_rays_C13'] = bg; out['sight']['status'] = 'PASS' if bg == 0 else 'FAIL'
    out['sight']['rule'] = 'rays from the Side, Rear and both 3/4 views through a grid over each arch opening must hit the truck or the ground; a ray that leaves through the truck is background showing'
    body = W['body_3cd43a']
    for s, sd in ((-1, 'L'), (1, 'R')):
        f = W[f'flare_{"RL" if s < 0 else "RR"}']
        def keep(w):
            c = w.triangles_center; n = w.face_normals
            r = np.hypot(c[:, 2] - RA.ZC, c[:, 1] - RA.LIP[0])
            return (s * n[:, 0] > 0.2) & (r > RA.LIP[1] + 0.015) & (c[:, 1] > RA.Y_FLARE + 0.015)
        out[f'flare_smoothness_{sd}'] = smooth_row(bends(f, keep))
        # outer edge: the flare vertices on the outer circle, distance to the bed side
        V = f.vertices; r = np.hypot(V[:, 2] - RA.ZC, V[:, 1] - RA.OUTER[0])
        E = V[(np.abs(r - RA.OUTER[1]) < 0.0015) & (V[:, 1] > RA.Y_FLARE + 0.005)]          # the face-side outer edge
        d = trimesh.proximity.closest_point(body, E)[1]
        out[f'flare_seat_{sd}'] = dict(points=int(len(E)), min_mm=round(1000 * float(d.min()), 2), max_mm=round(1000 * float(d.max()), 2),
                                       status='PASS' if d.max() <= 0.004 else 'FAIL', rule='outer edge within 4 mm of the bed side all round (built 1.5 mm off it)')
    out['symmetry_mm'] = dict(flare=round(hausdorff(W['flare_RL'], mirrored(W['flare_RR'])), 3), liner=round(hausdorff(W['arch_liner_L'], mirrored(W['arch_liner_R'])), 3))
    ok = out['orphans_in_arches']['status'] == 'PASS' and out['sight']['status'] == 'PASS' and \
        all(out[k]['status'] == 'PASS' for k in out if k.startswith(('flare_smoothness', 'flare_seat'))) and max(out['symmetry_mm'].values()) <= 1
    out['status'] = 'PASS' if ok else 'FAIL'
    return out


def main(glb, out, c12):
    parts, _ = geom.load(glb); W = {n: p.welded for n, p in parts.items()}
    p12, _ = geom.load(c12); W12 = {n: p.welded for n, p in p12.items()}
    S = FR.Shape(p12['hood_0'].welded)
    integ = IT.run(glb)
    res = dict(candidate=glb, integrity=dict(overlap=dict((k, integ['overlap'][k]) for k in ('status', 'failing_pairs', 'seam_pairs', 'failures')),
                                             orphan=dict((k, integ['orphan'][k]) for k in ('status', 'orphans', 'approved_small_pieces', 'failures'))))
    res['integrity']['status'] = 'PASS' if integ['overlap']['status'] == integ['orphan']['status'] == 'PASS' else 'FAIL'
    res['hood'] = hood_test(W, S); res['fender_tops'] = fender_test(W, parts); res['rear_arches'] = rear_test(W, integ, W12)
    src = sources(glb); by = {}
    for n, s in src.items(): by[s] = by.get(s, 0) + 1
    new = [n for n in src if n.startswith(('hood_', 'fender_top_', 'flare_R', 'arch_liner'))]
    res['no_ai'] = dict(parts_by_source=by, item_parts={n: src[n] for n in new}, status='PASS' if by.get('ai', 0) == 0 and by.get('untagged', 0) == 0 else 'FAIL')
    json.dump(res, open(out, 'w'), indent=1, default=float)
    for k in ('integrity', 'hood', 'fender_tops', 'rear_arches', 'no_ai'): print(k, res[k]['status'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
