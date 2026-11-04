"""Draw the fitted hood (and V2's hood, for comparison) onto both real photos through the solved cameras, with the marks.
Green: new hood outline and cross-sections. Red: V2 hood outline. Yellow: the marks it was fitted to. Cyan: body points
from the joint solve (where the solve puts them vs where they were marked).
usage: python recon/hood_overlay.py marks.json fit_dir photoA photoB out_dir [v2_parts.glb]
"""
import json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hood_bench as hb
from hood_fit import Hood, v2_hood_in_body_frame

marks, fit_dir, phA, phB, out = sys.argv[1:6]; v2 = sys.argv[6] if len(sys.argv) > 6 else None
os.makedirs(out, exist_ok=True)
M = json.load(open(marks)); P = json.load(open(os.path.join(fit_dir, 'hood_params.json')))
cams = {k: {kk: (np.array(vv) if isinstance(vv, list) else vv) for kk, vv in c.items()} for k, c in P['cams'].items()}
h = Hood(P['FC'], P['FB'], [P['v'][k] for k in Hood.KEYS]); G = h.grid()
V2 = v2_hood_in_body_frame(v2, P['points']['roof_light_centre'])[0]['hood'] if v2 else None


def load(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 4: a = im[:, :, 3:4] / 255.; im = (im[:, :, :3] * a + 255 * (1 - a)).astype(np.uint8)
    return (im * 0.75).astype(np.uint8)


for ph, path, mirror in (('A', phA, 1), ('B', phB, -1)):
    im = load(path); cam = cams[ph]; th = max(2, im.shape[1] // 1000)
    def poly(X, col, t=th):
        P2 = hb.project(np.asarray(X, float), cam)[0]; cv2.polylines(im, [np.round(P2).astype(np.int32)], False, col, t, cv2.LINE_AA)
    for side in (1, -1):                                    # both halves; the far half is partly hidden in reality
        S = G * [side, 1, 1]
        for i in range(0, G.shape[0], 6): poly(S[i], (60, 200, 60), 1)
        for j in range(0, G.shape[1], 6): poly(S[:, j], (60, 200, 60), 1)
        poly(S[:, -1], (40, 255, 40)); poly(S[0], (40, 255, 40)); poly(S[-1], (40, 255, 40))
    if V2 is not None:
        Vv = V2.vertices; zs = np.linspace(Vv[:, 2].min(), Vv[:, 2].max(), 80)
        for side in (1, -1):
            edge = [Vv[np.abs(Vv[:, 2] - z) < 0.02][np.argmax(side * Vv[np.abs(Vv[:, 2] - z) < 0.02][:, 0])] for z in zs if (np.abs(Vv[:, 2] - z) < 0.02).any()]
            poly(np.array(edge), (60, 60, 230))
        fr = Vv[Vv[:, 2] < Vv[:, 2].min() + 0.03]; poly(fr[np.argsort(fr[:, 0])], (60, 60, 230))
    for c in M['curves'].values():
        if ph in c:
            for key in ('R', 'L', 'pts'):
                for u, v in c[ph].get(key, []): cv2.circle(im, (int(u), int(v)), th * 2, (0, 230, 255), -1)
    for n, d in M['points'].items():
        for side, (u, v, s) in d.get(ph, {}).items():
            cv2.circle(im, (int(u), int(v)), int(s), (255, 255, 0), th)
    tag = f'photo {ph}: green = fitted hood (both halves), red = V2 hood, yellow = marks fitted to, cyan rings = marked body points (radius = stated sigma)'
    cv2.putText(im, tag, (20, 40 * th), cv2.FONT_HERSHEY_SIMPLEX, 0.6 * th, (255, 255, 255), th, cv2.LINE_AA)
    cv2.imwrite(os.path.join(out, f'overlay_{ph}.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 85])
    # a zoomed crop around the hood
    P2 = hb.project(np.concatenate([G.reshape(-1, 3), (G * [-1, 1, 1]).reshape(-1, 3)]), cam)[0]
    x0, y0 = np.maximum(P2.min(0) - 150, 0).astype(int); x1, y1 = np.minimum(P2.max(0) + 150, im.shape[1::-1]).astype(int)
    cv2.imwrite(os.path.join(out, f'overlay_{ph}_hood.jpg'), im[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 88])
print('overlays written to', out)
