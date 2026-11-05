"""Approach C: F-350 (owner truck, Nov 2024 configuration) = the clean game body warped to photo proportions
(approach B) + new hard-surface front fascia, bumper, bull bar and dually wheels built from the photo landmarks.
Record frame: x+ passenger, y up (0 = front hub), z+ rear (0 = front axle), metres.
usage: python f350_c.py WARPED_BASE.glb OUT.glb [DIMS_OUT.json]
Every dimension below names its evidence: M = marked in two photos (G3 record), M1 = one photo, P = published 2013
spec, I = inferred from proportion or a photo look, not measured."""
import sys, json, numpy as np, trimesh
import os
import parts as P
BLOCKS = int(os.environ.get('BLOCKS', '56'))   # tread blocks per row (0 = grooved tyre for the game LOD)

D = {  # value, evidence
 'tyre_r': (0.405, 'M photo A tyre top/bottom'), 'tyre_w': (0.245, 'P LT245/75R17 class'), 'rim_r': (0.216, 'P 17 in DRW'),
 'front_axle_z': (0.0, 'M frame origin'), 'rear_axle_z': (4.379, 'P 172.4 in wheelbase'),
 'front_tyre_x': (0.95, 'I under the measured flare (x 1.16) and the photo wheel face'),
 'rear_outer_x': (1.05, 'I published 2437 mm width over the rear fenders'), 'rear_inner_x': (0.775, 'I dual spacing'),
 'grille_hw': (0.60, 'M1 grille corner x 0.574 + surround'), 'grille_y': ((0.385, 0.80), 'M1 grille corners 0.40/0.78, hood edge 0.806'),
 'grille_z': (-0.80, 'M1 grille opening z -0.787/-0.804'),
 'oval': ((0.0, 0.584, -0.835), 'M1 Ford oval centre'),
 'lamp_inner': ((0.625, 0.48, 0.775, -0.79), 'I x beside the grille surround; z of the grille plane'),
 'lamp_outer': ((1.000, 0.4645, 0.757, -0.60), 'M headlamp outer top/bottom (x 1.037 +/- 0.056 marked; set flush with the fender side, 1.00, 0.7 sigma, so the lamp corner no longer stands 4 cm proud)'),
 'bumper_top': (0.479, 'M bumper top front corner'), 'bumper_bottom': (0.148, 'M1 bumper bottom corner'),
 'bumper_corner': ((1.165, -0.70), 'M bumper front corner x, z'), 'bumper_rear_end': ((1.0225, 0.414, -0.371), 'M'),
 'bullbar_top': ((0.3085, 0.466, -1.049), 'M bull-bar top corner'),
}
V = lambda k: D[k][0]


def mat(name, rgb, metal, rough, emit=None, alpha=1.0):
    return trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=[*rgb, alpha], metallicFactor=metal, roughnessFactor=rough,
                                               emissiveFactor=emit, alphaMode='BLEND' if alpha < 1 else None)


MAT = dict(projlens=mat('projector_lens', (0.04, 0.045, 0.05), 0.2, 0.05), trim=mat('trim_black_textured', (0.03, 0.03, 0.032), 0.0, 0.85), chrome=mat('chrome', (0.8, 0.8, 0.82), 1.0, 0.08),
           steel=mat('wheel_steel_silver', (0.62, 0.63, 0.65), 0.9, 0.35), rubber=mat('rubber_tyre', (0.025, 0.025, 0.025), 0.0, 0.92),
           mesh=mat('grille_mesh_black', (0.012, 0.012, 0.013), 0.3, 0.6), blue=mat('emblem_blue', (0.03, 0.08, 0.40), 0.5, 0.15),
           lamp=mat('headlamp_housing_smoked', (0.02, 0.02, 0.025), 0.9, 0.15), lens=mat('lens_clear', (0.7, 0.72, 0.75), 0.0, 0.03, alpha=0.25),
           drl=mat('led_drl', (0.95, 0.97, 1.0), 0.0, 0.2, emit=[0.9, 0.95, 1.0]), amber=mat('lens_amber', (1.0, 0.5, 0.04), 0.0, 0.15, emit=[0.5, 0.25, 0.02]),
           powder=mat('bumper_powdercoat', (0.035, 0.035, 0.037), 0.1, 0.7))


def paint(m, k):
    m = m.copy(); m.visual = trimesh.visual.TextureVisuals(material=MAT[k]); return m


def grille():
    hw = V('grille_hw'); y0, y1 = V('grille_y'); z = V('grille_z'); out = []
    outer = P.rounded_rect(hw, y0, y1, 0.07); inner = P.rounded_rect(hw - 0.07, y0 + 0.04, y1 - 0.085, 0.035)
    out.append(paint(P.ring_xy(outer, inner, z, z + 0.10), 'trim'))
    yi0, yi1 = y0 + 0.04, y1 - 0.085; hb = hw - 0.07
    for yc, hh in ((0.59, 0.045), (0.47, 0.03)):        # two horizontal bars, the upper one carries the oval
        out.append(paint(P.chamfer_box([-hb, yc - hh, z - 0.012], [hb, yc + hh, z + 0.06], 0.012), 'trim'))
    for x in np.linspace(-hb, hb, 7)[1:-1]:             # vertical dividers behind the bars
        out.append(paint(P.chamfer_box([x - 0.012, yi0, z + 0.015], [x + 0.012, yi1, z + 0.07], 0.004), 'trim'))
    out.append(paint(P.extrude_xy(inner, z + 0.07, z + 0.08), 'mesh'))
    ox, oy, oz = V('oval')
    e = trimesh.creation.icosphere(3, 1.0); e.apply_scale([0.115, 0.062, 0.022]); e.apply_translation([ox, oy, oz])
    out.append(paint(e, 'blue'))
    rim = trimesh.creation.torus(1.0, 0.07, major_sections=64, minor_sections=10)
    rim.apply_scale([0.118, 0.065, 0.12]); rim.apply_translation([ox, oy, oz + 0.004]); out.append(paint(rim, 'chrome'))
    return out


def lamp_face_z(ax):
    """z of the headlamp front face at |x| = ax (inner edge at the grille plane, sweeping back to the outer marks)"""
    xi, _, _, zi = V('lamp_inner'); xo, _, _, zo = V('lamp_outer'); t = np.clip((ax - xi) / (xo - xi), 0, 1)
    return zi + (zo - zi) * t ** 1.4


def headlamp(side):
    """curved lens patch (bulges 2.5 cm, rolls back at the edges) on a housing that stays inside the fender"""
    xi, yi0, yi1, zi = V('lamp_inner'); xo, yo0, yo1, zo = V('lamp_outer')
    def face(u, v, bulge=0.025):
        x = xi + u * (xo - xi); ylo = yi0 + u * (yo0 - yi0) + 0.01 * np.sin(np.pi * u); yhi = yi1 + u * (yo1 - yi1) + 0.02 * np.sin(np.pi * u)
        y = ylo + v * (yhi - ylo); z = lamp_face_z(x) - bulge * np.sin(np.pi * u) ** 0.5 * np.sin(np.pi * v) ** 0.5
        return np.array([x, y, z])
    U, Vv = np.linspace(0, 1, 14), np.linspace(0, 1, 9)
    front = np.array([face(u, v) for u in U for v in Vv])
    back = np.array([[min(p[0], 0.95), p[1], lamp_face_z(min(p[0], 0.95)) + 0.14] for p in front])   # housing tucks inside the fender side (x 0.97-1.00)
    house = P.hull(np.r_[np.array([face(u, v, 0.0) for u in U for v in Vv]) + [0, 0, 0.004], back])
    lens = P.hull(np.r_[front, np.array([face(u, v, 0.0) for u in U for v in Vv]) + [0, 0, 0.002]])
    parts = [paint(house, 'lamp'), paint(lens, 'lens')]
    for u, v in ((0.33, 0.70), (0.33, 0.26)):          # two projector bowls behind the lens
        p = face(u, v, 0.0); c = trimesh.creation.cylinder(radius=0.045, height=0.03, sections=32); c.apply_translation(p + [0, 0, 0.012]); parts.append(paint(c, 'chrome'))
    a, b = face(0.08, 0.47, 0.0), face(0.62, 0.47, 0.0)   # DRL light bar
    parts.append(paint(P.hull([a + [0, -0.008, 0.002], a + [0, 0.008, 0.002], b + [0, -0.008, 0.002], b + [0, 0.008, 0.002], a + [0, 0, 0.012], b + [0, 0, 0.012]]), 'drl'))
    am = np.array([face(u, v, 0.0) for u in (0.80, 0.97) for v in (0.25, 0.9)]) + [0, 0, 0.003]
    parts.append(paint(P.hull(np.r_[am, am + [0, 0, 0.01]]), 'amber'))
    if side < 0:
        for p in parts: p.apply_transform(np.diag([-1, 1, 1, 1]))
    return parts


HERE = os.path.dirname(os.path.abspath(__file__))
C5 = os.environ.get('C5', '1') == '1'     # C5 = Cleaned + photo-traced headlamps/bumper + shell seat; C5=0 rebuilds Cleaned exactly
TRACE = json.load(open(os.path.join(HERE, '..', '..', 'evidence', 'f350_correction', 'c5', 'trace.json')))['points']
REC = json.load(open(os.path.join(HERE, '..', '..', 'evidence', 'whole_truck_g3', 'f350_object_g3.json')))['points']
TP = lambda k: np.array(TRACE[k]['xyz_m'], float)
RP = lambda k: np.array(REC[k]['xyz_m'], float)


def shut_line(t):
    """lamp top / hood-fender shut line: from the hood's front corner on the lamp (M) to the crease at the lamp's rear (M)"""
    a, b = RP('hood_front_corner_bottom'), RP('crease_at_headlamp_rear'); return a + np.clip(t, 0, 1) * (b - a)


def lamp_skin(nf=None, nw=None, nv=None):
    """outer lens skin of the passenger headlamp, entirely from photo-traced points (evidence/f350_correction/c5/trace.json):
    face = inner edge (M1 on the face plane) to the outer corner of the C light guide (M, A+B triangulated);
    side wrap = outer corner back to the rear edge where the fender rolls in (M1, photo B on the wrap plane);
    top = the shut line under the hood/fender (two M marks). Rows run bottom -> face top -> shut line (smoked cap)."""
    lo = os.environ.get('LAMP_LO') == '1'
    nf = nf or (6 if lo else 10); nw = nw or (4 if lo else 7); nv = nv or (7 if lo else 12)
    IB, HBO = TP('lamp_inner_bottom'), TP('lamp_housing_bottom_outer'); FTI, CT = TP('face_top_inner'), TP('lamp_corner_top')
    RE = TP('wrap_rear_edge')[::-1]                         # bottom -> top, ends at the crease
    tc = (CT[0] - shut_line(0)[0]) / (shut_line(1)[0] - shut_line(0)[0])
    kv = 0.78                                               # share of the rows on the face (rest = cap)
    def col(b, k, t):
        out = []
        for v in np.linspace(0, 1, nv):
            out.append(b + (k - b) * v / kv if v <= kv else k + (t - k) * (v - kv) / (1 - kv))
        return np.array(out)
    cols = [col(IB + (HBO - IB) * u, FTI + (CT - FTI) * u, shut_line(u * tc)) for u in np.linspace(0, 1, nf + 1)]
    front = cols[-1]; ry = RE[:, 1]
    rear = np.array([[np.interp(y, ry, RE[:, 0]), y, np.interp(y, ry, RE[:, 2])] for y in np.clip(front[:, 1], ry[0], ry[-1])])
    rear[-1] = RE[-1]
    for s in np.linspace(0, 1, nw + 1)[1:]:
        cols.append(front + (rear - front) * s)
    G = np.array(cols)                                      # (columns, rows, 3)
    c = nf                                                  # round the face/wrap corner a little (photo: the lens wraps, no sharp box edge)
    for _ in range(2):
        G[c - 1:c + 2] = (G[c - 2:c + 1] + 2 * G[c - 1:c + 2] + G[c:c + 3]) / 4 if c + 3 <= len(G) else G[c - 1:c + 2]
    return G


def grid_normals(G, centre):
    du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); n = np.cross(du, dv)
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
    flip = np.sum(n * (G - centre), axis=2) < 0; n[flip] *= -1
    return n


LAMP_CENTRE = np.array([0.78, 0.60, -0.42])


def headlamp_c5(side):
    """aftermarket projector headlamp fitted to the photo-traced opening (no box). Lens = outer skin; internals sit
    behind it at the positions photo A shows them (C light guide, upper projector, LED bar with fins, lower
    reflector, two tabs) and the amber marker where both photos put it. Depth of the internals behind the lens is
    UNRESOLVED (not visible in either photo): set to 8-22 mm."""
    G = lamp_skin(); N = grid_normals(G, LAMP_CENTRE); parts = []
    parts.append(paint(P.slab(G, G - N * 0.003), 'lens'))                                   # 3 mm clear/smoked lens skin
    back = G - N * 0.025; deep = G - N * 0.13; deep[..., 1] = np.minimum(deep[..., 1], 0.74)   # stays under the fender tops
    parts.append(paint(P.hull(np.r_[back.reshape(-1, 3), deep.reshape(-1, 3)]), 'lamp'))  # smoked housing 25 mm behind the lens
    nf = np.cross(TP('lamp_corner_top') - TP('lamp_inner_bottom'), TP('lamp_corner_bottom') - TP('lamp_inner_bottom'))
    nf /= np.linalg.norm(nf); nf = nf if nf[2] < 0 else -nf                               # face normal (outward, forward)
    lo = os.environ.get('LAMP_LO') == '1'
    def quad(k, d0, d1, nu=2, nvv=2, dome=0.0):
        a, b, c, d = TP(k)
        U, W = np.linspace(0, 1, nu), np.linspace(0, 1, nvv)
        P0 = np.array([[a + (b - a) * u + ((d + (c - d) * u) - (a + (b - a) * u)) * w for w in W] for u in U])
        bump = np.array([[np.sin(np.pi * u) * np.sin(np.pi * w) for w in W] for u in U])[..., None] * dome
        return P.slab(P0 + nf * (d1 + bump), P0 + nf * d0)
    parts.append(paint(P.tube(TP('c_guide') - nf * 0.010, 0.0065, sections=8 if lo else 12, smooth=1 if lo else 2), 'drl'))
    cpt, rim1, rim2 = TP('projector'); r = 0.5 * (np.linalg.norm(rim1 - cpt) + np.linalg.norm(rim2 - cpt))
    R = trimesh.geometry.align_vectors([0, 0, 1], nf)
    ring = trimesh.creation.torus(r, 0.0045, major_sections=24 if lo else 40, minor_sections=6 if lo else 10); ring.apply_transform(R); ring.apply_translation(cpt - nf * 0.016)
    lensp = trimesh.creation.icosphere(2 if lo else 3, 1.0); lensp.apply_scale([r * 0.85, r * 0.85, 0.009]); lensp.apply_transform(R); lensp.apply_translation(cpt - nf * 0.018)
    parts += [paint(ring, 'chrome'), paint(lensp, 'projlens')]
    parts.append(paint(quad('led_bar', -0.022, -0.014, 6, 2), 'drl'))
    a, b, c, d = TP('led_bar')                                                              # chrome fins across the bar (photo A: 13)
    for u in np.linspace(0.04, 0.96, 13):
        top, bot = a + (b - a) * u, d + (c - d) * u; w = (b - a) * 0.012
        q = [top - w, top + w, bot - w + (b - a) * 0.02, bot + w + (b - a) * 0.02]
        parts.append(paint(P.hull(np.r_[[p - nf * 0.020 for p in q], [p - nf * 0.012 for p in q]]), 'chrome'))
    parts.append(paint(quad('reflector', -0.022, -0.016, 3, 4, dome=0.004), 'chrome'))
    parts.append(paint(quad('tab_upper', -0.022, -0.018), 'chrome'))
    parts.append(paint(quad('tab_lower', -0.022, -0.018), 'chrome'))
    am = TP('amber_B'); na = np.array([1.0, 0, 0])                                          # amber marker on the wrap, behind the lens
    parts.append(paint(P.slab(np.array([[am[0], am[3]], [am[1], am[2]]]) - na * 0.010, np.array([[am[0], am[3]], [am[1], am[2]]]) - na * 0.016), 'amber'))
    if side < 0:
        for q in parts: q.apply_transform(np.diag([-1, 1, 1, 1]))
    return parts


def lamp_bezel(side):
    """black grille-surround side wall between the grille ring (outer x 0.60, back face z -0.70) and the lamp's inner
    edge (M1 photo A on the face plane, x 0.68-0.70, z -0.68/-0.70). Photo A sees it as the wide black band between
    the lamp and the grille opening; photo B as the narrow wall beside the lamp."""
    E = TP('face_inner_edge'); ys = np.linspace(E[-1][1], E[0][1], 6)
    inner = np.array([[np.interp(y, E[::-1, 1], E[::-1, 0]), y, np.interp(y, E[::-1, 1], E[::-1, 2])] for y in ys])
    outer = np.array([[0.598, y, -0.70] for y in ys])
    top = np.array([outer, inner + [0.004, 0, 0]]); bot = top + [0, 0, 0.012]
    m = P.slab(top, bot)
    if side < 0: m.apply_transform(np.diag([-1, 1, 1, 1]))
    return paint(m, 'trim')


def mirror(side):
    """tow mirror: head from the four mirror-head marks (front/rear x top/bottom), two arms to the door"""
    xt, xb = 1.27, 1.314; F = [(xt, 1.158, 0.8065), (xb, 0.890, 0.634)]; Rr = [(xt, 1.164, 1.0115), (xb, 0.879, 0.995)]
    outer = np.array([F[0], F[1], Rr[0], Rr[1]]); inner = outer - [0.13, 0, 0]
    head = P.hull(np.r_[outer, inner]); out = [paint(head, 'trim')]
    g = np.array([[xt - 0.005, 1.14, 1.016], [xb - 0.005, 0.90, 1.0], [xt - 0.11, 1.14, 1.016], [xb - 0.11, 0.90, 1.0]])
    out.append(paint(P.hull(np.r_[g, g + [0, 0, 0.006]]), 'chrome'))   # mirror glass faces rearward
    for y0, y1 in ((0.98, 1.08), (0.80, 0.86)):
        out.append(paint(P.tube([[0.99, y0, 0.86], [1.08, y0 + 0.01, 0.85], [1.16, y1, 0.84]], 0.016, smooth=2), 'trim'))
    if side < 0:
        for p in out: p.apply_transform(np.diag([-1, 1, 1, 1]))
    return out


def bumper():
    yt, yb = V('bumper_top'), V('bumper_bottom'); cx, cz = V('bumper_corner'); rx, ry, rz = V('bumper_rear_end')
    yc = 0.36   # centre section top sits below the wing corners (photo A: the hoop rises above it)
    centre = P.hull([[-0.70, yc, -0.80], [0.70, yc, -0.80], [-0.70, yc, -0.60], [0.70, yc, -0.60], [-0.62, yb, -0.70], [0.62, yb, -0.70],
                     [-0.62, yb, -0.58], [0.62, yb, -0.58], [-0.70, yb + 0.12, -0.83], [0.70, yb + 0.12, -0.83]])
    out = [paint(centre, 'powder')]
    for s in (1, -1):
        w = P.hull([[s * 0.68, yc + 0.02, -0.80], [s * cx, yt - 0.01, cz], [s * rx, ry, rz], [s * (rx - 0.05), ry, rz + 0.02],
                    [s * 0.68, yb + 0.06, -0.72], [s * (cx - 0.02), yb + 0.13, cz + 0.02], [s * rx, yb + 0.20, rz],
                    [s * 0.68, yt, -0.62], [s * (rx - 0.12), yt - 0.02, rz]])
        out.append(paint(w, 'powder'))
    skid = P.hull([[-0.42, yb + 0.05, -0.84], [0.42, yb + 0.05, -0.84], [-0.3, yb - 0.05, -0.74], [0.3, yb - 0.05, -0.74],
                   [-0.42, yb + 0.16, -0.86], [0.42, yb + 0.16, -0.86], [-0.3, yb - 0.05, -0.62], [0.3, yb - 0.05, -0.62]])
    out.append(paint(skid, 'powder'))
    bx, by, bz = V('bullbar_top')
    path = [[-0.52, yc - 0.02, -0.80], [-0.45, yc + 0.02, -0.93], [-bx - 0.04, by, -1.03], [-bx + 0.06, by + 0.005, -bz * -1 - 0.0],
            [bx - 0.06, by + 0.005, bz], [bx + 0.04, by, -1.03], [0.45, yc + 0.02, -0.93], [0.52, yc - 0.02, -0.80]]
    path[3] = [-bx + 0.06, by + 0.005, bz]
    out.append(paint(P.tube(path, 0.03), 'powder'))
    return out


END_BOX = 'hull'


def end_box_loft(TFC, BC, RE_, WB, inner_x=0.975, set_back=0.004):
    """bumper wing end as a steel plate box: three rectangular sections (front corner, wing bottom low point, rear end),
    each with the outer x, top and bottom taken from the marks, joined by flat quads and capped. Front face set back
    4 mm behind the slotted strip so the two never share a face (no z-fighting)."""
    secs = []
    for z, xo, yt, yb in ((TFC[2] + set_back, TFC[0], TFC[1], BC[1]),
                          (WB[0][2], np.interp(WB[0][2], [TFC[2], RE_[2]], [TFC[0], RE_[0]]), np.interp(WB[0][2], [TFC[2], RE_[2]], [TFC[1], RE_[1]]), WB[0][1]),
                          (0.5 * (RE_[2] + WB[1][2]), RE_[0], RE_[1], WB[1][1])):
        secs.append([[inner_x, yt, z], [xo, yt, z], [xo, yb, z], [inner_x, yb, z]])
    V = np.array(secs, float).reshape(-1, 3); F = []
    for i in range(len(secs) - 1):
        for k in range(4):
            a, b, c, d = i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k
            F += [[a, b, c], [a, c, d]]
    n = len(secs) - 1
    F += [[0, 2, 1], [0, 3, 2], [n * 4, n * 4 + 1, n * 4 + 2], [n * 4, n * 4 + 2, n * 4 + 3]]
    m = trimesh.Trimesh(V, np.array(F), process=True); m.fix_normals()
    return m


def bumper_c5():
    """aftermarket plate bumper rebuilt to the photo outlines (evidence/f350_correction/c5/trace.json): the bottom edge
    (photo A cut-out, M1), the slotted upper strip, the fog-light recess and the lower plate, on a front face swept
    forward to the centre (plan sweep inferred: photo B end-box angle + hoop top at z -1.049, M). End boxes from the
    two-view top marks and the A+B triangulated bottom corner. Hoop from its photo-A base (M1) to the G3 top corners (M).
    Depth of the top face and of the recess is inferred (I)."""
    zf = lambda ax: -0.70 - (1.166 - min(ax, 1.166)) / 1.166 * 0.28
    BC, TFC = TP('bumper_bottom_corner'), RP('bumper_top_front_corner')
    def ys(x):
        bot = float(np.interp(x, np.r_[TP('bumper_bottom_edge')[::-1, 0], BC[0]], np.r_[TP('bumper_bottom_edge')[::-1, 1], BC[1]]))
        top = float(np.interp(x, [0.0, 0.30] + list(TP('bumper_top_edge')[::-1, 0]) + [TFC[0]], [TP('bumper_centre_plate_top')[1], 0.29] + list(TP('bumper_top_edge')[::-1, 1]) + [TFC[1]]))
        sb = float(np.interp(x, list(TP('bumper_strip_bottom')[::-1, 0]) + [TFC[0]], list(TP('bumper_strip_bottom')[::-1, 1]) + [TFC[1] - 0.12]))
        lt = float(np.interp(x, list(TP('bumper_lower_top')[::-1, 0]) + [TFC[0]], list(TP('bumper_lower_top')[::-1, 1]) + [BC[1] + 0.035]))
        return top, sb, lt, bot
    X = [0.0, 0.14, 0.30, 0.35, 0.45, 0.55, 0.64, 0.74, 0.83, 0.91, 0.99, 1.07, 1.166]
    def prof(x, centre):
        top, sb, lt, bot = ys(x); z = zf(x)
        if centre:   # raised centre plate between the hoop uprights
            return [[[x, top, z], [x, bot, z + 0.03], [x, bot + 0.03, z + 0.20], [x, top, z + 0.20]]]
        return [[[x, top, z], [x, sb, z], [x, sb, z + 0.20], [x, top + 0.05, z + 0.20], [x, top + 0.05, z + 0.13]],   # slotted strip + top face
                [[x, sb, z + 0.05], [x, lt, z + 0.05], [x, lt, z + 0.20], [x, sb, z + 0.20]],                           # fog-light recess (set back 5 cm, I)
                [[x, lt, z + 0.01], [x, bot, z + 0.06], [x, bot + 0.03, z + 0.20], [x, lt, z + 0.20]]]                # lower plate, bottom set back 5 cm (I)
    pieces = []
    for a, b in zip(X[:-1], X[1:]):
        c = b <= 0.30 + 1e-9; pa, pb = prof(a, c), prof(b, c)
        for qa, qb in zip(pa, pb): pieces.append(P.hull(np.r_[qa, qb]))
    # end box: two-view top marks + triangulated bottom corner + photo-B lower edge of the wing side
    RE_, WB = RP('bumper_top_rear_end'), TP('wing_bottom_rear')
    if END_BOX == 'hull':      # C5..C9: convex hull of the five marks (owner 2026-11-05: folded triangular wing ends)
        outer = [TFC, BC, RE_, WB[1], WB[0]]; inner = [[0.975, p[1], p[2]] for p in outer]
        pieces.append(P.hull(np.r_[outer, inner]))
    else:                      # C10: a plate box lofted through three sections on the same marks (flat faces, no folds)
        pieces.append(end_box_loft(TFC, BC, RE_, WB))
    half = P.M(pieces[0])
    for q in pieces[1:]: half = half + P.M(q)
    mir = P.T(half).copy(); mir.apply_transform(np.diag([-1, 1, 1, 1]))
    body = P.T(half + P.M(mir))
    out = [paint(body, 'powder')]
    hb, hc = TP('hoop_base'), RP('bullbar_top_corner')   # hoop: base (M1) -> top corner (M) -> across -> mirrored
    path = [hb, hb + (hc - hb) * 0.5, hc + [-0.02, 0.0, 0.0], [hc[0] - 0.06, hc[1] + 0.004, hc[2]], [-(hc[0] - 0.06), hc[1] + 0.004, hc[2]], [-hc[0] + 0.02, hc[1], hc[2]], [-hb[0] - (hc[0] - hb[0]) * 0.5, hb[1] + (hc[1] - hb[1]) * 0.5, hb[2] + (hc[2] - hb[2]) * 0.5], [-hb[0], hb[1], hb[2]]]
    path[1] = hb + (hc - hb) * 0.5
    out.append(paint(P.tube(np.array(path, float) + [0, 0, 0], 0.024, sections=16, smooth=2), 'powder'))
    for sx in (1, -1):   # cube fog lights in the recess (photo A)
        f = TP('fog_light'); c = f.mean(0); hw = np.abs(f[1, 0] - f[0, 0]) / 2 + 0.005; hh = np.abs(f[2, 1] - f[0, 1]) / 2
        out.append(paint(P.chamfer_box([sx * c[0] - hw, c[1] - hh, c[2] + 0.02], [sx * c[0] + hw, c[1] + hh, c[2] + 0.07], 0.004), 'lamp'))
    return out


def wheels():
    R, w, rr = V('tyre_r'), V('tyre_w'), V('rim_r'); nodes = {}
    for nm, z in (('F', V('front_axle_z')), ('R', V('rear_axle_z'))):
        for s, sd in ((-1, 'L'), (1, 'R')):
            ms = []
            if nm == 'F':
                t = P.tyre(R, w, rr, blocks=BLOCKS); wh = P.dually_wheel(rr, 0.165, 0.075, outward=True)
                for m in (t, wh): m.apply_transform(np.diag([s, 1, 1, 1]));
                pass   # trimesh flips the winding itself on a mirroring transform
                ms += [paint(t, 'rubber'), paint(wh, 'steel')]; cx = s * V('front_tyre_x')
                nodes[f'wheel_F{sd}'] = (ms, [cx, 0.0, z])
            else:
                xo, xi = V('rear_outer_x'), V('rear_inner_x'); c = (xo + xi) / 2
                for x, outward in ((xo, True), (xi, False)):
                    t = P.tyre(R, w, rr, blocks=BLOCKS); wh = P.dually_wheel(rr, 0.165, 0.11 if outward else 0.02, outward=True)
                    if not outward: wh.apply_transform(np.diag([-1, 1, 1, 1]))
                    for m in (t, wh):
                        m.apply_translation([x - c, 0, 0]); m.apply_transform(np.diag([s, 1, 1, 1]))
                    ms += [paint(t, 'rubber'), paint(wh, 'steel')]
                nodes[f'wheel_R{sd}'] = (ms, [s * c, 0.0, z])
    return nodes


REPLACED = ('grille', 'light_head', 'bumper_F', 'emblem_F', 'wheel_', 'hood', 'mirror')
G3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'evidence', 'whole_truck_g3', 'f350_g3_2024.glb')
MAT['paint'] = mat('paint_black_gloss', (0.010, 0.010, 0.011), 0.0, 0.25)


def refit_hood(h, step=0.02):
    """the G3 hood is photo-fitted but its triangulation folds at the front lip (shards, crumple). Re-skin it: sample
    its top surface on a grid, smooth lightly (Gaussian, sigma 2 cm, < 3 mm height change on the crown), and rebuild
    one closed panel with a crisp outline, a 2 cm skin and the front lip down to the hood-corner mark (y 0.806)"""
    from scipy.ndimage import gaussian_filter
    r = trimesh.ray.ray_triangle.RayMeshIntersector(h); lo, hi = h.bounds
    zs = np.arange(lo[2] + 0.004, hi[2] - 0.004, step); xs = np.arange(0, hi[0] + step, step / 2)
    H = np.full((len(zs), len(xs)), np.nan)
    O = np.array([[x, 3.0, z] for z in zs for x in xs]); loc, ir, _ = r.intersects_location(O, np.tile([0, -1, 0], (len(O), 1)))
    for (i, y) in zip(ir, loc[:, 1]):
        a, b = divmod(i, len(xs)); H[a, b] = y if np.isnan(H[a, b]) else max(H[a, b], y)
    W = np.array([xs[np.where(~np.isnan(row))[0].max()] if (~np.isnan(row)).any() else 0 for row in H])
    ok = W > 0.2; zs, H, W = zs[ok], H[ok], W[ok]
    W = _smooth(W, 5); zf = zs[0] - 0.004
    for a in range(len(zs)):                  # fill misses inside the outline from the row's neighbours
        row = H[a]; good = ~np.isnan(row)
        H[a] = np.interp(xs, xs[good], row[good])
    Hs = gaussian_filter(H, (1.0, 2.0), mode='nearest')
    U = np.linspace(0, 1, int(round(0.64 / step)) + 1); top = np.zeros((len(zs) + 1, 2 * len(U) - 1, 3))
    rows = [zf] + list(zs)
    for a, z in enumerate(rows):
        aa = max(a - 1, 0); w = W[aa]
        for b, u in enumerate(np.r_[-U[::-1], U[1:]]):
            x = u * w; y = float(np.interp(abs(x), xs, Hs[aa]))
            top[a, b] = [x, y - (0.004 if a == 0 else 0.0), z]
    bot = top.copy(); bot[:, :, 1] -= 0.02
    bot[0, :, 1] = np.minimum(top[0, :, 1] - 0.06, 0.82); bot[0, :, 2] += 0.03   # front lip turns down and under
    bot[:, 0, 1] -= 0.02; bot[:, -1, 1] -= 0.02                                     # side lips
    return P.slab(top, bot)


def hood():
    """photo-fitted hood surface from the G3 assembly (hood benchmark: marked edges within 0.1-0.9 cm), plus new
    louvres and scoop placed where the G3 marks put them"""
    g = trimesh.load(G3); out = []
    T, gn = g.graph['hood']; h = g.geometry[gn].copy(); h.apply_transform(T)
    if int(os.environ.get('HOOD_FACES', '0')):
        import fast_simplification as fs
        v, f = fs.simplify(h.vertices.astype(np.float32), h.faces.astype(np.int32), target_count=int(os.environ['HOOD_FACES'])); h = trimesh.Trimesh(v, f)
    h = refit_hood(h, float(os.environ.get('HOOD_STEP', '0.02')))   # game build: HOOD_STEP=0.04
    out.append(paint(h, 'paint'))
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(h)
    def top(x, z):
        loc, _, _ = ray.intersects_location([[x, 3.0, z]], [[0, -1, 0]]); return float(loc[:, 1].max()) if len(loc) else None
    for side in (-1, 1):
        for k in range(4):
            Tn, gn = g.graph[f'hood_louvre_{"L" if side < 0 else "R"}{k + 1}']; b = trimesh.transform_points(g.geometry[gn].bounds, Tn)
            c = b.mean(0); y = top(c[0], c[2]) or c[1]
            slot = P.chamfer_box([-0.095, -0.012, -0.018], [0.095, 0.012, 0.018], 0.006)
            ang = np.arctan2(b[1, 2] - b[0, 2], b[1, 0] - b[0, 0]) * 0   # louvres run along x, slightly swept in the photo
            slot.apply_transform(trimesh.transformations.rotation_matrix(side * 0.45, [0, 1, 0])); slot.apply_translation([c[0], y + 0.004, c[2]])
            out.append(paint(slot, 'mesh'))
    zs = np.linspace(-0.58, -0.08, 6); pts = []
    for z in zs:
        lift = 0.065 * (1 - (z + 0.58) / 0.5) ** 0.7 + 0.008
        for x in (-0.30, 0.30):
            y = top(x * 0.95, z) or 1.0; pts += [[x, y - 0.01, z], [x * (0.92 if lift > 0.02 else 1), y + lift, z]]
    out.append(paint(P.hull(pts), 'paint'))
    yf = (top(0, -0.58) or 0.95)
    out.append(paint(P.chamfer_box([-0.27, yf + 0.004, -0.588], [0.27, yf + 0.058, -0.575], 0.003), 'mesh'))
    return out


def _smooth(a, k=5):
    a = np.asarray(a, float); p = np.r_[[a[0]] * (k // 2), a, [a[-1]] * (k // 2)]
    return np.convolve(p, np.ones(k) / k, 'valid')


def fender_tops(hoodm, bodym):
    """the strip between the photo-fitted hood's outer edge and the inherited fender crest was open (the game hood
    it replaced was wider): one panel per side follows both edges, leaves a 5 mm shut line at the hood and closes
    down onto the headlamp top at its front end"""
    hr = trimesh.ray.ray_triangle.RayMeshIntersector(hoodm); br = trimesh.ray.ray_triangle.RayMeshIntersector(bodym)
    def hit(r, x, z, ymin=0.0):
        loc, _, _ = r.intersects_location([[x, 3.0, z]], [[0, -1, 0]]); loc = loc[loc[:, 1] > ymin] if len(loc) else loc
        return float(loc[:, 1].max()) if len(loc) else None
    zs = np.linspace(-0.64 if not C5 else -0.655, 0.50, 40); xs = np.arange(0.40, 1.05, 0.005); E = []
    for z in zs:
        hx = [x for x in xs if hit(hr, x, z) is not None]
        xi = max(hx) if hx else 0.62; yi = hit(hr, xi, z) or 0.88
        bx = [x for x in xs if x > xi + 0.02 and (hit(br, x, z, 0.70) or 0) > 0.70]
        xo = min(bx) if bx else xi + 0.05; yo = hit(br, xo + 0.01, z, 0.70) or yi
        if C5 and z < RP('crease_at_headlamp_rear')[2]:   # ahead of the crease the lamp's top cap owns the corner (shut line, two M marks)
            a, b = RP('hood_front_corner_bottom'), RP('crease_at_headlamp_rear'); t = (z - a[2]) / (b[2] - a[2])
            xs_ = a[0] + t * (b[0] - a[0]) - 0.017; xo = max(min(xo, xs_), xi + 0.012); yo = a[1] + t * (b[1] - a[1]) - 0.002
        E.append((xi + 0.005, yi - 0.006, xo + 0.012, yo - 0.004))
    E = np.array(E); E = np.c_[[_smooth(E[:, k], 7) for k in range(4)]].T
    out = []
    for side in (-1, 1):
        T = np.linspace(0, 1, 7); top = np.zeros((len(zs), len(T), 3)); bot = np.zeros_like(top)
        for i, (z, (xi, yi, xo, yo)) in enumerate(zip(zs, E)):
            for j, t in enumerate(T):
                x = xi + t * (xo - xi); y = yi + (yo - yi) * (3 * t * t - 2 * t ** 3) + 0.006 * np.sin(np.pi * t)
                top[i, j] = [side * x, y, z]
                bot[i, j] = [side * x, (0.775 if i == 0 else y - 0.03), z + (0.0 if i else 0.0)]
        out.append(paint(P.slab(top, bot) if side > 0 else P.slab(top, bot), 'paint'))
    return out


def well_liners(under):
    """rear wheel-well liners (I: not visible in either photo). Looking up through the dually arch showed the frame
    and the back of the fender sheet; a liner arc 9.5 cm above the 0.405 m tyre now closes the well. Where the
    inherited underside box already fills the well, the liner is cut back to it (no intersection)."""
    zc = V('rear_axle_z'); out = []
    A = np.linspace(np.radians(44), np.radians(136), 28); X = np.linspace(0.62, 0.955, 6)   # arc ends at bed-floor height (y 0.35), above the fender bottom edge
    for side in (-1, 1):
        top = np.array([[[side * x, 0.50 * np.sin(a), zc + 0.50 * np.cos(a)] for x in X] for a in A])
        bot = np.array([[[side * x, 0.512 * np.sin(a), zc + 0.512 * np.cos(a)] for x in X] for a in A])
        t = P.slab(top, bot)
        try:
            t = P.T(P.M(t) - P.M(under))
        except Exception:
            pass
        out.append(paint(t, 'powder'))
    return out


def grille_shroud():
    """upper radiator-support shroud between the grille surround top and the hood's front edge (was an open
    slot into the engine bay); top follows the grille top (photo mark) back to just under the hood lip"""
    hw = V('grille_hw'); y0, y1 = V('grille_y'); z = V('grille_z')
    X = np.linspace(-0.66, 0.66, 23); Z = np.linspace(z + 0.10, -0.60, 6)   # starts behind the surround ring, flush with its top
    top = np.array([[[x, y1 - 0.004 + 0.035 * ((zz - Z[0]) / (Z[-1] - Z[0])) ** 1.5, zz] for zz in Z] for x in X])
    bot = top - [0, 0.025, 0]
    return [paint(P.slab(top, bot), 'trim')]


def seat_shell(sc):
    """camper shell on the bed rails: its lower rail sat 5-11 mm above the bed-rail tops (z 2.9-3.5 worst). The shell's
    bottom band is lowered onto the rail top measured under it (rays at x +/-0.95, every 5 cm) plus a 2 mm seal;
    the shift fades out by 12 cm up, so roof height (1.487, marks 1.487/1.498) and window lines are unchanged."""
    names = [n for n in sc.graph.nodes_geometry if n.startswith('camper_shell')]
    bodies = [sc.geometry[sc.graph[n][1]] for n in sc.graph.nodes_geometry if n.startswith('body')]
    if not names or not bodies: return
    br = trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.util.concatenate(bodies))
    g = sc.geometry[sc.graph[names[0]][1]]; v = g.vertices.copy(); lo = v[:, 1].min()
    zs = np.arange(v[:, 2].min() - 0.05, v[:, 2].max() + 0.05, 0.05); top = []
    for z in zs:
        ys = []
        for x in (-0.95, 0.95):
            loc, _, _ = br.intersects_location([[x, 1.2, z]], [[0, -1, 0]]); loc = loc[loc[:, 1] < 1.1] if len(loc) else loc
            if len(loc): ys.append(loc[:, 1].max())
        top.append(np.mean(ys) if ys else np.nan)
    top = np.array(top); ok = ~np.isnan(top); top = np.interp(zs, zs[ok], top[ok])
    sr = trimesh.ray.ray_triangle.RayMeshIntersector(g); bot = []
    for z in zs:   # the shell's own lower edge over the rail at this z
        loc, _, _ = sr.intersects_location([[0.95, 0.5, z]], [[0, 1, 0]]); bot.append(loc[:, 1].min() if len(loc) else np.nan)
    bot = np.array(bot); ok = ~np.isnan(bot); bot = np.interp(zs, zs[ok], bot[ok])
    shift = np.interp(v[:, 2], zs, top + 0.002 - bot); b0 = np.interp(v[:, 2], zs, bot)
    w = np.clip(1 - (v[:, 1] - b0) / 0.12, 0, 1)
    v[:, 1] += shift * w
    g.vertices = v
    sc.metadata['shell_seat'] = dict(gap_before_mm=[round(float(x) * 1000, 1) for x in (bot - top).round(4)])



def rear_cut_bands():
    """the lamp's rear edge (photo B on the wrap plane) as three straight bands (y_lo, y_hi, (y0, z0), (y1, z1))"""
    RE = TP('wrap_rear_edge')[::-1]   # bottom -> top
    def zat(y): return float(np.interp(y, RE[:, 1], RE[:, 2]))
    ys = [0.36, 0.486, 0.60, 0.90]
    return [(ys[k], ys[k + 1], (max(ys[k], RE[0, 1]), zat(max(ys[k], RE[0, 1]))), (min(ys[k + 1], 0.60) if k < 2 else 0.90, zat(min(ys[k + 1], 0.60)) if k < 2 else zat(0.60))) for k in range(3)]


def lamp_cut(body, side_grids=None):
    """the old fender corner was 8 cm too wide where the photos show the lamp's side wrap: inside the box |x| > 0.66,
    0.38 < y < 0.86, z < -0.30 the body skin is cut with straight planes along the traced rear edge of the lamp, so the
    cut edge is clean (no saw-tooth) and the skin ahead of it (now lamp) goes"""
    def sl(m, o, n):
        return m.slice_plane(o, n) if len(m.faces) else m
    c = body.triangles_center; ins = (np.abs(c[:, 0]) > 0.62) & (c[:, 1] > 0.30) & (c[:, 1] < 0.95) & (c[:, 2] < -0.25)
    keep = [body.submesh([np.where(~ins)[0]], append=True)]   # faces away from the lamp keep their exact topology
    for sx in (1, -1):
        idx = np.where(ins & (np.sign(c[:, 0]) == sx))[0]
        if not len(idx): continue
        side = body.submesh([idx], append=True)
        out = [sl(side, [0, 0, -0.30], [0, 0, 1])]
        box = sl(side, [0, 0, -0.30], [0, 0, -1])
        out += [sl(box, [0, 0.38, 0], [0, -1, 0]), sl(box, [0, 0.86, 0], [0, 1, 0]), sl(box, [sx * 0.66, 0, 0], [-sx, 0, 0])]
        box = sl(box, [sx * 0.66, 0, 0], [sx, 0, 0])
        mid = sl(sl(box, [0, 0.38, 0], [0, 1, 0]), [0, 0.86, 0], [0, -1, 0])
        for y0, y1, (ya, za), (yb, zb) in rear_cut_bands():
            band = sl(sl(mid, [0, y0, 0], [0, 1, 0]), [0, y1, 0], [0, -1, 0])
            if not len(band.faces): continue
            if abs(yb - ya) < 1e-6: n = np.array([0, 0, 1.0])
            else:
                t = np.array([0, yb - ya, zb - za]); n = np.cross([1, 0, 0], t); n = n / np.linalg.norm(n); n = n if n[2] > 0 else -n
            out.append(sl(band, [0, ya, za], n))
        keep += [m for m in out if len(m.faces)]
    m = trimesh.util.concatenate(keep); m.merge_vertices(digits_vertex=6); return m


def fender_return(body, side):
    """the fender's rolled edge that meets the lamp's rear edge (photo A/B: bright rolled lip along the lamp's rear
    edge): a strip from the lamp rear edge (M1) out to the body skin behind it. Its depth is the measured 3-5 cm step."""
    RE = TP('wrap_rear_edge')[::-1]; r = trimesh.ray.ray_triangle.RayMeshIntersector(body); inner, outer = [], []
    B = rear_cut_bands()
    def zcut(y):
        for y0, y1, (ya, za), (yb, zb) in B:
            if y0 <= y <= y1: return za if abs(yb - ya) < 1e-6 else za + (y - ya) / (yb - ya) * (zb - za)
        return None
    for y in np.linspace(0.56, RE[-1, 1] - 0.012, 12):   # below y 0.56 the lamp's rear edge meets the flare directly
        p = np.array([np.interp(y, RE[:, 1], RE[:, 0]), y, np.interp(y, RE[:, 1], RE[:, 2])]); zc = zcut(y)
        loc, _, _ = r.intersects_location([[side * 0.80, y, zc + 0.004]], [[side, 0, 0]])
        if not len(loc): continue
        q = loc[np.argmax(side * loc[:, 0])]
        if abs(q[0]) - p[0] > 0.09 or abs(q[0]) < p[0]: continue
        inner.append([side * (p[0] - 0.004), y, p[2] + 0.002]); outer.append([q[0] - side * 0.001, y, zc + 0.004])
    if len(inner) < 2: return None
    top = np.array([inner, outer]).transpose(1, 0, 2); bot = top + [0, 0, 0.006]
    return paint(P.slab(top, bot), 'paint')


def clean(m):
    """topology repair that keeps every vertex where it is: weld coincident positions (shading seams and CSG
    touch points), then drop collapsed (zero-length-edge) and duplicate faces; a closed part whose volume is negative is flipped"""
    vis = m.visual
    m = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), process=False); m.merge_vertices(digits_vertex=6)
    f = m.faces; keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])   # collapsed faces only; needles stay (removing them opens holes)
    fs = np.sort(m.faces, 1); _, first = np.unique(fs, axis=0, return_index=True)
    uniq = np.zeros(len(m.faces), bool); uniq[first] = True
    m.update_faces(keep & uniq); m.remove_unreferenced_vertices()
    if m.is_watertight and m.volume < 0: m.invert()
    if hasattr(vis, 'material'): m.visual = trimesh.visual.TextureVisuals(material=vis.material)
    return m


def finish(m):
    m = clean(m); vis = m.visual
    m = trimesh.graph.smooth_shade(m, angle=np.radians(32))   # crease-aware normals; positions unchanged
    if hasattr(vis, 'material'): m.visual = trimesh.visual.TextureVisuals(material=vis.material)
    return m


def build(base, out):
    global HOODRAY
    s = trimesh.load(base); sc = trimesh.Scene()
    HOOD = hood(); HOODRAY = trimesh.ray.ray_triangle.RayMeshIntersector(HOOD[0])
    for n in s.graph.nodes_geometry:
        if n.startswith(REPLACED): continue
        T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T)
        if n.startswith('body'):     # the old fascia skin gives way to the new grille, lamps and bumper: one clean planar cut
            m = m.slice_plane([0, 0, -0.80], [0, 0, 1])
            c = m.triangles_center; ax = np.abs(c[:, 0])   # fascia skin in front of the grille plane / lamp faces goes
            lampzone = (c[:, 1] > 0.42) & (c[:, 1] < 0.82) & (ax > 0.58) & (ax < 1.08) & (c[:, 2] < lamp_face_z(np.minimum(ax, 1.037)) + 0.02)
            gridzone = (ax <= 0.58) & (c[:, 2] < -0.70) & (c[:, 1] > 0.30)
            lipzone = (ax < 1.0) & (c[:, 1] >= 0.78) & (c[:, 2] < -0.66)   # old nose lip in front of the hood edge
            m.update_faces(~(lampzone | gridzone | lipzone)); m.remove_unreferenced_vertices()
            c = m.triangles_center   # the old body's top skin under (or poking through) the photo-fitted hood goes
            near = c[:, 1] > 0.6
            idx = np.where(near)[0]
            hit = HOODRAY.intersects_any(c[idx] + [0, -0.3, 0], np.tile([0, 1, 0], (len(idx), 1)))
            cut = np.zeros(len(c), bool); cut[idx[hit]] = True
            m.update_faces(~cut); m.remove_unreferenced_vertices()
            if C5 and os.environ.get('C5CUT', '1') == '1': m = lamp_cut(m)
        if n.startswith(('door_trim', 'shell_glass')):   # two inherited pieces buried in a neighbour (audit: intersection)
            vis = m.visual; keep = []
            for c in m.split(only_watertight=False):
                lo, hi = c.bounds
                if n.startswith('door_trim') and hi[1] < 0.40 and lo[2] > 5.3: continue   # tailgate strip fully inside the rear bumper
                if n.startswith('shell_glass') and lo[2] > 5.3 and hi[2] - lo[2] < 0.03: c.apply_translation([0, 0, 0.022])   # rear window sat 2 cm inside the shell's back
                keep.append(c)
            m = trimesh.util.concatenate(keep)
            if hasattr(vis, 'material'): m.visual = trimesh.visual.TextureVisuals(material=vis.material)
        SOLID = (('body', 0.008), ('fender_R', 0.012), ('cab_glass', 0.005), ('shell_glass', 0.005), ('exhaust', 0.003))
        th = next((t for k, t in SOLID if n.startswith(k)), 0)
        if th and len(m.faces):   # single-sided inherited sheets: real thickness, walled rims (closed, crisp lips)
            vis = m.visual; m = P.solidify(m, th)
            if hasattr(vis, 'material'): m.visual = trimesh.visual.TextureVisuals(material=vis.material)
        if n.startswith('badges'):   # old front lettering
            c = m.triangles_center; cut = c[:, 2] < -0.72
            if cut.any(): m.update_faces(~cut); m.remove_unreferenced_vertices()
        if len(m.faces):
            m = finish(m)
            sc.add_geometry(m, node_name=n, geom_name=n)
    if C5: seat_shell(sc)
    BODY = trimesh.util.concatenate([sc.geometry[g].copy().apply_transform(sc.graph[n][0]) for n, g in ((n, sc.graph[n][1]) for n in sc.graph.nodes_geometry) if n.startswith('body')])
    FT = fender_tops(HOOD[0], BODY)
    UND = [sc.geometry[sc.graph[n][1]].copy() for n in sc.graph.nodes_geometry if n.startswith('underside')]
    TUB = well_liners(clean(UND[0]) if UND else trimesh.creation.box([0.01] * 3))   # named well_liner_*: the game spins any node named wheel*
    for name, ms in (('well_liner_L', [TUB[0]]), ('well_liner_R', [TUB[1]]), ('fender_top_L', [FT[0]]), ('fender_top_R', [FT[1]]), ('grille_shroud', grille_shroud()), ('hood', HOOD), ('grille', grille()), ('light_head_L', headlamp_c5(-1) if C5 else headlamp(-1)), ('light_head_R', headlamp_c5(1) if C5 else headlamp(1)), ('mirror_L', mirror(-1)), ('mirror_R', mirror(1)), ('bumper_F', bumper_c5() if C5 else bumper())):
        for i, m in enumerate(ms): sc.add_geometry(finish(m), node_name=f'{name}_{i}', geom_name=f'{name}_{i}', parent_node_name=None)
    if C5:
        for side, sd in ((-1, 'L'), (1, 'R')):
            ms = [lamp_bezel(side)]; fr = fender_return(BODY, side)
            if fr is not None: ms.append(fr)
            for i, m in enumerate(ms): sc.add_geometry(finish(m), node_name=f'lamp_surround_{sd}_{i}', geom_name=f'lamp_surround_{sd}_{i}')
    for name, (ms, c) in wheels().items():
        sc.graph.update(frame_to=name, frame_from=sc.graph.base_frame, matrix=trimesh.transformations.translation_matrix(c))
        for i, m in enumerate(ms): sc.add_geometry(finish(m), node_name=f'{name}_{i}', geom_name=f'{name}_{i}', parent_node_name=name)
    sc.export(out); return sc


if __name__ == '__main__':
    sc = build(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3: json.dump({k: {'value': v[0], 'evidence': v[1]} for k, v in D.items()}, open(sys.argv[3], 'w'), indent=1)
    print('faces', sum(len(g.faces) for g in sc.geometry.values()))
