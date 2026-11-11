"""One ModelForge workflow for every asset category: photos in -> reconstruction -> components -> report.

The user always does the same thing: pick a category, add photos (each tagged with the view it shows), give one
known dimension or a published spec for scale. Behind that, each category uses the method that suits it:

  vehicle     loft_recon.py   lofted symmetric body from side/front/rear/top views + modelled details + dually wheels;
                              optional AI guide mesh through inference.py when a provider is enabled
  room        tools/arch/photo_to_room.py   vanishing-point metrology from interior photos (box, doors, windows)
  object      this file       furniture, equipment, props: silhouette carving from 1-3 orthogonal photos, scaled from one
                              known dimension, split into components: horizontal slabs (top, seat, shelves) and the members between them (legs, posts)
  scenery     not implemented: needs a depth or terrain method (state it, do not fake it)

Every run writes the same report shape: category, method, automated steps, manual inputs, unavailable steps,
dimensions with their basis (measured / published / estimated / assumed), components with stable ids.
    python recon/workflow.py job.json out_dir
job.json: {"category": "object", "asset": "id", "images": {"front": "a.png", "side": "b.png", "top": "c.png"},
           "scale": {"dimension": "height", "value_m": 0.75, "basis": "published"}}
"""
import json, os, subprocess, sys
import numpy as np, cv2, trimesh
from scipy import ndimage
from skimage import measure
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def object_mask(path):
    """Foreground of a product-style photo: GrabCut seeded by the border (background), cleaned, largest region."""
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img.ndim == 3 and img.shape[2] == 4: return img[:, :, 3] > 128, cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    h, w = img.shape[:2]; m = np.full((h, w), cv2.GC_PR_FGD, np.uint8); b = max(2, min(h, w) // 40)
    m[:b] = m[-b:] = cv2.GC_BGD; m[:, :b] = m[:, -b:] = cv2.GC_BGD
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65)); cv2.grabCut(img, m, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
    f = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    f = cv2.morphologyEx(f, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(f)
    return (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])) if n > 1 else f > 0, img


def carve_object(views, scale, vox=None):
    """Orthographic silhouette carving. front: (x right, y up); side: (z right = toward the back, y up); top: (x right,
    z down). Missing views extrude. Scale from one known dimension (height, width or depth)."""
    crop = {}
    for k, (m, _) in views.items():
        ys, xs = np.nonzero(m); crop[k] = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    # proportions from the views (height from front/side, width from front/top, depth from side/top)
    f, s, t = crop.get('front'), crop.get('side'), crop.get('top')
    H_px_ratio = {}
    if f is not None: W, H = f.shape[1], f.shape[0]; D = (s.shape[1] * H / s.shape[0]) if s is not None else (t.shape[0] * W / t.shape[1] if t is not None else W * 0.6)
    else: H, D = s.shape; W = t.shape[1] * D / t.shape[0] if t is not None else D
    dims_px = {'width': W, 'height': H, 'depth': D}
    m_per = scale['value_m'] / dims_px[scale['dimension']]
    Wm, Hm, Dm = W * m_per, H * m_per, D * m_per
    vox = vox or max(Wm, Hm, Dm) / 160
    xs = np.arange(-Wm / 2, Wm / 2, vox) + vox / 2; ys = np.arange(0, Hm, vox) + vox / 2; zs = np.arange(-Dm / 2, Dm / 2, vox) + vox / 2
    def sdf(mask, u, v, umax, vmax):                                    # sample a mask's signed distance at normalised coords
        mm = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.0) > 0.5
        d = ndimage.distance_transform_edt(mm) - ndimage.distance_transform_edt(~mm)
        c = (u / umax) * (mask.shape[1] - 1); r = (v / vmax) * (mask.shape[0] - 1)
        return ndimage.map_coordinates(d, [r.ravel(), c.ravel()], order=1, mode='nearest').reshape(u.shape) * (umax / mask.shape[1])
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij'); fld = np.full(X.shape, 1e3)
    if f is not None: fld = np.minimum(fld, sdf(f, X + Wm / 2, Hm - Y, Wm, Hm))
    if s is not None: fld = np.minimum(fld, sdf(s, Z + Dm / 2, Hm - Y, Dm, Hm))
    if t is not None: fld = np.minimum(fld, sdf(t, X + Wm / 2, Z + Dm / 2, Wm, Dm))
    return fld, (xs, ys, zs), vox, {'width_m': Wm, 'height_m': Hm, 'depth_m': Dm}


def split_components(fld, vox, slab_frac=0.35):
    """Furniture-style decomposition: horizontal layers whose occupied area is a large share of the widest layer are
    slabs (table top, seat, shelves); everything else splits into its connected pieces (legs, posts, back rests).
    Pieces under 1 % of the volume join their largest neighbour."""
    occ = fld > 0; area = occ.sum(axis=(0, 2)).astype(float)
    slab_layer = area > slab_frac * area.max()
    slab = occ & slab_layer[None, :, None]
    a, na = ndimage.label(slab); b, nb = ndimage.label(occ & ~slab)
    lab = np.where(slab, a, np.where(b > 0, b + na, 0))
    sizes = np.bincount(lab.ravel()); total = occ.sum()
    for l in np.argsort(sizes):
        if l == 0 or sizes[l] == 0 or sizes[l] > 0.01 * total: continue
        ring = ndimage.binary_dilation(lab == l) & (lab != l) & (lab > 0)
        if ring.any(): nb_ = np.bincount(lab[ring]).argmax(); lab[lab == l] = nb_; sizes[nb_] += sizes[l]; sizes[l] = 0
    return lab


def mesh_component(fld, lab, l, grid, vox):
    xs, ys, zs = grid
    g = np.where(lab == l, fld, np.minimum(fld, -vox))                      # this component's region of the field
    g = ndimage.gaussian_filter(g, 0.6); g = np.pad(g, 1, constant_values=-1)
    v, f, _, _ = measure.marching_cubes(g, 0.0); v = (v - 1) * vox + [xs[0], ys[0], zs[0]]
    m = trimesh.Trimesh(v, f[:, ::-1], process=True); trimesh.smoothing.filter_taubin(m, iterations=5); m.fix_normals(); return m


def run_object(job, out):
    views = {k: object_mask(p) for k, p in job['images'].items()}
    fld, grid, vox, dims = carve_object(views, job['scale'])
    lab = split_components(fld, vox)
    parts = {}
    labels = [l for l in np.unique(lab) if l > 0]
    # name components by role: the largest is 'body'; thin vertical members 'leg_n'; others 'part_n'
    for i, l in enumerate(sorted(labels, key=lambda l: -(lab == l).sum())):
        m = mesh_component(fld, lab, l, grid, vox); e = m.extents
        name = 'body' if i == 0 else ('leg_%d' % i if e[1] > 2.5 * max(e[0], e[2]) else 'part_%d' % i)
        parts[name] = m
    sc = trimesh.Scene()
    for n, m in parts.items(): sc.add_geometry(m, node_name=n, geom_name=n)
    sc.export(os.path.join(out, f"{job['asset']}.glb"))
    sb = job['scale']['basis']
    return {'method': 'silhouette carving (orthographic views) + slab/member component split', 'voxel_m': round(vox, 4),
            'dimensions': {k: {'value': round(v, 3), 'basis': sb if k.startswith(job['scale']['dimension']) else 'estimated from photo proportions'} for k, v in dims.items()},
            'components': {n: {'id': f"{job['asset']}:{n}", 'faces': int(len(m.faces)), 'extent_m': np.round(m.extents, 3).tolist()} for n, m in parts.items()},
            'automated': ['background removal (GrabCut, border-seeded)', 'carving', 'scale from the given dimension', 'component split', 'GLB export'],
            'manual_inputs': ['category', 'which view each photo shows', 'one known dimension'],
            'unavailable': ['concave detail no view shows (drawer recesses, seat dish)', 'materials (geometry only)', 'perspective correction (photos must be near-orthographic)']}


def apprentice_pass(out, job):
    """step 3-7 of the generation loop: apply the validated Apprentice rules to every model this run wrote, repair what
    is safe, and keep the rest as the owner's review list. The original GLB is left as it is; the checked one is
    written next to it as <name>_apprentice.glb with <name>_apprentice.json."""
    sys.path.insert(0, os.path.join(HERE, '..'))
    from engine.apprentice.pipeline import run as arun
    res = {}
    for f in sorted(os.listdir(out)):
        if not f.endswith('.glb') or f.endswith('_apprentice.glb'): continue
        src = os.path.join(out, f); stem = src[:-4]
        r = arun(src, stem + '_apprentice.glb', stem + '_apprentice.json', repair=job.get('apprentice_repair', True))
        res[f] = dict(output=os.path.basename(stem) + '_apprentice.glb', engine_commit=r['engine_commit'], counts=r['counts'],
                      repairs=len(r['repairs']), owner_review=len(r['owner_review']))
    return res


def regression_pass(out, job):
    """step 5-6 of the generation loop (owner directive 2026-11-05): every model this run wrote goes through the
    regression gate (engine/apprentice/regression.py) when the job names a previous version (`baseline`) and/or a
    defect register (`register`). A BLOCKED result keeps the model out of any release; only an exception recorded in
    the register with the owner's message id lifts a block. Nothing here can mark a defect VERIFIED."""
    sys.path.insert(0, os.path.join(HERE, '..'))
    from engine.apprentice.regression import evaluate
    reg = json.load(open(job['register'])) if job.get('register') else None
    res = {}
    for f in sorted(os.listdir(out)):
        if not f.endswith('.glb') or f.endswith('_apprentice.glb'): continue
        g = evaluate(os.path.join(out, f), register=reg, baseline=job.get('baseline'), change=job.get('change_set'),
                     addresses=job.get('addresses', ()), label=job.get('asset'))
        json.dump(g, open(os.path.join(out, f[:-4] + '_gate.json'), 'w'), indent=1, default=float)
        res[f] = dict(gate=g['gate'], blocks=g['blocks'][:20], counts=g['counts'], vehicle=g['vehicle'])
    return res


def run(job, out):
    os.makedirs(out, exist_ok=True); cat = job['category']
    if cat == 'vehicle':
        from loft_recon import run as vrun
        cfg = json.load(open(job['config'])); R, parts, _ = vrun(cfg, out)
        rep = {'method': R['method'], 'dimensions': R['scale'], 'components': R['parts'],
               'automated': ['silhouettes', 'wheel detection and wheelbase scale', 'door seam detection', 'body loft', 'boolean detail cuts', 'component split', 'GLB export',
                             'AI guide mesh (inference.py) when a provider is enabled'],
               'manual_inputs': ['published wheelbase', 'feature landmarks marked on the views (grille, lamps, arches, windows): to be automated'],
               'unavailable': ['learned part segmentation', 'texture from real photos (materials only)']}
    elif cat == 'room':
        args = [sys.executable, os.path.join(HERE, '..', 'tools', 'arch', 'photo_to_room.py')] + [f'{p}:{c}' for p, c in job['images']] + ['--out', os.path.join(out, 'room.json')]
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode: raise RuntimeError(r.stderr[-500:])
        room = json.load(open(os.path.join(out, 'room.json')))
        rep = {'method': 'vanishing-point metrology (tools/arch/photo_to_room.py)', 'room': room,
               'automated': ['line detection', 'vanishing points and focal length', 'room box', 'door and window rectangles', 'scale from an assumed door height'],
               'manual_inputs': ['which corner each photo was taken from'],
               'unavailable': ['furniture', 'non-rectangular rooms', 'verified dimensions (ProPorMit plan stays the source of truth)']}
    elif cat in ('object', 'furniture', 'equipment', 'prop'):
        rep = run_object(job, out)
    elif cat == 'scenery':
        rep = {'method': None, 'automated': [], 'manual_inputs': [], 'unavailable': ['scenery reconstruction: no method implemented yet (needs depth estimation or a terrain/heightfield method)']}
    else:
        raise ValueError(f'unknown category {cat}')
    rep = dict(category=cat, asset=job.get('asset'), **rep)
    if job.get('apprentice', True) and cat != 'room' and cat != 'scenery':
        rep['apprentice'] = apprentice_pass(out, job)
    if job.get('baseline') or job.get('register'):
        rep['regression'] = regression_pass(out, job)
        rep['release_blocked'] = any(r['gate'] == 'BLOCKED' for r in rep['regression'].values())
    json.dump(rep, open(os.path.join(out, 'workflow_report.json'), 'w'), indent=1, default=float)
    return rep


if __name__ == '__main__':
    rep = run(json.load(open(sys.argv[1])), sys.argv[2])
    print(json.dumps({k: rep[k] for k in rep if k in ('category', 'method', 'dimensions', 'unavailable')}, indent=1, default=float))
    print('components:', sorted(rep.get('components', {})))
