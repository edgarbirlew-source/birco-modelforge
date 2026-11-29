# Cohen v8: where his hair actually grows, from the photos. Every head vertex of the photo-fitted surface (VPRE, hair volume
# included, which is what the photos line up with) is projected into each photo where it faces the camera and is front-most;
# the photo colour there votes hair (yellow/brown hue or dark) or skin (pink-red hue, light). Majority over photos -> mask.
import os, sys, numpy as np, cv2
os.environ['HAIR_STYLE'] = 'none'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose7 as P
from common import FFULL
import trimesh
V = P.VPRE; nA = P.nA; G = P.G
Fh = G['F'][(G['F'] < nA).all(1)]
N = trimesh.Trimesh(V, Fh, process=False).vertex_normals
C = np.load(P.O + 'paint_cams.npy', allow_pickle=True).item()
votes = np.zeros(nA); seen = np.zeros(nA)
for k in (0, 1, 2, 3, 4, 6, 7, 9, 10, 11, 12, 13, 14):
    if k not in C: continue
    R, t = C[k]; ph = cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg' % k)
    if ph is None: continue
    hsv = cv2.cvtColor(cv2.GaussianBlur(ph, (9, 9), 0), cv2.COLOR_BGR2HSV).astype(float)
    pc = V @ R.T + t; uv = pc[:, :2] / pc[:, 2:] * FFULL + [1500, 2000]
    cam = -R.T @ t; view = cam[None] - V; view /= np.linalg.norm(view, axis=1, keepdims=True)
    face = (N * view).sum(1) > 0.25
    # front-most: coarse depth buffer
    s = 8; ui = (uv / s).astype(int); W_, H_ = 3000 // s, 4000 // s
    ok = face & (ui[:, 0] >= 0) & (ui[:, 0] < W_) & (ui[:, 1] >= 0) & (ui[:, 1] < H_)
    zb = np.full((H_, W_), 1e9); np.minimum.at(zb, (ui[ok, 1], ui[ok, 0]), pc[ok, 2])
    ok &= pc[:, 2] < zb[np.clip(ui[:, 1], 0, H_ - 1), np.clip(ui[:, 0], 0, W_ - 1)] + 0.006
    u = np.clip(uv[ok].astype(int), [0, 0], [2999, 3999])
    h, sat, val = hsv[u[:, 1], u[:, 0], 0] * 2, hsv[u[:, 1], u[:, 0], 1] / 255, hsv[u[:, 1], u[:, 0], 2] / 255
    hair = ((h > 22) & (h < 60)) | (val < 0.30)
    w = np.clip((N[ok] * view[ok]).sum(1), 0, 1)
    votes[ok] += hair * w; seen[ok] += w
    print('photo', k, 'seen', int(ok.sum()), 'hair', int(hair.sum()))
frac = np.where(seen > 0, votes / np.maximum(seen, 1e-9), np.nan)
np.savez(P.O + 'hairmask8.npz', frac=frac, seen=seen)
print('hair fraction >0.5:', int((frac > 0.5).sum()), 'unseen', int(np.isnan(frac).sum()))
