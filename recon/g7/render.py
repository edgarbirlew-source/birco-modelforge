"""Differentiable silhouette of the G7 field body in the solved photo cameras (sphere-free ray minimum).

For each ray (a block of s x s photo pixels) the body field phi is minimised along the ray: a coarse sweep through the
car's bounding box and a fine sweep round the best sample (no gradient), then phi is re-evaluated WITH gradient at
that point. The soft occupancy sigmoid(-phi_min / tau) is differentiable with respect to the body knots and the
camera parameters (the point moves with the ray). tau is half a ray block's footprint at that depth, so the soft edge
is one block wide; the reported overlap uses hard occupancy (phi_min < 0) and, for the gate, the real mesh.

Cameras: recon.photoset.pose's 7 parameters (yaw, pitch, roll, distance, focal, principal offset x / y) about the
target (0, 0, 0.45 m), plus a target shift (3), all refinable per photo with priors (the photos are AI images with
5-10 % drift between views, so every photo gets its own small camera correction, the shape is shared).
"""
import numpy as np, torch
from .tbody import T

IN = 0.0254
BOX = np.array([[-96.0, -42.0, -1.0], [96.0, 42.0, 54.0]])     # inches, car bounding box for the ray sweep


def camera_t(prm, size):
    """torch version of pose.camera. prm: (10,) yaw, pitch, roll (deg), dist (m), f (px), ox, oy (px), tx, ty, tz (m)."""
    yaw, pitch, roll, dist, f, ox, oy, tx, ty, tz = [prm[i] for i in range(10)]
    asp = prm[10] if len(prm) > 10 else f * 0      # vertical / horizontal focal ratio - 1 (AI image stretch)
    w, h = size; a, p = torch.deg2rad(yaw), torch.deg2rad(pitch)
    tgt = torch.stack([tx, ty, 0.45 + tz])
    C = tgt + torch.stack([dist * torch.cos(p) * torch.cos(a), dist * torch.cos(p) * torch.sin(a), dist * torch.sin(p)])
    fwd = tgt - C; fwd = fwd / fwd.norm()
    zup = torch.tensor([0.0, 0.0, 1.0], dtype=T)
    right = torch.linalg.cross(fwd, zup); right = right / right.norm(); up = torch.linalg.cross(right, fwd)
    rr = torch.deg2rad(roll); cr, sr = torch.cos(rr), torch.sin(rr)
    right, up = cr * right + sr * up, -sr * right + cr * up
    R = torch.stack([right, -up, fwd]); t = -R @ C
    K = torch.stack([torch.stack([f, f * 0, w / 2 + ox]), torch.stack([f * 0, f * (1 + asp), h / 2 + oy]), torch.tensor([0.0, 0.0, 1.0], dtype=T)])
    return K, R, t, C


def numpy_camera(prm, size):
    K, R, t, C = camera_t(torch.tensor(prm, dtype=T), size)
    return K.numpy(), R.numpy(), t.numpy(), C.numpy()


class Rays:
    """Ray grid for one photo: block centres at stride s, target occupancy = area fraction of the mask."""

    def __init__(self, mask, size, s):
        import cv2
        w, h = size; self.s = s; self.W, self.H = w // s, h // s
        m = mask[:self.H * s, :self.W * s].astype(np.float32)
        self.target = cv2.resize(m, (self.W, self.H), interpolation=cv2.INTER_AREA)
        jj, ii = np.meshgrid(np.arange(self.W), np.arange(self.H))
        self.uv = np.stack([jj * s + (s - 1) / 2.0, ii * s + (s - 1) / 2.0], -1).reshape(-1, 2)
        self.tgt = torch.tensor(self.target.reshape(-1), dtype=T)


def ray_dirs(K, R, C, uv, k1=None):
    """Unit ray per pixel. k1: radial distortion of the photo (observed = ideal * (1 + k1 r^2), r in focal units);
    the AI photos bend like a wide lens, near things (a tyre next to the camera) coming out too big."""
    uvt = torch.as_tensor(uv, dtype=T)
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    xn, yn = (uvt[:, 0] - cx) / fx, (uvt[:, 1] - cy) / fy
    if k1 is not None: xn, yn = undistort(xn, yn, k1)
    dc = torch.stack([xn, yn, torch.ones(len(uvt), dtype=T)], -1)
    d = dc @ R                                    # R^T dc for each row
    return d / d.norm(dim=1, keepdim=True)


def undistort(xn, yn, k1, it=4):
    xi, yi = xn, yn
    for _ in range(it):
        g = 1 + k1 * (xi ** 2 + yi ** 2); xi, yi = xn / g, yn / g
    return xi, yi


def distort(xi, yi, k1):
    g = 1 + k1 * (xi ** 2 + yi ** 2); return xi * g, yi * g


def box_interval(C, d):
    lo = torch.tensor(BOX[0] * IN, dtype=T); hi = torch.tensor(BOX[1] * IN, dtype=T)
    inv = 1.0 / torch.where(d.abs() < 1e-12, torch.full_like(d, 1e-12), d)
    t0 = (lo - C) * inv; t1 = (hi - C) * inv
    tn = torch.minimum(t0, t1).max(1).values; tf = torch.maximum(t0, t1).min(1).values
    return torch.clamp(tn, min=0.05), tf


def ray_min(field, C, d, n_coarse=72, n_fine=12, chunk=8192):
    """Minimum of field along each ray (no gradient): returns ray parameter s* (metres) and hit mask."""
    with torch.no_grad():
        tn, tf = box_interval(C, d); hit = tf > tn
        S = torch.zeros(len(d), dtype=T)
        idx = torch.nonzero(hit)[:, 0]
        for k in range(0, len(idx), chunk):
            ii = idx[k:k + chunk]; a, b = tn[ii], tf[ii]
            q = torch.linspace(0, 1, n_coarse, dtype=T)
            s = a[:, None] + (b - a)[:, None] * q[None, :]
            P = (C[None, None, :] + s[..., None] * d[ii][:, None, :]) / IN
            f = field(P[..., 0], P[..., 1], P[..., 2])
            j = f.argmin(1); step = (b - a) / (n_coarse - 1)
            s0 = s.gather(1, j[:, None])[:, 0]
            q2 = torch.linspace(-1, 1, n_fine, dtype=T)
            s2 = s0[:, None] + step[:, None] * q2[None, :]
            P2 = (C[None, None, :] + s2[..., None] * d[ii][:, None, :]) / IN
            f2 = field(P2[..., 0], P2[..., 1], P2[..., 2]); j2 = f2.argmin(1)
            s3 = s2.gather(1, j2[:, None])[:, 0]
            # parabolic refinement through the three samples round the fine minimum
            step2 = step * 2 / (n_fine - 1)
            sm = torch.stack([s3 - step2, s3, s3 + step2], 1)
            P3 = (C[None, None, :] + sm[..., None] * d[ii][:, None, :]) / IN
            f3 = field(P3[..., 0], P3[..., 1], P3[..., 2])
            den = f3[:, 0] - 2 * f3[:, 1] + f3[:, 2]
            off = torch.where(den > 1e-9, 0.5 * (f3[:, 0] - f3[:, 2]) / den, torch.zeros_like(den)).clamp(-1, 1)
            sr = s3 + off * step2
            Pr = (C[None, :] + sr[:, None] * d[ii]) / IN; fr = field(Pr[:, 0], Pr[:, 1], Pr[:, 2])
            S[ii] = torch.where(fr <= f3[:, 1], sr, s3)
    return S, hit


def soft_sil(field, prm, size, rays, tau_scale=0.5, sel=None, S=None, hit=None):
    """Soft occupancy (with gradient) for the selected rays. Returns occ, phi_min, (S, hit) for reuse."""
    K, R, t, C = camera_t(prm, size)
    uv = rays.uv if sel is None else rays.uv[sel]
    d = ray_dirs(K, R, C, uv)
    if S is None:
        S, hit = ray_min(field, C.detach(), d.detach())
    P = (C[None, :] + S[:, None] * d) / IN
    f = field(P[:, 0], P[:, 1], P[:, 2])
    f = torch.where(hit, f, torch.full_like(f, 50.0))
    foot = (S * rays.s / K[0, 0]).detach() / IN          # inches per ray block at that depth
    tau = tau_scale * torch.clamp(foot, min=0.05)
    return torch.sigmoid(-f / tau), f, S, hit
