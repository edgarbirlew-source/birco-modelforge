"""Small CPU renderer (painter's algorithm, flat Lambert shading) for evidence sheets. No GPU or Blender needed."""
import numpy as np
from PIL import Image, ImageDraw


def look(C, target, up=(0, 0, 1)):
    f = np.asarray(target, float) - C; f /= np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    R = np.stack([r, -u, f]); return R, -R @ C


def render(mesh, face_rgb, C, target, size=(640, 400), fov=28, bg=(246, 247, 249)):
    w, h = size; R, t = look(np.asarray(C, float), target)
    V = (R @ mesh.vertices.T).T + t; f = 0.5 * w / np.tan(np.radians(fov) / 2)
    z = V[:, 2]; uv = np.c_[f * V[:, 0] / z + w / 2, f * V[:, 1] / z + h / 2]
    F = mesh.faces; n = mesh.face_normals; cen = mesh.triangles_center
    view = cen - np.asarray(C, float); view /= np.linalg.norm(view, axis=1)[:, None]
    front = (n * view).sum(1) < 0
    light = np.array([0.3, 0.5, 0.8]); light /= np.linalg.norm(light)
    sh = 0.45 + 0.55 * np.clip(np.abs((n * light).sum(1)), 0, 1)
    order = np.argsort(-z[F].mean(1)); img = Image.new('RGB', size, bg); d = ImageDraw.Draw(img)
    for i in order:
        if not front[i] or (z[F[i]] <= 0.05).any(): continue
        c = tuple(int(min(255, v * sh[i])) for v in face_rgb[i])
        d.polygon([tuple(p) for p in uv[F[i]]], fill=c)
    return img
