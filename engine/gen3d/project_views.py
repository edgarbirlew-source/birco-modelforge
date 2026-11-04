# usage: python project_views.py TEXTURED.glb SHEET_DIR OUT_TEXTURE.png DEBUG_PREFIX
# Bakes the four straight-on reference views (front, back, left, right) onto the mesh's UV texture by orthographic
# projection with a depth test, blended by surface direction; surfaces no view sees (roof, wheel wells) keep the
# generated texture. Frame: the GLB root matrix puts the mesh in the G3 frame (x right->left is -x, y up, z rear).
import os, sys, json, struct, io, numpy as np
from PIL import Image
from scipy import ndimage
src, sd, outp, dbg = sys.argv[1:5]
b = open(src, 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L]); B0 = 20 + L + 8; binb = b[B0:]
def acc(i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
    dt = {5126: np.float32, 5125: np.uint32}[a['componentType']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); arr = np.frombuffer(binb[o:o + a['count'] * n * 4], dt)
    return arr.reshape(-1, n) if n > 1 else arr
pr = j['meshes'][0]['primitives'][0]
P = acc(pr['attributes']['POSITION']).astype(np.float64); UV = acc(pr['attributes']['TEXCOORD_0']).astype(np.float64); F = acc(pr['indices']).reshape(-1, 3).astype(np.int64)
M = np.array(j['nodes'][1]['matrix']).reshape(4, 4).T; X = P @ M[:3, :3].T + M[:3, 3]
im = j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
bv = j['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0)
T0 = np.asarray(Image.open(io.BytesIO(binb[o:o + bv['byteLength']])).convert('RGB')).astype(np.float32); N = T0.shape[0]
# smooth normals (merged across UV seams)
_, inv = np.unique(np.round(X, 5), axis=0, return_inverse=True); inv = inv.ravel()
fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); vn = np.zeros((inv.max() + 1, 3)); np.add.at(vn, inv[F].ravel(), np.repeat(fn, 3, 0))
VN = vn[inv]; VN /= np.linalg.norm(VN, axis=1, keepdims=True) + 1e-12

def raster(p2, attrs, W, H, depth=None):
    """Rasterise triangles given pixel coords p2 (V,2); returns per-pixel attribute image (H,W,k) and a mask.
    With depth (V,), keeps the nearest (smallest depth) surface."""
    k = attrs.shape[1]; out = np.zeros((H, W, k), np.float32); zb = np.full((H, W), np.inf, np.float32); mask = np.zeros((H, W), bool)
    T = p2[F]; A = attrs[F]; D = depth[F] if depth is not None else None
    x0 = np.clip(np.floor(T[:, :, 0].min(1)).astype(int), 0, W - 1); x1 = np.clip(np.ceil(T[:, :, 0].max(1)).astype(int), 0, W - 1)
    y0 = np.clip(np.floor(T[:, :, 1].min(1)).astype(int), 0, H - 1); y1 = np.clip(np.ceil(T[:, :, 1].max(1)).astype(int), 0, H - 1)
    for t in range(len(F)):
        if x1[t] < x0[t] or y1[t] < y0[t]: continue
        xs, ys = np.meshgrid(np.arange(x0[t], x1[t] + 1) + .5, np.arange(y0[t], y1[t] + 1) + .5)
        (ax, ay), (bx, by), (cx, cy) = T[t]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12: continue
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den; l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den; l3 = 1 - l1 - l2
        ins = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
        if not ins.any(): continue
        yy, xx = (ys[ins] - .5).astype(int), (xs[ins] - .5).astype(int)
        val = l1[ins, None] * A[t, 0] + l2[ins, None] * A[t, 1] + l3[ins, None] * A[t, 2]
        if D is not None:
            z = l1[ins] * D[t, 0] + l2[ins] * D[t, 1] + l3[ins] * D[t, 2]; nearer = z < zb[yy, xx]
            yy, xx, val, z = yy[nearer], xx[nearer], val[nearer], z[nearer]; zb[yy, xx] = z
        out[yy, xx] = val; mask[yy, xx] = True
    return out, mask, zb

# texel -> 3D position and normal
uvpx = np.c_[UV[:, 0] * N, UV[:, 1] * N]
TX, tmask, _ = raster(uvpx, np.c_[X, VN].astype(np.float32), N, N)
Pt, Nt = TX[..., :3], TX[..., 3:]; Nt /= np.linalg.norm(Nt, axis=-1, keepdims=True) + 1e-9
lo, hi = X.min(0), X.max(0)
# view definitions: image-right axis, image-down axis, viewing direction (toward the camera), panel file
VIEWS = {'front': ((-1, 0, 0), (0, -1, 0), (0, 0, -1)), 'back': ((1, 0, 0), (0, -1, 0), (0, 0, 1)),
         'left': ((0, 0, 1), (0, -1, 0), (-1, 0, 0)), 'right': ((0, 0, -1), (0, -1, 0), (1, 0, 0))}
acc_c = np.zeros_like(T0); acc_w = np.zeros(T0.shape[:2], np.float32); dbgims = []
SKIP = set(os.environ.get('SKIP_VIEWS', '').split(','))  # e.g. front: the paint model already textured from that view
for v, (ra, da, cam) in VIEWS.items():
    if v in SKIP: continue
    ra, da, cam = map(np.array, (ra, da, cam))
    img = np.asarray(Image.open('%s/sheet_%s.png' % (sd, v)).convert('RGB')).astype(np.float32)
    # silhouette: differs from the panel's border colour; bbox of the largest component
    border = np.median(np.r_[img[:3].reshape(-1, 3), img[-3:].reshape(-1, 3), img[:, :3].reshape(-1, 3), img[:, -3:].reshape(-1, 3)], 0)
    fg = np.abs(img - border).max(-1) > 28; fg = ndimage.binary_opening(fg, iterations=2); fg = ndimage.binary_fill_holes(ndimage.binary_closing(fg, iterations=3))
    lab, n = ndimage.label(fg); big = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
    ys, xs = np.where(big); bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    # shadow under the truck sits below the tyres: trim rows where the silhouette is much wider than the tyres' footprint
    # (kept simple: the bottom of the bbox is the lowest row with >2% foreground)
    rows = big.sum(1); by1 = np.where(rows > 0.02 * (bx1 - bx0))[0].max() + 1
    # mesh projected extent; start from the bbox fit, then refine scale/offset by silhouette overlap (vertex splats),
    # which ignores the ground shadow and panels that crop the truck
    pu, pv = X @ ra, X @ da; u0, u1, v0, v1 = pu.min(), pu.max(), pv.min(), pv.max()
    sx, sy = (bx1 - bx0) / (u1 - u0), (by1 - by0) / (v1 - v0); ox, oy = bx0, by0
    H, W = img.shape[:2]; fgd = fg
    def iou(q):
        a, bb_, c, d = q; xx = ((pu - u0) * a + c).astype(int); yy = ((pv - v0) * bb_ + d).astype(int)
        ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H); m = np.zeros((H, W), bool); m[yy[ok], xx[ok]] = True
        m = ndimage.binary_closing(m, iterations=2) | m; inter = (m & fgd).sum(); return -inter / ((m | fgd).sum() + 1e-9)
    from scipy.optimize import minimize
    best = min((minimize(iou, [sx * k, sy * k2, ox, oy], method='Nelder-Mead', options={'xatol': 0.2, 'fatol': 1e-4, 'maxiter': 400}) for k in (0.95, 1.0) for k2 in (0.9, 1.0)), key=lambda r: r.fun)
    sx, sy, bx0, by0 = best.x; print(v, 'silhouette IoU', round(-best.fun, 3))
    ov = img.copy(); xx = ((pu - u0) * sx + bx0).astype(int); yy = ((pv - v0) * sy + by0).astype(int); ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)
    ov[yy[ok], xx[ok]] = ov[yy[ok], xx[ok]] * 0.5 + np.array([255, 0, 0]) * 0.5; ov[fg & ~ndimage.binary_erosion(fg)] = (0, 255, 0)
    Image.fromarray(ov.astype(np.uint8)).save('%s_fit_%s.png' % (dbg, v))
    # depth buffer of the mesh as seen from this view, at the panel's resolution
    p2 = np.c_[(pu - u0) * sx + bx0, (pv - v0) * sy + by0]
    _, _, zb = raster(p2, np.zeros((len(X), 1), np.float32), W, H, depth=-(X @ cam))
    # project texels
    tu = ((Pt @ ra) - u0) * sx + bx0; tv = ((Pt @ da) - v0) * sy + by0; tz = -(Pt @ cam)
    xi, yi = np.clip(tu.astype(int), 0, W - 1), np.clip(tv.astype(int), 0, H - 1)
    zslack = 0.04 + 0.02 * np.ones_like(tz)
    vis = tmask & (tz <= zb[yi, xi] + zslack) & fg[yi, xi] & (tu >= 0) & (tu < W) & (tv >= 0) & (tv < H)
    facing = np.clip(Nt @ cam, 0, 1)
    w = np.where(vis, facing ** 3, 0).astype(np.float32)
    col = np.stack([ndimage.map_coordinates(img[..., c], [tv, tu], order=1, mode='nearest') for c in range(3)], -1)
    acc_c += col * w[..., None]; acc_w += w
    print(v, 'panel bbox', (bx0, by0, bx1, by1), 'scale px/m', round(sx, 1), round(sy, 1), 'texels', int((w > 0.05).sum()))
w0 = 0.08 + np.clip(Nt[..., 1], 0, 1) ** 2 * 1.5     # generated texture keeps the roof and hidden surfaces
out = (acc_c + T0 * w0[..., None]) / (acc_w + w0)[..., None]
out[~tmask] = T0[~tmask]
# bleed texel colours 3 px past UV island edges to avoid dark seams
_, (iy, ix) = ndimage.distance_transform_edt(~tmask, return_indices=True); near = ndimage.distance_transform_edt(~tmask) <= 3
out[near & ~tmask] = out[iy, ix][near & ~tmask]
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(outp)
Image.fromarray(np.clip(acc_w / (acc_w + w0) * 255, 0, 255).astype(np.uint8)).resize((1024, 1024)).save(dbg + '_projweight.png')
print('WROTE', outp, 'projected share', round(float((acc_w / (acc_w + w0))[tmask].mean()), 2))
