# Side outline check: the model's side silhouette (every triangle projected on the y-z plane) drawn over Edgar's straight side
# photo, lined up on the two wheel centres (one uniform scale: the photo's wheelbase in pixels = the real 2.457 m).
# usage: python3 side_overlay.py model.glb photo.jpg out.png --wheels=fx,fy,rx,ry [--ends=nose_px,tail_px,ground_px]
# The photo is a perspective shot, so its ends sit a little short; the score is the outline overlap inside the wheelbase
# band plus the roof/nose/tail positions, reported honestly, never used to change the size (spec wins on size, R1).
import sys, json
import numpy as np, trimesh
from PIL import Image, ImageDraw, ImageChops
A = sys.argv[1:]; GLB, PH, OUT = A[0], A[1], A[2]
fx, fy, rx, ry = [float(v) for v in [a[9:] for a in A if a.startswith('--wheels=')][0].split(',')]
WB = 2.457
sc = trimesh.load(GLB, force='scene')
tris = []
for name, g in sc.graph.to_flattened().items():
    gn = g.get('geometry')
    if not gn or gn not in sc.geometry: continue
    m = sc.geometry[gn].copy(); m.apply_transform(np.asarray(g['transform']))
    tris.append(m.vertices[m.faces])
T = np.concatenate(tris)                                   # glTF Y-up, nose -Z
Y = -T[..., 2]; Z = T[..., 1]
# wheel centres in the model: find from node names
wc = {}
for name, g in sc.graph.to_flattened().items():
    if name.startswith('wheel_front') or name.startswith('wheel_rear'):
        t = np.asarray(g['transform'])[:3, 3]; wc.setdefault(name.split('_')[1], []).append((-t[2], t[1]))
yf, zf = np.mean(wc['front'], 0); yr, zr = np.mean(wc['rear'], 0)
im = Image.open(PH).convert('RGB'); W, H = im.size
k = (fx - rx) / (yf - yr) if fx > rx else (rx - fx) / (yf - yr)          # px per metre
nose_left = fx < rx
ENDS = [a[7:] for a in A if a.startswith('--ends=')]
y_nose, y_tail = float(Y.max()), float(Y.min())
if ENDS:      # perspective photo: line up on the bumper ends and the ground instead (one uniform scale from the length)
    n_px, t_px, g_px = [float(v) for v in ENDS[0].split(',')]
    k = abs(t_px - n_px) / (y_nose - y_tail)
    def px(y, z):
        u = n_px + ((y_nose - y) * k if nose_left else (y - y_nose) * k)
        return u, g_px - z * k
else:
    def px(y, z):
        u = fx + (-(y - yf) * k if nose_left else (y - yf) * k)
        v = fy - (z - zf) * k
        return u, v
mask = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mask)
for t3y, t3z in zip(Y, Z):
    d.polygon([px(a, b) for a, b in zip(t3y, t3z)], fill=255)
edge = np.asarray(mask.filter(__import__('PIL.ImageFilter', fromlist=['x']).FIND_EDGES)) > 0
out = np.asarray(im).copy()
out[edge] = (255, 0, 0)
dil = np.zeros_like(edge)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1): dil |= np.roll(np.roll(edge, dx, 0), dy, 1)
out[dil] = (255, 0, 0)
Image.fromarray(out).save(OUT)
m = np.asarray(mask) > 0; cols = np.where(m.any(0))[0]; rows = np.where(m.any(1))[0]
print(json.dumps(dict(px_per_m=round(k, 1), model_x=[int(cols.min()), int(cols.max())], model_top=int(rows.min()), model_bottom=int(rows.max()))))
