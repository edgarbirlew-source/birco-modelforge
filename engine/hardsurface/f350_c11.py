"""Candidate C11 (owner spec 2026-11-05 11:18Z): the cab glass area of C10 rebuilt from curves.

No-AI zone: cowl to roof front edge, A-pillar to A-pillar, both front door windows, both mirrors. Nothing in C11 comes
from the AI mesh anywhere (C10 already had none); inside the zone every part is new and built from edge curves in
engine/hardsurface/curves.py. Old parts in the zone (windshield, seal, front door glass and frames, quarter glass,
mirrors) are removed, and the old body faces inside the zone are cut out, so nothing patched remains there.

Inputs are measured, never invented: windshield corners from the two-photo solve (C6, evidence/f350_correction/c6/
c6_game_report.json), mirror arm and head points from the photo trace (trace_c6.json), the cab side tumblehome and roof
line probed on the C10 body outside the zone. The left side is built and mirrored to make the right.

usage: python f350_c11.py C10.glb C11.glb REPORT.json
"""
import sys, os, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..'))
from engine.apprentice import geom
import curves as K

# ---- measured inputs (record frame: x+ passenger, y up, z+ rear, metres) -------------------------------------
WS_BASE_CORNER = np.array([0.8228, 1.0172, 0.6961])     # two-photo solve (C6 report: windshield.base_corner)
WS_TOP_CORNER = np.array([0.6784, 1.4475, 1.1483])      # two-photo solve (C6 report: windshield.top_corner)
WS_BASE_CENTRE = np.array([0.0, 1.030, 0.598])          # C10 body cowl line at x=0 (probe, outside the zone)
WS_TOP_CENTRE = np.array([0.0, 1.4475, 1.100])          # plan sag 0.05 at the header (C6 report: windshield.sag)
CROWN = 0.010                                           # outward crown at the centre (C6 report crown 0.02 is the chord sag; half of it is the bulge over the flat chord)
TUMBLE = np.array([[0.985, 0.958], [1.10, 0.923], [1.25, 0.892], [1.40, 0.862], [1.45, 0.854]])   # (y, x) cab side, probed
MIRROR = dict(arm_door_upper=[1.0872, 1.0411, 0.7528], arm_door_lower=[1.0898, 0.8998, 0.7515],
              head_inner_upper=[1.146, 1.0421, 0.8453], head_inner_bottom=[1.1457, 0.85, 0.8637])   # trace_c6.json
HEAD = dict(x=(1.146, 1.32), y=(0.84, 1.17), z=(0.84, 1.01))   # mirror head box of C9/C10 (photo-fitted in C6)
GLASS_T = 0.005; GAP = 0.006; FRIT_W = 0.070; PILLAR_DZ = 0.085; DOOR_INSET = 0.010
BELT_Y = 1.000; DOOR_REAR_Z = 1.815; DOOR_TOP_Y = 1.425; KNEE_Y = 1.12; SAIL_REAR_Z = 0.94
INSIDE = np.array([0.0, 1.1, 1.4])                      # a point inside the cab

p_tumble = np.polyfit(TUMBLE[:, 0], TUMBLE[:, 1], 2)
x_side = lambda y: float(np.polyval(p_tumble, y))       # |x| of the cab side at height y


# ---- windshield ---------------------------------------------------------------------------------------------
def ws_surface():
    bc, tc = WS_BASE_CORNER, WS_TOP_CORNER
    def c_lo(u):
        s = 2 * u - 1; return np.array([bc[0] * s, WS_BASE_CENTRE[1] + (bc[1] - WS_BASE_CENTRE[1]) * s ** 4, WS_BASE_CENTRE[2] + (bc[2] - WS_BASE_CENTRE[2]) * s ** 4])
    def c_hi(u):
        s = 2 * u - 1; return np.array([tc[0] * s, tc[1], WS_TOP_CENTRE[2] + (tc[2] - WS_TOP_CENTRE[2]) * s ** 4])
    d_lo = lambda v: c_lo(0) + v * (c_hi(0) - c_lo(0))
    d_hi = lambda v: c_lo(1) + v * (c_hi(1) - c_lo(1))
    n0 = np.cross([1, 0, 0], c_hi(0.5) - c_lo(0.5)); n0 /= np.linalg.norm(n0)
    if (INSIDE - c_lo(0.5)) @ n0 > 0: n0 = -n0                     # outward
    bulge = lambda u, v: CROWN * 16 * u * (1 - u) * v * (1 - v) * n0
    return K.coons(c_lo, c_hi, d_lo, d_hi, bulge), n0


def extend(f, a=0.0, b=0.0):
    """the same patch evaluated slightly beyond its edges (u in [-a, 1+a], v in [-b, 1+b])"""
    return lambda u, v: f(-a + (1 + 2 * a) * u, -b + (1 + 2 * b) * v)


# ---- pillar (two-rail sweep, left side, mirrored) ------------------------------------------------------------
def pillar_left(f, n0, v0=-0.06, v1=1.05, n=48):
    vs = np.linspace(v0, v1, n)
    E, R, TU = [], [], []
    for v in vs:
        p = f(0.0, v); tu = f(0.01, v) - f(0.0, v); tu /= np.linalg.norm(tu)
        e = p - GAP * tu                                              # 6 mm outboard of the glass edge
        E.append(e); R.append(np.array([-x_side(e[1]), e[1], e[2] + PILLAR_DZ])); TU.append(tu)
    E, R = np.array(E), np.array(R)
    def section(e, r, tu):
        """outer face: a quadratic Bezier from the glass edge (tangent to the glass) round the corner to the cab side
        (tangent to the side); inner face 35 mm inside it. Smooth, one profile, the same at every station."""
        d1 = -tu; d2 = np.array([0.0, 0.0, -1.0])
        w0 = e - r; a, b, c, d, ee = d1 @ d1, d1 @ d2, d2 @ d2, d1 @ w0, d2 @ w0
        den = a * c - b * b; s1 = (b * ee - c * d) / den; s2 = (a * ee - b * d) / den
        k = 0.5 * ((e + s1 * d1) + (r + s2 * d2))
        k = k + 0.012 * (np.array([-1.0, 0, 0]) + n0) / np.linalg.norm(np.array([-1.0, 0, 0]) + n0)   # a little fuller
        ts = np.linspace(0, 1, 20)
        arc = [(1 - t) ** 2 * e + 2 * t * (1 - t) * k + t ** 2 * r for t in ts]
        r_in = r + 0.035 * np.array([1.0, 0, 0]); e_in = e - 0.035 * n0
        mid = 0.5 * (r_in + e_in) - 0.02 * (k - 0.5 * (e + r)) / max(1e-9, np.linalg.norm(k - 0.5 * (e + r)))
        return np.array(arc + [r_in, mid, e_in])
    rings = [section(e, r, t) for e, r, t in zip(E, R, TU)]
    R = R.copy(); R[:, 2] = [ring[:, 2].max() for ring in rings]      # rear rail = rearmost point of the pillar (door glass keeps its gap to it)
    return K.loft_rings(rings), E, R


# ---- door window (left) --------------------------------------------------------------------------------------
def door_map(z, y, w=0.0):
    """(z, y) on the cab side, w outward from it -> 3D (left side)"""
    return np.array([-(x_side(y) + w), y, z])


def door_outline(R):
    """front edge of the left door glass: pillar rear rail + gap from the top down to the knee, then straight to the
    sail at the belt line. Returns c_lo, c_hi, d_lo, d_hi in (z, y)."""
    rz = lambda y: float(np.interp(y, R[:, 1], R[:, 2]))
    def Rz(y):                                          # 6 mm square to the slanted pillar edge, not along z
        k = (rz(y + 0.005) - rz(y - 0.005)) / 0.01; return rz(y) + GAP * np.sqrt(1 + k * k)
    top_front = (Rz(DOOR_TOP_Y), DOOR_TOP_Y); knee = (Rz(KNEE_Y), KNEE_Y); belt_front = (SAIL_REAR_Z + GAP, BELT_Y)
    def d_front(v):                                    # v=0 at the belt, 1 at the top; knee at its height share
            vk = (KNEE_Y - BELT_Y) / (DOOR_TOP_Y - BELT_Y)
            if v <= vk:
                t = v / vk; return np.array([belt_front[0] + t * (knee[0] - belt_front[0]), BELT_Y + t * (KNEE_Y - BELT_Y)])
            y = KNEE_Y + (v - vk) / (1 - vk) * (DOOR_TOP_Y - KNEE_Y); return np.array([Rz(y), y])
    d_rear = lambda v: np.array([DOOR_REAR_Z, BELT_Y + v * (DOOR_TOP_Y - BELT_Y)])
    c_lo = lambda u: np.array([belt_front[0] + u * (DOOR_REAR_Z - belt_front[0]), BELT_Y])
    c_hi = lambda u: np.array([top_front[0] + u * (DOOR_REAR_Z - top_front[0]), DOOR_TOP_Y])
    return c_lo, c_hi, d_front, d_rear, Rz


def lift(fn2, w):
    return lambda t: door_map(*fn2(t), w=w)


def door_glass_left(R):
    c_lo, c_hi, d_f, d_r, Rz = door_outline(R)
    w = -DOOR_INSET                                     # 10 mm inside the frame / cab side surface
    f = K.coons(lift(c_lo, w), lift(c_hi, w), lift(d_f, w), lift(d_r, w))
    return K.slab(f, GLASS_T, nu=40, nv=24, inward=INSIDE), f, (c_lo, c_hi, d_f, d_r, Rz)


def frame_left(outline):
    """black window frame swept along the top, rear and front-lower (division bar) edges of the glass, 6 mm gap"""
    c_lo, c_hi, d_f, d_r, Rz = outline
    prof = K.rounded_rect_profile(0.016, 0.022, 0.005)          # (outward, in-plane) metres
    off = GAP + 0.011
    segs = {}
    # top edge: offset upward; rear edge: offset rearward; division bar: offset forward-down, normal to the bar
    top = [np.array([z, DOOR_TOP_Y + off]) for z in np.linspace(c_hi(0)[0] - 0.01, DOOR_REAR_Z + off, 40)]
    rear = [np.array([DOOR_REAR_Z + off, y]) for y in np.linspace(BELT_Y - 0.02, DOOR_TOP_Y + off, 30)]
    a = d_f(0.0); b = d_f((KNEE_Y - BELT_Y) / (DOOR_TOP_Y - BELT_Y)); t = (b - a) / np.linalg.norm(b - a); nrm = np.array([-t[1], t[0]])
    if nrm[0] > 0: nrm = -nrm                                  # forward
    bar = [a + s * (b - a) + off * nrm for s in np.linspace(-0.05, 1.05, 20)]
    for name, pts in (('top', top), ('rear', rear), ('bar', bar)):
        path = np.array([door_map(z, y, w=0.004) for z, y in pts])
        side = np.tile([-1.0, 0, 0], (len(path), 1))
        segs[name] = K.sweep(path, prof, side=side)
    return trimesh.util.concatenate(list(segs.values()))


def belt_left(R):
    z0 = float(np.interp(BELT_Y, R[:, 1], R[:, 2])) - 0.02
    path = np.array([door_map(z, BELT_Y - GAP - 0.012, w=0.004) for z in np.linspace(z0, DOOR_REAR_Z + 0.03, 60)])
    return K.sweep(path, K.rounded_rect_profile(0.014, 0.026, 0.005), side=np.tile([-1.0, 0, 0], (len(path), 1)))


def sail_left(outline, R):
    """flat black door sail between the pillar, the division bar and the belt (the mirror mounts on it)"""
    from shapely.geometry import Polygon
    c_lo, c_hi, d_f, d_r, Rz = outline
    vk = (KNEE_Y - BELT_Y) / (DOOR_TOP_Y - BELT_Y)
    ys = np.linspace(BELT_Y - 0.03, KNEE_Y + 0.02, 12)
    front = [(float(np.interp(y, R[:, 1], R[:, 2])) - 0.004, y) for y in ys]
    bar = [tuple(d_f(t) + np.array([GAP + 0.011, 0])) for t in np.linspace(vk, 0, 8)]
    poly = Polygon(front + bar + [(SAIL_REAR_Z + GAP + 0.011, BELT_Y - 0.03)]).buffer(0)
    pr = trimesh.creation.extrude_polygon(poly, 0.006)
    V = np.array([door_map(z, y, w=w - 0.001) for z, y, w in pr.vertices])
    return K.finish(V, pr.faces), float(poly.area)


# ---- mirror (left, one rigid piece) ---------------------------------------------------------------------------
def mirror_left():
    L = {k: np.array(v) * [-1, 1, 1] for k, v in MIRROR.items()}
    y_mid = 0.5 * (L['arm_door_upper'][1] + L['arm_door_lower'][1])
    xs = x_side(y_mid) + 0.006                                       # sail outer surface
    foot = K.rounded_box([abs(L['arm_door_upper'][0]) - xs + 0.012, 0.20, 0.075], 0.012,
                         [-(xs + abs(L['arm_door_upper'][0])) / 2 - 0.004, y_mid, 0.752])
    hx0, hx1 = HEAD['x']; head = K.rounded_box([hx1 - hx0, HEAD['y'][1] - HEAD['y'][0], HEAD['z'][1] - HEAD['z'][0]], 0.03,
                                               [-(hx0 + hx1) / 2, sum(HEAD['y']) / 2, sum(HEAD['z']) / 2])
    arms = [trimesh.creation.cylinder(radius=0.011, segment=[a + [0.02, 0, 0], b - [0.02, 0, 0]], sections=32) for a, b in
            ((L['arm_door_upper'], L['head_inner_upper']), (L['arm_door_lower'], L['head_inner_bottom']))]
    body = K.union([foot, head] + arms)
    body = K.finish(body.vertices, body.faces)
    glass = K.rounded_box([hx1 - hx0 - 0.03, HEAD['y'][1] - HEAD['y'][0] - 0.03, 0.004], 0.0019,
                          [-(hx0 + hx1) / 2, sum(HEAD['y']) / 2, HEAD['z'][1] + 0.0005])
    lens = K.rounded_box([0.045, 0.012, 0.004], 0.0019, [-(hx1 - 0.03), HEAD['y'][0] + 0.07, HEAD['z'][0] - 0.0005])
    return K.finish(body.vertices, body.faces), K.finish(glass.vertices, glass.faces), K.finish(lens.vertices, lens.faces), xs


def ws_param_cut(f, n0, P, u_lim=(-0.03, 1.03), v_lim=(-0.06, 1.04), out=0.08, inn=0.12):
    """True for points that lie over the windshield patch (its (u, v) inside the limits) within `out` in front of it
    or `inn` behind it: the old cab-front faces there are cut out (they poke through the new glass)."""
    from scipy.spatial import cKDTree
    us = np.linspace(-0.08, 1.08, 140); vs = np.linspace(-0.10, 1.08, 100)
    G = np.array([[f(u, v) for u in us] for v in vs]).reshape(-1, 3)
    UV = np.array([[u, v] for v in vs for u in us])
    d, i = cKDTree(G).query(P)
    uv = UV[i]; sd = ((P - G[i]) @ n0)
    return (uv[:, 0] >= u_lim[0]) & (uv[:, 0] <= u_lim[1]) & (uv[:, 1] >= v_lim[0]) & (uv[:, 1] <= v_lim[1]) & (sd < out) & (sd > -inn)


ROOF_Y = 1.516; ROOF_Z = 1.30           # C10 roof: flat at y 1.512-1.520 from z 1.28 rearward (probe outside the zone)


def header_left_right(f, n0):
    """roof front header: one Coons patch from just above the header seal up to the flat roof, full width, with a
    rounded (bulged) leading edge; 3 mm skin."""
    lift = GAP + 0.024
    def lo(u):
        u2 = -0.03 + 1.06 * u; p = f(u2, 1.0); tv = f(u2, 1.0) - f(u2, 0.99); tv /= np.linalg.norm(tv); return p + lift * tv
    def hi(u):
        q = lo(u); return np.array([q[0], ROOF_Y, ROOF_Z + (q[2] - lo(0.5)[2])])
    d0 = lambda v: lo(0) + v * (hi(0) - lo(0)); d1 = lambda v: lo(1) + v * (hi(1) - lo(1))
    up = n0 + np.array([0, 1.0, 0]); up /= np.linalg.norm(up)
    hdr = K.coons(lo, hi, d0, d1, bulge=lambda u, v: 0.025 * np.sin(np.pi * v) * up)
    return K.slab(hdr, 0.003, nu=64, nv=12, inward=INSIDE), hdr


HOOD_REAR_Z = 0.422                      # C10 hood rear edge (probe of hood_0, outside the zone)
HOOD_REAR_Y = np.array([[0.0, 1.031], [0.30, 1.030], [0.45, 1.028], [0.60, 1.025], [0.75, 1.018], [0.90, 0.980]])   # (|x|, y)


def cowl_panel(f, n0):
    """black cowl panel from 6 mm behind the hood rear edge up to the cowl seal: one Coons patch, slight dip."""
    hy = lambda x: float(np.interp(abs(x), HOOD_REAR_Y[:, 0], HOOD_REAR_Y[:, 1]))
    def hi(u):
        u2 = -0.01 + 1.02 * u; p = f(u2, 0.0); tv = f(u2, 0.01) - p; tv /= np.linalg.norm(tv)
        return p - (GAP + 0.016) * tv - 0.004 * n0
    def lo(u):
        x = hi(u)[0]; return np.array([x, hy(x) - 0.006, HOOD_REAR_Z + GAP])
    d0 = lambda v: lo(0) + v * (hi(0) - lo(0)); d1 = lambda v: lo(1) + v * (hi(1) - lo(1))
    cw = K.coons(lo, hi, d0, d1, bulge=lambda u, v: np.array([0, -0.010 * np.sin(np.pi * v) * np.sin(np.pi * u) ** 0.3, 0]))
    return K.slab(cw, 0.003, nu=64, nv=10, inward=INSIDE), hi


# ---- zone ----------------------------------------------------------------------------------------------------
def ws_z(y):
    return WS_BASE_CENTRE[2] + (y - WS_BASE_CENTRE[1]) * (WS_TOP_CENTRE[2] - WS_BASE_CENTRE[2]) / (WS_TOP_CENTRE[1] - WS_BASE_CENTRE[1])


def in_zone(P):
    """the no-AI zone (cowl to roof front edge, pillar to pillar, front door windows, mirrors), as a point test"""
    P = np.atleast_2d(P); x, y, z = P[:, 0], P[:, 1], P[:, 2]
    xs = np.polyval(p_tumble, y)
    front = (y >= 1.02) & (y <= 1.462) & (np.abs(x) <= xs + 0.02) & (z >= ws_z(y) - 0.03) & (z <= ws_z(y) + 0.13)
    door = (y >= 0.99) & (y <= 1.445) & (np.abs(x) >= 0.78) & (np.abs(x) <= xs + 0.02) & (z >= ws_z(y) - 0.03) & (z <= 1.83)
    mirror = (np.abs(x) >= 0.94) & (np.abs(x) <= 1.33) & (y >= 0.83) & (y <= 1.18) & (z >= 0.70) & (z <= 1.02)
    return front | door | mirror


# ---- build ---------------------------------------------------------------------------------------------------
def mat(parts, n):
    return parts[n].mesh.visual.material


def add(parts, name, m, material, src='curve'):
    m = m.copy() if hasattr(m, 'copy') else m
    N = np.asarray(m.vertex_normals)
    out = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), vertex_normals=N, process=False)
    out.visual = trimesh.visual.TextureVisuals(material=material)
    out.metadata['source'] = src
    parts[name] = geom.Part(name, out)


def drop_components(parts, name, keep_fn):
    """drop whole connected pieces (connectivity of the welded mesh, so a piece is never split along a UV seam)"""
    p = parts[name]; w = p.welded
    lab = trimesh.graph.connected_component_labels(w.face_adjacency, node_count=len(w.faces))
    keep = np.zeros(len(w.faces), bool); dropped = 0
    for c in np.unique(lab):
        k = lab == c; sub = trimesh.Trimesh(w.vertices, w.faces[k], process=False)
        if keep_fn(sub): keep |= k
        else: dropped += 1
    m = p.mesh; out = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces)[keep], process=False)
    out.remove_unreferenced_vertices(); out.visual = trimesh.visual.TextureVisuals(material=m.visual.material)
    p.set_mesh(out); return dropped


def main(src, dst, rep):
    parts, scene = geom.load(src)
    log = {}
    M = dict(glass=mat(parts, 'windshield_glass'), side_glass=mat(parts, 'cab_glass'), paint=mat(parts, 'body_3cd43a'),
             trim=mat(parts, 'window_frames'), rubber=mat(parts, 'windshield_seal'), mirror=mat(parts, 'mirror_L_0'),
             chrome=mat(parts, 'mirror_L_1'), amber=mat(parts, 'mirror_L_3'))
    frit_mat = M['rubber'].copy(); frit_mat.name = 'ceramic_frit_black'; frit_mat.roughnessFactor = 0.35

    # 1. remove the old parts of the zone
    removed = [n for n in list(parts) if n.startswith(('windshield_glass', 'windshield_seal', 'mirror_', 'quarter_glass_'))]
    for n in removed: del parts[n]
    front_door = lambda c: not (abs(c.bounds.mean(0)[0]) > 0.8 and c.bounds[1][2] < 1.85 and c.bounds[0][1] > 0.9)
    log['removed'] = dict(parts=removed, cab_glass_front_panes=drop_components(parts, 'cab_glass', front_door),
                          window_frames_front_door=drop_components(parts, 'window_frames', front_door))

    # 2. cut the old body out of the zone (zone box + everything over the windshield patch + the header strip)
    f, n0 = ws_surface()
    def cut_mask(C):
        hdr = (C[:, 1] > 1.43) & (C[:, 2] < ROOF_Z - 0.005) & (np.abs(C[:, 0]) < 0.87) & (C[:, 2] > ws_z(C[:, 1]) - 0.08)
        cowl = (np.abs(C[:, 0]) < 0.85) & (C[:, 1] > 0.95) & (C[:, 1] < 1.07) & (C[:, 2] > HOOD_REAR_Z + 0.004) & (C[:, 2] < 0.72)
        return in_zone(C) | ws_param_cut(f, n0, C) | hdr | cowl
    log['body_faces_cut_from_zone'] = {}
    for n in list(parts):
        if n.startswith(('body_3cd43a', 'body_a74ea7', 'door_trim', 'badges')):
            p = parts[n]; w = p.welded; k = ~cut_mask(w.triangles_center)
            if (~k).any():
                q = trimesh.Trimesh(w.vertices, w.faces[k], process=False); q.remove_unreferenced_vertices()
                q.visual = trimesh.visual.TextureVisuals(material=p.mesh.visual.material); p.set_mesh(q)
                log['body_faces_cut_from_zone'][n] = int((~k).sum())

    # 3. windshield: one Coons patch on 4 edge curves, 5 mm glass, black ceramic band, cowl/header seals
    ws = K.slab(f, GLASS_T, nu=64, nv=40, inward=INSIDE)
    add(parts, 'windshield_glass', ws, M['glass'])
    width = np.linalg.norm(f(1, 0.5) - f(0, 0.5)); height = np.linalg.norm(f(0.5, 1) - f(0.5, 0))
    frit = K.ring_slab(f, (FRIT_W / width, FRIT_W / height), 0.0008, GLASS_T + 0.0004, inward=INSIDE)
    add(parts, 'windshield_frit', frit, frit_mat)
    up = np.array([0, 1.0, 0])
    for name, v, sgn in (('windshield_seal_cowl', 0.0, -1), ('windshield_seal_header', 1.0, 1)):
        path = np.array([f(u, v) + sgn * GAP * (f(u, v + 0.01 * sgn) - f(u, v)) / max(1e-9, np.linalg.norm(f(u, v + 0.01 * sgn) - f(u, v))) * -1
                         for u in np.linspace(-0.01, 1.01, 80)])
        side = np.tile(n0, (len(path), 1))
        add(parts, name, K.sweep(path, K.rounded_rect_profile(0.012, 0.024, 0.005), side=side), M['rubber'])
    log['windshield'] = dict(width_m=round(float(width), 3), height_m=round(float(height), 3), faces=int(len(ws.faces)),
                             frit_band_mm=FRIT_W * 1000, thickness_mm=GLASS_T * 1000, crown_mm=CROWN * 1000)

    hd, _ = header_left_right(f, n0)
    add(parts, 'roof_header', hd, M['paint'])
    cw, _ = cowl_panel(f, n0)
    add(parts, 'cowl_panel', cw, M['trim'])

    # 4. A-pillars: two-rail sweep, left built, right mirrored
    pl, E, R = pillar_left(f, n0)
    add(parts, 'a_pillar_L', pl, M['paint']); add(parts, 'a_pillar_R', K.mirror_x(pl), M['paint'])
    log['a_pillar'] = dict(faces=int(len(pl.faces)), rail_front_bottom=E[0].round(3).tolist(), rail_rear_top=R[-1].round(3).tolist())

    # 5. door glass, frame, belt strip, sail (left built, right mirrored)
    dg, fdg, outline = door_glass_left(R)
    fr = frame_left(outline); bl = belt_left(R); sl, sail_area = sail_left(outline, R)
    for nm, mm, mt in (('door_glass_L', dg, M['side_glass']), ('door_frame_L', fr, M['trim']), ('beltline_L', bl, M['trim']), ('door_sail_L', sl, M['trim'])):
        add(parts, nm, mm, mt); add(parts, nm[:-1] + 'R', K.mirror_x(mm), mt)
    log['door'] = dict(glass_faces=int(len(dg.faces)), sail_area_cm2=round(sail_area * 1e4, 1))

    # 6. interior backing (dark), so the cab is not see-through where the old body was cut out
    fb = extend(f, 0.02, 0.04)
    back = K.slab(lambda u, v: fb(u, v) - 0.035 * n0, 0.003, nu=24, nv=16)        # 30 mm behind the glass, its edges run into the pillars' inner faces
    add(parts, 'cab_interior_front', back, M['trim'])
    c_lo, c_hi, d_f, d_r, Rz = outline
    zf = lambda y: float(np.interp(y, R[:, 1], R[:, 2])) - 0.005         # starts inside the pillar's rear inner corner, never in front of it
    y0, y1 = 0.97, 1.44
    side_back = K.coons(lambda u: door_map(zf(y0) + u * (1.85 - zf(y0)), y0, -0.035), lambda u: door_map(zf(y1) + u * (1.85 - zf(y1)), y1, -0.035),
                        lambda v: door_map(zf(y0 + v * (y1 - y0)), y0 + v * (y1 - y0), -0.035), lambda v: door_map(1.85, y0 + v * (y1 - y0), -0.035))
    sb = K.slab(side_back, 0.003, nu=16, nv=10)
    add(parts, 'cab_interior_L', sb, M['trim']); add(parts, 'cab_interior_R', K.mirror_x(sb), M['trim'])

    # 7. mirrors: one rigid piece (foot, two straight arms, head), bolted at the sail; glass and lens on the head
    body, glass, lens, xs = mirror_left()
    for sd, fn in (('L', lambda x: x), ('R', K.mirror_x)):
        add(parts, f'mirror_{sd}', fn(body), M['mirror']); add(parts, f'mirror_{sd}_glass', fn(glass), M['chrome'])
        add(parts, f'mirror_{sd}_lens', fn(lens), M['amber'])
    log['mirror'] = dict(faces=int(len(body.faces)), components=int(len(body.split(only_watertight=False))), sail_surface_x=round(xs, 4))

    # 8. the antenna base stood on cowl faces that were cut out: seat it on the new cowl panel (rigid move down)
    if 'antenna' in parts:
        a = parts['antenna']; d = float(trimesh.proximity.closest_point(parts['cowl_panel'].welded, a.welded.vertices)[1].min())
        if d > 0.001:
            m = a.mesh.copy(); m.apply_translation([0, -(d - 0.0005), 0]); a.set_mesh(m); log['antenna_seated_mm'] = round(1000 * (d - 0.0005), 1)
    for n, p in parts.items():
        p.mesh.metadata.setdefault('source', 'curve' if p.mesh.metadata.get('source') == 'curve' else 'hand')
    geom.save(parts, scene, dst)
    srcs = {n: p.mesh.metadata.get('source', 'hand') for n, p in parts.items()}
    json.dump(dict(base=src, log=log, sources=srcs), open(rep, 'w'), indent=1, default=float)
    print(json.dumps(log, default=float)[:3000])


if __name__ == '__main__':
    main(*sys.argv[1:4])
