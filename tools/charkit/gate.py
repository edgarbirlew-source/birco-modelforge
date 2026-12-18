#!/usr/bin/env python3
"""charkit auto-gate: mandatory before a character is published.
usage: gate.py MODEL.glb SPEC.json OUTDIR [--sheet DIR] [--no-gl]
Reads only the finished GLB (plus the spec for per-part targets and the approved model sheet for silhouettes). Writes
  gate_report.json / gate_report.txt   every check with its value, limit and verdict
  turnaround.jpg                       8 angles (0..315 deg), full figure, uncropped
  closeups.jpg                         face, hands, back, feet, neck seam at the phone viewer distance
Exit code 0 only when every mandatory check passes. Limits live in LIMITS below so a reviewer can read them in one place."""
import shutil, sys, os, json, struct, subprocess, argparse, tempfile, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'modelsheet'))

LIMITS = dict(
    stretch_p95=1.6, stretch_max=3.0,             # per part: anisotropy of the 3D->UV map (sigma1/sigma2), 95th percentile and worst triangle (tiny pole triangles excluded)
    density_dev=0.35, density_min=3.5,            # per part: area-weighted median texel density within +-35% of the part target, never below 3.5 texel/cm
    density_p05=0.55,                             # per part: 5th percentile of texel density at least 55% of the target (no starved corners)
    seam_de_p95=7.0, seam_de_max=16.0,            # colour difference (CIE76 dE) across UV seams
    speck_frac=0.004,                             # share of atlas texels that differ from their 5x5 median by dE>45 (tears / white specks)
    sil_iou_orth=0.90, hull_inside=0.97, sil_iou_oblique=0.88,      # silhouette overlap with the measured sheet (0/90/180/270 and oblique angles)
    closeup_speck=0.006,                          # same speck test on the close-up renders
    tri_budget=12000, parts_min=8, max_materials=1, max_textures=1,
)
T_ANGLES = [0, 45, 90, 135, 180, 225, 270, 315]
HCM = 125.0   # character height in cm (spec height_cm); Milo's 125 cm is the default every camera and grid below was tuned on
RES = []   # (group, name, value, limit, ok, mandatory, note)
def add(group, name, value, limit, ok, note='', mandatory=True): RES.append(dict(group=group, name=name, value=value, limit=limit, ok=bool(ok), mandatory=mandatory, note=note))

# ------------------------------------------------------------------ GLB
def load_glb(path):
    b = open(path, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); bin_ = b[20 + jl + 8:]
    T = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}; N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
    def acc(i):
        a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = N[a['type']]
        return np.frombuffer(bin_, T[a['componentType']], a['count'] * n, o).reshape(-1, n)
    parts = []
    for nd in J['nodes']:
        if 'mesh' not in nd: continue
        pr = J['meshes'][nd['mesh']]['primitives'][0]; at = pr['attributes']
        parts.append(dict(name=nd.get('name'), extras=nd.get('extras', {}), P=acc(at['POSITION']).astype(np.float64) * 100.0, UV=acc(at['TEXCOORD_0']).astype(np.float64),
                          I=acc(pr['indices']).reshape(-1, 3).astype(np.int64), mat=pr.get('material', 0)))
    img = None
    if J.get('images'):
        bv = J['bufferViews'][J['images'][0]['bufferView']]; o = bv.get('byteOffset', 0); img = bin_[o:o + bv['byteLength']]
    return J, parts, img

# ------------------------------------------------------------------ UV checks
def tri_jacobian(P, UV, I, size):
    a, b, c = I[:, 0], I[:, 1], I[:, 2]; e1 = P[b] - P[a]; e2 = P[c] - P[a]
    l1 = np.linalg.norm(e1, axis=1) + 1e-12; cr = np.linalg.norm(np.cross(e1, e2), axis=1); area = cr / 2
    p2 = np.stack([(e1 * e2).sum(1) / l1, cr / l1], 1); M3 = np.zeros((len(I), 2, 2)); M3[:, 0, 0] = l1; M3[:, 0, 1] = p2[:, 0]; M3[:, 1, 1] = p2[:, 1]
    W, H = size; U = UV * np.array([W, H]); u1 = U[b] - U[a]; u2 = U[c] - U[a]; M2 = np.stack([np.stack([u1[:, 0], u2[:, 0]], 1), np.stack([u1[:, 1], u2[:, 1]], 1)], 1)
    ok = area > 0.02
    J = np.zeros((len(I), 2, 2)); J[ok] = M2[ok] @ np.linalg.inv(M3[ok])
    s = np.linalg.svd(J, compute_uv=False); s1 = s[:, 0]; s2 = np.maximum(s[:, 1], 1e-9)
    return area, ok, s1 / s2, np.sqrt(s1 * s2)

def wpercentile(v, w, q):
    o = np.argsort(v); c = np.cumsum(w[o]); return float(v[o][np.searchsorted(c, q * c[-1])])

def check_uv(parts, size, spec):
    dens_t = {p['name']: p.get('density') for p in spec['parts']}
    for p in parts:
        area, ok, st, dn = tri_jacobian(p['P'], p['UV'], p['I'], size)
        big = ok & (area > 0.05)
        sp95 = wpercentile(st[big], area[big], 0.95); smax = float(st[big].max()); med = wpercentile(dn[ok], area[ok], 0.5); p05 = wpercentile(dn[ok], area[ok], 0.05)
        tgt = dens_t.get(p['name']) or med
        add('uv', f"{p['name']} stretch p95", round(sp95, 2), LIMITS['stretch_p95'], sp95 <= LIMITS['stretch_p95'])
        add('uv', f"{p['name']} stretch max", round(smax, 2), LIMITS['stretch_max'], smax <= LIMITS['stretch_max'])
        add('uv', f"{p['name']} texel density", f"{med:.1f}/{tgt:.1f}", f"+-{int(LIMITS['density_dev'] * 100)}%, >= {LIMITS['density_min']}", abs(med / tgt - 1) <= LIMITS['density_dev'] and med >= LIMITS['density_min'] and p05 >= LIMITS['density_p05'] * tgt, note=f"p05 {p05:.1f}")
        p['stats'] = dict(stretch_p95=sp95, stretch_max=smax, density=med, density_p05=p05, area=float(area.sum()))

def raster_part(p, size, margin=0):
    W, H = size; m = np.zeros((H, W), np.uint8); U = p['UV'] * np.array([W, H]); S = 8
    for t in p['I']:
        pts = np.round(U[t] * S).astype(np.int32); cv2.fillConvexPoly(m, pts, 1, lineType=cv2.LINE_8, shift=3)
    return m

def check_tear(parts, atlas, size):
    W, H = size; filler = (atlas == 200).all(axis=2)
    tot_overlap = 0; masks = []; speck_tot = 0; cov_tot = 0
    for p in parts:
        m = raster_part(p, size).astype(bool); masks.append(m)
        U = p['UV'] * np.array([W, H]); a = 0.5 * np.abs((U[p['I'][:, 1], 0] - U[p['I'][:, 0], 0]) * (U[p['I'][:, 2], 1] - U[p['I'][:, 0], 1]) - (U[p['I'][:, 2], 0] - U[p['I'][:, 0], 0]) * (U[p['I'][:, 1], 1] - U[p['I'][:, 0], 1])).sum()
        ratio = a / max(int(m.sum()), 1)
        add('tear', f"{p['name']} uv overlap", round(float(ratio), 3), '<= 1.06', ratio <= 1.06, note='sum of triangle areas / covered texels (1.0 = no triangle overlaps another in the island)')
        if (U < 0).any() or (U[..., 0] > W).any() or (U[..., 1] > H).any(): add('tear', f"{p['name']} uv inside atlas", 'outside', 'inside', False)
    # islands must not touch: 2 texel clearance between parts
    bad = []
    k = np.ones((5, 5), np.uint8)
    for i, m in enumerate(masks):
        d = cv2.dilate(m.astype(np.uint8), k).astype(bool); other = np.zeros_like(m)
        for j, n in enumerate(masks):
            if j != i: other |= n
        if (d & other).any(): bad.append(parts[i]['name'])
    add('tear', 'island clearance (2 texels)', 'ok' if not bad else ','.join(bad), '>= 2 texel gutter', not bad)
    allm = np.zeros((H, W), bool)
    for m in masks: allm |= m
    unp = int((allm & filler).sum()); add('tear', 'unpainted texels used', unp, 0, unp == 0, note='texels inside a UV island that still hold the atlas filler colour')
    ring = cv2.dilate(allm.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool) & ~allm; gp = int((ring & filler).sum()); gt = int(ring.sum())
    add('tear', 'gutter filled', f"{gp}/{gt} empty", '<= 1%', gp <= 0.01 * gt, note='3 texel gutter around every island holds painted colour, so mips and filtering never show a seam or a fringe')
    # specks
    lab = cv2.cvtColor(atlas, cv2.COLOR_RGB2LAB).astype(np.float32); med = cv2.medianBlur(atlas, 5); labm = cv2.cvtColor(med, cv2.COLOR_RGB2LAB).astype(np.float32)
    de = np.linalg.norm(lab - labm, axis=2); er = cv2.erode(allm.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    for p, m in zip(parts, masks):
        e = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool); fr = float((de[e] > 45).mean()) if e.any() else 0.0
        add('tear', f"{p['name']} specks", round(fr, 4), LIMITS['speck_frac'], fr <= LIMITS['speck_frac'])
    return masks

def check_seams(parts, atlas, size):
    W, H = size; lab = cv2.cvtColor(atlas, cv2.COLOR_RGB2LAB).astype(np.float32)
    def samp(uv): return cv2.remap(lab, (uv[:, 0] * W - 0.5).astype(np.float32).reshape(-1, 1), (uv[:, 1] * H - 0.5).astype(np.float32).reshape(-1, 1), cv2.INTER_LINEAR).reshape(-1, 3)
    for p in parts:
        key = np.round(p['P'], 4); ids = {}; vid = np.array([ids.setdefault(tuple(k), len(ids)) for k in key]); E = {}
        for t in p['I']:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                ka, kb = vid[a], vid[b]
                if ka == kb: continue
                E.setdefault((min(ka, kb), max(ka, kb)), []).append((a, b) if ka < kb else (b, a))
        seg = []
        for k, lst in E.items():
            if len(lst) < 2: continue
            (a0, b0), (a1, b1) = lst[0], lst[1]
            if np.allclose(p['UV'][a0], p['UV'][a1], atol=1e-6) and np.allclose(p['UV'][b0], p['UV'][b1], atol=1e-6): continue
            seg.append((p['UV'][a0], p['UV'][b0], p['UV'][a1], p['UV'][b1]))
        if not seg: add('tear', f"{p['name']} seam colour", 'no seams', '-', True); continue
        s = np.array(seg); ts = np.linspace(0.08, 0.92, 9); A = []; B = []
        for t in ts: A.append(s[:, 0] * (1 - t) + s[:, 1] * t); B.append(s[:, 2] * (1 - t) + s[:, 3] * t)
        A = np.concatenate(A); B = np.concatenate(B); sa, sb = samp(A), samp(B); de = np.linalg.norm(sa - sb, axis=1)
        # sub-texel registration tolerance: a sharp painted line on the seam may sit one texel apart on the two islands; a tear differs over a whole run of texels
        off = [np.array([dx / W, dy / H]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        for o in off: de = np.minimum(de, np.minimum(np.linalg.norm(sa - samp(B + o), axis=1), np.linalg.norm(samp(A + o) - sb, axis=1)))
        p95 = float(np.percentile(de, 95)); mx = float(de.max())
        add('tear', f"{p['name']} seam colour dE", f"p95 {p95:.1f} max {mx:.1f}", f"p95<={LIMITS['seam_de_p95']} max<={LIMITS['seam_de_max']}", p95 <= LIMITS['seam_de_p95'] and mx <= LIMITS['seam_de_max'], note=f"{len(seg)} seam edges")

# ------------------------------------------------------------------ silhouettes
def sheet_views(folder):
    from msheet import load_views
    V = load_views(folder)
    def mid(v, f): r = v.runs(f); return (r[0][0] + r[-1][1]) / 2 * v.H + v.cx
    V['front'].cx = mid(V['front'], .30); V['back'].cx = mid(V['back'], .30); V['side'].cx = mid(V['side'], .43)
    V['threequarter'].cx = (V['threequarter'].x0 + V['threequarter'].x1) / 2 + 2.0
    return V

def sil(P, I, az, view, mirror=False, shape=None):
    sc = view.H / HCM; az = np.radians(az); r = np.array([np.cos(az), 0, -np.sin(az)]); h, w = shape or view.mask.shape
    cx = view.cx if not mirror else (w - 1 - view.cx)
    u = cx + sc * (P @ r); v = view.sole - sc * P[:, 1]; m = np.zeros((h, w), np.uint8)
    pts = np.stack([u, v], 1)
    for t in I: cv2.fillConvexPoly(m, np.round(pts[t] * 8).astype(np.int32), 1, shift=3)
    return m.astype(bool)

def hull_mask(V, P, I, az, res=0.5):
    """visual hull carved from the front/back and side sheet masks, projected at az: the largest shape the approved sheet allows"""
    k = HCM / 125.0; ext = 32.0 if k == 1 else 0.31 * HCM; res = res * (1 if k == 1 else k); off = 40.0 if k == 1 else ext + 8
    xs = np.arange(-ext, ext, res); ys = np.arange(0, 130 * k, res); zs = np.arange(-ext, ext, res)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij'); occ = np.ones(X.shape, bool)
    for nm, a in (('front', 0), ('side', 90)):
        v = V[nm]; sc = v.H / HCM; r = np.array([np.cos(np.radians(a)), 0, -np.sin(np.radians(a))])
        u = np.round(v.cx + sc * (X * r[0] + Z * r[2])).astype(int); vv = np.round(v.sole - sc * Y).astype(int); h, w = v.mask.shape
        ok = (u >= 0) & (u < w) & (vv >= 0) & (vv < h); mm = np.zeros(X.shape, bool); mm[ok] = v.mask[vv[ok], u[ok]]; occ &= mm
    a = np.radians(az); r = np.array([np.cos(a), 0, -np.sin(a)])
    px = np.round((X[occ] * r[0] + Z[occ] * r[2] + off) / res).astype(int); py = np.round(Y[occ] / res).astype(int)
    hm = np.zeros((int(130 * k / res) + 2, int(2 * off / res) + 2), np.uint8); hm[py, px] = 1; hm = cv2.morphologyEx(hm, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    mm = np.zeros_like(hm, np.uint8); pts = np.stack([(P @ r + off) / res, P[:, 1] / res], 1)
    for t in I: cv2.fillConvexPoly(mm, np.round(pts[t] * 8).astype(np.int32), 1, shift=3)
    return mm.astype(bool), hm

def check_silhouettes(P, I, V, outdir):
    rows = []
    def iou(a, b): return float((a & b).sum() / max((a | b).sum(), 1))
    def one(angle, name, m, ref, lim): s = iou(m, ref); add('silhouette', f"{name} ({angle} deg)", round(s, 3), lim, s >= lim); return s
    lo, ob = LIMITS['sil_iou_orth'], LIMITS['sil_iou_oblique']; shots = {}
    for ang, nm, vw, mir, az, lim in ((0, 'front', 'front', False, 0, lo), (90, 'side', 'side', False, 90, lo), (180, 'back', 'back', False, 180, lo), (270, 'side mirrored', 'side', True, 270, lo),
                                       (315, 'three-quarter', 'threequarter', False, -33, ob), (45, 'three-quarter mirrored', 'threequarter', True, 33, ob)):
        v = V[vw]; ref = v.mask if not mir else v.mask[:, ::-1]; m = sil(P, I, az, v, mir); s = one(ang, nm, m, ref, lim); shots[ang] = (m, ref)
    for ang in (135, 225):
        m, hm = hull_mask(V, P, I, ang); s = float((m & hm).sum() / max(m.sum(), 1)); add('silhouette', f"inside the sheet hull ({ang} deg)", round(s, 3), LIMITS['hull_inside'], s >= LIMITS['hull_inside'], note='share of the model silhouette inside the hull carved from the front and side sheet; the hull is only an upper bound, so IoU is not asked for')
    # overlay image of the three principal views for the report
    tiles = []
    for ang in (0, 90, 180, 315):
        m, ref = shots[ang]; h, w = m.shape; o = np.full((h, w, 3), 255, np.uint8); o[ref] = (150, 150, 255); o[m] = (255, 170, 120); o[m & ref] = (120, 120, 120); tiles.append(cv2.resize(o, (w // 3, h // 3), interpolation=cv2.INTER_AREA))
    hh = max(t.shape[0] for t in tiles); canvas = np.full((hh, sum(t.shape[1] for t in tiles), 3), 255, np.uint8); x = 0
    for t in tiles: canvas[:t.shape[0], x:x + t.shape[1]] = t; x += t.shape[1]
    cv2.imwrite(os.path.join(outdir, 'silhouette_overlay.png'), canvas)

# ------------------------------------------------------------------ renders (GL)
CLOSEUPS = [   # name, yaw, cy, cz, ty, w, h : phone viewer distance (the Models tab viewer frames a character about this tight)
    ('face', 0.0, 1.03, 1.75, 1.03, 600, 500), ('face three-quarter', 0.7, 1.03, 1.75, 1.03, 600, 500), ('hands', 0.0, 0.62, 1.35, 0.62, 600, 500),
    ('back', 3.1416, 0.86, 2.0, 0.86, 600, 500), ('feet', 0.5, 0.2, 1.3, 0.2, 600, 500), ('neck seam', 3.1416, 0.97, 1.6, 0.95, 600, 500)]
def gl(out, w, h, glb, yaw, cy, cz, ty, pose='null'):
    cfg = dict(glbs=[glb], cy=cy, cz=cz, ty=ty, fov=24, mat='painted', noshadow=True, gap=1, yaw=yaw, pose=None if pose == 'null' else json.loads(pose))
    return subprocess.Popen([sys.executable, 'chibi_render.py', out, str(w), str(h), json.dumps(cfg)], cwd=os.path.join(ROOT, 'lifeucate', 'render'), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

def run_gl(jobs, workers=3, tries=4):
    """render the jobs in parallel; a frame that comes back missing or blank (backdrop only, the page failed to load the model) is retried"""
    def good(f): return os.path.exists(f) and os.path.getsize(f) > 12000
    for attempt in range(tries):
        pend = [j for j in jobs if not good(j[0])]
        if not pend: return
        run = []
        while pend or run:
            while pend and len(run) < workers: run.append(gl(*pend.pop(0)))
            for r in list(run):
                if r.poll() is not None: run.remove(r)
            time.sleep(0.2)
    bad = [j[0] for j in jobs if not good(j[0])]
    if bad: raise RuntimeError('render failed: ' + ', '.join(bad))

def font(sz):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

def sheet_of(tiles, labels, cols, title, path, tw, th):
    rows = (len(tiles) + cols - 1) // cols; pad = 10; top = 44; lab = 30
    W = cols * (tw + pad) + pad; H = top + rows * (th + lab + pad) + pad; img = Image.new('RGB', (W, H), (250, 250, 248)); d = ImageDraw.Draw(img)
    d.text((pad + 4, 10), title, fill=(30, 30, 30), font=font(22))
    for i, (t, l) in enumerate(zip(tiles, labels)):
        x = pad + (i % cols) * (tw + pad); y = top + (i // cols) * (th + lab + pad); img.paste(Image.fromarray(t[:, :, ::-1] if t.shape[2] == 3 else t), (x, y)); d.text((x + 6, y + th + 4), l, fill=(40, 40, 40), font=font(18))
    img.save(path, quality=92)

def check_renders(glb, outdir, tmp):
    # the viewer page only serves files under lifeucate/: stage a temporary copy there and remove it afterwards
    stage = os.path.join(ROOT, 'lifeucate', 'dist', f'_gate_{os.getpid()}.glb'); shutil.copyfile(glb, stage)
    try: return _check_renders('dist/' + os.path.basename(stage), outdir, tmp)
    finally: os.remove(stage)

def _check_renders(glb, outdir, tmp):
    W, H = 420, 640; jobs = []; files = {}; k = HCM / 125.0
    for a in T_ANGLES:
        f = os.path.join(tmp, f'turn_{a}.png'); files[('t', a)] = f; jobs.append((f, W, H, glb, np.radians(a), 0.66 * k, 3.9 * k, 0.62 * k))
    for nm, yaw, cy, cz, ty, w, h in CLOSEUPS:
        f = os.path.join(tmp, 'cu_' + nm.replace(' ', '_') + '.png'); files[('c', nm)] = f; jobs.append((f, w, h, glb, yaw, cy, cz, ty))
    # background references (same camera, no model) to separate figure from backdrop
    empty = os.path.join(tmp, 'bg_empty.json')
    run_gl(jobs)
    def load(f): return cv2.imread(f)
    bg_turn = np.array(Image.open(files[('t', 0)]).convert('RGB'))[:, :, ::-1]
    tt = []; allok = True
    for a in T_ANGLES:
        im = load(files[('t', a)]); tt.append(im)
        # figure mask by difference from the backdrop: columns of the backdrop are constant per row
        bgrow = np.median(np.concatenate([im[:, :6], im[:, -6:]], axis=1), axis=1, keepdims=True); diff = np.abs(im.astype(np.int16) - bgrow.astype(np.int16)).sum(axis=2) > 24
        touch = bool(diff[0].any() or diff[-1].any() or diff[:, 0].any() or diff[:, -1].any()); h, w = diff.shape
        add('render', f'turnaround {a} deg uncropped', 'touches edge' if touch else 'clear', 'figure fully inside frame', not touch)
    sheet_of(tt, [f'{a} deg' for a in T_ANGLES], 4, 'Turnaround: 8 angles', os.path.join(outdir, 'turnaround.jpg'), W, H)
    cu = []
    for nm, yaw, cy, cz, ty, w, h in CLOSEUPS:
        im = load(files[('c', nm)]); cu.append(im); lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); med = cv2.cvtColor(cv2.medianBlur(im, 5), cv2.COLOR_BGR2LAB).astype(np.float32)
        de = np.linalg.norm(lab - med, axis=2); bgrow = np.median(np.concatenate([im[:, :6], im[:, -6:]], axis=1), axis=1, keepdims=True)
        fig = (np.abs(im.astype(np.int16) - bgrow.astype(np.int16)).sum(axis=2) > 24).astype(np.uint8); inner = cv2.erode(fig, np.ones((7, 7), np.uint8)).astype(bool)
        fr = float((de[inner] > 45).mean()) if inner.any() else 1.0; cov = float(fig.mean())
        add('render', f'close-up {nm} speck test', round(fr, 4), LIMITS['closeup_speck'], fr <= LIMITS['closeup_speck'] and cov > 0.15, note=f'figure covers {cov * 100:.0f}% of the frame')
    sheet_of(cu, [c[0] for c in CLOSEUPS], 3, 'Close-ups at phone viewer distance', os.path.join(outdir, 'closeups.jpg'), 600, 500)

# ------------------------------------------------------------------ structure / existing gates
def check_structure(J, parts, img, glb):
    tris = sum(len(p['I']) for p in parts); add('structure', 'triangles', tris, LIMITS['tri_budget'], tris <= LIMITS['tri_budget'])
    add('structure', 'parts', len(parts), f">= {LIMITS['parts_min']}", len(parts) >= LIMITS['parts_min'])
    authored_options = J.get('asset', {}).get('extras', {}).get('functional_outfit_options') == 1
    max_mat = (len(parts) + 1) if authored_options else LIMITS['max_materials']
    add('structure', 'materials / textures', f"{len(J['materials'])} / {len(J.get('textures', []))}", f"<= {max_mat} / 1", len(J['materials']) <= max_mat and len(J.get('textures', [])) <= LIMITS['max_textures'])
    lay = [p['extras'].get('mf_layer') for p in parts]; add('structure', 'every part tagged mf_layer', f"{sum(1 for l in lay if l)}/{len(parts)}", 'all', all(lay))
    if J.get('asset', {}).get('extras', {}).get('functional_outfit_options') == 1:
        nodes = J.get('nodes', [])
        mesh_indices = {i for i, n in enumerate(nodes) if 'mesh' in n}
        by_layer = {}
        for i in mesh_indices:
            layer = nodes[i].get('extras', {}).get('mf_layer')
            if layer:
                by_layer.setdefault(layer, set()).add(i)
        roots = J['scenes'][J.get('scene', 0)]['nodes']
        authored = {}
        option_ok = True
        for i in roots:
            group = nodes[i]; extra = group.get('extras', {})
            if extra.get('mf_option') == 'authored':
                layer = extra.get('mf_layer')
                children = group.get('children', [])
                if layer not in by_layer or layer in authored or len(set(children)) != len(children):
                    option_ok = False
                authored[layer] = set(children)
        add('structure', 'Workbench authored options bind to the real layer meshes', f"{len(authored)}/{len(by_layer)}", 'all tagged layers, no aliases',
            option_ok and len(by_layer) > 0 and authored == by_layer and set().union(*by_layer.values()) == mesh_indices)
        material_sets = [{p.get('material') for p in J['meshes'][nodes[i]['mesh']]['primitives']} for i in mesh_indices]
        unique = set().union(*material_sets)
        add('structure', 'editable authored materials have independent ownership', f"{sum(map(len,material_sets))} slots / {len(unique)} unique", 'no shared material index',
            None not in unique and all(material_sets) and len(unique) == sum(map(len,material_sets)))
    mat = J['materials'][0]; am = mat.get('alphaMode', 'OPAQUE'); add('clean edge', 'material alphaMode', am, 'OPAQUE', am == 'OPAQUE', note='no alpha cutout, so no fringe pixels around hair, hood or hands')
    pil = Image.open(__import__('io').BytesIO(img)); add('clean edge', 'atlas has no alpha channel', pil.mode, 'RGB', pil.mode == 'RGB')
    add('structure', 'skinned + clips', f"{len(J.get('skins', []))} skin, {len(J.get('animations', []))} clips", '1 skin, >= 2 clips', len(J.get('skins', [])) == 1 and len(J.get('animations', [])) >= 2)
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'glb_quality_gate.py'), glb, '--class', 'character'], capture_output=True, text=True)
    add('structure', 'glb_quality_gate (character)', (r.stdout.strip().split(' ')[0] or 'ERR'), 'PASS', r.returncode == 0, note=r.stdout.strip()[:200])

def check_sheet_dims(glb, sheetdir):
    spec = os.path.join(sheetdir, 'spec.json'); out = os.path.join(tempfile.gettempdir(), 'ck_validate.json')
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'modelsheet', 'validate.py'), glb, spec, '--views', os.path.join(sheetdir, 'masks'), '--json', out, '--no-sheet'], capture_output=True, text=True)
    fails = [l for l in r.stdout.splitlines() if l.startswith('FAIL')]; summ = [l for l in r.stdout.splitlines() if l.startswith('summary')]
    add('measured sheet', 'mesh + rig dimensions within 5% of the sheet', 'all pass' if not fails else f'{len(fails)} fail', '0 fail', not fails, note=(summ[0] if summ else '') + ('; ' + ' | '.join(f[:90] for f in fails[:3]) if fails else ''))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--sheet', default=os.path.join(ROOT, 'lifeucate', 'modelsheets', 'milo')); ap.add_argument('--no-gl', action='store_true'); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); spec = json.load(open(a.spec)); J, parts, img = load_glb(a.glb)
    global HCM, CLOSEUPS; HCM = float(spec.get('height_cm', 125.0))
    LIMITS.update({k: v for k, v in spec.get('gate_limits', {}).items() if k in ('tri_budget',)})   # a grown-up hero may spend more triangles; every other limit stays fixed
    if spec.get('gate_closeups'): CLOSEUPS = [tuple(c) for c in spec['gate_closeups']]
    atlas = np.array(Image.open(__import__('io').BytesIO(img)).convert('RGB')); size = (atlas.shape[1], atlas.shape[0])
    check_structure(J, parts, img, a.glb); check_uv(parts, size, spec); check_tear(parts, atlas, size); check_seams(parts, atlas, size)
    V = sheet_views(os.path.join(a.sheet, 'masks')); P = np.concatenate([p['P'] for p in parts]); off = np.cumsum([0] + [len(p['P']) for p in parts]); I = np.concatenate([p['I'] + o for p, o in zip(parts, off[:-1])])
    check_silhouettes(P, I, V, a.out); check_sheet_dims(a.glb, a.sheet)
    if not a.no_gl:
        with tempfile.TemporaryDirectory() as tmp: check_renders(os.path.abspath(a.glb), a.out, tmp)
    mand = [r for r in RES if r['mandatory']]; fails = [r for r in mand if not r['ok']]; verdict = 'PASS' if not fails else 'FAIL'
    rep = dict(verdict=verdict, model=os.path.basename(a.glb), checks=len(mand), failed=len(fails), limits=LIMITS, results=RES, parts={p['name']: p['stats'] for p in parts})
    json.dump(rep, open(os.path.join(a.out, 'gate_report.json'), 'w'), indent=1, default=str)
    lines = [f"charkit gate: {verdict}  ({len(mand) - len(fails)}/{len(mand)} checks pass)  model {os.path.basename(a.glb)}", '']
    grp = None
    for r in RES:
        if r['group'] != grp: grp = r['group']; lines.append(f'[{grp}]')
        lines.append(f"  {'PASS' if r['ok'] else 'FAIL'}  {r['name']:<46} {str(r['value']):<22} limit {r['limit']}" + (f"   {r['note']}" if r['note'] and not r['ok'] else ''))
    open(os.path.join(a.out, 'gate_report.txt'), 'w').write('\n'.join(lines) + '\n'); print('\n'.join(l for l in lines if l.startswith('charkit') or 'FAIL' in l)); return 0 if verdict == 'PASS' else 1

if __name__ == '__main__': sys.exit(main())
