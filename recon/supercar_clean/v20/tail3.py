# v20 tail lamps and rear panel (Edgar 2026-11-29: "issues with the taillights lining up and the details around the taillights
# and the trim"). v18 cut the dark rear panel up to y 0.745 right across to |x| 0.73, but the tail lamps come down to 0.72 there,
# so panel and lamp openings ran into each other (one merged hole, four pinch points), the panel's black lip crossed the lamp,
# and the build drew a lamp-red strip and a second chrome ring on the paint around each lamp.
# Now: the panel's top corners step down to follow the lamp's lower edge 2.5 cm below it, so a clean painted band separates
# them. The skin around each lamp and the panel corners is cut away and re-made as one clean surface (constrained Delaunay,
# Shewchuk's triangle) on a smooth left/right symmetric rear field, stitched to the untouched skin edge vertex for vertex.
# Parts (panel pocket + lip, lamp housing, bezel, red lens) are rebuilt on the same field from the same outlines.
# python3 tail3.py in.npz parts_in.npz out.npz parts_out.npz
import bpy, sys, numpy as np, triangle, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import median_filter, gaussian_filter, distance_transform_edt, map_coordinates
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
IN, PIN, OUT, POUT = sys.argv[1:5]
s = np.load(IN); V, F, c = s['V'].copy(), s['F'].copy(), s['cls'].copy()
_q = np.round(V / 2e-6).astype(np.int64); _q[V[:, 2] < 1.5] = np.arange((V[:, 2] < 1.5).sum())[:, None] * np.array([1, 0, 0]) + 10**12; _u, _inv = np.unique(_q, axis=0, return_inverse=True); _inv = _inv.ravel()
_first = np.zeros(len(_u), int); _first[_inv[::-1]] = np.arange(len(V))[::-1]; V = V[_first]; F = _inv[F]
_ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, c = F[_ok], c[_ok]
print('welded verts', len(_q) - len(_u))
def ss(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def rounded(P, sig, N=400):
    P = np.asarray(P, float); Q = np.r_[P, P[:1]]; seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    s_ = np.linspace(0, seg[-1], N, endpoint=False); U = np.c_[np.interp(s_, seg, Q[:, 0]), np.interp(s_, seg, Q[:, 1])]
    return np.c_[gaussian_filter1d(U[:, 0], sig / (seg[-1] / N), mode='wrap'), gaussian_filter1d(U[:, 1], sig / (seg[-1] / N), mode='wrap')]
def inside(Q, poly):
    ins = np.zeros(len(Q), bool); n = len(poly)
    for k in range(n):
        a, b = poly[k], poly[(k + 1) % n]; c1 = (a[1] > Q[:, 1]) != (b[1] > Q[:, 1]); xx = a[0] + (Q[:, 1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1] + 1e-12); ins ^= c1 & (Q[:, 0] < xx)
    return ins
def resample(P, step, closed=True):
    Q = np.r_[P, P[:1]] if closed else P; seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    n = max(int(seg[-1] / step), 3); s_ = np.linspace(0, seg[-1], n, endpoint=not closed)
    return np.c_[np.interp(s_, seg, Q[:, 0]), np.interp(s_, seg, Q[:, 1])]
# ---- outlines (rear view |x|, y). TAIL unchanged (traced off the original); PANEL top corners follow the lamp 2.5 cm below
TAIL = rounded([(0.48,0.775),(0.52,0.80),(0.60,0.82),(0.80,0.845),(0.90,0.86),(0.95,0.85),(0.965,0.80),(0.955,0.72),(0.92,0.705),(0.80,0.71),(0.66,0.725),(0.52,0.75)], 0.006)
TOP = [(0.40, 0.745), (0.45, 0.745), (0.52, 0.726), (0.60, 0.709), (0.66, 0.700), (0.705, 0.694), (0.722, 0.688), (0.73, 0.676), (0.73, 0.66)]
PANEL = np.array([(-0.73, 0.215)] + [(-x, y) for x, y in TOP[::-1]] + [(x, y) for x, y in TOP] + [(0.73, 0.215)])
PANEL = rounded(PANEL, 0.01, 600)
# ---- smooth symmetric rear field z(x, y) from the paint (outermost hit)
T = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in F]); ST = 0.004
xs = np.arange(-1.02, 1.02 + 1e-9, ST); ys = np.arange(0.14, 0.98 + 1e-9, ST); H = np.full((len(ys), len(xs)), np.nan)
for i, y in enumerate(ys):
    for j, x in enumerate(xs):
        loc, nrm, idx, d = T.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)))
        if loc is not None and c[idx] == 0 and abs(nrm[2]) > 0.3 and loc[2] > 1.8: H[i, j] = loc[2]
A_ = np.where(np.isnan(H), H[:, ::-1], H); B_ = np.where(np.isnan(H[:, ::-1]), H, H[:, ::-1]); S = 0.5 * (A_ + B_)
_, ind = distance_transform_edt(np.isnan(S), return_indices=True); S = S[tuple(ind)]
S = gaussian_filter(median_filter(S, size=13), 6)
def fz(xy): return map_coordinates(S, [(xy[:, 1] - ys[0]) / ST, (xy[:, 0] - xs[0]) / ST], order=3, mode='nearest')
def on(xy): return np.c_[xy, fz(xy)]
def nrm(xy):
    e = 0.004; gx = (fz(xy + [e, 0]) - fz(xy - [e, 0])) / (2 * e); gy = (fz(xy + [0, e]) - fz(xy - [0, e])) / (2 * e)
    n = np.c_[-gx, -gy, np.ones(len(xy))]; return n / np.linalg.norm(n, axis=1)[:, None]
# ---- 1) cut: every face on the rear face inside the fill zone (each side: around the lamp and the panel's top corner)
fc = V[F].mean(1); ax = np.abs(fc[:, 0])
def near_poly(Q, poly, r):
    d = np.full(len(Q), np.inf)
    for k in range(len(poly)):
        a, b_ = poly[k], poly[(k + 1) % len(poly)]; ab = b_ - a; t_ = np.clip(((Q - a) @ ab) / (ab @ ab), 0, 1); d = np.minimum(d, np.linalg.norm(Q - (a + t_[:, None] * ab), axis=1))
    return inside(Q, poly) | (d < r)
vin = np.zeros(len(V), bool); rv = V[:, 2] > 1.85
for sg in (1, -1): vin[rv] |= near_poly(V[rv, :2], TAIL * [sg, 1], 0.008)
zA = (ax > 0.40) & (ax < 0.985) & (fc[:, 1] > 0.655) & (fc[:, 1] < 0.878)
zB = (ax <= 0.40) & (fc[:, 1] > 0.70) & (fc[:, 1] < 0.84)                      # band between the lamps (pits, ripples)
zC = (ax > 0.73) & (ax < 0.95) & (fc[:, 1] > 0.40) & (fc[:, 1] <= 0.655)        # rear corners beside the panel (lumps)
zone = (fc[:, 2] > 1.85) & (zA | zB | zC | vin[F].any(1)) & (np.abs(fc[:, 2] - fz(fc[:, :2])) < 0.06)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); sgn = np.sign(np.median(fn[zone & (c == 0), 2]))
F, c = F[~zone], c[~zone]; print('faces cut', zone.sum(), 'winding z sign', sgn)
# ---- 2) the edge left behind (one loop around both lamps, the panel and the cut zone); ragged spots where the edge
# folds over itself in rear view are cut back until the edge is a clean simple curve
def crosses(A, B):
    mid = (A + B) / 2; t = cKDTree(mid); bad = set()
    def o(p, q, r): return np.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]))
    for i, j in t.query_pairs(0.02):
        if o(A[i], B[i], A[j]) * o(A[i], B[i], B[j]) < 0 and o(A[j], B[j], A[i]) * o(A[j], B[j], B[i]) < 0: bad |= {i, j}
    return bad
for it in range(12):
    E_ = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); u, cnt = np.unique(E_, axis=0, return_counts=True); b = u[cnt == 1]
    P0 = V[b[:, 0]]; P1 = V[b[:, 1]]
    keep = (P0[:, 2] > 1.8) & (P1[:, 2] > 1.8) & (P0[:, 1] > 0.385) & (P1[:, 1] > 0.385) & (P0[:, 1] < 0.92) & (np.abs(P0[:, 0]) < 1.0)
    b = b[keep]; adj = collections.defaultdict(list)
    for i_, j_ in b: adj[i_].append(j_); adj[j_].append(i_)
    comp = set()
    for sx in (1, -1):
        seed = min(adj, key=lambda v: np.hypot(V[v, 0] - sx * 0.7, V[v, 1] - 0.8)); st = [seed]
        while st:
            x_ = st.pop()
            if x_ in comp: continue
            comp.add(x_); st += adj[x_]
    b = np.array([e for e in b if e[0] in comp])
    bad = crosses(V[b[:, 0], :2], V[b[:, 1], :2])
    lvv = np.unique(b); dd, kk = cKDTree(V[lvv, :2]).query(V[lvv, :2], k=2); dup = lvv[dd[:, 1] < 4e-4]
    deg = collections.Counter(b.ravel()); pinch = [v for v, n in deg.items() if n > 2]
    badv = set(b[list(bad)].ravel()) | set(dup) | set(pinch)
    print('edge pass', it, 'edges', len(b), 'crossing', len(bad), 'dup', len(dup), 'pinch', len(pinch))
    if not badv: break
    bm = np.zeros(len(V), bool); bm[list(badv)] = True
    nb = bm[F].any(1); F, c = F[~nb], c[~nb]
lv = np.unique(b); print('loop verts', len(lv), 'edges', len(b))
# ---- 3) constrained Delaunay in rear view: loop + new panel top + lamp outlines (holes)
pts = [V[lv, :2]]; idx = {v: k for k, v in enumerate(lv)}; segs = [[idx[i_], idx[j_]] for i_, j_ in b]; n0 = len(lv)
def add_poly(P, closed=True):
    global n0
    k0 = n0; pts.append(P); m = len(P); n0 += m
    for k in range(m - (0 if closed else 1)): segs.append([k0 + k, k0 + (k + 1) % m])
    return k0
for sg in (1, -1): add_poly(resample(TAIL * [sg, 1], 0.006))
tp = PANEL[PANEL[:, 1] > 0.40]; tp = tp[np.argsort(np.arctan2(tp[:, 0], tp[:, 1] - 0.30))]   # left side up, across, right side down
tp = resample(tp, 0.006, closed=False)
aL = lv[np.argmin(np.hypot(V[lv, 0] + 0.73, V[lv, 1] - 0.40))]; aR = lv[np.argmin(np.hypot(V[lv, 0] - 0.73, V[lv, 1] - 0.40))]
print('anchors', V[aL, :2].round(3), V[aR, :2].round(3))
k0 = add_poly(tp[1:-1], closed=False); segs.append([idx[aL], k0]); segs.append([k0 + len(tp) - 3, idx[aR]])
P2 = np.concatenate(pts); holes = [[0.72, 0.78], [-0.72, 0.78]]
for sg in (1, -1):   # the loop also runs round the old panel hole below the cut: hole point inside it
    pass
tri = triangle.triangulate({'vertices': P2, 'segments': np.array(segs), 'holes': np.array(holes)}, 'pYq25a0.00003')
TV, TF = tri['vertices'], tri['triangles']; print('new verts', len(TV) - len(P2), 'new faces', len(TF))
assert np.allclose(TV[:len(P2)], P2)
# 3D: loop verts keep their place; new verts on the field, plus the loop's offset from the field fading over 3 cm
nv = len(TV) - n0; NX = on(TV[n0 - 0:] if False else TV)
off = V[lv, 2] - fz(V[lv, :2]); d, k = cKDTree(V[lv, :2]).query(TV, k=6); wgt = 1 / (d + 1e-4); corr = (off[k] * wgt).sum(1) / wgt.sum(1)
NX[:, 2] += corr * ss(0.02, 0.0, d[:, 0])
gid = np.r_[lv, len(V) + np.arange(len(TV) - len(lv))]
V = np.r_[V, NX[len(lv):]]; NF = gid[TF]
fn2 = np.cross(V[NF[:, 1]] - V[NF[:, 0]], V[NF[:, 2]] - V[NF[:, 0]]); flip = np.sign(fn2[:, 2]) != sgn; NF[flip] = NF[flip][:, ::-1]
F = np.r_[F, NF]; c = np.r_[c, np.zeros(len(NF), c.dtype)]
E_ = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); u, cnt = np.unique(E_, axis=0, return_counts=True)
print('non-manifold edges', int((cnt > 2).sum()))
used = np.unique(F); rm = -np.ones(len(V), int); rm[used] = np.arange(len(used))
np.savez(OUT, V=V[used], F=rm[F], cls=c)
# ---- 4) parts on the same field
parts = {}
def ringtube(ring, nr, rad, name, proud=0.3, nseg=8):
    M = len(ring); Tg = np.roll(ring, -1, 0) - np.roll(ring, 1, 0); Tg /= np.linalg.norm(Tg, axis=1)[:, None]; Bn = np.cross(Tg, nr); Bn /= np.linalg.norm(Bn, axis=1)[:, None]
    Vl = np.array([ring[i] + nr[i] * rad * proud + rad * (np.cos(a) * nr[i] + np.sin(a) * Bn[i]) for i in range(M) for a in 2 * np.pi * np.arange(nseg) / nseg]); Fl = []
    for i in range(M):
        for j in range(nseg):
            a, b_ = i * nseg + j, i * nseg + (j + 1) % nseg; c_, d_ = ((i + 1) % M) * nseg + j, ((i + 1) % M) * nseg + (j + 1) % nseg; Fl += [(a, c_, d_), (a, d_, b_)]
    Fl = np.array(Fl); f_ = np.cross(Vl[Fl[:, 1]] - Vl[Fl[:, 0]], Vl[Fl[:, 2]] - Vl[Fl[:, 0]]); cc = Vl[Fl].mean(1) - ring[np.arange(len(Fl)) // (2 * nseg)]
    if (np.einsum('ij,ij->i', f_, cc)).mean() < 0: Fl = Fl[:, ::-1]
    parts[name] = (Vl, Fl)
def pocket_flat(ring2, dep, name):
    ring = on(ring2); M = len(ring); cen = ring.mean(0); rings = [ring]
    for a, sh in ((0.3, 0.99), (0.7, 0.975), (1.0, 0.96)):
        R_ = cen + (ring - cen) * [sh, sh, 1.0]; R_[:, 2] = ring[:, 2] - dep * a; rings.append(R_)
    last = rings[-1]; A2 = np.c_[last[:, 0], last[:, 1], np.ones(M)]; pl = np.linalg.lstsq(A2, last[:, 2], rcond=None)[0]
    g = np.mgrid[last[:, 0].min():last[:, 0].max():0.02, last[:, 1].min():last[:, 1].max():0.02].reshape(2, -1).T
    g = g[inside(g, last[:, :2])]; g = g[np.linalg.norm(g[:, None, :] - last[None, :, :2], axis=2).min(1) > 0.012] if len(g) else g
    t2 = triangle.triangulate({'vertices': np.r_[last[:, :2], g], 'segments': np.c_[np.arange(M), (np.arange(M) + 1) % M]}, 'p')
    fl2 = t2['vertices']; flz = np.c_[fl2, np.ones(len(fl2))] @ pl
    Vp = np.concatenate(rings[:-1] + [np.c_[fl2, flz]]); Fp = []
    for k in range(len(rings) - 1):
        for i in range(M):
            a, b_ = k * M + i, k * M + (i + 1) % M; Fp += [(a, b_, b_ + M), (a, b_ + M, a + M)]
    base = (len(rings) - 1) * M; Fp = np.r_[np.array(Fp), t2['triangles'] + base]
    cc = Vp[Fp].mean(1); f_ = np.cross(Vp[Fp[:, 1]] - Vp[Fp[:, 0]], Vp[Fp[:, 2]] - Vp[Fp[:, 0]])
    axis = np.c_[cen[0] - cc[:, 0], cen[1] - cc[:, 1], np.ones(len(cc)) * 0.5]; fl = (f_ * axis).sum(1) < 0; Fp[fl] = Fp[fl][:, ::-1]
    parts[name] = (Vp, Fp)
pocket_flat(PANEL, 0.05, 'pocket_rearpanel'); R = on(PANEL); ringtube(R, nrm(PANEL), 0.004, 'lip_rearpanel')
for nm, sg in (('r', 1), ('l', -1)):
    poly = TAIL * [sg, 1]
    if sg < 0: poly = poly[::-1]
    pocket_flat(poly, 0.025, 'lamphousing_taillamp_' + nm); ringtube(on(poly), nrm(poly), 0.0045, 'bezel_taillamp_' + nm, proud=0.1)
    g = np.mgrid[poly[:, 0].min():poly[:, 0].max():0.006, poly[:, 1].min():poly[:, 1].max():0.006].reshape(2, -1).T
    g = g[inside(g, poly)]; g = g[np.linalg.norm(g[:, None, :] - poly[None], axis=2).min(1) > 0.003]
    tl = triangle.triangulate({'vertices': np.r_[poly, g], 'segments': np.c_[np.arange(len(poly)), (np.arange(len(poly)) + 1) % len(poly)]}, 'p')
    xy = tl['vertices']; L = on(xy) - nrm(xy) * 0.005; tf = tl['triangles']
    f_ = np.cross(L[tf[:, 1]] - L[tf[:, 0]], L[tf[:, 2]] - L[tf[:, 0]])
    if (f_[:, 2]).mean() < 0: tf = tf[:, ::-1]
    parts['taillens_' + nm] = (L, tf)
old = dict(np.load(PIN))
for k, v in parts.items(): old[k + '_V'] = v[0]; old[k + '_F'] = v[1]
np.savez(POUT, **old); print('parts', sorted(parts))
np.save(OUT.replace('.npz', '_panel.npy'), PANEL)
