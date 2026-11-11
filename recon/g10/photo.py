"""G10 cross-photo paint consistency (generic: any car whose paint has more than one colour).

A surface point seen by several photos must land on the SAME paint colour in each of them: the stripe edge, the
roundel, the lamp and grille outlines are then pinned in 3-D, which an outline cannot do inside the silhouette or on a
face that only one photo sees square-on (the nose, the tail).

Each photo is turned into soft paint-class maps: every pixel's palette class (recon.g9.paint: Lab k-means palette,
light and shade of one paint merged, glare abstains), one channel per class, Gaussian-blurred so that the class edges
have a gradient. For surface points visible in two or more photos (depth test + facing the camera), the loss is the
spread of the sampled class vectors across those photos. Gradients reach both the shape and the cameras.
Photo pixels are only compared with each other here; nothing from them goes into the paint (rule R2).
"""
import numpy as np, cv2, torch
import torch.nn.functional as Fn
from ..g9 import geom as G, paint as PT, cameras as CM

DOWN = 2          # class maps at half resolution
SIGMA = 2.5       # blur of the class maps (px at that resolution)


class PhotoTerm:
    def __init__(self, imgs, masks, n_samples=6000, seed=0):
        """imgs, masks: per photo (BGR uint8, bool) at full resolution."""
        views = [dict(img=i, mask=m) for i, m in zip(imgs, masks)]
        pal, _, cen, cmap = PT.palette(views)
        self.npal = len(pal); self.maps = []; self.sizes = []
        for i, m in zip(imgs, masks):
            h, w = m.shape; self.sizes.append((w, h))
            small = cv2.resize(i, (w // DOWN, h // DOWN), interpolation=cv2.INTER_AREA)
            ms = cv2.resize(cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8)), (w // DOWN, h // DOWN), interpolation=cv2.INTER_NEAREST).astype(bool)
            lab = PT.classify(PT.lab(small), cen, cmap)
            lab[~ms] = -1
            oh = np.stack([cv2.GaussianBlur((lab == c).astype(np.float32), (0, 0), SIGMA) for c in range(self.npal)])
            valid = cv2.GaussianBlur((lab >= 0).astype(np.float32), (0, 0), SIGMA)
            self.maps.append(torch.from_numpy(np.concatenate([oh, valid[None]]))[None])   # 1 x (npal+1) x H x W
        self.rng = np.random.default_rng(seed); self.n = n_samples; self.idx = None; self.vis = None

    def refresh(self, V, F, cams):
        """visibility of every vertex in every photo (z-buffer + facing), then a fresh sample of points seen twice+."""
        N = CM.vertex_normals(V, F); vis = []
        for cam, (w, h) in zip(cams, self.sizes):
            uv, z = G.project(cam, V, (w, h))
            ids = G.raster_mesh(uv, z, F, (w, h), ids=True)
            q = np.round(uv).astype(int); ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
            seen = np.full(len(V), -1); seen[ok] = ids[q[ok, 1], q[ok, 0]]
            zf = np.full(len(V), np.inf); s = seen >= 0
            zf[s] = z[F[seen[s]]].min(1)
            vd = G.cam_centre(cam) - V; vd /= np.linalg.norm(vd, axis=1, keepdims=True)
            vis.append(ok & s & (z <= zf + 1.0) & ((N * vd).sum(1) > 0.3))
        vis = np.array(vis); cnt = vis.sum(0)
        cand = np.nonzero(cnt >= 2)[0]
        self.idx = torch.as_tensor(self.rng.choice(cand, min(self.n, len(cand)), replace=False)) if len(cand) else None
        self.vis = torch.as_tensor(vis[:, self.idx.numpy()]) if self.idx is not None else None
        return int(len(cand))

    def loss(self, V, cams):
        if self.idx is None: return torch.zeros((), dtype=V.dtype)
        X = V[self.idx]; P = []; W = []
        for k, (cam, (w, h)) in enumerate(zip(cams, self.sizes)):
            uv, _ = G.project_t(cam, X, (w, h))
            g = torch.stack([uv[:, 0] / w * 2 - 1, uv[:, 1] / h * 2 - 1], 1).float()[None, None]
            s = Fn.grid_sample(self.maps[k], g, align_corners=False, padding_mode='zeros')[0, :, 0].T     # n x (npal+1)
            val = s[:, -1] * self.vis[k].float()
            p = s[:, :-1] / s[:, -1:].clamp(min=1e-3)
            P.append(p); W.append(val)
        P = torch.stack(P); W = torch.stack(W)[..., None]                      # views x n x npal
        mean = (P * W).sum(0) / W.sum(0).clamp(min=1e-3)
        spread = (W * (P - mean[None]) ** 2).sum((0, 2)) / W[..., 0].sum(0).clamp(min=1e-3)
        ok = (W[..., 0] > 0.5).sum(0) >= 2
        return (spread[ok].mean() if ok.any() else spread.sum() * 0).to(V.dtype)
