# Lift the dark shading baked into the armpits.
# usage: armpit_paint.py IN.glb OUT.glb
# An image-to-3D build bakes the shadow between the arm and the body (arms down) into the colour texture. Once the arm is lifted
# (Cheer, Wave) that brown shadow shows as smears in the armpit, up the inner arm and on the side of the tank top. This repaints
# texels in those places that are darker than the surface around them with that surface's own colour (skin on the body, shirt on the
# top), keeping a little of their light and dark so the surface does not go flat. Nothing else in the texture changes.
import sys, os, json, struct, io, numpy as np
from PIL import Image, ImageDraw, ImageFilter

src, dst = sys.argv[1:3]
b = open(src, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); BIN = bytearray(b[28 + n:])
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; k = K[a['type']]; ct = CT[a['componentType']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(BIN), ct, count=a['count'] * k, offset=off).reshape(a['count'], k).copy()
N = g['nodes']; skin = g['skins'][0]; J = skin['joints']; IB = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4)
jn = [N[j]['name'] for j in J]; jw = {jn[k]: np.linalg.inv(IB[k].T)[:3, 3] for k in range(len(J))}
mat = g['materials'][0]; ti = mat['pbrMetallicRoughness']['baseColorTexture']['index']; im_i = g['textures'][ti]['source']
bv = g['bufferViews'][g['images'][im_i]['bufferView']]
tex = np.asarray(Image.open(io.BytesIO(bytes(BIN[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]))).convert('RGB')).astype(np.float32)
Ht, Wt = tex.shape[:2]; out = tex.copy(); S = jw['upperarm.L'][1] - jw['hips'][1]
def smooth(v, a, b_): t = np.clip((v - a) / (b_ - a), 0, 1); return t * t * (3 - 2 * t)
lum = lambda c: c @ np.array([0.299, 0.587, 0.114])
total = 0
# the top is painted only away from its edges, except the armhole rim, which goes fully to shirt colour: a partial repaint there
# left a ragged skin/white fringe even at rest (review r11/r12)
PAINT = os.environ.get('ARMPIT_PAINT', 'body,top').split(',')
PALE = os.environ.get('ARMPIT_PALE', '0') == '1'
for nd in N:
    if 'mesh' not in nd: continue
    m = g['meshes'][nd['mesh']]; pr = m['primitives'][0]
    if pr.get('material') != 0 or m['name'] not in PAINT: continue
    at = pr['attributes']; P = acc(at['POSITION']); Nn = acc(at['NORMAL']); UV = acc(at['TEXCOORD_0']); T = acc(pr['indices']).reshape(-1, 3)
    Jt = acc(at['JOINTS_0']).astype(int); W = acc(at['WEIGHTS_0'])
    def wof(name): k = jn.index(name); return (W * (Jt == k)).sum(1)
    mask_v = np.zeros(len(P)); ref_v = np.zeros(len(P), bool)
    for side, s in (('L', 1), ('R', -1)):
        ua, fa = jw['upperarm.' + side], jw['forearm.' + side]; lat = s * P[:, 0]; nx = s * Nn[:, 0]
        wu = wof('upperarm.' + side) + wof('forearm.' + side)
        # inner arm (faces the body) down to the elbow, and the torso side under the arm (faces the arm)
        inner = (wu > 0.3) * smooth(-nx, 0.05, 0.4) * smooth(P[:, 1], fa[1] - 0.05 * S, fa[1] + 0.1 * S)
        side_ = (wu < 0.7) * smooth(nx, 0.05, 0.4) * smooth(lat, ua[0] * s * 0 + abs(ua[0]) - 0.32 * S, abs(ua[0]) - 0.15 * S) \
            * smooth(P[:, 1], ua[1] - 0.75 * S, ua[1] - 0.55 * S) * (1 - smooth(P[:, 1], ua[1] - 0.02 * S, ua[1] + 0.08 * S))
        # the armpit hollow itself, whichever way it faces
        pit = np.array([s * (abs(ua[0]) - 0.06 * S), ua[1] - 0.2 * S, ua[2]])
        hollow = (1 - smooth(np.linalg.norm(P - pit, axis=1), 0.12 * S, 0.24 * S)) * (Nn[:, 1] < 0.5)
        mask_v = np.maximum(mask_v, np.maximum(np.maximum(inner, side_), hollow))
        ref_v |= (wu > 0.6) & (nx > 0.4) & (P[:, 1] > fa[1]) & (P[:, 1] < ua[1] - 0.1 * S)   # outer upper arm: the colour to match
    if m['name'] == 'top': ref_v = (mask_v == 0) & (Nn[:, 2] > 0.6)   # shirt front
    if m['name'] == 'top':
        # keep clear of the top's own edges (armholes, neck, hem): those texels show at rest, and repainting them left a ragged rim
        from scipy.spatial import cKDTree
        E = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1); ue, cnt = np.unique(E, axis=0, return_counts=True)
        rim = np.unique(ue[cnt == 1])
        # ...but the armhole rim itself is turned fully to shirt colour, so the hem edge is the mesh's clean edge, not a skin/white
        # fringe (a partial repaint there was what looked ragged)
        if len(rim):
            dr_ = cKDTree(P[rim]).query(P)[0]; uaL = jw['upperarm.L']
            arm_zone = (np.abs(P[:, 0]) > abs(uaL[0]) - 0.35 * S) & (P[:, 1] > uaL[1] - 0.6 * S) & (P[:, 1] < uaL[1] + 0.15 * S)
            mask_v = np.where(arm_zone & (dr_ < 0.06 * S), 1.0, mask_v * smooth(dr_, 0.04 * S, 0.08 * S))
    mk = Image.new('L', (Wt, Ht), 0); dr = ImageDraw.Draw(mk)
    px = np.c_[UV[:, 0] * Wt, UV[:, 1] * Ht]
    for t in T:
        mv = mask_v[t].mean()
        if mv > 0.02: dr.polygon([tuple(px[i]) for i in t], fill=int(255 * mv))
    rk = Image.new('L', (Wt, Ht), 0); dr2 = ImageDraw.Draw(rk)
    for t in T[ref_v[T].all(1)]: dr2.polygon([tuple(px[i]) for i in t], fill=255)
    # grow the mask past the UV island edges first, so the texels just outside an island (read at its border) match too
    M = np.asarray(mk.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255; RM = np.asarray(rk) > 0
    if RM.sum() < 50: continue
    ref = np.median(tex[RM], axis=0); rl = lum(ref); L = lum(tex)
    dark = np.clip((rl - L) / (0.35 * rl), 0, 1)                      # how much darker than the surface's own colour
    shade = np.clip(L / rl, 0.9, 1.04)[..., None]
    if m['name'] == 'body' and PALE:
        # shirt-white baked onto the skin at the armhole: pale, grey-white texels on body skin read as a white tuft in the armpit once
        # the arm goes up and that skin stretches, so they go to skin colour as well (the shirt is its own mesh and keeps its white)
        def sat(c): mx = c.max(-1); return (mx - c.min(-1)) / np.maximum(mx, 1)
        pale = np.clip((sat(ref) - sat(tex)) / (0.6 * sat(ref)), 0, 1) * (L > 0.8 * rl)
        dark = np.maximum(dark, pale); shade = np.where(pale[..., None] > 0, 1.0, shade)
    if m['name'] == 'top':
        # skin colour that the build baked onto the shirt's side under the arm (hidden at rest): back to shirt colour
        def sat(c): mx = c.max(-1); return (mx - c.min(-1)) / np.maximum(mx, 1)
        dark = np.maximum(dark, np.clip((sat(tex) - sat(ref) - 0.03) / 0.08, 0, 1))
    a = (M * dark)[..., None]
    out = out * (1 - a) + (ref * shade) * a
    total += int((M * dark > 0.05).sum())
    print(m['name'], 'reference colour', ref.round().tolist(), 'texels lifted', int((M * dark > 0.05).sum()))
buf = io.BytesIO(); Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(buf, 'PNG'); raw = buf.getvalue()
BIN += b'\0' * ((-len(BIN)) % 4); g['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': len(raw)}); BIN += raw
g['images'][im_i]['bufferView'] = len(g['bufferViews']) - 1
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from load import repack
BIN = repack(g, BIN)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print('wrote', dst, 'texels lifted', total)
