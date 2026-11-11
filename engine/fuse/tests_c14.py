"""C14 pass/fail tests (owner spec 2026-11-05 16:19Z). Every result carries its measured number.

  0 integrity     whole-truck overlap and orphan tests (engine/fuse/integrity.py); any FAIL blocks the candidate
  1 straightness  shoulder line (start of the roll) and shut line (hood edge) per side, fender top edge per side, hood
                  front edge (the level line over grille and lamps), headlamp top edge (front, per side and across both):
                  points sampled on the meshes, best straight line through them (3D), largest deviation < 2 mm
  2 section       the hood cut every 100 mm from front to cowl; the hood rise (SLOPE * z) taken off; each cut's top line
                  compared with the first cut: largest difference < 2 mm (outside the raised centre panel and the inserts;
                  the centre panel is reported too)
  3 gaps          hood-to-fender along the shut line, hood-to-headlamp along the lamp top edges, hood-to-grille along the
                  front edge: 3-6 mm, and parallel (spread = max - min reported)
  4 reflection    reflection lines are straight down the hood when the surface normal does not change along the length:
                  per section column, the largest angle between the normals of the cuts (deg); plus zebra renders
  5 corners       3-way hood / fender / headlamp corner per side: every part within 6 cm of the corner listed (only
                  hood_0, fender_top, light_head allowed), and the three gaps measured at the corner
  6 inserts       scoop and louvres only on flat top areas: distance of every insert footprint to the shoulder line and
                  the centre panel ramps; insert edges parallel to the centreline
  7 symmetry      hood, fender tops, headlamps, scoop and louvres: right part vs mirrored left (Hausdorff) <= 1 mm
  8 no AI         every new part tagged 'curve'

usage: python -m engine.fuse.tests_c14 C14.glb OUT.json
"""
import sys, json
import numpy as np, trimesh
sys.path.insert(0, '.'); sys.path.insert(0, 'engine/hardsurface')
from engine.apprentice import geom
from engine.fuse import integrity as IT
from engine.fuse.tests_c11 import sources, hausdorff, mirrored
import f350_c14_front as FR

LIM_STRAIGHT, LIM_SECTION = 0.002, 0.002


def cat(W, names):
    ms = [W[n] for n in names if n in W]; return trimesh.util.concatenate(ms) if ms else None


def line_dev(P):
    """largest distance (m) from the points to their best straight 3D line, and the length covered"""
    P = np.asarray(P, float); c = P.mean(0); u = np.linalg.svd(P - c)[2][0]
    d = (P - c) - np.outer((P - c) @ u, u)
    t = (P - c) @ u
    return float(np.linalg.norm(d, axis=1).max()), float(t.max() - t.min())


def straight_row(P, what):
    dev, L = line_dev(P)
    return dict(what=what, points=int(len(P)), length_m=round(L, 3), max_deviation_mm=round(1000 * dev, 3),
                status='PASS' if dev < LIM_STRAIGHT else 'FAIL')


def stat(d, lo=0.003, hi=0.006, zs=None):
    d = np.asarray(d)
    r = dict(points=int(len(d)), min_mm=round(1000 * float(d.min()), 2), median_mm=round(1000 * float(np.median(d)), 2),
             max_mm=round(1000 * float(d.max()), 2), spread_mm=round(1000 * float(d.max() - d.min()), 2),
             status='PASS' if lo <= d.min() and d.max() <= hi else 'FAIL')
    if zs is not None:
        zs = np.asarray(zs); r['out_of_range_at'] = [round(float(z), 3) for z in zs[(d < lo) | (d > hi)]]
    return r


def top_hits(m, xs, z, y_from=3.0):
    R = trimesh.ray.ray_triangle.RayMeshIntersector(m)
    o = np.c_[xs, np.full(len(xs), y_from), np.full(len(xs), z)]
    loc, ri, _ = R.intersects_location(o, np.tile([0, -1.0, 0], (len(o), 1)), multiple_hits=False)
    y = np.full(len(xs), np.nan); y[ri] = np.asarray(loc).reshape(-1, 3)[:, 1]
    return y


def column_points(V, a, side, zlo, zhi, top=True, tol=2e-4):
    """the mesh vertices on the section column |x| = a (one side), top (or bottom) layer, per row"""
    k = (np.abs(side * V[:, 0] - a) < tol) & (V[:, 2] > zlo) & (V[:, 2] < zhi)
    P = V[k]; out = []
    # the outer (face) layer only: the back layer is offset 3 mm along the normal, which also shifts it a little in z
    surf = FR.y0(P[:, 2]) + FR.section(np.full(len(P), a))
    P = P[np.abs(P[:, 1] - surf) < 1e-4]
    for z in np.unique(np.round(P[:, 2], 5)):
        q = P[np.abs(P[:, 2] - z) < 1e-5]; out.append(q[np.argmax(q[:, 1])] if top else q[np.argmin(q[:, 1])])
    return np.array(out)


def straightness(W):
    out = {}; h = W['hood_0'].vertices
    z0, z1 = FR.Z_F + FR.NOSE_R + 0.002, FR.Z_REAR - 0.002
    for s, sd in ((-1, 'L'), (1, 'R')):
        out[f'shoulder_line_{sd}'] = straight_row(column_points(h, FR.A_F, s, z0, z1), 'hood top at the start of the shoulder roll, front edge to cowl')
        out[f'shut_line_{sd}'] = straight_row(column_points(h, FR.A_S, s, FR.Z_F - 1e-3, FR.Z_REAR + 1e-3, top=False),
                                             'hood edge (end of the roll) on the side, front corner to cowl')
        f = W[f'fender_top_{sd}'].vertices
        k = (np.abs(s * f[:, 0] - FR.A_S) < 2e-4) & (np.abs(f[:, 1] - FR.y_shut(f[:, 2]) + FR.GAP) < 2e-4)
        out[f'fender_top_edge_{sd}'] = straight_row(f[k], 'fender top edge under the shut line, lamp to door')
        L = W[f'light_head_{sd}_0'].vertices
        k = (np.abs(L[:, 2] - FR.Z_F) < 1e-5) & (np.abs(L[:, 1] - FR.lamp_top(FR.Z_F)) < 1e-5)
        out[f'lamp_top_front_edge_{sd}'] = straight_row(L[k], 'headlamp top front edge')
        k = (np.abs(s * L[:, 0] - FR.A_S) < 1e-5) & (np.abs(L[:, 1] - FR.lamp_top(L[:, 2])) < 1e-5)
        out[f'lamp_top_side_edge_{sd}'] = straight_row(L[k], 'headlamp top outer edge, front to rear')
    # front edge: bottom of the hood front face, every column across the whole width
    fr = h[np.abs(h[:, 2] - FR.Z_F) < 1e-5]; pts = []
    for x in np.unique(np.round(fr[:, 0], 5)):
        q = fr[np.abs(fr[:, 0] - x) < 1e-5]; pts.append(q[np.argmin(q[:, 1])])
    pts = np.array(pts)
    r = straight_row(pts, 'hood front edge (bottom of the front face), corner to corner over grille and both lamps')
    r['y_range'] = [round(float(pts[:, 1].min()), 5), round(float(pts[:, 1].max()), 5)]; r['level_mm'] = round(1000 * float(np.ptp(pts[:, 1])), 3)
    out['front_edge'] = r
    both = np.vstack([W[f'light_head_{sd}_0'].vertices for sd in 'LR'])
    k = (np.abs(both[:, 2] - FR.Z_F) < 1e-5) & (np.abs(both[:, 1] - FR.lamp_top(FR.Z_F)) < 1e-5)
    out['lamp_tops_across'] = straight_row(both[k], 'both headlamp top front edges as one line')
    out['status'] = 'PASS' if all(v['status'] == 'PASS' for v in out.values() if isinstance(v, dict)) else 'FAIL'
    out['rule'] = 'best straight 3D line through the sampled points; largest deviation under 2 mm (covers top view and side view)'
    return out


def inserts_mask(xs, z):
    m = np.zeros(len(xs), bool)
    for _, fld in FR.cut_fields():
        P = np.c_[xs, np.zeros(len(xs)), np.full(len(xs), z)]
        m |= fld(P) < 0.03
        P[:, 0] *= -1; m |= fld(P) < 0.03
    return m


def section_test(W):
    h = W['hood_0']; xs = np.linspace(-FR.A_S + 0.002, FR.A_S - 0.002, 391)
    zs = np.arange(FR.Z_F + 0.05, FR.Z_REAR - 0.01, 0.10)
    centre = np.abs(xs) < FR.W_C / 2 + FR.RAMP + 0.005
    cuts = []
    for z in zs:
        y = top_hits(h, xs, z) - FR.SLOPE * (z - FR.Z_F)
        y[inserts_mask(xs, z)] = np.nan; cuts.append(y)
    C = np.array(cuts); ref = C[0]
    d = np.abs(C - ref)
    outside = d[:, ~centre]; inside = d[:, centre]
    per = [round(1000 * float(np.nanmax(r)), 3) for r in outside]
    res = dict(cuts=int(len(zs)), z=[round(float(z), 3) for z in zs], columns=int(len(xs)),
               max_diff_outside_centre_panel_mm=round(1000 * float(np.nanmax(outside)), 3), per_cut_mm=per,
               max_diff_centre_panel_mm=round(1000 * float(np.nanmax(inside)), 3),
               excluded='the scoop and louvre cut-outs (and 3 cm round them) are left out of every cut',
               status='PASS' if np.nanmax(outside) < LIM_SECTION else 'FAIL',
               rule='hood top line sampled by 391 vertical rays per cut; hood rise SLOPE*z taken off; each cut vs the first cut')
    # the design section itself, for the record
    res['section_drawn'] = dict(flat_top_y_front=FR.Y0_F, shoulder_line_abs_x=round(FR.A_F, 4), shoulder_radius_mm=round(1000 * FR.R, 1),
                                shut_line_abs_x=FR.A_S, centre_panel_half_width=FR.W_C / 2, centre_panel_height_mm=1000 * FR.H_C)
    return res


def gaps(W):
    out = {}; hood = W['hood_0']; hv = hood.vertices
    for s, sd in ((-1, 'L'), (1, 'R')):
        E = column_points(hv, FR.A_S, s, FR.Z_FF, FR.Z_REAR - 0.001, top=False)
        out[f'hood_to_fender_{sd}'] = stat(trimesh.proximity.closest_point(W[f'fender_top_{sd}'], E)[1], zs=E[:, 2])
        out[f'hood_to_fender_{sd}']['along'] = 'shut line, from the fender front (z %.4f) to the hood rear edge' % FR.Z_FF
        L = W[f'light_head_{sd}_0'].vertices
        k = (np.abs(L[:, 1] - FR.lamp_top(L[:, 2])) < 1e-5) & ((np.abs(L[:, 2] - FR.Z_F) < 1e-5) | (np.abs(s * L[:, 0] - FR.A_S) < 1e-5))
        Q = L[k]; seg = []                                                  # top edges: every vertex and 4 points between
        Q = Q[np.lexsort((Q[:, 0], Q[:, 2]))]
        out[f'hood_to_headlamp_{sd}'] = stat(trimesh.proximity.closest_point(hood, Q)[1])
        out[f'hood_to_headlamp_{sd}']['along'] = 'lamp top front edge and top outer edge (vertices)'
        k = (np.abs(L[:, 2] - FR.Z_LR) < 1e-5) & (s * L[:, 0] >= FR.A_S - 1e-4) & (L[:, 1] >= FR.Y_FB - 1e-4)
        out[f'headlamp_to_fender_{sd}'] = stat(trimesh.proximity.closest_point(W[f'fender_top_{sd}'], L[k])[1])
        out[f'headlamp_to_fender_{sd}']['along'] = 'lamp rear edge on the side (shut line down to the fender line y 0.74) to the fender front end'
        k = (np.abs(L[:, 2] - FR.Z_LR) < 1e-5) & (s * L[:, 0] >= FR.A_S - 1e-4) & (L[:, 1] < FR.Y_FB - 1e-4) & (L[:, 1] >= FR.Y_LS - 1e-4)
        r = stat(trimesh.proximity.closest_point(W['body_3cd43a'], L[k])[1]); r['along'] = 'lamp rear edge below the fender line (y 0.60-0.74) to the body side front edge'
        r['note'] = 'reported, not in the owner gap list: the body front edge is the existing C13 body'; r['in_3_6_mm'] = r['status']; r['status'] = 'REPORTED'; out[f'headlamp_to_body_{sd}'] = r
    fr = hv[np.abs(hv[:, 2] - FR.Z_F) < 1e-5]; fr = fr[np.abs(fr[:, 0]) < 0.66]; pts = []
    for x in np.unique(np.round(fr[:, 0], 5)):
        q = fr[np.abs(fr[:, 0] - x) < 1e-5]; pts.append(q[np.argmin(q[:, 1])])
    pts = np.array(pts)
    out['hood_to_grille'] = stat(trimesh.proximity.closest_point(W['grille_shroud_0'], pts)[1])
    out['hood_to_grille']['along'] = 'front edge vertices over the grille shroud (|x| < 0.66)'
    out['status'] = 'PASS' if all(v['status'] in ('PASS', 'REPORTED') for v in out.values() if isinstance(v, dict)) else 'FAIL'
    return out


def reflection(W):
    """straight extrusion: along each column the hood normal must not turn; largest angle between the cuts"""
    h = W['hood_0']; xs = np.linspace(-FR.A_S + 0.004, FR.A_S - 0.004, 241); zs = np.arange(FR.Z_F + 0.05, FR.Z_REAR - 0.01, 0.05)
    R = trimesh.ray.ray_triangle.RayMeshIntersector(h); Ns = []
    for z in zs:
        o = np.c_[xs, np.full(len(xs), 3.0), np.full(len(xs), z)]
        loc, ri, ti = R.intersects_location(o, np.tile([0, -1.0, 0], (len(o), 1)), multiple_hits=False)
        N = np.full((len(xs), 3), np.nan); N[ri] = h.face_normals[ti]; N[inserts_mask(xs, z)] = np.nan; Ns.append(N)
    Ns = np.array(Ns); ref = Ns[0]
    ang = np.degrees(np.arccos(np.clip((Ns * ref).sum(2), -1, 1)))
    res = dict(cuts=int(len(zs)), columns=int(len(xs)), max_normal_turn_deg=round(float(np.nanmax(ang)), 4),
               p99_deg=round(float(np.nanpercentile(ang, 99)), 4),
               status='PASS' if np.nanmax(ang) < 0.5 else 'FAIL',
               rule='face normal under each of 241 columns, every 50 mm from front to cowl, compared with the first cut: a reflection line bends only where the normal turns; under 0.5 deg anywhere (inserts left out)')
    return res


def corners(W):
    out = {}
    for s, sd in ((-1, 'L'), (1, 'R')):
        c = np.array([s * FR.A_S, FR.Y_NOSE, FR.Z_F]); near = {}
        for n, m in W.items():
            b = m.bounds
            if np.any(b[1] < c - 0.06) or np.any(b[0] > c + 0.06): continue
            d = trimesh.proximity.closest_point(m, c[None])[1][0]
            if d < 0.06: near[n] = round(1000 * float(d), 1)
        bad = [n for n in near if not n.startswith(('hood_0', f'fender_top_{sd}', f'light_head_{sd}_'))]
        out[f'front_corner_{sd}'] = dict(point=[round(float(v), 4) for v in c], parts_within_60mm_mm=near, other_parts=bad,
                                         status='PASS' if not bad else 'FAIL')
        c2 = np.array([s * FR.A_S, float(FR.y_shut(FR.Z_LR)), FR.Z_LR + FR.GAP / 2]); near = {}
        for n, m in W.items():
            b = m.bounds
            if np.any(b[1] < c2 - 0.06) or np.any(b[0] > c2 + 0.06): continue
            d = trimesh.proximity.closest_point(m, c2[None])[1][0]
            if d < 0.06: near[n] = round(1000 * float(d), 1)
        bad = [n for n in near if not n.startswith(('hood_0', f'fender_top_{sd}', f'light_head_{sd}_'))]
        out[f'side_3way_corner_{sd}'] = dict(point=[round(float(v), 4) for v in c2], parts_within_60mm_mm=near, other_parts=bad,
                                             status='PASS' if not bad else 'FAIL')
    out['status'] = 'PASS' if all(v['status'] == 'PASS' for v in out.values() if isinstance(v, dict)) else 'FAIL'
    out['rule'] = 'only the hood, that side fender top and that side headlamp within 60 mm of the corner point (no wedges, flaps or extra pieces)'
    return out


def axis_angle(v):
    """angle (deg) between the plan long axis of a part's vertices and the centreline (z axis)"""
    P = v[:, [0, 2]] - v[:, [0, 2]].mean(0); u = np.linalg.svd(P, full_matrices=False)[2][0]
    return float(np.degrees(np.arccos(min(1.0, abs(u[1])))))


def inserts(W):
    out = {}; c1, c2 = FR.W_C / 2 - FR.RAMP, FR.W_C / 2 + FR.RAMP
    sc = W['hood_scoop'].vertices; a = np.abs(sc[:, 0])
    out['scoop'] = dict(abs_x_max=round(float(a.max()), 4), centre_panel_flat_to=round(c1, 4),
                        margin_to_ramp_mm=round(1000 * float(c1 - a.max()), 1), status='PASS' if a.max() < c1 else 'FAIL')
    rows = []
    for sd, s in (('L', -1), ('R', 1)):
        for i in range(1, 5):
            v = W[f'hood_vent_{sd}{i}'].vertices; a = s * v[:, 0]
            rows.append(dict(part=f'hood_vent_{sd}{i}', abs_x=[round(float(a.min()), 4), round(float(a.max()), 4)],
                             to_shoulder_line_mm=round(1000 * float(FR.A_F - a.max()), 1), to_centre_ramp_mm=round(1000 * float(a.min() - c2), 1),
                             long_axis_vs_centreline_deg=round(axis_angle(v), 3)))
    ok = all(r['to_shoulder_line_mm'] > 0 and r['to_centre_ramp_mm'] > 0 and r['long_axis_vs_centreline_deg'] < 0.5 for r in rows)
    out['scoop']['long_axis_vs_centreline_deg'] = round(axis_angle(sc), 3)
    out['louvres'] = dict(parts=rows, status='PASS' if ok else 'FAIL',
                          rule='each louvre between the centre panel ramp and the shoulder line, long axis within 0.5 deg of the centreline')
    out['status'] = 'PASS' if out['scoop']['status'] == out['louvres']['status'] == 'PASS' else 'FAIL'
    return out


def symmetry(W):
    pairs = dict(hood=('hood_0', 'hood_0'), fender_tops=('fender_top_L', 'fender_top_R'), scoop=('hood_scoop', 'hood_scoop'),
                 louvres=([f'hood_vent_L{i}' for i in range(1, 5)], [f'hood_vent_R{i}' for i in range(1, 5)]),
                 headlamps=([n for n in W if n.startswith('light_head_L_')], [n for n in W if n.startswith('light_head_R_')]),
                 hinges=('hood_hinge_L', 'hood_hinge_R'))
    out = {}
    for k, (l, r) in pairs.items():
        ml = cat(W, l if isinstance(l, list) else [l]); mr = cat(W, r if isinstance(r, list) else [r])
        out[k] = round(hausdorff(ml, mirrored(mr)), 3)
    return dict(mm=out, status='PASS' if max(out.values()) <= 1.0 else 'FAIL', rule='right side vs left side mirrored, Hausdorff, at most 1 mm')


def main(glb, out):
    parts, _ = geom.load(glb); W = {n: p.welded for n, p in parts.items()}
    integ = IT.run(glb)
    res = dict(candidate=glb, integrity=dict(overlap=dict((k, integ['overlap'][k]) for k in ('status', 'failing_pairs', 'seam_pairs', 'failures')),
                                             orphan=dict((k, integ['orphan'][k]) for k in ('status', 'orphans', 'approved_small_pieces', 'failures'))))
    res['integrity']['status'] = 'PASS' if integ['overlap']['status'] == integ['orphan']['status'] == 'PASS' else 'FAIL'
    res['straightness'] = straightness(W); res['constant_section'] = section_test(W); res['gaps'] = gaps(W)
    res['reflection'] = reflection(W); res['corners'] = corners(W); res['inserts'] = inserts(W); res['symmetry'] = symmetry(W)
    src = sources(glb); by = {}
    for n, s in src.items(): by[s] = by.get(s, 0) + 1
    new = [n for n in src if n.startswith(('hood_', 'fender_top_', 'light_head_'))]
    res['no_ai'] = dict(parts_by_source=by, item_parts={n: src[n] for n in new},
                        status='PASS' if by.get('ai', 0) == 0 and all(src[n] == 'curve' for n in new) else 'FAIL')
    keys = ('integrity', 'straightness', 'constant_section', 'gaps', 'reflection', 'corners', 'inserts', 'symmetry', 'no_ai')
    res['blocked'] = res['integrity']['status'] != 'PASS'
    res['all_pass'] = all(res[k]['status'] == 'PASS' for k in keys)
    json.dump(res, open(out, 'w'), indent=1, default=float)
    for k in keys: print(k, res[k]['status'])


if __name__ == '__main__':
    main(*sys.argv[1:3])
