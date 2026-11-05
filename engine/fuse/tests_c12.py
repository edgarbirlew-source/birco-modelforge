"""C12 pass/fail tests (owner spec 2026-11-05 11:53Z). Every result carries its measured number.

  1 headlamps   height of every lamp vertex relative to the hood/fender seam line above it (must be 3-6 mm under it,
                nothing above); body fender edge over the lamp not above the line; lamp L vs R mirrored (1 mm)
  2 A-pillars   visible glass-to-pillar gap 5-7 mm along the whole pillar; rays from the Top, Front and 3/4 views
                through every gap point must hit the model (no background); pillar width measured; L vs R (1 mm);
                pillar ends touch the roof header and the cowl/fender side
  3 mirrors     mount within 2 mm of the door surface everywhere on its back face; nothing forward of the A-pillar;
                one connected piece; L vs R (1 mm)
  4 hood        skin smoothness (largest neighbour angle on the top skin) + zebra render; hood edge to fender and hood
                nose to grille shroud 3-6 mm, no penetration; hood and louvres symmetric (1 mm)
  5 no AI       every part's source tag (mesh extras.source); 0 parts tagged ai

usage: python -m engine.fuse.tests_c12 C12.glb OUT.json [C11.glb]
"""
import sys, json
import numpy as np, trimesh
sys.path.insert(0, '.'); sys.path.insert(0, 'engine/hardsurface')
from engine.apprentice import geom
from engine.fuse.tests_c11 import sources, hausdorff, mirrored, gap_row
import f350_c11 as C11, f350_c12 as C12, f350_c12_hood as H


def cat(W, names):
    ms = [W[n] for n in names if n in W]; return trimesh.util.concatenate(ms) if ms else None


def lamp_test(W):
    out = {}
    for s, sd in ((-1, 'L'), (1, 'R')):
        fit, _ = C12.fender_fit(W[f'fender_top_{sd}_0'], s)
        pan = [W['hood_0'], W[f'fender_top_{sd}_0']]
        names = [n for n in W if n.startswith(C12.LAMP_PARTS) and (f'_{sd}_' in n or n.endswith(f'_{sd}'))]
        V = np.vstack([W[n].vertices for n in names]); k = C12.in_lamp_box(V, s); V = V[k]
        rel = V[:, 1] - C12.seam_height(pan, V, fit)
        top = np.sort(rel)[-20:]
        B = W['body_3cd43a'].vertices; kb = C12.in_lamp_box(B, s); rb = B[kb, 1] - C12.seam_height(pan, B[kb], fit)
        out[sd] = dict(lamp_vertices=int(len(V)), highest_vs_seam_mm=round(1000 * float(rel.max()), 1),
                       lamp_top_clearance_mm=dict(min=round(-1000 * float(top.max()), 1), max=round(-1000 * float(top.min()), 1)),
                       vertices_above_seam=int((rel > 0).sum()), body_vertices_above_fender_line=int((rb > 0.0005).sum()),
                       status='PASS' if rel.max() <= -0.003 and rel.max() >= -0.006 and (rel > 0).sum() == 0 and (rb > 0.0005).sum() == 0 else 'FAIL')
    L = cat(W, [n for n in W if n.startswith(C12.LAMP_PARTS) and ('_L_' in n or n.endswith('_L'))])
    R = cat(W, [n for n in W if n.startswith(C12.LAMP_PARTS) and ('_R_' in n or n.endswith('_R'))])
    d = hausdorff(L, mirrored(R)); out['symmetry_mm'] = round(d, 3)
    out['status'] = 'PASS' if out['L']['status'] == out['R']['status'] == 'PASS' and d <= 1 else 'FAIL'
    out['rule'] = 'seam line = lowest hood/fender surface above the vertex (where the fender edge is body: the fitted fender top surface)'
    return out


def pillar_test(W):
    f, n0 = C11.ws_surface(); vs = np.linspace(0.02, 0.98, 60); out = {}
    scene = trimesh.util.concatenate([W[n] for n in W])
    names = list(W); idx = np.concatenate([np.full(len(W[n].faces), i) for i, n in enumerate(names)])
    RI = trimesh.ray.ray_triangle.RayMeshIntersector(scene)
    cams = {'top': np.array([0.01, 3.6, 0.6]), 'front': np.array([0.0, 1.75, -2.2]), '3/4 L': np.array([-2.0, 1.9, -1.0]), '3/4 R': np.array([2.0, 1.9, -1.0])}
    for sd, u in (('L', 0.0), ('R', 1.0)):
        P = np.array([f(u, v) for v in vs]); N = np.array([C11.K.normal(f, u, v) for v in vs])
        g = gap_row('pillar', P, N, W[f'a_pillar_{sd}'], W['windshield_glass'])
        sgn = 1 if u == 0 else -1
        mids = np.array([f(u, v) - sgn * 0.5 * C11.GAP * (f(u + sgn * 0.01, v) - f(u, v)) / np.linalg.norm(f(u + sgn * 0.01, v) - f(u, v)) for v in vs])
        rays = {}
        for cn, c in cams.items():
            d = mids - c; d /= np.linalg.norm(d, axis=1, keepdims=True)
            loc, ri, tri = RI.intersects_location(np.tile(c, (len(mids), 1)), d, multiple_hits=False)
            hit = {}
            for i, t in zip(ri, tri): hit[i] = names[idx[t]]
            esc = len(mids) - len(hit)
            parts_hit = {}
            for v in hit.values(): parts_hit[v] = parts_hit.get(v, 0) + 1
            rays[cn] = dict(rays=len(mids), background=esc, first_hit=parts_hit)
        pw = W[f'a_pillar_{sd}']
        sec_w = []
        for v in (0.2, 0.5, 0.8):
            p = f(u, v); n = C11.K.normal(f, u, v); n = n if (C11.INSIDE - p) @ n < 0 else -n
            Q = pw.vertices; near = np.abs((Q - p) @ ((f(u, v + 0.01) - p) / np.linalg.norm(f(u, v + 0.01) - p))) < 0.01
            q = Q[near]; a = np.cross(n, [0, 1, 0]); a /= np.linalg.norm(a)
            sec_w.append(1000 * float(np.ptp(q @ a)))
        top = trimesh.proximity.closest_point(W['roof_header'], pw.vertices)[1].min()
        bot = trimesh.proximity.closest_point(cat(W, ['cowl_panel', 'body_3cd43a', f'fender_top_{sd}_0']), pw.vertices)[1].min()
        out[sd] = dict(gap=g, rays=rays, visible_width_mm=[round(x, 0) for x in sec_w],
                       touches_roof_header_mm=round(1000 * float(top), 2), touches_cowl_or_fender_mm=round(1000 * float(bot), 2))
        out[sd]['status'] = 'PASS' if g['status'] == 'PASS' and all(r['background'] == 0 for r in rays.values()) and top <= 0.002 and bot <= 0.002 else 'FAIL'
    out['symmetry_mm'] = dict(pillar=round(hausdorff(W['a_pillar_L'], mirrored(W['a_pillar_R'])), 3),
                              molding=round(hausdorff(W['pillar_molding_L'], mirrored(W['pillar_molding_R'])), 3))
    out['status'] = 'PASS' if out['L']['status'] == out['R']['status'] == 'PASS' and max(out['symmetry_mm'].values()) <= 1 else 'FAIL'
    out['width_note'] = 'visible width across the pillar face (front view), mm, at 20/50/80 % of its height; no published 2013 pillar width is in hand, so it is reported, not judged'
    return out


def mirror_test(W, parts):
    f, n0 = C11.ws_surface(); _, E, R = C11.pillar_left(f, n0); out = {}
    mount, poly, back_L = C12.mount_left(parts, R)            # its back ring, seated on the C12 door skin (rays)
    for s, sd in ((-1, 'L'), (1, 'R')):
        m = W[f'mirror_{sd}']; skin = cat(W, [n.replace('_L', '_' + sd) for n in C12.DOOR_SURFACE_L])
        back = back_L * [s * -1, 1, 1]
        on = trimesh.proximity.closest_point(m, back)[1]        # the back ring is on the exported mirror
        d = trimesh.proximity.closest_point(skin, back)[1]
        V = m.vertices
        fwd = V[(V[:, 1] < R[:, 1].max()) & (V[:, 1] > R[:, 1].min()) & (np.abs(V[:, 0]) < 1.0)]
        ahead = int((fwd[:, 2] < np.interp(fwd[:, 1], R[:, 1], R[:, 2])).sum())
        comps = len(m.split(only_watertight=False))
        out[sd] = dict(pieces=comps, mount_back_points=int(len(back)), back_ring_on_part_max_mm=round(1000 * float(on.max()), 2),
                       mount_to_door_max_mm=round(1000 * float(d.max()), 2), mount_to_door_median_mm=round(1000 * float(np.median(d)), 2),
                       vertices_forward_of_pillar=ahead, mount_area_cm2=round(poly.area * 1e4, 1),
                       status='PASS' if comps == 1 and d.max() <= 0.002 and ahead == 0 else 'FAIL')
    out['symmetry_mm'] = round(hausdorff(W['mirror_L'], mirrored(W['mirror_R'])), 3)
    out['status'] = 'PASS' if out['L']['status'] == out['R']['status'] == 'PASS' and out['symmetry_mm'] <= 1 else 'FAIL'
    return out


def hood_test(W, before=None):
    h = W['hood_0']; out = {}
    def skin_angles(m):
        w = m.copy(); w.merge_vertices(merge_tex=True, merge_norm=True)
        c = w.triangles_center; n = w.face_normals
        top = (n[:, 1] > 0.3) & (c[:, 2] > H.Z_FRONT + 0.03) & (c[:, 1] > 0.86)
        fa = w.face_adjacency; a = np.degrees(w.face_adjacency_angles)
        k = top[fa[:, 0]] & top[fa[:, 1]] & (a < 60)
        dist = np.linalg.norm(c[fa[:, 0]] - c[fa[:, 1]], axis=1)
        rad = dist[k] / np.maximum(np.radians(a[k]), 1e-9)                # local bend radius between neighbour faces
        return dict(max_neighbour_angle_deg=round(float(a[k].max()), 2), p99_deg=round(float(np.percentile(a[k], 99)), 2),
                    min_bend_radius_mm=round(1000 * float(rad.min()), 1), edges=int(k.sum()))
    out['smoothness'] = dict(C12=skin_angles(h))
    if before is not None: out['smoothness']['C11'] = skin_angles(before)
    out['smoothness']['status'] = 'PASS' if out['smoothness']['C12']['min_bend_radius_mm'] >= 25.0 else 'FAIL'
    out['smoothness']['rule'] = 'no crease or fold on the top skin: the tightest bend between neighbouring faces at least 25 mm radius (a crease is a few mm); zebra render for the eye'
    # seams: the hood edge curve points against the fender, the nose bottom against the shroud
    V = h.vertices
    gaps = {}
    body = W[[n for n in W if n.startswith('body_')][0]]
    Z_TURN = 0.326                                     # the fender top's widest point (build log z_fender_turn)
    for s, sd in ((-1, 'L'), (1, 'R')):
        ax = s * V[:, 0]; zs = np.linspace(-0.55, H.Z_REAR - 0.01, 40); NB = trimesh.util.concatenate([W[f'fender_top_{sd}_0'], body])
        dmin, pts, zl = [], 0, []
        for z in zs:                                   # the edge corner (top and underside) at this station
            k = np.abs(V[:, 2] - z) < 0.006
            if not k.any(): continue
            E = V[k & (ax >= ax[k].max() - 0.001)]; pts += len(E)
            c, d, fi = trimesh.proximity.closest_point(NB, E)
            sgn = np.sign(((E - c) * NB.face_normals[fi]).sum(1)); dmin.append((d * np.where(sgn == 0, 1, sgn)).min()); zl.append(z)
        sd_ = np.array(dmin); zz = np.array(zl)
        rc = sd_[zz > Z_TURN]; sd_ = sd_[zz <= Z_TURN]
        gaps[f'hood_rear_corner_{sd}'] = dict(stations=int(len(rc)), z_from=Z_TURN, min_mm=round(1000 * float(rc.min()), 1), max_mm=round(1000 * float(rc.max()), 1),
                                              status='PASS' if 0.003 <= rc.min() and rc.max() <= 0.006 else 'FAIL',
                                              note='behind z %.3f the C11 fender top turns in and drops toward the cowl; the hood corner is kept square and level, so the fender falls away under it' % Z_TURN)
        gaps[f'hood_to_fender_{sd}'] = dict(stations=int(len(sd_)), points=pts, min_mm=round(1000 * float(sd_.min()), 1), median_mm=round(1000 * float(np.median(sd_)), 1),
                                           max_mm=round(1000 * float(sd_.max()), 1), spread_mm=round(1000 * float(sd_.max() - sd_.min()), 1),
                                           status='PASS' if 0.003 <= sd_.min() and sd_.max() <= 0.006 else 'FAIL')
    nose = []                                          # the nose bottom: lowest front vertex per 1 cm across the shroud
    fr = V[V[:, 2] < H.Z_FRONT + 0.004]
    for x in np.arange(-0.60, 0.6001, 0.01):
        k = np.abs(fr[:, 0] - x) < 0.005
        if k.any(): nose.append(fr[k][np.argmin(fr[k, 1])])
    nose = np.array(nose)
    RS = trimesh.ray.ray_triangle.RayMeshIntersector(W['grille_shroud_0'])   # keep the points with the grille right under them
    _, ri, _ = RS.intersects_location(nose, np.tile([0, -1.0, 0], (len(nose), 1)), multiple_hits=False)
    over = np.zeros(len(nose), bool); over[ri] = True; outside = nose[~over, 0]; nose = nose[over]
    c, d, fi = trimesh.proximity.closest_point(W['grille_shroud_0'], nose)
    gaps['hood_to_grille'] = dict(points=int(len(nose)), min_mm=round(1000 * float(d.min()), 1), median_mm=round(1000 * float(np.median(d)), 1),
                                  max_mm=round(1000 * float(d.max()), 1), x_range_m=[round(float(nose[:, 0].min()), 2), round(float(nose[:, 0].max()), 2)],
                                  left_out_not_over_grille=int(len(outside)), status='PASS' if 0.003 <= d.min() and d.max() <= 0.006 else 'FAIL')
    out['gaps'] = gaps
    out['symmetry_mm'] = dict(hood=round(hausdorff(h, mirrored(h)), 3), scoop=round(hausdorff(W['hood_scoop'], mirrored(W['hood_scoop'])), 3),
                              louvres=round(hausdorff(cat(W, [f'hood_vent_L{i}' for i in range(1, 5)]), mirrored(cat(W, [f'hood_vent_R{i}' for i in range(1, 5)]))), 3))
    ok = out['smoothness']['status'] == 'PASS' and all(g['status'] == 'PASS' for g in gaps.values()) and max(out['symmetry_mm'].values()) <= 1
    out['status'] = 'PASS' if ok else 'FAIL'
    out['rule'] = 'gap = closest distance from the hood side edge (40 stations per side, z -0.55 to the rear corner) to the panel beside it (fender top, and the body at the rear corner where the fender ends), and from the nose bottom (1 cm steps, x -0.60..0.60) to the grille shroud; 3-6 mm everywhere'
    return out


def main(glb, out, before=None):
    parts, _ = geom.load(glb); W = {n: p.welded for n, p in parts.items()}
    pb = None
    if before: b, _ = geom.load(before); pb = b['hood_0'].welded
    res = dict(candidate=glb, headlamps=lamp_test(W), a_pillars=pillar_test(W), mirrors=mirror_test(W, parts), hood=hood_test(W, pb))
    src = sources(glb); by = {}
    for n, s in src.items(): by[s] = by.get(s, 0) + 1
    item_parts = [n for n in src if n.startswith(C12.LAMP_PARTS + ('a_pillar', 'pillar_molding', 'mirror_', 'door_skin_patch', 'hood_'))]
    res['no_ai'] = dict(parts_by_source=by, item_parts={n: src[n] for n in item_parts},
                        status='PASS' if by.get('ai', 0) == 0 and by.get('untagged', 0) == 0 else 'FAIL')
    json.dump(res, open(out, 'w'), indent=1, default=float)
    for k in ('headlamps', 'a_pillars', 'mirrors', 'hood', 'no_ai'): print(k, res[k]['status'])
    print(json.dumps(res, default=float)[:6000])


if __name__ == '__main__':
    main(*sys.argv[1:4])
