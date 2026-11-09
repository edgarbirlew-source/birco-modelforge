"""Does the truck look like the owner's truck? Checks a kit GLB against the owner's photos.

    python engine/kit/photo_fit.py KIT.glb FIT.json OUT_DIR

FIT.json: {"frame_offset": [dx, dy, dz] (game frame -> fit frame), "photos": [{"name", "path", "camera": {f_px, cx, cy, r, t},
           "mask": "alpha" | null, "hub_dy": metres the body sits higher than in the fit frame}], "landmarks": path, "skip": [...]}

Per photo:
  - outline overlap (IoU) of the model silhouette at the photo's solved camera with the photo's cut-out (when the photo has
    one), plus the share of the photo outline that lies within 2 % of the image height of the model outline;
  - an overlay: the photo with the model edge (cyan) and the photo outline (pink);
  - a side-by-side: the photo next to the model rendered as a silhouette at the same camera.
Landmarks: distance from each solved owner landmark (3-D, from both photos) to the model surface."""
import sys, os, json, math
import numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFilter, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import glb
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))


def rel(p):
    """paths in a fit config are relative to the repo root unless absolute; owner photos live outside the repo (see the config)"""
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def rodrigues(r):
    r = np.asarray(r, float); th = np.linalg.norm(r)
    if th < 1e-12: return np.eye(3)
    k = r / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def world_mesh(path, skip=()):
    J, nodes, _ = glb.read(path)
    def wt(n):
        t = np.zeros(3); cur = n
        while cur:
            t += np.asarray(nodes[cur]['t'] or [0, 0, 0], float); cur = nodes[cur].get('parent')
        return t
    vs, fs, lab, o = [], [], [], 0
    for name, n in nodes.items():
        if not n['prims'] or any(name.startswith(s) for s in skip): continue
        T = wt(name)
        for p in n['prims']:
            vs.append(np.asarray(p['pos'], float) + T); fs.append(np.asarray(p['idx']).reshape(-1, 3) + o); o += len(p['pos'])
            lab += [name] * len(p['idx'])
    return np.vstack(vs), np.vstack(fs), lab


def silhouette(V, F, cam, size):
    R = rodrigues(cam['r']); t = np.asarray(cam['t'], float)
    Xc = V @ R.T + t
    z = Xc[:, 2]
    uv = np.column_stack([cam['f_px'] * Xc[:, 0] / z + cam['cx'], cam['f_px'] * Xc[:, 1] / z + cam['cy']])
    im = Image.new('L', size, 0); d = ImageDraw.Draw(im)
    ok = (z[F] > 0.05).all(1)
    for tri in uv[F[ok]]:
        d.polygon([tuple(p) for p in tri], fill=255)
    return np.asarray(im) > 127, uv


def edge(mask, w=3):
    im = Image.fromarray((mask * 255).astype(np.uint8))
    return (np.asarray(im.filter(ImageFilter.MaxFilter(w))) > 127) & ~(np.asarray(im.filter(ImageFilter.MinFilter(w))) > 127)


def main(kit, fit_path, out):
    os.makedirs(out, exist_ok=True)
    cfg = json.load(open(fit_path)); off = np.asarray(cfg['frame_offset'], float)
    V, F, lab = world_mesh(kit, cfg.get('skip', []))
    res = {'model': os.path.basename(kit), 'photos': {}}
    photo_dir = os.environ.get('OWNER_PHOTOS', cfg.get('photo_dir', ''))
    for ph in cfg['photos']:
        pp = os.path.join(photo_dir, ph['file']) if 'file' in ph else rel(ph['path'])
        if not os.path.exists(pp):
            res['photos'][ph['name']] = {'skipped': 'photo not on disk (owner photos are kept outside the repo)', 'drive_id': ph.get('drive_id')}
            continue
        img = ImageOps.exif_transpose(Image.open(pp))
        size = img.size
        Vf = V + off + np.array([0, ph.get('hub_dy', 0.0), 0])
        sil, _ = silhouette(Vf, F, ph['camera'], size)
        rgb = np.asarray(img.convert('RGB')).copy()
        r = {'image_size': list(size)}
        pe = None
        if ph.get('mask') == 'alpha':
            pm = np.asarray(img.convert('RGBA'))[:, :, 3] > 128
            inter = (pm & sil).sum(); uni = (pm | sil).sum()
            r['outline_iou'] = round(float(inter / uni), 4)
            r['photo_area_covered'] = round(float(inter / pm.sum()), 4)
            r['model_area_in_photo'] = round(float(inter / sil.sum()), 4)
            # outline agreement: share of photo-outline pixels within tol of the model outline
            from scipy.ndimage import distance_transform_edt
            me = edge(sil); pe = edge(pm)
            dist = distance_transform_edt(~me)
            tol = 0.02 * size[1]
            dd = dist[pe]
            r['outline_within_2pct'] = round(float((dd <= tol).mean()), 4)
            r['outline_mean_px'] = round(float(dd.mean()), 1)
            r['outline_mean_pct_of_height'] = round(float(100 * dd.mean() / size[1]), 2)
            # where are the misses? (left / centre / right thirds of the photo outline)
            ys, xs = np.nonzero(pe); third = np.digitize(xs, [size[0] / 3, 2 * size[0] / 3])
            r['outline_mean_px_by_third'] = [round(float(dd[third == i].mean()), 1) for i in range(3)]
        # overlay
        ov = rgb.copy()
        me = edge(sil, 5)
        if pe is not None: ov[edge(np.asarray(img.convert('RGBA'))[:, :, 3] > 128, 5)] = [255, 60, 200]
        ov[me] = [0, 230, 255]
        Image.fromarray(ov).save(os.path.join(out, f"overlay_{ph['name']}.jpg"), quality=88)
        # side by side: photo | model silhouette shaded flat grey on white
        sb = np.full_like(rgb, 245); sb[sil] = [40, 42, 46]; sb[me] = [0, 180, 220]
        both = Image.new('RGB', (size[0] * 2, size[1]), 'white'); both.paste(Image.fromarray(rgb), (0, 0)); both.paste(Image.fromarray(sb), (size[0], 0))
        both.thumbnail((2400, 2400)); both.save(os.path.join(out, f"side_by_side_{ph['name']}.jpg"), quality=88)
        res['photos'][ph['name']] = r
    # landmarks: distance from each owner landmark to the model surface
    if cfg.get('landmarks'):
        L = json.load(open(rel(cfg['landmarks'])))['points']
        mesh = trimesh.Trimesh(V + off + np.array([0, cfg.get('landmark_dy', 0.0), 0]), F, process=False)  # landmark_dy: body raise vs the landmark build
        names = [k for k in L if not any(k.startswith(s) for s in cfg.get('landmark_skip', []))]
        P = np.array([L[k]['xyz_m'] for k in names])
        _, d, _ = trimesh.proximity.closest_point(mesh, P)
        # mirror check: landmarks are on the passenger side (x+); the model is symmetric
        res['landmarks'] = {'n': len(names), 'median_cm': round(float(np.median(d) * 100), 1), 'p90_cm': round(float(np.percentile(d, 90) * 100), 1),
                            'within_5cm': round(float((d <= 0.05).mean()), 3),
                            'worst': sorted([[k, round(float(x * 100), 1)] for k, x in zip(names, d)], key=lambda a: -a[1])[:12]}
    json.dump(res, open(os.path.join(out, 'photo_fit.json'), 'w'), indent=1)
    print(json.dumps(res, indent=1))


def render_at_photo(kit, cam, frame_offset, photo_path, out_jpg, scale=0.5):
    """render the kit GLB in colour at the photo's solved camera and save photo | render | render over photo"""
    import subprocess, tempfile
    img = ImageOps.exif_transpose(Image.open(photo_path)).convert('RGB')
    W, H = int(img.size[0] * scale), int(img.size[1] * scale)
    R = rodrigues(cam['r']); t = np.asarray(cam['t'], float)
    C = -R.T @ t                                   # camera centre, fit frame
    fwd = R.T @ np.array([0, 0, 1.0]); up = R.T @ np.array([0, -1.0, 0])
    off = np.asarray(frame_offset, float)          # fit = game + off  ->  game = fit - off
    eye = C - off; target = eye + fwd * 5
    # principal point is the image centre in both solves; vertical fov from the focal length
    fov = math.degrees(2 * math.atan(img.size[1] / 2 / cam['f_px']))
    d = tempfile.mkdtemp()
    job = {'glb': os.path.abspath(kit), 'out_dir': d, 'size': [W, H], 'transparent': True, 'ground': False,
           'views': [{'name': 'v', 'eye': eye.tolist(), 'target': target.tolist(), 'up': up.tolist(), 'fov': fov}]}
    jp = os.path.join(d, 'job.json'); json.dump(job, open(jp, 'w'))
    subprocess.run(['node', os.path.join(HERE, 'render.cjs'), jp], check=True, capture_output=True)
    ren = Image.open(os.path.join(d, 'v.png')).convert('RGBA')
    ph = img.resize((W, H))
    over = ph.copy(); over.paste(ren, (0, 0), ren)
    plain = Image.new('RGB', (W, H), (236, 238, 241)); plain.paste(ren, (0, 0), ren)
    sheet = Image.new('RGB', (W * 3, H), 'white')
    for i, im in enumerate((ph, plain, over)): sheet.paste(im, (i * W, 0))
    sheet.save(out_jpg, quality=88)
    return out_jpg


if __name__ == '__main__':
    main(*sys.argv[1:4])
