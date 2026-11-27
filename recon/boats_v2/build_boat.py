# ModelForge boats v2 (2026-11-27): finish + detail pass on the CCC boat builder (car-game assets/vehicles/boats/param/build_boat.py).
# Edgar 2026-11-27: "boats are pretty decent but might need one dress over on the finishes and a little extra detail".
# Same blueprints, sizes, colours and layout as v1; changes: finer hull (no facets), clear-coated paint, see-through glass, nav lamps
# with housing + reflector + lens, rounded cushions and outboard cowls, and per-boat hardware (see the KIT_V2 functions at the end).
import bpy, bmesh, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
BP = json.load(open(sys.argv[-2])); OUT = sys.argv[-1]
L = BP['overall']['L']; YF = L / 2; S = L / 4.5   # S scales the coupe's fixed stations to this car's length
Y = lambda yff: YF - yff                      # metres back from the front -> Blender y
bpy.ops.wm.read_factory_settings(use_empty=True); COLL = bpy.context.scene.collection
lerp = lambda a, b, t: a + (b - a) * t
def tab(name, yff, src=None):                  # piecewise-linear blueprint table, smoothed with a cubic ease between keys
    T = (src or BP['body'])[name]; xs = [p[0] for p in T]; ys = [p[1] for p in T]
    if yff <= xs[0]: return ys[0]
    if yff >= xs[-1]: return ys[-1]
    i = int(np.searchsorted(xs, yff)) - 1; t = (yff - xs[i]) / (xs[i + 1] - xs[i])
    # Catmull-Rom through the keys: curvature instead of the creases a straight interpolation leaves
    p0 = ys[max(i - 1, 0)]; p1, p2 = ys[i], ys[i + 1]; p3 = ys[min(i + 2, len(ys) - 1)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
smooth = lambda t: (lambda u: u * u * (3 - 2 * u))(min(max(t, 0.0), 1.0))

# ---------------- materials ----------------
MATS = {}
def mat(name, rgb, metal, rough, emit=None, coat=0.0, alpha=1.0, estr=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03   # exports KHR_materials_clearcoat
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    MATS[name] = m; return m
PARTS = {}
def new_obj(name, bm, mats, origin=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); COLL.objects.link(o)
    if origin is not None: me.transform(Matrix.Translation(-Vector(origin))); o.location = origin
    PARTS[name] = o; return o
def apply_mod(o, m):
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)
def finish(o, bevel=0.0, segs=2, angle=30, sharp=40):
    bpy.context.view_layer.objects.active = o
    if bevel > 0:
        m = o.modifiers.new('bv', 'BEVEL'); m.width = bevel; m.segments = segs; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle); apply_mod(o, m)
    for p in o.data.polygons: p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(sharp)); o['sharp_deg'] = sharp; return o
def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']: v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = mi
def add_cyl(bm, p0, p1, r, seg=16, mi=0, cap=True, r1=None):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized(); a = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    u = d.cross(a).normalized(); w = d.cross(u); r1 = r if r1 is None else r1
    A = [bm.verts.new(p0 + r * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * w)) for k in range(seg)]
    B = [bm.verts.new(p1 + r1 * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * w)) for k in range(seg)]
    for k in range(seg): f = bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k])); f.material_index = mi
    if cap: bm.faces.new(A[::-1]).material_index = mi; bm.faces.new(B).material_index = mi
def add_tube(bm, path, r, seg=10, mi=0):
    path = [Vector(p) for p in path]; rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(a).normalized(); w = t.cross(u)
        rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * w)) for k in range(seg)])
    for i in range(len(rings) - 1):
        for k in range(seg): bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k])).material_index = mi
    bm.faces.new(rings[0][::-1]).material_index = mi; bm.faces.new(rings[-1]).material_index = mi

# ---------------- surface tools: everything else sits ON the body ----------------
SURF = {}
def bvh():
    if 'b' not in SURF:
        o = PARTS['body']; me = o.data; SURF['b'] = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    return SURF['b']
def hit(origin, d):
    loc, nrm, _, _ = bvh().ray_cast(Vector(origin), Vector(d).normalized(), 10)
    if loc is None: return None, None
    if nrm.dot(Vector(d)) > 0: nrm = -nrm
    return loc, nrm
def proj(mode, a, b, sg=1):
    """point on the body: side (a=yff, b=z), top (a=x, b=yff), front/rear (a=x, b=z)"""
    if mode == 'side': return hit((sg * 3, Y(a), b), (-sg, 0, 0))
    if mode == 'top': return hit((a, Y(b), 3), (0, 0, -1))
    if mode == 'front': return hit((a, YF + 2, b + 1.1), (0, -1, -0.55))
    if mode == 'rear': return hit((a, -YF - 2, b), (0, 1, 0))
def patch(bm, mode, corners, nu, nv, off, mi=0, sg=1, grow=0.0):
    """curved panel conforming to the body: bilinear grid over 4 corners (in proj coords), lifted 'off' along the surface normal"""
    c = [Vector(p) for p in corners]
    if grow:
        ctr = sum(c, Vector((0, 0))) / 4; c = [ctr + (p - ctr) * (1 + grow / max((p - ctr).length, 1e-6)) for p in c]
    G = []
    for i in range(nv + 1):
        row = []; v = i / nv
        for j in range(nu + 1):
            u = j / nu; p = (c[0] * (1 - u) + c[1] * u) * (1 - v) + (c[3] * (1 - u) + c[2] * u) * v
            loc, nrm = proj(mode, p.x, p.y, sg)
            row.append(bm.verts.new(loc + nrm * off) if loc is not None else None)
        G.append(row)
    flip = None
    for i in range(nv):
        for j in range(nu):
            q = (G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j])
            if None in q: continue
            f = bm.faces.new(q); f.material_index = mi; f.normal_update()
            if flip is None:
                loc, nrm = proj(mode, *(sum((c[k] for k in range(4)), Vector((0, 0))) / 4), sg); flip = nrm is not None and f.normal.dot(nrm) < 0
            if flip: f.normal_flip()
    return G
def ribbon(bm, mode, pts, w, off, mi=0, sg=1, across=(0, 1)):
    """thin raised strip through pts (proj coords), width w measured along 'across' (a 2D direction in proj coords)"""
    a = Vector(across).normalized() * (w / 2); rows = []
    for p in pts:
        p = Vector(p); rows.append([proj(mode, *(p - a), sg), proj(mode, *(p + a), sg)])
    vs = [[bm.verts.new(l + n * off) for l, n in r] for r in rows if all(l is not None for l, n in r)]
    for i in range(len(vs) - 1):
        f = bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1])); f.material_index = mi; f.normal_update()
        _, nrm = proj(mode, *Vector(pts[i]), sg)
        if nrm is not None and f.normal.dot(nrm) < 0: f.normal_flip()


# ======================= BOAT HULL (F350 method for boats, 2026-11-12) =======================
# Hard-chined deep-V hull lofted from blueprint tables (yff = metres back from the stem):
#   keel = keel height, chine_hw / chine_z = the chine (where the V bottom meets the topsides, with a flat spray rail),
#   half_w / sheer_z = the sheer (gunwale), crown = deck camber. Hard creases at keel, chine and gunwale, no subdivision.
# Materials: topsides = paint_gloss (paint shop), bottom = antifoul (own material), deck = non-skid (own material).
P = BP['paint']
PAINT = mat('paint_gloss', tuple(P['rgb']), P['metallic'], min(P['roughness'], 0.35), coat=1.0)
H = BP['hull']
BOTTOM = mat('hull_antifoul', tuple(H.get('bottom_rgb', (0.35, 0.03, 0.03))), 0.0, 0.55)
DECK = mat('deck_nonskid', tuple(H.get('deck_rgb', (0.30, 0.30, 0.31))), 0.0, 0.75)
TRIM = mat('trim_black_gloss', (0.012, 0.012, 0.013), 0.3, 0.25)
SATIN = mat('trim_black_satin', (0.03, 0.03, 0.032), 0.0, 0.7)
GLASS = mat('glass_tinted', (0.05, 0.065, 0.075), 0.0, 0.03, alpha=0.38)   # v2: see-through tint (v1 was opaque black)
CHROME = mat('chrome_rail', (0.75, 0.76, 0.78), 0.7, 0.1)
STEEL = mat('gunmetal', (0.20, 0.205, 0.215), 0.7, 0.3)
VINYL = mat('vinyl_seat', tuple(BP.get('seat_rgb', (0.80, 0.79, 0.76))), 0.0, 0.5)
RUBBER = mat('rubber', (0.025, 0.025, 0.025), 0.0, 0.9)
LIVERY = mat('livery_stripe', tuple(BP.get('stripe_rgb', (0.82, 0.83, 0.84))), 0.1, 0.3)
RED = mat('lens_red', (0.85, 0.03, 0.03), 0.0, 0.05, emit=(1.0, 0.05, 0.03), alpha=0.85, estr=2.0)
GREEN = mat('lens_green', (0.02, 0.6, 0.12), 0.0, 0.05, emit=(0.05, 0.9, 0.2), alpha=0.85, estr=2.0)
CLEAR = mat('led_white', (0.95, 0.97, 1.0), 0.0, 0.2, emit=(0.9, 0.95, 1.0))
WOOD = mat('wood_prop', (0.30, 0.16, 0.06), 0.0, 0.35, coat=0.6)
ALU = mat('metal_alu_brushed', (0.62, 0.63, 0.65), 1.0, 0.32)
REFL = mat('chrome_reflector', (0.9, 0.9, 0.92), 1.0, 0.05)
GAUGE = mat('gauge_face_led', (0.02, 0.025, 0.03), 0.0, 0.2, emit=(0.25, 0.55, 0.7), estr=0.6)

LIFE = mat('life_ring_orange', (0.85, 0.22, 0.03), 0.0, 0.5)
B = BP['body']
def station(yff):
    zk, hc, zc, hs, zs, cr = tab('keel', yff), tab('chine_hw', yff), tab('chine_z', yff), tab('half_w', yff), tab('sheer_z', yff), tab('crown', yff)
    hc = max(hc, 0.012); hs = max(hs, hc + 0.02); zc = max(zc, zk + 0.01); rail = min(0.045, 0.25 * hc)
    Pp = [(0.0, zk), (0.012, zk + 0.004)]
    for t in np.linspace(0, 1, 9)[1:-1]: Pp.append((lerp(0.012, hc, t), lerp(zk, zc, t) - 0.02 * math.sin(math.pi * t) * min(1, hc)))   # slightly convex V (v2: 7 pts)
    Pp += [(hc, zc), (hc + rail, zc + 0.004), (hc + rail, zc + 0.02)]                                                       # flat spray rail at the chine
    for t in np.linspace(0.12, 0.92, 8): Pp.append((lerp(hc + rail, hs, t ** 0.8), lerp(zc + 0.02, zs - 0.03, t)))          # flared topsides (v2: 8 pts)
    Pp += [(hs, zs - 0.012), (hs - 0.012, zs), (hs - 0.04, zs + min(cr, 0.004))]                # gunwale edge
    for t in np.linspace(0, 1, 8)[1:-1]: Pp.append((lerp(hs - 0.04, 0, t), zs + cr * (1 - (1 - t) ** 2)))
    Pp.append((0.0, zs + cr)); return Pp
def hull_ring(yff, scale=1.0):
    R = station(yff); full = R + [(-x, z) for x, z in R[-2:0:-1]]
    return [(x * scale, Y(yff), z) for x, z in full]
def build_hull():
    ys = [0.0] + [L * (1 - math.cos(math.pi / 2 * t)) for t in np.linspace(0.01, 1, 110)]   # v2: 110 stations (v1 46 left facets on the bow)
    rings = [hull_ring(y) for y in ys]
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rings]; n = len(V[0])
    for i in range(len(V) - 1):
        for k in range(n): bm.faces.new((V[i][k], V[i][(k + 1) % n], V[i + 1][(k + 1) % n], V[i + 1][k]))
    bm.faces.new(V[0]); bm.faces.new(V[-1][::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0005); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = new_obj('body', bm, [PAINT, BOTTOM, DECK])
    for f in o.data.polygons:
        c = f.center; yff = YF - c.y
        if c.z < tab('chine_z', yff) + 0.012: f.material_index = 1
        elif f.normal.z > 0.5 and c.z > tab('sheer_z', yff) - 0.006 and abs(c.x) < tab('half_w', yff) - 0.03: f.material_index = 2
    finish(o, sharp=24); return o
def pod(name, secs, mats, sharp=30, nseg=12, dense=0, x0=0.0):
    """lofted superellipse pod: secs = [(yff, half_w, z0, z1, n)], for consoles, canopies, cabins, seats, cowls"""
    bm = bmesh.new(); rings = []
    if dense and len(secs) > 1:   # v2: Catmull-Rom resample of the sections so lofted pods have no lengthwise facets
        S0 = [list(s) for s in secs]; out = []
        for i in range(len(S0) - 1):
            for t in np.linspace(0, 1, dense + 1)[:-1]:
                p0, p1, p2, p3 = S0[max(i - 1, 0)], S0[i], S0[i + 1], S0[min(i + 2, len(S0) - 1)]
                out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3) if k else b + (c - b) * t
                                 for k, (a, b, c, d) in enumerate(zip(p0, p1, p2, p3))))
        out.append(tuple(S0[-1])); secs = out
    for yff, hw, z0, z1, ne in secs:
        zc, hz = (z0 + z1) / 2, (z1 - z0) / 2; r = []
        for k in range(nseg * 2):
            a = 2 * math.pi * k / (nseg * 2); ca, sa = math.cos(a), math.sin(a)
            r.append(bm.verts.new((x0 + hw * math.copysign(abs(ca) ** (2 / ne), ca), Y(yff), zc + hz * math.copysign(abs(sa) ** (2 / ne), sa))))
        rings.append(r)
    m = len(rings[0])
    for i in range(len(rings) - 1):
        for k in range(m): bm.faces.new((rings[i][k], rings[i][(k + 1) % m], rings[i + 1][(k + 1) % m], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = new_obj(name, bm, mats); finish(o, sharp=sharp); return o
def add_torus(bm, c, R, r, axis='y', seg=40, rs=8, mi=0):
    c = Vector(c); rings = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        d, ax = {'y': (Vector((math.cos(a), 0, math.sin(a))), Vector((0, 1, 0))), 'x': (Vector((0, math.cos(a), math.sin(a))), Vector((1, 0, 0))), 'z': (Vector((math.cos(a), math.sin(a), 0)), Vector((0, 0, 1)))}[axis]
        rings.append([bm.verts.new(c + d * (R + r * math.cos(2 * math.pi * j / rs)) + ax * r * math.sin(2 * math.pi * j / rs)) for j in range(rs)])
    for k in range(seg):
        A, Bn = rings[k], rings[(k + 1) % seg]
        for j in range(rs): bm.faces.new((A[j], A[(j + 1) % rs], Bn[(j + 1) % rs], Bn[j])).material_index = mi
def propeller(name, c, R, blades=3, mat_=None, hub=0.045, pitch=0.03, width=0.06):
    bm = bmesh.new(); c = Vector(c)
    add_cyl(bm, c + Vector((0, 0.03, 0)), c - Vector((0, 0.08, 0)), hub, 16, 0, r1=hub * 0.4)
    for k in range(blades):
        a = 2 * math.pi * k / blades; d = Vector((math.cos(a), 0, math.sin(a))); t = Vector((-math.sin(a), 0, math.cos(a)))
        p = [d * hub * 0.8 + t * width * 0.5 + Vector((0, pitch, 0)), d * R + t * width + Vector((0, -pitch, 0)), d * R - t * width * 0.2 + Vector((0, pitch, 0)), d * hub * 0.8 - t * width * 0.5 + Vector((0, -pitch, 0))]
        vs = [bm.verts.new(c + v) for v in p]; bm.faces.new(vs).material_index = 0
        vs2 = [bm.verts.new(v.co + Vector((0, 0.008, 0))) for v in vs[::-1]]; bm.faces.new(vs2).material_index = 0
    o = new_obj(name, bm, [mat_ or CHROME]); finish(o); return o
def bottom_hit(x, yff):
    return hit((x, Y(yff), -3), (0, 0, 1))

# ---------------- v2 shared hardware ----------------
def frame_at(mode, a, b, sg=1):
    """surface point + outward normal + (along, up) tangents for side mounting"""
    l, n = proj(mode, a, b, sg)
    if l is None: return None
    up = Vector((0, 0, 1)); al = n.cross(up); al = al.normalized() if al.length > 1e-4 else Vector((0, 1, 0)); up = al.cross(n).normalized()
    return l, n, al, up
def lamp_box(hb, rb, lb, l, n, al, up, w, h, depth, lens_mi=0):
    """housing (hb) proud of the surface by depth, a chrome reflector cup (rb) inside, and a lens (lb) set 4 mm into the housing mouth"""
    def quad(bm, c, ww, hh, mi=0):
        vs = [bm.verts.new(c + al * x + up * y) for x, y in ((-ww, -hh), (ww, -hh), (ww, hh), (-ww, hh))]
        f = bm.faces.new(vs); f.material_index = mi; f.normal_update()
        if f.normal.dot(n) < 0: f.normal_flip()
    c0 = l - n * 0.004; c1 = l + n * depth
    # housing: an open-fronted box (4 walls + back)
    P = lambda c, x, y: c + al * x + up * y
    W, Hh = w / 2 + 0.008, h / 2 + 0.008
    ring0 = [hb.verts.new(P(c0, x, y)) for x, y in ((-W, -Hh), (W, -Hh), (W, Hh), (-W, Hh))]
    ring1 = [hb.verts.new(P(c1, x, y)) for x, y in ((-W, -Hh), (W, -Hh), (W, Hh), (-W, Hh))]
    ring2 = [hb.verts.new(P(c1, x * (w / 2) / W, y * (h / 2) / Hh)) for x, y in ((-W, -Hh), (W, -Hh), (W, Hh), (-W, Hh))]
    ring3 = [hb.verts.new(P(c1 - n * depth * 0.7, x * (w / 2) / W, y * (h / 2) / Hh)) for x, y in ((-W, -Hh), (W, -Hh), (W, Hh), (-W, Hh))]
    for R0, R1 in ((ring0, ring1), (ring1, ring2), (ring2, ring3)):
        for k in range(4): hb.faces.new((R0[k], R0[(k + 1) % 4], R1[(k + 1) % 4], R1[k]))
    hb.faces.new(ring0[::-1])
    quad(rb, c1 - n * depth * 0.68, w / 2 - 0.002, h / 2 - 0.002)          # reflector back
    bulb = c1 - n * depth * 0.45
    add_cyl(rb, bulb - n * depth * 0.2, bulb + n * depth * 0.05, min(w, h) * 0.18, 8, 0)   # bulb stub
    quad(lb, c1 - n * 0.004, w / 2, h / 2, lens_mi)
def nav_lamps():
    hb, rb, lb = bmesh.new(), bmesh.new(), bmesh.new(); ny = H.get('nav_yff', 0.5); s = min(1.0, L / 5.2) ** 0.5
    for sg, mi in ((-1, 0), (1, 1)):   # port red, starboard green
        F = frame_at('side', ny + 0.08, tab('sheer_z', ny) - 0.07, sg)
        if F: lamp_box(hb, rb, lb, *F, 0.15 * s, 0.045 * s, 0.03, mi)
    bmesh.ops.recalc_face_normals(hb, faces=hb.faces[:])
    new_obj('nav_housing', hb, [TRIM]); finish(PARTS['nav_housing'], sharp=50)
    new_obj('nav_reflector', rb, [REFL]); finish(PARTS['nav_reflector'])
    new_obj('nav_lights', lb, [RED, GREEN]); finish(PARTS['nav_lights'])
def stern_light(x, yff, h, r=0.016):
    """all-round white anchor light on a pole: chrome pole, base, white lens cup"""
    l, _ = proj('top', x, yff)
    if l is None: return
    bm = bmesh.new(); add_cyl(bm, l - Vector((0, 0, 0.01)), l + Vector((0, 0, 0.02)), r * 2.4, 12, 0); add_cyl(bm, l, l + Vector((0, 0, h)), r, 10, 0)
    o = new_obj('stern_light_pole', bm, [CHROME]); finish(o)
    bm = bmesh.new(); t = l + Vector((0, 0, h)); add_cyl(bm, t, t + Vector((0, 0, 0.05)), r * 1.8, 12, 0); add_cyl(bm, t + Vector((0, 0, 0.05)), t + Vector((0, 0, 0.06)), r * 2.0, 12, 1)
    o = new_obj('lamp_stern', bm, [CLEAR, CHROME]); finish(o)
def bow_eye():
    l, n = hit((0, YF + 2, tab('keel', 0.35) + 0.12), (0, -1, 0))
    if l is None: return
    bm = bmesh.new(); add_torus(bm, l + n * 0.03, 0.035, 0.009, 'x', 16, 6, 0); add_cyl(bm, l - n * 0.005, l + n * 0.02, 0.025, 10, 0)
    o = new_obj('bow_eye', bm, [CHROME]); finish(o)
def trim_tabs(xs, w=0.28):
    """hydraulic trim tabs at the transom bottom with their rams"""
    bm = bmesh.new(); yt = Y(L)
    for x in xs:
        l, _ = bottom_hit(x, L - 0.02)
        if l is None: continue
        z = l.z + 0.01; add_box(bm, x - w / 2, x + w / 2, yt - 0.22, yt + 0.002, z - 0.012, z, 0)
        add_cyl(bm, (x, yt - 0.01, z + 0.14), (x, yt - 0.12, z), 0.018, 8, 1)
        add_box(bm, x - 0.03, x + 0.03, yt - 0.03, yt + 0.002, z + 0.11, z + 0.18, 1)
    o = new_obj('trim_tabs', bm, [ALU, TRIM]); finish(o, bevel=0.004, segs=1)
def grab_rail(name, a, b, h=0.08, r=0.012, mat_=None):
    """small stainless grab handle between two deck points (x, yff)"""
    la, _ = proj('top', *a); lb_, _ = proj('top', *b)
    if la is None or lb_ is None: return
    bm = bmesh.new(); up = Vector((0, 0, h)); d = (lb_ - la)
    add_tube(bm, [la - Vector((0, 0, 0.01)), la + up * 0.8, la + up + d * 0.15, lb_ + up - d * 0.15, lb_ + up * 0.8, lb_ - Vector((0, 0, 0.01))], r, 8, 0)
    o = new_obj(name, bm, [mat_ or CHROME]); finish(o)
def build_common():
    """details every boat gets: boot stripe, spray strakes, rub rail, nav lights, transom plate (bumper_R), stem plate (bumper_F)"""
    bm = bmesh.new()   # boot stripe just above the chine
    for sg in (1, -1):
        ribbon(bm, 'side', [(y, tab('chine_z', y) + H.get('boot_dz', 0.07)) for y in np.linspace(H.get('boot_from', 0.6), L - 0.03, 140)], H.get('boot_w', 0.045), 0.004, 0, sg, across=(0, 1))
    o = new_obj('livery', bm, [LIVERY]); finish(o)
    bm = bmesh.new()   # rub rail along the gunwale
    for sg in (1, -1):
        ribbon(bm, 'side', [(y, tab('sheer_z', y) - 0.03) for y in np.linspace(0.06, L - 0.02, 140)], 0.04, 0.014, 0, sg, across=(0, 1))
    o = new_obj('rub_rail', bm, [TRIM]); finish(o)
    bm = bmesh.new()   # two spray strakes each side on the V bottom
    for sg in (1, -1):
        for f in (0.38, 0.68):
            pts = []
            for y in np.linspace(0.35 * L * 0.5, L - 0.05, 30):
                l, nrm = bottom_hit(sg * f * tab('chine_hw', y), y)
                if l is not None: pts.append((l, nrm))
            for i in range(len(pts) - 1):
                (a, na), (b, nb) = pts[i], pts[i + 1]; s = Vector((sg * 0.02, 0, 0))
                vs = [bm.verts.new(a - s), bm.verts.new(b - s), bm.verts.new(b + s - na * 0.02), bm.verts.new(a + s - na * 0.02)]
                bm.faces.new(vs).material_index = 0
    o = new_obj('strakes', bm, [BOTTOM]); finish(o)
    nav_lamps()   # v2: real lamps (housing, chrome reflector, lens) instead of flat painted patches
    bm = bmesh.new()   # stainless stem plate on the bow
    l0, n0 = hit((0, YF + 2, tab('sheer_z', 0.02) - 0.02), (0, -1, 0)); l1, n1 = hit((0, YF + 2, tab('keel', 0.25) + 0.08), (0, -1, 0.0))
    if l0 is not None and l1 is not None:
        add_tube(bm, [l0 + n0 * 0.005, (l0 + l1) / 2 + (n0 + n1).normalized() * 0.012, l1 + n1 * 0.005], 0.018, 8, 0)
    o = new_obj('bumper_F', bm, [CHROME]); finish(o)
    bm = bmesh.new(); zt = tab('sheer_z', L); hw = tab('half_w', L)   # transom trim + swim-step plate
    add_box(bm, -hw * 0.9, hw * 0.9, Y(L) - 0.012, Y(L) + 0.004, zt - 0.05, zt - 0.02, 0)
    o = new_obj('bumper_R', bm, [TRIM]); finish(o)
def cleats(points):
    bm = bmesh.new()
    for x, yff in points:
        l, nrm = proj('top', x, yff)
        if l is None: continue
        add_box(bm, x - 0.012, x + 0.012, l.y - 0.02, l.y + 0.02, l.z - 0.01, l.z + 0.03, 0); add_box(bm, x - 0.014, x + 0.014, l.y - 0.075, l.y + 0.075, l.z + 0.03, l.z + 0.045, 0)
    o = new_obj('cleats', bm, [CHROME]); finish(o)
def rail(name, pts_xyff_h, r=0.016):
    """bow rail: list of (x, yff, height above deck); stanchions at every point"""
    bm = bmesh.new(); top = []
    for x, yff, h in pts_xyff_h:
        l, nrm = proj('top', x, yff)
        if l is None: continue
        t = l + Vector((0, 0, h)); top.append(t); add_tube(bm, [l - Vector((0, 0, 0.01)), t], r * 0.8, 8, 0)
    if len(top) > 1: add_tube(bm, top, r, 8, 0)
    o = new_obj(name, bm, [CHROME]); finish(o)
def outboard(name, x, yff_transom, z_top, scale=1.0, stripe=True):
    """outboard motor hung on the transom. v2: rounded moulded cowl (lofted, not a box), cowl seam band, faired midsection and leg,
    tilt rams and steering arm. Part names as v1 (name, name_stripe) plus name_cowl. Returns prop centre."""
    s = scale; y0 = yff_transom + 0.05 * s; bm = bmesh.new()
    yc = y0 + 0.30 * s
    CS = [(yc - 0.30 * s, 0.13 * s, z_top - 0.50 * s, z_top - 0.12 * s, 2.6), (yc - 0.22 * s, 0.205 * s, z_top - 0.55 * s, z_top - 0.02 * s, 3.0),
          (yc + 0.05 * s, 0.22 * s, z_top - 0.55 * s, z_top, 3.4), (yc + 0.24 * s, 0.2 * s, z_top - 0.55 * s, z_top - 0.03 * s, 3.0),
          (yc + 0.32 * s, 0.12 * s, z_top - 0.52 * s, z_top - 0.14 * s, 2.6)]
    pod(name + '_cowl', CS, [TRIM], sharp=50, nseg=12, dense=3, x0=x)
    add_box(bm, x - 0.13 * s, x + 0.13 * s, Y(yc + 0.18 * s), Y(yc - 0.12 * s), z_top - 1.05 * s, z_top - 0.53 * s, 1)  # midsection
    add_box(bm, x - 0.06 * s, x + 0.06 * s, Y(yc + 0.12 * s), Y(yc - 0.08 * s), z_top - 1.55 * s, z_top - 1.05 * s, 1)  # leg
    add_box(bm, x - 0.13 * s, x + 0.13 * s, Y(yc + 0.22 * s), Y(yc - 0.14 * s), z_top - 1.30 * s, z_top - 1.27 * s, 1)  # cavitation plate
    add_cyl(bm, (x, Y(yc - 0.12 * s), z_top - 1.47 * s), (x, Y(yc + 0.20 * s), z_top - 1.47 * s), 0.06 * s, 14, 1, r1=0.03 * s)   # gearcase torpedo
    add_box(bm, x - 0.012, x + 0.012, Y(yc + 0.10 * s), Y(yc - 0.02 * s), z_top - 1.72 * s, z_top - 1.50 * s, 1)       # skeg
    add_box(bm, x - 0.06 * s, x + 0.06 * s, Y(y0 + 0.02), Y(y0 - 0.06), z_top - 0.70 * s, z_top - 0.50 * s, 1)          # transom bracket
    for sg in (1, -1): add_cyl(bm, (x + sg * 0.05 * s, Y(y0 - 0.02), z_top - 0.62 * s), (x + sg * 0.05 * s, Y(yc - 0.05 * s), z_top - 0.80 * s), 0.018 * s, 8, 2)   # tilt rams
    add_cyl(bm, (x, Y(y0 + 0.04 * s), z_top - 0.58 * s), (x, Y(y0 - 0.25 * s), z_top - 0.58 * s), 0.014 * s, 8, 2)   # steering arm
    add_box(bm, x - 0.09 * s, x + 0.09 * s, Y(yc + 0.16 * s), Y(yc - 0.13 * s), z_top - 0.64 * s, z_top - 0.53 * s, 1)   # lower pan
    add_cyl(bm, (x, Y(yc + 0.19 * s), z_top - 0.98 * s), (x, Y(yc + 0.22 * s), z_top - 0.98 * s), 0.02 * s, 8, 2)       # tell-tale outlet
    o = new_obj(name, bm, [TRIM, SATIN, CHROME]); finish(o, bevel=0.012 * s, segs=2, angle=40)
    if stripe:   # band that follows the cowl: each section's width at the band height + 4 mm
        zb = z_top - 0.2 * s; SS = []
        for yff, hw, z0, z1, ne in CS:
            zc, hz = (z0 + z1) / 2, (z1 - z0) / 2; t = min(abs(zb - zc) / hz, 0.98)
            SS.append((yff + (0.01 if yff < yc else -0.01), hw * (1 - t ** ne) ** (1 / ne) + 0.004, zb - 0.03 * s, zb + 0.03 * s, 8))
        pod(name + '_stripe', SS, [LIVERY], sharp=50, nseg=12, dense=3, x0=x)
    return (x, Y(yc + 0.25 * s), z_top - 1.47 * s)
def windscreen(name, segs):
    """glass windscreen panels with chrome top frames: segs = [((x0, yff0), (x1, yff1), z0, z1, lean)]"""
    bm = bmesh.new(); fr = bmesh.new()
    for (x0, y0), (x1, y1), z0, z1, lean in segs:
        a = Vector((x0, Y(y0), z0)); b = Vector((x1, Y(y1), z0)); up = Vector((0, -lean, z1 - z0))
        vs = [bm.verts.new(v) for v in (a, b, b + up, a + up)]; bm.faces.new(vs)
        add_tube(fr, [a + up, b + up], 0.012, 8, 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    new_obj(name, bm, [GLASS]); finish(PARTS[name]); o = new_obj(name + '_frame', fr, [CHROME]); finish(o)
def seat(name, x, yff, w, d, z, back=0.45, mi_mat=None):
    """v2: upholstered seat: rounded cushion and backrest with a stitched centre panel line, piping round the edges, satin pedestal"""
    bm = bmesh.new(); m = mi_mat or VINYL
    add_box(bm, x - w / 2, x + w / 2, Y(yff + d / 2), Y(yff - d / 2), z, z + 0.14, 0)
    if back: add_box(bm, x - w / 2, x + w / 2, Y(yff + d / 2), Y(yff + d / 2 - 0.12), z + 0.1, z + 0.1 + back, 0)
    o = new_obj(name, bm, [m]); finish(o, bevel=min(0.06, w * 0.12, d * 0.12), segs=4, angle=40)
    bm = bmesh.new()
    add_box(bm, x - w / 2 + 0.03, x + w / 2 - 0.03, Y(yff + d / 2 - 0.05), Y(yff - d / 2 + 0.05), z - 0.25, z + 0.01, 0)
    for k in range(1, max(2, int(w / 0.5)) + 1 if w > 0.9 else 1):   # stitched seams on benches
        xs = x - w / 2 + w * k / (max(2, int(w / 0.5)) + 1)
        add_box(bm, xs - 0.004, xs + 0.004, Y(yff + d / 2 - 0.03), Y(yff - d / 2 + 0.03), z + 0.135, z + 0.146, 1)
        if back: add_box(bm, xs - 0.004, xs + 0.004, Y(yff + d / 2 - 0.125), Y(yff + d / 2 - 0.135), z + 0.16, z + 0.08 + back, 1)
    add_tube(bm, [(x - w / 2 + 0.02, Y(yff - d / 2 + 0.003), z + 0.12), (x + w / 2 - 0.02, Y(yff - d / 2 + 0.003), z + 0.12)], 0.007, 6, 1)   # front piping
    o = new_obj(name + '_base', bm, [SATIN, TRIM]); finish(o, bevel=0.01, segs=1)

def cushions(name, rows, th, mat_=None):
    """v2: mirrored pair of upholstered cushions lofted over the deck: rows = [(yff, x_inner, x_outer)], thickness th"""
    bm = bmesh.new()
    for sg in (1, -1):
        R = []
        for y, xi, xo in rows:
            if xo - xi < 0.06: continue
            zi, zo = deck_z(sg * xi, y), deck_z(sg * xo, y); zb = max(zi, zo) + 0.006
            R.append([bm.verts.new(v) for v in ((sg * xi, Y(y), zb - 0.02), (sg * xo, Y(y), zb - 0.02), (sg * xo, Y(y), zb + th), (sg * xi, Y(y), zb + th))])
        for i in range(len(R) - 1):
            for k in range(4): bm.faces.new((R[i][k], R[i][(k + 1) % 4], R[i + 1][(k + 1) % 4], R[i + 1][k]))
        if len(R) > 1: bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = new_obj(name, bm, [mat_ or VINYL]); finish(o, bevel=0.03, segs=3, angle=35)

# ---------------- kits: one per boat, picked by blueprint 'kit' ----------------
def kit_speedboat():
    K = BP['kit_cfg']
    bm = bmesh.new()   # cockpit sole + bow cushions laid on the deck
    c0, c1, cw = K['cockpit']; patch(bm, 'top', [(-cw, c0), (cw, c0), (cw, c1), (-cw, c1)], 10, 14, 0.004, mi=0)
    patch(bm, 'top', [(-cw, c0), (cw, c0), (cw, c1), (-cw, c1)], 10, 14, 0.002, mi=1, grow=0.04)
    b0, b1, bw = K['bow_seat']
    cushions('bow_cushions', [(y, 0.1, min(bw, tab('half_w', y) - 0.13)) for y in np.linspace(b0 + 0.12, b1, 10)], 0.09)   # v2: real cushions (v1 patches folded at the gunwale)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = new_obj('cockpit', bm, [SATIN, TRIM, VINYL]); finish(o)
    y0, y1, hw, z1 = K['console']
    zd = proj('top', 0, y0)[0].z
    pod('console', [(y0, hw * 0.7, zd - 0.05, z1 - 0.06, 3), (y0 + 0.12, hw, zd - 0.05, z1, 4), (y1, hw, zd - 0.05, z1 - 0.02, 4)], [TRIM], nseg=14, dense=3)
    zs = z1 - 0.01
    windscreen('windscreen', [((-hw * 0.8, y0 + 0.05), (hw * 0.8, y0 + 0.05), zs, zs + 0.36, 0.22), ((hw * 0.8, y0 + 0.05), (hw + 0.12, y0 + 0.42), zs, zs + 0.33, 0.12), ((-hw - 0.12, y0 + 0.42), (-hw * 0.8, y0 + 0.05), zs, zs + 0.33, 0.12)])
    bm = bmesh.new(); hx = K['helm_x']; add_torus(bm, (hx, Y(y0 + 0.30), z1 + 0.08), 0.16, 0.022, 'y', 32, 8, 0); add_cyl(bm, (hx, Y(y0 + 0.26), z1 + 0.08), (hx, Y(y0 + 0.14), z1 - 0.02), 0.025, 10, 0)
    o = new_obj('helm', bm, [CHROME]); finish(o)
    for i, (x, yff, w, d, back) in enumerate(K['seats']):
        zz = proj('top', x, yff)[0].z + 0.18; seat(f'seat_{i}', x, yff, w, d, zz, back)
    rail('bow_rail', [(sg * (tab('half_w', y) - 0.07), y, 0.26) for sg in (1,) for y in np.linspace(0.3, K['rail_end'], 6)])
    rail('bow_rail_L', [(-(tab('half_w', y) - 0.07), y, 0.26) for y in np.linspace(0.3, K['rail_end'], 6)])
    cleats([(sg * (tab('half_w', y) - 0.1), y) for sg in (1, -1) for y in (0.9, L - 0.35)])
    pc = outboard('outboard', 0.0, L, K['motor_top'], K['motor_scale'])
    propeller('prop_main', pc, 0.16 * K['motor_scale'])
KITS = {'speedboat': kit_speedboat}
def deck_z(x, yff):
    l = proj('top', x, yff)[0]; return l.z if l is not None else tab('sheer_z', yff) + tab('crown', yff)
def kit_offshore():
    K = BP['kit_cfg']; zd = deck_z(0, K['canopy'][0])
    y0, y1 = K['canopy']
    pod('canopy', [(y0, 0.3, zd - 0.05, zd + 0.14, 3), (y0 + 0.4, 0.86, zd - 0.05, zd + 0.5, 3.4), (y0 + 1.1, 1.0, zd - 0.05, zd + 0.62, 3.6), (y1 - 0.4, 0.96, zd - 0.05, zd + 0.56, 3.6), (y1, 0.66, zd - 0.05, zd + 0.22, 3)], [GLASS], sharp=50, nseg=24, dense=4)
    bm = bmesh.new()   # canopy spine + rim
    add_tube(bm, [(0, Y(y0 + 0.05), zd + 0.16), (0, Y(y0 + 0.4), zd + 0.53), (0, Y(y0 + 1.1), zd + 0.65), (0, Y(y1 - 0.4), zd + 0.59), (0, Y(y1 - 0.02), zd + 0.24)], 0.025, 8, 0)
    o = new_obj('canopy_frame', bm, [TRIM]); finish(o)
    bm = bmesh.new()   # racing stripe down the foredeck
    for sx in (-0.22, 0.22): ribbon(bm, 'top', [(sx * min(1, y / 2.0 + 0.2), y) for y in np.linspace(0.95, y0 - 0.1, 60)], 0.16 * 1.0, 0.004, 0, 1, across=(1, 0))   # v2: starts 0.95 m back (v1 strips crossed at the stem)
    o = new_obj('deck_stripe', bm, [LIVERY]); finish(o)
    bm = bmesh.new()   # engine-hatch vents
    v0, v1 = K['vents']
    for sg in (1, -1):
        patch(bm, 'top', [(sg * 0.3, v0), (sg * 0.75, v0), (sg * 0.75, v1), (sg * 0.3, v1)], 4, 8, 0.003, mi=0)
        for k in range(1, 8): ribbon(bm, 'top', [(x, lerp(v0, v1, k / 8)) for x in np.linspace(sg * 0.33, sg * 0.72, 5)], 0.02, 0.008, 1, 1, across=(0, 1))
    o = new_obj('deck_vents', bm, [SATIN, TRIM]); finish(o)
    wy, wz, ww = K['wing']; zw = deck_z(0, wy) + wz
    bm = bmesh.new(); add_box(bm, -ww, ww, Y(wy + 0.18), Y(wy - 0.18), zw, zw + 0.05, 0)
    o = new_obj('wing', bm, [PAINT]); finish(o, bevel=0.02, segs=2)
    bm = bmesh.new()
    for sg in (1, -1):
        add_box(bm, sg * (ww - 0.02) - 0.015, sg * (ww - 0.02) + 0.015, Y(wy + 0.24), Y(wy - 0.24), zw - 0.12, zw + 0.14, 0)
        l = proj('top', sg * 0.8, wy)[0]; add_box(bm, sg * 0.8 - 0.025, sg * 0.8 + 0.025, Y(wy + 0.1), Y(wy - 0.1), l.z - 0.02, zw, 0)
    o = new_obj('wing_posts', bm, [TRIM]); finish(o, bevel=0.006, segs=1)
    cleats([(sg * 0.95, y) for sg in (1, -1) for y in (1.6, L - 0.4)])
    for sg, nm in ((1, 'R'), (-1, 'L')):
        pc = outboard('outboard_' + nm, sg * K['motor_x'], L, K['motor_top'], K['motor_scale'])
        propeller('prop_' + nm, pc, 0.19 * K['motor_scale'])
def kit_jetski():
    K = BP['kit_cfg']
    pod('hood', [(y, w, deck_z(0, y) - 0.08, deck_z(0, y) + h, 3.2) for y, w, h in K['hood']], [PAINT], sharp=28, nseg=24, dense=5)
    pod('seat', [(y, w, deck_z(0, y) - 0.02, deck_z(0, y) + h, 3.0) for y, w, h in K['seat']], [VINYL], sharp=45, nseg=20, dense=4)
    hy, hz, hw = K['bars']; zb = deck_z(0, hy) + hz
    bm = bmesh.new(); add_cyl(bm, (0, Y(hy - 0.1), zb - 0.32), (0, Y(hy + 0.05), zb), 0.04, 12, 0)
    add_tube(bm, [(-hw, Y(hy + 0.08), zb + 0.02), (-0.15, Y(hy), zb), (0.15, Y(hy), zb), (hw, Y(hy + 0.08), zb + 0.02)], 0.022, 10, 0)
    for sg in (1, -1): add_cyl(bm, (sg * (hw - 0.14), Y(hy + 0.07), zb + 0.02), (sg * (hw + 0.02), Y(hy + 0.08), zb + 0.02), 0.032, 12, 1)
    o = new_obj('handlebar', bm, [TRIM, RUBBER]); finish(o)
    bm = bmesh.new(); sy = hy - 0.28; zs = deck_z(0, sy)
    vs = [bm.verts.new(v) for v in ((-0.22, Y(sy), zs + 0.10), (0.22, Y(sy), zs + 0.10), (0.18, Y(sy + 0.14), zs + 0.26), (-0.18, Y(sy + 0.14), zs + 0.26))]; bm.faces.new(vs)
    o = new_obj('screen', bm, [GLASS]); finish(o)
    bm = bmesh.new()   # foot wells: non-skid mats each side of the seat
    m0, m1 = K['mats']
    for sg in (1, -1): patch(bm, 'top', [(sg * 0.3, m0), (sg * 0.55, m0), (sg * 0.55, m1), (sg * 0.3, m1)], 3, 8, 0.004, mi=0)
    o = new_obj('foot_mats', bm, [SATIN]); finish(o)
    bm = bmesh.new(); zn = K['nozzle_z']   # jet nozzle + steering bucket under the stern
    add_cyl(bm, (0, Y(L - 0.25), zn), (0, Y(L + 0.12), zn), 0.085, 18, 0, r1=0.07); add_cyl(bm, (0, Y(L + 0.10), zn), (0, Y(L + 0.16), zn), 0.075, 18, 1)
    o = new_obj('jet_nozzle', bm, [STEEL, TRIM]); finish(o)
    bm = bmesh.new()   # sponsons
    for sg in (1, -1): add_box(bm, *sorted((sg * (tab('half_w', L - 0.5) - 0.02), sg * (tab('half_w', L - 0.5) + 0.04))), Y(L - 0.1), Y(L - 0.75), tab('chine_z', L) + 0.02, tab('chine_z', L) + 0.12, 0)
    o = new_obj('sponsons', bm, [TRIM]); finish(o, bevel=0.015, segs=2)
def kit_gunboat():
    K = BP['kit_cfg']; c0, c1, cw, ch = K['cabin']; zc = deck_z(0, (c0 + c1) / 2)
    pod('cabin', [(c0, cw * 0.92, zc - 0.1, zc + ch - 0.12, 7), (c0 + 0.15, cw, zc - 0.1, zc + ch, 8), (c1, cw, zc - 0.1, zc + ch, 8)], [PAINT], sharp=30, nseg=12)
    bm = bmesh.new(); add_box(bm, -cw - 0.06, cw + 0.06, Y(c1 + 0.08), Y(c0 - 0.1), zc + ch, zc + ch + 0.08, 0)
    o = new_obj('cabin_roof', bm, [SATIN]); finish(o, bevel=0.02, segs=2)
    bm = bmesh.new()   # windows: three each side, a split windshield at the front
    for sg in (1, -1):
        for k in range(3):
            y = lerp(c0 + 0.45, c1 - 0.35, k / 2); add_box(bm, *sorted((sg * (cw + 0.005), sg * (cw + 0.02))), Y(y + 0.22), Y(y - 0.22), zc + ch * 0.5, zc + ch * 0.82, 0)
    for sx in (-0.45, 0.45): add_box(bm, sx - 0.38, sx + 0.38, Y(c0 + 0.02), Y(c0 - 0.005), zc + ch * 0.5, zc + ch * 0.85, 0)
    o = new_obj('cab_glass', bm, [GLASS]); finish(o)
    bm = bmesh.new()   # armour plates along the gunwales
    for sg in (1, -1):
        for y0, y1 in K['armor']:
            hw0, hw1 = tab('half_w', y0), tab('half_w', y1); z0, z1 = tab('sheer_z', y0), tab('sheer_z', y1)
            v = [bm.verts.new(p) for p in ((sg * (hw0 - 0.05), Y(y0), z0 - 0.02), (sg * (hw1 - 0.05), Y(y1), z1 - 0.02), (sg * (hw1 - 0.08), Y(y1), z1 + 0.5), (sg * (hw0 - 0.08), Y(y0), z0 + 0.5))]
            bm.faces.new(v if sg > 0 else v[::-1])
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.05)
    o = new_obj('armor', bm, [SATIN]); finish(o, sharp=30)
    gy = K['gun_yff']; zg = deck_z(0, gy); bm = bmesh.new()
    add_cyl(bm, (0, Y(gy), zg - 0.05), (0, Y(gy), zg + 0.55), 0.75, 32, 0); add_cyl(bm, (0, Y(gy), zg + 0.55), (0, Y(gy), zg + 0.6), 0.79, 32, 1)
    o = new_obj('gun_tub', bm, [PAINT, SATIN]); finish(o, sharp=35)
    bm = bmesh.new(); zt = zg + 0.6
    add_cyl(bm, (0, Y(gy), zt), (0, Y(gy), zt + 0.42), 0.5, 24, 0, r1=0.44); add_box(bm, -0.28, 0.28, Y(gy - 0.2), Y(gy - 0.58), zt + 0.08, zt + 0.36, 0)
    for x in (-0.12, 0.12): add_cyl(bm, (x, Y(gy - 0.55), zt + 0.22), (x, Y(gy - 1.75), zt + 0.22), 0.05, 12, 1); add_cyl(bm, (x, Y(gy - 1.6), zt + 0.22), (x, Y(gy - 1.8), zt + 0.22), 0.065, 12, 1)
    o = new_obj('turret', bm, [STEEL, TRIM]); finish(o, bevel=0.012, segs=2)
    ry = K['rear_gun']; zr = deck_z(0, ry); bm = bmesh.new()
    add_cyl(bm, (0, Y(ry), zr), (0, Y(ry), zr + 0.7), 0.08, 12, 0); add_box(bm, -0.18, 0.18, Y(ry + 0.15), Y(ry - 0.2), zr + 0.65, zr + 0.85, 0)
    add_cyl(bm, (0, Y(ry - 0.15), zr + 0.76), (0, Y(ry - 1.05), zr + 0.82), 0.04, 10, 0)
    add_box(bm, -0.35, 0.35, Y(ry - 0.22), Y(ry - 0.26), zr + 0.6, zr + 1.0, 0)
    o = new_obj('rear_gun', bm, [STEEL]); finish(o, bevel=0.01, segs=1)
    my = K['mast']; zm = zc + ch + 0.08; bm = bmesh.new()
    add_cyl(bm, (0, Y(my), zm), (0, Y(my), zm + 1.3), 0.05, 10, 0); add_box(bm, -0.4, 0.4, Y(my) - 0.03, Y(my) + 0.03, zm + 0.9, zm + 0.95, 0)
    for sg in (1, -1): add_cyl(bm, (sg * 0.38, Y(my), zm + 0.95), (sg * 0.38, Y(my), zm + 1.05), 0.03, 8, 1)
    o = new_obj('mast', bm, [STEEL, CLEAR]); finish(o)
    bm = bmesh.new(); add_box(bm, -0.55, 0.55, Y(my) - 0.05, Y(my) + 0.05, zm + 1.32, zm + 1.42, 0); add_cyl(bm, (0, Y(my), zm + 1.3), (0, Y(my), zm + 1.34), 0.06, 10, 0)
    o = new_obj('rotor_radar', bm, [STEEL]); finish(o)
    bm = bmesh.new()   # tyre fenders hung on the hull sides
    for sg in (1, -1):
        for y in K['fenders']:
            l, nrm = proj('side', y, tab('sheer_z', y) - 0.3, sg)
            if l is not None: add_torus(bm, l + nrm * 0.085, 0.17, 0.075, 'x', 20, 8, 0)
    o = new_obj('fenders', bm, [RUBBER]); finish(o)
    cleats([(sg * (tab('half_w', y) - 0.15), y) for sg in (1, -1) for y in (1.0, L - 0.4)])
def kit_airboat():
    K = BP['kit_cfg']; zd = deck_z(0, 2.5)
    sy, sz = K['seat']; bm = bmesh.new()
    for x in (-0.38, 0.38): add_tube(bm, [(x, Y(sy + 0.3), zd), (x, Y(sy + 0.1), sz), (x, Y(sy - 0.25), sz)], 0.035, 8, 0)
    add_tube(bm, [(-0.38, Y(sy - 0.25), zd), (-0.38, Y(sy - 0.25), sz)], 0.03, 8, 0); add_tube(bm, [(0.38, Y(sy - 0.25), zd), (0.38, Y(sy - 0.25), sz)], 0.03, 8, 0)
    o = new_obj('seat_frame', bm, [CHROME]); finish(o)
    seat('seat_driver', 0, sy, 0.7, 0.55, sz, 0.5); seat('seat_bench', 0, K['bench'], 1.6, 0.5, zd + 0.22, 0.35)
    ey = K['engine']; bm = bmesh.new()
    add_box(bm, -0.38, 0.38, Y(ey + 0.42), Y(ey - 0.42), zd, zd + 0.68, 0); add_box(bm, -0.5, -0.38, Y(ey + 0.3), Y(ey - 0.3), zd + 0.3, zd + 0.55, 1); add_box(bm, 0.38, 0.5, Y(ey + 0.3), Y(ey - 0.3), zd + 0.3, zd + 0.55, 1)
    add_cyl(bm, (0, Y(ey), zd + 0.68), (0, Y(ey), zd + 0.86), 0.17, 18, 2)
    for sg in (1, -1): add_tube(bm, [(sg * 0.42, Y(ey - 0.1), zd + 0.45), (sg * 0.55, Y(ey + 0.2), zd + 0.5), (sg * 0.6, Y(ey + 0.6), zd + 0.95)], 0.03, 8, 2)
    o = new_obj('engine', bm, [TRIM, SATIN, CHROME]); finish(o, bevel=0.02, segs=2)
    cy, cz, R = K['cage']; bm = bmesh.new()
    add_torus(bm, (0, Y(cy), cz), R, 0.03, 'y', 48, 8, 0); add_torus(bm, (0, Y(cy + 0.32), cz), R, 0.03, 'y', 48, 8, 0)
    for k in range(10):
        a = 2 * math.pi * k / 10; add_tube(bm, [(R * math.cos(a), Y(cy), cz + R * math.sin(a)), (R * math.cos(a), Y(cy + 0.32), cz + R * math.sin(a))], 0.022, 6, 0)
    for k in range(7): x = lerp(-R * 0.85, R * 0.85, k / 6); h = math.sqrt(max(R * R - x * x, 0)); add_tube(bm, [(x, Y(cy + 0.32), cz - h), (x, Y(cy + 0.32), cz + h)], 0.012, 6, 0)
    for sg in (1, -1): add_tube(bm, [(sg * 0.42, Y(ey - 0.2), zd + 0.02), (sg * R * 0.8, Y(cy - 0.02), cz - R * 0.55)], 0.035, 8, 0); add_tube(bm, [(sg * 0.5, Y(cy - 0.3), zd + 0.02), (sg * R * 0.95, Y(cy), cz - R * 0.25)], 0.035, 8, 0)
    o = new_obj('fan_cage', bm, [CHROME]); finish(o)
    bm = bmesh.new()
    for sg in (1, -1):   # v2: brushed-aluminium rudders with a tube frame and a hinge post (v1: flat black slabs)
        add_box(bm, sg * 0.45 - 0.012, sg * 0.45 + 0.012, Y(cy + 0.75), Y(cy + 0.42), cz - 0.5, cz + 0.45, 0)
        add_tube(bm, [(sg * 0.45, Y(cy + 0.40), cz - 0.52), (sg * 0.45, Y(cy + 0.77), cz - 0.52), (sg * 0.45, Y(cy + 0.77), cz + 0.47), (sg * 0.45, Y(cy + 0.40), cz + 0.47), (sg * 0.45, Y(cy + 0.40), cz - 0.52)], 0.016, 8, 1)
        for zz in (-0.2, 0.15): add_box(bm, sg * 0.45 - 0.016, sg * 0.45 + 0.016, Y(cy + 0.75), Y(cy + 0.42), cz + zz, cz + zz + 0.02, 1)
    add_cyl(bm, (-0.47, Y(cy + 0.55), cz + 0.47), (0.47, Y(cy + 0.55), cz + 0.47), 0.015, 8, 1)
    for sg in (1, -1):   # v2: the hinge bar runs out to the cage ring on struts (v1 rudders floated and got a mount bracket)
        x2 = math.sqrt(max(R * R - 0.47 ** 2, 0)) - 0.01
        add_tube(bm, [(sg * 0.47, Y(cy + 0.55), cz + 0.47), (sg * x2, Y(cy + 0.55), cz + 0.47), (sg * x2, Y(cy + 0.31), cz + 0.47)], 0.015, 8, 1)
    o = new_obj('rudders', bm, [ALU, CHROME]); finish(o, bevel=0.006, segs=1)
    propeller('prop_fan', (0, Y(cy + 0.15), cz), R - 0.06, blades=2, mat_=WOOD, hub=0.1, pitch=0.05, width=0.13)
    cleats([(sg * 1.0, y) for sg in (1, -1) for y in (0.8, L - 0.3)])
KITS.update({'offshore': kit_offshore, 'jetski': kit_jetski, 'gunboat': kit_gunboat, 'airboat': kit_airboat})
# ======================= v2 detail kits (run after each v1 kit) =======================
def gauges(name, pts, r=0.045, tilt=(0, 1, 1.2)):
    """round instruments: chrome bezel ring + lit face, each at (x, y_blender, z) looking along 'tilt' (towards the driver)"""
    bm = bmesh.new(); fb = bmesh.new(); t = Vector(tilt).normalized()
    for p in pts:
        p = Vector(p); add_cyl(bm, p - t * 0.02, p + t * 0.012, r * 1.18, 20, 0); add_cyl(fb, p + t * 0.006, p + t * 0.014, r, 20, 0)
        add_box(fb, p.x - 0.003, p.x + 0.003, p.y - 0.003, p.y + 0.003, p.z, p.z + r * 0.75, 0) if False else None
    o = new_obj(name + '_bezels', bm, [CHROME]); finish(o)
    o = new_obj(name, fb, [GAUGE]); finish(o)
def x_speedboat():
    K = BP['kit_cfg']; y0, y1, hw, z1 = K['console']; hx = K['helm_x']
    # dash: three gauges on the console top behind the screen, facing the helm seat
    gauges('dash_gauges', [(hx + dx, Y(y0 + 0.2), z1 + 0.012) for dx in (-0.15, 0.0, 0.15)] + [(hx + 0.32, Y(y0 + 0.2), z1 + 0.008)], 0.04, (0, -0.55, 1))
    bm = bmesh.new()   # throttle box + lever on the console's starboard side
    tx = hx + 0.55; add_box(bm, tx - 0.05, tx + 0.05, Y(y0 + 0.36), Y(y0 + 0.2), z1 - 0.04, z1 + 0.04, 0)
    add_cyl(bm, (tx, Y(y0 + 0.28), z1 + 0.03), (tx, Y(y0 + 0.36), z1 + 0.22), 0.012, 8, 1); add_cyl(bm, (tx - 0.05, Y(y0 + 0.36), z1 + 0.22), (tx + 0.05, Y(y0 + 0.36), z1 + 0.22), 0.02, 10, 0)
    o = new_obj('throttle', bm, [TRIM, CHROME]); finish(o, bevel=0.008, segs=1)
    # ski-tow pylon on the stern deck, stern anchor light, bow eye, trim tabs, grab handles on the bow deck, boarding ladder
    l, _ = proj('top', 0, L - 0.32); bm = bmesh.new()   # behind the stern bench
    if l is not None:
        add_cyl(bm, l - Vector((0, 0, 0.01)), l + Vector((0, 0, 0.04)), 0.07, 16, 0); add_cyl(bm, l, l + Vector((0, 0, 0.85)), 0.028, 14, 0)
        add_torus(bm, l + Vector((0, 0, 0.84)), 0.05, 0.014, 'z', 18, 6, 0)
    o = new_obj('ski_pylon', bm, [CHROME]); finish(o)
    stern_light(-0.72, L - 0.22, 0.75); bow_eye(); trim_tabs([-0.55, 0.55], 0.24)
    for sg in (1, -1): grab_rail(f'grab_bow_{"R" if sg > 0 else "L"}', (sg * 0.55, 1.75), (sg * 0.62, 2.1), 0.07)
    bm = bmesh.new(); lx = 0.62; zt = tab('sheer_z', L); yt = Y(L)   # stern boarding ladder (folded, on the transom)
    for x in (lx - 0.13, lx + 0.13): add_tube(bm, [(x, yt + 0.05, zt + 0.06), (x, yt - 0.07, zt + 0.06), (x, yt - 0.07, zt - 0.55)], 0.012, 8, 0)
    for k in range(3): z = zt - 0.12 - 0.17 * k; add_box(bm, lx - 0.14, lx + 0.14, yt - 0.09, yt - 0.05, z - 0.012, z + 0.012, 0)
    o = new_obj('swim_ladder', bm, [CHROME]); finish(o)
    bm = bmesh.new()   # chrome insert along the rub rail
    for sg in (1, -1): ribbon(bm, 'side', [(y, tab('sheer_z', y) - 0.03) for y in np.linspace(0.08, L - 0.04, 140)], 0.01, 0.0245, 0, sg, across=(0, 1))
    o = new_obj('rub_rail_insert', bm, [CHROME]); finish(o)
def x_offshore():
    K = BP['kit_cfg']; y0, y1 = K['canopy']
    bow_eye(); trim_tabs([-0.85, 0.85], 0.32)
    bm = bmesh.new()   # flush foredeck hatch: shut lines + two chrome hinges + a lift handle
    hy0, hy1, hx = 2.2, 3.6, 0.42
    for pts in ([(-hx, hy0), (hx, hy0)], [(-hx, hy1), (hx, hy1)]): ribbon(bm, 'top', [(lerp(pts[0][0], pts[1][0], t), pts[0][1]) for t in np.linspace(0, 1, 12)], 0.012, 0.002, 0, 1, across=(0, 1))
    for sx in (-hx, hx): ribbon(bm, 'top', [(sx, y) for y in np.linspace(hy0, hy1, 16)], 0.012, 0.002, 0, 1, across=(1, 0))
    o = new_obj('hatch_shutline', bm, [TRIM]); finish(o)
    bm = bmesh.new()
    for sx in (-0.25, 0.25):
        l, _ = proj('top', sx, hy1 - 0.04); add_box(bm, sx - 0.05, sx + 0.05, l.y - 0.02, l.y + 0.02, l.z - 0.005, l.z + 0.012, 0) if l is not None else None
    l, _ = proj('top', 0, hy0 + 0.1)
    if l is not None: add_box(bm, -0.08, 0.08, l.y - 0.015, l.y + 0.015, l.z - 0.005, l.z + 0.01, 0)
    o = new_obj('hatch_hardware', bm, [CHROME]); finish(o, bevel=0.004, segs=1)
    bm = bmesh.new()   # NACA intake ducts each side of the canopy (dark recess + chrome lip)
    lip = bmesh.new()
    for sg in (1, -1):
        for yy in (y1 + 0.15,):
            pts = [(sg * lerp(0.95, 0.85, t), yy + 0.55 * t) for t in np.linspace(0, 1, 10)]
            for i, (x, y) in enumerate(pts):
                w = lerp(0.04, 0.16, i / 9); ribbon(bm, 'top', [(x, y), (x, y + 0.055)], w, 0.002, 0, 1, across=(1, 0))
            ribbon(lip, 'top', [(sg * 0.85 + sg * dx, yy + 0.57) for dx in np.linspace(-0.08, 0.08, 6)], 0.012, 0.006, 0, 1, across=(0, 1))
    o = new_obj('naca_ducts', bm, [SATIN]); finish(o); o = new_obj('naca_lips', lip, [CHROME]); finish(o)
    wy, wz, ww = K['wing']; zw = deck_z(0, wy) + wz
    bm = bmesh.new(); add_cyl(bm, (0, Y(wy), zw + 0.05), (0, Y(wy), zw + 0.28), 0.01, 8, 0); o = new_obj('stern_light_pole', bm, [CHROME]); finish(o)
    bm = bmesh.new(); add_cyl(bm, (0, Y(wy), zw + 0.28), (0, Y(wy), zw + 0.33), 0.022, 12, 0); o = new_obj('lamp_stern', bm, [CLEAR]); finish(o)
    bm = bmesh.new(); add_box(bm, -ww + 0.02, ww - 0.02, Y(wy - 0.17), Y(wy - 0.185), zw + 0.01, zw + 0.045, 0)   # wing trailing-edge strip
    o = new_obj('wing_edge', bm, [LIVERY]); finish(o)
    for sg in (1, -1): grab_rail(f'canopy_grab_{"R" if sg > 0 else "L"}', (sg * 1.02, y0 + 0.5), (sg * 1.02, y0 + 1.3), 0.06)
    bm = bmesh.new()   # chrome rub-rail insert
    for sg in (1, -1): ribbon(bm, 'side', [(y, tab('sheer_z', y) - 0.03) for y in np.linspace(0.08, L - 0.04, 160)], 0.01, 0.0245, 0, sg, across=(0, 1))
    o = new_obj('rub_rail_insert', bm, [CHROME]); finish(o)
def x_jetski():
    K = BP['kit_cfg']; hy, hz, hw = K['bars']; zb = deck_z(0, hy) + hz
    # gauge pod on the steering column, mirrors on the hood, grab handle behind the seat, reboarding step, tow eye, intake grate, bow bumper
    bm = bmesh.new(); add_box(bm, -0.09, 0.09, Y(hy + 0.02), Y(hy - 0.08), zb - 0.12, zb - 0.02, 0); o = new_obj('gauge_pod', bm, [TRIM]); finish(o, bevel=0.02, segs=3)
    gauges('gauge', [(0, Y(hy - 0.03) - 0.0, zb - 0.02)], 0.05, (0, -0.4, 1))
    bm = bmesh.new()
    for sg in (1, -1):
        y = hy - 0.32; l, _ = proj('top', sg * 0.28, y); z = (l.z if l is not None else zb - 0.4) + 0.12
        add_cyl(bm, (sg * 0.27, Y(y), z - 0.14), (sg * 0.33, Y(y + 0.02), z), 0.012, 8, 0)
        add_box(bm, sg * 0.30 - 0.07, sg * 0.30 + 0.07, Y(y + 0.03), Y(y - 0.0), z - 0.03, z + 0.05, 0)
    o = new_obj('mirrors', bm, [TRIM]); finish(o, bevel=0.012, segs=2)
    bm = bmesh.new()
    for sg in (1, -1):
        y = hy - 0.32; l, _ = proj('top', sg * 0.28, y); z = (l.z if l is not None else zb - 0.4) + 0.12
        add_box(bm, sg * 0.30 - 0.06, sg * 0.30 + 0.06, Y(y + 0.032), Y(y + 0.028), z - 0.024, z + 0.044, 0)
    o = new_obj('mirror_glass', bm, [REFL]); finish(o)
    sy1 = K['seat'][-2][0]; zs = deck_z(0, sy1) + K['seat'][-2][2]
    grab_rail('grab_seat', (-0.2, sy1 - 0.05), (0.2, sy1 - 0.05), zs - deck_z(0, sy1) + 0.05, 0.014, TRIM)
    bm = bmesh.new(); zt = tab('sheer_z', L); yt = Y(L)   # fold-down reboarding step
    add_box(bm, -0.16, 0.16, yt - 0.12, yt - 0.02, zt - 0.32, zt - 0.3, 0); add_box(bm, -0.012, 0.012, yt - 0.04, yt + 0.01, zt - 0.32, zt - 0.05, 1)
    o = new_obj('reboard_step', bm, [ALU, TRIM]); finish(o, bevel=0.005, segs=1)
    bm = bmesh.new()   # intake grate under the hull
    for k in range(7):
        x = lerp(-0.1, 0.1, k / 6); pts = []
        for y in np.linspace(L - 1.3, L - 0.8, 6):
            l2, _ = bottom_hit(x, y); pts.append(l2)
        if all(p is not None for p in pts): add_tube(bm, [p - Vector((0, 0, 0.01)) for p in pts], 0.008, 6, 0)
    o = new_obj('intake_grate', bm, [STEEL]); finish(o)
    bm = bmesh.new()   # hood shut line + accent stripe on the hood
    hood = K['hood']
    for sg in (1, -1):
        ribbon(bm, 'side', [(y, deck_z(0, y) + 0.005) for y in np.linspace(hood[1][0], hood[-1][0], 40)], 0.008, 0.006, 0, sg, across=(0, 1))
    o = new_obj('hood_seam', bm, [TRIM]); finish(o)
    bm = bmesh.new()   # rubber bow bumper
    l0, n0 = hit((0, YF + 2, tab('sheer_z', 0.05) - 0.03), (0, -1, 0))
    if l0 is not None: add_tube(bm, [l0 + n0 * 0.01 + Vector((sg2 * 0.09, -0.06, 0)) for sg2 in (-1, -0.4, 0, 0.4, 1)], 0.022, 8, 0)
    o = new_obj('bow_bumper', bm, [RUBBER]); finish(o)
    stern_tow = bmesh.new(); add_torus(stern_tow, (0, Y(L) - 0.02, tab('sheer_z', L) - 0.12), 0.03, 0.008, 'y', 14, 6, 0); o = new_obj('tow_eye', stern_tow, [CHROME]); finish(o)
def x_gunboat():
    K = BP['kit_cfg']; c0, c1, cw, ch = K['cabin']; zc = deck_z(0, (c0 + c1) / 2)
    bm = bmesh.new()   # window frames: a gunmetal frame round every window
    def fr(bm, xa, xb, ya, yb, za, zb, t=0.03):
        add_box(bm, xa, xb, ya, yb, zb, zb + t, 0); add_box(bm, xa, xb, ya, yb, za - t, za, 0)
        if abs(xb - xa) > abs(yb - ya): add_box(bm, xa - t, xa, ya, yb, za - t, zb + t, 0); add_box(bm, xb, xb + t, ya, yb, za - t, zb + t, 0)
        else: add_box(bm, xa, xb, ya - t, ya, za - t, zb + t, 0); add_box(bm, xa, xb, yb, yb + t, za - t, zb + t, 0)
    for sg in (1, -1):
        for k in range(3):
            y = lerp(c0 + 0.45, c1 - 0.35, k / 2); xa, xb = sorted((sg * (cw + 0.005), sg * (cw + 0.035))); fr(bm, xa, xb, Y(y + 0.22), Y(y - 0.22), zc + ch * 0.5, zc + ch * 0.82)
    for sx in (-0.45, 0.45): fr(bm, sx - 0.38, sx + 0.38, Y(c0 + 0.03), Y(c0 - 0.012), zc + ch * 0.5, zc + ch * 0.85)
    o = new_obj('cabin_frames', bm, [STEEL]); finish(o, bevel=0.004, segs=1)
    # cabin doors at the aft end of each side, with hinges and a dog handle
    bm = bmesh.new(); hd = bmesh.new()
    for sg in (1, -1):
        x0_, x1_ = sorted((sg * (cw + 0.004), sg * (cw + 0.03))); ya, yb = Y(c1 - 0.1), Y(c1 - 0.75)
        add_box(bm, x0_, x1_, yb, ya, zc + 0.02, zc + ch * 0.9, 0)
        for zz in (0.25, 0.75): add_cyl(hd, (sg * (cw + 0.03), ya + 0.01, zc + ch * zz - 0.06), (sg * (cw + 0.03), ya + 0.01, zc + ch * zz + 0.06), 0.018, 8, 0)
        add_cyl(hd, (sg * (cw + 0.03), yb + 0.12, zc + ch * 0.5), (sg * (cw + 0.09), yb + 0.12, zc + ch * 0.5), 0.012, 8, 0); add_box(hd, *sorted((sg * (cw + 0.08), sg * (cw + 0.1))), yb + 0.05, yb + 0.19, zc + ch * 0.5 - 0.012, zc + ch * 0.5 + 0.012, 0)
    o = new_obj('cabin_doors', bm, [PAINT]); finish(o, bevel=0.01, segs=1); o = new_obj('door_hardware', hd, [STEEL]); finish(o)
    # roof: rail round the edge, searchlight, horn, two whip antennas
    zr = zc + ch + 0.08; bm = bmesh.new(); ex = cw - 0.02; ya, yb = Y(c0 + 0.05), Y(c1 - 0.05)
    corners = [(-ex, ya), (ex, ya), (ex, yb), (-ex, yb), (-ex, ya)]
    add_tube(bm, [(x, y, zr + 0.3) for x, y in corners], 0.016, 8, 0)
    for x, y in corners[:-1] + [(0, ya), (0, yb), (-ex, (ya + yb) / 2), (ex, (ya + yb) / 2)]: add_cyl(bm, (x, y, zr), (x, y, zr + 0.3), 0.013, 8, 0)
    o = new_obj('roof_rail', bm, [STEEL]); finish(o)
    bm = bmesh.new(); sl = bmesh.new(); sx_, sy_ = 0.45, Y(c0 + 0.35)
    add_cyl(bm, (sx_, sy_, zr), (sx_, sy_, zr + 0.18), 0.03, 10, 0); add_cyl(bm, (sx_, sy_ + 0.12, zr + 0.25), (sx_, sy_ - 0.14, zr + 0.25), 0.09, 18, 0, r1=0.1)
    add_cyl(sl, (sx_, sy_ + 0.125, zr + 0.25), (sx_, sy_ + 0.14, zr + 0.25), 0.082, 18, 0)
    add_cyl(bm, (-0.45, sy_, zr), (-0.45, sy_, zr + 0.1), 0.02, 8, 0); add_cyl(bm, (-0.45, sy_ - 0.05, zr + 0.12), (-0.45, sy_ + 0.2, zr + 0.12), 0.02, 10, 0, r1=0.06)   # horn
    for sx in (-0.7, 0.7): add_cyl(bm, (sx, Y(c1 - 0.2), zr), (sx, Y(c1 - 0.2), zr + 1.6), 0.008, 6, 0, r1=0.004); add_cyl(bm, (sx, Y(c1 - 0.2), zr), (sx, Y(c1 - 0.2), zr + 0.08), 0.025, 8, 0)
    o = new_obj('roof_gear', bm, [STEEL]); finish(o); o = new_obj('lamp_search', sl, [CLEAR]); finish(o)
    # life rings on the cabin sides
    bm = bmesh.new()
    for sg in (1, -1): add_torus(bm, (sg * (cw + 0.07), Y(c0 + 0.25), zc + ch * 0.45), 0.2, 0.045, 'x', 24, 8, 0)
    o = new_obj('life_rings', bm, [LIFE]); finish(o)
    # stanchions + lifelines round the fore and aft decks
    bm = bmesh.new()
    for ya_, yb_ in ((0.6, c0 - 0.15), (c1 + 0.2, L - 0.15)):
        for sg in (1, -1):
            top = []
            for y in np.linspace(ya_, yb_, 5):
                l, _ = proj('top', sg * (tab('half_w', y) - 0.12), y)
                if l is None: continue
                add_cyl(bm, l - Vector((0, 0, 0.01)), l + Vector((0, 0, 0.6)), 0.014, 8, 0); top.append(l)
            for h in (0.3, 0.6):
                if len(top) > 1: add_tube(bm, [p + Vector((0, 0, h)) for p in top], 0.006, 6, 0)
    o = new_obj('lifelines', bm, [STEEL]); finish(o)
    # ammo boxes by both guns, exhaust stack behind the cabin, bolts on the armour plates
    bm = bmesh.new()
    for x, y in ((0.75, K['gun_yff'] + 0.95), (-0.75, K['gun_yff'] + 0.95), (0.6, K['rear_gun'] - 0.6)):
        l, _ = proj('top', x, y)
        if l is not None: add_box(bm, x - 0.16, x + 0.16, l.y - 0.1, l.y + 0.1, l.z - 0.01, l.z + 0.2, 0); add_box(bm, x - 0.05, x + 0.05, l.y - 0.015, l.y + 0.015, l.z + 0.2, l.z + 0.23, 1)
    o = new_obj('ammo_boxes', bm, [SATIN, STEEL]); finish(o, bevel=0.008, segs=1)
    bm = bmesh.new(); ey = c1 + 0.3; l, _ = proj('top', -0.6, ey)
    if l is not None: add_cyl(bm, l - Vector((0, 0, 0.02)), l + Vector((0, 0, 1.5)), 0.08, 14, 0); add_cyl(bm, l + Vector((0, 0, 1.5)), l + Vector((0, 0, 1.56)), 0.095, 14, 1)
    o = new_obj('exhaust_stack', bm, [STEEL, TRIM]); finish(o)
    bm = bmesh.new(); ao = PARTS['armor']; T = BVHTree.FromPolygons([ao.matrix_world @ v.co for v in ao.data.vertices], [tuple(p.vertices) for p in ao.data.polygons])
    for sg in (1, -1):   # bolt heads ray-cast onto the outside face of each armour plate
        for y0_, y1_ in K['armor']:
            for y in np.linspace(y0_ + 0.12, y1_ - 0.12, 7):
                for zz in (0.06, 0.42):
                    z = tab('sheer_z', y) + zz; loc, nrm, _, _ = T.ray_cast(Vector((sg * 3, Y(y), z)), Vector((-sg, 0, 0)), 5)
                    if loc is None: continue
                    if nrm.x * sg < 0: nrm = -nrm
                    add_cyl(bm, loc - nrm * 0.004, loc + nrm * 0.012, 0.016, 6, 0)
    o = new_obj('armor_bolts', bm, [STEEL]); finish(o)
    stern_light(0.9, L - 0.25, 0.5); bow_eye()
def x_airboat():
    K = BP['kit_cfg']; zd = deck_z(0, 2.5); sy, sz = K['seat']; ey = K['engine']; cy, cz, R = K['cage']
    # instrument panel + control stick in front of the driver's seat
    bm = bmesh.new(); px = 0.0; py = sy - 0.55
    add_cyl(bm, (px, Y(py), zd), (px, Y(py), sz + 0.05), 0.03, 10, 0); add_box(bm, -0.24, 0.24, Y(py) - 0.04, Y(py) + 0.04, sz + 0.05, sz + 0.25, 0)
    o = new_obj('dash_post', bm, [ALU]); finish(o, bevel=0.01, segs=1)
    gauges('dash_gauges', [(dx, Y(py) - 0.045, sz + 0.15) for dx in (-0.15, 0.0, 0.15)], 0.045, (0, -1, 0.25))
    bm = bmesh.new()
    add_cyl(bm, (-0.42, Y(sy - 0.2), zd), (-0.42, Y(sy - 0.35), sz + 0.15), 0.02, 8, 0); add_cyl(bm, (-0.42, Y(sy - 0.35), sz + 0.15), (-0.42, Y(sy - 0.38), sz + 0.25), 0.03, 10, 1)
    o = new_obj('rudder_stick', bm, [ALU, RUBBER]); finish(o)
    # fuel tank beside the engine, engine detail (cylinder banks + valve covers + radiator), spotlight on the cage, bow handles
    bm = bmesh.new(); add_cyl(bm, (0.72, Y(ey - 0.4), zd + 0.24), (0.72, Y(ey + 0.3), zd + 0.24), 0.22, 20, 0); add_cyl(bm, (0.72, Y(ey - 0.1), zd + 0.46), (0.72, Y(ey - 0.1), zd + 0.52), 0.05, 12, 1)
    for yy in (ey - 0.3, ey + 0.2): add_box(bm, 0.5, 0.94, Y(yy) - 0.03, Y(yy) + 0.03, zd, zd + 0.06, 1)
    o = new_obj('fuel_tank', bm, [ALU, TRIM]); finish(o)
    bm = bmesh.new()
    for sg in (1, -1):
        add_box(bm, *sorted((sg * 0.2, sg * 0.45)), Y(ey + 0.38), Y(ey - 0.38), zd + 0.5, zd + 0.62, 0)                          # valve covers
        for k in range(6): yy = lerp(ey - 0.32, ey + 0.32, k / 5); add_box(bm, *sorted((sg * 0.38, sg * 0.5)), Y(yy) - 0.012, Y(yy) + 0.012, zd + 0.3, zd + 0.55, 1)   # cooling fins
    add_box(bm, -0.36, 0.36, Y(ey - 0.43), Y(ey - 0.47), zd + 0.08, zd + 0.62, 1)                                              # radiator
    for k in range(10): xx = lerp(-0.32, 0.32, k / 9); add_box(bm, xx - 0.006, xx + 0.006, Y(ey - 0.475), Y(ey - 0.485), zd + 0.1, zd + 0.6, 0)
    o = new_obj('engine_detail', bm, [CHROME, SATIN]); finish(o, bevel=0.006, segs=1)
    bm = bmesh.new(); sl = bmesh.new(); top = (0, Y(cy), cz + R + 0.03)
    add_cyl(bm, top, (0, Y(cy), cz + R + 0.12), 0.02, 8, 0); add_cyl(bm, (0, Y(cy) + 0.14, cz + R + 0.2), (0, Y(cy) - 0.1, cz + R + 0.2), 0.1, 18, 0, r1=0.11)
    add_cyl(sl, (0, Y(cy) + 0.142, cz + R + 0.2), (0, Y(cy) + 0.15, cz + R + 0.2), 0.092, 18, 0)
    o = new_obj('spotlight', bm, [TRIM]); finish(o); o = new_obj('lamp_spot', sl, [CLEAR]); finish(o)
    for sg in (1, -1): grab_rail(f'bow_handle_{"R" if sg > 0 else "L"}', (sg * 0.7, 0.45), (sg * 0.95, 0.75), 0.1, 0.014, ALU)
    bm = bmesh.new()   # push pole stowed along the starboard gunwale
    l0, _ = proj('top', 1.02, 1.0); l1, _ = proj('top', 1.02, 3.6)
    if l0 is not None and l1 is not None: add_cyl(bm, l0 + Vector((0, 0, 0.06)), l1 + Vector((0, 0, 0.06)), 0.022, 8, 0); add_box(bm, 0.98, 1.06, l0.y - 0.03, l0.y + 0.03, l0.z, l0.z + 0.06, 1); add_box(bm, 0.98, 1.06, l1.y - 0.03, l1.y + 0.03, l1.z, l1.z + 0.06, 1)
    o = new_obj('push_pole', bm, [WOOD, ALU]); finish(o)
    stern_light(-0.95, L - 0.2, 0.9); bow_eye()
X_KITS = {'speedboat': x_speedboat, 'offshore': x_offshore, 'jetski': x_jetski, 'gunboat': x_gunboat, 'airboat': x_airboat}

def build_kit(): KITS[BP['kit']](); X_KITS[BP['kit']]()
VID = BP['vehicle']
def clean_mesh():
    """v2: clean every part before export (Perceptifx PFX-M01): drop zero-area faces, beauty-triangulate caps and transoms,
    and split edges longer than 0.35 m so no long thin sliver triangles remain. The shape does not change (splits lie on the
    existing edges); sharp edges are re-marked with each part's own angle."""
    for o in PARTS.values():
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5)
        for _ in range(6):
            bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
            def thin(f):
                e = max(x.calc_length() for x in f.edges); return f.calc_area() / max(e * e, 1e-12) < 0.05
            long_ = [e for e in bm.edges if e.calc_length() > 0.35 and any(thin(f) for f in e.link_faces)]
            if not long_: break
            bmesh.ops.subdivide_edges(bm, edges=long_, cuts=max(1, min(8, int(max(e.calc_length() for e in long_) / 0.35))), use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6)
        for f in bm.faces: f.smooth = True
        bm.to_mesh(o.data); bm.free(); o.data.set_sharp_from_angle(angle=math.radians(o.get('sharp_deg', 40)))
STEPS = [build_hull, build_common, build_kit, clean_mesh]
for fn in STEPS: fn()
root = bpy.data.objects.new(VID, None); COLL.objects.link(root)
for o in PARTS.values(): o.parent = root
bpy.context.scene['birco'] = json.dumps({'vehicle': VID, 'blueprint': BP['schema'], 'parts': sorted(PARTS)})
tris = {}
for n, o in PARTS.items(): o.data.calc_loop_triangles(); tris[n] = len(o.data.loop_triangles)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True, export_materials='EXPORT')
mn = Vector((1e9, 1e9, 1e9)); mx = -mn
for o in PARTS.values():
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
wheel_tris = sum(v for k, v in tris.items() if k.startswith('wheel_'))
print('REPORT', json.dumps({'parts': len(PARTS), 'tris_total': sum(tris.values()), 'tris_body_parts': sum(tris.values()) - wheel_tris, 'tris': tris,
                            'size_m': {'L': round(mx.y - mn.y, 3), 'W': round(mx.x - mn.x, 3), 'H': round(mx.z - mn.z, 3)}}))
