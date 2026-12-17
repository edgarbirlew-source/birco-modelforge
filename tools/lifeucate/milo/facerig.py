# Face rig for a one-mesh character whose eyes, brows and mouth are painted on the head (Milo v5, Rodin builds).
# Adds ARKit-named morph targets to the body mesh, which the Workbench Face panel (workbench/face-rig.js) drives:
#   eyeBlinkLeft/Right, eyeSquintLeft/Right  upper lid skin slides down over the eye, lashes meet at the lower lid
#   eyeLookOut/In/Up/Down Left/Right          the painted iris slides inside the eye opening (lash line stays put)
#   jawOpen                                   lower face drops, the painted mouth line opens
#   mouthSmileLeft/Right, mouthFrownLeft/Right  mouth corners up / down
#   browInnerUp, browOuterUpLeft/Right, browDownLeft/Right
# and two empty nodes eye.L / eye.R (children of the head bone, at the eye centres) that Workbench glasses sit on.
# The eye and mouth areas are subdivided twice first so painted features move smoothly (the build is coarse there).
# usage: facerig.py IN.glb OUT.glb      (run on the final, scaled file; prints what it found)
import sys, os, io, json, struct
import numpy as np
from PIL import Image
from scipy.interpolate import griddata
from scipy.spatial import cKDTree
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

src, dst = sys.argv[1:3]
raw = open(src, 'rb').read(); jl = struct.unpack_from('<I', raw, 12)[0]
g = json.loads(raw[20:20 + jl]); BIN = bytearray(raw[28 + jl:])
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = CT[a['componentType']]; k = NC[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0); it = np.dtype(t).itemsize
    if st and st != k * it:
        r = np.frombuffer(bytes(BIN), np.uint8, count=st * a['count'], offset=off).reshape(-1, st)[:, :k * it].copy()
        return r.view(t).reshape(a['count'], k)
    return np.frombuffer(bytes(BIN), t, count=a['count'] * k, offset=off).reshape(a['count'], k).copy()

def add(arr, ctype, typ, target=None, minmax=False):
    """append an array as a new bufferView + accessor, return accessor index"""
    global BIN
    arr = np.ascontiguousarray(arr.astype(CT[ctype])); pad = (-len(BIN)) % 4; BIN += b'\0' * pad
    bv = {'buffer': 0, 'byteOffset': len(BIN), 'byteLength': arr.nbytes}
    if target: bv['target'] = target
    g['bufferViews'].append(bv); BIN += arr.tobytes()
    a = {'bufferView': len(g['bufferViews']) - 1, 'componentType': ctype, 'count': len(arr), 'type': typ}
    if minmax: a['min'] = arr.reshape(len(arr), -1).min(0).tolist(); a['max'] = arr.reshape(len(arr), -1).max(0).tolist()
    g['accessors'].append(a); return len(g['accessors']) - 1

# ---- body mesh (the one carrying the face) ----
bodyN = next(i for i, n in enumerate(g['nodes']) if n.get('extras', {}).get('mf_layer') == 'body')
prim = g['meshes'][g['nodes'][bodyN]['mesh']]['primitives'][0]; at = prim['attributes']
P, Nn, UV = acc(at['POSITION']).astype(np.float64), acc(at['NORMAL']).astype(np.float64), acc(at['TEXCOORD_0']).astype(np.float64)
Jt, Wt = acc(at['JOINTS_0']).astype(np.int64), acc(at['WEIGHTS_0']).astype(np.float64); T = acc(prim['indices']).reshape(-1, 3).astype(np.int64)
mat = g['materials'][prim['material']]; im = g['images'][g['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
v = g['bufferViews'][im['bufferView']]
img = np.asarray(Image.open(io.BytesIO(bytes(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]))).convert('RGB')).astype(np.float64)
TH, TW = img.shape[:2]
def colour(uv):
    p = np.clip((uv * [TW, TH]).astype(int), 0, [TW - 1, TH - 1]); return img[p[:, 1], p[:, 0]]

skinJ = g['skins'][g['nodes'][bodyN]['skin']]['joints']; IBM = acc(g['skins'][g['nodes'][bodyN]['skin']]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
headNode = next(i for i, n in enumerate(g['nodes']) if n.get('name') == 'head'); hj = skinJ.index(headNode)
Rhead = np.linalg.inv(IBM[hj])   # head bone world matrix at rest
H = P[:, 1].max() - P[:, 1].min(); S = H / 1.28   # sizes below are for a 1.28 m character, scaled to this one

# ---- find the eyes (white sclera on the front of the head) ----
C = colour(UV); mx, mn = C.max(1), C.min(1); lum = C.mean(1)
headw = (Wt * (Jt == hj)).sum(1)
front = (headw > 0.5) & (Nn[:, 2] > 0.25)
scl = front & (mn > 185) & (mx - mn < 45)
eyes = {}
for side, s in (('L', 1), ('R', -1)):
    q = P[scl & (np.sign(P[:, 0]) == s)]
    if len(q) < 4: sys.exit('no ' + side + ' eye found')
    eyes[side] = q.mean(0)
print('eye seeds', {k: v.round(3).tolist() for k, v in eyes.items()})
dark = (lum < 120)
# ---- find the mouth: the painted line, sampled from the texture over the face front between nose and chin ----
ylo = min(e[1] for e in eyes.values())
fr = (Nn[:, 2] > 0.3) & (P[:, 2] > np.median([e[2] for e in eyes.values()]) - 0.06 * S) & (np.abs(P[:, 1] - (ylo - 0.1 * S)) < 0.1 * S) & (np.abs(P[:, 0]) < 0.1 * S)
MX = np.linspace(-0.08, 0.08, 161) * S; MY = np.linspace(ylo - 0.12 * S, ylo - 0.072 * S, 97)
GX, GY = np.meshgrid(MX, MY); GU = griddata(P[fr][:, :2], UV[fr], np.c_[GX.ravel(), GY.ravel()], method='linear')
okU = np.isfinite(GU).all(1); GL = np.full(len(GU), np.nan); GL[okU] = colour(GU[okU]).mean(1); GL = GL.reshape(GY.shape)
med = np.nanmedian(GL); jm = np.nanargmin(np.where(np.isfinite(GL), GL, 1e9), 0); lmin = GL[jm, np.arange(len(MX))]
line = lmin < med - 35; ci = len(MX) // 2
lo = ci; hi = ci
while lo > 0 and line[lo - 1]: lo -= 1
while hi < len(MX) - 1 and line[hi + 1]: hi += 1
if hi - lo < 6: sys.exit('no mouth line found')
MLX = MX[lo:hi + 1]; MLY = MY[jm[lo:hi + 1]]
MLY = np.convolve(np.r_[MLY[:2], MLY, MLY[-2:]], np.ones(5) / 5, 'valid')   # smooth the line
def mouth_y(xq): return np.interp(xq, MLX, MLY)
mw = float(min(-MLX[0], MLX[-1]))
cz0 = griddata(P[fr][:, :2], P[fr][:, 2], [[0, float(mouth_y(0))]], method='linear')[0]
mouth = np.array([0.0, float(mouth_y(0)), float(cz0)])
print('mouth line x', round(MLX[0], 4), round(MLX[-1], 4), 'centre y', round(mouth[1], 4), 'corner y', round(float(mouth_y(mw)), 4))
print('mouth seed', mouth.round(3).tolist())

# ---- subdivide (twice) the triangles around the eyes and the mouth ----
def subdivide(P, Nn, UV, Jt, Wt, T, region):
    key = np.round(P * 1e5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()
    sel = region[T].all(1)
    WT = wid[T]; E = np.stack([np.sort(WT[:, [0, 1]], 1), np.sort(WT[:, [1, 2]], 1), np.sort(WT[:, [2, 0]], 1)], 1)
    ek = E[..., 0] * (wid.max() + 1) + E[..., 1]
    split = set(np.unique(ek[sel]).tolist())
    newP, newN, newUV, newJ, newW = [P], [Nn], [UV], [Jt], [Wt]; mid = {}; cnt = [len(P)]
    def midpoint(a, b):
        k = (min(a, b), max(a, b))
        if k in mid: return mid[k]
        i = cnt[0]; cnt[0] += 1; mid[k] = i
        newP.append(((P[a] + P[b]) / 2)[None]); n = Nn[a] + Nn[b]; newN.append((n / (np.linalg.norm(n) or 1))[None]); newUV.append(((UV[a] + UV[b]) / 2)[None])
        w = {}
        for j, ww in zip(np.r_[Jt[a], Jt[b]], np.r_[Wt[a], Wt[b]] / 2): w[j] = w.get(j, 0) + ww
        top = sorted(w.items(), key=lambda t: -t[1])[:4]; jj = [t[0] for t in top] + [0] * (4 - len(top)); wv = np.array([t[1] for t in top] + [0] * (4 - len(top)))
        newJ.append(np.array(jj)[None]); newW.append((wv / wv.sum())[None]); return i
    out = []
    for t, (tri, eks) in enumerate(zip(T, ek)):
        s = [k in split for k in eks]; a, b, c = tri
        if not any(s): out.append(tri); continue
        if all(s):
            ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a); out += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]; continue
        # rotate so the split edges come first
        vs = [a, b, c]
        for r in range(3):
            if s[0] and (sum(s) == 1 or s[1]): break
            vs = vs[1:] + vs[:1]; s = s[1:] + s[:1]
        a, b, c = vs
        if sum(s) == 1:
            m = midpoint(a, b); out += [[a, m, c], [m, b, c]]
        else:
            m1, m2 = midpoint(a, b), midpoint(b, c); out += [[a, m1, c], [m1, b, m2], [m1, m2, c]]
    return (np.vstack(newP), np.vstack(newN), np.vstack(newUV), np.vstack(newJ).astype(np.int64), np.vstack(newW), np.array(out, np.int64))

def boxes(P):
    r = np.zeros(len(P), bool)
    for e in eyes.values(): r |= (np.abs(P[:, 0] - e[0]) < 0.058 * S) & (np.abs(P[:, 1] - e[1]) < 0.045 * S) & (P[:, 2] > e[2] - 0.05 * S)
    r |= (np.abs(P[:, 0]) < mw + 0.015 * S) & (P[:, 1] > mouth[1] - 0.03 * S) & (P[:, 1] < mouth_y(mw) + 0.012 * S) & (P[:, 2] > mouth[2] - 0.05 * S)
    return r
n0 = len(P)
for lvl in range(int(os.environ.get('FACE_SUBDIV', '1'))):
    P, Nn, UV, Jt, Wt, T = subdivide(P, Nn, UV, Jt, Wt, T, boxes(P))
print('vertices', n0, '->', len(P), 'triangles', len(T))
C = colour(UV); mx, mn = C.max(1), C.min(1); lum = C.mean(1); x, y, z = P.T
headw = (Wt * (Jt == hj)).sum(1); front = (headw > 0.5) & (Nn[:, 2] > 0.2)
dark = lum < 120
skinc = (C[:, 0] - C[:, 2] > 50) & (lum > 140) & (mx - mn < 150)
key = np.round(P * 1e5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel(); nw = wid.max() + 1
WT = wid[T]

def tdz(dx, dy, cap=0.004):
    """z change that keeps a vertex on its own tangent plane when it slides by (dx, dy)"""
    nz = np.maximum(Nn[:, 2], 0.35); return np.clip(-(Nn[:, 0] * dx + Nn[:, 1] * dy) / nz, -cap * S, cap * S)

def surf(mask):
    """z of the face surface over (x, y), from the front-facing vertices in mask"""
    pts = P[mask]; return lambda X, Y: griddata(pts[:, :2], pts[:, 2], np.c_[X, Y], method='linear')

def component(mask, seed_pts):
    """welded connected component(s) of mask containing the vertices nearest seed_pts"""
    m = np.zeros(nw, bool); m[wid[mask]] = True
    e = WT[m[WT].all(1)]; r = np.r_[e[:, 0], e[:, 1], e[:, 2]]; c = np.r_[e[:, 1], e[:, 2], e[:, 0]]
    _, lab = connected_components(sp.csr_matrix((np.ones(len(r)), (r, c)), shape=(nw, nw)), directed=False)
    idx = np.where(mask)[0]; tree = cKDTree(P[idx]); keep = set()
    for s in seed_pts: keep.add(lab[wid[idx[tree.query(s)[1]]]])
    return np.isin(lab[wid], list(keep)) & mask

D = {}   # morph name -> delta array
def delta(name): return D.setdefault(name, np.zeros_like(P))

# ---- eyes: the opening is the non-skin patch around the sclera (lashes, white, iris) ----
info = {'eyes': {}}
for side, s in (('L', 1), ('R', -1)):
    e = eyes[side]
    box = front & (np.abs(x - e[0]) < 0.045 * S) & (np.abs(y - e[1]) < 0.04 * S)
    seeds = P[box & (mn > 185) & (mx - mn < 45)]
    patch = component(box & ~skinc, seeds); info.setdefault('patch', {})[side] = patch
    q = P[patch]; cx, cy = (q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2
    a, b = (q[:, 0].max() - q[:, 0].min()) / 2 * 1.04, (q[:, 1].max() - q[:, 1].min()) / 2 * 1.06
    zs = surf(front & (np.abs(x - cx) < 2.2 * a) & (np.abs(y - cy) < 3 * b))
    cz = float(zs(np.array([cx]), np.array([cy]))[0])
    info['eyes'][side] = dict(c=[cx, cy, cz], a=a, b=b); ZS = info.setdefault('zs', {}); ZS[side] = zs; print('eye', side, 'centre', np.round([cx, cy, cz], 4).tolist(), 'half width', round(a, 4), 'half height', round(b, 4))
    u = (x - cx) / a; vv = (y - cy) / b; rho2 = u * u + vv * vv
    inside = (rho2 < 1) & front & (z > cz - 0.03 * S)
    # look: the iris slides; zero at the lash line
    rho = np.sqrt(rho2); rc = 0.6   # the iris (inner half) slides as a rigid disc; only the white towards the rim stretches
    f = np.where(inside, np.where(rho < rc, 1.0, np.clip((1 - rho) / (1 - rc), 0, 1) ** 1.3), 0)
    out = 1 if side == 'L' else -1   # 'out' is toward the character's own side
    for nm, dx, dy in (('eyeLookOut', 0.22 * a * out, 0), ('eyeLookIn', -0.22 * a * out, 0), ('eyeLookUp', 0, 0.17 * b), ('eyeLookDown', 0, -0.17 * b)):
        d = delta(nm + ('Left' if side == 'L' else 'Right'))
        d[:, 0] = np.where(inside, dx * f, d[:, 0]); d[:, 1] = np.where(inside, dy * f, d[:, 1]); d[:, 2] = np.where(inside, tdz(dx * f, dy * f), d[:, 2])
    # blink: each column of the opening; interior and upper lashes compress onto the lower lid, the skin above follows down
    brow_gap = P[front & dark & (np.abs(x - cx) < a) & (y > cy + b) & (y < cy + 3.5 * b)]
    yb_top = (brow_gap[:, 1].min() if len(brow_gap) else cy + 2.2 * b)
    band = max(0.35 * b, min(0.9 * b, (yb_top - (cy + b)) * 0.8))
    uu = np.clip(u, -1, 1); half = b * np.sqrt(np.clip(1 - uu * uu, 0, 1)); yt, ybot = cy + half, cy - half; yU = yt + band * np.sqrt(np.clip(1 - uu * uu, 0, 1))
    col = (np.abs(u) < 1) & front & (y > ybot) & (y < yU) & (z > cz - 0.03 * S)
    # bottom to top: lower lid, white+iris (squeezed flat), upper lashes (kept as a thin dark line), skin band (stretched over the eye)
    h = np.maximum(yt - ybot, 1e-9); sN = np.clip((y - ybot) / h, 0, 1); s0, e0, e1 = 0.74, 0.02, 0.13
    inner = np.where(sN < s0, e0 * sN / s0, e0 + (sN - s0) / (1 - s0) * (e1 - e0))
    newy = np.where(y <= yt, ybot + inner * h, ybot + e1 * h + (y - yt) / np.maximum(yU - yt, 1e-9) * (yU - ybot - e1 * h))
    lid_lift = 0.0018 * S   # the closed lid sits a hair proud of the eye, so the painted eye cannot show through
    tt = np.clip((newy - ybot) / np.maximum(yU - ybot, 1e-9), 0, 1); dome = 0.3 * b * np.sqrt(np.clip(1 - uu * uu, 0, 1)) * np.sin(np.pi * tt) ** 0.6   # the closed lid is round like the eyeball under it
    Zd = dome + tdz(0, newy - y, 0.006) + lid_lift * np.where(y <= yt, 1, np.clip((yU - y) / np.maximum(yU - yt, 1e-9), 0, 1))
    if os.environ.get('FACE_BODY_BLINK') != '1': continue
    d = delta('eyeBlink' + ('Left' if side == 'L' else 'Right'))
    d[:, 1] = np.where(col, newy - y, 0); d[:, 2] = np.where(col, Zd, 0)
    delta('eyeSquint' + ('Left' if side == 'L' else 'Right'))[:] = d * 0.35

# ---- mouth: jaw opens the painted line (upper lip stays, everything below drops); corners move for smile/frown ----
info['mouth'] = dict(y=float(mouth[1]), half_width=mw)
yl = mouth_y(np.clip(x, MLX[0], MLX[-1])); t = tline = 0.003 * S
chin = mouth[1] - 0.085 * S
reg = (np.abs(x) < 1.7 * mw) & (y > chin) & (y < yl + t) & (z > mouth[2] - 0.11 * S) & (Nn[:, 1] < 0.9)
lat = np.clip(1 - (x / (1.7 * mw)) ** 2, 0, 1)
vert = np.clip((yl + 0.5 * t - y) / t, 0, 1) * np.clip((z - (mouth[2] - 0.11 * S)) / (0.04 * S), 0, 1)
A = 0.011 * S; dyj = np.where(reg, -A * lat * vert, 0)
d = delta('jawOpen'); d[:, 1] = dyj; d[:, 2] = np.where(reg, -0.25 * A * lat * vert, 0)   # chin swings slightly back
for side, s_ in (('Left', 1), ('Right', -1)):
    corner = np.array([s_ * mw, float(mouth_y(s_ * mw))]); dist = np.hypot(x - corner[0], (y - corner[1]) * 1.2); R0 = 0.034 * S
    w = np.where((dist < R0) & (z > mouth[2] - 0.04 * S) & (Nn[:, 2] > 0.2), (1 - dist / R0) ** 2, 0)
    for nm, dx, dy in (('mouthSmile', 0.004 * S * s_, 0.009 * S), ('mouthFrown', 0.0015 * S * s_, -0.015 * S)):
        d = delta(nm + side)
        d[:, 0], d[:, 1] = dx * w, dy * w; d[:, 2] = np.where(w > 0, tdz(dx * w, dy * w), 0)

# ---- brows: the dark strips above the eyes (raised geometry); skin around follows with a soft edge ----
for side, s in (('Left', 1), ('Right', -1)):
    E = info['eyes'][side[0]]; cx, cy, a, b = E['c'][0], E['c'][1], E['a'], E['b']
    bb = front & dark & (np.abs(x - cx) < 1.3 * a) & (y > cy + 1.1 * b) & (y < cy + 2.9 * b)
    br = component(bb, [P[bb][np.argmin(np.hypot(P[bb][:, 0] - cx, P[bb][:, 1] - (cy + 1.9 * b)))]]) if bb.any() else bb
    if not br.any(): continue
    q = P[br]; bx0, bx1 = q[:, 0].min(), q[:, 0].max(); byc = q[:, 1].mean()
    # the brow and the paint just round it move as one piece (no smeared streaks); the skin beyond stretches over a wide, soft band
    core, band = 0.004 * S, 0.028 * S
    tree = cKDTree(q); dd = tree.query(P, distance_upper_bound=core + band)[0]
    ww = np.clip(1 - (dd - core) / band, 0, 1); ww = ww * ww * (3 - 2 * ww)
    w = np.where(front & np.isfinite(dd) & (y < q[:, 1].max() + 0.008 * S) & ~(dark & (dd > core) & ((y > q[:, 1].max() + 0.003 * S) | (x < bx0 - core) | (x > bx1 + core))), ww, 0)   # hair at the hairline and temples stays put
    t = np.clip((x - bx0) / max(bx1 - bx0, 1e-6), 0, 1); inner = (1 - t) if s > 0 else t   # 1 at the nose end
    up = 0.016 * S
    delta('browInnerUp')[:, 1] += up * w * inner ** 1.5
    delta('browOuterUp' + side)[:, 1] += up * w * (1 - inner) ** 1.5
    delta('browDown' + side)[:, 1] += -0.8 * up * w * (0.4 + 0.6 * inner)
    info.setdefault('brows', {})[side] = [round(float(bx0), 4), round(float(bx1), 4), round(float(byc), 4)]


# ---- eyelids: a separate skin-coloured lid per eye (painted eyes have no lid to close). At rest each lid is folded up into the
# upper lash line, just under the surface; eyeBlink slides it down over the eye to the lower lid, round like the eyeball, with a
# dark lash line along its bottom edge. Squint is 35 percent of a blink. ----
NU, NT = 28, 12
skin_rgb = np.percentile(C[front & skinc & (np.abs(x) < 0.12 * S) & (y > min(e['c'][1] for e in info['eyes'].values()) + 0.5 * b) & (y < min(e['c'][1] for e in info['eyes'].values()) + 2.0 * b)], 70, axis=0) / 255
lash_rgb = np.array([0.22, 0.12, 0.08])
LP, LN, LC, LT, LTG = [], [], [], [], {}
for side in ('L', 'R'):
    E = info['eyes'][side]; cx, cy, cz = E['c']; a, b = E['a'], E['b']; zs = info['zs'][side]; base = len(LP) and sum(len(q) for q in LP)
    u = np.sin(np.linspace(-1.47, 1.47, NU)); t = np.linspace(0, 1, NT)   # denser towards the pointed ends
    U_, T_ = np.meshgrid(u, t); U_, T_ = U_.ravel(), T_.ravel()
    LS, LX = 1.15, 1.25   # the lid reaches past the eye opening, so its edge lies on (and just under) the skin round the eye
    hw = np.sqrt(np.clip(1 - U_ ** 2, 0, 1)); X = cx + 1.06 * LX * a * U_; ytop = cy + 1.1 * LS * b * hw; ybot = cy - 1.04 * LS * b * hw
    Yc = ytop + (ybot - ytop) * T_
    near = front & (np.abs(x - cx) < 1.6 * a) & (np.abs(y - cy) < 1.8 * b); ktree = cKDTree(P[near][:, :2]); kz = P[near][:, 2]
    def zsurf(xx, yy, r=0.004 * S):
        """highest point of the face within r of (x, y): the lid must clear the lashes and the bulge of the painted eye"""
        out = np.full(len(xx), cz)
        for i, nb in enumerate(ktree.query_ball_point(np.c_[xx, yy], r)):
            if nb: out[i] = kz[nb].max()
        return out
    def smooth(Z):
        Z = Z.reshape(NT, NU).copy()
        for _ in range(3): Z[1:-1, 1:-1] = 0.5 * Z[1:-1, 1:-1] + 0.125 * (Z[:-2, 1:-1] + Z[2:, 1:-1] + Z[1:-1, :-2] + Z[1:-1, 2:])
        return Z.ravel()
    lift = 0.0012 * S
    # the closed lid spans the eye opening from rim to rim (the eye's own bulge is pushed back under it by the body's blink
    # shape, below), domed a little like an eyelid over an eyeball
    def zlow(xx, yy, r=0.002 * S):
        out = np.full(len(xx), cz)
        for i, nb in enumerate(ktree.query_ball_point(np.c_[xx, yy], r)):
            if nb: out[i] = kz[nb].min()
        return out
    # the lid is a smooth dome over the plane through the skin just outside the eye opening: its edge passes under the skin
    # round the eye (no outline), its middle stands a little proud; the painted eye is pushed back behind that plane
    hu = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    zt = zlow(cx + 1.06 * LX * a * u, cy + 1.1 * LS * b * hu); zb = zlow(cx + 1.06 * LX * a * u, cy - 1.04 * LS * b * hu)
    for _ in range(25): zt[1:-1] = 0.5 * zt[1:-1] + 0.25 * (zt[:-2] + zt[2:]); zb[1:-1] = 0.5 * zb[1:-1] + 0.25 * (zb[:-2] + zb[2:])
    ZT, ZB = np.tile(zt, NT), np.tile(zb, NT)
    plane = ZT + (ZB - ZT) * T_
    e = np.clip(np.minimum.reduce([(hw - 0.2) / 0.45, T_ / 0.15, (1 - T_) / 0.1]), 0, 1); e = e * e * (3 - 2 * e)   # 0 on the lid's edge
    Zc = plane - 0.0015 * S + e * (0.0025 * S + 0.12 * b * np.sin(np.pi * T_) ** 0.7)
    Zr = np.tile(Zc[:NU], NT) - 0.001 * S - 0.003 * S * T_   # folded up under the lash line: the rows stack inward, behind the face surface
    rl = ((x - cx) / (1.06 * LX * a)) ** 2 + ((y - cy) / (1.07 * LS * b)) ** 2
    ro = ((x - cx) / (1.06 * a)) ** 2 + ((y - cy) / (1.07 * b)) ** 2
    # full push inside the opening, fading out towards the lid's edge (the lash wings go back too; no cliff)
    wpush = np.where((Nn[:, 2] > 0.1) & (headw > 0.3) & (z > cz - 0.03 * S), np.minimum(np.clip((1.12 - ro) / 0.12, 0, 1), np.clip((0.8 - rl) / 0.3, 0, 1)), 0)
    m_in = wpush > 0
    uu_ = np.clip((x - cx) / (1.06 * LX * a), -0.999, 0.999); hh = np.sqrt(np.clip(1 - uu_ ** 2, 1e-6, 1))
    tq = np.clip((cy + 1.1 * LS * b * hh - y) / (2.14 * LS * b * hh), 0, 1)
    pl = np.interp(uu_, u, zt) + (np.interp(uu_, u, zb) - np.interp(uu_, u, zt)) * tq
    db = delta('eyeBlink' + ('Left' if side == 'L' else 'Right')); db[:, 2] = np.where(m_in, wpush * np.minimum(0, pl - 0.003 * S - z), db[:, 2])
    delta('eyeSquint' + ('Left' if side == 'L' else 'Right'))[:, 2] = db[:, 2] * 0.35
    closed = np.c_[X, Yc, Zc]; rest = np.c_[X, ytop, Zr]
    # normals of the closed lid from the grid
    G = closed.reshape(NT, NU, 3); du = np.gradient(G, axis=1); dt = np.gradient(G, axis=0); nn = np.cross(dt, du).reshape(-1, 3)
    nn[nn[:, 2] < 0] *= -1; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12); nn[~np.isfinite(nn).all(1)] = [0, 0, 1]
    # colour: the painted skin round the eye (nearest skin points), a soft crease near the top, the lash line where the lid meets
    # the lower lid
    sk = front & skinc & (np.abs(x - cx) < 1.8 * a) & (np.abs(y - cy) < 2.0 * b); st = cKDTree(P[sk][:, :2])
    _, nb = st.query(np.c_[X, Yc], k=40); base = 0.5 * C[sk][nb].mean(1) / 255 + 0.5 * skin_rgb
    t_open = (ytop - (cy - 1.04 * b * hw)) / np.maximum(ytop - ybot, 1e-9)   # where the eye opening's bottom falls on the lid
    lash = np.clip(1 - np.abs(T_ - (t_open - 0.03)) / 0.035, 0, 1) * (hw > 0.15)
    crease = 0.1 * np.clip(1 - np.abs(T_ - 0.3) / 0.08, 0, 1) * hw
    col = (base * (1 - crease)[:, None]) * (1 - lash)[:, None] + lash_rgb * lash[:, None]
    col = np.clip(col, 0, 1) ** 2.2   # glTF vertex colours are linear
    q = np.arange(NT * NU).reshape(NT, NU); f = []
    for i in range(NT - 1):
        for j in range(NU - 1):
            v0, v1, v2, v3 = q[i, j], q[i, j + 1], q[i + 1, j], q[i + 1, j + 1]; f += [[v0, v2, v1], [v1, v2, v3]]
    off = sum(len(p_) for p_ in LP); LP.append(rest); LN.append(nn); LC.append(col); LT.append(np.array(f) + off)
    nm = 'Left' if side == 'L' else 'Right'; LTG[side] = (off, closed - rest)
LP, LN, LC, LT = np.vstack(LP), np.vstack(LN), np.vstack(LC), np.vstack(LT); nL = len(LP)
lid_targets = {}
for side, nm in (('L', 'Left'), ('R', 'Right')):
    off, dd = LTG[side]; full = np.zeros((nL, 3)); full[off:off + len(dd)] = dd
    lid_targets['eyeBlink' + nm] = full; lid_targets['eyeSquint' + nm] = full * 0.35
# body-space -> the lids are skinned to the head bone only, in the same skin as the body

# ---- mouth: the mouth is painted on (no opening or inside), so jawOpen also slides out a separate mouth piece: a dark opening with a
# lip-red rim and a hint of tongue, lying just over the painted line and the skin that the jaw stretches below it. At rest it is
# folded up behind the upper lip (inside the face). FACE_MOUTH=0 leaves it out. ----
MOUTH = os.environ.get('FACE_MOUTH', '1') != '0'
MU, MT = 30, 8
um = np.sin(np.linspace(-1.47, 1.47, MU)); tm = np.linspace(0, 1, MT); UM, TM = np.meshgrid(um, tm); UM, TM = UM.ravel(), TM.ravel()
MXg = mw * 1.0 * UM; latg = np.clip(1 - (MXg / (1.7 * mw)) ** 2, 0, 1); hwm = np.sqrt(np.clip(1 - UM ** 2, 0, 1))
t = tline; ytopm = mouth_y(MXg) + 0.25 * t
mreg = front & (np.abs(x) < 1.3 * mw) & (np.abs(y - mouth[1]) < 0.03 * S) & (z > mouth[2] - 0.04 * S); mtree = cKDTree(P[mreg][:, :2]); mz = P[mreg][:, 2]
def mzs(xx, yy, r=0.003 * S):
    out = np.full(len(xx), mouth[2])
    for i, nb in enumerate(mtree.query_ball_point(np.c_[xx, yy], r)):
        if nb: out[i] = mz[nb].max()
    return out
zline = mzs(MXg, mouth_y(MXg))
hopen = (A * latg + 0.5 * t) * hwm ** 0.7   # opening height: widest in the middle, closing to the corners
Yo = ytopm - hopen * TM; Zo = zline + 0.0013 * S - 0.12 * A * latg * TM * hwm ** 0.7
Yr = ytopm - 0.0006 * S * TM - 0.0002 * S; Zr_m = zline - 0.002 * S - 0.002 * S * TM   # folded: a thin strip behind the upper lip
lipc = np.median(C[mreg & (np.abs(y - mouth_y(np.clip(x, MLX[0], MLX[-1]))) < 0.4 * t) & (np.abs(x) < 0.6 * mw)], axis=0) / 255 if MOUTH else np.array([0.6, 0.25, 0.2])
inner = np.array([0.20, 0.06, 0.06]); tongue = np.array([0.52, 0.2, 0.21])
rim = np.clip(1 - np.minimum(TM, 1 - TM) / 0.16, 0, 1) * 0.9 + 0.1 * (1 - hwm)
tg = np.clip((TM - 0.55) / 0.25, 0, 1) * np.clip((0.95 - TM) / 0.1, 0, 1) * np.clip((hwm - 0.4) / 0.3, 0, 1)
mcol = inner * (1 - tg)[:, None] + tongue * tg[:, None]; mcol = mcol * (1 - rim)[:, None] + lipc * rim[:, None]
mcol = np.clip(mcol, 0, 1) ** 2.2
MP = np.c_[MXg, Yr, Zr_m]; MO = np.c_[MXg, Yo, Zo]
qm = np.arange(MT * MU).reshape(MT, MU); MF = []
for i in range(MT - 1):
    for j in range(MU - 1):
        v0, v1, v2, v3 = qm[i, j], qm[i, j + 1], qm[i + 1, j], qm[i + 1, j + 1]; MF += [[v0, v2, v1], [v1, v2, v3]]
MF = np.array(MF); MN = np.tile([0, 0, 1.0], (len(MP), 1))
# the mouth piece follows the corners when he smiles or frowns (the same corner moves as the face, sampled where the open piece lies)
mouth_targets = {'jawOpen': MO - MP}
for side, s_ in (('Left', 1), ('Right', -1)):
    corner = np.array([s_ * mw, float(mouth_y(s_ * mw))]); dist = np.hypot(MO[:, 0] - corner[0], (MO[:, 1] - corner[1]) * 1.2); R0 = 0.034 * S
    wm = np.where(dist < R0, (1 - dist / R0) ** 2, 0)
    for nm, dx, dy in (('mouthSmile', 0.004 * S * s_, 0.009 * S), ('mouthFrown', 0.0015 * S * s_, -0.015 * S)):
        mouth_targets[nm + side] = np.c_[dx * wm, dy * wm, np.zeros(len(wm))]

# ---- write the body mesh back with its morph targets ----
LIDS = os.environ.get('FACE_LIDS', '0') == '1'   # default no eyelids (Edgar 2026-12-17: ship without blink); FACE_LIDS=1 adds blink, wink, squint
if not LIDS:
    for k in [k for k in D if k.startswith(('eyeBlink', 'eyeSquint'))]: del D[k]
names = sorted(k for k, d in D.items() if np.abs(d).max() > 1e-6)
print('morph targets', len(names), names)
prim['attributes'] = {
    'POSITION': add(P.astype(np.float32), 5126, 'VEC3', 34962, True), 'NORMAL': add(Nn.astype(np.float32), 5126, 'VEC3', 34962),
    'TEXCOORD_0': add(UV.astype(np.float32), 5126, 'VEC2', 34962), 'JOINTS_0': add(Jt.astype(np.uint8 if Jt.max() < 256 else np.uint16), 5121 if Jt.max() < 256 else 5123, 'VEC4', 34962),
    'WEIGHTS_0': add(Wt.astype(np.float32), 5126, 'VEC4', 34962)}
prim['indices'] = add(T.ravel().astype(np.uint32), 5125, 'SCALAR', 34963)
def sparse_target(dlt):
    """morph target as a sparse accessor: only the moved vertices are stored (keeps the file small)"""
    idx = np.where(np.abs(dlt).max(1) > 1e-7)[0].astype(np.uint32); val = dlt[idx].astype(np.float32)
    global BIN
    def view(arr):
        global BIN
        BIN += b'\0' * ((-len(BIN)) % 4); g['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': arr.nbytes}); BIN += arr.tobytes(); return len(g['bufferViews']) - 1
    iv, vv = view(np.ascontiguousarray(idx)), view(np.ascontiguousarray(val))
    g['accessors'].append({'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': np.minimum(val.min(0), 0).tolist(), 'max': np.maximum(val.max(0), 0).tolist(),
        'sparse': {'count': int(len(idx)), 'indices': {'bufferView': iv, 'componentType': 5125}, 'values': {'bufferView': vv}}})
    return len(g['accessors']) - 1
prim['targets'] = [{'POSITION': sparse_target(D[k])} for k in names]
mesh = g['meshes'][g['nodes'][bodyN]['mesh']]; mesh['extras'] = {**mesh.get('extras', {}), 'targetNames': names}; mesh['weights'] = [0.0] * len(names)

if LIDS:
    ln = sorted(lid_targets)
    lmat = {'name': 'eyelids', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.62}}
    g['materials'].append(lmat)
    lprim = {'attributes': {'POSITION': add(LP.astype(np.float32), 5126, 'VEC3', 34962, True), 'NORMAL': add(LN.astype(np.float32), 5126, 'VEC3', 34962),
        'COLOR_0': add(LC.astype(np.float32), 5126, 'VEC3', 34962), 'JOINTS_0': add(np.tile([hj, 0, 0, 0], (nL, 1)).astype(np.uint8), 5121, 'VEC4', 34962),
        'WEIGHTS_0': add(np.tile([1.0, 0, 0, 0], (nL, 1)).astype(np.float32), 5126, 'VEC4', 34962)},
        'indices': add(LT.ravel().astype(np.uint32), 5125, 'SCALAR', 34963), 'material': len(g['materials']) - 1,
        'targets': [{'POSITION': add(lid_targets[k].astype(np.float32), 5126, 'VEC3', 34962, True)} for k in ln]}
    g['meshes'].append({'name': 'eyelids', 'primitives': [lprim], 'weights': [0.0] * len(ln), 'extras': {'targetNames': ln}})
    lidNode = {'name': 'eyelids', 'mesh': len(g['meshes']) - 1, 'skin': g['nodes'][bodyN]['skin'], 'extras': {'mf_face_part': 'eyelids'}}
    g['nodes'].append(lidNode); li = len(g['nodes']) - 1
    par = next((i for i, n_ in enumerate(g['nodes']) if bodyN in n_.get('children', [])), None)
    if par is None: g['scenes'][g.get('scene', 0)]['nodes'].append(li)
    else: g['nodes'][par]['children'].append(li)
    print('eyelids', nL, 'vertices', len(LT), 'triangles, skin colour', np.round(skin_rgb * 255).tolist())

if MOUTH:
    g['materials'].append({'name': 'mouth', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.5}})
    nM = len(MP)
    mprim = {'attributes': {'POSITION': add(MP.astype(np.float32), 5126, 'VEC3', 34962, True), 'NORMAL': add(MN.astype(np.float32), 5126, 'VEC3', 34962),
        'COLOR_0': add(mcol.astype(np.float32), 5126, 'VEC3', 34962), 'JOINTS_0': add(np.tile([hj, 0, 0, 0], (nM, 1)).astype(np.uint8), 5121, 'VEC4', 34962),
        'WEIGHTS_0': add(np.tile([1.0, 0, 0, 0], (nM, 1)).astype(np.float32), 5126, 'VEC4', 34962)},
        'indices': add(MF.ravel().astype(np.uint32), 5125, 'SCALAR', 34963), 'material': len(g['materials']) - 1,
        'targets': [{'POSITION': add(mouth_targets[k].astype(np.float32), 5126, 'VEC3', 34962, True)} for k in sorted(mouth_targets)]}
    g['meshes'].append({'name': 'mouth', 'primitives': [mprim], 'weights': [0.0] * len(mouth_targets), 'extras': {'targetNames': sorted(mouth_targets)}})
    g['nodes'].append({'name': 'mouth', 'mesh': len(g['meshes']) - 1, 'skin': g['nodes'][bodyN]['skin'], 'extras': {'mf_face_part': 'mouth'}}); mi_ = len(g['nodes']) - 1
    par = next((i for i, n_ in enumerate(g['nodes']) if bodyN in n_.get('children', [])), None)
    if par is None: g['scenes'][g.get('scene', 0)]['nodes'].append(mi_)
    else: g['nodes'][par]['children'].append(mi_)
    print('mouth piece', nM, 'vertices', len(MF), 'triangles, lip colour', np.round(lipc * 255).tolist())

# ---- eye anchor nodes for glasses (children of the head bone; the face panel finds them by name) ----
Rinv = np.linalg.inv(Rhead)
for side in ('L', 'R'):
    c = np.r_[info['eyes'][side]['c'], 1.0]; local = (Rinv @ c)[:3]
    g['nodes'].append({'name': 'eye.' + side, 'translation': local.tolist(), 'extras': {'mf_eye_anchor': True}})
    g['nodes'][headNode].setdefault('children', []).append(len(g['nodes']) - 1)
up = (Rinv[:3, :3] @ np.array([0, 1, 0.])); right = (Rinv[:3, :3] @ np.array([1, 0, 0.]))
g['nodes'][bodyN].setdefault('extras', {})['faceRig'] = {
    'eyes': ['eye.L', 'eye.R'], 'up': (up / np.linalg.norm(up)).round(5).tolist(), 'right': (right / np.linalg.norm(right)).round(5).tolist(),
    'eyeRadius': round(float(np.mean([info['eyes'][k]['b'] for k in 'LR'])), 5), 'look': 'morph', 'made': 'tools/lifeucate/milo/facerig.py'}
g['buffers'][0]['byteLength'] = len(BIN)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print('wrote', dst)
