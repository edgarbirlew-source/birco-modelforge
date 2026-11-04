# usage: python paint_pbr.py TEXTURED.glb ALIGNED_LABELLED.glb FACE_LABELS.npy PARTS.json OUT.glb PREVIEW_PREFIX
# Adds physically based finishes to a Hunyuan-textured GLB without touching geometry or the colour texture:
#   one ORM-style texture: R = clearcoat mask, G = roughness, B = metalness (glTF + KHR_materials_clearcoat),
#   smooth vertex normals. Texel classes come from the part labels (nearest labelled face) and the colour texture.
import os, sys, json, struct, io, numpy as np, trimesh
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from scipy import ndimage
src, alg, flp, pjp, out, prev = sys.argv[1:7]
b = open(src, 'rb').read()
L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L]); B0 = 20 + L + 8
BL = struct.unpack('<I', b[20 + L:24 + L])[0]; binb = bytearray(b[B0:B0 + BL])
def acc(i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(binb[o:o + a['count'] * n * np.dtype(dt).itemsize]), dt).reshape(-1, n) if n > 1 else np.frombuffer(bytes(binb[o:o + a['count'] * 4]), dt)
prim = j['meshes'][0]['primitives'][0]
P = acc(prim['attributes']['POSITION']).astype(np.float64); UV = acc(prim['attributes']['TEXCOORD_0']); F = acc(prim['indices']).reshape(-1, 3)
M = np.array(j['nodes'][1]['matrix']).reshape(4, 4).T
Pw = P @ M[:3, :3].T + M[:3, 3]
# labels: nearest face centre of the labelled (aligned) mesh
sc = trimesh.load(alg, force='mesh', process=False)
names = sorted(json.load(open(pjp))['parts']); fl = np.load(flp)
assert len(fl) == len(sc.faces), (len(fl), len(sc.faces))
d, k = cKDTree(sc.triangles_center).query(Pw[F].mean(1)); lab = fl[k]
print('label match median cm', round(float(np.median(d)) * 100, 2))
# colour texture
im = j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
bv = j['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0)
C = np.asarray(Image.open(io.BytesIO(bytes(binb[o:o + bv['byteLength']]))).convert('RGB')).astype(np.int16); N = C.shape[0]
# optional 7th argument: a texture (same UV layout) to classify finishes from, e.g. the generated texture when the colours
# come from projected reference views whose windows carry baked reflections
CC = np.asarray(Image.open(sys.argv[7]).convert('RGB')).astype(np.int16) if len(sys.argv) > 7 else C
# rasterise part labels into UV space (255 = empty), then fill empty texels from nearest labelled texel
lm = Image.new('L', (N, N), 255); dr = ImageDraw.Draw(lm)
uvp = np.c_[UV[:, 0] * N, UV[:, 1] * N]
for f, l in zip(F, lab): dr.polygon([tuple(uvp[v]) for v in f], fill=int(l))
lm = np.asarray(lm).copy(); empty = lm == 255
_, (iy, ix) = ndimage.distance_transform_edt(empty, return_indices=True); lm = lm[iy, ix]
nm = {i: n for i, n in enumerate(names)}
pn = np.array([n.split('_')[0] if not n.startswith(('door', 'step', 'front', 'rear', 'camper')) else '_'.join(n.split('_')[:2]) for n in names], object); part = pn[lm]
r, g, bb = CC[..., 0], CC[..., 1], CC[..., 2]; lum = (r + g + bb) / 3; sat = CC.max(-1) - CC.min(-1)
cls = np.full(lm.shape, 'paint', object)
trim = np.isin(part, ['grille', 'front_bumper', 'rear_bumper', 'step_bar'])
cls[trim] = 'trim'
wheel = part == 'wheel'; cls[wheel] = 'rubber'
glassy = (bb - r > 10) & (g - r > 4) & (lum > 35) & (lum < 150) & np.isin(part, ['cab', 'door_front', 'door_rear', 'camper_shell', 'hood', 'bed'])
cls[glassy] = 'glass'
# chrome only on parts that carry bright metal (rims, bumpers, grille, mirrors, steps, lamps): elsewhere a bright grey
# texel is a baked sky reflection on paint
cls[(lum > 150) & (sat < 45) & np.isin(part, ['wheel', 'front_bumper', 'rear_bumper', 'grille', 'mirror', 'step_bar', 'headlight'])] = 'chrome'
cls[(r > 140) & (r - bb > 70)] = 'lens'
cls[np.isin(part, ['headlight']) & (lum > 90)] = 'lens'
# open the masks a little so single noisy texels don't flicker between finishes
for c in ['glass', 'chrome', 'lens']:
    m = cls == c; m2 = ndimage.binary_opening(m, iterations=1)
    cls[m & ~m2] = 'paint' if c == 'glass' else cls[m & ~m2]
PAINT_DARKEN = 0.5
FIN = {  # clearcoat, roughness, metalness
    'paint': (1.0, 0.3, 0.35),   # black paint, light metallic flake, under clearcoat
    'trim': (0.0, 0.55, 0.0),     # textured black plastic / powder coat
    'rubber': (0.0, 0.92, 0.0),
    'glass': (1.0, 0.04, 0.0),
    'chrome': (0.0, 0.12, 1.0),
    'lens': (1.0, 0.08, 0.0)}
ORM = np.zeros((N, N, 3), np.uint8)
for c, (cc, ro, me) in FIN.items():
    m = cls == c; ORM[m] = (int(cc * 255), int(ro * 255), int(me * 255))
    print(c, round(float(m.mean()) * 100, 1), '% of texture')
prevc = {'paint': (40, 40, 60), 'trim': (120, 90, 40), 'rubber': (10, 10, 10), 'glass': (60, 160, 200), 'chrome': (230, 230, 230), 'lens': (240, 90, 20)}
pv = np.zeros((N, N, 3), np.uint8)
for c, col in prevc.items(): pv[cls == c] = col
Image.fromarray(pv).resize((1024, 1024)).save(prev + '_classes.png')
# smooth normals, averaged across UV seams by position
key = np.round(P, 6); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
vn = np.zeros((inv.max() + 1, 3)); np.add.at(vn, inv[F].ravel(), np.repeat(fn, 3, 0))
vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
# Bilateral normal smoothing (env NORMAL_SMOOTH passes, default 0): averages each normal with its neighbours that
# face within ~35 degrees, so small surface ripples stop breaking up reflections while creases and panel edges stay.
for _ in range(int(os.environ.get('NORMAL_SMOOTH', '0'))):
    ei = np.r_[inv[F][:, [0, 1]], inv[F][:, [1, 2]], inv[F][:, [2, 0]]]
    w = ((vn[ei[:, 0]] * vn[ei[:, 1]]).sum(1) > 0.82).astype(float)
    acc_ = vn.copy()
    np.add.at(acc_, ei[:, 0], vn[ei[:, 1]] * w[:, None]); np.add.at(acc_, ei[:, 1], vn[ei[:, 0]] * w[:, None])
    vn = acc_ / (np.linalg.norm(acc_, axis=1, keepdims=True) + 1e-12)
Nn = vn[inv].astype(np.float32)
# Faces are split into three materials: paint (colour and finish picked in the viewer), glass (one clean tinted
# glass material) and everything else (the textured material). A face's class is a vote over seven points of its
# UV triangle, then smoothed over neighbouring faces on the mesh, then islands under ISLAND faces are absorbed by
# their surroundings. Deciding per texel gave ragged edges and speckles that showed through light paint colours.
uvp_f = uvp[F]                                                                   # (F, 3, 2) texel coords
BARY = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3, 1 / 3, 1 / 3]])
pts = np.einsum('kj,fjc->fkc', BARY * .8 + .2 / 3, uvp_f)                         # pulled 20% toward the centre
px = np.clip(pts[..., 0].astype(int), 0, N - 1); py = np.clip(pts[..., 1].astype(int), 0, N - 1)
fcls = cls[py, px]                                                               # (F, 7)
score = {c: (fcls == c).mean(1) for c in ('paint', 'glass')}
# The windshield is hard to tell from black paint by colour, so it is also found by shape: cab faces above the
# hood line that face forward and up (G3 frame: y up, front toward -z).
# Optional reference assembly (env GLASS_REF, e.g. G3): side faces inside the outline of the reference's door glass,
# seen from the side, are glass whatever their colour (the outline is matched in height and length only, so a
# window that sits a few cm in or out still counts). Generators bake sky reflections into windows and paint alike.
if os.environ.get('GLASS_REF'):
    from PIL import ImageDraw as _D
    ref = trimesh.load(os.environ['GLASS_REF'])
    fnr = np.cross(Pw[F[:, 1]] - Pw[F[:, 0]], Pw[F[:, 2]] - Pw[F[:, 0]]); fnr /= np.linalg.norm(fnr, axis=1, keepdims=True) + 1e-12
    cw = Pw[F].mean(1); on = np.zeros(len(F), bool); RES = 0.01
    flum = CC[py, px].astype(float).mean(-1).mean(1)                 # face brightness: mean over its seven sample texels
    for nn in ref.graph.nodes_geometry:
        T_, gname = ref.graph[nn]
        if 'door_glass' not in nn and 'door_glass' not in gname:
            continue
        mm = ref.geometry[gname].copy(); mm.apply_transform(T_)
        lo2 = mm.vertices[:, [2, 1]].min(0) - 0.05; hi2 = mm.vertices[:, [2, 1]].max(0) + 0.05
        W_, H_ = np.ceil((hi2 - lo2) / RES).astype(int) + 1
        im_ = Image.new('L', (int(W_), int(H_)), 0); dr_ = _D.Draw(im_)
        for t in mm.vertices[mm.faces][:, :, [2, 1]]:
            dr_.polygon([tuple((q - lo2) / RES) for q in t], fill=255)
        m0 = np.asarray(im_) > 0
        core = ndimage.binary_erosion(m0, iterations=2)          # 2 cm inside the reference outline: glass
        wide = ndimage.binary_dilation(m0, iterations=5)         # up to 5 cm outside it: glass if brighter than the paint
        side = np.sign(mm.vertices[:, 0].mean())
        q = ((cw[:, [2, 1]] - lo2) / RES).astype(int); ok = (q[:, 0] >= 0) & (q[:, 0] < W_) & (q[:, 1] >= 0) & (q[:, 1] < H_)
        sel = (np.sign(cw[:, 0]) == side) & (fnr[:, 0] * side > 0.5)
        hc = np.zeros(len(F), bool); hc[ok] = core[q[ok, 1], q[ok, 0]]
        hw = np.zeros(len(F), bool); hw[ok] = wide[q[ok, 1], q[ok, 0]]
        below = sel & ~hw & (cw[:, 1] < cw[hc & sel, 1].min() if (hc & sel).any() else False) & (np.abs(cw[:, 2] - cw[hc & sel, 2].mean()) < 0.5 if (hc & sel).any() else False)
        paint_lum = np.median(flum[below]) if below.sum() > 50 else np.median(flum[hc & sel]) if (hc & sel).any() else 0
        on |= sel & (hc | (hw & (flum > paint_lum + 12)))
    score['glass'] = np.where(on, 1.0, np.where(lab == names.index('camper_shell'), score['glass'], 0.0)) if 'camper_shell' in names else np.where(on, 1.0, 0.0)
    score['paint'][on] = 0.0
    print('door glass faces from the reference outline', int(on.sum()))
if 'cab' in names and 'hood' in names:
    fnw = np.cross(Pw[F[:, 1]] - Pw[F[:, 0]], Pw[F[:, 2]] - Pw[F[:, 0]]); fnw /= np.linalg.norm(fnw, axis=1, keepdims=True) + 1e-12
    cw = Pw[F].mean(1); hood_top = np.percentile(cw[lab == names.index('hood'), 1], 95)
    ws = (lab == names.index('cab')) & (fnw[:, 2] < -0.35) & (fnw[:, 1] > 0.2) & (cw[:, 1] > hood_top + 0.04)
    score['glass'][ws] = 1.0; score['paint'][ws] = 0.0
    print('windshield faces by shape', int(ws.sum()))
# face adjacency through shared edges, with vertices merged by position across UV seams (inv, from the normals)
from scipy import sparse
from scipy.sparse.csgraph import connected_components
fv = inv[F]; e = np.sort(np.stack([fv[:, [0, 1]], fv[:, [1, 2]], fv[:, [2, 0]]], 1).reshape(-1, 2), 1)
fe = np.repeat(np.arange(len(F)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, fe = e[o], fe[o]
same = (e[1:] == e[:-1]).all(1); a, b = fe[:-1][same], fe[1:][same]
Adj = sparse.coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), shape=(len(F), len(F))).tocsr()
deg = np.maximum(np.asarray(Adj.sum(1)).ravel(), 1)
for c in score:
    for _ in range(4):
        score[c] = .5 * score[c] + .5 * (Adj @ score[c]) / deg
fclass = np.where(score['glass'] > .5, 2, np.where(score['paint'] > .5, 1, 0))
ISLAND = int(os.environ.get('ISLAND_FACES', '60'))
for _ in range(3):
    keep = fclass[a] == fclass[b]
    G2 = sparse.coo_matrix((np.ones(keep.sum()), (a[keep], b[keep])), shape=(len(F), len(F)))
    n, comp = connected_components(G2, directed=False)
    size = np.bincount(comp, minlength=n); small = size[comp] < ISLAND
    if not small.any():
        break
    # each small island takes the class most of its outside neighbours have
    nb = np.zeros((len(F), 3))
    for k in range(3):
        nb[:, k] = Adj @ ((fclass == k) & ~small).astype(float)
    tot = np.zeros((n, 3)); np.add.at(tot, comp, nb)
    fclass = np.where(small, tot[comp].argmax(1), fclass)
fpaint, fglass = fclass == 1, fclass == 2
print('faces: paint', int(fpaint.sum()), 'glass', int(fglass.sum()), 'other', int((fclass == 0).sum()))
pmask = cls == 'paint'; pm_rgb = C[pmask].mean(0).astype(np.float32)          # mean paint colour (sRGB 0-255)
# Paint detail map: keep small shading detail (panel gaps, badges, creases) and drop the large blotches the
# generator baked in (reflections, uneven lighting), which read as stains on a light colour.
lum = C.astype(np.float32).mean(-1)
wsum = ndimage.gaussian_filter(pmask.astype(np.float32), 24) + 1e-3
low = ndimage.gaussian_filter(np.where(pmask, lum, 0), 24) / wsum                # paint-only large-scale shading
DK = float(os.environ.get('DETAIL', '0.8'))   # how much of the texture's small shading detail the paint keeps
DET = 200 + np.clip((lum - low) * DK, -70, 30) + np.clip(low - pm_rgb.mean(), -30, 30) * 0.25 * DK
DET = np.repeat(DET[..., None], 3, -1)                                           # luminance only, so any colour works
base_paint = '#16171a'   # Agate Black; the viewer sets colour = picked colour / 0.58 so the detail map's mean shows the picked colour
# non-paint colour texture unchanged
def jpg(a, q=90):
    bb = io.BytesIO(); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(bb, 'JPEG', quality=q, optimize=True); return bb.getvalue()
def png(a):
    bb = io.BytesIO(); Image.fromarray(a).save(bb, 'PNG', optimize=True); return bb.getvalue()
blobs = []; bvs = []; accs = []
def blob(data, target=None):
    off = sum(len(x) for x in blobs); blobs.append(data + b'\0' * (-len(data) % 4))
    bvs.append(dict(buffer=0, byteOffset=off, byteLength=len(data), **({'target': target} if target else {}))); return len(bvs) - 1
def accessor(arr, typ, ctype, target, normalized=False):
    data = arr.tobytes()
    if target == 34962 and arr.itemsize * arr.shape[1] % 4:          # vertex attributes need 4-byte strides
        pad = np.zeros((len(arr), (4 - arr.itemsize * arr.shape[1] % 4) // arr.itemsize), arr.dtype); arr = np.c_[arr, pad]
        a = dict(bufferView=blob(arr.tobytes(), target), componentType=ctype, count=len(arr), type=typ)
        bvs[a['bufferView']]['byteStride'] = arr.itemsize * arr.shape[1]
    else:
        a = dict(bufferView=blob(data, target), componentType=ctype, count=len(arr), type=typ)
    if normalized: a['normalized'] = True
    if typ == 'VEC3' and target == 34962 and not normalized or (typ == 'VEC3' and ctype == 5122):
        a.update(min=arr[:, :3].min(0).tolist(), max=arr[:, :3].max(0).tolist())
    accs.append(a); return len(accs) - 1
# KHR_mesh_quantization keeps the file small enough for the page: positions as 16-bit integers (dequantised by the
# mesh node's matrix, under 0.1 mm here), normals as 8-bit, texture coordinates as 16-bit (1/65535 of the texture).
plo, phi = P.min(0), P.max(0); pscale = np.maximum(phi - plo, 1e-9) / 65534.0
Pq = np.round((P - plo) / pscale - 32767).astype(np.int16)
DQ = np.eye(4); DQ[:3, :3] = np.diag(pscale); DQ[:3, 3] = plo + 32767 * pscale
aP = accessor(Pq, 'VEC3', 5122, 34962)
aN = accessor(np.round(Nn * 127).astype(np.int8), 'VEC3', 5120, 34962, normalized=True)
aT = accessor(np.round(np.clip(UV, 0, 1) * 65535).astype(np.uint16), 'VEC2', 5123, 34962, normalized=True)
aI0, aI1, aI2 = [accessor(F[fclass == k].astype(np.uint32).ravel(), 'SCALAR', 5125, 34963) for k in (0, 1, 2)]
imgs = [dict(bufferView=blob(jpg(C)), mimeType='image/jpeg'), dict(bufferView=blob(png(ORM)), mimeType='image/png'),
        dict(bufferView=blob(jpg(DET[::2, ::2], 88)), mimeType='image/jpeg')]
attrs = dict(POSITION=aP, NORMAL=aN, TEXCOORD_0=aT)
mats = [dict(name='paint_glass_chrome_rubber', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=1.0, roughnessFactor=1.0, metallicRoughnessTexture=dict(index=1)),
             extensions=dict(KHR_materials_clearcoat=dict(clearcoatFactor=1.0, clearcoatTexture=dict(index=1), clearcoatRoughnessFactor=0.04))),
        dict(name='car_paint', pbrMetallicRoughness=dict(baseColorTexture=dict(index=2), baseColorFactor=[min(1.0, (int(base_paint[i:i + 2], 16) / 255) ** 2.2 / 0.58) for i in (1, 3, 5)] + [1.0],
             metallicFactor=FIN['paint'][2], roughnessFactor=FIN['paint'][1]), extensions=dict(KHR_materials_clearcoat=dict(clearcoatFactor=1.0, clearcoatRoughnessFactor=0.03))),
        dict(name='glass', pbrMetallicRoughness=dict(baseColorFactor=[0.012, 0.016, 0.022, 1.0], metallicFactor=0.0, roughnessFactor=0.05),
             extensions=dict(KHR_materials_clearcoat=dict(clearcoatFactor=1.0, clearcoatRoughnessFactor=0.02)))]
G = dict(asset=dict(version='2.0', generator='ModelForge paint_pbr'), extensionsUsed=['KHR_materials_clearcoat', 'KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=[1])],
         nodes=[dict(name='generated_mesh', mesh=0, matrix=DQ.T.ravel().tolist()), dict(name=j['nodes'][1].get('name', 'root'), matrix=j['nodes'][1]['matrix'], children=[0])],
         meshes=[dict(name='truck', primitives=[dict(attributes=attrs, indices=aI0, material=0), dict(attributes=attrs, indices=aI1, material=1),
                                                    dict(attributes=attrs, indices=aI2, material=2)])],
         materials=mats, textures=[dict(source=0), dict(source=1), dict(source=2)], images=imgs, accessors=accs, bufferViews=bvs)
binb = b''.join(blobs); G['buffers'] = [dict(byteLength=len(binb))]
js = json.dumps(G, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
glb = b'glTF' + struct.pack('<II', 2, 28 + len(js) + len(binb)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(binb)) + b'BIN\0' + binb
open(out, 'wb').write(glb); print('paint faces', int(fpaint.sum()), 'default paint colour', base_paint); print('WROTE', out, len(glb) // 1024, 'KB')
