"""Paint layer for the teacup bucket, generated ONLY from vector shapes (R2: no photo pixels).

Face shapes are outlines traced on photo t1 (2000x1500 px) and ray-cast onto the fitted body through t1's solved
camera, giving (angle, height) on the surface. The foot's petal band is procedural (16 alternating petals counted
on t1). Output: a texture in (angle, height) space + work/paint_shapes.json (the editable vector source).
"""
import json, os, numpy as np, cv2, trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
import cupmodel as cm
import fit as bf

TW, TH = 4800, 2048
O = (500, 560)  # crop origin used when tracing
COL = dict(white=(0.94, 0.93, 0.91), lavender=(0.80, 0.72, 0.90), pink=(0.91, 0.27, 0.47), blue=(0.18, 0.52, 0.86),
           yellow=(0.98, 0.82, 0.10), black=(0.03, 0.03, 0.03), gold=(0.80, 0.60, 0.12), cheek=(0.93, 0.33, 0.52))


def ell(cx, cy, rx, ry, n=48, rot=0.0):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(rot), np.sin(rot)
    x, y = rx * np.cos(t), ry * np.sin(t)
    return [(cx + c * a - s * b, cy + s * a + c * b) for a, b in zip(x, y)]


def stroke(pts, w0, w1=None, wmid=None):
    """Polygon around a polyline with width tapering w0 -> wmid -> w1 (crop px)."""
    P = np.array(pts, float); n = len(P)
    # densify
    Q = []
    for a, b in zip(P[:-1], P[1:]):
        for t in np.linspace(0, 1, 12, endpoint=False): Q.append(a + (b - a) * t)
    Q.append(P[-1]); Q = np.array(Q)
    T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], -1)
    s = np.linspace(0, 1, len(Q)); w1 = w0 if w1 is None else w1
    w = w0 + (w1 - w0) * s if wmid is None else np.where(s < 0.5, w0 + (wmid - w0) * s * 2, wmid + (w1 - wmid) * (s - 0.5) * 2)
    L, R = Q + N * w[:, None] / 2, Q - N * w[:, None] / 2
    return [tuple(p) for p in np.concatenate([L, R[::-1]])]


# traced on t1 (crop coords, origin O); widths in crop px
SHAPES = [
    ('black', stroke([(40, 98), (50, 86), (64, 92)], 9, 6, 13)),                          # left brow (partly hidden)
    ('black', ell(80, 197, 21, 36)),                                                      # left eye
    ('black', stroke([(55, 156), (85, 168), (104, 185), (118, 207)], 3, 3)),               # left lash line
    ('cheek', ell(86, 300, 20, 38)),                                                      # left cheek
    ('black', [(122, 345), (138, 372), (160, 398), (190, 425), (215, 432), (240, 422), (246, 408),
               (215, 405), (185, 395), (155, 378)]),                                       # mouth
    ('gold', stroke([(192, 205), (208, 180), (250, 168), (300, 172), (345, 200), (370, 245), (365, 295),
                     (335, 335), (290, 360), (240, 368)], 22, 14, 32)),                    # gold crescent
    ('black', stroke([(530, 128), (548, 110), (578, 104), (604, 112), (610, 126)], 12, 10, 18)),  # right brow
    ('black', ell(536, 218, 37, 42)),                                                     # right eye
    ('black', stroke([(458, 220), (490, 196), (530, 180), (568, 180), (600, 196)], 3, 3)),  # right lash line
    ('cheek', ell(542, 330, 41, 48)),                                                     # right cheek
]


def to_surface(cam, mesh, pts_crop):
    """Ray-cast crop-px points through the t1 camera onto the body; return (u, v) texture px or None."""
    inter = trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    R, t, C = bf.ft.look_at(cam['az'], cam['el'], cam['d'], cam['roll'], np.array([cam['tx'], cam['ty'], cam['tz']]))
    uv = []
    for (x, y) in pts_crop:
        px, py = (x + O[0]) / 2.0, (y + O[1]) / 2.0                    # 2000x1500 -> 1000x750 work res
        d = R.T @ np.array([(px - bf.ft.W / 2) / cam['f'], (py - bf.ft.Hh / 2) / cam['f'], 1.0]); d /= np.linalg.norm(d)
        loc, _, _ = inter.intersects_location([C], [d], multiple_hits=False)
        if len(loc) == 0: continue                   # point just past the outline (shape wraps out of view)
        p = loc[0]; th = np.arctan2(p[1], p[0]) % (2 * np.pi)
        uv.append((th / (2 * np.pi) * TW, (1 - p[2] / cm.H_ASSUMED) * TH))
    return uv if len(uv) >= 0.7 * len(pts_crop) else None


def paint(r, cam, z_neck_frac):
    H = cm.H_ASSUMED
    tex = np.zeros((TH, TW, 3), np.float32); tex[:] = COL['white']
    vn = lambda zf: int((1 - zf) * TH)                                   # height fraction -> texture row
    tex[vn(z_neck_frac):, :] = COL['lavender']                           # foot
    tex[vn(0.045):, :] = COL['yellow']                                   # foot rim band
    tex[:vn(0.975), :] = COL['yellow']                                   # top rim band
    # petals: 16, alternating pink/blue. t1 close-up: flat tops cut by the neck, near-parallel sides, round bottoms,
    # almost touching at the top, reaching ~70% of the way down the foot onto the lavender
    n = 16; top, bot = vn(z_neck_frac + 0.01), vn(z_neck_frac - 0.72 * (z_neck_frac - 0.045))
    for k in range(n):
        cx = (k + 0.5) / n * TW; w = TW / n * 0.46
        pts = [(cx - w * np.cos(t), top + (bot - top) * np.sin(t) ** 0.55) for t in np.linspace(0, np.pi, 60)]
        cv2.fillPoly(tex, [np.round(np.array(pts) * 4).astype(np.int32)], COL['pink' if k % 2 == 0 else 'blue'], cv2.LINE_AA, shift=2)
    # face, ray-cast from t1
    V, F = cm.lathe(r, nt=256); mesh = trimesh.Trimesh(V, F, process=False)
    out = []; miss = 0; uvs = [to_surface(cam, mesh, poly) for _, poly in SHAPES]
    # the left cheek sits on t1's outline (half of it wraps out of view): place the right cheek's surface shape,
    # mirrored, at the ray-cast centre of the left one (the face is drawn symmetric)
    if uvs[3] is None and uvs[9] is not None:
        c = to_surface(cam, mesh, [(86, 300)])
        if c:
            R = np.array(uvs[9]); m = R.mean(0); uvs[3] = [(c[0][0] - (a - m[0]), c[0][1] + (b - m[1])) for a, b in R]
    for (col, poly), uv in zip(SHAPES, uvs):
        if uv is None: miss += 1; continue
        cv2.fillPoly(tex, [np.round(np.array(uv) * 4).astype(np.int32)], COL[col], cv2.LINE_AA, shift=2)
        out.append(dict(colour=col, rgb=COL[col], uv_px=[[round(a, 1), round(b, 1)] for a, b in uv]))
    json.dump(dict(texture_px=[TW, TH], u='angle/(2pi)', v='1 - height/H', colours=COL, petals=dict(count=16, colours=['pink', 'blue']),
                   shapes=out, shapes_missed=miss), open(f'{HERE}/work/paint_shapes.json', 'w'), indent=0)
    return (np.clip(tex, 0, 1) * 255).astype(np.uint8)[..., ::-1], miss
