"""charkit appearance transfer: carry the painted look of an existing build (here Milo v3) into the UV space of every new part.

Not a projection of an image onto the geometry. Each texel of each part already has its own 3D point and normal (its own UVs); the source GLB is
only asked 'what colour is the surface at this point, facing this way', through its own UV atlas, so the part keeps its clean UVs and its own texture.
A palette clamp rejects colours that belong to another part (a sleeve colour next to a hand) and the painter's own colour fills the gap, so the back
and sides that the source never had art for stay clean.
"""
import numpy as np, cv2
from scipy.spatial import cKDTree


def _vertex_normals(P, I):
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, I[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def _rgb2lab(c):
    c = np.asarray(c, np.float32).reshape(-1, 1, 3) / 255.0
    return cv2.cvtColor(c, cv2.COLOR_RGB2LAB).reshape(-1, 3)


def _bilin(tex, x, y):
    h, w = tex.shape[:2]; x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001); x0 = x.astype(int); y0 = y.astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    return tex[y0, x0] * (1 - fx) * (1 - fy) + tex[y0, x0 + 1] * fx * (1 - fy) + tex[y0 + 1, x0] * (1 - fx) * fy + tex[y0 + 1, x0 + 1] * fx * fy


class Source:
    def __init__(self, glb, spacing=0.09, blur=0.0):
        import gate
        J, parts, img = gate.load_glb(glb)
        tex = cv2.imdecode(np.frombuffer(img, np.uint8), cv2.IMREAD_COLOR)[:, :, ::-1].astype(np.float32); self.tex = tex; th, tw = tex.shape[:2]
        pts = []; nrm = []; col = []; dens = []; rng = np.random.default_rng(3)
        for p in parts:
            P, UV, I = p['P'], p['UV'], p['I']; VN = _vertex_normals(P, I)
            a = P[I[:, 0]]; b = P[I[:, 1]]; c = P[I[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
            uva = UV[I[:, 0]]; uvb = UV[I[:, 1]]; uvc = UV[I[:, 2]]
            uarea = np.abs((uvb[:, 0] - uva[:, 0]) * (uvc[:, 1] - uva[:, 1]) - (uvc[:, 0] - uva[:, 0]) * (uvb[:, 1] - uva[:, 1])) / 2 * tw * th
            td = np.sqrt(uarea / np.maximum(area, 1e-9))           # texels per cm of this source triangle
            n = np.maximum(1, np.round(area / spacing ** 2)).astype(int)
            tri = np.repeat(np.arange(len(I)), n); r1 = np.sqrt(rng.random(len(tri))); r2 = rng.random(len(tri))
            w0 = 1 - r1; w1 = r1 * (1 - r2); w2 = r1 * r2
            # stratify: also add the three corners' centroid so thin triangles are covered
            pts.append(w0[:, None] * a[tri] + w1[:, None] * b[tri] + w2[:, None] * c[tri])
            nn = w0[:, None] * VN[I[tri, 0]] + w1[:, None] * VN[I[tri, 1]] + w2[:, None] * VN[I[tri, 2]]; nrm.append(nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9))
            uv = w0[:, None] * uva[tri] + w1[:, None] * uvb[tri] + w2[:, None] * uvc[tri]
            col.append(_bilin(tex, uv[:, 0] * tw - 0.5, uv[:, 1] * th - 0.5)); dens.append(td[tri])
        self.P = np.concatenate(pts); self.N = np.concatenate(nrm); self.C = np.concatenate(col).astype(np.float32); self.D = np.concatenate(dens).astype(np.float32); self.tree = cKDTree(self.P)
        print('transfer source', glb.split('/')[-1], len(self.P), 'samples')

    def query(self, P, N, k=10, ndot=0.35, maxd=4.0):
        """colour of the source surface at points P facing N: inverse-distance mean of the 3 nearest compatible samples. returns (rgb, dist, density)"""
        shp = P.shape[:-1]; Pf = P.reshape(-1, 3); Nf = N.reshape(-1, 3)
        d, ix = self.tree.query(Pf, k=k, workers=-1)
        ok = (self.N[ix] * Nf[:, None, :]).sum(axis=2) > ndot
        d2 = np.where(ok, d, 1e9); order = np.argsort(d2, axis=1)[:, :3]; dd = np.take_along_axis(d2, order, 1); ii = np.take_along_axis(ix, order, 1)
        valid = dd[:, 0] < maxd; dmin = dd[:, 0]
        w = 1.0 / (np.maximum(dd, 0.02) + 0.04); w = np.where(dd < 1e8, w, 0) * (dd < dmin[:, None] * 1.8 + 0.15)
        w = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-9)
        rgb = (self.C[ii] * w[..., None]).sum(axis=1); den = (self.D[ii] * w).sum(axis=1)
        # texels with no compatible sample: plain nearest
        rgb = np.where(valid[:, None], rgb, self.C[ix[:, 0]]); dmin = np.where(valid, dmin, d[:, 0])
        return rgb.reshape(shp + (3,)), dmin.reshape(shp), den.reshape(shp)


def apply(src, T, pal, pal0, cfg, procedural):
    """blend the source colour into the painter's colour. cfg: mix (0..1), clamp (palette names the part may legitimately contain), tol (Lab distance)"""
    rgb, dist, den = src.query(T['P'], T['N'])
    mix = float(cfg.get('mix', 1.0)); w = np.full(dist.shape, mix, np.float32)
    d0 = float(cfg.get('dist0', 0.8)); w *= 1 - np.clip((dist - d0) / float(cfg.get('dspan', 1.2)), 0, 1)                    # source surface too far away: not the same place
    names = cfg.get('clamp')
    if names:
        ref = _rgb2lab([pal0[n] for n in names]); lab = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8).reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        lab = lab * np.array([100 / 255, 1, 1], np.float32) - np.array([0, 128, 128], np.float32)
        dd = np.linalg.norm(lab[:, None, :] - ref[None, :, :], axis=2); j = dd.argmin(axis=1); dm = dd.min(axis=1).reshape(dist.shape); tol = float(cfg.get('tol', 30))
        w *= 1 - np.clip((dm - tol) / (0.6 * tol), 0, 1)
        # outfit palette variants: shift the source colour by the change of its nearest palette entry
        delta = np.stack([np.asarray(pal[n], np.float32) - np.asarray(pal0[n], np.float32) for n in names])
        rgb = rgb + delta[j].reshape(rgb.shape) * np.exp(-dm / (tol * 1.5))[..., None]
    dmin_den = float(cfg.get('min_density', 0))
    if dmin_den: w *= np.clip((den - dmin_den * 0.6) / (dmin_den * 0.4), 0, 1)
    return procedural * (1 - w[..., None]) + np.clip(rgb, 0, 255) * w[..., None], w


def unsharp(col, amount, sigma=1.4):
    if not amount: return col
    c = np.asarray(col, np.float32); return np.clip(c + amount * (c - cv2.GaussianBlur(c, (0, 0), sigma)), 0, 255)
