"""After Rig it (tools/kid_avatar_rig.mjs): smoother skin weights and the face moves.
- Body: geodesic weights (distance along the skin from each bone's own skin), lightly smoothed over the surface, so an
  arm never borrows from the hip it hangs next to. WEIGHTS=rigit keeps Rig it's weights (smoothed WEIGHT_SMOOTH times).
- Head, eyes, inside of the mouth: the head bone only. Neck loft: the body's weights at its foot, the head bone at its top.
- The head's face clips (blink, smile, the spoken line) are copied from the head file onto the new nodes.
Usage: python3 tools/kid_avatar_post.py <rigged.glb> <head glb (face clips)> <out.glb>"""
import sys, os, json, struct, numpy as np, scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
from kid_avatar_lib import load, acc
from scipy.spatial import cKDTree
RIG, HEAD, OUT = sys.argv[1:4]
J, B = load(RIG); B = bytearray(B)
def add(arr, typ, comp, minmax=False):
    arr = np.ascontiguousarray(arr.astype({5126: np.float32, 5121: np.uint8, 5125: np.uint32}[comp]))
    while len(B) % 4: B.append(0)
    J['bufferViews'].append({'buffer': 0, 'byteOffset': len(B), 'byteLength': arr.nbytes}); B.extend(arr.tobytes())
    a = {'bufferView': len(J['bufferViews']) - 1, 'componentType': comp, 'count': int(arr.shape[0]), 'type': typ}
    if minmax: a['min'] = arr.reshape(len(arr), -1).min(0).tolist(); a['max'] = arr.reshape(len(arr), -1).max(0).tolist()
    J['accessors'].append(a); return len(J['accessors']) - 1
joints = [J['nodes'][j]['name'] for j in J['skins'][0]['joints']]; NB = len(joints); HEADB = joints.index('head'); NECKB = joints.index('neck')
nodes = {n.get('name'): n for n in J['nodes'] if 'mesh' in n}
def prim(name): return J['meshes'][nodes[name]['mesh']]['primitives'][0]
def dense(p):
    jj = acc(J, B, p['attributes']['JOINTS_0']).astype(int); ww = acc(J, B, p['attributes']['WEIGHTS_0']).astype(np.float64)
    D = np.zeros((len(jj), NB)); np.add.at(D, (np.repeat(np.arange(len(jj)), 4), jj.ravel()), ww.ravel()); return D
def put(p, D):
    o = np.argsort(-D, 1)[:, :4]; w = np.take_along_axis(D, o, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-12)
    p['attributes']['JOINTS_0'] = add(o, 'VEC4', 5121); p['attributes']['WEIGHTS_0'] = add(w, 'VEC4', 5126)
# body: diffuse weights over the surface
bp = prim('body__kidbase'); P = acc(J, B, bp['attributes']['POSITION']).astype(np.float64); I = acc(J, B, bp['indices']).reshape(-1, 3).astype(np.int64)
D = dense(bp); BODY_TRIS = int(os.environ.get('BODY_TRIS', '230000'))
if len(I) > BODY_TRIS:
    # keeps the whole avatar under the full-detail character limit (Perceptifx character_viewer, 500,000 triangles)
    from kid_avatar_lib import decimate
    n0 = len(I); P, I, (Cd, D) = decimate(P, I, [acc(J, B, bp['attributes']['COLOR_0']), D], BODY_TRIS)
    bp['attributes']['POSITION'] = add(P, 'VEC3', 5126, True); bp['attributes']['COLOR_0'] = add(Cd.astype(np.float32), 'VEC%d' % Cd.shape[1], 5126)
    bp['indices'] = add(I.astype(np.uint32).ravel(), 'SCALAR', 5125); print('body triangles', n0, '->', len(I))
e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
W = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P), len(P))); W.data[:] = 1; deg = np.maximum(np.asarray(W.sum(1)).ravel(), 1)
if os.environ.get('WEIGHTS', 'geo') == 'geo':
    # Geodesic weights: each bone owns the skin nearest its own axis (seeds), then every point is weighted by how far
    # it is ALONG THE SURFACE from each bone's seeds. A hanging arm touches the hip in space but not along the skin, so
    # raising it no longer drags the hip and waist skin up with it (the torn shoulders of Rig it's weights).
    from scipy.sparse.csgraph import dijkstra
    ibm = acc(J, B, J['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4); jn = J['skins'][0]['joints']
    jp = np.array([np.linalg.inv(m.T)[:3, 3] for m in ibm])
    seg = []
    for k, j in enumerate(jn):
        kids = [jn.index(c) for c in J['nodes'][j].get('children', []) if c in jn]
        if kids: b = jp[kids[0]] if len(kids) == 1 else jp[k] + 0.6 * (np.mean(jp[kids], 0) - jp[k])
        else:
            par = next(i for i, jj in enumerate(jn) if k in [jn.index(c) for c in J['nodes'][jj].get('children', []) if c in jn])
            d = jp[k] - jp[par]; L = {'head': 0.2, 'foot': 0.12}.get(joints[k].split('.')[0], 0.09)
            b = jp[k] + L * d / np.linalg.norm(d) if joints[k].split('.')[0] != 'foot' else jp[k] + np.array([0, -0.04, 0.12])
        seg.append((jp[k], b))
    def segd(a, b):
        ab = b - a; t = ((P - a) @ ab) / max(ab @ ab, 1e-12); tc = np.clip(t, 0, 1)
        return np.linalg.norm(P - (a + tc[:, None] * ab), axis=1), t
    R = [segd(a, b) for a, b in seg]; SD = np.stack([r[0] for r in R], 1); o = np.sort(SD, 1)
    near = SD.argmin(1); seed = o[:, 0] < float(os.environ.get('SEED_RATIO', '0.6')) * o[:, 1]
    # a limb bone seeds only below its joint cap: the shoulder top and the tank's armhole stay with the chest
    T0 = float(os.environ.get('LIMB_T0', '0.25'))
    for k, nm in enumerate(joints):
        if nm.split('.')[0] in ('upperarm', 'thigh'): seed &= ~((near == k) & (R[k][1] < T0))
    el = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1) + 1e-7
    G = sp.csr_matrix((el, (e[:, 0], e[:, 1])), shape=(len(P), len(P)))
    GD = np.full((len(P), NB), np.inf)
    for k in range(NB):
        src = np.where(seed & (near == k))[0]
        if len(src): GD[:, k] = dijkstra(G, directed=False, indices=src, min_only=True)
    # an arm bone reaches no further than an arm's thickness from its own axis: the torso side it lies against stays put
    RA = float(os.environ.get('ARM_R', '0.05'))
    for k, nm in enumerate(joints):
        if nm.split('.')[0] in ('upperarm', 'forearm'): GD[SD[:, k] > RA, k] = np.inf
    # where arm and side touch, colour decides: skin goes with the arm, the jersey with the torso
    C0 = acc(J, B, bp['attributes']['COLOR_0']).astype(np.float64)[:, :3]
    cloth = (C0[:, 0] > 5 * C0[:, 1]) | (C0.max(1) < 0.05)  # linear colours: jersey R/G ~30, skin ~2
    ARMK = [k for k, nm in enumerate(joints) if nm.split('.')[0] in ('upperarm', 'forearm')]
    TORK = [k for k, nm in enumerate(joints) if nm in ('hips', 'spine', 'chest')]
    zone = (SD[:, ARMK].min(1) < 0.08) & (P[:, 1] < jp[joints.index('upperarm.L'), 1] - 0.05) & (P[:, 1] > jp[joints.index('hips'), 1])
    # bare skin below the armpit is always arm (the jersey covers the torso there): no skin flap stays behind
    zskin = ~cloth & (SD[:, ARMK].min(1) < 0.12) & (np.abs(P[:, 0]) > float(os.environ.get('PIT_X', '0.10'))) & (P[:, 1] < jp[joints.index('upperarm.L'), 1] - float(os.environ.get('PIT_SKIN', '0.02'))) & (P[:, 1] > jp[joints.index('hips'), 1])
    for k in TORK: GD[(zone & ~cloth) | zskin, k] = np.inf
    for k in ARMK: GD[zone & cloth, k] = np.inf
    SIG = float(os.environ.get('GEO_SIGMA', '0.02'))
    gm = GD.min(1, keepdims=True); ok = np.isfinite(gm[:, 0])
    Dg = np.exp(-np.clip(GD - np.where(ok[:, None], gm, 0), 0, 50 * SIG) / SIG); Dg[~np.isfinite(GD)] = 0
    Dg[Dg < np.exp(-3)] = 0; Dg /= np.maximum(Dg.sum(1, keepdims=True), 1e-12)
    D[ok] = Dg[ok]; print('geo weights: seeds', int(seed.sum()), 'unreached', int((~ok).sum()))
    # the image-to-3D body fused the hanging arms to the torso side below the armpit: cut those faces, or a raised arm
    # pulls them into a sheet. The cut is hidden between arm and side while the arms hang.
    ARMB = [k for k, nm in enumerate(joints) if nm.split('.')[0] in ('upperarm', 'forearm', 'hand')]
    TORB = [k for k, nm in enumerate(joints) if nm in ('hips', 'spine', 'chest')]
    aw = D[:, ARMB].sum(1); tw = D[:, TORB].sum(1); ycut = jp[joints.index('upperarm.L'), 1] - float(os.environ.get('PIT_DROP', '0.07'))
    fa = aw[I] > 0.5; ft = tw[I] > 0.5; web = fa.any(1) & ft.any(1) & (P[I][:, :, 1].max(1) < ycut)
    if os.environ.get('FUSED_CUT', '1') == '0': web[:] = False
    if os.environ.get('WEB_DBG') and web.any(): wc_ = P[I[web]].mean(1); print('web at', np.round(np.percentile(wc_, [0, 50, 100], 0), 3).tolist(), 'ycut', round(float(ycut), 3))
    if web.any():
        Iold = I; I = I[~web]; bp['indices'] = add(I.astype(np.uint32).ravel(), 'SCALAR', 5125)
        print('cut fused arm-side faces', int(web.sum()))
        # close each side's opening: the arm's open seam and the torso's open seam each get their own fan cap
        from kid_avatar_lib import boundary_loops
        cutv = set(np.unique(Iold[web]).tolist()); C = acc(J, B, bp['attributes']['COLOR_0']).astype(np.float64)
        Cn = C.shape[1]; newP, newC, newD, newF = [], [], [], []; nv = len(P)
        for L in boundary_loops(I):
            if not any(v in cutv for v in L): continue
            L = np.array(L); side = aw[L] > 0.5
            k0 = int(np.argmax(side != np.roll(side, 1))) if (side != side[0]).any() else 0; L = np.roll(L, -k0); side = np.roll(side, -k0)
            runs, cur = [], [L[0]]
            for v, sd, ps in zip(L[1:], side[1:], side[:-1]):
                if sd != ps: runs.append(cur); cur = []
                cur.append(v)
            runs.append(cur)
            for r in runs:
                if len(r) < 3: continue
                r = np.array(r); c = P[r].mean(0); ci = nv + len(newP)
                newP.append(c); newC.append(C[r].mean(0)); newD.append(D[r].mean(0))
                ring = np.append(r, r[0]) if len(r) == len(L) else r
                for a_, b_ in zip(ring[:-1], ring[1:]): newF.append((b_, a_, ci))
        if newP:
            P = np.vstack([P, newP]); C = np.vstack([C, newC]); D = np.vstack([D, newD]); I = np.vstack([I, np.array(newF)])
            bp['attributes']['POSITION'] = add(P, 'VEC3', 5126, True); bp['attributes']['COLOR_0'] = add(C.astype(np.float32), 'VEC%d' % Cn, 5126)
            bp['indices'] = add(I.astype(np.uint32).ravel(), 'SCALAR', 5125); print('caps', len(newP), 'faces', len(newF))
            cloth = np.concatenate([cloth, np.zeros(len(P) - len(cloth), bool)])   # cap centres are not cloth
        e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
        W = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P), len(P))); W.data[:] = 1
        deg = np.maximum(np.asarray(W.sum(1)).ravel(), 1)
    # the jersey and shorts keep the image-to-3D shading blotches (a mottled stripe down the side): even them out
    CI = int(os.environ.get('CLOTH_SMOOTH', '40'))
    if CI:
        core = cloth.copy()   # the jersey's soft edge band stays as painted: smoothing it by a hard colour test made teeth
        for _ in range(4): core = core & (np.asarray(W @ (~core).astype(float)).ravel() == 0)
        cloth = core
        Wc = W.multiply(cloth[:, None]).multiply(cloth[None, :]).tocsr(); dc = np.maximum(np.asarray(Wc.sum(1)).ravel(), 1)
        Cc = acc(J, B, bp['attributes']['COLOR_0']).astype(np.float64)
        for _ in range(CI): Cs = (Wc @ Cc) / dc[:, None]; Cc[cloth] = 0.5 * Cc[cloth] + 0.5 * Cs[cloth]
        bp['attributes']['COLOR_0'] = add(Cc.astype(np.float32), 'VEC%d' % Cc.shape[1], 5126)
ITER = int(os.environ.get('WEIGHT_SMOOTH', '10'))
for _ in range(ITER): D = 0.5 * D + 0.5 * (W @ D) / deg[:, None]
put(bp, D)
# a slim 12-year-old: arms drawn in toward their bones (the image-to-3D body came out with a grown-up's arms)
SLIM = float(os.environ.get('ARM_SLIM', '0.88'))
if SLIM < 1 and 'seg' in globals():
    off = np.zeros_like(P)
    for k, nm in enumerate(joints):
        if nm.split('.')[0] not in ('upperarm', 'forearm'): continue
        a_, b_ = seg[k]; ab = b_ - a_; t = np.clip(((P - a_) @ ab) / (ab @ ab), 0, 1); Q = a_ + t[:, None] * ab
        off += D[:, k:k + 1] * (P - Q)
    P = P - (1 - SLIM) * off; bp['attributes']['POSITION'] = add(P, 'VEC3', 5126, True)
# head pieces: head bone only
for nm in ('head__cohen_v7', 'eyes__v7', 'mouth__inside'):
    p = prim(nm); n = J['accessors'][p['attributes']['POSITION']]['count']; Dh = np.zeros((n, NB)); Dh[:, HEADB] = 1; put(p, Dh)
# neck loft: rows go up; body weights at the foot fading to the head bone at the top
lp = prim('body__neck'); LP = acc(J, B, lp['attributes']['POSITION']).astype(np.float64)
_, ib = cKDTree(P).query(LP); Db = D[ib]
y0, y1 = LP[:, 1].min(), LP[:, 1].max(); t = np.clip((LP[:, 1] - y0) / (y1 - y0), 0, 1); t = t * t * (3 - 2 * t)
Dn = Db * (1 - t[:, None]); Dn[:, HEADB] += t; put(lp, Dn)
# face clips from the head file
H, Hb = load(HEAD); hn = {n.get('name'): i for i, n in enumerate(H['nodes'])}
target_of = {hn['head__v7_ears13_talk']: nodes_ix for nodes_ix in [next(i for i, n in enumerate(J['nodes']) if n.get('name') == 'head__cohen_v7' and 'mesh' in n)]}
target_of[hn['mouth__inside']] = next(i for i, n in enumerate(J['nodes']) if n.get('name') == 'mouth__inside' and 'mesh' in n)
for an in H.get('animations', []):
    smp, ch = [], []
    for c in an['channels']:
        if c['target'].get('node') not in target_of: continue
        s = an['samplers'][c['sampler']]; inp = acc(H, Hb, s['input']); out = acc(H, Hb, s['output'])
        smp.append({'input': add(inp, 'SCALAR', 5126, True), 'output': add(out, 'SCALAR', 5126), 'interpolation': s.get('interpolation', 'LINEAR')})
        ch.append({'sampler': len(smp) - 1, 'target': {'node': target_of[c['target']['node']], 'path': c['target']['path']}})
    if ch: J['animations'].append({'name': 'face_' + an['name'], 'samplers': smp, 'channels': ch})
# smooth normals for every piece, shared where pieces meet (body, neck, head): lit views show no facets or seams
NM = ('body__kidbase', 'body__neck', 'head__cohen_v7', 'eyes__v7', 'mouth__inside')
allP, allN, spans = [], [], []
for nm in NM:
    p_ = prim(nm); Pp = acc(J, B, p_['attributes']['POSITION']).astype(np.float64); Ip = acc(J, B, p_['indices']).reshape(-1, 3).astype(np.int64)
    fn = np.cross(Pp[Ip[:, 1]] - Pp[Ip[:, 0]], Pp[Ip[:, 2]] - Pp[Ip[:, 0]]); Np = np.zeros_like(Pp)
    for c in range(3): np.add.at(Np, Ip[:, c], fn)
    spans.append((nm, len(allP) and sum(len(x) for x in allP), len(Pp))); allP.append(Pp); allN.append(Np)
AP = np.vstack(allP); AN = np.vstack(allN)
_, inv = np.unique(np.round(AP / 0.0002).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel()
SN = np.zeros((inv.max() + 1, 3)); np.add.at(SN, inv, AN); AN = SN[inv]
# the neck loft's first and last rows are tucked inside the body and head: they must not tilt the visible rows' normals;
# its edge rows take the body's and the head's own normals so the joins shade as one surface
NR = len(allP[1]) // 160
lrow = np.arange(len(allP[1])) // 160
nb_ = allN[0] / np.maximum(np.linalg.norm(allN[0], axis=1, keepdims=True), 1e-12); nh_ = allN[2] / np.maximum(np.linalg.norm(allN[2], axis=1, keepdims=True), 1e-12)
lp = prim('body__neck'); LI = acc(J, B, lp['indices']).reshape(-1, 3).astype(np.int64)
vis = ~np.isin(lrow[LI], [0, NR - 1]).any(1)
fn = np.cross(allP[1][LI[vis, 1]] - allP[1][LI[vis, 0]], allP[1][LI[vis, 2]] - allP[1][LI[vis, 0]]); LN = np.zeros_like(allP[1])
for c in range(3): np.add.at(LN, LI[vis, c], fn)
LN /= np.maximum(np.linalg.norm(LN, axis=1, keepdims=True), 1e-12)
_, ib_ = cKDTree(allP[0]).query(allP[1]); _, ih_ = cKDTree(allP[2]).query(allP[1])
for r_, (src, wgt_) in {0: (nb_, 1), 1: (nb_, 1), 2: (nb_, 0.5), NR - 3: (nh_, 0.5), NR - 2: (nh_, 1), NR - 1: (nh_, 1)}.items():
    m_ = lrow == r_; idx_ = ib_[m_] if src is nb_ else ih_[m_]; LN[m_] = (1 - wgt_) * LN[m_] + wgt_ * src[idx_]
off_ = 0
for i, nm in enumerate(NM):
    n = len(allP[i]); Nn = AN[off_:off_ + n] if i < 3 else allN[i]; off_ += n
    if nm == 'body__neck': Nn = LN
    Nn = Nn / np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-12)
    prim(nm)['attributes']['NORMAL'] = add(Nn, 'VEC3', 5126)
# drop the replaced data: keep only accessors and buffer views still in use, packed into a new buffer
used = set()
for m in J['meshes']:
    for p in m['primitives']:
        used |= set(p['attributes'].values()); used.add(p['indices']) if 'indices' in p else None
        for t in p.get('targets', []): used |= set(t.values())
for sk in J.get('skins', []): used.add(sk['inverseBindMatrices']) if 'inverseBindMatrices' in sk else None
for an in J.get('animations', []):
    for s_ in an['samplers']: used |= {s_['input'], s_['output']}
amap = {o: n for n, o in enumerate(sorted(used))}; NA = []
for o in sorted(used): NA.append(J['accessors'][o])
bvs = set()
for a in NA:
    if 'bufferView' in a: bvs.add(a['bufferView'])
    if 'sparse' in a: bvs |= {a['sparse']['indices']['bufferView'], a['sparse']['values']['bufferView']}
for im in J.get('images', []): bvs.add(im['bufferView']) if 'bufferView' in im else None
bmap = {}; NB2 = bytearray(); NV = []
for o in sorted(bvs):
    v = dict(J['bufferViews'][o]); off = v.get('byteOffset', 0)
    while len(NB2) % 4: NB2.append(0)
    chunk = B[off:off + v['byteLength']]; v['byteOffset'] = len(NB2); NB2.extend(chunk); bmap[o] = len(NV); NV.append(v)
for a in NA:
    if 'bufferView' in a: a['bufferView'] = bmap[a['bufferView']]
    if 'sparse' in a: a['sparse']['indices']['bufferView'] = bmap[a['sparse']['indices']['bufferView']]; a['sparse']['values']['bufferView'] = bmap[a['sparse']['values']['bufferView']]
for im in J.get('images', []):
    if 'bufferView' in im: im['bufferView'] = bmap[im['bufferView']]
for m in J['meshes']:
    for p in m['primitives']:
        p['attributes'] = {k: amap[v] for k, v in p['attributes'].items()}
        if 'indices' in p: p['indices'] = amap[p['indices']]
        if 'targets' in p: p['targets'] = [{k: amap[v] for k, v in t.items()} for t in p['targets']]
for sk in J.get('skins', []):
    if 'inverseBindMatrices' in sk: sk['inverseBindMatrices'] = amap[sk['inverseBindMatrices']]
for an in J.get('animations', []):
    for s_ in an['samplers']: s_['input'] = amap[s_['input']]; s_['output'] = amap[s_['output']]
J['accessors'] = NA; J['bufferViews'] = NV; B = NB2
J['buffers'] = [{'byteLength': len(B)}]
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4); B += b'\0' * ((-len(B)) % 4)
open(OUT, 'wb').write(b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(B)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(B)) + b'BIN\0' + bytes(B))
print('wrote', OUT, os.path.getsize(OUT), 'clips', [a['name'] for a in J['animations']])
