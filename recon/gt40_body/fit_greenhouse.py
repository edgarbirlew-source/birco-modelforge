"""Fit the G5 greenhouse (windshield and side-glass outlines, A-pillar width) to the photos.

For photos 01, 02, 03, 07 and 08 (the ones that see the windshield or the side glass):
  1. glass in the photo = dark pixels (HSV value < 95) inside the car mask, in the greenhouse zone;
  2. the body surface is projected through the photo's solved camera, and its silhouette is aligned to the photo's car
     silhouette around the greenhouse with a 2D affine warp (ECC). The photos' car is not the spec car's size
     (Edgar's dimensions are kept), so the glass is fitted relative to the car's own outline, not in absolute pixels;
  3. the photo's glass splits into pieces at the body-coloured A-pillar: the windshield piece and the side-glass piece;
  4. the windshield and side-glass regions (regions5 form) are projected the same way and each is scored by its overlap
     (IoU) with its own photo piece, so the pillar's place is fitted, not only the glass area; Powell search over the
     parameters, A-pillar width held to 2.5-3 in and the windshield header kept off the roof.

usage: python -m recon.gt40_body.fit_greenhouse PHOTOS report_full8.json OUT [built_parts.pkl ...]
Writes OUT/greenhouse_fit.json (alignment, searches, scores per photo) and OUT/greenhouse_fit.jpg (photo windshield red,
photo side glass orange; model windshield outline green, side glass blue; first G5 | refit). With part pickles
(name -> {V, F}) it also scores the built glass meshes. FIT_SEARCH=0 skips the searches.
"""
import sys, os, json, pickle
import numpy as np, cv2
from scipy.spatial import cKDTree
from scipy.optimize import minimize
from . import views as VW, body2, run4, owner as OW, regions as RG, build, regions5 as R5

IN = VW.IN; DS = 4
VIEWS = ['01_front', '02_front_left', '03_left', '07_right_v2', '08_front_right']
KEYS = ['belt', 'top', 'sa', 'sb', 'sr', 'c0', 'c1', 'h0', 'h1', 'wb', 'pw']
SCALE = np.array([0.5, 0.5, 2, 0.3, 2, 2, 0.004, 2, 0.003, 0.5, 0.25])
G4 = dict(belt=1.6, top=2.6, sa=21.0, sb=1.45, sr=-12.5, c0=32.0, c1=0.012, h0=9.0, h1=0.006, wb=0.8, pw=2.75)


def body():
    spec, _ = OW.merge(None); b = body2.Body2(cab=body2.CAB5, crease=run4.CREASE, wheel_specs=OW.template_wheel_specs_for(spec))
    b.g3 = True; b.g4 = True; b.stripe_half_width = 5.05; b.wheel_specs = OW.wheel_specs(spec); return b


class Fit:
    def __init__(self, photos, report, b):
        self.b = b; zf = b.f['zf']
        S, U = np.meshgrid(np.linspace(0.05, 0.95, 1400), np.linspace(0, 1, 900), indexing='ij'); S, U = S.ravel(), U.ravel()
        P = b.eval(S, U); N = build.surface_normals(b, S, U)
        k = (P[:, 2] > 24) & (P[:, 0] > -20) & (P[:, 0] < 45); self.P, self.N = P[k], N[k]
        A, B = np.meshgrid(np.linspace(0, 1, 700), np.linspace(0, 1, 500), indexing='ij')
        X = b.eval(A.ravel(), B.ravel()); X = np.r_[X, X * [1, -1, 1]]
        V = {v['file'][13:-4]: v for v in VW.load(photos, report)}; self.d = {}; self.warp = {}
        for name in VIEWS:
            v = V[name]; w, h = v['size']; d = dict(v=v, W=w // DS, H=h // DS); self.d[name] = d
            img = cv2.imread(v['path']); dark = (cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 2] < 95) & v['mask']
            dark = cv2.resize(dark.astype(np.uint8), (d['W'], d['H']), interpolation=cv2.INTER_AREA) > 0
            gh = self.P[(self.P[:, 2] > zf(self.P[:, 0]) - 1.5) & (self.P[:, 0] > -16) & (self.P[:, 0] < 40)]
            roi0 = cv2.dilate(self.raster(name, gh).astype(np.uint8), np.ones((9, 9), np.uint8))
            # silhouette alignment around the greenhouse
            M = cv2.morphologyEx(self.raster(name, X).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            Ph = (cv2.resize(v['mask'].astype(np.uint8), (d['W'], d['H'])) > 0).astype(np.uint8)
            ys, xs = np.where(roi0); win = np.zeros_like(M)
            win[max(0, ys.min() - 40):ys.max() + 30, max(0, xs.min() - 40):xs.max() + 40] = 1
            a = cv2.GaussianBlur((M * win).astype(np.float32), (0, 0), 3); p = cv2.GaussianBlur((Ph * win).astype(np.float32), (0, 0), 3)
            _, wp = cv2.findTransformECC(p, a, np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE,
                                         (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), None, 5)
            self.warp[name] = wp
            Mw = self.raster(name, X); Mw = cv2.morphologyEx(Mw.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
            iou = lambda q: float((q & (Ph > 0) & (win > 0)).sum() / ((q | (Ph > 0)) & (win > 0)).sum())
            d['silhouette_iou'] = dict(camera=round(iou(M > 0), 3), aligned=round(iou(Mw), 3))
            d['roi'] = cv2.dilate(self.raster(name, gh).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
            d['glass'] = cv2.morphologyEx((dark & d['roi']).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) > 0
            C = np.asarray(v['C']).ravel() / IN; d['front'] = ((C - self.P) * self.N).sum(1) > 0
            # windshield and side glass apart: at full resolution the body-coloured pillar splits the photo's glass into
            # separate pieces; the windshield is the piece the first G5 windshield overlaps most, the others side glass
            roi_f = cv2.resize(d['roi'].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
            g = cv2.morphologyEx((cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 2] < 95).astype(np.uint8) & v['mask'] & roi_f,
                                 cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            n, lab, st, _ = cv2.connectedComponentsWithStats(g); big = [i for i in range(1, n) if st[i, 4] > 2000]
            small = lambda m: cv2.resize(m.astype(np.uint8), (d['W'], d['H']), interpolation=cv2.INTER_AREA) > 0
            ws0, _ = self.regions(G4, split=True); mws = self.raster(name, self.P[ws0 & d['front']])
            ov = {i: (small(lab == i) & mws).sum() for i in big}; iw = max(ov, key=ov.get)
            d['ws_photo'] = small(lab == iw); d['sg_photo'] = small(np.isin(lab, [i for i in big if i != iw]))

    def raster(self, name, X):
        d = self.d[name]; v = d['v']; K, R, t = np.array(v['K']), np.array(v['R']), np.asarray(v['t']).ravel()
        x = K @ (R @ (X * IN).T + t[:, None]); uv = (x[:2] / x[2]).T / DS
        if name in self.warp:   # model image point -> photo point (inverse of the ECC warp photo -> model)
            wi = np.linalg.inv(np.r_[self.warp[name], [[0, 0, 1]]]); uv = (wi[:2, :2] @ uv.T).T + wi[:2, 2]
        m = np.zeros((d['H'], d['W']), np.uint8); ui = np.round(uv).astype(int)
        ok = (ui[:, 0] >= 0) & (ui[:, 0] < d['W']) & (ui[:, 1] >= 0) & (ui[:, 1] < d['H']); m[ui[ok, 1], ui[ok, 0]] = 1
        return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0

    def regions(self, p, split=False):
        P, N, zf, zc = self.P, self.N, self.b.f['zf'], self.b.f['zc']; x, y, z = P[:, 0], np.abs(P[:, 1]), P[:, 2]
        sg = RG.smax(zf(x) + p['belt'] - z, z - (zc(x) - p['top']), x - (p['sa'] - (z - 30.5) * p['sb']), p['sr'] - x,
                     RG.facing(np.abs(N), 1, 1, 0.12), k=0.7) < 0
        sg &= (z > 28.5) & (x < 26.0)              # the cabin side only (not the side-facing tops of the front fenders)
        pts = P[sg]; dd = cKDTree(np.r_[pts, pts * [1, -1, 1]]).query(P)[0] if len(pts) else np.full(len(P), 99.)
        base = RG.smax(x - (p['c0'] - p['c1'] * y ** 2), (p['h0'] - p['h1'] * y ** 2) - x, (zf(x) + p['wb']) - z,
                       RG.facing(N, 2, 1, p.get('wf', 0.05)), k=0.8)
        ws = RG.smax(base, p['pw'] - dd, k=0.5) < 0
        return (ws, sg) if split else ws | sg

    def iou(self, name, M):
        d = self.d[name]; M = M & d['roi']; return float((M & d['glass']).sum() / max(1, (M | d['glass']).sum()))

    def score_split(self, p=None, X=None):
        """Windshield and side glass scored apart (this is what places the pillar): per photo the mean of the
        windshield IoU and the side-glass IoU; a photo without side glass in view (01) scores all model glass
        against its windshield."""
        out = {}
        for k, d in self.d.items():
            if X is None:
                ws, sg = self.regions(p, split=True); mw = self.raster(k, self.P[ws & d['front']]); ms = self.raster(k, self.P[sg & d['front']])
            else:
                mw, ms = self.raster(k, X[0]), self.raster(k, X[1])
            mw, ms = mw & d['roi'], ms & d['roi']
            j = lambda m, g: float((m & g).sum() / max(1, (m | g).sum()))
            out[k] = j(mw | ms, d['ws_photo']) if d['sg_photo'].sum() < 50 else 0.5 * (j(mw & ~ms, d['ws_photo']) + j(ms, d['sg_photo']))
        return out

    def fit(self, p0, evals=500, log=print):
        x0 = np.array([p0[k] for k in KEYS]); best = [1e9, None]

        def f(z):
            p = dict(zip(KEYS, x0 + z * SCALE)); p['pw'] = float(np.clip(p['pw'], 2.5, 3.0))
            pen = 10 * max(0, 0.8 - p['top']) + 0.2 * max(0, 6 - p['h0']) + 0.2 * max(0, p['h0'] - 12) \
                + 50 * max(0, p['h1'] - 0.012) + 50 * max(0, 0.004 - p['h1']) + 2 * max(0, -1.0 - p['belt'])
            v = -np.mean(list(self.score_split(p).values())) + pen
            if v < best[0]: best[0] = v; best[1] = p; self.best = p; log(f'  {-v:.4f} ' + json.dumps({k: round(float(q), 4) for k, q in p.items()}))
            return v
        minimize(f, np.zeros(len(KEYS)), method='Powell', options=dict(maxfev=evals, xtol=0.05, ftol=1e-4))
        return {k: float(v) for k, v in best[1].items()}


def overlay_split(F, ps, path):
    """Windshield and side glass apart: photo windshield red, photo side glass orange, model windshield outline green,
    model side glass outline blue; one row per photo, one column per parameter set."""
    rows = []
    for k, d in F.d.items():
        im = cv2.resize(cv2.imread(d['v']['path']), (d['W'] * 2, d['H'] * 2)); ys, xs = np.where(d['roi']); tiles = []
        for p in ps:
            ws, sg = F.regions(p, split=True); o = im.copy(); up = lambda m: cv2.resize(m.astype(np.uint8), (d['W'] * 2, d['H'] * 2), interpolation=cv2.INTER_NEAREST) > 0
            o[up(d['ws_photo'])] = (0, 0, 230); o[up(d['sg_photo'])] = (0, 140, 255); o = cv2.addWeighted(im, 0.5, o, 0.5, 0)
            for m, c in ((F.raster(k, F.P[ws & d['front']]), (0, 220, 0)), (F.raster(k, F.P[sg & d['front']]), (255, 60, 0))):
                cs, _ = cv2.findContours(cv2.morphologyEx(up(m & d['roi']).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cv2.drawContours(o, cs, -1, c, 2)
            o = o[max(0, 2 * ys.min() - 30):2 * ys.max() + 30, max(0, 2 * xs.min() - 30):2 * xs.max() + 30]
            tiles.append(cv2.resize(o, (620, int(620 * o.shape[0] / o.shape[1]))))
        h = min(t.shape[0] for t in tiles); rows.append(np.hstack([t[:h] for t in tiles]))
    w = min(r.shape[1] for r in rows); cv2.imwrite(path, np.vstack([r[:, :w] for r in rows]), [cv2.IMWRITE_JPEG_QUALITY, 88])


def used_params():
    g = R5.GH
    return dict(belt=g['sg_belt'], top=g['sg_top'], sa=g['sg_front'], sb=g['sg_rake'], sr=g['sg_rear'], c0=g['cowl'],
                c1=g['cowl_sweep'], h0=g['header'], h1=g['header_sweep'], wb=g['ws_belt'], pw=R5.PILLAR_W)


def main():
    photos, report, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    F = Fit(photos, report, body())
    mean = lambda s: round(float(np.mean(list(s.values()))), 4)
    row = lambda s: dict(mean=mean(s), **{k: round(v, 3) for k, v in s.items()})
    rep = dict(views=VIEWS, method=__doc__.strip().split('\n\n')[1],
               silhouette_alignment={k: dict(warp=np.round(F.warp[k], 4).tolist(), **F.d[k]['silhouette_iou']) for k in VIEWS},
               params_first_G5=G4, params_used=used_params(), searches={})
    if os.environ.get('FIT_SEARCH', '1') == '1':      # two searches from different starts
        for tag, st in (('from_first_G5', dict(G4, sa=18.0, sb=2.0, h0=8.0, h1=0.008)), ('from_area_fit', dict(used_params(), sa=22.55, sb=2.39, h0=6.07, h1=0.0108))):
            p = F.fit(st); rep['searches'][tag] = dict(start=st, result=p, score=row(F.score_split(p)))
    rep['outline_score_first_G5'] = row(F.score_split(G4)); rep['outline_score_used'] = row(F.score_split(used_params()))
    masks = [{k: F.raster(k, F.P[F.regions(q) & F.d[k]['front']]) for k in VIEWS} for q in (G4, used_params())]
    for pk in sys.argv[4:]:
        import trimesh
        P = pickle.load(open(pk, 'rb'))
        pts = lambda pre: np.vstack([trimesh.sample.sample_surface_even(trimesh.Trimesh(v['V'], v['F']), 60000)[0] for k, v in P.items() if k.startswith(pre)])
        X = (pts('glass_windshield'), pts('glass_side_glass'))
        rep['built_glass_score_' + os.path.basename(pk)[:-4]] = row(F.score_split(X=X))
    overlay_split(F, [G4, used_params()], os.path.join(out, 'greenhouse_fit.jpg'))
    json.dump(rep, open(os.path.join(out, 'greenhouse_fit.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if 'score' in k or k == 'searches'}, indent=1, default=float))


if __name__ == '__main__':
    main()
