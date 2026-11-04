# usage: python paint_pbr.py TEXTURED.glb ALIGNED_LABELLED.glb FACE_LABELS.npy PARTS.json OUT.glb PREVIEW_PREFIX
# Adds physically based finishes to a Hunyuan-textured GLB without touching geometry or the colour texture:
#   one ORM-style texture: R = clearcoat mask, G = roughness, B = metalness (glTF + KHR_materials_clearcoat),
#   smooth vertex normals. Texel classes come from the part labels (nearest labelled face) and the colour texture.
import sys, json, struct, io, numpy as np, trimesh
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
# rasterise part labels into UV space (255 = empty), then fill empty texels from nearest labelled texel
lm = Image.new('L', (N, N), 255); dr = ImageDraw.Draw(lm)
uvp = np.c_[UV[:, 0] * N, UV[:, 1] * N]
for f, l in zip(F, lab): dr.polygon([tuple(uvp[v]) for v in f], fill=int(l))
lm = np.asarray(lm).copy(); empty = lm == 255
_, (iy, ix) = ndimage.distance_transform_edt(empty, return_indices=True); lm = lm[iy, ix]
nm = {i: n for i, n in enumerate(names)}
pn = np.array([n.split('_')[0] if not n.startswith(('door', 'step', 'front', 'rear', 'camper')) else '_'.join(n.split('_')[:2]) for n in names], object); part = pn[lm]
r, g, bb = C[..., 0], C[..., 1], C[..., 2]; lum = (r + g + bb) / 3; sat = C.max(-1) - C.min(-1)
cls = np.full(lm.shape, 'paint', object)
trim = np.isin(part, ['grille', 'front_bumper', 'rear_bumper', 'step_bar'])
cls[trim] = 'trim'
wheel = part == 'wheel'; cls[wheel] = 'rubber'
glassy = (bb - r > 10) & (g - r > 4) & (lum > 35) & (lum < 150) & np.isin(part, ['cab', 'door_front', 'door_rear', 'camper_shell', 'hood', 'bed'])
cls[glassy] = 'glass'
cls[(lum > 150) & (sat < 45)] = 'chrome'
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
# black paint reads as black only when its diffuse colour is dark and the colour comes from reflections: darken paint texels
Cn = C.astype(np.float32); pm = ndimage.gaussian_filter((cls == 'paint').astype(np.float32), 2)[..., None]
Cn = Cn * (1 - pm * (1 - PAINT_DARKEN)); bufc = io.BytesIO(); Image.fromarray(np.clip(Cn, 0, 255).astype(np.uint8)).save(bufc, 'PNG', optimize=True)
NEWC = bufc.getvalue()
buf = io.BytesIO(); Image.fromarray(ORM).save(buf, 'PNG', optimize=True); orm = buf.getvalue()
prevc = {'paint': (40, 40, 60), 'trim': (120, 90, 40), 'rubber': (10, 10, 10), 'glass': (60, 160, 200), 'chrome': (230, 230, 230), 'lens': (240, 90, 20)}
pv = np.zeros((N, N, 3), np.uint8)
for c, col in prevc.items(): pv[cls == c] = col
Image.fromarray(pv).resize((1024, 1024)).save(prev + '_classes.png')
# smooth normals, averaged across UV seams by position
key = np.round(P, 6); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
vn = np.zeros((inv.max() + 1, 3)); np.add.at(vn, inv[F].ravel(), np.repeat(fn, 3, 0))
Nn = vn[inv]; Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12; Nn = Nn.astype(np.float32)
def add_blob(data):
    while len(binb) % 4: binb.append(0)
    off = len(binb); binb.extend(data); j['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}); return len(j['bufferViews']) - 1
nb = add_blob(Nn.tobytes()); j['bufferViews'][nb]['target'] = 34962
j['accessors'].append({'bufferView': nb, 'componentType': 5126, 'count': len(Nn), 'type': 'VEC3'}); prim['attributes']['NORMAL'] = len(j['accessors']) - 1
cb = add_blob(NEWC); im['bufferView'] = cb
ib = add_blob(orm); j['images'].append({'bufferView': ib, 'mimeType': 'image/png'}); j['textures'].append({'source': len(j['images']) - 1}); t = len(j['textures']) - 1
mat = j['materials'][0]; pbr = mat['pbrMetallicRoughness']
pbr.update({'metallicFactor': 1.0, 'roughnessFactor': 1.0, 'metallicRoughnessTexture': {'index': t}})
mat['extensions'] = {'KHR_materials_clearcoat': {'clearcoatFactor': 1.0, 'clearcoatTexture': {'index': t}, 'clearcoatRoughnessFactor': 0.04}}
mat['name'] = 'paint_glass_chrome_rubber'
j.setdefault('extensionsUsed', []).append('KHR_materials_clearcoat')
j['buffers'][0]['byteLength'] = len(binb)
while len(binb) % 4: binb.append(0)
js = json.dumps(j, separators=(',', ':')).encode();
while len(js) % 4: js += b' '
glb = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(binb)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(binb)) + b'BIN\x00' + bytes(binb)
open(out, 'wb').write(glb); print('WROTE', out, len(glb) // 1024, 'KB')
