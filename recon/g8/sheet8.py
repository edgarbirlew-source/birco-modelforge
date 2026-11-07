"""Kathy's GT40 reference sheet (Drive GT40 test folder, KATHY_GT40_REFERENCE_SHEET_MASTER.png) as a shape target.

Rule (issue #66, "AI draws, math sizes it"): the sheet sets the SHAPE, the GT40 spec sets the SIZE. Each of the sheet's
four orthographic views (side, front, rear, top) is cut out (SAM 2.1-L, box prompt) and its outline is stretched to the
spec box (side: length 164.5 x height 40.5; front / rear: width 70.0 x height 40.5; top: length 164.5 x width 70.0).
The sheet's own drawn proportions are never used as dimensions.

  cutouts(sheet_png, out_dir, weights)   -> view masks (+ crops) and sheet_views.json
  ortho_mask(mesh, view, size)           -> the model's silhouette in that view, in the same spec box
  reference_match(mesh, sheet_dir)       -> per-view overlap (IoU) and overlay images

usage: python -m recon.g8.sheet8 cut SHEET_PNG OUT_DIR SAM_WEIGHTS
       python -m recon.g8.sheet8 match GLB SHEET_DIR OUT_DIR
"""
import os, sys, json
import numpy as np, cv2

SPEC = dict(length=164.5, width=70.0, height=40.5)
# crop boxes on the 836 x 470 master (x0, y0, x1, y1) and a tight prompt box inside each crop (scaled x3)
VIEWS = {'side': dict(crop=(0, 200, 350, 305), axes=('x', 'z')),
         'front': dict(crop=(650, 0, 800, 90), axes=('y', 'z')),
         'rear': dict(crop=(650, 90, 800, 175), axes=('y', 'z')),
         'top': dict(crop=(615, 190, 800, 290), axes=('x', 'y'))}
UP = 3
GRID = 0.25     # inches per pixel of the comparison raster


def _largest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    if n <= 1: return m.astype(bool)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); return lab == k


def _fill(m):
    m = np.pad(m.astype(np.uint8), 1); h, w = m.shape; ff = m.copy(); msk = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, msk, (0, 0), 1); return (m | (1 - ff)).astype(bool)[1:-1, 1:-1]


def cutouts(sheet, out, weights, boxes=None):
    from ultralytics import SAM
    from PIL import Image
    os.makedirs(out, exist_ok=True); sam = SAM(weights); im = Image.open(sheet).convert('RGB'); rep = {}
    for name, v in VIEWS.items():
        x0, y0, x1, y1 = v['crop']; c = np.asarray(im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * UP, (y1 - y0) * UP), Image.LANCZOS))
        h, w = c.shape[:2]; box = (boxes or {}).get(name, [int(0.02 * w), int(0.05 * h), int(0.98 * w), int(0.97 * h)])
        r = sam(c[..., ::-1].copy(), bboxes=[box], verbose=False)[0]
        m = _fill(_largest(r.masks.data[0].cpu().numpy() > 0.5))
        cv2.imwrite(os.path.join(out, f'{name}_crop.png'), c[..., ::-1]); cv2.imwrite(os.path.join(out, f'{name}_mask.png'), m.astype(np.uint8) * 255)
        ov = c.copy(); ov[m] = (0.55 * ov[m] + 0.45 * np.array([255, 0, 255])).astype(np.uint8)
        cv2.imwrite(os.path.join(out, f'{name}_cut.jpg'), ov[..., ::-1])
        ys, xs = np.nonzero(m); rep[name] = {'crop': v['crop'], 'up': UP, 'bbox_px': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                                             'drawn_aspect': round(float((ys.max() - ys.min() + 1) / (xs.max() - xs.min() + 1)), 4)}
    json.dump(rep, open(os.path.join(out, 'sheet_views.json'), 'w'), indent=1); return rep


def _extent(name):
    a, b = VIEWS[name]['axes']; d = {'x': SPEC['length'], 'y': SPEC['width'], 'z': SPEC['height']}; return d[a], d[b]


def sheet_target(sheet_dir, name):
    """The sheet's mask for one view, stretched to the spec box on a GRID-inch raster (rows = second axis, up = row 0)."""
    m = cv2.imread(os.path.join(sheet_dir, f'{name}_mask.png'), 0) > 127; ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    A, B = _extent(name); W, H = int(round(A / GRID)), int(round(B / GRID))
    return cv2.resize(m.astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA) > 0


def ortho_mask(V, F, name, box=None):
    """Model silhouette in one sheet view on the same raster. V in inches, model frame (x forward to the nose, y left,
    z up). The model's own box is mapped onto the spec box only through the spec numbers (no stretching to fit)."""
    a, b = VIEWS[name]['axes']; ia, ib = 'xyz'.index(a), 'xyz'.index(b)
    P = V[:, [ia, ib]].astype(float)
    if name == 'side': P[:, 0] = -P[:, 0]            # sheet side view: nose on the left (car's left side seen)
    if name == 'rear': P[:, 0] = -P[:, 0]            # rear view: car's left on the viewer's left
    if name == 'top': P[:, 0] = -P[:, 0]             # top view: nose on the left
    A, B = _extent(name); W, H = int(round(A / GRID)), int(round(B / GRID))
    # place: horizontal centred on the model's centre, vertical from the ground (z = 0) or centred (top view)
    lo, hi = (np.array(box[0]), np.array(box[1])) if box is not None else (P.min(0), P.max(0))
    cx = 0.5 * (lo[0] + hi[0]); px = (P[:, 0] - cx) / GRID + W / 2
    py = (H - P[:, 1] / GRID) if b == 'z' else (H / 2 - P[:, 1] / GRID)
    img = np.zeros((H, W), np.uint8); tri = np.stack([px, py], 1)[F].round().astype(np.int32)
    cv2.fillPoly(img, list(tri), 1)
    for t in tri: cv2.polylines(img, [t], True, 1)        # sliver triangles fillPoly drops
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    return _fill(img > 0)


def iou(a, b):
    return float((a & b).sum() / max(1, (a | b).sum()))


def overlay(model, target, label):
    img = np.full(model.shape + (3,), 255, np.uint8); img[target & model] = (200, 200, 200)
    img[model & ~target] = (40, 40, 220); img[target & ~model] = (40, 170, 40)
    img = cv2.copyMakeBorder(img, 26, 0, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(img, label, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA); return img


def reference_match(V, F, sheet_dir, out=None, views=None, box3=None):
    res = {}; tiles = []
    for name in (views or VIEWS):
        T = sheet_target(sheet_dir, name)
        a, b = VIEWS[name]['axes']; ia, ib = 'xyz'.index(a), 'xyz'.index(b)
        bx = None if box3 is None else (np.array(box3[0])[[ia, ib]] * ([-1, 1] if name in ('side', 'rear', 'top') else [1, 1]),
                                         np.array(box3[1])[[ia, ib]] * ([-1, 1] if name in ('side', 'rear', 'top') else [1, 1]))
        if bx is not None: bx = (np.minimum(*bx), np.maximum(*bx))
        M = ortho_mask(V, F, name, bx); i = iou(M, T); res[name] = {'overlap': round(i, 4), 'pass': i >= 0.95}
        tiles.append(overlay(M, T, f'{name}: overlap {i:.3f} (red = model outside sheet, green = model short)'))
    if out:
        w = max(t.shape[1] for t in tiles); tiles = [cv2.copyMakeBorder(t, 0, 8, 0, w - t.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for t in tiles]
        cv2.imwrite(out, np.vstack(tiles))
    return res


def main():
    a = sys.argv[1:]
    if a[0] == 'cut': print(json.dumps(cutouts(a[1], a[2], a[3]), indent=1))
    elif a[0] == 'match':
        import trimesh
        s = trimesh.load(a[1]); m = s.dump(concatenate=True) if hasattr(s, 'dump') else s
        V = np.asarray(m.vertices) / 0.0254; V = V[:, [0, 2, 1]] * [1, -1, 1]     # glTF (x fwd, y up, z right?) -> model frame
        os.makedirs(a[3], exist_ok=True)
        r = reference_match(V, np.asarray(m.faces), a[2], os.path.join(a[3], "reference_match.jpg")); print(json.dumps({k: v["overlap"] for k, v in r.items()}))


if __name__ == '__main__':
    main()
