"""A real mouth for a finished animal (Edgar 2026-11-29: "All creatures/animals need mouths and to be fully operational
to look real"; the Brachiosaurus has to reach up and eat the tops off trees).

  python3 mouth.py finished.glb out.glb [--corner=0.15] [--line=0.35] [--teeth=sharp|peg|canine|none]
                   [--tongue=1] [--gape=1] [--cheek=0.45] [--eyes=x,y,z] [--preview=dir]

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

A = sys.argv[1:]; IN, OUT = A[0], A[1]
opt = lambda k, d: ([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[0]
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
ym_at = lambda z: np.interp(z, zm, ymouth); yb_at = lambda z: np.interp(z, zm, ybot); hw_at = lambda z: np.interp(z, zm, half)
rep.update(eye=np.round(eye, 3).tolist(), sep=round(float(sep), 3), tip=np.round(tip, 3).tolist(), corner_z=round(float(zc), 3))

balls = []
if EYEBALL:
    from eyeball import sink, eyeball_part
    VN = trimesh.Trimesh(V, F, process=False).vertex_normals
    for e_ in (L_, R_): n_ = sink(V, VN, e_, EYEBALL, np.array([0, 0, 1.])); balls.append((e_ - n_ * .42 * EYEBALL, n_))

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
C = V[F].mean(1); lower = (C[:, 1] < ym_at(C[:, 2])) & (C[:, 2] > zc) & (np.linalg.norm(C - eye, axis=1) < 6 * sep) & (C[:, 1] < ey) \
    & (np.abs(C[:, 0]) < 1.3 * hw_at(C[:, 2]) + .1 * sep)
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
CHEEK = float(opt('cheek', '0.45')); span = tip[2] - zc; rows = 5; cP, cU, cJ, cF, cS = [], [], [], [], []
lip_ids = {w: np.nonzero(on_lip & (np.r_[np.full(nV0, -1), wid] == w))[0][0] for w in path}
for side in (0, 1):
    seq = [w for w in (path if side == 0 else path[::-1])]
    run = []
    for w in seq:
        if (wpos[w, 2] - zc) / span > CHEEK: break
        run.append(w)
    if len(run) < 2: continue
    base = len(V2) + sum(len(p) for p in cP); pts, uvs, js = [], [], []
    for w in run:
        i = lip_ids[w]
        for r_ in range(rows): pts.append(V[i]); uvs.append(UV[i]); js.append(r_ / (rows - 1) * Jz(V[i, 2])); cS.append(i)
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
if cP:
    V2 = np.vstack([V2] + cP); UV2 = np.vstack([UV2] + cU); jaw = np.concatenate([jaw] + cJ); cF = np.array(cF)
    el = np.max([np.linalg.norm(V2[cF[:, a]] - V2[cF[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 0)
    cF = cF[el < max(3 * np.median(step_), 1.2 * DL)]; rep['lip_skin_faces'] = len(cF)   # no long slivers
    F2 = np.vstack([F2, cF])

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
    zt0, zt1 = zc + .1 * span, zc + .7 * span; tz = np.linspace(zt0, zt1, 14); u = (tz - zt0) / (zt1 - zt0)
    halfw = np.array([np.abs(lip2[np.abs(lip2[:, 1] - z) < .06 * span + 1e-6, 0]).max(initial=.0) for z in tz])
    tw = .5 * halfw * np.sqrt(np.clip(1 - u ** 3, .1, 1)); nx = 11; tP, tF = [], []
    for i, z in enumerate(tz):
        x = np.linspace(-tw[i], tw[i], nx); y = floor_y(x, np.full(nx, z)) + .12 * (ym_at(z) - yb_at(z)) * np.sin(np.pi * np.linspace(0, 1, nx)) + .005 * Lh
        tP.append(np.c_[x, y, np.full(nx, z)])
    for i in range(len(tz) - 1):
        for j in range(nx - 1):
            a, b, c, d = i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j; tF += [(a, c, b), (a, d, c)]
    tP = np.vstack(tP); parts_mouth.append((tP, np.array(tF), Jz(tP[:, 2])))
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
TP, TF, TJ, off = [], [], [], 0
if TEETH != 'none':
    sizes = {'sharp': (.045, .11, 1.0), 'peg': (.03, .04, .4), 'canine': (.02, .03, .35)}[TEETH]
    for side in (1, -1):
        for jaw_side, ydir in ((0.0, -1), (1.0, 1)):
            n_t = int(max(6, sizes[2] * 16))
            for q in np.linspace(.08, sizes[2] * .92, n_t):
                z = tip[2] - q * span; r = sizes[0] * Lh * (.7 + .6 * q); h = sizes[1] * Lh * (.6 + .8 * q)
                x = side * (lipw_at(z) - DL - 1.6 * r); y = ym_at(z)
                if TEETH == 'canine': continue   # bears: only the big canines show
                P_, F_ = cone(np.array([x, y - ydir * .2 * h, z]), np.array([-.15 * side, ydir, .1]), r, h)
                TP.append(P_); TF.append(F_ + off); TJ.append(np.full(len(P_), jaw_side)); off += len(P_)
            if TEETH == 'canine':
                z = tip[2] - .3 * span; h = .12 * Lh; x = side * (lipw_at(z) - DL - .1 * Lh); y = ym_at(z)
                P_, F_ = cone(np.array([x, y - ydir * .25 * h, z]), np.array([-.1 * side, ydir, .05]), .045 * Lh, h)
                TP.append(P_); TF.append(F_ + off); TJ.append(np.full(len(P_), jaw_side)); off += len(P_)
if TP:
    TP, TF, TJ = np.vstack(TP), np.vstack(TF), np.concatenate(TJ)
    TJ = np.where(TJ > 0, ss(zc - .05 * Lh, zc + .25 * Lh, TP[:, 2]), 0)
rep['teeth'] = 0 if not len(TP) else int(len(TF) // 8)

# ---------- 4. write ----------
bm = trimesh.Trimesh(V2, F2, process=False); BN = bm.vertex_normals.copy()
if cS: BN[n_skin:n_skin + len(cS)] = BN[np.array(cS)]                # cheeks: shaded like the lip they grow from
if bN: BN[n_skin + len(cS):] = np.array(bN)                         # lip rolls face into the mouth
nrm = lambda P_, F_: trimesh.Trimesh(P_, F_, process=False).vertex_normals
parts = [{'name': 'body', 'P': V2, 'F': F2, 'N': BN, 'UV': np.c_[UV2[:, 0], 1 - UV2[:, 1]], 'tex': tex,
          'normal_tex': ntex, 'rough': .78 if ntex is not None else .85, 'metal': 0.0, 'attrs': {'_JAW': jaw}}]
parts.append({'name': 'mouth', 'P': MP, 'F': MF, 'N': nrm(MP, MF), 'color': (.085, .018, .016, 1), 'rough': .5, 'metal': 0.0,
              'double': True, 'attrs': {'_JAW': MJ}})
parts.append({'name': 'throat', 'P': thP, 'F': thF, 'N': nrm(thP, thF), 'color': (.025, .006, .005, 1), 'rough': .6, 'metal': 0.0,
              'double': True, 'attrs': {'_JAW': thJ}})
if len(TP):
    parts.append({'name': 'teeth', 'P': TP, 'F': TF, 'N': nrm(TP, TF), 'color': (.86, .82, .70, 1), 'rough': .3, 'metal': 0.0,
                  'attrs': {'_JAW': TJ}})
if balls: parts.append(eyeball_part(balls, EYEBALL, opt('iris', 'dark')))
for k, g in others.items():
    parts.append({'name': k, 'P': g.vertices, 'F': g.faces, 'N': g.vertex_normals, 'UV': np.c_[g.visual.uv[:, 0], 1 - g.visual.uv[:, 1]],
                  'tex': g.visual.material.baseColorTexture, 'rough': .08, 'metal': 0.0, 'attrs': {'_JAW': np.zeros(len(g.vertices))}})
extras = {'mouth': {'hinge': [round(float(v), 4) for v in hinge], 'corner_z': round(float(zc), 4), 'tip': [round(float(v), 4) for v in tip],
                    'gape_deg': float(opt('gape', '1')) * 28}}
rep['triangles'] = int(sum(len(p['F']) for p in parts)); rep['out_bytes'] = write_glb(OUT, parts, extras=extras)
rep['hinge'] = extras['mouth']['hinge']
print(json.dumps(rep))
