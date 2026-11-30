"""Headwear and a buzz cut made to fit the bald Cohen (Edgar 2026-11-30 12:10: "these hats and beanies are very poorly done",
the base is a bald Cohen and the hairdos go on top of the scalp). Each piece is shaped over the bald scalp itself
(tools/cohen_hair_split.py, the same skull as cohen_talk_v1), skinned to his head bone, with its own knit, twill or stubble
texture and normal map, and written as a closet GLB:
  beanie: fitted knit beanie, folded rib cuff, stockinette body, gathered crown
  cap:    six-panel baseball cap, curved crown, panel seams with stitching, eyelets, top button, curved bill with a dark underside
  buzz:   a short buzz cut that follows his own hairline, fading out at the edge
Run: python3 tools/build_cohen_headwear.py   (writes host/public/models/closet/cohen_talk_v1/hair__{beanie,cap,buzz}.glb)"""
import json, struct, os, io, math, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import cohen_hair_split as CHS
ROOT = os.path.join(os.path.dirname(__file__), '..', 'host', 'public')
OUT = os.path.join(ROOT, 'models', 'closet', 'cohen_talk_v1')
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; DIM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def load(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bs = 20 + n + 8
    return j, bytearray(b[bs:bs + struct.unpack('<I', b[20 + n:24 + n])[0]])
def acc(j, b, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); d = DIM[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', dt.itemsize * d)
    raw = np.frombuffer(bytes(b[off:off + st * (a['count'] - 1) + dt.itemsize * d]), np.uint8)
    return np.lib.stride_tricks.as_strided(raw, shape=(a['count'], d * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(a['count'], d)
# --- the bald head (same as cohen_talk_v1) ---
F, Fb = load(os.path.join(ROOT, 'owner-review/cohen-ears9/cohen_full13_talking.glb'))
hn = next(n for n in F['nodes'] if n.get('name') == 'head__v7_ears13_talk'); hp = F['meshes'][hn['mesh']]['primitives'][0]
HP = acc(F, Fb, hp['attributes']['POSITION']); HC = acc(F, Fb, hp['attributes']['COLOR_0']).astype(np.float32); HI = acc(F, Fb, hp['indices']).reshape(-1, 3).astype(np.int64)
R = CHS.split(HP, HC, HI); G = R['GB']; c0 = R['skull'][0]
x, y, z = G.T
from scipy.spatial import cKDTree
use = (y > 1.22) & ~((z > 0.03) & (y < 1.40))
Dq = G[use] - c0; Rq = np.linalg.norm(Dq, axis=1); Dq /= Rq[:, None]
# drop the ear flaps (they stand out of the scalp) but keep the skin behind and above the ears
_d, _ix = cKDTree(Dq).query(Dq, k=80); _lo = np.percentile(Rq[_ix], 15, axis=1)
keep = ~(R['ear'][use] & (Rq > _lo + 0.004)); Dq, Rq = Dq[keep], Rq[keep]
TD = cKDTree(Dq)
def rad(D, k=12):
    d, ix = TD.query(D, k=k); w = 1 / (d + 0.01) ** 2; return (Rq[ix] * w).sum(1) / w.sum(1)
def sdir(th, ph):   # th: azimuth (0 = front, +x = his left), ph: elevation from the skull centre
    return np.stack([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)], -1)
def surf(th, ph, off=0.0):
    D = sdir(th, ph); sh = D.shape; D = D.reshape(-1, 3); r = rad(D) + np.broadcast_to(off, sh[:-1]).reshape(-1)
    return (c0 + D * r[:, None]).reshape(sh)
def edge_ph(th, yt):   # elevation where the scalp reaches height yt at azimuth th
    ph = np.linspace(-1.25, 1.4, 500); out = []
    for t, yy in zip(np.atleast_1d(th), np.atleast_1d(yt)):
        P = surf(np.full_like(ph, t), ph); yv = P[:, 1].copy()
        top = np.argmax(yv); yv[:top + 1] = np.maximum.accumulate(yv[:top + 1][::-1])[::-1] * 0 + np.minimum.accumulate(yv[:top + 1][::-1])[::-1]   # monotonic up to the crown
        out.append(np.interp(yy, yv[:top + 1], ph[:top + 1]))
    return np.array(out)
# --- rig: his head bone, as cohen_layers_v1 / cohen_talk_v1 have it ---
A, Ab = load(os.path.join(ROOT, 'models/data/cohen_layers_v1.glb'))
sk = A['skins'][0]; names = [A['nodes'][i]['name'] for i in sk['joints']]
IBM = acc(A, Ab, sk['inverseBindMatrices'])[names.index('head')].reshape(4, 4)   # column-major as stored
HEADW = np.linalg.inv(IBM.T)
# --- textures ---
rng = np.random.default_rng(11)
def blur(h, r):
    k = np.exp(-np.linspace(-2, 2, 2 * r + 1) ** 2); k /= k.sum()
    for ax in (0, 1): h = np.apply_along_axis(lambda m: np.convolve(np.concatenate([m[-r:], m, m[:r]]), k, 'valid'), ax, h)
    return h
def normal_png(h, strength):
    gy, gx = np.gradient(h); n = np.stack([-gx * strength, gy * strength, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8))
def png(img): b = io.BytesIO(); img.save(b, 'PNG', optimize=True); return b.getvalue()
def knit_tex(S=512, cols=8, rows=12, rib=False):
    yy, xx = np.mgrid[0:S, 0:S] / S; h = np.zeros((S, S))
    cw, rh = 1 / cols, 1 / rows
    for ci in range(cols):
        for ri in range(rows):
            cx = (ci + 0.5) * cw; cy = (ri + 0.5) * rh
            for s in (-1, 1):   # the two legs of a V stitch
                dx = (xx - (cx + s * cw * 0.22)); dy = (yy - cy)
                dx = (dx + 0.5) % 1 - 0.5; dy = (dy + 0.5) % 1 - 0.5
                u = dx * math.cos(s * 0.6) - dy * math.sin(s * 0.6); v = dx * math.sin(s * 0.6) + dy * math.cos(s * 0.6)
                e = (u / (cw * 0.27)) ** 2 + (v / (rh * 0.62)) ** 2; h = np.maximum(h, np.clip(1 - e, 0, 1) ** 0.6)
    if rib:   # 1x1 rib: every other column sits back (purl)
        colid = (xx // cw).astype(int) % 2; h = np.where(colid == 1, h * 0.35, h); h -= 0.25 * (colid == 1)
    fib = blur(rng.normal(size=(S, S)), 1) * 0.08; h = h + fib
    alb = np.clip(0.62 + 0.38 * (h - h.min()) / (h.max() - h.min()), 0, 1)
    A = Image.fromarray((np.stack([alb] * 3, -1) * 255).astype(np.uint8))
    return A, normal_png(blur(h, 1), 6.0)
def twill_tex(S=512, seams=None):
    yy, xx = np.mgrid[0:S, 0:S] / S
    h = 0.5 + 0.5 * np.sin((xx + yy) * 2 * math.pi * 64) + blur(rng.normal(size=(S, S)), 1) * 0.15
    alb = 0.86 + 0.14 * h
    return alb, h
def stubble_tex(S=512):
    h = np.zeros((S, S)); n = 26000; px = rng.integers(0, S, n); py = rng.integers(0, S, n)
    h[py, px] = rng.uniform(0.5, 1, n); h = blur(h, 1); h /= h.max()
    alb = 0.55 + 0.45 * (1 - h)   # dark hair dots over skin-coloured base, multiplied by the piece colour
    return Image.fromarray((np.stack([alb] * 3, -1) * 255).astype(np.uint8)), normal_png(h, 3.0)
# --- GLB writer ---
class GLB:
    def __init__(self): self.J = {'asset': {'version': '2.0', 'generator': 'tools/build_cohen_headwear.py'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'materials': [], 'textures': [], 'images': [], 'samplers': [{'wrapS': 10497, 'wrapT': 10497, 'magFilter': 9729, 'minFilter': 9987}], 'skins': [], 'buffers': []}; self.B = bytearray()
    def view(self, data, target=None):
        while len(self.B) % 4: self.B.append(0)
        self.J['bufferViews'].append({'buffer': 0, 'byteOffset': len(self.B), 'byteLength': len(data), **({'target': target} if target else {})}); self.B += data; return len(self.J['bufferViews']) - 1
    def acc(self, a, typ, comp, target=None, mm=False, norm=False):
        a = np.ascontiguousarray(a.astype(CT[comp])); d = {'bufferView': self.view(a.tobytes(), target), 'componentType': comp, 'count': int(a.shape[0]), 'type': typ}
        if mm: d['min'] = a.reshape(len(a), -1).min(0).tolist(); d['max'] = a.reshape(len(a), -1).max(0).tolist()
        if norm: d['normalized'] = True
        self.J['accessors'].append(d); return len(self.J['accessors']) - 1
    def tex(self, pngbytes):
        self.J['images'].append({'bufferView': self.view(pngbytes), 'mimeType': 'image/png'}); self.J['textures'].append({'source': len(self.J['images']) - 1, 'sampler': 0}); return len(self.J['textures']) - 1
    def mat(self, name, color, rough=0.9, tex=None, nrm=None, nscale=1.0, double=True, blend=False, unlit=False):
        m = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': list(color) + [1], 'metallicFactor': 0.0, 'roughnessFactor': rough}, 'doubleSided': double}
        if tex is not None: m['pbrMetallicRoughness']['baseColorTexture'] = {'index': tex}
        if nrm is not None: m['normalTexture'] = {'index': nrm, 'scale': nscale}
        if blend: m['alphaMode'] = 'BLEND'
        if unlit: m['extensions'] = {'KHR_materials_unlit': {}}; self.J.setdefault('extensionsUsed', []).count('KHR_materials_unlit') or self.J['extensionsUsed'].append('KHR_materials_unlit')
        self.J['materials'].append(m); return len(self.J['materials']) - 1
    def prim(self, P, I, UV, mat, C=None):
        P = P.astype(np.float32); N = np.zeros_like(P); fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
        for k in range(3): np.add.at(N, I[:, k], fn)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        at = {'POSITION': self.acc(P, 'VEC3', 5126, 34962, True), 'NORMAL': self.acc(N, 'VEC3', 5126, 34962), 'TEXCOORD_0': self.acc(UV, 'VEC2', 5126, 34962),
              'JOINTS_0': self.acc(np.zeros((len(P), 4)), 'VEC4', 5121, 34962), 'WEIGHTS_0': self.acc(np.tile([255, 0, 0, 0], (len(P), 1)), 'VEC4', 5121, 34962, norm=True)}
        if C is not None: at['COLOR_0'] = self.acc(C, 'VEC4', 5126, 34962)
        return {'attributes': at, 'indices': self.acc(I.reshape(-1, 1), 'SCALAR', 5125, 34963), 'material': mat}
    def write(self, fn, layer, option, label, prims, tris_note):
        J = self.J
        J['nodes'].append({'name': 'head', 'matrix': HEADW.T.reshape(-1).tolist()}); jn = len(J['nodes']) - 1
        J['skins'].append({'joints': [jn], 'inverseBindMatrices': self.acc(IBM.reshape(1, 16), 'MAT4', 5126)})
        J['meshes'].append({'name': layer + '__' + option, 'primitives': prims})
        J['nodes'].append({'name': layer + '__' + option + '_mesh', 'mesh': 0, 'skin': 0}); mn = len(J['nodes']) - 1
        J['nodes'].append({'name': layer + '__' + option, 'children': [mn], 'extras': {'mf_layer': layer, 'mf_option': option, 'mf_label': label, 'mf_default': False, 'mf_made': tris_note}})
        J['scenes'][0]['nodes'] = [len(J['nodes']) - 1, jn]
        while len(self.B) % 4: self.B.append(0)
        J['buffers'] = [{'byteLength': len(self.B)}]
        js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
        with open(fn, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(self.B))); f.write(struct.pack('<I4s', len(js), b'JSON')); f.write(js); f.write(struct.pack('<I4s', len(self.B), b'BIN\x00')); f.write(self.B)
        print('wrote', fn, os.path.getsize(fn) // 1024, 'KB')
def grid_tris(nu, nv, wrap=True):
    I = []
    for j in range(nv - 1):
        for i in range(nu if wrap else nu - 1):
            a = j * nu + i; b = j * nu + (i + 1) % nu; c = a + nu; d = b + nu; I += [[a, c, b], [b, c, d]]
    return np.array(I, np.int64)
def smooth_edge(TH, ys):   # edge heights round the head: front, sides, back (smooth periodic)
    f, s, b = ys; return f + (b - f) * (1 - np.cos(TH)) / 2 + (s - (f + b) / 2) * np.sin(TH) ** 2
os.makedirs(OUT, exist_ok=True)
tris = {}
# ===================== beanie =====================
def beanie():
    g = GLB(); NU, NV = 192, 60
    th = np.linspace(0, 2 * np.pi, NU, endpoint=False)
    ye = smooth_edge(th, (1.428, 1.408, 1.352))          # 2.5 cm above the brows, just over the tops of the ears, low at the back
    ph0 = edge_ph(th, ye) - 0.02
    v = np.linspace(0, 1, NV) ** 1.0
    TH = np.repeat(th[None], NV, 0); PH = ph0[None] + (np.pi / 2 - 0.0005 - ph0[None]) * v[:, None]
    cuff = 0.28
    off = 0.0055 + 0.0050 * (1 - 1 / (1 + np.exp(-(v - cuff) / 0.006)))[:, None] + 0.009 * np.clip((v[:, None] - 0.5) / 0.5, 0, 1) ** 2 * (0.7 - 0.3 * np.cos(TH) * np.cos(PH))   # double cuff, a soft slouch to the back
    off = off + 0.0016 * np.exp(-((v[:, None] - cuff) / 0.010) ** 2) - 0.0014 * np.exp(-((v[:, None] - cuff - 0.035) / 0.012) ** 2)   # the fold line, a rounded lip with a shadow above it (review: the cuff hardly read)
    off = off + 0.0065 * np.sin(np.pi * np.clip((v[:, None] - 0.22) / 0.78, 0, 1)) ** 1.3   # round the crown out (the skull is egg-shaped; knit hangs rounder)
    P = surf(TH, PH, off)
    # arc length along v for the texture rows
    seg = np.linalg.norm(np.diff(P, axis=0), axis=-1); sv = np.concatenate([np.zeros((1, NU)), np.cumsum(seg, 0)], 0).mean(1)
    circ = np.linalg.norm(np.diff(np.concatenate([P[0], P[0][:1]]), axis=0), axis=-1).sum()
    nst = round(circ / 0.0042 / 8) * 8   # stitches around (multiple of the tile's 8 columns)
    # the rib cuff and the knit body share the ring at the fold, so the two textures meet at the fold line
    kc = np.searchsorted(v, cuff); out = []
    for lo, hi, rib, mn in [(0, kc + 1, True, 'beanie_rib'), (kc, NV, False, 'beanie_knit')]:
        PP = P[lo:hi]; nv = hi - lo
        U = np.tile(np.linspace(0, nst / 8, NU + 1)[None, :NU], (nv, 1)); V = np.tile((sv[lo:hi] / (0.0035 * 12))[:, None], (1, NU))
        # seam column: duplicate the first column so the texture wraps without a stretched strip
        PP = np.concatenate([PP, PP[:, :1]], 1); U = np.concatenate([U, np.full((nv, 1), nst / 8)], 1); V = np.concatenate([V, V[:, :1]], 1)
        I = grid_tris(NU + 1, nv, wrap=False)
        alb, nrm = knit_tex(rib=rib); t = g.tex(png(alb)); n = g.tex(png(nrm))
        m = g.mat(mn, (0.55, 0.08, 0.08), 0.95, t, n, 1.0)
        out.append(g.prim(PP.reshape(-1, 3), I, np.stack([U.reshape(-1), V.reshape(-1)], 1), m))
    # rolled under-edge: the cuff turns in 8 mm so no gap shows between beanie and head
    PB = P[0]; inn = surf(th, ph0 + 0.012, 0.0015)
    PR = np.stack([PB, PB * 0.5 + inn * 0.5 + (PB - c0) * 0.0, inn], 0)
    UR = np.stack([np.tile(np.linspace(0, nst / 8, NU), (3, 1)).reshape(-1), np.repeat([0, 0.1, 0.2], NU)], 1)
    alb, nrm = knit_tex(rib=True); m = g.mat('beanie_rib_in', (0.55, 0.08, 0.08), 0.95, g.tex(png(alb)), g.tex(png(nrm)), 1.0, double=True)   # same red as the cuff (review: "a dark inner rim")
    out.append(g.prim(PR.reshape(-1, 3), grid_tris(NU, 3), UR, m))
    nt = sum(len(np.frombuffer(b'', np.uint8)) for _ in []) 
    pr, _ = buzz_prim(g, (1.428, 1.408, 1.352)); out.append(pr)   # his short hair below the cuff
    tris['beanie'] = int(sum(g.J['accessors'][p['indices']]['count'] // 3 for p in out))
    g.write(os.path.join(OUT, 'hair__beanie.glb'), 'hair', 'beanie', 'Beanie', out, 'knit beanie fitted to the bald scalp, rib cuff')
# ===================== baseball cap =====================
def cap():
    g = GLB(); NU, NV = 240, 56
    th = np.linspace(0, 2 * np.pi, NU, endpoint=False)
    ye = smooth_edge(th, (1.432, 1.412, 1.356))
    ph0 = edge_ph(th, ye) - 0.01
    v = np.linspace(0, 1, NV)
    TH = np.repeat(th[None], NV, 0); PH = ph0[None] + (np.pi / 2 - 0.0005 - ph0[None]) * v[:, None]
    # six panels, seams at 0, 60, 120 ... degrees (a seam down the middle of the front); each panel puffs out a little between seams
    seam = np.abs(((TH + np.pi / 6) % (np.pi / 3)) - np.pi / 6) * 6 / np.pi   # 0 at a panel's middle ... 1 at its seams
    front = np.clip(np.cos(TH), 0, 1)
    off = 0.0045 + 0.0022 * (1 - seam ** 2) * np.sin(np.pi * np.clip(v, 0, 1))[:, None] ** 0.7 + 0.008 * front * np.sin(np.pi * v * 0.9)[:, None] * np.cos(PH)   # structured front
    off -= 0.0007 * np.exp(-((1 - seam) / 0.04) ** 2) * (v[:, None] < 0.97)   # stitched seam groove
    P = surf(TH, PH, off)
    # twill + seams + stitching + eyelets, in one texture laid out per panel: u across a panel (0..1), v up it (0..1)
    S = 512; yy, xx = np.mgrid[0:S, 0:S] / S
    tw = 0.5 + 0.5 * np.sin((xx * 3 + yy * 6) * 2 * math.pi * 24)
    h = 0.6 + 0.12 * tw + blur(rng.normal(size=(S, S)), 1) * 0.05
    for sx in (0.0, 1.0):   # stitch rows either side of each seam
        for dd in (0.035, 0.065):
            d = np.abs(xx - sx) - dd; dash = (np.sin(yy * 2 * math.pi * 70) > 0.1)
            h -= 0.22 * np.exp(-(d / 0.006) ** 2) * dash
    h -= 0.25 * np.exp(-(np.minimum(xx, 1 - xx) / 0.012) ** 2)   # the seam itself
    ey = (xx - 0.5) ** 2 / 0.03 ** 2 + (yy - 0.8) ** 2 / 0.018 ** 2   # eyelet near the top of each panel
    h = np.where(ey < 1, 0.15, np.where(ey < 2.2, h + 0.15, h))
    alb = np.clip(h, 0, 1); At = Image.fromarray((np.stack([alb] * 3, -1) * 255).astype(np.uint8))
    tA = g.tex(png(At)); tN = g.tex(png(normal_png(blur(h, 1), 5.0)))
    m = g.mat('cap_crown', (0.12, 0.2, 0.42), 0.85, tA, tN, 1.0)
    U = ((TH + np.pi / 6) % (np.pi / 3)) / (np.pi / 3); Vv = np.tile((PH - ph0[None]) / (np.pi / 2 - ph0[None]), (1, 1)) * 0.95
    # split the grid at each seam so the panel texture does not wrap across it
    out = []; I = []
    nper = NU // 6; Pl, Ul = [], []
    for k in range(6):
        cols = [(k * nper - nper // 2 + i) % NU for i in range(nper + 1)]
        PP = P[:, cols]; UU = np.tile(np.linspace(0, 1, nper + 1)[None], (NV, 1)); VV = Vv[:, cols]
        Pl.append((PP, UU, VV))
    allP, allUV, allI, base = [], [], [], 0
    for PP, UU, VV in Pl:
        allP.append(PP.reshape(-1, 3)); allUV.append(np.stack([UU.reshape(-1), VV.reshape(-1)], 1)); allI.append(grid_tris(nper + 1, NV, wrap=False) + base); base += PP.shape[0] * PP.shape[1]
    out.append(g.prim(np.concatenate(allP), np.concatenate(allI), np.concatenate(allUV), m))
    # button on top
    top = P[-1].mean(0); nrm = (top - c0) / np.linalg.norm(top - c0)
    bt, bp = np.meshgrid(np.linspace(0, 2 * np.pi, 24, endpoint=False), np.linspace(0, np.pi / 2, 7))
    e1 = np.cross(nrm, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(nrm, e1)
    BP = top[None, None] + (np.cos(bt)[..., None] * e1 + np.sin(bt)[..., None] * e2) * (0.0075 * np.cos(bp))[..., None] + nrm * (0.0035 * np.sin(bp))[..., None] - nrm * 0.001
    out.append(g.prim(BP.reshape(-1, 3), grid_tris(24, 7), np.zeros((BP.shape[0] * BP.shape[1], 2)), m))
    # sweatband edge rolled in under the crown
    inn = surf(th, ph0 + 0.015, 0.0012); PR = np.stack([P[0], inn], 0)
    mi = g.mat('cap_band_under', (0.08, 0.08, 0.09), 0.95)
    out.append(g.prim(PR.reshape(-1, 3), grid_tris(NU, 2), np.zeros((2 * NU, 2)), mi))
    # bill: from the front of the band (+-70 deg), curved down at the sides, pitched down a little, 4 mm thick, rounded rim
    nb, nr = 61, 14
    ta = np.linspace(-np.radians(62), np.radians(62), nb)
    phb = edge_ph(ta, smooth_edge(ta, (1.432, 1.412, 1.356))) - 0.01
    root = surf(ta, phb, np.interp(np.cos(ta), [0, 1], [0.0045, 0.0045]))
    L = 0.074 * np.cos(ta / np.radians(62) * np.pi / 2) ** 0.55 + 0.004
    fwd = np.stack([np.sin(ta) * 0.35, np.zeros_like(ta), np.ones_like(ta)], 1); fwd /= np.linalg.norm(fwd, axis=1, keepdims=True)
    t = np.linspace(0, 1, nr)
    pitch = math.radians(19); side = (ta / np.radians(62)) ** 2
    BPt = np.zeros((nr, nb, 3))
    for j, tt in enumerate(t):
        d = L * tt
        BPt[j] = root + fwd * (d * math.cos(pitch))[:, None] - np.array([0, 1, 0]) * (d * math.sin(pitch) + 0.026 * side * tt ** 1.2)[:, None] * 1
        BPt[j, :, 1] -= 0.006 * (np.sin(ta * 1.2) ** 2) * tt   # curved bill: the sides bend down
    thick = 0.0022
    upv = np.array([0, 1, 0.0])
    top_s = BPt + upv * thick; bot_s = BPt - upv * thick
    # texture: bill top twill with concentric stitch rows
    Ub = np.tile(np.linspace(0, 1, nb)[None], (nr, 1)); Vb = np.tile(t[:, None], (1, nb))
    S2 = 256; yy, xx = np.mgrid[0:S2, 0:S2] / S2
    hb = 0.62 + 0.1 * np.sin((xx * 8 + yy * 3) * 2 * math.pi * 12) + blur(rng.normal(size=(S2, S2)), 1) * 0.05
    for r0 in (0.55, 0.65, 0.75, 0.85, 0.93): hb -= 0.2 * np.exp(-((yy - r0) / 0.008) ** 2) * (np.sin(xx * 2 * math.pi * 90) > 0)
    tB = g.tex(png(Image.fromarray((np.stack([np.clip(hb, 0, 1)] * 3, -1) * 255).astype(np.uint8)))); tBN = g.tex(png(normal_png(blur(hb, 1), 4.0)))
    mb = g.mat('cap_bill', (0.12, 0.2, 0.42), 0.85, tB, tBN, 1.0)
    mu = g.mat('cap_under', (0.06, 0.07, 0.06), 0.9)
    It = grid_tris(nb, nr, wrap=False)
    out.append(g.prim(top_s.reshape(-1, 3), It, np.stack([Ub.reshape(-1), Vb.reshape(-1)], 1), mb))
    out.append(g.prim(bot_s.reshape(-1, 3), It[:, ::-1], np.stack([Ub.reshape(-1), Vb.reshape(-1)], 1), mu))
    # rim: a half-round strip joining top and bottom round the front edge
    k = 7; ang = np.linspace(-np.pi / 2, np.pi / 2, k)
    tip = BPt[-1]; out_d = np.zeros_like(tip); out_d[:, [0, 2]] = (BPt[-1] - BPt[-2])[:, [0, 2]]; out_d /= np.maximum(np.linalg.norm(out_d, axis=1, keepdims=True), 1e-9)
    RP = np.stack([tip + upv * thick * np.sin(a) + out_d * thick * 0.9 * np.cos(a) for a in ang], 0)
    out.append(g.prim(RP.reshape(-1, 3), grid_tris(nb, k, wrap=False), np.zeros((k * nb, 2)), mb))
    pr, _ = buzz_prim(g, (1.432, 1.412, 1.356)); out.append(pr)   # his short hair below the cap
    tris['cap'] = int(sum(g.J['accessors'][p['indices']]['count'] // 3 for p in out))
    g.write(os.path.join(OUT, 'hair__cap.glb'), 'hair', 'cap', 'Baseball cap', out, 'six-panel cap fitted to the bald scalp, curved bill')
# ===================== buzz cut =====================
def buzz_prim(g, under=None):
    """a buzz cut grown from his own hair region on the bald scalp (so it follows his real hairline round and behind
    the ears), tidied at the front, a 1.8 mm shell along the scalp normals with a soft, uneven edge.
    under=(front, side, back) edge heights of a hat: only the short hair that shows below it (review 2026-11-30: "a pale
    patch shows at the rear side of the cap behind the ear, as if the scalp is poking through")"""
    gw, ng = R['g'], R['ng']
    FF = gw[HI]; FF = FF[(FF[:, 0] != FF[:, 1]) & (FF[:, 1] != FF[:, 2]) & (FF[:, 0] != FF[:, 2])]
    x, y, z = G.T
    # a barber's hairline: soft temple recession, sideburns in front of the ears, round above the ears, tapered nape
    kd = np.array([0, 18, 30, 44, 58, 66, 72, 80, 90, 104, 114, 124, 140, 160, 180.]); ky = np.array([1.452, 1.454, 1.463, 1.446, 1.405, 1.362, 1.352, 1.372, 1.402, 1.392, 1.350, 1.305, 1.278, 1.272, 1.270])
    Dg = G - c0; rg = np.linalg.norm(Dg, axis=1); Dg = Dg / rg[:, None]
    ad = np.degrees(np.abs(np.arctan2(Dg[:, 0], Dg[:, 2])))
    flap = R['ear'] & (rg > rad(Dg) + 0.007) & (ad > 70) & (ad < 118)   # the ears themselves stand out of the scalp
    reg = (y > np.interp(ad, kd, ky)) & ~flap & (y > 1.26)
    keepf = reg[FF].all(1); F2 = FF[keepf]
    used = np.unique(F2); remap = -np.ones(ng, np.int64); remap[used] = np.arange(len(used)); F2 = remap[F2]
    N = CHS.vnormals(G, FF, np.arange(ng), ng)[used]
    Pp = G[used]
    N = N * np.sign(((Pp - c0) * N).sum(1) + 1e-9)[:, None]   # outward
    from scipy.spatial import cKDTree
    d_edge = cKDTree(G[~reg]).query(Pp)[0]
    # review 2026-11-30 (Claude: "a hard, ruler-straight hairline ... flat painted skull cap"): a wider, uneven fade with
    # single hairs thinning out at the edge, and the scalp showing through the stubble
    wob = 0.0035 * (np.sin(Pp[:, 0] * 210 + 0.7) * np.sin(Pp[:, 2] * 170 + 1.9) + 0.6 * np.sin(Pp[:, 1] * 330 + Pp[:, 0] * 120))
    jit = rng.normal(size=len(Pp)) * np.exp(-d_edge / 0.006)
    fade = np.clip((d_edge + wob) / 0.020 + 0.45 * jit, 0, 1) ** 1.6
    dens = 0.80 + 0.12 * np.sin(Pp[:, 0] * 90 + 1.3) * np.sin(Pp[:, 1] * 70) * np.sin(Pp[:, 2] * 80)
    P = Pp + N * (0.0012 + 0.0007 * np.clip(d_edge / 0.01, 0, 1))[:, None]
    Lg = np.array([0.2, 0.55, 0.8]); Lg /= np.linalg.norm(Lg)
    shade = np.clip(0.80 + 0.30 * (N @ Lg), 0.55, 1.15)   # the head is unlit (its light is in the photo colours): bake the same soft light
    HCs = R['GC'][R['hair']][:, :3]; lum = HCs @ [0.2126, 0.7152, 0.0722]
    hc = HCs[(lum > np.percentile(lum, 80)) & (lum < np.percentile(lum, 96))].mean(0)   # his own blond, the lit strands
    tone = hc * np.array([0.86, 0.76, 0.56]) * (0.94 + 0.12 * (dens - 0.80) / 0.12)[:, None]   # his blond, a touch darker cut short; a little uneven
    C = np.concatenate([np.clip(tone * shade[:, None], 0, 1), (fade * dens)[:, None]], 1)
    UV = np.stack([(P[:, 0] + 0.5 * P[:, 2]) / 0.035, (P[:, 1] - 0.3 * P[:, 2]) / 0.035], 1)   # one tile of strands per 3.5 cm
    S = 512; h = np.zeros((S, S)); n = 90000; px = rng.integers(0, S, n); py = rng.integers(0, S, n)
    h[py, px] = rng.uniform(0.5, 1, n); h = np.clip(blur(h, 2) * 4, 0, 1)
    # short strands lying back from the hairline: noise stretched along the growth direction (v), so the stubble has a grain
    st = rng.normal(size=(S, S)); from scipy.ndimage import gaussian_filter as _gf
    st = _gf(st, (22, 2.5), mode="wrap"); st = np.clip(0.5 + st / (3 * st.std()), 0, 1)
    h = np.clip(0.25 * h + 0.75 * st, 0, 1)
    rgb = 0.40 + 0.60 * h; a = 0.30 + 0.70 * h   # darker strands and lighter gaps, the scalp showing between
    img = Image.fromarray((np.dstack([rgb, rgb, rgb, a]) * 255).astype(np.uint8), 'RGBA')
    t = g.tex(png(img)); tn = None
    m = g.mat('buzz' if under is None else 'stubble_under', (1, 1, 1), 0.8, t, None, 0.6, double=True, blend=True, unlit=True)   # _under: painting the hat leaves his hair alone
    # winding: make faces point outward (along the scalp normal)
    fn = np.cross(P[F2[:, 1]] - P[F2[:, 0]], P[F2[:, 2]] - P[F2[:, 0]]); flip = (fn * (P[F2].mean(1) - c0)).sum(1) < 0
    F2[flip] = F2[flip][:, ::-1]
    if under is not None:
        thv = np.arctan2(P[:, 0] - c0[0], P[:, 2] - c0[2]); okv = P[:, 1] < smooth_edge(thv, under) + 0.004
        F2 = F2[okv[F2].all(1)]
        # only a strip shows under a hat: a third of the triangles is plenty (keeps Cohen with a hat under 500,000)
        import subprocess, tempfile, struct as _st
        with tempfile.TemporaryDirectory() as td:
            fi, fo = os.path.join(td, 'i'), os.path.join(td, 'o'); Pf = P.astype(np.float32); Cf = C.astype(np.float32)
            pad = b'\0' * ((4 - len(Pf) % 4) % 4)
            open(fi, 'wb').write(_st.pack('<IIff', len(Pf), F2.size, 0.33, 0.01) + Pf.tobytes() + np.zeros(len(Pf), np.uint8).tobytes() + pad + F2.astype(np.uint32).tobytes() + _st.pack('<I', 4) + Cf.tobytes())
            subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'simplify_locked.mjs'), fi, fo], check=True, capture_output=True)
            F2 = np.frombuffer(open(fo, 'rb').read(), np.uint32).reshape(-1, 3).astype(np.int64)
        used = np.unique(F2); rm = -np.ones(len(P), np.int64); rm[used] = np.arange(len(used)); F2 = rm[F2]; P, UV, C = P[used], UV[used], C[used]
    return g.prim(P, F2, UV, m, C), int(len(F2))
def buzz():
    g = GLB(); pr, n = buzz_prim(g); out = [pr]
    tris['buzz'] = n
    g.write(os.path.join(OUT, 'hair__buzz.glb'), 'hair', 'buzz', 'Buzz cut', out, 'buzz cut grown from his own hair region on the bald scalp, tidy front, soft edge')
if __name__ == '__main__':
    beanie(); cap(); buzz(); print(tris)
