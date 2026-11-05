"""Silhouette match at a solved photo camera, per part group (owner spec C15: hood, grille, headlights, bumper, flares,
tyre size each within 3 % of the photo).

usage: python -m engine.fuse.silhouette IDMASK.png GROUPS.json TRACE.json PHOTO.png OUT.json OVERLAY.jpg

IDMASK.png  engine/qc/idmask_render.py output at the photo's camera (red = 20 * group number)
TRACE.json  edges traced on the photo per group ('points', px) and/or 'silhouette': true where the part's outer edge is
            the truck's outline (then the photo's alpha mask gives that edge exactly)
Deviation per group: every traced point -> nearest edge pixel of the model part (px); where 'silhouette', also every
photo outline pixel near the part's outline -> the part's outline, and the part's outline -> the photo outline (both
ways). The outline is that of the model with its see-through gaps filled (a panel gap that shows background is not
outline); the photo mask is filled the same way. Reported as mean, 90th percentile and max in px and as % of the part's size on screen (diagonal of its box).
PASS when the mean is within 3 % of the part size. 'size' groups also compare box width and height (%).
"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd


def edge(m):
    return m & ~nd.binary_erosion(m)


def dist_to(mask):
    return nd.distance_transform_edt(~mask)


def run(idp, gp, tp, php, outp, ovp, limit=3.0):
    ids = np.array(Image.open(idp)); alpha_m = ids[:, :, 3] > 0; gid = np.round(ids[:, :, 0] / 20.0).astype(int)
    gid[~alpha_m] = 0
    solid_m = nd.binary_fill_holes(alpha_m)                                  # see-through gaps inside the model are not its outline
    groups = list(json.load(open(gp)).keys()); T = json.load(open(tp))
    ph = Image.open(php).convert('RGBA'); pa = nd.binary_fill_holes(np.array(ph)[:, :, 3] > 127)
    if ph.size != (ids.shape[1], ids.shape[0]): raise SystemExit('photo and mask sizes differ')
    p_edge = edge(pa); d_photo = dist_to(p_edge)
    res = {}
    ov = Image.blend(ph.convert('RGB'), Image.new('RGB', ph.size, (0, 0, 0)), 0.45); dr = ImageDraw.Draw(ov)
    model_edge_all = np.zeros_like(pa)
    for name, g in T['groups'].items():
        k = groups.index(name) + 1; gm = gid == k
        if not gm.any(): res[name] = dict(status='FAIL', reason='part not visible at this camera'); continue
        e = edge(gm); model_edge_all |= e; d_model = dist_to(e)
        ys, xs = np.nonzero(gm); size = float(np.hypot(xs.max() - xs.min(), ys.max() - ys.min()))
        dd, parts = [], {}
        P = np.array(g.get('points', []), float)
        if len(P):
            d = d_model[np.clip(P[:, 1].round().astype(int), 0, gm.shape[0] - 1), np.clip(P[:, 0].round().astype(int), 0, gm.shape[1] - 1)]
            dd.append(d); parts['traced_points'] = dict(n=int(len(P)), mean_px=round(float(d.mean()), 1), max_px=round(float(d.max()), 1))
        if g.get('silhouette'):
            sil = e & nd.binary_dilation(~solid_m, iterations=2)                 # model part edge that is the model outline
            if sil.sum() > 20:
                near = nd.binary_dilation(sil, iterations=40) & p_edge            # photo outline near it
                d1 = dist_to(sil)[near]; d2 = d_photo[sil]
                dd += [d1, d2]
                parts['outline'] = dict(photo_px=int(near.sum()), model_px=int(sil.sum()), photo_to_model_mean_px=round(float(d1.mean()), 1),
                                        model_to_photo_mean_px=round(float(d2.mean()), 1))
        if not dd: res[name] = dict(status='FAIL', reason='no edge to compare'); continue
        d = np.concatenate(dd)
        r = dict(what=g['what'], size_px=round(size, 1), mean_px=round(float(d.mean()), 1), p90_px=round(float(np.percentile(d, 90)), 1),
                 max_px=round(float(d.max()), 1), mean_pct=round(100 * float(d.mean()) / size, 2),
                 p90_pct=round(100 * float(np.percentile(d, 90)) / size, 2), parts=parts)
        ok = r['mean_pct'] <= limit
        if g.get('size') and len(P):
            w_p, h_p = np.ptp(P[:, 0]), np.ptp(P[:, 1]); w_m, h_m = xs.max() - xs.min(), ys.max() - ys.min()
            r['size'] = dict(photo_w_px=round(float(w_p)), model_w_px=int(w_m), width_pct=round(100 * (w_m - w_p) / w_p, 2),
                             photo_h_px=round(float(h_p)), model_h_px=int(h_m), height_pct=round(100 * (h_m - h_p) / h_p, 2))
            ok = ok and abs(r['size']['width_pct']) <= limit and abs(r['size']['height_pct']) <= limit
        r['status'] = 'PASS' if ok else 'FAIL'; res[name] = r
        for x, y in P: dr.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(255, 220, 0), width=3)
    o = np.array(ov); o[model_edge_all] = [0, 255, 255]; o[p_edge] = [255, 80, 200]
    Image.fromarray(o).resize((o.shape[1] // 2, o.shape[0] // 2)).save(ovp, quality=88)
    out = dict(rule=f'mean edge deviation within {limit} % of the part size on screen (diagonal of its box); size groups also box width and height within {limit} %',
               limit_pct=limit, groups=res, status='PASS' if all(v['status'] == 'PASS' for v in res.values()) else 'FAIL',
               legend='overlay: cyan = model part edges, pink = photo outline (alpha), yellow circles = traced points')
    json.dump(out, open(outp, 'w'), indent=1)
    return out


if __name__ == '__main__':
    r = run(*sys.argv[1:7])
    for k, v in r['groups'].items(): print(k, v.get('status'), v.get('mean_pct'), v.get('p90_pct'), v.get('size', ''), v.get('reason', ''))
