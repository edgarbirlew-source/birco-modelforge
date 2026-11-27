# 4) smooth borders: diffuse per-vertex class weights (paint/trim/glass), then cut triangles along the 0-level of the
# weight difference so borders follow a smooth curve instead of the scan's triangle sawtooth
ITER = int(__import__('os').environ.get('CUT_ITER', '8'))
uvl = None
F = np.array([[v.index for v in f.verts] for f in bm.faces]); assert F.shape[1] == 3
nvv = len(bm.verts); K = 5; CH = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4}; ICH = [0, 1, 2, 3, 4]
Wv = np.zeros((nvv, K)); fa = area
for k in range(K):
    m = cls == ICH[k]
    for c in range(3): np.add.at(Wv[:, k], F[m, c], fa[m])
lampv = np.zeros(nvv, bool)
s = Wv.sum(1); s[s == 0] = 1; Wv /= s[:, None]
for it in range(ITER):
    L = np.zeros_like(Wv); np.add.at(L, ev[:, 0], Wv[ev[:, 1]]); np.add.at(L, ev[:, 1], Wv[ev[:, 0]])
    Wv = 0.5 * Wv + 0.5 * L / deg[:, None]
# --- v13: mirror-symmetric class field (left and right sides read the same) ---
from scipy.spatial import cKDTree
P0 = np.array([v.co[:] for v in bm.verts])
mi = cKDTree(P0).query(P0 * [-1, 1, 1])[1]
Wv = 0.5 * (Wv + Wv[mi])
# --- v13: clean headlamps, same shape on both sides (replaces the one-sided scanned lamp patch) ---
mu, uu, vv, nn = np.load(os.path.join(HERE, 'lampframe.npy'))
G = np.c_[P0[:, 0], P0[:, 2], -P0[:, 1]]                   # Blender -> glTF frame
LAMP = np.array([(695, 208), (700, 235), (455, 300), (360, 420), (332, 402), (425, 272)], float)
LAMP = np.c_[(LAMP[:, 0] - 450) / 1500, (300 - LAMP[:, 1]) / 1500]
def sdpoly(Q, poly):                                         # signed distance, + inside
    d = np.full(len(Q), np.inf); inside = np.zeros(len(Q), bool); n_ = len(poly)
    for k in range(n_):
        a_, b_ = poly[k], poly[(k + 1) % n_]; ab = b_ - a_
        t_ = np.clip(((Q - a_) @ ab) / (ab @ ab), 0, 1); d = np.minimum(d, np.linalg.norm(Q - (a_ + t_[:, None] * ab), axis=1))
        c1 = (a_[1] > Q[:, 1]) != (b_[1] > Q[:, 1]); xx = a_[0] + (Q[:, 1] - a_[1]) * ab[0] / (ab[1] + 1e-12)
        inside ^= c1 & (Q[:, 0] < xx)
    return np.where(inside, d, -d)
Wv[:, 4] = 0
for sgn in (1, -1):
    Gs = G * [sgn, 1, 1]; p_ = Gs - mu
    ok = (np.abs(p_ @ nn) < 0.05) & (np.linalg.norm(p_, axis=1) < 0.35)
    sd = sdpoly(np.c_[p_[ok] @ uu, p_[ok] @ vv], LAMP)
    w4 = np.clip(0.5 + sd / 0.008, 0, 1)
    ids = np.where(ok)[0]; Wv[ids, :4] *= (1 - w4)[:, None]; Wv[ids, 4] = w4
lab = np.array(ICH)[Wv.argmax(1)]
P = np.array([v.co[:] for v in bm.verts]); newP = []; ekey = {}
def epoint(i, j, a, b):
    key = (min(i, j), max(i, j))
    if key in ekey: return ekey[key]
    a, b = CH[a], CH[b]; di = Wv[i, a] - Wv[i, b]; dj = Wv[j, a] - Wv[j, b]; t = di / (di - dj) if di != dj else 0.5; t = min(max(t, 0.05), 0.95)
    idx = nvv + len(newP); newP.append(P[i] + t * (P[j] - P[i])); ekey[key] = idx; return idx
UV = None
outF, outC, outUV = [], [], []; ncut = 0
for fi in range(len(F)):
    tri = F[fi]; c = cls[fi]
    if False:
        outF.append(list(tri)); outC.append(c); outUV.append(None); continue
    l = lab[tri]
    if len(set(l)) == 1:
        outF.append(list(tri)); outC.append(l[0]); outUV.append(None); continue
    if len(set(l)) == 3:
        outF.append(list(tri)); outC.append(c if c != 4 else 0); outUV.append(None); continue
    # two labels: the odd vertex is alone
    odd = next(k for k in range(3) if (l == l[k]).sum() == 1); i0, i1, i2 = tri[odd], tri[(odd + 1) % 3], tri[(odd + 2) % 3]
    A, B = lab[i0], lab[i1]; p1 = epoint(i0, i1, A, B); p2 = epoint(i0, i2, A, B)
    z = np.zeros((3, 2))
    outF += [[i0, p1, p2], [p1, i1, i2], [p1, i2, p2]]; outC += [A, B, B]; outUV += [None, None, None]; ncut += 1
print('border triangles cut', ncut, 'new verts', len(newP))
allP = np.vstack([P, np.array(newP)]) if newP else P
bm2 = bmesh.new(); vs = [bm2.verts.new(p) for p in allP]; bm2.verts.ensure_lookup_table()
uv2 = bm2.loops.layers.uv.new('UVMap')
keep = []
for f, uvs, c in zip(outF, outUV, outC):
    try: nf_ = bm2.faces.new([vs[i] for i in f])
    except ValueError: continue
    keep.append(c)
    if uvs is not None:
        for lp, u in zip(nf_.loops, uvs): lp[uv2].uv = u
bm.free(); bm = bm2; cls = np.array(keep); print('faces', len(outF), 'kept', len(keep))
