"""G10 step 2: joint camera solve (bundle adjustment) on the fitted photos only.

Unknowns: every fitted photo's 10 camera numbers (recon.g9.geom) and one 3-D point per matched track
(recon.g10.match). Loss, summed over photos:
  matches   Huber reprojection error of every track observation (px). This is what ties the photos to each other.
  tyres     the found tyre outlines against the spec tyres at the spec wheel positions (recon.g9.cameras.tyre_terms).
            They fix the frame and the scale: the spec, not the photos, sets size (rule R1).
  outline   a weak outline chamfer against the previous body, so that a photo with few matches cannot drift.
  priors    k1, principal offset (as recon.g9).
Tracks are triangulated from the starting cameras, optimised jointly, then observations over 3 x the robust
residual scale are dropped and the solve is repeated. Hold-out photos are not used.

usage: python -m recon.g10.ba PHOTO_DIR MASK_DIR MATCHES_NPZ CAMS_JSON MESH_NPZ OUT_JSON
"""
import os, sys, json, time
import numpy as np, torch
from ..g9 import geom as G, cameras as CM, solve as SV

T = G.T
SPEC = SV.SPEC


def rot_batch(r):
    th = torch.sqrt((r * r).sum(1) + 1e-18)[:, None, None]; k = r / th[:, :, 0]
    z = torch.zeros_like(k[:, 0])
    K = torch.stack([torch.stack([z, -k[:, 2], k[:, 1]], 1), torch.stack([k[:, 2], z, -k[:, 0]], 1), torch.stack([-k[:, 1], k[:, 0], z], 1)], 1)
    return torch.eye(3, dtype=r.dtype)[None] + torch.sin(th) * K + (1 - torch.cos(th)) * (K @ K)


def project_obs(cams, X, photo, track, sizes):
    R = rot_batch(cams[:, :3])[photo]; C = cams[photo, 3:6]; f = torch.exp(cams[photo, 6]); k1 = cams[photo, 7]
    Xc = torch.einsum('nij,nj->ni', R, X[track] - C); z = Xc[:, 2]; zs = torch.clamp(z, min=1.0)
    xn, yn = Xc[:, 0] / zs, Xc[:, 1] / zs; g = 1 + k1 * (xn * xn + yn * yn)
    u = f * xn * g + sizes[photo, 0] / 2 + cams[photo, 8]; v = f * yn * g + sizes[photo, 1] / 2 + cams[photo, 9]
    return torch.stack([u, v], 1), z


def triangulate(cams, sizes, obs, xy, ntr):
    """least-squares ray intersection per track (distortion ignored for the start point)."""
    A = np.zeros((ntr, 3, 3)); b = np.zeros((ntr, 3))
    Rs = rot_batch(torch.tensor(cams[:, :3], dtype=T)).numpy()
    t, p = obs[:, 0], obs[:, 1]
    f = np.exp(cams[p, 6]); cx = sizes[p, 0] / 2 + cams[p, 8]; cy = sizes[p, 1] / 2 + cams[p, 9]
    dc = np.stack([(xy[:, 0] - cx) / f, (xy[:, 1] - cy) / f, np.ones(len(p))], 1)
    d = np.einsum('nji,nj->ni', Rs[p], dc); d /= np.linalg.norm(d, axis=1, keepdims=True)
    M = np.eye(3)[None] - d[:, :, None] * d[:, None, :]
    C = cams[p, 3:6]
    np.add.at(A, t, M); np.add.at(b, t, np.einsum('nij,nj->ni', M, C))
    ok = np.linalg.det(A) > 1e-6
    X = np.zeros((ntr, 3)); X[ok] = np.linalg.solve(A[ok], b[ok][:, :, None])[:, :, 0]
    return X, ok


def run(photo_dir, mask_dir, matches, cams_json, mesh_npz, out, iters=int(os.environ.get('G10_ITERS', 600)),
        w_tyre=1.0, w_sil=float(os.environ.get('G10_WSIL', 0.2))):
    torch.set_num_threads(4)
    z = np.load(matches); names = list(z['names']); sizes = z['sizes'].astype(float)
    obs = z['obs']; xy = z['xy'].astype(float)
    cj = json.load(open(cams_json))['cameras']
    cams0 = np.array([cj[n]['cam'] for n in names], float); tyres = [cj[n]['tyres'] for n in names]
    ntr = int(obs[:, 0].max()) + 1
    X0, ok = triangulate(cams0, sizes, obs, xy, ntr)
    # keep tracks that triangulate inside a box round the spec car and reproject within 60 px
    box = (np.abs(X0[:, 0]) < SPEC['length'] * 0.6) & (np.abs(X0[:, 1]) < SPEC['width'] * 0.6) & (X0[:, 2] > -2) & (X0[:, 2] < SPEC['height'] * 1.3)
    good_t = ok & box
    uv0, zz0 = project_obs(torch.tensor(cams0, dtype=T), torch.tensor(X0, dtype=T), torch.as_tensor(obs[:, 1]), torch.as_tensor(obs[:, 0]), torch.tensor(sizes, dtype=T))
    r0 = np.linalg.norm(uv0.numpy() - xy, axis=1)
    keep = good_t[obs[:, 0]] & (r0 < 60) & (zz0.numpy() > 1)
    print('tracks', ntr, 'triangulated in box', int(good_t.sum()), 'obs kept', int(keep.sum()), '/', len(obs),
          'start residual median', round(float(np.median(r0[keep])), 1), flush=True)
    V, F = np.load(mesh_npz)['V'], np.load(mesh_npz)['F']; N = CM.vertex_normals(V, F); Vt = torch.tensor(V, dtype=T)
    masks = [SV.load(photo_dir, mask_dir, n)[1] for n in names]
    mpts = [torch.tensor(G.contour_points(m, 6), dtype=T) for m in masks]
    unit = torch.tensor([0.004, 0.004, 0.004, 1.0, 1.0, 1.0, 0.01, 0.005, 0, 0], dtype=T)[None].repeat(len(names), 1)
    unit[:, 8] = torch.tensor(0.003 * sizes[:, 0]); unit[:, 9] = torch.tensor(0.003 * sizes[:, 0])
    c0 = torch.tensor(cams0, dtype=T); zc = torch.zeros_like(c0, requires_grad=True)
    Xp = torch.tensor(X0, dtype=T, requires_grad=True)
    S = torch.tensor(sizes, dtype=T)
    log = []
    for rnd in range(3):
        o = obs[keep]; P = torch.as_tensor(o[:, 1]); Tr = torch.as_tensor(o[:, 0]); Y = torch.tensor(xy[keep], dtype=T)
        nobs = np.bincount(o[:, 1], minlength=len(names)); wobs = torch.tensor(1.0 / np.maximum(nobs, 1), dtype=T)[P]
        opt = torch.optim.Adam([{'params': [zc], 'lr': 0.03}, {'params': [Xp], 'lr': 0.3}])
        rims = [None] * len(names)
        for it in range(iters):
            cams = c0 + unit * zc
            uv, zd = project_obs(cams, Xp, P, Tr, S)
            res = torch.linalg.norm(uv - Y, dim=1)
            l_match = (CM.huber(res, 4.0) * wobs).sum()
            l_ty = 0; l_sil = 0; l_pri = 0
            if it % 50 == 0:
                cn = cams.detach().numpy()
                rims = [CM.rim_vertices(cn[i], V, F, N, tuple(int(s) for s in sizes[i]))[0] for i in range(len(names))]
            for i in range(len(names)):
                tt = CM.tyre_terms(cams[i], SPEC, tyres[i], tuple(sizes[i]))
                if tt: l_ty = l_ty + sum(t[0] for t in tt) / len(tt)
                if w_sil > 0 and len(rims[i]) > 10:
                    u2, _ = G.project_t(cams[i], Vt[torch.as_tensor(rims[i])], tuple(sizes[i]))
                    c, _, _ = CM.chamfer(mpts[i], u2); l_sil = l_sil + c
                l_pri = l_pri + (cams[i, 7] / 0.05) ** 2 * 0.5 + ((cams[i, 8] / (0.02 * sizes[i, 0])) ** 2 + (cams[i, 9] / (0.02 * sizes[i, 0])) ** 2) * 0.5
            loss = l_match + w_tyre * l_ty + w_sil * l_sil + l_pri
            opt.zero_grad(); loss.backward(); opt.step()
            if it % 100 == 0 or it == iters - 1:
                med = float(res.median())
                print(f'round {rnd} it {it} loss {float(loss):.1f} match {float(l_match):.1f} tyre {float(l_ty):.1f} sil {float(l_sil):.1f} median res {med:.2f}px', flush=True)
        # drop outliers: residual > max(3 x robust scale, 4 px)
        with torch.no_grad():
            cams = c0 + unit * zc
            uv, zd = project_obs(cams, Xp, torch.as_tensor(obs[:, 1]), torch.as_tensor(obs[:, 0]), S)
            r = torch.linalg.norm(uv - torch.tensor(xy, dtype=T), dim=1).numpy()
        scale = 1.4826 * np.median(r[keep]); thr = max(3 * scale, 4.0)
        keep = keep & (r < thr) & (zd.numpy() > 1)
        # a track needs two observations
        cnt = np.bincount(obs[keep, 0], minlength=ntr); keep &= cnt[obs[:, 0]] >= 2
        log.append(dict(round=rnd, threshold_px=round(float(thr), 2), obs_kept=int(keep.sum())))
        print('round', rnd, 'threshold', round(thr, 2), 'kept', int(keep.sum()), flush=True)
    cams = (c0 + unit * zc).detach().numpy(); Xf = Xp.detach().numpy()
    uv, _ = project_obs(torch.tensor(cams, dtype=T), torch.tensor(Xf, dtype=T), torch.as_tensor(obs[:, 1]), torch.as_tensor(obs[:, 0]), S)
    r = np.linalg.norm(uv.numpy() - xy, axis=1)
    per = {}
    for i, n in enumerate(names):
        s = keep & (obs[:, 1] == i)
        rep = CM.report(cams[i], tuple(int(x) for x in sizes[i]), masks[i], tyres[i], SPEC, (V, F))
        per[n] = dict(cam=cams[i].tolist(), tyres=tyres[i], match_obs=int(s.sum()),
                      match_res_median_px=round(float(np.median(r[s])), 2) if s.any() else None,
                      match_res_p90_px=round(float(np.percentile(r[s], 90)), 2) if s.any() else None, **rep)
        print(n, per[n]['match_obs'], per[n]['match_res_median_px'], per[n]['match_res_p90_px'], rep, flush=True)
    tk = np.unique(obs[keep, 0])
    json.dump(dict(cameras=per, rounds=log, points=Xf[tk].round(2).tolist()), open(out, 'w'))
    print('done', flush=True)


if __name__ == '__main__':
    run(*sys.argv[1:7])
