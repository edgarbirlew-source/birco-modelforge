# Real eyes for a character whose eyes are painted on the head (Milo v5 and the other Rodin builds).
# The painted eye (white, iris, pupil) is carved out of the face: the skin inside the eye opening is folded back into a
# socket lining behind the face, so the opening's edge (the painted lash line) becomes the rim of a real eye opening.
# Behind it sit, per eye, on a socket node under the head bone:
#   eyeball.L / eyeball.R    a round eyeball (white, the character's own iris colours read from the paint, black pupil, glossy);
#                            the node turns to look around and starts aimed where the painted iris was looking
#   lidUpper.* / lidLower.*  skin-coloured eyelid shells just outside the eyeball, hidden behind the face when open; they
#                            turn about the eyeball's centre, so a blink closes round the eyeball (never a flat disc)
# The eyeLook* shapes that slid the painted iris are removed. The node controls are written to the body's faceRig extras:
#   faceRig.lookNodes = ['eyeball.L', 'eyeball.R'], faceRig.lookAxes = {up, right} (in the socket's frame)
#   faceRig.nodeControls = {eyeBlinkLeft: [{node, axis, deg}], eyeSquintLeft: [...], eyeWideLeft: [...], ...}
# The Workbench face panel (host/public/workbench/face-rig.js) and the preview renderer (lifeucate/render/chibi_view.html)
# turn those nodes for the same ARKit names as the morph targets.
# usage: eyeballs.py IN.glb OUT.glb   (run on the finished, scaled character: after facerig.py; prints what it measured)
import sys, os, io, json, struct
import numpy as np
from PIL import Image
from scipy.interpolate import griddata
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot

src, dst = sys.argv[1:3]
raw = open(src, 'rb').read(); jl = struct.unpack_from('<I', raw, 12)[0]
g = json.loads(raw[20:20 + jl]); BIN = bytearray(raw[28 + jl:])
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def acc(i):
    a = g['accessors'][i]; t = CT[a['componentType']]; k = NC[a['type']]
    if 'bufferView' in a:
        v = g['bufferViews'][a['bufferView']]; off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0); it = np.dtype(t).itemsize
        if st and st != k * it:
            r = np.frombuffer(bytes(BIN), np.uint8, count=st * a['count'], offset=off).reshape(-1, st)[:, :k * it].copy()
            out = r.view(t).reshape(a['count'], k)
        else: out = np.frombuffer(bytes(BIN), t, count=a['count'] * k, offset=off).reshape(a['count'], k).copy()
    else: out = np.zeros((a['count'], k), t)
    sp_ = a.get('sparse')
    if sp_:
        iv, vv = g['bufferViews'][sp_['indices']['bufferView']], g['bufferViews'][sp_['values']['bufferView']]
        ii = np.frombuffer(bytes(BIN), CT[sp_['indices']['componentType']], count=sp_['count'], offset=iv.get('byteOffset', 0) + sp_['indices'].get('byteOffset', 0))
        out[ii] = np.frombuffer(bytes(BIN), t, count=sp_['count'] * k, offset=vv.get('byteOffset', 0) + sp_['values'].get('byteOffset', 0)).reshape(-1, k)
    return out

def add(arr, ctype, typ, target=None, minmax=False):
    global BIN
    arr = np.ascontiguousarray(arr.astype(CT[ctype])); BIN += b'\0' * ((-len(BIN)) % 4)
    bv = {'buffer': 0, 'byteOffset': len(BIN), 'byteLength': arr.nbytes}
    if target: bv['target'] = target
    g['bufferViews'].append(bv); BIN += arr.tobytes()
    a = {'bufferView': len(g['bufferViews']) - 1, 'componentType': ctype, 'count': len(arr), 'type': typ}
    if minmax: a['min'] = arr.reshape(len(arr), -1).min(0).tolist(); a['max'] = arr.reshape(len(arr), -1).max(0).tolist()
    g['accessors'].append(a); return len(g['accessors']) - 1

def add_image(im):
    global BIN
    b = io.BytesIO(); im.save(b, 'PNG'); data = b.getvalue(); BIN += b'\0' * ((-len(BIN)) % 4)
    g['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': len(data)}); BIN += data
    g.setdefault('images', []).append({'bufferView': len(g['bufferViews']) - 1, 'mimeType': 'image/png'})
    g.setdefault('samplers', []).append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 33071})
    g.setdefault('textures', []).append({'source': len(g['images']) - 1, 'sampler': len(g['samplers']) - 1}); return len(g['textures']) - 1

# ---- body mesh, its texture and the head bone ----
bodyN = next(i for i, n in enumerate(g['nodes']) if n.get('extras', {}).get('mf_layer') == 'body')
body = g['nodes'][bodyN]; rig = body.get('extras', {}).get('faceRig')
if not rig: sys.exit('no faceRig on the body: run facerig.py first')
if rig.get('lookNodes'): sys.exit('this file already has eyeballs')
prim = g['meshes'][body['mesh']]['primitives'][0]; at = prim['attributes']
P = acc(at['POSITION']).astype(np.float64); Nn = acc(at['NORMAL']).astype(np.float64); UV = acc(at['TEXCOORD_0']).astype(np.float64)
Jt = acc(at['JOINTS_0']).astype(np.int64); Wt = acc(at['WEIGHTS_0']).astype(np.float64); T = acc(prim['indices']).reshape(-1, 3).astype(np.int64)
mat = g['materials'][prim['material']]; im = g['images'][g['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
v = g['bufferViews'][im['bufferView']]
img = np.asarray(Image.open(io.BytesIO(bytes(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]))).convert('RGB')).astype(np.float64)
TH, TW = img.shape[:2]
def colour(uv):
    p = np.clip((uv * [TW, TH]).astype(int), 0, [TW - 1, TH - 1]); return img[p[:, 1], p[:, 0]]
skin = g['skins'][body['skin']]; skinJ = skin['joints']; IBM = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
idx = {n.get('name'): i for i, n in enumerate(g['nodes'])}
headNode = idx['head']; hj = skinJ.index(headNode); Rhead = np.linalg.inv(IBM[hj]); Rinv = IBM[hj]
H = P[:, 1].max() - P[:, 1].min()
C = colour(UV); mx, mn = C.max(1), C.min(1); lum = C.mean(1)
headw = (Wt * (Jt == hj)).sum(1)
skinc = (C[:, 0] - C[:, 2] > 50) & (lum > 140) & (mx - mn < 150)
white = (mn > 170) & (mx - mn < 50)
key = np.round(P * 1e5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()

# ---- morph targets of the body (sparse); eyeLook* are dropped, the rest kept ----
mesh = g['meshes'][body['mesh']]; names = list(mesh.get('extras', {}).get('targetNames', []))
D = {nm: acc(t['POSITION']).astype(np.float64) for nm, t in zip(names, prim.get('targets', []))}
for k in [k for k in D if k.startswith('eyeLook') or k.startswith(('eyeBlink', 'eyeSquint'))]: del D[k]

def fourier_fit(phi, r, w, K=4):
    """smooth closed curve r(phi) through the samples (least squares, K harmonics)"""
    A = np.c_[np.ones_like(phi), *[f(k * phi) for k in range(1, K + 1) for f in (np.cos, np.sin)]]
    cf = np.linalg.lstsq(A * w[:, None], r * w, rcond=None)[0]
    return lambda q: np.c_[np.ones_like(q), *[f(k * q) for k in range(1, K + 1) for f in (np.cos, np.sin)]] @ cf

def cut_mesh(f):
    """split every triangle whose corners have f of both signs along f = 0 (f linear along each edge); new vertices get
    interpolated attributes and morph deltas. Updates the globals P, Nn, UV, Jt, Wt, T, D and the per-vertex helpers."""
    global P, Nn, UV, Jt, Wt, T, C, lum, mx, mn, white, skinc, headw, wid
    newv = {}; extra = []
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in newv:
            t = f[a] / (f[a] - f[b]); newv[k] = len(P) + len(extra); extra.append((a, b, t))
        return newv[k]
    out = []
    for tri in T:
        sg = f[tri] < 0
        if sg.all() or not sg.any(): out.append(tri); continue
        # rotate so the lone vertex (the one whose side differs from the other two) comes first
        lone = np.where(sg)[0][0] if sg.sum() == 1 else np.where(~sg)[0][0]
        a, b, c = tri[lone], tri[(lone + 1) % 3], tri[(lone + 2) % 3]
        ab, ac = mid(a, b), mid(a, c)
        out += [[a, ab, ac], [ab, b, c], [ab, c, ac]]
    if not extra: return
    A = np.array([e[0] for e in extra]); B = np.array([e[1] for e in extra]); t = np.array([e[2] for e in extra])[:, None]
    lerp = lambda X_: X_[A] * (1 - t) + X_[B] * t
    P = np.vstack([P, lerp(P)]); nn = lerp(Nn); Nn = np.vstack([Nn, nn / np.linalg.norm(nn, axis=1, keepdims=True)]); UV = np.vstack([UV, lerp(UV)])
    # weights: the heavier corner's joints (both corners of a rim edge are on the head)
    pick = np.where(t[:, 0] < 0.5, A, B); Jt = np.vstack([Jt, Jt[pick]]); Wt = np.vstack([Wt, Wt[pick]])
    for k in D: D[k] = np.vstack([D[k], lerp(D[k])])
    T = np.array(out, np.int64)
    C = colour(UV); mx, mn = C.max(1), C.min(1); lum = C.mean(1); headw = (Wt * (Jt == hj)).sum(1)
    skinc = (C[:, 0] - C[:, 2] > 50) & (lum > 140) & (mx - mn < 150); white = (mn > 170) & (mx - mn < 50)
    key = np.round(P * 1e5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()

def unit(v): return v / np.linalg.norm(v)

SOCK = {}; PAINT = []; LIPS = {}; FLAP_ON = os.environ.get('EYE_FLAP', '1') == '1'
EYE_R_RIM = float(os.environ.get('EYE_RIM', '1.08'))    # rim of the opening, in eyeball radii (lids and lining fit between)
R_LINING, R_LID, R_LOWER, R_HUG = 1.066, 1.05, 1.04, 1.066   # lids just inside the rim, so a closed lid leaves no dark ring
log = {}
import cv2
def circle_fit(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; cx, cy, k = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return cx, cy, np.sqrt(k + cx * cx + cy * cy)

for side, s in (('L', 1), ('R', -1)):
    anchor = (Rhead @ np.r_[g['nodes'][idx['eye.' + side]]['translation'], 1])[:3]; U_ = H / 1.28
    near = (headw > 0.5) & (Nn[:, 2] > 0.15) & (np.abs(P[:, 0] - anchor[0]) < 0.08 * U_) & (np.abs(P[:, 1] - anchor[1]) < 0.065 * U_) & (P[:, 2] > anchor[2] - 0.05 * U_)
    # ---- the painted eye as a picture: the texture resampled on a 0.25 mm grid seen from the front ----
    Q = P - anchor; X0, Y0, Z0 = Q[:, 0], Q[:, 1], Q[:, 2]; fm = near & (Z0 > -0.02 * U_)
    st = 0.00025 * U_; gx = np.arange(-0.075, 0.075, 0.00025) * U_; gy = np.arange(0.06, -0.06, -0.00025) * U_; GX, GY = np.meshgrid(gx, gy)
    GU = griddata(np.c_[X0[fm], Y0[fm]], UV[fm], np.c_[GX.ravel(), GY.ravel()], method='linear'); val = np.isfinite(GU).all(1)
    GC = np.zeros((len(GU), 3)); GC[val] = colour(GU[val]); GC = GC.reshape(GX.shape + (3,)); val = val.reshape(GX.shape)
    gl, gmx, gmn = GC.mean(2), GC.max(2), GC.min(2)
    gwhite = val & (gl > 150) & (GC[..., 0] - GC[..., 2] < 45) & (gmx - gmn < 75)
    gdark = val & (gl < 70)
    gskin = val & (GC[..., 0] - GC[..., 2] > 45) & (gl > 150)
    k3 = np.ones((3, 3), np.uint8)
    nl, lab = cv2.connectedComponents(cv2.morphologyEx(gwhite.astype(np.uint8), cv2.MORPH_OPEN, k3), connectivity=8)
    cy_, cx_ = np.array(GX.shape) / 2; cnt = np.bincount(lab.ravel(), minlength=nl); cnt[0] = 0
    # the eye white: the biggest white blobs within 20 mm of the anchor (a highlight or a pale patch elsewhere is not it)
    near_c = [l_ for l_ in range(1, nl) if cnt[l_] > 30 and np.hypot(GX[lab == l_].mean(), GY[lab == l_].mean()) < 0.03 * U_]
    W = np.isin(lab, near_c)
    nl2, lab2 = cv2.connectedComponents((gdark | W).astype(np.uint8), connectivity=8)
    E = np.isin(lab2, np.unique(lab2[W]))   # white + the dark paint touching it (iris, pupil, lash line)
    # ---- the painted iris: a circle round its dark part (pupil and iris); the orange outer ring lies just outside ----
    Dk = E & gdark 
    Dm = cv2.morphologyEx(Dk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
    edge = Dm & ~cv2.erode(Dm.astype(np.uint8), k3).astype(bool)
    ex_, ey_ = GX[edge], GY[edge]; icx0, icy0, ir = circle_fit(ex_, ey_)
    for _ in range(3):
        rr_ = np.hypot(ex_ - icx0, ey_ - icy0); k_ = np.abs(rr_ - ir) < 0.15 * ir; icx0, icy0, ir = circle_fit(ex_[k_], ey_[k_])
    ir *= 1.12
    I = E & ~W & (np.hypot(GX - icx0, GY - icy0) < ir * 1.05)
    # ---- the opening: x from the white and the iris; top = the lash line's lower edge, bottom = the lowest white / iris ----
    cols = np.where(W.any(0) | ((np.abs(gx - icx0) < 0.8 * ir) & Dk.any(0)))[0]; xs = gx[cols]
    wcol = W.any(0)[cols]
    lash_top = np.array([gy[np.where(E[:, j])[0].min()] for j in cols])
    topw = np.array([gy[np.where(W[:, j])[0].min()] if W[:, j].any() else np.nan for j in cols])
    thick = np.nanmedian((lash_top - topw)[wcol]) if wcol.any() else 0.003 * U_
    topv = np.where(wcol, topw, lash_top - thick)
    botw = np.array([gy[np.where(E[:, j])[0].max()] for j in cols])
    keep = np.ones(len(xs), bool)
    for _ in range(4):
        cf = np.polyfit(xs[keep], topv[keep], 4); keep = topv > np.polyval(cf, xs) - 0.0015 * U_
    cwhite = np.polyfit(xs[keep], topv[keep], 4)   # top of the white = where the open upper lid's edge sits
    # the opening's top is the TOP of the painted lash line: the lash moves with the lid (one lash line, open or closed)
    keep = np.ones(len(xs), bool)
    for _ in range(4):
        cf = np.polyfit(xs[keep], lash_top[keep], 4); keep = lash_top < np.polyval(cf, xs) + 0.0015 * U_
    ctop = np.polyfit(xs[keep], lash_top[keep], 4) + np.r_[0, 0, 0, 0, 0.0006 * U_]
    keep = np.ones(len(xs), bool)
    for _ in range(4):
        cf = np.polyfit(xs[keep], botw[keep], 4); keep = botw < np.polyval(cf, xs) + 0.0015 * U_
    cbot = np.polyfit(xs[keep], botw[keep], 4)
    x0, x1 = xs.min(), xs.max(); qx = np.linspace(x0, x1, 120)
    ty, by = np.polyval(ctop, qx), np.polyval(cbot, qx); ty = np.maximum(ty, by)
    # the corners close: the top and bottom edges meet at the ends (a polynomial pair alone leaves square corners)
    uq = (qx - (x0 + x1) / 2) / ((x1 - x0) / 2); env = np.sqrt(np.clip(1 - np.abs(uq) ** 5, 0, 1)); mq = (ty + by) / 2; hq = (ty - by) / 2 * env
    ty, by = mq + hq, mq - hq
    poly = np.r_[np.c_[qx, ty], np.c_[qx[::-1], by[::-1]]]
    inpoly = (GY < np.interp(GX, qx, ty) - 0.0015 * U_) & (GY > np.interp(GX, qx, by) + 0.0008 * U_) & (GX > x0) & (GX < x1)
    # refine the iris inside the opening: the edge of the dark paint below the lash line
    Dk = E & gdark & inpoly
    Dm = cv2.morphologyEx(Dk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
    edge = Dm & ~cv2.erode(Dm.astype(np.uint8), k3).astype(bool) & inpoly & (GY < np.interp(GX, qx, ty) - 0.003 * U_)
    ex_, ey_ = GX[edge], GY[edge]; icx0, icy0, ir = circle_fit(ex_, ey_)
    for _ in range(3):
        rr_ = np.hypot(ex_ - icx0, ey_ - icy0); k_ = np.abs(rr_ - ir) < 0.15 * ir; icx0, icy0, ir = circle_fit(ex_[k_], ey_[k_])
    ir *= 1.12; I = E & ~W & (np.hypot(GX - icx0, GY - icy0) < ir * 1.05)
    dist = np.hypot(GX - icx0, GY - icy0) / ir; prof = []
    for t0 in np.linspace(0, 1, 21)[:-1]:
        m = val & ~W & inpoly & (dist >= t0) & (dist < t0 + 0.05) & (GY < icy0 + 0.3 * ir)
        prof.append(np.median(GC[m], 0) if m.sum() >= 4 else (prof[-1] if prof else np.array([20, 15, 15.])))
    prof = np.array(prof); sclera = np.percentile(GC[W], 60, axis=0)
    lashm = gdark & (GY > np.interp(GX, qx, ty)) & (GY < np.interp(GX, qx, ty) + 0.004 * U_) & (GX > x0) & (GX < x1); lash_c = np.median(GC[lashm], 0) if lashm.sum() > 10 else np.array([45, 25, 20.])
    ringm = gskin & (np.hypot((GX - (x0 + x1) / 2) / (x1 - x0), (GY - ty.mean() / 2 - by.mean() / 2) / (ty.max() - by.min())) < 1.1)
    skin_c = np.percentile(GC[ringm], 55, axis=0) if ringm.sum() > 20 else np.array([235, 190, 160.])
    zsurf = lambda xx, yy: griddata(np.c_[X0[fm], Y0[fm]], Z0[fm], np.c_[xx, yy], method='linear')
    rim3 = anchor + np.c_[poly, zsurf(poly[:, 0], poly[:, 1])]; rim3 = rim3[np.isfinite(rim3).all(1)]
    wq = np.linspace(x0 + 0.35 * (x1 - x0), x1 - 0.35 * (x1 - x0), 9); wtop3 = anchor + np.c_[wq, np.polyval(cwhite, wq), zsurf(wq, np.polyval(cwhite, wq))]
    wtop3 = wtop3[np.isfinite(wtop3).all(1)]
    iris3 = anchor + np.r_[icx0, icy0, zsurf([icx0], [icy0])[0]]
    if os.environ.get('EYE_DEBUG'):
        dbg = GC.copy(); dbg[W] = [0, 0, 255]; dbg[I] = dbg[I] * 0.5 + [0, 120, 0]
        im_ = Image.fromarray(np.clip(dbg, 0, 255).astype(np.uint8)); from PIL import ImageDraw; dr = ImageDraw.Draw(im_)
        tp = lambda xx, yy: ((xx - gx[0]) / st, (gy[0] - yy) / st)
        dr.line([tp(*p_) for p_ in poly] + [tp(*poly[0])], fill='cyan', width=2); dr.ellipse([*tp(icx0 - ir, icy0 + ir), *tp(icx0 + ir, icy0 - ir)], outline='yellow')
        im_.save(os.environ['EYE_DEBUG'] + '/open_' + side + '.png')
    # ---- the rim's plane and frame (x across, y up, n out of the eye) ----
    cen = rim3.mean(0); _, _, Vt = np.linalg.svd(rim3 - cen); n = Vt[2] if Vt[2][2] > 0 else -Vt[2]; o = cen
    ex = unit(np.array([1.0, 0, 0]) - n[0] * n); ey = np.cross(n, ex)
    Q = P - o; X, Y, Z = Q @ ex, Q @ ey, Q @ n
    pr = (rim3 - o) @ np.c_[ex, ey, n]
    cx0, cy0 = pr[:, 0].mean(), pr[:, 1].mean()
    pa = np.arctan2(pr[:, 1] - cy0, pr[:, 0] - cx0); prr = np.hypot(pr[:, 0] - cx0, pr[:, 1] - cy0)
    margin = 0.0013 * U_   # the opening goes a little past the white, so no white paint is left on the rim
    rfun0 = fourier_fit(pa, prr, np.ones_like(pa), K=6); rfun = lambda q_: rfun0(q_) + margin
    fr = near & (Z > -0.03 * U_)
    rimq = np.linspace(-np.pi, np.pi, 180, endpoint=False); rr = rfun(rimq); RX = cx0 + rr * np.cos(rimq); RY = cy0 + rr * np.sin(rimq)
    RZ = griddata(np.c_[X[fr], Y[fr]], Z[fr], np.c_[RX, RY], method='linear'); RZ = np.where(np.isfinite(RZ), RZ, np.nanmedian(RZ))
    a, b = (RX.max() - RX.min()) / 2, (RY.max() - RY.min()) / 2; ox, oy = (RX.max() + RX.min()) / 2, (RY.max() + RY.min()) / 2
    hs = float(griddata(np.c_[X[fr], Y[fr]], Z[fr], [[ox, oy]], method='linear')[0])   # height of the painted eye above the rim plane
    # eyeball: an ellipsoid (radii Rx, Ry, Rz) behind the opening, its front where the painted eye's surface was
    q = float(os.environ.get("EYE_Q", "0.3"))   # how far round the eyeball the rim sits (smaller = bigger, flatter-fronted eyeball that sits flush; 0.5 bulged out of the face from the side, owner Dec 17)
    dz = np.sqrt(EYE_R_RIM ** 2 - q)
    # the face round the opening (out to 1.7 x the rim) must stay outside the eyeball and its lids
    pr_ = np.arctan2(Y - cy0, X - cx0); rr_f = np.hypot(X - cx0, Y - cy0) / rfun(pr_)
    fz = near & (rr_f > 1.0) & (rr_f < 1.7) & (Z > -0.02 * U_); FX, FY, FZ = X[fz], Y[fz], Z[fz]
    def fit(sx, sy, mx_, my_):
        """eyeball for radii scales (sx, sy) and centre shift (mx_, my_): its front where the painted eye's surface was, pushed
        back until the closest rim point is EYE_R_RIM - 0.02 radii out; returns (spread of the rim's distance, params)"""
        Rx_, Ry_ = sx * a / np.sqrt(q), sy * b / np.sqrt(q); ox_, oy_ = ox + mx_ * a, oy + my_ * b
        Rz_ = float(np.clip((hs + 0.001 * U_) / max(1 - dz, 0.05), 0.85 * min(Rx_, Ry_), 1.1 * min(Rx_, Ry_)))   # a round eyeball, never a flat disc
        xy2 = ((RX - ox_) / Rx_) ** 2 + ((RY - oy_) / Ry_) ** 2; need = (EYE_R_RIM - 0.02) ** 2 - xy2   # ((RZ + d) / Rz)^2 >= need
        d_ = max(dz * Rz_, float(np.max(np.sqrt(np.maximum(need, 0)) * Rz_ - RZ)))
        needf = (R_LID + 0.012) ** 2 - (((FX - ox_) / Rx_) ** 2 + ((FY - oy_) / Ry_) ** 2)
        d_ = max(d_, float(np.max(np.sqrt(np.maximum(needf, 0)) * Rz_ - FZ)))
        ur_ = np.sqrt(xy2 + ((RZ + d_) / Rz_) ** 2); return ur_.max() - ur_.min() + 0.5 * abs(d_ - dz * Rz_) / Rz_, (Rx_, Ry_, Rz_, d_, ox_, oy_)
    best = min((fit(sx, sy, mx_, my_) for sx in np.linspace(0.85, 1.35, 11) for sy in np.linspace(0.85, 1.35, 11)
                if 0.85 <= sy / sx <= 1.02 for mx_ in np.linspace(-0.15, 0.15, 7) for my_ in np.linspace(-0.15, 0.15, 7)), key=lambda r_: r_[0])
    Rx, Ry, Rz, d, ox, oy = best[1]
    ur = np.sqrt(((RX - ox) / Rx) ** 2 + ((RY - oy) / Ry) ** 2 + ((RZ + d) / Rz) ** 2)
    c = o + ox * ex + oy * ey - d * n
    F = np.c_[ex, ey, n]   # world <- socket rotation
    print(f'eye {side}: opening {2 * a * 1000:.1f} x {2 * b * 1000:.1f} mm, painted bulge {hs * 1000:.1f} mm, eyeball radii '
          f'{Rx * 1000:.1f} {Ry * 1000:.1f} {Rz * 1000:.1f} mm, centre {d * 1000:.1f} mm behind the rim, rim at {ur.min():.3f}-{ur.max():.3f} radii, '
          f'facing {np.degrees(np.arctan2(n[0], n[2])):.1f} deg out, {np.degrees(np.arcsin(n[1])):.1f} deg up')
    def to_unit(Pw): return ((Pw - c) @ F) / [Rx, Ry, Rz]
    def from_unit(U): return c + (U * [Rx, Ry, Rz]) @ F.T
    ic = (iris3 - o) @ F; icx, icy = ic[0], ic[1]
    # rest gaze: the eyeball turned so its pupil sits where the painted pupil was
    U = np.array([(icx - ox) / Rx, (icy - oy) / Ry, 0]); U[2] = np.sqrt(max(1 - U[0] ** 2 - U[1] ** 2, 0.2)); gaze = unit(U)
    # iris size on the eyeball: angle whose sine times the mean radius is the painted iris radius
    th_i = float(np.arcsin(np.clip(float(os.environ.get('EYE_IRIS', '1.2')) * ir / np.sqrt(Rx * Ry), 0.1, 0.95)))   # a little bigger than the paint (owner: "irises need to be thicker")
    print(f'   painted iris radius {ir * 1000:.1f} mm ({np.degrees(th_i):.0f} deg on the eyeball), pupil at {(icx - ox) * 1000:.1f}, {(icy - oy) * 1000:.1f} mm from the opening centre')
    # ---- carve: cut the face along the rim curve (triangles crossing it are split, so the rim is the exact curve and the
    # paint outside it is untouched); the skin inside folds back into a lining behind the face, round the eyeball ----
    phiP = np.arctan2(Y - cy0, X - cx0); rP = np.hypot(X - cx0, Y - cy0)
    zone = near & (Z > -0.025 * U_) & (rP < rfun(phiP) * 1.6)
    f = np.where(zone, rP / rfun(phiP) - 1, 1.0)
    nv0 = len(P); cut_mesh(f)
    Q = P - o; X, Y, Z = Q @ ex, Q @ ey, Q @ n; phiP = np.arctan2(Y - cy0, X - cx0); rP = np.hypot(X - cx0, Y - cy0); rim_r = rfun(phiP)
    zone = np.r_[zone, np.ones(len(P) - nv0, bool)]
    inside = zone & (np.r_[f, np.zeros(len(P) - nv0)] < 0)
    ring = np.r_[np.zeros(nv0, bool), np.ones(len(P) - nv0, bool)]
    fr = zone & ~inside
    rz_at = lambda xx, yy: griddata(np.c_[X[fr], Y[fr]], Z[fr], np.c_[xx, yy], method='linear')
    # the face keeps everything outside the rim; the skin inside the opening is removed
    keepT = ~inside[T].any(1); T = T[keepT]
    used = np.zeros(len(P), bool); used[T.ravel()] = True; remap = np.cumsum(used) - 1
    rim_col = C[ring & used]; rim_phi = phiP[ring & used]
    # face shapes (brows) fade out towards the rim, so the rim never pulls away from the socket
    rho_all = np.where(zone, rP / np.maximum(rim_r, 1e-9), 9.0); fade = np.clip((rho_all - 1) / 0.3, 0, 1); fade = fade * fade * (3 - 2 * fade)
    for k in D: D[k] = (D[k] * fade[:, None])[used]
    T = remap[T]; P, Nn, UV, Jt, Wt = P[used], Nn[used], UV[used], Jt[used], Wt[used]
    # the rim hugs the eyeball: skin near the rim moves along the eyeball's radius until the rim sits at R_HUG radii, fading
    # out by 1.45 x the opening (a rim that floats off the ball leaves dark gaps and a bright fringe; review Dec 17)
    rho_k = np.where(ring, 1.0, rho_all)[used]; wpull = np.clip((1.45 - rho_k) / 0.45, 0, 1); wpull = wpull * wpull * (3 - 2 * wpull)
    Uk = to_unit(P); rk = np.linalg.norm(Uk, axis=1); sel = wpull > 0
    P[sel] = from_unit(Uk[sel] * (1 + wpull[sel] * (R_HUG / rk[sel] - 1))[:, None])
    tz = (rho_k[T] < 1.35).any(1); upk = np.sin(phiP)[used]   # 1 above the opening, -1 below
    PAINT.append((UV[T[tz]].copy(), rho_k[T[tz]].copy(), skin_c.copy(), upk[T[tz]].copy(), lash_c.copy()))
    print(f'   rim hug: {sel.sum()} vertices, ring radii before {rk[rho_k <= 1.0001].min():.3f}-{rk[rho_k <= 1.0001].max():.3f}, after {np.linalg.norm(to_unit(P[rho_k <= 1.0001]), axis=1).max():.3f}')
    # ---- skin lip: the face itself rolls over the cut rim onto the eyeball (owner Dec 17: "eye sockets aren't cut right or line
    # up with the eyelids"). Rows of new skin start AT the rim vertices (shared, so there is no seam or gap), roll a little
    # outward and tuck in over the eyeball just outside the lids, so the ragged cut, the dark lining and the lids' top edges are
    # all under one smooth rim of face skin. EYE_FLAP=0 leaves the bare cut rim. EYE_LIP_DEG how far in it reaches (degrees).
    if os.environ.get('EYE_FLAP', '1') == '1':
        rk_ = np.where(ring[used])[0]
        _, first = np.unique(np.round(P[rk_] * 1e6).astype(np.int64), axis=0, return_index=True); rk_ = rk_[np.sort(first)]
        rk_ = rk_[np.argsort(phiP[used][rk_])]
        Ur = to_unit(P[rk_]); rr0 = np.linalg.norm(Ur, axis=1); dr_ = Ur / rr0[:, None]; wz = np.array([0, 0, 1.0])
        ax_ = np.cross(dr_, wz); ax_ /= np.linalg.norm(ax_, axis=1, keepdims=True) + 1e-12
        def rot_toward(dv, deg):
            a_ = np.radians(deg); return dv * np.cos(a_) + np.cross(ax_, dv) * np.sin(a_) + ax_ * (ax_ * dv).sum(1, keepdims=True) * (1 - np.cos(a_))
        LIP = float(os.environ.get('EYE_LIP_DEG', '2.5'))
        spec = [(0.4 * LIP, rr0 + 0.007), (0.75 * LIP, np.maximum(R_LID + 0.016, rr0 - 0.002)), (LIP, np.full_like(rr0, R_LID + 0.008))]   # 3 rows: keeps Milo under the 100k LOD0 limit
        base = len(P); nrw = len(rk_); newP, newN = [], []
        nW = F @ wz
        for k_, (dg, rad) in enumerate(spec):
            dv = rot_toward(dr_, dg); newP.append(from_unit(dv * rad[:, None]))
            s_ = (k_ + 1) / len(spec); nn_ = (1 - s_) * Nn[rk_] + s_ * (0.6 * nW[None] + 0.4 * (dv @ F.T))
            newN.append(nn_ / np.linalg.norm(nn_, axis=1, keepdims=True))
        newP = np.vstack(newP); newN = np.vstack(newN); lix = np.r_[[rk_], base + np.arange(len(spec) * nrw).reshape(len(spec), nrw)]
        tris = []
        for j_ in range(len(spec)):
            for i_ in range(nrw):
                a0, a1, b0, b1 = lix[j_, i_], lix[j_, (i_ + 1) % nrw], lix[j_ + 1, i_], lix[j_ + 1, (i_ + 1) % nrw]; tris += [[a0, a1, b0], [a1, b1, b0]]
        tris = np.array(tris)
        allP = np.vstack([P, newP]); fn_ = np.cross(allP[tris[:, 1]] - allP[tris[:, 0]], allP[tris[:, 2]] - allP[tris[:, 0]])
        if (fn_ @ nW).mean() < 0: tris = tris[:, [0, 2, 1]]
        # its own skin-coloured mesh on the eye socket (rigid with the head, like the lids; the rim it starts on moves with the head
        # bone only, face shapes fade out there), coloured from the face just outside the opening, smoothed round the ring so
        # the eye paint never streaks across it, a little shaded where it folds in
        phU = phiP[used]; cand = np.where((rho_k > float(os.environ.get('EYE_LIP_UV0', '1.3'))) & (rho_k < 1.7))[0]
        Cc = colour(UV[cand]).astype(float)
        okc = (Cc[:, 0] - Cc[:, 2] > 25) & (Cc.mean(1) > 120) & (Cc.min(1) < 235); cand, Cc = cand[okc], Cc[okc]
        _, nbc = cKDTree(np.c_[np.cos(phU[cand]), np.sin(phU[cand])]).query(np.c_[np.cos(phU[rk_]), np.sin(phU[rk_])], k=6)
        rc = Cc[nbc].mean(1); kk_ = 9; rc = np.vstack([np.roll(rc, sh, 0) for sh in range(-kk_, kk_ + 1)]).reshape(2 * kk_ + 1, nrw, 3).mean(0)
        shade_rows = [1.0, 0.95, 0.8, 0.62]
        lipU = np.vstack([Ur] + [to_unit(newP[k_ * nrw:(k_ + 1) * nrw]) for k_ in range(len(spec))])
        lipN = np.vstack([Nn[rk_], newN]) @ F; lipN /= np.linalg.norm(lipN, axis=1, keepdims=True)
        lipC = np.clip(np.vstack([rc * sh_ for sh_ in shade_rows]) / 255, 0, 1) ** 2.2
        pos_ = {int(v_): i_ for i_, v_ in enumerate(rk_)}; lipF = tris.copy(); lo_ = lipF < base; lipF[lo_] = [pos_[int(v_)] for v_ in lipF[lo_]]
        lipF[lipF >= base] = lipF[lipF >= base] - base + nrw
        LIPS[side] = (lipU, lipN, lipC, lipF, rc.mean(0), LIP)
        print(f'   skin lip: {nrw} rim points, {len(spec)} rows, {len(tris)} triangles, reaching {LIP:.1f} deg onto the eyeball')
    C = colour(UV); mx, mn = C.max(1), C.min(1); lum = C.mean(1); headw = (Wt * (Jt == hj)).sum(1)
    skinc = (C[:, 0] - C[:, 2] > 50) & (lum > 140) & (mx - mn < 150); white = (mn > 170) & (mx - mn < 50)
    key = np.round(P * 1e5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()
    print(f'   cut the face along the rim ({ring.sum()} new rim vertices), removed {inside.sum()} vertices inside the opening')
    # socket: a dark lining from the rim back round the eyeball, under the face skin (its own mesh, so it can be shadow
    # coloured): rows at the rim (tucked 0.3 mm under the face edge), then further round the eyeball at R_LINING radii
    sq = np.linspace(-np.pi, np.pi, 56, endpoint=False); sr = rfun(sq); sx_, sy_ = cx0 + sr * np.cos(sq), cy0 + sr * np.sin(sq)
    sz_ = rz_at(sx_, sy_); sz_ = np.where(np.isfinite(sz_), sz_, np.nanmedian(sz_))
    rimW = o + np.outer(sx_ + 0.0003 * U_ * np.cos(sq), ex) + np.outer(sy_ + 0.0003 * U_ * np.sin(sq), ey) + np.outer(sz_ - 0.0003 * U_, n)
    rimU0 = to_unit(rimW); rimU0 = rimU0 / np.linalg.norm(rimU0, axis=1, keepdims=True) * (R_HUG - 0.004); thr = np.arccos(np.clip(rimU0[:, 2] / np.linalg.norm(rimU0, axis=1), -1, 1)); azr = np.arctan2(rimU0[:, 1], rimU0[:, 0])
    rows = [rimU0]
    for dth, rr_ in ((4, R_HUG - 0.008), (20, R_LINING - 0.006), (60, R_LINING)):
        th_ = thr + np.radians(dth); rows.append(rr_ * np.c_[np.sin(th_) * np.cos(azr), np.sin(th_) * np.sin(azr), np.cos(th_)])
    tree = cKDTree(np.c_[np.cos(rim_phi), np.sin(rim_phi)]); _, nb = tree.query(np.c_[np.cos(sq), np.sin(sq)], k=3)
    c0 = np.minimum(rim_col[nb].mean(1) / 255, skin_c / 255); deep = np.array([0.10, 0.05, 0.04]); sk0 = skin_c / 255
    # skin folding into the socket, then shadow. The lip is skin (the painted outline there read as a dark ring round a closed lid,
    # Edgar 2026-12-17 "needs eyelids that blink"), darkened to the lash colour only along the top where the sheet's lash line is
    tw = np.clip((np.sin(sq) - 0.25) / 0.4, 0, 1)[:, None] * float(os.environ.get('EYE_LIP_LASH', '0.35'))
    lip = (sk0 * 0.93)[None] * (1 - tw) + (lash_c / 255)[None] * tw
    scol = [lip, np.repeat((sk0 * 0.82)[None], len(sq), 0), np.repeat((sk0 * 0.42)[None], len(sq), 0), np.repeat(deep[None], len(sq), 0)] if os.environ.get('EYE_SKIN_LIP', '1') == '1' else [c0 * 0.95, sk0 * 0.85, sk0 * 0.45, deep]
    SP = np.vstack(rows); SC = np.clip(np.vstack(scol), 0, 1) ** 2.2; nr, ns = len(rows), len(sq)
    SF = []
    for i in range(nr - 1):
        for j in range(ns):
            a0, a1, b0, b1 = i * ns + j, i * ns + (j + 1) % ns, (i + 1) * ns + j, (i + 1) * ns + (j + 1) % ns; SF += [[a0, b0, a1], [a1, b0, b1]]
    SN = -SP / np.linalg.norm(SP, axis=1, keepdims=True)
    SN[:2 * ns] = 0.35 * SN[:2 * ns] + [0, 0, 1.0]; SN /= np.linalg.norm(SN, axis=1, keepdims=True)   # the lip of the socket faces out, lit like the face
    RZ = rz_at(RX, RY); RZ = np.where(np.isfinite(RZ), RZ, np.nanmedian(RZ))
    # lid angles (elevation about the socket x axis, in eyeball space): rim top / bottom directions at the opening's middle
    ru = to_unit(o + np.outer(RX, ex) + np.outer(RY, ey) + np.outer(RZ, n))
    elev = np.degrees(np.arctan2(ru[:, 1], ru[:, 2])); mid = np.abs(ru[:, 0] / np.linalg.norm(ru, axis=1)) < 0.35
    top, bot = float(elev[mid].max()), float(-elev[mid].min())
    side_ext = float(np.degrees(np.arctan2(np.abs(ru[:, 0]), ru[:, 2])).max())
    wu = to_unit(wtop3); white_el = float(np.degrees(np.arctan2(wu[:, 1], wu[:, 2])).mean())   # open lid edge (top of the white)
    # skin colour round the eye for the lids
    print('   iris colours by radius', prof[::2].round().astype(int).tolist())
    SOCK[side] = dict(c=c, F=F, R=np.array([Rx, Ry, Rz]), gaze=gaze, th_i=th_i, prof=prof, sclera=sclera, top=top, bot=bot, white_el=white_el, side_ext=side_ext,
                      skin=skin_c, lash=lash_c, socket=(SP, SN, SC, np.array(SF)))
    log[side] = dict(opening_mm=[round(2 * a * 1000, 1), round(2 * b * 1000, 1)], radii_mm=[round(x * 1000, 1) for x in (Rx, Ry, Rz)], rim_top_deg=round(top, 1), rim_bottom_deg=round(bot, 1), lid_open_deg=round(white_el, 1))
    print(f'   rim at {top:.0f} deg up / {bot:.0f} deg down / {side_ext:.0f} deg to the side (eyeball angles)')

# ---- eyeball texture: u = round the pupil, v = angle from the pupil (0 at the pupil, 1 at the back) ----
def eye_texture(S, Wd=512, Ht=512):
    th_i = S['th_i']; prof = np.mean([S_['prof'] for S_ in SOCK.values()], 0) / 255   # both eyes the same colour
    prof = 0.7 * prof + 0.3 * prof.mean(1, keepdims=True) * np.array([1.15, 0.9, 0.75])   # a little less red: the paint reads brown
    prof = np.array([np.convolve(np.r_[c_[0], c_, c_[-1]], [0.25, 0.5, 0.25], 'valid') for c_ in prof.T]).T
    scl = np.clip(S['sclera'] / 255 * 1.02, 0, 1)
    v = (np.arange(Ht) + 0.5) / Ht * np.pi; u = (np.arange(Wd) + 0.5) / Wd * 2 * np.pi
    TT, UU = np.meshgrid(v, u, indexing='ij'); t = TT / th_i
    out = np.zeros((Ht, Wd, 3)) + scl
    out *= (1 - 0.10 * np.clip((TT - 1.6) / 1.2, 0, 1))[..., None]            # white shades a little towards the back
    k = np.clip(t, 0, 0.999) * len(prof); i0 = np.floor(k).astype(int); fr_ = k - i0; i1 = np.minimum(i0 + 1, len(prof) - 1)
    ic = prof[i0] * (1 - fr_[..., None]) + prof[i1] * fr_[..., None]
    ic = np.maximum(ic, np.array([0.17, 0.08, 0.05]) * np.clip((t - 0.34) / 0.1, 0, 1)[..., None])   # the iris round the pupil reads as dark brown, not black
    rng = np.random.default_rng(7); fib = np.zeros(Wd)
    for k_ in range(3, 90, 4): fib += rng.normal() / np.sqrt(k_) * np.sin(k_ * u + rng.uniform(0, 6.3))   # soft radial fibres
    fib = fib / np.abs(fib).max()
    streak = 1 + 0.12 * fib[None, :] * np.clip((t - 0.34) / 0.15, 0, 1) * np.clip((1.0 - t) / 0.1, 0, 1)
    ic = ic * streak[..., None]
    pupil_t = 0.34   # a smaller pupil, so the brown ring reads thick
    ic = np.clip(ic * 1.3, 0, 1)
    ic = np.where((t < pupil_t)[..., None], np.array([0.02, 0.018, 0.02]), ic)
    ic = ic * (1 - 0.5 * np.clip(1 - np.abs(t - pupil_t) / 0.04, 0, 1))[..., None] + np.clip(1 - np.abs(t - pupil_t) / 0.04, 0, 1)[..., None] * 0.02
    limb = np.clip(1 - np.abs(t - 1.0) / 0.09, 0, 1)                          # dark ring at the iris edge
    ic = ic * (1 - 0.45 * limb[..., None])
    a_ = np.clip((1.04 - t) / 0.08, 0, 1)[..., None]                          # soft edge into the white
    out = ic * a_ + out * (1 - a_)
    out = out * (1 - 0.35 * np.clip(1 - np.abs(t - 1.07) / 0.1, 0, 1))[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

def sphere(nu=28, nv=14, th0=0.0, th1=np.pi):
    th = th0 + (th1 - th0) * np.linspace(0, 1, nv) ** 1.15; ph = np.linspace(-np.pi, np.pi, nu + 1)
    TH_, PH = np.meshgrid(th, ph, indexing='ij'); Pp = np.c_[(np.sin(TH_) * np.cos(PH)).ravel(), (np.sin(TH_) * np.sin(PH)).ravel(), np.cos(TH_).ravel()]
    uv = np.c_[((PH + np.pi) / (2 * np.pi)).ravel(), (TH_ / np.pi).ravel()]
    qd = np.arange(nv * (nu + 1)).reshape(nv, nu + 1); f = []
    for i in range(nv - 1):
        for j in range(nu):
            a0, a1, b0, b1 = qd[i, j], qd[i, j + 1], qd[i + 1, j], qd[i + 1, j + 1]
            if i > 0: f.append([a0, b0, a1])
            f.append([a1, b0, b1])
    return Pp, uv, np.array(f)

def lid_shell(radius, up, psi_max, span, lash_rgb, skin_rgb, crease_el=30, nu=22, nv=13, lash_w=3.0, dome=0.0, dome_span=0.0):
    """eyelid in eyeball space: edge on the horizontal great circle (elevation 0), running up (up=1) or down (-1) for span
    degrees, across +-psi_max degrees; rotating the node about x moves the edge. Vertex colours: dark lash line at the edge,
    skin, a soft crease and a little shade towards the top (upper lid)."""
    ps = np.radians(psi_max * np.sin(np.linspace(-np.pi / 2, np.pi / 2, nu)))   # denser in the middle, where the edge shows
    if up > 0:   # rows: the edge, through the lash band, then sparser skin
        el = np.radians(np.r_[0, 0.8, np.linspace(lash_w * 0.35, lash_w * 1.15, 4), lash_w * 1.15 + (span - lash_w * 1.15) * np.linspace(0, 1, nv - 5)[1:] ** 1.5])
    else:
        el = np.radians(np.r_[0, 1.0, 2.2, 3.5, 5 + (span - 5) * np.linspace(0, 1, nv - 4) ** 1.6])
    EL, PS = np.meshgrid(el, ps, indexing='ij'); E = up * EL
    Pp = radius * np.c_[np.sin(PS).ravel(), (np.cos(PS) * np.sin(E)).ravel(), (np.cos(PS) * np.cos(E)).ravel()]
    e = np.degrees(EL.ravel()); sk = skin_rgb / 255; la = lash_rgb / 255
    if up > 0:
        lw = np.clip((lash_w * 1.1 - e) / (lash_w * 0.25), 0, 1)                          # the painted lash band, carried by the lid
        lw = lw * np.clip((60 - np.abs(np.degrees(PS.ravel()))) / 25, 0, 1)                # ...across the top only: down the sides it would read as a dark crescent
        shade = 1 - 0.10 * np.clip((e - lash_w) / 30, 0, 1) - 0.12 * np.clip(1 - np.abs(e - crease_el) / 6, 0, 1)   # crease + shade
        # rounded, not a flat disc: the lid darkens towards the corners of the eye and is a touch warmer in the middle
        shade = shade * (1 - 0.16 * np.clip((np.abs(np.degrees(PS.ravel())) - 30) / 50, 0, 1)) * (1 - 0.06 * np.clip((e - 2 * lash_w) / 25, 0, 1))
        pink = np.clip(1 - (e - lash_w) / 10, 0, 1) * 0.06                                # a little warmer next to the lashes
    else:
        lw = 0.45 * np.clip(1 - e / 2.0, 0, 1); shade = np.ones_like(e) - 0.05 * np.clip(e / 20, 0, 1); pink = np.zeros_like(e)
    shade = shade * float(os.environ.get('EYE_LID_TONE', '1.0' if os.environ.get('EYE_FLAP', '1') == '1' else '0.93'))   # the lid caught more light than the face round it and read as a pale disc
    col = sk[None] * shade[:, None] * (1 - pink[:, None]) + np.array([0.85, 0.45, 0.4])[None] * pink[:, None]
    col = col * (1 - lw)[:, None] + la[None] * lw[:, None]
    qd = np.arange(nv * nu).reshape(nv, nu); f = []
    for i in range(nv - 1):
        for j in range(nu - 1):
            a0, a1, b0, b1 = qd[i, j], qd[i, j + 1], qd[i + 1, j], qd[i + 1, j + 1]
            f += [[a0, a1, b0], [a1, b1, b0]] if up > 0 else [[a0, b0, a1], [a1, b0, b1]]
    if up > 0 and dome > 0:
        # a rounded lid, not a flat disc sunk in the socket (review r1): the part that covers the opening when shut bulges out a
        # little, most in the middle, nothing at the lash edge, the sides or past the shut span (that part tucks under the brow)
        tt = np.clip(e / max(dome_span, 1), 0, 1); bump = np.sin(np.pi * tt) * np.clip(1 - (np.abs(np.degrees(PS.ravel())) / float(os.environ.get('EYE_DOME_PSI', '40'))) ** 2, 0, 1)
        Pp = Pp * (1 + dome * bump)[:, None]
    nrm = Pp / np.linalg.norm(Pp, axis=1, keepdims=True)
    if up > 0 and dome > 0:   # normals of the domed surface (from the grid), so it shades round
        G = Pp.reshape(nv, nu, 3); dA = np.gradient(G, axis=0); dB = np.gradient(G, axis=1); nn = np.cross(dB, dA).reshape(-1, 3)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12; nn *= np.sign((nn * nrm).sum(1, keepdims=True) + 1e-12); nrm = nn
    return Pp, nrm, np.clip(col, 0, 1) ** 2.2, np.array(f)

def mesh_node(name, Pp, Nrm, idxs, material, uv=None, colr=None):
    attrs = {'POSITION': add(Pp.astype(np.float32), 5126, 'VEC3', 34962, True), 'NORMAL': add(Nrm.astype(np.float32), 5126, 'VEC3', 34962)}
    if uv is not None: attrs['TEXCOORD_0'] = add(uv.astype(np.float32), 5126, 'VEC2', 34962)
    if colr is not None: attrs['COLOR_0'] = add(colr.astype(np.float32), 5126, 'VEC3', 34962)
    g['meshes'].append({'name': name, 'primitives': [{'attributes': attrs, 'indices': add(idxs.ravel().astype(np.uint32), 5125, 'SCALAR', 34963), 'material': material}]})
    g['nodes'].append({'name': name, 'mesh': len(g['meshes']) - 1, 'extras': {'mf_face_part': name.split('.')[0]}}); return len(g['nodes']) - 1

def quat_x(deg): return Rot.from_euler('x', deg, degrees=True).as_quat().tolist()

hs_scale = np.cbrt(abs(np.linalg.det(Rinv[:3, :3])))
controls = {}; look_nodes = []
for side in ('L', 'R'):
    S = SOCK[side]; nm = 'Left' if side == 'L' else 'Right'
    tex = add_image(eye_texture(S))
    g['materials'].append({'name': 'eye.' + side, 'pbrMetallicRoughness': {'baseColorTexture': {'index': tex}, 'metallicFactor': 0.0, 'roughnessFactor': 0.12}}); emat = len(g['materials']) - 1
    lidmat = {'name': 'eyelid.' + side, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.62}}
    g['materials'].append(lidmat); lmat = len(g['materials']) - 1
    # socket node: under the head bone, at the eyeball centre, axes = the opening's frame, scale = the eyeball radii
    Mw = np.eye(4); Mw[:3, :3] = S['F']; Mw[:3, 3] = S['c']; Ml = Rinv @ Mw
    sc = np.linalg.norm(Ml[:3, :3], axis=0); Rl = Ml[:3, :3] / sc
    sock = {'name': 'eyeSocket.' + side, 'translation': Ml[:3, 3].tolist(), 'rotation': Rot.from_matrix(Rl).as_quat().tolist(), 'scale': (S['R'] * sc).tolist(), 'children': [], 'extras': {'mf_face_part': 'eyeSocket'}}
    g['nodes'].append(sock); si = len(g['nodes']) - 1; g['nodes'][headNode].setdefault('children', []).append(si)
    # eyeball (unit sphere, pupil on +z), turned to the painted gaze
    sp_, uv_, f_ = sphere(); eb = mesh_node('eyeball.' + side, sp_, sp_, f_, emat, uv=uv_)
    qrest = Rot.align_vectors([S['gaze']], [[0, 0, 1.0]])[0].as_quat().tolist()
    g['nodes'][eb]['rotation'] = qrest; g['nodes'][eb]['extras']['rest'] = qrest; sock['children'].append(eb); look_nodes.append('eyeball.' + side)
    # lids: open = edge just past the rim (hidden behind the face), blink = edge past the opposite rim
    psi = 100   # the lids wrap past the eyeball's sides, so no white shows beside a closed lid
    up_open = min(S['white_el'], S['top'] - 5)              # open: the lid's edge on the top of the painted white
    if side in LIPS: up_open = min(S['white_el'], S['top'] - LIPS[side][5] - 2.5)   # just below the skin lip, so its lash line shows
    up_closed = -(S['bot'] - 5)                             # closed: the lash line meets the lower lid
    lash_w = float(os.environ.get('EYE_LASH', 5))           # thin lash line on the lid's edge; skin above it, so a half-closed lid reads as a lid
    lo_close = 2                                            # the lower lid comes up a little to meet it
    lo_open = -(S['bot'] - 3)   # the lower lid shows as a lid along the bottom of the opening
    lid_skin = LIPS[side][4] if side in LIPS else S['skin']   # same colour as the skin lip round it
    Pu, Nu, Cu, Fu = lid_shell(R_LID, 1, psi, 150, S['lash'], lid_skin, crease_el=lash_w + 0.8 * (S['top'] + S['bot']), lash_w=lash_w,
                              dome=float(os.environ.get('EYE_LID_DOME', '0.03')), dome_span=up_open - up_closed)
    Pl, Nl, Cl, Fl = lid_shell(R_LOWER, -1, psi, 80, S['lash'], lid_skin, nv=9)
    lu = mesh_node('lidUpper.' + side, Pu, Nu, Fu, lmat, colr=Cu); ll = mesh_node('lidLower.' + side, Pl, Nl, Fl, lmat, colr=Cl)
    # rotation about +x by a positive angle lowers the edge (elevation decreases)
    for node, open_el in ((lu, up_open), (ll, lo_open)):
        q0 = quat_x(-open_el); g['nodes'][node]['rotation'] = q0; g['nodes'][node]['extras']['rest'] = q0; sock['children'].append(node)
    smat = {'name': 'eyesocket.' + side, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.9}, 'doubleSided': True}
    g['materials'].append(smat); SP, SN, SC, SF = S['socket']
    sk_ = mesh_node('socket.' + side, SP, SN, SF, len(g['materials']) - 1, colr=SC); sock['children'].append(sk_)
    if side in LIPS:
        lU, lN, lC, lF = LIPS[side][:4]; lp_ = mesh_node('eyeLip.' + side, lU, lN, lF, lmat, colr=lC); sock['children'].append(lp_)
    blink = up_open - up_closed
    if os.environ.get('EYE_BLINK', '1') == '1':   # on (owner Dec 17: "needs eyelids"); EYE_BLINK=0 leaves blink out
        controls['eyeBlink' + nm] = [{'node': 'lidUpper.' + side, 'axis': [1, 0, 0], 'deg': round(blink, 2)}, {'node': 'lidLower.' + side, 'axis': [1, 0, 0], 'deg': -lo_close}]
    controls['eyeSquint' + nm] = [{'node': 'lidUpper.' + side, 'axis': [1, 0, 0], 'deg': round(0.35 * blink, 2)}, {'node': 'lidLower.' + side, 'axis': [1, 0, 0], 'deg': -7}]   # upper lid a third down, lower lid up: a squint, not a wink
    print(f'   rim top {S["top"]:.0f}, white top {S["white_el"]:.0f}, lash band {lash_w:.0f} deg')
    print(f'eye {side}: blink turns the upper lid {blink:.0f} deg (open edge {up_open:.0f} deg up, closed {-up_closed:.0f} deg down), lower lid rests at {-lo_open:.0f} deg down')

# ---- skin round the rim: the eye's painted outline and white that stay outside the cut would show as a dark crescent or a
# pale ring once the rim hugs the eyeball, so texels there that are dark or white become the skin colour nearby ----
out = img.copy(); lifted = 0
for uvt, rt, sk, ut, la in PAINT:
    for tri, rr, uu in zip(uvt * [TW, TH], rt, ut):
        x0, y0 = np.floor(tri.min(0)).astype(int); x1, y1 = np.ceil(tri.max(0)).astype(int)
        xs_, ys_ = np.meshgrid(np.arange(max(x0, 0), min(x1, TW - 1) + 1), np.arange(max(y0, 0), min(y1, TH - 1) + 1)); q_ = np.c_[xs_.ravel() + 0.5, ys_.ravel() + 0.5]
        A_ = np.c_[tri[1] - tri[0], tri[2] - tri[0]]
        if abs(np.linalg.det(A_)) < 1e-9: continue
        bc = np.linalg.solve(A_, (q_ - tri[0]).T).T; l0 = 1 - bc.sum(1); ins = (bc >= -0.02).all(1) & (l0 >= -0.02)
        if not ins.any(): continue
        px, py = xs_.ravel()[ins], ys_.ravel()[ins]; rho_t = l0[ins] * rr[0] + bc[ins, 0] * rr[1] + bc[ins, 1] * rr[2]
        up_t = l0[ins] * uu[0] + bc[ins, 0] * uu[1] + bc[ins, 1] * uu[2]
        w = np.clip((1.3 + 0.2 * (1 - np.abs(up_t)) - rho_t) / 0.15, 0, 1); w = w * w * (3 - 2 * w)   # wider at the corners (outline wings)
        cc = img[py, px]; lm = cc.mean(1); off = (np.clip((125 - lm) / 50, 0, 1) * (np.clip((0.3 - up_t) / 0.3, 0, 1) if os.environ.get('EYE_LIFT_TOP', '0') != '1' else 1.0) +   # with the skin lip the lid carries the lash line
                 # dark paint stays along the top (the lash line)
               np.clip((cc.min(1) - 165) / 25, 0, 1) * np.clip((70 - (cc.max(1) - cc.min(1))) / 20, 0, 1))
        a_ = np.clip(w * off, 0, 1)[:, None]; new = cc * (1 - a_) + sk[None] * a_
        # a solid lash line along the top of the rim (the sheet's eyes have one; a pale strip there read as a tear)
        wl = np.clip((1.13 - rho_t) / 0.04, 0, 1) * np.clip((up_t - 0.1) / 0.35, 0, 1); wl = (wl * wl * (3 - 2 * wl))[:, None]
        wl = wl * float(os.environ.get('EYE_RIM_LASH', '0' if os.environ.get('EYE_FLAP', '1') == '1' else '0.5'))   # 1 = the solid lash line along the top of the rim; lower lets a shut lid read as shut
        new = new * (1 - wl) + la[None] * 0.9 * wl
        out[py, px] = np.minimum(out[py, px], new) if False else new; lifted += int((a_ > 0.05).sum())
print('texels round the rims repainted to skin:', lifted)
buf_ = io.BytesIO(); Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(buf_, 'PNG'); raw_ = buf_.getvalue()
BIN += b'\0' * ((-len(BIN)) % 4); g['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': len(raw_)}); BIN += raw_
im['bufferView'] = len(g['bufferViews']) - 1; im['mimeType'] = 'image/png'
# ---- write the body back (carved vertices, kept morph targets) ----
prim['attributes'] = {
    'POSITION': add(P.astype(np.float32), 5126, 'VEC3', 34962, True), 'NORMAL': add(Nn.astype(np.float32), 5126, 'VEC3', 34962),
    'TEXCOORD_0': add(UV.astype(np.float32), 5126, 'VEC2', 34962),
    'JOINTS_0': add(Jt.astype(np.uint8 if Jt.max() < 256 else np.uint16), 5121 if Jt.max() < 256 else 5123, 'VEC4', 34962),
    'WEIGHTS_0': add(Wt.astype(np.float32), 5126, 'VEC4', 34962)}
prim['indices'] = add(T.ravel().astype(np.uint32), 5125, 'SCALAR', 34963)
def sparse_target(dlt):
    global BIN
    ix = np.where(np.abs(dlt).max(1) > 1e-7)[0].astype(np.uint32); val = dlt[ix].astype(np.float32)
    def view(arr):
        global BIN
        BIN += b'\0' * ((-len(BIN)) % 4); g['bufferViews'].append({'buffer': 0, 'byteOffset': len(BIN), 'byteLength': arr.nbytes}); BIN += arr.tobytes(); return len(g['bufferViews']) - 1
    iv, vv = view(np.ascontiguousarray(ix)), view(np.ascontiguousarray(val))
    g['accessors'].append({'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': np.minimum(val.min(0), 0).tolist() if len(val) else [0, 0, 0], 'max': np.maximum(val.max(0), 0).tolist() if len(val) else [0, 0, 0],
        'sparse': {'count': int(len(ix)), 'indices': {'bufferView': iv, 'componentType': 5125}, 'values': {'bufferView': vv}}})
    return len(g['accessors']) - 1
keep = sorted(k for k, d in D.items() if np.abs(d).max() > 1e-6)
prim['targets'] = [{'POSITION': sparse_target(D[k])} for k in keep]
mesh['extras'] = {**mesh.get('extras', {}), 'targetNames': keep}; mesh['weights'] = [0.0] * len(keep)
look_scale = {'eyeball.' + sd: round(float(np.clip(0.032 * (H / 1.28) / np.sqrt(SOCK[sd]['R'][0] * SOCK[sd]['R'][1]), 0.3, 1.5)), 3) for sd in SOCK}   # same iris travel as a 32 mm eyeball
rig.update({'look': 'node', 'lookNodes': look_nodes, 'lookScale': look_scale, 'lookAxes': {'up': [0, 1, 0], 'right': [1, 0, 0]}, 'nodeControls': controls,
            'eyeballs': {'made': 'tools/lifeucate/milo/eyeballs.py', **log}})
print('body morph targets', len(keep), keep)
print('node controls', {k: [(c_['node'], c_['deg']) for c_ in v] for k, v in controls.items()})
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import repack
BIN = repack(g, bytes(BIN))
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); BIN += b'\0' * ((-len(BIN)) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(BIN)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print('wrote', dst)
