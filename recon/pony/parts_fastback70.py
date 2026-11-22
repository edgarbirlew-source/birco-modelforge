"""'70 fastback parts: chrome blade bumpers that wrap the corners, round lamps set inside the grille, amber lamps,
shaker scoop, three-bar tail lamps in the recessed panel, chrome window and rocker trim, racing mirrors,
five-slot chrome wheels."""
import bmesh, math
import numpy as np
from mathutils import Vector
from . import blib
from . import common as cm
from .blib import box, lathe, tube, sweep, obj, mirror_x, wheel
from .field import surface


def materials():
    blib.std_mats((0.88, 0.30, 0.012), 0.25, 0.16)
    blib.mat('interior_seat_satin', (0.03, 0.03, 0.032), 0.0, 0.42)   # black vinyl high-backs


def build(B):
    S = B.SPEC; L = S['L']; V = lambda u, y, z: Vector((y, L / 2 - u, z))
    surf = lambda p, d, span=1.5: surface(B.field, p, d, span)
    cm.interior(cm.Ctx(B), wheel_r=0.195)
    # wheels
    for nm, u, sx in (('wheel_FL', S['FA'], -1), ('wheel_FR', S['FA'], 1), ('wheel_RL', S['RA'], -1), ('wheel_RR', S['RA'], 1)):
        wheel(nm, (sx * S['TRACK'] / 2, L / 2 - u, S['AZ']), S['TYRE_R'], 0.205, 0.235 if u < 2 else 0.25, 'rally', sx, mats=('rubber_tyre', 'rim_polished', 'rim_polished', 'brake_disc', 'caliper', 'trim_black_satin'))

    def plan_path(z, front, out, wrap):
        """bumper line in plan at height z: across the nose/tail, then wrapping back along each side"""
        pts = []
        for y in np.linspace(0.9, -0.9, 37):
            if abs(y) > 0.86: continue
            p = surf((-0.3, y, z), (1, 0, 0)) if front else surf((L + 0.3, y, z), (-1, 0, 0))
            if p is not None: pts.append(V(p[0] - out if front else p[0] + out, y, z))
        side = []
        for u in (np.linspace(0.1, wrap, 6) if front else np.linspace(L - 0.1, L - wrap, 6)):
            p = surf((u, 1.2, z), (0, -1, 0))
            if p is not None: side.append((u, p[1] + 0.006))
        right = [V(u, y, z) for u, y in reversed(side)]; left = [V(u, -y, z) for u, y in side]
        return right + pts + left

    # ---- front bumper: thin chrome blade, wraps to the wheel arch
    bm = bmesh.new()
    path = plan_path(0.495, True, 0.012, 0.30)
    sec = [(-0.01, -0.04), (0.03, -0.042), (0.052, -0.02), (0.058, 0.01), (0.045, 0.038), (0.01, 0.045), (-0.01, 0.04)]
    sweep(bm, path, sec, 0)
    obj('bumper_F', bm, ['chrome'], sharp=60)
    # ---- rear bumper
    bm = bmesh.new()
    pts = []
    for y in np.linspace(0.86, -0.86, 35):
        p = surf((L + 0.3, y, 0.56), (-1, 0, 0))
        if p is not None: pts.append(V(p[0] + 0.012, y, 0.56))
    sweep(bm, pts, [(-0.01, -0.035), (0.03, -0.036), (0.048, -0.012), (0.05, 0.012), (0.035, 0.034), (-0.01, 0.036)], 0)
    obj('bumper_R', bm, ['chrome'], sharp=60)

    # ---- headlamps (round, chrome bezel) and amber parking lamps inside the grille
    bm = bmesh.new()
    for sx in (1, -1):
        c = (sx * 0.565, 0, 0.665)
        lathe(bm, [(0.0, 0.0), (0.0, 0.098), (0.012, 0.1), (0.022, 0.093), (0.024, 0.084)], 36, 0, axis_pos=(0, 0, 0), axis='y')     # bezel
        for v in bm.verts[-36 * 5:]: v.co += Vector(c) + Vector((0, L / 2 - 0.085, 0))
        lathe(bm, [(0.0, 0.085), (0.018, 0.07), (0.026, 0.04), (0.029, 0.0)], 36, 1, axis='y')
        for v in bm.verts[-36 * 4:]: v.co += Vector(c) + Vector((0, L / 2 - 0.085, 0))
    obj('light_head', bm, ['chrome', 'lens_clear'])
    bm = bmesh.new()
    for sx in (1, -1):
        box(bm, (sx * 0.32, L / 2 - 0.095, 0.67), (0.06, 0.012, 0.028), 0)
    obj('light_park', bm, ['lens_amber'])
    # grille: chrome surround lip just inside the opening + a thin horizontal bar
    bm = bmesh.new(); G = B.GR
    ring = [(G['hw'] - 0.01, G['z0'] + 0.01), (G['hw'] - 0.01, G['z1'] - 0.01), (-(G['hw'] - 0.01), G['z1'] - 0.01), (-(G['hw'] - 0.01), G['z0'] + 0.01)]
    loop = []
    for (y0, z0), (y1, z1) in zip(ring, ring[1:] + ring[:1]):
        for t in np.linspace(0, 1, 12, endpoint=False):
            y, z = y0 + (y1 - y0) * t, z0 + (z1 - z0) * t; loop.append(V(0.03, y, z))
    loop.append(loop[0]); tube(bm, loop, 0.007, 6, 0, caps=False)
    obj('grille_trim', bm, ['chrome'])

    # ---- shaker scoop through the hood (matte black)
    bm = bmesh.new(); u0, u1 = 1.02, 1.40
    zb = B.ZD(np.array([u0]))[0] - 0.01
    def sec(i):
        t = i / 8; h = 0.12 * math.sin(math.pi * min(1, t * 1.6) / 2) ** 0.6; w = 0.15 + 0.03 * t
        return [(-w, 0), (-w, h * 0.75), (-w * 0.7, h), (w * 0.7, h), (w, h * 0.75), (w, 0)]
    path = [V(u0 + (u1 - u0) * i / 8, 0, zb + 0.01 * i / 8) for i in range(9)][::-1]
    sweep(bm, path, sec, 0, up=Vector((0, 0, 1)))
    box(bm, (0, L / 2 - u0 + 0.005, zb + 0.075), (0.13, 0.008, 0.032), 1)
    obj('hood_scoop', bm, ['livery_stripe', 'grille_mesh'], sharp=50)

    # ---- tail lamps: three vertical bars each side, chrome fuel cap in the centre
    bm = bmesh.new()
    for sx in (1, -1):
        for yc in (0.30, 0.43, 0.56):
            box(bm, (sx * yc, L / 2 - B.TR['back'] - 0.004, 0.745), (0.05, 0.01, 0.085), 0)
    lathe(bm, [(0.0, 0.0), (0.0, 0.05), (-0.012, 0.045), (-0.016, 0.0)], 24, 1, axis='y')
    for v in bm.verts[-24 * 4:]: v.co += Vector((0, L / 2 - B.TR['back'] - 0.003, 0.745))
    obj('light_tail', bm, ['lens_red', 'chrome'])

    # ---- chrome trim round the side glass, rocker molding, door handles, door shut lines
    def on_side(u, z, off=0.004, y0=1.2):
        p = surf((u, y0, z), (0, -1, 0))
        return None if p is None else (u, p[1] + off, z)
    bm = bmesh.new()
    for poly in (B.SIDE_GLASS, B.QTR_GLASS):
        P = np.array(poly + [poly[0]]); line = []
        for (u0, z0), (u1, z1) in zip(P[:-1], P[1:]):
            for t in np.linspace(0, 1, 14, endpoint=False):
                q = on_side(u0 + (u1 - u0) * t, z0 + (z1 - z0) * t, 0.003)
                if q: line.append(q)
        line.append(line[0])
        for sx in (1, -1): tube(bm, [V(u, sx * y, z) for u, y, z in line], 0.008, 6, 0, caps=False)
    for sx in (1, -1):
        rk = [q for q in (on_side(u, 0.285, 0.004) for u in np.linspace(1.36, 3.26, 24)) if q]
        tube(bm, [V(u, sx * y, z) for u, y, z in rk], 0.011, 6, 0)
        h = on_side(2.82, 0.83, 0.01)
        if h: box(bm, V(h[0], sx * h[1], h[2]), (0.006, 0.06, 0.01), 0)
    obj('trim_chrome', bm, ['chrome'])
    bm = bmesh.new()
    for sx in (1, -1):
        for uu in (1.93, 3.01):
            ln = [q for q in (on_side(uu - 0.03 * (z - 0.3), z, 0.001) for z in np.linspace(0.27, 0.9, 14)) if q]
            tube(bm, [V(u, sx * y, z) for u, y, z in ln], 0.0035, 4, 0)
    obj('shut_lines', bm, ['trim_black_gloss'])

    # ---- body-colour racing mirrors on the doors
    bm = bmesh.new()
    for sx in (1, -1):
        m = on_side(2.02, 0.93, 0.0)
        if not m: continue
        c = V(m[0], sx * (m[1] + 0.07), m[2] + 0.06)
        lathe(bm, [(-0.07, 0.0), (-0.05, 0.035), (0.0, 0.045), (0.03, 0.042), (0.035, 0.0)], 16, 0, axis_pos=tuple(c), axis='y')
        tube(bm, [V(m[0], sx * (m[1] - 0.01), m[2]), c + Vector((0, 0, -0.03))], 0.012, 6, 0)
    obj('mirrors', bm, ['paint_gloss'])

    # ---- twin exhaust tips under the rear valance
    bm = bmesh.new()
    for sx in (1, -1):
        lathe(bm, [(0.0, 0.03), (0.12, 0.034), (0.12, 0.028), (0.02, 0.026)], 16, 0, axis_pos=(sx * 0.55, -L / 2 + 0.2, 0.27), axis='y')
    obj('exhaust', bm, ['exhaust_tip'])
    C = cm.Ctx(B)
    cm.panel_seams(C, hood=(0.22, 1.74, 0.62), deck=(4.22, 4.7, 0.6))
    cm.wipers(C, 1.87, 0.4, 'chrome')
    cm.side_markers(C, 0.3, 4.6, 0.56)
    cm.grille_eggcrate(C, B.GR['hw'] - 0.03, B.GR['z0'] + 0.02, B.GR['z1'] - 0.02, 0.055, 0.045)
