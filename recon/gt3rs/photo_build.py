# GT3 RS from Edgar's photo: the photo-to-3D body (Hunyuan3D-2 on the white car's front 3/4 photo, job gt3rs_w34_hy2 on
# mf-gen-jobs) is the body shape; clean wheels, calipers, swan-neck wing, exhausts and diffuser come from the exotics kit
# build (exotic_g1.py --car=gt3rs). Materials are assigned per face by geometry zones (no photo pixels in the paint).
# usage: python3 photo_build.py hunyuan_mesh.glb KIT.glb OUT.glb [--paint=r,g,b]
# Same recipe as recon/exotics/sto_photo/build.py (Huracan STO c1).
import sys, re, numpy as np, trimesh
import scipy.sparse as sp, scipy.sparse.csgraph as cg
SRC, KIT, OUT = sys.argv[1:4]
A = {a.split('=')[0]: a.split('=')[1] for a in sys.argv[4:] if '=' in a}
L, W, H = 4.572, 2.027, 1.292            # Porsche data sheet: length, width with mirrors, roof height (the photo body has no wing)
YF, YR = 1.272, -1.185                    # axles (overhangs 1.014 / 1.101, wheelbase 2.457)
WH = [(0.815, YF, 0.350), (0.791, YR, 0.367)]   # half track, axle y, tyre radius (275/35 R20, 335/30 R21)

m = trimesh.load(SRC, force='mesh')
parts = sorted(m.split(only_watertight=False), key=lambda p: -len(p.faces))
m = trimesh.util.concatenate([p for p in parts if len(p.faces) > 2000])
v = m.vertices                              # hunyuan glTF frame: x length (nose +x), y up, z width
P = np.c_[v[:, 2], v[:, 0], v[:, 1]]
if '--flip' in sys.argv: P[:, 0] *= -1; P[:, 1] *= -1
lo, hi = P.min(0), P.max(0); c0 = (lo + hi) / 2
P = (P - [c0[0], c0[1], lo[2]]) / (hi - lo) * [W, L, H]
m = trimesh.Trimesh(P, m.faces, process=True)
m = sorted(m.split(only_watertight=False), key=lambda p: -len(p.faces))[0]

# 1. tyre contact patches onto the published axles (piecewise stretch along y), light volume-keeping smoothing
P = m.vertices.copy(); low = P[P[:, 2] < 0.03]
yr, yf = low[low[:, 1] < 0, 1].mean(), low[low[:, 1] > 0, 1].mean()
P[:, 1] = np.interp(P[:, 1], [-L / 2, yr, yf, L / 2], [-L / 2, YR, YF, L / 2]); m.vertices = P
print('contact patches', round(float(yr), 3), round(float(yf), 3), '->', YR, YF)
trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=int(A.get('--smooth', 12)))

# 2. drop the blob wheels: faces inside each tyre cylinder, outboard of the hub
c = m.triangles_center; keep = np.ones(len(m.faces), bool)
for xw, ya, R in WH:
    d = np.hypot(c[:, 1] - ya, c[:, 2] - R)
    keep &= ~((np.abs(c[:, 0]) > xw - 0.24) & (d < R + 0.015))
m.update_faces(keep); m.remove_unreferenced_vertices()

# 2b. head lamps from the kit build, moved onto the photo skin: per side a plane
# d = a + b*x + c*z is fitted to the gap between the kit lens and the photo skin at the same (x, z), robustly, and the
# whole lamp group (lens, bulbs, reflector, bucket) moves along the length axis by it, lens 3 mm proud of the photo body.
from scipy.spatial import cKDTree
KEEP = ('wheel_', 'brake_calipers', 'wing', 'exhaust', 'diffuser', 'underbody')
GROUPS = {'lamp_head': ('lamp_head', 'lamp_head_bulb', 'lamp_head_reflector', 'lamp_head_bucket'),
}
kit = trimesh.load(KIT)
def kitb(node):
    T, g = kit.graph[node]; G = kit.geometry[g].copy(); V = trimesh.transform_points(G.vertices, T)
    return G, np.c_[V[:, 0], -V[:, 2], V[:, 1]]
PB = m.vertices
def skin(xz, front):
    sel = PB[:, 1] > 1.3 if front else PB[:, 1] < -1.6
    Q = PB[sel]; t = cKDTree(Q[:, [0, 2]]); out = np.full(len(xz), np.nan)
    for i, nb in enumerate(t.query_ball_point(xz, 0.015)):
        if nb: out[i] = Q[nb, 1].max() if front else Q[nb, 1].min()
    return out
lamps = []
fits = {}
for gname, nodes in GROUPS.items():
    _, L = kitb(nodes[0]); front = L[:, 1].mean() > 0
    for side in ((1, -1) if front else (0,)):
        sel = (np.sign(L[:, 0]) == side) if side else np.ones(len(L), bool)
        Q = L[sel]; d = skin(Q[:, [0, 2]], front) - Q[:, 1]; ok = ~np.isnan(d); X = np.c_[np.ones(len(Q)), Q[:, 0], Q[:, 2]]
        for it in range(4):
            coef = np.linalg.lstsq(X[ok], d[ok], rcond=None)[0]; r = np.abs(X @ coef - d)
            ok = ~np.isnan(d) & (r < max(0.01, 2.5 * np.median(r[ok])))
        coef[0] += 0.003 if front else -0.003; fits[(gname, side)] = coef
        print('fit', gname, side, np.round(coef, 3), 'kept', int(ok.sum()), '/', len(Q))
for gname, nodes in GROUPS.items():
    for node in nodes:
        G, V = kitb(node)
        for (gn, side), coef in fits.items():
            if gn != gname: continue
            sel = (np.sign(V[:, 0]) == side) if side else np.ones(len(V), bool)
            V[sel, 1] += np.c_[np.ones(sel.sum()), V[sel, 0], V[sel, 2]] @ coef
        G.vertices = np.c_[V[:, 0], V[:, 2], -V[:, 1]]; lamps.append((G, node, V))

# 3. material zones (911 GT3 RS layout from the photos)
c = m.triangles_center; n = m.face_normals; ax = np.abs(c[:, 0]); y, z = c[:, 1], c[:, 2]
K = np.zeros(len(c), int)                  # 0 paint, 1 black trim, 2 tail lamp, 3 lamp housing, 4 head lamp lens, 5 glass
K[z < 0.17] = 1                                                                   # sills, splitter, diffuser
K[(n[:, 1] > 0.45) & (y > 1.95) & (z < 0.47) & (z > 0.12)] = 1                    # three-opening black lower front
K[(n[:, 1] < -0.35) & (y < -1.9) & (z < 0.58)] = 1                                # black lower rear
rec = (y < -1.80) & (n[:, 1] < -0.3) & (ax < 0.84)                                   # recess under the ducktail lip: dark band
K[rec & (z > 0.765) & (z < 0.87)] = 1                                                  # with the full-width light bar in it
K[rec & (z > 0.795) & (z < 0.835) & (ax < 0.80)] = 2
K[(y > 1.70) & (n[:, 1] > 0.25) & (n[:, 2] > -0.2) & (ax > 0.50) & (ax < 0.84)
  & (((ax - 0.67) / 0.15) ** 2 + ((z - 0.64) / 0.12) ** 2 < 1)] = 4              # upright oval head lamps on the fenders
e = ((ax - 0.67) / 0.15) ** 2 + ((z - 0.64) / 0.12) ** 2
K[(y > 1.70) & (n[:, 1] > 0.2) & (e < 1.0)] = 0
for G_, nd, V_ in lamps:                                                          # skin under the fitted lens: silver housing,
    if nd != 'lamp_head': continue                                                # a thin black seal around it
    dd, _ = cKDTree(V_[:, [0, 2]]).query(c[:, [0, 2]]); fr = (y > 1.5) & (n[:, 1] > 0.0)
    K[fr & (dd < 0.012)] = 3; K[fr & (dd >= 0.012) & (dd < 0.02)] = 1
belt = np.interp(y, [-1.40, -1.0, -0.3, 0.4, 0.85], [0.98, 0.95, 0.93, 0.90, 0.88])
gl = (y > -1.42) & (y < 0.86) & (z > belt + 0.02) & ((n[:, 2] < float(A.get('--roof_nz', 0.88))) | ((y > 0.12) & (ax < 0.62))) & (ax < 0.92)
K[gl] = 5
# small islands -> the label around them (no orphan slivers)
adj = m.face_adjacency
for rnd in range(3):
    same = K[adj[:, 0]] == K[adj[:, 1]]
    M = sp.coo_matrix((np.ones(same.sum()), (adj[same, 0], adj[same, 1])), shape=(len(K), len(K)))
    nc, lab = cg.connected_components(M, directed=False); small = np.bincount(lab)[lab] < 120
    if not small.any(): break
    cnt = np.zeros((len(K), 6))
    np.add.at(cnt, (adj[:, 0], K[adj[:, 1]]), ~small[adj[:, 1]]); np.add.at(cnt, (adj[:, 1], K[adj[:, 0]]), ~small[adj[:, 0]])
    tot = np.zeros((nc, 6)); np.add.at(tot, lab, cnt)
    K = np.where(small & (tot[lab].sum(1) > 0), tot.argmax(1)[lab], K)

lin = lambda t: (t / 255) ** 2.2                                                  # glTF factors are linear (kit paint uses the same)
paint = [lin(float(t)) for t in A.get('--paint', '196,16,22').split(',')] + [1.0]
NAMES = {0: ('paint_body', 'body_shell', paint, 0.2, 0.32), 1: ('trim_black_gloss', 'body_shell_trim', [0.022, 0.022, 0.025, 1], 0.1, 0.4),
         2: ('light_tail', 'lamp_tail', [0.75, 0.01, 0.01, 1], 0.0, 0.1), 3: ('lamp_reflector', 'lamp_head_housing', [0.62, 0.64, 0.68, 1], 1.0, 0.12),
         4: ('lamp_head_lens', 'lamp_head', [0.80, 0.82, 0.86, 1], 0.3, 0.1),
         5: ('glass', 'glass', [0.03, 0.038, 0.048, 1], 0.2, 0.04)}
sc = trimesh.Scene()
for k, (mat, node, col, met, rough) in NAMES.items():
    idx = np.where(K == k)[0]
    if not len(idx): continue
    sub = m.submesh([idx], append=True)
    G = sub.vertices.copy(); sub.vertices = np.c_[G[:, 0], G[:, 2], -G[:, 1]]          # glTF: Y up, nose -Z
    sub.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
        name=mat, baseColorFactor=col, metallicFactor=met, roughnessFactor=rough,
        emissiveFactor=[0.55, 0.0, 0.0] if k == 2 else None))
    sub.visual.vertex_attributes['color'] = np.full((len(sub.vertices), 4), 255, np.uint8)   # AO slot (white) like the kit parts
    sc.add_geometry(sub, node_name=node, geom_name=node); print(mat, len(idx))

for G, node, V in lamps: sc.add_geometry(G, node_name=node, geom_name=node)
for node in kit.graph.nodes_geometry:
    if not node.startswith(KEEP): continue
    T, g = kit.graph[node]; T = T.copy()
    mm = re.match(r'^(wheel_(front|rear)_[lr])', node)
    nm = (mm.group(1) + '__' + node[len(mm.group(1)):].strip('_')) if mm else node
    sc.add_geometry(kit.geometry[g].copy(), node_name=nm, geom_name=nm, transform=T)
sc.export(OUT)
print('faces', sum(len(g.faces) for g in sc.geometry.values()))
