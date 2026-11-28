"""'69 restomod parts: quad halo lamps, deep carbon splitter and side skirts, black bumper blades, blacked-out
tri-bar tail lamps, ducktail lip, big polished deep five-spoke wheels with red calipers, quad exits."""
import bmesh, math
import numpy as np
from mathutils import Vector
from . import blib
from .blib import box, lathe, tube, sweep, obj
from . import common as cm


def materials():
    blib.std_mats((0.012, 0.012, 0.014), 0.55, 0.12, rim=(0.75, 0.76, 0.78), caliper=(0.75, 0.04, 0.03))
    blib.mat('interior_seat_satin', (0.30, 0.13, 0.05), 0.0, 0.5)    # saddle-brown leather


def build(B):
    C = cm.Ctx(B); S = B.SPEC; L = C.L; V = C.V
    cm.interior(C, wheel_r=0.18)
    cm.wheels(C, 0.245, (0.27, 0.32), 'deep5', ('rubber_tyre', 'rim_metal', 'rim_polished', 'brake_disc', 'caliper', 'trim_black_satin'))
    # quad halo lamps: inner pair at the grille ends, outer pair in the fender pods
    cm.round_lamps(C, [(0.47, 0.645), (-0.47, 0.645), (0.735, 0.645), (-0.735, 0.645)], 0.078, 0.075, halo=True)
    # thin black bumper blades front and rear
    cm.bumper(C, 'bumper_F', True, 0.485, [(-0.01, -0.025), (0.025, -0.026), (0.035, 0.0), (0.025, 0.026), (-0.01, 0.026)], 'trim_black_gloss', 0.01, 0.25, 0.86)
    cm.bumper(C, 'bumper_R', False, 0.555, [(-0.01, -0.025), (0.025, -0.026), (0.035, 0.0), (0.025, 0.026), (-0.01, 0.026)], 'trim_black_gloss', 0.01, 0.25, 0.88)
    # deep splitter: flat carbon blade following the nose plan, plus end plates
    bm = bmesh.new(); pts = []
    for y in np.linspace(0.92, -0.92, 31):
        p = C.surf((-0.3, y, 0.30), (1, 0, 0))
        if p is not None: pts.append((p[0], y))
    outer = [V(u - 0.045, y, 0.215) for u, y in pts]; inner = [V(u + 0.25, y * 0.95, 0.215) for u, y in pts]
    vs_o = [bm.verts.new(p) for p in outer]; vs_i = [bm.verts.new(p) for p in inner]
    vs_o2 = [bm.verts.new(p + Vector((0, 0, 0.018))) for p in outer]; vs_i2 = [bm.verts.new(p + Vector((0, 0, 0.018))) for p in inner]
    for k in range(len(pts) - 1):
        bm.faces.new((vs_o[k], vs_i[k], vs_i[k + 1], vs_o[k + 1])); bm.faces.new((vs_o2[k], vs_o2[k + 1], vs_i2[k + 1], vs_i2[k]))
        bm.faces.new((vs_o[k], vs_o[k + 1], vs_o2[k + 1], vs_o2[k]))
    # side skirts with a sharp blade
    for sx in (1, -1):
        sk = [q for q in (C.on_side(u, 0.22, 0.0) for u in np.linspace(1.42, 3.2, 12)) if q]
        sweep(bm, [V(u, sx * y, z) for u, y, z in sk] if sx < 0 else [V(u, sx * y, z) for u, y, z in sk][::-1],
              [(-0.02, -0.035), (0.045, -0.035), (0.05, -0.02), (0.0, 0.04), (-0.02, 0.04)], 0)
    obj('splitter', bm, ['carbon_gloss'], sharp=50)
    # tail lamps: three bars each side in the black tail panel, glowing red
    bm = bmesh.new()
    for sx in (1, -1):
        for yc in (0.30, 0.44, 0.58):
            box(bm, (sx * yc, L / 2 - B.TR['back'] - 0.004, 0.725), (0.055, 0.01, 0.08), 0)
    obj('light_tail', bm, ['lens_red'])
    # ducktail lip
    bm = bmesh.new(); pts = []
    for y in np.linspace(0.8, -0.8, 25):
        p = C.surf((L - 0.05, y, 1.4), (0, 0, -1))
        if p is not None: pts.append(V(p[0], y, p[2] - 0.005))
    sweep(bm, pts, [(-0.06, 0.0), (0.03, 0.0), (0.04, 0.045), (0.0, 0.04)], 0)
    obj('rear_wing', bm, ['paint_gloss'], sharp=50)
    cm.window_trim(C, B.K['glass']['side'], 'trim_black_gloss', 0.007)
    cm.side_lines(C, (1.93, 3.0), 0.24, 0.87)
    cm.handles(C, 2.82, 0.80, 'trim_black_gloss')
    cm.mirror_modern(C, 2.03, 0.905, 'paint_gloss')
    cm.exhaust(C, (0.5, 0.6, -0.5, -0.6), 0.25, 0.034, 0.15)
    cm.panel_seams(C, hood=(0.22, 1.74, 0.62), deck=(4.26, 4.74, 0.62))
    cm.wipers(C, 1.87, 0.4)
    cm.side_markers(C, 0.3, 4.64, 0.55)
    cm.grille_eggcrate(C, B.GR['hw'] - 0.03, B.GR['z0'] + 0.02, B.GR['z1'] - 0.02, 0.05, 0.04)
