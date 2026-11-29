"""Shared part builders for the pony cars (all placed on the real body surface by probing the body field)."""
import bmesh, math
import numpy as np
from mathutils import Vector
from . import blib
from .blib import box, lathe, tube, sweep, obj, wheel
from .field import surface


class Ctx:
    def __init__(self, B):
        self.B = B; self.S = B.SPEC; self.L = B.SPEC['L']

    def V(self, u, y, z): return Vector((y, self.L / 2 - u, z))

    def surf(self, p, d, span=1.5): return surface(self.B.field, p, d, span)

    def on_side(self, u, z, off=0.004, y0=1.3):
        p = self.surf((u, y0, z), (0, -1, 0), 1.3)
        return None if p is None else (u, p[1] + off, z)

    def normal(self, q, h=0.0015):
        """outward unit normal of the body at car point q = (u, y, z), from the field gradient"""
        from .field import Pts
        q = np.asarray(q, float); g = np.zeros(3)
        for a in range(3):
            d = np.zeros(3); d[a] = h
            g[a] = (self.B.field(Pts(*(q + d)[:, None]))[0] - self.B.field(Pts(*(q - d)[:, None]))[0]) / (2 * h)
        return g / max(np.linalg.norm(g), 1e-9)

    def nose_pt(self, y, z, off=0.0):
        p = self.surf((-0.3, y, z), (1, 0, 0)); return None if p is None else self.V(p[0] - off, y, z)

    def tail_pt(self, y, z, off=0.0):
        p = self.surf((self.L + 0.3, y, z), (-1, 0, 0)); return None if p is None else self.V(p[0] + off, y, z)


def wheels(C, rr, widths, style, mats, R=None, track=None):
    S = C.S; L = C.L; R = R or S['TYRE_R']; tr = track or S['TRACK']
    for nm, u, sx in (('wheel_FL', S['FA'], -1), ('wheel_FR', S['FA'], 1), ('wheel_RL', S['RA'], -1), ('wheel_RR', S['RA'], 1)):
        trk = tr[0 if u < 2 else 1] if isinstance(tr, (tuple, list)) else tr
        wheel(nm, (sx * trk / 2, L / 2 - u, S['AZ']), R, rr, widths[0] if u < 2 else widths[1], style, sx, mats=mats)


def bumper(C, name, front, z, sec, mat, out=0.012, wrap=0.3, ymax=0.86):
    pts = []
    for y in np.linspace(ymax + 0.04, -ymax - 0.04, 41):
        if abs(y) > ymax: continue
        p = C.nose_pt(y, z, out) if front else C.tail_pt(y, z, out)
        if p is not None: pts.append(p)
    side = []
    us = np.linspace(0.08, wrap, 6) if front else np.linspace(C.L - 0.08, C.L - wrap, 6)
    for u in us:
        q = C.on_side(u, z, 0.006)
        if q: side.append(q)
    if front:
        path = [C.V(u, y, zz) for u, y, zz in reversed(side)] + pts + [C.V(u, -y, zz) for u, y, zz in side]
    else:
        path = [C.V(u, y, zz) for u, y, zz in reversed(side)] + pts + [C.V(u, -y, zz) for u, y, zz in side]
    bm = bmesh.new(); sweep(bm, path, sec, 0); return obj(name, bm, [mat], sharp=60)


def window_trim(C, polys, mat='chrome', r=0.008, name='trim_windows'):
    bm = bmesh.new()
    for poly in polys:
        P = np.array(poly + [poly[0]]); line = []
        for (u0, z0), (u1, z1) in zip(P[:-1], P[1:]):
            for t in np.linspace(0, 1, 14, endpoint=False):
                q = C.on_side(u0 + (u1 - u0) * t, z0 + (z1 - z0) * t, 0.003)
                if q: line.append(q)
        if len(line) < 4: continue
        line.append(line[0])
        for sx in (1, -1): tube(bm, [C.V(u, sx * y, z) for u, y, z in line], r, 6, 0, caps=False)
    return obj(name, bm, [mat])


def side_lines(C, us, z0, z1, name='shut_lines', lean=0.03):
    bm = bmesh.new()
    for sx in (1, -1):
        for uu in us:
            # dense samples, lifted a touch: with 14 samples the tube dipped into the curved skin and showed as broken bits
            ln = [q for q in (C.on_side(uu - lean * (z - 0.3), z, 0.0) for z in np.linspace(z0, z1, 64)) if q]
            # mf21 (Edgar's close-ups: shut lines broken into dashes near the belt): lift along the surface normal,
            # not sideways, so the line stays on the skin where the side turns in towards the shoulder
            ln = [tuple(np.asarray(q) + 0.0026 * C.normal(q)) for q in ln]
            if len(ln) > 2: tube(bm, [C.V(u, sx * y, z) for u, y, z in ln], 0.0034, 6, 0)
    return obj(name, bm, ['trim_black_gloss'])


def handles(C, u, z, mat='chrome'):
    bm = bmesh.new()
    for sx in (1, -1):
        h = C.on_side(u, z, 0.01)
        if h: box(bm, C.V(h[0], sx * h[1], h[2]), (0.006, 0.06, 0.01), 0)
    return obj('door_handles', bm, [mat])


def mirrors(C, u, z, mat='paint_gloss', size=1.0, name='mirrors'):
    bm = bmesh.new()
    for sx in (1, -1):
        m = C.on_side(u, z, 0.0)
        if not m: continue
        c = C.V(m[0], sx * (m[1] + 0.075 * size), m[2] + 0.06 * size)
        lathe(bm, [(-0.07 * size, 0.0), (-0.05 * size, 0.035 * size), (0.0, 0.048 * size), (0.03 * size, 0.045 * size), (0.035 * size, 0.0)], 16, 0, axis_pos=tuple(c), axis='y')
        tube(bm, [C.V(m[0], sx * (m[1] - 0.01), m[2]), c + Vector((0, 0, -0.03 * size))], 0.012, 6, 0)
    return obj(name, bm, [mat])


def exhaust(C, ys, z, r=0.03, u_in=0.2, name='exhaust'):
    bm = bmesh.new()
    for y in ys:
        lathe(bm, [(0.0, r), (0.13, r * 1.12), (0.13, r * 0.9), (0.02, r * 0.85)], 18, 0, axis_pos=(y, -C.L / 2 + u_in, z), axis='y')
    return obj(name, bm, ['exhaust_tip'])


def round_lamps(C, centres, rad, u, name='light_head', halo=False):
    """round lamps facing forward: chrome/black bezel, reflector, clear lens; halo = glowing ring (restomod)"""
    bm = bmesh.new(); base = C.L / 2 - u
    for (y, z) in centres:
        n0 = len(bm.verts)
        lathe(bm, [(0.0, rad * 1.08), (0.012, rad * 1.1), (0.022, rad * 1.02), (0.02, rad * 0.95)], 36, 0, axis='y')
        lathe(bm, [(0.0, rad * 0.95), (0.016, rad * 0.8), (0.024, rad * 0.45), (0.027, 0.0)], 36, 1, axis='y')
        if halo: lathe(bm, [(0.026, rad * 0.86), (0.03, rad * 0.86), (0.03, rad * 0.74), (0.026, rad * 0.74)], 36, 2, axis='y')
        for v in bm.verts[n0:]: v.co += Vector((y, base, z))
    return obj(name, bm, ['trim_black_gloss' if halo else 'chrome', 'lens_clear', 'led_drl'])


def rbox(bm, c, h, mi=0, bev=0.02, rot=None):
    """box with rounded (bevelled) edges"""
    vs = box(bm, c, h, mi, rot)
    es = list({e for v in vs for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=es, offset=min(bev, *[x * 0.9 for x in h]), segments=2, affect='EDGES', profile=0.5)


def _rot_about(bm, verts, M, c):
    for v in verts: v.co = M @ (v.co - c) + c


def interior(C, seat='interior_seat_satin', trim='interior_satin', accent='rim_metal', cage=False, rear=True, wheel_r=0.185):
    """cabin seen through the glass: floor, dash with gauge hood and screen, steering wheel, door cards, two bucket
    seats (+ rear seats), console, headliner, parcel shelf; cage = roll cage (track car). Left-hand drive."""
    from mathutils import Matrix
    K = C.B.K; W = K['glass']; V = C.V; uc = W['ws_u'][0]; zw = W['ws_z']; ZR, WC, ZS = K['ZR'], K['WC'], K['ZS']
    uf = uc + 0.04; ub = uc + 2.05 if rear else uc + 1.55; zf = 0.30
    bm = bmesh.new()                                  # 0 trim, 1 seat, 2 accent, 3 screen
    ib = lambda c, h, mi: box(bm, c, (h[1], h[0], h[2]), mi)                 # sizes given as (along car, across, up)
    ibr = lambda c, h, mi, bev: rbox(bm, c, (h[1], h[0], h[2]), mi, bev)
    # floor + transmission tunnel
    ib(V((uf + ub) / 2, 0, zf), ((ub - uf) / 2, 0.72, 0.02), 0)
    ibr(V((uf + ub - 0.5) / 2, 0, zf + 0.09), ((ub - uf - 0.5) / 2, 0.11, 0.09), 0, 0.04)
    # dash: main body, padded top, gauge hood over the driver, centre screen, vents
    ud = uc + 0.2
    ibr(V(ud, 0, zw - 0.15), (0.17, 0.70, 0.12), 0, 0.05)
    ibr(V(ud + 0.02, 0, zw - 0.03), (0.14, 0.68, 0.03), 0, 0.025)
    ibr(V(ud + 0.13, -0.37, zw + 0.0), (0.06, 0.17, 0.05), 0, 0.03)
    ib(V(ud + 0.2, -0.37, zw - 0.04), (0.004, 0.14, 0.04), 3)
    ib(V(ud + 0.17, 0.0, zw - 0.08), (0.012, 0.11, 0.065), 3)
    for y in (-0.6, -0.08, 0.08, 0.6): ibr(V(ud + 0.17, y, zw - 0.15), (0.01, 0.045, 0.02), 2, 0.008)
    # console between the seats with a shifter
    uw = uc + 1.0
    ibr(V(uw - 0.05, 0, zf + 0.25), (0.42, 0.1, 0.06), 0, 0.03)
    tube(bm, [V(uw - 0.25, 0, zf + 0.3), V(uw - 0.27, 0, zf + 0.42)], 0.008, 6, 2)
    lathe(bm, [(-0.02, 0.0), (-0.02, 0.022), (0.02, 0.022), (0.02, 0.0)], 10, 2, axis_pos=tuple(V(uw - 0.27, 0, zf + 0.44)), axis='z')
    # bucket seats: cushion, backrest leaning back, side bolsters, head restraint
    for y in (-0.37, 0.37):
        ibr(V(uw, y, zf + 0.18), (0.25, 0.22, 0.06), 1, 0.04)
        R = Matrix.Rotation(math.radians(-16), 3, 'X'); cb = V(uw + 0.3, y, zf + 0.5)
        n0 = len(bm.verts); ibr(cb, (0.07, 0.23, 0.3), 1, 0.05)
        for yy in (-0.2, 0.2): ibr(cb + Vector((yy, 0.02, -0.02)), (0.06, 0.04, 0.24), 1, 0.03)
        ibr(cb + Vector((0, 0.01, 0.38)), (0.05, 0.12, 0.08), 1, 0.035)
        bm.verts.ensure_lookup_table(); _rot_about(bm, bm.verts[n0:], R, cb)
        for yy in (-0.19, 0.19): ibr(V(uw, y + yy, zf + 0.25), (0.22, 0.04, 0.06), 1, 0.03)
    if rear:
        ur = uc + 1.72
        for y in (-0.36, 0.36):
            ibr(V(ur, y, zf + 0.15), (0.2, 0.22, 0.06), 1, 0.04)
            cb = V(ur + 0.22, y, zf + 0.4); n0 = len(bm.verts); ibr(cb, (0.06, 0.22, 0.24), 1, 0.05)
            bm.verts.ensure_lookup_table(); _rot_about(bm, bm.verts[n0:], Matrix.Rotation(math.radians(-24), 3, 'X'), cb)
    # parcel shelf + back bulkhead
    us = ub - 0.12; zs = float(ZS(us)) + 0.04
    ib(V(us + 0.25, 0, zs), (0.3, 0.6, 0.015), 0)
    ib(V(ub + 0.5, 0, (zf + zs) / 2), (0.02, 0.68, (zs - zf) / 2), 0)
    # door cards with armrest and a bright handle strip
    for sx in (-1, 1):
        for u0, u1 in ((uc + 0.3, uc + 1.4),):
            uu = np.linspace(u0, u1, 8); path = [V(u, sx * (float(WC(u)) - 0.1), float(ZS(u)) - 0.22) for u in uu]
            sweep(bm, path, [(-0.02, -0.2), (0.02, -0.2), (0.02, 0.2), (-0.02, 0.2)], 0)
            ib(V((u0 + u1) / 2 + 0.1, sx * (float(WC(uw)) - 0.15), float(ZS(uw)) - 0.18), (0.25, 0.04, 0.025), 1)
            ib(V(u0 + 0.25, sx * (float(WC(u0)) - 0.13), float(ZS(u0)) - 0.08), (0.06, 0.006, 0.012), 2)
    # headliner under the roof
    us_ = np.linspace(W['ws_u'][1] - 0.08, ub, 10); ys = np.linspace(-1, 1, 7); g = []
    for u in us_:
        hw = float(K['WR'](u)) - 0.08; g.append([bm.verts.new(V(u, y * hw, float(ZR(u)) - 0.05 - 0.02 * (1 - y * y))) for y in ys])
    for i in range(len(us_) - 1):
        for k in range(len(ys) - 1): bm.faces.new((g[i][k], g[i][k + 1], g[i + 1][k + 1], g[i + 1][k])).material_index = 0
    # steering wheel: rim, three spokes, hub, column (tilted back 22 degrees)
    cw = V(uc + 0.55, -0.37, zw - 0.1); n0 = len(bm.verts)
    lathe(bm, [(math.cos(a) * 0.016, wheel_r + math.sin(a) * 0.016) for a in np.linspace(0, 2 * math.pi, 9)], 28, 0, axis_pos=tuple(cw), axis='y')
    lathe(bm, [(-0.02, 0.0), (-0.02, 0.05), (0.02, 0.05), (0.02, 0.0)], 12, 0, axis_pos=tuple(cw), axis='y')
    for a in (0, 2.4, -2.4): box(bm, cw + Vector((math.sin(a) * wheel_r * 0.55, 0, -math.cos(a) * wheel_r * 0.55 + 0.0)), (0.008 + abs(math.sin(a)) * 0.0, 0.008, wheel_r * 0.5), 2 if a == 0 else 0,
                                 rot=Matrix.Rotation(-a, 3, 'Y'))
    bm.verts.ensure_lookup_table(); _rot_about(bm, bm.verts[n0:], Matrix.Rotation(math.radians(-22), 3, 'X'), cw)
    tube(bm, [cw + Vector((0, -0.03, -0.01)), V(ud + 0.1, -0.37, zw - 0.2)], 0.035, 8, 0)
    mats = [trim, seat, accent, 'trim_black_gloss']
    if cage:   # main hoop behind the seats, door bars, diagonal
        uh = uw + 0.45; pts = []
        for y in np.linspace(-0.62, 0.62, 9):
            zt = float(ZR(uh)) - 0.09 - 0.05 * (abs(y) / 0.62) ** 4; pts.append(V(uh, y, zt))
        tube(bm, [V(uh, -0.62, zf)] + pts + [V(uh, 0.62, zf)], 0.022, 8, 2)
        for sx in (-1, 1):
            tube(bm, [V(uh, sx * 0.6, float(ZR(uh)) - 0.14), V(uc + 0.45, sx * 0.62, zw + 0.02), V(uc + 0.2, sx * 0.62, zf + 0.15)], 0.02, 8, 2)
            tube(bm, [V(uh, sx * 0.62, zf + 0.35), V(uc + 0.4, sx * 0.64, zf + 0.35)], 0.02, 8, 2)
            tube(bm, [V(uh, sx * 0.55, float(ZR(uh)) - 0.12), V(ub + 0.4, sx * 0.55, zf + 0.25)], 0.02, 8, 2)
        tube(bm, [V(uh, -0.6, float(ZR(uh)) - 0.12), V(uh, 0.6, zf + 0.1)], 0.02, 8, 2)
    return obj('interior', bm, mats, sharp=40)


def top_pt(C, u, y, off=0.0015):
    p = C.surf((u, y, 1.9), (0, 0, -1), 1.9); return None if p is None else C.V(u, y, p[2] + off)


def panel_seams(C, hood=None, deck=None, r=0.0032, name='panel_seams'):
    """thin dark gaps round the hood and the boot lid. hood/deck = (u0, u1, half width): two lengthwise lines at
    +/- half width and a cross line at u1 (hood) or u0 (deck)"""
    bm = bmesh.new()
    for spec, cross in ((hood, 1), (deck, 0)):
        if not spec: continue
        u0, u1, hw = spec
        for sx in (1, -1):
            ln = [q for q in (top_pt(C, u, sx * hw) for u in np.linspace(u0, u1, 16)) if q]
            if len(ln) > 2: tube(bm, ln, r, 4, 0, caps=False)
        uc = u1 if cross else u0
        ln = [q for q in (top_pt(C, uc, y) for y in np.linspace(-hw, hw, 17)) if q]
        if len(ln) > 2: tube(bm, ln, r, 4, 0, caps=False)
    return obj(name, bm, ['trim_black_gloss'])


def wipers(C, u, span=0.42, mat='trim_black_satin'):
    """two wiper arms parked along the bottom of the windshield"""
    bm = bmesh.new()
    for y0 in (-0.5, 0.06):
        pts = [q for q in (top_pt(C, u + 0.015 * t, y0 + span * t, 0.012) for t in np.linspace(0, 1, 6)) if q]
        if len(pts) > 2:
            tube(bm, pts, 0.006, 6, 0)
            tube(bm, [p + Vector((0, 0.012, 0.004)) for p in pts], 0.004, 4, 0)
    return obj('wipers', bm, [mat])


def fuel_door(C, u, z, r=0.075, side=1, mat='chrome'):
    """round fuel filler on the rear quarter (ring + cap)"""
    q = C.on_side(u, z, 0.002)
    if not q: return None
    bm = bmesh.new(); c = C.V(q[0], side * q[1], q[2])
    lathe(bm, [(0.0, r), (0.006, r), (0.006, r * 0.86), (0.0, r * 0.86)], 28, 0, axis_pos=tuple(c), axis='x')
    lathe(bm, [(0.0, r * 0.84), (0.004, r * 0.8), (0.006, 0.0)], 28, 1, axis_pos=tuple(c), axis='x')
    if side < 0:
        for v in bm.verts: v.co.x = 2 * c.x - v.co.x
    return obj('fuel_door', bm, [mat, 'trim_black_gloss'])


def side_markers(C, uf, ur, z, mats=('lens_amber', 'lens_red')):
    bm = bmesh.new()
    for (u, mi) in ((uf, 0), (ur, 1)):
        for sx in (1, -1):
            q = C.on_side(u, z, 0.002)
            if q: box(bm, C.V(q[0], sx * q[1], q[2]), (0.004, 0.035, 0.012), mi)
    return obj('side_markers', bm, list(mats))


def handle_flush(C, u, z, mat='trim_black_gloss'):
    """modern flush door handle: a dark pull bar in a shallow scoop"""
    bm = bmesh.new()
    for sx in (1, -1):
        h = C.on_side(u, z, 0.0015)       # 2026-11-29 (Edgar close-up): sat 4 mm proud as a black box; now a slim bar on the skin
        if h: box(bm, C.V(h[0], sx * h[1], h[2]), (0.0035, 0.07, 0.011), 0)
    return obj('door_handles', bm, [mat])


def mirror_modern(C, u, z, mat='paint_gloss', base='trim_black_gloss'):
    """modern aero mirror: a teardrop housing (round nose, flat back) swept across the car, the mirror glass set
    inside the back face with a body-colour rim, on one slim blade arm from the door-top corner.
    mf21 (Edgar 2026-11-29 13:54 close-ups: "way wrong" on both cars): the old one was a rounded box with a flat
    glass slab stuck on its back and a round tube arm"""
    blib.mat('mirror_glass', (0.80, 0.82, 0.85), 1.0, 0.04)
    bm = bmesh.new(); SPAN, D, H, AB = 0.19, 0.105, 0.05, 0.028
    for sx in (1, -1):
        m = C.on_side(u, z, 0.0)
        if not m: continue
        y0 = m[1] + 0.05; uc = m[0] + 0.02; zc = m[2] + 0.085
        ts = np.linspace(0.0, 1.0, 15)
        def scl(t):                       # full size over most of the span, rounding off at both ends
            e = abs(2 * t - 1); return max(0.18, (1 - e ** 5) ** 0.35) * (0.92 + 0.08 * t)
        order = ts if sx > 0 else ts[::-1]                 # path always runs +x so the section axes agree on both sides
        path = [C.V(uc, sx * (y0 + SPAN * t), zc) for t in order]
        sc = [scl(t) for t in order]
        def sec(i, n=20):
            k = sc[i]; pts = []
            for th in np.linspace(0, math.pi, n):          # a: + is rearward, b: up
                pts.append((AB - D * math.sin(th) ** 0.8 * k, H * math.cos(th) * k))
            return pts
        sweep(bm, path, sec, 0, caps=True, up=Vector((0, 0, 1)))
        # glass: a curved strip just proud of the flat back face, inset from its edges
        g = [i for i, t in enumerate(order) if 0.08 < t < 0.92]
        top, bot = [], []
        for i in g:
            k = sc[i]; p = path[i] + Vector((0, -(AB + 0.0015), 0))
            top.append(bm.verts.new(p + Vector((0, 0, (H - 0.009) * k)))); bot.append(bm.verts.new(p + Vector((0, 0, -(H - 0.009) * k))))
        for a in range(len(g) - 1):
            f = bm.faces.new((bot[a], bot[a + 1], top[a + 1], top[a]) if sx > 0 else (top[a], top[a + 1], bot[a + 1], bot[a])); f.material_index = 2
        # slim blade arm from the door-top corner up and out to the housing's inboard underside
        b0 = C.V(m[0] + 0.01, sx * (m[1] - 0.004), m[2] + 0.004); b1 = C.V(uc + 0.005, sx * (y0 + 0.03), zc - 0.03)
        arm = [b0, b0.lerp(b1, 0.5) + Vector((0, 0, 0.012)), b1]
        if sx < 0: arm = arm[::-1]
        sweep(bm, arm, [(-0.028, -0.006), (0.022, -0.006), (0.026, 0.0), (0.022, 0.006), (-0.028, 0.006), (-0.032, 0.0)], 1, up=Vector((0, 0, 1)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return obj('mirrors', bm, [mat, base, 'mirror_glass'], sharp=60)


def grille_eggcrate(C, hw, z0, z1, py=0.05, pz=0.04, mat='trim_black_gloss', name='grille_insert'):
    """classic egg-crate grille: thin horizontal and vertical bars just in front of the grille opening's floor"""
    bm = bmesh.new()
    for z in np.arange(z0 + pz / 2, z1 - 0.005, pz):
        pts = [q for q in (C.surf((-0.4, y, z), (1, 0, 0), 2.0) for y in np.linspace(-hw, hw, 21)) if q is not None]
        if len(pts) > 2: sweep(bm, [C.V(p[0] - 0.018, p[1], z) for p in pts][::-1], [(-0.012, -0.003), (0.012, -0.003), (0.012, 0.003), (-0.012, 0.003)], 0)
    for y in np.arange(-hw + py / 2, hw, py):
        p = C.surf((-0.4, y, (z0 + z1) / 2), (1, 0, 0), 2.0)
        if p is not None: box(bm, C.V(p[0] - 0.018, y, (z0 + z1) / 2), (0.003, 0.012, (z1 - z0) / 2), 0)
    return obj(name, bm, [mat])
