# per-photo outline check: solve a camera for each of Edgar's photos (recon/photo_fit.py) and score the model's outline.
# usage: python3 fit_all.py model.glb outdir [photo indices]
import sys, os, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/birco-modelforge/recon')
import photo_fit as PF
from scipy import ndimage
M, OD = sys.argv[1], sys.argv[2]; os.makedirs(OD, exist_ok=True)
IDX = [int(a) for a in sys.argv[3:]] or [0, 1, 2, 3, 4]
YAW = {0: (-35, -50), 1: (85, 95), 2: (-135, -150), 3: (-85, -95), 4: (45, 60)}
mesh = PF.load_mesh(M, faces=int(os.environ.get('FACES','15000')))
mesh.vertices[:, 0] *= float(os.environ.get('XSCALE', '1'))
res = {}
for i in IDX:
    rgba = cv2.imread(f'/home/claude/b4/cut_{i}.png', cv2.IMREAD_UNCHANGED)
    mask = ndimage.binary_fill_holes(rgba[:, :, 3] > 128)
    lab, n = ndimage.label(mask); s = ndimage.sum(mask, lab, range(1, n + 1)); mask = lab == (np.argmax(s) + 1)
    H, W = mask.shape
    prev = os.path.join(OD, f'cam_{i}.json')
    if os.path.exists(prev) and os.environ.get('REUSE'):
        inits = [json.load(open(prev))]
    else:
        inits = [[YAW[i][0], 7, 0, 12, 1500, 0, 0, 0.6], [YAW[i][1], 7, 0, 12, 1500, 0, 0, 0.6]]
    p, score = PF.fit(mesh, mask, inits)
    mm = PF.render(mesh, p, W, H)
    cv2.imwrite(os.path.join(OD, f'overlay_{i}.png'), PF.overlay(rgba[:, :, [2, 1, 0, 3]][:, :, [2, 1, 0, 3]], mask, mm))
    json.dump(list(map(float, p)), open(prev, 'w'))
    res[i] = dict(iou=round(score, 4), photo_only=int((mask & ~mm).sum()), model_only=int((~mask & mm).sum()), camera=np.round(p, 2).tolist())
    print(i, res[i], flush=True)
json.dump(res, open(os.path.join(OD, 'fit.json'), 'w'), indent=1)
