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
BUDGET = int(opt('budget', '200000')); spare = 2600                      # mouth, tongue and teeth need about this many
room = BUDGET - spare - sum(len(g.faces) for g in others.values())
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
ym_at = lambda z: np.interp(z, zm, ymouth); yb_at = lambda z: np.interp(z, zm, ybot); hw_at = lambda z: np.interp(z, zm, half)
rep.update(eye=np.round(eye, 3).tolist(), sep=round(float(sep), 3), tip=np.round(tip, 3).tolist(), corner_z=round(float(zc), 3))

# ---------- 2. cut the skin along the mouth line ----------
C = V[F].mean(1); zone = (C[:, 2] > zc) & (np.linalg.norm(C - eye, axis=1) < 6 * sep) & (np.abs(C[:, 0]) < 1.3 * hw_at(C[:, 2]) + .1 * sep)
zone &= C[:, 1] < ey                                                   # the cut never reaches above the eyes
lower = zone & (C[:, 1] < ym_at(C[:, 2]))
upper_v = np.zeros(len(V), bool); lower_v = np.zeros(len(V), bool)
upper_v[F[~lower].ravel()] = True; lower_v[F[lower].ravel()] = True
both = np.nonzero(upper_v & lower_v)[0]
# only points on the cut itself (forward of the corner) are doubled; at the corner the two sides stay joined
both = both[V[both, 2] > zc + .02 * Lh]
dup = np.full(len(V), -1); dup[both] = len(V) + np.arange(len(both))
# a straight lip: points on the cut slide up or down onto the mouth line (each moves less than one face), so the
# lips close cleanly instead of in a saw-tooth
V = V.copy(); dy = ym_at(V[both, 2]) - V[both, 1]; mv = np.abs(dy) < .04 * Lh; V[both[mv], 1] += dy[mv]   # never drag a point far
V2 = np.vstack([V, V[both]]); UV2 = np.vstack([UV, UV[both]])
F2 = F.copy(); fl = F2[lower]; rem = dup[fl]; F2[lower] = np.where(rem >= 0, rem, fl)
rep['cut_points'] = int(len(both))
# jaw weights: lower faces' points ramp in from the corner; below-the-line skin behind the corner follows a little
jaw = np.zeros(len(V2)); lv = np.unique(F2[lower].ravel())
jaw[lv] = ss(zc - .05 * Lh, zc + .25 * Lh, V2[lv, 2])
back = (V2[:, 2] < zc) & (V2[:, 2] > zc - .35 * Lh) & (V2[:, 1] < ym_at(zc)) & (np.linalg.norm(V2 - eye, axis=1) < 3 * sep)
back[len(V):] = False
jaw[back] = np.maximum(jaw[back], .45 * ss(zc - .35 * Lh, zc, V2[back, 2]) * ss(ym_at(zc), yb_at(zc), V2[back, 1]))
hinge = np.array([0, ym_at(zc) + .15 * (ytop[0] - ybot[0]), zc - .3 * Lh])

# ---------- 3. inside of the mouth ----------
def strip_surface(zs_, left, right, ymid, ysag, nx=9):
    """a surface across the mouth for each z: from the left lip to the right lip, sagging by ysag in the middle"""
    P, Fc = [], []
    for i, z in enumerate(zs_):
        t = np.linspace(0, 1, nx); x = left[i] + (right[i] - left[i]) * t; y = ymid[i] + ysag[i] * np.sin(np.pi * t)
        P += [np.c_[x, y, np.full(nx, z)]]
    P = np.vstack(P)
    for i in range(len(zs_) - 1):
        for j in range(nx - 1):
            a, b, c, d = i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j
            Fc += [(a, b, c), (a, c, d)]
    return P, np.array(Fc)
nz = 24; zz = np.linspace(zc + .03 * Lh, tip[2] - float(opt('front', '0.1')) * (tip[2] - zc), nz)
# lip half-width along the mouth: from the cut points themselves (the skin's width at the mouth line)
cz, cx = V[both, 2], np.abs(V[both, 0]); lipx = np.full(nz, np.nan); edges_ = np.linspace(zc, tip[2], nz + 1)
for i in range(nz):
    m = (cz >= edges_[i]) & (cz < edges_[i + 1])
    if m.sum() >= 2: lipx[i] = np.percentile(cx[m], 90)
if np.isnan(lipx).all(): lipx = .9 * hw_at(zz)
ok_ = ~np.isnan(lipx); lipx = np.interp(np.arange(nz), np.arange(nz)[ok_], lipx[ok_])
lipw = .96 * lipx * np.sqrt(np.clip(1 - ((zz - zc) / (tip[2] - zc + 1e-6)) ** 3, .05, 1))   # narrow to the tip
ym = ym_at(zz); depth = ym - yb_at(zz)
pal_P, pal_F = strip_surface(zz, -lipw, lipw, ym + .01 * depth, .25 * depth)          # palate arches up
flo_P, flo_F = strip_surface(zz, -lipw, lipw, ym - .01 * depth, -.35 * depth)         # floor dips down
parts_mouth = [(pal_P, pal_F, 0.0), (flo_P, flo_F, 1.0)]
# throat: a wall at the back of the mouth from the palate down to the floor; it stretches as the jaw opens
z0 = zz[0]; rows = 7; nx = 9; thP, thF, thJ = [], [], []
for r_ in range(rows):
    u = r_ / (rows - 1); t = np.linspace(0, 1, nx); x = -lipw[0] + 2 * lipw[0] * t
    y_top = ym[0] + .01 * depth[0] + .25 * depth[0] * np.sin(np.pi * t); y_bot = ym[0] - .01 * depth[0] - .35 * depth[0] * np.sin(np.pi * t)
    thP.append(np.c_[x, y_top + (y_bot - y_top) * u, np.full(nx, z0 - .01 * Lh)]); thJ.append(np.full(nx, u))
thP = np.vstack(thP)
for r_ in range(rows - 1):
    for j in range(nx - 1):
        a, b, c, d = r_ * nx + j, r_ * nx + j + 1, (r_ + 1) * nx + j + 1, (r_ + 1) * nx + j; thF += [(a, b, c), (a, c, d)]
parts_mouth.append((thP, np.array(thF), 2.0))   # 2 = jaw share given per point below
# cheeks: skin walls between the lips over the back of the mouth (--cheek: share of the mouth length from the corner)
CHEEK = float(opt('cheek', '0.45')); ck = zz[(zz - zc) / (tip[2] - zc) <= CHEEK]
cheek_parts = []
if len(ck) >= 2:
    for side in (1, -1):
        P_, J_, F_ = [], [], []
        for i, z in enumerate(ck):
            xw = side * .985 * np.interp(z, zz, lipw); y_top = ym_at(z) + .01 * np.interp(z, zz, depth); y_bot = ym_at(z) - .01 * np.interp(z, zz, depth)
            for r_ in range(rows): u = r_ / (rows - 1); P_.append([xw, y_top + (y_bot - y_top) * u, z]); J_.append(u * ss(zc - .05 * Lh, zc + .25 * Lh, z))
        for i in range(len(ck) - 1):
            for r_ in range(rows - 1):
                a, b, c, d = i * rows + r_, i * rows + r_ + 1, (i + 1) * rows + r_ + 1, (i + 1) * rows + r_; F_ += [(a, b, c), (a, c, d)]
        cheek_parts.append((np.array(P_), np.array(F_), np.array(J_)))
if TONGUE:
    tz = np.linspace(zc + .12 * Lh, zc + .12 * Lh + .6 * (tip[2] - zc), 14); u = (tz - tz[0]) / (tz[-1] - tz[0])
    tw = .55 * np.interp(tz, zz, lipw) * np.sqrt(np.clip(1 - u ** 3, .1, 1)); tm = np.interp(tz, zz, ym - .36 * depth)
    tP, tF = strip_surface(tz, -tw, tw, tm, .18 * np.interp(tz, zz, depth), 11)
    parts_mouth.append((tP, tF, 1.0))
MP, MF, MJ, off = [], [], [], 0
for P_, F_, j in parts_mouth:
    MP.append(P_); MF.append(F_ + off); off += len(P_)
    MJ.append(np.concatenate(thJ) * ss(zc - .05 * Lh, zc + .25 * Lh, z0) if j == 2.0 else
              (ss(zc - .05 * Lh, zc + .25 * Lh, P_[:, 2]) if j > 0 else np.zeros(len(P_))))
for P_, F_, J_ in cheek_parts: MP.append(P_); MF.append(F_ + off); MJ.append(J_); off += len(P_)
MP, MF, MJ = np.vstack(MP), np.vstack(MF), np.concatenate(MJ)

def cone(base, d, r, h, n=8):
    """one tooth: a cone at base pointing along d"""
    d = d / np.linalg.norm(d); a = np.cross(d, [1, 0, 0]); a = a / (np.linalg.norm(a) + 1e-9); b = np.cross(d, a)
    ring = [base + r * (np.cos(t) * a + np.sin(t) * b) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    P = np.vstack(ring + [base + h * d]); Fc = [(i, (i + 1) % n, n) for i in range(n)]
    return P, np.array(Fc)
TP, TF, TJ, off = [], [], [], 0
if TEETH != 'none':
    sizes = {'sharp': (.045, .11, 1.0), 'peg': (.03, .04, .4), 'canine': (.02, .03, .35)}[TEETH]
    span = tip[2] - zc
    for side in (1, -1):
        for jaw_side, ydir in ((0.0, -1), (1.0, 1)):
            n_t = int(max(6, sizes[2] * 16))
            for q in np.linspace(.08, sizes[2] * .92, n_t):
                z = tip[2] - q * span; r = sizes[0] * Lh * (.7 + .6 * q); h = sizes[1] * Lh * (.6 + .8 * q)
                x = side * (np.interp(z, zz, lipw) - 1.6 * r); y = ym_at(z)
                if TEETH == 'canine': continue   # bears: only the big canines show
                P_, F_ = cone(np.array([x, y - ydir * .2 * h, z]), np.array([-.15 * side, ydir, .1]), r, h)
                TP.append(P_); TF.append(F_ + off); TJ.append(np.full(len(P_), jaw_side)); off += len(P_)
            if TEETH == 'canine':
                z = tip[2] - .3 * span; h = .16 * Lh; x = side * (np.interp(z, zz, lipw) - .1 * Lh); y = ym_at(z)
                P_, F_ = cone(np.array([x, y - ydir * .25 * h, z]), np.array([-.1 * side, ydir, .05]), .045 * Lh, h)
                TP.append(P_); TF.append(F_ + off); TJ.append(np.full(len(P_), jaw_side)); off += len(P_)
if TP:
    TP, TF, TJ = np.vstack(TP), np.vstack(TF), np.concatenate(TJ)
    TJ = np.where(TJ > 0, ss(zc - .05 * Lh, zc + .25 * Lh, TP[:, 2]), 0)
rep['teeth'] = 0 if not len(TP) else int(len(TF) // 8)

# ---------- 4. write ----------
bm = trimesh.Trimesh(V2, F2, process=False)
nrm = lambda P_, F_: trimesh.Trimesh(P_, F_, process=False).vertex_normals
parts = [{'name': 'body', 'P': V2, 'F': F2, 'N': bm.vertex_normals, 'UV': np.c_[UV2[:, 0], 1 - UV2[:, 1]], 'tex': tex,
          'normal_tex': ntex, 'rough': .78 if ntex is not None else .85, 'metal': 0.0, 'attrs': {'_JAW': jaw}}]
parts.append({'name': 'mouth', 'P': MP, 'F': MF, 'N': nrm(MP, MF), 'color': (.30, .075, .07, 1), 'rough': .35, 'metal': 0.0,
              'double': True, 'attrs': {'_JAW': MJ}})
if len(TP):
    parts.append({'name': 'teeth', 'P': TP, 'F': TF, 'N': nrm(TP, TF), 'color': (.86, .82, .70, 1), 'rough': .3, 'metal': 0.0,
                  'attrs': {'_JAW': TJ}})
for k, g in others.items():
    parts.append({'name': k, 'P': g.vertices, 'F': g.faces, 'N': g.vertex_normals, 'UV': np.c_[g.visual.uv[:, 0], 1 - g.visual.uv[:, 1]],
                  'tex': g.visual.material.baseColorTexture, 'rough': .08, 'metal': 0.0, 'attrs': {'_JAW': np.zeros(len(g.vertices))}})
extras = {'mouth': {'hinge': [round(float(v), 4) for v in hinge], 'corner_z': round(float(zc), 4), 'tip': [round(float(v), 4) for v in tip],
                    'gape_deg': float(opt('gape', '1')) * 28}}
rep['triangles'] = int(sum(len(p['F']) for p in parts)); rep['out_bytes'] = write_glb(OUT, parts, extras=extras)
rep['hinge'] = extras['mouth']['hinge']
print(json.dumps(rep))
