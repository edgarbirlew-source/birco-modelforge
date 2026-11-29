# ear close-ups at each photo's own camera: photo | approved baseline | candidate painted | candidate clay (hair hidden)
import sys, numpy as np, cv2
sys.path.insert(0, '/tmp/claude-0/cohen/src')
from hr import render, O
G = np.load(O + 'head_geo_c.npz'); C = np.load(O + 'paint_cams.npy', allow_pickle=True).item()
B = np.load(sys.argv[1]); out = sys.argv[2]; bdir = sys.argv[3]
VB = np.r_[G['V'], G['eyeV']]; FB = np.r_[G['F'], G['eyeF'] + len(G['V'])]; CB = np.r_[np.nan_to_num(np.load(O + 'head_col.npy')[:len(G['V'])], nan=0.5), np.full((len(G['eyeV']), 3), 0.9)]
VC = np.r_[B['V'], B['eyeV']]; FC = np.r_[B['F'], B['eyeF'] + len(B['V'])]; CC = np.r_[B['col'], np.full((len(B['eyeV']), 3), 0.9)]
col0 = np.load(O + 'head_col.npy'); CB = np.r_[np.nan_to_num(col0[:len(G['V'])], nan=0.5), np.nan_to_num(col0[len(G['V']):], nan=0.5)] if len(col0) == len(VB) else CB
if len(col0) == len(VB): CC = np.r_[B['col'], np.nan_to_num(col0[len(G['V']):], nan=0.5)]
views = [(int(a), int(b)) for a, b in (v.split('_') for v in sys.argv[4].split(','))]
rows = []
for k, s in views:
    b = np.load(bdir + 'fbox_%02d_%d.npy' % (k, s)); R, t = C[k]; sc = 360 / (b[2] - b[0])
    ph = cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg' % k); ph = cv2.copyMakeBorder(ph, 2000, 2000, 2000, 2000, cv2.BORDER_CONSTANT, value=(235, 235, 235))
    p = cv2.resize(ph[b[1] + 2000:b[3] + 2000, b[0] + 2000:b[2] + 2000], (360, 360))
    t1 = render(VB, FB, R, t, tuple(b), sc, col=CB)[0]; t2 = render(VC, FC, R, t, tuple(b), sc, col=CC)[0]; t3 = render(VC, FC, R, t, tuple(b), sc)[0]
    ts = [cv2.resize(x, (360, 360)) for x in (p, t1, t2, t3)]
    for x, lab in zip(ts, ('photo %d' % k, 'approved v7', 'new ears', 'new ears, no paint')):
        cv2.putText(x, lab, (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 3, cv2.LINE_AA); cv2.putText(x, lab, (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (20, 20, 20), 1, cv2.LINE_AA)
    rows.append(np.hstack(ts))
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
