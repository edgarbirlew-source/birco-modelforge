"""Candidate C15 (owner spec 2026-11-05 17:10Z) on C14: goal-photo build. Wheels and tyres, grille, front bumper with a
hoop bar, running boards, pocket flares and fender badges rebuilt from curves and extruded outlines
(engine/hardsurface/f350_c15_parts.py), under the process rule: every replaced part deleted in the same step, each
removal logged by name (engine/fuse/replace.py).

usage: python f350_c15.py C14.glb C15.glb REPORT.json [PARAMS.json]
PARAMS.json (optional) overrides the measured values (tyre radius, lift, ...) once the goal photo is measured.
"""
import sys, os, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..'))
from engine.apprentice import geom
from engine.fuse import replace as RP
import curves as K
import f350_c14_front as FR
import f350_c15_parts as P

# ---- hood inserts (item 1): angled louvres near the windshield, wide low rectangular scoop near the front centre ----
LV = dict(n=4, L=0.160, W=0.045, r=0.012, angle_deg=60.0,
          front_tip=(0.506, -0.126), rear_tip=(0.730, 0.206))     # G3 louvre_front_tip / louvre_rear_tip (two views), |x|, z
SC = dict(W=0.44, z0=-0.600, z1=-0.300, h=0.030)                  # centre panel flat to |x| 0.235


def louvre_layout():
    """left-side vent centres (x, z) and axis: the front vent's front tip and the rear vent's rear tip sit on the
    G3 landmarks; vents parallel, long axis at angle_deg to the centreline (rear end outboard)"""
    th = np.radians(LV['angle_deg']); u = np.array([np.sin(th), np.cos(th)])            # (|x|, z)
    p0, p1 = np.array(LV['front_tip']), np.array(LV['rear_tip'])
    s = (p1 - p0 - LV['L'] * u) / (LV['n'] - 1); c0 = p0 + LV['L'] / 2 * u
    cs = [c0 + i * s for i in range(LV['n'])]
    gap = abs(s[0] * u[1] - s[1] * u[0]) - LV['W']                                       # bar left between two vents
    return [np.array([-c[0], c[1]]) for c in cs], np.array([-u[0], u[1]]), dict(step=np.round(s, 4).tolist(), bar_between_mm=round(1000 * gap, 1))


def _cut_fields():
    cs, ax, _ = louvre_layout()
    out = [('scoop', FR.rr_field(np.array([0.0, 0.5 * (SC['z0'] + SC['z1'])]), FR.AX_Z, SC['z1'] - SC['z0'], SC['W'], 0.004))]
    for i, c in enumerate(cs, 1):
        out.append((f'louvre L{i}', FR.rr_field(c, ax, LV['L'], LV['W'], LV['r'])))
    return out


def _louvres():
    cs, ax, _ = louvre_layout()
    return [(i, *FR.H.louvre(FR.f_xz, FR.normal_xz, c, ax, L=LV['L'], W=LV['W'])) for i, c in enumerate(cs, 1)]


def _scoop():
    """rectangular section (flat top, steep sides with a small radius), low: 30 mm at the mouth, flush at the rear"""
    W, z0, z1, h = SC['W'], SC['z0'], SC['z1'], SC['h']
    rings = []
    for t in np.linspace(0, 1, 24):
        z = z0 + t * (z1 - z0); hh = h * (1 - t) ** 1.3 + 0.0015
        rings.append(np.array([FR.f_xz(-0.5 * W * np.cos(a), z) + np.array([0, -0.004 + (hh + 0.004) * min(1.0, 5 * np.sin(a)) ** 0.8, 0])
                               for a in np.linspace(0, np.pi, 36)]))
    body = K.loft_rings(rings)
    mouth = K.loft_rings([np.array([FR.f_xz(-0.5 * (W - 0.03) * np.cos(a), z) + [0, 0.003 + (h - 0.009) * min(1.0, 5 * np.sin(a)) ** 0.8, 0]
                                    for a in np.linspace(0, np.pi, 36)]) for z in (z0 + 0.001, z0 + 0.003)])      # mesh 1 mm off the scoop front face
    return body, mouth


_C14_SECTION = FR.lamp_section
FR.cut_fields = _cut_fields; FR.louvres = _louvres; FR.scoop = _scoop      # C15 inserts (the C14 module is unchanged)


LAMP_RECESS = 0.055      # lamp front face behind the hood front edge (photo A: lamp inner edge against the grille side)

PARAMS = dict(tyre_R=0.405, tyre_W=0.262, rim_r=0.216, rim_W=0.19, lift=0.0,
              front_x=0.95, rear_out_x=1.05, rear_in_x=0.775, rear_z=4.379,
              wheel_style='black_multispoke')


def pbr(name, rgb, metal, rough):
    return trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=list(rgb) + [255], metallicFactor=metal,
                                               roughnessFactor=rough)


def clean(m):
    """closed solid without zero-area faces and without the zero-area slivers a boolean union can leave"""
    r = P.raw(m); r.update_faces(r.area_faces > 1e-10); r.remove_unreferenced_vertices()
    cs = [c for c in r.split(only_watertight=False) if c.area > 1e-6]
    return trimesh.util.concatenate(cs) if len(cs) > 1 else cs[0]


def put(parts, name, m, mat):
    FR.add(parts, name, P.shade(clean(m)), mat)


def caster(parts, names):
    M = trimesh.util.concatenate([parts[n].welded for n in names if n in parts])
    return M, trimesh.ray.ray_triangle.RayMeshIntersector(M)


def flare_outer_y(z, gap=0.0045):
    """height of the front flare's outer edge (plus a gap) at station z, or None where the flare is not"""
    fa = P.FLARE['front']; dz = z - fa['zc']; ro = fa['r_out'] + 0.004                 # the rolled edge stands 4 mm proud of r_out
    if abs(dz) >= ro or np.degrees(np.arcsin(dz / ro)) < fa['a_front'] - 1: return None
    return fa['yc'] + np.sqrt(ro * ro - dz * dz) + gap


N_TOP = 12                                                              # points on the lamp's top profile


def lamp_top_profile(z):
    """(a, y) of the lamp top from the outer side to the inner edge, GAP under the hood's underside: the hood skin
    (thickness T, flat top then the constant shoulder roll) offset down by T + GAP. The lamp face is LAMP_RECESS behind
    the hood front face, so its top is tucked under the hood instead of under the front edge line."""
    y0 = float(FR.y0(z)); rr = FR.R - FR.T - FR.GAP                     # roll offset inward: same centre, smaller radius
    ph = np.linspace(0, np.pi / 2, 7)                                   # from the roll's side end up to the shoulder line
    roll = [(FR.A_F + rr * np.cos(t), y0 - FR.R + rr * np.sin(t)) for t in ph]
    flat = [(a, y0 - FR.T - FR.GAP) for a in np.linspace(FR.A_F, FR.X_LI, N_TOP - 6)[1:]]
    return [(FR.A_S, float(FR.lamp_top(z)))] + roll + flat              # corner under the hood's side edge (C14), then the profile


def lamp_section_c15(z, k_side=8):
    """C14 lamp section with (1) its top tucked GAP under the hood (lamp_top_profile) instead of the old level top with the
    notch under the C14 shroud end, and (2) its outer bottom step (outboard of X_LO2) raised over the front flare's outer
    edge. Same point count at every station (the loft needs it): side points under the raised step move up onto the side
    just above it, 1 mm apart."""
    P0 = _C14_SECTION(z)
    n_top = 4                                                           # C14 ends with (A_S, yt), (X_LN, yt), (X_LN, Y_LN), (X_LI, Y_LN)
    P0 = np.vstack([P0[:-n_top], lamp_top_profile(float(z))])
    yf = flare_outer_y(float(z))
    if yf is None or yf <= FR.Y_LB2: return P0
    side = np.array(FR.LAMP_SIDE)[::-1]                                  # (a, y) bottom -> top along the outer side
    out, k = [], 0
    for a, y in P0:
        if a >= FR.X_LO2 - 1e-9 and FR.Y_LB2 - 1e-9 <= y < yf + 0.001 * k + 1e-9 and y < FR.Y_FB:
            if abs(a - FR.X_LO2) < 1e-9: out.append((a, yf)); continue  # the step's inner corner
            yy = yf + 0.001 * k; k += 1; out.append((float(np.interp(yy, side[:, 1], side[:, 0])), yy)); continue
        out.append((a, y))
    return np.array(out)


def lamp_housing_c15():
    """FR.lamp_housing with the C15 section and the front face LAMP_RECESS behind the hood front face"""
    zc = FR.PLATE_Z0 + (FR.Y_LB - FR.GAP - FR.PLATE_Y0) / FR.PLATE_SLOPE
    zs = np.unique(np.concatenate([np.linspace(FR.Z_F + LAMP_RECESS, FR.Z_LR, 31), [zc]]))
    rings = [np.c_[-P[:, 0], P[:, 1], np.full(len(P), z)] for z, P in ((z, lamp_section_c15(z)) for z in zs)]
    m = K.loft_rings(rings)
    return K.finish(m.vertices, m.faces, crease_deg=30.0)


def body_side(parts, extra=()):
    """|x| of the body side, cast from outside the left side toward the centre, over the body panels (+ extra parts)"""
    names = [n for n in parts if n.startswith(('body_', 'fender_top_L', 'door_')) or n in extra]
    M, rc = caster(parts, names)
    def f(y, z):
        loc, idx, _ = rc.intersects_location([[-2.0, y, z]], [[1, 0, 0]], multiple_hits=False)
        return float(abs(loc[0][0])) if len(loc) else None
    return f


def filled(f, default):
    """body side lookup with gaps (arch opening, misses) filled from the nearest good hit along the call order"""
    last = [default]
    def g(y, z):
        v = f(y, z)
        if v is None or v > 1.3 or v < 0.85: return last[0]
        last[0] = v; return v
    return g


def main(src, dst, rep, params=None):
    prm = dict(PARAMS); prm.update(json.load(open(params)) if params else {})
    parts, scene = geom.load(src); log = {'params': prm}; rows = log.setdefault('c15', {})
    mat = dict(paint=parts['hood_0'].mesh.visual.material, mesh=parts['hood_scoop_mesh'].mesh.visual.material, tyre=parts['wheel_FL_0'].mesh.visual.material, trim=parts['grille_0'].mesh.visual.material,
               chrome=parts['grille_10'].mesh.visual.material, powder=parts['bumper_F_0'].mesh.visual.material,
               satin=parts['step_L_d3fd6a'].mesh.visual.material,
               wheel=pbr('wheel_black_gloss', (14, 14, 15), 0.6, 0.28) if prm['wheel_style'] == 'black_multispoke'
               else parts['wheel_FL_1'].mesh.visual.material,
               oval=pbr('ford_oval_blue', (16, 38, 120), 0.3, 0.2), tread=parts['step_L_cc120f'].mesh.visual.material)
    side = body_side(parts)

    # ---- delete what is replaced ------------------------------------------------------------------------------
    RP.remove(parts, sorted(n for n in parts if n.startswith('wheel_')), log, 'C14 wheels and tyres (game parts), replaced by curve-built tyres and wheels (items 5, 8)')
    RP.remove(parts, sorted(n for n in parts if n.startswith('grille_')), log, 'C14 grille, bars, oval and shroud (game parts), replaced by the C15 extruded grille (item 2)')
    RP.remove(parts, sorted(n for n in parts if n.startswith('bumper_F')), log, 'C14 front bumper slab, upstands and hoop (game parts), replaced by the C15 plate bumper and hoop (item 7)')
    RP.remove(parts, sorted(n for n in parts if n.startswith('step_')), log, 'C14 running boards (game parts), replaced by C15 step bars (item 9)')
    RP.remove(parts, sorted(n for n in parts if n.startswith('flare_F')), log, 'C14 front flares (game parts), replaced by C15 pocket flares (item 6)')
    RP.remove(parts, ['badges_47c197'], log, 'C14 fender badge plates and door badges (game parts), replaced by extruded C15 badges (item 10)')
    RP.remove(parts, sorted(n for n in parts if n.startswith('lamp_mount_')), log, 'C14 lamp mount pins, rebuilt against the new grille')
    RP.remove(parts, sorted(n for n in parts if n.startswith(('hood_0', 'hood_scoop', 'hood_vent_'))), log,
              'C14 hood with straight louvres and dome scoop, replaced by the same extruded section with angled louvres and a low rectangular scoop (item 1)')
    fa = P.FLARE['front']
    def arch_open(C):
        r = np.hypot(C[:, 2] - fa['zc'], C[:, 1] - fa['yc'])
        return (np.abs(C[:, 0]) > 0.80) & (r < fa['r_in'] - 0.004) & (C[:, 1] > -0.1) & (np.abs(C[:, 2] - fa['zc']) < 0.62)
    for n in [n for n in parts if n.startswith('body_')]:
        before = RP.small_pieces(parts, n)
        RP.purge(parts, n, arch_open, log, 'body inside the raised front arch (the arch edge in the photo is higher than the C14 body arch; item 6)',
                 cuts=(lambda V: np.where(np.abs(V[:, 0]) > 0.80, np.hypot(V[:, 2] - fa['zc'], V[:, 1] - fa['yc']) - (fa['r_in'] - 0.004), 1.0),))
        RP.drop_fragments(parts, n, log, 'fragment left by the C15 arch purge', before=before)
    old_fender_letters = lambda C: (np.abs(C[:, 0]) > 0.98) & (C[:, 1] > 0.69) & (C[:, 1] < 0.72) & (C[:, 2] > 0.30) & (C[:, 2] < 0.42)
    RP.purge(parts, 'badges_39df7a', old_fender_letters, log, 'old low F-350 fender letters, replaced by the C15 fender badge at the photo position (item 10)')

    # ---- hood (C14 section, C15 inserts) ---------------------------------------------------------------------
    hood = FR.build_hood(rows.setdefault('hood', {}))
    FR.add(parts, 'hood_0', hood, mat['paint'])
    sb, sm = FR.scoop(); FR.add(parts, 'hood_scoop', sb, mat['paint']); FR.add(parts, 'hood_scoop_mesh', sm, mat['mesh'])
    for i, b, m in FR.louvres():
        FR.add(parts, f'hood_vent_L{i}', b, mat['paint']); FR.add(parts, f'hood_vent_L{i}_mesh', m, mat['mesh'])
        FR.add(parts, f'hood_vent_R{i}', K.mirror_x(b), mat['paint']); FR.add(parts, f'hood_vent_R{i}_mesh', K.mirror_x(m), mat['mesh'])
    rows['louvres'] = dict(LV, layout=louvre_layout()[2]); rows['scoop'] = SC

    # ---- wheels and tyres -------------------------------------------------------------------------------------
    R, W, rr, Wr = prm['tyre_R'], prm['tyre_W'], prm['rim_r'], prm['rim_W']
    ty = P.tyre(R, W, rr); wh = P.wheel(rr, Wr); dual_in = P.wheel(rr, Wr, inner_dual=True)
    wh_c = wh.copy(); wh_c.apply_translation([Wr / 2, 0, 0])            # outer lip flush with the tyre's outer face
    di_c = dual_in.copy(); di_c.apply_translation([Wr / 2, 0, 0])
    fx, ox, ix, rz = prm['front_x'], prm['rear_out_x'], prm['rear_in_x'], prm['rear_z']
    for s, sg in (('L', -1), ('R', 1)):
        put(parts, f'wheel_F{s}_0', P.place(ty, [sg * fx, 0, 0], sg), mat['tyre'])
        put(parts, f'wheel_F{s}_1', P.place(wh_c, [sg * fx, 0, 0], sg), mat['wheel'])
        put(parts, f'wheel_R{s}_0', P.place(ty, [sg * ox, 0, rz], sg), mat['tyre'])
        put(parts, f'wheel_R{s}_1', P.place(wh_c, [sg * ox, 0, rz], sg), mat['wheel'])
        put(parts, f'wheel_R{s}_2', P.place(ty, [sg * ix, 0, rz], -sg), mat['tyre'])
        put(parts, f'wheel_R{s}_3', P.place(di_c, [sg * ix, 0, rz], -sg), mat['wheel'])
    rows['wheels'] = dict(tyre_R=R, tyre_W=W, rim_r=rr, tread='all-terrain, 36 pitches, 13 mm deep', wheel=prm['wheel_style'],
                          faces_tyre=int(len(ty.faces)), faces_wheel=int(len(wh.faces)))

    # ---- grille -----------------------------------------------------------------------------------------------
    g = P.grille()
    names = dict(frame=('grille_0', 'trim'), insert=('grille_1', 'trim'), bar0=('grille_2', 'trim'), bar1=('grille_3', 'trim'),
                 letters=('badge__script__grille_4', 'trim'), oval_rim=('badge__emblem__grille_5', 'chrome'),
                 oval_face=('badge__emblem__grille_6', 'oval'), oval_script=('badge__script__grille_7', 'chrome'))
    for k, (n, mk) in names.items(): put(parts, n, g[k], mat[mk])
    rows['grille'] = {n: k for k, (n, _) in names.items()} | dict(top_y=P.G['top'], half_width=P.G['half_w'], face_z=P.G['z_face'])

    # ---- headlamps: the C14 housing and front parts, recessed under the hood front edge (item 3) ----------------
    lmat = {i: parts[f'light_head_L_{i}'].mesh.visual.material for i in range(10)}
    RP.remove(parts, sorted(n for n in parts if n.startswith('light_head_')), log,
              f'C14 headlamps (front flush with the hood front edge), rebuilt {1000 * LAMP_RECESS:.0f} mm further back under the hood (item 3)')
    z_hood = FR.Z_F; lamp = {0: lamp_housing_c15()}
    FR.Z_F = z_hood + LAMP_RECESS                                      # lamp_details places the lens parts on Z_F only
    try:
        det = FR.lamp_details()
    finally:
        FR.Z_F = z_hood
    for i, k in enumerate(('lens', 'proj_ring0', 'proj_lens0', 'proj_ring1', 'proj_lens1', 'drl_inner', 'drl_top', 'drl_bottom', 'amber'), 1):
        lamp[i] = det[k]
    for i, m in lamp.items():
        FR.add(parts, f'light_head_L_{i}', m, lmat[i]); FR.add(parts, f'light_head_R_{i}', K.mirror_x(m), lmat[i])
    rows['headlamps'] = dict(front_z=round(z_hood + LAMP_RECESS, 4), hood_front_z=z_hood, recess_m=LAMP_RECESS,
                             why='photo: the grille surround side shows 110 px between the lamp and the grille face; flush lamps showed 75 px '
                                 'and put the lamp inner edge 44 px inboard of the photo')

    # ---- lamp mounts (lamp <-> body plate, lamp <-> grille frame) ------------------------------------------------
    rows['lamp_mounts'] = {}
    zl = FR.Z_F + LAMP_RECESS                                              # the grille pin moves back with the lamp front
    FR.PIN_JOBS = (FR.PIN_JOBS[0], ('grille_0', ((0.59, 0.45, zl - 0.025), (0.62, 0.75, zl + 0.020)), (0.60, 0.60, zl)))
    for s in 'LR':
        pm, plog = FR.lamp_mounts(parts, s); rows['lamp_mounts'].update(plog)
        FR.add(parts, f'lamp_mount_{s}', pm, mat['satin'])

    # ---- bumper and hoop --------------------------------------------------------------------------------------
    put(parts, 'bumper_F_0', P.bumper(), mat['powder'])
    put(parts, 'bumper_F_hoop', P.hoop(), mat['powder'])
    br, blog = bumper_mounts(parts); rows['bumper_mounts'] = blog
    put(parts, 'bumper_F_mount', br, mat['powder'])
    rows['bumper'] = P.B

    # ---- running boards ---------------------------------------------------------------------------------------
    under = rocker_y(parts)
    sb, tr = P.step_bar(under)
    put(parts, 'step_L', sb, mat['satin']); put(parts, 'step_L_tread', tr, mat['tread'])
    sbr, trr = P.step_bar(rocker_y(parts, sign=1))
    put(parts, 'step_R', K.mirror_x(sbr), mat['satin']); put(parts, 'step_R_tread', K.mirror_x(trr), mat['tread'])
    rows['steps'] = P.STEP

    # ---- pocket flares ----------------------------------------------------------------------------------------
    fside = filled(side, 1.0)                                          # the lamp's outer bottom steps up over the flare (lamp_section_c15)
    for key, tag in (('front', 'F'),):
        fl, bolts = P.flare_left(P.FLARE[key], fside)
        put(parts, f'flare_{tag}L', fl, mat['trim']); put(parts, f'flare_{tag}L_bolts', bolts, mat['satin'])
        put(parts, f'flare_{tag}R', K.mirror_x(fl), mat['trim']); put(parts, f'flare_{tag}R_bolts', K.mirror_x(bolts), mat['satin'])
    rows['flares'] = P.FLARE
    ax_out = np.median([fside(fa['yc'] + 0.66 * np.cos(np.radians(a)), fa['zc'] + 0.66 * np.sin(np.radians(a))) for a in range(-40, 50, 10)])
    li = P.arch_liner_left(fa, ax_out, a_lim=(-42.0, 58.0))             # front end stops 6 mm short of the lamp's rear face
    put(parts, 'arch_liner_FL', li, mat['trim']); put(parts, 'arch_liner_FR', K.mirror_x(li), mat['trim'])
    rows['front_arch_liner'] = dict(radius=fa['r_in'] + 0.006, x_from=0.74, x_to=round(float(ax_out) - 0.004, 4))
    rb = rear_flare_bolts(parts)
    for s_, m_ in rb.items(): put(parts, f'flare_R{s_}_bolts', m_, mat['satin'])
    for s_ in 'LR':
        old = parts[f'flare_R{s_}'].mesh; m_ = old.copy(); m_.visual = trimesh.visual.TextureVisuals(material=mat['trim'])
        m_.metadata.update(old.metadata); parts[f'flare_R{s_}'].set_mesh(m_)
    log.setdefault('modified', []).append(dict(part='flare_RL/RR', what='C13 curve-swept rear flares kept; finish changed from gloss paint to the textured black of the pocket flares, pocket bolts added (flare_R?_bolts)'))

    # ---- badges -----------------------------------------------------------------------------------------------
    for s_, sg in (('L', -1), ('R', 1)):
        on = panel_x(parts, sg)
        fy, fz = 0.8678, 0.5253                                             # G3 fender_badge_text_centre (two views)
        put(parts, f'badge__script__badges_c15_fender_{s_}', P.side_text('F-350', 0.042, (fy, fz), on, side=sg), mat['chrome'])
        py, pz = 0.5274, 0.8118                                             # G3 powerstroke_badge_centre (two views)
        put(parts, f'badge__emblem__badges_c15_door_{s_}', P.round_badge((py, pz), on(py, pz), side=sg), mat['chrome'])
    rows['badges'] = dict(fender_text='F-350', fender_centre_yz=[0.8678, 0.5253], door_disc_centre_yz=[0.5274, 0.8118],
                          source='G3 landmarks fender_badge_text_centre, powerstroke_badge_centre (two views)')

    geom.save(parts, scene, dst)
    log['added'] = sorted(n for n, p in parts.items() if p.mesh.metadata.get('source') == 'curve' and
                          n.startswith(('hood_0', 'hood_scoop', 'hood_vent_', 'light_head_', 'wheel_', 'grille_', 'bumper_F', 'step_', 'flare_', 'lamp_mount_', 'badges_c15', 'badge__', 'arch_liner_F')))
    json.dump(dict(base=src, log=log), open(rep, 'w'), indent=1, default=float)
    print(json.dumps({k: v for k, v in log.items() if k != 'removed'}, default=float)[:2500])


def panel_x(parts, sign):
    """|x| of the outer panel (fender top, body, doors) on one side, cast from outside toward the centre"""
    names = [n for n in parts if n.startswith(('body_', 'fender_top_', 'door_skin', 'door_frame'))]
    M, rc = caster(parts, names)
    def f(y, z):
        loc, _, _ = rc.intersects_location([[sign * 2.0, y, z]], [[-sign, 0, 0]], multiple_hits=False)
        return float(abs(loc[0][0])) if len(loc) else 1.0
    return f


def rear_flare_bolts(parts, n=9):
    """bolt heads round the rear flares: rays from outside at the flare's mid band hit its outer face"""
    out = {}
    for s, sg in (('L', -1), ('R', 1)):
        F = parts[f'flare_R{s}'].welded; rc = trimesh.ray.ray_triangle.RayMeshIntersector(F)
        lo, hi = F.bounds; zc = (lo[2] + hi[2]) / 2; az = (hi[2] - lo[2]) / 2 * 0.90; by = hi[1] * 0.93
        bolts = []
        for ph in np.radians(np.linspace(-62, 62, n)):
            y, z = by * np.cos(ph), zc + az * np.sin(ph)
            loc, _, _ = rc.intersects_location([[sg * 2.0, y, z]], [[-sg, 0, 0]], multiple_hits=False)
            if not len(loc): continue
            x = loc[0][0]
            bolts.append(trimesh.creation.cylinder(radius=0.0085, segment=[[x - sg * 0.004, y, z], [x + sg * 0.006, y, z]], sections=10))
        out[s] = K.union(bolts)
    return out


def rocker_y(parts, sign=-1):
    """y of the body underside above the running board (cast up from below at the bracket |x|)"""
    names = [n for n in parts if n.startswith('body_3cd43a')]
    M, rc = caster(parts, names)
    def f(z):
        x = sign * (P.STEP['x_in'] + 0.02)
        loc, _, _ = rc.intersects_location([[x, -0.3, z]], [[0, 1, 0]], multiple_hits=False)
        return float(loc[0][1]) if len(loc) else P.STEP['body_y']
    return f


def bumper_mounts(parts):
    """two square tubes from the bumper's back plate straight back (+z) into the nearest body panel; one height and one
    length for both sides (mirrored), long enough to reach the body on both (the C13 body is not exactly symmetric)"""
    names = [n for n in parts if n.startswith('body_')]
    M, rc = caster(parts, names)
    zb = P.bumper_station(0.52)[3] - 0.015; best = None
    for y in np.linspace(0.18, 0.40, 12):
        hits = [rc.intersects_location([[x, y, zb]], [[0, 0, 1]], multiple_hits=False)[0] for x in (-0.52, 0.52)]
        if all(len(h) for h in hits):
            z1 = max(h[0][2] for h in hits)
            if best is None or z1 < best[1]: best = (y, z1, [round(float(h[0][2]), 4) for h in hits])
    if best is None: raise RuntimeError('no body panel behind the bumper on both sides')
    y, z1, both = best; z1 += 0.002
    box = trimesh.creation.box(extents=[0.06, 0.06, z1 - zb + 0.01], transform=trimesh.transformations.translation_matrix([0.52, y, (zb - 0.01 + z1) / 2]))
    log = dict(y=round(float(y), 3), from_z=round(zb, 3), to_z=round(float(z1), 3), body_hit_z_L_R=both)
    return K.union([box, K.mirror_x(box)]), log


if __name__ == '__main__':
    main(*sys.argv[1:5])
