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
    blib.MATS['glass_tinted'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.62
    b = blib.MATS['lens_red'].node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.50, 0.005, 0.01, 1); b.inputs['Emission Color'].default_value = (0.55, 0.0, 0.004, 1)
    blib.mat('lens_head_glass', (0.02, 0.022, 0.025), 0.0, 0.03); m = blib.MATS['lens_head_glass']
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.14
    blib.mat('lamp_gunmetal', (0.10, 0.105, 0.115), 0.85, 0.28); blib.mat('lamp_chrome', (0.55, 0.56, 0.58), 1.0, 0.08); blib.mat('lamp_lens_dark', (0.03, 0.035, 0.045), 0.0, 0.02)
    blib.mat('lens_red_smoke', (0.30, 0.01, 0.015), 0.0, 0.05); m2 = blib.MATS['lens_red_smoke']
    m2.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.30
    for m in (m, m2, blib.MATS['lens_clear'], blib.MATS['lens_red']):
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    blib.mat('led_tail', (0.9, 0.02, 0.02), 0.0, 0.3); b = blib.MATS['led_tail'].node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (1.0, 0.02, 0.02, 1); b.inputs['Emission Strength'].default_value = 2.0
    blib.mat('carbon_charcoal', (0.035, 0.038, 0.045), 0.5, 0.3)
    blib.mat('carbon_satin', (0.03, 0.03, 0.034), 0.0, 0.6)       # wing: satin, so it does not mirror the sky
    blib.mat('interior_seat_satin', (0.05, 0.05, 0.055), 0.0, 0.55)
    for old, new in (('paint_gloss', 'paint_body'), ('trim_black_satin', 'paint_livery_satin_black'), ('carbon_charcoal', 'paint_livery_carbon'),
                     ('grille_mesh', 'mech_grille_mesh'), ('underbody', 'mech_underbody'), ('carbon_gloss', 'mech_carbon_aero'), ('carbon_satin', 'mech_carbon_satin')):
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
                y0, y1 = yc - hy + 0.012, yc + hy - 0.012
                if 'poly' in tc:          # c9: each blade spans the vent outline at its own u, wall to wall
                    ys = np.linspace(0.0, 1.2, 241); ins = ys[poly2d(np.full_like(ys, u), ys, tc['poly']) < -0.010]
                    if len(ins) < 2: continue
                    y0, y1 = float(ins.min()), float(ins.max())
                for y in np.linspace(y0, y1, 7):
                    t_ = (y - (yc - hy - 0.02)) / (2 * hy + 0.04)
                    zz = _ref_z(C, tc, u, y) if tc.get('ref') == 'hood' else (za + (zb_ - za) * t_ if (za is not None and zb_ is not None) else _ref_z(C, tc, u, y))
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
    z = zd + K.get('crown', 0.012) * (1 - min(ay / 0.8, 1) ** 2) + (zs - zd) * float(sstep(np.array([(ay - K.get('peak_y', 0.45)) / 0.3]))[0])
    if 'BULGE' in K:
        from .ponybody import _bulge
        z += float(_bulge(K, np.array([u]), np.array([ay]))[0])
    return z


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


def strip(bm, C, pts, mi, at_tail, off, hw=0.0045, sink=0.0):
    """lit strip on the face of a lamp recess along (ay, z) points (signed y)"""
    path = []
    for y, z in pts:
        p = C.surf((C.L + 0.3, y, z), (-1, 0, 0)) if at_tail else C.surf((-0.4, y, z), (1, 0, 0), 2.0)
        if p is not None: path.append(C.V(p[0] + (off if at_tail else -off) + (0 if at_tail else sink), y, z))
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
    cm.mirror_modern(C, 1.74, 0.84, 'paint_gloss')        # c7: arm on the door below the glass (was on the glass)
    arch_trims(C)
    cm.side_lines(C, (1.50, 2.66), 0.26, 0.85, lean=0.0)   # c8: rear door line ahead of the side intake (it crossed it)
    cm.wipers(C, 1.36)
    head_lamps(C, K)
    # front and rear hex mesh
    bm = bmesh.new()
    hexes(bm, C, [(-0.60, 0.16), (0.60, 0.16), (0.60, 0.32), (-0.60, 0.32)], 0.04, False)
    hexes(bm, C, pk['grille']['poly'], 0.042, True)
    obj('grille_insert', bm, ['grille_mesh'], sharp=40)
    # front intake: vertical carbon fins across the centre opening, and the body-colour blades running diagonally from
    # the outer top corners (under the lamps) down and in to the splitter, flush with the skin
    bm = bmesh.new()
    for sx in (1, -1):
        a, b_ = np.array([0.88, 0.425]), np.array([0.42, 0.15]); d = (b_ - a) / np.linalg.norm(b_ - a); nrm = np.array([-d[1], d[0]])
        rings = []
        for t in np.linspace(0, 1, 12):
            y, z = a + (b_ - a) * t; w = max(0.026 * (1 - t) ** 0.6, 0.003); bk = 0.10 * min(1.0, (1 - t) / 0.25 + 0.15)
            ring = []          # c7 (Edgar: blade end stuck out as a block): narrows and thins to a point at the splitter
            for o, back in ((-w, 0.0), (w, 0.0), (w, bk), (-w, bk)):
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
    tail_lamps(C)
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
    # c7 (Edgar and the reviewers: the scoop stopped in a blunt end with a separate fin behind it): one sweep from the
    # mouth to the tail whose section narrows from the rounded snorkel into the thin fin and rises toward the tail
    bm = bmesh.new()
    from .field import sstep
    us = np.r_[np.linspace(2.28, 3.05, 12), np.linspace(3.09, 3.45, 10), np.linspace(3.52, 4.40, 12)]
    def wh(u):
        t = min((u - 2.28) / 0.77, 1.0); w = 0.15 - 0.10 * t ** 0.8; h = 0.085 - 0.035 * t ** 1.4
        if u > 3.05:
            k = float(sstep(np.array([(u - 3.05) / 0.40]))[0]); w = 0.05 + (0.006 - 0.05) * k
            h = 0.05 + 0.15 * ((u - 3.05) / 1.35) ** 1.1
        return w, h
    def sec(u):
        w, h = wh(u); sharp = min(max((u - 3.05) / 0.40, 0.0), 1.0)
        return [(-w, -0.01)] + [(-w * math.cos(a), h * (math.sin(a) ** (0.7 + 2.3 * sharp))) for a in np.linspace(0.12, math.pi - 0.12, 11)] + [(w, -0.01)]
    pts = [(u, top_pt(C, u, 0.0)) for u in us]; pts = [(u, z) for u, z in pts if z is not None]
    path = [V(u, 0.0, z - 0.004) for u, z in pts]
    sweep(bm, path[::-1], lambda i: sec(pts[len(pts) - 1 - i][0]), 0)
    q = path[0]; mo = [q + Vector((0.12 * math.cos(a), -0.006, 0.006 + 0.066 * math.sin(a) ** 0.7)) for a in np.linspace(0.18, math.pi - 0.18, 11)]
    mv = [bm.verts.new(v) for v in mo + [q + Vector((-0.11, -0.006, 0.006)), q + Vector((0.11, -0.006, 0.006))]]
    bm.faces.new(mv).material_index = 1        # dark rounded mouth facing forward
    obj('roof_scoop', bm, ['paint_gloss', 'grille_mesh'], sharp=45)
    # louvres: hood vents, front fender tops, engine cover
    bm = bmesh.new()
    slats(bm, C, tcs['fender_louvre'], 6, 0)
    slats(bm, C, dict(c=(1.025, 0.43), h=(0.115, 0.13), ref='hood', poly=tcs['hood_vent']['poly']), 7, 1, sink=0.012)   # blades across the whole hood vent
    slats(bm, C, tcs['deck_louvre'], 8, 0)
    qp = np.asarray(pk['quarter_intake']['poly'], float)
    for sx in (1, -1):                       # vertical slats in the intake behind the side glass, floor to roof of the opening (c9)
        for u in np.linspace(3.10, 3.32, 7):
            zs_ = np.linspace(0.9, 1.15, 251); ins = zs_[poly2d(np.full_like(zs_, u), zs_, qp) < -0.004]
            if len(ins) < 2: continue
            z0, z1 = float(ins.min()), min(float(ins.max()), 1.05)   # above ~1.05 the opening faces up (shoulder), no wall to stand in
            box(bm, V(u, sx * 0.713, (z0 + z1) / 2), (0.026, 0.004, (z1 - z0) / 2), 1)
    obj('louvres', bm, ['paint_gloss', 'carbon_gloss'], sharp=40)
    # factory wing on two posts
    bm = bmesh.new(); span = 0.90; uw = 4.30; zw = 1.19; c = 1.2
    sec = [(-0.17 * c, 0.0), (-0.13 * c, 0.015 * c), (-0.05 * c, 0.021 * c), (0.06 * c, 0.014 * c), (0.17 * c, -0.035 * c), (0.166 * c, -0.040 * c),
           (0.06 * c, -0.009 * c), (-0.06 * c, -0.008 * c), (-0.15 * c, -0.005 * c)]     # cambered profile, trailing edge kicked up
    sweep(bm, [V(uw, y, zw) for y in np.linspace(span, -span, 17)], sec, 0, up=Vector((0, 0, 1)))
    for sx in (1, -1):
        box(bm, V(uw + 0.02, sx * (span + 0.005), zw - 0.04), (0.005, 0.16, 0.06), 0)
        ub = 4.08; zb = top_pt(C, ub, sx * 0.28) or 0.99
        path = [V(ub, sx * 0.28, zb - 0.01), V(ub + 0.08, sx * 0.30, zb + 0.08), V(uw + 0.17, sx * 0.33, zw - 0.02),
                V(uw + 0.17, sx * 0.34, zw + 0.05), V(uw + 0.08, sx * 0.34, zw + 0.03)]
        if sx < 0: path = path[::-1]
        sweep(bm, path, [(-0.005, -0.032), (0.005, -0.032), (0.005, 0.032), (-0.005, 0.032)], 0, up=Vector((1, 0, 0)))
    obj('rear_wing', bm, ['carbon_satin'], sharp=50)


def top_pt(C, u, y):
    p = C.surf((u, y, 1.9), (0, 0, -1), 1.9); return None if p is None else p[2]


def _offset(P, d):
    """outline P (closed, (ay, z)) grown outward by d (negative shrinks), corner by corner"""
    P = np.asarray(P, float); n = len(P); area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e1 = (b - a) / np.linalg.norm(b - a); e2 = (c - b) / np.linalg.norm(c - b)
        n1 = np.array([e1[1], -e1[0]]); n2 = np.array([e2[1], -e2[0]])
        if area < 0: n1, n2 = -n1, -n2
        m = n1 + n2; m = m / max(np.linalg.norm(m), 1e-9); out.append(b + m * d / max(np.dot(m, n1), 0.35))
    return np.array(out)


def _resample(pl, n):
    pl = np.asarray(pl, float); pl = np.r_[pl, pl[:1]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pl, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n, endpoint=False); return np.c_[np.interp(t, d, pl[:, 0]), np.interp(t, d, pl[:, 1])]


def head_lamps(C, K):
    """real head lamp units (Edgar 2026-12-02: c5's lamps looked like stickers): the skin is opened inside the lamp
    outline, and behind it sits a housing 7 cm deep with gunmetal walls, a black back plate, two projector lenses in
    chrome cups, and the Y light guide standing proud of the back plate; a clear lens closes it flush with the skin"""
    import bpy
    from .ponybody import Body
    from .field import surface
    B0 = Body({**K, 'insets': []})
    def fu(ay, z):         # u of the nose skin (as it is without the inset) at (ay, z)
        p = surface(B0.field, (-0.3, float(ay), float(z)), (1, 0, 0), 1.5); return float(p[0]) if p is not None else 0.0
    def on_skin(ay, z, sx, off):   # point on the skin pushed off it along the skin normal (not along the car axis)
        u = fu(ay, z); q = np.array([u, ay, z]); g = np.zeros(3); h = 0.0015
        from .field import Pts
        for a in range(3):
            d = np.zeros(3); d[a] = h
            g[a] = (B0.field(Pts(*(q + d)[:, None]))[0] - B0.field(Pts(*(q - d)[:, None]))[0]) / (2 * h)
        q = q + off * g / max(np.linalg.norm(g), 1e-9); return C.V(q[0], sx * q[1], q[2])
    ic = K['insets'][0]; lp = np.asarray(ic['poly'], float); D = 0.07
    # 1. open the skin: drop the lamp-black faces inside the outline
    ob = bpy.data.objects.get('body_' + ic['mat'])
    if ob is not None:
        bm = bmesh.new(); bm.from_mesh(ob.data); L = C.L; kill = []
        for f in bm.faces:
            c = f.calc_center_median(); u, ay, z = L / 2 - c.y, abs(c.x), c.z
            if u < ic['u'][1] and poly2d(np.array([ay]), np.array([z]), lp)[0] < 0.0: kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(ob.data); bm.free(); ob.data.update()
    wall = _resample(_offset(lp, 0.012), 64); back = _resample(_offset(lp, 0.002), 64)
    hw, hb, hp, hy, hl = (bmesh.new() for _ in range(5))
    for sx in (1, -1):
        # 2. housing walls from just behind the skin back to the back plate (gunmetal), back plate (black)
        r0 = [hw.verts.new(C.V(fu(y, z) + 0.002, sx * y, z)) for y, z in wall]
        r1 = [hw.verts.new(C.V(fu(y, z) + D, sx * y, z)) for y, z in back]
        for k in range(len(wall)):
            q = (r0[k], r0[k - 1], r1[k - 1], r1[k]); hw.faces.new(q if sx > 0 else q[::-1])
        cen = back.mean(0); vc = hb.verts.new(C.V(fu(*cen) + D, sx * cen[0], cen[1]))
        rb = [hb.verts.new(C.V(fu(y, z) + D, sx * y, z)) for y, z in back]
        for k in range(len(back)):
            q = (vc, rb[k], rb[k - 1]); hb.faces.new(q if sx > 0 else q[::-1])
        # 3. two projector lenses in chrome cups, inboard lower half of the lamp, pointing forward
        for y, z, r in ((0.527, 0.497, 0.020), (0.752, 0.612, 0.015)):
            u0 = fu(y, z); x0 = C.V(u0 + D, sx * y, z)
            lathe(hp, [(0.030, r * 1.25), (0.008, r * 1.22), (0.002, r * 0.9), (0.0, 0.0)], 20, 0,
                  axis_pos=(x0.x, x0.y, x0.z), axis='y')                     # chrome cup, open toward the lens
            lathe(hl, [(0.012, 0.0), (0.012, r * 0.92), (0.019, r * 0.85), (0.025, r * 0.55), (0.028, 0.0)], 20, 0,
                  axis_pos=(x0.x, x0.y, x0.z), axis='y')                     # domed glass lens in the cup
        # 4. Y light guide: stem from the outer corner forking into an upper and a lower arm, 3 cm proud of the back plate
        for pts in (np.c_[np.linspace(0.82, 0.68, 7), np.linspace(0.625, 0.555, 7)],
                    np.c_[np.linspace(0.68, 0.565, 6), np.linspace(0.555, 0.541, 6)],
                    np.c_[np.linspace(0.68, 0.617, 5), np.linspace(0.555, 0.499, 5)]):
            path = [C.V(fu(y, z) + D - 0.034, sx * y, z) for y, z in pts]
            if path[0].y > path[-1].y: path = path[::-1]
            sweep(hy, path, [(-0.0035, -0.012), (0.0035, -0.012), (0.0035, 0.012), (-0.0035, 0.012)], 0, up=Vector((0, 1, 0)))
    two_sided(hw); obj('lamp_housing', hw, ['lamp_gunmetal'], sharp=30); obj('lamp_back', hb, ['trim_black_gloss'])
    obj('lamp_projector', hp, ['lamp_chrome']); two_sided(hl); obj('lamp_projector_lens', hl, ['lamp_lens_dark'])
    obj('light_head', hy, ['led_drl'], sharp=30)
    # 5. gloss-black surround on the skin round the opening, rolled into the housing (hides the cut edge of the skin)
    bz = bmesh.new(); o_ = _resample(_offset(lp, 0.020), 64); i_ = _resample(_offset(lp, -0.011), 64); d_ = _resample(_offset(lp, -0.007), 64)
    for sx in (1, -1):
        rows = [[bz.verts.new(on_skin(y, z, sx, 0.0025) if dd < 0 else C.V(fu(y, z) + dd, sx * y, z)) for y, z in R] for R, dd in ((o_, -0.0010), (i_, -0.0012), (d_, 0.014))]
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(len(r0)):
                q = (r0[k], r0[k - 1], r1[k - 1], r1[k]); bz.faces.new(q if sx > 0 else q[::-1])
    two_sided(bz); obj('lamp_surround', bz, ['trim_black_gloss'], sharp=50)
    # 6. clear outer lens flush with the skin over the opening
    lb = bmesh.new(); ring = _resample(lp, 48); cen = lp.mean(0)
    for sx in (1, -1):
        rows = []
        for a in np.linspace(1, 0, 5):
            pts = cen + (ring - cen) * a
            rows.append([lb.verts.new(on_skin(y, z, sx, 0.0015)) for y, z in pts])
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(len(r0)):
                q = (r0[k], r0[k - 1], r1[k - 1], r1[k]); lb.faces.new(q if sx > 0 else q[::-1])
    two_sided(lb); obj('lens_head', lb, ['lens_head_glass'])



def tail_lamps(C):
    """c8 (Edgar 2026-12-03: "you didn't touch the tail lights"; c7 had two flat red strips lying on the band and
    crossing at the tip): a real lamp unit each side of the black tail band. The band skin is opened inside a slim
    hexagonal outline; behind it a 4.5 cm housing with gunmetal walls and a black back, a lit Y light guide (stem at the
    inner tip forking into an upper and a lower arm) standing off the back, a gloss-black surround rolled into the opening
    over the cut edge, and a smoked red lens flush with the band face"""
    import bpy
    L = C.L; D = 0.045
    lp = np.array([(0.44, 0.803), (0.50, 0.783), (0.735, 0.785), (0.770, 0.805), (0.752, 0.840), (0.50, 0.826)])
    def fu(ay, z):           # u of the band face at (ay, z)
        p = C.surf((L + 0.3, float(ay), float(z)), (-1, 0, 0)); return float(p[0]) if p is not None else L - 0.04
    ob = bpy.data.objects.get('body_trim_black_gloss')
    if ob is not None:
        # cut the band skin exactly along each edge of the outline (c8 first try dropped whole faces by centre and left
        # saw teeth of band skin across the opening), then drop what lies inside
        bm = bmesh.new(); bm.from_mesh(ob.data)
        def near(f):
            c = f.calc_center_median(); return L / 2 - c.y > L - 0.4 and 0.38 < abs(c.x) < 0.88 and 0.72 < c.z < 0.90
        for sx in (1, -1):
            for k in range(len(lp)):
                (a1, z1), (a2, z2) = lp[k], lp[(k + 1) % len(lp)]
                geom = [f for f in bm.faces if near(f) and f.calc_center_median().x * sx > 0]
                geom = list({e for f in geom for e in f.edges}) + geom + list({v for f in geom for v in f.verts})
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector((sx * a1, 0.0, z1)),
                                       plane_no=Vector((-(z2 - z1), 0.0, sx * (a2 - a1))).normalized())
        kill = []
        for f in bm.faces:
            c = f.calc_center_median(); u, ay, z = L / 2 - c.y, abs(c.x), c.z
            if u > L - 0.4 and poly2d(np.array([ay]), np.array([z]), lp)[0] < 0.0: kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(ob.data); bm.free(); ob.data.update()
    wall = _resample(_offset(lp, 0.006), 56); back = _resample(_offset(lp, 0.000), 56)
    hw, hb, hy, bz, lb = (bmesh.new() for _ in range(5))
    for sx in (1, -1):
        r0 = [hw.verts.new(C.V(fu(y, z) - 0.002, sx * y, z)) for y, z in wall]
        r1 = [hw.verts.new(C.V(fu(y, z) - D, sx * y, z)) for y, z in back]
        for k in range(len(wall)):
            q = (r0[k], r0[k - 1], r1[k - 1], r1[k]); hw.faces.new(q if sx < 0 else q[::-1])
        cen = back.mean(0); vc = hb.verts.new(C.V(fu(*cen) - D, sx * cen[0], cen[1]))
        rb = [hb.verts.new(C.V(fu(y, z) - D, sx * y, z)) for y, z in back]
        for k in range(len(back)):
            q = (vc, rb[k], rb[k - 1]); hb.faces.new(q if sx < 0 else q[::-1])
        # Y light guide: short stem from the inner tip, forking into upper and lower arms that run out to the corners
        for pts in (np.c_[np.linspace(0.465, 0.56, 4), np.full(4, 0.803)],
                    np.c_[np.linspace(0.56, 0.742, 8), np.linspace(0.803, 0.826, 8)],
                    np.c_[np.linspace(0.56, 0.728, 8), np.linspace(0.803, 0.793, 8)]):
            path = [C.V(fu(y, z) - D + 0.016, sx * y, z) for y, z in pts]
            sweep(hy, path, [(-0.004, -0.0035), (0.004, -0.0035), (0.004, 0.0035), (-0.004, 0.0035)], 0, up=Vector((0, 1, 0)))
        # gloss-black surround on the band face round the opening, rolled into the housing over the cut edge
        rows = [[bz.verts.new(C.V(fu(y, z) + dd, sx * y, z)) for y, z in _resample(_offset(lp, o), 56)]
                for o, dd in ((0.010, 0.0012), (-0.003, 0.0014), (-0.001, -0.010))]
        for a, b_ in zip(rows, rows[1:]):
            for k in range(len(a)):
                q = (a[k], a[k - 1], b_[k - 1], b_[k]); bz.faces.new(q if sx < 0 else q[::-1])
        # smoked red lens flush with the band face
        ring = _resample(lp, 40); c0 = lp.mean(0); rows = []
        for a in np.linspace(1, 0, 4):
            rows.append([lb.verts.new(C.V(fu(y, z) + 0.0008, sx * y, z)) for y, z in c0 + (ring - c0) * a])
        for a, b_ in zip(rows, rows[1:]):
            for k in range(len(a)):
                q = (a[k], a[k - 1], b_[k - 1], b_[k]); lb.faces.new(q if sx < 0 else q[::-1])
    two_sided(hw); obj('tail_housing', hw, ['lamp_gunmetal'], sharp=30); two_sided(hb); obj('tail_back', hb, ['trim_black_gloss'])
    obj('light_tail', hy, ['led_tail'], sharp=30)
    two_sided(bz); obj('tail_surround', bz, ['trim_black_gloss'], sharp=50)
    two_sided(lb); obj('lens_tail', lb, ['lens_red_smoke'])


def arch_trims(C):
    """c7 (Edgar's close-ups: saw-tooth wheel-arch edges): a slim satin-black lip moulding along each arch edge, on the
    outer skin just outside the cut, so the arch reads as one clean curve"""
    S = C.S; bm = bmesh.new()
    for ua, R in ((S['FA'], S['ARCH_R'][0]), (S['RA'], S['ARCH_R'][1])):
        for sx in (1, -1):
            pts = []
            for a in np.linspace(math.radians(-12), math.radians(192), 60):
                u, z = ua + (R + 0.008) * math.cos(a), S['AZ'] + (R + 0.008) * math.sin(a)
                if z < 0.12: continue
                p = C.surf((u, sx * 1.3, z), (0, -sx, 0), 1.3)
                if p is not None: pts.append(V3(C, p, sx))
            if len(pts) > 3:
                tube(bm, pts, 0.0085, 8, 0)
    obj('arch_trim', bm, ['trim_black_satin'])


def V3(C, p, sx):
    return C.V(p[0], p[1] + sx * 0.002, p[2])
