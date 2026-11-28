import numpy as np, trimesh, open3d as o3d
from PIL import Image
def load(p):
    sc = trimesh.load(p, process=False); return sc.to_geometry() if hasattr(sc, 'to_geometry') else sc
class Caster:
    def __init__(s, m):
        s.m = m; s.sc = o3d.t.geometry.RaycastingScene()
        s.sc.add_triangles(o3d.core.Tensor(m.vertices.astype(np.float32)), o3d.core.Tensor(m.faces.astype(np.uint32)))
        s.tex = np.asarray(m.visual.material.baseColorTexture.convert('RGB')).astype(np.float32)
        s.fn = m.face_normals
    def view(s, eye, look, fov=35, W=1024, H=768):
        rays = o3d.t.geometry.RaycastingScene.create_rays_pinhole(fov_deg=fov, center=list(look), eye=list(eye), up=[0, 1, 0], width_px=W, height_px=H)
        r = s.sc.cast_rays(rays)
        fid = r['primitive_ids'].numpy().astype(np.int64)[::-1].copy(); b = r['primitive_uvs'].numpy()[::-1]
        hit = fid < 2**31; f = np.where(hit, fid, 0); m = s.m
        uv = m.visual.uv[m.faces[f]]; u, v = b[..., 0:1], b[..., 1:2]
        p = uv[..., 0, :] * (1 - u - v) + uv[..., 1, :] * u + uv[..., 2, :] * v
        T = s.tex; Ht, Wt = T.shape[:2]
        col = T[np.clip(((1 - p[..., 1]) * Ht).astype(int), 0, Ht - 1), np.clip((p[..., 0] * Wt).astype(int), 0, Wt - 1)]
        d = np.asarray(look, float) - np.asarray(eye, float); d /= np.linalg.norm(d)
        lam = np.clip(np.abs(s.fn[f] @ d), 0, 1)[..., None]  # headlight shading so shapes read
        img = col * (0.55 + 0.45 * lam) + 25 * lam
        out = np.full((H, W, 3), 225, np.float32); out[hit] = img[hit]
        return np.clip(out, 0, 255).astype(np.uint8), np.where(hit, fid, -1)
def frame(m):
    lo, hi = m.vertices.min(0), m.vertices.max(0); c = (lo + hi) / 2; ext = hi - lo
    L = 0 if ext[0] >= ext[2] else 2  # long axis
    return c, ext, L
def car_views(m):
    c, ext, L = frame(m); S = 2 if L == 0 else 0
    R = np.linalg.norm(ext) * 1.25; out = {}
    def e(al, sl, up): v = np.zeros(3); v[L] = al; v[S] = sl; v[1] = up; v /= np.linalg.norm(v); return c + v * R
    for name, (al, sl, up) in {'endA': (1, 0, .15), 'endB': (-1, 0, .15), 'sideA': (0, 1, .1), 'sideB': (0, -1, .1),
            'qAA': (1, 1, .35), 'qAB': (1, -1, .35), 'qBA': (-1, 1, .35), 'qBB': (-1, -1, .35),
            'lowAA': (1, .6, .02), 'lowAB': (1, -.6, .02), 'lowBA': (-1, .6, .02), 'lowBB': (-1, -.6, .02),
            'top': (0.001, 0, 1), 'hiA': (.6, 0, 1), 'hiB': (-.6, 0, 1)}.items():
        out[name] = e(al, sl, up)
    return c, out
def orbit_views(m):
    lo, hi = m.vertices.min(0), m.vertices.max(0); c = (lo + hi) / 2; R = np.linalg.norm(hi - lo) * 1.25; out = {}
    for i in range(8):
        a = i * np.pi / 4
        for j, up in enumerate((.15, .7)):
            if j == 1 and i % 2: continue
            v = np.array([np.cos(a), up, np.sin(a)]); out[f'o{i}_{j}'] = c + v / np.linalg.norm(v) * R
    out['top'] = c + np.array([0.001, 1, 0]) * R; out['under'] = c + np.array([0.001, -1, 0.3]) / np.linalg.norm([0.001, -1, 0.3]) * R
    return c, out
