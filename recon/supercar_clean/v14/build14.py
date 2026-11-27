# Supercar v12: clean closed body skin (skin.py: winding-number + SDF rebuild of the original scan, decimated, classes from v11)
# + smooth class borders + clean procedural wheels/tyres sized to the original wheels + blue calipers. Same car as v8-v11.
# usage: python3 build12.py skin.npz out.glb
import sys, os, math, bpy, bmesh, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.environ.get('MFGEOM', HERE))
from mfgeom import lathe, xf, rotm, tube, merge, mirror_x
a = sys.argv[1:]; IN, OUT = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
d = np.load(IN); Vg, F, cls = d['V'], d['F'][:, ::-1].copy(), d['cls'].copy()      # marching cubes gave inward faces
V = np.c_[Vg[:, 0], -Vg[:, 2], Vg[:, 1]]                     # glTF Y-up -> Blender Z-up (nose +Y)
me = bpy.data.meshes.new('q_body'); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
ob = bpy.data.objects.new('q_body', me); root = bpy.data.objects.new('supercar', None)
bpy.context.scene.collection.objects.link(root); bpy.context.scene.collection.objects.link(ob); ob.parent = root
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
nf = len(bm.faces); area = np.array([f.calc_area() for f in bm.faces])
E = np.array([(e.link_faces[0].index, e.link_faces[1].index) for e in bm.edges if len(e.link_faces) == 2])
adj = [[] for _ in range(nf)]
for u, v in E: adj[u].append(v); adj[v].append(u)
def comps(c):
    par = np.arange(nf)
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for u, v in E:
        if cls[u] == c and cls[v] == c:
            ru, rv = f(u), f(v)
            if ru != rv: par[ru] = rv
    return np.array([f(i) for i in range(nf)])
for c, lim in ((0, 0.010), (1, 0.008), (2, 0.004), (3, 0.002), (4, 0.002)):
    r = comps(c); ids = np.where(cls == c)[0]; tot = {}
    for i in ids: tot[r[i]] = tot.get(r[i], 0) + area[i]
    small = [int(i) for i in ids if tot[r[i]] < lim]; sm = set(small); cn = {}
    for i in small:
        for j in adj[i]:
            if j not in sm: cn.setdefault(r[i], {}).setdefault(cls[j], 0); cn[r[i]][cls[j]] += area[j]
    for i in small:
        if r[i] in cn: cls[i] = max(cn[r[i]], key=cn[r[i]].get)
    print('class', c, 'island faces flipped', len(small))
for r_ in range(6):
    new = cls.copy(); ch = 0
    for i in np.where(cls <= 2)[0]:
        w = np.zeros(3); w[cls[i]] += area[i]
        for j in adj[i]:
            if cls[j] <= 2: w[cls[j]] += area[j]
        nv = int(np.argmax(w)) if w.max() > w[cls[i]] * 1.0001 else cls[i]
        if nv != cls[i]: new[i] = nv; ch += 1
    cls = new
print('tidy done', np.bincount(cls, minlength=5))
ev = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges]); deg = np.bincount(ev.ravel(), minlength=len(bm.verts)).astype(float); deg[deg == 0] = 1
# v14: glass areas get a heavy local smoothing so the panes are perfectly smooth (no scan waves in reflections)
gv = np.zeros(len(bm.verts), bool); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
for fi in np.where(cls == 2)[0]:
    for v in bm.faces[int(fi)].verts: gv[v.index] = True
nb_ = [[] for _ in range(len(bm.verts))]
for a_, b_ in ev: nb_[a_].append(b_); nb_[b_].append(a_)
Pg = np.array([v.co[:] for v in bm.verts])
nv_ = np.zeros(len(bm.verts), bool)
for fi in np.where(cls != 2)[0]:
    for v in bm.faces[int(fi)].verts: nv_[v.index] = True
gv &= ~nv_
for _ in range(3):                                            # stay 3 rings away from the glass edge
    gv = gv & np.array([all(gv[j] for j in nb_[i]) if gv[i] else False for i in range(len(gv))])
gi = np.where(gv)[0]
for _ in range(int(os.environ.get('GLASS_SMOOTH', '40'))):
    Pg[gi] = 0.5 * Pg[gi] + 0.5 * np.array([Pg[nb_[i]].mean(0) for i in gi])
for i in gi: bm.verts[int(i)].co = Pg[i]
exec(open(os.path.join(HERE, 'cut13.py')).read())
exec(open(os.path.join(HERE, 'trim13.py')).read())
me.clear_geometry(); bm.to_mesh(me); bm.free()
def mk(name, col, met, rough, alpha=1.0, coat=0.0, emit=None, es=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = rough
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m
BLUE = (0.01680737, 0.07036011, 0.41788515)                     # v10/v11 paint blue (linear)
M = [mk('paint_body', BLUE, 0.45, 0.30, coat=0.5), mk('satin_trim', (0.035, 0.036, 0.04), 0.1, 0.5),
     mk('glass', (0.015, 0.02, 0.03), 0.0, 0.03, coat=1.0), mk('light_tail', (0.75, 0.02, 0.02), 0.0, 0.2, emit=(0.8, 0.02, 0.02), es=0.6),
     mk('light_head', (0.62, 0.66, 0.72), 0.0, 0.15, emit=(0.25, 0.27, 0.3))]
for m in M: me.materials.append(m)
me.polygons.foreach_set('material_index', cls.astype(np.int32)); me.update()
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40)); ob.select_set(False)
print('body faces', len(me.polygons), {m.name: int((cls == i).sum()) for i, m in enumerate(M)})
# ---------------------------------------------------------------- wheels (original centres, radius and width)
WHEELS = {'front_l': (-0.876, 1.269, 0.397), 'front_r': (0.876, 1.269, 0.397), 'rear_l': (-0.875, -1.437, 0.392), 'rear_r': (0.875, -1.437, 0.392)}  # centres of the original wheel meshes
R_ = {'front': 0.394, 'rear': 0.390}; W_ = 0.345; RIM = 0.60
mt_rim = mk('satin_wheel', (0.025, 0.025, 0.028), 0.6, 0.35); mt_tyre = mk('rubber_tyre', (0.022, 0.022, 0.024), 0.0, 0.85)
mt_cal = mk('caliper_blue', (0.02, 0.12, 0.65), 0.2, 0.35); mt_disc = mk('brake_disc', (0.10, 0.10, 0.11), 0.7, 0.45)
def wheel(side, R, W):
    rr = RIM / 2; seg = 64; prof = []
    for t in np.linspace(0, 1, 6): prof.append((rr + 0.008 + (R - 0.028 - rr - 0.008) * t, W / 2 * (0.90 + 0.08 * math.sin(t * math.pi * 0.85))))
    for q in np.linspace(0, math.pi / 2, 6)[1:]: prof.append((R - 0.028 + 0.028 * math.sin(q), W / 2 - 0.028 + 0.028 * math.cos(q)))
    for x in np.linspace(W / 2 - 0.028, -(W / 2 - 0.028), 10): prof.append((R, x))
    for q in np.linspace(0, math.pi / 2, 6)[1:]: prof.append((R - 0.028 + 0.028 * math.cos(q), -(W / 2 - 0.028) - 0.028 * math.sin(q)))
    for t in np.linspace(0, 1, 6)[1:]: prof.append((R - 0.028 - (R - 0.028 - rr - 0.008) * t, -W / 2 * (0.90 + 0.08 * math.sin((1 - t) * math.pi * 0.85))))
    tyre = lathe(prof, seg, 'x'); f = W / 2 * 0.70
    barrel = lathe([(rr - 0.02, -W / 2 * 0.88), (rr + 0.008, -W / 2 * 0.88), (rr + 0.008, -W / 2 * 0.80), (rr - 0.004, -W / 2 * 0.72),
                    (rr - 0.004, W / 2 * 0.74), (rr + 0.010, W / 2 * 0.86), (rr + 0.006, W / 2 * 0.92), (rr - 0.012, W / 2 * 0.90),
                    (rr - 0.030, f - 0.01), (rr - 0.030, -W / 2 * 0.3), (0.0, -W / 2 * 0.3)], seg, 'x')
    spokes = []
    for k in range(10):
        ang = k * 2 * math.pi / 10
        path = [(f + 0.012, 0.0, 0.075), (f + 0.010, 0.020, (rr - 0.03) * 0.55), (f - 0.004, 0.040, rr - 0.03)]
        Vs, Fs = tube(path, np.array([0.022, 0.019, 0.016]), 8); spokes.append((xf(Vs, rotm('X', ang)), Fs))
    hub = lathe([(0.0, f + 0.030), (0.045, f + 0.028), (0.080, f + 0.012), (0.085, f - 0.004), (0.0, f - 0.004)], 32, 'x')
    nut = lathe([(0.0, f + 0.058), (0.028, f + 0.056), (0.034, f + 0.030), (0.0, f + 0.030)], 6, 'x')
    rim = merge(barrel, *spokes, hub, nut)
    if side < 0: tyre, rim = mirror_x(*tyre), mirror_x(*rim)
    return tyre, rim
def mesh_obj(name, VF, mat, parent=None, loc=(0, 0, 0)):
    Vv, Ff = VF; m = bpy.data.meshes.new(name); m.from_pydata(np.asarray(Vv).tolist(), [], [list(x) for x in Ff]); m.update(); m.materials.append(mat)
    for p in m.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = loc
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35)); o.select_set(False)
    return o
for k, (x, y, z) in WHEELS.items():
    side = 1 if x > 0 else -1; R = R_[k.split('_')[0]]
    e = bpy.data.objects.new('wheel_' + k, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = (x, y, z)
    ty, rm = wheel(side, R, W_)
    t_ = mesh_obj('tyre_' + k, ty, mt_tyre, e); r_ = mesh_obj('rim_' + k, rm, mt_rim, e)
    # brake disc + caliper are body parts (they must not spin)
    disc = lathe([(RIM / 2 - 0.06, -0.012), (0.12, -0.012), (0.12, 0.012), (RIM / 2 - 0.06, 0.012)], 48, 'x')
    mesh_obj('disc_' + k, (xf(disc[0], None, (x + side * (W_ / 2 * 0.70 - 0.09), y, z)), disc[1]), mt_disc, root)
    aa = np.linspace(math.radians(110), math.radians(170), 10) if y > 0 else np.linspace(math.radians(10), math.radians(70), 10)
    ring = np.c_[np.full(len(aa), x + side * (W_ / 2 * 0.70 - 0.06)), y + (RIM / 2 - 0.085) * np.cos(aa), z + (RIM / 2 - 0.085) * np.sin(aa)]
    mesh_obj('caliper_' + k, tube(ring, 0.036, 10), mt_cal, root)
exec(open(os.path.join(HERE, 'trim13b.py')).read())
exec(open(os.path.join(HERE, 'parts14.py')).read())
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_extras=True)
print('wrote', OUT)
