# STO candidate "hb": photo-to-3D body (Edgar's STO photos -> Hunyuan3D-2mv) as the body shape, clean kit wheels/lamps/wing from
# the exotics build, materials assigned per face from colour CLASSES seen in the photos (no photo pixels in the paint).
import sys, json, numpy as np, trimesh
from PIL import Image
SRC, KIT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
P = np.load(SRC + '.npy')
F = trimesh.load(SRC, force='mesh').faces
m = trimesh.Trimesh(P, F, process=True)
parts = sorted(m.split(only_watertight=False), key=lambda p: -len(p.faces)); m = parts[0]
# 1. wheel centres from the tyre contact patches, then stretch y piecewise so they sit at the published axles
P = m.vertices.copy(); low = P[P[:, 2] < 0.03]
yr, yf = low[low[:, 1] < 0, 1].mean(), low[low[:, 1] > 0, 1].mean()
YA = dict(f=1.2445, r=-1.3755)
P[:, 1] = np.interp(P[:, 1], [-2.2745, yr, yf, 2.2745], [-2.2745, YA['r'], YA['f'], 2.2745])
m.vertices = P
print('contact patches', round(yr, 3), round(yf, 3))
trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=14)
# 2. drop the blob wheels: faces inside each wheel cylinder, outboard of the hub
W = [(0.834, YA['f'], 0.3275), (0.810, YA['r'], 0.3455)]
c = m.triangles_center; keep = np.ones(len(m.faces), bool)
for xw, ya, R in W:
    d = np.hypot(c[:, 1] - ya, c[:, 2] - R)
    keep &= ~((np.abs(c[:, 0]) > xw - 0.20) & (d < R + 0.012))
m.update_faces(keep); m.remove_unreferenced_vertices()
# 3. face classes from the photos
sheet = Image.open('/mnt/project-files/style_refs/sto/sto_viola_sheet.jpg').convert('RGB')
def cls_img(box):
    a = np.asarray(sheet.crop(box)).astype(float) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; mx, mn = a.max(-1), a.min(-1)
    k = np.full(r.shape, 3, np.uint8)                                   # 3 = other/grey trim
    k[(b > r * 0.9) & (r > g * 1.4) & (b > g * 1.6) & (mx - mn > 0.15)] = 0   # paint (Viola)
    k[(mx < 0.22)] = 1                                                    # black trim / carbon / openings
    k[(r > 0.50) & (g < 0.38) & (r > b * 1.4) & (r > g * 1.6)] = 2           # red lamp
    k[(mx > 0.68) & (mx - mn < 0.25)] = 4                                 # white: lamp lens / glass glare
    return k
SIDE = cls_img((270, 250, 1420, 600)); FRONT = cls_img((110, 1950, 740, 2310)); REAR = cls_img((910, 1935, 1470, 2290))
def side_px(y, z):
    X = np.interp(y, [-2.2745, -1.3755, 1.2445, 2.2745], [48, 215, 865, 1097]); R = 318 - z * 280 / 1.22
    return X, R
def bbox_map(K, hw_px, top_row, ground_row):
    cols = np.where((K == 0).sum(0) > 3)[0]; x0, x1 = cols.min(), cols.max()
    return x0, x1, top_row, ground_row
def sample(K, X, R):
    X = np.clip(np.round(X).astype(int), 0, K.shape[1] - 1); R = np.clip(np.round(R).astype(int), 0, K.shape[0] - 1)
    return K[R, X]
# front/rear photo frames: body width from the paint mask at mid height, roof row and ground row read off the photos
def fr_px(K, x, z, flipx, ground):
    rows = np.where((K == 0).sum(1) > 20)[0]; top = rows.min()
    mid = K[(top + rows.max()) // 2]; cols = np.where(mid == 0)[0]; x0, x1 = cols.min(), cols.max()
    X = (x0 + x1) / 2 + (-x if flipx else x) * (x1 - x0) / 1.945; R = ground - z * (ground - top) / 1.22
    return X, R
c = m.triangles_center; n = m.face_normals
K = np.full(len(c), 0)
s = np.abs(n[:, 0]) >= 0.45; X, R = side_px(c[:, 1], c[:, 2]); K[s] = sample(SIDE, X[s], R[s])
f = (~s) & (n[:, 1] > 0.35); X, R = fr_px(FRONT, c[:, 0], c[:, 2], False, 330); K[f] = sample(FRONT, X[f], R[f])
b = (~s) & (n[:, 1] < -0.35); X, R = fr_px(REAR, c[:, 0], c[:, 2], True, 321); K[b] = sample(REAR, X[b], R[b])
up = ~(s | f | b); K[up] = 0
# clean the labels: majority vote over neighbouring faces, then dark blotches high on the body are reflections -> paint
adj = m.face_adjacency
for it in range(10):
    cnt = np.zeros((len(K), 6)); cnt[np.arange(len(K)), K] += 1.5
    np.add.at(cnt, (adj[:, 0], K[adj[:, 1]]), 1); np.add.at(cnt, (adj[:, 1], K[adj[:, 0]]), 1)
    K = cnt.argmax(1)
low_zone = (c[:, 2] < 0.30) | ((n[:, 1] > 0.35) & (c[:, 2] < 0.33)) | ((n[:, 1] < -0.35) & (c[:, 2] < 0.70) & (np.abs(c[:, 0]) < 0.78))
K[(K == 3)] = 1
K[(K == 1) & ~low_zone & (c[:, 1] < 1.05)] = 0                     # dark reflections on the upper body
K[(K == 1) & ~low_zone & (c[:, 1] >= 1.05) & ((n[:, 2] < 0.5) | (c[:, 1] > 1.55))] = 0  # keep the bonnet outlets (facing up), not the nose sides
K[(K == 4) & ((n[:, 1] < 0.2) | (c[:, 2] < 0.42) | (c[:, 2] > 0.80) | (c[:, 1] < 1.7))] = 0   # white = head lamps only
K[(K == 2) & ((n[:, 1] > -0.1) | (c[:, 2] < 0.62))] = 0
K[(c[:, 1] < -1.72) & (c[:, 2] > 1.0)] = 1                          # rear wing + endplates: carbon
K[(c[:, 2] < 0.20)] = 1                                            # sills, splitter, diffuser: carbon
ax = np.abs(c[:, 0])
K[K == 4] = 0
K[(n[:, 1] < -0.35) & (c[:, 2] < 0.76) & (ax < 0.86)] = 1                                   # rear: black lower half (photo)
K[(n[:, 1] < -0.25) & (c[:, 2] > 0.80 + 0.04 * (ax - 0.33)) & (c[:, 2] < 0.85 + 0.04 * (ax - 0.33)) & (ax > 0.33) & (ax < 0.88) & (c[:, 1] < -2.0)] = 2   # tail lamp band
K[(n[:, 1] > 0.15) & (c[:, 1] > 1.75) & (c[:, 2] > 0.55 + 0.28 * (ax - 0.52)) & (c[:, 2] < 0.60 + 0.28 * (ax - 0.52)) & (ax > 0.50) & (ax < 0.86)] = 4   # slim swept lamp    # head lamps
K[(n[:, 2] > 0.6) & (c[:, 1] > 1.12) & (c[:, 1] < 1.45) & (ax > 0.12) & (ax < 0.55)] = 1   # bonnet outlets by the cowl
# glass: the greenhouse band above the belt; roof (facing up) stays paint
belt = np.interp(c[:, 1], [-0.75, -0.47, -0.03, 0.58, 1.10], [0.985, 0.92, 0.88, 0.84, 0.876])
gl = (c[:, 1] > -0.78) & (c[:, 1] < 1.12) & (c[:, 2] > belt + 0.015) & (n[:, 2] < 0.86) & (np.abs(c[:, 0]) < 0.90)
K[gl] = 5
# small islands of any class -> the label around them (no orphan slivers)
import scipy.sparse as sp, scipy.sparse.csgraph as cg
for rnd in range(3):
    same = K[adj[:, 0]] == K[adj[:, 1]]
    A = sp.coo_matrix((np.ones(same.sum()), (adj[same, 0], adj[same, 1])), shape=(len(K), len(K)))
    nc, lab = cg.connected_components(A, directed=False)
    size = np.bincount(lab)
    small = size[lab] < 150
    if not small.any(): break
    cnt = np.zeros((len(K), 6))
    np.add.at(cnt, (adj[:, 0], K[adj[:, 1]]), ~small[adj[:, 1]]); np.add.at(cnt, (adj[:, 1], K[adj[:, 0]]), ~small[adj[:, 0]])
    tot = np.zeros((nc, 6)); np.add.at(tot, lab, cnt)
    newk = tot.argmax(1)
    K = np.where(small & (tot[lab].sum(1) > 0), newk[lab], K)
NAMES = {0: 'paint_body', 1: 'trim_black_gloss', 2: 'light_tail', 3: 'trim_satin_black', 4: 'lamp_head_lens', 5: 'glass'}
COL = {0: [0.26, 0.05, 0.62, 1], 1: [0.02, 0.02, 0.025, 1], 2: [0.7, 0.03, 0.03, 1], 3: [0.06, 0.06, 0.065, 1],
       4: [0.85, 0.88, 0.92, 1], 5: [0.03, 0.035, 0.045, 1]}
sc = trimesh.Scene()
for k, nm in NAMES.items():
    idx = np.where(K == k)[0]
    if not len(idx): continue
    sub = m.submesh([idx], append=True)
    G = sub.vertices.copy(); sub.vertices = np.c_[G[:, 0], G[:, 2], -G[:, 1]]
    sub.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
        name=nm, baseColorFactor=COL[k], metallicFactor=0.5 if k == 0 else 0.1, roughnessFactor=0.25 if k in (0, 5) else 0.5))
    nn = {0: 'body_paint', 1: 'body_trim_black', 2: 'lamp_tail', 3: 'body_trim', 4: 'lamp_head', 5: 'glass'}[k]
    sc.add_geometry(sub, node_name=nn, geom_name=nn)
    print(nm, len(idx))
# 4. clean parts from the kit build: wheels, wing, mirrors' glass, interior, underbody
kit = trimesh.load(KIT)
for node in kit.graph.nodes_geometry:
    if node.startswith(('wheel_', 'underbody')):
        T, g = kit.graph[node]
        import re; mm = re.match(r'^(wheel_(front|rear)_[lr])', node)
        nm = (mm.group(1) + '__' + node[len(mm.group(1)):].strip('_')) if mm else node
        T = T.copy()
        if mm: T[0, 3] -= np.sign(T[0, 3]) * 0.055     # kit track sits proud of this body: tyres back under the arches
        sc.add_geometry(kit.geometry[g].copy(), node_name=nm, geom_name=nm, transform=T)
sc.export(OUT)
print('faces', sum(len(g.faces) for g in sc.geometry.values()))
