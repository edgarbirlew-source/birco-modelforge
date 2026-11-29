# Full-head check at each photo's solved camera, same framing as the approved review sheet (cohen_v7/review.py):
# photo | approved v7 | new ears (painted, hair visible) | new ears unpainted (hair hidden: shows the ear-to-head junction)
import sys, numpy as np, cv2
sys.path.insert(0, '/tmp/claude-0/cohen/src')
from hr import render, O, FFULL
G = np.load(O + 'head_geo_c.npz'); B = np.load(sys.argv[1]); C = np.load(O + 'paint_cams.npy', allow_pickle=True).item()
col0 = np.nan_to_num(np.load(O + 'head_col.npy'), nan=0.5); nB = len(G['V'])
VB = np.r_[G['V'], G['eyeV']]; FB = np.r_[G['F'], G['eyeF'] + nB]; CB = col0
VC = np.r_[B['V'], B['eyeV']]; FC = np.r_[B['F'], B['eyeF'] + len(B['V'])]; CC = np.r_[B['col'], col0[nB:]]
X = np.load(O + 'face_final.npz')['X']
ROWS = [(11, 'Straight front (photo 11)'), (6, 'Profile, right side (photo 6)'), (2, 'Profile, left side (photo 2)'),
        (7, 'Three-quarter, right side (photo 7)'), (1, 'Three-quarter, left side (photo 1)'), (10, 'Low angle from below (photo 10, holdout)'),
        (3, 'Behind, right side (photo 3)')]
out = []
for k, lab in ROWS:
    R, t = C[k]; pc = X @ R.T + t; uv = pc[:, :2] / pc[:, 2:] * FFULL + [1500, 2000]
    c = uv[[1, 10, 152, 234, 454]].mean(0); s = np.ptp(uv[:, 1]) * 1.3
    if k in (2, 6, 3):
        sg = np.sign(uv[1, 0] - uv[[234, 454], 0].mean()); c = c - [sg * s * 0.38, 0]; s = s * 1.25
    box = (int(c[0] - s * 0.62), int(c[1] - s * 0.72), int(c[0] + s * 0.62), int(c[1] + s * 0.58)); sc = 420 / (box[2] - box[0])
    a = render(VB, FB, R, t, box, sc, col=CB)[0]; b = render(VC, FC, R, t, box, sc, col=CC)[0]; d = render(VC, FC, R, t, box, sc)[0]
    ph = cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg' % k); ph = cv2.copyMakeBorder(ph, 2000, 2000, 2000, 2000, cv2.BORDER_CONSTANT, value=(235, 235, 235))
    p = cv2.resize(ph[box[1] + 2000:box[3] + 2000, box[0] + 2000:box[2] + 2000], (a.shape[1], a.shape[0]))
    r = np.hstack([p, a, b, d]); r = cv2.resize(r, (1600, int(r.shape[0] * 1600 / r.shape[1])))
    bar = np.full((40, 1600, 3), 255, np.uint8); cv2.putText(bar, lab, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (30, 30, 30), 2, cv2.LINE_AA)
    out += [bar, r]
hdr = np.full((50, 1600, 3), 255, np.uint8)
for x, tx in ((10, 'Reference photo'), (410, 'Approved v7 (baseline)'), (810, 'New ears (hair visible)'), (1210, 'New ears, no paint (junction)')):
    cv2.putText(hdr, tx, (x, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2, cv2.LINE_AA)
cv2.imwrite(sys.argv[2], np.vstack([hdr] + out), [cv2.IMWRITE_JPEG_QUALITY, 90])
