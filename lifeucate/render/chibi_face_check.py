#!/usr/bin/env python3
"""Face readability gate. Renders each character head so the head is 120 px tall, then checks for two separated dark eye blobs (iris + brows) with
white sclera beside them, at similar height, and a mouth blob below the nose. Also renders the full body at 120 px tall and checks that two dark eye pixels
survive at that size. usage: chibi_face_check.py [--keep dir] id1 id2 ... (GLBs from render/<id>.glb). Exit 1 on failure."""
import sys, json, subprocess, os, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]; keep = None
if args and args[0] == '--keep': keep = args[1]; args = args[2:]; os.makedirs(keep, exist_ok=True)
ids = args or ['milo', 'imani', 'teo', 'amira', 'mei', 'rosa', 'marcus']; bad = 0
def render(i, cfg, w, h):
    p = os.path.join(keep or tempfile.gettempdir(), f'face_{i}_{w}x{h}.png'); subprocess.run([sys.executable, os.path.join(here, 'chibi_render.py'), p, str(w), str(h), json.dumps(cfg)], stdout=subprocess.DEVNULL); return np.asarray(Image.open(p).convert('RGB')).astype(float)
def lum(a): return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
def blobs_of(mask, minpx):
    lab, n = ndimage.label(mask); out = []
    for k in range(1, n + 1):
        m = lab == k; s = int(m.sum())
        if minpx <= s <= 260: out.append((s, ndimage.center_of_mass(m), m))
    return out
def sclera(a): return (lum(a) > 200) & (np.ptp(a, axis=2) < 24)
for i in ids:
    a = render(i, {"glbs": [f"render/{i}.glb"], "cy": 1.3, "cz": 1.7, "ty": 1.3, "fov": 24, "yaw": 0, "pose": {"mode": "idle"}}, 160, 160)
    L = lum(a); H, W = L.shape; y0, y1, x0, x1 = int(H * 0.34), int(H * 0.75), int(W * 0.2), int(W * 0.8)
    sc = sclera(a)[y0:y1, x0:x1]; dk = (L < 100)[y0:y1, x0:x1]; bl = blobs_of(sc, 10); good = []
    for s, c, m in bl:
        near = ndimage.binary_dilation(m, iterations=5) & dk
        if near.sum() >= 6: good.append((s, c))
    left = [g for g in good if g[1][1] < sc.shape[1] / 2]; right = [g for g in good if g[1][1] >= sc.shape[1] / 2]
    ok_eyes = bool(left and right and abs(max(left, key=lambda g: g[0])[1][0] - max(right, key=lambda g: g[0])[1][0]) < 8)
    ex = np.mean([g[1][0] for g in good]) + y0 if good else H // 2
    ml, mr = int(W * 0.4), int(W * 0.6); low = a[int(ex + 14):int(ex + 34), ml:mr]; skin = np.median(low.reshape(-1, 3), axis=0); mouthpx = int((np.abs(low - skin).sum(axis=2) > 60).sum())
    b = render(i, {"glbs": [f"render/{i}.glb"], "cy": 0.78, "cz": 4.4, "ty": 0.78, "fov": 24, "yaw": 0, "pose": {"mode": "idle"}}, 90, 140)
    LB = lum(b); hb = LB[int(140 * 0.13):int(140 * 0.34), 20:70]; lowc = (hb < 70); hi = ndimage.binary_dilation(hb > 190, iterations=3)
    edge = lowc & hi; ecols = np.nonzero(edge.any(axis=0))[0]; eb = int(edge.sum()); halves = (int((ecols < 25).sum()) > 0 and int((ecols >= 25).sum()) > 0) if len(ecols) else False
    ok = ok_eyes and mouthpx >= 8 and eb >= 4 and halves
    print(('ok   ' if ok else 'FAIL ') + f'{i:8s} sclera+iris blobs L/R {len(left)}/{len(right)} aligned {ok_eyes}  mouth px {mouthpx}  eye contrast px at 120px body {eb} both sides {halves}'); bad += 0 if ok else 1
    if not keep:
        for fn in os.listdir(tempfile.gettempdir()):
            if fn.startswith('face_' + i): os.remove(os.path.join(tempfile.gettempdir(), fn))
print('face check', 'FAILED' if bad else 'passed'); sys.exit(1 if bad else 0)
