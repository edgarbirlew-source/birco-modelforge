"""A real mouth for a finished animal (Edgar 2026-11-29: "All creatures/animals need mouths and to be fully operational
to look real"; the Brachiosaurus has to reach up and eat the tops off trees).

  python3 mouth.py finished.glb out.glb [--corner=0.15] [--line=0.35] [--teeth=sharp|peg|canine|none]
                   [--tongue=1] [--gape=1] [--cheek=0.45] [--eyes=x,y,z] [--preview=dir]
                   v4: [--teeth=beak|browse] [--tipdrop=f] [--crease=1] [--beak=f] [--lipcolor=r,g,b] [--tonguelen=f]
                       [--nostrils=fz,fx,r[,fy]] [--eyeball=r]
                   v5: [--web=1] [--eyeshift=dz,dy] [--backdark=f]   (the last copy of an option wins)

Input: finish.py output (or a later pass): metres, Y up, head toward +Z, an 'eyes' mesh (two eyeballs) and a 'body'.
  1. Head and snout: the eyes give the head (eye spacing = head scale); the snout tip is the most forward point below
     eye level near the head. The mouth line runs from the corner (--corner: fraction of the way from the eyes to the
     tip; negative = behind the eyes, as on a T-rex) to the tip, at --line of the head's height above its underside.
  2. The skin is cut along that line forward of the corner (faces above stay with the head, faces below go with the
     jaw; points on the cut are doubled), so the jaw can open without stretching skin across the gap.
  3. Inside of the mouth: a dark red palate under the top of the cut and a floor over the bottom, a tongue on the
     floor (--tongue), and teeth along both lips (--teeth: sharp = meat-eater rows, peg = small front pegs (sauropods),
     canine = incisors plus big canines (bears), none = beak or hidden teeth), a throat wall at the back and cheek
     walls over the back of the mouth (--cheek), all stretching with the jaw.
  4. Every point carries a jaw weight (_JAW, 0 = head, 1 = jaw), fading in from the corner, and the file's extras hold
     the jaw hinge, so Rig it adds a 'jaw' bone and moves that can open the mouth (Eat, Browse, Roar).
Other meshes (eyes) are copied unchanged.
"""
import sys, json, numpy as np, trimesh
from PIL import Image
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from write import write_glb
from trim import trim_to
from mouth_export import mouth_surface, throat_rest_normals

A = sys.argv[1:]; IN, OUT = A[0], A[1]
opt = lambda k, d: ([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[-1]   # the last one given wins
CORNER, LINE, TEETH = float(opt('corner', '0.15')), float(opt('line', '0.35')), opt('teeth', 'none')
TONGUE = opt('tongue', '1') == '1'; PREV = opt('preview', ''); rep = {}
ss = lambda e0, e1, v: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(v, float) - e0) / (e1 - e0), 0, 1))

sc = trimesh.load(IN); body = sc.geometry['body']; others = {k: g for k, g in sc.geometry.items() if k != 'body'}
V = body.vertices.copy(); F = body.faces.copy(); UV = body.visual.uv.copy(); mat = body.visual.material
tex = mat.baseColorTexture; ntex = getattr(mat, 'normalTexture', None)
BUDGET = int(opt('budget', '200000')); spare = 12000                     # cut, mouth, tongue, teeth need about this many
EYEBALL = float(opt('eyeball', '0'))   # painted-eye models: add glossy eyeballs of this radius (m) at --eyes
room = BUDGET - spare - sum(len(g.faces) for g in others.values()) - (2 * 2 * 48 * 32 if EYEBALL else 0)
if len(F) > room: n0 = len(F); V, F, UV = trim_to(V, F, UV, room); rep['trimmed_faces'] = n0 - len(F)

# ---------- 1. head, snout tip, mouth line ----------
if opt('eyes', ''):  # painted eyes (no eyeball mesh): one eye centre x,y,z; the other is its mirror
    e_ = np.array([float(v) for v in opt('eyes', '').split(',')]); L_, R_ = e_ * [1, 1, 1], e_ * [-1, 1, 1]
else:
    E = others['eyes'].vertices; L_, R_ = E[E[:, 0] > 0].mean(0), E[E[:, 0] < 0].mean(0)
eye = (L_ + R_) / 2; sep = abs(L_[0] - R_[0]); ey, ez = eye[1], eye[2]
near = np.linalg.norm(V - eye, axis=1) < 6 * sep
cand = near & (V[:, 1] < ey - float(opt('below', '0.3')) * sep) & (V[:, 2] > ez)   # under horns and crests
tip = V[cand][V[cand][:, 2].argmax()]; Lh = tip[2] - ez               # eye to snout tip, along +Z
zc = ez + CORNER * Lh                                                   # mouth corner
nb = 32; zs = np.linspace(zc, tip[2], nb + 1); zm = (zs[1:] + zs[:-1]) / 2
ybot = np.full(nb, np.nan); ytop = np.full(nb, np.nan); half = np.full(nb, np.nan)
for i in range(nb):
    m = near & (V[:, 2] >= zs[i]) & (V[:, 2] < zs[i + 1]) & (V[:, 1] < ey + .6 * sep) & (V[:, 1] > tip[1] - 3 * sep)
    if m.sum() > 10: ybot[i], ytop[i] = np.percentile(V[m, 1], 1), np.percentile(V[m, 1], 99); half[i] = np.percentile(np.abs(V[m, 0]), 98)
ok = ~np.isnan(ybot); k = np.arange(nb)
ybot, ytop, half = (np.interp(k, k[ok], a[ok]) for a in (ybot, ytop, half))
sm = lambda a: np.convolve(np.pad(a, 2, mode='edge'), np.ones(5) / 5, 'valid')
ybot, ytop, half = sm(ybot), sm(ytop), sm(half)
ymouth = ybot + LINE * (ytop - ybot)
# --tipdrop: the line dips toward the snout tip (upper lip or beak hanging over the lower one, as on bears and Triceratops)
ymouth -= float(opt('tipdrop', '0')) * (ytop - ybot) * ss(.45, 1, (zm - zc) / (tip[2] - zc))
# --crease=1: at the snout tip the line goes to the build's own mouth crease (the dent in the front profile between upper
# and lower beak or lips), so the upper beak keeps its whole tip (Edgar 2026-11-29 05:07Z: a hole in the Triceratops beak)
if opt('crease', '0') == '1':
    fm = near & (np.abs(V[:, 0]) < .12 * sep) & (V[:, 2] > tip[2] - .35 * Lh) & (V[:, 1] > ybot[nb // 2:].min()) & (V[:, 1] < ytop[nb // 2:].max())
    yb_ = np.linspace(ybot[nb // 2:].min(), ytop[nb // 2:].max(), 31); zx = np.full(30, np.nan)
    for i in range(30):
        q = fm & (V[:, 1] >= yb_[i]) & (V[:, 1] < yb_[i + 1])
        if q.any(): zx[i] = V[q, 2].max()
    best, yc = 0, None
    for i in range(2, 28):
        if np.isnan(zx[i]) or not np.isfinite(zx[:i]).any() or not np.isfinite(zx[i + 1:]).any(): continue
        dep = min(np.nanmax(zx[:i]), np.nanmax(zx[i + 1:])) - zx[i]
        if dep > best: best, yc = dep, (yb_[i] + yb_[i + 1]) / 2
    if yc is not None and best > .03 * Lh:
        ymouth += (yc - ymouth[-1]) * ss(.45, 1, (zm - zc) / (tip[2] - zc)); rep['crease_y'] = round(float(yc), 3)
ym_at = lambda z: np.interp(z, zm, ymouth); yb_at = lambda z: np.interp(z, zm, ybot); hw_at = lambda z: np.interp(z, zm, half)
rep.update(eye=np.round(eye, 3).tolist(), sep=round(float(sep), 3), tip=np.round(tip, 3).tolist(), corner_z=round(float(zc), 3))

balls = []
if EYEBALL:
    from eyeball import sink, eyeball_part
    VN = trimesh.Trimesh(V, F, process=False).vertex_normals
    for e_ in (L_, R_): n_ = sink(V, VN, e_, EYEBALL, np.array([0, 0, 1.])); balls.append((e_ - n_ * .42 * EYEBALL, n_))

# --nostrils=fz,fx,r: two nostrils on top of the head, fz of the eye-to-tip length forward of the eyes, fx of the eye
# spacing out from the middle, radius r of the eye spacing: a pressed-in hollow with a raised rim and a dark opening
# (Edgar 2026-11-29 05:07Z on the Brachiosaurus: "No nostrils" - its nostrils sit high on the head near the eyes)
nost = []
if opt('nostrils', ''):
    from eyeball import sink
    nv = [float(v) for v in opt('nostrils', '').split(',')]; fz_, fx_, fr_ = nv[:3]; rN = fr_ * sep
    VN = trimesh.Trimesh(V, F, process=False).vertex_normals
    if len(nv) > 3:   # 4th value fy: on the FRONT of the snout tip, fy of the way from the mouth line up to the snout top
        # (Edgar 2026-11-29 14:00Z on the Brachiosaurus: "they need to go on the end of his snout", not on top of the head)
        ty = ymouth[-1] + nv[3] * (ytop[-1] - ymouth[-1])
        q = near & (np.abs(V[:, 0] - fx_ * sep) < .04 * sep) & (np.abs(V[:, 1] - ty) < .04 * sep) & (V[:, 2] > ez)
        c0 = V[q][V[q][:, 2].argmax()].copy()
        for sx in (1, -1):
            q = near & (np.abs(V[:, 0] - sx * c0[0]) < .03 * sep) & (np.abs(V[:, 1] - c0[1]) < .03 * sep) & (V[:, 2] > ez)
            c_ = np.array([sx * c0[0], c0[1], V[q, 2].max()]); n_ = sink(V, VN, c_, rN * 1.15, np.zeros(3))
            # sit the opening just proud of the real (pressed) surface: the nearest vertex can lie behind the triangles
            # between vertices, which buried one of the pair
            hit, _, _ = trimesh.Trimesh(V, F, process=False).ray.intersects_location([c_ + n_ * rN], [-n_])
            if len(hit): c_ = hit[np.argmin(np.linalg.norm(hit - c_, axis=1))]
            nost.append((c_ + n_ * .02 * rN, n_))
    else:             # on top of the head, fz of the eye-to-tip length forward of the eyes
        q = near & (np.abs(V[:, 0] - fx_ * sep) < .06 * sep) & (np.abs(V[:, 2] - (ez + fz_ * Lh)) < .06 * sep)
        c0 = V[q][V[q][:, 1].argmax()].copy()
        for sx in (1, -1):   # the second one mirrors the first, so the pair is even
            q = near & (np.abs(V[:, 0] - sx * c0[0]) < .03 * sep) & (np.abs(V[:, 2] - c0[2]) < .03 * sep)
            c_ = np.array([sx * c0[0], V[q, 1].max(), c0[2]]); n_ = sink(V, VN, c_, rN * 1.15, np.zeros(3)); nost.append((c_ - n_ * .06 * rN, n_))
    rep['nostrils'] = [np.round(c_, 3).tolist() for c_, _ in nost]

# --eyeshift=dz,dy: move the eyeballs forward/up (m) to where the build's painted socket is, and press a socket there
# (Edgar 2026-11-29 14:04Z on the Utahraptor: the eye goes under the brow, where he drew an X). The mouth is still laid
# out from the original eye spot.
if opt('eyeshift', '') and 'eyes' in others:
    from eyeball import sink
    dz_, dy_ = (float(v) for v in opt('eyeshift', '').split(',')); E_ = others['eyes']; Ev = np.array(E_.vertices)
    VN = trimesh.Trimesh(V, F, process=False).vertex_normals; bmesh = trimesh.Trimesh(V, F, process=False); moved = []
    def surf(y, z, sx):   # outermost skin point at this height and depth on one side
        h, _, _ = bmesh.ray.intersects_location([[sx * 3 * sep, y, z]], [[-sx, 0, 0]]); return h[np.argmax(sx * h[:, 0])] if len(h) else None
    for sx in (1, -1):
        m = sx * Ev[:, 0] > 0; c_ = Ev[m].mean(0); r_ = np.ptp(Ev[m], 0).max() / 2
        s0, s1 = surf(c_[1], c_[2], sx), surf(c_[1] + dy_, c_[2] + dz_, sx)
        inset = (sx * s0[0] - sx * c_[0]) if s0 is not None else .3 * r_
        new_c = np.array([sx * (sx * s1[0] - inset), c_[1] + dy_, c_[2] + dz_])
        sink(V, VN, s1, r_ * 1.25, np.zeros(3)); Ev[m] += new_c - c_; moved.append(np.round(new_c, 3).tolist())
        # paint over the old spot with the skin round it, so no dark mark is left where the eye was
        from PIL import ImageDraw, ImageFilter
        dv = np.linalg.norm(V - c_, axis=1); W_, H_ = tex.size; tx = lambda uv: np.c_[uv[:, 0] % 1 * (W_ - 1), (1 - uv[:, 1]) % 1 * (H_ - 1)]
        ring = (dv > 2.0 * r_) & (dv < 3.2 * r_); ti_ = np.asarray(tex.convert('RGB')); rp = tx(UV[ring]).astype(int)
        col = tuple(int(v) for v in np.median(ti_[rp[:, 1], rp[:, 0]], 0)); patch = tex.convert('RGB').copy(); dr = ImageDraw.Draw(patch)
        mask = Image.new('L', tex.size, 0); dm = ImageDraw.Draw(mask)
        for f_ in F[(dv[F] < 2.0 * r_).any(1)]:
            pg = [tuple(p) for p in tx(UV[f_])]
            if np.ptp(np.array(pg)[:, 0]) < W_ / 4: dr.polygon(pg, fill=col); dm.polygon(pg, fill=255)
        tex = Image.composite(patch, tex.convert('RGB'), mask.filter(ImageFilter.GaussianBlur(3)))
    E_.vertices = Ev; rep['eyes_moved_to'] = moved

# ---------- 2. cut the skin exactly along the mouth line ----------
# Every edge that crosses the line y = ym(z) (forward of the corner, on the head) gets a new point right on the line and
# its triangles are split there, so both lips end in one smooth edge (Edgar 2026-11-29: the first cut followed whole
# triangles and left ragged lips and see-through gaps).
Jz = lambda z: ss(zc - .05 * Lh, zc + .25 * Lh, z)                       # how much of the jaw's turn a point takes
fv = V[:, 1] - ym_at(V[:, 2]); fv[np.abs(fv) < 1e-7] = 1e-7
reg = (V[:, 2] > zc) & near & (V[:, 1] < ey) & (np.abs(V[:, 0]) < 1.3 * hw_at(V[:, 2]) + .1 * sep)
E_ = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); E_ = np.unique(E_, axis=0)
cr = reg[E_[:, 0]] & reg[E_[:, 1]] & (np.sign(fv[E_[:, 0]]) != np.sign(fv[E_[:, 1]]))
Ec = E_[cr]; t_ = (fv[Ec[:, 0]] / (fv[Ec[:, 0]] - fv[Ec[:, 1]]))[:, None]
newP = V[Ec[:, 0]] + t_ * (V[Ec[:, 1]] - V[Ec[:, 0]]); newU = UV[Ec[:, 0]] + t_ * (UV[Ec[:, 1]] - UV[Ec[:, 0]])
newP[:, 1] = ym_at(newP[:, 2])
nV0 = len(V); emap = {(int(a), int(b)): nV0 + i for i, (a, b) in enumerate(Ec)}
V = np.vstack([V, newP]); UV = np.vstack([UV, newU])
keep, add, chain_e = np.ones(len(F), bool), [], []
sp = lambda a, b: emap.get((a, b) if a < b else (b, a))
fcr = np.zeros(len(F), bool)
for i in range(3):
    a_, b_ = F[:, i], F[:, (i + 1) % 3]; fcr |= reg[a_] & reg[b_] & (np.sign(fv[a_]) != np.sign(fv[b_]))
for fi in np.nonzero(fcr)[0]:
    f = [int(v) for v in F[fi]]; ks = [sp(f[i], f[(i + 1) % 3]) for i in range(3)]; keep[fi] = False
    if sum(k is not None for k in ks) == 2:
        i = [j for j in range(3) if ks[j] is not None and ks[(j + 2) % 3] is not None][0]   # f[i] alone on its side
        a, b, c = f[i], f[(i + 1) % 3], f[(i + 2) % 3]; p, q = ks[i], ks[(i + 2) % 3]
        add += [(a, p, q), (p, b, c), (p, c, q)]; chain_e.append((p, q))
    else:
        i = [j for j in range(3) if ks[j] is not None][0]; a, b, c = f[i], f[(i + 1) % 3], f[(i + 2) % 3]; p = ks[i]
        add += [(a, p, c), (p, b, c)]
F = np.vstack([F[keep], np.array(add, int).reshape(-1, 3)])
# the lip line: chain of new points; points at the same place (texture seams) count as one
key = np.round(V[nV0:] / (1e-4 * Lh)).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()
nw = wid.max() + 1 if len(wid) else 0; adj = [set() for _ in range(nw)]
for p, q in chain_e:
    a, b = wid[p - nV0], wid[q - nV0]
    if a != b: adj[a].add(b); adj[b].add(a)
comp = -np.ones(nw, int); c_ = 0
for s0 in range(nw):
    if comp[s0] >= 0: continue
    st = [s0]; comp[s0] = c_
    while st:
        u = st.pop()
        for w in adj[u]:
            if comp[w] < 0: comp[w] = c_; st.append(w)
    c_ += 1
main = np.bincount(comp).argmax()
on_lip = np.zeros(len(V), bool); on_lip[nV0:] = comp[wid] == main
# walk the lip from one corner round the snout to the other (welded points)
wpos = np.zeros((nw, 3)); np.add.at(wpos, wid, V[nV0:]); wpos /= np.bincount(wid, minlength=nw)[:, None]
ends = [w for w in range(nw) if comp[w] == main and len(adj[w]) == 1]
start = min(ends, key=lambda w: wpos[w, 0]) if ends else [w for w in range(nw) if comp[w] == main][0]
path, prev, cur = [start], -1, start
while True:
    nxt = [w for w in adj[cur] if w != prev and w not in path[-3:]]
    if not nxt: break
    prev, cur = cur, min(nxt, key=lambda w: np.linalg.norm(wpos[w] - wpos[cur]))
    if cur in path: break
    path.append(cur)
lip = wpos[path]                                                       # ordered lip line, left corner -> tip -> right corner
step_ = np.linalg.norm(np.diff(lip, axis=0), axis=1); jump = step_ > 4 * np.median(step_)   # never bridge a gap in the walk
rep['lip_points'] = len(lip); rep['lip_welded'] = int((comp == main).sum()); rep['cut_points'] = int(on_lip.sum()); rep['lip_jumps'] = int(jump.sum())
# lower faces take doubled lip points, so the jaw can drop away cleanly
C = V[F].mean(1); fvo = np.r_[fv, np.zeros(len(V) - nV0)]; hasc = (F >= nV0).any(1)
below = np.where(hasc, (np.where(F < nV0, fvo[F], np.inf) < 0).any(1), C[:, 1] < ym_at(C[:, 2]))   # split faces: by their own corners
lower = below & (C[:, 2] > zc) & (np.linalg.norm(C - eye, axis=1) < 6 * sep) & (C[:, 1] < ey) \
    & (np.abs(C[:, 0]) < 1.3 * hw_at(C[:, 2]) + .1 * sep)
# islands: little patches of skin that dip under the line (a bump on the nose) stay with the head; only skin joined to
# the main lip goes with the jaw (else they stretch into bars across the open mouth)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
_, pw = np.unique(np.round(V / (1e-5 * Lh)).astype(np.int64), axis=0, return_inverse=True); Fw = pw.ravel()[F]   # weld seams
li = np.nonzero(lower)[0]; eL = np.sort(np.vstack([Fw[li][:, [0, 1]], Fw[li][:, [1, 2]], Fw[li][:, [2, 0]]]), 1)
fid = np.tile(np.arange(len(li)), 3); o_ = np.lexsort(eL.T[::-1]); eL, fid = eL[o_], fid[o_]
same = (eL[1:] == eL[:-1]).all(1); a_, b_ = fid[:-1][same], fid[1:][same]
ncL, labL = connected_components(coo_matrix((np.ones(len(a_)), (a_, b_)), shape=(len(li), len(li))), directed=False)
keepc = np.zeros(ncL, bool); keepc[np.unique(labL[on_lip[F[li]].any(1)])] = True
lower[li[~keepc[labL]]] = False; rep['islands_kept_on_head'] = int((~keepc[labL]).sum())
both = np.nonzero(on_lip)[0]; dup = np.full(len(V), -1); dup[both] = len(V) + np.arange(len(both))
V2 = np.vstack([V, V[both]]); UV2 = np.vstack([UV, UV[both]])
F2 = F.copy(); fl = F2[lower]; rem = dup[fl]; F2[lower] = np.where(rem >= 0, rem, fl)
jaw = np.zeros(len(V2)); lv = np.unique(F2[lower].ravel()); jaw[lv] = Jz(V2[lv, 2])
jaw[:len(V)][on_lip] = 0                                                # upper lip stays with the head
back = (V2[:, 2] < zc) & (V2[:, 2] > zc - .35 * Lh) & (V2[:, 1] < ym_at(zc)) & (np.linalg.norm(V2 - eye, axis=1) < 3 * sep)
back[len(V):] = False
jaw[back] = np.maximum(jaw[back], .45 * ss(zc - .35 * Lh, zc, V2[back, 2]) * ss(ym_at(zc), yb_at(zc), V2[back, 1]))
hinge = np.array([0, ym_at(zc) + .15 * (ytop[0] - ybot[0]), zc - .3 * Lh])
# cheeks: skin between the two lips near the corners (--cheek share of the mouth from the corner); flat while shut,
# it stretches like a real cheek when the jaw drops
CHEEK = float(opt('cheek', '0.45')); WEB = opt('web', '0') == '1'; span = tip[2] - zc; rows = 9 if WEB else 5; cP, cU, cJ, cF, cS, wUV = [], [], [], [], [], []
lip_ids = {w: np.nonzero(on_lip & (np.r_[np.full(nV0, -1), wid] == w))[0][0] for w in path}
# the animal's own skin colour by the lips (from its texture), for lip skin and beak edges
_ti = np.asarray(tex.convert('RGB'), float) / 255; _lu = UV[[lip_ids[w] for w in path]]
_px = _ti[((1 - _lu[:, 1]) % 1 * (_ti.shape[0] - 1)).astype(int), (_lu[:, 0] % 1 * (_ti.shape[1] - 1)).astype(int)]
SKIN = tuple(np.median(_px, 0) ** 2.2); rep['lip_skin_rgb'] = [round(float(v), 3) for v in SKIN]   # linear
LIPC = tuple(float(v) for v in opt('lipcolor', ','.join('%.4f' % (.65 * c) for c in SKIN)).split(','))   # lip skin: darker skin
for side in (0, 1):
    seq = [w for w in (path if side == 0 else path[::-1])]
    run = []
    for w in seq:
        if (wpos[w, 2] - zc) / span > CHEEK: break
        run.append(w)
    if len(run) < 2: continue
    base = len(V2) + sum(len(p) for p in cP); pts, uvs, js = [], [], []
    RP = V[[lip_ids[w] for w in run]]; ra = np.r_[0, np.cumsum(np.linalg.norm(np.diff(RP, axis=0), axis=1))]; ra /= max(ra[-1], 1e-9)
    for kk, w in enumerate(run):
        i = lip_ids[w]
        for r_ in range(rows):
            u = r_ / (rows - 1); p_ = V[i].copy()
            if WEB:   # a real web: its front edge curves back in a concave arc, it sags into the mouth, with soft folds
                f_ = ra[kk] * (1 - .8 * ra[kk] ** 1.2 * np.sin(np.pi * u)); p_ = np.array([np.interp(f_, ra, RP[:, c]) for c in range(3)])
                p_[0] *= 1 - (.05 + .06 * np.sin(2 * np.pi * ra[kk] * 3.5) ** 2) * np.sin(np.pi * u) * (1 - .5 * ra[kk])
            pts.append(p_); uvs.append(UV[i]); js.append(u * Jz(p_[2])); cS.append(i); wUV.append((ra[kk], u))
    for k in range(len(run) - 1):
        if jump[k if side == 0 else len(path) - 2 - k]: continue
        for r_ in range(rows - 1):
            a, b, c, d = base + k * rows + r_, base + k * rows + r_ + 1, base + (k + 1) * rows + r_ + 1, base + (k + 1) * rows + r_
            cF += [(a, b, c), (a, c, d)] if side == 0 else [(a, c, b), (a, d, c)]
    cP.append(np.array(pts)); cU.append(np.array(uvs)); cJ.append(np.array(js))
# lip thickness: the lips roll inward a little (DL) before the palate and floor start, as skin, so the red inside can
# never peek out along the lip line or through a thin beak tip
DL = .035 * Lh; lip2 = lip[:, [0, 2]]
tg = np.gradient(lip2, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-12; nrm2 = np.c_[-tg[:, 1], tg[:, 0]]
def inside(P, poly):
    x, z = P[:, 0], P[:, 1]; res = np.zeros(len(P), bool); n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % n]
        c = ((z1 > z) != (z2 > z)) & (x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1); res ^= c
    return res
if inside(lip2[len(lip2) // 2:len(lip2) // 2 + 1] + DL * nrm2[len(lip2) // 2:len(lip2) // 2 + 1], lip2).sum() == 0: nrm2 = -nrm2
lip2s = lip2 + DL * nrm2
bN, bS = [], []
for up_ in (1, 0):
    base = len(V2) + sum(len(p) for p in cP); pts, uvs, js = [], [], []
    for k_, w in enumerate(path):
        i = lip_ids[w]; src = i if up_ else dup[i]
        for r_ in range(3):
            u_ = r_ / 2; q_ = lip2[k_] + (lip2s[k_] - lip2[k_]) * u_
            pts.append([q_[0], ym_at(q_[1]), q_[1]]); uvs.append(UV[i]); js.append(0 if up_ else Jz(q_[1]))
            bN.append([0, -1 if up_ else 1, 0])
    for k_ in range(len(path) - 1):
        if jump[k_]: continue
        for r_ in range(2):
            a, b, c, d = base + k_ * 3 + r_, base + k_ * 3 + r_ + 1, base + (k_ + 1) * 3 + r_ + 1, base + (k_ + 1) * 3 + r_
            cF += [(a, b, c), (a, c, d)] if up_ else [(a, c, b), (a, d, c)]
    pts = np.array(pts); pts[0::3] = V2[[lip_ids[w] if up_ else dup[lip_ids[w]] for w in path]]
    cP.append(pts); cU.append(np.array(uvs)); cJ.append(np.array(js))
n_skin = len(V2)
# cheeks and lip rolls are their own part: dark lip skin, seen from both sides (Edgar 2026-11-29 05:07Z: the light
# skin-textured cheek panels read as white blocky bars and see-through stripes on the buck and bear)
LP = np.vstack(cP); LJ = np.concatenate(cJ); LF = np.array(cF) - n_skin; rep['lip_faces'] = len(LF)
n_web = sum(len(p) for p in cP[:len(cP) - 2])   # the cheek/web points come before the two lip rolls

# ---------- 3. inside of the mouth ----------
# Palate and floor are filled right up to the lip line (their rims sit on the cut), so nothing can be seen through.
def segdist(P, A, B):
    d = np.full(len(P), np.inf)
    for a, b in zip(A, B):
        ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab + 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * ab, axis=1))
    return d
from scipy.spatial import Delaunay
lip2 = lip2s; back_n = 9
backs = np.linspace(lip2[-1], lip2[0], back_n + 2)[1:-1]
poly = np.vstack([lip2, backs]); L_lip = np.sum(np.linalg.norm(np.diff(lip2, axis=0), axis=1))
st = L_lip / 70; gx = np.arange(poly[:, 0].min(), poly[:, 0].max(), st); gz = np.arange(poly[:, 1].min(), poly[:, 1].max(), st)
G = np.array(np.meshgrid(gx, gz)).reshape(2, -1).T; G = G[inside(G, poly)]
G = G[segdist(G, poly, np.roll(poly, -1, 0)) > .6 * st]
P2 = np.vstack([poly, G]); tri = Delaunay(P2).simplices
tri = tri[inside(P2[tri].mean(1), poly)]
dl = segdist(P2, lip2[:-1], lip2[1:]); dl[:len(lip2)] = 0; dn = dl / max(dl.max(), 1e-9)
zP = P2[:, 1]; depth_ = ym_at(zP) - yb_at(zP); topd = np.maximum(np.interp(zP, zm, ytop) - ym_at(zP), .2 * depth_)
DOME = float(opt('dome', '1'))                                         # palate/floor depth (thin beaks: less)
taper = DOME * (1 - .75 * ss(.55, 1, (zP - zc) / span))                         # thin snout and beak tips: keep the inside well inside
y_pal = ym_at(zP) + np.minimum(.3 * topd, .45 * depth_) * ss(0, .55, dn) * taper
y_flo = ym_at(zP) - .42 * depth_ * ss(0, .55, dn) * taper
pal = np.c_[P2[:, 0], y_pal, zP]; flo = np.c_[P2[:, 0], y_flo, zP]
flip = tri[:, [0, 2, 1]]
parts_mouth = [(pal, tri, np.zeros(len(pal))), (flo, flip, Jz(zP))]
# --beak=f: beaked animals - the roof and floor forward of f (share of the mouth from corner to tip) are horn like the
# beak itself, so looking into the open beak reads as solid beak, not a hole (Edgar 2026-11-29 05:07Z, Triceratops)
BEAK = float(opt('beak', '0')); beak_parts = []
if BEAK > 0:
    fz = (P2[tri].mean(1)[:, 1] - zc) / span
    for k_, (P_, F_, J_) in enumerate(parts_mouth[:2]):
        fr = fz > BEAK; beak_parts.append((P_, F_[fr], J_)); parts_mouth[k_] = (P_, F_[~fr], J_)
# throat: dark curtain from the palate's back edge down to the floor's back edge (stretches as the jaw opens)
bi = np.r_[len(lip2) - 1, np.arange(len(lip2), len(lip2) + back_n), 0]
thP, thJ, thF = [], [], []
for r_ in range(rows):
    u = r_ / (rows - 1); thP.append(pal[bi] + (flo[bi] - pal[bi]) * u); thJ.append(u * Jz(zP[bi]))
thP = np.vstack(thP); thJ = np.concatenate(thJ); nb_ = len(bi)
for r_ in range(rows - 1):
    for j in range(nb_ - 1):
        a, b, c, d = r_ * nb_ + j, r_ * nb_ + j + 1, (r_ + 1) * nb_ + j + 1, (r_ + 1) * nb_ + j; thF += [(a, b, c), (a, c, d)]
thF = np.array(thF)
floor_y = lambda x, z: ym_at(z) - .42 * DOME * (ym_at(z) - yb_at(z)) * ss(0, .55, segdist(np.c_[x, z], lip2[:-1], lip2[1:]) / max(dl.max(), 1e-9))
if TONGUE:
    zt0, zt1 = zc + .1 * span, zc + float(opt('tonguelen', '0.58')) * span; tz = np.linspace(zt0, zt1, 14); u = (tz - zt0) / (zt1 - zt0)
    halfw = np.array([np.abs(lip2[np.abs(lip2[:, 1] - z) < .06 * span + 1e-6, 0]).max(initial=.0) for z in tz])
    tw = .68 * halfw * np.sqrt(np.clip(1 - u ** 3, .1, 1)); nx = 11; tP, tF = [], []
    for i, z in enumerate(tz):
        x = np.linspace(-tw[i], tw[i], nx); y = floor_y(x, np.full(nx, z)) + .16 * (ym_at(z) - yb_at(z)) * np.sin(np.pi * np.linspace(0, 1, nx)) + .02 * Lh
        tP.append(np.c_[x, y, np.full(nx, z)])
    for i in range(len(tz) - 1):
        for j in range(nx - 1):
            a, b, c, d = i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j; tF += [(a, c, b), (a, d, c)]
    tP = np.vstack(tP); tF = np.array(tF)
MP, MF, MJ, off = [], [], [], 0
for P_, F_, J_ in parts_mouth: MP.append(P_); MF.append(F_ + off); MJ.append(J_); off += len(P_)
MP, MF, MJ = np.vstack(MP), np.vstack(MF), np.concatenate(MJ)
lipw_at = lambda z: np.interp(z, lip[np.argsort(lip[:, 2]), 2], np.abs(lip[np.argsort(lip[:, 2]), 0]))

def cone(base, d, r, h, n=8):
    """one tooth: a cone at base pointing along d"""
    d = d / np.linalg.norm(d); a = np.cross(d, [1, 0, 0]); a = a / (np.linalg.norm(a) + 1e-9); b = np.cross(d, a)
    ring = [base + r * (np.cos(t) * a + np.sin(t) * b) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    P = np.vstack(ring + [base + h * d]); Fc = [(i, (i + 1) % n, n) for i in range(n)]
    return P, np.array(Fc)
# teeth sit along the rolled-in lip (by arc length from the snout tip toward each corner), so they follow the curve of
# the jaw at the front too. Each set: (where along the side 0 = tip .. 1 = corner, radius, height, which jaws), sizes in Lh.
# Edgar 2026-11-29 05:07Z on the bear: "needs more teeth. Fill gaps"; Triceratops: "needs teeth or something".
SETS = {
    'canine': [(f, .014, .04, 'ul') for f in (.03, .08, .13)] + [(.21, .035, .16, 'ul')]
              + [(f, .013, .03, 'ul') for f in (.31, .38)] + [(f, .024, .035, 'ul') for f in (.48, .58, .68)],
    'sharp': [(f, .022 + .012 * (1 - f), .05 + .06 * (1 - f) ** 2, 'ul') for f in np.linspace(.03, .82, 13)],
    'peg': [(f, .016, .045, 'ul') for f in np.linspace(.03, .5, 10)],
    'beak': [(f, .016, .022, 'ul') for f in np.linspace(.5, .85, 8)],          # cheek-tooth rows behind a toothless beak
    'browse': [(f, .009, .03, 'l') for f in (.02, .06, .1, .14)] + [(f, .016, .022, 'ul') for f in np.linspace(.5, .85, 6)],
}
TP, TF, TJ, off = [], [], [], 0
it = int(np.argmax(lip[:, 2])); arc = np.r_[0, np.cumsum(step_)]
for side_idx in ((np.arange(it, -1, -1)), (np.arange(it, len(lip)))):
    sa = np.abs(arc[side_idx] - arc[it]); sa = sa / max(sa[-1], 1e-9)
    for f, r, h, jj in SETS.get(TEETH, []):
        k = side_idx[np.searchsorted(sa, f).clip(0, len(side_idx) - 1)]
        q = lip2s[k] + (lip2s[k] - lip2[k]) / max(DL, 1e-9) * 1.2 * r * Lh   # just inside the lip roll
        x, z = q; y = ym_at(z); r_, h_ = r * Lh, h * Lh
        for jaw_side, ydir in ((0.0, -1), (1.0, 1)):
            if (jaw_side == 0 and 'u' not in jj) or (jaw_side == 1 and 'l' not in jj): continue
            P_, F_ = cone(np.array([x, y - ydir * .25 * h_, z]), np.array([-.08 * np.sign(x), ydir, .05]), r_, h_)
            TP.append(P_); TF.append(F_ + off); TJ.append(np.full(len(P_), jaw_side)); off += len(P_)
if TP:
    TP, TF, TJ = np.vstack(TP), np.vstack(TF), np.concatenate(TJ)
    TJ = np.where(TJ > 0, Jz(TP[:, 2]), 0)
rep['teeth'] = 0 if not len(TP) else int(len(TF) // 8)
if TONGUE: parts_tongue = (tP, tF, Jz(tP[:, 2]))

# ---------- 4. write ----------
bm = trimesh.Trimesh(V2, F2, process=False); BN = bm.vertex_normals.copy()
LN = np.vstack(([BN[np.array(cS)]] if cS else []) + [np.array(bN)])   # cheeks shade like the lip they grow from (flat at rest,
# so their own normals are undefined); lip rolls face into the mouth
nrm = lambda P_, F_: trimesh.Trimesh(P_, F_, process=False).vertex_normals
parts = [{'name': 'body', 'P': V2, 'F': F2, 'N': BN, 'UV': np.c_[UV2[:, 0], 1 - UV2[:, 1]], 'tex': tex,
          'normal_tex': ntex, 'rough': .78 if ntex is not None else .85, 'metal': 0.0, 'attrs': {'_JAW': jaw}}]
# the back of the mouth goes almost black and nothing inside shines (Edgar 2026-11-29 14:01Z, T-rex and Utahraptor:
# "darken the back of his throat"; the grey he saw was the light's reflection off the inside)
MN = nrm(MP, MF); bk = MP[MF].mean(1)[:, 2] < zc + float(opt('backdark', '0.35')) * span
if (~bk).any():
    parts.append(mouth_surface('mouth', MP, MF[~bk], MN, MJ, color=(.03, .007, .006, 1), rough=1.0, metal=0.0, spec=.25))
if bk.any():
    parts.append(mouth_surface('mouth_back', MP, MF[bk], MN, MJ, color=(.006, .0015, .0012, 1), rough=1.0, metal=0.0, spec=0.0))
for k_, (P_, F_, J_) in enumerate(beak_parts):
    if len(F_):
        parts.append(mouth_surface('beak_inside_%d' % k_, P_, F_, nrm(P_, F_), J_,
                                   color=tuple(.6 * c for c in SKIN) + (1,), rough=.6, metal=0.0))
wf = (LF < n_web).all(1) if WEB else np.zeros(len(LF), bool)
parts.append({'name': 'lips', 'P': LP, 'F': LF[~wf], 'N': LN, 'color': LIPC + (1,), 'rough': .7, 'metal': 0.0,
              'double': True, 'attrs': {'_JAW': LJ}})
if wf.any():
    # the web's own skin: fine folds running parallel to its curved free edge, mottled scales, a darker rim at the edge
    # (Edgar 2026-11-29 14:04Z: "the webbing needs to have more detail or actually look like mouth webbing")
    g_ = np.random.default_rng(7); R_ = 256; ax_, ay_ = np.meshgrid(np.linspace(0, 1, R_), np.linspace(0, 1, R_))
    nz = np.asarray(Image.fromarray((g_.random((32, 32)) * 255).astype(np.uint8)).resize((R_, R_), Image.BICUBIC), float) / 255
    fine = g_.random((R_, R_)) * .5 + .5
    fold = np.sin(2 * np.pi * (ax_ * 11 + .35 * nz)) * (.35 + .65 * np.sin(np.pi * ay_))
    rim = ss(.86, .97, ax_); shade = (.82 + .2 * fold) * (.9 + .1 * fine) * (1 - .45 * rim) * (1 - .25 * ss(.3, 0, ax_))
    base = np.array([(.8 * c) ** (1 / 2.2) for c in SKIN]) * np.array([1.06, .97, .95])   # a touch warmer than the head
    wtex = Image.fromarray((np.clip(base[None, None] * shade[..., None], 0, 1) * 255).astype(np.uint8))
    parts.append({'name': 'webbing', 'P': LP[:n_web], 'F': LF[wf], 'N': LN[:n_web], 'UV': np.array(wUV), 'tex': wtex, 'rough': .85,
                  'metal': 0.0, 'double': True, 'spec': .3, 'attrs': {'_JAW': LJ[:n_web]}})
# Preserve the collapsed throat corners and their different weights so they can open with the jaw.
thN = throat_rest_normals(thP, nrm(thP, thF))
parts.append({'name': 'throat', 'P': thP, 'F': thF, 'N': thN, 'color': (.003, .0008, .0006, 1), 'rough': 1.0, 'metal': 0.0, 'spec': 0.0,
              'double': True, 'attrs': {'_JAW': thJ}})
if TONGUE:
    parts.append({'name': 'tongue', 'P': tP, 'F': tF, 'N': nrm(tP, tF), 'color': (.17, .045, .04, 1), 'rough': .55, 'metal': 0.0,
                  'double': True, 'attrs': {'_JAW': Jz(tP[:, 2])}})
if len(TP):
    parts.append({'name': 'teeth', 'P': TP, 'F': TF, 'N': nrm(TP, TF), 'color': (.86, .82, .70, 1), 'rough': .3, 'metal': 0.0,
                  'attrs': {'_JAW': TJ}})
if nost:   # dark oval openings lying in the pressed hollows, long along the head
    NP, NF, nu_, nv_ = [], [], 24, 8
    for c_, n_ in nost:
        a_ = np.cross(n_, [1., 0, 0]); a_ /= np.linalg.norm(a_); b_ = np.cross(n_, a_)
        th = np.linspace(0, np.pi, nv_ + 1); ph = np.linspace(0, 2 * np.pi, nu_ + 1); T_, P_ = np.meshgrid(th, ph, indexing='ij')
        loc = (np.sin(T_) * np.cos(P_))[..., None] * a_ * 1.5 + (np.sin(T_) * np.sin(P_))[..., None] * b_ + np.cos(T_)[..., None] * n_ * .12
        q_ = c_ + rN * loc.reshape(-1, 3)
        # lay the oval onto the skin (a flat oval on a curved snout poked out in a second spot on the Brachiosaurus)
        hit, ri, _ = bm.ray.intersects_location(q_ + n_ * .6 * rN, np.tile(-n_, (len(q_), 1)), multiple_hits=False)
        q_[ri] = hit + n_ * .04 * rN
        k0 = sum(len(p) for p in NP); NP.append(q_)
        NF += [(k0 + i * (nu_ + 1) + j, k0 + (i + 1) * (nu_ + 1) + j, k0 + (i + 1) * (nu_ + 1) + j + 1) for i in range(nv_) for j in range(nu_)]
        NF += [(k0 + i * (nu_ + 1) + j, k0 + (i + 1) * (nu_ + 1) + j + 1, k0 + i * (nu_ + 1) + j + 1) for i in range(nv_) for j in range(nu_)]
    NP = np.vstack(NP); NF = np.array(NF)
    parts.append({'name': 'nostrils', 'P': NP, 'F': NF, 'N': nrm(NP, NF), 'color': (.012, .009, .008, 1), 'rough': .6, 'metal': 0.0,
                  'double': True, 'attrs': {'_JAW': np.zeros(len(NP))}})
if balls: parts.append(eyeball_part(balls, EYEBALL, opt('iris', 'dark')))
for k, g in others.items():
    parts.append({'name': k, 'P': g.vertices, 'F': g.faces, 'N': g.vertex_normals, 'UV': np.c_[g.visual.uv[:, 0], 1 - g.visual.uv[:, 1]],
                  'tex': g.visual.material.baseColorTexture, 'rough': .08, 'metal': 0.0, 'attrs': {'_JAW': np.zeros(len(g.vertices))}})
extras = {'mouth': {'hinge': [round(float(v), 4) for v in hinge], 'corner_z': round(float(zc), 4), 'tip': [round(float(v), 4) for v in tip],
                    'gape_deg': float(opt('gape', '1')) * 28}}
import os
if os.environ.get('MOUTH_DUMP'): np.savez(os.environ['MOUTH_DUMP'], V=V2, F=F2, J=jaw, MP=MP, MF=MF, MJ=MJ, LP=LP, LF=LF, LJ=LJ, lip=lip, hinge=hinge, n_skin=n_skin, nV=len(V), nV0=nV0)
rep['triangles'] = int(sum(len(p['F']) for p in parts)); rep['out_bytes'] = write_glb(OUT, parts, extras=extras)
rep['hinge'] = extras['mouth']['hinge']
print(json.dumps(rep))
