# Stage 2 (Blender): photo-mesh body (stage1p npz) + kit wheels from the builder car -> game GLB with named parts
# usage: python3 stage2.py parts.npz wheels.json kit.glb out.glb --wb=2.723 --tyre_f=0.327,0.245 --tyre_r=0.3455,0.305 --body_tris=150000 --root=name
import sys, json, math, numpy as np, colorsys
import bpy, bmesh
A = sys.argv[1:]; NPZ, WJ, KIT, OUT = A[:4]
opt = {a.split('=')[0][2:]: a.split('=')[1] for a in A[4:] if a.startswith('--')}
WB = float(opt.get('wb', 0)); BODY_TRIS = int(opt.get('body_tris', 150000)); ROOT = opt.get('root', 'car')
tf_ = [float(x) for x in opt['tyre_f'].split(',')]; tr_ = [float(x) for x in opt['tyre_r'].split(',')]
d = np.load(NPZ); wh = json.load(open(WJ))['wheels']
names = sorted({k.split('__')[0] for k in d.files})
# z remap so the wheelbase matches the spec (overhangs scaled to keep overall length)
zf = np.mean([wh[k]['centre'][2] for k in wh if 'front' in k]); zr = np.mean([wh[k]['centre'][2] for k in wh if 'rear' in k])
allz = np.concatenate([d[f'{n}__v'][:, 2] for n in names]); z0, z1 = allz.min(), allz.max()
if WB:
    Ltot = z1 - z0; oh = Ltot - WB; ohm = (zf - z0) + (z1 - zr)
    nf = z0 + (zf - z0) * oh / ohm; nr = nf + WB
    def remap(z): return np.interp(z, [z0, zf, zr, z1], [z0, nf, nr, z1])
else:
    remap = lambda z: z; nf, nr = zf, zr
GLASS = ('windshield', 'side_glass', 'rear_window'); HEAD = ('headlamp',); TAIL = ('tail_lamp',); INT = ('interior',)
_allc = np.vstack([d[k] for k in d.files if k.endswith('__c')])[::5]
_hsv = np.array([colorsys.rgb_to_hsv(*c) for c in _allc]); _sat = _hsv[(_hsv[:, 1] > 0.35) & (_hsv[:, 2] > 0.2)]
_hist = np.histogram(_sat[:, 0], bins=36, range=(0, 1))[0]; PH = (np.argmax(_hist) + 0.5) / 36
print('paint hue', round(PH, 3))
def is_paint(hsv):
    dh = np.abs(hsv[:, 0] - PH); dh = np.minimum(dh, 1 - dh)
    return (hsv[:, 1] > 0.3) & (dh < 0.07) & (hsv[:, 2] > 0.12)
def cls_for(n, col):
    hsv = np.array([colorsys.rgb_to_hsv(*c) for c in col]) if col is not None else None
    out = np.full(len(col) if col is not None else 0, 'paint_body', dtype=object)
    if hsv is None: return None
    red = is_paint(hsv); dark = (hsv[:, 2] < 0.2) & ~red
    out[dark] = 'satin_black'
    if n.startswith(GLASS): out[~red] = 'glass'
    elif n.startswith(HEAD): out[~red] = 'lamp_head_lens'
    elif n.startswith(TAIL): out[~red] = 'light_tail'
    elif n.startswith(INT): out[:] = 'interior_black'
    elif n.startswith(('grille', 'underbody', 'trim_')): out[~red] = 'satin_black'
    return out
# gather faces per material class
V = []; F = []; C = []; off = 0
for n in names:
    v = d[f'{n}__v'].copy(); f = d[f'{n}__f']; col = d[f'{n}__c'] if f'{n}__c' in d.files else None
    v[:, 2] = remap(v[:, 2])
    c = cls_for(n, col) if col is not None else np.full(len(f), 'paint_body', dtype=object)
    V.append(v); F.append(f + off); C.append(c); off += len(v)
V = np.vstack(V); F = np.vstack(F); C = np.concatenate(C)
# smooth the class field: majority vote over edge neighbours (removes speckle from texture noise)
import collections
def adjacency(F):
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
    key = e[:, 0].astype(np.int64) * (F.max() + 1) + e[:, 1]; o = np.argsort(key); k = key[o]; same = k[1:] == k[:-1]
    return np.stack([fid[o][:-1][same], fid[o][1:][same]], 1)
# weld coincident vertices first so neighbours across part seams count
q = np.round(V / 1e-4).astype(np.int64); _, uid = np.unique(q, axis=0, return_inverse=True); Fw = uid.reshape(-1)[F]
adj = adjacency(Fw)
labs = sorted(set(C)); li = {l: i for i, l in enumerate(labs)}; L = np.array([li[c] for c in C])
for it in range(int(opt.get('smooth', 4))):
    cnt = np.zeros((len(F), len(labs))); np.add.at(cnt, (adj[:, 0], L[adj[:, 1]]), 1); np.add.at(cnt, (adj[:, 1], L[adj[:, 0]]), 1)
    cnt[np.arange(len(F)), L] += 1.5
    L = cnt.argmax(1)
C = np.array([labs[i] for i in L], dtype=object)
print('classes', {k: int((C == k).sum()) for k in set(C)})
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=KIT)
keep = {o for o in bpy.data.objects if o.name.startswith('wheel_')}
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o)
mats = {m.name: m for m in bpy.data.materials}
root = bpy.data.objects.new(ROOT, None); bpy.context.scene.collection.objects.link(root)
# glTF (x, y, z) -> Blender (x, -z, y)
def to_bl(v): return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
VB = to_bl(V)
for mname in sorted(set(C)):
    sel = np.where(C == mname)[0]
    if not len(sel): continue
    fs = F[sel]; used, inv = np.unique(fs, return_inverse=True)
    me = bpy.data.meshes.new(f'body_{mname}'); me.from_pydata(VB[used].tolist(), [], inv.reshape(-1, 3).tolist()); me.update()
    ob = bpy.data.objects.new({'paint_body': 'body_shell', 'satin_black': 'trim_black', 'glass': 'glass', 'lamp_head_lens': 'lamp_head', 'light_tail': 'lamp_tail', 'interior_black': 'interior'}.get(mname, mname), me)
    bpy.context.scene.collection.objects.link(ob); ob.parent = root
    me.materials.append(mats.get(mname) or bpy.data.materials.new(mname))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
    for c in ca.data: c.color = (1, 1, 1, 1)
    n0 = len(me.polygons); share = n0 / len(F); target = max(200, int(BODY_TRIS * share))
    if n0 > target:
        md = ob.modifiers.new('dec', 'DECIMATE'); md.ratio = target / n0
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='dec')
    print(ob.name, n0, '->', len(ob.data.polygons))
# wheels: outer face flush with the measured tyre outer edge, centre height = tyre radius, z from the remapped axle
for o in keep:
    front = 'front' in o.name; side = -1 if o.name.endswith('_l') else 1
    R, Wt = tf_ if front else tr_
    key = [k for k in wh if ('front' in k) == front and (k.endswith('left') == (side < 0))][0]
    xo = wh[key]['x_out']; zc = nf if front else nr
    o.parent = root
    o.location = (side * (xo - Wt / 2), -zc, R)
    print(o.name, tuple(round(x, 3) for x in o.location))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True)
tris = sum(len(o.data.loop_triangles) if (o.data.calc_loop_triangles() or True) else 0 for o in bpy.data.objects if o.type == 'MESH')
print('TRIS', tris)
