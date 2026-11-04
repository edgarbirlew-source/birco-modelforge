# usage: set_root.py IN.glb FITTED.glb STR_ALIGNED.glb T_bbox.npy OUT.glb -> IN with a root node carrying T_final (= T_icp @ T_bbox)
import sys, json, struct, numpy as np, trimesh
src, fit, ali, tb, out = sys.argv[1:6]
a = trimesh.load(fit, force='mesh', process=False); b = trimesh.load(ali, force='mesh', process=False)
X, Y = a.vertices, b.vertices; mx, my = X.mean(0), Y.mean(0); Xc, Yc = X - mx, Y - my
U, Sg, Vt = np.linalg.svd(Yc.T @ Xc); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt)); R = U @ D @ Vt
s = (Sg * np.diag(D)).sum() / (Xc ** 2).sum(); Ti = np.eye(4); Ti[:3, :3] = s * R; Ti[:3, 3] = my - s * R @ mx
print('icp resid', np.abs(X @ Ti[:3, :3].T + Ti[:3, 3] - Y).max())
T = Ti @ np.load(tb)
b0 = open(src, 'rb').read(); L = struct.unpack('<I', b0[12:16])[0]; j = json.loads(b0[20:20 + L]); rest = b0[20 + L:]
assert len(j['nodes']) == 1
j['nodes'].append(dict(name='g3_frame', matrix=T.T.ravel().tolist(), children=[0])); j['scenes'] = [dict(nodes=[1])]; j['scene'] = 0
js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(out, 'wb').write(b'glTF' + struct.pack('<II', 2, 20 + len(js) + len(rest)) + struct.pack('<I', len(js)) + b'JSON' + js + rest)
np.save(out + '.T_final.npy', T); print('wrote', out)
