# Cohen ear-only revision on the APPROVED v7 head (Edgar 2026-11-29 21:34Z).
# Baseline = v8/head_geo_c.npz + head_col.npy (re-rendering cohen_head_review_2.jpg from them is pixel-identical).
# Nothing outside the two ear zones moves: the head is refined (flat midpoint splits, so the surface and paint are
# unchanged) only around each ear, then each ear is grown out of the SAME surface (no separate shell, so no gap).
# Each ear is fitted on its own from his photos (no mirroring):
#   outline + upper root + lobe attachment: traced on his profile photo of that side (cells of an 80 mm gridded crop)
#   how far it sticks out (angle about the root line): his straight-front photo 11, outer edge of each ear
#   folds: his own painted ear (photo pixels already on the mesh) high-passed into relief, plus a rolled helix rim
# Usage: python ears9.py out.npz            (writes V, F, col, eyeV, eyeF, n_base, ear masks)
import sys, json, numpy as np, cv2, trimesh, open3d as o3d
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
O = '/tmp/claude-0/cohen/v8/'; FFULL = None
sys.path.insert(0, '/tmp/claude-0/cohen/src')
from hr import FFULL
G = np.load(O + 'head_geo_c.npz'); V0 = G['V'].copy(); F0 = G['F'].copy(); COL0 = np.load(O + 'head_col.npy')
nS = int(G['nS']); xa, ya, fw = G['xa'], G['ya'], G['fwd']; NB = len(V0)
CAM = np.load(O + 'paint_cams.npy', allow_pickle=True).item()
ANN = json.load(open(__file__.replace('ears13.py', 'ear_trace.json')))
import os
for _k in ('A_234', 'B_454'): ANN[_k].update(json.loads(os.environ.get('EAR_PATCH', '{}')))   # quick A/B overrides
COLH = np.nan_to_num(COL0[:NB], nan=0.5)                      # head paint (eyes appended after)

# ---- 1. refine around the ears (red-green midpoint splits: conforming, surface unchanged) -------------------------
def refine(V, F, C, fmask):
    E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
    split = {tuple(e) for e in np.sort(np.r_[F[fmask][:, [0, 1]], F[fmask][:, [1, 2]], F[fmask][:, [2, 0]]], 1)}
    keys = sorted(split); mid = {k: len(V) + i for i, k in enumerate(keys)}
    K = np.array(keys); V = np.r_[V, (V[K[:, 0]] + V[K[:, 1]]) / 2]; C = np.r_[C, (C[K[:, 0]] + C[K[:, 1]]) / 2]
    out = []
    for a, b, c in F:
        m = [mid.get(tuple(sorted(e))) for e in ((a, b), (b, c), (c, a))]
        n = sum(x is not None for x in m)
        if n == 0: out.append((a, b, c))
        elif n == 3: ab, bc, ca = m; out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        elif n == 1:
            i = [x is not None for x in m].index(True); v = (a, b, c); p = m[i]
            out += [(v[i], p, v[(i + 2) % 3]), (p, v[(i + 1) % 3], v[(i + 2) % 3])]
        else:
            i = [x is None for x in m].index(True); v = (a, b, c)        # edge i unsplit: v[i]-v[i+1]
            p1, p2 = m[(i + 1) % 3], m[(i + 2) % 3]                     # mid of v[i+1]v[i+2], mid of v[i+2]v[i]
            out += [(v[i], v[(i + 1) % 3], p1), (v[i], p1, p2), (p2, p1, v[(i + 2) % 3])]
    return V, np.array(out), C

def ear_centre(s): return V0[nS + s] - fw * 0.014 - ya * 0.008
V, F, C = V0.copy(), F0.copy(), COLH.copy()
for R_ in (0.034, 0.030, 0.027):   # third pass: ~0.3 mm triangles on the ear for sharp folds and photo detail
    cen = np.r_[[ear_centre(234)], [ear_centre(454)]]
    fc = V[F].mean(1); d = np.min(np.linalg.norm(fc[:, None] - cen[None], axis=2), 1)
    V, F, C = refine(V, F, C, d < R_)
print('refined verts', len(V), 'faces', len(F), '(base', NB, ')')
mesh = trimesh.Trimesh(V, F, process=False); N = mesh.vertex_normals.copy()
scene = o3d.t.geometry.RaycastingScene(); scene.add_triangles(o3d.core.Tensor(V.astype(np.float32)), o3d.core.Tensor(F.astype(np.uint32)))

def proj(k, P):
    R, t = CAM[k]; pc = P @ R.T + t; return pc[:, :2] / pc[:, 2:] * FFULL + [1500, 2000], pc[:, 2]
def cell2px(k, s, pts):
    b = np.load(ANN['box_dir'] + 'fbox_%02d_%d.npy' % (k, s)); pts = np.asarray(pts, float)
    return np.c_[b[0] + pts[:, 0] / 10 * (b[2] - b[0]), b[1] + pts[:, 1] / 10 * (b[3] - b[1])]
def hit(k, px):
    R, t = CAM[k]; o = -R.T @ t; d = np.c_[(px - [1500, 2000]) / FFULL, np.ones(len(px))] @ R; d /= np.linalg.norm(d, axis=1, keepdims=True)
    r = scene.cast_rays(o3d.core.Tensor(np.c_[np.tile(o, (len(px), 1)), d].astype(np.float32)))['t_hit'].numpy()
    return o[None] + d * r[:, None]

# ---- 2. per-ear fit ---------------------------------------------------------------------------------------------
Vn = V.copy(); Cn = C.copy(); EARM = np.zeros(len(V)); info = {}
Lap = None
for key, s in (('A_234', 234), ('B_454', 454)):
    a = ANN[key]; k = a['profile_photo']; sg = np.sign((V0[nS + s] - V0[nS + 1]) @ xa); lat = xa * sg
    poly = cell2px(k, s, a['outline']).astype(np.float32)
    root = hit(k, cell2px(k, s, [a['upper_root']]))[0]; lobe = hit(k, cell2px(k, s, [a['lobe_attach']]))[0]
    uv, _ = proj(k, V); R, t = CAM[k]; cc = -R.T @ t
    facing = ((cc[None] - V) * N).sum(1) > 0
    side = ((V - V0[nS + 1]) @ xa) * sg > 0.03
    sd = np.array([cv2.pointPolygonTest(poly, (float(u), float(v)), True) for u, v in uv])     # px, + inside
    mm_per_px = np.linalg.norm(root - lobe) * 1000 / np.linalg.norm(np.diff(proj(k, np.r_[[root], [lobe]])[0], axis=0))
    inside = (sd > 0) & facing & side
    # hinge frame in the (fwd, up) plane: line root->lobe; a = distance behind it, b = along it
    hz = lambda P: np.c_[(P - root) @ fw, (P - root) @ ya]
    h2 = hz(lobe[None])[0]; hl = np.linalg.norm(h2); hu = h2 / hl; hn = np.array([hu[1], -hu[0]])   # hn: perpendicular
    if hn @ np.array([-1.0, 0.0]) < 0: hn = -hn                                                    # hn points backward
    Q = hz(V); A = Q @ hn; Bp = np.clip(Q @ hu, 0, hl) / hl
    th = np.radians(a['angle_deg'])
    surf_lat = lambda P: (P - root) @ lat
    # flap: rotate the traced (profile) footprint out about the root line, stretched by 1/cos so the profile still matches
    Pin = np.where(inside)[0]
    back3 = hn[0] * fw + hn[1] * ya; back3 /= np.linalg.norm(back3)                               # world "behind the hinge"
    up3 = hu[0] * fw + hu[1] * ya
    Am = np.clip(A[Pin], 0, None)
    Hl = np.interp(Bp[Pin], [0, 1], [0.0, float((lobe - root) @ lat)])                            # hinge lateral, root->lobe
    flap = root[None] + up3[None] * (Q[Pin] @ hu)[:, None] + lat[None] * Hl[:, None] + back3[None] * Am[:, None] \
        + lat[None] * (Am * np.tan(th))[:, None]
    # never inside the head
    flap_lat = (flap - root) @ lat; s_lat = surf_lat(V[Pin]); flap += lat[None] * np.maximum(s_lat + 0.0008 - flap_lat, 0)[:, None]
    # ramp in from the root line (front of the ear stays on the head)
    wr = np.clip(Am / a.get('root_ramp_m', 0.005), 0, 1) ** 1.2
    D = np.zeros((len(V), 3)); D[Pin] = (flap - V[Pin]) * wr[:, None]
    # relief: his own painted ear, high-passed (bright ridges up, dark bowls down), plus a rolled helix rim
    L = C @ [0.30, 0.59, 0.11]
    if Lap is None:
        E_ = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; Aj = coo_matrix((np.ones(len(E_)), (E_[:, 0], E_[:, 1])), shape=(len(V),) * 2).tocsr()
        Aj = ((Aj + Aj.T) > 0).astype(float); Lap = diags(1 / np.maximum(np.asarray(Aj.sum(1)).ravel(), 1)) @ Aj
    Lb = L.copy()
    for _ in range(25): Lb = Lap @ Lb
    rel = np.clip((L - Lb) / 0.06, -1, 1) * a['relief_m']
    for _ in range(a.get('relief_smooth', 3)): rel = Lap @ rel
    mmin = sd * mm_per_px / 1000                                         # metres inside the outline
    rim = a['rim_m'] * np.exp(-((mmin - 0.0022) / 0.0014) ** 2) - a['rim_m'] * 0.6 * np.exp(-((mmin - 0.0055) / 0.0016) ** 2)
    concha = -a['concha_m'] * np.clip((Lb - L) / 0.05, 0, 1) * np.clip((mmin - 0.004) / 0.004, 0, 1)
    for _ in range(4): concha = Lap @ concha
    nflap = lat * np.cos(th) + back3 * np.sin(th)                       # outward normal of the flap
    # ears10 (Edgar 22:14Z "way more detail"): his PHOTO pixels on the ear (sharp), anatomy sculpted from traces on that photo
    ph = cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg' % k)[..., ::-1].astype(np.float32) / 255
    smp = lambda P: np.stack([cv2.remap(ph[..., c], P[:, 0:1].astype(np.float32), P[:, 1:2].astype(np.float32), cv2.INTER_LINEAR)[:, 0] for c in range(3)], 1)
    Cph = smp(uv[Pin]); Lp = L.copy(); Lp[Pin] = Cph @ [0.30, 0.59, 0.11]
    Lpb = Lp.copy()
    for _ in range(30): Lpb = Lap @ Lpb
    rel = np.clip((Lp - Lpb) / 0.08, -1, 1) * a['relief_m']
    for _ in range(a.get('relief_smooth', 1)): rel = Lap @ rel
    def poly_d(pts):   # metres inside a traced polygon (+ inside)
        pp = cell2px(k, s, pts).astype(np.float32)
        return np.array([cv2.pointPolygonTest(pp, (float(u), float(v)), True) for u, v in uv]) * mm_per_px / 1000
    def line_d(pts):   # metres to a traced polyline
        pp = cell2px(k, s, pts); dmin = np.full(len(uv), 1e9)
        for p0, p1 in zip(pp[:-1], pp[1:]):
            e = p1 - p0; tt = np.clip(((uv - p0) @ e) / (e @ e), 0, 1); dmin = np.minimum(dmin, np.linalg.norm(uv - p0 - tt[:, None] * e[None], axis=1))
        return dmin * mm_per_px / 1000
    def pt_d(pt): return np.linalg.norm(uv - cell2px(k, s, [pt])[0], axis=1) * mm_per_px / 1000
    # rolled helix rim with the scapha groove under it
    rim = a['rim_m'] * np.exp(-((mmin - 0.0018) / 0.0012) ** 2) - a['scapha_m'] * np.exp(-((mmin - 0.0048) / 0.0014) ** 2)
    rim -= a['rim_m'] * 0.4 * np.clip(1 - mmin / 0.0005, 0, 1)                      # the rim curls back over at its edge
    # antihelix and its crura
    ridge = sum(a['antihelix_m'] * np.exp(-(line_d(l) / 0.0016) ** 2) for l in a['antihelix'])
    # concha bowl (deep), ear canal, tragus, antitragus, lobe
    dc = poly_d(a['concha']); concha = -a['concha_m'] * np.clip(dc / 0.0035, 0, 1) ** 0.8
    canal = -a['canal_m'] * np.exp(-(pt_d(a['canal']) / 0.0030) ** 2)
    bumps = a['tragus_m'] * np.exp(-(pt_d(a['tragus']) / 0.0030) ** 2) + a['antitragus_m'] * np.exp(-(pt_d(a['antitragus']) / 0.0028) ** 2)
    lobe = a['lobe_m'] * np.exp(-(pt_d(a['lobe']) / 0.0055) ** 2)
    # ears11 (Edgar 22:36Z "keep going"): the bowl, canal and tragus sit right at the hinge, where the root ramp wr had
    # flattened them, so they now use their own short ramp (1.5 mm); folds are deeper and the photo relief is weaker and
    # smoother (it was the source of the fine striations)
    flapsh = rel + rim + ridge * (dc < 0) + lobe
    rootsh = concha + canal + bumps
    for _ in range(a.get('shape_smooth', 2)): flapsh = Lap @ flapsh; rootsh = Lap @ rootsh
    wroot = np.clip(Am / a.get('bowl_ramp_m', 0.0015), 0, 1) ** 0.7
    D[Pin] += nflap[None] * (flapsh[Pin] * wr + rootsh[Pin] * wroot)[:, None]
    # rolled helix: the rim also curls in over the scapha (in the flap plane, toward the ear's middle), so it overhangs
    Pc = V[Pin] + D[Pin]; dv = Pc.mean(0)[None] - Pc; dv -= nflap[None] * (dv @ nflap)[:, None]
    dv /= np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-9)
    D[Pin] += dv * (a.get('curl_m', 0.0) * np.exp(-((mmin[Pin] - 0.0009) / 0.0011) ** 2) * wr)[:, None]
    # ears12 (Edgar 23:25Z "better, keep going"):
    # cupped ear: the outer part (far from the hinge) stands a little further out than the root, so the front is a cup
    Amx = max(float(Am.max()), 1e-6)
    D[Pin] += lat[None] * (a.get('cup_m', 0.0) * (Am / Amx) ** 2 * wr)[:, None]
    # tragus: a real little flap in front of the canal, standing out and leaning back over it (it sat half off the old
    # footprint, so only half a bump was made); its zone is the tragus itself, a few mm around the traced point
    du_ = (uv - cell2px(k, s, [a['tragus']])[0]) * mm_per_px / 1000                      # taller than wide, like a tragus
    gt = np.exp(-((du_[:, 0] / a.get('tragus_r_m', 0.0024)) ** 2 + (du_[:, 1] / a.get('tragus_h_m', 0.0038)) ** 2))
    Tz = np.where(side & facing & (gt > 0.02) & (A < 0.004))[0]
    D[Tz] += (lat[None] * a.get('tragus_out_m', 0.0) + back3[None] * a.get('tragus_back_m', 0.0)) * gt[Tz][:, None]
    # back wall: just outside the outline behind/above the root line, fall from the flap edge to the scalp
    w_m = a['wall_m']; out = (~inside) & side & (sd < 0) & (-sd * mm_per_px / 1000 < w_m) & (A > 0.002)
    tree = cKDTree(V[Pin]); dd, j = tree.query(V[out])
    fall = np.clip(1 - (-sd[out] * mm_per_px / 1000) / w_m, 0, 1) ** 1.5
    # the back of the ear: wall verts fold in UNDER the rim (to the rim's own position, set 1.5 mm in toward the head), so in
    # profile they hide behind the ear instead of widening it
    edge_new = V[Pin][j] + D[Pin][j] - nflap[None] * a.get('rim_back_m', 0.0015)
    D[out] = (edge_new - V[out]) * fall[:, None]
    # smooth the displacement (not the surface) a little, root line pinned
    m = np.zeros(len(V), bool); m[Pin] = True; m[out] = True; m[Tz] = True
    for _ in range(a['smooth_it']):
        Ds = Lap @ D; D[m] = 0.5 * D[m] + 0.5 * Ds[m]
    # ears13 (Edgar 01:09Z "need ears finished"; from the front and below they read as thin, crumpled, ragged plates):
    # a calmer flap (extra smoothing away from the bowl) and a clean, rounded outer edge (the outline band smoothed hard)
    fl = np.zeros(len(V), bool); fl[Pin] = True; fl[out] = True
    band = np.zeros(len(V), bool); band[Pin[mmin[Pin] < a.get('edge_band_m', 0.0025)]] = True; band[out] = True
    calm = np.zeros(len(V), bool); calm[Pin[dc[Pin] < -0.002]] = True                      # flap outside the bowl
    for _ in range(a.get('calm_it', 0)):
        Ds = Lap @ D; D[calm] = 0.5 * D[calm] + 0.5 * Ds[calm]
    for _ in range(a.get('edge_it', 0)):
        Ds = Lap @ D; D[band] = 0.4 * D[band] + 0.6 * Ds[band]
    Vn = Vn + D
    # smooth the ear SURFACE itself (Taubin, no shrink): irons out the crumples and the ragged outer edge; the root ring stays put
    sm_ = np.zeros(len(V), bool); sm_[Pin[wr > 0.05]] = True; sm_[out] = True
    for _ in range(a.get('taubin_it', 0)):
        for lam in (0.5, -0.53):
            Vs = Lap @ Vn; Vn[sm_] = Vn[sm_] + lam * (Vs[sm_] - Vn[sm_])
    # colour: keep his paint; hair-dark pixels caught at the rim and the new wall take his ear skin (no colour jump)
    skin = np.median(C[Pin][(L[Pin] > np.percentile(L[Pin], 40))], 0)
    hsv = cv2.cvtColor((C[None] * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)[0].astype(float)
    hairish = np.clip((np.percentile(L[Pin], 30) - L) / 0.08, 0, 1)
    wc = np.zeros(len(V)); wc[Pin] = hairish[Pin] * np.clip(1 - mmin[Pin] / 0.003, 0, 1) * 0.8; wc[out] = fall * 0.9
    Cn = Cn * (1 - wc[:, None]) + (skin * np.array([0.93, 0.90, 0.90]))[None] * wc[:, None]
    # colour: his photo on the ear where it faces the photo's camera (matched to the paint's tone so there is no jump at the edge)
    # ears11: facing is measured on the DISPLACED ear (ears10 used the flat head's normals, which smeared photo pixels
    # onto walls that turn away from that camera: the streaks)
    Nd = trimesh.Trimesh(Vn, F, process=False).vertex_normals[Pin]
    cosf = (((cc[None] - Vn[Pin]) / np.linalg.norm(cc[None] - Vn[Pin], axis=1, keepdims=True)) * Nd).sum(1)
    fac = np.clip((cosf - 0.25) / 0.35, 0, 1)
    gain = np.median(C[Pin], 0) / np.maximum(np.median(Cph, 0), 1e-3)
    wph = np.clip((mmin[Pin] - 0.0008) / 0.0012, 0, 1) * fac * a.get('photo_w', 1.0)
    Cn[Pin] = Cn[Pin] * (1 - wph[:, None]) + np.clip(Cph * gain[None], 0, 1) * wph[:, None]
    # walls that turn away from the photo camera get his smoothed ear skin instead of streaks
    sm = Cn.copy()
    for _ in range(25): sm = Lap @ sm
    ws = np.clip(1 - fac, 0, 1) * np.clip(mmin[Pin] / 0.0015, 0, 1)
    Cn[Pin] = Cn[Pin] * (1 - ws[:, None]) + sm[Pin] * ws[:, None]
    EARM[Tz] = 1
    EARM[Pin] = 1; EARM[out] = np.maximum(EARM[out], 0.5)
    info[key] = dict(photo=k, verts=int(len(Pin)), wall=int(out.sum()), mm_per_px=float(mm_per_px), angle=a['angle_deg'],
                     height_mm=float(np.ptp(V[Pin] @ ya) * 1000), max_out_mm=float(((Vn[Pin] - V[Pin]) @ lat).max() * 1000))
    print(key, info[key])

# ears11: bake ambient occlusion into the ear colour (bowl, canal, under the rim, behind the ear), so the depth reads in any
# viewer light; outside the ear zones the colour is untouched
AO_W = ANN.get('ao_w', 0.0)
if AO_W > 0:
    sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(Vn.astype(np.float32), F.astype(np.uint32))
    Nn = trimesh.Trimesh(Vn, F, process=False).vertex_normals
    ids = np.where(EARM > 0)[0]; rng = np.random.default_rng(0); K = 48
    d = rng.normal(size=(K, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    occ = np.zeros(len(ids))
    for i0 in range(0, len(ids), 4000):
        ii = ids[i0:i0 + 4000]; n = Nn[ii]
        dd = d[None] * np.sign((d[None] * n[:, None]).sum(2, keepdims=True))          # hemisphere around the normal
        cosw = (dd * n[:, None]).sum(2)
        o = (Vn[ii] + n * 0.0002)[:, None].repeat(K, 1)
        r = np.concatenate([o, dd], 2).reshape(-1, 6).astype(np.float32)
        th_ = sc.cast_rays(o3d.core.Tensor(r))['t_hit'].numpy().reshape(len(ii), K)
        hitw = (th_ < ANN.get('ao_dist_m', 0.02)).astype(float) * cosw
        occ[i0:i0 + 4000] = hitw.sum(1) / cosw.sum(1)
    ao = np.ones(len(Vn)); ao[ids] = 1 - occ
    E_ = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; Aj = coo_matrix((np.ones(len(E_)), (E_[:, 0], E_[:, 1])), shape=(len(Vn),) * 2).tocsr()
    Aj = ((Aj + Aj.T) > 0).astype(float); Lp2 = diags(1 / np.maximum(np.asarray(Aj.sum(1)).ravel(), 1)) @ Aj
    for _ in range(3): ao = Lp2 @ ao
    w = np.clip(EARM, 0, 1) * AO_W; base = np.percentile(ao[ids], 90)
    f_ = 1 - w * np.clip((base - ao) / max(base, 1e-6), 0, 1) * 1.6
    Cn = Cn * np.clip(f_, ANN.get('ao_floor', 0.35), 1)[:, None]
    print('AO baked on', len(ids), 'ear verts; min factor', round(float(f_.min()), 2))
np.savez(sys.argv[1], V=Vn, F=F, col=Cn, eyeV=G['eyeV'], eyeF=G['eyeF'], n_base=NB, ear=EARM, V_refined_base=V, info=json.dumps(info))
# face lock: every baseline vertex outside the ear zones must be bit-identical
moved = np.linalg.norm(Vn[:NB] - V0, axis=1) > 0
print('baseline verts moved', int(moved.sum()), 'all inside ear zones:', bool((EARM[:NB][moved] > 0).all()))
