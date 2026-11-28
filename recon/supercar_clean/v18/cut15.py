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
# v15: headlamp traced off the original's lamp (long swept "boomerang"), lamp-plane pixels at 1000 px/m (u to the left)
LAMP_PX = np.array([(182, 306), (300, 298), (372, 328), (438, 374), (478, 436), (506, 512), (486, 520), (446, 480), (408, 420), (380, 398), (320, 362), (236, 350), (184, 330)], float)
LS = float(os.environ.get('LAMP_SCALE', '1.18')); LAMP_PX = (LAMP_PX - (410, 395)) * LS + (410, 395)
LAMP = np.c_[-(LAMP_PX[:, 0] - 400) / 1000, (400 - LAMP_PX[:, 1]) / 1000]
DRL_PX = np.array([(190, 318), (300, 312), (372, 340), (428, 382), (462, 440), (492, 508)], float)
DRL_PX = (DRL_PX - (410, 395)) * LS + (410, 395)
DRL_UV = np.c_[-(DRL_PX[:, 0] - 400) / 1000, (400 - DRL_PX[:, 1]) / 1000]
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
    ok = (np.abs(p_ @ nn) < 0.08) & (np.linalg.norm(p_, axis=1) < 0.40)
    sd = sdpoly(np.c_[p_[ok] @ uu, p_[ok] @ vv], LAMP)
    w4 = np.clip(0.5 + sd / 0.02, 0, 1)
    ids = np.where(ok)[0]; Wv[ids, :4] *= (1 - w4)[:, None]; Wv[ids, 4] = w4
# --- v15: front fascia traced off the original: dark intakes with crisp edges, body-colour fangs (front projection |x|, y)
def sdrect(Q, x0, x1, y0, y1):
    dx = np.minimum(Q[:, 0] - x0, x1 - Q[:, 0]); dy = np.minimum(Q[:, 1] - y0, y1 - Q[:, 1]); return np.minimum(dx, dy)
FASCIA = np.array([(0.0, 0.335), (0.37, 0.335), (0.63, 0.44), (0.985, 0.445), (0.985, -0.3), (0.0, -0.3)])
FANG = np.array([(0.37, 0.336), (0.425, 0.336), (0.695, 0.13), (0.64, 0.12)])
fz = (G[:, 2] < -1.85) & (G[:, 1] < 0.50) & (Wv[:, 4] < 0.3) & (Wv[:, 2] < 0.3)
Q = np.c_[np.abs(G[fz, 0]), G[fz, 1]]
sd = np.minimum(sdpoly(Q, FASCIA), -sdpoly(Q, FANG)); w = np.clip(0.5 + sd / 0.03, 0, 1)
ids = np.where(fz)[0]; Wv[ids] = 0; Wv[ids, 0] = 1 - w; Wv[ids, 1] = w
# --- v15: rear: tail lamps traced off the original, dark centre panel + diffuser, body-colour corners and bar (rear projection)
TAIL = np.array([(0.48, 0.775), (0.52, 0.80), (0.60, 0.82), (0.80, 0.845), (0.90, 0.86), (0.95, 0.85), (0.965, 0.80), (0.955, 0.72), (0.92, 0.705), (0.80, 0.71), (0.66, 0.725), (0.52, 0.75)])
rz = (G[:, 2] > 1.90) & (G[:, 1] < 0.90) & (Wv[:, 2] < 0.3)
Q = np.c_[np.abs(G[rz, 0]), G[rz, 1]]
wl = np.clip(0.5 + sdpoly(Q, TAIL) / 0.02, 0, 1)
sds = np.maximum(sdrect(Q, -1, 0.73, -1, 0.755), sdrect(Q, 0.80, 0.92, 0.29, 0.36))
ws = np.clip(0.5 + sds / 0.03, 0, 1) * (1 - wl)
upper = Q[:, 1] > 0.835                                        # deck lip and above keep their classes
ids = np.where(rz)[0]; keep_ = upper & (wl < 0.01)
newW = np.zeros((len(ids), K)); newW[:, 3] = wl; newW[:, 1] = ws; newW[:, 0] = 1 - wl - ws
Wv[ids[~keep_]] = newW[~keep_]
# --- v14: windshield base is a clean line; below it a black cowl strip (wipers sit on it) ---
ZB_WS = float(os.environ.get('ZB_WS', '-1.11'))
zone = (np.abs(G[:, 0]) < 0.78) & (G[:, 1] > 0.80) & (G[:, 2] > -1.34) & (G[:, 2] < -0.95) & ((Wv[:, 2] + Wv[:, 1]) > 0.5)
t_ = np.clip(0.5 + (G[zone, 2] - ZB_WS) / 0.04, 0, 1)              # 1 = glass side
tot = Wv[zone, 1] + Wv[zone, 2]; Wv[zone, 2] = tot * t_; Wv[zone, 1] = tot * (1 - t_)
# --- v14: vents and louvre panels from the original's pockets, as clean black shapes (top view outlines) ---
import json as _json
# hood top stays body colour (the scan's cowl-hole patches go), except the designed vents and lamps
hz = (G[:, 1] > 0.70) & (G[:, 2] < -1.0) & (G[:, 2] > -2.05) & (np.abs(G[:, 0]) < 0.95) & ((Wv[:, 2] < 0.3) | (G[:, 2] < ZB_WS - 0.03))
Wv[hz, 0] += Wv[hz, 1] + Wv[hz, 2]; Wv[hz, 1] = 0; Wv[hz, 2] = 0
cz = (np.abs(G[:, 0]) < 0.74) & (G[:, 1] > 0.78) & (G[:, 2] > -1.42) & (G[:, 2] < -1.0) & (Wv[:, 2] < 0.5)   # cowl strip: one clean black band
tb = np.clip(0.5 + (G[cz, 2] + 1.255) / 0.04, 0, 1) * np.clip(0.5 + (0.60 - np.abs(G[cz, 0])) / 0.03, 0, 1)   # v15: strip ends clear of the hood vents
tot = Wv[cz, 0] + Wv[cz, 1]; Wv[cz, 1] = tot * tb; Wv[cz, 0] = tot * (1 - tb)
# wheel arches: one clean circular lip (black liner inside the arch, paint outside)
for cy, cz, ra in ((0.395, -1.269, 0.435), (0.39, 1.437, 0.445)):
    r_ = np.hypot(G[:, 1] - cy, G[:, 2] - cz); z_ = (np.abs(r_ - ra) < 0.10) & (np.abs(G[:, 0]) > 0.80) & (G[:, 1] > 0.15)   # v15: sides only (0.58 reached the hood top)
    t_ = np.clip(0.5 + (ra + 0.006 - r_[z_]) / 0.04, 0, 1)          # 1 = liner
    tot = Wv[z_, 0] + Wv[z_, 1]; Wv[z_, 1] = tot * t_; Wv[z_, 0] = tot * (1 - t_)
if os.environ.get('CUT_HOOK'): exec(open(os.environ['CUT_HOOK']).read())   # v22: designed class borders
VENTS = [v_ for v_ in _json.load(open(os.path.join(HERE, 'vents_top.json'))) if v_['area'] > 0.03 and not (abs(v_['x']) < 0.05 and v_['z'] < 0)]
for v_ in VENTS:
    pl = np.array(v_['poly'])
    for sgn in ((1, -1) if v_['x'] > 0.05 else (1,)):
        zone = G[:, 1] > 0.62
        sd = sdpoly(np.c_[G[zone, 0] * sgn, G[zone, 2]], pl)
        w1 = np.clip(0.5 + sd / 0.04, 0, 1); ids = np.where(zone)[0]
        keep_ = Wv[ids, 2] < 0.5                                  # never over glass
        ids, w1 = ids[keep_], w1[keep_]
        Wv[ids] *= (1 - w1)[:, None]; Wv[ids, 1] += w1
lab = np.array(ICH)[Wv.argmax(1)]
if os.environ.get('DUMP'): np.savez(os.environ['DUMP'], G=G, Wv=Wv, lab=lab)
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
