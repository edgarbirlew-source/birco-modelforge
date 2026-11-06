"""Small CPU renderer (painter's algorithm, flat Lambert shading) for evidence sheets. No GPU or Blender needed."""
import numpy as np
from PIL import Image, ImageDraw


def look(C, target, up=(0, 0, 1)):
    f = np.asarray(target, float) - C; f /= np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    R = np.stack([r, -u, f]); return R, -R @ C


def render(mesh, face_rgb, C, target, size=(640, 400), fov=28, bg=(246, 247, 249)):
    w, h = size; R, t = look(np.asarray(C, float), target); f = 0.5 * w / np.tan(np.radians(fov) / 2)
    return render_cam(mesh, face_rgb, np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]]), R, t, size, bg)


def render_cam(mesh, face_rgb, K, R, t, size, bg=(246, 247, 249)):
    """Render with an explicit pinhole camera (x_cam = R X + t, pixel = K x_cam), e.g. a solved photo camera."""
    w, h = size; R = np.asarray(R, float); t = np.asarray(t, float).ravel(); C = -R.T @ t
    V = (R @ mesh.vertices.T).T + t; z = V[:, 2]; zs = np.where(np.abs(z) < 1e-6, 1e-6, z)
    uv = np.c_[K[0, 0] * V[:, 0] / zs + K[0, 2], K[1, 1] * V[:, 1] / zs + K[1, 2]]
    F = mesh.faces; n = mesh.face_normals; cen = mesh.triangles_center
    view = cen - C; view /= np.linalg.norm(view, axis=1)[:, None]
    front = (n * view).sum(1) < 0
    light = np.array([0.3, 0.5, 0.8]); light /= np.linalg.norm(light)
    sh = 0.45 + 0.55 * np.clip(np.abs((n * light).sum(1)), 0, 1)
    order = np.argsort(-z[F].mean(1)); img = Image.new('RGB', size, bg); d = ImageDraw.Draw(img)
    for i in order:
        if not front[i] or (z[F[i]] <= 0.05).any(): continue
        c = tuple(int(min(255, v * sh[i])) for v in face_rgb[i])
        d.polygon([tuple(p) for p in uv[F[i]]], fill=c)
    return img
