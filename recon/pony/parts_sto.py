"""Parts for the mid-engine track supercar (body_sto.py): slim Y-lit head lamps, front splitter, hood and fender
louvres, roof scoop and engine-cover fin, deck and quarter louvre slats, Y tail lamps, hex rear grille, two high round
exhausts, diffuser fins, wing on two posts, aero mirrors, black forged wheels with yellow calipers."""
import bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from . import blib
from .blib import box, lathe, tube, sweep, obj, two_sided
from . import common as cm
from .field import poly2d

VIOLA = (0.139, 0.0194, 0.515)      # Viola Pasifae, sRGB (104, 38, 190) in linear


def materials():
    blib.std_mats(VIOLA, 0.55, 0.16, rim=(0.03, 0.03, 0.034), caliper=(0.85, 0.55, 0.02))
    for nm, rgb, met, ro in (('rim_metal', (0.035, 0.035, 0.04), 0.6, 0.35), ('rubber_tyre', (0.05, 0.05, 0.053), 0.0, 0.8),
                             ('rim_polished', (0.06, 0.06, 0.065), 0.8, 0.25)):
        b = blib.MATS[nm].node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = ro
    for nm, rgb in (('grille_mesh', (0.026, 0.026, 0.028)), ('trim_black_gloss', (0.026, 0.026, 0.028)), ('carbon_gloss', (0.028, 0.028, 0.031))):
        blib.MATS[nm].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)
    blib.MATS['trim_black_gloss'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.42
    blib.MATS['glass_tinted'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.80
    b = blib.MATS['lens_red'].node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.50, 0.005, 0.01, 1); b.inputs['Emission Color'].default_value = (0.55, 0.0, 0.004, 1)
    blib.mat('lens_head_glass', (0.02, 0.022, 0.025), 0.0, 0.03); m = blib.MATS['lens_head_glass']
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.35
    blib.mat('lens_red_smoke', (0.30, 0.01, 0.015), 0.0, 0.05); m2 = blib.MATS['lens_red_smoke']
    m2.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.30
    for m in (m, m2, blib.MATS['lens_clear'], blib.MATS['lens_red']):
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    blib.mat('led_tail', (0.9, 0.02, 0.02), 0.0, 0.3); b = blib.MATS['led_tail'].node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (1.0, 0.02, 0.02, 1); b.inputs['Emission Strength'].default_value = 2.0
    blib.mat('carbon_charcoal', (0.035, 0.038, 0.045), 0.5, 0.3)
    blib.mat('interior_seat_satin', (0.05, 0.05, 0.055), 0.0, 0.55)
    for old, new in (('paint_gloss', 'paint_body'), ('trim_black_satin', 'paint_livery_satin_black'), ('carbon_charcoal', 'paint_livery_carbon'),
                     ('grille_mesh', 'mech_grille_mesh'), ('underbody', 'mech_underbody'), ('carbon_gloss', 'mech_carbon_aero')):
        if old in blib.MATS: blib.MATS[old].name = new


def lens_cover(bm, C, poly, face_u, sx, mi, inset=0.004, step=0.010):
    P = np.asarray(poly, float); ys = np.arange(P[:, 0].min(), P[:, 0].max() + step, step); zs = np.arange(P[:, 1].min(), P[:, 1].max() + step, step)
    Y, Z = np.meshgrid(ys, zs); ok = poly2d(Y.ravel(), Z.ravel(), P).reshape(Y.shape) < -inset
    vs = {}
    for i in range(len(zs)):
        for j in range(len(ys)):
            if ok[i, j]: vs[i, j] = bm.verts.new(C.V(float(face_u(np.array([ys[j]]), np.array([zs[i]]))[0]), sx * ys[j], zs[i]))
    for i in range(len(zs) - 1):
        for j in range(len(ys) - 1):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            if all(k in vs for k in q):
                f = bm.faces.new([vs[k] for k in (q if sx > 0 else q[::-1])]); f.material_index = mi


def top_z(C, u, y):
    p = C.surf((u, y, 1.8), (0, 0, -1), 2.0); return None if p is None else p[2]


def slats(bm, C, tc, n, mi, along='u', t=0.006, sink=0.004):
    """louvre blades across a top cut: n thin blades whose tops sit just below the surrounding surface"""
    (uc, yc), (hu, hy) = tc['c'], tc['h']
    for sx in (1, -1):
        if along == 'u':          # blades run across the car, spaced along it
            for k in range(n):
                u = uc - hu + (k + 0.5) * 2 * hu / n; pts = []
                za, zb_ = top_pt(C, u, sx * (yc - hy - 0.02)), top_pt(C, u, sx * (yc + hy + 0.02))
                for y in np.linspace(yc - hy + 0.012, yc + hy - 0.012, 7):
                    t_ = (y - (yc - hy - 0.02)) / (2 * hy + 0.04)
                    zz = za + (zb_ - za) * t_ if (za is not None and zb_ is not None) else _ref_z(C, tc, u, y)
                    pts.append(C.V(u, sx * y, zz - sink - 0.012))
                if sx < 0: pts = pts[::-1]
                sweep(bm, pts, [(-t, -0.012), (t, -0.012), (t, 0.012), (-t, 0.012)], mi, up=Vector((0, 0, 1)))
        else:                     # blades run along the car, spaced across it
            for k in range(n):
                y = yc - hy + (k + 0.5) * 2 * hy / n; pts = []
                for u in np.linspace(uc - hu + 0.012, uc + hu - 0.012, 7):
                    pts.append(C.V(u, sx * y, _ref_z(C, tc, u, y) - sink - 0.012))
                sweep(bm, pts, [(-t, -0.012), (t, -0.012), (t, 0.012), (-t, 0.012)], mi, up=Vector((0, 0, 1)))


def _ref_z(C, tc, u, ay):
    """height of the surface the top cut was sunk into, at (u, ay)"""
    K = C.B.K
    if tc.get('ref') == 'cab':
        wr = max(float(K['WR'](np.array([u]))[0]), 0.3); return float(K['ZR'](np.array([u]))[0]) - 0.05 * min(ay / wr, 1.2) ** 2.2
    zd, zs = float(K['ZD'](np.array([u]))[0]), float(K['ZS'](np.array([u]))[0])
    from .field import sstep
    return zd + K.get('crown', 0.012) * (1 - min(ay / 0.8, 1) ** 2) + (zs - zd) * float(sstep(np.array([(ay - K.get('peak_y', 0.45)) / 0.3]))[0])


def hexes(bm, C, poly, cell, at_tail, mi=0):
    """thin-walled hex cells just proud of a pocket floor (poly in (ay, z))"""
    P = np.asarray(poly); zs = np.arange(P[:, 1].min() + cell * 0.5, P[:, 1].max(), cell * 0.87)
    for i, z in enumerate(zs):
        for y in np.arange(P[:, 0].min() + (cell / 2 if i % 2 else 0), P[:, 0].max(), cell):
            if poly2d(np.array([y]), np.array([z]), P)[0] > -cell * 0.45: continue
            p = C.surf((C.L + 0.3, y, z), (-1, 0, 0)) if at_tail else C.surf((-0.4, y, z), (1, 0, 0), 2.0)
            if p is None: continue
            s_ = 1 if at_tail else -1
            lathe(bm, [(0.0, cell * 0.50), (-s_ * 0.010, cell * 0.50), (-s_ * 0.010, cell * 0.43)], 6, mi,
                  axis_pos=tuple(C.V(p[0] + s_ * 0.010, y, z)), axis='y', a0=math.pi / 6)


def strip(bm, C, pts, mi, at_tail, off, hw=0.0045):
    """lit strip on the face of a lamp recess along (ay, z) points (signed y)"""
    path = []
    for y, z in pts:
        p = C.surf((C.L + 0.3, y, z), (-1, 0, 0)) if at_tail else C.surf((-0.4, y, z), (1, 0, 0), 2.0)
        if p is not None: path.append(C.V(p[0] + (off if at_tail else -off), y, z))
    if len(path) < 2: return
    if path[0].x > path[-1].x: path = path[::-1]
    sweep(bm, path, [(-hw, -0.004), (hw, -0.004), (hw, 0.004), (-hw, 0.004)], mi, up=Vector((0, 1, 0)))


def build(B):
    C = cm.Ctx(B); S = B.SPEC; L = C.L; V = C.V; K = B.K
    pk = {r['name']: r for r in K['pockets']}; tcs = {t['name']: t for t in K['top_cuts']}
    io = cm.interior(C, cage=False, rear=False)
    # low cabin: drop the shared interior 8 cm and keep every vertex under the roof skin (head restraints poked through)
    for v in io.data.vertices:
        u = L / 2 - v.co.y; ay = abs(v.co.x); z = v.co.z - 0.08
        if 1.2 < u < 4.4:
            wr = max(float(K['WR'](np.array([u]))[0]), 0.3); zr = float(K['ZR'](np.array([u]))[0]) - 0.05 * min(ay / wr, 1.2) ** 2.2
            z = min(z, zr - 0.035)
        v.co.z = z
    cm.wheels(C, 0.254, (0.25, 0.31), 'y10', ('rubber_tyre', 'rim_metal', 'rim_polished', 'brake_disc', 'caliper', 'trim_black_satin'))
    for a, b in (('FL', 'front_l'), ('FR', 'front_r'), ('RL', 'rear_l'), ('RR', 'rear_r')):     # names the gates and the game both read
        o = blib.PARTS.pop('wheel_' + a); o.name = 'wheel_' + b; o.data.name = 'wheel_' + b; blib.PARTS['wheel_' + b] = o
    cm.mirror_modern(C, 1.80, 0.90, 'paint_gloss')
    cm.side_lines(C, (1.50, 2.78), 0.26, 0.85, lean=0.0)
    cm.wipers(C, 1.36)
    # head lamps: two lit strips in each slanted recess, an upper line and a lower one meeting it at the outer end
    bm = bmesh.new()
    for sx in (1, -1):
        strip(bm, C, [(sx * y, z) for y, z in np.c_[np.linspace(0.53, 0.83, 9), np.linspace(0.512, 0.640, 9)]], 0, False, 0.0045)
        strip(bm, C, [(sx * y, z) for y, z in np.c_[np.linspace(0.60, 0.82, 7), np.linspace(0.497, 0.603, 7)]], 0, False, 0.0045)
    obj('light_head', bm, ['led_drl'])
    # glossy smoked lens over each lamp recess, on the body surface as it is without the recess
    from .ponybody import Body
    from .field import surface
    B0 = Body({**K, 'insets': []})
    def face0(ay, z):
        p = surface(B0.field, (-0.3, float(ay[0]), float(z[0])), (1, 0, 0), 1.5)
        return np.array([p[0] - 0.0015 if p is not None else 0.0])
    lb = bmesh.new(); lp = K['insets'][0]['poly']
    def resample(pl, n):
        pl = np.asarray(pl, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pl, axis=0), axis=1))]
        t = np.linspace(0, d[-1], n); return np.c_[np.interp(t, d, pl[:, 0]), np.interp(t, d, pl[:, 1])]
    bot = resample([lp[0], lp[1], lp[2], lp[3]], 24); top = resample([lp[0], lp[5], lp[4], lp[3]], 24)
    for sx in (1, -1):
        rows = []
        for a in np.linspace(0, 1, 4):
            row = []
            for (y0, z0), (y1, z1) in zip(bot, top):
                y, z = y0 + (y1 - y0) * a, z0 + (z1 - z0) * a
                row.append(lb.verts.new(C.V(float(face0(np.array([y]), np.array([z]))[0]), sx * y, z)))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(len(r0) - 1):
                q = (r0[k], r0[k + 1], r1[k + 1], r1[k]); lb.faces.new(q if sx > 0 else q[::-1])
    two_sided(lb); obj('lens_head', lb, ['lens_head_glass'])
    # front and rear hex mesh
    bm = bmesh.new()
    hexes(bm, C, [(-0.60, 0.16), (0.60, 0.16), (0.60, 0.32), (-0.60, 0.32)], 0.04, False)
    hexes(bm, C, pk['grille']['poly'], 0.042, True)
    obj('grille_insert', bm, ['grille_mesh'], sharp=40)
    # front intake: vertical carbon fins across the centre opening, and the body-colour blades running diagonally from
    # the outer top corners (under the lamps) down and in to the splitter, flush with the skin
    bm = bmesh.new()
    for y in np.linspace(-0.52, 0.52, 9):
        p = C.surf((-0.4, y, 0.24), (1, 0, 0), 2.0)
        if p is not None: box(bm, V(p[0] - 0.045, y, 0.245), (0.045, 0.0035, 0.08), 1)
    for sx in (1, -1):
        a, b_ = np.array([0.88, 0.425]), np.array([0.42, 0.15]); d = (b_ - a) / np.linalg.norm(b_ - a); nrm = np.array([-d[1], d[0]])
        rings = []
        for t in np.linspace(0, 1, 12):
            y, z = a + (b_ - a) * t; w = 0.026 - 0.008 * t
            ring = []
            for o, back in ((-w, 0.0), (w, 0.0), (w, 0.10), (-w, 0.10)):
                yy, zz = np.array([y, z]) + nrm * o
                u0 = float(K['nose_u'](np.array([abs(yy)]), np.array([zz]))[0]) - 0.004
                ring.append(bm.verts.new(V(u0 + back, sx * yy, zz)))
            rings.append(ring)
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(4):
                q = (r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]); bm.faces.new(q if sx > 0 else q[::-1]).material_index = 0
        for r in (rings[0], rings[-1][::-1]): bm.faces.new(r if sx > 0 else r[::-1]).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj('front_blades', bm, ['paint_gloss', 'carbon_gloss'], sharp=40)
    # tail lamps: an arrow of two red strips pointing inward in the black band, a gloss-black cover over it
    bm = bmesh.new()
    for sx in (1, -1):
        strip(bm, C, [(sx * y, z) for y, z in np.c_[np.linspace(0.46, 0.81, 9), np.linspace(0.800, 0.838, 9)]], 0, True, 0.006, 0.006)
        strip(bm, C, [(sx * y, z) for y, z in np.c_[np.linspace(0.46, 0.79, 9), np.linspace(0.796, 0.762, 9)]], 0, True, 0.006, 0.006)
    obj('light_tail', bm, ['led_tail'])
    lb = bmesh.new()
    for sx in (1, -1): lens_cover(lb, C, [(0.0, 0.74), (0.70, 0.74), (0.84, 0.80), (0.82, 0.86), (0.0, 0.86)], lambda ay, z: K['tail_u'](ay, z) - 0.004, sx, 0, step=0.02)
    two_sided(lb); obj('lens_tail', lb, ['lens_red_smoke'])
    # two high round exhausts in the grille
    bm = bmesh.new()
    for sx in (1, -1):
        q = C.tail_pt(sx * 0.40, 0.47, 0.0)
        if q:
            lathe(bm, [(0.02, 0.058), (-0.10, 0.058), (-0.112, 0.063), (-0.118, 0.056), (-0.112, 0.047), (0.0, 0.047)], 28, 0, axis_pos=tuple(q), axis='y')
            lathe(bm, [(-0.05, 0.0), (-0.05, 0.048)], 20, 1, axis_pos=tuple(q), axis='y')
    obj('exhaust', bm, ['exhaust_tip', 'trim_black_gloss'])
    # diffuser fins under the tail
    bm = bmesh.new()
    for yy in np.linspace(-0.48, 0.48, 6):          # thin blade fins, rising toward the tail
        fp = [V(u, yy, 0.19) for u in np.linspace(L - 0.42, L - 0.03, 8)]
        sweep(bm, fp[::-1], lambda i: [(-0.0035, 0.0), (0.0035, 0.0), (0.0025, 0.03 + 0.11 * (1 - i / 7) ** 1.3), (-0.0025, 0.03 + 0.11 * (1 - i / 7) ** 1.3)], 0, up=Vector((0, 0, 1)))
    box(bm, V(L - 0.22, 0.0, 0.185), (0.62, 0.20, 0.008), 0)          # diffuser floor the fins stand on
    obj('diffuser_fins', bm, ['carbon_gloss'])
    # carbon splitter lip and side skirts
    bm = bmesh.new(); pts = []
    for y in np.linspace(0.90, -0.90, 37):
        h = C.surf((-0.3, y, 0.135), (1, 0, 0))
        if h is not None: pts.append((h[0], y))
    outer = [V(u - 0.075 * np.clip((0.90 - abs(y)) / 0.25, 0, 1) - 0.006, y, 0.10) for u, y in pts]; inner = [V(u + 0.35, y * 0.95, 0.105) for u, y in pts]
    vo = [bm.verts.new(p) for p in outer]; vi = [bm.verts.new(p) for p in inner]
    vo2 = [bm.verts.new(p + Vector((0, 0, 0.026))) for p in outer]; vi2 = [bm.verts.new(p + Vector((0, 0, 0.026))) for p in inner]
    for k in range(len(pts) - 1):
        bm.faces.new((vo[k], vi[k], vi[k + 1], vo[k + 1])); bm.faces.new((vo2[k], vo2[k + 1], vi2[k + 1], vi2[k])); bm.faces.new((vo[k], vo[k + 1], vo2[k + 1], vo2[k]))
    for sx in (1, -1):
        sk = [q for q in (C.on_side(u, 0.17, 0.0) for u in np.linspace(1.45, 3.22, 14)) if q]
        path = [V(u, sx * y, z) for u, y, z in sk]
        sweep(bm, path if sx < 0 else path[::-1], [(-0.02, -0.03), (0.045, -0.03), (0.05, -0.015), (0.0, 0.035), (-0.02, 0.035)], 0)
    obj('splitter', bm, ['carbon_gloss'], sharp=50)
    # roof scoop at the back of the roof, running on as a thin fin down the engine cover
    bm = bmesh.new(); n = 10
    us = np.linspace(2.50, 3.05, n)
    def scoop_sec(i):
        t = i / (n - 1); w = 0.14 - 0.05 * t; h = 0.065 * (1 - t) ** 0.7 + 0.012
        return [(-w, -0.01), (-w, h * 0.85), (-w * 0.8, h), (w * 0.8, h), (w, h * 0.85), (w, -0.01)]
    path = [q for q in (top_pt(C, u, 0.0) for u in us)]
    path = [V(u, 0.0, z - 0.004) for u, z in zip(us, path)]
    sweep(bm, path[::-1], lambda i: scoop_sec(n - 1 - i), 0)
    q = path[0]; box(bm, q + Vector((0, -0.004, 0.036)), (0.115, 0.004, 0.026), 1)        # dark mouth facing forward
    fin = [(u, top_pt(C, u, 0.0)) for u in np.linspace(3.02, 4.36, 14)]
    fp = [V(u, 0.0, z - 0.004) for u, z in fin if z is not None]
    hf = lambda i: 0.05 + 0.12 * (1 - i / (len(fp) - 1)) ** 1.2      # path runs tail to roof: tallest at the tail
    sweep(bm, fp[::-1], lambda i: [(-0.0045, 0.0), (0.0045, 0.0), (0.0015, hf(i)), (-0.0015, hf(i))], 0)
    obj('roof_scoop', bm, ['paint_gloss', 'grille_mesh'], sharp=45)
    # louvres: hood vents, front fender tops, engine cover
    bm = bmesh.new()
    slats(bm, C, tcs['fender_louvre'], 6, 0)
    slats(bm, C, dict(c=(1.075, 0.285), h=(0.07, 0.19)), 5, 1, sink=0.03)      # blades down in the hood vents
    slats(bm, C, tcs['deck_louvre'], 8, 0)
    for sx in (1, -1):                       # vertical slats in the intake behind the side glass
        for u in np.linspace(3.10, 3.32, 6):
            box(bm, V(u, sx * 0.735, 1.025), (0.03, 0.004, 0.035), 1)
    obj('louvres', bm, ['paint_gloss', 'carbon_gloss'], sharp=40)
    # factory wing on two posts
    bm = bmesh.new(); span = 0.90; uw = 4.30; zw = 1.19; c = 1.2
    sec = [(-0.17 * c, 0.0), (-0.13 * c, 0.022 * c), (-0.05 * c, 0.03 * c), (0.06 * c, 0.022 * c), (0.17 * c, -0.035 * c), (0.165 * c, -0.042 * c),
           (0.06 * c, -0.012 * c), (-0.06 * c, -0.012 * c), (-0.15 * c, -0.008 * c)]     # cambered profile, trailing edge kicked up
    sweep(bm, [V(uw, y, zw) for y in np.linspace(span, -span, 17)], sec, 0, up=Vector((0, 0, 1)))
    for sx in (1, -1):
        box(bm, V(uw + 0.02, sx * (span + 0.005), zw - 0.04), (0.005, 0.16, 0.06), 0)
        ub = 4.08; zb = top_pt(C, ub, sx * 0.28) or 0.99
        path = [V(ub, sx * 0.28, zb - 0.01), V(ub + 0.05, sx * 0.30, zb + 0.07), V(uw - 0.02, sx * 0.34, zw - 0.02)]
        if sx < 0: path = path[::-1]
        sweep(bm, path, [(-0.005, -0.032), (0.005, -0.032), (0.005, 0.032), (-0.005, 0.032)], 0, up=Vector((1, 0, 0)))
    obj('rear_wing', bm, ['carbon_gloss'], sharp=50)


def top_pt(C, u, y):
    p = C.surf((u, y, 1.9), (0, 0, -1), 1.9); return None if p is None else p[2]
