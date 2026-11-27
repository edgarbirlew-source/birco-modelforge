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
    global ptri; mesh_obj(name, VF, mat, root); ptri += len(VF[1])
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
ch = 0.37; LE = (1.855, 1.112); ang = math.atan2(0.100, ch)
def airfoil(n=28):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); xc = 0.5 * (1 - np.cos(t)); th = 0.11 * xc ** 0.5 * (1 - xc) ** 0.9
    return np.c_[xc, np.where(t < np.pi, th, -th * 0.30)]
af = airfoil(); ca, sa = math.cos(ang), math.sin(ang)
zz = LE[0] + ch * (af[:, 0] * ca - af[:, 1] * sa); yy = LE[1] + ch * (af[:, 0] * sa + af[:, 1] * ca)
rings = [np.c_[np.full(len(af), xx), -zz, yy] for xx in np.linspace(-0.915, 0.915, 3)]
add_('wing_main', loft(rings, True, True), mt_carbon)
for s_ in (-1, 1):
    add_('wing_endplate_' + ('r' if s_ > 0 else 'l'), prism(s_ * 0.922, 0.014, [(1.80, 1.04), (2.205, 1.075), (2.215, 1.250), (1.855, 1.215)]), mt_carbon)
    add_('wing_stand_' + ('r' if s_ > 0 else 'l'), prism(s_ * 0.47, 0.018, [(1.86, 0.90), (2.06, 0.90), (2.19, 1.15), (1.97, 1.13)]), mt_carbon)
# ---- mirrors: stalk and housing in body colour, glass on the back (size and place from the original mirrors)
for k_ in ('mirror_l', 'mirror_r'):
    bb = PARTS[k_]; s_ = 1 if k_.endswith('r') else -1
    mn, mx = b(bb['min']), b(bb['max']); c = 0.5 * (mn + mx); sz = np.abs(mx - mn)
    hc_ = np.array([c[0] + s_ * (sz[0] * 0.14 + 0.025), c[1] - sz[1] * 0.05 - 0.035, c[2] + 0.01])
    add_('mirror_housing_' + k_[-1], rbox(tuple(hc_), (sz[0] * 0.70, sz[1] * 0.92, sz[2] * 0.80), 0.20, 10), mt_paint)
    add_('mirror_glass_' + k_[-1], rbox((hc_[0], hc_[1] - sz[1] * 0.38, hc_[2]), (sz[0] * 0.62, 0.006, sz[2] * 0.62), 0.002), mt_mirror)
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
                p_, n_ = drop(q2[0] * sgn, -q2[1])
                if p_ is not None: pts.append(p_ + n_ * 0.007)
            if len(pts) >= 3: add_('louvre_%d_%d_%d' % (vi, sgn, int(u * 1000)), tube(np.array(pts), 0.0065, 4), mt_carbon)
# ---- door handles: flush black pull near the rear top of each door
for s_ in (-1, 1):
    h = BV.ray_cast(Vector((s_ * 1.4, -0.10, 0.80)), Vector((-s_, 0, 0)))
    if h[0]:
        p_ = np.array(h[0][:]); add_('door_handle_' + ('r' if s_ > 0 else 'l'), rbox(tuple(p_ + [s_ * 0.004, 0, 0]), (0.014, 0.15, 0.026), 0.006), mt_wiper)
print('parts tris', ptri)
