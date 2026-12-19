"""ModelForge species materials kit (Master Animal Asset Library, lane 5: species textures and style modes).

Builds species-correct surfaces for a finished, rigged animal, all computed here (no photo or third-party pixels):
  fur      hair strands combed along the body (back to tail, down the legs, along the tail), clumps, undercoat at the
           roots, lighter or banded tips, manes and ruffs, whisker pores, wet nose leather, bare foot pads
  scales   individual scales (pebbly or overlapping), larger keeled scutes along the back, belly plates in rows,
           armoured osteoderm rows, skin folds between joints
  leathery elephant / rhino / hippo / dinosaur skin: crack network, deep creases ringing the limbs and neck, big folds
           where the legs meet the body, pores
  feathers overlapping feather rows that point down the body, shafts and barbs, smaller feathers on the head, long
           flight feathers on the wings
  aquatic  smooth wet skin (dolphin, whale, seal), fish scales with a sheen, shark denticles, translucent fins
  shell    insect / crab chitin: hard glossy plates with grooves at the joints, fine pits
  amphibian moist smooth skin, warts, a glossy wet look
  soft     octopus / squid / snail / worm: moist skin with small bumps and translucency

For each texel of the body texture the kit knows its 3D point, normal, body region (from the Rig it skeleton's skin
weights) and the way the coat or scales run. Patterns are made in 3D on the animal, so they cross texture seams
without breaks and keep one real-world size all over. The result is a full PBR set: albedo, normal, roughness,
metallic, ambient occlusion, height, opacity, subsurface (thickness) and, for fur, a fur length and a comb direction
map (used by the cinematic shell fur in the Workbench).
"""
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

f32 = np.float32
ss = lambda e0, e1, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - e0) / (e1 - e0), 0, 1)).astype(f32)
unit = lambda a: (a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)).astype(f32)
REGIONS = ['head', 'neck', 'body', 'legs', 'feet', 'tail', 'wings', 'fins']


def hexrgb(h):
    h = str(h).lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], f32)


def srgb2lin(c): c = np.asarray(c, f32); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(f32)
def lin2srgb(c): c = np.clip(np.asarray(c, f32), 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055).astype(f32)


# ---------------------------------------------------------------- noise (3D, hashed, chunk friendly)
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64).astype(np.uint64) * np.uint64(73856093)) ^ (iy.astype(np.int64).astype(np.uint64) * np.uint64(19349663)) \
        ^ (iz.astype(np.int64).astype(np.uint64) * np.uint64(83492791)) ^ np.uint64((seed * 2654435761) & 0xffffffff)
    h ^= h >> np.uint64(15); h *= np.uint64(0x2c1b3c6d); h ^= h >> np.uint64(12); h *= np.uint64(0x297a2d39); h ^= h >> np.uint64(15)
    return ((h & np.uint64(0xffffff)).astype(f32) / f32(16777216))


def vnoise(Q, f, seed=0):
    """smooth value noise in [0,1] at f cells per metre"""
    q = Q.astype(np.float64) * f; i = np.floor(q); t = (q - i).astype(f32); t = t * t * (3 - 2 * t); i = i.astype(np.int64); out = np.zeros(len(Q), f32)
    for dx in (0, 1):
        wx = t[:, 0] if dx else 1 - t[:, 0]
        for dy in (0, 1):
            wy = t[:, 1] if dy else 1 - t[:, 1]
            for dz in (0, 1):
                wz = t[:, 2] if dz else 1 - t[:, 2]
                out += wx * wy * wz * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def fbm(Q, f, seed=0, oct=4):
    s = np.zeros(len(Q), f32); a = 1.; tot = 0.
    for o in range(oct): s += f32(a) * vnoise(Q, f * 2 ** o, seed + 17 * o); tot += a; a *= .5
    return s / f32(tot)


def voronoi(Q, size, seed=0):
    """jittered-grid cells of about `size` metres: F1, F2 (in cell units), the nearest cell's seed point (metres)
    and a random number per cell"""
    q = Q.astype(np.float64) / size; i = np.floor(q).astype(np.int64); n = len(Q)
    d1 = np.full(n, 9., f32); d2 = np.full(n, 9., f32); sp = np.zeros((n, 3), np.float64); cid = np.zeros(n, f32)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            for oz in (-1, 0, 1):
                cx, cy, cz = i[:, 0] + ox, i[:, 1] + oy, i[:, 2] + oz
                p = np.c_[cx + _hash(cx, cy, cz, seed), cy + _hash(cx, cy, cz, seed + 1), cz + _hash(cx, cy, cz, seed + 2)]
                d = ((q - p) ** 2).sum(1).astype(f32)
                c1 = d < d1; c2 = ~c1 & (d < d2)
                d2 = np.where(c1, d1, np.where(c2, d, d2)); d1 = np.where(c1, d, d1)
                sp[c1] = p[c1]; cid = np.where(c1, _hash(cx, cy, cz, seed + 3), cid)
    return np.sqrt(d1), np.sqrt(d2), (sp * size), cid


def lic(Q, flow, L, fn, n=7):
    """line integral of fn along the flow: streaks that run with the hair / barbs"""
    acc = np.zeros(len(Q), f32); tot = 0.
    for t in np.linspace(-1, 1, n):
        w = 1 - .6 * abs(t); acc += f32(w) * fn(Q + flow * f32(t * L)); tot += w
    return acc / f32(tot)


# ---------------------------------------------------------------- the animal
def bone_region(name):
    n = str(name or '').lower()
    if n.startswith('wing') or 'wing' in n: return 'wings'
    if 'fin' in n or 'fluke' in n: return 'fins'
    if n.startswith('tail'): return 'tail'
    if n.startswith(('head', 'jaw', 'skull', 'snout', 'ear', 'trunk', 'eye')): return 'head'
    if n.startswith('neck'): return 'neck'
    if any(k in n for k in ('ankle', 'foot', 'paw', 'toe', 'hoof', 'hand', 'claw')): return 'feet'
    if n.startswith(('leg', 'arm', 'thigh', 'shin', 'knee', 'elbow', 'shoulder')): return 'legs'
    return 'body'


class Body:
    """the 'body' mesh of a finished animal GLB: points, skin regions, forward axis, comb direction per vertex"""

    def __init__(self, g, mat_name='body'):
        self.g = g; J = g.J
        self.mi, self.mat = g.material(mat_name)
        if self.mi is None:   # older kit animals call it 'skin'
            self.mi, self.mat = g.material('skin')
        assert self.mi is not None, 'no body material'
        prim = g.prims(self.mi)[0]; self.prim = prim; at = prim['attributes']
        self.V = g.acc(at['POSITION']).astype(f32); self.VN = unit(g.acc(at['NORMAL']).astype(f32))
        self.UV = g.acc(at['TEXCOORD_0']).astype(np.float64); self.F = g.acc(prim['indices']).reshape(-1, 3).astype(np.int64)
        self.size = np.ptp(self.V, 0); nv = len(self.V)
        # skeleton
        self.bones = []; skin = None
        for nd in J['nodes']:
            if nd.get('mesh') is not None and prim in J['meshes'][nd['mesh']]['primitives'] and 'skin' in nd: skin = J['skins'][nd['skin']]; break
        share = np.zeros((nv, len(REGIONS)), f32)
        self.up = np.array([0, 1, 0], f32)
        if skin is not None and 'JOINTS_0' in at:
            ibm = g.acc(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
            pos = np.array([np.linalg.inv(m)[:3, 3] for m in ibm], f32)
            names = [J['nodes'][j].get('name', '') for j in skin['joints']]
            parent = [-1] * len(names); jl = list(skin['joints'])
            for k, j in enumerate(jl):
                for c in J['nodes'][j].get('children', []):
                    if c in jl: parent[jl.index(c)] = k
            reg = [bone_region(n) for n in names]
            self.bones = [dict(name=n, pos=pos[k], parent=parent[k], region=reg[k]) for k, n in enumerate(names)]
            Jt = g.acc(at['JOINTS_0']).astype(np.int64); Wt = g.acc(at['WEIGHTS_0']).astype(f32)
            for c in range(4):
                for k in range(len(names)): share[Jt[:, c] == k, REGIONS.index(reg[k])] += Wt[Jt[:, c] == k, c]
            self.Jt, self.Wt = Jt, Wt
            bi = {n.lower(): k for k, n in enumerate(names)}
            head = next((bi[x] for x in ('head', 'skull') if x in bi), None); hips = next((bi[x] for x in ('hips', 'pelvis', 'body', 'root') if x in bi), None)
            if head is not None:
                a = pos[hips] if hips is not None else self.V.mean(0); f = pos[head] - a; f[1] = 0
                self.fwd = unit(f) if np.linalg.norm(f) > 1e-6 else np.array([0, 0, 1], f32)
            else: self.fwd = np.array([0, 0, 1], f32)
            # comb direction per bone: body chain lies back, away from the head; limbs, tail, wings run to their tips
            child = {}
            for k, p in enumerate(parent):
                if p >= 0 and (p not in child or reg[k] == reg[p]): child[p] = k
            D = np.zeros((len(names), 3), f32)
            for k in range(len(names)):
                if reg[k] in ('body', 'neck', 'head'): D[k] = -self.fwd
                else:
                    d = pos[child[k]] - pos[k] if k in child else (pos[k] - pos[parent[k]] if parent[k] >= 0 else -self.fwd)
                    D[k] = unit(d[None])[0]
                    if reg[k] == 'wings': D[k] = unit((.55 * D[k] - .85 * self.fwd)[None])[0]
            flow = np.zeros((nv, 3), f32)
            for c in range(4): flow += Wt[:, c:c + 1] * D[Jt[:, c]]
        else:
            ax = int(np.argmax(self.size[[0, 2]])) * 2; self.fwd = np.eye(3, dtype=f32)[ax]
            t = (self.V[:, ax] - self.V[:, ax].min()) / (self.size[ax] + 1e-9)
            share[:, REGIONS.index('head')] = ss(.8, .9, t); share[:, REGIONS.index('tail')] = ss(.22, .1, t)
            low = ss(.45, .3, (self.V[:, 1] - self.V[:, 1].min()) / (self.size[1] + 1e-9)) * (1 - share[:, 0] - share[:, 5])
            share[:, REGIONS.index('legs')] = low; share[:, REGIONS.index('body')] = np.clip(1 - share.sum(1), 0, 1)
            flow = np.tile(-self.fwd, (nv, 1)); flow[low > .5] = -self.up
            self.Jt = self.Wt = None
        s = share.sum(1, keepdims=True); share = np.where(s > 1e-6, share / np.maximum(s, 1e-6), 0); share[s[:, 0] <= 1e-6, REGIONS.index('body')] = 1
        self.share = share
        self.side = unit(np.cross(self.up, self.fwd)[None])[0]
        # smooth the comb direction over neighbouring points (no sudden flips at bone borders)
        sub = np.random.default_rng(1).choice(nv, min(nv, 40000), replace=False); tr = cKDTree(self.V[sub])
        _, nb = tr.query(self.V[sub], k=24); fs = flow[sub]
        for _ in range(3): fs = fs[nb].mean(1)
        _, near = tr.query(self.V, k=1); self.flow_v = fs[near]
        # eyes (for masks around the eyes) and the snout tip
        self.eyes = None
        ei, _ = g.material('eyes')
        if ei is not None:
            ep = g.prims(ei)
            if ep: E = g.acc(ep[0]['attributes']['POSITION']).astype(f32); self.eyes = E
        hv = self.V[share[:, 0] > .5]
        self.snout = hv[np.argmax(hv @ self.fwd)] if len(hv) else self.V[np.argmax(self.V @ self.fwd)]
        head_b = next((b for b in self.bones if b['name'].lower() == 'head'), None)
        self.headpos = head_b['pos'] if head_b else (hv.mean(0) if len(hv) else self.snout)
        # broad cavities (armpits, between the legs, skin folds): concavity at three sizes
        tri = self.F; nbs = [[] for _ in range(nv)]
        A = np.zeros(nv, f32); cnt = np.zeros(nv, f32); M = np.zeros((nv, 3), f32)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            np.add.at(M, tri[:, a], self.V[tri[:, b]]); np.add.at(cnt, tri[:, a], 1)
        lap = M / np.maximum(cnt[:, None], 1) - self.V
        conc = (lap * self.VN).sum(1)
        e = np.median(np.linalg.norm(self.V[tri[:, 0]] - self.V[tri[:, 1]], axis=1))
        c = conc / (e + 1e-9); ao = np.zeros(nv, f32)
        _, nb2 = cKDTree(self.V).query(self.V, k=16)
        for it in range(3):
            c = c[nb2].mean(1); ao += np.clip(c * (6 + 4 * it), 0, 1) / 3
        self.ao_v = np.clip(1 - .75 * ao, .2, 1).astype(f32)


class Texels:
    """every texel of the body texture at a chosen size: its 3D point, normal, regions, comb direction, metres/texel"""

    def __init__(self, body, W, H):
        self.W, self.H = W, H; V, F, UV = body.V, body.F, body.UV
        px = np.c_[UV[:, 0] * W - .5, UV[:, 1] * H - .5]
        tp = px[F]; lo = np.floor(tp.min(1)).astype(int); hi = np.ceil(tp.max(1)).astype(int)
        fid = -np.ones((H, W), np.int64); bary = np.zeros((H, W, 3), f32)
        nx = hi[:, 0] - lo[:, 0] + 1; ny = hi[:, 1] - lo[:, 1] + 1; cnt = nx * ny
        step = max(2000, int(6e6 / max(1, cnt.mean())))
        for s in range(0, len(F), step):
            e = min(s + step, len(F)); c = cnt[s:e]; fi = np.repeat(np.arange(s, e), c)
            k = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c); xx = lo[fi, 0] + k % nx[fi]; yy = lo[fi, 1] + k // nx[fi]
            a, b_, cc = tp[fi, 0], tp[fi, 1], tp[fi, 2]; v0 = b_ - a; v1 = cc - a; v2 = np.c_[xx, yy] - a
            d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
            den = d00 * d11 - d01 * d01; den[np.abs(den) < 1e-12] = 1e-12
            l1 = (d11 * d20 - d01 * d21) / den; l2 = (d00 * d21 - d01 * d20) / den; l0 = 1 - l1 - l2
            ok = (l0 > -.02) & (l1 > -.02) & (l2 > -.02) & (xx >= 0) & (yy >= 0) & (xx < W) & (yy < H)
            fid[yy[ok], xx[ok]] = fi[ok]; bary[yy[ok], xx[ok]] = np.c_[l0, l1, l2][ok]
        self.cov = fid >= 0; self.ty, self.tx = np.nonzero(self.cov); tf = fid[self.ty, self.tx]; tb = bary[self.ty, self.tx]
        self.tf = tf
        interp = lambda A: (A[F[tf]] * tb[:, :, None]).sum(1).astype(f32)
        self.P = interp(V); self.N = unit(interp(body.VN)); self.R = interp(body.share); self.ao = interp(body.ao_v[:, None])[:, 0]
        fl = interp(body.flow_v); fl -= self.N * (fl * self.N).sum(1, keepdims=True); self.flow = unit(fl)
        e1, e2 = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; d1, d2 = tp[:, 1] - tp[:, 0], tp[:, 2] - tp[:, 0]
        det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det[np.abs(det) < 1e-9] = 1e-9
        dPdc = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; dPdr = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
        lu = np.linalg.norm(dPdc, axis=1); lv = np.linalg.norm(dPdr, axis=1)
        self.texel = float(np.median(np.sqrt(lu[tf] * lv[tf])))
        self.dPdc = dPdc[tf].astype(f32); self.dPdr = dPdr[tf].astype(f32)
        self.lu = np.clip(lu[tf], .25 * self.texel, 8 * self.texel).astype(f32); self.lv = np.clip(lv[tf], .25 * self.texel, 8 * self.texel).astype(f32)
        # inside one UV island (slopes taken across two islands are meaningless)
        import trimesh
        lab = trimesh.graph.connected_component_labels(trimesh.Trimesh(V, F, process=False).face_adjacency, node_count=len(F))
        isl = np.full((H, W), -1); isl[self.ty, self.tx] = lab[tf]
        edge = np.zeros((H, W), bool)
        for sh in ((0, 1), (1, 0), (0, -1), (-1, 0)): edge |= np.roll(isl, sh, (0, 1)) != isl
        self.inner = ndimage.distance_transform_edt(~edge) > 1.5
        _, (self.iy, self.ix) = ndimage.distance_transform_edt(~self.cov, return_indices=True)

    def reg(self, name): return self.R[:, REGIONS.index(name)]

    def image(self, vals, fill=0.):
        """per-texel values -> a full image (gaps filled from the nearest texel, so mipmaps do not bleed black)"""
        vals = np.asarray(vals, f32); shp = (self.H, self.W) + vals.shape[1:]
        im = np.full(shp, fill, f32); im[self.ty, self.tx] = vals; return im[self.iy, self.ix]

    def normal_map(self, h, strength=1.):
        """height in metres per texel -> tangent-space normal map (x along +u, y along -v, as skin_detail.py)"""
        himg = self.image(h); himg = ndimage.gaussian_filter(himg, .5)
        lu = self.image(self.lu, self.texel); lv = self.image(self.lv, self.texel)
        gr, gc = np.gradient(himg)
        _, (jy, jx) = ndimage.distance_transform_edt(~self.inner, return_indices=True)
        gr = gr[jy, jx]; gc = gc[jy, jx]
        sx = np.clip(strength * gc / lu, -3, 3); sy = np.clip(strength * gr / lv, -3, 3)
        nm = np.dstack([-sx, sy, np.ones_like(sx)]); nm /= np.linalg.norm(nm, axis=2, keepdims=True); return nm


# ---------------------------------------------------------------- body masks shared by the families
def masks(tx, body, P, N, R, prof):
    """belly / back / snout / pads / around the eyes, 0..1 per point"""
    head, neck, bod, legs, feet, tail = (R[:, REGIONS.index(k)] for k in ('head', 'neck', 'body', 'legs', 'feet', 'tail'))
    ny = N[:, 1]
    belly = (bod + neck + .5 * tail) * ss(.05, -.55, ny)
    throat = (neck + head) * ss(-.05, -.6, ny) * ss(-.2, .3, (P - body.headpos) @ body.fwd / (np.linalg.norm(body.snout - body.headpos) + 1e-6))
    hl = np.linalg.norm(body.snout - body.headpos) + 1e-6
    along = (P - body.headpos) @ body.fwd / hl                     # 0 at the head bone, 1 at the snout tip
    snout = head * ss(.55, .85, along)
    nose = head * ss(.86, .97, along) * ss(-.2, .4, N @ body.fwd)  # the very tip, facing forward: nose leather / rhinarium
    pads = feet * ss(-.35, -.8, ny)
    eye = np.zeros(len(P), f32)
    if body.eyes is not None and len(body.eyes):
        E = body.eyes; c = E.mean(0); sidek = (E - c) @ body.side
        for sgn in (-1, 1):
            sel = E[sidek * sgn > 0]
            if len(sel): ec = sel.mean(0); r = max(np.ptp(sel, 0).max(), .01); eye = np.maximum(eye, ss(2.2 * r, .9 * r, np.linalg.norm(P - ec, axis=1)))
    return dict(belly=np.clip(belly + throat, 0, 1), back=np.clip((bod + neck) * (1 - ss(.05, -.55, ny)), 0, 1), snout=snout, nose=nose,
                pads=pads, eye=eye, along=along, head=head, neck=neck, body=bod, legs=legs, feet=feet, tail=tail,
                wings=R[:, REGIONS.index('wings')], fins=R[:, REGIONS.index('fins')], ny=ny)


# ---------------------------------------------------------------- surface families
# each returns per-point: h (height, metres), cav (albedo multiplier), tip (0..1 share of tip colour), rough, metal, sss,
# opacity, sheen, coat (clear coat), furlen (metres)
def _out(n):
    return dict(h=np.zeros(n, f32), cav=np.ones(n, f32), tip=np.zeros(n, f32), rough=np.full(n, .8, f32), metal=np.zeros(n, f32),
                sss=np.zeros(n, f32), opacity=np.ones(n, f32), sheen=np.zeros(n, f32), coat=np.zeros(n, f32), furlen=np.zeros(n, f32))


def fam_fur(P, N, FL, M, prof, texel, seed):
    o = _out(len(P)); L = prof.get('len_mm', 20) / 1000.
    # coat length per point: shorter on the face, legs and feet, longer on the back, mane / ruff zones longer still
    ln = L * np.clip(1 - .8 * M['snout'] - .4 * M['head'] * (1 - M['snout']) - .35 * M['legs'] - .6 * M['feet'] + .15 * M['back'], .08, None)
    for z in prof.get('mane', []):
        zone = M.get(z.get('zone', 'neck'), 0)
        if z.get('zone') == 'neck': zone = np.clip(M['neck'] + M['head'] * ss(.2, -.3, M['along']), 0, 1)
        if z.get('zone') == 'chin': zone = M['head'] * ss(.2, .6, M['along']) * ss(-.1, -.6, M['ny'])
        if z.get('zone') == 'shoulders': zone = np.clip(M['back'] * ss(.3, .7, M['neck'] + .5 * M['legs']), 0, 1)
        if z.get('zone') == 'belly': zone = M['belly']
        ln = ln + zone * (z.get('len_mm', 120) / 1000. - ln)
    ln = np.clip(ln, .002, None) * (1 - .9 * M['nose']) * (1 - .9 * M['pads']) * (1 - .7 * M['eye'])
    hw = max(prof.get('hair_mm', .5) / 1000., 1.6 * texel)            # strand width the texture can hold
    strand = lambda Q: vnoise(Q, 1 / hw, seed)
    Ls = np.clip(np.minimum(ln * .4, 9 * hw), 3 * hw, None)           # visible strand run: samples stay ~1 strand width apart
    s = np.zeros(len(P), f32)
    bands = np.digitize(Ls, np.quantile(Ls, [.25, .5, .75]))
    for bnd in range(4):
        m = bands == bnd
        if m.any(): s[m] = lic(P[m], FL[m], float(np.median(Ls[m])), strand, 13)
    s = np.clip((s - .5) * 3.0 + .5, 0, 1)
    cl = max(.5 * float(np.median(ln)), 5 * hw)                        # clumps: locks of hair a few strands wide
    clump = lic(P, FL, cl * 1.2, lambda Q: vnoise(Q, 1 / cl, seed + 5), 7)
    clump = np.clip((clump - .5) * 2.4 + .5, 0, 1); ck = prof.get('clump', .5)
    longc = ss(.002, .03, ln)                                          # how much the coat is long, shaggy fur (0 = short sleek coat)
    hgt = (1 - ck * longc) * s + ck * longc * (.45 * s + .55 * clump)
    amp = np.clip(ln * .08, .25e-3, 2.5e-3)                            # relief of the strands, not the coat's length
    o['h'] = (hgt * amp * prof.get('depth', 1)).astype(f32)
    under = prof.get('undercoat', .62); con = .35 + .65 * longc       # short coats: gentle strand contrast
    o['cav'] = (1 - con * (1 - under) * (1 - (.35 + .65 * hgt))).astype(f32)
    o['tip'] = (prof.get('tip', 0) * longc * ss(.55, .95, hgt)).astype(f32)
    o['rough'] = (prof.get('rough', .78) + .1 * (1 - s)).astype(f32)
    o['sheen'] = np.full(len(P), prof.get('sheen', .6), f32) * (1 - M['nose']) * (1 - M['pads'])
    o['furlen'] = ln.astype(f32) * (1 - M['eye'])
    # nose leather: pebbled, darker, damp and glossy; foot pads: bare pebbled skin
    peb = voronoi(P, max(1.2e-3, 2.5 * texel), seed + 9)[0]
    for k, rough in (('nose', .35), ('pads', .7)):
        m = M[k]; o['h'] = o['h'] * (1 - m) + m * (.4e-3 * ss(0, .6, peb)); o['cav'] = o['cav'] * (1 - m) + m * (.85 + .15 * ss(.1, .7, peb))
        o['rough'] = o['rough'] * (1 - m) + m * rough; o['coat'] = np.maximum(o['coat'], m * (.6 if k == 'nose' else 0))
    if prof.get('whiskers'):   # whisker pores: small dark dots in rows on the muzzle sides
        wz = M['head'] * ss(.6, .78, M['along']) * ss(.95, .8, M['along']) * ss(.2, .5, np.abs(N[:, 0] if True else 0))
        d1, _, _, cid = voronoi(P, max(2.5e-3, 4 * texel), seed + 11)
        o['cav'] *= 1 - .5 * wz * ss(.35, .15, d1) * (cid > .45)
    o['sss'] = (.15 + .5 * M['nose'] + .35 * (1 - ss(0, 1, ln / .004))).astype(f32) * prof.get('sss', .3)
    return o


def fam_scales(P, N, FL, M, prof, texel, seed, fwd, side):
    o = _out(len(P)); sz = max(prof.get('size_mm', 6) / 1000., 3.5 * texel)
    # back: larger keeled scutes; belly: wide plates in rows across the body (snakes, crocodiles); elsewhere pebbly
    d1, d2, sp, cid = voronoi(P, sz, seed)
    edge = d2 - d1; scale_h = ss(0, .35, edge)
    if prof.get('shingle'):            # overlapping scales (snakes, lizards): each scale rises toward its free edge
        ramp = np.clip(((P - sp) * FL).sum(1) / sz + .5, 0, 1); scale_h = scale_h * (.35 + .65 * ramp)
    big = M['back'] * ss(.3, .8, M['ny']) * prof.get('scutes', .6)
    if big.any():
        b1, b2, bsp, bid = voronoi(P, sz * prof.get('scute_x', 2.6), seed + 3)
        bh = ss(0, .3, b2 - b1) * (.6 + .4 * bid)
        if prof.get('keel'): bh = bh + .6 * ss(.35, 0, np.abs(((P - bsp) @ side)) / (sz * 2.6)) * ss(.6, .1, b1)
        if prof.get('osteoderms'):     # crocodilian armour: rows of raised plates along the back
            row = np.abs(np.sin(np.pi * (P @ side) / (sz * 3.2))) ** .5
            bh = bh * (.6 + .6 * row)
        scale_h = scale_h * (1 - big) + bh * big
    if prof.get('belly_plates', False):
        Qb = np.c_[P @ fwd / .45, P @ side / 3.5, P[:, 1] / 3.5]
        p1, p2, _, pid = voronoi(Qb, sz * 1.4, seed + 7)
        ph = ss(0, .25, p2 - p1) * (.8 + .2 * pid); bm = M['belly']
        scale_h = scale_h * (1 - bm) + ph * bm
    wr = _wrinkles(P, N, FL, M, sz, seed) * prof.get('wrinkle', .5)
    o['h'] = (scale_h * .35 * sz - wr * .25 * sz) * prof.get('depth', 1)
    o['cav'] = (.8 + .2 * scale_h) * (1 - .2 * np.clip(wr, 0, 1)) * (.94 + .12 * cid)
    o['rough'] = (prof.get('rough', .6) + .15 * (1 - scale_h)).astype(f32)
    o['coat'] = np.full(len(P), prof.get('gloss', 0.), f32)
    o['sss'] = np.full(len(P), prof.get('sss', .1), f32)
    return o


def _wrinkles(P, N, FL, M, sz, seed):
    """creases ringing the neck, tail, body and legs (across each part's long axis), stronger under the belly and at
    the joints, broken up by noise into patches"""
    lam = 7 * sz; warp = fbm(P, 1 / (40 * sz), seed + 5, 3) - .5
    AX = FL - N * (FL * N).sum(1, keepdims=True); AX = unit(AX)
    ph = 2 * np.pi * ((P * AX).sum(1) / lam + 3 * warp)
    wr = 1 - np.abs(np.sin(ph)) ** .35
    patch = ss(.35, .7, fbm(P, 1 / (60 * sz), seed + 9, 3))
    return np.clip(wr * (.45 + .55 * patch + .4 * M['belly'] + .4 * M['legs'] + .3 * M['neck']), 0, 1.4)


def fam_leathery(P, N, FL, M, prof, texel, seed, fwd, side):
    o = _out(len(P)); sz = max(prof.get('crack_mm', 6) / 1000., 3 * texel)
    d1, d2, sp, cid = voronoi(P, sz, seed)
    crack = ss(.18, 0, d2 - d1)                                         # fine crack network (elephant, rhino)
    d1b, d2b, _, _ = voronoi(P, sz * 3.5, seed + 2)
    crack2 = ss(.12, 0, d2b - d1b)
    wr = _wrinkles(P, N, FL, M, sz * prof.get('wrinkle_x', 1.4), seed)
    # big folds where the legs meet the body and around the neck (rhino plates, elephant elbows)
    fold = ss(.15, .45, M['legs']) * ss(.75, .45, M['legs']) + ss(.2, .5, M['neck']) * ss(.8, .5, M['neck'])
    fold = np.clip(fold * 1.6, 0, 1) * prof.get('fold', .6)
    pores = ss(.25, .05, voronoi(P, max(1e-3, 2.2 * texel), seed + 4)[0]) * prof.get('pores', .3)
    wk = prof.get('wrinkle', 1.)
    h = -(.5 * crack * prof.get('cracks', 1) + .35 * crack2 + .9 * wk * wr + 1.8 * fold) * sz - .15 * sz * pores
    h = h + .25 * sz * fbm(P, 1 / (15 * sz), seed + 6, 3)
    o['h'] = h * prof.get('depth', 1)
    o['cav'] = (1 - .22 * crack * prof.get('cracks', 1) - .12 * crack2 - .18 * np.clip(wk * wr, 0, 1) - .2 * fold) * (.95 + .1 * cid)
    o['rough'] = (prof.get('rough', .85) - .1 * (1 - crack)).astype(f32)
    o['coat'] = np.full(len(P), prof.get('gloss', 0.), f32)
    o['sss'] = np.full(len(P), prof.get('sss', .2), f32)
    return o


def fam_feathers(P, N, FL, M, prof, texel, seed):
    o = _out(len(P)); base = prof.get('size_mm', 25) / 1000.
    sz = base * (1 - .7 * M['head'] - .3 * M['neck'] - .6 * M['feet'] + 1.2 * M['wings'] + .8 * M['tail'])
    sz = np.clip(sz, 3.5 * texel, None)
    h = np.zeros(len(P), f32); cav = np.ones(len(P), f32); edge_all = np.zeros(len(P), f32)
    bands = np.digitize(sz, np.quantile(sz, [.33, .66]))
    for bnd in range(3):
        m = bands == bnd
        if not m.any(): continue
        s = float(np.median(sz[m])); Q = P[m]; fl = FL[m]
        d1, d2, sp, cid = voronoi(Q, s, seed + bnd)
        v = Q - sp; along = (v * fl).sum(1) / s; across = np.linalg.norm(v - fl * (v * fl).sum(1, keepdims=True), axis=1) / s
        ramp = np.clip(along + .5, 0, 1)                                 # each feather rises toward its tip (overlap)
        edge = ss(.08, 0, d2 - d1) * ss(.3, .8, ramp)                    # the free edge of the feather above
        shaft = ss(.06, .0, across) * ss(-.4, .3, along)                 # the rachis down the middle
        barbs = lic(Q, fl, s * .25, lambda X: vnoise(X, 1 / max(2 * texel, s / 14), seed + 7), 5)
        bar = np.clip(np.abs(np.sin(np.pi * across * 12 + 3 * barbs)), 0, 1) ** 2
        h[m] = (.5 * ramp + .25 * shaft - .4 * edge + .1 * bar) * .15 * s
        cav[m] = (.82 + .18 * ramp) * (1 - .25 * edge) * (1 + .1 * shaft) * (.92 + .08 * bar) * (.94 + .12 * cid)
        edge_all[m] = edge
    o['h'] = h * prof.get('depth', 1); o['cav'] = cav
    o['rough'] = np.full(len(P), prof.get('rough', .7), f32) - .1 * edge_all
    o['sheen'] = np.full(len(P), prof.get('sheen', .4), f32)
    o['tip'] = (prof.get('tip', 0) * edge_all).astype(f32)
    # bare legs and feet of birds: small scales
    sc = voronoi(P, max(1.5e-3, 3 * texel), seed + 9)
    f = M['feet']; o['h'] = o['h'] * (1 - f) + f * ss(0, .35, sc[1] - sc[0]) * .5e-3; o['cav'] = o['cav'] * (1 - f) + f * (.8 + .2 * ss(0, .35, sc[1] - sc[0]))
    o['sheen'] *= (1 - f)
    return o


def fam_aquatic(P, N, FL, M, prof, texel, seed, fwd):
    o = _out(len(P)); kind = prof.get('kind', 'smooth')
    micro = fbm(P, 1 / max(3e-3, 6 * texel), seed, 3)
    if kind == 'fish':
        sz = max(prof.get('size_mm', 8) / 1000., 4 * texel)
        d1, d2, sp, cid = voronoi(P, sz, seed + 1)
        ramp = np.clip(((P - sp) * FL).sum(1) / sz + .5, 0, 1)
        edge = ss(.1, 0, d2 - d1) * ss(.3, .9, ramp)
        o['h'] = (.4 * ramp - .4 * edge) * .2 * sz; o['cav'] = (.85 + .15 * ramp) * (1 - .2 * edge)
        o['rough'] = np.full(len(P), .3, f32); o['metal'] = np.full(len(P), prof.get('silver', .3), f32) * (1 - M['belly'] * 0)
    elif kind == 'shark':          # dermal denticles: a fine grain running back along the body
        g = lic(P, FL, max(4e-3, 6 * texel), lambda X: vnoise(X, 1 / max(.8e-3, 1.6 * texel), seed + 2), 5)
        o['h'] = (g - .5) * .3e-3; o['cav'] = .93 + .1 * g; o['rough'] = np.full(len(P), .5, f32)
    elif kind == 'lumpy':          # walrus, manatee: thick, wrinkled, bumpy
        lo = fam_leathery(P, N, FL, M, dict(prof, crack_mm=prof.get('crack_mm', 10)), texel, seed, fwd, np.cross([0, 1, 0], fwd)); o.update(lo)
    else:                          # dolphin, whale, seal skin: smooth, faint creases behind the head
        cre = _wrinkles(P, N, FL, M, max(4e-3, 4 * texel), seed) * M['neck']
        o['h'] = (micro - .5) * .15e-3 - cre * 1.2e-3; o['cav'] = 1 - .08 * cre
        o['rough'] = np.full(len(P), prof.get('rough', .28), f32)
    o['coat'] = np.full(len(P), prof.get('wet', .8), f32)
    fins = M['fins']
    o['sss'] = np.full(len(P), prof.get('sss', .3), f32) + .5 * fins
    o['opacity'] = 1 - prof.get('fin_clear', 0.) * fins * ss(.2, -.2, 0 * fins)
    o['h'] = o['h'] * prof.get('depth', 1)
    return o


def fam_shell(P, N, FL, M, prof, texel, seed, R):
    """hard chitin: smooth glossy plates, a groove where one body segment (bone) meets the next, fine pits"""
    o = _out(len(P))
    seg = np.sort(R, axis=1); groove = ss(.45, .2, seg[:, -1] - seg[:, -2])   # two bones share the point equally = a joint
    pits = ss(.3, .05, voronoi(P, max(1e-3, 2.5 * texel), seed)[0]) * prof.get('pits', .4)
    o['h'] = (-1.5e-3 * groove - .2e-3 * pits + .3e-3 * fbm(P, 1 / max(3e-3, 8 * texel), seed + 1, 3)) * prof.get('depth', 1)
    o['cav'] = 1 - .35 * groove - .1 * pits
    o['rough'] = np.full(len(P), prof.get('rough', .3), f32) + .2 * groove
    o['coat'] = np.full(len(P), prof.get('gloss', .8), f32) * (1 - groove)
    o['metal'] = np.full(len(P), prof.get('metal', 0.), f32)
    o['sss'] = np.full(len(P), prof.get('sss', .1), f32)
    return o


def fam_amphibian(P, N, FL, M, prof, texel, seed):
    o = _out(len(P)); wsz = max(prof.get('wart_mm', 4) / 1000., 4 * texel)
    d1, d2, sp, cid = voronoi(P, wsz, seed)
    wart = ss(.55, .1, d1) * (cid < prof.get('warts', .3)) * (1 - M['belly'] * .7)
    gran = ss(.3, .05, voronoi(P, max(.8e-3, 2 * texel), seed + 3)[0]) * M['belly']
    o['h'] = (wart * .5 * wsz + gran * .2e-3 + (fbm(P, 1 / max(2e-3, 5 * texel), seed + 1, 3) - .5) * .2e-3) * prof.get('depth', 1)
    o['cav'] = (1 + .12 * wart - .1 * gran)
    o['rough'] = np.full(len(P), prof.get('rough', .35), f32) + .2 * wart
    o['coat'] = np.full(len(P), prof.get('wet', .6), f32)
    o['sss'] = np.full(len(P), prof.get('sss', .45), f32)
    return o


def fam_soft(P, N, FL, M, prof, texel, seed):
    o = _out(len(P)); s = max(prof.get('bump_mm', 3) / 1000., 3 * texel)
    d1, _, _, cid = voronoi(P, s, seed)
    pap = ss(.5, .1, d1) * (cid < prof.get('bumps', .5))
    o['h'] = (pap * .35 * s + (fbm(P, 1 / (6 * s), seed + 2, 3) - .5) * .4 * s) * prof.get('depth', 1)
    o['cav'] = 1 + .1 * pap; o['rough'] = np.full(len(P), prof.get('rough', .3), f32)
    o['coat'] = np.full(len(P), prof.get('wet', .7), f32); o['sss'] = np.full(len(P), prof.get('sss', .7), f32)
    o['opacity'] = np.full(len(P), prof.get('opacity', 1.), f32)
    return o


# ---------------------------------------------------------------- colour and markings (only with --recolor)
def markings(P, N, M, body, prof, seed):
    """returns (share of marking colour 0..1, share of the second / pale colour 0..1) per point"""
    mk = prof.get('mark') or []; a = np.zeros(len(P), f32); b = np.zeros(len(P), f32)
    L = float(np.ptp(body.V @ body.fwd)) + 1e-6
    for m in mk:
        t = m[0]; sc = float(m[2]) if len(m) > 2 else .5
        if t == 'stripes':           # bands across the body, around the legs and tail, warped (tiger, zebra, okapi legs)
            per = L * .06 * (.5 + sc)
            c = P @ body.fwd + .35 * per * (fbm(P, 2 / per, seed + 1, 3) - .5) * 4
            c = np.where((M['legs'] + M['feet'] + M['tail']) > .5, P[:, 1] + .3 * per * (fbm(P, 2 / per, seed + 2, 3) - .5) * 3, c)
            w = .5 + .25 * (fbm(P, 1 / per, seed + 3, 2) - .5)
            a = np.maximum(a, ss(w - .08, w + .08, np.abs(np.sin(np.pi * c / per))) * (1 - M['belly'] * m[3] if len(m) > 3 else 1))
        elif t in ('spots', 'rosettes', 'patches', 'reticulated'):
            s = L * .05 * (.3 + sc)
            d1, d2, sp, cid = voronoi(P + .15 * s * (fbm(P, 3 / s, seed + 4, 2)[:, None] - .5), s, seed + 5)
            if t == 'spots': a = np.maximum(a, ss(.42, .3, d1))
            elif t == 'rosettes': ring = ss(.5, .38, d1) * ss(.18, .3, d1) * ss(.25, .45, fbm(P, 5 / s, seed + 6, 2)); a = np.maximum(a, ring); b = np.maximum(b, ss(.3, .15, d1) * .5)
            elif t == 'reticulated': a = np.maximum(a, ss(.1, .2, d2 - d1))     # dark patches, pale lines between (giraffe)
            else: a = np.maximum(a, ss(.48, .55, fbm(P, 1.2 / s, seed + 7, 4)))    # big irregular patches (cow, paint horse)
        elif t == 'mask':            # dark around the eyes (raccoon, panda)
            a = np.maximum(a, ss(.2, .6, M['eye'] * 1.6))
        elif t == 'tailbands':       # rings down the tail (raccoon, lemur, red panda)
            per = L * .06 * (.5 + sc); a = np.maximum(a, M['tail'] * ss(-.2, .2, np.sin(2 * np.pi * (P @ body.fwd) / per)))
        elif t == 'socks':           # dark (or pale) lower legs
            a = np.maximum(a, M['feet'] + .6 * M['legs'] * ss(.5, .2, (P[:, 1] - body.V[:, 1].min()) / (np.ptp(body.V[:, 1]) + 1e-6)))
        elif t == 'dorsal':          # a dark stripe down the spine
            a = np.maximum(a, M['back'] * ss(.25, .05, np.abs(P @ body.side) / (np.ptp(body.V @ body.side) + 1e-6)))
        elif t == 'blaze':           # pale face stripe / muzzle
            b = np.maximum(b, M['snout'] * ss(.2, .05, np.abs(P @ body.side) / (np.ptp(body.V @ body.side) + 1e-6) * 4))
        elif t == 'speckle':
            a = np.maximum(a, ss(.62, .7, vnoise(P, 1 / (L * .01 * (.3 + sc)), seed + 9)))
    return np.clip(a, 0, 1), np.clip(b, 0, 1)


def region_colour(P, N, M, body, prof):
    """species palette by body region, linear RGB per point (back, belly, head, legs, feet, tail, snout, mane)"""
    col = prof['colours']; g = lambda k, d: srgb2lin(hexrgb(col.get(k, col.get(d, col.get('back', '#7a6a58')))))
    back = g('back', 'back'); belly = g('belly', 'back')
    c = back[None] * (1 - M['belly'][:, None]) + belly[None] * M['belly'][:, None]
    for k, m in (('head', M['head'] * (1 - M['snout'])), ('legs', M['legs']), ('feet', M['feet']), ('tail', M['tail']),
                 ('wings', M['wings']), ('fins', M['fins']), ('snout', M['snout']), ('neck', M['neck'] * (1 - M['belly']))):
        if k in col: c = c * (1 - m[:, None]) + g(k, k)[None] * m[:, None]
    if 'nose' in col: c = c * (1 - M['nose'][:, None]) + g('nose', 'nose')[None] * M['nose'][:, None]
    return c
