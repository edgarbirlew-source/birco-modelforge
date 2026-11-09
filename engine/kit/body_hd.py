"""BIRCO parametric heavy-duty crew-cab pickup body (our own geometry, no carmaker design elements).

One body built from ~40 named proportions, fitted per owner truck from the owner's own photos. The default proportions
come from the 58 landmarks solved on the owner's two photos (evidence/whole_truck_g3/f350_object_g3.json); a different
owner's truck gets its own numbers. Brand features are never modelled: the grille is a generic horizontal-bar insert with
no emblem, there are no badges, names or model lettering.

    python engine/kit/body_hd.py library/bases/<id>/body.json      -> base.glb + base.json (kit base format)

Build frame ("fit frame", the frame the owner landmarks are solved in): metres, x+ passenger, y up with y = 0 at the
front hub centre, z+ rear, origin on the centre line at the front axle. emit() moves it to the game frame (ground y = 0,
origin midway between the axles, nose -Z, driver side -X)."""
import sys, os, json, math
import numpy as np, trimesh
import manifold3d as mf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

SEG = 40          # points around a cylinder / arch


def M(v, f):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))


def tri(m):
    g = m.to_mesh(); return np.asarray(g.vert_properties)[:, :3].astype(np.float64), np.asarray(g.tri_verts).astype(np.int64)


def box(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    return mf.Manifold.cube(list(b - a)).translate(list(a))


def round_section(hw_bot, hw_top, y0, y1, r_bot, r_top, crown=0.0, n=10):
    """closed symmetric section in (x, y): flat-ish sides, rounded corners, optional crown on the top (hood / roof)"""
    pts = []
    def arc(cx, cy, r, a0, a1):
        for t in np.linspace(a0, a1, n):
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    arc(hw_bot - r_bot, y0 + r_bot, r_bot, -math.pi / 2, 0)                 # bottom right
    arc(hw_top - r_top, y1 - r_top, r_top, 0, math.pi / 2)                  # top right
    arc(-(hw_top - r_top), y1 - r_top, r_top, math.pi / 2, math.pi)         # top left
    arc(-(hw_bot - r_bot), y0 + r_bot, r_bot, math.pi, 1.5 * math.pi)       # bottom left
    P = np.array(pts)
    if crown:
        top = P[:, 1] > y1 - r_top - 1e-6
        P[top, 1] += crown * np.clip(1 - (P[top, 0] / max(hw_top - r_top, 1e-3)) ** 2, 0, 1)
    return P


def loft(sections):
    """sections: [(z, P (k,2))] with the same k, z increasing -> closed manifold"""
    k = len(sections[0][1]); V = []
    for z, P in sections:
        V += [(x, y, z) for x, y in P]
    F = []
    for i in range(len(sections) - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k; c, d = a + k, b + k
            F += [(a, b, d), (a, d, c)]
    c0 = len(V); V.append((*sections[0][1].mean(0), sections[0][0]))
    c1 = len(V); V.append((*sections[-1][1].mean(0), sections[-1][0]))
    last = (len(sections) - 1) * k
    for j in range(k):
        F.append((c0, (j + 1) % k, j)); F.append((c1, last + j, last + (j + 1) % k))
    return M(np.array(V), np.array(F))


def cyl_x(cy, cz, r, x0, x1, seg=SEG):
    return mf.Manifold.cylinder(x1 - x0, r, r, seg).rotate([0, 90, 0]).translate([x0, cy, cz])


def side_extrude(poly_zy, x0, x1, scale_out=1.0):
    """extrude a side-view polygon (z, y) along +x from x0 to x1; scale_out shrinks the outer face (a bevelled flare)"""
    cs = mf.CrossSection([ccw(poly_zy).tolist()])
    c = np.asarray(poly_zy, float).mean(0)
    cs = cs.translate([-c[0], -c[1]])
    m = mf.Manifold.extrude(cs, x1 - x0, 1, 0.0, [scale_out, scale_out])     # extrudes along +Z of the section frame
    # section frame (u=z, v=y, w=x) -> world (x=w, y=v, z=u)
    v, f = tri(m)
    v = np.column_stack([v[:, 2] + x0, v[:, 1] + c[1], v[:, 0] + c[0]])
    return M(v, f[:, ::-1])


def ccw(poly):
    p = np.asarray(poly, float)
    a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p if a > 0 else p[::-1]


def plan_extrude(poly_xz, y0, y1):
    """extrude a plan-view polygon (x, z) vertically from y0 to y1"""
    cs = mf.CrossSection([ccw(poly_xz).tolist()])
    v, f = tri(mf.Manifold.extrude(cs, y1 - y0))
    v = np.column_stack([v[:, 0], v[:, 2] + y0, v[:, 1]])
    return M(v, f[:, ::-1])


def mirror_pair(m):
    return m + m.mirror([1, 0, 0])


def arch_poly(cz, cy, a, b, y_min, n=48, e=2.6):
    """arch outline in side view (z, y): half superellipse (semi-axes a along z, b along y, exponent e; flatter top than an
    ellipse, like a fender flare) about the hub, flat at y_min"""
    out = []
    for t in np.linspace(0, math.pi, n):
        c, s_ = math.cos(t), math.sin(t)
        p = (cz + a * math.copysign(abs(c) ** (2 / e), c), max(cy + b * abs(s_) ** (2 / e), y_min))
        if not out or abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > 1e-4: out.append(p)
    return out


def build(P):
    """P: proportions (fit frame). Returns {role: Manifold}, wheel slots"""
    wb = P['wheelbase']; zr = wb
    parts = {}
    def add(role, m):
        parts[role] = parts[role] + m if role in parts else m

    # ---- lower body: front clip + cab, one loft (hood rises to the cowl, then the beltline)
    zf, zc, zb = P['nose_z'], P['cowl_z'], P['cab_back_z']
    hw = P['body_half_width']
    secs = []
    for z, top, bot, w, rt in [
            (zf, P['grille_top_y'] + 0.02, P['front_clip_bottom_y'], hw - 0.04, 0.04),
            (zf + 0.5 * (P['hood_front_z'] - zf), 0.5 * (P['grille_top_y'] + P['hood_front_y']) + 0.02, P['front_clip_bottom_y'], hw - 0.02, 0.05),
            (P['hood_front_z'], P['hood_front_y'], P['front_clip_bottom_y'], hw - 0.01, 0.06),
            (zf + 0.4, P['hood_front_y'] + 0.35 * (P['hood_rear_y'] - P['hood_front_y']), P['front_clip_bottom_y'] - 0.05, hw, 0.07),
            (zc - 0.05, P['hood_rear_y'], P['rocker_y'] + 0.25, hw, 0.07),
            (zc + 0.05, P['belt_y'], P['rocker_y'], hw, 0.05),
            (zb - 0.03, P['belt_y'], P['rocker_y'], hw, 0.05),
            (zb, P['belt_y'] - 0.02, P['rocker_y'] + 0.02, hw - 0.03, 0.04)]:
        secs.append((z, round_section(w - 0.02, w, bot, top, 0.05, rt, crown=P['hood_crown'] if z < zc else 0.0)))
    lower = loft(secs)
    # plan view: the nose is flat only across the grille; the corners sweep back to the fender/headlamp corner
    cx0, cz1 = P['nose_flat_half_width'], P['nose_corner_z']
    corner = plan_extrude([(cx0, zf - 1), (3, zf - 1), (3, cz1), (hw, cz1), (cx0, zf)], -2, 4)
    lower = lower - mirror_pair(corner)

    # ---- greenhouse (glass + pillars + roof) between the beltline and the roof
    gh = []
    zw0, zw1 = P['windshield_base_z'], P['windshield_top_z']
    for z, top, w_top in [(zw0, P['belt_y'] + 0.06, P['roof_half_width'] + 0.12),
                          (zw0 + 0.5 * (zw1 - zw0), 0.5 * (P['belt_y'] + P['roof_y']) + 0.04, P['roof_half_width'] + 0.05),
                          (zw1, P['roof_y'] - 0.02, P['roof_half_width']),
                          (zw1 + 0.12, P['roof_y'], P['roof_half_width']),
                          (zb - 0.08, P['roof_y'], P['roof_half_width']),
                          (zb, P['roof_y'] - 0.03, P['roof_half_width'] - 0.02)]:
        gh.append((z, round_section(P['glass_half_width'], w_top, P['belt_y'] - 0.04, top, 0.02, 0.08, crown=0.015, n=8)))
    green = loft(gh)
    # window openings (through-cuts): front door, rear door, windshield, rear window
    yb, yt = P['belt_y'] + 0.015, P['roof_y'] - 0.10
    win = (box([P['glass_half_width'] - 0.25, yb, P['front_window_z'][0]], [2, yt, P['front_window_z'][1]]) +
           box([P['glass_half_width'] - 0.25, yb, P['rear_window_z'][0]], [2, yt, P['rear_window_z'][1]]))
    win = mirror_pair(win)
    ws = loft([(zw0 - 0.2, round_section(P['roof_half_width'] + 0.03, P['roof_half_width'] - 0.04, P['belt_y'] + 0.05, P['roof_y'] - 0.06, 0.02, 0.03, n=4)),
               (zw1 + 0.02, round_section(P['roof_half_width'] + 0.03, P['roof_half_width'] - 0.04, P['belt_y'] + 0.05, P['roof_y'] - 0.06, 0.02, 0.03, n=4))])
    ws = ws ^ box([-2, P['belt_y'] - 1, zw0 - 0.5], [2, P['roof_y'] + 1, zw1 + 0.0])
    rw = box([-P['roof_half_width'] + 0.12, P['belt_y'] + 0.08, zb - 0.2], [P['roof_half_width'] - 0.12, P['roof_y'] - 0.10, zb + 0.2])
    # front-door window front edge follows the A pillar: trim the cut with a raked plane
    rake = (zw1 - zw0) / (P['roof_y'] - P['belt_y'])
    a_cut = loft([(zw0 - 0.5, np.array([[-3, P['belt_y'] - 1], [3, P['belt_y'] - 1], [3, P['roof_y'] + 1], [-3, P['roof_y'] + 1]])),
                  (P['front_window_z'][0] + 0.02, np.array([[-3, P['belt_y'] - 1], [3, P['belt_y'] - 1], [3, P['roof_y'] + 1], [-3, P['roof_y'] + 1]]))])
    openings = (win - a_cut) + ws + rw
    frame = green - openings
    inner = loft([(z, round_section(P['glass_half_width'] - 0.012, max(0.3, w_top - 0.012), P['belt_y'] - 0.03, top - 0.012, 0.02, 0.07, n=8))
                  for z, top, w_top in [(zw0 + 0.012, P['belt_y'] + 0.06, P['roof_half_width'] + 0.11),
                                        (zw0 + 0.5 * (zw1 - zw0), 0.5 * (P['belt_y'] + P['roof_y']) + 0.04, P['roof_half_width'] + 0.04),
                                        (zw1, P['roof_y'] - 0.02, P['roof_half_width'] - 0.01),
                                        (zb - 0.012, P['roof_y'] - 0.01, P['roof_half_width'] - 0.012)]])
    glass = (green - inner) ^ openings
    add('paint', lower + frame)
    add('glass', glass)
    add('interior', box([-hw + 0.12, P['rocker_y'] + 0.35, zw0 + 0.25], [hw - 0.12, P['belt_y'] + 0.25, zb - 0.1]))

    # ---- bed (open box with a tailgate) and the gap to the cab
    bz0, bz1 = P['bed_front_z'], P['bed_rear_z']; bhw = P['bed_half_width']
    bed = loft([(bz0, round_section(bhw - 0.01, bhw, P['bed_bottom_y'], P['bed_rail_y'], 0.03, 0.025, n=6)),
                (bz1, round_section(bhw - 0.01, bhw, P['bed_bottom_y'], P['bed_rail_y'], 0.03, 0.025, n=6))])
    bed = bed - box([-bhw + 0.06, P['bed_floor_y'], bz0 + 0.06], [bhw - 0.06, P['bed_rail_y'] + 1, bz1 - 0.06])
    add('paint', bed)

    # ---- wheel arches and flares
    rF, rR = P['arch_radius_front'], P['arch_radius_rear']
    cut = cyl_x(0, 0, rF, -2, 2) + cyl_x(0, zr, rR, -2, 2)
    parts['paint'] = parts['paint'] - cut
    ff = side_extrude(arch_poly(0.0, 0.0, P['front_flare_a'], P['front_flare_b'], P['front_flare_bottom_y']), hw - 0.05, P['front_flare_x'], 0.94)
    ff = ff - cyl_x(0, 0, rF, -2, 2)
    rf = side_extrude(arch_poly(zr, 0.0, P['rear_flare_a'], P['rear_flare_b'], P['rear_flare_bottom_y']), bhw - 0.05, P['rear_flare_x'], 0.95)
    rf = rf - cyl_x(0, zr, rR, -2, 2)
    add('trim' if P.get('flares_black') else 'paint', mirror_pair(ff + rf))
    # inner wheel-house liners (so the arch does not look hollow)
    liner = (cyl_x(0, 0, rF + 0.02, 0.45, hw - 0.04) - cyl_x(0, 0, rF, 0.4, hw)) ^ box([-3, P['front_flare_bottom_y'] - 0.02, -3], [3, 3, 3])
    liner = liner + ((cyl_x(0, zr, rR + 0.02, 0.45, bhw - 0.04) - cyl_x(0, zr, rR, 0.4, bhw)) ^ box([-3, P['rear_flare_bottom_y'], -3], [3, 3, 9]))
    add('chassis', mirror_pair(liner))

    # ---- panel seams (2 mm wide, 3 mm deep): doors, hood, tailgate
    s = []
    for z in P['door_seams_z']:
        s.append(box([hw - 0.004, P['rocker_y'] + 0.02, z - 0.001], [hw + 0.05, P['belt_y'] + 0.005, z + 0.001]))
    seams = mirror_pair(sum(s[1:], s[0]))
    seams = seams + box([-2, P['bed_bottom_y'] + 0.03, bz1 - 0.004], [2, P['bed_rail_y'] - 0.03, bz1 + 0.05]) - box([-bhw + 0.03, -1, bz1 - 1], [bhw - 0.03, 3, bz1 + 1])
    parts['paint'] = parts['paint'] - seams

    # ---- front face: grille recess with generic horizontal bars, headlamps, bumper
    gx, gy0, gy1 = P['grille_half_width'], P['grille_bottom_y'], P['grille_top_y']
    parts['paint'] = parts['paint'] - box([-gx, gy0, zf - 0.5], [gx, gy1, zf + 0.06])
    g = box([-gx, gy0, zf + 0.05], [gx, gy1, zf + 0.07])                                 # dark mesh backing
    nb = P['grille_bars']; fw = 0.035
    bars = box([-gx, gy0, zf - 0.005], [gx, gy1, zf + 0.05]) - box([-gx + fw, gy0 + fw, -9], [gx - fw, gy1 - fw, 9])   # surround
    for i in range(nb):
        y = gy0 + fw + (i + 0.5) * (gy1 - gy0 - 2 * fw) / nb
        bars = bars + box([-gx + fw, y - 0.016, zf + 0.008], [gx - fw, y + 0.016, zf + 0.05])
    bars = bars + box([-0.012, gy0 + fw, zf + 0.008], [0.012, gy1 - fw, zf + 0.05])    # one centre post, no emblem
    add('trim', g); add('chrome', bars)
    hx0, hx1, hy0, hy1 = P['headlamp_x'][0], P['headlamp_x'][1], P['headlamp_y'][0], P['headlamp_y'][1]
    # lamp plate follows the corner sweep: the face line from (cx0, zf) to (hw, cz1), shifted inward by d
    def face_band(d0, d1, ya, yb):
        nx, nz = (cz1 - zf), -(hw - cx0); L = math.hypot(nx, nz); nx, nz = nx / L, nz / L     # outward normal (+x, -z)
        q = lambda x, z, d: (x - nx * d, z - nz * d)
        poly = [q(cx0 - 0.3, zf - 0.3 * (cz1 - zf) / (hw - cx0), d0), q(hw + 0.3, cz1 + 0.3 * (cz1 - zf) / (hw - cx0), d0),
                q(hw + 0.3, cz1 + 0.3 * (cz1 - zf) / (hw - cx0), d1), q(cx0 - 0.3, zf - 0.3 * (cz1 - zf) / (hw - cx0), d1)]
        return plan_extrude(poly, ya, yb)
    hl = face_band(-0.2, 0.05, hy0, hy1) ^ box([hx0, -1, -3], [hx1, 3, 3])
    parts['paint'] = parts['paint'] - mirror_pair(hl)
    lamp = face_band(0.012, 0.05, hy0 + 0.005, hy1 - 0.005) ^ box([hx0 + 0.005, -1, -3], [hx1 - 0.005, 3, 3])
    amber = face_band(0.008, 0.05, hy0 + 0.02, hy0 + 0.11) ^ box([hx1 - 0.11, -1, -3], [hx1 - 0.01, 3, 3])
    # smoked housing with a clear projector block on the inboard side and a light strip along the top
    clear = (face_band(0.008, 0.05, hy0 + 0.11, hy0 + 0.21) ^ box([hx0 + 0.05, -1, -3], [hx0 + 0.15, 3, 3])) + \
            (face_band(0.008, 0.05, hy1 - 0.035, hy1 - 0.015) ^ box([hx0 + 0.03, -1, -3], [hx1 - 0.03, 3, 3]))
    add('trim', mirror_pair(lamp - amber - clear))
    add('lamp_clear', mirror_pair(clear))
    add('lamp_amber', mirror_pair(amber))
    # bumper (style 'offroad': plated box bumper with a hoop; 'stock': plain bar)
    bz = P['bumper_front_z']; bhw_ = P['bumper_half_width']; by0, by1 = P['bumper_y']
    sec_b = lambda w, y0_: round_section(w, w, y0_, by1, 0.04, 0.03, n=4)
    bump = loft([(bz, sec_b(bhw_ - 0.10, by0 + 0.04)), (bz + 0.06, sec_b(bhw_ - 0.02, by0 + 0.02)), (bz + 0.10, sec_b(bhw_, by0)),
                 (zf + 0.25, sec_b(bhw_, by0))])
    # bumper ends sweep back like the nose corners
    bump = bump - mirror_pair(plan_extrude([(P['bumper_flat_half_width'], bz - 1), (3, bz - 1), (3, bz + P['bumper_corner_setback']), (bhw_, bz + P['bumper_corner_setback']), (P['bumper_flat_half_width'], bz)], -2, 4))
    if P.get('bumper_style') == 'offroad':
        t = 0.024; hy = P['hoop_top_y']; hz = P['hoop_front_z']; hxs = P['hoop_half_width']
        hoop = (box([-hxs, hy - t, hz - t], [hxs, hy + t, hz + t]) +
                mirror_pair(box([hxs - t, hy - t, hz], [hxs + t, hy + t, bz + 0.05])) +
                mirror_pair(box([hxs - t, by1 - 0.03, bz - 0.01], [hxs + t, hy, bz + 0.04])))
        bump = bump + hoop
    add('trim', bump)
    # rear step bumper and hitch
    add('chrome', box([-P['bed_half_width'] + 0.02, P['rear_bumper_y'][0], bz1 + 0.01], [P['bed_half_width'] - 0.02, P['rear_bumper_y'][1], bz1 + 0.17]))
    add('chassis', box([-0.05, P['rear_bumper_y'][0] - 0.02, bz1 + 0.17], [0.05, P['rear_bumper_y'][0] + 0.06, bz1 + 0.30]))
    # tail lamps (recessed into the bed corner)
    tl = box([bhw - P['taillamp_width'], P['taillamp_y'][0], bz1 - 0.03], [bhw + 0.01, P['taillamp_y'][1], bz1 + 0.006])
    parts['paint'] = parts['paint'] - mirror_pair(box([bhw - P['taillamp_width'] + 0.005, P['taillamp_y'][0] + 0.005, bz1 - 0.015], [bhw + 0.05, P['taillamp_y'][1] - 0.005, bz1 + 0.05]))
    add('lamp_red', mirror_pair(tl ^ box([bhw - P['taillamp_width'] + 0.006, P['taillamp_y'][0] + 0.006, bz1 - 0.012], [bhw + 0.004, P['taillamp_y'][1] - 0.006, bz1 + 0.003])))

    # ---- mirrors (tow style), handles, roof marker lamps, running boards
    mx0, mx1 = P['mirror_x']; my0, my1 = P['mirror_y']; mz0, mz1 = P['mirror_z']
    cxm, hwm = 0.5 * (mx0 + mx1), 0.5 * (mx1 - mx0)
    head = loft([(mz0, round_section(hwm * 0.7, hwm * 0.7, my0 + 0.03, my1 - 0.03, 0.02, 0.02, n=5)),
                 (mz0 + 0.06, round_section(hwm, hwm, my0, my1, 0.035, 0.035, n=5)),
                 (mz1, round_section(hwm, hwm, my0, my1, 0.035, 0.035, n=5))]).translate([cxm, 0, 0])
    mir = head + box([hw - 0.02, my0 + 0.08, mz0 + 0.06], [mx0 + 0.01, my0 + 0.12, mz0 + 0.11]) + \
        box([hw - 0.02, my1 - 0.10, mz0 + 0.06], [mx0 + 0.01, my1 - 0.06, mz0 + 0.11])
    add('trim', mirror_pair(mir))
    add('glass', mirror_pair(box([mx0 + 0.01, my0 + 0.02, mz1], [mx1 - 0.01, my1 - 0.02, mz1 + 0.004])))
    hd = sum((box([hw - 0.002, P['handle_y'] - 0.018, z - 0.10], [hw + 0.014, P['handle_y'] + 0.018, z + 0.04]) for z in P['handles_z'][1:]),
             box([hw - 0.002, P['handle_y'] - 0.018, P['handles_z'][0] - 0.10], [hw + 0.014, P['handle_y'] + 0.018, P['handles_z'][0] + 0.04]))
    add('trim', mirror_pair(hd))
    for x in P['roof_markers_x']:
        add('lamp_amber', box([x - 0.035, P['roof_y'] - 0.005, P['roof_markers_z'] - 0.02], [x + 0.035, P['roof_y'] + 0.025, P['roof_markers_z'] + 0.02]))
    if P.get('running_boards'):
        rb = box([hw - 0.12, P['running_board_y'] - 0.03, P['running_board_z'][0]], [hw + 0.06, P['running_board_y'], P['running_board_z'][1]])
        add('chrome', mirror_pair(rb))
    # optional aftermarket vented hood (scoop + louvres): owner option, not a brand feature
    if P.get('hood_vents'):
        hy_ = P['hood_rear_y'] - 0.04
        hv = loft([(-0.30, round_section(0.18, 0.16, hy_, hy_ + 0.03, 0.01, 0.01, n=4)),
                   (-0.12, round_section(0.21, 0.19, hy_, hy_ + 0.06, 0.015, 0.02, n=4)),
                   (0.05, round_section(0.22, 0.20, hy_, hy_ + 0.065, 0.015, 0.02, n=4))])
        lv = sum((box([0.48, P['hood_rear_y'] - 0.03, z], [0.74, P['hood_rear_y'] + 0.012, z + 0.025]) for z in np.arange(-0.13, 0.20, 0.07)[1:]),
                 box([0.48, P['hood_rear_y'] - 0.03, -0.13], [0.74, P['hood_rear_y'] + 0.012, -0.105]))
        add('trim', hv + mirror_pair(lv))

    # ---- chassis: frame rails, cross members, axles (for clearance and the look underneath)
    fx = P['frame_half_width']; fy0, fy1 = P['frame_y']
    rails = mirror_pair(box([fx - 0.04, fy0, zf + 0.15], [fx + 0.04, fy1, bz1 + 0.10]))
    for z in (zf + 0.3, 1.2, 2.6, zr - 0.6, zr + 0.6, bz1):
        rails = rails + box([-fx, fy0 + 0.02, z - 0.04], [fx, fy1 - 0.02, z + 0.04])
    add('chassis', rails)
    axF = cyl_x(0, 0, 0.055, -P['track_front'] / 2 + 0.12, P['track_front'] / 2 - 0.12, 16)
    axR = cyl_x(0, zr, 0.07, -P['track_rear'] / 2 + 0.05, P['track_rear'] / 2 - 0.05, 16) + \
        mf.Manifold.sphere(0.16, 20).scale([1.0, 0.9, 0.9]).translate([0.0, 0, zr])
    slots = []
    for side, s_ in (('L', -1), ('R', 1)):
        slots.append({'axle': 'F', 'side': side, 'dual': None, 'c': [s_ * P['track_front'] / 2, 0.0, 0.0], 'r': P['tyre_radius'], 'w': P['tyre_width']})
        for dual, off in (('inner', -1), ('outer', 1)):
            xr = s_ * (P['track_rear'] / 2 + off * P['dual_spacing'] / 2)
            slots.append({'axle': 'R', 'side': side, 'dual': dual, 'c': [xr, 0.0, zr], 'r': P['tyre_radius'], 'w': P['tyre_width']})
    return parts, {'F': axF, 'R': axR}, slots


def camper_shell(P, S):
    """bed camper shell (accessory). S: {top_y, top_half_width, front_rake_m, window: [[z_top_front, z_top_rear], [z_bot_front, z_bot_rear], [y_bot, y_top]]}
    returns {role: Manifold} in the fit frame"""
    z0, z1 = P['bed_front_z'] + 0.01, P['bed_rear_z']; y0 = P['bed_rail_y'] - 0.005; y1 = S['top_y']
    hw0 = P['bed_half_width'] + 0.005; hw1 = S['top_half_width']
    sec = lambda: round_section(hw0, hw1, y0, y1, 0.01, 0.06, crown=0.01, n=8)
    zt = max(S['top_front_z'], P['cab_back_z'] + 0.025)
    body = loft([(min(z0, zt) - 0.01, sec()), (z1, sec())])
    prof = [(z0, y0), (z1, y0), (z1, y1 - 0.03), (z1 - 0.06, y1), (zt + 0.06, y1), (zt, y1 - 0.03), (z0, y0 + 0.02)]
    body = body ^ side_extrude(prof, -2, 2)
    hollow = loft([(z0 + 0.03 if zt >= z0 else zt + 0.03, round_section(hw0 - 0.03, hw1 - 0.03, y0 - 0.1, y1 - 0.03, 0.01, 0.05, n=8)),
                   (z1 - 0.03, round_section(hw0 - 0.03, hw1 - 0.03, y0 - 0.1, y1 - 0.03, 0.01, 0.05, n=8))])
    body = body - hollow
    (zt0, zt1), (zb0, zb1), (wy0, wy1) = S['window']
    win = side_extrude([(zb0, wy0), (zb1, wy0), (zt1, wy1), (zt0, wy1)][::-1], 0.3, 2.0)
    win = mirror_pair(win) + box([-hw1 + 0.08, wy0, z1 - 0.2], [hw1 - 0.08, wy1, z1 + 0.2])
    frame = body - win
    glass = (body ^ win)
    return {'paint': frame, 'glass': glass}


def to_game(v, P):
    """fit frame -> game frame: ground y = 0, origin midway between the axles"""
    return v + np.array([0.0, P['tyre_radius'], -P['wheelbase'] / 2])


def mesh_roles(parts, axles, P):
    out = {}
    for role, m in parts.items():
        v, f = tri(m)
        out[role] = [(to_game(v, P), f)]
    for a, m in axles.items():
        v, f = tri(m)
        out.setdefault('axle_' + a, []).append((to_game(v, P), f))
    return out


def main(cfg_path, out_dir=None):
    import prep_base
    cfg = json.load(open(cfg_path)); out_dir = out_dir or os.path.dirname(os.path.abspath(cfg_path))
    P = cfg['proportions']
    parts, axles, slots = build(P)
    by_role = mesh_roles(parts, axles, P)
    # emit() splits axles by z sign from the 'axle' role
    av, af, o = [], [], 0
    for a in ('axle_F', 'axle_R'):
        for v, f in by_role.pop(a):
            av.append(v); af.append(f + o); o += len(v)
    by_role['axle'] = [(np.vstack(av), np.vstack(af))]
    for sl in slots:
        sl['c'] = to_game(np.array(sl['c']), P).tolist()
    wheel_name = lambda sl: f"wheel_{sl['axle']}{sl['side']}"
    prep_base.emit(by_role, {}, slots, wheel_name, cfg, out_dir,
                   {'source_sha256': None, 'scale_factor': 1.0, 'removed': [],
                    'built_by': 'engine/kit/body_hd.py (BIRCO parametric heavy-duty crew-cab body, own geometry)',
                    'proportions': P, 'fit_source': cfg.get('fit_source')})


if __name__ == '__main__':
    main(*sys.argv[1:3])
