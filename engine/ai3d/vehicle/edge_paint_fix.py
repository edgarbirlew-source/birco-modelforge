# usage: python3 edge_paint_fix.py in.glb out.glb [MOVE_W=0.5] [MIN_V=0.30] [JPEG_Q=0 keeps the input's JPEG tables]
# Perceptifx repair (issue #206, PFX-M09 "no old paint colour left on the body") for an AI-scan car whose parts share
# one colour atlas and whose paint material names its hue (extras.paintHue):
#  1. glass / trim triangles whose own texels are mostly the old paint colour are body edges the sorter put in the
#     wrong class: they move to the paint material, so the paint shop recolours them (real glass and trim stay);
#  2. atlas texels that only glass and trim use (no paint triangle samples them) lose the paint hue: they turn
#     neutral grey at the same brightness, so no old paint colour can show on parts that never take paint.
#     One shared texture stays one shared texture (the file stays the size of the input).
# Lights, wheels and tyres are not touched. Geometry, UVs and quantization are kept exactly.
import sys, io, struct, json, copy
import numpy as np
import pygltflib as G
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
MOVE_W = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
MIN_V = float(sys.argv[4]) if len(sys.argv) > 4 else 0.30
JPEG_Q = int(sys.argv[5]) if len(sys.argv) > 5 else 0  # 0 = keep the input's JPEG tables
MODE = sys.argv[6] if len(sys.argv) > 6 else 'copy'
COPY_PX = int(sys.argv[7]) if len(sys.argv) > 7 else 0  # size of the glass/trim copy (0 = same as the atlas)  # copy: glass/trim get their own neutral atlas copy (clean, +~0.25 MB); shared: one atlas, only glass/trim-only texels change  # darker texels would stay dark after a repaint (PFX-M04 dark patches): leave those as trim
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

d = G.GLTF2().load(SRC)
blob = d.binary_blob()

def read(ai):
    a = d.accessors[ai]; bv = d.bufferViews[a.bufferView]
    dt = np.dtype(CT[a.componentType]); n = NC[a.type]
    stride = bv.byteStride or dt.itemsize * n
    off = (bv.byteOffset or 0) + (a.byteOffset or 0)
    raw = np.frombuffer(blob, np.uint8, count=stride * (a.count - 1) + dt.itemsize * n, offset=off)
    out = np.empty((a.count, n), dt)
    for k in range(n):
        out[:, k] = np.ndarray((a.count,), dt, buffer=raw.tobytes(), offset=k * dt.itemsize, strides=(stride,))
    return out if n > 1 else out[:, 0]

# --- paint maths, same as tools/perceptifx/model_qc.py (port of the game's painttex.js)
def _ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def paint_weight(rgb, hue):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1); dd = mx - mn + 1e-6
    h = np.where(mx == r, (((g - b) / dd) % 6 + 6) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60
    dh = np.abs(((h - hue + 540) % 360) - 180)
    return (1 - _ss(28, 48, dh)) * _ss(0.16, 0.36, dd / (mx + 1e-6)) * _ss(0.025, 0.08, mx) * _ss(0.035, 0.08, dd)

mats = d.materials
paint_i = next(i for i, m in enumerate(mats) if m.name.lower().startswith('paint'))
hue = float(mats[paint_i].extras['paintHue'])
fix_names = ('glass', 'trim')
fix_i = [i for i, m in enumerate(mats) if any(k in m.name.lower() for k in fix_names)]
img_i = d.textures[mats[paint_i].pbrMetallicRoughness.baseColorTexture.index].source
im = d.images[img_i]; bv = d.bufferViews[im.bufferView]
atlas_src = Image.open(io.BytesIO(blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength]))
QT = getattr(atlas_src, 'quantization', None)  # re-encode with the input's own JPEG tables: same look, same size
atlas = atlas_src.convert('RGB')
tex = np.asarray(atlas, np.float32) / 255.0; H, W = tex.shape[:2]
wtex = paint_weight(tex, hue)

def uv_float(acc, q):
    a = d.accessors[acc]
    return q.astype(np.float64) / (65535.0 if a.componentType == 5123 else 255.0) if a.normalized else q.astype(np.float64)

vtex = tex.max(-1)
def sample_w(uv):  # paint weight and brightness at sample points: corners + centroid + edge midpoints
    x = np.clip((uv[..., 0] % 1.0) * W, 0, W - 1).astype(int); y = np.clip((uv[..., 1] % 1.0) * H, 0, H - 1).astype(int)
    return wtex[y, x], vtex[y, x]

body = next(m for m in d.meshes if any(p.material == paint_i for p in m.primitives))
prims = {p.material: p for p in body.primitives}
data = {}
for mi, p in prims.items():
    A = p.attributes
    data[mi] = {'POSITION': read(A.POSITION), 'NORMAL': read(A.NORMAL), 'TEXCOORD_0': read(A.TEXCOORD_0),
                'idx': read(p.indices).reshape(-1, 3).astype(np.int64)}
# moved edges go into a second paint part, so every part keeps 16-bit indices (the file stays the input's size)
extra = {k: data[paint_i][k][:0] for k in ('POSITION', 'NORMAL', 'TEXCOORD_0')}; extra['idx'] = np.zeros((0, 3), np.int64)
report = {'hue': hue, 'move_w': MOVE_W, 'min_v': MIN_V, 'moved': {}}
for mi in fix_i:
    if mi not in data: continue
    D = data[mi]; uv = uv_float(prims[mi].attributes.TEXCOORD_0, D['TEXCOORD_0'])
    t = uv[D['idx']]                                    # (T,3,2)
    pts = np.concatenate([t, t.mean(1, keepdims=True), (t + np.roll(t, 1, 1)) / 2], 1)
    w, v = sample_w(pts)
    mv = (w.mean(1) > MOVE_W) & (v.min(1) >= MIN_V)
    report['moved'][mats[mi].name] = {'triangles': int(mv.sum()), 'of': int(len(mv))}
    if mv.any():
        P = extra; base = len(P['POSITION'])
        used = np.unique(D['idx'][mv]); remap = np.full(len(D['POSITION']), -1, np.int64); remap[used] = base + np.arange(len(used))
        for k in ('POSITION', 'NORMAL', 'TEXCOORD_0'):
            P[k] = np.concatenate([P[k], D[k][used]])
        P['idx'] = np.concatenate([P['idx'], remap[D['idx'][mv]]])
        keep = ~mv
        used2 = np.unique(D['idx'][keep]); remap2 = np.full(len(D['POSITION']), -1, np.int64); remap2[used2] = np.arange(len(used2))
        for k in ('POSITION', 'NORMAL', 'TEXCOORD_0'):
            D[k] = D[k][used2]
        D['idx'] = remap2[D['idx'][keep]]

# glass and trim keep the shared atlas, but where only they use it (no paint triangle samples those texels)
# every texel of the paint hue turns neutral grey at the same brightness; paint texels are left as they were.
from PIL import ImageDraw
def uv_mask(parts, grow=2):
    m = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(m)
    for acc, D in parts:
        uv = uv_float(acc, D['TEXCOORD_0'])
        px = np.stack([(uv[:, 0] % 1.0) * W, (uv[:, 1] % 1.0) * H], 1)
        for tri in px[D['idx']]:
            dr.polygon([tuple(x) for x in tri], fill=255, outline=255)
    a = np.asarray(m) > 0
    for _ in range(grow):  # bilinear sampling reaches a texel past the edge
        a = a | np.roll(a, 1, 0) | np.roll(a, -1, 0) | np.roll(a, 1, 1) | np.roll(a, -1, 1)
    return a
tc = lambda mi: prims[mi].attributes.TEXCOORD_0
paint_px = uv_mask([(tc(paint_i), data[paint_i]), (tc(paint_i), extra)], 1)
other_px = uv_mask([(tc(mi), data[mi]) for mi in fix_i if mi in data], 2)
only = other_px & ~paint_px
Y = tex @ np.array([0.2126, 0.7152, 0.0722], np.float32)
wt = (np.clip(wtex * 1.5, 0, 1) * (1.0 if MODE == 'copy' else only))[..., None]   # also catch the soft fringe of the hue
neutral = tex * (1 - wt) + Y[..., None] * wt
nimg = Image.fromarray((np.clip(neutral, 0, 1) * 255 + 0.5).astype(np.uint8))
if MODE == 'copy' and COPY_PX: nimg = nimg.resize((COPY_PX, COPY_PX), Image.LANCZOS)
nbuf = io.BytesIO(); nimg.save(nbuf, 'JPEG', optimize=True, progressive=True, **({'qtables': QT} if QT and not JPEG_Q else {'quality': JPEG_Q}))
report['neutral_texels'] = int((wt[..., 0] > 0.05).sum()); report['texels_glass_trim_only'] = int(only.sum())

# ---- rebuild the binary buffer from scratch (all accessors re-packed, images kept)
newblob = bytearray(); views = []; accs = list(d.accessors)
def add_view(b, target=None, stride=None):
    while len(newblob) % 4: newblob.append(0)
    views.append(G.BufferView(buffer=0, byteOffset=len(newblob), byteLength=len(b), target=target, byteStride=stride))
    newblob.extend(b); return len(views) - 1
def pack(arr, ai, target):
    a = accs[ai]; dt = arr.dtype; n = NC[a.type]
    if arr.ndim == 1: arr = arr[:, None]
    stride = None
    if target == G.ARRAY_BUFFER:
        rs = dt.itemsize * n; pad = (-rs) % 4
        if pad:
            arr = np.concatenate([arr, np.zeros((len(arr), pad // dt.itemsize), dt)], 1)
        stride = arr.shape[1] * dt.itemsize
    a.bufferView = add_view(np.ascontiguousarray(arr).tobytes(), target, stride); a.byteOffset = 0; a.count = len(arr)
    if a.min is not None and target == G.ARRAY_BUFFER:
        a.min = [float(x) for x in arr[:, :n].min(0)]; a.max = [float(x) for x in arr[:, :n].max(0)]
done = set()
for mi, p in prims.items():
    D = data[mi]; A = p.attributes
    for k, ai in (('POSITION', A.POSITION), ('NORMAL', A.NORMAL), ('TEXCOORD_0', A.TEXCOORD_0)):
        pack(D[k], ai, G.ARRAY_BUFFER); done.add(ai)
    it = np.uint16 if D['idx'].max() < 65535 else np.uint32
    accs[p.indices].componentType = 5123 if it == np.uint16 else 5125
    pack(D['idx'].astype(it).ravel(), p.indices, G.ELEMENT_ARRAY_BUFFER); done.add(p.indices)
if len(extra['idx']):
    P0 = prims[paint_i]; A0 = P0.attributes; newacc = {}
    for k, src in (('POSITION', A0.POSITION), ('NORMAL', A0.NORMAL), ('TEXCOORD_0', A0.TEXCOORD_0), ('idx', P0.indices)):
        accs.append(copy.deepcopy(d.accessors[src])); newacc[k] = len(accs) - 1
    for k in ('POSITION', 'NORMAL', 'TEXCOORD_0'):
        pack(extra[k], newacc[k], G.ARRAY_BUFFER); done.add(newacc[k])
    it = np.uint16 if extra['idx'].max() < 65535 else np.uint32
    accs[newacc['idx']].componentType = 5123 if it == np.uint16 else 5125
    pack(extra['idx'].astype(it).ravel(), newacc['idx'], G.ELEMENT_ARRAY_BUFFER); done.add(newacc['idx'])
    body.primitives.append(G.Primitive(attributes=G.Attributes(POSITION=newacc['POSITION'], NORMAL=newacc['NORMAL'], TEXCOORD_0=newacc['TEXCOORD_0']),
                                       indices=newacc['idx'], material=paint_i, mode=P0.mode))
    report['paint_edge_part'] = {'triangles': int(len(extra['idx'])), 'vertices': int(len(extra['POSITION']))}
for ai, a in enumerate(accs):
    if ai in done: continue
    old = d.bufferViews[a.bufferView]; arr = read(ai)
    pack(arr, ai, old.target)
for ii, imo in enumerate(d.images):
    ob = d.bufferViews[imo.bufferView]; o = ob.byteOffset or 0
    imo.bufferView = add_view(nbuf.getvalue() if (ii == img_i and MODE != 'copy') else blob[o:o + ob.byteLength])
if MODE == 'copy':  # own texture for glass and trim; paint, lights and wheels keep the original atlas bytes
    d.images.append(G.Image(name='texture_neutral_glass_trim', mimeType='image/jpeg', bufferView=add_view(nbuf.getvalue())))
    d.textures.append(G.Texture(source=len(d.images) - 1, sampler=d.textures[0].sampler))
    for mi in fix_i:
        mats[mi].pbrMetallicRoughness.baseColorTexture.index = len(d.textures) - 1
while len(newblob) % 4: newblob.append(0)
d.accessors = accs; d.bufferViews = views; d.buffers = [G.Buffer(byteLength=len(newblob))]
d.set_binary_blob(bytes(newblob))
d.save_binary(OUT)
print(json.dumps(report))
