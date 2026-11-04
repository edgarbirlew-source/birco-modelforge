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


MAT = dict(trim=mat('trim_black_textured', (0.03, 0.03, 0.032), 0.0, 0.85), chrome=mat('chrome', (0.8, 0.8, 0.82), 1.0, 0.08),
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
    zs = np.linspace(-0.64, 0.50, 40); xs = np.arange(0.40, 1.05, 0.005); E = []
    for z in zs:
        hx = [x for x in xs if hit(hr, x, z) is not None]
        xi = max(hx) if hx else 0.62; yi = hit(hr, xi, z) or 0.88
        bx = [x for x in xs if x > xi + 0.02 and (hit(br, x, z, 0.70) or 0) > 0.70]
        xo = min(bx) if bx else xi + 0.05; yo = hit(br, xo + 0.01, z, 0.70) or yi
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
    BODY = trimesh.util.concatenate([sc.geometry[g].copy().apply_transform(sc.graph[n][0]) for n, g in ((n, sc.graph[n][1]) for n in sc.graph.nodes_geometry) if n.startswith('body')])
    FT = fender_tops(HOOD[0], BODY)
    UND = [sc.geometry[sc.graph[n][1]].copy() for n in sc.graph.nodes_geometry if n.startswith('underside')]
    TUB = well_liners(clean(UND[0]) if UND else trimesh.creation.box([0.01] * 3))   # named well_liner_*: the game spins any node named wheel*
    for name, ms in (('well_liner_L', [TUB[0]]), ('well_liner_R', [TUB[1]]), ('fender_top_L', [FT[0]]), ('fender_top_R', [FT[1]]), ('grille_shroud', grille_shroud()), ('hood', HOOD), ('grille', grille()), ('light_head_L', headlamp(-1)), ('light_head_R', headlamp(1)), ('mirror_L', mirror(-1)), ('mirror_R', mirror(1)), ('bumper_F', bumper())):
        for i, m in enumerate(ms): sc.add_geometry(finish(m), node_name=f'{name}_{i}', geom_name=f'{name}_{i}', parent_node_name=None)
    for name, (ms, c) in wheels().items():
        sc.graph.update(frame_to=name, frame_from=sc.graph.base_frame, matrix=trimesh.transformations.translation_matrix(c))
        for i, m in enumerate(ms): sc.add_geometry(finish(m), node_name=f'{name}_{i}', geom_name=f'{name}_{i}', parent_node_name=name)
    sc.export(out); return sc


if __name__ == '__main__':
    sc = build(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3: json.dump({k: {'value': v[0], 'evidence': v[1]} for k, v in D.items()}, open(sys.argv[3], 'w'), indent=1)
    print('faces', sum(len(g.faces) for g in sc.geometry.values()))
