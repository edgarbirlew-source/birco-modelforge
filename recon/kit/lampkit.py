# Shared front-end detail kit for the procedural vehicles: lamps, grilles and bumpers built like the real parts, so a vehicle
# stops reading as a moulded toy (Edgar 2026-11-26 on the monster truck: "front of truck and lighting detail is a 4 ...
# I don't want the cars to look like plastic mold toys from china").
#
# A real lamp is layers: a chrome bezel standing round it, a dark bucket, a polished reflector bowl, a bulb with its shield,
# and a clear lens with moulded optics (flutes or rings) you can see the reflector through. A real grille is a chrome surround,
# a black back and a crate of bars with depth. Each builder here returns those layers as separate parts with shared material
# names, in a local frame: x across the part, y out of the body (the outward normal), z up. place() puts a part on a body.
#
# Materials (call materials() once after mfgeom.reset()):
#   chrome_bright  bezels, rims, bumper face (rough enough that a flat face never mirrors a dark room into black)
#   lamp_reflector polished reflector bowls      lamp_bucket_black  lamp buckets and grille backs (blacks >= 0.02 linear)
#   lamp_bulb      bulbs                         lamp_head_lens     clear lens, see-through (alpha 0.4; transmission on masters)
#   lamp_amber     amber lens, see-through       mech_grille_argent      egg-crate bars (bright satin metal)
#   mech_grille_back grille backing (mech_*: Perceptifx counts it as trim, not unpainted body)  light_tail / lamp_reverse  made see-through when the vehicle defines them
# Part names keep the lamp_* / grille* prefixes the vehicle seam lists, AO fixed shades and the Workbench lamp switch use.
import math
import numpy as np
import mfgeom as G
from mfgeom import loft, lathe, merge, patch


def materials(master=True, alpha_lens=0.4, alpha_amber=0.6, alpha_tail=0.62):
    """master=True: lenses also get transmission (real glass in the Workbench); the game files use blended alpha only"""
    G.mat('chrome_bright', (232, 234, 238), 1.0, 0.16)
    if 'lamp_reflector' not in G.MATS: G.mat('lamp_reflector', (215, 218, 224), 1.0, 0.08)
    G.mat('lamp_bucket_black', (42, 42, 44), 0.0, 0.6)          # >= 0.02 linear: no crushed blacks
    G.mat('lamp_bulb', (250, 248, 240), 0.0, 0.2, emit=(255, 250, 235), estr=0.4)
    G.mat('mech_grille_argent', (190, 194, 200), 0.9, 0.28)
    G.mat('mech_grille_back', (42, 42, 44), 0.0, 0.7)          # grille backing (not a lamp material)
    for nm, rgb, a in (('lamp_head_lens', (244, 247, 250), alpha_lens), ('lamp_amber', (250, 112, 8), alpha_amber)):
        m = G.MATS.get(nm) or G.mat(nm, rgb, 0.0, 0.04)
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*[G.s2l(c) for c in rgb], 1); b.inputs['Roughness'].default_value = 0.04
        b.inputs['Alpha'].default_value = a             # glTF export: alpha < 1 -> BLEND, the reflector shows through
        if master: b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.49   # acrylic lens
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    for nm, a in (('light_tail', alpha_tail), ('lamp_reverse', alpha_lens)):     # rear lenses the vehicle defined: make them see-through too
        m = G.MATS.get(nm)
        if not m: continue
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = a; b.inputs['Roughness'].default_value = 0.05
        if master: b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.49
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass


# ------------------------------------------------------------------ shapes
def rrect(w, h, r, nc=6):
    """rounded rectangle outline (x, z), CCW, nc points on each corner arc; same point count for every size so rings loft"""
    r = max(1e-4, min(r, w / 2 - 1e-4, h / 2 - 1e-4)); pts = []
    for (sx, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        cx, cz = sx * (w / 2 - r), sz * (h / 2 - r)
        for a in np.radians(np.linspace(a0, a0 + 90, nc)): pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return np.array(pts)


def ring(w, h, r, y, nc=6):
    p = rrect(w, h, r, nc); return np.c_[p[:, 0], np.full(len(p), y), p[:, 1]]


def frame_ring(w, h, r, prof, nc=6):
    """a bezel: rounded-rect rings from the profile [(grow, y)] (grow = how far each ring stands outside w x h)"""
    return loft([ring(w + 2 * g, h + 2 * g, r + g, y, nc) for g, y in prof])


def bowl(w, h, r, y0, depth, nc=6, n=6, k_end=0.28):
    """reflector bowl: rounded-rect rim at y0, parabolic down to a small flat floor depth below"""
    rings = []
    for i in range(n):
        t = i / (n - 1); k = 1 - (1 - k_end) * t ** 0.65
        rings.append(ring(w * k, h * k, r * k, y0 - depth * t ** 1.6, nc))
    return loft(rings, cap1=True)


def lens_grid(w, h, r, y0, nx, nz, dome=0.004, flutes=0, flute_h=0.0012, ribs=0, rib_h=0.0012):
    """lens surface over a rounded rect: a low dome plus moulded optics (vertical flutes and/or horizontal ribs, triangle
    waves, two grid columns per flute so smooth normals make them catch light)"""
    if flutes: nx = 2 * flutes + 1
    if ribs: nz = 2 * ribs + 1
    us = np.linspace(-1, 1, nx); vs = np.linspace(-1, 1, nz); Gr = np.zeros((nz, nx, 3))
    for i, v in enumerate(vs):
        for j, u in enumerate(us):
            x, z = u * w / 2, v * h / 2
            cx = min(max(x, -w / 2 + r), w / 2 - r); cz = min(max(z, -h / 2 + r), h / 2 - r); dx, dz = x - cx, z - cz; L = math.hypot(dx, dz)
            if L > r: x, z = cx + dx * r / L, cz + dz * r / L
            y = y0 + dome * (1 - u * u) * (1 - v * v)
            if flutes and 0 < j < nx - 1: y += flute_h * (j % 2)
            if ribs and 0 < i < nz - 1: y += rib_h * (i % 2)
            Gr[i, j] = (x, y, z)
    return patch(Gr)


def ball(r, c=(0, 0, 0), seg=10, n=6):
    prof = [(r * math.sin(a), r * math.cos(a)) for a in np.linspace(math.pi, 0, n)]
    prof = [(max(p[0], 0.0), p[1]) for p in prof]
    V, F = lathe(prof, seg, 'y'); return V + np.asarray(c), F


def box(c, size):
    h = np.asarray(size, float) / 2
    V = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float) * h + np.asarray(c)
    return V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def place(VF, c, n, up=(0, 0, 1)):
    """local (x across, y out, z up) -> world on a surface point c with outward normal n"""
    n = np.asarray(n, float); n /= np.linalg.norm(n); up = np.asarray(up, float)
    ex = np.cross(up, n); ex /= np.linalg.norm(ex); ez = np.cross(n, ex)
    V = np.asarray(VF[0], float); return np.asarray(c) + V[:, :1] * ex + V[:, 1:2] * n + V[:, 2:3] * ez, VF[1]


def add_to(parts, key, VF):
    parts.setdefault(key, []).append(VF)


# ------------------------------------------------------------------ lamps
def rect_headlamp(w, h, r=0.018, cells=2, bezel=0.020, stand=0.036, q=1.0):
    """rectangular composite headlamp (square-body / OBS truck style): chrome bezel standing proud of the panel, black bucket,
    one polished reflector bowl per cell with a bulb and a chrome bulb shield, clear lens with vertical flutes over it.
    Returns {part: [VF]} in the local frame; the back sits at y=0 (on the paint)."""
    nc = 5 if q >= 0.8 else 4; P = {}
    t = stand                                                                     # lens face height above the paint
    add_to(P, 'lamp_head_bezel', frame_ring(w, h, r, [(bezel, -0.003), (bezel, t - 0.006), (bezel - 0.004, t + 0.004),
                                                      (bezel - 0.012, t + 0.008), (0.004, t + 0.004), (0.0, t - 0.002)], nc))
    add_to(P, 'lamp_head_bucket', lens_grid(w + 0.004, h + 0.004, r, 0.004, 4, 4, dome=0))
    cw = (w - 0.008 * (cells + 1)) / cells
    for k in range(cells):
        x = -w / 2 + 0.008 + cw / 2 + k * (cw + 0.008)
        V, F = bowl(cw, h - 0.016, r * 0.8, t - 0.008, t - 0.012, nc, 6 if q >= 0.8 else 5); add_to(P, 'lamp_head_reflector', (V + [x, 0, 0], F))
        add_to(P, 'lamp_head_bulb', ball(0.011, (x, 0.012, 0), 10 if q >= 0.8 else 8, 5))
        V, F = lathe([(0.0, 0.026), (0.010, 0.025), (0.015, 0.021), (0.016, 0.017)], 12 if q >= 0.8 else 8, 'y')   # bulb shield cup
        add_to(P, 'lamp_head_reflector', (V + [x, 0, 0], F))
    add_to(P, 'lamp_head', lens_grid(w + 0.002, h + 0.002, r, t, 0, int(9 * max(q, 0.6)), dome=0.004,
                                      flutes=int(max(10, 22 * w / 0.27 * min(q, 1.0))), flute_h=0.0016))
    return P


def turn_lamp(w, h, r=0.012, bezel=0.009, stand=0.036, q=1.0):
    """amber park/turn lamp: thin chrome bezel, polished back, bulb, ribbed amber lens you can see the reflector through"""
    nc = 4; P = {}; t = stand
    add_to(P, 'lamp_turn_bezel', frame_ring(w, h, r, [(bezel, -0.003), (bezel, t - 0.004), (bezel - 0.004, t + 0.003),
                                                      (0.002, t + 0.002), (0.0, t - 0.002)], nc))
    add_to(P, 'lamp_turn_reflector', bowl(w, h, r, t - 0.004, t - 0.008, nc, 4, 0.55))
    add_to(P, 'lamp_turn_bulb', ball(0.009, (0, 0.010, 0), 8, 5))
    add_to(P, 'lamp_turn', lens_grid(w, h, r, t, int(10 * max(q, 0.6)), 0, dome=0.002, ribs=max(3, int(h / 0.012)), rib_h=0.0014))
    return P


def round_lamp(R, depth=0.07, rim=0.010, q=1.0, housing='lamp_drive_housing'):
    """round driving lamp, axis along local y (front at y=0): deep black housing, chrome rim, polished reflector bowl, bulb with a
    shield, clear lens moulded in concentric rings"""
    seg = 24 if q >= 0.8 else 14; P = {}
    add_to(P, housing, lathe([(0.0, -depth), (R * 0.55, -depth + 0.004), (R * 0.88, -depth * 0.62), (R * 1.0, -depth * 0.25),
                              (R * 1.02, -0.004)], seg, 'y'))
    add_to(P, 'lamp_drive_rim', lathe([(R * 1.0, -0.008), (R * 1.04, -0.002), (R + rim, 0.006), (R + rim * 0.6, 0.011),
                                       (R * 0.96, 0.010), (R * 0.93, 0.004)], seg, 'y'))
    add_to(P, 'lamp_drive_reflector', lathe([(R * 0.95, 0.002), (R * 0.75, -0.012), (R * 0.5, -0.026), (R * 0.25, -0.034),
                                             (R * 0.12, -0.036), (0.0, -0.036)], seg, 'y'))
    add_to(P, 'lamp_drive_bulb', ball(R * 0.13, (0, -0.018, 0), 10, 5))
    add_to(P, 'lamp_drive_reflector', lathe([(0.0, 0.0), (R * 0.15, -0.002), (R * 0.18, -0.008)], 10, 'y'))   # bulb shield
    nr = 9 if q >= 0.8 else 6; prof = []
    for i in range(nr + 1):
        rr = R * 0.95 * (1 - i / nr); dome = 0.008 * (1 - (rr / R) ** 2)
        prof.append((rr, 0.004 + dome + (0.0014 if (i % 2 and i < nr) else 0.0)))
    add_to(P, 'lamp_drive', lathe(prof, seg, 'y'))
    return P


def tail_lamp(w, h, r=0.016, cells=2, rev_h=0.0, bezel=0.010, stand=0.017, q=1.0):
    """vertical tail lamp (pickup bed corner): chrome bezel, one polished bowl and bulb per cell stacked up, ribbed red lens you
    can see into; optional reverse lamp (clear fluted lens, own bowl and bulb) in the bottom rev_h of the same bezel"""
    nc = 4; P = {}; t = stand
    add_to(P, 'lamp_tail_bezel', frame_ring(w, h, r, [(bezel, -0.003), (bezel, t - 0.004), (bezel - 0.004, t + 0.004),
                                                      (0.002, t + 0.003), (0.0, t - 0.002)], nc))
    hr = h - rev_h; z0 = -h / 2 + rev_h; ch = (hr - 0.006 * (cells + 1)) / cells
    for k in range(cells):
        z = z0 + 0.006 + ch / 2 + k * (ch + 0.006)
        V, F = bowl(w - 0.012, ch, r * 0.7, t - 0.005, t - 0.010, nc, 5); add_to(P, 'lamp_tail_reflector', (V + [0, 0, z], F))
        add_to(P, 'lamp_tail_bulb', ball(0.010, (0, 0.010, z), 8, 5))
    V, F = lens_grid(w, hr, r, t, int(8 * max(q, 0.6)), 0, dome=0.003, ribs=max(4, int(hr / 0.014)), rib_h=0.0014)
    add_to(P, 'lamp_tail', (np.asarray(V) + [0, 0, z0 + hr / 2], F))
    if rev_h:
        zr = -h / 2 + rev_h / 2
        V, F = bowl(w - 0.012, rev_h - 0.008, r * 0.5, t - 0.005, t - 0.010, nc, 4, 0.5); add_to(P, 'lamp_reverse_reflector', (V + [0, 0, zr], F))
        add_to(P, 'lamp_reverse_bulb', ball(0.008, (0, 0.010, zr), 8, 5))
        V, F = lens_grid(w, rev_h - 0.004, min(r, 0.008), t, 0, 3, dome=0.002, flutes=8, flute_h=0.0012)
        add_to(P, 'lamp_reverse', (np.asarray(V) + [0, 0, zr], F))
    return P


# ------------------------------------------------------------------ grille
def egg_crate_grille(w, h, r=0.02, surround=0.028, rows=2, cols=6, depth=0.052, bar=0.018, recess=0.0, q=1.0):
    """chrome surround standing proud, black back, crate of argent bars with depth (rows x cols openings) and a wider
    chrome centre bar. recess sets the bar fronts back behind the surround lip, so the opening reads as a recess."""
    nc = 5 if q >= 0.8 else 4; P = {}; t = depth
    add_to(P, 'grille_surround', frame_ring(w, h, r, [(surround, -0.003), (surround, t), (surround - 0.006, t + 0.010),
                                                     (0.006, t + 0.010), (0.0, t + 0.002), (0.0, 0.002)], nc))
    add_to(P, 'grille', lens_grid(w + 0.004, h + 0.004, r, 0.005, 6, 4, dome=0))
    bars = []
    for i in range(1, rows):
        z = -h / 2 + h * i / rows; bars.append(box((0, (t - recess) / 2, z), (w, t - recess, bar)))
    for j in range(1, cols):
        x = -w / 2 + w * j / cols; bars.append(box((x, (t - recess) / 2, 0), (bar, t - recess, h)))
    add_to(P, 'grille_bars', merge(*bars))
    if rows % 2 == 0:
        add_to(P, 'grille_centre_bar', box((0, t - recess + 0.004, 0), (w, 0.012, bar * 1.6)))
    return P


# ------------------------------------------------------------------ bumper
def channel_bumper(half_w, face_h, wrap=0.12, wrap_r=0.07, depth=0.09, q=1.0):
    """pressed steel bumper: a C-channel (top and bottom lips bent back, a slightly crowned face with two swage lines) along x,
    its ends wrapping back round the corners. Local frame: x across, y forward (face at y=0), z up; ends capped."""
    hz = face_h / 2
    prof = [(-depth, hz - 0.004), (-depth + 0.012, hz + 0.004), (-0.030, hz + 0.006), (-0.006, hz + 0.002), (0.0, hz - 0.012),
            (0.004, hz * 0.45), (0.0015, hz * 0.38), (0.006, hz * 0.30), (0.008, 0.0), (0.006, -hz * 0.30), (0.0015, -hz * 0.38),
            (0.004, -hz * 0.45), (0.0, -hz + 0.012), (-0.006, -hz - 0.002), (-0.030, -hz - 0.006), (-depth + 0.012, -hz - 0.004),
            (-depth, -hz + 0.004)]
    prof = np.array(prof)
    # path along x: straight, then a wrap_r bend round to run back wrap metres
    na = 7 if q >= 0.8 else 5; xs = half_w - wrap_r
    path = []                                                  # (x, y, outward-normal angle) right half; mirrored for the left
    for th in np.radians(np.linspace(90, 0, na)):              # corner arc: the face turns from forward to sideways
        path.append((xs + wrap_r * math.cos(th), -wrap_r + wrap_r * math.sin(th), th))
    path.append((xs + wrap_r, -wrap_r - (wrap - wrap_r), 0.0))
    right = path; left = [(-x, y, math.pi - a) for x, y, a in path][::-1]
    mid = [(x, 0.0, math.pi / 2) for x in np.linspace(-xs, xs, 3)[1:-1]]
    rings = []
    for x, y, a in left + mid + right:
        nrm = np.array([math.cos(a), math.sin(a)])            # outward (forward) direction in plan
        rings.append(np.c_[x + prof[:, 0] * nrm[0], y + prof[:, 0] * nrm[1], prof[:, 1]])
    V, F = loft(rings, cap0=True, cap1=True, closed_c=True)
    return {'bumper_front': [(V, F)]}
