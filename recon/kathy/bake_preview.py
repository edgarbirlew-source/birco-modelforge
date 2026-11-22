"""MF-KATHY2d evidence: draw the baked GLB from 3/4 views (software orthographic render, texture sampled per pixel)."""
import sys, numpy as np


def look(yaw_deg, pitch_deg, s=110.0, size=(420, 760)):
    yw, pt = np.radians(yaw_deg), np.radians(pitch_deg)
    d = np.array([np.sin(yw) * np.cos(pt), -np.sin(pt), np.cos(yw) * np.cos(pt)])   # look direction
    up0 = np.array([0, 1.0, 0])
    r = np.cross(d, up0); r /= np.linalg.norm(r)
    up = np.cross(r, d)
    h, w = size
    c = np.array([0, 0.6, 0])
    return d, (lambda P: (w / 2 + s * ((P - c) @ r), h / 2 - s * ((P - c) @ up))), size


def render(glb, yaw, pitch):
    import trimesh, cv2
    sc = trimesh.load(glb)
    img = None
    Vs, Fs, UVs, texs, off = [], [], [], [], 0
    for g in sc.geometry.values():
        Vs.append(g.vertices); Fs.append(g.faces + off); off += len(g.vertices)
        UVs.append(g.visual.uv); texs.append(np.asarray(g.visual.material.baseColorTexture.convert('RGB')))
    V, F, UV = np.vstack(Vs), np.vstack(Fs), np.vstack(UVs)
    tex = texs[0][..., ::-1]
    d, proj, shape = look(yaw, pitch)
    u, v = proj(V)
    uv2 = np.stack([u, v], -1)
    depth = (V @ d)[F].mean(1)
    order = np.argsort(-depth)
    idimg = np.zeros(shape + (3,), np.uint8)
    tri = np.round(uv2[F] * 8).astype(np.int32)
    for f in order:
        i = f + 1
        cv2.fillPoly(idimg, [tri[f]], (int(i & 255), int((i >> 8) & 255), int((i >> 16) & 255)), shift=3)
    ids = (idimg[..., 0].astype(np.int64) | (idimg[..., 1].astype(np.int64) << 8) | (idimg[..., 2].astype(np.int64) << 16)) - 1
    out = np.full(shape + (3,), 235, np.uint8)
    ys, xs = np.nonzero(ids >= 0)
    f = ids[ys, xs]
    a, b, c = uv2[F[f, 0]], uv2[F[f, 1]], uv2[F[f, 2]]
    p = np.stack([xs, ys], -1).astype(float)
    v0, v1, v2 = b - a, c - a, p - a
    den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
    den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    l1 = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
    l2 = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
    l0 = 1 - l1 - l2
    t = l0[:, None] * UV[F[f, 0]] + l1[:, None] * UV[F[f, 1]] + l2[:, None] * UV[F[f, 2]]
    H, W = tex.shape[:2]
    tx = np.clip((t[:, 0] * W).astype(int), 0, W - 1)
    ty = np.clip(((1 - t[:, 1]) * H).astype(int), 0, H - 1)
    out[ys, xs] = tex[ty, tx]
    return out


if __name__ == '__main__':
    import cv2
    glb, dst = sys.argv[1], sys.argv[2]
    tiles = [render(glb, y, p) for y, p in ((135, 20), (-135, 20), (45, 20), (-45, 25))]
    cv2.imwrite(dst, np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])]))
