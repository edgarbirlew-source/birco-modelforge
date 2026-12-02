"""Skin detail layer for a finished, rigged animal: wrinkles and pebbly scales baked into its skin
(Edgar 2026-11-29 14:49Z: "On all the dinosaurs add another layer of texture. Try to show the wrinkles in the skin
and skin texture").

  python3 skin_detail.py in.glb out.glb [--scale=1] [--wrinkle=1] [--depth=1] [--seed=3]

Works on the published GLB itself (rig, moves, mouth and every other part are copied byte for byte); only the
'body' material changes:
  - a tangent-space normal map is added (or added onto the one already there): pebbly scales everywhere, larger
    scutes along the back, and wrinkle creases that ring the neck, tail, body and legs (bands across each limb's
    own long axis, broken up by noise and stronger in patches, so the skin looks like it folds when it bends);
  - the colour picks up the same detail: grooves between scales and wrinkle creases a little darker, scale tops a
    little lighter, so it reads even in flat light.
The pattern is made in 3D on the animal's surface (not in the texture's flat layout), so it runs across texture seams
without breaks and keeps one size all over. Sizes follow the texture: a scale is about 5 texels across.

Normal-map convention (three.js / glTF without tangents): x follows +u, y follows -v (image up).
"""
import sys, json, struct, io, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

A = sys.argv[1:]; IN, OUT = A[0], A[1]
opt = lambda k, d: ([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[-1]
SCALE, WRINK, DEPTH, SEED = float(opt('scale', '1')), float(opt('wrinkle', '1.5')), float(opt('depth', '2')), int(opt('seed', '3'))
rng = np.random.default_rng(SEED); rep = {}

# ---------- read the GLB ----------
b = open(IN, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl])
B = b[20 + jl + 8:20 + jl + 8 + struct.unpack('<I', b[20 + jl:24 + jl])[0]]
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(i):
    a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', dt.itemsize * n)
    raw = np.frombuffer(B, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=off)
    return np.lib.stride_tricks.as_strided(raw, (a['count'], st), (st, 1))[:, :dt.itemsize * n].copy().view(dt).reshape(a['count'], n).squeeze()
def img(ti):
    bv = J['bufferViews'][J['images'][J['textures'][ti]['source']]['bufferView']]; o = bv.get('byteOffset', 0)
    return Image.open(io.BytesIO(B[o:o + bv['byteLength']])).convert('RGB')
mi = [k for k, m in enumerate(J['materials']) if m.get('name') == 'body'][0]; mat = J['materials'][mi]
prim = [p for m in J['meshes'] for p in m['primitives'] if p.get('material') == mi][0]
V = acc(prim['attributes']['POSITION']).astype(np.float64); VN = acc(prim['attributes']['NORMAL']).astype(np.float64)
UV = acc(prim['attributes']['TEXCOORD_0']).astype(np.float64); F = acc(prim['indices']).reshape(-1, 3).astype(np.int64)
tex = np.asarray(img(mat['pbrMetallicRoughness']['baseColorTexture']['index'])).astype(np.float32) / 255
H, W = tex.shape[:2]
old_n = None
if 'normalTexture' in mat: old_n = np.asarray(img(mat['normalTexture']['index']).resize((W, H))).astype(np.float32) / 255 * 2 - 1

# ---------- texel -> face, position, normal (glTF uv: row = v * H) ----------
px = np.c_[UV[:, 0] * W - .5, UV[:, 1] * H - .5]
tp = px[F]; lo = np.floor(tp.min(1)).astype(int); hi = np.ceil(tp.max(1)).astype(int)
fid = -np.ones((H, W), np.int64); bary = np.zeros((H, W, 3), np.float32)
nx = hi[:, 0] - lo[:, 0] + 1; ny = hi[:, 1] - lo[:, 1] + 1; cnt = nx * ny
for s in range(0, len(F), 20000):
    e = min(s + 20000, len(F)); c = cnt[s:e]; fi = np.repeat(np.arange(s, e), c)
    k = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c); xx = lo[fi, 0] + k % nx[fi]; yy = lo[fi, 1] + k // nx[fi]
    a, b_, cc = tp[fi, 0], tp[fi, 1], tp[fi, 2]; v0 = b_ - a; v1 = cc - a; v2 = np.c_[xx, yy] - a
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; den[np.abs(den) < 1e-12] = 1e-12
    l1 = (d11 * d20 - d01 * d21) / den; l2 = (d00 * d21 - d01 * d20) / den; l0 = 1 - l1 - l2
    ok = (l0 > -.02) & (l1 > -.02) & (l2 > -.02) & (xx >= 0) & (yy >= 0) & (xx < W) & (yy < H)
    fid[yy[ok], xx[ok]] = fi[ok]; bary[yy[ok], xx[ok]] = np.c_[l0, l1, l2][ok]
cov = fid >= 0; ty, tx = np.nonzero(cov); tf = fid[ty, tx]; tb = bary[ty, tx]
P = (V[F[tf]] * tb[:, :, None]).sum(1); N = (VN[F[tf]] * tb[:, :, None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
# metres per texel along +col (u) and +row (v), per face
e1, e2 = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; d1, d2 = tp[:, 1] - tp[:, 0], tp[:, 2] - tp[:, 0]
det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det[np.abs(det) < 1e-9] = 1e-9
dPdc = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; dPdr = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
lu = np.linalg.norm(dPdc, axis=1); lv = np.linalg.norm(dPdr, axis=1)
texel = float(np.median(np.sqrt(lu[tf] * lv[tf]))); lu = np.clip(lu, .25 * texel, 8 * texel); lv = np.clip(lv, .25 * texel, 8 * texel); size = np.ptp(V, 0)
rep.update(texels=int(cov.sum()), texel_m=round(texel, 4), size_m=np.round(size, 2).tolist())

# ---------- 3D patterns ----------
def vnoise(Q, f, seed):
    q = Q * f; i = np.floor(q).astype(np.int64); t = q - i; t = t * t * (3 - 2 * t); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 73856093 ^ (i[:, 1] + dy) * 19349663 ^ (i[:, 2] + dz) * 83492791 ^ seed * 2654435761
                r = ((h * 2654435761) % 4294967296) / 4294967296.
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2]); out = out + w * r
    return out
def fbm(Q, f, seed, oct=4):
    s = 0; a = .5; tot = 0
    for o in range(oct): s = s + a * vnoise(Q, f * 2 ** o, seed + o); tot += a; a *= .5
    return s / tot
def cells(Q, sz, seed):
    """pebbles: 1 on top of a scale, falling to 0 in the groove between scales"""
    r_ = np.random.default_rng(seed); lo_, hi_ = Q.min(0) - sz, Q.max(0) + sz; n = np.ceil((hi_ - lo_) / sz).astype(int)
    out = np.zeros(len(Q))
    for z0 in range(0, n[2], 64):   # in slabs, so the seed grid stays small on a big animal
        g = np.stack(np.meshgrid(np.arange(n[0]), np.arange(n[1]), np.arange(z0 - 1, min(z0 + 65, n[2])), indexing='ij'), -1).reshape(-1, 3)
        pts = lo_ + (g + r_.random(g.shape)) * sz; m = (Q[:, 2] >= lo_[2] + z0 * sz) & (Q[:, 2] < lo_[2] + (z0 + 64) * sz)
        if not m.any(): continue
        d, _ = cKDTree(pts).query(Q[m], k=2); out[m] = np.clip((d[:, 1] - d[:, 0]) / (.45 * sz), 0, 1)
    return np.sqrt(out)
ss = lambda e0, e1, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - e0) / (e1 - e0), 0, 1))

s1 = 5.0 * texel * SCALE                                  # small pebbly scales
peb = cells(P, s1, SEED)
big = cells(P, 3.2 * s1, SEED + 1)                        # larger scutes, mostly along the top of the back and neck
up = ss(.2, .8, N[:, 1]); top = up * ss(.25 * size[0], 0, np.abs(P[:, 0]))
# wrinkles: creases that ring each tube (body/neck/tail run along z, legs along y), bent by noise, in patches
warp = fbm(P, 1.2 / (40 * s1), SEED + 5, 3) - .5
lam = 7.5 * s1
def creases(c):
    ph = 2 * np.pi * (c / lam + 3.0 * warp); return 1 - np.abs(np.sin(ph)) ** .35
# each spot's own long axis: the direction the skin curves least (along a leg, neck or tail); the creases ring it
sub = rng.choice(len(V), min(len(V), 30000), replace=False); Vs, Ns = V[sub], VN[sub] / (np.linalg.norm(VN[sub], axis=1, keepdims=True) + 1e-12)
_, nb = cKDTree(Vs).query(Vs, k=48); Nn = Ns[nb] - Ns[nb].mean(1, keepdims=True); C = np.einsum('kni,knj->kij', Nn, Nn)
ax_ = np.cross(Ns, np.linalg.eigh(C)[1][:, :, 2])            # axis = normal x (direction the normals swing most)
ax_ /= np.linalg.norm(ax_, axis=1, keepdims=True) + 1e-12
for _ in range(3):                                           # smooth, keeping one sign
    ax_ *= np.sign(ax_ @ np.array([.1, .4, 1.]))[:, None] + (ax_ @ np.array([.1, .4, 1.]) == 0)[:, None]
    ax_ = ax_[nb].mean(1); ax_ /= np.linalg.norm(ax_, axis=1, keepdims=True) + 1e-12
_, ti_ = cKDTree(Vs).query(P); AX = ax_[ti_]
AX -= N * (AX * N).sum(1, keepdims=True); AX /= np.linalg.norm(AX, axis=1, keepdims=True) + 1e-12
wr = creases((P * AX).sum(1))
fine_w = 1 - np.abs(np.sin(2 * np.pi * (P[:, 2] / (2.6 * s1) + P[:, 1] / (5.0 * s1) + 2.0 * fbm(P, 1 / (12 * s1), SEED + 7, 2))))
patch = ss(.35, .7, fbm(P, 1 / (60 * s1), SEED + 9, 3))
belly = ss(-.1, -.6, N[:, 1])                             # undersides and throat fold more
wrk = WRINK * np.clip(wr * (.45 + .55 * patch + .4 * belly) + .25 * fine_w * patch, 0, 1.4)
# horn, beak, claws and bright crests keep their smooth finish: the layer fades out where the paint is far from the
# animal's usual skin colour (Pteranodon beak and crest, Triceratops horns)
tc = tex[ty, tx]; med = np.median(tc, 0); keep = ss(float(opt('skinrange', '.32')), .18, np.linalg.norm(tc - med, axis=1))
rep['skin_share'] = round(float(keep.mean()), 3)
wrk = wrk * keep
hmap = (.55 * peb * (1 - .5 * top) + .6 * big * top) * keep - .9 * wrk      # height, in units of s1
rep['wrinkle_spacing_m'] = round(lam, 3); rep['scale_m'] = round(s1, 4)

# ---------- normal map ----------
himg = np.zeros((H, W), np.float32); himg[ty, tx] = hmap
luimg = np.ones((H, W), np.float32); lvimg = np.ones((H, W), np.float32); luimg[ty, tx] = lu[tf]; lvimg[ty, tx] = lv[tf]
_, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True)
himg, luimg, lvimg = himg[iy, ix], luimg[iy, ix], lvimg[iy, ix]
himg = ndimage.gaussian_filter(himg, .6)
gr, gc = np.gradient(himg)                                # per texel, along rows (+v) and columns (+u)
A_ = .35 * s1 * DEPTH                                     # bump height, metres, for one unit of hmap
sx = A_ * gc / luimg; sy = A_ * gr / lvimg                # slopes along +u and +v
nm = np.dstack([-sx, sy, np.ones_like(sx)])
if old_n is not None:                                     # add onto the normal map the animal already has
    nm[..., 0] += old_n[..., 0] / np.maximum(old_n[..., 2], .2); nm[..., 1] += old_n[..., 1] / np.maximum(old_n[..., 2], .2)
nm /= np.linalg.norm(nm, axis=2, keepdims=True)
nimg = Image.fromarray(np.clip((nm * .5 + .5) * 255 + .5, 0, 255).astype(np.uint8))
# ---------- colour: darker grooves and creases, lighter scale tops ----------
cav = np.zeros((H, W), np.float32); cav[ty, tx] = 1 + keep * ((.86 + .16 * peb) * (1 - .22 * np.clip(wrk, 0, 1)) * (.92 + .1 * big * top) - 1)
cav = cav[iy, ix]; cav = ndimage.gaussian_filter(cav, .5)
col = np.clip(tex * cav[..., None], 0, 1)
cimg = Image.fromarray((col * 255 + .5).astype(np.uint8))

# ---------- write the GLB back: same JSON and buffers, the two images swapped in ----------
def jpg(im, q=90):
    o = io.BytesIO(); im.save(o, 'JPEG', quality=q); return o.getvalue()
new_imgs = {}
ci = J['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']; new_imgs[ci] = jpg(cimg)
if 'normalTexture' in mat:
    new_imgs[J['textures'][mat['normalTexture']['index']]['source']] = jpg(nimg, 92)
else:
    J['images'].append({'bufferView': len(J['bufferViews']), 'mimeType': 'image/jpeg'}); J['bufferViews'].append({'buffer': 0, 'byteLength': 0})
    J['textures'].append({'source': len(J['images']) - 1, **({'sampler': J['textures'][0]['sampler']} if 'sampler' in J['textures'][0] else {})})
    mat['normalTexture'] = {'index': len(J['textures']) - 1, 'scale': 1.0}; new_imgs[len(J['images']) - 1] = jpg(nimg, 92)
mat['pbrMetallicRoughness']['roughnessFactor'] = min(mat['pbrMetallicRoughness'].get('roughnessFactor', 1), .8)
bv_img = {J['images'][k]['bufferView']: v for k, v in new_imgs.items()}
out = bytearray()
for i, bv in enumerate(J['bufferViews']):
    data = bv_img[i] if i in bv_img else B[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
    while len(out) % 4: out.append(0)
    bv['byteOffset'] = len(out); bv['byteLength'] = len(data); out.extend(data)
while len(out) % 4: out.append(0)
J['buffers'] = [{'byteLength': len(out)}]
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
open(OUT, 'wb').write(glb); rep['out_bytes'] = len(glb)
print(json.dumps(rep))
