"""Quick look at a fit: real mesh of the fitted body + wheels, outline overlap per photo, red/green sheet.

usage: python -m recon.g7.evalfit PHOTO_DIR CUTOUT_DIR FIT_JSON OUT_JPG [full|body]
"""
import sys, json
import numpy as np, cv2, trimesh
from ..gt40_body import run4, owner as OW, build, wheels as WH
from . import tbody as TB, contour as CT


def fitted_body(fit):
    spec, _ = OW.merge(OW.load(None)); ws = OW.wheel_specs(spec)
    ws = TB.wheel_specs_for(fit['shape'], ws)
    b = TB.G7Body(fit['shape'], crease=fit.get('crease', run4.CREASE), wheel_specs=ws)
    return b, ws


def quick_mesh(b, ws):
    body = build.weld(*build.body_mesh(b, 180, 220)[:3])[0]
    W = [WH.wheel_solid(sp, 36)[0] for sp in ws.values()]
    m = trimesh.util.concatenate([body] + W); m.vertices = m.vertices * 0.0254
    return m


def main():
    photo_dir, cut, fitp, out = sys.argv[1:5]; which = sys.argv[5] if len(sys.argv) > 5 else 'body'
    fit = json.load(open(fitp)); b, ws = fitted_body(fit); m = quick_mesh(b, ws)
    tiles = []; res = {}
    for v in CT.fitted_views(photo_dir, fit, cut):
        M = CT.raster(m, v); tg = v[which]; i = CT.iou(M, tg)
        da, db, fp = CT.outline_dist_in(M, tg, v, m)
        res[v['file']] = {'iou': round(i, 4), 'out_in_p90': round(float(np.percentile(da, 90)), 2), 'short_in_p90': round(float(np.percentile(db, 90)), 2)}
        print(v['file'], res[v['file']], flush=True)
        tiles.append(cv2.resize(CT.overlay(v, M, tg, f"{v['file'][13:-4]}  overlap {i:.3f}"), (836, 470)))
    while len(tiles) % 3: tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    ext = m.bounds / 0.0254
    print('dims in: L %.1f W %.1f H %.1f' % tuple(ext[1] - ext[0]))
    json.dump(res, open(out.rsplit('.', 1)[0] + '.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
