# School bus, built the hot rod / police / monster truck way: clean analytic surfaces (no scan noise), real separate parts,
# baked ambient occlusion, no textures and no photo pixels.
#
# A conventional ("type C") school bus like the Cross Country Chaos bus the game ships (car-game school bus = ModelForge
# host/public/models/data/ccc_school_bus.glb, a cleaned AI scan, 2026-11-25). Size, wheel centres, nose length, hood and roof
# heights, window line and colours are measured from that file (recon/bus/README.md); the shape is cleaned up, no badges.
#
#   body box   one painted skin: flat slab sides, a crisp sill crease under the windows (the glass band leans in above it),
#              a tight roof edge, flat front and back walls with 10 cm corners. Window, door and windshield openings are cut
#              through it, so you look into the bus (seats, floor, ceiling, driver's seat, dash).
#   nose       tilt hood and fenders as one painted skin: flat hood top with crisp edges, sloped hood sides, flat fender tops,
#              squared wheel arches with black rubber lips; grille, headlamps and turn lamps from the shared lamp kit.
#   parts      three black rub rails, black window surrounds and aluminium sashes, entrance door (two glass leaves, steps
#              inside), rear emergency door, 8-light warning flashers front and back, SCHOOL BUS lettering, stop arm,
#              West Coast mirrors and hood crossview mirrors, roof hatch, black bumpers, tail lamps, mud flaps, chassis,
#              steel wheels with rear duals.
#
# Blender axes: +Y = nose, +Z = up, X = right. Exported Y-up (nose -Z), same frame as the game file.
# usage: python3 bus_g1.py out.glb [--q=1.0] [--noao] [--noplow]   (--q: sampling density; the game LOD uses smaller values;
#        --noplow: v2 without the v3 snow plow)
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan'))
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
import numpy as np
import mfgeom as G
from mfgeom import P, loft, lathe, xf, rotm, rbox, merge, mirror_x, obj, mat, patch
import lampkit as LK

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
Q = 1.0
_qa = [a for a in ARGS if a.startswith('--q=')]
if _qa: Q = float(_qa[0][4:])
PLOW = '--noplow' not in ARGS              # v3 (2026-11-27): snow plow on the front; --noplow builds v2

# ------------------------------------------------------------------ SPEC (metres), measured from the game bus
S = dict(
    name='school_bus',
    YR=-5.08, YF=3.72, RE=0.10,             # body box: rear wall, front wall (windshield wall), end corner radius
    XS=1.385, ZB0=0.54,                     # side half width (flat slab), skirt bottom
    ZCR=2.17, ZRS=3.22, ZROOF=3.58,         # sill crease (glass band leans in above it), top of the side, roof crown
    tilt1=9.0, tilt1_h=0.08, tilt2=3.0,     # glass band lean: 9 deg for the first 8 cm over the crease (the crisp line), then 3 deg
    XRF=1.08, ZRF=3.50,                     # roof flat starts here (crowned 8 cm to the centre)
    # nose (tilt hood + fenders)
    YN0=3.62, YNF=4.90, RN=0.12, XF=1.32, ZN0=0.56, XH=0.96,
    ZH=[(3.60, 2.175), (3.80, 2.165), (4.30, 2.085), (4.70, 1.985), (4.90, 1.94)],
    fender_drop=0.42,
    wheel_front=(1.3825, 4.1445, 0.641), wheel_rear=(1.396, -3.4225, 0.639), tyre_r=0.641, rim_r=0.30, tyre_w=0.31, dual_w=0.22, dual_gap=0.035,
    RA=0.76,                                # wheel arch radius
    win_z=(2.24, 2.96), win_y=(-4.70, 2.55), n_win=10, win_w=0.60,
    door_y=(2.74, 3.56), door_z=(0.68, 2.96), drv_y=(2.82, 3.55),
    floor_z=0.98, rails=(2.06, 1.42, 0.82), rail_h=0.07, rail_d=0.018,
    paint=(247, 181, 0),                    # National School Bus Glossy Yellow (recipe ccc_school_bus livery)
)
if '--spec' in ARGS: S.update(json.load(open(ARGS[ARGS.index('--spec') + 1])))

G.reset(); SC = G.SC
mat('paint_body', S['paint'], 0.3, 0.25, coat=1.0)            # clear coat (VG21)
mat('paint_livery_black', (40, 40, 42), 0.0, 0.4)            # SCHOOL BUS lettering (the colour picker leaves livery alone)
mat('glass', (52, 60, 68), 0.0, 0.05)
mat('trim_surround_black', (42, 42, 44), 0.0, 0.45)          # not 'window_*': car-game treats glass/window-named materials as glass
mat('trim_rubrail_black', (40, 40, 42), 0.1, 0.5)
mat('trim_sash_alu', (190, 193, 198), 0.9, 0.3)
mat('satin_black', (44, 44, 46), 0.0, 0.6)
mat('mech_bumper_black', (40, 40, 42), 0.2, 0.55)
mat('mech_flare_satin', (42, 42, 44), 0.0, 0.65)
mat('mech_arch_liner', (38, 38, 40), 0.0, 0.85)
mat('mech_mirror_satin', (44, 44, 46), 0.0, 0.55)
mat('mirror_glass', (170, 180, 190), 1.0, 0.03)
mat('mech_stop_red', (196, 20, 26), 0.0, 0.35)
mat('mech_stop_white', (236, 236, 232), 0.0, 0.4)
mat('mech_hatch', (205, 208, 205), 0.0, 0.45)
mat('chassis_mech', (46, 46, 48), 0.2, 0.55)
mat('mech_gunmetal', (70, 72, 76), 0.8, 0.45)
mat('mech_exhaust', (150, 152, 156), 0.9, 0.35)
mat('rubber_tyre', (42, 42, 43), 0.0, 0.88)
mat('mech_wheel_steel', (178, 181, 186), 0.7, 0.35)          # argent steel disc wheels
mat('mech_wheel_dark', (44, 44, 46), 0.0, 0.7)
mat('chrome', (235, 237, 240), 1.0, 0.1)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_amber', (230, 120, 20), 0.0, 0.2)
mat('plate_number', (225, 225, 215), 0.0, 0.5)
mat('interior_seat_vinyl', (52, 88, 62), 0.0, 0.5)           # classic dark green bench seats
mat('interior_floor', (72, 72, 74), 0.0, 0.85)
mat('interior_ceiling', (226, 222, 210), 0.0, 0.7)
mat('interior_panel', (200, 198, 188), 0.0, 0.6)
mat('interior_dash', (46, 46, 48), 0.0, 0.6)
mat('interior_metal', (170, 172, 176), 0.8, 0.35)
mat('mech_plow_black', (46, 46, 48), 0.2, 0.4)              # powder-coated plow blade, frame and ram
mat('mech_plow_steel', (165, 168, 172), 0.85, 0.35)         # bolted cutting edge
mat('mech_marker_orange', (240, 110, 20), 0.0, 0.35)         # blade-end markers
LK.materials(master=False)   # see-through lenses by blended alpha (the game does not load transmission)

YR, YF, RE, XS = S['YR'], S['YF'], S['RE'], S['XS']
ZH = P(S['ZH'])
FEATURES = []


# ------------------------------------------------------------------ long parts in short pieces (Perceptifx PFX-M01 counts
# triangles with an edge over a quarter of the bus length as stretched slivers)
def lbox(c, size, step=1.0):
    """a box split into pieces no longer than step along each side"""
    c = np.asarray(c, float); size = np.asarray(size, float); n = [max(1, int(math.ceil(v / step))) for v in size]; out = []
    ss = size / n
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                cc = c - size / 2 + ss * (np.array([i, j, k]) + 0.5); out.append(LK.box(tuple(cc), tuple(ss)))
    return merge(*out)


def stube(path, r, seg=12, cap=True, step=1.0):
    P_ = np.asarray(path, float); out = [P_[0]]
    for i in range(1, len(P_)):
        k = max(1, int(math.ceil(np.linalg.norm(P_[i] - P_[i - 1]) / step)))
        for j in range(1, k + 1): out.append(P_[i - 1] + (P_[i] - P_[i - 1]) * j / k)
    return G.tube(np.array(out), r, seg, cap)


def ysteps(y0, y1, step=1.0):
    return np.linspace(y0, y1, max(2, int(math.ceil(abs(y1 - y0) / step)) + 1))


# ------------------------------------------------------------------ section helpers
def resample(poly, n):
    poly = np.asarray(poly, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(poly, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n); return np.c_[np.interp(t, d, poly[:, 0]), np.interp(t, d, poly[:, 1])]


def bez(p0, t0, p1, t1, k, n):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); t0, t1 = np.asarray(t0, float), np.asarray(t1, float)
    c0, c1 = p0 + t0 / np.linalg.norm(t0) * k, p1 - t1 / np.linalg.norm(t1) * k
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * c0 + 3 * (1 - u) * u ** 2 * c1 + u ** 3 * p1


def side_x(z):
    """body side half width at height z (the flat slab below the crease, the leaning glass band above it)"""
    dz = np.clip(np.asarray(z, float) - S['ZCR'], 0, None); t1 = math.tan(math.radians(S['tilt1'])); t2 = math.tan(math.radians(S['tilt2']))
    return XS - np.where(dz < S['tilt1_h'], dz * t1, S['tilt1_h'] * t1 + (dz - S['tilt1_h']) * t2)


def side_n(z):
    """outward normal of the right side at height z (x, z components)"""
    a = math.radians(S['tilt2'] if z > S['ZCR'] + S['tilt1_h'] else S['tilt1'] if z > S['ZCR'] else 0.0)
    return np.array([math.cos(a), math.sin(a)])


def roof_z(x): return S['ZROOF'] - (S['ZROOF'] - S['ZRF']) * (np.asarray(x) / S['XRF']) ** 2


def body_half():
    """right half of the body section from the bottom centre round to the roof centre: list of (x, z)"""
    nq = lambda n: max(3, int(round(n * min(1.0, 0.45 + 0.55 * Q))))
    z0, zc = S['ZB0'], S['ZCR']
    bot = resample([(0, z0), (XS - 0.03, z0)], nq(5))
    c1 = bez((XS - 0.03, z0), (1, 0), (XS, z0 + 0.03), (0, 1), 0.017, 4)
    low = resample([(XS, z0 + 0.03), (XS, zc)], nq(14))
    zz = np.r_[np.linspace(zc, zc + S['tilt1_h'], 3), np.linspace(zc + S['tilt1_h'], S['ZRS'], nq(10))[1:]]
    up = np.c_[side_x(zz), zz]
    xt = float(side_x(S['ZRS'])); a2 = math.radians(S['tilt2']); sl = 2 * (S['ZROOF'] - S['ZRF']) / S['XRF']
    edge = bez((xt, S['ZRS']), (-math.sin(a2), math.cos(a2)), (S['XRF'], S['ZRF']), (-1, sl), 0.15, nq(12))
    xr = np.linspace(S['XRF'], 0, nq(9)); roof = np.c_[xr, roof_z(xr)]
    return np.vstack([bot, c1[1:], low[1:], up[1:], edge[1:], roof[1:]])


def full_ring(half):
    """closed ring from a right half (bottom centre -> top centre): right side up, left side down"""
    left = (half * [-1, 1])[::-1][1:-1]
    return np.vstack([half, left])


def ring_normals(R2):
    """outward 2D normals of a closed ring (counter-clockwise or not: oriented away from the centroid)"""
    t = np.roll(R2, -1, 0) - np.roll(R2, 1, 0); n = np.c_[t[:, 1], -t[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None]
    c = R2.mean(0)
    if np.sum(np.einsum('ij,ij->i', n, R2 - c)) < 0: n = -n
    return n


def inset_ring(R2, d):
    """a convex ring shrunk by d (every edge moved in by d: the exact erosion), sampled where rays from the centre through
    the original points cross it, so the point order never folds at corners tighter than d"""
    if d <= 0: return R2
    c0 = R2.mean(0); E1 = np.roll(R2, -1, 0); t = E1 - R2; n = np.c_[t[:, 1], -t[:, 0]]; L = np.linalg.norm(n, axis=1); ok = L > 1e-12
    n = n[ok] / L[ok][:, None]; P0 = R2[ok]
    if np.sum(np.einsum('ij,ij->i', n, P0 - c0)) < 0: n = -n
    c = np.einsum('ij,ij->i', n, P0)
    u = R2 - c0; u /= np.linalg.norm(u, axis=1)[:, None]
    den = u @ n.T; num = (c - d - n @ c0)[None, :]
    tt = np.where(den > 1e-9, num / np.where(den > 1e-9, den, 1), np.inf).min(1)
    return c0 + u * tt[:, None]


def end_stations(y0, y1, r, mid_step, n_end, front_only=False):
    """y stations with the inset that rounds the ends: a quarter circle of radius r (dense), mid_step between"""
    es = [r * (1 - math.cos(t)) for t in np.linspace(0, math.pi / 2, n_end)]
    ins = lambda e: r - math.sqrt(max(r * r - (r - e) ** 2, 0.0)) if e < r else 0.0
    ys = {round(y1 - e, 6) for e in es}
    if not front_only: ys |= {round(y0 + e, 6) for e in es}
    a = y0 if front_only else y0 + r; b = y1 - r; k = max(1, int(math.ceil((b - a) / mid_step)))
    ys |= {round(a + (b - a) * i / k, 6) for i in range(k + 1)}
    return [(y, ins(y1 - y if front_only else min(y - y0, y1 - y))) for y in sorted(ys)]


def body_loft(half, y0, y1, r, mid_step, n_end, front_only=False, zfun=None):
    """loft a ring along y with rounded ends (inset by the quarter circle) and flat end caps"""
    R2 = full_ring(half); rings = []
    for y, d in end_stations(y0, y1, r, mid_step, n_end, front_only):
        Q2 = inset_ring(zfun(y) if zfun else R2, d)
        rings.append(np.c_[Q2[:, 0], np.full(len(Q2), y), Q2[:, 1]])
    nk = max(6, int(14 * Q))                # flat end walls as concentric rings (short triangles: no shade streaks from a fan)
    def cap(ring):
        c = ring.mean(0); return [c + (ring - c) * t for t in np.linspace(1, 0.04, nk)][1:]
    allr = ([r_ for r_ in cap(rings[0])[::-1]] if not front_only else []) + rings + cap(rings[-1])
    V, F = loft(allr, cap0=True, cap1=True)
    return V, F, rings


# ------------------------------------------------------------------ body box
def build_body():
    half = body_half()
    V, F, rings = body_loft(half, YR, YF, RE, 0.30 / max(Q, 0.4), int(7 * max(Q, 0.6)))
    # feature lines (deliberate crisp edges): the sill crease both sides
    for s in (1, -1): FEATURES.append([(s * XS, y, S['ZCR']) for y in np.linspace(YR + RE, YF - RE, 12)])
    return (V, F), half


def nose_half(y):
    zh = float(ZH(y)); zf = zh - S['fender_drop']; XF, XH, z0 = S['XF'], S['XH'], S['ZN0']
    nq = lambda n: max(3, int(round(n * min(1.0, 0.45 + 0.55 * Q))))
    bot = resample([(0, z0), (XF - 0.03, z0)], nq(5))
    c1 = bez((XF - 0.03, z0), (1, 0), (XF, z0 + 0.03), (0, 1), 0.017, 4)
    sidev = resample([(XF, z0 + 0.03), (XF, zf - 0.04)], nq(9))
    d = np.array([XH - XF, zh - 0.05 - zf]); d /= np.linalg.norm(d)
    c2 = bez((XF, zf - 0.04), (0, 1), (XF + d[0] * 0.04, zf + d[1] * 0.04), d, 0.022, 5)
    slope = resample([(XF + d[0] * 0.04, zf + d[1] * 0.04), (XH + 0.02 * -d[0], zh - 0.05 - 0.02 * d[1])], nq(7))
    c3 = bez((XH + 0.02 * -d[0], zh - 0.05 - 0.02 * d[1]), d, (XH - 0.025, zh - 0.044), (-1, 0.05), 0.012, 4)
    xr = np.linspace(XH - 0.025, 0, nq(8)); top = np.c_[xr, zh - 0.044 + 0.044 * (1 - (xr / (XH - 0.025)) ** 2)]
    return np.vstack([bot, c1[1:], sidev[1:], c2[1:], slope[1:], c3[1:], top[1:]])


def build_nose():
    zfun = lambda y: full_ring(nose_half(y))
    V, F, rings = body_loft(nose_half(S['YN0']), S['YN0'], S['YNF'], S['RN'], 0.10 / max(Q, 0.4),
                            int(9 * max(Q, 0.6)), front_only=True, zfun=zfun)
    for s in (1, -1):    # hood edges and fender top corners
        FEATURES.append([(s * (S['XH'] - 0.01), y, float(ZH(y)) - 0.045) for y in np.linspace(S['YN0'], S['YNF'] - S['RN'], 10)])
    return V, F


# ------------------------------------------------------------------ booleans
def boolean(o, cutter, op='DIFFERENCE'):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = cutter; m.material_mode = 'TRANSFER'
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)


def cutter_obj(VF):
    c = obj('cutter', VF[0], VF[1], ['mech_arch_liner'], smooth=False)
    bm = bmesh.new(); bm.from_mesh(c.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(c.data); bm.free()
    G.TRIS.pop('cutter', None); return c


def hole_rects():
    """openings as (axis, sign, a0, a1, z0, z1): axis 'x' = side wall (a along y), 'y' = end wall (a along x)"""
    out = []
    for s in (1, -1):
        for y0, y1, z0, z1, _ in side_windows(s): out.append(('x', s, y0, y1, z0, z1))
    out.append(('x', 1, S['door_y'][0], S['door_y'][1], S['door_z'][0], S['door_z'][1]))
    for x0, x1, z0, z1 in rear_windows(): out.append(('y', -1, x0, x1, z0, z1))
    for x0, x1, z0, z1 in windshield_panes(): out.append(('y', 1, x0, x1, z0, z1))
    return out


def open_holes(o, rects):
    """cut each rectangle out of the skin: split the faces round it along its four edges (bisect), delete what is inside.
    The black surround covers the square corners (its lip reaches past them)."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for ax, s, a0, a1, z0, z1 in rects:
        ai = 1 if ax == 'x' else 0; ni = 0 if ax == 'x' else 1
        def region():                     # faces whose box overlaps the opening (fan triangles of the end walls are long)
            out = []
            for f in bm.faces:
                P_ = np.array([v.co[:] for v in f.verts])
                if s * P_[:, ni].max() * (1 if s > 0 else 1) < 0: pass
                side_ok = (s * P_[:, ni]).max() > (1.1 if ax == 'x' else 3.0)
                if side_ok and P_[:, ai].max() > a0 - 0.05 and P_[:, ai].min() < a1 + 0.05 and P_[:, 2].max() > z0 - 0.05 and P_[:, 2].min() < z1 + 0.05:
                    out.append(f)
            return out
        for co, no in (((a0, 0), ai), ((a1, 0), ai), ((z0, 0), 2), ((z1, 0), 2)):
            pc = [0.0, 0.0, 0.0]; pc[no] = co[0]; pn = [0.0, 0.0, 0.0]; pn[no] = 1.0
            fs = region(); geom = list({e for f in fs for e in f.edges}) + fs + list({v for f in fs for v in f.verts})
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=pc, plane_no=pn, dist=1e-6)
        kill = [f for f in bm.faces if s * f.calc_center_median()[ni] > (1.1 if ax == 'x' else 3.0)
                and a0 < f.calc_center_median()[ai] < a1 and z0 < f.calc_center_median()[2] < z1]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update()


def sharpen_caps(o, ycap):
    """flat end walls: split their normals from the rounded corners (the fan triangles otherwise smear the corner normals
    across the wall); the wall is tangent to the rounding there, so no line shows"""
    bm = bmesh.new(); bm.from_mesh(o.data); n = 0
    for e in bm.edges:
        fl = e.link_faces
        if len(fl) != 2: continue
        on = [all(abs(v.co.y - yc) < 1e-4 for v in f.verts) for f in fl for yc in ycap]
        a = any(on[0:len(ycap)]); b = any(on[len(ycap):])
        if a != b: e.smooth = False; n += 1
    bm.to_mesh(o.data); bm.free(); o.data.update(); return n


def cut(o, VFs):
    c = cutter_obj(merge(*VFs)); boolean(o, c); bpy.data.objects.remove(c)


def arch_outline(yc, zc, R, n):
    """wheel arch opening in (y, z): a half circle over the wheel, straight down to below the skirt"""
    a = np.linspace(0, math.pi, n); pts = [(yc + R, -0.3)] + [(yc + R * math.cos(t), zc + R * math.sin(t)) for t in a] + [(yc - R, -0.3)]
    return np.array(pts)


def prism_x(outline_yz, x0, x1):
    n = len(outline_yz); V = [(x0, y, z) for y, z in outline_yz] + [(x1, y, z) for y, z in outline_yz]
    F = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return np.array(V, float), F


def prism_y(outline_xz, y0, y1):
    n = len(outline_xz); V = [(x, y0, z) for x, z in outline_xz] + [(x, y1, z) for x, z in outline_xz]
    F = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return np.array(V, float), F


def rr2(w, h, r, nc=5):
    return LK.rrect(w, h, r, nc)


def arch_cutters(x_in, x_out):
    out = []
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        o = arch_outline(y, z, S['RA'], int(40 * max(Q, 0.5)))
        for s in (1, -1):
            V, F = prism_x(o, s * x_in, s * x_out)
            out.append((V, F) if s > 0 else mirror_x(*prism_x(o, x_in, x_out)))
    return out


# ------------------------------------------------------------------ openings
def side_windows(s):
    """window rectangles on side s: list of (y0, y1, z0, z1, kind)"""
    z0, z1 = S['win_z']; ya, yb = S['win_y']; n = S['n_win']; p = (yb - ya) / n; w = S['win_w']
    out = [(ya + i * p + (p - w) / 2, ya + i * p + (p + w) / 2, z0, z1, 'side') for i in range(n)]
    if s < 0: out.append((S['drv_y'][0], S['drv_y'][1], z0, z1, 'driver'))
    return out


def rear_windows():
    """(x0, x1, z0, z1) on the rear wall: emergency door upper and lower glass, two side glasses"""
    z0, z1 = S['win_z']
    return [(-0.42, 0.42, z0, z1), (-0.30, 0.30, 1.38, 1.95), (0.62, 1.12, z0, z1), (-1.12, -0.62, z0, z1)]


def windshield_panes():
    z0, z1 = 2.25, 2.98
    return [(0.035, 1.17, z0, z1), (-1.17, -0.035, z0, z1)]


def window_cutters():
    out = []
    for s in (1, -1):
        for y0, y1, z0, z1, _ in side_windows(s):
            o = rr2(y1 - y0, z1 - z0, 0.06); o = o + [(y0 + y1) / 2, (z0 + z1) / 2]
            V, F = prism_x(o, s * 1.0, s * 1.8)
            if s < 0: F = [tuple(reversed(f)) for f in F]
            out.append((V, F))
    y0, y1 = S['door_y']; z0, z1 = S['door_z']
    o = rr2(y1 - y0, z1 - z0, 0.04) + [(y0 + y1) / 2, (z0 + z1) / 2]; out.append(prism_x(o, 1.0, 1.8))
    for x0, x1, z0, z1 in rear_windows():
        o = rr2(x1 - x0, z1 - z0, 0.06) + [(x0 + x1) / 2, (z0 + z1) / 2]; out.append(prism_y(o, YR - 0.3, YR + 0.25))
    for x0, x1, z0, z1 in windshield_panes():
        o = rr2(x1 - x0, z1 - z0, 0.05) + [(x0 + x1) / 2, (z0 + z1) / 2]; out.append(prism_y(o, YF - 0.25, YF + 0.3))
    return out


def surround(w, h, r, depth, lip=0.028, nc=5):
    """black rubber window surround in a local frame (x across, y out of the body, z up): a lip standing on the paint round
    the opening, running in through the cut to the glass set back `depth`"""
    return LK.frame_ring(w, h, r, [(lip, -0.004), (lip, 0.006), (lip - 0.006, 0.012), (0.004, 0.012), (0.0, 0.004),
                                   (-0.001, -depth - 0.006), (-0.012, -depth - 0.006), (-0.012, -depth + 0.006)], nc)


def glass_pane(w, h, r, y):
    return LK.lens_grid(w + 0.006, h + 0.006, r, y, 4, 4, dome=0)


def on_side(VF, s, yc, zc):
    """local (x along the bus as seen from that side, y out of the skin, z up) -> world on side s, centred at (yc, zc).
    Each vertex is laid on the skin at its own height, so a tall part follows the sill crease and the leaning glass band."""
    V = np.asarray(VF[0], float); zw = zc + V[:, 2]
    nn = np.array([side_n(z) for z in zw])
    x = s * (side_x(zw) + nn[:, 0] * V[:, 1]); z = zw + nn[:, 1] * V[:, 1]
    y = yc + s * V[:, 0]                         # seen from the right side the nose is to the right (+x local = +y)
    return np.c_[x, y, z], VF[1]


def on_end(VF, end, xc, zc, off=0.0):
    """local (x across as seen from outside, y out, z up) -> world on the front (+1) or rear (-1) wall at world (xc, zc)"""
    y = YF if end > 0 else YR; V = np.asarray(VF[0], float)
    return np.c_[xc - end * V[:, 0], y + end * (off + V[:, 1]), zc + V[:, 2]], VF[1]


def build_glass_and_surrounds():
    sur, gl, sash = [], [], []
    for s in (1, -1):
        for y0, y1, z0, z1, kind in side_windows(s):
            w, h = y1 - y0, z1 - z0; yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
            sur.append(on_side(surround(w, h, 0.06, 0.03), s, yc, zc))
            gl.append(on_side(glass_pane(w, h, 0.06, -0.03), s, yc, zc))
            if kind == 'side':      # split sash: the top half slides down (aluminium frame round the top pane + its bottom bar)
                zb = h * 0.08
                sash.append(on_side(LK.box((0, -0.022, zb), (w, 0.022, 0.035)), s, yc, zc))
                sash.append(on_side(LK.box((0, -0.022, h / 2 - 0.02), (w - 0.06, 0.02, 0.03)), s, yc, zc))
                for xx in (-w / 2 + 0.02, w / 2 - 0.02):
                    sash.append(on_side(LK.box((xx, -0.022, (zb + h / 2) / 2), (0.03, 0.02, h / 2 - zb)), s, yc, zc))
            else:                   # driver's window: one vertical slider bar
                sash.append(on_side(LK.box((0.0, -0.022, 0), (0.03, 0.022, h - 0.02)), s, yc, zc))
    for x0, x1, z0, z1 in rear_windows():
        w, h = x1 - x0, z1 - z0; xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
        sur.append(on_end(surround(w, h, 0.06, 0.03), -1, xc, zc)); gl.append(on_end(glass_pane(w, h, 0.06, -0.03), -1, xc, zc))
    ws = []
    for x0, x1, z0, z1 in windshield_panes():
        w, h = x1 - x0, z1 - z0; xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
        sur.append(on_end(surround(w, h, 0.05, 0.035), 1, xc, zc)); ws.append(on_end(glass_pane(w, h, 0.05, -0.035), 1, xc, zc))
    return merge(*sur), merge(*gl), merge(*ws), merge(*sash)


def build_entrance_door():
    """two glass leaves in the opening (right side, front): black leaf frames with a mid rail, glass top and bottom, an
    aluminium kick plate; two steps inside"""
    y0, y1 = S['door_y']; z0, z1 = S['door_z']; w, h = y1 - y0, z1 - z0; yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
    fr, gl = [surround(w, h, 0.04, 0.05)], []
    lw = (w - 0.02) / 2
    for k in (-1, 1):
        xc = k * (lw / 2 + 0.005)
        V, F = LK.frame_ring(lw - 0.05, h - 0.06, 0.02, [(0.025, -0.07), (0.025, -0.035), (0.0, -0.035), (0.0, -0.07)], 4)
        fr.append((np.asarray(V) + [xc, 0, 0], F))
        fr.append(LK.box((xc, -0.052, -0.05), (lw - 0.03, 0.03, 0.06)))
        fr.append(LK.box((xc, -0.052, -h / 2 + 0.33), (lw - 0.03, 0.03, 0.05)))
        for (zb, zt) in ((-h / 2 + 0.355, -0.08), (-0.02, h / 2 - 0.03)):
            V, F = LK.lens_grid(lw - 0.045, zt - zb, 0.01, -0.055, 3, 3, dome=0); gl.append((np.asarray(V) + [xc, 0, (zb + zt) / 2], F))
    kick = LK.box((0, -0.05, -h / 2 + 0.17), (w - 0.1, 0.012, 0.28))
    steps = [LK.box((XS - 0.20 - i * 0.26, yc, S['door_z'][0] + 0.06 + i * 0.14), (0.32, w - 0.08, 0.10)) for i in range(2)]
    return on_side(merge(*fr), 1, yc, zc), on_side(merge(*gl), 1, yc, zc), merge(*steps), on_side(kick, 1, yc, zc)


# ------------------------------------------------------------------ rails, shut lines, rear door
def rail_profile():
    d, h = S['rail_d'], S['rail_h']
    return np.array([(0.0, -h / 2), (d * 0.7, -h / 2), (d, -h / 2 + 0.01), (d, h / 2 - 0.01), (d * 0.7, h / 2), (0.0, h / 2)])


def rail_run(s, y0, y1, z, x=None):
    pr = rail_profile(); x = XS - 0.004 if x is None else x
    rings = [np.c_[s * (x + pr[:, 0]), np.full(len(pr), y), z + pr[:, 1]] for y in ysteps(y0, y1)]
    V, F = loft(rings, cap0=True, cap1=True, closed_c=True)
    if s < 0: F = [tuple(reversed(f)) for f in F]
    return V, F


def rail_wrap(end, z):
    """the rail running round the rounded back corners and across the rear wall"""
    pr = rail_profile(); pts = []
    th = np.linspace(0, math.pi / 2, int(8 * max(Q, 0.6)))
    y0 = YR + RE; xc = XS - RE
    path = [(-xc - RE * math.cos(t), y0 - RE * math.sin(t), -math.cos(t), -math.sin(t)) for t in th]
    path += [(xc + RE * math.sin(t), y0 - RE * math.cos(t), math.sin(t), -math.cos(t)) for t in th]
    out = []
    for part, ext in ((path[:len(th)], -1), (path[len(th):], 1)):
        part = list(part)
        if ext < 0: part = part + [(-xc + 0.06, YR, 0, -1)]
        else: part = [(xc - 0.06, YR, 0, -1)] + part
        rings = [np.c_[x + nx * (pr[:, 0] - 0.004), np.full(len(pr), y) + ny * (pr[:, 0] - 0.004), z + pr[:, 1]] for x, y, nx, ny in part]
        out.append(loft(rings, cap0=True, cap1=True, closed_c=True))
    return merge(*out)


def build_rails():
    out = []
    ra = S['RA'] + 0.05
    spans_arch = [(S['wheel_rear'][1] - ra, S['wheel_rear'][1] + ra), (S['wheel_front'][1] - ra, S['wheel_front'][1] + ra)]
    for z in S['rails']:
        for s in (1, -1):
            cuts = [c for c in spans_arch if z < S['wheel_front'][2] + S['RA'] + 0.06]
            if s > 0 and z < S['door_z'][1]: cuts = cuts + [(S['door_y'][0] - 0.06, S['door_y'][1] + 0.3)]
            segs = [(YR + RE - 0.01, YF - RE)]
            for a, b in cuts:
                nxt = []
                for p, q in segs:
                    if b <= p or a >= q: nxt.append((p, q)); continue
                    if a > p: nxt.append((p, a))
                    if b < q: nxt.append((b, q))
                segs = nxt
            for p, q in segs:
                if q - p > 0.1: out.append(rail_run(s, p, q, z))
        out.append(rail_wrap(-1, z))
    return merge(*out)


def build_shut_lines():
    """rear emergency door outline + hinge side, the tilt-hood line at the cowl, and the front wall seam under the windshield"""
    out = []
    # emergency door on the rear wall: a 1 cm black groove all round (ends close on themselves)
    x0, x1, z0, z1 = -0.50, 0.50, 0.66, 3.08
    o = rr2(x1 - x0, z1 - z0, 0.05, 5)
    ring_out = np.c_[o[:, 0] * (1 + 0.012 / 0.5), np.zeros(len(o)), o[:, 1] * (1 + 0.012 / 1.2)]
    ring_in = np.c_[o[:, 0], np.zeros(len(o)), o[:, 1]]
    V, F = loft([ring_in + [0, 0.003, 0], ring_out + [0, 0.003, 0]])
    out.append(on_end((V, F), -1, 0.0, (z0 + z1) / 2))
    # tilt hood line round the nose at the cowl (bottom edge to bottom edge, over the hood)
    y = S['YN0'] + 0.16; R2 = full_ring(nose_half(y)); N2 = ring_normals(R2)
    keep = R2[:, 1] > S['ZN0'] + 0.02
    pts = R2[keep] + N2[keep] * 0.002
    rings = [np.c_[pts[:, 0], np.full(len(pts), y + dy), pts[:, 1]] for dy in (-0.006, 0.006)]
    V, F = loft(rings, closed_c=False); out.append((V, F))
    return merge(*out)


def build_panel_seams():
    """riveted body panel joints: a narrow dark seam at every window pillar, from rail to rail (each end meets a rail)"""
    out = []; r = S['rails']; hh = S['rail_h'] / 2
    ya, yb = S['win_y']; n = S['n_win']; p = (yb - ya) / n
    for s in (1, -1):
        for i in range(n + 1):
            y = ya + i * p
            for zb, zt in ((r[1] + hh, r[0] - hh), (r[2] + hh, r[1] - hh)):
                if s > 0 and y > S['door_y'][0] - 0.05: continue
                if abs(y - S['wheel_rear'][1]) < S['RA'] + 0.08 and zb < 1.45: continue
                out.append(on_side(LK.box((0, 0.0015, (zb + zt) / 2), (0.008, 0.004, zt - zb + 0.004)), s, y, 0.0))
    return merge(*out)


def build_wipers():
    """two wiper arms parked along the bottom of the windshield panes, pivots on the cowl"""
    out = []
    for xc in (-0.95, 0.25):
        piv = np.array([xc, YF + 0.03, 2.22])
        out.append(G.tube(np.array([piv, piv + [0.78, 0.0, 0.06]]), 0.009, 8))
        out.append(LK.box(tuple(piv + [0.42, 0.012, 0.044]), (0.70, 0.012, 0.02)))
        V, F = lathe([(0.0, 0.0), (0.025, 0.0), (0.025, 0.04), (0.0, 0.045)], 10, 'y'); out.append((V + piv - [0, 0.03, 0], F))
    return merge(*out)


def build_rear_door_parts():
    """rear emergency door handle (chrome T-handle) and the two hinges on its left edge, as seen from behind"""
    h = []
    h.append(on_end(LK.box((0, 0.025, 0), (0.26, 0.022, 0.035)), -1, -0.30, 1.20))
    h.append(on_end(LK.box((0, 0.01, 0), (0.05, 0.02, 0.07)), -1, -0.42, 1.20))
    hinges = []
    for z in (0.95, 1.85, 2.75):
        hinges.append(on_end(LK.box((0, 0.012, 0), (0.06, 0.024, 0.16)), -1, 0.50, z))
    return merge(*h), merge(*hinges)


# ------------------------------------------------------------------ lettering, flashers, stop arm
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'      # DejaVu fonts licence (free, Bitstream Vera based)


def text_outline(txt, size):
    cu = bpy.data.curves.new('t_' + txt, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.resolution_u = 3; cu.fill_mode = 'BOTH'
    o = bpy.data.objects.new('t_' + txt, cu); G.COLL.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices]); F = [tuple(t.vertices) for t in me.loop_triangles]
    o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    return V, F


def fit_text(VF, width):
    V, F = VF; V = np.asarray(V, float).copy(); c = (V.min(0) + V.max(0)) / 2; k = width / np.ptp(V[:, 0])
    V[:, :2] = (V[:, :2] - c[:2]) * k
    return np.c_[V[:, 0], np.full(len(V), 0.0), V[:, 1]], F       # flat in local (x, z), y = 0


def build_lettering():
    w = fit_text(text_outline('SCHOOL BUS', 0.2), 1.00); out = []
    V, F = w; V = V + [0, 0.002, 0]
    out.append(on_end((V, F), 1, 0.0, 3.22)); out.append(on_end((V, F), -1, 0.0, 3.22))
    return merge(*out)


def flasher(R, lens_mat):
    """round warning lamp with a black hood over it (school bus 8-light system)"""
    P = LK.round_lamp(R, depth=0.05, rim=0.008, q=Q, housing='lamp_flash_housing')
    P2 = {}
    for k, v in P.items():
        k2 = {'lamp_drive_rim': 'lamp_flash_rim', 'lamp_drive_reflector': 'lamp_flash_reflector', 'lamp_drive_bulb': 'lamp_flash_bulb',
              'lamp_drive': lens_mat}.get(k, k)
        P2.setdefault(k2, []).extend(v)
    # hood: a half tube over the top of the lamp
    seg = 10; a = np.linspace(0, math.pi, seg); rings = []
    for yy in (0.004, 0.135):
        rings.append(np.c_[(R + 0.025) * np.cos(a), np.full(seg, yy), (R + 0.025) * np.sin(a)])
    rings.append(np.c_[(R + 0.012) * np.cos(a), np.full(seg, 0.135), (R + 0.012) * np.sin(a)])
    rings.append(np.c_[(R + 0.012) * np.cos(a), np.full(seg, 0.004), (R + 0.012) * np.sin(a)])
    P2.setdefault('lamp_flash_hood', []).append(loft(rings, closed_c=False))
    # black backing plate
    P2.setdefault('lamp_flash_housing', []).append(LK.box((0, 0.004, 0), (2 * R + 0.07, 0.012, 2 * R + 0.07)))
    return P2


def build_flashers():
    out = {}
    for end in (1, -1):
        for xs, lm in ((0.76, 'lamp_flash_amber'), (1.02, 'lamp_flash_red')):
            for s in (1, -1):
                P = flasher(0.085, lm)
                for k, vfs in P.items():
                    for vf in vfs:
                        if k not in ('lamp_flash_housing', 'lamp_flash_hood'): vf = (np.asarray(vf[0]) + [0, 0.062, 0], vf[1])
                        out.setdefault(k, []).append(on_end(vf, end, s * xs, 3.22))
    return out


def octagon(r, n=8):
    a = math.pi / 8 + np.arange(n) * 2 * math.pi / n
    return np.c_[r * np.cos(a), r * np.sin(a)]


def build_stop_arm():
    """stop arm folded against the left side under the first window behind the driver: hinge box, red octagon with a white
    border and STOP in white, two red lamps"""
    s = -1; yc, zc = 2.12, 1.76
    parts = {'stop_arm_box': [], 'stop_arm_sign': [], 'stop_arm_white': [], 'stop_arm_lamp': []}
    parts['stop_arm_box'].append(on_side(rbox((0.28, 0.03, 0), (0.17, 0.06, 0.16), 0.015, 4), s, yc, zc))
    o = octagon(0.235); n = len(o)
    def slab(poly, y0, y1):
        V = [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]
        F = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return np.array(V, float), F
    parts['stop_arm_sign'].append(on_side(slab(o, 0.035, 0.050), s, yc, zc))
    oi = octagon(0.205); ri = np.c_[oi[:, 0], np.full(n, 0.0505), oi[:, 1]]; ro = np.c_[o[:, 0] * 0.995, np.full(n, 0.0505), o[:, 1] * 0.995]
    parts['stop_arm_white'].append(on_side(loft([ro, ri]), s, yc, zc))
    t = fit_text(text_outline('STOP', 0.2), 0.30); V = t[0] + [0, 0.051, 0]
    parts['stop_arm_white'].append(on_side((V, t[1]), s, yc, zc))
    for zz in (0.17, -0.17):
        V, F = lathe([(0.0, 0.050), (0.03, 0.050), (0.032, 0.058), (0.0, 0.062)], 12, 'y'); parts['stop_arm_lamp'].append(on_side((V + [0, 0, zz], F), s, yc, zc))
    return parts


# ------------------------------------------------------------------ nose front: grille, lamps, bumper, crossview mirrors
def kit_on_nose(P, x, z, out, sink=0.0):
    y = S['YNF']
    for k, vfs in P.items():
        for vf in vfs: out.setdefault(k, []).append(LK.place(vf, np.array([x, y - sink, z]), np.array([0, 1.0, 0])))


def build_front():
    out = {}
    kit_on_nose(LK.egg_crate_grille(0.98, 0.70, 0.03, 0.035, rows=4, cols=8, depth=0.08, bar=0.022, recess=0.025, q=Q), 0.0, 1.34, out)
    for s in (1, -1):
        kit_on_nose(LK.rect_headlamp(0.34, 0.24, 0.02, cells=2, stand=0.05, q=Q), s * 1.03, 1.31, out)
        kit_on_nose(LK.turn_lamp(0.34, 0.10, stand=0.045, q=Q), s * 1.03, 1.06, out)
    return out


def build_bumper_front():
    V, F = LK.channel_bumper(1.30, 0.34, wrap=0.14, wrap_r=0.08, depth=0.10, q=Q)['bumper_front'][0]
    V = np.asarray(V) + [0, 5.215, 0.76]
    brk = []
    for x in (-0.50, 0.50):
        brk.append(LK.box((x, (S['YNF'] - 0.05 + 5.12) / 2, 0.76), (0.10, 5.12 - S['YNF'] + 0.06, 0.16)))
    return (V, F), merge(*brk)


# ------------------------------------------------------------------ snow plow (v3, Edgar 2026-11-27: "put a snow plow on the front")
def plow_profile(yb, n):
    """moldboard face in (y, z): cutting edge at the bottom, concave forward, curling over at the top"""
    t = np.linspace(0, 1, n)[:, None]
    p0, c, p2 = np.array([yb, 0.20]), np.array([yb - 0.42, 0.66]), np.array([yb + 0.04, 1.17])
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p2


def build_plow(bf):
    """straight municipal-style plow blade ahead of the front bumper: curved black moldboard with a bright steel cutting edge,
    vertical back ribs and two cross rails, end plates, an A-frame pushing from plates bolted to the frame horns, a lift tower
    with a hydraulic ram, and orange blade-end markers. bf = front face of the bumper (y). Returns {part: VF}."""
    yb, XW, TH = bf + 0.80, 1.52, 0.03
    n = max(10, int(18 * Q)); prof = plow_profile(yb, n)
    tang = np.gradient(prof, axis=0); nrm = np.c_[tang[:, 1], -tang[:, 0]]; nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    if nrm[n // 2, 0] > 0: nrm = -nrm                      # normal pointing back (-y)
    back = prof + nrm * TH
    sec = np.r_[prof, back[::-1]]                          # closed section: face up, back down
    out = {}
    # moldboard: one closed sheet, split across x into <= 0.4 m pieces (crisp section, no long slivers)
    xs = ysteps(-XW, XW, 0.40); m = len(sec); V = []; F = []
    for x in xs: V += [(x, y, z) for y, z in sec]
    for i in range(len(xs) - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            F.append((a, b, b + m, a + m))
    k = (len(xs) - 1) * m
    F.append(tuple(range(m - 1, -1, -1))); F.append(tuple(range(k, k + m)))
    out['plow_blade'] = (np.array(V, float), F)
    # end plates: wings behind each blade end, from the face back to the rib line
    yr = yb - 0.46
    wing = np.r_[prof[::-1] + [-0.004, 0], [[yr, prof[0][1] + 0.06], [yr, prof[-1][1] - 0.10]]]
    ends, ribs = [], []
    for s in (1, -1):
        x0, x1 = s * (XW - 0.012), s * (XW + 0.012)
        V_, F_ = prism_x(wing, min(x0, x1), max(x0, x1)); ends.append((V_, F_))
    # back ribs: from the back of the sheet to the rib line, between the cross rails
    rib = np.r_[back[1:-1][::-1] + [0.004, 0], [[yr, back[1][1]], [yr, back[-2][1]]]]
    for x in (-1.10, -0.55, 0.0, 0.55, 1.10):
        ribs.append(prism_x(rib, x - 0.016, x + 0.016))
    out['plow_ribs'] = merge(*ends, *ribs)
    zr = [0.36, 0.86]
    rails = [lbox((0, yr + 0.04, z), (2 * XW - 0.04, 0.08, 0.09), step=0.8) for z in zr]
    out['plow_rails'] = merge(*rails)
    out['plow_edge'] = lbox((0, yb + 0.012, 0.25), (2 * XW + 0.01, 0.028, 0.12), step=0.8)   # bolted steel cutting edge
    bolts = []
    for x in np.linspace(-XW + 0.12, XW - 0.12, 11):
        V_, F_ = lathe([(0.0, 0.0), (0.016, 0.0), (0.016, 0.008), (0.0, 0.012)], 8, 'y'); bolts.append((V_ + [x, yb + 0.026, 0.27], F_))
    out['plow_edge_bolts'] = merge(*bolts)
    # push frame: plates on the frame horns under the bumper, A-frame out to the rails, cross tube, lift tower and ram
    fr = []
    for s in (1, -1):
        fr.append(LK.box((s * 0.48, (5.0 + bf + 0.10) / 2 - 0.02, 0.47), (0.12, bf + 0.10 - 5.0 + 0.04, 0.22)))   # push plate
        fr.append(LK.box((s * 0.48, bf + 0.10, 0.47), (0.20, 0.04, 0.30)))                                            # face plate
        fr.append(stube(np.array([(s * 0.44, bf + 0.12, 0.46), (s * 0.92, yr + 0.04, 0.36)]), 0.045, 10))             # A-frame arm
        fr.append(LK.box((s * 0.30, bf + 0.17, 0.76), (0.09, 0.09, 0.62)))                                            # tower post
    fr.append(stube(np.array([(-0.70, yr - 0.16, 0.38), (0.70, yr - 0.16, 0.38)]), 0.04, 10))                         # A-frame cross tube
    fr.append(LK.box((0, bf + 0.17, 1.09), (0.72, 0.10, 0.08)))                                                       # tower head
    fr.append(LK.box((0, bf + 0.17, 0.47), (0.72, 0.08, 0.10)))                                                       # tower foot
    out['plow_frame'] = merge(*fr)
    top, pin = np.array([0, bf + 0.24, 1.04]), np.array([0, yr - 0.16, 0.42])
    d = pin - top; out['plow_ram'] = stube(np.array([top, top + d * 0.55]), 0.055, 12)
    out['plow_ram_rod'] = stube(np.array([top + d * 0.5, pin]), 0.026, 10)
    mk, tip = [], []
    for s in (1, -1):
        b = np.array([s * (XW - 0.06), yr + 0.06, 0.90]); t_ = b + [0, 0, 0.82]
        mk.append(stube(np.array([b, t_]), 0.011, 8)); mk.append(LK.box(b - [0, 0, 0.02], (0.05, 0.05, 0.08)))
        tip.append(rbox(t_ + [0, 0, 0.05], (0.05, 0.05, 0.12), 0.012, 4))
    out['plow_marker_rods'] = merge(*mk); out['plow_marker_tips'] = merge(*tip)
    return out


def nose_z(y, x):
    """height of the nose skin top at (y, |x|) (upper branch of the section: fender top, hood side, hood top)"""
    h = nose_half(y); i = int(np.argmax(h[:, 0] >= S['XF'] - 1e-6)); up = h[i:]
    k = int(np.argmax(up[:, 1])); up = up[:]
    xs, zs = up[::-1, 0], up[::-1, 1]
    return float(np.interp(x, xs, zs))


def build_crossview():
    """convex crossview mirrors on stalks at the front corners of the fenders"""
    parts, gl = [], []
    for s in (1, -1):
        yb = S['YNF'] - 0.16; base = np.array([s * 1.27, yb, nose_z(yb, 1.27) - 0.01])
        top = base + [s * 0.10, 0.12, 0.36]
        parts.append(rbox(base + [0, 0, 0.01], (0.07, 0.10, 0.03), 0.01, 4))
        parts.append(G.tube(np.array([base + [0, 0, 0.01], base + [s * 0.02, 0.03, 0.20], top]), 0.014, 10))
        c = top + [s * 0.02, 0.06, 0.04]
        V, F = lathe([(0.0, -0.06), (0.10, -0.05), (0.13, -0.02), (0.135, 0.0)], 18, 'y')
        R = rotm('Z', s * math.radians(-30)); parts.append((xf(V, R, c), F))
        V, F = lathe([(0.13, 0.0), (0.09, 0.02), (0.0, 0.028)], 18, 'y'); gl.append((xf(V, R, c), F))
        parts.append(G.tube(np.array([top, c]), 0.012, 8))
    return merge(*parts), merge(*gl)


def build_mirrors():
    """West Coast mirrors: arms from the front wall corners out and forward to tall heads, a convex mirror under each"""
    out = []
    for s in (1, -1):
        foot_hi = np.array([s * 1.29, YF - 0.02, 2.95]); foot_lo = np.array([s * 1.33, YF - 0.02, 1.95])
        head = np.array([s * 1.49, YF + 0.20, 2.45])
        parts = [rbox(foot_hi, (0.08, 0.06, 0.08), 0.012, 4), rbox(foot_lo, (0.08, 0.06, 0.08), 0.012, 4)]
        parts.append(G.tube(np.array([foot_hi, foot_hi + [s * 0.12, 0.10, -0.06], head + [0, 0, 0.26]]), 0.016, 10))
        parts.append(G.tube(np.array([foot_lo, foot_lo + [s * 0.12, 0.10, 0.08], head + [0, 0, -0.30]]), 0.016, 10))
        parts.append(G.tube(np.array([head + [0, 0, 0.27], head + [0, 0, -0.31]]), 0.014, 10))
        hd = rbox(head + [s * 0.035, 0, 0.06], (0.05, 0.20, 0.38), 0.025, 6); parts.append(hd)
        cv = lathe([(0.0, -0.05), (0.07, -0.04), (0.085, -0.01), (0.09, 0.0)], 16, 'y')
        parts.append((xf(cv[0], rotm('Z', math.pi), head + [s * 0.035, 0.0, -0.22]), cv[1]))
        g1 = rbox(head + [s * 0.035, -0.101, 0.06], (0.035, 0.004, 0.35), 0.02, 4)
        V, F = lathe([(0.09, 0.0), (0.06, 0.015), (0.0, 0.02)], 16, 'y'); g2 = (xf(V, rotm('Z', math.pi), head + [s * 0.035, 0.0, -0.22]), F)
        out.append((s, merge(*parts), merge(g1, g2)))
    return out


# ------------------------------------------------------------------ rear: tail lamps, bumper, plate
def build_rear_lamps():
    out = {}
    for s in (1, -1):
        for z, lm in ((1.52, 'light_tail'), (1.28, 'light_tail'), (1.04, 'lamp_amber')):
            P = LK.round_lamp(0.085, depth=0.05, rim=0.010, q=Q, housing='lamp_tail_housing')
            for k, vfs in P.items():
                k2 = {'lamp_drive_rim': 'lamp_tail_bezel', 'lamp_drive_reflector': 'lamp_tail_reflector', 'lamp_drive_bulb': 'lamp_tail_bulb',
                      'lamp_drive': 'lamp_tail' if lm == 'light_tail' else 'lamp_tail_turn'}.get(k, k)
                for vf in vfs: out.setdefault(k2, []).append(on_end((np.asarray(vf[0]) + [0, 0.062, 0], vf[1]), -1, s * 1.06, z))
        out.setdefault('lamp_tail_housing', []).append(on_end(LK.box((0, 0.006, 0), (0.24, 0.012, 0.72)), -1, s * 1.06, 1.28))
    return out


def build_bumper_rear():
    V, F = LK.channel_bumper(1.30, 0.34, wrap=0.14, wrap_r=0.08, depth=0.10, q=Q)['bumper_front'][0]
    V = np.asarray(V) * [1, -1, 1] + [0, YR - 0.15, 0.76]; F = [tuple(reversed(f)) for f in F]
    brk = [LK.box((x, YR - 0.07, 0.76), (0.10, 0.18, 0.16)) for x in (-0.5, 0.5)]
    plate = on_end(LK.box((0, 0.004, 0), (0.31, 0.008, 0.155)), -1, 0.0, 1.10)
    return (V, F), merge(*brk), plate


# ------------------------------------------------------------------ roof hatch, arch liners and lips, mud flaps
def build_hatch():
    y0, y1 = -1.26, -0.30; yc = (y0 + y1) / 2
    V, F = rbox((0, yc, S['ZROOF'] + 0.03), (0.96, y1 - y0, 0.08), 0.03, 5); V = np.array(V)
    lo = V[:, 2] < S['ZROOF'] + 0.03; V[lo, 2] = roof_z(np.abs(V[lo, 0])) - 0.004 + (V[lo, 2] - V[lo, 2].min()) * 0.3
    base = (V, F)
    lid = rbox((0, yc, S['ZROOF'] + 0.11), (0.84, y1 - y0 - 0.12, 0.18), 0.06, 6)
    return merge(base, lid)


def build_arch_parts():
    liners, lips = [], []
    for (x, y, z), xo in ((S['wheel_front'], S['XF']), (S['wheel_rear'], XS)):
        R = S['RA']; n = int(36 * max(Q, 0.5)); a = np.linspace(0, math.pi, n)
        for s in (1, -1):
            # liner: inner half-cylinder from the outside skin in to x 0.95, closed by a flat inner wall
            rings = [np.c_[np.full(n, s * xx), y + (R - 0.004) * np.cos(a), z + (R - 0.004) * np.sin(a)] for xx in (xo - 0.004, 0.95)]
            V, F = loft(rings, closed_c=False)
            wall = np.r_[[[s * 0.95, y, z]], rings[1]]; FW = [(0, i + 1, i + 2) for i in range(n - 1)]
            liners.append(merge((V, F), (wall, FW)))
            # rubber lip round the opening and down its legs
            path = [(s * (xo + 0.004), y + R, S['ZB0'] + 0.02 if xo == XS else S['ZN0'] + 0.02)] + \
                   [(s * (xo + 0.004), y + R * math.cos(t), z + R * math.sin(t)) for t in a] + \
                   [(s * (xo + 0.004), y - R, S['ZB0'] + 0.02 if xo == XS else S['ZN0'] + 0.02)]
            lips.append(G.tube(np.array(path), 0.02, 8))
    return merge(*liners), merge(*lips)


def build_mudflaps():
    out = []
    for s in (1, -1):
        y = S['wheel_rear'][1] - S['RA'] - 0.04
        out.append(LK.box((s * 1.33, y, 0.36), (0.42, 0.012, 0.46)))
    return merge(*out)


# ------------------------------------------------------------------ chassis and wheels
def build_chassis():
    fr, mech = [], []
    for s in (1, -1):
        fr.append(lbox((s * 0.48, 0.0, 0.47), (0.08, 10.0, 0.20)))
    for (x, y, z) in (S['wheel_front'], S['wheel_rear']):
        mech.append(G.tube(np.array([(-x + 0.15, y, z), (x - 0.15, y, z)]), 0.07, 12))
    mech.append(LK.box((0, S['wheel_rear'][1], S['wheel_rear'][2]), (0.40, 0.40, 0.36)))       # differential
    mech.append(stube(np.array([(0, S['wheel_rear'][1] + 0.2, 0.62), (0, 3.3, 0.66)]), 0.05, 10))  # drive shaft
    tank = rbox((-1.05, -0.9, 0.42), (0.40, 1.10, 0.36), 0.06, 5)          # fuel tank under the left side
    batt = rbox((1.08, 1.2, 0.40), (0.36, 0.70, 0.34), 0.03, 4)            # battery box under the right side
    ex = stube(np.array([(0.30, 3.2, 0.40), (0.62, 1.0, 0.36), (0.62, -2.6, 0.36), (0.90, -4.3, 0.36), (0.90, -5.05, 0.36)]), 0.05, 12)
    return merge(*fr), merge(*mech, tank, batt), ex


def tyre_profile(W, R, rr):
    prof = []
    for t in np.linspace(0, 1, 6): prof.append((rr + 0.01 + (R - 0.08 - rr - 0.01) * t, -W / 2 * (0.88 + 0.12 * math.sin(t * math.pi * 0.9))))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.06 + 0.06 * math.sin(a), -(W / 2 - 0.06) - 0.06 * math.cos(a)))
    ribs = 5; xs = np.linspace(-(W / 2 - 0.06), W / 2 - 0.06, 2 * ribs + 1)
    for i, x in enumerate(xs): prof.append((R - (0.012 if i % 2 else 0.0), x))
    for a in np.linspace(0, math.pi / 2, 5)[1:]: prof.append((R - 0.06 + 0.06 * math.cos(a), (W / 2 - 0.06) + 0.06 * math.sin(a)))
    for t in np.linspace(0, 1, 6)[1:]: prof.append((R - 0.08 - (R - 0.08 - rr - 0.01) * t, W / 2 * (0.88 + 0.12 * math.sin((1 - t) * math.pi * 0.9))))
    return prof


def steel_disc(rr, x_face, dish, seg, holes=8):
    """steel disc wheel: rim flange, dished disc with hand holes (dark pockets), hub and nuts; face toward +x"""
    rim = lathe([(rr - 0.03, x_face - 0.20), (rr + 0.02, x_face - 0.19), (rr + 0.02, x_face - 0.17), (rr - 0.01, x_face - 0.16),
                 (rr - 0.01, x_face - 0.02), (rr + 0.025, x_face - 0.01), (rr + 0.025, x_face), (rr - 0.02, x_face - 0.005),
                 (rr - 0.05, x_face - dish), (rr * 0.55, x_face - dish), (rr * 0.42, x_face - dish + 0.03), (0.0, x_face - dish + 0.03)], seg, 'x')
    pockets = []
    for k in range(holes):
        a = (k + 0.5) * 2 * math.pi / holes
        V, F = LK.box((0, 0, 0), (0.012, 0.07, 0.09))
        pockets.append((xf(V, rotm('X', a + math.pi / 2), (x_face - dish + 0.004, rr * 0.66 * math.cos(a), rr * 0.66 * math.sin(a))), F))
    hub = lathe([(0.0, x_face - dish + 0.09), (0.06, x_face - dish + 0.087), (0.09, x_face - dish + 0.065), (0.10, x_face - dish + 0.03)], 20, 'x')
    nuts = []
    for k in range(10):
        a = k * 2 * math.pi / 10
        V, F = lathe([(0.0, 0), (0.016, 0), (0.016, 0.03), (0.0, 0.034)], 6, 'x')
        nuts.append((xf(V, None, (x_face - dish + 0.03, 0.15 * math.cos(a), 0.15 * math.sin(a))), F))
    return rim, merge(*pockets), merge(hub, *nuts)


def wheel(side, dual):
    R, rr = S['tyre_r'], S['rim_r']; seg = int(48 * max(Q, 0.5)) // 2 * 2
    parts = []; mi_of = []
    if not dual:
        W = S['tyre_w']; tyre = lathe(tyre_profile(W, R, rr), seg, 'x')
        rim, pk, hub = steel_disc(rr, W / 2 - 0.02, 0.07, seg)
        parts = [tyre, rim, pk, hub]
    else:
        W = S['dual_w']; off = (W + S['dual_gap']) / 2
        t1 = lathe(tyre_profile(W, R, rr), seg, 'x'); t1 = (np.asarray(t1[0]) + [off, 0, 0], t1[1])
        t2 = lathe(tyre_profile(W, R, rr), seg, 'x'); t2 = (np.asarray(t2[0]) - [off, 0, 0], t2[1])
        rim, pk, hub = steel_disc(rr, off + W / 2 - 0.02, 0.16, seg)       # outer dual: deep dish (the inner wheel sits behind it)
        rim2, pk2, _ = steel_disc(rr, -off + W / 2 - 0.02, 0.03, seg)
        parts = [merge(t1, t2), merge(rim, rim2), merge(pk, pk2), hub]
    if side < 0: parts = [mirror_x(*p) for p in parts]
    V, F = merge(*parts)
    mi = sum(([k] * len(p[1]) for k, p in enumerate(parts)), [])
    return V, F, mi


# ------------------------------------------------------------------ interior
def build_interior():
    fz = S['floor_z']; xi = XS - 0.05
    floor = lbox((0, (YR + YF) / 2, fz - 0.01), (2 * xi, YF - YR - 0.10, 0.02))
    # ceiling: the roof section inset 6 cm, from the window tops across
    half = body_half(); keep = half[:, 1] >= S['win_z'][1] + 0.02; hh = half[keep]
    R2 = np.vstack([hh, (hh * [-1, 1])[::-1][1:]])
    t = np.gradient(R2, axis=0); N2 = np.c_[t[:, 1], -t[:, 0]]; N2 /= np.linalg.norm(N2, axis=1)[:, None]
    if np.sum(np.einsum('ij,ij->i', N2, R2 - [0, fz])) < 0: N2 = -N2
    R2 = R2 - N2 * 0.06
    rings = [np.c_[R2[:, 0], np.full(len(R2), y), R2[:, 1]] for y in ysteps(YR + 0.06, YF - 0.06)]
    ceil = loft(rings, closed_c=False)
    # wall panels under the windows and the end walls (so the inside of the shell never shows bare)
    walls = []
    for s in (1, -1):
        walls.append(lbox((s * (xi + 0.01), (YR + 2.70) / 2, (fz + S['win_z'][0] - 0.06) / 2), (0.02, 2.70 - YR - 0.12, S['win_z'][0] - 0.06 - fz)))
    walls.append(lbox((0, YR + 0.05, (fz + 1.30) / 2 + 0.05), (2 * xi - 0.02, 0.02, 1.30 - fz - 0.1)))      # rear wall under the door glass
    walls.append(lbox((0, YR + 0.05, 3.15), (2 * xi - 0.1, 0.02, 0.30)))
    walls.append(lbox((0, YF - 0.06, (fz + 2.22) / 2), (2 * xi - 0.02, 0.02, 2.22 - fz)))                # front bulkhead under the windshield
    # bench seats: high padded backs, two per row, aisle in the middle
    seats = []; ya, yb = S['win_y']; n = S['n_win']; p = (yb - ya) / n
    back_top = 2.30
    for i in range(n - 1):
        y = ya + (i + 0.5) * p - 0.16                     # seat back just behind each window centre; cushion ahead of it
        for s in (1, -1):
            xc = s * (xi - 0.52)
            seats.append(rbox((xc, y + 0.26, fz + 0.42), (0.96, 0.46, 0.12), 0.05, 4))              # cushion
            seats.append(rbox((xc, y, (fz + 0.36 + back_top) / 2), (0.98, 0.11, back_top - fz - 0.36), 0.05, 4))   # back
            seats.append(LK.box((xc, y + 0.26, fz + 0.18), (0.86, 0.36, 0.34)))            # seat riser
    # driver: seat, dash, steering wheel, a modesty panel and stanchion by the door
    dash = [rbox((0, YF - 0.30, 2.08), (2 * xi - 0.1, 0.48, 0.24), 0.05, 4), rbox((-0.70, YF - 0.62, 1.70), (0.50, 0.30, 0.55), 0.04, 4)]
    dseat = [rbox((-0.70, 2.55, fz + 0.50), (0.56, 0.52, 0.12), 0.05, 4), rbox((-0.70, 2.25, fz + 1.00), (0.54, 0.12, 0.90), 0.05, 4)]
    sw = G.tube(np.array([(-0.70 + 0.20 * math.cos(a), YF - 0.75 + 0.06 * math.sin(a) * 0, 1.98 + 0.20 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]), 0.018, 8, cap=False)
    col = G.tube(np.array([(-0.70, YF - 0.75, 1.98), (-0.70, YF - 0.45, 1.80)]), 0.03, 8)
    swV = xf(sw[0] - [-0.70, YF - 0.75, 1.98], rotm('X', math.radians(-35)), (-0.70, YF - 0.75, 1.98))
    metal = [G.tube(np.array([(1.10, 2.62, fz), (1.10, 2.62, 2.95)]), 0.02, 8), LK.box((0.70, 2.62, fz + 0.55), (0.80, 0.03, 0.90))]
    return floor, ceil, merge(*walls), merge(*seats), merge(*dash, *dseat), merge((swV, sw[1]), col), merge(*metal)


# ------------------------------------------------------------------ assemble
def add(name, VF, m, parent, sharp=None, smooth=True):
    return obj(name, VF[0], VF[1], [m], parent=parent, sharp=sharp, smooth=smooth)


def fix_normals(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); o.data.update()


def tri(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY'); bm.to_mesh(o.data); bm.free(); o.data.update()


root = bpy.data.objects.new(S['name'], None); G.COLL.objects.link(root)
body = bpy.data.objects.new('body', None); G.COLL.objects.link(body); body.parent = root

(VB, FB), HALF = build_body()
shell = obj('body_shell', VB, FB, ['paint_body'], parent=body); fix_normals(shell); tri(shell)
cut(shell, arch_cutters(1.0, 1.9))      # wheel wells: the cut walls stay as the well liner (inner wall at x 1.0)
G.drop_loose(shell)
open_holes(shell, hole_rects())          # windows, door and windshield: real openings in the skin (no boxes behind them)
with bpy.context.temp_override(object=shell, active_object=shell, selected_objects=[shell]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
sharpen_caps(shell, (YR, YF))

VN, FN = build_nose()
nose = obj('hood_fenders', VN, FN, ['paint_body'], parent=body); fix_normals(nose); tri(nose)
cut(nose, [c for c in arch_cutters(1.0, 1.9)[:2]])
G.drop_loose(nose)
with bpy.context.temp_override(object=nose, active_object=nose, selected_objects=[nose]): bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
sharpen_caps(nose, (S['YNF'],))

sur, gl, ws, sash = build_glass_and_surrounds()
add('glass_surrounds', sur, 'trim_surround_black', body, sharp=50)
add('side_glass', gl, 'glass', body); add('windshield_glass', ws, 'glass', body)
add('sashes', sash, 'trim_sash_alu', body, sharp=50)
dfr, dgl, dsteps, dkick = build_entrance_door()
add('door_entrance_frame', dfr, 'trim_surround_black', body, sharp=50); add('door_entrance_glass', dgl, 'glass', body)
add('door_kick_plate', dkick, 'trim_sash_alu', body, sharp=50)
add('rub_rails', build_rails(), 'trim_rubrail_black', body, sharp=50)
add('shut_lines', build_shut_lines(), 'satin_black', body)
add('panel_seams', build_panel_seams(), 'satin_black', body, smooth=False)
add('wipers', build_wipers(), 'satin_black', body)
rh, rhg = build_rear_door_parts()
add('door_rear_handle', rh, 'chrome_bright', body, sharp=50); add('door_rear_hinges', rhg, 'chassis_mech', body, sharp=50)
add('livery_school_bus', build_lettering(), 'paint_livery_black', body, smooth=False)
FL_MAT = {'lamp_flash_housing': 'lamp_bucket_black', 'lamp_flash_rim': 'chrome_bright', 'lamp_flash_reflector': 'lamp_reflector',
          'lamp_flash_bulb': 'lamp_bulb', 'lamp_flash_amber': 'lamp_amber', 'lamp_flash_red': 'light_tail', 'lamp_flash_hood': 'lamp_bucket_black'}
for k, vfs in build_flashers().items(): add(k, merge(*vfs), FL_MAT[k], body)
SA_MAT = {'stop_arm_box': 'mech_bumper_black', 'stop_arm_sign': 'mech_stop_red', 'stop_arm_white': 'mech_stop_white', 'stop_arm_lamp': 'light_tail'}
for k, vfs in build_stop_arm().items(): add(k, merge(*vfs), SA_MAT[k], body, sharp=40, smooth=k != 'stop_arm_white')
KIT_MAT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
           'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens', 'lamp_turn_bezel': 'chrome_bright',
           'lamp_turn_reflector': 'lamp_reflector', 'lamp_turn_bulb': 'lamp_bulb', 'lamp_turn': 'lamp_amber',
           'grille_surround': 'chrome_bright', 'grille': 'mech_grille_back', 'grille_bars': 'mech_grille_argent', 'grille_centre_bar': 'chrome_bright'}
for k, vfs in build_front().items(): add(k, merge(*vfs), KIT_MAT[k], body, sharp=40 if k.startswith('grille') else None)
fb, fbr = build_bumper_front(); add('bumper_front', fb, 'mech_bumper_black', body, sharp=35); add('bumper_brackets', fbr, 'chassis_mech', body)
if PLOW:
    plow = bpy.data.objects.new('plow', None); G.COLL.objects.link(plow); plow.parent = root
    PL_MAT = {'plow_blade': 'mech_plow_black', 'plow_ribs': 'mech_plow_black', 'plow_rails': 'mech_plow_black', 'plow_edge': 'mech_plow_steel',
              'plow_edge_bolts': 'mech_plow_steel', 'plow_frame': 'chassis_mech', 'plow_ram': 'mech_plow_black', 'plow_ram_rod': 'chrome',
              'plow_marker_rods': 'mech_plow_black', 'plow_marker_tips': 'mech_marker_orange'}
    for k, vf in build_plow(float(np.max(np.asarray(fb[0])[:, 1]))).items(): fix_normals(add(k, vf, PL_MAT[k], plow, sharp=40))
rb, rbr, plt = build_bumper_rear(); add('bumper_rear', rb, 'mech_bumper_black', body, sharp=35)
add('bumper_rear_brackets', rbr, 'chassis_mech', body); add('plate', plt, 'plate_number', body)
RL_MAT = {'lamp_tail_housing': 'lamp_bucket_black', 'lamp_tail_bezel': 'chrome_bright', 'lamp_tail_reflector': 'lamp_reflector',
          'lamp_tail_bulb': 'lamp_bulb', 'lamp_tail': 'light_tail', 'lamp_tail_turn': 'lamp_amber'}
for k, vfs in build_rear_lamps().items(): add(k, merge(*vfs), RL_MAT[k], body)
cvp, cvg = build_crossview(); add('mirror_crossview', cvp, 'mech_mirror_satin', body); add('mirror_crossview_glass', cvg, 'mirror_glass', body)
for s, mp, mg in build_mirrors():
    nm = 'mirror_r' if s > 0 else 'mirror_l'
    add(nm, mp, 'mech_mirror_satin', body); add(nm + '_glass', mg, 'mirror_glass', body)
add('roof_hatch', build_hatch(), 'mech_hatch', body, sharp=50)
lin, lip = build_arch_parts(); add('arch_lips', lip, 'mech_flare_satin', body)
add('mud_flaps', build_mudflaps(), 'mech_arch_liner', body, sharp=40)

inter = bpy.data.objects.new('interior', None); G.COLL.objects.link(inter); inter.parent = root
fl, ce, wl, se, ds, sw, me = build_interior()
add('interior_floor', fl, 'interior_floor', inter, sharp=40); add('interior_ceiling', ce, 'interior_ceiling', inter)
add('interior_walls', wl, 'interior_panel', inter, sharp=40); add('seats', se, 'interior_seat_vinyl', inter)
add('dash', ds, 'interior_dash', inter); add('dash_steering', sw, 'interior_dash', inter); add('interior_rails', me, 'interior_metal', inter)
# (steering wheel node is 'dash_steering', not '*wheel*': car-game spins any node named wheel)
add('interior_steps', dsteps, 'interior_floor', inter, sharp=40)

ch = bpy.data.objects.new('chassis', None); G.COLL.objects.link(ch); ch.parent = root
fr, mech, ex = build_chassis()
add('frame', fr, 'chassis_mech', ch, sharp=40); add('axles_drivetrain', mech, 'chassis_mech', ch); add('exhaust', ex, 'mech_exhaust', ch)

for nm, (x, y, z), side, dual in (('wheel_front_l', S['wheel_front'], -1, False), ('wheel_front_r', S['wheel_front'], 1, False),
                                   ('wheel_rear_l', S['wheel_rear'], -1, True), ('wheel_rear_r', S['wheel_rear'], 1, True)):
    V, F, mi = wheel(side, dual)
    w = obj(nm, V, F, ['rubber_tyre', 'mech_wheel_steel', 'mech_wheel_dark', 'chrome'], mi=mi, parent=root)
    w.location = (side * x, y, z)

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)

if AO:
    G.bake_ao(fixed={'side_glass': 0.98, 'windshield_glass': 0.98, 'door_entrance_glass': 0.98, 'glass_surrounds': 0.9,
                     'mirror_r_glass': 1.0, 'mirror_l_glass': 1.0, 'mirror_crossview_glass': 1.0, 'lamp_': 1.0, 'grille': 0.85,
                     'plate': 1.0, 'shut_lines': 0.8, 'livery_': 0.95, 'rub_rails': 0.9, 'sashes': 0.95, 'stop_arm': 0.95,
                     'bumper_': 0.9, 'door_': 0.9, 'plow_marker_tips': 1.0, 'plow_edge': 0.9}, samples=64)

def relax_shade(o, iters=4):
    """even out the baked shade over a big flat skin (the end walls' irregular triangles after the window cuts left blotchy
    AO that read as wrinkles): a few rounds of averaging each vertex with its edge neighbours"""
    me = o.data; ca = me.color_attributes.get('Col')
    if ca is None: return
    n = len(me.vertices); E = np.zeros(len(me.edges) * 2, np.int64); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
    c = np.zeros(n * 4); ca.data.foreach_get('color', c); c = c.reshape(-1, 4); g = c[:, 0].copy()
    deg = np.bincount(E.ravel(), minlength=n).astype(float)
    for _ in range(iters):
        acc = np.zeros(n); np.add.at(acc, E[:, 0], g[E[:, 1]]); np.add.at(acc, E[:, 1], g[E[:, 0]])
        g = 0.5 * g + 0.5 * np.where(deg > 0, acc / np.maximum(deg, 1), g)
    c[:, 0] = c[:, 1] = c[:, 2] = g; ca.data.foreach_set('color', c.ravel())


if AO:
    for nm in ('body_shell', 'hood_fenders'): relax_shade(SC.objects[nm])

SC['birco'] = json.dumps({'vehicle': S['name'], 'blueprint': 'bus_g1', 'base': 'bus',
                          'method': 'analytic body box + tilt nose skins, openings cut through, separate parts, baked AO; no textures'})
print('REPORT', json.dumps({'tris_total': int(sum(G.TRIS.values())), 'tris': {k: int(v) for k, v in sorted(G.TRIS.items(), key=lambda kv: -kv[1])}}))
json.dump(dict(about='deliberate crisp lines of ' + S['name'] + ' (bus_g1.py); recon/sedan/gates.py MF_FEATURES',
               tol=0.03, max_deg=40.0, lines=[np.round(np.asarray(l), 4).tolist() for l in FEATURES]),
          open(OUT.replace('.glb', '.features.json'), 'w'))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
