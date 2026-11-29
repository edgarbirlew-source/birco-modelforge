# Shrinks a GLB for the ModelForge viewer with KHR_mesh_quantization (three.js reads it natively):
# positions -> normalized int16 (per mesh, the node gets the matching scale), normals -> normalized int16 (int8 normals step
# 0.45 degrees, which shows as blotchy swirls in glossy paint reflections: Supercar v20, 2026-11-29),
# UVs in 0..1 -> normalized uint16. Indices and images are kept as they are. About half the vertex bytes.
# Not for the car game (its loader takes plain float GLBs). usage: python3 quantize_glb.py in.glb out.glb
import json, struct, sys
import numpy as np
src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[20 + n + 8:]
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def read(ai):
    a = J['accessors'][ai]; bv = J['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); k = NC[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', dt.itemsize * k)
    raw = np.frombuffer(B, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * k, offset=off)
    return np.lib.stride_tricks.as_strided(raw, (a['count'], dt.itemsize * k), (st, 1)).copy().view(dt).reshape(a['count'], k)
out = bytearray(); views = []; accs = []
def put(arr, stride=None, target=None):
    while len(out) % 4: out.append(0)
    o = len(out); out.extend(arr.tobytes()); v = {'buffer': 0, 'byteOffset': o, 'byteLength': arr.nbytes}
    if stride: v['byteStride'] = stride
    if target: v['target'] = target
    views.append(v); return len(views) - 1
def acc(view, ct, typ, count, norm=False, mn=None, mx=None):
    a = {'bufferView': view, 'componentType': ct, 'type': typ, 'count': count}
    if norm: a['normalized'] = True
    if mn is not None: a['min'] = mn; a['max'] = mx
    accs.append(a); return len(accs) - 1
def _unused_mat4(nd):
    if 'matrix' in nd: return np.array(nd['matrix'], float).reshape(4, 4).T
    t = nd.get('translation', [0, 0, 0]); r = nd.get('rotation', [0, 0, 0, 1]); s = nd.get('scale', [1, 1, 1]); x, y, z, w = r
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4); M[:3, :3] = R * np.array(s); M[:3, 3] = t; return M
users = {}
for ni, nd in enumerate(J['nodes']):
    if 'mesh' in nd: users.setdefault(nd['mesh'], []).append(ni)
for mi, m in enumerate(J['meshes']):
    if len(users.get(mi, [])) != 1: raise SystemExit('mesh %d is used by %d nodes' % (mi, len(users.get(mi, []))))
    P = [read(p['attributes']['POSITION']) for p in m['primitives']]; allp = np.vstack(P)
    c = (allp.min(0) + allp.max(0)) / 2; h = float((allp.max(0) - allp.min(0)).max() / 2) or 1.0
    for p, pos in zip(m['primitives'], P):
        A = p['attributes']; na = {}
        q = np.round((pos - c) / h * 32767).clip(-32767, 32767).astype(np.int16); q4 = np.zeros((len(q), 4), np.int16); q4[:, :3] = q
        na['POSITION'] = acc(put(q4, 8, 34962), 5122, 'VEC3', len(q), True, q.min(0).astype(int).tolist(), q.max(0).astype(int).tolist())  # min/max in raw int16 units (glTF spec)
        if 'NORMAL' in A:
            nr = read(A['NORMAL']).astype(float); nr /= np.linalg.norm(nr, axis=1, keepdims=True).clip(1e-9)
            qn = np.zeros((len(nr), 4), np.int16); qn[:, :3] = np.round(nr * 32767).clip(-32767, 32767)
            na['NORMAL'] = acc(put(qn, 8, 34962), 5122, 'VEC3', len(nr), True)
        for k, ai in A.items():
            if k in ('POSITION', 'NORMAL'): continue
            d = read(ai); a0 = J['accessors'][ai]
            if k.startswith('TEXCOORD') and a0['componentType'] == 5126 and d.min() >= 0 and d.max() <= 1:
                na[k] = acc(put(np.round(d * 65535).astype(np.uint16), 4, 34962), 5123, 'VEC2', len(d), True)
            else: na[k] = acc(put(d, None, 34962), a0['componentType'], a0['type'], len(d), a0.get('normalized', False))
        if 'indices' in p:
            a0 = J['accessors'][p['indices']]; d = read(p['indices']).ravel()
            p['indices'] = acc(put(d, None, 34963), a0['componentType'], 'SCALAR', len(d))
        p['attributes'] = na
    # the dequantize transform goes on a new child node, so the part's own node (and any children, e.g. wheels) keep theirs
    nd = J['nodes'][users[mi][0]]; Q = np.eye(4); Q[:3, :3] *= h; Q[:3, 3] = c
    J['nodes'].append({'name': 'quantized_' + (nd.get('name') or 'mesh'), 'mesh': nd.pop('mesh'), 'matrix': Q.T.ravel().tolist()})
    nd.setdefault('children', []).append(len(J['nodes']) - 1)
for im in J.get('images', []):  # images unchanged
    a0 = J['bufferViews'][im['bufferView']]; im['bufferView'] = put(np.frombuffer(B[a0.get('byteOffset', 0):a0.get('byteOffset', 0) + a0['byteLength']], np.uint8))
J['accessors'] = accs; J['bufferViews'] = views
while len(out) % 4: out.append(0)
J['buffers'] = [{'byteLength': len(out)}]
for k in ('extensionsUsed', 'extensionsRequired'): J[k] = sorted(set(J.get(k, [])) | {'KHR_mesh_quantization'})
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
open(dst, 'wb').write(glb); print('wrote %s: %d -> %d bytes' % (dst, len(b), len(glb)))
