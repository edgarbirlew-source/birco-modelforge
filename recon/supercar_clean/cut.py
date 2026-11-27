# 4) smooth borders: diffuse per-vertex class weights (paint/trim/glass), then cut triangles along the 0-level of the
# weight difference so borders follow a smooth curve instead of the scan's triangle sawtooth
ITER = int(__import__('os').environ.get('CUT_ITER', '8'))
uvl = bm.loops.layers.uv.active
F = np.array([[v.index for v in f.verts] for f in bm.faces]); assert F.shape[1] == 3
nvv = len(bm.verts); K = 4; CH = {0: 0, 1: 1, 2: 2, 4: 3}; ICH = [0, 1, 2, 4]
Wv = np.zeros((nvv, K)); fa = area
for k in range(K):
    m = cls == ICH[k]
    for c in range(3): np.add.at(Wv[:, k], F[m, c], fa[m])
lampv = np.zeros(nvv, bool); lampv[F[cls == 3].ravel()] = True
s = Wv.sum(1); s[s == 0] = 1; Wv /= s[:, None]
for it in range(ITER):
    L = np.zeros_like(Wv); np.add.at(L, ev[:, 0], Wv[ev[:, 1]]); np.add.at(L, ev[:, 1], Wv[ev[:, 0]])
    Wv = 0.5 * Wv + 0.5 * L / deg[:, None]
lab = np.array(ICH)[Wv.argmax(1)]
P = np.array([v.co[:] for v in bm.verts]); newP = []; ekey = {}
def epoint(i, j, a, b):
    key = (min(i, j), max(i, j))
    if key in ekey: return ekey[key]
    a, b = CH[a], CH[b]; di = Wv[i, a] - Wv[i, b]; dj = Wv[j, a] - Wv[j, b]; t = di / (di - dj) if di != dj else 0.5; t = min(max(t, 0.05), 0.95)
    idx = nvv + len(newP); newP.append(P[i] + t * (P[j] - P[i])); ekey[key] = idx; return idx
UV = np.array([[l[uvl].uv[:] for l in f.loops] for f in bm.faces]) if uvl else None
outF, outC, outUV = [], [], []; ncut = 0
for fi in range(len(F)):
    tri = F[fi]; c = cls[fi]
    if c == 3 or lampv[tri].any():
        outF.append(list(tri)); outC.append(c); outUV.append(UV[fi] if UV is not None else None); continue
    l = lab[tri]
    if len(set(l)) == 1:
        outF.append(list(tri)); outC.append(l[0]); outUV.append(UV[fi]); continue
    if len(set(l)) == 3:
        outF.append(list(tri)); outC.append(np.bincount(l).argmax() if False else c); outUV.append(UV[fi]); continue
    # two labels: the odd vertex is alone
    odd = next(k for k in range(3) if (l == l[k]).sum() == 1); i0, i1, i2 = tri[odd], tri[(odd + 1) % 3], tri[(odd + 2) % 3]
    A, B = lab[i0], lab[i1]; p1 = epoint(i0, i1, A, B); p2 = epoint(i0, i2, A, B)
    z = np.zeros((3, 2))
    outF += [[i0, p1, p2], [p1, i1, i2], [p1, i2, p2]]; outC += [A, B, B]; outUV += [z, z, z]; ncut += 1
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
