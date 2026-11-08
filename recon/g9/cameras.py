"""G9 step 2c: solve every photo's camera (focal length, pose, radial distortion k1, principal point).

Constraints, all in pixels:
  tyres     the projected outline of each spec tyre cylinder (recon.g9.wheels.tyre_points, convex hull) against the
            ellipse fitted to that tyre in the photo (symmetric chamfer). The tyres sit on the ground at the spec
            wheelbase and track, so they fix scale, ground plane and heading.
  outline   the photo's cut-out outline against the silhouette rim of the current shape mesh (symmetric chamfer,
            Huber 8 px; outline points on the image border are not outlines and are dropped).
  priors    k1 ~ N(0, 0.05), principal point ~ N(0, 2 % of the width), focal ~ N(start, 30 %).
Reprojection error per photo = RMS tyre chamfer and mean outline chamfer, in px, written to cameras.json.
"""
import numpy as np, torch, cv2
from scipy.ndimage import distance_transform_edt
from . import geom as G, wheels as WH

T = G.T


def huber(d, k=8.0):
    return torch.where(d < k, 0.5 * d * d / k, d - 0.5 * k)


def vertex_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V);
    for k in range(3): np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def rim_vertices(cam, V, F, N, size, band=2.0, cos_max=0.3):
    uv, z = G.project(cam, V, size)
    sil = G.raster_mask_fast(uv, z, F, size)
    edge = sil - cv2.erode(sil, np.ones((3, 3), np.uint8))
    dt = distance_transform_edt(edge == 0)
    q = np.round(uv).astype(int); w, h = size
    inside = (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h) & (z > 1)
    d = np.full(len(V), 1e9); d[inside] = dt[q[inside, 1], q[inside, 0]]
    vd = V - G.cam_centre(cam); vd /= np.linalg.norm(vd, axis=1, keepdims=True)
    graz = np.abs((vd * N).sum(1)) < cos_max
    idx = np.nonzero((d <= band) & graz)[0]
    return idx, sil


def chamfer(A, B, k=8.0):
    """symmetric mean Huber chamfer between point sets A (n,2) and B (m,2), tensors."""
    D = torch.cdist(A, B)
    return huber(D.min(1).values, k).mean() + huber(D.min(0).values, k).mean(), D.min(1).values, D.min(0).values


def tyre_terms(cam_t, spec, tyres, size):
    out = []
    for t in tyres:
        if not t['ok']: continue
        c = G.wheel_centres(spec)[t['wheel']]; r, w = G.wheel_dims(spec)[t['wheel']]
        P3 = torch.tensor(WH.tyre_points(c, r, w, 64), dtype=T)
        uv, _ = G.project_t(cam_t, P3, size)
        hidx = cv2.convexHull(uv.detach().numpy().astype(np.float32), returnPoints=False)[:, 0]
        hp = uv[torch.as_tensor(np.sort(hidx))]
        # densify the hull polygon so the chamfer is a point-to-curve distance
        nxt = torch.roll(hp, -1, 0); s = torch.linspace(0, 1, 6, dtype=T)[:-1]
        dense = (hp[:, None, :] * (1 - s)[None, :, None] + nxt[:, None, :] * s[None, :, None]).reshape(-1, 2)
        E = torch.tensor(t['points'], dtype=T)
        out.append(chamfer(dense, E, 6.0))
    return out


def refine(cam0, size, mask_pts, tyres, spec, mesh, w_sil=1.0, w_tyre=1.0, iters=150, f0=None, lr=0.02, free_f=True):
    V, F = mesh; N = vertex_normals(V, F)
    unit = np.array([0.01, 0.01, 0.01, 2.0, 2.0, 2.0, 0.02, 0.01, 0.005 * size[0], 0.005 * size[0]])
    c0 = torch.tensor(cam0, dtype=T); u = torch.tensor(unit, dtype=T)
    zz = torch.zeros(10, dtype=T, requires_grad=True)
    opt = torch.optim.Adam([zz], lr=lr)
    lf0 = np.log(f0) if f0 else cam0[6]
    M = torch.tensor(mask_pts, dtype=T); Vt = torch.tensor(V, dtype=T)
    idx = None; hist = []
    for it in range(iters):
        cam = c0 + u * zz
        if not free_f: cam = torch.cat([cam[:6], c0[6:7], cam[7:]])
        if it % 15 == 0:
            idx, _ = rim_vertices(cam.detach().numpy(), V, F, N, size)
        loss = torch.zeros((), dtype=T); sil_v = torch.zeros((), dtype=T)
        if w_sil > 0 and len(idx) > 10 and len(M) > 10:
            uv, _ = G.project_t(cam, Vt[idx], size)
            w, h = size; keep = (uv[:, 0] > 3) & (uv[:, 1] > 3) & (uv[:, 0] < w - 4) & (uv[:, 1] < h - 4)
            if keep.sum() > 10:
                sil_v, _, _ = chamfer(M, uv[keep]); loss = loss + w_sil * sil_v
        tt = tyre_terms(cam, spec, tyres, size)
        tyre_v = sum(t[0] for t in tt) / max(1, len(tt)) if tt else torch.zeros((), dtype=T)
        loss = loss + w_tyre * tyre_v
        # priors
        loss = loss + (cam[7] / 0.05) ** 2 * 0.5 + ((cam[8] / (0.02 * size[0])) ** 2 + (cam[9] / (0.02 * size[0])) ** 2) * 0.5
        loss = loss + ((cam[6] - lf0) / 0.3) ** 2 * 0.5
        opt.zero_grad(); loss.backward(); opt.step()
        hist.append(float(loss))
    cam = (c0 + u * zz).detach().numpy()
    if not free_f: cam[6] = cam0[6]
    return cam, hist[-1]


def report(cam, size, mask, tyres, spec, mesh):
    """Reprojection numbers for cameras.json: RMS tyre outline error (px), mean outline chamfer (px), overlap."""
    V, F = mesh; N = vertex_normals(V, F)
    ct = torch.tensor(cam, dtype=T); rms = []
    for t in tyre_terms(ct, spec, tyres, size):
        d = torch.cat([t[1], t[2]]); rms.append(float(torch.sqrt((d * d).mean())))
    idx, sil = rim_vertices(cam, V, F, N, size)
    mp = G.contour_points(mask, 3)
    uv, _ = G.project(cam, V[idx], size)
    w, h = size; keep = (uv[:, 0] > 3) & (uv[:, 1] > 3) & (uv[:, 0] < w - 4) & (uv[:, 1] < h - 4)
    ch = float('nan')
    if keep.sum() > 10 and len(mp) > 10:
        D = torch.cdist(torch.tensor(mp, dtype=T), torch.tensor(uv[keep], dtype=T))
        ch = float(0.5 * (D.min(1).values.mean() + D.min(0).values.mean()))
    return dict(tyre_rms_px=[round(x, 2) for x in rms], tyre_rms_mean_px=round(float(np.mean(rms)), 2) if rms else None,
                outline_chamfer_px=round(ch, 2), overlap=round(G.iou_in_frame(sil, mask), 4))
