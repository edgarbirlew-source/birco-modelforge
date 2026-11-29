"""Per-photo outline gate for the Comet: cut the car out of each of Edgar's photos (YOLOv8x-seg, recon/photoset/segment.py),
solve a camera per photo so the model's outline best overlaps the cut-out (recon/photo_fit.py), and report the overlap (IoU)
for EVERY photo (no averaging; the table is sorted worst first). These are the photos the model was built from: development
photos, not an independent test.

usage: python3 recon/comet/photo_gates.py model.glb photos_dir out_dir [--reuse]
  photos_dir holds the 9 photos named as in VIEWS below; out_dir gets <photo>_cut.png, <photo>_fit.json, <photo>_overlay.png
  and gates.json. --reuse keeps existing cut-outs. Runs the photos in parallel (4 workers).
"""
import sys, os, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
W_WORK = 750                     # work at 750 x 1000 (photos are 3000 x 4000)
PASS = 0.90                      # outline overlap pass mark per photo (the house sedan builds land 0.92-0.97)
# rough starting view per photo: yaw 0 = front, +90 = car's right (passenger) side, 180 = rear; pitch up from level
VIEWS = {
    '19349': ('front 3/4, left side', -40, 10),
    '19350': ('left side', -95, 8),
    '19351': ('rear 3/4, left side', -145, 10),
    '19352': ('rear 3/4, right side', 145, 14),
    '19353': ('front 3/4, right side', 40, 12),
    '19354': ('front, low', 0, 4),
    '19355': ('front, high (hood)', 0, 40),
    '19356': ('rear', 180, 6),
    '19357': ('rear, high (deck)', 180, 38),
}


def cut(src, dst):
    from photoset import segment as SG
    img = cv2.imread(src); h, w = img.shape[:2]; k = W_WORK / w
    small = cv2.resize(img, (W_WORK, int(round(h * k))), interpolation=cv2.INTER_AREA)
    tmp = dst + '.src.jpg'; cv2.imwrite(tmp, small)
    r = SG.segment(tmp); os.remove(tmp)
    if not r['ok']: raise RuntimeError(src + ': ' + r['reason'])
    from scipy import ndimage
    m = ndimage.binary_fill_holes(r['mask'])          # people seen through the glass are part of the car's outline
    rgba = np.dstack([small, (m * 255).astype(np.uint8)]); cv2.imwrite(dst, rgba)
    return {'subject': r['subject'], 'mask_frac': round(r['mask_frac'], 4)}


def fit_one(args):
    import photo_fit as PF
    key, model, cutp, prefix = args[:4]
    if len(args) > 4 and args[4] and os.path.exists(prefix + '_fit.json'):   # --reuse: keep photos already solved by an interrupted run
        return json.load(open(prefix + '_fit.json'))
    rgba = cv2.imread(cutp, cv2.IMREAD_UNCHANGED); mask = rgba[:, :, 3] > 128
    mesh = PF.load_mesh(model)
    _, yaw, pitch = VIEWS[key]
    inits = [[yaw + dy, pitch + dp, 0, d, f, 0, 0, 0.6] for dy in (-12, 12) for dp in (-5, 5) for d, f in ((5.5, 420), (8.0, 650))]
    prev = os.environ.get('MF_INIT_DIR')       # also start from a previous build's solved camera (a lone solve can land in a worse camera)
    if prev and os.path.exists(os.path.join(prev, key + '_fit.json')):
        inits.append(list(json.load(open(os.path.join(prev, key + '_fit.json')))['camera'].values()))
    p, score = PF.fit(mesh, mask, inits)
    H, W = mask.shape; mm = PF.render(mesh, p, W, H)
    cv2.imwrite(prefix + '_overlay.png', PF.overlay(rgba, mask, mm))
    res = {'photo': key, 'view': VIEWS[key][0], 'iou': round(score, 4), 'photo_only_px': int((mask & ~mm).sum()),
           'model_only_px': int((~mask & mm).sum()), 'photo_px': int(mask.sum()),
           'camera': dict(zip(['yaw_deg', 'pitch_deg', 'roll_deg', 'distance_m', 'focal_px', 'du_px', 'dv_px', 'target_y_m'], np.round(p, 3).tolist())),
           'blender': PF.blender_camera(p, W, H)}
    json.dump(res, open(prefix + '_fit.json', 'w'), indent=1)
    return res


if __name__ == '__main__':
    model, pdir, out = sys.argv[1:4]; reuse = '--reuse' in sys.argv
    os.makedirs(out, exist_ok=True)
    files = {k: [os.path.join(pdir, f) for f in os.listdir(pdir) if k in f][0] for k in VIEWS}
    seg = {}
    for k, f in files.items():
        dst = os.path.join(out, k + '_cut.png')
        if not (reuse and os.path.exists(dst)): seg[k] = cut(f, dst)
    jobs = [(k, model, os.path.join(out, k + '_cut.png'), os.path.join(out, k), reuse) for k in VIEWS]
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(fit_one, jobs))
    res.sort(key=lambda r: r['iou'])
    table = [{'photo': r['photo'], 'view': r['view'], 'iou': r['iou'], 'pass': bool(r['iou'] >= PASS)} for r in res]
    json.dump({'model': os.path.basename(model), 'pass_mark': PASS, 'note': 'development photos (the model was built from them); not an independent test',
               'worst_first': table, 'segmentation': seg}, open(os.path.join(out, 'gates.json'), 'w'), indent=1)
    for t in table: print('%-6s %-24s %.3f %s' % (t['photo'], t['view'], t['iou'], 'PASS' if t['pass'] else 'FAIL'))
