# Job for the 2D Gaussian surfel fit: undistorted photos at 2000 px with the cut-out as alpha, PINHOLE cameras from the
# checked solve, measured points (GPU fusion, all photos) as the starting cloud.
import numpy as np, cv2, pycolmap, os, sys, json
SP, J = sys.argv[1], sys.argv[2]; LONG = 2000
rec = pycolmap.Reconstruction(SP + '/fullres_sparse')
cams = {}
for cid, c in rec.cameras.items():
    fx, fy, cx, cy, k1, k2, p1, p2 = c.params; s = LONG / max(c.width, c.height)
    cams[cid] = (np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]]), np.array([k1, k2, p1, p2]), s, c.width, c.height)
with open(J + '/sparse/cameras.txt', 'w') as f:
    for cid, (K, d, s, w, h) in cams.items():
        f.write('%d PINHOLE %d %d %.6f %.6f %.6f %.6f\n' % (cid, round(w * s), round(h * s), K[0, 0] * s, K[1, 1] * s, K[0, 2] * s, K[1, 2] * s))
with open(J + '/sparse/images.txt', 'w') as f:
    for iid, im in sorted(rec.images.items()):
        K, d, s, w, h = cams[im.camera_id]
        I = cv2.imread(SP + '/gpujob/img/' + im.name); M = cv2.imread(SP + '/gpujob/mask/' + im.name.replace('.jpg', '.png'), 0)
        I = cv2.undistort(I, K, d); M = cv2.undistort(M, K, d)
        sz = (round(w * s), round(h * s)); I = cv2.resize(I, sz, interpolation=cv2.INTER_AREA); M = cv2.resize(M, sz, interpolation=cv2.INTER_AREA)
        M = cv2.dilate(M, np.ones((5, 5), np.uint8))       # keep the very edge of the slide
        I = (I.astype(np.float32) * (M[..., None] / 255.)).astype(np.uint8)   # background to black: the table moved between placements
        cv2.imwrite(J + '/img/' + im.name.replace('.jpg', '.png'), np.dstack([I, M]))
        q = im.cam_from_world().rotation.quat; t = im.cam_from_world().translation   # pycolmap quat = x,y,z,w
        f.write('%d %.12f %.12f %.12f %.12f %.12f %.12f %.12f %d %s\n\n' % (iid, q[3], q[0], q[1], q[2], t[0], t[1], t[2], im.camera_id, im.name.replace('.jpg', '.png')))
z = np.load(SP + '/gpuout3/fused_all.npz'); P = z['P'].astype(np.float64); C = z['C']
fr = json.load(open(SP + '/stills/frame.json')); c0 = np.array(fr['origin']); Ax = np.array(fr['axes']); mm = fr['mm_per_unit']
V = np.load(SP + '/g3_all/mesh_v6.npz')['V']; lo, hi = V.min(0) - 4, V.max(0) + 4
Pm = (P - c0) @ Ax.T * mm; inb = np.all((Pm > lo) & (Pm < hi), 1); P, C = P[inb], C[inb]   # slide only, no table
sel = np.random.default_rng(0).choice(len(P), min(len(P), 200000), replace=False)
with open(J + '/sparse/points3D.txt', 'w') as f:
    for k, i in enumerate(sel):
        f.write('%d %.6f %.6f %.6f %d %d %d 0\n' % (k + 1, *P[i], *C[i].astype(int)))
print('images', len(rec.images), 'points', len(sel))
