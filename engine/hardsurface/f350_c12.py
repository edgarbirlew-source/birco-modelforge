"""Candidate C12 (owner spec 2026-11-05 11:53Z): detail pass on C11, five items only, nothing else touched.

  1. headlamp top corners: everything of the lamp (housing, lens, surround, closing plate) and the body flap above the
     lamp is brought under the hood/fender seam line with a 4.5 mm gap; the right lamp is the left lamp mirrored
  2. A-pillar to windshield: a black urethane molding fills the 6 mm gap along the whole pillar, so no light passes
  3. mirror base: the box foot is replaced by a triangular sail mount on the door's front corner, flush with the door
     skin and the beltline; arms bolt to it; one rigid assembly per side, mirrored
  4. hood: one smooth curve-based surface (heights from the C11 hood as positions only), scoop and louvres as clean
     modelled inserts, mirrored; 3-6 mm gaps to the fenders and the grille shroud
  5. no AI-mesh geometry (C11 already has none; every new part is tagged source=curve)

usage: python f350_c12.py C11.glb C12.glb REPORT.json
"""
import sys, os, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..'))
from engine.apprentice import geom
import curves as K
import f350_c11 as C11

LAMP_GAP = 0.0045                       # lamp top to the underside of the hood / fender (3-6 mm)
LAMP_BOX = dict(x=(0.55, 1.02), z=(-0.73, -0.28))
LAMP_PARTS = ('light_head_', 'lamp_surround_', 'body_lamp_close_')


def mirror_part(m):
    out = C11.K.mirror_x(m) if len(getattr(m, 'vertex_normals', [])) else m
    return out


def fender_fit(fender, s):
    """the fender top surface over the lamp as a smooth function y(x, z) (quadratic in x, linear in z), fitted to
    rays on the fender_top part and extended outboard where the fender's outer edge is part of the body"""
    R = trimesh.ray.ray_triangle.RayMeshIntersector(fender); pts = []
    for x in np.linspace(0.66, 0.85, 12):
        for z in np.linspace(-0.64, -0.28, 12):
            loc, _, _ = R.intersects_location([[s * x, 3.0, z]], [[0, -1.0, 0]], multiple_hits=False)
            if len(loc): pts.append([x, z, loc[0][1]])
    P = np.array(pts); A = np.c_[np.ones(len(P)), P[:, 0], P[:, 0] ** 2, P[:, 1], P[:, 0] * P[:, 1]]
    c = np.linalg.lstsq(A, P[:, 2], rcond=None)[0]
    res = A @ c - P[:, 2]
    return (lambda x, z: c[0] + c[1] * np.abs(x) + c[2] * np.abs(x) ** 2 + c[3] * z + c[4] * np.abs(x) * z), float(np.abs(res).max())


def seam_height(panels, P, fit=None):
    """the seam line height above each point: the lowest hood/fender surface straight above it, or where no panel is
    above (outboard of the fender_top part, the fender's outer edge is body) the fitted fender top surface"""
    M = trimesh.util.concatenate(panels); R = trimesh.ray.ray_triangle.RayMeshIntersector(M)
    o = P.copy(); o[:, 1] = -1.0; d = np.tile([0, 1.0, 0], (len(P), 1))
    loc, ri, _ = R.intersects_location(o, d, multiple_hits=True)
    y = np.full(len(P), np.inf)
    for l, i in zip(loc, ri):
        if l[1] > P[i, 1] - 0.08 and l[1] < y[i]: y[i] = l[1]          # first panel surface from just below the point up
    if fit is not None:
        k = ~np.isfinite(y); y[k] = fit(P[k, 0], P[k, 2])
    return y


def in_lamp_box(V, s):
    return (s * V[:, 0] > LAMP_BOX['x'][0]) & (s * V[:, 0] < LAMP_BOX['x'][1]) & (V[:, 2] > LAMP_BOX['z'][0]) & (V[:, 2] < LAMP_BOX['z'][1])


def press_under(m, panels, s, log, name, gap=LAMP_GAP, fit=None):
    """move every vertex of m in the lamp box that is above (seam - gap) straight down to it"""
    V = np.asarray(m.vertices).copy(); k = in_lamp_box(V, s)
    if not k.any(): return m, 0
    y = seam_height(panels, V[k], fit); lim = y - gap
    hi = V[k, 1] > lim
    idx = np.where(k)[0][hi]; drop = V[idx, 1] - lim[hi]; V[idx, 1] = lim[hi]
    out = m.copy(); out.vertices = V
    if hi.any(): log[name] = dict(vertices_moved=int(hi.sum()), max_drop_mm=round(1000 * float(drop.max()), 1))
    return out, int(hi.sum())


# ---- 2. A-pillar molding ------------------------------------------------------------------------------------
def molding_left(f, n0, v0=-0.04, v1=1.03, n=60):
    """black urethane strip in the 6 mm gap between the glass edge and the pillar, 1.5 mm below the glass face"""
    path, side = [], []
    for v in np.linspace(v0, v1, n):
        p = f(0.0, v); tu = f(0.01, v) - p; tu /= np.linalg.norm(tu)
        nn = C11.K.normal(f, 0.0, min(max(v, 0), 1))
        if (C11.INSIDE - p) @ nn > 0: nn = -nn                         # outward
        path.append(p - 0.5 * C11.GAP * tu - 0.0055 * nn); side.append(nn)
    prof = C11.K.rounded_rect_profile(0.008, C11.GAP - 0.0004, 0.0018)  # (outward depth 8 mm, across the gap 5.6 mm)
    return C11.K.sweep(np.array(path), prof, side=np.array(side))


# ---- 3. mirror on a triangular sail mount
# door skin under the old mirror foot: C11 cut the zone's mirror box out of the body, which took this patch of door
# skin with it (the old foot hid the hole). Rebuilt as one curve surface on the measured skin profile (hole edge).
SKIN_PROFILE = np.array([[0.760, 1.002], [0.816, 0.993], [0.857, 0.985], [0.900, 0.979], [0.938, 0.972], [0.960, 0.962], [1.000, 0.956]])   # (y, |x|)


def door_skin_patch_left():
    from scipy.interpolate import PchipInterpolator
    xp = PchipInterpolator(SKIN_PROFILE[:, 0], SKIN_PROFILE[:, 1])
    y0, y1, z0, z1 = 0.765, 1.002, 0.665, 1.095
    P = lambda z, y: np.array([-(float(xp(y)) + 0.0004), y, z])
    f = C11.K.coons(lambda u: P(z0 + u * (z1 - z0), y0), lambda u: P(z0 + u * (z1 - z0), y1),
                    lambda v: P(z0, y0 + v * (y1 - y0)), lambda v: P(z1, y0 + v * (y1 - y0)))
    return C11.K.slab(f, 0.003, nu=30, nv=16, inward=C11.INSIDE)


# mount, arms, head
MOUNT_T = 0.024                          # mount thickness off the door skin
ARM_R = 0.011


DOOR_SURFACE_L = ('body_3cd43a', 'door_skin_patch_L', 'beltline_L', 'door_trim', 'door_frame_L', 'a_pillar_L', 'door_glass_L')   # door skin, belt strip, frame, pillar side, glass in its front corner


def mount_left(parts, R):
    """triangular sail mount on the left door's front corner. Its back face is the door skin / beltline surface
    (rays onto the C11 body, sail and belt strip: positions only), its face 24 mm out with a 7 mm bevel."""
    from shapely.geometry import Polygon
    rz = lambda y: float(np.interp(y, R[:, 1], R[:, 2])) + 0.0003           # against the pillar's rear edge, never forward of it
    ys = np.linspace(0.88, C11.KNEE_Y - 0.01, 10)
    front = [(rz(y), y) for y in ys]
    poly = Polygon(front + [(C11.SAIL_REAR_Z - 0.01, C11.BELT_Y + 0.02), (C11.SAIL_REAR_Z + 0.02, 0.95)]).buffer(0.012).buffer(-0.012)
    inner = poly.buffer(-0.007)
    def ring(pg, k=140):
        b = pg.exterior; pts = [b.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, k, endpoint=False)]
        a = np.array(pts); i0 = np.argmin(a[:, 0] + a[:, 1]); a = np.roll(a, -i0, 0)
        if Polygon(a).exterior.is_ccw is False: a = a[::-1]
        return a
    ro, ri = ring(poly), ring(inner)
    skin = trimesh.util.concatenate([parts[n].welded for n in DOOR_SURFACE_L if n in parts])   # the C11 sail plate is removed: seat on what stays
    RI = trimesh.ray.ray_triangle.RayMeshIntersector(skin)
    def on_skin(zy):
        o = np.c_[np.full(len(zy), -1.6), zy[:, 1], zy[:, 0]]; d = np.tile([1.0, 0, 0], (len(zy), 1))
        loc, idx, _ = RI.intersects_location(o, d, multiple_hits=False)
        x = np.array([-C11.x_side(y) for y in zy[:, 1]]); hit = np.zeros(len(zy), bool)
        for l, i in zip(loc, idx): x[i] = max(l[0], -1.02); hit[i] = True
        if (~hit).any():                                                 # over an opening (frame to glass): nearest skin depth
            c, _, _ = trimesh.proximity.closest_point(skin, np.c_[x, zy[:, 1], zy[:, 0]][~hit]); x[~hit] = c[:, 0]
        return x, zy
    xo, ro = on_skin(ro); xi, ri = on_skin(ri)
    back = np.c_[xo + 0.0008, ro[:, 1], ro[:, 0]]                       # 0.8 mm into the skin: seated, no gap
    A = np.c_[np.ones(len(ro)), ro[:, 1], ro[:, 0]]; pl = np.linalg.lstsq(A, xo, rcond=None)[0]   # a clean outer face: the plane
    plane = lambda zy: pl[0] + pl[1] * zy[:, 1] + pl[2] * zy[:, 0]                              # of best fit to the seat
    rim = np.c_[np.minimum(xo - 0.004, plane(ro) - 0.012), ro[:, 1], ro[:, 0]]
    face = np.c_[np.minimum(plane(ri) - MOUNT_T, np.interp(np.arange(len(ri)), np.arange(len(ri)), rim[:, 0]) - 0.008), ri[:, 1], ri[:, 0]]
    m = C11.K.loft_rings([back, rim, face])
    m = trimesh.Trimesh(m.vertices, m.faces, process=False); m.merge_vertices(merge_tex=True, merge_norm=True); m.fix_normals()   # raw solid for the union
    return m, poly, back


def mirror_left(parts, R):
    mount, poly, _ = mount_left(parts, R)
    L = {k: np.array(v) * [-1, 1, 1] for k, v in C11.MIRROR.items()}
    hx0, hx1 = C11.HEAD['x']
    head = C11.K.rounded_box([hx1 - hx0, C11.HEAD['y'][1] - C11.HEAD['y'][0], C11.HEAD['z'][1] - C11.HEAD['z'][0]], 0.03,
                             [-(hx0 + hx1) / 2, sum(C11.HEAD['y']) / 2, sum(C11.HEAD['z']) / 2])
    arms = []
    for yy, tgt in ((L['arm_door_upper'][1], L['head_inner_upper']), (0.915, L['head_inner_bottom'])):
        z0 = float(np.interp(yy, R[:, 1], R[:, 2])) + 0.045                   # on the mount, behind the pillar
        x0 = -(C11.x_side(min(yy, C11.BELT_Y)) + 0.010)                         # starts inside the mount (its face is 24 mm out)
        a = np.array([x0, yy, z0]); b = tgt - [0.02, 0, 0]               # into the head by 20 mm
        arms.append(trimesh.creation.cylinder(radius=ARM_R, segment=[a, b], sections=32))
    body = C11.K.union([mount, head] + arms)
    body = C11.K.finish(body.vertices, body.faces)
    glass = C11.K.rounded_box([hx1 - hx0 - 0.03, C11.HEAD['y'][1] - C11.HEAD['y'][0] - 0.03, 0.004], 0.0019,
                              [-(hx0 + hx1) / 2, sum(C11.HEAD['y']) / 2, C11.HEAD['z'][1] + 0.0005])
    lens = C11.K.rounded_box([0.045, 0.012, 0.004], 0.0019, [-(hx1 - 0.03), C11.HEAD['y'][0] + 0.07, C11.HEAD['z'][0] - 0.0005])
    return body, C11.K.finish(glass.vertices, glass.faces), C11.K.finish(lens.vertices, lens.faces), float(poly.area)


def set_part(parts, name, m, material=None, src='curve'):
    material = material if material is not None else parts[name].mesh.visual.material
    C11.add(parts, name, m, material, src=src)


def main(src, dst, rep):
    parts, scene = geom.load(src)
    log = {}
    f, n0 = C11.ws_surface()
    _, E, R = C11.pillar_left(f, n0)

    # 4. hood first (the lamp seam line is the new hood's underside)
    if os.environ.get('C12_NO_HOOD') is None:
        import f350_c12_hood as H
        log['hood'] = H.rebuild(parts, log)

    # 1. headlamps: left lamp parts and the body flap pressed under the seam; right lamp = left mirrored
    log['lamp'] = {}
    fits = {}
    for s_, sd in ((-1, 'L'), (1, 'R')):
        fits[sd], res = fender_fit(parts[f'fender_top_{sd}_0'].welded, s_); log['lamp'][f'fender_fit_{sd}_max_residual_mm'] = round(1000 * res, 1)
    panels_L = [parts['hood_0'].welded, parts['fender_top_L_0'].welded]
    for n in [n for n in parts if n.startswith(LAMP_PARTS) and ('_L_' in n or n.endswith('_L'))]:
        m, k = press_under(parts[n].mesh, panels_L, -1, log['lamp'], n, fit=fits['L'])
        if k: parts[n].set_mesh(m)
    for s_, sd in ((-1, 'L'), (1, 'R')):           # the body's fender edge: flush with the fender line (no gap), not above it
        pan = [parts['hood_0'].welded, parts[f'fender_top_{sd}_0'].welded]
        m, k = press_under(parts['body_3cd43a'].mesh, pan, s_, log['lamp'], f'body_3cd43a ({sd} fender edge over the lamp)', gap=0.0, fit=fits[sd])
        if k: parts['body_3cd43a'].set_mesh(m)
    for n in [n for n in parts if n.startswith(LAMP_PARTS) and ('_R_' in n or n.endswith('_R'))]: del parts[n]
    for n in [n for n in parts if n.startswith(LAMP_PARTS) and ('_L_' in n or n.endswith('_L'))]:
        nr = n.replace('_L_', '_R_') if '_L_' in n else n[:-2] + '_R'
        mm = parts[n].mesh; mr = trimesh.Trimesh(np.asarray(mm.vertices) * [-1, 1, 1], np.asarray(mm.faces)[:, ::-1], process=False)
        mr.visual = trimesh.visual.TextureVisuals(material=mm.visual.material); mr.metadata['source'] = mm.metadata.get('source', 'hand')
        parts[nr] = geom.Part(nr, mr)
    # the right fender side may still poke above its own seam after mirroring the lamp: pressed above already

    # 2. A-pillar molding in the glass-to-pillar gap, left built, right mirrored
    mo = molding_left(f, n0)
    rubber = parts['windshield_seal_cowl'].mesh.visual.material
    set_part(parts, 'pillar_molding_L', mo, rubber); set_part(parts, 'pillar_molding_R', C11.K.mirror_x(mo), rubber)
    log['pillar_molding'] = dict(faces=int(len(mo.faces)), width_mm=round(1000 * (C11.GAP - 0.0004), 1), depth_mm=8.0)

    # 3. door skin patch, then mirrors: triangular sail mount + arms + head, one piece; the flat sail plate it replaces is removed
    sk = door_skin_patch_left(); paint = parts['body_3cd43a'].mesh.visual.material
    set_part(parts, 'door_skin_patch_L', sk, paint); set_part(parts, 'door_skin_patch_R', C11.K.mirror_x(sk), paint)
    body, glass, lens, area = mirror_left(parts, R)
    mats = {k: parts[k].mesh.visual.material for k in ('mirror_L', 'mirror_L_glass', 'mirror_L_lens')}
    for sd, fn in (('L', lambda x: x), ('R', C11.K.mirror_x)):
        set_part(parts, f'mirror_{sd}', fn(body), mats['mirror_L']); set_part(parts, f'mirror_{sd}_glass', fn(glass), mats['mirror_L_glass'])
        set_part(parts, f'mirror_{sd}_lens', fn(lens), mats['mirror_L_lens'])
        del parts[f'door_sail_{sd}']
    log['mirror'] = dict(mount_area_cm2=round(area * 1e4, 1), housing_faces=int(len(body.faces)),
                         pieces=int(len(trimesh.Trimesh(body.vertices, body.faces).split(only_watertight=False))))

    geom.save(parts, scene, dst)
    srcs = {n: p.mesh.metadata.get('source', 'hand') for n, p in parts.items()}
    json.dump(dict(base=src, log=log, sources=srcs), open(rep, 'w'), indent=1, default=float)
    print(json.dumps(log, default=float)[:3000])


if __name__ == '__main__':
    main(*sys.argv[1:4])
