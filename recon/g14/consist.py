"""G14 step 16 (issue #76): photo-consistency term for shape that the outline cannot see.

A surface point that lies at the right depth projects onto the SAME paint in every photo that sees it; a point that sits
too low or too high lands on different paint in different photos (one photo sees the stripe there, another the blue
beside it). Inside edit boxes G14_CONSIST_BOX ('x0,y0,z0,x1,y1,z1;...' inches) this term samples each fitted photo's
blurred colour (Lab chroma a, b; lightness left out so sun and shade do not count as a mismatch) at the projected
surface points and penalises the spread of the samples across the photos that see each point. Flat paint gives no
signal; paint edges (stripe borders, roundels, window edges) pull the surface to the depth where the photos agree.

Generic: it uses only the photos, their cut-outs and the solved cameras. Visibility (which photo sees which point) is
taken once from the accepted surface, so the term cannot hide a point by moving it out of view.
"""
import os
import numpy as np, torch, cv2
import torch.nn.functional as Fn
from ..g9 import geom as G, solve as SV
from ..g9 import paint as PT

T = torch.float64


def boxes_from(s):
    return [(np.array(b[:3]), np.array(b[3:])) for b in ([float(x) for x in seg.split(',')] for seg in (s or '').split(';') if seg.strip())]


def in_boxes(V, boxes):
    m = np.zeros(len(V), bool)
    for lo, hi in boxes: m |= ((V >= lo) & (V <= hi)).all(1)
    return m


class Consist:
    def __init__(self, views, photo_dir, mask_dir, Vacc, Facc, nV, boxes, sigma=None, scale=0.5, cos_min=0.3):
        """views: fit views (name, size, cam tensor via cam0+unit*z). Vacc/Facc: accepted model (body + wheels) for
        visibility; the first nV vertices are the body fit grid."""
        self.idx = np.where(in_boxes(Vacc[:nV], boxes))[0]
        sigma = float(os.environ.get('G14_CONSIST_SIGMA', 3.0)) if sigma is None else sigma
        Nv = vertex_normals(Vacc, Facc)
        self.ims, self.vis, self.wt, self.names = [], [], [], []
        for v in views:
            img, m = SV.load(photo_dir, mask_dir, v['name']); size = v['size']
            cam = (v['cam0'] + v['unit'] * v['z']).detach().numpy()
            L = PT.lab(img); ab = L[..., 1:3] / 20.0                     # chroma only, ~unit scale
            ab = cv2.resize(ab, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            ab = cv2.GaussianBlur(ab, (0, 0), sigma)
            ids, zv = PT.depth_buffer(cam, Vacc, Facc, size)
            X = Vacc[self.idx]; p, z = G.project(cam, X, size); q = np.round(p).astype(int)
            ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < size[0]) & (q[:, 1] < size[1])
            qq = np.clip(q, 0, [size[0] - 1, size[1] - 1])
            seen = ids[qq[:, 1], qq[:, 0]]
            zf = zv[Facc[np.maximum(seen, 0)]].mean(1)
            ok &= (seen >= 0) & (np.abs(zf - z) < 1.5)
            # well inside the cut-out (a point near the outline samples the background through the blur)
            me = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=int(3 * sigma / scale) + 2) > 0
            ok &= me[qq[:, 1], qq[:, 0]]
            C = G.cam_centre(cam); vd = C - X; dist = np.linalg.norm(vd, axis=1)
            cosv = (Nv[self.idx] * vd).sum(1) / dist; ok &= cosv > cos_min
            self.ims.append(torch.tensor(ab.transpose(2, 0, 1)[None], dtype=T)); self.vis.append(ok)
            self.wt.append(np.where(ok, cosv * 100.0 / dist, 0.0)); self.names.append(v['name'])
        self.W = torch.tensor(np.array(self.wt), dtype=T)                 # (views, n)
        n_seen = (self.W > 0).sum(0)
        self.use = n_seen >= 2
        self.W = self.W[:, self.use]; self.idx_t = torch.as_tensor(self.idx[self.use.numpy()])
        self.views = views
        print(f'consistency: {len(self.idx)} points in the boxes, {int(self.use.sum())} seen by 2+ photos, '
              f'mean {float(n_seen[self.use].double().mean()):.1f} photos each', flush=True)

    def samples(self, V):
        X = V[self.idx_t]; out = []
        for v, im in zip(self.views, self.ims):
            cam = v['cam0'] + v['unit'] * v['z']
            uv, _ = G.project_t(cam, X, v['size'])
            w, h = v['size']
            g = torch.stack([uv[:, 0] / w * 2 - 1, uv[:, 1] / h * 2 - 1], 1)[None, None]
            out.append(Fn.grid_sample(im, g, mode='bilinear', padding_mode='border', align_corners=False)[0, :, 0].T)
        return torch.stack(out)                                           # (views, n, 2)

    def loss(self, V, per_point=False):
        S = self.samples(V); W = self.W[..., None]
        mu = (W * S).sum(0) / W.sum(0)
        var = (W * (S - mu) ** 2).sum(0).sum(1) / W.sum(0)[:, 0]
        return var if per_point else var.mean()


def vertex_normals(V, F):
    from ..g9 import cameras as CM
    return CM.vertex_normals(V, F)
