"""Glasses and sunglasses made for Cohen's own face (Edgar 2026-11-30 12:29: "these glasses are terrible and need to be
redesigned"). Real frames, measured on his head (tools/cohen_hair_split.py bald scalp + his eyes):
  front: two lens rims (rounded, slightly wrapped), a keyhole bridge, metal nose pads on pad arms resting on his nose,
         end pieces and hinges at the outer corners
  lenses: clear (glasses) or tinted with a gradient (sunglasses), curved like real lenses
  temples: arms that run back along the side of his head, rest on the tops of his ears and bend down behind them
Skinned to his head bone; written as closet GLBs host/public/models/closet/cohen_talk_v1/acc__{glasses,sunglasses}.glb
Run: python3 tools/build_cohen_glasses.py"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import build_cohen_headwear as HW
from scipy.spatial import cKDTree
np_ = np
G, R, F, Fb, acc, OUT, GLB = HW.G, HW.R, HW.F, HW.Fb, HW.acc, HW.OUT, HW.GLB
# --- his eyes ---
en = next(n for n in F['nodes'] if n.get('name') == 'eyes__v7')
EP = np.concatenate([acc(F, Fb, p['attributes']['POSITION']) for p in F['meshes'][en['mesh']]['primitives']])
mid = 0.5 * (EP[:, 0].min() + EP[:, 0].max())
eyes = [EP[EP[:, 0] < mid], EP[EP[:, 0] >= mid]]
EC = np.array([e.mean(0) for e in eyes]); cornea = max(e[:, 2].max() for e in eyes)
x0 = EC[:, 0].mean(); Ey = EC[:, 1].mean(); ipd = abs(EC[1, 0] - EC[0, 0])
print('eyes', EC.round(4).tolist(), 'ipd', round(ipd, 4), 'cornea z', round(float(cornea), 4))
# --- his face as a height field (max z per 1 mm cell), for keeping the frame off his brows and cheeks ---
x, y, z = G.T
fr = z > 0.02; FT = cKDTree(np.c_[x[fr], y[fr]]); FZ = z[fr]
def face_z(px, py, r=0.003):
    out = np.full(len(px), -1.0)
    for i, ix in enumerate(FT.query_ball_point(np.c_[px, py], r)):
        if ix: out[i] = FZ[ix].max()
    return out
# --- the side of his head (no ear flaps), as horizontal radius over (angle, height) about a vertical axis ---
Dg = G - HW.c0; rg = np.linalg.norm(Dg, axis=1); Dn = Dg / rg[:, None]
ad = np.degrees(np.abs(np.arctan2(Dn[:, 0], Dn[:, 2])))
flap = R['ear'] & (rg > HW.rad(Dn) + 0.007) & (ad > 70) & (ad < 118)
zc = HW.c0[2]
sel = (y > 1.30) & (y < 1.48)
phi = np.arctan2(x[sel] - x0, z[sel] - zc); rh = np.hypot(x[sel] - x0, z[sel] - zc); ys = y[sel]
ST = cKDTree(np.c_[phi * 0.08, ys])
def side_r(ph, yy, r=0.004):
    out = []
    for ix in ST.query_ball_point(np.c_[np.atleast_1d(ph) * 0.08, np.atleast_1d(yy)], r): out.append(rh[ix].max() if ix else np.nan)
    return np.array(out)
# his own hair (worn by default) stands out of the bald head at the sides: the arms run over it, so they are seen reaching
# his ears (review 2026-11-30, Gemini: "the temple arms ... float mid-air and terminate abruptly in front of the ears")
HG = R['G'][R['hair']]; hs = (HG[:, 1] > 1.30) & (HG[:, 1] < 1.48)
hphi = np.arctan2(HG[hs, 0] - x0, HG[hs, 2] - zc); hrh = np.hypot(HG[hs, 0] - x0, HG[hs, 2] - zc); HT = cKDTree(np.c_[hphi * 0.08, HG[hs, 1]])
def hair_r(ph, yy, r=0.004):
    out = []
    for ix in HT.query_ball_point(np.c_[np.atleast_1d(ph) * 0.08, np.atleast_1d(yy)], r): out.append(hrh[ix].max() if ix else np.nan)
    return np.array(out)
# ear tops (where the arms rest): the highest height at which his ear stands out of the side of his head
ears = []
for sx in (-1, 1):
    win = (z < 0.02) & (z > -0.05) & (np.sign(x - x0) == sx)
    def lat(yy):
        b = win & (np.abs(y - yy) < 0.003); xs = (x[b] - x0) * sx; i = np.argmax(xs); return xs[i], z[b][i]
    # measured on his head: the ears stand out below ~1.392 m, their tops meet the head at z ~ -0.006 (both sides alike)
    sk, _ = lat(1.404)
    ears.append(np.array([x0 + sx * (sk + 0.0015), 1.393, -0.006]))
print('ear tops', np.round(ears, 4).tolist())
# --- geometry helpers ---
def superellipse(a, b, n, M, flare=0.0):
    t = np.linspace(0, 2 * np.pi, M, endpoint=False); c, s = np.cos(t), np.sin(t)
    X = a * np.sign(c) * np.abs(c) ** (2 / n); Y = b * np.sign(s) * np.abs(s) ** (2 / n)
    X = X * (1 + flare * (Y / b))   # wider at the top (wayfarer-ish) when flare > 0
    return np.c_[X, Y]
def offset_poly(P, d):
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.linalg.norm(N, axis=1, keepdims=True)
    if np.cross(np.c_[P, np.zeros(len(P))][0], np.c_[N, np.zeros(len(N))][0])[2] * 0 + (np.sum(N * (P - P.mean(0)), 1).mean()) < 0: N = -N
    return P + N * d
def ring_solid(inner, outer, zf, zb):
    """closed band between an inner and an outer outline, from z=zf (front) to z=zb (back)"""
    M = len(inner); V = []; I = []
    for Pz in ((inner, zf), (outer, zf), (outer, zb), (inner, zb)):
        V.append(np.c_[Pz[0], np.full(M, Pz[1])])
    V = np.concatenate(V)
    for a in range(4):
        b = (a + 1) % 4
        for i in range(M):
            j = (i + 1) % M; p, q, r_, s_ = a * M + i, a * M + j, b * M + i, b * M + j
            I += [[p, r_, q], [q, r_, s_]]
    return V, np.array(I)
def sweep(path, w, h, ns=12, up=None, cap=True):
    """tube with an elliptical cross-section (w across, h up) along a path"""
    path = np.asarray(path, float); n = len(path); V = []; I = []
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    upv = np.array([0, 1.0, 0]) if up is None else np.asarray(up, float)
    for k in range(n):
        u = upv - T[k] * T[k].dot(upv); u /= np.linalg.norm(u); s = np.cross(T[k], u)
        ww = w[k] if np.ndim(w) else w; hh = h[k] if np.ndim(h) else h
        for t in np.linspace(0, 2 * np.pi, ns, endpoint=False): V.append(path[k] + s * math.cos(t) * ww / 2 + u * math.sin(t) * hh / 2)
    for k in range(n - 1):
        for i in range(ns):
            j = (i + 1) % ns; a, b, c, d = k * ns + i, k * ns + j, (k + 1) * ns + i, (k + 1) * ns + j; I += [[a, c, b], [b, c, d]]
    V = np.array(V)
    if cap:
        for k, flip in ((0, True), (n - 1, False)):
            ci = len(V); V = np.vstack([V, path[k]])
            for i in range(ns):
                a, b = k * ns + i, k * ns + (i + 1) % ns; I.append([ci, b, a] if flip else [ci, a, b])
    return V, np.array(I)
def ellipsoid(c, ax, n=10):
    th, ph = np.meshgrid(np.linspace(0, 2 * np.pi, 2 * n, endpoint=False), np.linspace(-np.pi / 2, np.pi / 2, n))
    V = np.stack([np.cos(ph) * np.cos(th), np.sin(ph), np.cos(ph) * np.sin(th)], -1).reshape(-1, 3) @ np.diag(ax)
    V = V @ c[1].T + c[0] if isinstance(c, tuple) else V + c
    return V, HW.grid_tris(2 * n, n)
class Mesh:
    def __init__(self): self.V = []; self.I = []; self.n = 0
    def add(self, VI):
        V, I = VI; self.V.append(V); self.I.append(I + self.n); self.n += len(V); return self
    def get(self): return np.concatenate(self.V), np.concatenate(self.I)
def outward(V, I, centre):
    fn = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]])
    return I   # double-sided materials: winding does not matter for the frames
def make(kind):
    sun = kind == 'sunglasses'
    a, b = (0.0228, 0.0190) if sun else (0.0205, 0.0158)        # lens half-width / half-height
    n_se, flare = (3.0, 0.10) if sun else (3.4, 0.04)
    rim = 0.0042 if sun else 0.0026                              # rim width (front view)
    depth = 0.0055 if sun else 0.0038                            # rim depth (front to back)
    bridge = 0.0155 if sun else 0.0150
    cxs = [x0 - (bridge / 2 + a + rim * 0.5), x0 + (bridge / 2 + a + rim * 0.5)]   # lens centres
    lens_y = Ey + (0.002 if sun else 0.003)
    wrap = 3.2 if sun else 2.4                                   # front curvature: z drop per x^2
    inner = superellipse(a, b, n_se, 96, flare); outer = offset_poly(inner, rim)
    # how far forward: the back of the rims clear his brows and cheeks by 3 mm, lenses ~12 mm in front of his corneas
    zf = cornea + 0.012 + depth / 2
    for it in range(30):
        bad = 0
        for cx in cxs:
            px = outer[:, 0] + cx; py = outer[:, 1] + lens_y; zb = zf - depth - wrap * (px - x0) ** 2
            fz = face_z(px, py); need = fz + 0.003 - zb; bad = max(bad, need.max())
        if bad <= 0: break
        zf += bad + 0.0005
    print(kind, 'frame front z', round(float(zf), 4))
    def W(V):   # wrap the flat front around his face
        V = V.copy(); V[:, 2] = V[:, 2] - wrap * (V[:, 0] - x0) ** 2; return V
    fr = Mesh(); ln = Mesh(); pads = Mesh()
    for k, cx in enumerate(cxs):
        sx = -1 if k == 0 else 1
        inn = inner.copy(); out = outer.copy()
        if sx < 0: inn[:, 0] *= -1; out[:, 0] *= -1   # mirror so the flare is the same both sides
        inn = inn[::-1] if sx < 0 else inn; out = out[::-1] if sx < 0 else out
        inn = inn + [cx, lens_y]; out = out + [cx, lens_y]
        V, I = ring_solid(inn, out, zf, zf - depth); fr.add((W(V), I))
        # lens: the inner outline filled, curved like a real lens (base curve), in the middle of the rim
        M = len(inn); rings = 8; LV = [np.r_[cx, lens_y, 0.0]]
        for rr in np.linspace(1 / rings, 1, rings):
            LV += [np.r_[cx + (p[0] - cx) * rr, lens_y + (p[1] - lens_y) * rr, 0.0] for p in inn]
        LV = np.array(LV); d2 = (LV[:, 0] - cx) ** 2 + (LV[:, 1] - lens_y) ** 2
        LV[:, 2] = zf - depth * 0.45 + (0.0 - d2 / (2 * 0.11))
        LI = [[0, 1 + i, 1 + (i + 1) % M] for i in range(M)]
        for r_ in range(rings - 1):
            for i in range(M):
                j = (i + 1) % M; p_, q_ = 1 + r_ * M, 1 + (r_ + 1) * M; LI += [[p_ + i, q_ + i, p_ + j], [p_ + j, q_ + i, q_ + j]]
        ln.add((W(LV), np.array(LI)))
        # end piece and hinge: from the outer top corner of the rim, back 7 mm
        ex = cx + sx * (a + rim * 0.6); ey = lens_y + b * 0.45
        ez = zf - depth / 2 - wrap * (ex - x0) ** 2
        ep = [[ex - sx * 0.003, ey, ez], [ex + sx * 0.0015, ey, ez - 0.002], [ex + sx * 0.003, ey, ez - 0.006], [ex + sx * 0.0032, ey, ez - 0.0085]]
        fr.add(sweep(ep, 0.0040 if sun else 0.0030, 0.0085 if sun else 0.0055, 10))
        hb = np.array(ep[-1]); fr.add(ellipsoid(hb + [sx * 0.0008, 0, -0.0012], [0.0022, 0.0035 if sun else 0.003, 0.0026]))
        # temple arm: back along the side of his head (2.5 mm off it), onto the top of his ear, then down behind it
        er = ears[k]; ph_h = math.atan2(hb[0] - x0, hb[2] - zc); ph_e = math.atan2(er[0] - x0, er[2] - zc)
        ns = 28; t = np.linspace(0, 1, ns)
        # real temples run straight from the hinge to the top of the ear (seen from above); pushed out only where his head is in the way
        L = hb[None] + (np.array([er[0], er[1] - 0.0015, er[2]]) - hb)[None] * t[:, None]
        ph = np.arctan2(L[:, 0] - x0, L[:, 2] - zc); rl = np.hypot(L[:, 0] - x0, L[:, 2] - zc)
        rs = side_r(ph, L[:, 1]); rs = np.where(np.isnan(rs), 0, rs)
        rh_ = hair_r(ph, L[:, 1]); rs = np.maximum(rs, np.where(np.isnan(rh_), 0, rh_ - 0.0005))   # over his hair, not into it
        rr = np.maximum(rl, rs + 0.0022); rr = np.convolve(np.r_[rr[:2], rr, rr[-2:]], np.ones(5) / 5, 'valid'); rr = np.maximum(rr, rs + 0.0018)
        yy = L[:, 1]; ph_e = ph[-1]
        path = np.c_[x0 + np.sin(ph) * rr, yy, zc + np.cos(ph) * rr]
        # the bend behind the ear: 25 mm more, dropping ~16 mm and tucking in toward his head
        tb = np.linspace(0, 1, 12)[1:]; phb = ph_e + sx * 0.0 + (np.sign(ph_e) * 0.30) * tb; yb = er[1] - 0.0015 - 0.016 * tb ** 1.6
        rb = side_r(phb, np.full_like(yb, er[1] + 0.012)); rb = np.where(np.isnan(rb), rr[-1] - 0.004 * tb, rb) + 0.0015
        path = np.r_[path, np.c_[x0 + np.sin(phb) * rb, yb, zc + np.cos(phb) * rb]]
        npth = len(path); hgt = np.r_[np.linspace(0.0075 if sun else 0.0048, 0.0040 if sun else 0.0032, ns), np.full(npth - ns, 0.0034 if sun else 0.003)]
        fr.add(sweep(np.r_[[hb + [0, 0, 0.001]], path], 0.0022 if sun else 0.0018, np.r_[hgt[0], hgt], 10))
        # nose pad on a pad arm (glasses) / moulded pad (sunglasses), resting on his nose
        pxv = x0 + sx * (bridge / 2 + 0.0005); pyv = lens_y - b * 0.35
        nz = face_z(np.array([pxv - sx * 0.002]), np.array([pyv]), 0.002)[0]
        q = cKDTree(G).query([pxv - sx * 0.002, pyv, nz])[1]; sp = G[q]
        nrm = np.array([sx * 0.75, 0.05, 0.66]); nrm /= np.linalg.norm(nrm)
        pc = sp + nrm * 0.0016
        rot = np.c_[np.cross([0, 1, 0], nrm), [0, 1, 0], nrm]
        pads.add(ellipsoid((pc, rot), [0.0032, 0.0055, 0.0009], 8))
        rim_pt = np.array([x0 + sx * (bridge / 2 + 0.0008), lens_y - b * 0.15, zf - depth / 2])
        rim_pt = W(rim_pt[None])[0]
        fr.add(sweep([rim_pt, rim_pt * 0.5 + pc * 0.5 + [0, 0, 0.0025], pc + nrm * 0.0008], 0.0009, 0.0009, 6))
    # bridge: a keyhole arch between the rims
    bt = np.linspace(-1, 1, 15); bx = x0 + bt * (bridge / 2 + rim * 0.6); byv = lens_y + b * 0.42 + 0.0035 * (1 - bt ** 2)
    bp = W(np.c_[bx, byv, np.full_like(bx, zf - depth / 2)])
    fr.add(sweep(bp, depth * 0.85, 0.0050 if sun else 0.0034, 10))
    if sun:   # a top bar too, for the bold sunglasses front
        pass
    g = GLB()
    fm = g.mat('frame', (0.02, 0.02, 0.022) if sun else (0.05, 0.035, 0.03), 0.28 if sun else 0.32)
    if sun: lm = g.mat('lens', (1, 1, 1), 0.05, double=True, blend=True)
    else: lm = g.mat('lens', (0.92, 0.95, 1.0), 0.04, double=True, blend=True)
    pm = g.mat('pad', (0.8, 0.82, 0.84), 0.25)
    FV, FI = fr.get(); LV, LI = ln.get(); PV, PI = pads.get()
    def uv(n): return np.zeros((n, 2))
    if sun:   # gradient tint: darker at the top
        t = np.clip((LV[:, 1] - (lens_y - b)) / (2 * b), 0, 1)
        C = np.c_[np.tile([0.045, 0.05, 0.055], (len(LV), 1)) * (0.8 + 0.4 * (1 - t))[:, None], 0.72 + 0.2 * t]
    else:
        C = np.c_[np.ones((len(LV), 3)), np.full(len(LV), 0.10)]
    out = [g.prim(FV, FI, uv(len(FV)), fm), g.prim(LV, LI, uv(len(LV)), lm, C), g.prim(PV, PI, uv(len(PV)), pm)]
    for p in out[:1]: pass
    g.J['materials'][fm]['metallicFactor'] = 0.0
    g.J['materials'][pm]['pbrMetallicRoughness']['metallicFactor'] = 0.9
    g.J['materials'][lm]['pbrMetallicRoughness']['metallicFactor'] = 0.0
    tri = len(FI) + len(LI) + len(PI)
    g.write(os.path.join(OUT, f'acc__{kind}.glb'), 'acc', kind, 'Sunglasses' if sun else 'Glasses', out, f'{kind} made for his face: rims, bridge, nose pads, temples over his ears')
    return tri
if __name__ == '__main__':
    print({k: make(k) for k in ('glasses', 'sunglasses')})
