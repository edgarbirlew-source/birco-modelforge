# Cohen v8: rigged GLB for the ModelForge viewer.
#   face mesh (skin, eyes, lashes, teeth/gums/tongue/mouth interior, ears) with one morph target per rig control, sparse
#   hair mesh as its own node (removable / swappable layer, no morphs)
#   one test animation: morph weights + head rotation per frame from render7's weight dump (his tracked spoken line)
# Morph targets are posed(single control) - posed(rest), so each single-control coupling (seal release, smile corners,
# jaw lip roll) is baked in; mixtures are linear in the viewer.  Usage: HAIR_STYLE=photo python export_glb.py out.glb [segment]
import sys, os, json, struct, pickle, numpy as np
sys.path.insert(0, '/tmp/claude-0/cohen/src')
from pose7 import *

out = sys.argv[1]; seg_name = sys.argv[2] if len(sys.argv) > 2 else 'Spoken line'
c = (Vm[nS + 234] + Vm[nS + 454]) / 2
B = np.stack([G['xa'], G['ya'], G['fwd']])                        # head frame -> glTF (x right, y up, z toward viewer)
toG = lambda P: ((P - c) @ B.T).astype(np.float32)

V0 = posed({}); nV = len(V0)
hair_lo = hair_hi = 0
if HAIR is not None:
    hair_lo = len(Vm) + len(eyeV) + len(linV); hair_hi = hair_lo + len(HAIR['idx'])
is_hair = np.zeros(nV, bool); is_hair[hair_lo:hair_hi] = True
fh = is_hair[F].any(1)

CONTROLS = list(names) + [k for k in ('cheekSquint', 'lipSeal', 'lipFV', 'cornerUpA', 'cornerOutA', 'cornerUpB', 'cornerOutB')
                          if k not in names]
deltas = {}
for k in CONTROLS:
    d = posed({k: 1.0}) - V0
    if np.abs(d).max() > 1e-6: deltas[k] = d
CONTROLS = list(deltas)
print('morph targets', len(CONTROLS))

LOD = float(os.environ.get('LOD', '0'))   # 0 = full master; e.g. 0.18 = phone copy (fraction of triangles kept)
VOPEN = posed({'jawOpen': 0.35}) if LOD else None   # decimate with the lips apart so upper and lower lip never merge
def sub(mask_f):
    f = F[mask_f]
    if LOD:
        import open3d as o3d
        m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(VOPEN), o3d.utility.Vector3iVector(f))
        m.remove_unreferenced_vertices()
        d = m.simplify_quadric_decimation(int(len(f) * LOD))
        P = np.asarray(d.vertices); used_all = np.unique(f)
        # every kept vertex snaps to its nearest original vertex (lips open, so no cross-lip mix): positions, morphs, colours all carry over
        from scipy.spatial import cKDTree
        near = used_all[cKDTree(VOPEN[used_all]).query(P)[1]]
        f = near[np.asarray(d.triangles)]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    used = np.unique(f); rm = -np.ones(nV, int); rm[used] = np.arange(len(used))
    return used, rm[f].astype(np.uint32)

blob = bytearray(); views = []; accs = []
def add(arr, target=None):
    a = np.ascontiguousarray(arr);
    while len(blob) % 4: blob.append(0)
    views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, **({'target': target} if target else {})})
    blob.extend(a.tobytes()); return len(views) - 1
def acc(arr, typ, ct, minmax=False, target=None):
    v = add(arr, target); a = {'bufferView': v, 'componentType': ct, 'count': int(len(arr)), 'type': typ}
    if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
    accs.append(a); return len(accs) - 1
def sparse_acc(dense):
    idx = np.where(np.abs(dense).max(1) > 2e-6)[0].astype(np.uint32)
    if len(idx) == 0: idx = np.array([0], np.uint32)
    vals = dense[idx].astype(np.float32)
    iv = add(idx); vv = add(vals)
    accs.append({'componentType': 5126, 'count': int(len(dense)), 'type': 'VEC3', 'min': dense.min(0).tolist(), 'max': dense.max(0).tolist(),
                 'sparse': {'count': int(len(idx)), 'indices': {'bufferView': iv, 'componentType': 5125}, 'values': {'bufferView': vv}}})
    return len(accs) - 1

meshes = []; nodes = []
for nm, mask_f, morph in (('cohen_face', ~fh, True), ('cohen_hair', fh, False)):
    if not mask_f.any(): continue
    used, fi = sub(mask_f)
    P = toG(V0[used]); col = (np.clip(COL[used], 0, 1) ** 2.2).astype(np.float32)   # glTF vertex colours are linear
    prim = {'attributes': {'POSITION': acc(P, 'VEC3', 5126, True, 34962), 'COLOR_0': acc(col, 'VEC3', 5126, target=34962)},
            'indices': acc(fi.reshape(-1), 'SCALAR', 5125, target=34963), 'material': 0 if nm == 'cohen_face' else 1}
    mesh = {'name': nm, 'primitives': [prim]}
    if morph:
        prim['targets'] = [{'POSITION': sparse_acc((deltas[k][used] @ B.T).astype(np.float32))} for k in CONTROLS]
        mesh['weights'] = [0.0] * len(CONTROLS); mesh['extras'] = {'targetNames': CONTROLS}
    meshes.append(mesh); nodes.append({'name': nm, 'mesh': len(meshes) - 1})
    print(nm, 'verts', len(used), 'tris', len(fi))

# test animation from the tracked clip (render7 weights_dump.pkl), head rotation on a root node
anims = []
try:
    WD = pickle.load(open(O + 'clip/out/weights_dump.pkl', 'rb'))
    seg = dict((s[0], s[1:]) for s in json.load(open(O + 'clip/segments.json'))['segments_s']).get(seg_name, (1.733, 5.233))
    fr = [f for f in sorted(WD) if seg[0] * 30 <= f < seg[1] * 30]
    t = (np.arange(len(fr)) / 30.0).astype(np.float32)
    W = np.array([[float(WD[f][0].get(k, 0.0)) for k in CONTROLS] for f in fr], np.float32)
    def quat(h):
        y, p, r = np.radians(h[0]), np.radians(h[1]), np.radians(h[2])
        cy, sy, cp, sp, cr, sr = np.cos(y/2), np.sin(y/2), np.cos(p/2), np.sin(p/2), np.cos(r/2), np.sin(r/2)
        return [sp*cy*cr - cp*sy*sr, cp*sy*cr + sp*cy*sr, cp*cy*sr - sp*sy*cr, cp*cy*cr + sp*sy*sr]
    Q = np.array([quat(WD[f][2]) for f in fr], np.float32)
    ti = acc(t, 'SCALAR', 5126, True); wi = acc(W.reshape(-1), 'SCALAR', 5126); qi = acc(Q, 'VEC4', 5126)
    anims.append({'name': 'spoken_line_test', 'samplers': [{'input': ti, 'output': wi, 'interpolation': 'LINEAR'},
                                                           {'input': ti, 'output': qi, 'interpolation': 'LINEAR'}],
                  'channels': [{'sampler': 0, 'target': {'node': 0, 'path': 'weights'}},
                               {'sampler': 1, 'target': {'node': len(nodes), 'path': 'rotation'}}]})
    print('animation frames', len(fr))
except FileNotFoundError:
    print('no weight dump: GLB without test animation')

root = {'name': 'cohen_v8_head', 'children': list(range(len(nodes)))}
nodes.append(root)
gl = {'asset': {'version': '2.0', 'generator': 'ModelForge cohen_v8 export_glb.py'},
      'scene': 0, 'scenes': [{'nodes': [len(nodes) - 1]}], 'nodes': nodes, 'meshes': meshes,
      'materials': [{'name': 'skin_neutral', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.62}, 'doubleSided': True},
                    {'name': 'hair', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.45}, 'doubleSided': True}],
      'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}], 'animations': anims}
js = json.dumps(gl, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
while len(blob) % 4: blob.append(0)
with open(out, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
    f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
    f.write(struct.pack('<II', len(blob), 0x004E4942)); f.write(bytes(blob))
print('wrote', out, round((12 + 16 + len(js) + len(blob)) / 1e6, 2), 'MB')
