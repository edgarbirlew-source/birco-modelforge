"""G9 step 3b: refine ONE body jointly on all fitted photos (shape + cameras), starting from the visual hull.

Shape: the smoothed hull surface (marching cubes of the Gaussian-smoothed signed distance) moved along its normals by
a smooth offset d(x) = cubic B-spline lattice (6 in spacing), left-right symmetric by construction (the lattice is
mirrored about y = 0). Cameras: each photo's 10 numbers keep moving (recon.g9.cameras units and priors).
Loss: per photo, symmetric chamfer between the cut-out outline and the shape's silhouette rim (px, Huber), the tyre
terms, lattice smoothness (second differences, both directions x 3 axes) and a small size penalty on the offsets.
The hold-out photos are never loaded here.

usage: python -m recon.g9.fit PHOTO_DIR MASK_DIR CAMERAS_FIT_JSON HULL_NPZ OUT_DIR
"""
import os, sys, json, time
import numpy as np, torch, cv2
from scipy.ndimage import gaussian_filter
from . import geom as G, cameras as CM, hull as HL, solve as SV
from ..g7.tbody import bspline_matrix

T = G.T
SPEC = SV.SPEC
LAT = 6.0
W_TY = float(os.environ.get('G9_WTY', 1.0))   # weight of the tyre terms in the joint fit


class Lattice:
    def __init__(self, V, lo, hi, step=LAT):
        self.step = step
        self.nx = int(np.ceil((hi[0] - lo[0]) / step)) + 3; self.x0 = lo[0] - step
        ymax = max(abs(lo[1]), abs(hi[1])) + step; self.nyh = int(np.ceil(ymax / step)) + 1   # nodes at y = 0, step, ...
        self.nz = int(np.ceil((hi[2] - lo[2]) / step)) + 3; self.z0 = lo[2] - step
        nyf = 2 * self.nyh - 1; y0 = -(self.nyh - 1) * step
        Bx = bspline_matrix(self.nx, self.x0, step, V[:, 0]); By = bspline_matrix(nyf, y0, step, V[:, 1]); Bz = bspline_matrix(self.nz, self.z0, step, V[:, 2])
        # 4 x 4 x 4 non-zero weights per vertex
        def nz(B):
            idx = np.argsort(-B, 1)[:, :4]; return idx, np.take_along_axis(B, idx, 1)
        (ix, wx), (iy, wy), (iz, wz) = nz(Bx), nz(By), nz(Bz)
        # full-lattice y index -> half index (mirror)
        iyh = np.abs(iy - (self.nyh - 1))
        I = (ix[:, :, None, None] * self.nyh + iyh[:, None, :, None]) * self.nz + iz[:, None, None, :]
        W = wx[:, :, None, None] * wy[:, None, :, None] * wz[:, None, None, :]
        self.I = torch.tensor(I.reshape(len(V), -1)); self.W = torch.tensor(W.reshape(len(V), -1), dtype=T)
        self.C = torch.zeros((self.nx, self.nyh, self.nz), dtype=T, requires_grad=True)

    def d(self):
        return (self.C.reshape(-1)[self.I] * self.W).sum(1)

    def smooth(self):
        C = self.C; s = 0
        for ax in range(3):
            d2 = torch.diff(C, n=2, dim=ax); s = s + (d2 ** 2).mean()
        # across y = 0: the mirrored neighbour
        s = s + ((C[:, 1] - C[:, 0]) ** 2).mean() * 0.0
        return s


def start_mesh(hull_npz, smooth_in=2.0):
    h = np.load(hull_npz); occ = h['occ']; axes = (h['xs'], h['ys'], h['zs']); step = axes[0][1] - axes[0][0]
    phi = HL.sdf(occ, step)
    V, F = HL.mesh(phi, axes, smooth=smooth_in)
    return V, F


def remesh(V, F, step=1.0, smooth=1.0):
    """re-mesh a (possibly folded) deformed surface: voxelise, fill, smooth signed distance, marching cubes."""
    import trimesh
    m = trimesh.Trimesh(V, F, process=False)
    vox = m.voxelized(step).fill()
    occ = vox.matrix.copy(); org = vox.transform[:3, 3]
    occ = np.pad(occ, 3); org = org - 3 * step
    axes = tuple(org[i] + step * np.arange(occ.shape[i]) for i in range(3))
    return HL.mesh(HL.sdf(occ, step), axes, smooth=smooth)


def pp_sd(size):
    """principal-point prior (fraction of width). A frame that is not a sensor aspect (4:3, 3:2, 16:9) was cropped, so
    its principal point can be anywhere near the middle: the prior is loosened (G9_PP_CROP, default 0.02 = off)."""
    a = max(size) / min(size)
    std = min(abs(a - r) for r in (4 / 3, 3 / 2, 16 / 9)) < 0.01
    return 0.02 if std else float(os.environ.get('G9_PP_CROP', 0.02))


def load_cams(path):
    j = json.load(open(path))
    if 'cameras' in j and isinstance(j['cameras'], dict):
        c = j['cameras']; ty = j.get('tyres', {})
        return {n: dict(cam=(v['cam'] if isinstance(v, dict) else v), tyres=(v.get('tyres', []) if isinstance(v, dict) else ty.get(n, []))) for n, v in c.items()}
    return {n: dict(cam=v['cam'], tyres=v.get('tyres', [])) for n, v in j.items()}


def run(photo_dir, mask_dir, cams_json, start, out, lat=LAT, iters=160, tyres_json=None, w_size=1.0, lr_shape=float(os.environ.get('G9_LR_SHAPE', 0.08))):
    os.makedirs(out, exist_ok=True); torch.set_num_threads(4)
    cj = load_cams(cams_json); names = sorted(cj)
    found = json.load(open(tyres_json)) if tyres_json else {}
    if start == 'proxy':
        V0, F = SV.proxy_mesh(SPEC)
    else:
        z = np.load(start)
        if 'V' not in z: raise SystemExit('start npz needs V, F')
        V0, F = remesh(z['V'], z['F'], step=float(os.environ.get('G9_REMESH', 1.5)), smooth=1.0)
    if os.environ.get('G9_WHEELS', '0') == '1':
        # the start shape's own tyre blobs (carved from the photos) are cut away: the spec wheels stand in for them
        from .build import cut_tyres
        V0, F = cut_tyres(V0, F, SPEC, grow=0.3); V0, F = remesh(V0, F, step=float(os.environ.get('G9_REMESH', 1.5)), smooth=1.0)
    N0 = CM.vertex_normals(V0, F)
    print('start mesh', len(V0), len(F), 'lattice', lat, flush=True)
    lt = Lattice(V0, V0.min(0), V0.max(0), step=lat)
    views = []
    for n in names:
        _, m = SV.load(photo_dir, mask_dir, n)
        size = (m.shape[1], m.shape[0])
        views.append(dict(name=n, size=size, mask=m, mp=torch.tensor(G.contour_points(m, 4), dtype=T),
                          cam0=torch.tensor(cj[n]['cam'], dtype=T), tyres=cj[n]['tyres'], found=found.get(n, []),
                          unit=torch.tensor([0.004, 0.004, 0.004, 1.0, 1.0, 1.0, 0.01, 0.005, 0.003 * size[0], 0.003 * size[0]], dtype=T),
                          z=torch.zeros(10, dtype=T, requires_grad=True), pp_sd=pp_sd(size)))
    # G9_FRONT_W (default 1): extra weight on the outlines of the fitted photos taken from in front of the car (camera
    # ahead of the front axle and within 60 deg of straight ahead); they are the only fitted views of the nose corners
    w_front = float(os.environ.get('G9_FRONT_W', 1.0)); x_front = G.wheel_centres(SPEC)[0][0]
    for v in views:
        c = v['cam0'].numpy()[3:6]; ahead = c[0] > x_front and abs(np.degrees(np.arctan2(c[1], c[0] - x_front))) < 60
        v['w'] = w_front if ahead else 1.0
    if w_front != 1.0: print('front-weighted photos', [v['name'] for v in views if v['w'] != 1.0], flush=True)
    opt = torch.optim.Adam([{'params': [lt.C], 'lr': lr_shape}, {'params': [v['z'] for v in views], 'lr': float(os.environ.get('G9_LR_CAM', 0.03))}])
    V0t = torch.tensor(V0, dtype=T); N0t = torch.tensor(N0, dtype=T)
    # the spec wheels are part of the outline the photo shows: with G9_WHEELS=1 they are added to the silhouette as fixed
    # geometry, so every outline also pins the camera to the spec wheel positions (no separate tyre fit needed)
    wheels = os.environ.get('G9_WHEELS', '0') == '1'
    if wheels:
        from . import export as X
        Wv, Wf, off = [], [], len(V0)
        for _, Vw, Fw, *_ in X.wheels(SPEC, np.array([0, 0, 0])):
            Wv.append(Vw); Wf.append(Fw + off); off += len(Vw)
        Wv = np.concatenate(Wv); Wf = np.concatenate(Wf); Wvt = torch.tensor(Wv, dtype=T); Fall = np.concatenate([F, Wf])
    # cross-photo paint consistency (recon.g10.photo), weight G9_W_PHOTO (0 = off)
    w_photo = float(os.environ.get('G9_W_PHOTO', 0)); pt = None
    if w_photo > 0:
        from ..g10.photo import PhotoTerm
        imgs = [SV.load(photo_dir, mask_dir, v['name'])[0] for v in views]
        pt = PhotoTerm(imgs, [v['mask'] for v in views])
    hist = []; t0 = time.time()
    # body-only vertices for the size terms (the spec width is the body, the tyres may stand proud of it)
    body = np.ones(len(V0), bool)
    for c, (r, w) in zip(G.wheel_centres(SPEC), G.wheel_dims(SPEC)):
        body &= ~((np.hypot(V0[:, 0] - c[0], V0[:, 2] - c[2]) < r + 2.0) & (np.abs(np.abs(V0[:, 1]) - abs(c[1])) < w / 2 + 3.0))
    bidx = torch.as_tensor(np.nonzero(body)[0])
    for it in range(iters):
        d = lt.d(); V = V0t + d[:, None] * N0t
        Vb_only = V
        if wheels: V = torch.cat([V, Wvt])
        if it % 10 == 0:
            Fr = Fall if wheels else F
            Vn = V.detach().numpy(); Nn = CM.vertex_normals(Vn, Fr)
            for v in views:
                cam = (v['cam0'] + v['unit'] * v['z']).detach().numpy()
                v['rim'], _ = CM.rim_vertices(cam, Vn, Fr, Nn, v['size'])
                if v['found']: v['tyres'] = SV.assign_tyres(cam, v['size'], v['found'])
            if pt is not None:
                nb = len(V0)
                pt.refresh(Vn[:nb], F, [(v['cam0'] + v['unit'] * v['z']).detach().numpy() for v in views])
        loss_sil = 0; loss_ty = 0; per = []
        for v in views:
            cam = v['cam0'] + v['unit'] * v['z']
            uv, _ = G.project_t(cam, V[torch.as_tensor(v['rim'])], v['size'])
            w, h = v['size']; keep = (uv[:, 0] > 3) & (uv[:, 1] > 3) & (uv[:, 0] < w - 4) & (uv[:, 1] < h - 4)
            if keep.sum() > 10 and len(v['mp']) > 10:
                c, _, _ = CM.chamfer(v['mp'], uv[keep]); loss_sil = loss_sil + v['w'] * c; per.append(float(c))
            tt = CM.tyre_terms(cam, SPEC, v['tyres'], v['size'])
            if tt: loss_ty = loss_ty + W_TY * sum(t[0] for t in tt) / len(tt)
            loss_ty = loss_ty + (cam[7] / 0.05) ** 2 * 0.5 + ((cam[8] / (v['pp_sd'] * w)) ** 2 + (cam[9] / (v['pp_sd'] * w)) ** 2) * 0.5
        # size: the spec sets it (soft, 0.5 %); the ground: lowest body point on z = 0
        Vb = V[bidx]
        L = Vb[:, 0].max() - Vb[:, 0].min(); W = Vb[:, 1].max() - Vb[:, 1].min(); H = Vb[:, 2].max()
        size_pen = ((L - SPEC['length']) / (0.01 * SPEC['length'])) ** 2 + ((W - SPEC['width']) / (0.01 * SPEC['width'])) ** 2 + \
                   ((H - SPEC['height']) / (0.01 * SPEC['height'])) ** 2
        reg = lt.smooth() * 400.0 * float(os.environ.get('G9_REG', 1.0)) * (LAT / lat) ** 2 + (lt.C ** 2).mean() * 0.05
        loss = (loss_sil + loss_ty) / len(views) + reg + w_size * size_pen
        l_ph = pt.loss(Vb_only, [v['cam0'] + v['unit'] * v['z'] for v in views]) if pt is not None else torch.zeros((), dtype=T)
        loss = loss + w_photo * l_ph
        opt.zero_grad(); loss.backward(); opt.step()
        hist.append(float(loss.detach()))
        if it % 10 == 0:
            print(f'it {it} loss {float(loss):.2f} sil {float(loss_sil) / len(views):.2f} ty {float(loss_ty) / len(views):.2f} size {float(size_pen):.2f} '
                  f'photo {float(l_ph):.4f} L {float(L):.1f} W {float(W):.1f} H {float(H):.1f} |d|max {float(d.abs().max()):.1f}  {time.time() - t0:.0f}s', flush=True)
    d = lt.d().detach().numpy(); V = V0 + d[:, None] * N0
    cams = {v['name']: (v['cam0'] + v['unit'] * v['z']).detach().numpy().tolist() for v in views}
    np.savez_compressed(os.path.join(out, 'fit_mesh.npz'), V=V, F=F, V0=V0, d=d)
    json.dump(dict(cameras={n: dict(cam=cams[n], tyres=v['tyres']) for n, v in zip([v['name'] for v in views], views)},
                   hist=hist[::5], lattice_step_in=lat, offset_max_in=float(np.abs(d).max())), open(os.path.join(out, 'fit.json'), 'w'))
    print('done', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    run(a[0], a[1], a[2], a[3], a[4], lat=float(a[5]) if len(a) > 5 else LAT, iters=int(a[6]) if len(a) > 6 else 160,
        tyres_json=a[7] if len(a) > 7 else None)
