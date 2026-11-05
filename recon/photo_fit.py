"""Real-photo check: fit a perspective camera to one owner photograph and score a model against it.

The reference views used to build the model are an AI-generated sheet. This check uses a real photograph instead: the
camera (direction, distance, focal length, image offset) is solved so the model's rendered outline best overlaps the
photo's cut-out, and the overlap that remains is the score. A camera is solved per model, so each model gets its best
chance; the score cannot be raised by deforming the model.

Outputs: <prefix>_fit.json (camera, IoU, pixels missed and added) and <prefix>_overlay.png (green = photo only,
magenta = model only, grey = both). The camera is also written in Blender terms so a beauty render can be made from
exactly the photo's viewpoint (render_photo_view.py).
usage: python recon/photo_fit.py photo_cutout.png model.glb out_prefix
"""
import json, sys, os
import numpy as np, cv2, trimesh
from scipy.optimize import minimize
from scipy import ndimage

STEP = np.array([8, 4, 2, 2.5, 250, 30, 30, 0.3])          # initial simplex size per parameter


def load_mesh(path, faces=40000):
    s = trimesh.load(path, force='scene')
    m = trimesh.util.concatenate([s.geometry[s.graph.get(n)[1]].copy().apply_transform(s.graph.get(n)[0]) for n in s.graph.nodes_geometry])
    if len(m.faces) > faces:                                     # outline only: a decimated copy renders the same silhouette
        import fast_simplification
        v, f = fast_simplification.simplify(m.vertices, m.faces, 1 - faces / len(m.faces)); m = trimesh.Trimesh(v, f, process=False)
    return m


def camera(p, W, H):
    """p = yaw, pitch, roll (deg), distance (m), focal (px), du, dv (px), target height (m).
    Yaw 0 looks at the truck's front (camera on -Z); yaw +90 at the passenger side (+X)."""
    yaw, pitch, roll, d, f, du, dv, ty = p
    a, b, r = np.deg2rad([yaw, pitch, roll])
    dirv = np.array([np.sin(a) * np.cos(b), np.sin(b), -np.cos(a) * np.cos(b)])      # from target to camera
    C = np.array([0, ty, 0]) + d * dirv
    fwd = -dirv; right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    cr, sr = np.cos(r), np.sin(r); right, up = cr * right + sr * up, -sr * right + cr * up
    return C, np.stack([right, up, fwd]), f, (W / 2 + du, H / 2 + dv)


def project(V, p, W, H):
    C, Rm, f, (cx, cy) = camera(p, W, H)
    Q = (V - C) @ Rm.T
    z = np.maximum(Q[:, 2], 1e-3)
    return np.c_[cx + f * Q[:, 0] / z, cy - f * Q[:, 1] / z], Q[:, 2]


def render(mesh, p, W, H):
    P, z = project(mesh.vertices, p, W, H)
    img = np.zeros((H, W), np.uint8)
    ok = (z[mesh.faces] > 0.1).all(1)
    tris = np.round(P[mesh.faces[ok]] * 4).astype(np.int32)
    cv2.fillPoly(img, list(tris), 1, lineType=cv2.LINE_8, shift=2)
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))       # sub-pixel triangles leave pin holes
    return ndimage.binary_fill_holes(img)


def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))


def fit(mesh, mask, inits):
    H, W = mask.shape
    small = cv2.resize(mask.astype(np.uint8), (W // 2, H // 2), interpolation=cv2.INTER_AREA) > 0
    def loss(p, sm=True):
        q = np.array(p, float)
        if sm: q[4] /= 2; q[5] /= 2; q[6] /= 2
        m = render(mesh, q, W // 2, H // 2) if sm else render(mesh, q, W, H)
        return 1 - iou(m, small if sm else mask)
    # coarse search from every starting view at half resolution, then refine the best two at full resolution
    simplex = lambda p, k=1.0: np.vstack([p] + [p + np.eye(len(p))[i] * STEP[i] * k for i in range(len(p))])
    coarse = sorted((minimize(loss, p0, method='Nelder-Mead', options={'maxiter': 300, 'initial_simplex': simplex(np.array(p0, float))}) for p0 in inits), key=lambda r: r.fun)[:2]
    best = min((minimize(lambda p: loss(p, False), r.x, method='Nelder-Mead', options={'maxiter': 600, 'xatol': 1e-3, 'fatol': 1e-5, 'initial_simplex': simplex(r.x, 0.3)}) for r in coarse), key=lambda r: r.fun)
    return best.x, 1 - best.fun


def overlay(photo_rgba, mask, model_mask):
    rgb = photo_rgba[:, :, :3].copy(); out = (rgb * 0.35 + 255 * 0.35).astype(np.uint8)
    out[mask & model_mask] = (out[mask & model_mask] * 0.6 + np.array([120, 120, 120]) * 0.4).astype(np.uint8)
    out[mask & ~model_mask] = [40, 200, 40]
    out[~mask & model_mask] = [200, 40, 200]
    return out


def blender_camera(p, W, H, sensor=36.0):
    C, Rm, f, (cx, cy) = camera(p, W, H)
    # glTF (Y up, -Z front) -> Blender (Z up): (x, y, z) -> (x, -z, y)
    tob = lambda v: [float(v[0]), float(-v[2]), float(v[1])]
    return {'location': tob(C), 'forward': tob(Rm[2]), 'up': tob(Rm[1]), 'lens_mm': float(f * sensor / W), 'sensor_mm': sensor,
            'shift_x': float(-(cx - W / 2) / W), 'shift_y': float((cy - H / 2) / W), 'resolution': [W, H]}


if __name__ == '__main__':
    photo, model, prefix = sys.argv[1:4]
    rgba = cv2.imread(photo, cv2.IMREAD_UNCHANGED); mask = rgba[:, :, 3] > 128
    mesh = load_mesh(model)
    H, W = mask.shape
    inits = [[yaw, pitch, 0, d, f, 0, 0, 1.0] for yaw in (50, 65) for pitch in (10, 18) for d, f in ((10, 900), (16, 1400))]
    p, score = fit(mesh, mask, inits)
    mm = render(mesh, p, W, H)
    cv2.imwrite(prefix + '_overlay.png', overlay(rgba, mask, mm))
    res = {'photo': os.path.basename(photo), 'model': os.path.basename(model), 'iou': round(score, 4),
           'photo_only_px': int((mask & ~mm).sum()), 'model_only_px': int((~mask & mm).sum()), 'photo_px': int(mask.sum()),
           'camera': dict(zip(['yaw_deg', 'pitch_deg', 'roll_deg', 'distance_m', 'focal_px', 'du_px', 'dv_px', 'target_y_m'], np.round(p, 3).tolist())),
           'blender': blender_camera(p, W, H)}
    json.dump(res, open(prefix + '_fit.json', 'w'), indent=1)
    print(json.dumps({k: res[k] for k in ('iou', 'photo_only_px', 'model_only_px', 'camera')}, indent=1))
