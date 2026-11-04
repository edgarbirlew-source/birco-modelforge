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
 'lamp_inner': ((0.632, 0.48, 0.775, -0.65), 'M1 photo A: the lamp inner edge (marked at px 2286) lies on the camera ray through x 0.636 / z -0.65 at y 0.80, i.e. beside the grille surround and 14 cm behind the grille face (photo A shows the surround side between them); was I at the grille plane'),
 'lamp_crease': ((0.949, 0.815, -0.375), 'M crease at headlamp rear (two views): top-rear corner of the side wrap'),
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
           projlens=mat('projector_lens', (0.04, 0.045, 0.05), 0.2, 0.05),
           powder=mat('bumper_powdercoat', (0.035, 0.035, 0.037), 0.1, 0.7))


def paint(m, k):
    m = m.copy(); m.visual = trimesh.visual.TextureVisuals(material=MAT[k]); return m


def grille():
    hw = V('grille_hw'); y0, y1 = V('grille_y'); z = V('grille_z'); out = []
    outer = P.rounded_rect(hw, y0, y1, 0.07); inner = P.rounded_rect(hw - 0.07, y0 + 0.04, y1 - 0.085, 0.035)
    out.append(paint(P.ring_xy(outer, inner, z, z + 0.16), 'trim'))   # surround runs back to the lamps (photo A shows its side face)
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


def lamp_top_line_z(ax):
    """z of the lamp/fender/hood shut line over the lamp, from the hood front corner (0.66, z -0.665) to the crease
    at the headlamp rear (0.949, z -0.375) (M: both marks two-view); the lamp's top cap fills everything in front"""
    return -0.665 + (np.asarray(ax, float) - 0.66) / 0.289 * 0.29


def lamp_top_line_y(ax):
    return 0.806 + np.clip((np.asarray(ax, float) - 0.66) / 0.289, 0, 1) * 0.009


def headlamp(side, body=None):
    """aftermarket smoked projector headlamp, read off photo A (Nov 2024 close-up of the passenger lamp):
    - front face: smoked housing framed by a white LED light guide in a C shape (top bar, outboard upright, bottom bar,
      open towards the grille); upper projector (round lens in a chrome ring) in the upper middle; a full-width LED bar
      with chrome fins across the middle; a small lower reflector at the lower middle; two small chrome tabs inboard
    - top: a smoked cap sweeps back from the face to the hood lip / fender top
    - side: the housing wraps round the fender corner back to the crease mark (z -0.375) with the amber marker in its
      upper half; its rear edge slants down and forward along the fender arch
    Feature positions are fractions of the face read from the photo (u from the grille side, v from the bottom), so the
    layout scales with the marked outline (M: outer top/bottom marks; I: inner edge beside the grille, depths)."""
    xi, yi0, yi1, zi = V('lamp_inner'); xo, yo0, yo1, zo = V('lamp_outer')
    def face(u, v, fwd=0.0):
        x = xi + u * (xo - xi); ylo = yi0 + u * (yo0 - yi0); yhi = yi1 + u * (yo1 - yi1)
        return np.array([x, ylo + v * (yhi - ylo), lamp_face_z(x) - fwd])
    def nrm(u, v):
        e = 0.01; du = face(min(u + e, 1), v) - face(max(u - e, 0), v); dv = face(u, min(v + e, 1)) - face(u, max(v - e, 0))
        n = np.cross(du, dv); n = n / np.linalg.norm(n); return n if n[2] < 0 else -n
    def at(u, v, off):
        return face(u, v) + nrm(u, v) * off
    def patch(u0, u1, v0, v1, o0, o1, nu=8, nv=4, dome=0.0):
        U, Vv = np.linspace(u0, u1, nu), np.linspace(v0, v1, nv)
        top = np.array([[at(u, v, o1 + dome * np.sin(np.pi * (u - u0) / (u1 - u0)) * np.sin(np.pi * (v - v0) / (v1 - v0))) for v in Vv] for u in U])
        bot = np.array([[at(u, v, o0) for v in Vv] for u in U])
        return P.slab(top, bot)
    parts = []
    # housing: face + top cap rising to the hood lip, tucked inside the fender side (hull: the face is its front)
    U, Vv = np.linspace(0, 1, 15), np.linspace(0, 1, 9)
    fr = np.array([face(u, v) for u in U for v in Vv])
    xl = np.linspace(xi + 0.03, 0.949, 12)   # top cap reaches back to the shut line (2 mm under it)
    cap = np.c_[xl, lamp_top_line_y(xl) - 0.006, np.maximum(lamp_top_line_z(xl) - 0.012, lamp_face_z(xl) + 0.02)]   # never in front of the face (the hood lip overhangs)
    back = np.array([[min(q[0], 0.95), q[1], max(lamp_face_z(min(q[0], 0.95)) + 0.14, lamp_top_line_z(min(q[0], 0.95)) - 0.012 if q[1] > 0.7 else -9)] for q in fr])
    parts.append(paint(P.round_hull(np.r_[fr, cap, back], 0.006), 'lamp'))   # housing edges rounded (r 6 mm)
    # lens: a 2 mm clear shell 18 mm in front of the face with a slight dome (internals sit in the gap)
    UL, VL = np.linspace(0, 1, 16), np.linspace(0, 1, 10)
    dome = lambda u, v: 0.006 * np.sin(np.pi * u) * np.sin(np.pi * v)
    parts.append(paint(P.slab(np.array([[at(u, v, 0.020 + dome(u, v)) for v in VL] for u in UL]),
                              np.array([[at(u, v, 0.018 + dome(u, v)) for v in VL] for u in UL])), 'lens'))
    # C-shaped LED light guide
    path = [at(u, 0.965, 0.008) for u in np.linspace(0.06, 0.965, 10)] + [at(0.965, v, 0.008) for v in np.linspace(0.93, 0.07, 8)] + \
           [at(u, 0.035, 0.008) for u in np.linspace(0.93, 0.16, 9)]
    LO = os.environ.get('LAMP_LO') == '1'   # game builds: coarser internals, same outlines
    parts.append(paint(P.tube(path, 0.0055, sections=8 if LO else 12, smooth=1 if LO else 2), 'drl'))
    # upper projector: chrome ring + dark glass lens
    c, n = at(0.57, 0.76, 0.0), nrm(0.57, 0.76)
    R = trimesh.geometry.align_vectors([0, 0, 1], n)
    ring = trimesh.creation.torus(0.040, 0.007, major_sections=24 if LO else 40, minor_sections=6 if LO else 10); ring.apply_transform(R); ring.apply_translation(c + n * 0.006)
    lensp = trimesh.creation.icosphere(2 if LO else 3, 1.0); lensp.apply_scale([0.034, 0.034, 0.012]); lensp.apply_transform(R); lensp.apply_translation(c + n * 0.004)
    parts += [paint(ring, 'chrome'), paint(lensp, 'projlens')]
    # full-width LED bar with chrome fins
    parts.append(paint(patch(0.17, 0.94, 0.445, 0.565, 0.002, 0.007, 12, 3), 'drl'))
    for u in np.linspace(0.21, 0.90, 10):
        parts.append(paint(patch(u - 0.012, u + 0.012, 0.45, 0.56, 0.006, 0.012, 2, 3), 'chrome'))
    parts.append(paint(patch(0.60, 0.70, 0.17, 0.37, 0.001, 0.008, 4, 5, dome=0.004), 'chrome'))   # lower reflector
    parts.append(paint(patch(0.27, 0.43, 0.78, 0.85, 0.001, 0.005, 4, 2), 'chrome'))              # upper tab
    parts.append(paint(patch(0.31, 0.49, 0.27, 0.35, 0.001, 0.005, 4, 2), 'chrome'))              # lower tab
    # side wrap on the fender corner (+ amber marker), laid 1-7 mm proud of the fender side
    if body is not None:
        br = trimesh.ray.ray_triangle.RayMeshIntersector(body)
        def sx(y, z):
            loc, _, _ = br.intersects_location([[2.0, y, z]], [[-1, 0, 0]]); loc = loc[loc[:, 0] > 0.8] if len(loc) else loc
            return float(loc[:, 0].max()) if len(loc) else xo + (0.949 - xo) * np.clip((y - yo0) / (0.815 - yo0), 0, 1)   # no fender skin here (top cap zone): follow the cap's side
        ztop0, ztop1, ytop0, ytop1 = lamp_face_z(xo), V('lamp_crease')[2], yo1, V('lamp_crease')[1]
        Y = np.linspace(yo0, 1.0, 9)
        def pt(t, w):   # t: 0 bottom .. 1 top, w: 0 front edge .. 1 rear edge -> (y, z)
            zf = ztop0 + 0.004; zr = zf + 0.035 + t * (ztop1 - zf - 0.035); z = zf + w * (zr - zf)
            ytop = yo1 + np.clip((z - zf) / (ztop1 - zf), 0, 1) * (ytop1 - yo1)   # top edge rises from the face's outer top to the crease
            return yo0 + t * (ytop - yo0), z
        def wrap(t0, t1, w0, w1, o0, o1, nt=9, nw=8):
            T, W = np.linspace(t0, t1, nt), np.linspace(w0, w1, nw); top = np.zeros((nt, nw, 3)); bot = np.zeros_like(top)
            for i, t in enumerate(T):
                for j, w in enumerate(W):
                    y, z = pt(t, w); x = sx(y, z); top[i, j] = [x + o1, y, z]; bot[i, j] = [x + o0, y, z]
            return P.slab(top, bot)
        parts.append(paint(wrap(0.0, 1.0, 0.0, 1.0, 0.001, 0.007), 'lamp'))
        parts.append(paint(wrap(0.52, 0.86, 0.08, 0.80, 0.007, 0.010, 5, 6), 'amber'))
    if side < 0:
        for q in parts: q.apply_transform(np.diag([-1, 1, 1, 1]))
    return parts


def mirror(side):
    """tow mirror: head from the four mirror-head marks (front/rear x top/bottom), two arms to the door"""
    xt, xb = 1.27, 1.314; F = [(xt, 1.158, 0.8065), (xb, 0.890, 0.634)]; Rr = [(xt, 1.164, 1.0115), (xb, 0.879, 0.995)]
    outer = np.array([F[0], F[1], Rr[0], Rr[1]]); inner = outer - [0.13, 0, 0]
    head = P.round_hull(np.r_[outer, inner], 0.014); out = [paint(head, 'trim')]   # tow-mirror head with rounded edges (r 14 mm)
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
    out.append(paint(P.round_hull(pts, 0.008), 'paint'))   # scoop: rounded edges (r 8 mm)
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
        if z < -0.375:   # in front of the crease the lamp's top cap is the outer neighbour: end on the shut line
            xo = min(xo, float(np.clip(0.66 + (z + 0.665) / 0.29 * 0.289, xi + 0.02, 1.0))); yo = float(lamp_top_line_y(xo)) + 0.004
        E.append((xi + 0.005, yi - 0.006, xo + (0.0 if z < -0.375 else 0.012), yo - 0.004))   # 6 mm shut line to the lamp cap (rounded hull adds 6 mm)
    E = np.array(E); E = np.c_[[_smooth(E[:, k], 7) for k in range(4)]].T
    out = []
    for side in (-1, 1):
        T = np.linspace(0, 1, 7); top = np.zeros((len(zs), len(T), 3)); bot = np.zeros_like(top)
        for i, (z, (xi, yi, xo, yo)) in enumerate(zip(zs, E)):
            for j, t in enumerate(T):
                x = xi + t * (xo - xi); y = yi + (yo - yi) * (3 * t * t - 2 * t ** 3) + 0.006 * np.sin(np.pi * t)
                top[i, j] = [side * x, y, z]
                bot[i, j] = [side * x, y - 0.03, z]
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


def grille_shroud(hoodm=None):
    """upper radiator-support shroud between the grille surround top and the hood's front edge (was an open
    slot into the engine bay); top follows the grille top (photo mark) back to just under the hood lip"""
    hw = V('grille_hw'); y0, y1 = V('grille_y'); z = V('grille_z')
    X = np.linspace(-0.66, 0.66, 23); Z = np.linspace(z + 0.16, -0.58, 5)   # starts behind the surround ring, flush with its top
    yb = np.full(len(X), y1 + 0.031)
    if hoodm is not None:   # back edge tucks 6 cm under the hood's top at its front (the lip hangs over it; no open slot)
        r = trimesh.ray.ray_triangle.RayMeshIntersector(hoodm)
        for k, x in enumerate(X):
            loc, _, _ = r.intersects_location([[x, 3, -0.655]], [[0, -1, 0]])
            if len(loc): yb[k] = loc[:, 1].max() - 0.062
    top = np.array([[[x, y1 - 0.004 + (yb[k] - y1 + 0.004) * ((zz - Z[0]) / (Z[-1] - Z[0])) ** 1.5, zz] for zz in Z] for k, x in enumerate(X)])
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


def finish(m, angle=32):
    m = clean(m); vis = m.visual
    m = trimesh.graph.smooth_shade(m, angle=np.radians(angle))   # crease-aware normals; positions unchanged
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
            # ahead of the crease at the headlamp rear (z -0.375) the fender crest belongs to the lamp's top cap: cut the
            # skin there with planes (clean straight edges; per-face removal left torn fins)
            m = trimesh.util.concatenate([m.slice_plane([0, 0, -0.37], [0, 0, 1]),
                                          m.slice_plane([0, 0, -0.37], [0, 0, -1]).slice_plane([0, 0.78, 0], [0, -1, 0])])
            c = m.triangles_center; ax = np.abs(c[:, 0])   # fascia skin in front of the grille plane / lamp faces goes
            lampzone = (c[:, 1] > 0.42) & (c[:, 1] < 0.82) & (ax > 0.58) & (ax < 1.08) & (c[:, 2] < lamp_face_z(np.minimum(ax, 1.037)) + 0.02)
            gridzone = (ax <= 0.58) & (c[:, 2] < -0.70) & (c[:, 1] > 0.30)
            lipzone = (ax < 1.0) & (c[:, 1] >= 0.78) & (c[:, 2] < -0.66)   # old nose lip in front of the hood edge
            pass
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
            m = finish(m, 40 if n.startswith(('body', 'fender', 'flare', 'camper')) else 32)   # large panels: shade facets under 40 deg smooth, keep real creases
            sc.add_geometry(m, node_name=n, geom_name=n)
    seat_shell(sc)
    BODY = trimesh.util.concatenate([sc.geometry[g].copy().apply_transform(sc.graph[n][0]) for n, g in ((n, sc.graph[n][1]) for n in sc.graph.nodes_geometry) if n.startswith('body')])
    FT = fender_tops(HOOD[0], BODY)
    UND = [sc.geometry[sc.graph[n][1]].copy() for n in sc.graph.nodes_geometry if n.startswith('underside')]
    TUB = well_liners(clean(UND[0]) if UND else trimesh.creation.box([0.01] * 3))   # named well_liner_*: the game spins any node named wheel*
    for name, ms in (('well_liner_L', [TUB[0]]), ('well_liner_R', [TUB[1]]), ('fender_top_L', [FT[0]]), ('fender_top_R', [FT[1]]), ('grille_shroud', grille_shroud(HOOD[0])), ('hood', HOOD), ('grille', grille()), ('light_head_L', headlamp(-1, BODY)), ('light_head_R', headlamp(1, BODY)), ('mirror_L', mirror(-1)), ('mirror_R', mirror(1)), ('bumper_F', bumper())):
        for i, m in enumerate(ms): sc.add_geometry(finish(m), node_name=f'{name}_{i}', geom_name=f'{name}_{i}', parent_node_name=None)
    for name, (ms, c) in wheels().items():
        sc.graph.update(frame_to=name, frame_from=sc.graph.base_frame, matrix=trimesh.transformations.translation_matrix(c))
        for i, m in enumerate(ms): sc.add_geometry(finish(m), node_name=f'{name}_{i}', geom_name=f'{name}_{i}', parent_node_name=name)
    sc.export(out); return sc


if __name__ == '__main__':
    sc = build(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3: json.dump({k: {'value': v[0], 'evidence': v[1]} for k, v in D.items()}, open(sys.argv[3], 'w'), indent=1)
    print('faces', sum(len(g.faces) for g in sc.geometry.values()))
