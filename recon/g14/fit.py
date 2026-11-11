"""G14 step 1: fit the smooth base body (recon.g14.body) jointly with the cameras to the fitted photos' outlines.

Same data and loss as recon.g9.fit (outline chamfer per photo, spec wheels as fixed geometry, spec size), but the shape
is the 144-number smooth body instead of an offset lattice, so the result cannot wrinkle. Hold-out photos are never
loaded. Output has the recon.g9.fit layout (fit_mesh.npz, fit.json), so recon.g9.build / holdout run unchanged.

usage: python -m recon.g14.fit PHOTO_DIR MASK_DIR CAMERAS_JSON VEHICLE_TYPE OUT_DIR [ITERS]
"""
import os, sys, json, time
import numpy as np, torch, trimesh
from ..g9 import geom as G, cameras as CM, solve as SV
from ..g9.fit import load_cams, pp_sd
from .body import SmoothBody
from .two_piece import TwoPieceBody, union

T = G.T
SPEC = SV.SPEC
HUBER = float(os.environ.get('G14_HUBER', 8.0))   # px; larger = the outline loss leans harder on the worst-fitting stretches (per-photo gates)


class Detail:
    """G14 step 11: a local detail layer on the smooth body. Gaussian bumps on a grid (spacing s, width s) inside the
    edit boxes G14_DETAIL_BOX ('x0,y0,z0,x1,y1,z1;...' inches), each pushing the surface along the accepted surface's
    normal at its centre by its amplitude a (inches). It reaches local misses (cowl at the mirror base, fender
    shoulders, nose corners) that the 144 smooth-body controls cannot, without touching anything outside the boxes.
    Mirrored left/right (bumps come in pairs sharing one amplitude)."""
    def __init__(self, c, n, s, reg):
        self.c, self.n, self.s, self.reg = c, n, s, reg
        self.a = torch.zeros(len(c), dtype=T, requires_grad=True)
        self.ct = torch.tensor(c, dtype=T); self.nt = torch.tensor(n, dtype=T)

    @staticmethod
    def from_env(Va, F):
        box = os.environ.get('G14_DETAIL_BOX')
        if not box: return None
        s = float(os.environ.get('G14_DETAIL_S', 4.0))
        boxes = [[float(x) for x in seg.split(',')] for seg in box.split(';') if seg.strip()]
        from scipy.spatial import cKDTree
        Nv = CM.vertex_normals(Va, F); tree = cKDTree(Va); C = []; N = []
        for b in boxes:
            lo, hi = np.array(b[:3]), np.array(b[3:])
            g = np.stack(np.meshgrid(*[np.arange(lo[i], hi[i] + 1e-6, s) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
            d, i = tree.query(g)
            for p, dd in zip(g, d):
                if dd > 0.6 * s: continue
                # snap the bump centre onto the surface and take the surface normal there
                nb = tree.query_ball_point(p, s)
                q = Va[nb].mean(0); n = Nv[nb].mean(0); n /= np.linalg.norm(n) + 1e-12
                if q[1] < -1e-3: continue                  # left side only; the right side is its mirror
                C.append(q); N.append(n)
        C = np.array(C); N = np.array(N)
        # merge centres closer than half the spacing (several grid points snap to the same patch)
        keep = []; t2 = cKDTree(C)
        for k in range(len(C)):
            if all(j >= k for j in t2.query_ball_point(C[k], 0.5 * s)) or not keep: keep.append(k)
        C, N = C[keep], N[keep]
        return Detail(C, N, s, float(os.environ.get('G14_DETAIL_REG', 0.5)))

    def _pairs(self, X, lib):
        # left bump at c (y >= 0) and its mirror at (x, -y, z) with the normal mirrored
        m = lib.tensor([1.0, -1.0, 1.0], dtype=T) if lib is torch else np.array([1.0, -1.0, 1.0])
        return ((self.ct, self.nt), (self.ct * m, self.nt * m)) if lib is torch else ((self.c, self.n), (self.c * m, self.n * m))

    def disp_t(self, X):
        out = 0
        for c, n in self._pairs(X, torch):
            Xd = X.detach(); w = torch.exp(-((Xd[:, None, :] - c[None]) ** 2).sum(-1) / (2 * self.s ** 2))
            w = torch.where(w > 1e-3, w, torch.zeros_like(w))
            out = out + (w * self.a[None]) @ n
        return out

    def disp(self, X):
        a = self.a.detach().numpy(); out = np.zeros_like(X)
        for c, n in self._pairs(X, np):
            for k0 in range(0, len(c), 64):
                w = np.exp(-((X[:, None, :] - c[None, k0:k0 + 64]) ** 2).sum(-1) / (2 * self.s ** 2)); w[w < 1e-3] = 0
                out += (w * a[None, k0:k0 + 64]) @ n[k0:k0 + 64]
        return out


def fixed_detail():
    """G14_DETAIL_FIXED=detail.npz[;detail2.npz]: accepted detail layers from earlier runs, applied as they are (frozen)
    under any new detail layer, so a new zone is fitted on top of the accepted bumps (step 14, issue #76)."""
    out = []
    for f in [x for x in os.environ.get('G14_DETAIL_FIXED', '').split(';') if x.strip()]:
        z = np.load(f); d = Detail(z['c'], z['n'], float(z['s']), 0.0)
        with torch.no_grad(): d.a = torch.tensor(z['a'], dtype=T)
        out.append(d); print(f'fixed detail layer {f}: {len(d.c)} bumps', flush=True)
    return out


def weld(V, F):
    m = trimesh.Trimesh(V, F, process=False); m.merge_vertices(digits_vertex=6)
    m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    return np.asarray(m.vertices), np.asarray(m.faces)


def run(photo_dir, mask_dir, cams_json, vtype, out, iters=400):
    os.makedirs(out, exist_ok=True); torch.set_num_threads(4)
    cj = load_cams(cams_json); names = sorted(cj)
    two = os.environ.get('G14_PIECES', '1') == '2'
    if two:   # step 2: lower body + cabin meeting at a crease (recon.g14.two_piece)
        body = TwoPieceBody(SPEC, vtype, K=int(os.environ.get('G14_K', 12)), Kc=int(os.environ.get('G14_KC', 10)),
                            J=int(os.environ.get('G14_J', 0))).from_type()
        if os.environ.get('G14_INIT'): body.load(np.load(os.environ['G14_INIT']))
    else:
        body = SmoothBody(SPEC, KU=int(os.environ.get('G14_KU', 16)), M=int(os.environ.get('G14_M', 8))).from_type(vtype)
    if not two and os.environ.get('G14_INIT'):
        C0 = np.load(os.environ['G14_INIT'])['C']
        if C0.shape == tuple(body.C.shape):
            with torch.no_grad(): body.C.copy_(torch.tensor(C0, dtype=T))
        else:   # a finer body starts from a coarser fit: same surface, re-expressed in the finer controls
            b0 = SmoothBody(SPEC, KU=C0.shape[0], M=C0.shape[1] - 1)
            body.from_g(b0.g(torch.tensor(C0, dtype=T)).detach().numpy())
    F = body.F
    views = []
    for n in names:
        _, m = SV.load(photo_dir, mask_dir, n); size = (m.shape[1], m.shape[0])
        views.append(dict(name=n, size=size, mp=torch.tensor(G.contour_points(m, 4), dtype=T), cam0=torch.tensor(cj[n]['cam'], dtype=T),
                          unit=torch.tensor([0.004, 0.004, 0.004, 1.0, 1.0, 1.0, 0.01, 0.005, 0.003 * size[0], 0.003 * size[0]], dtype=T),
                          z=torch.zeros(10, dtype=T, requires_grad=True), pp_sd=pp_sd(size)))
    # G14 camera step: an outline alone barely separates focal length from camera distance, and a wrong pair bends the
    # perspective the body is fitted to. G14_FOCAL_PRIOR='PX,SD[,ASPECT]' pulls each uncropped photo (image aspect equal to
    # ASPECT, default 4:3, either orientation) to the lens's focal length PX (pixels at the long side), SD in log units.
    fp = os.environ.get('G14_FOCAL_PRIOR')
    if fp:
        a = [float(x) for x in fp.split(',')]; asp = a[2] if len(a) > 2 else 4 / 3
        for v in views:
            w, h = v['size']
            if abs(max(w, h) / min(w, h) - asp) < 0.01:
                v['f_prior'] = (float(np.log(a[0])), a[1])
                # start at the prior: move the camera along its axis so the car keeps its size in the photo
                from scipy.spatial.transform import Rotation
                c = v['cam0'].numpy().copy(); R = Rotation.from_rotvec(c[:3]).as_matrix(); ax = R.T @ np.array([0, 0, 1.0])
                d = float(np.dot(np.array([0, 0, 20.0]) - c[3:6], ax)); r = a[0] / np.exp(c[6])
                c[3:6] = c[3:6] + ax * d * (1 - r); c[6] = np.log(a[0]); v['cam0'] = torch.tensor(c, dtype=T)
        print('focal prior on', [v['name'] for v in views if v.get('f_prior')], flush=True)
    from ..g9 import export as X
    Wv, Wf, off = [], [], len(body.vertices().detach())
    for _, Vw, Fw, *_ in X.wheels(SPEC, np.array([0, 0, 0])): Wv.append(Vw); Wf.append(Fw + off); off += len(Vw)
    Wvt = torch.tensor(np.concatenate(Wv), dtype=T); Fall = np.concatenate([F, np.concatenate(Wf)])
    fz = os.environ.get('G14_FREEZE', '')        # 'lower' or 'cabin': fine-tune only the other piece
    tp = (body.cabin.params if fz == 'lower' else body.lower.params if fz == 'cabin' else body.params) if two else [body.C]
    opt = torch.optim.Adam([{'params': tp, 'lr': float(os.environ.get('G14_LR', 0.08 if two else 0.004))},
                            {'params': [v['z'] for v in views], 'lr': float(os.environ.get('G9_LR_CAM', 0.03))}])
    reg_w = float(os.environ.get('G14_REG', 50.0)); hist = []; t0 = time.time()
    # step 3: the cabin's visible edges (its rim and the crease where it meets the lower body: windscreen frame, roof
    # sides, glass base) are pulled to edges inside the photo's cut-out. The outer outline alone does not see the roof
    # width or the windscreen base in most views; the photos show them as strong interior edges.
    w_edge = float(os.environ.get('G14_EDGE', 0)) if two else 0.0
    if w_edge > 0:
        for v in views:
            img, m = SV.load(photo_dir, mask_dir, v['name'])
            wd = os.environ.get('G14_EDGE_WIN')
            # step 20: the cabin's edges pulled to the WINDOW outlines (recon.g14.winmasks) instead of every image edge:
            # the beltline and the roof edge are the window borders; stripe, roundel and reflection edges are not
            v['edt'] = edge_field_win(os.path.join(wd, v['name'] + '.png'), m) if wd else edge_field(img, m)
    # fairness on the surface itself (thin-plate: |L L V|^2 with the umbrella Laplacian of the welded grid): the
    # coefficient penalty alone lets ripples ring around sharp features (cabin, A-pillars); this term sees them directly
    w_fair = float(os.environ.get('G14_FAIR', 0)); Lsp = None
    if w_fair > 0:
        import scipy.sparse as sp
        V0 = body.vertices().detach().numpy(); _, inv = np.unique(np.round(V0, 6), axis=0, return_inverse=True); inv = inv.ravel()
        rep = inv.max() + 1; Fw_ = inv[F]; E = np.unique(np.sort(np.concatenate([Fw_[:, [0, 1]], Fw_[:, [1, 2]], Fw_[:, [2, 0]]]), 1), axis=0)
        E = E[E[:, 0] != E[:, 1]]; A = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(rep, rep)).tocsr()
        Lw = (sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A - sp.eye(rep)).tocoo()
        Lsp = torch.sparse_coo_tensor(np.vstack([Lw.row, Lw.col]), Lw.data, Lw.shape, dtype=T)
        # one representative grid vertex per welded vertex
        first = np.full(rep, -1); first[inv[::-1]] = np.arange(len(V0))[::-1]; rep_idx = torch.as_tensor(first)
    # PROJECT HEAD 2026-11-10: protect accepted geometry during a local refit (engine.trust.lock). G14_LOCK_FROM = the
    # accepted fit_mesh.npz (same body settings); G14_EDIT_BOX = 'x0,y0,z0,x1,y1,z1;...' inches. Every fit-grid vertex
    # outside the boxes (plus a G14_LOCK_BAND blend band) is held on the accepted surface, so a fix to one region cannot
    # trade away another. Hold the cameras too with G9_LR_CAM=0 (cameras stay at the accepted estimates).
    lock = None
    if os.environ.get('G14_LOCK_FROM'):
        from engine.trust.lock import region_mask
        acc = TwoPieceBody(SPEC, vtype, K=body.lower.K, Kc=body.cabin.K, J=body.J).from_type() if two else \
            SmoothBody(SPEC, KU=body.KU, M=body.M).from_type(vtype)
        if two: acc.load(np.load(os.environ['G14_LOCK_FROM']))
        else:
            with torch.no_grad(): acc.C.copy_(torch.tensor(np.load(os.environ['G14_LOCK_FROM'])['C'], dtype=T))
        Vacc = acc.vertices().detach(); Va = Vacc.numpy()
        boxes = [(np.array(b[:3]), np.array(b[3:])) for b in
                 ([float(x) for x in seg.split(',')] for seg in os.environ.get('G14_EDIT_BOX', '').split(';') if seg.strip())]
        ed = region_mask(Va, boxes=boxes); band = float(os.environ.get('G14_LOCK_BAND', 3.0))
        from scipy.spatial import cKDTree
        dd = cKDTree(Va[ed]).query(Va)[0] if ed.any() else np.full(len(Va), np.inf)
        lock = dict(idx=torch.as_tensor(np.where(dd > band)[0]), V=Vacc, w=float(os.environ.get('G14_LOCK_W', 1e3)), ed=ed, band=band, Va=Va, boxes=boxes)
        print(f'lock: {len(lock["idx"])} of {len(Va)} fit vertices held on the accepted surface; editable {int(ed.sum())}', flush=True)
    fixed = fixed_detail()
    V0 = body.vertices().detach().numpy()
    for fd in fixed: V0 = V0 + fd.disp(V0)
    detail = Detail.from_env(V0, F)
    if detail is not None:
        opt.add_param_group({'params': [detail.a], 'lr': float(os.environ.get('G14_DETAIL_LR', 0.05))})
        print(f'detail layer: {len(detail.c)} bumps, spacing {detail.s} in', flush=True)
    # step 16 (issue #76): photo consistency inside G14_CONSIST_BOX (recon.g14.consist) sees depth the outline cannot
    cons = None
    if os.environ.get('G14_CONSIST_BOX'):
        from .consist import Consist, boxes_from
        cons = Consist(views, photo_dir, mask_dir, np.concatenate([V0, Wvt.numpy()]), Fall, len(V0), boxes_from(os.environ['G14_CONSIST_BOX']))
        w_cons = float(os.environ.get('G14_CONSIST_W', 20.0))
        with torch.no_grad(): print('consistency at start', round(float(cons.loss(torch.cat([torch.tensor(V0, dtype=T), Wvt]))), 4), flush=True)
    for it in range(iters):
        Vb = body.vertices()
        for fd in fixed: Vb = Vb + fd.disp_t(Vb)
        if detail is not None: Vb = Vb + detail.disp_t(Vb)
        V = torch.cat([Vb, Wvt])
        if it % 10 == 0:
            Vn = V.detach().numpy(); Nn = CM.vertex_normals(Vn, Fall)
            for v in views:
                v['rim'], _ = CM.rim_vertices((v['cam0'] + v['unit'] * v['z']).detach().numpy(), Vn, Fall, Nn, v['size'])
                if w_edge > 0: v['cedge'] = cabin_edge_vertices((v['cam0'] + v['unit'] * v['z']).detach().numpy(), Vn, Fall, Nn, v['size'], body)
        loss_sil = 0; loss_cam = 0
        for v in views:
            cam = v['cam0'] + v['unit'] * v['z']
            uv, _ = G.project_t(cam, V[torch.as_tensor(v['rim'])], v['size'])
            w, h = v['size']; keep = (uv[:, 0] > 3) & (uv[:, 1] > 3) & (uv[:, 0] < w - 4) & (uv[:, 1] < h - 4)
            if keep.sum() > 10: loss_sil = loss_sil + CM.chamfer(v['mp'], uv[keep], k=HUBER)[0]
            if w_edge > 0 and len(v['cedge']) > 10:
                uv_e, _ = G.project_t(cam, V[torch.as_tensor(v['cedge'])], v['size'])
                loss_sil = loss_sil + w_edge * sample_edge(v['edt'], uv_e, v['size'])
            if v.get('f_prior') is not None:      # focal prior (G14_FOCAL_PRIOR): log-focal pulled to the lens's known value
                loss_cam = loss_cam + ((cam[6] - v['f_prior'][0]) / v['f_prior'][1]) ** 2 * 0.5
            loss_cam = loss_cam + (cam[7] / 0.05) ** 2 * 0.5 + ((cam[8] / (v['pp_sd'] * w)) ** 2 + (cam[9] / (v['pp_sd'] * w)) ** 2) * 0.5 + (v['z'] ** 2).sum() * 0.01
        L = Vb[:, 0].max() - Vb[:, 0].min(); W = Vb[:, 1].max() - Vb[:, 1].min(); H = Vb[:, 2].max()
        size_pen = ((L - SPEC['length']) / (0.01 * SPEC['length'])) ** 2 + ((W - SPEC['width']) / (0.01 * SPEC['width'])) ** 2 + ((H - SPEC['height']) / (0.01 * SPEC['height'])) ** 2
        # ground: the body bottom stays above the road
        ground = torch.relu(-Vb[:, 2]).pow(2).mean() * 10
        fair = torch.zeros((), dtype=T)
        if Lsp is not None:
            Vw = Vb[rep_idx]; LV = torch.sparse.mm(Lsp, Vw); fair = torch.sparse.mm(Lsp, LV).pow(2).sum(1).mean()
        loss = (loss_sil + loss_cam) / len(views) + reg_w * body.smooth() + size_pen + ground + w_fair * fair
        if detail is not None:
            loss = loss + detail.reg * detail.a.pow(2).mean()
        lc = torch.zeros((), dtype=T)
        if cons is not None:
            lc = cons.loss(V); loss = loss + w_cons * lc
        if lock is not None:
            loss = loss + lock['w'] * (Vb[lock['idx']] - lock['V'][lock['idx']]).pow(2).sum(1).mean()
        opt.zero_grad(); loss.backward(); opt.step(); hist.append(float(loss.detach()))
        if it % 20 == 0:
            print(f'it {it} loss {float(loss):.2f} sil {float(loss_sil) / len(views):.2f} size {float(size_pen):.2f} reg {float(body.smooth()):.4f} fair {float(fair):.5f} cons {float(lc):.4f} '
                  f'L {float(L):.1f} W {float(W):.1f} H {float(H):.1f} {time.time() - t0:.0f}s', flush=True)
    cams = {v['name']: dict(cam=(v['cam0'] + v['unit'] * v['z']).detach().numpy().tolist(), tyres=[]) for v in views}
    lock_rep = None
    if lock is not None:
        from engine.trust.lock import check_vertices
        lock_rep = check_vertices(lock['Va'], body.vertices().detach().numpy(), lock['ed'], band=lock['band'], tol=0.04)
        lock_rep.update(edit_boxes_in=[[b[0].tolist(), b[1].tolist()] for b in lock['boxes']], accepted=os.environ['G14_LOCK_FROM'])
        json.dump(lock_rep, open(os.path.join(out, 'lock.json'), 'w'), indent=1)
        print('lock check (fit grid, 0.04 in):', lock_rep, flush=True)
    if detail is not None:
        np.savez_compressed(os.path.join(out, 'detail.npz'), c=detail.c, n=detail.n, a=detail.a.detach().numpy(), s=detail.s)
        print('detail amplitudes (in): max', float(detail.a.detach().abs().max()), 'p90', float(np.percentile(np.abs(detail.a.detach().numpy()), 90)), flush=True)
    if two:
        save_two(body, out, detail, fixed); json.dump(dict(cameras=cams, hist=hist[::5], vehicle_type=vtype, pieces=2,
                                            controls=int(sum(c.numel() for c in body.params))), open(os.path.join(out, 'fit.json'), 'w'))
        print('done', flush=True); return
    # the saved surface is sampled finer than the fit grid (same controls), so no facets show in the zebra
    fine = SmoothBody(SPEC, KU=body.KU, M=body.M, NU=int(os.environ.get('G14_OUT_NU', 301)), NP=int(os.environ.get('G14_OUT_NP', 91)))
    V, Fw = weld(fine.vertices(body.C.detach()).detach().numpy(), fine.F)
    cams = {v['name']: dict(cam=(v['cam0'] + v['unit'] * v['z']).detach().numpy().tolist(), tyres=[]) for v in views}
    np.savez_compressed(os.path.join(out, 'fit_mesh.npz'), V=V, F=Fw, C=body.C.detach().numpy())
    json.dump(dict(cameras=cams, hist=hist[::5], vehicle_type=vtype, controls=int(body.C.numel())), open(os.path.join(out, 'fit.json'), 'w'))
    print('done', flush=True)


EDGE_SCALE = 0.5   # the edge field is kept at half resolution


def edge_field(img, m, erode_px=12):
    """distance (px, full resolution) to the nearest strong edge inside the cut-out, away from its outline"""
    import cv2
    from scipy.ndimage import distance_transform_edt
    s = EDGE_SCALE; im = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    mm = cv2.resize(m.astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
    g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), 1.5); e = cv2.Canny(g, 30, 90)
    e[cv2.erode(mm, np.ones((erode_px, erode_px), np.uint8)) == 0] = 0
    return torch.tensor(distance_transform_edt(e == 0) / s, dtype=torch.float32)


def edge_field_win(path, m, outline_px=4):
    """distance (px, full resolution) to the nearest window-segment border, borders on the car outline left out; a
    photo with no window segment gives a flat field (no pull)"""
    import cv2
    from scipy.ndimage import distance_transform_edt
    s = EDGE_SCALE; w = cv2.imread(path, 0)
    w = cv2.resize((w > 127).astype(np.uint8), None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
    mm = cv2.resize(m.astype(np.uint8), (w.shape[1], w.shape[0]), interpolation=cv2.INTER_NEAREST)
    e = cv2.morphologyEx(w, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    e &= cv2.erode(mm, np.ones((2 * outline_px + 1, 2 * outline_px + 1), np.uint8)) > 0
    if not e.any(): return torch.zeros(w.shape, dtype=torch.float32)
    return torch.tensor(distance_transform_edt(~e) / s, dtype=torch.float32)


def sample_edge(edt, uv, size, k=6.0):
    """mean Huber distance to the nearest photo edge at projected points (bilinear, differentiable in uv)"""
    w, h = size; g = torch.stack([uv[:, 0] / (w - 1) * 2 - 1, uv[:, 1] / (h - 1) * 2 - 1], 1).float()[None, None]
    d = torch.nn.functional.grid_sample(edt[None, None], g, align_corners=True, padding_mode='border')[0, 0, 0].double()
    tr = os.environ.get('G14_EDGE_TRUNC')
    if tr: d = torch.clamp(d, max=float(tr))      # a vertex far from every window border is not pulled at all
    return CM.huber(d, k).mean()


def cabin_edge_vertices(cam, V, F, N, size, body, D=4):
    """cabin vertices that are seen in this photo and lie on a cabin edge: its rim (grazing view) or the crease where it
    meets the lower body (a neighbouring pixel shows the lower body)"""
    import cv2
    c = np.array(cam, float); c[6] -= np.log(D); c[8:] /= D; sz = (size[0] // D, size[1] // D)
    uv, z = G.project(c, V, sz); ids = G.raster_mesh(uv, z, F, sz, ids=True)
    nl = len(body.lower.F); nb = len(body.F)
    is_cab = (ids >= nl) & (ids < nb); is_low = (ids >= 0) & (ids < nl)
    near_low = cv2.dilate(is_low.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    lo, hi = body.split, body.split + body.cabin.nv
    idx = np.arange(lo, hi); q = np.round(uv[idx]).astype(int); w, h = sz
    ok = (q[:, 0] >= 1) & (q[:, 1] >= 1) & (q[:, 0] < w - 1) & (q[:, 1] < h - 1) & (z[idx] > 1)
    idx, q = idx[ok], q[ok]
    vis = is_cab[q[:, 1], q[:, 0]]
    vd = V[idx] - G.cam_centre(cam); vd /= np.linalg.norm(vd, axis=1, keepdims=True)
    rim = np.abs((vd * N[idx]).sum(1)) < 0.25
    crease = near_low[q[:, 1], q[:, 0]]
    return idx[vis & (rim | crease)]


def save_two(body, out, detail=None, fixed=()):
    """both pieces resampled finer (same controls), then their boolean union: the crease where they meet is exact"""
    fine = body.resampled(int(os.environ.get('G14_OUT_NS', 321)), int(os.environ.get('G14_OUT_NT', 121)))
    V = fine.vertices().detach().numpy(); s = fine.split
    for fd in fixed: V = V + fd.disp(V)
    if detail is not None: V = V + detail.disp(V)
    Vu, Fu = union([V[:s], V[s:]], [fine.F[fine.piece_faces[0]], fine.F[fine.piece_faces[1]] - s])
    if not trimesh.Trimesh(Vu, Fu).is_volume: print('WARNING: the union is not a clean solid (pieces touch)', flush=True)
    body.save(os.path.join(out, 'fit_mesh.npz'), Vu, Fu)


def resample(fit_dir, out_dir):
    """rewrite a fit's mesh at the output resolution (same controls, same cameras)"""
    import shutil
    os.makedirs(out_dir, exist_ok=True); C = np.load(os.path.join(fit_dir, 'fit_mesh.npz'))['C']
    fine = SmoothBody(SPEC, KU=C.shape[0], M=C.shape[1] - 1, NU=int(os.environ.get('G14_OUT_NU', 301)), NP=int(os.environ.get('G14_OUT_NP', 91)))
    V, F = weld(fine.vertices(torch.tensor(C, dtype=T)).detach().numpy(), fine.F)
    np.savez_compressed(os.path.join(out_dir, 'fit_mesh.npz'), V=V, F=F, C=C); shutil.copy(os.path.join(fit_dir, 'fit.json'), out_dir)


if __name__ == '__main__':
    if sys.argv[1] == 'resample': resample(sys.argv[2], sys.argv[3]); sys.exit()
    a = sys.argv[1:]
    run(a[0], a[1], a[2], a[3], a[4], iters=int(a[5]) if len(a) > 5 else 400)
