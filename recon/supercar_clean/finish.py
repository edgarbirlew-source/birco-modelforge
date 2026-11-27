# v11 finish: same mesh/shape/colour as v10; flat clean paint, flat satin trim + white headlamp DRLs, clean tinted glass,
# island/border tidy, light Taubin smoothing (capped) and smooth normals. usage: python3 finish.py in.glb out.glb
import sys, math, bpy, bmesh, numpy as np
a = sys.argv[1:]; IN, OUT = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
o = next(x for x in bpy.data.objects if x.type == 'MESH' and x.name.startswith('q_body'))
me = o.data; S = o.matrix_world.to_scale()[0]
mats = [m.name for m in me.materials]; MI = {n: i for i, n in enumerate(mats)}
print(mats, 'scale', S)
def img(m):
    return next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'), None)
def facecol(matname):
    im = img(me.materials[MI[matname]]); W, H = im.size
    px = np.array(im.pixels[:], np.float32).reshape(H, W, 4)
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    ls = np.zeros(len(me.polygons), int); me.polygons.foreach_get('loop_start', ls)
    fu = (uv[ls] + uv[ls + 1] + uv[ls + 2]) / 3
    x = np.clip((fu[:, 0] % 1) * W, 0, W - 1).astype(int); y = np.clip((fu[:, 1] % 1) * H, 0, H - 1).astype(int)
    return px[y, x, :3]
mi = np.zeros(len(me.polygons), int); me.polygons.foreach_get('material_index', mi)
pc = facecol('paint_body'); pp = pc[mi == MI['paint_body']]; yy = pp @ [0.2126, 0.7152, 0.0722]; blue = np.median(pp[(yy > np.percentile(yy, 20)) & (yy < np.percentile(yy, 45))], axis=0); blue = np.where(blue <= 0.04045, blue / 12.92, ((blue + 0.055) / 1.055) ** 2.4); print('paint median (linear)', blue)
tc = facecol('trim_restored'); sc_ = facecol('satin_trim')
Yt = np.where(mi == MI['trim_restored'], tc @ [0.2126, 0.7152, 0.0722], sc_ @ [0.2126, 0.7152, 0.0722])
cen = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
area = np.zeros(len(me.polygons)); me.polygons.foreach_get('area', area); area *= S * S
# classes: 0 paint, 1 trim, 2 glass, 3 tail lamp, 4 head lamp
cls = np.select([mi == MI['paint_body'], mi == MI['glass'], mi == MI['light_tail']], [0, 2, 3], 1)
# headlamp DRLs: bright trim texels in the front third (gltf +Z forward after import is blender -Y? decide by tail lamps)
ty = cen[mi == MI['light_tail'], 1].mean(); front = (cen[:, 1] * np.sign(-ty)) > (abs(ty) * 0.45)
print('tail y', ty)
MW = np.array(o.matrix_world); Wc = cen @ MW[:3, :3].T + MW[:3, 3]
hl = (cls == 1) & (Wc[:, 1] > 1.55) & (Yt > 0.6) & (Wc[:, 2] > 0.45) & (Wc[:, 2] < 0.85)
# wheel-arch lips are body colour on this design: ragged black lip faces around the arches go back to paint
for wy, wz in ((1.266, 0.39), (-1.437, 0.39)):
    r_ = np.hypot(Wc[:, 1] - wy, Wc[:, 2] - wz); lip = (cls == 1) & (np.abs(Wc[:, 0]) > 0.78) & (r_ > 0.36) & (r_ < 0.62) & (Wc[:, 2] > 0.25)
    cls[lip] = 0; print('arch lip to paint', lip.sum())
cls[hl] = 4; print('headlamp faces', hl.sum())
# welded adjacency
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
nf = len(bm.faces); assert nf == len(cls)
E = [(e.link_faces[0].index, e.link_faces[1].index) for e in bm.edges if len(e.link_faces) == 2]
E = np.array(E); 
def comps(lbl, c):
    # union-find over faces with label c
    par = np.arange(nf)
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for u, v in E:
        if lbl[u] == c and lbl[v] == c:
            ru, rv = f(u), f(v)
            if ru != rv: par[ru] = rv
    r = np.array([f(i) for i in range(nf)]); return r
def neighbour_major(lbl, faces):
    out = {}
    for u, v in E:
        for p, q in ((u, v), (v, u)):
            if p in faces and lbl[q] != lbl[p]: out.setdefault(p, {}).setdefault(lbl[q], 0); out[p][lbl[q]] += area[q]
    return out
# 1) island removal: small paint islands inside trim and small trim islands inside paint flip to the surrounding class
for c, lim in ((0, 0.004), (1, 0.0025), (2, 0.002), (4, 0.002)):
    r = comps(cls, c); ids = np.where(cls == c)[0]
    tot = {}; 
    for i in ids: tot[r[i]] = tot.get(r[i], 0) + area[i]
    small = set(int(i) for i in ids if tot[r[i]] < lim)
    nm = neighbour_major(cls, small)
    # flip whole components by the component's dominant neighbour
    comp_n = {}
    for i, d in nm.items():
        for k, w in d.items():
            comp_n.setdefault(r[i], {}).setdefault(k, 0); comp_n[r[i]][k] += w
    nflip = 0
    for i in small:
        d = comp_n.get(r[i])
        if d: cls[i] = max(d, key=d.get); nflip += 1
    print('class', c, 'islands under', lim, 'm2 flipped faces', nflip)
# 2) border tidy (paint vs trim only): area-weighted majority, 4 rounds
adj = [[] for _ in range(nf)]
for u, v in E: adj[u].append(v); adj[v].append(u)
for r_ in range(6):
    new = cls.copy(); ch = 0
    for i in np.where(cls <= 2)[0]:
        w = np.zeros(3); w[cls[i]] += area[i]
        for j in adj[i]:
            if cls[j] <= 2: w[cls[j]] += area[j]
        nv = int(np.argmax(w)) if w.max() > w[cls[i]] * 1.0001 else cls[i]
        if nv != cls[i]: new[i] = nv; ch += 1
    cls = new; print('tidy', r_, ch)
# 3) Taubin smoothing on paint & glass interiors, borders pinned, capped
V = np.array([v.co[:] for v in bm.verts]); nv_ = len(V)
vcls = [set() for _ in range(nv_)]
for f in bm.faces:
    for v in f.verts: vcls[v.index].add(int(cls[f.index]))
pin = np.array([len(s) > 1 or s.issubset({1, 3, 4}) for s in vcls])
for e in bm.edges:
    if len(e.link_faces) != 2:
        for v in e.verts: pin[v.index] = True
ev = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges])
deg = np.bincount(ev.ravel(), minlength=nv_).astype(float); deg[deg == 0] = 1
X = V.copy(); CAP = 0.008 / S
for it in range(12):
    for lam in (0.5, -0.53):
        L = np.zeros_like(X); np.add.at(L, ev[:, 0], X[ev[:, 1]]); np.add.at(L, ev[:, 1], X[ev[:, 0]])
        D = L / deg[:, None] - X; D[pin] = 0; X = X + lam * D
d = X - V; n = np.linalg.norm(d, axis=1); k = n > CAP; d[k] *= (CAP / n[k])[:, None]; X = V + d
print('moved verts', (~pin).sum(), 'mean mm', round(np.linalg.norm(d, axis=1)[~pin].mean() * S * 1000, 2), 'max mm', round(np.linalg.norm(d, axis=1).max() * S * 1000, 2))
for v in bm.verts: v.co = X[v.index]
exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'cut.py')).read())
me.clear_geometry(); bm.to_mesh(me); bm.free()
# materials
def mk(name, col, met, rough, alpha=1.0, coat=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = rough
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 1.0
    return m
paint = mk('paint_body', tuple(blue), 0.45, 0.30, coat=0.5)  # untextured: no paintHue extras, so the game and the paint shop repaint the whole material
trim = mk('satin_trim', (0.035, 0.036, 0.04), 0.1, 0.5)
glass = mk('glass', (0.02, 0.025, 0.035), 0.0, 0.04, alpha=0.92)
tail = me.materials[MI['light_tail']]
head = mk('light_head', (0.62, 0.66, 0.72), 0.0, 0.15, emit=(0.25, 0.27, 0.3))
me.materials.clear()
for m in (paint, trim, glass, tail, head): me.materials.append(m)
me.polygons.foreach_set('material_index', cls.astype(np.int32)); me.update()
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(45))
for m in list(bpy.data.materials):
    if m.users == 0: bpy.data.materials.remove(m)
for n in ('paint_body', 'satin_trim', 'glass'):
    for m in bpy.data.materials:
        if m.name.startswith(n + '.'): m.name = n
print({n: int((cls == i).sum()) for i, n in enumerate(['paint', 'trim', 'glass', 'tail', 'head'])})
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92, export_animations=False, export_extras=True)
