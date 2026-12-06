"""Kid avatar v3 (issue #663, Edgar 2026-12-06): an approved head joined to the shared kid body base by a lofted neck.
Body = ModelForge build (Hunyuan3D-2 from Edgar's headless body sheet, job 20261206T042506Z-6b7fa4), painted per vertex
from its texture (no confetti specks) and unlit like the head, skin matched to the head's skin. Head = the approved v7
head (vertex painted, 28 face shapes) with ears standing further out. Neck = a loft from the body's neck to the head's
neck, tangent to both, painted from both edges. Output: a static GLB for Rig it (then tools/kid_avatar_rig.mjs).
Run: python3 tools/kid_avatar_v3.py <body app_model.glb> <head glb> <out.glb>   (env JERSEY=r,g,b to recolour the top)
Reusable: every kid uses the same body base and steps; only the head file (and skin match) changes."""
import sys, os, io, json, struct, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from kid_avatar_lib import load, acc, components, boundary_loops, ring_by_angle, ear_flare
from PIL import Image
from scipy.spatial import cKDTree

BODY, HEAD, OUT = sys.argv[1:4]
CUT_Y = float(os.environ.get('CUT_Y', '1.272'))       # head neck cut (head frame, metres)
BODY_CUT = float(os.environ.get('BODY_CUT', '1.455'))  # body neck cut before scaling (below the stump cap)
GAP = float(os.environ.get('GAP', '0.015'))             # loft height
FWD = float(os.environ.get('FWD', '0.008'))            # head ring sits this far forward of the body ring
EAR_GAIN = float(os.environ.get('EAR_GAIN', '0.8'))
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# ---------------- head ----------------
H, Hb = load(HEAD)
def node(name): return next(i for i, n in enumerate(H['nodes']) if n.get('name') == name)
hn = node('head__v7_ears13_talk'); hp = H['meshes'][H['nodes'][hn]['mesh']]['primitives'][0]
HP = acc(H, Hb, hp['attributes']['POSITION']).astype(np.float64); HC = acc(H, Hb, hp['attributes']['COLOR_0']).astype(np.float64)
HI = acc(H, Hb, hp['indices']).reshape(-1, 3).astype(np.int64)
HT = [acc(H, Hb, t['POSITION']).astype(np.float64) for t in hp.get('targets', [])]
tnames = H['meshes'][H['nodes'][hn]['mesh']].get('extras', {}).get('targetNames', [])
HP2, einfo = ear_flare(HP, HI, EAR_GAIN, smooth=int(os.environ.get('EAR_SMOOTH', '20'))) if EAR_GAIN > 0 else (HP, [])
print('ears', einfo)
# scan spikes (a horn of hair at the back of the crown): points standing far off the local surface outside the ears go back
Tq = cKDTree(HP2[::5]); far = np.zeros(len(HP2), bool); Sm = HP2.copy()
cand = np.where(HP2[:, 1] > 1.40)[0]
for i in cand:
    nb = Tq.query_ball_point(HP2[i], 0.02); Sm[i] = HP2[::5][nb].mean(0)
dev = np.linalg.norm(HP2 - Sm, axis=1); r = np.linalg.norm((HP2 - np.array([0, 1.37, 0]))[:, [0, 2]], axis=1)
spike = (HP2[:, 1] > 1.40) & (dev > float(os.environ.get('SPIKE', '0.006')))
if spike.any():
    # only on the crown: lower down, the hair's own overhang above the ears stands off the skull and must stay
    wy = np.clip((HP2[:, 1] - float(os.environ.get('SPIKE_Y0', '1.425'))) / 0.03, 0, 1)
    w = (np.clip((dev - 0.004) / 0.006, 0, 1) * wy)[:, None]; HP2 = HP2 * (1 - w) + Sm * w
print('spike points pulled in', int(spike.sum()))
CS = float(os.environ.get('CROWN_SMOOTH', '0.7'))
if CS > 0:   # round 3: reviewers saw lumps on the crown; the top of the hair is evened toward its 2 cm mean surface
    for _ in range(2):
        Tq = cKDTree(HP2[::5]); Sm = HP2.copy()
        for i in cand: Sm[i] = HP2[::5][Tq.query_ball_point(HP2[i], 0.02)].mean(0)
        # (a 2 cm mean on the dome shrinks it under 1 mm: fine)
        wc = (CS * np.clip((HP2[:, 1] - 1.44) / 0.03, 0, 1))[:, None]; HP2 = HP2 * (1 - wc) + Sm * wc
# dark specks on the head's neck skin (below the ears, not hair): take the neighbours' colour
import scipy.sparse as sp
eh = np.concatenate([HI[:, [0, 1]], HI[:, [1, 2]], HI[:, [2, 0]]]); eh = np.concatenate([eh, eh[:, ::-1]])
Wh = sp.csr_matrix((np.ones(len(eh)), (eh[:, 0], eh[:, 1])), shape=(len(HP), len(HP))); Wh.data[:] = 1; dh = np.maximum(np.asarray(Wh.sum(1)).ravel(), 1)
low = HP2[:, 1] < 1.315
for _ in range(6):
    mh = (Wh @ HC) / dh[:, None]; bad = low & (HC.mean(1) < 0.6 * mh.mean(1)); HC[bad] = mh[bad]
    if not bad.any(): break

# cut: drop triangles with a corner below the cut, then keep the main piece
keepf = (HP2[HI][:, :, 1] >= CUT_Y).all(1)
lab = components(len(HP2), HI[keepf]); u, c = np.unique(lab[np.unique(HI[keepf])], return_counts=True); main = u[np.argmax(c)]
keepf &= (lab[HI[:, 0]] == main)
used = np.unique(HI[keepf]); remap = -np.ones(len(HP2), np.int64); remap[used] = np.arange(len(used))
hI = remap[HI[keepf]]; hP = HP2[used]; hC = HC[used]; hT = [t[used] for t in HT]
loops = boundary_loops(hI); ring_h = min(loops[:4], key=lambda L: hP[L][:, 1].mean())
# the head's lowest 1.5 cm of skin is evened out (scan marks along the old torn edge), fading to its own colour above
eh2 = np.concatenate([hI[:, [0, 1]], hI[:, [1, 2]], hI[:, [2, 0]]]); eh2 = np.concatenate([eh2, eh2[:, ::-1]])
Wh2 = sp.csr_matrix((np.ones(len(eh2)), (eh2[:, 0], eh2[:, 1])), shape=(len(hP), len(hP))); Wh2.data[:] = 1; dh2 = np.maximum(np.asarray(Wh2.sum(1)).ravel(), 1)
band = np.clip(1 - (hP[:, 1] - hP[ring_h][:, 1].max()) / 0.015, 0, 1) * (hC[:, 0] > hC[:, 2] * 1.3)
sm_c = hC.copy()
for _ in range(25): sm_c = 0.5 * sm_c + 0.5 * (Wh2 @ sm_c) / dh2[:, None]
hC = hC * (1 - band[:, None]) + sm_c * band[:, None]
# nape: the scan's hair stops in a hard line; fade it over about 1 cm like a tapered cut
NAPE = float(os.environ.get('NAPE_FADE', '1'))
if NAPE:
    nz = np.clip((-hP[:, 2] - 0.01) / 0.03, 0, 1) * np.clip(1 - np.abs(hP[:, 1] - 1.305) / 0.03, 0, 1) * (np.abs(hP[:, 0]) < 0.07)
    sm_n = hC.copy()
    for _ in range(40): sm_n = 0.5 * sm_n + 0.5 * (Wh2 @ sm_n) / dh2[:, None]
    hC = hC * (1 - nz[:, None]) + sm_n * nz[:, None]
print('head', len(hP), 'verts; cut ring', len(ring_h), 'y', hP[ring_h][:, 1].min().round(3), hP[ring_h][:, 1].max().round(3))

# ---------------- body ----------------
Bj, Bb = load(BODY); bp = Bj['meshes'][0]['primitives'][0]
BP = acc(Bj, Bb, bp['attributes']['POSITION']).astype(np.float64); UV = acc(Bj, Bb, bp['attributes']['TEXCOORD_0']).astype(np.float64)
BI = acc(Bj, Bb, bp['indices']).reshape(-1, 3).astype(np.int64)
rs = next(n for n in Bj['nodes'] if n.get('name') == 'mf_real_size'); BP = BP * rs['scale'][0] + np.array(rs['translation'])
im = Bj['images'][0]; v = Bj['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0)
TEX = np.asarray(Image.open(io.BytesIO(bytes(Bb[o:o + v['byteLength']]))).convert('RGB'), np.float64) / 255
th, tw = TEX.shape[:2]
def sample(uv):
    x = np.clip(uv[:, 0] * tw - 0.5, 0, tw - 1); y = np.clip(uv[:, 1] * th - 0.5, 0, th - 1)   # glTF uv: v down
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); x1 = np.minimum(x0 + 1, tw - 1); y1 = np.minimum(y0 + 1, th - 1); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    return (TEX[y0, x0] * (1 - fx) + TEX[y0, x1] * fx) * (1 - fy) + (TEX[y1, x0] * (1 - fx) + TEX[y1, x1] * fx) * fy
# pad the texture charts first (Hunyuan's atlas is confetti; unpadded chart edges bleed background specks)
from PIL import ImageDraw
mask = Image.new('L', (tw, th), 0); dr = ImageDraw.Draw(mask)
for tri in (UV[BI] * [tw, th]).tolist(): dr.polygon([tuple(x) for x in tri], fill=255)
cov = np.asarray(mask) > 0; T2 = TEX.copy()
for _ in range(12):
    if cov.all(): break
    acc_ = np.zeros_like(T2); n_ = np.zeros(cov.shape)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        sh = np.roll(np.roll(cov, dy, 0), dx, 1); acc_ += np.roll(np.roll(T2, dy, 0), dx, 1) * sh[..., None]; n_ += sh
    grow = ~cov & (n_ > 0); T2[grow] = acc_[grow] / n_[grow][:, None]; cov = cov | grow
TEX = T2
cen = (UV[BI[:, 0]] + UV[BI[:, 1]] + UV[BI[:, 2]]) / 3; ins = (UV[BI] * 0.7 + cen[:, None] * 0.3)
tc = (sample(cen) * 2 + sample(ins[:, 0]) + sample(ins[:, 1]) + sample(ins[:, 2])) / 5
area = np.linalg.norm(np.cross(BP[BI[:, 1]] - BP[BI[:, 0]], BP[BI[:, 2]] - BP[BI[:, 0]]), axis=1)
acc_c = np.zeros((len(BP), 3)); acc_w = np.zeros(len(BP))
for k in range(3): np.add.at(acc_c, BI[:, k], tc * area[:, None]); np.add.at(acc_w, BI[:, k], area)
BC = acc_c / np.maximum(acc_w, 1e-12)[:, None]
# weld: the build splits points along every texture-chart edge; painted per vertex, the charts are no longer needed
_, wid, inv_ = np.unique(np.round(BP, 6), axis=0, return_index=True, return_inverse=True); inv_ = inv_.ravel()
cw = np.zeros((len(wid), 3)); nw = np.zeros(len(wid)); np.add.at(cw, inv_, BC * acc_w[:, None]); np.add.at(nw, inv_, acc_w)
BP = BP[wid]; BC = cw / np.maximum(nw, 1e-12)[:, None]; BI = inv_[BI]; BI = BI[(BI[:, 0] != BI[:, 1]) & (BI[:, 1] != BI[:, 2]) & (BI[:, 0] != BI[:, 2])]
print('body welded', len(inv_), '->', len(BP), 'points')
import scipy.sparse as sp
e = np.concatenate([BI[:, [0, 1]], BI[:, [1, 2]], BI[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
W = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(BP), len(BP))); W.data[:] = 1; deg = np.maximum(np.asarray(W.sum(1)).ravel(), 1)
# skin or cloth per vertex (warm and above the shoes), cleaned by neighbour vote so edges don't zigzag
skin = ((BC[:, 0] - BC[:, 2] > 0.07) & (BC[:, 0] > 0.38) & (BP[:, 1] > 0.10)).astype(float)
for _ in range(int(os.environ.get('VOTE', '6'))): skin = ((W @ skin + skin) / (deg + 1) > 0.5).astype(float)
skin = skin > 0.5
# islands: a small patch of one kind inside the other (skin flecks on the shorts, cloth flecks on the arms) joins its surroundings
def islands(flag, min_area):
    f = flag[BI].all(1); lab_ = components(len(BP), BI[f]); vs = np.unique(BI[f]); out = flag.copy()
    a_ = np.zeros(len(BP)); np.add.at(a_, lab_[BI[f][:, 0]], area[f])
    small = vs[a_[lab_[vs]] < min_area]; out[small] = False
    lone = flag & ~np.isin(np.arange(len(BP)), vs); out[lone] = False
    return out
area = np.linalg.norm(np.cross(BP[BI[:, 1]] - BP[BI[:, 0]], BP[BI[:, 2]] - BP[BI[:, 0]]), axis=1) / 2
skin = islands(skin, 0.004); skin = ~islands(~skin, 0.004)
shoe = ~skin & (BP[:, 1] < float(os.environ.get('SHOE_Y', '0.16')))
# specks: a vertex far from the median of its same-kind neighbours takes their mean
for it in range(5):
    for kind in (skin, ~skin):
        Wk = W.multiply(kind[None, :]).tocsr(); dk = np.maximum(np.asarray(Wk.sum(1)).ravel(), 1)
        mean = (Wk @ BC) / dk[:, None]; bad = kind & (np.linalg.norm(BC - mean, axis=1) > 0.07); BC[bad] = mean[bad]
# pale or mixed rims along the skin/cloth edge take the colour of their own side from further in
edge = (W @ skin.astype(float)) / deg; edge = (edge > 0.01) & (edge < 0.99)
ring_ = edge.copy()
for _ in range(2): ring_ = ring_ | ((W @ ring_.astype(float)) > 0)
valid = ~ring_
for _ in range(10):
    for kind in (skin, ~skin):
        Wk = W.multiply((kind & valid)[None, :]).tocsr(); dk = np.asarray(Wk.sum(1)).ravel()
        fill = ~valid & kind & (dk > 0); BC[fill] = (Wk @ BC)[fill] / dk[fill][:, None]; valid = valid | fill
for _ in range(2):
    for kind in (skin, ~skin):
        Wk = W.multiply(kind[None, :]).tocsr(); dk = np.maximum(np.asarray(Wk.sum(1)).ravel(), 1)
        BC[kind] = (0.6 * BC + 0.4 * (Wk @ BC) / dk[:, None])[kind]
# shoes: one clean colour (the shoes' median) carrying only their smoothed shading
lum = BC.mean(1)
for _ in range(8): lum = 0.5 * lum + 0.5 * (W @ lum) / deg
if shoe.any():
    med = np.median(BC[shoe], 0) if os.environ.get('SHOE_WHITE', '1') != '1' else np.array([0.93, 0.93, 0.92])
    BC[shoe] = np.clip(med * np.clip(lum[shoe] / np.median(lum[shoe]), 0.9, 1.06)[:, None], 0, 1)
    # the build's soles carry stud-like bumps: smooth the shoes' shape (Taubin, shoe points only, open edges kept)
    ws_ = shoe.astype(float)
    for _ in range(int(os.environ.get('SHOE_SMOOTH', '25'))):
        for lam in (0.5, -0.53): BP = BP + (lam * ws_)[:, None] * ((W @ BP) / deg[:, None] - BP)
    # round 5: reviewers saw the white shoes as blobs: a grey rubber sole with a dark line along its top edge, and a
    # grey lace panel on the top of the forefoot, give them the usual sneaker read
    if os.environ.get('SHOE_DETAIL', '1') == '1':
        for sd_ in (1, -1):
            m_ = shoe & (np.sign(BP[:, 0]) == sd_)
            if not m_.any(): continue
            y0_ = BP[m_, 1].min(); hgt_ = np.ptp(BP[m_, 1]); zf_ = BP[m_, 2].max(); zb_ = BP[m_, 2].min(); ln_ = zf_ - zb_
            h_ = (BP[:, 1] - y0_) / max(hgt_, 1e-6); zt_ = (BP[:, 2] - zb_) / max(ln_, 1e-6)
            sole = m_ & (h_ < 0.24); line = m_ & (h_ >= 0.24) & (h_ < 0.29)
            lace = m_ & (h_ > 0.40) & (h_ < 0.72) & (zt_ > 0.58) & (zt_ < 0.92) & (np.abs(BP[:, 0] - np.median(BP[m_, 0])) < 0.25 * np.ptp(BP[m_, 0]))
            BC[sole] = np.array([0.74, 0.74, 0.72]); BC[line] = np.array([0.35, 0.35, 0.36]); BC[lace] = np.array([0.55, 0.56, 0.58])
        Ws_ = W.multiply(shoe[None, :]).tocsr(); ds_ = np.maximum(np.asarray(Ws_.sum(1)).ravel(), 1)
        for _ in range(3): BC[shoe] = (0.5 * BC + 0.5 * (Ws_ @ BC) / ds_[:, None])[shoe]   # soften the painted lines' saw teeth
# soft edge between skin and cloth (no saw teeth): both sides blend over about one ring
sf = skin.astype(float)
for _ in range(int(os.environ.get('EDGE_SMOOTH', '20'))): sf = 0.5 * sf + 0.5 * (W @ sf) / deg
sf = np.clip((sf - 0.3) / 0.4, 0, 1); sf = sf * sf * (3 - 2 * sf)   # one smooth contour instead of per-point teeth
SKINC = BC.copy(); CLOTHC = BC.copy()
for _ in range(14):
    for kind, arr in ((skin, SKINC), (~skin, CLOTHC)):
        Wk = W.multiply(kind[None, :]).tocsr(); dk = np.asarray(Wk.sum(1)).ravel(); m_ = ~kind & (dk > 0); arr[m_] = (Wk @ arr)[m_] / dk[m_][:, None]
BLEND = (sf, SKINC, CLOTHC)
# scale + place the body under the head
s = (CUT_Y - GAP) / BODY_CUT
BP = BP * s
br = (np.abs(BP[:, 1] - BODY_CUT * s) < 0.004)
bc = np.array([BP[br, 0].mean(), 0, BP[br, 2].mean()])
hc = np.array([hP[ring_h][:, 0].mean(), 0, hP[ring_h][:, 2].mean()])
BP += np.array([hc[0] - bc[0], 0, hc[2] - FWD - bc[2]])
print('body scale', round(s, 4), 'height to cut', round(BODY_CUT * s, 3))
# cut the stump cap
DROP = float(os.environ.get('CUT_DROP', '0.03'))   # cut the body's neck lower: the loft then has room to widen gently
keepb = (BP[BI][:, :, 1] <= BODY_CUT * s - DROP + 1e-6).all(1)
used = np.unique(BI[keepb]); rb = -np.ones(len(BP), np.int64); rb[used] = np.arange(len(used))
bI = rb[BI[keepb]]; bP = BP[used]; bC = BC[used]; bskin = skin[used]
ring_b = max(boundary_loops(bI)[:4], key=lambda L: bP[L][:, 1].mean())
# the cut leaves the ring's points at uneven heights (triangles under the cut): a zigzag that showed as a ragged jersey
# edge where the cut crosses the collar at the back. The ring's points go onto the cut height, and the row under them
# half-way, so the collar ends on a clean line
_yt = bP[ring_b, 1].max(); _rb = np.array(ring_b)
_nb = np.unique(bI[np.isin(bI, _rb).any(1)]); _nb = _nb[~np.isin(_nb, _rb)]
bP[_nb, 1] = 0.5 * bP[_nb, 1] + 0.5 * np.minimum(bP[_nb, 1] + (_yt - bP[_rb, 1]).mean(), _yt - 0.002)
bP[_rb, 1] = _yt
# skin match: body skin gets the head's skin level (linear gain per channel, from the neck/cheek skin of the head)
hskin = (hP[:, 1] > CUT_Y) & (hP[:, 1] < CUT_Y + 0.03) & (hC[:, 0] > hC[:, 2] * 1.4)
hcheek = (hP[:, 2] > 0.06) & (hP[:, 1] > 1.33) & (hP[:, 1] < 1.37) & (np.abs(hP[:, 0]) > 0.03)
MIX = float(os.environ.get('SKIN_MIX', '0.8')); target = (1 - MIX) * hC[hskin].mean(0) + MIX * hC[hcheek].mean(0)
bl = lin(bC); near = bskin & (bP[:, 1] > BODY_CUT * s - 0.12)
gain = target / bl[near].mean(0); print('skin gain', gain.round(3), 'target', target.round(3))
sfb, SK, CLc = (x[used] for x in BLEND); SKl = lin(SK) * gain; CLl = lin(CLc)
if os.environ.get('SKIN_HUE', '1') == '1':
    # the build's body skin is a greyer, mauve brown than his face: take his face colour itself and keep only the body's
    # own soft shading (lightness relative to its median), so arms, legs and neck read as the same boy
    target = target * np.array([float(x) for x in os.environ.get('SKIN_TINT', '1.12,1.05,1.03').split(',')])   # his face reads lighter and pinker than its own mean
    if os.environ.get('SKIN_SRGB', '168,131,111'):   # round 3: all three reviewers saw browner body skin; explicit pale pink skin
        target = lin(np.array([float(x) for x in os.environ.get('SKIN_SRGB', '168,131,111').split(',')]) / 255)
    lum_ = bl.mean(1); sh_ = np.clip(lum_ / np.median(lum_[near]), 0.82, 1.12)
    bl[bskin] = target * sh_[bskin, None]; lk_ = SKl.mean(1); SKl = target * np.clip(lk_ / np.median(lk_[near]), 0.82, 1.12)[:, None]
else: bl[bskin] = bl[bskin] * gain
J = os.environ.get('JERSEY')
if J:   # basketball kit: top and shorts in one team colour, keeping the cloth's shading (shoes stay)
    jc = lin(np.array([float(x) for x in J.split(',')]) / 255); up = bP[:, 1] > 0.16 * s
    cloth = ~bskin & up; ref = np.median(bl[cloth].mean(1))
    bl[cloth] = np.clip(jc[None] * (bl[cloth].mean(1) / ref)[:, None], 0, 1)
    CLl[up] = np.clip(jc[None] * (CLl[up].mean(1) / ref)[:, None], 0, 1)
edge_ = ((sfb > 0.02) & (sfb < 0.98)) | ((sfb >= 0.98) & ~bskin) | ((sfb <= 0.02) & bskin); edge_ &= bP[:, 1] > 0.16 * s; bl[edge_] = (sfb[edge_, None] * SKl[edge_] + (1 - sfb[edge_, None]) * CLl[edge_])
bC_lin = bl
# ---------------- neck loft ----------------
N, R = 160, 14
ctr_b = bP[ring_b].mean(0); ctr_h = hP[ring_h].mean(0)
RB = ring_by_angle(bP, ring_b, N, ctr_b); RH = ring_by_angle(hP, ring_h, N, ctr_h)
# tangents: body surface direction just under its cut, head surface direction just over its cut
Tb = cKDTree(bP); Th = cKDTree(hP)
def dir_from(Tr, PP, ring, dy):
    q = ring + np.array([0, dy, 0]); _, i = Tr.query(q); d = ring - PP[i]; return d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
tb = dir_from(Tb, bP, RB, -0.012); thd = -dir_from(Th, hP, RH, 0.012)
L = np.linalg.norm(RH - RB, axis=1)[:, None]
rows = []
for r in range(R + 1):
    t = r / R; h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t; h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
    rows.append(h00 * RB + h10 * L * tb + h01 * RH + h11 * L * thd)
# one more row tucked into each piece (5 mm along its surface, 1.5 mm inside) so no crack can show at either edge
def inset(ring, ctr, d): v = ring - ctr; v[:, 1] = 0; return ring - d * v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
rows = [inset(RB - tb * 0.006, ctr_b, 0.0015)] + rows + [inset(RH + thd * 0.006, ctr_h, 0.0015)]; R += 2
# relax the loft's inner rows: rings matched by angle round two different centres twist a little, which lit views show
# as diagonal streaks; the first and last three rows stay where they meet the body and the head
RR = np.array(rows); wr = np.sin(np.pi * np.clip((np.arange(len(rows)) - 1) / (len(rows) - 3), 0, 1)) ** 2   # 0 at the joins
for _ in range(int(os.environ.get('LOFT_RELAX', '12'))):
    nbm = 0.25 * (np.roll(RR, 1, 1) + np.roll(RR, -1, 1) + np.roll(RR, 1, 0) + np.roll(RR, -1, 0))
    RR = RR + (0.5 * wr)[:, None, None] * (nbm - RR)
# straighten the neck's side profile (the Hermite rows made an S that lit views showed as bands across the neck):
# vertical-only smoothing of the inner rows; then a gentle waist so the neck reads slimmer than the jaw
for _ in range(int(os.environ.get('LOFT_VSMOOTH', '40'))):
    RR[1:-1] = RR[1:-1] + (0.5 * wr[1:-1])[:, None, None] * (0.5 * (RR[:-2] + RR[2:]) - RR[1:-1])
WAIST = float(os.environ.get('NECK_WAIST', '0.07'))
if WAIST > 0:
    tt = np.clip((np.arange(len(RR)) - 1) / (len(RR) - 3), 0, 1); f = 1 - WAIST * np.sin(np.pi * tt) ** 1.5
    cc = RR.mean(1, keepdims=True); RR = cc + (RR - cc) * np.stack([f, np.ones_like(f), 0.5 + 0.5 * f], 1)[:, None, :]
rows = list(RR)
LP = np.concatenate(rows)
def ringcol(T, PP, CC, ring, ok):
    out = np.zeros((len(ring), 3))
    for k, q in enumerate(ring):
        nb = [i for i in T.query_ball_point(q, 0.008) if ok[i]]
        out[k] = CC[nb].mean(0) if nb else np.nan
    m = np.isnan(out[:, 0])
    if m.any(): out[m] = np.nanmean(out, 0)
    return out
hok = (hC[:, 0] > hC[:, 2] * 1.3) & (hC.mean(1) > 0.06)
cb = ringcol(Tb, bP, bC_lin, RB, bskin); ch = ringcol(Th, hP, hC, RH + thd * 0.004, hok)
def ringsmooth(c, k=4):
    for _ in range(k): c = (np.roll(c, 1, 0) + 2 * c + np.roll(c, -1, 0)) / 4
    return c
cb = ringsmooth(cb, 30); ch = ringsmooth(ch, 30)
sm = lambda t: 3 * t * t - 2 * t ** 3
LC = np.concatenate([(1 - sm(min(max((r - 1) / (R - 2), 0), 1))) * cb + sm(min(max((r - 1) / (R - 2), 0), 1)) * ch for r in range(R + 1)])
LI = []
for r in range(R):
    for k in range(N):
        a = r * N + k; b = r * N + (k + 1) % N; c2 = a + N; d = b + N; LI += [[a, b, d], [a, d, c2]]
LI = np.array(LI)
# orientation: normals must face out (away from the neck axis)
nrm = np.cross(LP[LI[:, 1]] - LP[LI[:, 0]], LP[LI[:, 2]] - LP[LI[:, 0]]); mid = LP[LI].mean(1); axis = mid - np.array([ctr_b[0], 0, ctr_b[2]]) * np.array([1, 0, 1]) - np.array([0, 1, 0]) * mid[:, 1:2]
if (np.sum(nrm * np.c_[axis[:, 0], np.zeros(len(axis)), axis[:, 2]], 1) < 0).mean() > 0.5: LI = LI[:, [0, 2, 1]]

# ---------------- write ----------------
G = {'asset': {'version': '2.0', 'generator': 'ModelForge kid_avatar_v3'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'buffers': [],
     'materials': [{'name': 'as_painted_vertex', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 1.0}, 'extensions': {'KHR_materials_unlit': {}}, 'extras': {'mf_as_painted': True}}],
     'extensionsUsed': ['KHR_materials_unlit']}
BUF = bytearray()
def add(arr, typ, comp, minmax=False, target=None):
    arr = np.ascontiguousarray(arr.astype({5126: np.float32, 5125: np.uint32}[comp]))
    while len(BUF) % 4: BUF.append(0)
    G['bufferViews'].append({'buffer': 0, 'byteOffset': len(BUF), 'byteLength': arr.nbytes, **({'target': target} if target else {})}); BUF.extend(arr.tobytes())
    a = {'bufferView': len(G['bufferViews']) - 1, 'componentType': comp, 'count': int(arr.shape[0]), 'type': typ}
    if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
    G['accessors'].append(a); return len(G['accessors']) - 1
def sparse(t):   # morph shapes only store the points they move (keeps the file small)
    t = np.asarray(t, np.float32); ix = np.where(np.abs(t).max(1) > 1e-7)[0].astype(np.uint32)
    if len(ix) == 0: ix = np.array([0], np.uint32)
    vals = np.ascontiguousarray(t[ix])
    def view_(arr):
        while len(BUF) % 4: BUF.append(0)
        G['bufferViews'].append({'buffer': 0, 'byteOffset': len(BUF), 'byteLength': arr.nbytes}); BUF.extend(arr.tobytes()); return len(G['bufferViews']) - 1
    a = {'componentType': 5126, 'count': int(len(t)), 'type': 'VEC3', 'min': np.minimum(t.min(0), 0).tolist(), 'max': np.maximum(t.max(0), 0).tolist(),
         'sparse': {'count': int(len(ix)), 'indices': {'bufferView': view_(ix), 'componentType': 5125}, 'values': {'bufferView': view_(vals)}}}
    G['accessors'].append(a); return len(G['accessors']) - 1
def mesh(name, P, I, C, targets=None, tn=None, extras=None):
    prim = {'attributes': {'POSITION': add(P, 'VEC3', 5126, True, 34962), 'COLOR_0': add(np.clip(C, 0, 1), 'VEC3', 5126, target=34962)}, 'indices': add(I.reshape(-1), 'SCALAR', 5125, target=34963), 'material': 0}
    if targets: prim['targets'] = [{'POSITION': sparse(t)} for t in targets]
    m = {'name': name, 'primitives': [prim]}
    if tn: m['extras'] = {'targetNames': tn}; m['weights'] = [0.0] * len(targets)
    G['meshes'].append(m); G['nodes'].append({'name': name, 'mesh': len(G['meshes']) - 1, **({'extras': extras} if extras else {})}); G['scenes'][0]['nodes'].append(len(G['nodes']) - 1)
mesh('body__kidbase', bP, bI, bC_lin, extras={'mf_layer': 'body'})
mesh('body__neck', LP, LI, LC, extras={'mf_layer': 'body'})
EAR_OBJ = os.environ.get('EAR_OBJ')   # MakeHuman CC0 base.obj: clean ears in place of his scanned ones
if EAR_OBJ:
    from kid_avatar_lib import ear_transplant
    n0 = len(hP); hP, hI, hC, erep = ear_transplant(hP, hI, hC, EAR_OBJ); print('ears', erep)
    hT = [np.vstack([t, np.zeros((len(hP) - n0, 3))]) for t in hT]
mesh('head__cohen_v7', hP, hI, hC, hT, tnames, extras={'mf_layer': 'head'})
for nm in ('eyes__v7', 'mouth__inside'):
    k = node(nm); p = H['meshes'][H['nodes'][k]['mesh']]['primitives'][0]
    P = acc(H, Hb, p['attributes']['POSITION']); I = acc(H, Hb, p['indices']).reshape(-1); Cc = acc(H, Hb, p['attributes']['COLOR_0'])[:, :3]
    tg = [acc(H, Hb, t['POSITION']) for t in p.get('targets', [])]
    mesh(nm, P, I, Cc, tg or None, H['meshes'][H['nodes'][k]['mesh']].get('extras', {}).get('targetNames') if tg else None, extras={'mf_layer': 'head'})
G['buffers'] = [{'byteLength': len(BUF)}]
js = json.dumps(G, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4); BUF += b'\0' * ((-len(BUF)) % 4)
open(OUT, 'wb').write(b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(BUF)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(BUF)) + b'BIN\0' + bytes(BUF))
print('wrote', OUT, os.path.getsize(OUT), 'bytes; tris', len(bI) + len(LI) + len(hI))
