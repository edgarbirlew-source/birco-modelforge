"""MF-KATHY2d: bake colour from Kathy's six renderings onto the fitted body (texture atlas, no painting by hand).

The renderings are near-orthographic and the body was fitted to them with fixed cameras (recon.kathy.hull_fit), so
each face can take its colour straight from the rendering that sees it best:

- Atlas: the six renderings tiled 2 x 3 (each at its own pixel size). A face's UVs are its three vertices projected
  by that view's camera into that view's tile, so the texture keeps the renderings' full resolution.
- Which view: the one that faces the surface most squarely (|n . look_dir|, raised to a power) among the views where
  the face is visible. Visibility per view comes from a face-id buffer drawn back to front (painter's order, depth
  along the look direction). A face no view sees takes the view of its nearest seen neighbour.
- Pixels outside the rendering's vehicle mask are never sampled: a face's corners must be inside the mask and its
  centre ERODE_PX inside it in a view, or it drops to the next view. A neighbour vote then evens out the choice.

Check (honest, holdout): for each view, the faces are re-assigned WITHOUT that view, the model is drawn in that view,
and its colour is compared with the rendering inside the vehicle mask (mean absolute RGB error, 0-255, and the share
of pixels within 40). A view that only it can see (the underside) shows up here as a large error, which is the point.
This is not the Perceptifx/Kathy 7.5 score; that bar is judged on the rendered car and is not claimed here.
"""
import numpy as np

POWER = 2.0
VIS_TOL_PX = 1          # a face counts as seen if its id appears in the view's buffer
ERODE_PX = 3            # sample only this far inside the vehicle mask (edge pixels carry background)
SMOOTH_ROUNDS = 3       # neighbour vote on the chosen view (fewer seams and speckles)
TILE_ORDER = ['01_front', '02_rear', '03_left', '04_right', '05_top', '06_underside']


def affine(proj):
    """Fit (u, v) = A @ P + b for a projector (it is affine for an orthographic camera)."""
    P = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
    u, v = proj(P)
    b = np.array([u[0], v[0]])
    A = np.stack([[u[i] - u[0] for i in (1, 2, 3)], [v[i] - v[0] for i in (1, 2, 3)]])
    return A, b


def face_id_buffer(V, F, slot, v, proj, shape):
    """Face id per pixel (-1 = nothing), drawn back to front along the view's look direction."""
    import cv2
    d = np.array(v['camera']['look_dir'], float)
    u, vv = proj(V)
    uv = np.stack([u, vv], -1)
    depth = (V @ d)[F].mean(1)            # larger = further along the look direction = further from the camera
    order = np.argsort(-depth)            # far first, near last (near wins)
    buf = np.full(shape, -1, np.int32)
    tri = np.round(uv[F] * 8).astype(np.int32)
    # draw in chunks with ids encoded as colours of a 3-channel 8-bit image (ids < 2^24)
    img = np.zeros(shape + (3,), np.uint8)
    for f in order:
        i = f + 1
        cv2.fillPoly(img, [tri[f]], (int(i & 255), int((i >> 8) & 255), int((i >> 16) & 255)),
                     lineType=cv2.LINE_8, shift=3)
    ids = img[..., 0].astype(np.int32) | (img[..., 1].astype(np.int32) << 8) | (img[..., 2].astype(np.int32) << 16)
    buf[:] = ids - 1
    return buf, uv


def assign(V, F, views, slots, uvs, bufs, masks, normals, raw=None):
    """Best view per face among `slots` (index into slots, -1 = none seen)."""
    nf = len(F)
    score = np.full((nf, len(slots)), -1.0)
    for k, slot in enumerate(slots):
        d = np.array(views[slot]['camera']['look_dir'], float)
        facing = np.clip(-(normals @ d), 0, None) ** POWER
        seen = np.zeros(nf, bool)
        ids = bufs[slot]
        seen[np.unique(ids[ids >= 0])] = True
        # all three corners inside the vehicle mask, and the face centre inside the eroded mask
        uv = uvs[slot][F]
        h, w = masks[slot].shape
        x = np.clip(np.round(uv[..., 0]).astype(int), 0, w - 1)
        y = np.clip(np.round(uv[..., 1]).astype(int), 0, h - 1)
        cx = np.clip(np.round(uv[..., 0].mean(1)).astype(int), 0, w - 1)
        cy = np.clip(np.round(uv[..., 1].mean(1)).astype(int), 0, h - 1)
        rm = (raw if raw is not None else masks)[slot]
        inmask = rm[y, x].all(1) & masks[slot][cy, cx]
        ok = seen & inmask & (facing > 0)
        score[ok, k] = facing[ok]
    best = np.where(score.max(1) > 0, score.argmax(1), -1)
    return best, score > 0


def smooth_views(best, score_ok, adjacency, rounds=SMOOTH_ROUNDS):
    """Each face takes the view most of its edge neighbours use, if that view is valid for it."""
    b = best.copy()
    a0, a1 = adjacency[:, 0], adjacency[:, 1]
    nv = score_ok.shape[1]
    for _ in range(rounds):
        votes = np.zeros((len(b), nv))
        ok0, ok1 = b[a1] >= 0, b[a0] >= 0
        np.add.at(votes, (a0[ok0], b[a1][ok0]), 1)
        np.add.at(votes, (a1[ok1], b[a0][ok1]), 1)
        votes[~score_ok] = -1
        win = votes.argmax(1)
        take = (votes.max(1) >= 2) & (b >= 0)
        b[take] = win[take]
    return b


def fill_unseen(best, F, centroids):
    """Faces no view sees take their nearest seen face's view."""
    from scipy.spatial import cKDTree
    seen = best >= 0
    if seen.all() or not seen.any():
        return best
    t = cKDTree(centroids[seen])
    _, j = t.query(centroids[~seen])
    out = best.copy()
    out[~seen] = best[seen][j]
    return out


def tile_layout(ims):
    """2 columns x 3 rows; returns atlas image and each slot's (x0, y0) offset."""
    w = max(im.shape[1] for im in ims.values())
    h = max(im.shape[0] for im in ims.values())
    atlas = np.zeros((3 * h, 2 * w, 3), np.uint8)
    off = {}
    for i, slot in enumerate(TILE_ORDER):
        x0, y0 = (i % 2) * w, (i // 2) * h
        im = ims[slot]
        atlas[y0:y0 + im.shape[0], x0:x0 + im.shape[1]] = im
        off[slot] = (x0, y0)
    return atlas, off


def render_view(V, F, slot, v, proj, shape, face_view, slots, projs, ims, buf):
    """Draw the model in `slot` using each face's assigned view's colour (holdout render)."""
    A, b = affine(proj)
    d = np.array(v['camera']['look_dir'], float)
    out = np.zeros(shape + (3,), np.uint8)
    has = buf >= 0
    ys, xs = np.nonzero(has)
    f = buf[ys, xs]
    # 3D point on each pixel's face: P = P0 + t d with A P0 = (u,v) - b, P0 . d = 0, then onto the face plane
    M = np.vstack([A, d])
    Minv = np.linalg.inv(M)
    rhs = np.stack([xs - b[0], ys - b[1], np.zeros_like(xs, float)], -1)
    P0 = rhs @ Minv.T
    tri = V[F[f]]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    den = n @ d if n.ndim == 1 else (n * d).sum(1)
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    t = ((tri[:, 0] - P0) * n).sum(1) / den
    P = P0 + t[:, None] * d
    src = face_view[f]
    for k, s2 in enumerate(slots):
        sel = src == k
        if not sel.any():
            continue
        u2, v2 = projs[s2](P[sel])
        im = ims[s2]
        x = np.clip(np.round(u2).astype(int), 0, im.shape[1] - 1)
        y = np.clip(np.round(v2).astype(int), 0, im.shape[0] - 1)
        out[ys[sel], xs[sel]] = im[y, x]
    return out, has


def bake(meshes, views, ims, masks, derived, projector):
    """Return (scene_parts, atlas, report). meshes: {'body': trimesh, 'wheels': trimesh}."""
    import trimesh
    from PIL import Image
    slots = list(TILE_ORDER)
    projs = {s: projector(s, views[s], derived) for s in slots}
    allm = trimesh.util.concatenate(list(meshes.values()))
    V, F = allm.vertices, allm.faces
    normals = allm.face_normals
    shapes = {s: masks[s].shape for s in slots}
    bufs, uvs = {}, {}
    for s in slots:
        bufs[s], uv = face_id_buffer(V, F, s, views[s], projs[s], shapes[s])
        uvs[s] = uv
    import cv2
    k = np.ones((2 * ERODE_PX + 1, 2 * ERODE_PX + 1), np.uint8)
    raw = {s: masks[s].astype(bool) for s in masks}
    masks = {s: cv2.erode(masks[s].astype(np.uint8), k).astype(bool) for s in masks}
    adj = allm.face_adjacency
    best, ok = assign(V, F, views, slots, uvs, bufs, masks, normals, raw)
    best = smooth_views(best, ok, adj)
    unseen = int((best < 0).sum())
    best = fill_unseen(best, F, allm.triangles_center)
    best = np.where(best < 0, 2, best)       # nothing seen at all (cannot happen on a fitted body): left view
    atlas, off = tile_layout(ims)
    AH, AW = atlas.shape[:2]
    # per-face UVs into the atlas
    fuv = np.zeros((len(F), 3, 2))
    for k, s in enumerate(slots):
        sel = best == k
        uv = uvs[s][F[sel]]
        x0, y0 = off[s]
        fuv[sel, :, 0] = (uv[..., 0] + x0 + 0.5) / AW
        fuv[sel, :, 1] = 1.0 - (uv[..., 1] + y0 + 0.5) / AH
    report = {'faces': int(len(F)), 'faces_unseen_filled': unseen,
              'faces_by_view': {s: int((best == k).sum()) for k, s in enumerate(slots)},
              'atlas_px': [int(AW), int(AH)], 'holdout': {}}
    # holdout check per view
    for k, s in enumerate(slots):
        others = [x for x in slots if x != s]
        b2, ok2 = assign(V, F, views, others, uvs, bufs, masks, normals, raw)
        b2 = smooth_views(b2, ok2, adj)
        b2 = fill_unseen(b2, F, allm.triangles_center)
        b2 = np.where(b2 < 0, 0, b2)
        img, has = render_view(V, F, s, views[s], projs[s], shapes[s], b2, others, projs, ims, bufs[s])
        m = raw[s] & has
        diff = np.abs(img[m].astype(int) - ims[s][m].astype(int)).mean(1)
        report['holdout'][s] = {'mean_abs_rgb_err': round(float(diff.mean()), 1),
                                'share_within_40': round(float((diff <= 40).mean()), 3),
                                'px': int(m.sum())}
    # split the concatenated faces back into the named parts, each face with its own three UVs
    parts, start = {}, 0
    tex = Image.fromarray(atlas[..., ::-1])   # BGR -> RGB
    for name, mesh in meshes.items():
        n = len(mesh.faces)
        fv = mesh.vertices[mesh.faces].reshape(-1, 3)
        ff = np.arange(len(fv)).reshape(-1, 3)
        uvp = fuv[start:start + n].reshape(-1, 2)
        mat = trimesh.visual.material.PBRMaterial(baseColorTexture=tex, metallicFactor=0.3 if name == 'body' else 0.0,
                                                  roughnessFactor=0.35 if name == 'body' else 0.8)
        tm = trimesh.Trimesh(fv, ff, process=False,
                             visual=trimesh.visual.TextureVisuals(uv=uvp, material=mat))
        parts[name] = tm
        start += n
    return parts, atlas, report
