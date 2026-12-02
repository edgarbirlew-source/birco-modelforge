# Cohen v8 reference vs model sheets at matched camera and scale (each photo's solved camera, same crop for photo and render).
# Rows: photo | bald (hair layer off) | hair on.  Views: front 11, 3/4 left 7, 3/4 right 12, profile 2, profile 6, holdout 10.
# Usage: python ref_sheets.py out_dir      (runs pose7 twice: HAIR_STYLE=none then photo, via subprocess)
import sys, os, subprocess, numpy as np, cv2
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
VIEWS = [(11, 'front'), (7, 'three-quarter A'), (3, 'three-quarter B'), (9, 'three-quarter C'), (2, 'profile A'), (6, 'profile B'), (10, 'holdout photo 10')]
if len(sys.argv) > 2:   # worker: render one hair mode
    sys.path.insert(0, '/tmp/claude-0/cohen/src')
    from hr import *
    from pose7 import *
    C = np.load(O + 'paint_cams.npy', allow_pickle=True).item(); V = posed({})
    for k, _ in VIEWS:
        R, t = C[k]; pc = Vm[nS:nS + 478] @ R.T + t; uv = pc[:, :2] / pc[:, 2:] * FFULL + [1500, 2000]
        cc = uv[[1, 152]].mean(0) - [0, np.ptp(uv[:, 1]) * 0.25]; s = np.ptp(uv[:, 1]) * 0.9
        b = (int(cc[0] - s), int(cc[1] - s), int(cc[0] + s), int(cc[1] + s))
        cv2.imwrite('%s/_%s_%02d.png' % (out, sys.argv[2], k), cv2.resize(render(V, F, R, t, b, 480 / (b[2] - b[0]), col=COL, mat=MAT)[0], (360, 360)))
        np.save('%s/_box_%02d.npy' % (out, k), np.array(b))
    sys.exit()
for mode in ('none', 'photo'):
    subprocess.run([sys.executable, __file__, out, mode], env=dict(os.environ, HAIR_STYLE=mode), check=True)
rows = []
for k, nm in VIEWS:
    b = np.load('%s/_box_%02d.npy' % (out, k)); ph = cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg' % k)
    H, W = ph.shape[:2]; pad = cv2.copyMakeBorder(ph, 2000, 2000, 2000, 2000, cv2.BORDER_CONSTANT, value=(235, 235, 235))
    crop = cv2.resize(pad[b[1] + 2000:b[3] + 2000, b[0] + 2000:b[2] + 2000], (360, 360))
    tiles = [crop, cv2.imread('%s/_none_%02d.png' % (out, k)), cv2.imread('%s/_photo_%02d.png' % (out, k))]
    for t_, lab in zip(tiles, ('photo ' + nm, 'v8 bald scalp', 'v8 hair on')):
        cv2.rectangle(t_, (0, 0), (360, 26), (255, 255, 255), -1); cv2.putText(t_, lab, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (20, 20, 20), 1, cv2.LINE_AA)
    rows.append(np.hstack(tiles))
cv2.imwrite(out + '/cohen_v8_reference_sheet.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
for f in os.listdir(out):
    if f.startswith('_'): os.remove(os.path.join(out, f))
print('sheet written')
