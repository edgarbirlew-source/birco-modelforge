"""Colour and skin pass for the finished Pteranodon (Edgar 2026-11-29: "needs more detail and texture and color").

  python3 paint_pteranodon.py finished.glb out.glb [--preview=dir]

Input is finish.py's output (body + eyes, metres, Y up, head +Z, wings along X). Every texel gets its 3D position and
normal, then a colour from where it sits on the animal, following the usual museum reconstructions of Pteranodon
longiceps (seabird-like countershading, AMNH "Flying Colors" for a bright display crest):
  - body and neck: dark slate-brown back, cream-white throat, belly and underside (graded by the surface normal);
  - wings: dark charcoal-brown on top, paler warm grey-tan below, darker trailing edge, fine actinofibril lines running
    out along the span and a few branching blood vessels, a brown leading-edge ridge over the arm and finger bones;
  - crest: grey at the base going to deep red and orange at the tip, with two dark bands;
  - beak: horn-ivory going grey-black at the tip; a dark stripe through the eye;
  - legs and feet: dark grey with small scales; claws stay dark.
The build's own texture is kept as fine shading (its light/dark detail relative to a blurred copy). Small scales,
pycnofibre streaks and membrane wrinkles also go into a normal map, so the skin catches light in the Workbench.
No photos or third-party pixels: everything is computed here.
"""
import sys, json, numpy as np, trimesh
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from write import write_glb

A = sys.argv[1:]; IN, OUT = A[0], A[1]
opt = lambda k, d: ([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[0]
PREV = opt('preview', ''); rng = np.random.default_rng(7); rep = {}

sc = trimesh.load(IN); body = sc.geometry['body']; eyes = sc.geometry.get('eyes')
tex = np.asarray(body.visual.material.baseColorTexture.convert('RGB')).astype(np.float32) / 255.
H, W = tex.shape[:2]; V = body.vertices.copy(); F = body.faces.copy(); UV = body.visual.uv.copy()

# ---------- texel -> 3D position and normal (as finish.py) ----------
px = np.c_[UV[:, 0] * W - .5, (1 - UV[:, 1]) * H - .5]
tp = px[F]; lo = np.floor(tp.min(1)).astype(int); hi = np.ceil(tp.max(1)).astype(int)
fid = -np.ones((H, W), int); bary = np.zeros((H, W, 3), np.float32)
nx = hi[:, 0] - lo[:, 0] + 1; ny = hi[:, 1] - lo[:, 1] + 1; cnt = nx * ny
for s in range(0, len(F), 20000):
    e = min(s + 20000, len(F)); c = cnt[s:e]; fi = np.repeat(np.arange(s, e), c)
    k = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c); xx = lo[fi, 0] + k % nx[fi]; yy = lo[fi, 1] + k // nx[fi]
    a, b, cc = tp[fi, 0], tp[fi, 1], tp[fi, 2]; v0 = b - a; v1 = cc - a; v2 = np.c_[xx, yy] - a
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; den[np.abs(den) < 1e-12] = 1e-12
    l1 = (d11 * d20 - d01 * d21) / den; l2 = (d00 * d21 - d01 * d20) / den; l0 = 1 - l1 - l2
    ok = (l0 > -.02) & (l1 > -.02) & (l2 > -.02) & (xx >= 0) & (yy >= 0) & (xx < W) & (yy < H)
    fid[yy[ok], xx[ok]] = fi[ok]; bary[yy[ok], xx[ok]] = np.c_[l0, l1, l2][ok]
cov = fid >= 0; ty, tx = np.nonzero(cov); tf = fid[ty, tx]; tb = bary[ty, tx]
P = (V[F[tf]] * tb[:, :, None]).sum(1)
vn = body.vertex_normals; N = (vn[F[tf]] * tb[:, :, None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
x, y, z = P.T; ax = np.abs(x); n_up = N[:, 1]; rep['texels'] = int(cov.sum())

# ---------- 3D noise ----------
def vnoise(Q, f, seed):
    """smooth value noise at frequency f (cells per metre)."""
    q = Q * f; i = np.floor(q).astype(np.int64); t = q - i; t = t * t * (3 - 2 * t); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 73856093 ^ (i[:, 1] + dy) * 19349663 ^ (i[:, 2] + dz) * 83492791 ^ seed * 2654435761
                r = ((h * 2654435761) % 4294967296) / 4294967296.
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2]); out = out + w * r
    return out
def fbm(Q, f, seed, oct=4):
    s = 0; a = .5; tot = 0
    for o in range(oct): s = s + a * vnoise(Q, f * 2 ** o, seed + o); tot += a; a *= .5
    return s / tot
def cells(Q, size):
    """scale pattern: 0 in the middle of a scale, 1 on the groove between scales."""
    lo_, hi_ = Q.min(0) - size, Q.max(0) + size; n = np.ceil((hi_ - lo_) / size).astype(int)
    g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3)
    pts = lo_ + (g + rng.random(g.shape)) * size; d, _ = cKDTree(pts).query(Q, k=2)
    return np.clip(1 - (d[:, 1] - d[:, 0]) / (.35 * size), 0, 1)

lerp = lambda a, b, t: np.asarray(a) * (1 - t[:, None]) + np.asarray(b) * t[:, None]
sm = lambda e0, e1, v: np.clip((v - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((v - e0) / (e1 - e0), 0, 1))
mottle = fbm(P, 3, 1)  # large blotches
fine = fbm(P, 40, 2, 3)

# ---------- regions ----------
wing = sm(.42, .62, ax) * sm(.85, 1.05, y)                       # membrane and arm, clear of the hips and legs
head = sm(.85, 1.0, z) * sm(1.6, 1.8, y) * (1 - wing)
crest = head * sm(2.5, 2.75, y) * sm(.25, .55, z) + (1 - wing) * sm(2.75, 2.95, y) * (ax < .3)
crest = np.clip(crest, 0, 1)
beak = sm(1.42, 1.55, z) * (1 - crest)
legs = (1 - wing) * sm(1.0, .7, y) * sm(-1.2, -.9, z)           # low and behind the chest
legs = legs * (ax > .05)

# body: dorsal slate-brown, ventral cream (countershading like a seabird)
dark_back = np.array([.30, .28, .26]); cream = np.array([.86, .83, .75]); mid = np.array([.55, .52, .47])
belly = sm(.05, -.45, n_up)
col = lerp(dark_back, cream, belly)
col = lerp(col, mid, .25 * np.clip(mottle - .3, 0, 1) * (1 - belly))
# head and neck: paler grey on the sides, dark stripe through the eye, white throat
col = lerp(col, [.62, .60, .57], .55 * head * (1 - belly))
eye_z, eye_y = 1.365, 2.47
stripe = head * np.exp(-((y - (eye_y + .02 - .35 * (z - eye_z))) / .035) ** 2) * sm(.95, 1.15, z) * sm(1.62, 1.45, z)
col = lerp(col, [.16, .14, .13], .8 * stripe)
# crest: grey base -> deep red -> orange tip, two dark bands
ct = np.clip((y - 2.55) / .8, 0, 1)
ccol = lerp(lerp(np.tile([.55, .50, .46], (len(y), 1)), [.58, .13, .09], sm(0, .35, ct)), [.88, .45, .13], sm(.45, 1, ct))
bands = np.exp(-((ct - .42) / .03) ** 2) + np.exp(-((ct - .7) / .025) ** 2)
ccol = lerp(ccol, [.22, .08, .06], .7 * np.clip(bands, 0, 1)) * (.88 + .24 * fbm(P, 12, 5)[:, None])
col = lerp(col, ccol, crest)
# beak: horn ivory, grey-black tip, slight lengthwise grain
bt = np.clip((z - 1.45) / (V[:, 2].max() - 1.45), 0, 1)
bcol = lerp(np.tile([.84, .76, .55], (len(z), 1)), [.15, .14, .14], sm(.65, .95, bt)) * (.92 + .16 * vnoise(np.c_[x * 60, y * 60, z * 4], 1, 9))[:, None]
col = lerp(col, bcol, beak)
# wings: dark above, paler warm grey-tan below, darker trailing edge, actinofibrils and vessels
span = np.clip((ax - .45) / 2.8, 0, 1)
top = lerp(np.tile([.30, .26, .23], (len(x), 1)), [.19, .16, .15], span)
under = lerp(np.tile([.66, .58, .49], (len(x), 1)), [.55, .47, .40], span)
wcol = lerp(under, top, sm(-.3, .3, n_up))
# trailing edge: the back of the membrane at each span position (z low end)
bins = np.clip((ax / .1).astype(int), 0, 40); zmin = np.full(41, 9.); zmax = np.full(41, -9.)
np.minimum.at(zmin, bins[wing > .5], z[wing > .5]); np.maximum.at(zmax, bins[wing > .5], z[wing > .5])
zmin = np.where(zmin > 8, np.nan, zmin); zmax = np.where(zmax < -8, np.nan, zmax)
ok_ = ~np.isnan(zmin); idx = np.arange(41)
zmin = np.interp(idx, idx[ok_], zmin[ok_]); zmax = np.interp(idx, idx[ok_], zmax[ok_])
chord = np.clip((z - zmin[bins]) / np.maximum(zmax[bins] - zmin[bins], .05), 0, 1)  # 0 trailing edge, 1 leading edge
wcol = lerp(wcol, [.13, .11, .10], .65 * sm(.12, 0, chord))
# leading edge ridge over the arm and wing finger
wcol = lerp(wcol, [.36, .27, .20], .7 * sm(.82, .95, chord))
# actinofibrils: fine lines running out along the span, slightly fanned toward the tip
phase = (z - zmin[bins]) / np.maximum(zmax[bins] - zmin[bins], .05) * 45 + .6 * fbm(P, 2, 11) * 6
fib = np.abs(np.sin(np.pi * phase)) ** 10
wcol = wcol * (1 - .28 * fib * sm(.05, .2, chord) * sm(.85, .7, chord))[:, None]
# blood vessels: thin ridged-noise lines, a little darker and redder
ridge = 1 - np.abs(2 * fbm(P, 4, 21, 3) - 1); ves = sm(.93, .985, ridge) * sm(.1, .3, chord) * sm(.85, .6, chord)
wcol = lerp(wcol, wcol * np.array([.78, .62, .58]), .8 * ves)
wcol = wcol * (.9 + .2 * mottle[:, None])
col = lerp(col, wcol, wing)
# legs and feet: dark grey, small scales
scl = cells(P[legs > .05], .012) if (legs > .05).any() else np.zeros(0)
sc_full = np.zeros(len(P)); sc_full[legs > .05] = scl
lcol = np.tile([.33, .31, .29], (len(P), 1)) * (1 - .35 * sc_full)[:, None]
col = lerp(col, lcol, legs)
# the atlas is many small UV islands: a slope taken across two islands is meaningless (it glittered on the beak),
# so slopes (and the build's shading ratio) are kept only well inside one island
lab = trimesh.graph.connected_component_labels(trimesh.Trimesh(V, F, process=False).face_adjacency, node_count=len(F))
isl = np.full((H, W), -1); isl[ty, tx] = lab[tf]
edge = np.zeros((H, W), bool)
for sh_ in ((0, 1), (1, 0), (0, -1), (-1, 0)): edge |= np.roll(isl, sh_, (0, 1)) != isl
inner = ndimage.distance_transform_edt(~edge) > 2.5
# keep the build's own fine shading and the claws/mouth line (dark spots stay dark)
L = tex[..., :3].mean(2); Lb = ndimage.gaussian_filter(L, 6); detail = np.where(inner[ty, tx], np.clip((L / (Lb + 1e-3))[ty, tx], .6, 1.4), 1)  # not across island edges
col = col * (1 + .8 * (detail - 1))[:, None]
dark = sm(.22, .1, tex[ty, tx].mean(1))  # claws, mouth line, nostril
col = lerp(col, tex[ty, tx] * .9, dark)
col = col * (.94 + .12 * fine)[:, None]  # pycnofibre / skin grain
col = np.clip(col, 0, 1)

# ---------- normal map: scales on head/legs, fuzz on body, wrinkles and fibres on the membrane ----------
hmap = np.zeros(len(P))
hmap += .5 * fbm(np.c_[x * 1, y * 1, z * 1] * np.array([1, 1, 1]), 90, 31, 2) * (1 - wing) * (1 - beak)   # fuzz
hmap += .8 * (1 - sc_full) * legs
sc_head = np.zeros(len(P)); hm = (head > .3) & (crest < .5) & (beak < .5)
if hm.any(): sc_head[hm] = cells(P[hm], .008)
hmap += .5 * (1 - sc_head) * head * (1 - crest) * (1 - beak)
hmap += .6 * fib * wing + .5 * ves * wing + .6 * fbm(np.c_[x * .4, y, z * 3], 25, 41, 3) * wing      # fibres, vessels, wrinkles
hmap += .3 * vnoise(np.c_[x * 60, y * 60, z * 4], 1, 9) * beak
himg = np.zeros((H, W), np.float32); himg[ty, tx] = hmap
_, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True)
cimg = np.zeros((H, W, 3), np.float32); cimg[ty, tx] = col; cimg = cimg[iy, ix]; himg = himg[iy, ix]
gy, gx = np.gradient(himg); gx *= inner; gy *= inner; st = 2.2
nm = np.dstack([-gx * st, gy * st, np.ones_like(himg)]); nm /= np.linalg.norm(nm, axis=2, keepdims=True)
nimg = Image.fromarray(((nm * .5 + .5) * 255).astype(np.uint8))
out_tex = Image.fromarray((cimg * 255).astype(np.uint8))

parts = [{'name': 'body', 'P': V, 'F': F, 'N': body.vertex_normals, 'UV': np.c_[UV[:, 0], 1 - UV[:, 1]], 'tex': out_tex,
          'normal_tex': nimg, 'normal_scale': 1.0, 'rough': .78, 'metal': 0.0}]
if eyes is not None:
    parts.append({'name': 'eyes', 'P': eyes.vertices, 'F': eyes.faces, 'N': eyes.vertex_normals,
                  'UV': np.c_[eyes.visual.uv[:, 0], 1 - eyes.visual.uv[:, 1]], 'tex': eyes.visual.material.baseColorTexture,
                  'rough': .08, 'metal': 0.0})
rep['out_bytes'] = write_glb(OUT, parts)
rep['share'] = {k: round(float((v > .5).mean()), 3) for k, v in dict(wing=wing, head=head, crest=crest, beak=beak, legs=legs).items()}
if PREV: out_tex.resize((1024, 1024)).save(PREV + '/ptero_tex.jpg'); nimg.resize((1024, 1024)).save(PREV + '/ptero_nrm.jpg')
print(json.dumps(rep))
