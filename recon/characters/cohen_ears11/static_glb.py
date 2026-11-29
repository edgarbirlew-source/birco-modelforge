# Static GLB of a head (positions, normals, linear vertex colours, eyes) for the ModelForge review viewer.
# Usage: python static_glb.py baseline out.glb          (approved v7 head as-is)
#        python static_glb.py cand.npz out.glb          (ear candidate from ears9.py)
import sys, json, struct, numpy as np, trimesh
O = '/tmp/claude-0/cohen/v8/'
G = np.load(O + 'head_geo_c.npz'); col0 = np.nan_to_num(np.load(O + 'head_col.npy'), nan=0.5); nB = len(G['V'])
if sys.argv[1] == 'baseline': V, F, C = G['V'], G['F'], col0[:nB]
else: B = np.load(sys.argv[1]); V, F, C = B['V'], B['F'], B['col']
c = (G['V'][int(G['nS']) + 234] + G['V'][int(G['nS']) + 454]) / 2; Bx = np.stack([G['xa'], G['ya'], G['fwd']])
parts = [('head', V, F, C), ('eyes', G['eyeV'], G['eyeF'], col0[nB:nB + len(G['eyeV'])] if len(col0) > nB else np.full((len(G['eyeV']), 3), 0.9))]
blob = bytearray(); views = []; accs = []; meshes = []; nodes = []
def add(a, target):
    a = np.ascontiguousarray(a)
    while len(blob) % 4: blob.append(0)
    views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target}); blob.extend(a.tobytes())
    return len(views) - 1
def acc(a, typ, ct, target, mm=False):
    d = {'bufferView': add(a, target), 'componentType': ct, 'count': int(len(a)), 'type': typ}
    if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
    accs.append(d); return len(accs) - 1
for nm, v, f, col in parts:
    used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); f2 = rm[f]
    P = ((v[used] - c) @ Bx.T).astype(np.float32); Nn = trimesh.Trimesh(P, f2, process=False).vertex_normals.astype(np.float32)
    prim = {'attributes': {'POSITION': acc(P, 'VEC3', 5126, 34962, True), 'NORMAL': acc(Nn, 'VEC3', 5126, 34962),
                           'COLOR_0': acc((np.clip(col[used], 0, 1) ** 2.2).astype(np.float32), 'VEC3', 5126, 34962)},
            'indices': acc(f2.astype(np.uint32).reshape(-1), 'SCALAR', 5125, 34963), 'material': 0}
    meshes.append({'name': nm, 'primitives': [prim]}); nodes.append({'name': nm, 'mesh': len(meshes) - 1})
nodes.append({'name': 'cohen_head', 'children': list(range(len(nodes)))})
gl = {'asset': {'version': '2.0', 'generator': 'ModelForge cohen_ears9 static_glb.py'}, 'scene': 0, 'scenes': [{'nodes': [len(nodes) - 1]}],
      'nodes': nodes, 'meshes': meshes, 'materials': [{'name': 'skin', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.65}, 'doubleSided': True}],
      'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
js = json.dumps(gl, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
while len(blob) % 4: blob.append(0)
with open(sys.argv[2], 'wb') as fo:
    fo.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob))); fo.write(struct.pack('<II', len(js), 0x4E4F534A)); fo.write(js)
    fo.write(struct.pack('<II', len(blob), 0x004E4942)); fo.write(bytes(blob))
print('wrote', sys.argv[2], round((28 + len(js) + len(blob)) / 1e6, 2), 'MB')
