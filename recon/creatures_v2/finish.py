"""Finishing pass for an animal words/photo build (Hunyuan3D-2 GLB), before Rig it.

  python3 finish.py build.glb rigged_once.glb out.glb [--preview=dir] [--eye=0.11] [--eyes=z,y,r | --eyes=none] [--eyeball]

1. Stray pieces: drops loose parts under 10% of the body's area that float clear of it (Edgar 2026-11-28: a spare tail
   piece floated beside the Brachiosaurus).
2. Paint holes: every texel gets its 3D position; texels whose colour is far from the median colour around that spot on
   the body (speckles at atlas seams, pale blotches the views never saw) take the local colour; foot soles the views
   never saw take the colour just above them.
3. Eyes: the head comes from the rig's head and neck joints; on each side of the head an eye is shaped from the body
   itself (a low dome) and painted (dark iris, darker lid ring, small highlight). Edgar 2026-11-28: "no eyes".
Writes one mesh in metres (the real size the build was scaled to) with metallic 0, ready for Rig it.
"""
import sys, json, struct, numpy as np, trimesh
from PIL import Image
from scipy.spatial import cKDTree
from scipy import ndimage
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from write import write_glb

A = sys.argv[1:]; IN, RIG, OUT = A[0], A[1], A[2]
opt = lambda k, d: ([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[0]
EYE = float(opt('eye', '0.11')); PREV = opt('preview', '')
rep = {}

# ---------- load (world space, metres) ----------
sc = trimesh.load(IN); name = list(sc.geometry)[0]; g = sc.geometry[name]
node = [n for n in sc.graph.nodes_geometry if sc.graph[n][1] == name][0]
T = sc.graph[node][0]; m = g.copy(); m.apply_transform(T)
tex = np.asarray(g.visual.material.baseColorTexture.convert('RGB')).astype(np.float32) / 255.
H, W = tex.shape[:2]; V = m.vertices.copy(); F = m.faces.copy(); UV = m.visual.uv.copy()

# ---------- 1. stray pieces ----------
w = m.copy(); w.merge_vertices(merge_tex=True, merge_norm=True)
lab = trimesh.graph.connected_component_labels(w.face_adjacency, node_count=len(w.faces))
fa = w.area_faces; ids = np.unique(lab); area = np.array([fa[lab == i].sum() for i in ids]); big = ids[area.argmax()]
diag = np.linalg.norm(V.max(0) - V.min(0)); keep = np.ones(len(F), bool); tree_big = cKDTree(w.vertices[np.unique(w.faces[lab == big])])
dropped = []
for i, a in zip(ids, area):
    if i == big or a > .10 * area.max(): continue
    vv = w.vertices[np.unique(w.faces[lab == i])]; d = tree_big.query(vv)[0].min()
    if d > .004 * diag: keep[lab == i] = False; dropped.append({'area_pct': round(100 * a / area.sum(), 2), 'gap_m': round(float(d), 3)})
F = F[keep]; used = np.unique(F); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used)); V, UV, F = V[used], UV[used], remap[F]
rep['stray_pieces_removed'] = dropped

# ---------- 2. texel -> 3D position ----------
px = np.c_[UV[:, 0] * W - .5, (1 - UV[:, 1]) * H - .5]  # pixel-centre coordinates
tp = px[F]; lo = np.floor(tp.min(1)).astype(int); hi = np.ceil(tp.max(1)).astype(int)
fid_img = -np.ones((H, W), int); bary_img = np.zeros((H, W, 3), np.float32)
nx = hi[:, 0] - lo[:, 0] + 1; ny = hi[:, 1] - lo[:, 1] + 1; cnt = nx * ny
for s in range(0, len(F), 20000):
    e = min(s + 20000, len(F)); c = cnt[s:e]; fi = np.repeat(np.arange(s, e), c)
    k = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c); xx = lo[fi, 0] + k % nx[fi]; yy = lo[fi, 1] + k // nx[fi]
    a, b, cc = tp[fi, 0], tp[fi, 1], tp[fi, 2]; v0 = b - a; v1 = cc - a; v2 = np.c_[xx, yy] - a
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; den[np.abs(den) < 1e-12] = 1e-12
    l1 = (d11 * d20 - d01 * d21) / den; l2 = (d00 * d21 - d01 * d20) / den; l0 = 1 - l1 - l2
    ok = (l0 > -.02) & (l1 > -.02) & (l2 > -.02) & (xx >= 0) & (yy >= 0) & (xx < W) & (yy < H)
    fid_img[yy[ok], xx[ok]] = fi[ok]; bary_img[yy[ok], xx[ok]] = np.c_[l0, l1, l2][ok]
cov = fid_img >= 0; ty, tx = np.nonzero(cov); tf = fid_img[ty, tx]; tb = bary_img[ty, tx]
P = (V[F[tf]] * tb[:, :, None]).sum(1); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
N = fn[tf]; C = tex[ty, tx].copy(); rep['texels_on_body'] = int(cov.sum())

# ---------- 2b. paint holes ----------
lum = lambda c: c @ np.array([.3, .59, .11], np.float32)
# Faces the GPU painter never saw come out as whole pale (or black) triangles scattered over the body. Judge each face by
# its mean colour against the median of the faces around it on the body; small clusters of odd faces get shifted to the
# local colour (their own grain kept), large areas of a different colour (belly, muzzle, frill pattern) are left alone.
nF = len(F); fcol = np.stack([np.bincount(tf, C[:, c], nF) for c in range(3)], 1); fcnt = np.bincount(tf, minlength=nF)
seen = fcnt > 0; fcol[seen] /= fcnt[seen, None]
cent = V[F].mean(1); tr = cKDTree(cent[seen]); k = min(40, int(seen.sum()))
_, nb = tr.query(cent, k=k); fref = np.median(fcol[seen][nb], axis=1)
odd = seen & ((np.abs(lum(fcol) - lum(fref)) > .10) | (np.linalg.norm(fcol - fref, axis=1) > .17))
wf = trimesh.Trimesh(V, F, process=False); wf.merge_vertices(); adj = wf.face_adjacency
e = adj[odd[adj[:, 0]] & odd[adj[:, 1]]]
import scipy.sparse as sp, scipy.sparse.csgraph as cg
gph = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nF, nF)); ncl, cl = cg.connected_components(gph, directed=False)
farea = wf.area_faces; clarea = np.bincount(cl, farea * odd, ncl); small = clarea < .004 * farea.sum()
fixf = odd & small[cl]
fix = fixf[tf]
C[fix] = np.clip(C[fix] - fcol[tf[fix]] + fref[tf[fix]], 0, 1)
# soles: facing down, low, and dark or unseen -> colour from just above
ymin, ymax = P[:, 1].min(), P[:, 1].max(); hgt = ymax - ymin
sole = (N[:, 1] < -.35) & (P[:, 1] < ymin + .06 * hgt)
band = ~fix & ~sole & (P[:, 1] > ymin + .06 * hgt) & (P[:, 1] < ymin + .16 * hgt)
if band.any() and sole.any():
    t2 = cKDTree(P[band][:, [0, 2]]); _, j = t2.query(P[sole][:, [0, 2]]); C[sole] = C[band][j] * .8
rep['texels_repainted_pct'] = round(100 * fix.mean(), 2); rep['sole_texels_pct'] = round(100 * sole.mean(), 2)

# ---------- 2c. painted-on marks to remove (--erase=z,y,r;z,y,r: forward position, height, radius in metres, both sides) ----------
# a build sometimes paints cartoon lines or dots on the face; they take the median skin colour of the ring around them
rep['erased'] = 0
for spec in [x for x in opt('erase', '').split(';') if x]:
    ze_, ye_, re_ = map(float, spec.split(',')); dyz = np.hypot(P[:, 1] - ye_, P[:, 2] - ze_)
    for side in (1, -1):
        sd = (P[:, 0] * side > 0)
        ins, ring = sd & (dyz < re_), sd & (dyz >= re_) & (dyz < 1.6 * re_)
        if ins.any() and ring.sum() > 10:
            rc_ = C[ring]; lum_ = rc_ @ np.array([.3, .59, .11], np.float32); skin = np.median(rc_[lum_ >= np.median(lum_)], 0)  # the lighter half: skin, not the mark
            w_ = np.clip((re_ - dyz[ins]) / (.3 * re_), 0, 1)[:, None]; C[ins] = C[ins] * (1 - w_) + skin * w_; rep['erased'] += int(ins.sum())

# ---------- 3. eyes ----------
b = open(RIG, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); nodes = j['nodes']
par = {c: i for i, nd in enumerate(nodes) for c in nd.get('children', [])}
def wpos(i):
    p = np.zeros(3)
    while i is not None:
        nd = nodes[i]
        if nd.get('name') == 'mf_real_size' or nd.get('mesh') is not None: break
        p += np.array(nd.get('translation', [0, 0, 0])); i = par.get(i)
    return p
byname = {nd.get('name'): i for i, nd in enumerate(nodes)}
Hj, Nj = wpos(byname['head']), wpos(byname['neck'])
fwd = np.array([0, 0, 1.]) if Hj[2] > wpos(byname['hips'])[2] else np.array([0, 0, -1.])  # head in front of the hips
L = np.ptp(V @ fwd); rho = max(.12 * L, 1.1 * np.linalg.norm(Hj - Nj))
near = np.linalg.norm(V - Hj, axis=1) < rho
cand = near & (V[:, 1] < Hj[1] + .12 * rho)
tip = V[cand][np.argmax(V[cand] @ fwd)]
hl = max(float((tip - Hj) @ fwd), .05 * rho) * 1.6  # skull length from the snout back past the head joint
ze = (tip @ fwd) - .62 * hl
slab = near & (np.abs(V @ fwd - ze) < .06 * hl) & (V[:, 1] > tip[1] - .6 * hl)
top, bot = V[slab, 1].max(), V[slab, 1].min(); ye = bot + .66 * (top - bot); hh = top - bot
row = slab & (np.abs(V[:, 1] - ye) < .08 * hh)
r = EYE * hh; eyes = []
if opt('eyes', '') not in ('', 'none'):  # placed from a side view of the head: forward position, height and radius in metres
    ze_, ye, r = map(float, opt('eyes', '').split(',')); ze = ze_ * fwd[2]; hh = r / EYE
    row = (np.abs(V @ fwd - ze) < 1.2 * r) & (np.abs(V[:, 1] - ye) < 1.2 * r)
xm = np.median(V[row, 0])
for side in (1, -1):
    xs = V[row, 0] * side; e = V[row][xs.argmax()].copy(); e[1] = ye; e[2] = ze * fwd[2] if opt('eyes', '') not in ('', 'none') else e[2]
    out = np.array([side, 0, 0.]); eyes.append((e, out))
if opt('eyes', '') == 'none': eyes = []
rep['eyes'] = [{'centre_m': [round(float(x), 3) for x in e], 'radius_m': round(float(r), 3)} for e, _ in eyes]
up = np.array([0, 1., 0])
if opt('eyes', '') == 'none': eyes = []  # the build already has good eyes
BALL = '--eyeball' in A; balls = []
if BALL:
    VN0 = trimesh.Trimesh(V, F, process=False).vertex_normals
for e, out in eyes:
    if BALL:  # a real glossy eyeball set into a socket with raised lids (head texels are too coarse for painted eyes)
        near_e = np.linalg.norm(V - e, axis=1) < 1.5 * r; n = VN0[near_e].mean(0); n /= np.linalg.norm(n)
        n = n + .25 * fwd; n /= np.linalg.norm(n)  # look a little forward, like a real animal
        d = np.linalg.norm(P - e, axis=1)
        sock = d < 1.0 * r; C[sock] = np.array([.04, .03, .02], np.float32)
        lid = (d >= 1.0 * r) & (d < 1.45 * r); C[lid] *= (.45 + .55 * ((d[lid] - r) / (.45 * r)))[:, None]
        dv = np.linalg.norm(V - e, axis=1)
        ring = (dv > .8 * r) & (dv < 1.5 * r); V[ring] += n * (.16 * r * np.sin(np.pi * (dv[ring] - .8 * r) / (.7 * r)))[:, None]
        ins = dv <= .8 * r; V[ins] -= n * (.12 * r * (1 - dv[ins] / (.8 * r)))[:, None]
        balls.append((e - n * .42 * r, n)); continue
    d = np.linalg.norm(P - e, axis=1); facing = (N @ out) > .1
    # thin soft lid shadow, wet dark eye with a faint amber iris edge, small soft highlight
    lid = facing & (d < 1.25 * r) & (d >= r); C[lid] *= (.55 + .45 * ((d[lid] - r) / (.25 * r)))[:, None]
    iris = facing & (d < r); q = np.clip(d[iris] / r, 0, 1)[:, None] ** 2
    C[iris] = np.array([.03, .022, .015], np.float32) * (1 - q) + np.array([.17, .11, .05], np.float32) * q
    hc = e + out * .2 * r + up * .38 * r + fwd * .3 * r; dh = np.linalg.norm(P - hc, axis=1); hl_ = facing & (dh < .16 * r)
    C[hl_] = C[hl_] * .3 + np.array([.62, .62, .6], np.float32) * .7
    dv = np.linalg.norm(V - e, axis=1); ins = dv < r; V[ins] += out * (.22 * r * (1 - (dv[ins] / r) ** 2))[:, None]

# ---------- write texture (fill gutters by nearest painted texel) ----------
img = np.zeros((H, W, 3), np.float32); img[ty, tx] = C
_, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True); img = img[iy, ix]
out_tex = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
def trim_to(V, F, UV, target):
    """Collapse the shortest inner edges (never on a UV seam or open edge) until F has at most target faces.
    Each collapse moves one end to the midpoint (UV too: both ends sit in the same UV patch) and drops 2 faces."""
    V, UV, F = V.copy(), UV.copy(), F.copy()
    for _ in range(20):
        need = (len(F) - target + 1) // 2
        if need <= 0: break
        e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        eu, cnt = np.unique(e, axis=0, return_counts=True)
        lock = np.zeros(len(V), bool); lock[eu[cnt != 2].ravel()] = True
        inner = eu[(cnt == 2) & ~lock[eu[:, 0]] & ~lock[eu[:, 1]]]
        inner = inner[np.argsort(np.linalg.norm(V[inner[:, 0]] - V[inner[:, 1]], axis=1))]
        vf = [[] for _ in range(len(V))]
        for fi, f in enumerate(F):
            for v in f: vf[v].append(fi)
        touched = np.zeros(len(V), bool); dead = np.zeros(len(F), bool); remap = np.arange(len(V)); done = 0
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        for a, b in inner:
            if done >= need: break
            if touched[a] or touched[b]: continue
            fa, fb = set(vf[a]), set(vf[b]); shared = fa & fb
            if len(shared) != 2: continue
            na = set(F[list(fa)].ravel()) - {a}; nb = set(F[list(fb)].ravel()) - {b}
            if len(na & nb) != 2: continue  # link condition: keeps the surface manifold
            m = (V[a] + V[b]) / 2; ok = True
            for fi in (fa | fb) - shared:
                f = np.where((F[fi] == a) | (F[fi] == b), -1, F[fi]); P = np.array([m if v < 0 else V[v] for v in f])
                n2 = np.cross(P[1] - P[0], P[2] - P[0]); n1 = fn[fi]
                if np.dot(n1, n2) <= .5 * np.linalg.norm(n1) * np.linalg.norm(n2): ok = False; break
            if not ok: continue
            V[a] = m; UV[a] = (UV[a] + UV[b]) / 2; remap[b] = a
            for fi in shared: dead[fi] = True
            for v in na | nb | {a, b}: touched[v] = True
            done += 1
        if not done: break
        F = remap[F][~dead]
    used = np.unique(F); idx = -np.ones(len(V), int); idx[used] = np.arange(len(used))
    return V[used], idx[F], UV[used]
# centre left-right and front-back on the origin, feet on the ground (rig and game expect this)
sh = np.array([-(V[:, 0].min() + V[:, 0].max()) / 2, -V[:, 1].min(), -(V[:, 2].min() + V[:, 2].max()) / 2]); V = V + sh
rep['recentred_by_m'] = [round(float(x), 3) for x in sh]
BUDGET = int(opt('budget', '200000'))  # Perceptifx PFX-M01: whole model (body + eyeballs) within 200,000 triangles
eye_tris = 2 * 2 * 48 * 32 if balls else 0
if len(F) + eye_tris > BUDGET:
    n0 = len(F); V, F, UV = trim_to(V, F, UV, BUDGET - eye_tris); rep['trimmed_faces'] = n0 - len(F)
fm = trimesh.Trimesh(V, F, process=False); Nv = fm.vertex_normals
parts = [{'name': 'body', 'P': V, 'F': F, 'N': Nv, 'UV': np.c_[UV[:, 0], 1 - UV[:, 1]], 'tex': out_tex, 'rough': .85, 'metal': 0.0}]
if balls:  # eyeballs: UV sphere around the look axis; v = angle from the axis / pi -> pupil, amber iris, dark rim
    nu, nv = 48, 32; th = np.linspace(0, np.pi, nv + 1); ph = np.linspace(0, 2 * np.pi, nu + 1)
    TH, PH = np.meshgrid(th, ph, indexing='ij'); loc = np.c_[(np.sin(TH) * np.cos(PH)).ravel(), (np.sin(TH) * np.sin(PH)).ravel(), np.cos(TH).ravel()]
    uv = np.c_[(PH / (2 * np.pi)).ravel(), (TH / np.pi).ravel()]
    q = [(i * (nu + 1) + j, (i + 1) * (nu + 1) + j, (i + 1) * (nu + 1) + j + 1, i * (nu + 1) + j + 1) for i in range(nv) for j in range(nu)]
    fs = np.array([(a, b, c) for a, b, c, _ in q] + [(a, c, d) for a, _, c, d in q])
    a = np.linspace(0, 180, 256)[:, None]  # degrees from the look axis, one row per image line
    IRIS = {'amber': ([.62, .42, .12], [.30, .17, .05]), 'dark': ([.20, .12, .06], [.07, .045, .025])}[opt('iris', 'amber')]  # deer, bears: dark brown
    t = np.clip((a - 11) / 19, 0, 1); col = np.array(IRIS[0]) * (1 - t) + np.array(IRIS[1]) * t  # iris, darker out
    col = np.where(a < 11, np.array([.02, .015, .01]), col)  # pupil
    col = np.where((a >= 30) & (a < 36), np.array([.05, .035, .02]), col)  # dark iris rim
    col = np.where(a >= 36, np.array([.10, .07, .04]), col)  # rest of the ball (mostly inside the socket)
    fib = 1 + .18 * np.random.default_rng(3).standard_normal(64)  # radial iris fibres
    eimg = np.clip(col[:, None, :] * np.where(((a >= 11) & (a < 30))[:, :, None], fib[None, :, None], 1), 0, 1)
    eye_tex = Image.fromarray((eimg * 255).astype(np.uint8)).resize((128, 256))
    EP, EF, EN, EU = [], [], [], []
    for c, n in balls:
        x = np.cross(n, up); x /= np.linalg.norm(x); y = np.cross(n, x); R = np.c_[x, y, n]
        k = sum(len(p) for p in EP); EP.append(c + sh + (loc @ R.T) * r); EN.append(loc @ R.T); EF.append(fs + k); EU.append(uv)
    parts.append({'name': 'eyes', 'P': np.vstack(EP), 'F': np.vstack(EF), 'N': np.vstack(EN), 'UV': np.vstack(EU), 'tex': eye_tex, 'rough': .08, 'metal': 0.0})
size = write_glb(OUT, parts)
rep['out_bytes'] = size; rep['size_m'] = [round(float(x), 2) for x in np.ptp(V, 0)]
if PREV: out_tex.resize((768, 768)).save(PREV + '/tex_after.jpg'); Image.fromarray((tex * 255).astype(np.uint8)).resize((768, 768)).save(PREV + '/tex_before.jpg')
print(json.dumps(rep))
