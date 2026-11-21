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
            ln = [q for q in (C.on_side(uu - lean * (z - 0.3), z, 0.001) for z in np.linspace(z0, z1, 14)) if q]
            if len(ln) > 2: tube(bm, [C.V(u, sx * y, z) for u, y, z in ln], 0.0035, 4, 0)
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
