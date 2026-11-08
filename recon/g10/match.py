"""G10 step 1: points matched ACROSS photos (generic; any car, any phone).

DISK features (kornia, pretrained) inside each photo's grown car cut-out, LightGlue matching for every pair of
photos, then a fundamental-matrix RANSAC (MAGSAC) per pair to drop matches that break two-view geometry
(reflections that slide over the paint, the ground, the background). Pairwise matches are chained into tracks
(union-find on (photo, keypoint)); a track that holds two keypoints of the same photo is dropped.

usage: python -m recon.g10.match PHOTO_DIR MASK_DIR NAMES_JSON OUT_NPZ
       NAMES_JSON: a list of photo names (no extension), or {"holdout": {...}} to use every photo NOT held out
"""
import os, sys, json, glob, itertools, time
import numpy as np, cv2, torch

MAXK = int(os.environ.get('G10_MAXK', 4096))


def features(img, mask, dev='cpu'):
    import kornia.feature as KF
    global _disk
    if '_disk' not in globals(): _disk = KF.DISK.from_pretrained('depth').eval()
    h, w = img.shape[:2]
    t = torch.from_numpy(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).permute(2, 0, 1)[None].float() / 255
    H, W = (h // 16) * 16, (w // 16) * 16; t = t[:, :, :H, :W]
    with torch.inference_mode():
        f = _disk(t, n=MAXK * 2, pad_if_not_divisible=True)[0]
    kp = f.keypoints.numpy(); de = f.descriptors; sc = f.detection_scores.numpy()
    grow = cv2.dilate(mask.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
    keep = grow[np.clip(kp[:, 1].astype(int), 0, h - 1), np.clip(kp[:, 0].astype(int), 0, w - 1)]
    idx = np.nonzero(keep)[0]; idx = idx[np.argsort(-sc[idx])[:MAXK]]
    return kp[idx], de[idx]


def match_pair(a, b, size_a, size_b):
    import kornia.feature as KF
    global _lg
    if '_lg' not in globals(): _lg = KF.LightGlueMatcher('disk').eval()
    ka, da = a; kb, db = b
    if len(ka) < 20 or len(kb) < 20: return np.zeros((0, 2), int)
    la = KF.laf_from_center_scale_ori(torch.from_numpy(ka)[None].float())
    lb = KF.laf_from_center_scale_ori(torch.from_numpy(kb)[None].float())
    with torch.inference_mode():
        d, idx = _lg(da, db, la, lb, hw1=torch.tensor(size_a[::-1]), hw2=torch.tensor(size_b[::-1]))
    idx = idx.numpy()
    if len(idx) < 15: return np.zeros((0, 2), int)
    Fm, inl = cv2.findFundamentalMat(ka[idx[:, 0]], kb[idx[:, 1]], cv2.USAC_MAGSAC, 2.0, 0.999, 10000)
    if Fm is None: return np.zeros((0, 2), int)
    return idx[inl.ravel().astype(bool)]


def tracks(names, kps, pairs):
    """union-find over (photo, keypoint) -> list of tracks [(photo index, keypoint index), ...]"""
    base = np.cumsum([0] + [len(k) for k in kps]); par = np.arange(base[-1])
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for (i, j), m in pairs.items():
        for a, b in m:
            ra, rb = find(base[i] + a), find(base[j] + b)
            if ra != rb: par[rb] = ra
    roots = np.array([find(i) for i in range(base[-1])])
    photo = np.searchsorted(base, np.arange(base[-1]), side='right') - 1
    out = []
    order = np.argsort(roots, kind='stable'); r = roots[order]
    cuts = np.nonzero(np.diff(r))[0] + 1
    for g in np.split(order, cuts):
        if len(g) < 2: continue
        ph = photo[g]
        if len(set(ph)) != len(ph): continue
        out.append([(int(p), int(k - base[p])) for p, k in zip(ph, g)])
    return out


def run(photo_dir, mask_dir, names_json, out):
    torch.set_num_threads(4)
    j = json.load(open(names_json))
    if isinstance(j, dict):
        held = set(f[:-4] for f in j['holdout'].values())
        names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(photo_dir, '*.jpg')) if os.path.basename(p)[:-4] not in held)
    else:
        names = list(j)
    kps, feats, sizes = [], [], []
    t0 = time.time()
    for n in names:
        img = cv2.imread(os.path.join(photo_dir, n + '.jpg')); m = cv2.imread(os.path.join(mask_dir, 'full_' + n + '.png'), 0) > 127
        if m is None or not m.any(): m = cv2.imread(os.path.join(mask_dir, 'body_' + n + '.png'), 0) > 127
        k, d = features(img, m); kps.append(k); feats.append((k, d)); sizes.append((img.shape[1], img.shape[0]))
        print('features', n, len(k), f'{time.time() - t0:.0f}s', flush=True)
    pairs = {}
    for i, jj in itertools.combinations(range(len(names)), 2):
        m = match_pair(feats[i], feats[jj], sizes[i], sizes[jj])
        if len(m) >= 12: pairs[(i, jj)] = m
        print('pair', names[i], names[jj], len(m), f'{time.time() - t0:.0f}s', flush=True)
    tr = tracks(names, kps, pairs)
    obs = np.array([(t, p, k) for t, track in enumerate(tr) for p, k in track], int)
    xy = np.array([kps[p][k] for _, p, k in obs], np.float32) if len(obs) else np.zeros((0, 2), np.float32)
    np.savez_compressed(out, names=np.array(names), sizes=np.array(sizes), obs=obs, xy=xy,
                        pair_i=np.array([k[0] for k in pairs]), pair_j=np.array([k[1] for k in pairs]),
                        pair_n=np.array([len(v) for v in pairs.values()]))
    print('tracks', len(tr), 'observations', len(obs), 'pairs', len(pairs), flush=True)


if __name__ == '__main__':
    run(*sys.argv[1:5])
