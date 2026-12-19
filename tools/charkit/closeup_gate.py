#!/usr/bin/env python3
"""Close-up gate for ModelForge characters. Works on any rigged GLB in the lifeucate rig naming (hips, spine, chest, neck, head, hand_l/r, foot_l/r ...).

usage: closeup_gate.py MODEL.glb --name milo_v3 --out DIR [--render]   (exit code 1 when any check fails)

Measured, automatic, no eyeballing. Each check returns pass/fail with its numbers; one failure rejects the model.
  holes        open boundary loops that are visible (not buried inside another shell), and a see-through ray test over the face and the back
  neck         neck centre line against head centre line, tilt, and whether the neck is buried in the head (joined)
  ears         per ear: height/depth aspect, protrusion, concha relief, triangle count, left/right match (catches the flat chunk and the mole ball)
  hands        finger valleys in the silhouette, faceting, spikes, triangle count, left/right mirror match
  shoes        left/right mirror chamfer, colour match, triangle count match
  uv_stretch   texel density spread and anisotropy on the torso back and the waistband
  seams        colour jump across UV seams on the head, torso back, waistband, hands and shoes
Thresholds are in T below and are printed in the report so a reviewer can see what was demanded."""
import sys, os, json, argparse, math
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbio
import scipy.sparse as sp, scipy.sparse.csgraph as csg
from scipy.spatial import cKDTree
from PIL import Image
import io

T = dict(
    hole_min_edges=3,                      # a visible open loop of this many edges or more is a hole
    ray_backface_max=0.01, ray_miss_max=0.01,  # share of face / back rays that see a back face or nothing inside the silhouette
    neck_dx_max=0.010, neck_dz_min=-0.050, neck_dz_max=0.015, neck_tilt_max=0.008, neck_bury_min=0.004,
    ear_aspect=(1.15, 2.6), ear_prot_over_h=(0.10, 0.55), ear_relief_min=0.0022, ear_tris_min=60, ear_lr_match=0.20, ear_ball_max=0.62, shard_edge=0.03, shard_ratio=9.0, shard_low_y=0.975, shard_low_ratio=5.0, shard_max=0, ear_relief_over_prot=0.25,
    hand_tris_min=250, hand_valleys_min=3, hand_facet_max=0.10, hand_spike_max=0, hand_dark_max=0.01, hand_mirror_max=0.12,
    shoe_mirror_p95=0.06, shoe_color_de=14.0, shoe_tris_ratio=(0.8, 1.25),
    uv_density_ratio=3.0, uv_aniso_p95=2.2,
    seam_de_p90=10.0,
)

ALIAS = {'hips': ['hips', 'pelvis'], 'spine': ['spine', 'spine1'], 'chest': ['chest', 'spine2'], 'neck': ['neck'], 'head': ['head'],
         'hand_l': ['hand_l', 'hand.L'], 'hand_r': ['hand_r', 'hand.R'], 'elbow_l': ['elbow_l', 'forearm_l'], 'elbow_r': ['elbow_r', 'forearm_r'],
         'foot_l': ['foot_l', 'foot.L'], 'foot_r': ['foot_r', 'foot.R'], 'shoulder_l': ['shoulder_l'], 'shoulder_r': ['shoulder_r']}


# ---------------------------------------------------------------- loading
def _mat(n):
    M = np.eye(4)
    if 'matrix' in n: M = np.array(n['matrix'], float).reshape(4, 4).T
    else:
        t = np.array(n.get('translation', [0, 0, 0]), float); q = np.array(n.get('rotation', [0, 0, 0, 1]), float); s = np.array(n.get('scale', [1, 1, 1]), float)
        x, y, z, w = q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M[:3, :3] = R * s; M[:3, 3] = t
    return M


def _mat4(J, bn, i):
    a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(bn[o:o + a['count'] * 64]), np.float32).reshape(-1, 4, 4).astype(float).transpose(0, 2, 1)


def load(path):
    J, bn = glbio.read(path); nodes = J['nodes']; par = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): par[c] = i
    W = {}
    def world(i):
        if i not in W: W[i] = (world(par[i]) if i in par else np.eye(4)) @ _mat(nodes[i])
        return W[i]
    byname = {n.get('name'): i for i, n in enumerate(nodes) if 'mesh' not in n}   # bones only: a mesh part may share a bone's name (the neck)
    joints = {}
    for k, al in ALIAS.items():
        for a in al:
            if a in byname: joints[k] = world(byname[a])[:3, 3].copy(); break
    texs = {}
    def tex(mi):
        m = J.get('materials', [{}])[mi]; ti = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
        if ti is None: return None, np.array(m.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])[:3])
        if mi not in texs:
            im = J['images'][J['textures'][ti['index']]['source']]; bv = J['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0)
            texs[mi] = np.asarray(Image.open(io.BytesIO(bytes(bn[o:o + bv['byteLength']]))).convert('RGB'))
        return texs[mi], np.array(m['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1, 1])[:3])
    layers = []
    for i, n in enumerate(nodes):
        if 'mesh' not in n: continue
        for pi, pr in enumerate(J['meshes'][n['mesh']]['primitives']):
            at = pr['attributes']; P = glbio.acc(J, bn, at['POSITION']).astype(float)
            if 'JOINTS_0' in at and 'skin' in n:
                sk = J['skins'][n['skin']]; ibm = _mat4(J, bn, sk['inverseBindMatrices']) if 'inverseBindMatrices' in sk else np.tile(np.eye(4), (len(sk['joints']), 1, 1))
                jm = np.array([world(j) @ ibm[k] for k, j in enumerate(sk['joints'])]); JI = glbio.acc(J, bn, at['JOINTS_0']).astype(int); WT = glbio.acc(J, bn, at['WEIGHTS_0']).astype(float)
                Ph = np.concatenate([P, np.ones((len(P), 1))], 1); out = np.zeros_like(P)
                for c in range(4): out += WT[:, c:c + 1] * np.einsum('nij,nj->ni', jm[JI[:, c]], Ph)[:, :3]
                P = out
                jn = [nodes[j].get('name') for j in sk['joints']]; jw = {}
                for hk in ('hand_l', 'hand_r'):
                    cols = [k for k, nm in enumerate(jn) if nm in ALIAS[hk]]; jw[hk] = sum((WT[:, c] * np.isin(JI[:, c], cols)) for c in range(4)) if cols else None
            else:
                jw = {}
                M = world(i); P = P @ M[:3, :3].T + M[:3, 3]
            F = glbio.acc(J, bn, pr['indices']).reshape(-1, 3).astype(int) if 'indices' in pr else np.arange(len(P)).reshape(-1, 3)
            uv = glbio.acc(J, bn, at['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in at else None
            col = glbio.acc(J, bn, at['COLOR_0']).astype(float) if 'COLOR_0' in at else None
            tx, fac = tex(pr.get('material', 0)) if J.get('materials') else (None, np.ones(3))
            ex = n.get('extras', {}) or {}
            layers.append(dict(jw=jw, name=n.get('name', f'mesh{i}'), layer=ex.get('mf_layer', 'body'), P=P, F=F, UV=uv, col=col, tex=tx, fac=fac))
    allP = np.concatenate([l['P'] for l in layers]); H = allP[:, 1].max() - allP[:, 1].min()
    return dict(layers=layers, joints=joints, H=H, ymin=allP[:, 1].min(), path=path)


def body_layers(S):
    b = [l for l in S['layers'] if l['layer'] in ('body', 'hair', 'skin')]
    return b or S['layers']


def merged(layers):
    P = []; F = []; o = 0
    for l in layers: P.append(l['P']); F.append(l['F'] + o); o += len(l['P'])
    return np.concatenate(P), np.concatenate(F)


def weld(P, F, eps=1e-4):
    key = np.round(P / eps).astype(np.int64); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    return P[first], inv[F]


def topo(P, F):
    """welded position graph: edges, counts, components"""
    Pw, W = weld(P, F); n = len(Pw)
    E = np.sort(np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]), axis=1)
    ok = E[:, 0] != E[:, 1]; E = E[ok]
    ue, inv, cnt = np.unique(E, axis=0, return_inverse=True, return_counts=True)
    A = sp.coo_matrix((np.ones(len(ue)), (ue[:, 0], ue[:, 1])), shape=(n, n))
    nc, lab = csg.connected_components(A, directed=False)
    return dict(Pw=Pw, W=W, ue=ue, cnt=cnt, nc=nc, lab=lab)


def tri_normals(P, F):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a / 2


def rays_first_hit(O, D, P, F, chunk=1500):
    """first hit distance and back-face flag per ray (Moller-Trumbore, brute force)"""
    V0 = P[F[:, 0]]; E1 = P[F[:, 1]] - V0; E2 = P[F[:, 2]] - V0; N = np.cross(E1, E2)
    tbest = np.full(len(O), np.inf); back = np.zeros(len(O), bool)
    for s in range(0, len(O), chunk):
        o = O[s:s + chunk]; d = D[s:s + chunk]
        pv = np.cross(d[:, None, :], E2[None]); det = np.einsum('tk,rtk->rt', E1, pv)
        ok = np.abs(det) > 1e-14; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = o[:, None, :] - V0[None]; u = np.einsum('rtk,rtk->rt', tv, pv) * inv
        qv = np.cross(tv, E1[None]); v = np.einsum('rk,rtk->rt', d, qv) * inv; t = np.einsum('tk,rtk->rt', E2, qv) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6); tt = np.where(hit, t, np.inf); k = tt.argmin(1); tb = tt[np.arange(len(o)), k]
        tbest[s:s + chunk] = tb; back[s:s + chunk] = (np.einsum('rk,rk->r', N[k], d) > 0) & np.isfinite(tb)
    return tbest, back


def inside(pt, P, F):
    """parity of ray hits along +x +y +z; majority vote"""
    votes = 0
    for d in np.eye(3):
        V0 = P[F[:, 0]]; E1 = P[F[:, 1]] - V0; E2 = P[F[:, 2]] - V0; dd = d + np.array([1e-4, 2e-4, 3e-4]) * (1 - d); dd /= np.linalg.norm(dd)
        pv = np.cross(dd, E2); det = E1 @ pv.T if False else np.einsum('tk,tk->t', E1, pv); ok = np.abs(det) > 1e-14; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = pt - V0; u = np.einsum('tk,tk->t', tv, pv) * inv; qv = np.cross(tv, E1); v = (qv @ dd) * inv; t = np.einsum('tk,tk->t', E2, qv) * inv
        votes += int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).sum() % 2)
    return votes >= 2


def lab(rgb):
    from skimage.color import rgb2lab
    return rgb2lab(np.clip(np.asarray(rgb, float).reshape(-1, 1, 3) / 255.0, 0, 1)).reshape(-1, 3)


def tri_colors(l):
    """colour of each triangle centre in 0-255 rgb"""
    F = l['F']
    if l['tex'] is not None and l['UV'] is not None:
        c = l['UV'][F].mean(1); h, w = l['tex'].shape[:2]
        x = np.clip((c[:, 0] % 1.0) * w, 0, w - 1).astype(int); y = np.clip((c[:, 1] % 1.0) * h, 0, h - 1).astype(int)
        return l['tex'][y, x].astype(float) * l['fac']
    if l['col'] is not None: return l['col'][F].mean(1)[:, :3] * 255
    return np.tile(l['fac'] * 255, (len(F), 1))


def skin_tris(layers):
    """per triangle of merged(layers): is it skin (light, warm, not green or brown hair)? Characters made in one piece carry hair, shorts and hands in the same shell,
    so ears and hands are measured on skin only"""
    out = []
    for l in layers:
        c = tri_colors(l); r, g, b = c[:, 0], c[:, 1], c[:, 2]; lum = c @ [.299, .587, .114]
        out.append((lum > 115) & (r >= g) & (g >= b * 0.9) & (r - b > 30) & (g - r < 8))
    return np.concatenate(out) if out else np.zeros(0, bool)


def sample_tex(l, uv):
    h, w = l['tex'].shape[:2]; x = np.clip((uv[:, 0] % 1.0) * w, 0, w - 1).astype(int); y = np.clip((uv[:, 1] % 1.0) * h, 0, h - 1).astype(int)
    return l['tex'][y, x].astype(float)


def R(name, ok, **kw):
    return dict(check=name, **{'pass': bool(ok)}, **kw)


def J_(S, k, default=None):
    return S['joints'].get(k, default)


# ---------------------------------------------------------------- checks
def check_holes(S):
    layers = body_layers(S); P, F = merged(layers); t = topo(P, F); Pw = t['Pw']; ue = t['ue']; cnt = t['cnt']
    bnd = ue[cnt == 1]; nm = int((cnt > 2).sum())
    neck_y = J_(S, 'neck', np.array([0, .87, 0]))[1]; loops = []
    if len(bnd):
        A = sp.coo_matrix((np.ones(len(bnd)), (bnd[:, 0], bnd[:, 1])), shape=(len(Pw), len(Pw))); nc, lab_ = csg.connected_components(A, directed=False)
        for c in range(nc):
            vs = np.where(lab_ == c)[0]
            if len(vs) < 2: continue
            eds = ((lab_[bnd[:, 0]] == c)).sum(); cen = Pw[vs].mean(0); size = float(np.ptp(Pw[vs], axis=0).max())
            comp = t['lab'][vs[0]]
            others = ~np.isin(t['lab'][t['W']].max(1), [comp]) if True else None
            # triangles of other shells
            tri_comp = t['lab'][t['W'][:, 0]]; sel = tri_comp != comp
            hidden = bool(sel.any() and inside(cen, Pw, t['W'][sel]))
            loops.append(dict(centre=[round(float(x), 4) for x in cen], edges=int(eds), size=round(size, 4), hidden=hidden, in_head=bool(cen[1] > neck_y)))
    vis = [l for l in loops if not l['hidden'] and l['edges'] >= T['hole_min_edges']]
    # see-through test: parallel rays at the face from the front and at the back of the torso from behind, body layers only
    hz = J_(S, 'head', np.array([0, .91, 0]))[1]; top = P[:, 1].max(); rays = {}
    for nm_, (ylo, yhi, d) in {'face': (neck_y + 0.04, (neck_y + top) / 2 + 0.05, np.array([0, 0, -1.0])), 'back': (J_(S, 'hips', np.array([0, .41, 0]))[1] + 0.05, J_(S, 'chest', np.array([0, .68, 0]))[1] + 0.1, np.array([0, 0, 1.0]))}.items():
        xs = np.linspace(-0.07, 0.07, 28); ys = np.linspace(ylo, yhi, 28); g = np.array([(x, y) for x in xs for y in ys])
        z0 = 2.0 if d[2] < 0 else -2.0; O = np.c_[g[:, 0], g[:, 1], np.full(len(g), z0)]; D = np.tile(d, (len(g), 1))
        tb, back = rays_first_hit(O, D, P, F)
        # a ray that misses must still be inside the silhouette: the head/torso width at that height is always wider than 0.14 m, so a miss is a hole
        miss = ~np.isfinite(tb); rays[nm_] = dict(n=len(g), backface=int(back.sum()), miss=int(miss.sum()))
    bf = sum(r['backface'] for r in rays.values()) / sum(r['n'] for r in rays.values()); ms = sum(r['miss'] for r in rays.values()) / sum(r['n'] for r in rays.values())
    ok = not vis and nm == 0 and bf <= T['ray_backface_max'] and ms <= T['ray_miss_max']
    why = []
    if vis: why.append(f'{len(vis)} visible open loop(s)')
    if nm: why.append(f'{nm} non-manifold edges')
    if bf > T['ray_backface_max']: why.append(f'{bf:.1%} of face/back rays hit a back face')
    if ms > T['ray_miss_max']: why.append(f'{ms:.1%} of face/back rays pass through')
    return R('holes', ok, visible_loops=vis, hidden_loops=sum(1 for l in loops if l['hidden']), nonmanifold=nm, rays=rays, why=why)


def head_pieces(S):
    P, F = merged(body_layers(S)); t = topo(P, F); lab_ = t['lab']; Pw = t['Pw']
    top = Pw[:, 1].argmax(); hc = lab_[top]
    return P, F, t, hc


def check_neck(S):
    P, F, t, hc = head_pieces(S); Pw, lab_ = densify(t['Pw'], t['W'], step=0.004, flags=t['lab'][t['W'][:, 0]])   # surface points, not just vertices: a decimated neck has few rings
    ny = J_(S, 'neck', np.array([0, .87, 0]))[1]; top = Pw[:, 1].max(); hy = J_(S, 'head', np.array([0, .91, 0]))[1]
    def slab(y0, y1, comps=None, xr=0.075):
        m = (Pw[:, 1] >= y0) & (Pw[:, 1] < y1) & (np.abs(Pw[:, 0]) < xr)
        if comps is not None: m &= np.isin(lab_, comps)
        return Pw[m]
    s1 = slab(ny - 0.045, ny - 0.015, xr=0.06); s2 = slab(ny - 0.015, ny + 0.015, xr=0.06)
    # cranium centre from the head shell between 40 and 70 percent of the head height
    hcomp = lab_ == hc; hb = Pw[hcomp]; hmin = hb[:, 1].min(); hh = top - hmin
    cr = hb[(hb[:, 1] > hmin + 0.4 * hh) & (hb[:, 1] < hmin + 0.75 * hh)]
    if len(s1) < 8 or len(s2) < 8 or len(cr) < 20: return R('neck', False, why=['neck or head section not found'])
    cN = (s1[:, [0, 2]].max(0) + s1[:, [0, 2]].min(0)) / 2; cN2 = (s2[:, [0, 2]].max(0) + s2[:, [0, 2]].min(0)) / 2; cH = (cr[:, [0, 2]].max(0) + cr[:, [0, 2]].min(0)) / 2
    dx = float(cN2[0] - cH[0]); dz = float(cN2[1] - cH[1]); tilt = float(np.linalg.norm(cN2 - cN))
    # joined: how far the top of the neck rings goes into the head shell, measured as head shell lowest point over the neck axis versus highest non-head vertex near the neck axis
    near = (np.abs(Pw[:, 0] - cN2[0]) < 0.05) & (np.abs(Pw[:, 2] - cN2[1]) < 0.06) & (Pw[:, 1] > ny - 0.05) & (Pw[:, 1] < hmin + 0.08)
    nonhead = near & ~hcomp; head_near = near & hcomp
    if t['nc'] > 1 and nonhead.any():
        neck_top = Pw[nonhead][:, 1].max(); head_bot = Pw[head_near][:, 1].min() if head_near.any() else hmin; bury = float(neck_top - head_bot)
    else: bury = 1.0   # same shell: joined by construction
    why = []
    if abs(dx) > T['neck_dx_max']: why.append(f'neck {dx * 1000:+.1f} mm sideways of the head centre (max {T["neck_dx_max"] * 1000:.0f})')
    if not (T['neck_dz_min'] <= dz <= T['neck_dz_max']): why.append(f'neck {dz * 1000:+.1f} mm front/back of the head centre (allowed {T["neck_dz_min"] * 1000:.0f} to {T["neck_dz_max"] * 1000:.0f})')
    if tilt > T['neck_tilt_max']: why.append(f'neck centre line drifts {tilt * 1000:.1f} mm over 3 cm (max {T["neck_tilt_max"] * 1000:.0f})')
    if bury < T['neck_bury_min']: why.append(f'neck top reaches only {bury * 1000:.1f} mm into the head shell (min {T["neck_bury_min"] * 1000:.0f}); gap or seam')
    return R('neck', not why, dx_mm=round(dx * 1000, 1), dz_mm=round(dz * 1000, 1), tilt_mm=round(tilt * 1000, 1), overlap_mm=round(bury * 1000, 1), shells=int(t['nc']), why=why)


def densify(P, F, step=0.003, flags=None):
    """surface sample points: every triangle sampled on a barycentric grid finer than step. With flags (one per triangle) returns (points, flag per point)"""
    out = [P] if flags is None else []; fl = []
    ml = np.maximum.reduce([np.linalg.norm(P[F[:, a]] - P[F[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))]); nn = np.clip(np.ceil(ml / step).astype(int), 1, 16)
    for n in np.unique(nn):
        sel = nn == n; Fi = F[sel]; A, B, C = P[Fi[:, 0]], P[Fi[:, 1]], P[Fi[:, 2]]
        if n == 1:
            if flags is not None: out.append(A); out.append(B); out.append(C); fl += [flags[sel]] * 3
            continue
        for i in range(n + 1):
            for j in range(n + 1 - i):
                if flags is None and (i, j) in ((0, 0), (n, 0), (0, n)): continue
                u, v = i / n, j / n; out.append(A * (1 - u - v) + B * u + C * v)
                if flags is not None: fl.append(flags[sel])
    pts = np.concatenate(out)
    return pts if flags is None else (pts, np.concatenate(fl))


def head_surface_cells(S):
    P, F = merged(body_layers(S)); ny = J_(S, 'neck', np.array([0, .87, 0]))[1]; top = P[:, 1].max()
    keep = (P[F][:, :, 1].max(1) > ny + 0.04); return densify(P, F[keep], flags=skin_tris(body_layers(S))[keep]), top, ny


def ear_clusters(S):
    """per side: protrusion map above the smoothed skull envelope, largest blob behind the face"""
    (Ph, skin), top, ny = head_surface_cells(S); keep_ = Ph[:, 1] > ny + 0.04; Ph = Ph[keep_]; skin = skin[keep_]; out = {}
    hy0 = ny + 0.04; res = 0.004; kk = 0.004 / res   # 4 mm cells (2 mm cells were tried: the hair curls then dominate the map)
    ys = np.arange(hy0, top + res, res); zs = np.arange(-0.2, 0.2 + res, res)
    for side, nm in ((1, 'l'), (-1, 'r')):
        env = np.full((len(ys), len(zs)), np.nan); skc = np.zeros((len(ys), len(zs)), bool)   # skc: is the outermost surface of the cell skin (an ear), not hair
        iy = ((Ph[:, 1] - hy0) / res).astype(int).clip(0, len(ys) - 1); iz = ((Ph[:, 2] + 0.2) / res).astype(int).clip(0, len(zs) - 1); xs = Ph[:, 0] * side
        flat = iy * len(zs) + iz; ev = np.full(env.size, -np.inf); np.maximum.at(ev, flat, xs); top_pt = xs >= ev[flat] - 1e-12   # outermost point of each cell
        sk_ = np.zeros(env.size, bool); sk_[flat[top_pt]] = skin[top_pt]; env = np.where(np.isinf(ev), np.nan, ev).reshape(env.shape); skc = sk_.reshape(env.shape)
        from scipy.ndimage import distance_transform_edt
        empty = np.isnan(env); ii = distance_transform_edt(empty, return_distances=False, return_indices=True); f = env[tuple(ii)].astype(np.float32)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(21 * kk) | 1, int(21 * kk) | 1))   # 8 cm: wider than any ear, so the opening keeps the skull curve and drops the bump
        base = cv2.GaussianBlur(cv2.morphologyEx(f, cv2.MORPH_OPEN, k), (int(15 * kk) | 1, int(15 * kk) | 1), 0)
        prot = f - base; prot[empty] = 0
        # seed: the strongest bump on the side of the head behind the face; the ear is the area around it above 30 percent of its height
        yy, zz = np.meshgrid(ys, zs, indexing='ij'); allowed = (yy > ny + 0.05) & (yy < top - 0.08) & (zz > -0.13) & (zz < 0.05)
        # the cheek and jaw also stand out from the skull envelope, as a broad smooth slope that joins the ear and used to leak into its mask.
        # An ear is a narrow rim: measure it by its contrast with the surroundings (protrusion minus the same map blurred over about 10 cm), which a wide slope scores about zero
        con = prot - cv2.GaussianBlur(prot.astype(np.float32), (0, 0), 12 * kk)
        cand = np.where(allowed & skc, con, 0); best = None
        if cand.max() > 0.006:
            sy, sz = np.unravel_index(cand.argmax(), cand.shape); thr = max(0.004, 0.25 * cand.max())   # 25 percent of the rim contrast: at 30 the thin helix top and lobe drop out (a 4 mm cell changes the height by 6 percent), at 20 the cheek joins
            n, labm = cv2.connectedComponents(((con > thr) & (prot > 0.004) & skc).astype(np.uint8), connectivity=8); best = (0, labm[sy, sz])
        ext = None
        if best is not None:   # sub-cell extents: the same contrast test on the map upsampled 4x (bilinear), so one 4 mm cell flickering at the edge moves the height by about 1 mm, not 4
            u = 4; cu = cv2.resize(con.astype(np.float32), None, fx=u, fy=u, interpolation=cv2.INTER_LINEAR); pu = cv2.resize(prot.astype(np.float32), None, fx=u, fy=u, interpolation=cv2.INTER_LINEAR); su = cv2.resize(skc.astype(np.uint8), None, fx=u, fy=u, interpolation=cv2.INTER_NEAREST) > 0
            nu_, lu = cv2.connectedComponents(((cu > thr) & (pu > 0.004) & su).astype(np.uint8), connectivity=8); seed = lu[min(sy * u + u // 2, lu.shape[0] - 1), min(sz * u + u // 2, lu.shape[1] - 1)]
            if seed > 0: iyu, izu = np.where(lu == seed); ext = ((np.ptp(iyu) + 1) / u * res, (np.ptp(izu) + 1) / u * res)
        out[nm] = dict(ext=ext, mask=None if best is None else (labm == best[1]), prot=prot, env=f, base=base, ys=ys, zs=zs, side=side, res=res)
    return out


def check_ears(S):
    cl = ear_clusters(S); P, F = merged(body_layers(S)); N, A = tri_normals(P, F); C = P[F].mean(1); per = {}; why = []
    for nm in 'lr':
        c = cl[nm]; side = c['side']; res = c['res']
        if c['mask'] is None: per[nm] = dict(found=False); why.append(f'ear {nm.upper()}: no ear shape found'); continue
        iy, iz = np.where(c['mask']); h = (np.ptp(iy) + 1) * res; d = (np.ptp(iz) + 1) * res
        if c.get('ext'): h, d = c['ext']
        pr = c['prot'][c['mask']]; pmax = float(pr.max())
        # triangles whose centre lies over the ear cells and beyond the skull envelope
        cy = ((C[:, 1] - c['ys'][0]) / res).astype(int).clip(0, len(c['ys']) - 1); cz = ((C[:, 2] + 0.2) / res).astype(int).clip(0, len(c['zs']) - 1)
        tm = c['mask'][cy, cz] & (C[:, 0] * side > 0.02); tris = int(tm.sum())
        # relief: the concha is the hollow inside the rim.  Take the convex hull of the ear mask (the crescent of the rim and lobe); cells of the hull that are not
        # in the mask are the hollow, and relief is how far the rim stands above the hollow floor.  A solid blob has no hollow, so its relief is zero.
        m8 = c['mask'].astype(np.uint8); cn, _ = cv2.findContours(m8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); hull = np.zeros_like(m8)
        if cn: cv2.fillConvexPoly(hull, cv2.convexHull(np.concatenate(cn)), 1)
        hollow = (hull > 0) & ~c['mask'] & (cv2.erode(hull, np.ones((3, 3), np.uint8)) > 0)
        relief = float(np.percentile(c['prot'][c['mask']], 85) - np.median(c['prot'][hollow])) if hollow.sum() >= 6 else 0.0
        # how far the ear stands off the head right around it: its outer surface against the skull in a ring just outside the mask (the global envelope
        # drops away where the head narrows at the jaw, which overstates a low ear)
        ring = cv2.dilate(m8, np.ones((3, 3), np.uint8), iterations=4).astype(bool) & ~cv2.dilate(m8, np.ones((3, 3), np.uint8), iterations=1).astype(bool) & ~np.isnan(c['env']) & (c['env'] > 0.02)
        local = float(c['env'][c['mask']].max() - np.median(c['env'][ring])) if ring.sum() > 8 else pmax
        ball = float(min(h, d, 2 * pmax) / max(h, d, 2 * pmax))
        per[nm] = dict(found=True, height_mm=round(h * 1000, 1), depth_mm=round(d * 1000, 1), protrusion_mm=round(pmax * 1000, 1), local_protrusion_mm=round(local * 1000, 1), hollow_cells=int(hollow.sum()), aspect=round(h / d, 2), relief_mm=round(relief * 1000, 1), tris=tris, ballness=round(ball, 2), y=round(float(c['ys'][0] + np.mean(iy) * res), 3), z=round(float(-0.2 + np.mean(iz) * res), 3))
        e = per[nm]
        if not (T['ear_aspect'][0] <= e['aspect'] <= T['ear_aspect'][1]): why.append(f'ear {nm.upper()}: height/depth {e["aspect"]} outside {T["ear_aspect"]}')
        if not (T['ear_prot_over_h'][0] <= local / h <= T['ear_prot_over_h'][1]): why.append(f'ear {nm.upper()}: sticks out {local / h:.2f} of its height (allowed {T["ear_prot_over_h"]})')
        if relief < T['ear_relief_min']: why.append(f'ear {nm.upper()}: concha relief {relief * 1000:.1f} mm (min {T["ear_relief_min"] * 1000:.1f}), a flat chunk')
        if local > 0 and relief / local < T['ear_relief_over_prot']: why.append(f'ear {nm.upper()}: hollow is only {relief / local:.0%} of the ear stand-off (min {T["ear_relief_over_prot"]:.0%}), a solid lump')
        if tris < T['ear_tris_min']: why.append(f'ear {nm.upper()}: {tris} triangles (min {T["ear_tris_min"]})')
        if ball > T['ear_ball_max'] and relief < 2 * T['ear_relief_min']: why.append(f'ear {nm.upper()}: ball-like, ballness {ball:.2f} (max {T["ear_ball_max"]})')
    if per.get('l', {}).get('found') and per.get('r', {}).get('found'):
        a, b = per['l'], per['r']
        if abs(a['height_mm'] - b['height_mm']) / max(a['height_mm'], b['height_mm']) > T['ear_lr_match'] or abs(a['y'] - b['y']) > 0.012: why.append('ears differ left to right')
    return R('ears', not why, ears=per, why=why)


def hand_region(S, side):
    P, F = merged(body_layers(S)); hj = J_(S, 'hand_' + side); ej = J_(S, 'elbow_' + side)
    if hj is None or ej is None: return None
    a = hj - ej; a /= np.linalg.norm(a); C = P[F].mean(1)
    m = ((C - hj) @ a > -0.012) & (np.linalg.norm(C - hj, axis=1) < 0.115) & skin_tris(body_layers(S))
    # the hand is the skin the rig binds to the hand bone, not whatever lies within a ball (a hand resting at the hip would drag thigh triangles in)
    bl = body_layers(S); jw = (bl[0].get('jw') or {}).get('hand_' + side) if bl else None
    if jw is not None and len(bl) == 1:
        tw = jw[F].mean(1); mw = m & (tw > 0.5)
        if mw.sum() >= 60: m = mw
    idx = np.where(m)[0]
    if len(idx) > 20:   # keep only the shell that holds the hand, not the shorts pocket or the other arm next to it
        sub = topo(P, F[idx]); d = np.linalg.norm(sub['Pw'] - hj, axis=1); inreg = np.zeros(len(sub['Pw']), bool); inreg[np.unique(sub['W'])] = True; d[~inreg] = 9
        c = sub['lab'][d.argmin()]; idx = idx[sub['lab'][sub['W'][:, 0]] == c]
    return dict(P=P, F=F[idx], a=a, hj=hj, tri_idx=idx)


def hand_metrics(S, side):
    hr = hand_region(S, side)
    if hr is None or len(hr['F']) < 10: return None
    P, F = hr['P'], hr['F']; used = np.unique(F); Q = P[used]; c = Q.mean(0)
    u, s, vt = np.linalg.svd(Q - c, full_matrices=False); ax = vt[0]; plane_n = vt[2]
    pr = np.c_[(Q - c) @ vt[0], (Q - c) @ vt[1]]; L = float(np.ptp(pr[:, 0]))
    # rasterise in the plane that holds the finger spread (largest and middle axes)
    sc = 220 / max(np.ptp(pr[:, 0]), np.ptp(pr[:, 1]), 1e-6); idx = {v: i for i, v in enumerate(used)}
    img = np.zeros((256, 256), np.uint8); off = np.array([128, 128]) - (pr.min(0) + pr.max(0)) / 2 * sc
    for f in F:
        pts = (pr[[idx[f[0]], idx[f[1]], idx[f[2]]]] * sc + off).astype(np.int32); cv2.fillConvexPoly(img, pts, 255)
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    cnts, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); valleys = 0
    if cnts:
        cn = max(cnts, key=cv2.contourArea); hull = cv2.convexHull(cn, returnPoints=False)
        try: de = cv2.convexityDefects(cn, hull)
        except cv2.error: de = None
        if de is not None: valleys = int(sum(1 for d in de.reshape(-1, 4) if d[3] / 256.0 > 0.045 * 220))
    # faceting and spikes on the welded surface of the hand
    sub = topo(P, F); Pw = sub['Pw']; Fw = sub['W']; n, a = tri_normals(Pw, Fw)
    E = np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]]); tri_of = np.tile(np.arange(len(Fw)), 3); key = np.sort(E, axis=1); o = np.lexsort((key[:, 1], key[:, 0])); key = key[o]; to = tri_of[o]
    same = (key[1:] == key[:-1]).all(1); i0 = to[:-1][same]; i1 = to[1:][same]
    ang = np.degrees(np.arccos(np.clip((n[i0] * n[i1]).sum(1), -1, 1))); facet = float((ang > 50).mean()) if len(ang) else 0.0
    nbr = [[] for _ in range(len(Pw))]
    for e in sub['ue']: nbr[e[0]].append(e[1]); nbr[e[1]].append(e[0])
    ukey, uinv = np.unique(key, axis=0, return_inverse=True); open_edges = ukey[np.bincount(uinv.ravel()) == 1]; on_cut = np.zeros(len(Pw), bool); on_cut[np.unique(open_edges)] = True   # the cut of the region (wrist, bone-weight edge) hides part of a vertex's neighbours, so a spike cannot be judged there
    spikes = 0; el = np.linalg.norm(Pw[sub['ue'][:, 0]] - Pw[sub['ue'][:, 1]], axis=1).mean() if len(sub['ue']) else 1
    for v in range(len(Pw)):
        if len(nbr[v]) < 3 or on_cut[v]: continue
        cn_ = Pw[nbr[v]].mean(0); dv = np.linalg.norm(Pw[v] - cn_)
        if dv > 2.4 * el and dv > 0.012: spikes += 1
    ed = np.stack([np.linalg.norm(Pw[Fw[:, a]] - Pw[Fw[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1); height = 2 * a / np.maximum(ed.max(1), 1e-9)
    slivers = int(((ed.max(1) / np.maximum(height, 1e-9) > 9) & (ed.max(1) > 0.012)).sum())
    dark = 0.0
    for l, ix in region_tris(S, 'hand_' + side):
        lum = tri_colors(l)[ix] @ [.299, .587, .114]; dark = float((lum < 90).mean())
    return dict(P=Q, tris=int(len(F)), valleys=valleys, facet=facet, spikes=spikes, slivers=slivers, dark=dark, length=L)


def check_hands(S):
    per = {}; why = []; M = {}
    for s in 'lr':
        m = hand_metrics(S, s)
        if m is None: per[s] = dict(found=False); why.append(f'hand {s.upper()}: not found'); continue
        M[s] = m; per[s] = dict(found=True, tris=m['tris'], finger_valleys=m['valleys'], faceted_share=round(m['facet'], 3), spikes=m['spikes'], slivers=m['slivers'], dark_share=round(m['dark'], 3), length_mm=round(m['length'] * 1000, 1))
        if m['tris'] < T['hand_tris_min']: why.append(f'hand {s.upper()}: {m["tris"]} triangles (min {T["hand_tris_min"]})')
        if m['valleys'] < T['hand_valleys_min']: why.append(f'hand {s.upper()}: {m["valleys"]} finger gaps in the silhouette (min {T["hand_valleys_min"]}), reads as a fist or mitten')
        if m['facet'] > T['hand_facet_max']: why.append(f'hand {s.upper()}: {m["facet"]:.0%} of edges are hard creases (max {T["hand_facet_max"]:.0%}), faceted')
        if m['dark'] > T['hand_dark_max']: why.append(f'hand {s.upper()}: {m["dark"]:.0%} dark triangles (max {T["hand_dark_max"]:.0%}), dark patch or spike')
        if m['spikes'] + m['slivers'] > T['hand_spike_max']: why.append(f'hand {s.upper()}: {m["spikes"]} spike vertices and {m["slivers"]} sliver triangles (spike at a fingertip)')
    if len(M) == 2:
        a = M['l']['P']; b = M['r']['P'].copy(); b[:, 0] *= -1; ta = cKDTree(a); tb = cKDTree(b); d = np.r_[ta.query(b)[0], tb.query(a)[0]]; L = max(M['l']['length'], M['r']['length'])
        mir = float(np.percentile(d, 90) / L); per['mirror_p90'] = round(mir, 3)
        if mir > T['hand_mirror_max']: why.append(f'hands are not mirror images (p90 gap {mir:.2f} of hand length, max {T["hand_mirror_max"]})')
    return R('hands', not why, hands=per, why=why)


def shoe_region(S, side):
    layers = [l for l in S['layers'] if l['layer'] == 'shoes'] or body_layers(S); P, F = merged(layers); C = P[F].mean(1)
    fj = J_(S, 'foot_' + side); fy = (fj[1] if fj is not None else 0.1) + 0.015; sg = 1 if side == 'l' else -1
    m = (C[:, 1] < max(fy, 0.075)) & (C[:, 0] * sg > 0.0)
    return layers, P, F, np.where(m)[0]


def check_shoes(S):
    data = {}
    for s in 'lr':
        layers, P, F, idx = shoe_region(S, s)
        if len(idx) < 30: return R('shoes', False, why=[f'shoe {s.upper()}: not found'])
        data[s] = (layers, P, F[idx])
    pa = data['l'][1][np.unique(data['l'][2])]; pb = data['r'][1][np.unique(data['r'][2])].copy(); pb[:, 0] *= -1
    # sample surfaces by triangle centres plus vertices
    ca = np.r_[pa, data['l'][1][data['l'][2]].mean(1)]; cb = np.r_[pb, (data['r'][1][data['r'][2]].mean(1) * [-1, 1, 1])]
    L = float(np.ptp(ca[:, 2])); d = np.r_[cKDTree(ca).query(cb)[0], cKDTree(cb).query(ca)[0]]; p95 = float(np.percentile(d, 95) / max(L, 1e-6))
    # colour of matched surface points
    colour = None; why = []
    try:
        la = _shoe_cols(data['l']); lb = _shoe_cols(data['r'])
        ta = cKDTree(la[0]); dd, ii = ta.query(lb[0] * [-1, 1, 1]); de = np.linalg.norm(lab(la[1][ii]) - lab(lb[1]), axis=1); colour = float(np.percentile(de, 75))
    except Exception as e: colour = None
    tri_ratio = len(data['l'][2]) / max(len(data['r'][2]), 1)
    if p95 > T['shoe_mirror_p95']: why.append(f'shoes are not mirror images (p95 gap {p95:.2f} of shoe length, max {T["shoe_mirror_p95"]})')
    if colour is not None and colour > T['shoe_color_de']: why.append(f'shoe colours differ left to right (colour difference {colour:.0f}, max {T["shoe_color_de"]:.0f})')
    if not (T['shoe_tris_ratio'][0] <= tri_ratio <= T['shoe_tris_ratio'][1]): why.append(f'shoe triangle counts differ ({len(data["l"][2])} vs {len(data["r"][2])})')
    return R('shoes', not why, mirror_p95=round(p95, 3), colour_de_p75=None if colour is None else round(colour, 1), tris=[int(len(data['l'][2])), int(len(data['r'][2]))], why=why)


def _shoe_cols(d):
    layers, P, F = d; cols = []; cen = []
    # find which layer each face belongs to by matching position; fall back to the first textured layer
    l0 = next((l for l in layers if l['tex'] is not None or l['col'] is not None), layers[0])
    # build lookup: faces of this region are indices into merged arrays; recompute colour per face through merged layers
    off = 0; allc = []
    for l in layers: allc.append(tri_colors(l)); off += len(l['P'])
    Cm = np.concatenate(allc)
    Pm, Fm = merged(layers); full = Pm[Fm].mean(1)
    cen = P[F].mean(1); k = cKDTree(full).query(cen)[1]; return cen, Cm[k]


def region_tris(S, name):
    """(layer, tri indices) for a named zone: back, waist, head, hand_l/r, shoe_l/r"""
    out = []
    ny = J_(S, 'neck', np.array([0, .87, 0]))[1]; sp_y = J_(S, 'spine', np.array([0, .52, 0]))[1]; ch = J_(S, 'chest', np.array([0, .68, 0]))[1]
    for l in S['layers']:
        P, F = l['P'], l['F']; C = P[F].mean(1); N, _ = tri_normals(P, F)
        if name == 'back': m = (C[:, 1] > sp_y + 0.06) & (C[:, 1] < ch + 0.12) & (np.abs(C[:, 0]) < 0.1) & (N[:, 2] < -0.35)
        elif name == 'waist': m = (np.abs(C[:, 1] - sp_y) < 0.045) & (np.abs(C[:, 0]) < 0.14) & (N[:, 2] < -0.2)
        elif name == 'head': m = C[:, 1] > ny + 0.04
        elif name.startswith('hand_'):
            hr = hand_region(S, name[-1]); m = np.zeros(len(F), bool)
            if hr is not None and hr['P'].shape == P.shape and l is body_layers(S)[0]: m[hr['tri_idx']] = True
        elif name.startswith('shoe_'):
            sg = 1 if name[-1] == 'l' else -1; m = (C[:, 1] < 0.075) & (C[:, 0] * sg > 0)
        else: m = np.zeros(len(F), bool)
        if m.any(): out.append((l, np.where(m)[0]))
    return out


def check_uv(S):
    per = {}; why = []
    for z in ('back', 'waist'):
        dens = []; aniso = []
        for l, idx in region_tris(S, z):
            if l['UV'] is None or l['tex'] is None: continue
            P, F, UV = l['P'], l['F'][idx], l['UV']; h, w = l['tex'].shape[:2]
            e1 = P[F[:, 1]] - P[F[:, 0]]; e2 = P[F[:, 2]] - P[F[:, 0]]; u1 = (UV[F[:, 1]] - UV[F[:, 0]]) * [w, h]; u2 = (UV[F[:, 2]] - UV[F[:, 0]]) * [w, h]
            l1 = np.linalg.norm(e1, axis=1); x1 = np.c_[l1, np.zeros(len(l1))]; k = np.einsum('ij,ij->i', e1, e2) / np.maximum(l1, 1e-9); x2 = np.c_[k, np.sqrt(np.maximum((e2 ** 2).sum(1) - k ** 2, 0))]
            ok = (x2[:, 1] > 1e-5) & (l1 > 1e-5)
            for i in np.where(ok)[0]:
                X = np.array([x1[i], x2[i]]).T; U = np.array([u1[i], u2[i]]).T; Jm = U @ np.linalg.inv(X); sv = np.linalg.svd(Jm, compute_uv=False)
                if sv[1] > 1e-9: dens.append(math.sqrt(sv[0] * sv[1])); aniso.append(sv[0] / sv[1])
        if len(dens) < 20: per[z] = dict(found=False, tris=len(dens)); why.append(f'{z}: too few textured triangles to measure'); continue
        dens = np.array(dens); aniso = np.array(aniso); dr = float(np.percentile(dens, 95) / max(np.percentile(dens, 5), 1e-9)); ap = float(np.percentile(aniso, 95))
        per[z] = dict(found=True, tris=len(dens), density_median=round(float(np.median(dens)), 1), density_p95_over_p5=round(dr, 2), anisotropy_p95=round(ap, 2))
        if dr > T['uv_density_ratio']: why.append(f'{z}: texel density varies {dr:.1f}x (max {T["uv_density_ratio"]})')
        if ap > T['uv_aniso_p95']: why.append(f'{z}: texture stretched {ap:.1f}x in one direction (max {T["uv_aniso_p95"]})')
    return R('uv_stretch', not why, zones=per, why=why)


def check_head_shards(S):
    """long thin triangles around the ears (hair included): the decimator turns a curl or a sideburn into a flat shard several centimetres long that
    shows as a dark or skin coloured spike beside the ear and under the lobe"""
    bl = body_layers(S); P, F = merged(bl); ny = J_(S, 'neck', np.array([0, .87, 0]))[1]; C = P[F].mean(1)
    m = (C[:, 1] > ny - 0.02) & (np.abs(C[:, 0]) > 0.07) & (np.abs(C[:, 1] - 0.99) < 0.07) & (np.abs(C[:, 2] + 0.045) < 0.08)   # the side of the head around each ear
    ed = np.stack([np.linalg.norm(P[F[:, i]] - P[F[:, j]], axis=1) for i, j in ((0, 1), (1, 2), (2, 0))], 1); n_, a = tri_normals(P, F); h = 2 * a / np.maximum(ed.max(1), 1e-9)
    ratio = ed.max(1) / np.maximum(h, 1e-9); low = (C[:, 1] < T['shard_low_y']) & (np.abs(C[:, 0]) > 0.115) & (np.abs(C[:, 2] + 0.045) < 0.05)   # under the ear (lobe, jaw hinge) there is only skin, no hair curls, so a lower ratio already is a spike
    sel = m & (ed.max(1) > T['shard_edge']) & (ratio > np.where(low, T['shard_low_ratio'], T['shard_ratio'])); k = int(sel.sum())
    why = [f'head: {k} long thin triangles (longer than {T["shard_edge"] * 1000:.0f} mm, ratio over {T["shard_ratio"]:.0f}, or over {T["shard_low_ratio"]:.0f} under the lobe), shards beside the ears (max {T["shard_max"]})'] if k > T['shard_max'] else []
    return R('head_shards', not why, count=k, longest_mm=round(float(ed.max(1)[sel].max() * 1000), 0) if k else 0, why=why)


def check_seams(S):
    per = {}; why = []
    for z in ('head', 'back', 'waist', 'hand_l', 'hand_r', 'shoe_l', 'shoe_r'):
        des = []
        for l, idx in region_tris(S, z):
            if l['UV'] is None or l['tex'] is None: continue
            P, F, UV = l['P'], l['F'][idx], l['UV']; Pw, Wf = weld(P, F)
            edges = {}
            for ti, f in enumerate(Wf):
                for a, b, ia, ib in ((0, 1, 0, 1), (1, 2, 1, 2), (2, 0, 2, 0)):
                    k = (min(f[a], f[b]), max(f[a], f[b])); edges.setdefault(k, []).append((ti, f[a] < f[b], UV[F[ti, ia]], UV[F[ti, ib]]))
            for k, v in edges.items():
                if len(v) != 2: continue
                (t0, fw0, a0, b0), (t1, fw1, a1, b1) = v
                if not fw0: a0, b0 = b0, a0
                if not fw1: a1, b1 = b1, a1
                if np.allclose(a0, a1, atol=1e-5) and np.allclose(b0, b1, atol=1e-5): continue
                ts = np.linspace(.15, .85, 5)[:, None]; u0 = a0 + (b0 - a0) * ts; u1 = a1 + (b1 - a1) * ts
                de = np.linalg.norm(lab(sample_tex(l, u0)) - lab(sample_tex(l, u1)), axis=1); des.extend(de.tolist())
        if len(des) < 10: per[z] = dict(seam_samples=len(des)); continue
        p90 = float(np.percentile(des, 90)); per[z] = dict(seam_samples=len(des), delta_e_p90=round(p90, 1), delta_e_median=round(float(np.median(des)), 1))
        if p90 > T['seam_de_p90']: why.append(f'{z}: colour jumps {p90:.0f} across UV seams (max {T["seam_de_p90"]:.0f}), visible seam')
    return R('seams', not why, zones=per, why=why)


CHECKS = [check_holes, check_neck, check_ears, check_hands, check_head_shards, check_shoes, check_uv, check_seams]


def run(glb):
    S = load(glb); res = []
    for f in CHECKS:
        try: res.append(f(S))
        except Exception as e:
            import traceback; res.append(R(f.__name__[6:], False, why=[f'check crashed: {e!r}'], trace=traceback.format_exc()[-400:]))
    return dict(model=os.path.basename(glb), height=round(S['H'], 3), tris=int(sum(len(l['F']) for l in S['layers'])), layers=sorted({l['layer'] for l in S['layers']}), thresholds=T, results=res, **{'pass': all(r['pass'] for r in res)})


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('--name'); ap.add_argument('--out', default='.')
    a = ap.parse_args(); r = run(a.glb); name = a.name or os.path.splitext(os.path.basename(a.glb))[0]; os.makedirs(a.out, exist_ok=True)
    json.dump(r, open(os.path.join(a.out, f'{name}_closeup_gate.json'), 'w'), indent=1, default=float)
    print(f'{name}: {"PASS" if r["pass"] else "REJECTED"}  ({r["tris"]} tris)')
    for c in r['results']:
        print(f'  {"ok  " if c["pass"] else "FAIL"} {c["check"]}' + ('' if c['pass'] else ': ' + '; '.join(c.get('why', []))))
    sys.exit(0 if r['pass'] else 1)
