# silhouette overlay: original (v8) vs new, side / front / top, orthographic, IoU per view
import sys, numpy as np, trimesh
from PIL import Image, ImageDraw, ImageChops
def tris(path):
    s = trimesh.load(path); out = []
    for name in s.graph.nodes_geometry:
        T, g = s.graph[name]; m = s.geometry[g].copy(); m.apply_transform(T); out.append(m.vertices[m.faces])
    return np.concatenate(out)
A, B = tris(sys.argv[1]), tris(sys.argv[2]); PX = 400  # px per metre
views = {'side': (2, 1, 1), 'front': (0, 1, 1), 'top': (0, 2, 1)}
res = {}; panels = []
lo = np.minimum(A.reshape(-1, 3).min(0), B.reshape(-1, 3).min(0)) - 0.05; hi = np.maximum(A.reshape(-1, 3).max(0), B.reshape(-1, 3).max(0)) + 0.05
for v, (i, j, flip) in views.items():
    W, H = int((hi[i] - lo[i]) * PX), int((hi[j] - lo[j]) * PX)
    def sil(T):
        im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
        for t in T: d.polygon([((p[i] - lo[i]) * PX, H - (p[j] - lo[j]) * PX) for p in t], fill=255)
        return im
    a, b = sil(A), sil(B); na, nb = np.array(a) > 0, np.array(b) > 0
    res[v] = round(float((na & nb).sum() / (na | nb).sum()), 4)
    rgb = np.full((H, W, 3), 245, np.uint8); rgb[nb] = (90, 140, 230); rgb[na & ~nb] = (230, 60, 60)
    edge = na & ~(np.array(a.filter(__import__('PIL.ImageFilter', fromlist=['x']).MinFilter(5))) > 0); rgb[edge] = (0, 0, 0)
    panels.append(Image.fromarray(rgb))
print('silhouette IoU', res)
Wt = max(p.width for p in panels); Ht = sum(p.height for p in panels); o = Image.new('RGB', (Wt, Ht), 'white'); y = 0
for p in panels: o.paste(p, (0, y)); y += p.height
o.save(sys.argv[3])
