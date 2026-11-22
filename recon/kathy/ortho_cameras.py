"""MF-KATHY2b: fixed orthographic cameras for one vehicle's six renderings (step 5 of the GT40 method).

Kathy's renderings are near-orthographic studio views on a flat grey background, so each slot gets a fixed
orthographic camera instead of a perspective solve. Scale and crop are normalised from the wheel centres found
in the left and right views (wheelbase in pixels / accepted wheelbase in metres).

Frame (docs/INTEGRATION_CONTRACT.md): metres, Y up, nose -Z, vehicle right +X. Origin: ground plane (Y = 0),
midway between the axles (Z = 0), centreline (X = 0).

usage: python -m recon.kathy.ortho_cameras <vehicle_id> <dir with 01_front.png ... 06_underside.png> [out.json]
Inputs are read only; every file is re-hashed against fixtures/<id>/inputs_manifest.json before use.
"""
import hashlib, json, os, sys
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SLOTS = ['01_front', '02_rear', '03_left', '04_right', '05_top', '06_underside']
IN_M = 0.0254

# Camera per slot: view direction d (camera looks along d), image-right r and image-up u, all in the vehicle frame.
# r = d x u, so every camera is right-handed. Nose side of each image is noted for the reader.
CAMERAS = {
    '01_front':     {'d': [0, 0, 1],  'u': [0, 1, 0],  'nose': 'toward camera'},
    '02_rear':      {'d': [0, 0, -1], 'u': [0, 1, 0],  'nose': 'away from camera'},
    '03_left':      {'d': [1, 0, 0],  'u': [0, 1, 0],  'nose': 'image left'},
    '04_right':     {'d': [-1, 0, 0], 'u': [0, 1, 0],  'nose': 'image right'},
    '05_top':       {'d': [0, -1, 0], 'u': [1, 0, 0],  'nose': 'image left'},
    '06_underside': {'d': [0, 1, 0],  'u': [-1, 0, 0], 'nose': 'image left (exhaust at the right end)'},
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 16), b''):
            h.update(b)
    return h.hexdigest()


def vehicle_mask(im, inset=2, thr=30):
    """Pixels that differ from the grey studio background (median of the border), largest component only.
    The outer `inset` pixels are ignored: several renderings carry a 1 px dark frame line on one edge."""
    h, w = im.shape[:2]
    core = im[inset:h - inset, inset:w - inset]
    ring = np.concatenate([core[:3].reshape(-1, 3), core[-3:].reshape(-1, 3), core[:, :3].reshape(-1, 3), core[:, -3:].reshape(-1, 3)])
    bg = np.median(ring, 0)
    m = (np.abs(core.astype(np.int16) - bg).max(2) > thr).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n < 2:
        return None, bg
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    full = np.zeros((h, w), np.uint8)
    full[inset:h - inset, inset:w - inset] = (lab == k)
    return full, bg


def bbox(mask):
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    h, w = mask.shape
    touches = [s for s, t in (('left', x0 <= 3), ('right', x1 >= w - 4), ('top', y0 <= 3), ('bottom', y1 >= h - 4)) if t]
    return {'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1, 'w': x1 - x0 + 1, 'h': y1 - y0 + 1, 'touches_edge': touches}


def wheels(im):
    """Two wheel circles in a side view (Hough on the median-blurred grey image; no colour used)."""
    g = cv2.medianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 5)
    h, w = g.shape
    c = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, 1, minDist=w * 0.3, param1=100, param2=30,
                         minRadius=int(h * 0.12), maxRadius=int(h * 0.30))
    if c is None:
        return []
    c = [x for x in c[0] if x[1] > h * 0.45][:2]          # wheel centres sit in the lower half
    return sorted([{'x': round(float(x), 1), 'y': round(float(y), 1), 'r': round(float(r), 1)} for x, y, r in c], key=lambda q: q['x'])


def solve(vehicle, img_dir):
    fx = os.path.join(ROOT, 'fixtures', vehicle)
    man = json.load(open(os.path.join(fx, 'inputs_manifest.json')))
    dims = json.load(open(os.path.join(fx, 'accepted_dimensions.json')))
    wb_m = dims['assumed']['wheelbase']['value_in'] * IN_M
    files = {f['slot']: f for f in man['files']}
    views, ims = {}, {}
    for s in SLOTS:
        p = os.path.join(img_dir, files[s]['name'])
        got = sha256(p)
        if got != files[s]['sha256']:
            raise SystemExit(f'{s}: sha256 {got} does not match the manifest (inputs are read only)')
        ims[s] = cv2.imread(p)
        mask, bg = vehicle_mask(ims[s])
        views[s] = {'file': files[s]['name'], 'sha256': got, 'size_px': [ims[s].shape[1], ims[s].shape[0]],
                    'background_bgr': [int(v) for v in bg], 'bbox_px': bbox(mask)}
    # Side views: wheels give the scale. Front wheel is on the nose side of the image.
    for s in ('03_left', '04_right'):
        wl = wheels(ims[s])
        views[s]['wheels_px'] = wl
        if len(wl) == 2:
            front, rear = (wl[0], wl[1]) if CAMERAS[s]['nose'] == 'image left' else (wl[1], wl[0])
            wb_px = abs(rear['x'] - front['x'])
            ppm = wb_px / wb_m
            ground_y = views[s]['bbox_px']['y1'] + 1        # lowest vehicle pixel = tyre contact (Hough radii vary)
            views[s].update({'wheel_front_px': front, 'wheel_rear_px': rear, 'wheelbase_px': round(wb_px, 1),
                             'px_per_m': round(ppm, 2), 'scale_basis': 'wheelbase px / accepted wheelbase',
                             'origin_px': [round((front['x'] + rear['x']) / 2, 1), round(ground_y, 1)]})
    L, Rt = views['03_left'], views['04_right']
    if 'px_per_m' not in L or 'px_per_m' not in Rt:
        raise SystemExit('wheel centres not found in both side views')
    side_ppm = (L['px_per_m'] + Rt['px_per_m']) / 2
    length_m = L['bbox_px']['w'] / L['px_per_m']
    height_m = (L['origin_px'][1] - L['bbox_px']['y0']) / L['px_per_m']   # includes the rear wing
    # Top view: scale from the side-view length, then width from the top view (mirrors included).
    T = views['05_top']
    T['px_per_m'] = round(T['bbox_px']['w'] / length_m, 2)
    T['scale_basis'] = 'top bbox length px / side-view length (top view crop: see touches_edge)'
    width_m = T['bbox_px']['h'] / T['px_per_m']
    for s in ('01_front', '02_rear'):
        V = views[s]
        V['px_per_m'] = round(V['bbox_px']['w'] / width_m, 2)
        V['scale_basis'] = 'front/rear bbox width px / top-view width (mirrors included)'
    U = views['06_underside']
    U['px_per_m'] = round(U['bbox_px']['w'] / length_m, 2)
    U['scale_basis'] = 'underside bbox length px / side-view length'
    for s in SLOTS:
        c = CAMERAS[s]
        views[s]['camera'] = {'type': 'orthographic', 'look_dir': c['d'], 'image_up': c['u'],
                              'image_right': [int(v) for v in np.cross(c['d'], c['u'])], 'nose': c['nose'],
                              'ortho_width_m': round(views[s]['size_px'][0] / views[s]['px_per_m'], 4),
                              'ortho_height_m': round(views[s]['size_px'][1] / views[s]['px_per_m'], 4)}
    ratio = L['px_per_m'] / Rt['px_per_m']
    warnings = []
    for s in SLOTS:
        t = views[s]['bbox_px']['touches_edge']
        if t:
            views[s]['cropped_edges'] = t
            warnings.append(f"{s}: vehicle touches the image edge ({', '.join(t)}); sizes read from this view are lower bounds")
    return {
        'vehicle': vehicle, 'task': 'MF-KATHY2b', 'frame': 'metres, Y up, nose -Z, right +X; origin ground, mid-wheelbase, centreline',
        'wheelbase_m_assumed': round(wb_m, 4),
        'derived_m': {'length': round(length_m, 3), 'height_incl_wing': round(height_m, 3), 'width_incl_mirrors_lower_bound': round(width_m, 3),
                      'wheel_centre_height': round(((L['origin_px'][1] - L['wheel_front_px']['y']) / L['px_per_m']
                                                    + (Rt['origin_px'][1] - Rt['wheel_front_px']['y']) / Rt['px_per_m']) / 2, 3)},
        'side_scale_ratio_left_over_right': round(ratio, 4),
        'side_scale_ok_within_5pct': bool(abs(ratio - 1) <= 0.05),
        'warnings': warnings,
        'views': views,
    }


if __name__ == '__main__':
    vid, d = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, 'fixtures', vid, 'cameras.json')
    res = solve(vid, d)
    with open(out, 'w') as f:
        json.dump(res, f, indent=1)
        f.write('\n')
    print(out, 'scale L/R', res['side_scale_ratio_left_over_right'], res['derived_m'])
