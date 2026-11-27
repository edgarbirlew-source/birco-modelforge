# v14 procedural parts laid on the finished body: wing, mirrors, wipers, louvre slats, door handles (Blender frame: +Y nose)
import json as _json
from mathutils.bvhtree import BVHTree
from mfgeom import rbox, loft
BV = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons])
def b(g): return np.array([g[0], -g[2], g[1]])                     # glTF -> Blender
def drop(x, y, z0=2.0):
    h = BV.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))
    return (np.array(h[0][:]), np.array(h[1][:])) if h[0] else (None, None)
from mathutils import Vector
mt_carbon = mk('trim_carbon_black', (0.03, 0.03, 0.035), 0.3, 0.32, coat=0.6)
mt_mirror = mk('mirror_glass', (0.6, 0.65, 0.7), 1.0, 0.03)
mt_wiper = mk('trim_wiper_black', (0.02, 0.02, 0.022), 0.1, 0.6)
mt_paint = M[0]
PARTS = _json.load(open(os.path.join(HERE, 'parts.json')))
ptri = 0
def add_(name, VF, mat):
    global ptri
    if name.split('_')[0] in ('wing', 'diffuser', 'splitter'):          # closed solids: make faces point outward
        V_ = np.asarray(VF[0], float); T3 = np.array([(f[0], f[k], f[k + 1]) for f in VF[1] for k in range(1, len(f) - 1)])
        vol = np.einsum('ij,ij->i', V_[T3[:, 0]], np.cross(V_[T3[:, 1]], V_[T3[:, 2]])).sum() / 6
        if vol < 0: VF = (V_, [tuple(f[::-1]) for f in VF[1]])
    mesh_obj(name, VF, mat, root); ptri += len(VF[1])
# ---- wing (measured off the original): main plane, tall end plates and two plate stands (glTF z,y profiles)
def prism(x, th, prof):
    pr = np.array(prof, float); n = len(pr); V_ = []
    for xx in (x - th / 2, x + th / 2):
        for zg, yg in pr: V_.append((xx, -zg, yg))
    F_ = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n; F_ += [(i, j, n + j), (i, n + j, n + i)]
    T_ = []
    for f in F_:
        if len(f) > 3: T_ += [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)]
        else: T_.append(f)
    return np.array(V_), T_
# v15 wing, measured off the original in sections: curved main plane (high in the middle, lower and shorter at the tips),
# endplates and stands traced from the original's side silhouettes (glTF z, y)
def wsec(s):
    s2 = s * s; LEz, LEy = 1.80 + 0.025 * s, 1.188 - 0.045 * s2; TEz, TEy = 2.255 - 0.135 * s2, 1.238 - 0.045 * s2; D = 0.068 - 0.023 * s2
    u = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 22))); cz = LEz + u * (TEz - LEz); cy = LEy + u * (TEy - LEy)
    up = cy + 0.006 * np.sin(np.pi * u) + 0.009 * (1 - u) ** 8; lo = cy - D * (u ** 0.5 * (1 - u) / 0.385) - 0.003 * (1 - u) ** 8
    return np.r_[cz, cz[-2:0:-1]], np.r_[up, lo[-2:0:-1]]
rings = []
for xx in np.linspace(-0.915, 0.915, 31):
    zz, yy = wsec(abs(xx) / 0.915); rings.append(np.c_[np.full(len(zz), xx), -zz, yy])
add_('wing_main', loft(rings, True, True), mt_carbon)
EP = [(1.85, 1.029), (1.928, 1.029), (2.106, 1.045), (2.15, 1.055), (2.166, 1.063), (2.191, 1.158), (2.201, 1.216), (2.199, 1.238), (2.182, 1.251),
      (2.138, 1.251), (2.108, 1.243), (1.822, 1.215), (1.798, 1.207), (1.78, 1.195), (1.769, 1.178), (1.775, 1.14), (1.797, 1.08), (1.813, 1.054)]
ST = [(1.815, 0.85), (2.005, 0.85), (2.081, 1.024), (2.09, 1.033), (2.184, 1.049), (2.205, 1.062), (2.219, 1.096), (2.25, 1.214), (2.238, 1.232), (2.17, 1.226), (1.95, 1.16), (1.885, 1.0)]
for s_ in (-1, 1):
    add_('wing_endplate_' + ('r' if s_ > 0 else 'l'), prism(s_ * 0.915, 0.02, EP[::-1]), mt_carbon)
    add_('wing_stand_' + ('r' if s_ > 0 else 'l'), prism(s_ * 0.48, 0.024, ST[::-1]), mt_carbon)
# ---- mirrors: stalk and housing in body colour, glass on the back (size and place from the original mirrors)
for k_ in ('mirror_l', 'mirror_r'):
    bb = PARTS[k_]; s_ = 1 if k_.endswith('r') else -1
    mn, mx = b(bb['min']), b(bb['max']); c = 0.5 * (mn + mx); sz = np.abs(mx - mn)
    hc_ = np.array([c[0] + s_ * (sz[0] * 0.14), c[1] - sz[1] * 0.05 - 0.035, c[2] + 0.01])
    add_('mirror_housing_' + k_[-1], rbox(tuple(hc_), (sz[0] * 0.70, sz[1] * 0.92, sz[2] * 0.80), 0.20, 10), mt_paint)
    add_('mirror_glass_' + k_[-1], rbox((hc_[0], hc_[1] - sz[1] * 0.40, hc_[2]), (sz[0] * 0.50, 0.006, sz[2] * 0.52), 0.002), mt_mirror)
    root_pt = np.array([s_ * 0.90, c[1] + 0.02, c[2] - 0.05])
    h = BV.ray_cast(Vector(tuple(root_pt + [s_ * 0.3, 0, 0])), Vector((-s_, 0, 0)))
    if h[0]: root_pt = np.array(h[0][:]) - [s_ * 0.01, 0, 0]
    add_('mirror_stalk_' + k_[-1], tube(np.array([root_pt, 0.5 * (root_pt + hc_) + [0, 0, 0.02], hc_ - [s_ * 0.05, 0, 0]]), 0.016, 8), mt_paint)
# ---- wipers: two blades lying on the black cowl strip at the windshield base
for px, L_, a_ in ((-0.30, 0.62, 6), (0.22, 0.52, 4)):
    pts = []
    for t_ in np.linspace(0, 1, 14):
        x_ = px + t_ * L_ * math.cos(math.radians(a_)); y_ = 1.15 + t_ * L_ * math.sin(math.radians(a_)) * 0.3
        p_, n_ = drop(x_, y_)
        if p_ is not None: pts.append(p_ + n_ * 0.012)
    if len(pts) > 3: add_('wiper_' + ('l' if px < 0 else 'r'), tube(np.array(pts), 0.0075, 6), mt_wiper)
# ---- louvre slats over the black vent panels (hood vents, engine cover, rear deck)
VJ = [v_ for v_ in _json.load(open(os.path.join(HERE, 'vents_top.json'))) if v_['area'] > 0.03 and not (abs(v_['x']) < 0.05 and v_['z'] < 0)]
for vi, v_ in enumerate(VJ):
    (cx, cz), ax_, ha, hb = v_['rect']; ax_ = np.array(ax_); ay_ = np.array([-ax_[1], ax_[0]])
    for sgn in ((1, -1) if v_['x'] > 0.05 else (1,)):
        n_sl = max(3, int(2 * ha / 0.06))
        for u in np.linspace(-0.85 * ha + 0.03, 0.85 * ha - 0.03, n_sl):
            pts = []
            for w in np.linspace(-0.8 * hb + 0.018, 0.8 * hb - 0.018, max(3, int(1.6 * hb / 0.03))):
                q2 = np.array([cx, cz]) + u * ax_ + w * ay_
                if sdpoly(q2[None, :], np.array(v_['poly']))[0] < 0.02:              # v15: slats stay inside the vent opening
                    if len(pts) >= 3: break
                    pts = []; continue
                p_, n_ = drop(q2[0] * sgn, -q2[1])
                if p_ is not None and pts and abs(p_[2] - pts[-1][2]) > 0.02: break     # hit a different surface: stop the slat
                if p_ is None:
                    if len(pts) >= 3: break
                    pts = []; continue
                if pts and np.linalg.norm(np.array(p_[:2]) - np.array(pts[-1][:2])) > 0.05: break   # v15: no slat bridges a gap
                pts.append(p_ + n_ * 0.007)
            if len(pts) >= 3: add_('louvre_%d_%d_%d' % (vi, sgn, int(u * 1000)), tube(np.array(pts), 0.0065, 4), mt_carbon)
# ---- v15 vent beads: one clean moulding drawn round each vent opening (follows the drawn outline, not the scan)
mt_vb = mk('trim_vent_bead', (0.03, 0.03, 0.034), 0.2, 0.35)
for vi, v_ in enumerate(VJ):
    if v_['z'] > 0: continue                                                   # beads on the hood vents only
    pl = np.array(v_['poly']); pl = np.vstack([pl, pl[:1]]); sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pl, axis=0), axis=1))]
    ss = np.linspace(0, sl[-1], max(24, int(sl[-1] / 0.012)))
    q2s = np.c_[np.interp(ss, sl, pl[:, 0]), np.interp(ss, sl, pl[:, 1])]
    for sgn in ((1, -1) if v_['x'] > 0.05 else (1,)):
        pts = []
        for q2 in q2s:
            p_, n_ = drop(q2[0] * sgn, -q2[1])
            if p_ is not None: pts.append(p_ + n_ * 0.003)
        if len(pts) > 8:
            P_ = np.array(pts)
            for _ in range(3): P_[1:-1] = 0.5 * P_[1:-1] + 0.25 * (P_[:-2] + P_[2:])
            add_('vent_bead_%d_%d' % (vi, sgn), tube(P_, 0.0065, 6), mt_vb)
# ---- door handles: flush black pull near the rear top of each door
for s_ in (-1, 1):
    h = BV.ray_cast(Vector((s_ * 1.4, -0.10, 0.80)), Vector((-s_, 0, 0)))
    if h[0]:
        p_ = np.array(h[0][:]); add_('door_handle_' + ('r' if s_ > 0 else 'l'), rbox(tuple(p_ + [s_ * 0.004, 0, 0]), (0.014, 0.15, 0.026), 0.006), mt_wiper)
# ---- v15 splitter: thin carbon lip whose front edge is the original's splitter outline (it sat 1-5 cm ahead of v14's nose)
_sp = _json.load(open(os.path.join(HERE, 'splitter.json'))); sx = np.array(_sp['x']); sz_ = np.array(_sp['z'])
sz_[:3] = -2.300; keep_ = sx <= 0.99; sx, sz_ = sx[keep_], sz_[keep_]
front_ = [(-x, z) for x, z in zip(sx[::-1], sz_[::-1])] + [(x, z) for x, z in zip(sx[1:], sz_[1:])]
poly_ = np.array(front_ + [(0.99, -1.86), (-0.99, -1.86)])
Vs_, Fs_ = [], []; n_ = len(poly_)
for yy in (0.114, 0.134):
    for x, z in poly_: Vs_.append((x, -z, yy))
c0 = len(Vs_); Vs_.append((0, 2.05, 0.114)); c1 = len(Vs_); Vs_.append((0, 2.05, 0.134))
for i in range(n_):
    j = (i + 1) % n_; Fs_ += [(c0, j, i), (c1, n_ + i, n_ + j), (i, j, n_ + j), (i, n_ + j, n_ + i)]
add_('splitter', (np.array(Vs_), Fs_), mt_carbon)
# ---- v15 headlamp light strips (DRL) along the traced lamp, laid into the recessed housing
mt_drl = mk('light_head_drl', (0.95, 0.97, 1.0), 0.0, 0.1, emit=(1.0, 1.0, 1.0), es=4.0)
for sgn in (1, -1):
    S_ = np.array([sgn, 1, 1]); muS, uuS, vvS, nnS = mu * S_, uu * S_, vv * S_, nn * S_
    t_ = np.linspace(0, 1, 40); seg_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(DRL_UV, axis=0), axis=1))]; seg_ /= seg_[-1]
    t_ = np.linspace(0.02, 0.70, 32); uvp = np.c_[np.interp(t_, seg_, DRL_UV[:, 0]), np.interp(t_, seg_, DRL_UV[:, 1])]
    pts = []
    for u_, v_ in uvp:
        g_ = muS + u_ * uuS + v_ * vvS; o_ = b(g_ - nnS * 0.15); d_ = b(nnS)
        h = BV.ray_cast(Vector(tuple(o_)), Vector(tuple(d_)), 0.4)
        if h[0]: pts.append(np.array(h[0][:]) + np.array(h[1][:]) * 0.004)
    if len(pts) > 5: add_('headlamp_drl_' + ('r' if sgn > 0 else 'l'), tube(np.array(pts), 0.0065, 8), mt_drl)
# ---- v15 exhaust tips: round dark-chrome pipes with black insides where the original's pipes are
mt_pipe = mk('trim_exhaust_chrome', (0.30, 0.30, 0.32), 1.0, 0.25); mt_pin = mk('trim_exhaust_inner', (0.01, 0.01, 0.01), 0.0, 0.9)
for sgn in (1, -1):
    x_, y_ = sgn * 0.42, 0.535
    zs_ = []
    for a_ in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        h = BV.ray_cast(Vector((x_ + 0.085 * math.cos(a_), -3.0, y_ + 0.085 * math.sin(a_))), Vector((0, 1, 0)), 2.0)
        if h[0]: zs_.append(-h[0][1])
    zr = (max(zs_) if zs_ else 2.25) + 0.004                       # surround plate sits on the outermost body point round the pipe
    Vs2, Fs2 = lathe([(0.0, -(zr - 0.012)), (0.088, -(zr - 0.012)), (0.092, -(zr - 0.006)), (0.088, -zr), (0.0, -zr)], 32, 'y')
    add_('exhaust_surround_' + ('r' if sgn > 0 else 'l'), (xf(Vs2, None, (x_, 0, y_)), Fs2), mt_carbon)
    prof = [(0.044, -(zr - 0.04)), (0.050, -(zr - 0.04)), (0.056, -(zr + 0.010)), (0.056, -(zr + 0.034)), (0.050, -(zr + 0.040)), (0.045, -(zr + 0.034)), (0.044, -(zr - 0.03))]
    Vp, Fp = lathe(prof, 32, 'y'); add_('exhaust_' + ('r' if sgn > 0 else 'l'), (xf(Vp, None, (x_, 0, y_)), Fp), mt_pipe)
    Vd, Fd = lathe([(0.0, -(zr - 0.0)), (0.044, -(zr - 0.0)), (0.044, -(zr - 0.005)), (0.0, -(zr - 0.005))], 24, 'y')
    add_('exhaust_inner_' + ('r' if sgn > 0 else 'l'), (xf(Vd, None, (x_, 0, y_)), Fd), mt_pin)
# ---- v15 diffuser fins: thin vertical strakes at the original's fin positions
for xf_ in (-0.56, -0.28, 0.28, 0.56):
    add_('diffuser_fin_%d' % int(xf_ * 100), prism(xf_, 0.012, [(1.98, 0.16), (2.18, 0.17), (2.255, 0.40), (2.12, 0.40)][::-1]), mt_carbon)
# ---- v15 wheel-arch lips: one clean black moulding round each arch edge (hides the scan's ragged arch edge)
mt_lip = mk('trim_arch_black', (0.025, 0.025, 0.028), 0.1, 0.45)
for (yc, zc, ra) in ((1.269, 0.395, 0.435), (-1.437, 0.39, 0.445)):
    for sgn in (1, -1):
        pts = []
        for th in np.radians(np.linspace(-12, 192, 70)):
            yy, zz = yc + math.cos(th) * (ra + 0.008), zc + math.sin(th) * (ra + 0.008)
            if zz < 0.17: continue
            xs_ = []
            for dr in (0.014, 0.03):
                h = BV.ray_cast(Vector((sgn * 1.4, yc + math.cos(th) * (ra + dr), zc + math.sin(th) * (ra + dr))), Vector((-sgn, 0, 0)), 0.8)
                if h[0]: xs_.append(abs(h[0][0]))
            if xs_: pts.append((sgn * (max(xs_) - 0.004), yy, zz))
        if len(pts) > 10:
            P_ = np.array(pts); P_[:, 0] = np.convolve(np.r_[P_[:2, 0], P_[:, 0], P_[-2:, 0]], np.ones(5) / 5, 'valid')
            add_('arch_lip_%s_%s' % ('f' if yc > 0 else 'r', 'r' if sgn > 0 else 'l'), tube(P_, 0.013, 6), mt_lip)
print('parts tris', ptri)
