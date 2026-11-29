"""Modern pony parts (widebody + track GT): slim lamps with three-dash running lights, three vertical tail bars a side,
carbon splitter and skirts, ducktail or swan-neck wing, hood scoop / vents, louvre slats, forged or track wheels."""
import bmesh, math
import numpy as np
from mathutils import Vector
from . import blib
from .blib import box, lathe, tube, sweep, obj, two_sided
from . import common as cm


def materials(gt):
    if gt:
        blib.std_mats((0.36, 0.40, 0.46), 0.65, 0.22, rim=(0.55, 0.43, 0.2), caliper=(0.75, 0.05, 0.04))
    else:
        blib.std_mats((0.62, 0.02, 0.015), 0.35, 0.14, rim=(0.25, 0.25, 0.27), caliper=(0.75, 0.05, 0.04))
    blib.mat('carbon_charcoal', (0.035, 0.038, 0.045), 0.5, 0.3)
    # 2026-11-29 release review: wheels read as black discs. Brighter, glossier rims (spokes catch light) and lifted tyres
    rim = (0.72, 0.55, 0.26) if gt else (0.50, 0.51, 0.54)
    for nm, rgb, met, ro in (('rim_metal', rim, 0.7, 0.28), ('rubber_tyre', (0.05, 0.05, 0.053), 0.0, 0.8)):
        b = blib.MATS[nm].node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = ro
    # 2026-11-28 polish: no crushed blacks (>= 0.025 linear), see-through lamp lenses with a bowl behind them
    for nm, rgb in (('grille_mesh', (0.026, 0.026, 0.028)), ('trim_black_gloss', (0.026, 0.026, 0.028)), ('carbon_gloss', (0.028, 0.028, 0.031))):
        blib.MATS[nm].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)
    # mf17 (review lighting washed one tail housing out to body colour): satin-gloss, not mirror-gloss, black trim
    blib.MATS['trim_black_gloss'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.42
    # 2026-11-29: darker glass so the cabin parts behind it (red trim, roll cage) do not read as body defects from above
    # mf11 (Edgar's circled side glass): 0.62 still read as an open window at side/top angles, so tint like real privacy-ish glass
    blib.MATS['glass_tinted'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.80
    # mf11: tail lenses read orange in the Workbench (orange-ish emission over red); deep red emission
    b = blib.MATS['lens_red'].node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.50, 0.005, 0.01, 1); b.inputs['Emission Color'].default_value = (0.55, 0.0, 0.004, 1)
    for nm, a in (('lens_clear', 0.30), ('lens_red', 0.70)):
        m = blib.MATS[nm]; m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = a
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    blib.mat('lens_head_glass', (0.02, 0.022, 0.025), 0.0, 0.03); m = blib.MATS['lens_head_glass']
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.12      # mf18: near-clear glossy cover, the DRL shows through
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    blib.mat('lens_red_smoke', (0.30, 0.01, 0.015), 0.0, 0.05); m = blib.MATS['lens_red_smoke']
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.22      # mf18: thin glossy cover over the tail clusters
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    blib.mat('lamp_projector_lens', (0.03, 0.032, 0.036), 0.1, 0.04)
    blib.mat('plate_blank', (0.80, 0.80, 0.78), 0.0, 0.45)
    blib.mat('led_tail', (0.9, 0.02, 0.02), 0.0, 0.3); b = blib.MATS['led_tail'].node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (1.0, 0.02, 0.02, 1); b.inputs['Emission Strength'].default_value = 2.0
    # material classes for the paint shop and Perceptifx PFX-M04: black cladding and the GT's carbon doors are livery paint
    # (keep their colour in the game), grille mesh, underbody and the carbon aero kit are openings / hardware, never paint
    for old, new in (('paint_gloss', 'paint_body'), ('trim_black_satin', 'paint_livery_satin_black'), ('carbon_charcoal', 'paint_livery_carbon'),
                     ('grille_mesh', 'mech_grille_mesh'), ('underbody', 'mech_underbody'), ('carbon_gloss', 'mech_carbon_aero')):
        if old in blib.MATS: blib.MATS[old].name = new
    blib.mat('interior_seat_satin', (0.16, 0.17, 0.18) if gt else (0.36, 0.03, 0.02), 0.0, 0.55)   # grey race buckets / red leather


def lens_cover(bm, C, poly, face_u, sx, mi, inset=0.004, step=0.012):
    """mf18 (release review: lamps read as hollow pockets with no lens): a clear cover lens just inside the opening, a
    grid over the outline (poly in |y|, z) that follows the unpocketed face face_u(ay, z), so the lamp parts sit behind glass"""
    from .field import poly2d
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


def build(B):
    gt = B.K['gt']; C = cm.Ctx(B); S = B.SPEC; L = C.L; V = C.V
    cm.interior(C, cage=gt, rear=not gt)
    if gt:
        cm.wheels(C, 0.26, (0.29, 0.33), 'track', ('rubber_tyre', 'rim_metal', 'rim_metal', 'brake_disc', 'caliper', 'trim_black_satin'))
    else:
        cm.wheels(C, 0.26, (0.29, 0.34), 'forged10', ('rubber_tyre', 'rim_metal', 'rim_polished', 'brake_disc', 'caliper', 'trim_black_satin'))
    # mf22 (release review: daylight through the front corner, past the wheel): black liner shells inside the four
    # arches, from the inner well wall out to just inside the body side, so nothing shows through the wheel wells
    bm = bmesh.new(); WY = B.K.get('well_y', 0.42)
    for ua, R in ((S['FA'], S['ARCH_R'][0]), (S['RA'], S['ARCH_R'][1])):
        rr = R + 0.006; ths = np.linspace(math.radians(-25), math.radians(205), 40)
        for sx in (1, -1):
            rows = []
            for th in ths:
                u_, z_ = ua - rr * math.cos(th), S['AZ'] + rr * math.sin(th)
                q = C.on_side(u_, z_, 0.0)
                yo = (q[1] - 0.015) if q else WY + 0.25
                yo = max(yo, WY + 0.05)
                rows.append([bm.verts.new(V(u_, sx * y_, z_)) for y_ in np.linspace(WY - 0.01, yo, 4)])
            for a, b in zip(rows, rows[1:]):
                for k in range(3):
                    f = (a[k], a[k + 1], b[k + 1], b[k]); bm.faces.new(f if sx > 0 else f[::-1])
    two_sided(bm); obj('arch_liners', bm, ['trim_black_satin'])
    # slim head lamps sit in their pocket: black housing (the pocket walls), a clear LED strip along the top, a projector
    # lens at the outer end and three running-light fangs hanging from the strip
    bm = bmesh.new()
    for sx in (1, -1):
        path = []
        for y, z in B.K['LAMP']:
            p = C.surf((-0.4, sx * y, z), (1, 0, 0), 2.0)
            if p is not None: path.append(V(p[0] - 0.022, sx * y, z - 0.004))
        if sx < 0: path = path[::-1]
        for seg in (path[0:3], path[3:6], path[6:9]):  # mf12 (sheets): the DRL is three bars along the top edge, no fangs
            if len(seg) > 1:
                d = (seg[-1] - seg[0]).normalized() * 0.006
                sweep(bm, [seg[0] + d] + seg[1:-1] + [seg[-1] - d], [(-0.009, -0.007), (0.009, -0.007), (0.009, 0.007), (-0.009, 0.007)], 1)
        y, z = B.K['LAMP'][6]; p = C.surf((-0.4, sx * y, z - 0.03), (1, 0, 0), 2.0); z = z - 0.012
        if p is not None:
            lathe(bm, [(0.0, 0.0), (0.0, 0.028), (-0.012, 0.027), (-0.016, 0.0)], 20, 0, axis_pos=tuple(V(p[0] - 0.016, sx * y, z - 0.022)), axis='y')
            # behind the clear lens: a polished bowl and a dark projector ball (polish 2026-11-28)
            lathe(bm, [(0.0, 0.026), (-0.014, 0.024), (-0.026, 0.013), (-0.03, 0.0)], 20, 2, axis_pos=tuple(V(p[0] - 0.016, sx * y, z - 0.022)), axis='y')
            lathe(bm, [(-0.004, 0.0), (-0.004, 0.012), (-0.010, 0.014), (-0.016, 0.012), (-0.018, 0.0)], 16, 3, axis_pos=tuple(V(p[0] - 0.016, sx * y, z - 0.022)), axis='y')
    lp = {r['name']: r for r in B.K['pockets']}['lamp']
    lb = bmesh.new()
    for sx in (1, -1): lens_cover(lb, C, lp['poly'], lambda ay, z: B.K['nose_u'](ay, z) + 0.004, sx, 0)
    two_sided(lb); obj('lens_head', lb, ['lens_head_glass'])
    obj('light_head', bm, ['lens_clear', 'led_drl', 'lamp_reflector', 'lamp_projector_lens'])
    # grille: honeycomb of small hex cells across the opening, and vertical fins in the lower intakes
    bm = bmesh.new(); pk = {r['name']: r for r in B.K['pockets']}
    from .field import poly2d
    for nm, cell in (('grille', 0.046), ('intake', 0.044)):
        r = pk[nm]; P = np.asarray(r['poly']); zs = np.arange(P[:, 1].min() + cell * 0.5, P[:, 1].max(), cell * 0.87)
        for i, z in enumerate(zs):
            for y in np.arange(P[:, 0].min() + (cell / 2 if i % 2 else 0), P[:, 0].max(), cell):
                if poly2d(np.array([y]), np.array([z]), P)[0] > -cell * 0.45: continue
                p = C.surf((-0.4, y, z), (1, 0, 0), 2.0)
                if p is None: continue
                # mf14 (Edgar: cells stuck out): thin-walled cells set just proud of the pocket floor, not a chunky block
                lathe(bm, [(0.0, cell * 0.50), (0.010, cell * 0.50), (0.010, cell * 0.44), (0.0, cell * 0.44)], 6, 0, axis_pos=tuple(V(p[0] - 0.010, y, z)), axis='y', a0=math.pi / 6)
    r = pk['side_intake']
    for sx in (1, -1):
        P = np.array(r['poly'])                     # fins follow the pocket outline, 1.5 cm inside its edge, all one height
        ys = P[:, 0].min() + np.linspace(0.2, 0.8, 4) * (P[:, 0].max() - P[:, 0].min()); lo, hi = -9.0, 9.0
        for y in ys:
            zz = np.linspace(P[:, 1].min(), P[:, 1].max(), 80); zz = zz[poly2d(np.full(80, y), zz, P) < -0.015]
            lo, hi = max(lo, zz.min()), min(hi, zz.max())
        zc, hz = (lo + hi) / 2, (hi - lo) / 2
        for y in (ys if hz > 0.04 else []):          # too short to read as fins: leave the pocket plain
            p = C.surf((-0.4, sx * y, zc), (1, 0, 0), 2.0)
            if p is not None: box(bm, V(p[0] - 0.03, sx * y, zc), (0.03, 0.005, hz), 0)
    obj('grille_insert', bm, ['trim_black_gloss'], sharp=40)
    # tail: three vertical bars a side in the black band (sequential-look lamps), diffuser fins, quad tips
    bm = bmesh.new()
    from mathutils import Matrix
    for sx in (1, -1):              # mf12 (GTD and red sheets): three wide bars a side, tops leaning outward, filling the band height
        R = Matrix.Rotation(sx * 0.21, 3, 'Y')
        for yc in (0.535, 0.615, 0.695):   # mf16 (reviewers: outer bar hid round the corner): inboard
            q = C.tail_pt(sx * yc, 0.818, 0.008)
            if q: box(bm, q, (0.026, 0.012, 0.056), 0, rot=R)
            r_ = C.tail_pt(sx * yc, 0.818, 0.001)                     # polished bowl behind the see-through red lens
            if r_: box(bm, r_, (0.03, 0.010, 0.06), 1, rot=R)
        # mf14 (Edgar: rear needs more detail): a gloss-black housing frame round each cluster, a lit LED strip inside
        # every bar, and a small clear reversing lamp low in each bumper corner
        for yc in (0.535, 0.615, 0.695):   # mf16 (reviewers: outer bar hid round the corner): inboard
            q = C.tail_pt(sx * yc, 0.818, 0.012)
            if q: box(bm, q, (0.006, 0.010, 0.046), 2, rot=R)
        for zz in (0.758, 0.878):
            a, b_ = C.tail_pt(sx * 0.49, zz, 0.004), C.tail_pt(sx * 0.74, zz, 0.004)
            if a and b_: sweep(bm, [a, (a + b_) / 2 + Vector((0, 0.003, 0)), b_], [(-0.004, -0.004), (0.004, -0.004), (0.004, 0.004), (-0.004, 0.004)], 3)
        q = None                                    # mf15: reversing lamps dropped (both reviewers: pasted-on blocks; not on either sheet)
        if q:
            cm.rbox(bm, q + Vector((0, -0.003, 0)), (0.05, 0.004, 0.014), 5, 0.006)    # white lens in front (Blender -y = rearward)
            cm.rbox(bm, q + Vector((0, 0.003, 0)), (0.06, 0.006, 0.022), 3, 0.006)      # black housing behind it
    # mf11: no light bar across the band; neither reference sheet (GTD, red widebody) has one
    tb = {r['name']: r for r in B.K['pockets']}['tail_band']
    lb = bmesh.new()
    for sx in (1, -1): lens_cover(lb, C, [(y, z) for y, z in tb['poly'] if y >= 0.0] if not gt else [(0.47, 0.752), (0.74, 0.752), (0.78, 0.80), (0.76, 0.884), (0.45, 0.884)],
                                  lambda ay, z: B.K['tail_u'](ay, z) - 0.004, sx, 0)
    two_sided(lb); obj('lens_tail', lb, ['lens_red_smoke'])
    obj('light_tail', bm, ['lens_red', 'lamp_reflector', 'led_tail', 'trim_black_gloss', 'lens_clear', 'led_drl'])
    bm = bmesh.new()                                # mf14: blank plate in its recess (no text, no emblem)
    q = C.tail_pt(0.0, 0.595, 0.004)
    if q: cm.rbox(bm, q + Vector((0, -0.002, 0)), (0.18, 0.003, 0.055), 0, 0.006); cm.rbox(bm, q + Vector((0, 0.002, 0)), (0.188, 0.003, 0.062), 1, 0.006)
    obj('plate', bm, ['plate_blank', 'trim_black_gloss'])
    if gt:      # GTD sheet: hex mesh across the tail panel between the clusters
        bm = bmesh.new(); cell = 0.036
        for i, z in enumerate(np.arange(0.775, 0.865, cell * 0.87)):
            for y in np.arange(-0.47 + (cell / 2 if i % 2 else 0), 0.47, cell):
                p = C.surf((L + 0.3, y, z), (-1, 0, 0))
                if p is not None:
                    lathe(bm, [(0.0, cell * 0.50), (-0.008, cell * 0.50), (-0.008, cell * 0.44), (0.0, cell * 0.44)], 6, 0, axis_pos=tuple(V(p[0] + 0.008, y, z)), axis='y', a0=math.pi / 6)
        obj('tail_mesh', bm, ['trim_black_gloss'], sharp=40)
    bm = bmesh.new()
    for yy in np.linspace(-0.42, 0.42, 7):         # mf11 review: fins hung below the bumper; now inside the diffuser pocket
        q = C.tail_pt(yy, 0.395, 0.03)                 # mf14 (Edgar: rear detail): seven taller fins filling the diffuser height
        if q: box(bm, q, (0.004, 0.04, 0.072), 0)
    q = C.tail_pt(0.0, 0.468, 0.03)                    # a carbon cross blade along the top of the diffuser
    if q: box(bm, q, (0.43, 0.04, 0.006), 0)
    obj('diffuser_fins', bm, ['carbon_gloss'])
    bm = bmesh.new()
    if gt:      # mf11 (GTD reference sheet): one big rectangular tip a side in the pipe pocket
        for sx in (1, -1):
            q = C.tail_pt(sx * 0.652, 0.382, 0.0)
            if q:
                cm.rbox(bm, q + Vector((0, 0.05, 0)), (0.072, 0.062, 0.04), 0, 0.02)
                cm.rbox(bm, q + Vector((0, 0.05 - 0.0015, 0)), (0.06, 0.062, 0.029), 1, 0.016)
    else:       # mf11: quad round tips, two a side, spaced so they no longer overlap
        for sx in (1, -1):
            for yy in (0.583, 0.667):                # mf15 (reviewers: tips poked out of the bumper corners): inboard, short barrels
                q = C.tail_pt(sx * yy, 0.382, 0.0)
                if q:
                    lathe(bm, [(-0.10, 0.036), (0.0, 0.036), (0.012, 0.039), (0.012, 0.031), (-0.04, 0.029)], 20, 0, axis_pos=tuple(q), axis='y')
                    lathe(bm, [(-0.04, 0.0), (-0.04, 0.029)], 16, 1, axis_pos=tuple(q), axis='y')
    obj('exhaust', bm, ['exhaust_tip', 'trim_black_gloss'])
    # carbon splitter + side skirts + diffuser fins
    bm = bmesh.new(); pts = []
    YS = 0.80                                       # 2026-11-29 review: blade ends stuck out past the bumper corners; now
    for y in np.linspace(YS, -YS, 33):              # they stop inside the corner and taper to flush with the bumper face
        hits = [C.surf((-0.3, y, zz), (1, 0, 0)) for zz in (0.215, 0.23, 0.245)]   # below the intake openings, so the
        hits = [h[0] for h in hits if h is not None]                                # blade line does not step back behind them
        if hits: pts.append((min(hits), y))
    off = 0.07 if not gt else 0.09
    outer = [V(u - off * np.clip((YS - abs(y)) / 0.32, 0, 1) ** 1.5 - 0.006, y, 0.19) for u, y in pts]; inner = [V(u + 0.3, y * 0.95, 0.19) for u, y in pts]
    vo = [bm.verts.new(p) for p in outer]; vi = [bm.verts.new(p) for p in inner]
    vo2 = [bm.verts.new(p + Vector((0, 0, 0.016))) for p in outer]; vi2 = [bm.verts.new(p + Vector((0, 0, 0.016))) for p in inner]
    for k in range(len(pts) - 1):
        bm.faces.new((vo[k], vi[k], vi[k + 1], vo[k + 1])); bm.faces.new((vo2[k], vo2[k + 1], vi2[k + 1], vi2[k])); bm.faces.new((vo[k], vo[k + 1], vo2[k + 1], vo2[k]))
    for sx in (1, -1):
        sk = [q for q in (C.on_side(u, 0.215, 0.0) for u in np.linspace(1.42, 3.12, 12)) if q]
        path = [V(u, sx * y, z) for u, y, z in sk]
        sweep(bm, path if sx < 0 else path[::-1], [(-0.02, -0.035), (0.05, -0.035), (0.055, -0.02), (0.0, 0.04), (-0.02, 0.04)], 0)
    obj('splitter', bm, ['carbon_gloss'], sharp=50)
    # rear: ducktail (widebody) or swan-neck wing (GT)
    bm = bmesh.new(); pts = []
    for y in np.linspace(0.86, -0.86, 27):
        e = C.surf((L + 0.3, y, 0.98), (-1, 0, 0))     # mf11: follow the bowed tail edge, not a straight line at L
        p = C.surf(((e[0] if e is not None else L) - 0.06, y, 1.6), (0, 0, -1))
        if p is not None: pts.append((p[0], y, p[2] - 0.004))
    if True:   # both cars (the GT's old swept lip ended in a black wedge on the quarter panel, Edgar 2026-11-29)
        # 2026-11-29 (Edgar: rippled, heavy overhanging lid): a thin ducktail kick on a smooth fitted line (even polynomial in y,
        # so the deck's small ripples are not copied), height fading to nothing at the ends so it reads as part of the deck
        P = np.array(pts); YE = min(0.80, 0.97 * np.abs(P[:, 1]).max()); ys = np.linspace(YE, -YE, 41)
        cu = np.polyfit(P[:, 1] ** 2, P[:, 0], 2); cz = np.polyfit(P[:, 1] ** 2, P[:, 2], 2)
        rings = []
        for y in ys:
            u0, z0 = np.polyval(cu, y * y), np.polyval(cz, y * y); h = (0.045 if not gt else 0.026) * (1 - (abs(y) / YE) ** 4)
            sec = [(-0.16, -0.002), (0.012, -0.002), (0.02, h), (-0.01, h * 0.8)]
            rings.append([bm.verts.new(V(u0 + a, y, z0 + b)) for a, b in sec])
        for a, b in zip(rings, rings[1:]):
            for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    obj('rear_spoiler', bm, ['paint_gloss' if not gt else 'carbon_gloss'], sharp=50)
    # mf11: both cars carry a raised wing (GTD sheet for the GT; the red sheet's widebody wears a big wing on swan necks too)
    if True:
        bm = bmesh.new()
        span = 0.86 if gt else 0.84; uw = 4.50 if gt else 4.66; zw = 1.24 if gt else 1.30      # mf19 (release review, GTD sheet): GT wing over the deck, not behind the tail
        sec = [(-0.17, 0.0), (-0.1, 0.03), (0.05, 0.03), (0.17, -0.005), (0.16, -0.02), (0.0, -0.01), (-0.16, -0.012)]
        sweep(bm, [V(uw, y, zw + (0.0 if gt else 0.02) * (abs(y) / span) ** 2) for y in np.linspace(span, -span, 17)], sec, 0, up=Vector((0, 0, 1)))   # mf20: GT blade straight (review: centre read as sagging)
        for sx in (1, -1):
            box(bm, V(uw, sx * (span + 0.006), zw - 0.01), (0.004, 0.15, 0.05) if gt else (0.005, 0.17, 0.06), 0)           # end plates (mf19: GT thinner)
            for yy in (0.36,):
                ub = uw - 0.10 if gt else 4.42
                d = C.surf((ub + 0.03, sx * yy, 1.6), (0, 0, -1)); zb = d[2] if d is not None else 1.04
                path = ([V(ub, sx * yy, zb - 0.01), V(ub + 0.03, sx * yy, zb + 0.08), V(uw - 0.05, sx * yy, zw + 0.06), V(uw + 0.02, sx * yy, zw + 0.03)] if gt else
                        [V(4.42, sx * yy, zb), V(4.5, sx * yy, zb + 0.18), V(uw - 0.08, sx * yy, zw + 0.11), V(uw + 0.02, sx * yy, zw + 0.03)])
                sweep(bm, path, [(-0.006, -0.05), (0.006, -0.05), (0.006, 0.05), (-0.006, 0.05)], 0, up=Vector((1, 0, 0)))
        obj('rear_wing', bm, ['carbon_gloss'], sharp=50)
    if gt:
        # fender louvre slats
        bm = bmesh.new()
        for sx in (1, -1):                          # mf11 (GTD sheet): four horizontal blades across the vent, not vertical slats
            for k in range(4):
                zz = 0.655 + k * 0.047; q = C.on_side(1.42, zz, 0.0)         # stands on the bay floor
                if q: box(bm, V(1.42, sx * (q[1] + 0.01), zz), (0.02, 0.118, 0.006), 0)
        obj('louvres', bm, ['paint_gloss'])
    else:
        # raised hood scoop near the front of the power dome
        bm = bmesh.new(); u0, u1 = 0.42, 0.86
        d = C.surf((u0, 0, 1.5), (0, 0, -1)); zb = (d[2] if d is not None else 0.88) - 0.01
        def sec(i):
            t = i / 8; h = 0.07 * min(1, (1 - t) * 3) ** 0.5; w = 0.17 - 0.04 * t
            return [(-w, 0), (-w, h * 0.8), (-w * 0.75, h), (w * 0.75, h), (w, h * 0.8), (w, 0)]
        sweep(bm, [V(u0 + (u1 - u0) * i / 8, 0, zb + 0.03 * i / 8) for i in range(9)][::-1], sec, 0)
        box(bm, V(u0 - 0.004, 0, zb + 0.04), (0.14, 0.006, 0.022), 1)
        obj('hood_scoop', bm, ['trim_black_gloss', 'grille_mesh'], sharp=50)
    # window trim: assemble.py runs it along the exact glass outline from make_body (2026-11-28)
    cm.side_lines(C, (1.80, 3.12), 0.24, 0.95, lean=0.0)      # mf21: stop at the belt, not on the pillar foot
    # mf23 (Edgar 2026-11-29 14:59 "Missing trunk lines"): decklid seam - across the deck behind the rear window, along
    # both sides of the deck and over the tail edge, and across the tail face just above the lamp band
    YL, UF, ZT = 0.60, 4.27, 0.905
    def deck(u, y):
        p = C.surf((u, y, 1.6), (0, 0, -1)); return None if p is None else np.asarray(p, float)
    def side_curve(y):                # the body's outline in the plane at y, from the deck front round to the tail face
        pts = []
        for ph in np.radians(np.linspace(125, -12, 90)):
            d = np.array([math.cos(ph), 0.0, math.sin(ph)]); c = np.array([4.45, y, 0.75])
            p = C.surf(tuple(c + 1.2 * d), tuple(-d), 1.2)
            if p is not None and p[0] >= UF and p[2] >= ZT: pts.append(np.asarray(p, float))
        return pts
    loop = [q for q in (deck(UF, y) for y in np.linspace(-YL, YL, 30)) if q is not None]
    loop += side_curve(YL)
    loop += [q for q in (C.surf((C.L + 0.3, y, ZT), (-1, 0, 0)) for y in np.linspace(YL, -YL, 30)) if q is not None]
    loop += side_curve(-YL)[::-1]
    if len(loop) > 20:
        Q = np.array(loop)
        for _ in range(4):            # Taubin pairs: round the corners a little without shrinking the loop
            for f_ in (0.5, -0.53): Q = Q + f_ * (0.5 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0)) - Q)
        Q = [q + 0.0026 * C.normal(q) for q in Q]
        bm = bmesh.new(); path = [V(*q) for q in Q]; path.append(path[0])
        tube(bm, path, 0.0034, 6, 0, caps=False); obj('trunk_lines', bm, ['trim_black_gloss'])
    cm.mirror_modern(C, 1.9, 1.0, 'paint_gloss' if not gt else 'carbon_gloss')
    cm.handle_flush(C, 2.78, 0.875)
    cm.panel_seams(C, hood=(0.3, 1.5, 0.66), deck=(4.34, 4.74, 0.6))
    cm.wipers(C, 1.62)
    # no fuel door: a flat disc cannot sit flush on the curved rear hip (Edgar 2026-11-29 circled it)
    # mf11: no side markers; flat boxes on the curved bumper corners floated off the body (both reviewers)
