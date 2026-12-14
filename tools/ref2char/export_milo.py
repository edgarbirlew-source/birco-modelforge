import sys, json, numpy as np; sys.path.insert(0, '/home/user/workspace/rc')
from skin import weights, bones_table
M = json.load(open(sys.argv[1] + '_mesh.json')); out = {'pos': [], 'nrm': [], 'uv': [], 'idx': [], 'wj': []}; off = 0
for p in M['parts']:
    P = np.array(p['P']); R, N1, _ = P.shape; flat = P.reshape(-1, 3)
    out['pos'] += (flat / 100.0).ravel().tolist(); out['nrm'] += np.array(p['Nrm']).reshape(-1, 3).ravel().tolist(); out['uv'] += np.array(p['uv']).reshape(-1, 2).ravel().tolist()
    out['wj'] += weights(p['name'], flat)
    for i in range(R - 1):
        for k in range(N1 - 1):
            a, b, c, d = i * N1 + k, i * N1 + k + 1, (i + 1) * N1 + k + 1, (i + 1) * N1 + k
            for t in ((a, b, c), (a, c, d)):
                q = flat[list(t)]; ar = np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0]))
                if ar > 1e-6:
                    nn = np.array(p['Nrm']).reshape(-1, 3)[list(t)].sum(axis=0); sg = np.dot(np.cross(q[1] - q[0], q[2] - q[0]), nn)
                    out['idx'] += [off + t[0], off + t[1], off + t[2]] if sg > 0 else [off + t[0], off + t[2], off + t[1]]
    off += R * N1
out['bones'] = {k: [v / 100.0 for v in val] for k, val in bones_table().items()}
json.dump(out, open(sys.argv[1] + '_export.json', 'w')); print('verts', off, 'tris', len(out['idx']) // 3)
