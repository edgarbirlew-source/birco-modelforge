"""G14 looks gate (Edgar, G14 rule 5): for each hold-out photo, the built model rendered from that photo's solved camera,
side by side with the real photo, plus a zebra render of the body from the same camera (smooth, unbroken stripes on
the doors, roof, hood and fenders). Tom and Edgar judge these; nothing here is a number gate.

usage: python -m recon.g14.looks PHOTO_DIR BUILD_GLB CAMERAS_JSON OUT_DIR [ROLE]
  CAMERAS_JSON is the evidence cameras.json written by recon.g9.holdout (hold-out cameras solved on their outline).
"""
import os, sys, json
import numpy as np, cv2, trimesh
from ..g9 import geom as G
from ..g9.export import from_gltf

W_OUT = 1280


def cam_vector(c):
    return np.r_[c['rotation_vector'], c['camera_centre_in'], np.log(c['focal_px']), c['k1'], c['principal_offset_px']]


def load_model(glb):
    """meshes in inches (car frame) with per-vertex UV and texture where present"""
    sc = trimesh.load(glb); out = []
    for name, node in [(n, sc.graph[n]) for n in sc.graph.nodes_geometry]:
        T, gname = node; g = sc.geometry[gname]
        V = trimesh.transform_points(np.asarray(g.vertices), T); V = from_gltf(V)
        uv = getattr(g.visual, 'uv', None); tex = None
        if uv is not None:
            img = g.visual.material.baseColorTexture if hasattr(g.visual.material, 'baseColorTexture') else None
            if img is not None: tex = cv2.cvtColor(np.asarray(img.convert('RGB')), cv2.COLOR_RGB2BGR)
        col = None
        if tex is None:
            m = g.visual.material if hasattr(g.visual, 'material') else None
            bc = getattr(m, 'baseColorFactor', None) if m is not None else None
            col = np.array(bc[:3][::-1], float) if bc is not None else np.array([90, 90, 90.])
            if col.max() <= 1.0: col = col * 255
        out.append(dict(name=gname, V=V, F=np.asarray(g.faces), uv=None if uv is None else np.asarray(uv), tex=tex, col=col))
    return out


def raster(cam, size, parts):
    """z-buffered face ids and barycentrics for all parts; returns (part, face, b0, b1, b2) per pixel"""
    w, h = size; best = np.full(h * w, np.inf); pid = np.full(h * w, -1); fid = np.full(h * w, -1)
    bar = np.zeros((h * w, 3))
    for k, p in enumerate(parts):
        uv, z = G.project(cam, p['V'], size); F = p['F']
        good = (z[F] > 1).all(1); Fi = np.nonzero(good)[0]
        T = uv[F[Fi]]; Z = z[F[Fi]]
        lo = np.floor(T.min(1)).astype(int); hi = np.ceil(T.max(1)).astype(int)
        lo = np.maximum(lo, 0); hi = np.minimum(hi, [w - 1, h - 1])
        ext = (hi - lo + 1); ok = (ext > 0).all(1)
        Fi, T, Z, lo, ext = Fi[ok], T[ok], Z[ok], lo[ok], ext[ok]
        size_ = ext.max(1)
        for s in np.unique(size_):
            sel = np.nonzero(size_ == s)[0]; n = int(s)
            oa, ob = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); oa = oa.ravel(); ob = ob.ravel()
            ch = max(20, int(2e6 // (n * n)))
            for c0 in range(0, len(sel), ch):
                ss = sel[c0:c0 + ch]
                px = lo[ss, 0][:, None] + oa[None] + 0.5; py = lo[ss, 1][:, None] + ob[None] + 0.5
                t = T[ss]; x0, y0, x1, y1, x2, y2 = (t[:, i, j][:, None] for i in range(3) for j in range(2))
                den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2); den = np.where(np.abs(den) < 1e-12, 1e-12, den)
                b0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / den
                b1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / den; b2 = 1 - b0 - b1
                ins = (b0 >= 0) & (b1 >= 0) & (b2 >= 0) & (px < w) & (py < h)
                zz = b0 * Z[ss, 0][:, None] + b1 * Z[ss, 1][:, None] + b2 * Z[ss, 2][:, None]
                r, c = np.nonzero(ins)
                if len(r) == 0: continue
                pix = (py[r, c].astype(int)) * w + px[r, c].astype(int); d = zz[r, c]
                order = np.lexsort((d, pix)); pix, d, r, c = pix[order], d[order], r[order], c[order]
                first = np.r_[True, pix[1:] != pix[:-1]]; pix, d, r, c = pix[first], d[first], r[first], c[first]
                win = d < best[pix]
                pix, d, r, c = pix[win], d[win], r[win], c[win]
                best[pix] = d; pid[pix] = k; fid[pix] = Fi[ss[r]]
                bar[pix] = np.stack([b0[r, c], b1[r, c], b2[r, c]], 1)
    return pid.reshape(h, w), fid.reshape(h, w), bar.reshape(h, w, 3)


def shade(cam, size, parts, mode='paint'):
    w, h = size; pid, fid, bar = raster(cam, size, parts)
    img = np.zeros((h, w, 3)) + np.array([235, 225, 215.])          # light studio background
    C = np.asarray(cam[3:6], float)
    sun = np.array([0.3, 0.5, 0.8]); sun /= np.linalg.norm(sun)
    for k, p in enumerate(parts):
        m = pid == k
        if not m.any(): continue
        f = fid[m]; b = bar[m]; V, F = p['V'], p['F']
        P = (V[F[f]] * b[:, :, None]).sum(1)
        tm = trimesh.Trimesh(V, F, process=False); vn = tm.vertex_normals
        N = (vn[F[f]] * b[:, :, None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        vdir = C - P; vdir /= np.linalg.norm(vdir, axis=1, keepdims=True)
        N = np.where(((N * vdir).sum(1) < 0)[:, None], -N, N)
        if mode == 'zebra':
            refl = 2 * (N * vdir).sum(1, keepdims=True) * N - vdir
            stripe = (np.floor(np.arctan2(refl[:, 2], np.hypot(refl[:, 0], refl[:, 1])) * 14 / np.pi) % 2)
            base = np.where(stripe[:, None] > 0, 235.0, 25.0) * np.ones((1, 3))
            if not p['name'].startswith('body'): base = base * 0 + 120
            img[m] = base; continue
        if p['tex'] is not None:
            uvp = (p['uv'][F[f]] * b[:, :, None]).sum(1); th, tw = p['tex'].shape[:2]
            tx = np.clip((uvp[:, 0] % 1) * (tw - 1), 0, tw - 1).astype(int); ty = np.clip((1 - uvp[:, 1] % 1) * (th - 1), 0, th - 1).astype(int)
            base = p['tex'][ty, tx].astype(float)
        else:
            base = np.ones((len(f), 1)) * p['col'][None]
        lam = np.clip((N * sun).sum(1), 0, 1); rs = 2 * (N * sun).sum(1, keepdims=True) * N - sun
        spec = np.clip((rs * vdir).sum(1), 0, 1) ** 40
        img[m] = np.clip(base * (0.45 + 0.6 * lam[:, None]) + 255 * 0.35 * spec[:, None], 0, 255)
    return img.astype(np.uint8), pid >= 0


def run(photo_dir, glb, cams_json, out_dir, role='holdout'):
    os.makedirs(out_dir, exist_ok=True); parts = load_model(glb)
    cams = json.load(open(cams_json))['cameras']; done = []
    for name, c in sorted(cams.items()):
        if role != 'all' and c.get('role') != role: continue
        photo = cv2.imread(os.path.join(photo_dir, name + '.jpg')); H, W = photo.shape[:2]; D = W / W_OUT
        cam = cam_vector(c); cam[6] -= np.log(D); cam[8:] /= D; size = (int(round(W / D)), int(round(H / D)))
        ph = cv2.resize(photo, size, interpolation=cv2.INTER_AREA)
        paint, _ = shade(cam, size, parts, 'paint'); zeb, _ = shade(cam, size, parts, 'zebra')
        def lab(im, t):
            im = im.copy(); cv2.rectangle(im, (0, 0), (im.shape[1], 30), (0, 0, 0), -1); cv2.putText(im, t, (8, 21), 0, 0.65, (255, 255, 255), 2); return im
        short = name.replace('GT40REAL_', '')
        sheet = np.vstack([np.hstack([lab(ph, f'{short}: real photo ({c.get("role")})'), lab(paint, 'model from the solved camera')]),
                           np.hstack([lab(zeb, 'zebra (smooth unbroken stripes = clean panels)'), np.full_like(ph, 255)])])
        sheet = cv2.resize(sheet, (sheet.shape[1] // 2, sheet.shape[0] // 2), interpolation=cv2.INTER_AREA)
        p = os.path.join(out_dir, f'looks_{short}.jpg'); cv2.imwrite(p, sheet, [cv2.IMWRITE_JPEG_QUALITY, 85]); done.append(p)
        print(p, flush=True)
    return done


if __name__ == '__main__':
    a = sys.argv[1:]; run(a[0], a[1], a[2], a[3], a[4] if len(a) > 4 else 'holdout')
