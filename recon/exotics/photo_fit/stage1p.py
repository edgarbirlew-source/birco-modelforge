# Stage 1 (parts): split photo mesh -> spec size, front at -Z, ground y=0; per-face class; wheel centres measured from wheel parts
import sys, json, numpy as np, trimesh, colorsys
src, out, L, W, H = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6])
s = trimesh.load(src)
parts = {}
for n, g in s.geometry.items():
    T = s.graph[[k for k in s.graph.nodes_geometry if s.graph[k][1] == n][0]][0]
    m = g.copy(); m.apply_transform(T); parts[n] = m
allv = np.vstack([m.vertices for m in parts.values()])
z = allv[:, 2]; zr = z.max() - z.min()
def endh(sign):
    k = (sign * (z - z.mean())) > 0.42 * zr
    return allv[k, 1].max()
flip = endh(+1) < endh(-1)
def tf(v):
    v = v.copy()
    if flip: v[:, 0] *= -1; v[:, 2] *= -1
    return v
A = tf(allv); z = A[:, 2]
zs = np.linspace(z.min(), z.max(), 61)[3:-3]; ws = []
body = np.vstack([tf(m.vertices) for n, m in parts.items() if not n.startswith(('mirror', 'wheel'))])
body = body[body[:, 1] < body[:, 1].min() + 0.55 * np.ptp(body[:, 1])]   # below the mirrors: part labels miss them, so spec width was set by mirror tips
for zz in zs:
    k = np.abs(body[:, 2] - zz) < 0.01
    ws.append(np.ptp(body[k, 0]) if k.sum() > 20 else 0)
bodyw = max(ws)
c0 = np.array([(A[:, 0].max() + A[:, 0].min()) / 2, A[:, 1].min(), (z.max() + z.min()) / 2])
S = np.array([W / bodyw, H / np.ptp(A[:, 1]), L / np.ptp(z)])
def fin(v): return (tf(v) - c0) * S
out_parts = {}; wheels = {}
for n, m in parts.items():
    v = fin(m.vertices)
    if n.startswith('wheel'):
        wheels[n] = {'centre': [round(float((v[:, i].max() + v[:, i].min()) / 2), 4) for i in range(3)],
                     'radius_y': round(float(np.ptp(v[:, 1]) / 2), 4), 'radius_z': round(float(np.ptp(v[:, 2]) / 2), 4),
                     'x_in': round(float(np.abs(v[:, 0]).min()), 4), 'x_out': round(float(np.abs(v[:, 0]).max()), 4)}
        continue
    col = None
    try:
        img = np.asarray(m.visual.material.baseColorTexture.convert('RGB')) / 255.0
        fuv = m.visual.uv[m.faces].mean(1); h, w_ = img.shape[:2]
        col = img[np.clip(((1 - fuv[:, 1]) * (h - 1)).astype(int), 0, h - 1), np.clip((fuv[:, 0] * (w_ - 1)).astype(int), 0, w_ - 1)]
    except Exception as e:
        print('no texture on', n, e)
    out_parts[n] = (v, m.faces, col)
np.savez_compressed(out, **{f'{n}__v': p[0] for n, p in out_parts.items()}, **{f'{n}__f': p[1] for n, p in out_parts.items()},
                    **{f'{n}__c': p[2] for n, p in out_parts.items() if p[2] is not None})
print(json.dumps({'flip': bool(flip), 'scale': S.round(4).tolist(), 'body_w_raw': round(float(bodyw), 4), 'wheels': wheels}, indent=1))
