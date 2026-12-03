"""Shared pony-car body: one field for all four cars, driven by a key table K (each car's body_<car>.py).

Shape language (what makes it read as this family and not a Mopar slab):
  side wall widest at a crisp character crease, leaning in above it and tucking under below it; the crease and
  shoulder kick up over the rear wheel (hip); fender tops stand proud of the hood (fender peaks); a fastback cabin
  whose sail panels run wide into a short ducktail deck; the grille is a deep opening under a jutting hood brow;
  the tail lamps sit in a recessed panel. Optional: bolt-on/blended flares, side scoops, hood bulge/vents.
"""
import numpy as np
from .field import tab, smax, smin, ssub, sstep, rbox, poly2d


def _in_poly(px, py, poly):
    poly = np.asarray(poly); n = len(poly); inside = np.zeros(px.shape, bool); j = n - 1
    for i in range(n):
        xi, yi = poly[i]; xj, yj = poly[j]
        c = ((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi)
        inside ^= c; j = i
    return inside


def flare_add(K, U, Z):
    """extra half-width of the flares round each wheel (0 away from them)"""
    S = K['SPEC']; out = 0.0
    for ua, R, w in ((S['FA'], S['ARCH_R'][0], K.get('flare', (0, 0))[0]), (S['RA'], S['ARCH_R'][1], K.get('flare', (0, 0))[1])):
        if not w: continue
        Ud = np.where(U > ua, ua + (U - ua) * 0.15, U) if (ua == S['RA'] and K.get('flare_to_tail')) else U
        # flare_to_tail (2026-11-29, Edgar: the widebody tail looked like a box stuck on behind the rear flare): the rear
        # flare keeps most of its width all the way back, so the hips run into the tail instead of stepping in after the arch
        d = np.sqrt((Ud - ua) ** 2 + ((Z - S['AZ']) * 1.25) ** 2)
        out = out + w * (1 - sstep((d - (R + 0.06)) / 0.22))
    return out


def field(G, K):
    U, AY, Z = G.U, G.AY, G.Z; S = K['SPEC']
    zc, zs = K['ZC'](U), K['ZS'](U)
    hw = K['HW'](U) + flare_add(K, U, Z) * sstep((zs + 0.02 - Z) / 0.12)
    up = np.clip((Z - zc) / np.maximum(zs - zc, 0.03), 0, 1.4)
    dn = np.clip((zc - Z) / np.maximum(zc - K.get('zsill', 0.22), 0.05), 0, 1.2)
    wall = hw - K['LEAN_UP'](U) * up ** 1.15 - K['TUCK'](U) * dn ** 1.6
    side = AY - wall
    zd = K['ZD'](U)
    top = Z - (zd + K.get('crown', 0.012) * (1 - np.clip(AY / 0.8, 0, 1) ** 2) + (zs - zd) * sstep((AY - K.get('peak_y', 0.45)) / 0.3))
    if 'BULGE' in K:     # raised hood centre (power dome)
        top = top - _bulge(K, U, AY)
    hull = smax(side, top, K.get('k_shoulder', 0.022))
    hull = smax(hull, K['ZB'](U) - Z, 0.04)
    hull = smax(hull, K['nose_u'](AY, Z) - U, K.get('k_nose', 0.025))
    hull = smax(hull, U - K['tail_u'](AY, Z), K.get('k_tail', 0.02))
    zr = K['ZR'](U); wc, wr = K['WC'](U), K['WR'](U)
    t = np.clip((Z - zs) / np.maximum(zr - zs, 0.05), 0, 1)
    wcab = wc - (wc - wr) * t ** 1.5
    cab = smax(AY - wcab, Z - (zr - 0.05 * np.clip(AY / np.maximum(wr, 0.3), 0, 1.2) ** 2.2), K.get('k_cab', 0.06))
    cab = smax(cab, 0.6 - Z, 0.0)
    cab = smax(cab, np.maximum(K['cab_u'][0] - U, U - K['cab_u'][1]), 0.0)
    if K.get('cab_to_tail'):   # 2026-11-29 (Edgar's rear-corner circles): the roof sails ran to cab_u[1] past the rounded tail
        cab = smax(cab, U - K['tail_u'](AY, Z), K.get('k_tail', 0.02))   # corners and stuck out there as a dark folded wedge
    F = smin(hull, cab, K.get('k_join', 0.03))
    for r in K.get('recess', []):     # grille openings, lamp pockets, vents, tail panel, side scoops: (centre, half, radius, k)
        F = ssub(F, rbox(U, AY, Z, r[0], r[1], r[2]), r[3])
    for r in K.get('pockets', []):    # crisp openings cut into the nose or tail face along the car: dict(at, poly (ay, z), depth, r, k)
        F = ssub(F, pocket(U, AY, Z, K, r), r.get('k', 0.006))
    for tc in K.get('top_cuts', []):     # pocket sunk tc['depth'] below the hood / deck (floor follows the surface, so depth is even)
        d2 = _top_d2(U, AY, tc)
        if tc.get('ref') == 'cab': zt = zr - 0.05 * np.clip(AY / np.maximum(wr, 0.3), 0, 1.2) ** 2.2
        else:
            zt = zd + K.get('crown', 0.012) * (1 - np.clip(AY / 0.8, 0, 1) ** 2) + (zs - zd) * sstep((AY - K.get('peak_y', 0.45)) / 0.3)
            if 'BULGE' in K:
                zt = zt + _bulge(K, U, AY)
        F = ssub(F, np.maximum(d2, zt - tc['depth'] - Z), tc.get('k', 0.006))
    for ic in K.get('insets', []):       # shallow recess pressed into whatever surface lies in the outline (seen from the front)
        F = F + ic['depth'] * _inset_w(U, AY, Z, ic)
    for ua, R in ((S['FA'], S['ARCH_R'][0]), (S['RA'], S['ARCH_R'][1])):
        d = np.sqrt((U - ua) ** 2 + (Z - S['AZ']) ** 2)
        F = ssub(F, np.maximum(d - R, K.get('well_y', 0.42) - AY), K.get('k_arch', 0.012))
    return F


def _bulge(K, U, AY):
    """raised hood centre: height h over u in b['u']; half width hw, or (hw at the nose, hw at the cowl) for a V-shaped
    spine that narrows toward the nose; e = width of the edge (smaller = crisper crease)"""
    b = K['BULGE']; hw = b['hw']
    if isinstance(hw, (tuple, list)): hw = hw[0] + (hw[1] - hw[0]) * np.clip((U - b['u'][0]) / (b['u'][1] - b['u'][0]), 0, 1)
    return b['h'] * sstep((U - b['u'][0]) / b.get('ramp', 0.25)) * (1 - sstep((U - b['u'][1]) / 0.08)) * (1 - sstep((AY - hw) / b.get('e', 0.1)))


def _inset_w(U, AY, Z, ic):
    """0 outside an inset outline (poly in (ay, z), seen along the car, limited to u in ic['u']), 1 inside, with a crisp wall"""
    d2 = poly2d(AY, Z, ic['poly']) - ic.get('r', 0.0)
    w = ic.get('wall', 0.004)
    lim = np.maximum(ic['u'][0] - U, U - ic['u'][1])
    return sstep(-d2 / w) * sstep(-lim / 0.02)


def _top_d2(U, AY, tc):
    """plan-view distance to a top cut's outline: a rounded rectangle (c, h, r) or a polygon (poly in (u, ay), r)"""
    if 'poly' in tc: return poly2d(U, AY, tc['poly']) - tc.get('r', 0.0)
    qx = np.abs(U - tc['c'][0]) - tc['h'][0] + tc['r']; qy = np.abs(AY - tc['c'][1]) - tc['h'][1] + tc['r']
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - tc['r']


def pocket(U, AY, Z, K, r):
    """opening of outline poly (in ay, z) sunk depth metres into the nose ('at' = 'nose') or tail face, or the side
    ('at' = 'side', poly in (u, z), depth inward from the wall at hw)"""
    if r['at'] == 'side':
        d2 = poly2d(U, Z, r['poly']) - r.get('r', 0.0)
        return np.maximum(d2, (r['hw'] - r['depth']) - AY)
    d2 = poly2d(AY, Z, r['poly']) - r.get('r', 0.0)
    if r['at'] == 'nose':
        return np.maximum(d2, U - (K['nose_u'](AY, Z) + r['depth']))
    return np.maximum(d2, (K['tail_u'](AY, Z) - r['depth']) - U)


def in_pocket(u, ay, z, K, r, shrink=0.002, sunk=0.006):
    """faces inside a pocket outline and sunk below the face (walls and floor of the opening)"""
    if r['at'] == 'side':
        return (poly2d(u, z, r['poly']) < r.get('r', 0.0) - shrink) & (ay < r['hw'] - sunk)
    inside = poly2d(ay, z, r['poly']) < r.get('r', 0.0) - shrink
    if r['at'] == 'nose':
        nu_ = K['nose_u'](ay, z); return inside & (u > nu_ + sunk) & (u < nu_ + r['depth'] + 0.03)
    tu = K['tail_u'](ay, z); return inside & (u < tu - sunk) & (u > tu - r['depth'] - 0.03)


def glass_level(u, ay, z, K):
    """signed level of the window openings (negative on glass): windshield, rear window and side glass. The body mesh is
    cut exactly along its zero line (mesh.split_levelset), so glass edges are straight lines, not face staircases, and
    the window trim follows the same line"""
    W = K['glass']
    lim = K['WC'](u) - W['ws_in'] - 0.09 * np.clip((z - W['ws_z']) / 0.35, 0, 1)
    g = np.maximum.reduce([W['ws_u'][0] - u, u - W['ws_u'][1], W['ws_z'] - z, ay - lim])
    t = np.clip((u - W['rw_u'][0]) / (W['rw_u'][1] - W['rw_u'][0]), 0, 1)
    g = np.minimum(g, np.maximum.reduce([W['rw_u'][0] - u, u - W['rw_u'][1], W['rw_z'] - z, ay - (W['rw_hw'][0] + (W['rw_hw'][1] - W['rw_hw'][0]) * t)]))
    # side glass stops a pillar's width short of the windshield and rear window edges (Edgar 2026-11-28: without this
    # the windows ran into one sheet and the A and C pillars turned to glass, showing the cabin through the corners)
    pw = K.get('pillar_w', 0.06)
    rlim = W['rw_hw'][0] + (W['rw_hw'][1] - W['rw_hw'][0]) * t
    keep = np.maximum(np.where(u < W['ws_u'][1] + 0.12, lim + pw - ay, -1.0), np.where(u > W['rw_u'][0] - 0.12, rlim + K.get('pillar_w_rear', 0.12) - ay, -1.0))
    if not K.get('pillar_keep', True):
        # 2026-11-29 (Edgar: "why do you keep doing that to the windows and the A pillar"): the keep term above switches on
        # and off at fixed u, which cut a vertical step into the side glass and left a thin glass sliver under a fat A
        # pillar. Cars that set pillar_keep=False get their pillars from the side-glass outline alone, drawn in side view
        # parallel to the windshield and rear window edges
        keep = np.full_like(u, -1.0)
    for p in W['side']:
        g = np.minimum(g, np.where(ay > K.get('side_glass_ay', 0.35), np.maximum(poly2d(u, z, p), keep), 1.0))
    return g


def opening_levels(u, ay, z, K):
    """(material, signed level) for every dark opening: front and tail pockets and side vents (negative inside).
    make_body cuts the skin exactly on each zero line, like the windows, and classify paints by the same level, so the
    black edge of a grille, intake, lamp pocket or vent is a clean line instead of a ragged face staircase (2026-11-29)"""
    out = []
    for r in K.get('pockets', []):
        if not r.get('mat'): continue
        if r['at'] == 'side':
            g = poly2d(u, z, r['poly']) - r.get('r', 0.0) + 0.002 - r.get('out', 0.0); g = np.where(ay < r['hw'] - r['depth'] - 0.05, 1.0, g)
        else:
            # mf14 (Edgar's close-ups: ragged rims): the paint line sits open_out outside the opening on the smooth face,
            # so the rounded lip (too sharp for the grid, it came out saw-toothed) is all black surround, not a jagged edge
            g = poly2d(ay, z, r['poly']) - r.get('r', 0.0) - K.get('open_out', -0.002)
            if r['at'] == 'nose': g = np.where(u > K['nose_u'](ay, z) + r['depth'] + 0.04, 1.0, g)
            else: g = np.where(u < K['tail_u'](ay, z) - r['depth'] - 0.04, 1.0, g)
        out.append((r['mat'], g))
    for sc in K.get('side_cuts', []):       # dict(mat, c=(u, z), h=(half u, half z), r): vents and louvre bays in the side wall
        qx = np.abs(u - sc['c'][0]) - sc['h'][0] + sc['r']; qz = np.abs(z - sc['c'][1]) - sc['h'][1] + sc['r']
        g = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - sc['r'] - K.get('open_out', -0.002)
        out.append((sc['mat'], np.where(ay < K['HW'](u) - 0.3, 1.0, g)))
    if K.get('arch_exact'):                 # wheel-well black on an exact circle just inside the arch lip (no ragged face edge)
        S = K['SPEC']
        for ua, R in ((S['FA'], S['ARCH_R'][0]), (S['RA'], S['ARCH_R'][1])):
            d = np.hypot(u - ua, z - S['AZ']); out.append(('trim_black_satin', np.where(ay < K['HW'](u) - 0.02, d - (R - 0.004), 1.0)))
    for ic in K.get('insets', []):
        g = poly2d(ay, z, ic['poly']) - ic.get('r', 0.0) - 0.003      # paint line just outside the wall, on the smooth face
        out.append((ic['mat'], np.where((u < ic['u'][0]) | (u > ic['u'][1]), 1.0, g)))
    for tc in K.get('top_cuts', []):        # dict(mat, c=(u, ay), h=(half u, half ay), r, zmin): vents and louvre bays in the hood or deck (seen from above)
        g = _top_d2(u, ay, tc) - K.get('open_out', -0.002)
        out.append((tc['mat'], np.where(z < tc.get('zmin', 0.6), 1.0, g)))
    return out


def crease_levels(u, ay, z, K):
    """signed levels whose zero lines are the body's crisp creases: the shoulder (where the side wall meets the top,
    the smax in field) and the character crease (z = ZC, where the wall turns from leaning in to tucking under).
    make_body cuts the skin along them and decimates each side separately, so a row of triangle edges runs exactly on
    every crease and the reflection breaks there cleanly instead of smearing across big triangles"""
    S = K['SPEC']; zc, zs = K['ZC'](u), K['ZS'](u)
    hw = K['HW'](u) + flare_add(K, u, z) * sstep((zs + 0.02 - z) / 0.12)
    up = np.clip((z - zc) / np.maximum(zs - zc, 0.03), 0, 1.4)
    dn = np.clip((zc - z) / np.maximum(zc - K.get('zsill', 0.22), 0.05), 0, 1.2)
    side = ay - (hw - K['LEAN_UP'](u) * up ** 1.15 - K['TUCK'](u) * dn ** 1.6)
    zd = K['ZD'](u)
    top = z - (zd + K.get('crown', 0.012) * (1 - np.clip(ay / 0.8, 0, 1) ** 2) + (zs - zd) * sstep((ay - K.get('peak_y', 0.45)) / 0.3))
    if 'BULGE' in K:
        top = top - _bulge(K, u, ay)
    return [side - top, np.where(ay > 0.45, z - zc, 1.0)]


def classify(c, n, K):
    u, y, z = c[:, 0], c[:, 1], c[:, 2]; ay = np.abs(y); nu, ny, nz = n[:, 0], n[:, 1], n[:, 2]; S = K['SPEC']
    m = np.full(len(c), 'paint_gloss', dtype=object)
    sidef = np.abs(ny) > 0.35
    for rule in K.get('paint_rules', []):      # (material, fn(u, ay, z, nu, ny, nz) -> mask), applied in order
        m[rule[1](u, ay, z, nu, ny, nz)] = rule[0]
    W = K['glass']
    if K.get('exact_glass', True):
        m[glass_level(u, ay, z, K) < 0] = 'glass_tinted'
        ws = rw = sg = np.zeros(len(c), bool)
    else:
        ws = (u > W['ws_u'][0]) & (u < W['ws_u'][1]) & (z > W['ws_z']) & (nz > 0.25) & (ay < K['WC'](u) - W['ws_in'] - 0.09 * np.clip((z - W['ws_z']) / 0.35, 0, 1))
        rw = (u > W['rw_u'][0]) & (u < W['rw_u'][1]) & (nz > 0.4) & (ay < W['rw_hw'][0] + (W['rw_hw'][1] - W['rw_hw'][0]) * np.clip((u - W['rw_u'][0]) / (W['rw_u'][1] - W['rw_u'][0]), 0, 1)) & (z > W['rw_z'])
        sg = sidef & np.any([_in_poly(u, z, p) for p in W['side']], axis=0)
    m[ws | rw | sg] = 'glass_tinted'
    for rule in K.get('late_rules', []):
        m[rule[1](u, ay, z, nu, ny, nz)] = rule[0]
    if K.get('exact_openings', False):
        for mat, g in opening_levels(u, ay, z, K): m[g < 0] = mat
    else:
        for r in K.get('pockets', []):
            if r.get('mat'): m[in_pocket(u, ay, z, K, r)] = r['mat']
    for ua, R in ((S['FA'], S['ARCH_R'][0]), (S['RA'], S['ARCH_R'][1])):
        d = np.hypot(u - ua, z - S['AZ']); m[(d < (R - 0.004 if K.get('arch_exact') else R + 0.005)) & (ay < K['HW'](u) - 0.02)] = 'trim_black_satin'
    m[(nz < -0.5) & (z < 0.42)] = 'underbody'
    return m


class Body:
    """module-like wrapper so parts and tools can use B.field / B.SPEC / B.K"""
    def __init__(self, K):
        self.K = K; self.SPEC = K['SPEC']
        for k, v in K.items():
            if k.isupper(): setattr(self, k, v)
    def field(self, G): return field(G, self.K)
    def classify(self, c, n): return classify(c, n, self.K)
    def glass_level(self, P): return glass_level(P[:, 0], np.abs(P[:, 1]), P[:, 2], self.K)
    def opening_levels(self, P): return [g for _, g in opening_levels(P[:, 0], np.abs(P[:, 1]), P[:, 2], self.K)]
    def crease_levels(self, P): return crease_levels(P[:, 0], np.abs(P[:, 1]), P[:, 2], self.K)
