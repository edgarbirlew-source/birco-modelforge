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
 'lamp_outer': ((1.037, 0.4645, 0.757, -0.60), 'M headlamp outer top/bottom'),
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


def headlamp(side):
    xi, yi0, yi1, zi = V('lamp_inner'); xo, yo0, yo1, zo = V('lamp_outer')
    f = [(xi, yi0 + 0.01, zi), (xi, yi1, zi), (0.5 * (xi + xo), 0.5 * (yi1 + yo1) + 0.01, 0.5 * (zi + zo)), (xo, yo1, zo),
         (xo + 0.01, yo0 + 0.03, zo + 0.02), (0.5 * (xi + xo), yi0, 0.5 * (zi + zo) - 0.015)]
    f = np.array(f); back = f + [0.0, 0, 0.16]; back[:, 0] = np.minimum(back[:, 0], 0.98)
    house = P.hull(np.r_[f, back]); lens = P.hull(np.r_[f + [0, 0, -0.006], f + [0, 0, 0.004]])
    parts = [paint(house, 'lamp'), paint(lens, 'lens')]
    def onface(u, v, d=0.0):   # point on the front face: u across (0 inner .. 1 outer), v up (0 .. 1)
        x = xi + u * (xo - xi); z = zi + u * (zo - zi); y = (yi0 + u * (yo0 - yi0)) + v * ((yi1 + u * (yo1 - yi1)) - (yi0 + u * (yo0 - yi0)))
        return np.array([x, y, z - d])
    for u, v in ((0.35, 0.68), (0.35, 0.25)):          # two projector bowls
        c = trimesh.creation.cylinder(radius=0.045, height=0.03, sections=32); p = onface(u, v, -0.02)
        c.apply_translation(p); parts.append(paint(c, 'chrome'))
    a, b = onface(0.1, 0.47, -0.01), onface(0.62, 0.47, -0.01)
    parts.append(paint(P.hull([a + [0, -0.008, 0], a + [0, 0.008, 0], b + [0, -0.008, 0], b + [0, 0.008, 0], a + [0, 0, 0.01], b + [0, 0, 0.01]]), 'drl'))
    am = [onface(0.80, 0.25, -0.005), onface(0.98, 0.25, -0.005), onface(0.98, 0.9, -0.005), onface(0.80, 0.9, -0.005)]
    am = np.array(am); parts.append(paint(P.hull(np.r_[am, am + [0, 0, 0.01]]), 'amber'))
    if side < 0:
        for p in parts: p.apply_transform(np.diag([-1, 1, 1, 1])); p.invert()
    return parts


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
                if s < 0: t.invert(); wh.invert()
                ms += [paint(t, 'rubber'), paint(wh, 'steel')]; cx = s * V('front_tyre_x')
                nodes[f'wheel_F{sd}'] = (ms, [cx, 0.0, z])
            else:
                xo, xi = V('rear_outer_x'), V('rear_inner_x'); c = (xo + xi) / 2
                for x, outward in ((xo, True), (xi, False)):
                    t = P.tyre(R, w, rr, blocks=BLOCKS); wh = P.dually_wheel(rr, 0.165, 0.11 if outward else 0.02, outward=True)
                    if not outward: wh.apply_transform(np.diag([-1, 1, 1, 1])); wh.invert()
                    for m in (t, wh):
                        m.apply_translation([x - c, 0, 0]); m.apply_transform(np.diag([s, 1, 1, 1]))
                        if s < 0: m.invert()
                    ms += [paint(t, 'rubber'), paint(wh, 'steel')]
                nodes[f'wheel_R{sd}'] = (ms, [s * c, 0.0, z])
    return nodes


REPLACED = ('grille', 'light_head', 'bumper_F', 'emblem_F', 'wheel_', 'hood')
G3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'evidence', 'whole_truck_g3', 'f350_g3_2024.glb')
MAT['paint'] = mat('paint_black_gloss', (0.010, 0.010, 0.011), 0.0, 0.25)


def hood():
    """photo-fitted hood surface from the G3 assembly (hood benchmark: marked edges within 0.1-0.9 cm), plus new
    louvres and scoop placed where the G3 marks put them"""
    g = trimesh.load(G3); out = []
    T, gn = g.graph['hood']; h = g.geometry[gn].copy(); h.apply_transform(T)
    if int(os.environ.get('HOOD_FACES', '0')):
        import fast_simplification as fs
        v, f = fs.simplify(h.vertices.astype(np.float32), h.faces.astype(np.int32), target_count=int(os.environ['HOOD_FACES'])); h = trimesh.Trimesh(v, f)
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


def build(base, out):
    global HOODRAY
    s = trimesh.load(base); sc = trimesh.Scene()
    HOOD = hood(); HOODRAY = trimesh.ray.ray_triangle.RayMeshIntersector(HOOD[0])
    for n in s.graph.nodes_geometry:
        if n.startswith(REPLACED): continue
        T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T)
        if n.startswith('body'):     # the old fascia skin gives way to the new grille, lamps and bumper: one clean planar cut
            m = m.slice_plane([0, 0, -0.70], [0, 0, 1])
            c = m.triangles_center   # the old body's top skin under (or poking through) the photo-fitted hood goes
            near = c[:, 1] > 0.6
            idx = np.where(near)[0]
            hit = HOODRAY.intersects_any(c[idx] + [0, -0.3, 0], np.tile([0, 1, 0], (len(idx), 1)))
            cut = np.zeros(len(c), bool); cut[idx[hit]] = True
            m.update_faces(~cut); m.remove_unreferenced_vertices()
        if n.startswith('badges'):   # old front lettering
            c = m.triangles_center; cut = c[:, 2] < -0.72
            if cut.any(): m.update_faces(~cut); m.remove_unreferenced_vertices()
        if len(m.faces):
            vis = m.visual; m = trimesh.graph.smooth_shade(m, angle=np.radians(32))   # crease-aware normals; positions unchanged
            if hasattr(vis, 'material'): m.visual = trimesh.visual.TextureVisuals(material=vis.material)
            sc.add_geometry(m, node_name=n, geom_name=n)
    for name, ms in (('hood', HOOD), ('grille', grille()), ('light_head_L', headlamp(-1)), ('light_head_R', headlamp(1)), ('bumper_F', bumper())):
        for i, m in enumerate(ms): sc.add_geometry(m, node_name=f'{name}_{i}', geom_name=f'{name}_{i}', parent_node_name=None)
    for name, (ms, c) in wheels().items():
        sc.graph.update(frame_to=name, frame_from=sc.graph.base_frame, matrix=trimesh.transformations.translation_matrix(c))
        for i, m in enumerate(ms): sc.add_geometry(m, node_name=f'{name}_{i}', geom_name=f'{name}_{i}', parent_node_name=name)
    sc.export(out); return sc


if __name__ == '__main__':
    sc = build(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3: json.dump({k: {'value': v[0], 'evidence': v[1]} for k, v in D.items()}, open(sys.argv[3], 'w'), indent=1)
    print('faces', sum(len(g.faces) for g in sc.geometry.values()))
