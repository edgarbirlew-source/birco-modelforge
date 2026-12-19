#!/usr/bin/env python3
"""Fixed close-up views for the close-up gate, 1000 px square, and contact sheets. Positions come from the rig joints, so every character gets the same framing.
usage: closeup_render.py MODEL.glb NAME OUTDIR            render the views
       closeup_render.py --compare BASE BASEDIR CAND CANDDIR   detail ratio per view, exit 1 when any view is below 0.9 of the baseline
       closeup_render.py --sheet OUT.jpg --board BOARD.png NAME=DIR [NAME=DIR ...]   contact sheets (4 files: OUT_face/hands/torso/shoes.jpg)"""
import sys, os, math, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render, closeup_gate as G

TAN = math.tan(math.radians(12))


def fit(pts, yaw, margin=1.35, minvis=0.1):
    """world centre and visible height that frame a point set whole at this yaw (nothing cropped)"""
    c, s = math.cos(yaw), math.sin(yaw); xr = pts[:, 0] * c + pts[:, 2] * s; zr = -pts[:, 0] * s + pts[:, 2] * c
    cx, cy, cz = (xr.max() + xr.min()) / 2, (pts[:, 1].max() + pts[:, 1].min()) / 2, zr.mean(); vis = max(np.ptp(xr), np.ptp(pts[:, 1]), minvis / margin) * margin
    return ((cx * c - cz * s, cy, cx * s + cz * c), yaw, vis)


def views(S):
    j = S['joints']; g = lambda k, d: j.get(k, np.array(d, float))
    ny = g('neck', [0, .87, 0])[1]; P = np.concatenate([l['P'] for l in S['layers']]); top = P[:, 1].max(); hy = (top + ny + 0.03) / 2; hh = top - ny - 0.03
    hl, hr = g('hand_l', [.2, .45, 0]), g('hand_r', [-.2, .45, 0]); fl, fr = g('foot_l', [.09, .08, 0]), g('foot_r', [-.09, .08, 0])
    ch = g('chest', [0, .68, 0])[1]; sp = g('spine', [0, .52, 0])[1]; Y = math.pi / 2
    try: ears = G.check_ears(S)['ears']
    except Exception: ears = {}
    ey = lambda s: ears.get(s, {}).get('y', hy - 0.09); ez = lambda s: ears.get(s, {}).get('z', -0.04)
    ha = lambda a, hj: np.array(hj) + a * 0.05
    v = {}   # name: (point xyz, yaw, visible height)
    v['face_front'] = ((0, hy, 0), 0, hh * 1.2); v['face_q3'] = ((0, hy, 0), math.pi / 4, hh * 1.2)
    v['ear_l'] = ((0.15, ey('l'), ez('l')), -Y, 0.16); v['ear_r'] = ((-0.15, ey('r'), ez('r')), Y, 0.16)   # yaw +90 turns the model's -x side to the camera
    v['neck_side'] = ((0, ny + 0.04, 0), Y, 0.22); v['neck_back'] = ((0, ny + 0.03, 0), math.pi, 0.22)
    al = (hl - g('elbow_l', [.2, .6, 0])); al /= np.linalg.norm(al); ar = (hr - g('elbow_r', [-.2, .6, 0])); ar /= np.linalg.norm(ar); hl2, hr2 = tuple(ha(al, hl)), tuple(ha(ar, hr))   # the hand hangs below the wrist joint
    v['hand_l_front'] = (hl2, 0, 0.26); v['hand_r_front'] = (hr2, 0, 0.26); v['hand_l_side'] = (hl2, -Y, 0.26); v['hand_r_side'] = (hr2, Y, 0.26)
    v['torso_back'] = ((0, ch + 0.0, 0), math.pi, 0.5); v['waistband_back'] = ((0, sp, 0), math.pi, 0.22); v['waistband_side'] = ((0, sp, 0), Y, 0.22)
    for s, yaw in (('l', -Y), ('r', Y)):
        lay, P, F, idx = G.shoe_region(S, s); pts = P[np.unique(F[idx])]
        v[f'shoe_{s}_front'] = fit(pts, 0); v[f'shoe_{s}_side'] = fit(pts, yaw); v[f'shoe_{s}_back'] = fit(pts, math.pi)
    for s, yaw in (('l', -Y), ('r', Y)):
        hrn = G.hand_region(S, s)
        if hrn is not None and len(hrn['F']):
            pts = np.vstack([hrn['P'][np.unique(hrn['F'])], hrn['hj'] - hrn['a'] * 0.06]); v[f'hand_{s}_front'] = fit(pts, 0, 1.4, 0.16); v[f'hand_{s}_side'] = fit(pts, yaw, 1.4, 0.16)
    return v


def jobs_for(S, rel, outdir, name, px=1000):
    jobs = []
    for vn, (pt, yaw, vis) in views(S).items():
        x, y, z = pt; xr = x * math.cos(yaw) + z * math.sin(yaw); zr = -x * math.sin(yaw) + z * math.cos(yaw); D = vis / (2 * TAN)
        jobs.append((f'{outdir}/{name}_{vn}.png', px, px, rel, yaw, y, zr + D, y, None, 0.0, 24, xr, xr))
    return jobs


def render_model(glb, name, outdir, px=1000):
    os.makedirs(outdir, exist_ok=True); S = G.load(glb); s, rel = render.stage(glb, 'cu_' + name)
    try:
        jobs = jobs_for(S, rel, outdir, name, px); render.run(jobs)
    finally: os.remove(s)
    return [j[0] for j in jobs]


GROUPS = {'face': ['face_front', 'face_q3', 'ear_l', 'ear_r', 'neck_side', 'neck_back'],
          'hands': ['hand_l_front', 'hand_r_front', 'hand_l_side', 'hand_r_side'],
          'torso': ['torso_back', 'waistband_back', 'waistband_side'],
          'shoes': ['shoe_l_front', 'shoe_r_front', 'shoe_l_side', 'shoe_r_side', 'shoe_l_back', 'shoe_r_back']}


def label(im, text, scale=0.8):
    cv2.rectangle(im, (0, 0), (im.shape[1], 34), (30, 30, 30), -1); cv2.putText(im, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, scale * .8, (255, 255, 255), 1, cv2.LINE_AA); return im


def sheets(out, board, models, cell=420):
    """one sheet per group: a row per view, a column per model; the approved board sits on the face sheet in full, uncropped"""
    files = []
    for gname, vs in GROUPS.items():
        rows = []
        for vn in vs:
            ims = []
            for mname, d in models:
                p = f'{d}/{mname}_{vn}.png'; im = cv2.imread(p) if os.path.exists(p) else np.full((1000, 1000, 3), 200, np.uint8)
                im = cv2.resize(im, (cell, cell), interpolation=cv2.INTER_AREA); label(im, f'{mname}  {vn}'); ims.append(im)
            rows.append(np.hstack(ims))
        sheet = np.vstack(rows)
        if gname == 'face' and board and os.path.exists(board):
            b = cv2.imread(board); w = sheet.shape[1]; b = cv2.resize(b, (w, int(b.shape[0] * w / b.shape[1])), interpolation=cv2.INTER_AREA); label(b, 'approved board'); sheet = np.vstack([b, sheet])
        f = out.replace('.jpg', f'_{gname}.jpg'); cv2.imwrite(f, sheet, [cv2.IMWRITE_JPEG_QUALITY, 90]); files.append(f)
    return files


def compare(base, bdir, cand, cdir, min_ratio=0.9):
    """per view detail (variance of the Laplacian of the 1k close-up) of the candidate over the baseline; the candidate beats the baseline when no view falls under min_ratio"""
    out = {}
    for vn in [v for g in GROUPS.values() for v in g]:
        r = []
        for nm, d in ((base, bdir), (cand, cdir)):
            im = cv2.imread(f'{d}/{nm}_{vn}.png', 0)
            r.append(float(cv2.Laplacian(im.astype(np.float32), cv2.CV_32F).var()) if im is not None else 0.0)
        out[vn] = dict(base=round(r[0], 1), cand=round(r[1], 1), ratio=round(r[1] / max(r[0], 1e-6), 2))
    ok = all(v['ratio'] >= min_ratio for v in out.values())
    return dict(min_ratio=min_ratio, views=out, **{'pass': ok})


SPIKE_VIEWS = ('ear_l', 'ear_r', 'neck_side', 'neck_back', 'face_q3')


def spikes(im, r=7, min_area=70, min_elong=3.5):
    """thin dark needles in a close-up: dark (hair) pixels that survive no opening with a disc of radius r px (about 1.5 mm at the 22 cm views),
    grouped, kept when long and thin. A torn hair tip or a sliver triangle shows as such a needle; a curl, a full lock or a smooth silhouette does not."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    dark = ((g < 105) | ((hsv[:, :, 1] < 70) & (g < 150) & (hsv[:, :, 0] > 90) & (hsv[:, :, 0] < 135))).astype(np.uint8)   # hair, plus its blue-grey grazing highlight, but not the sky (light) or the skin (orange)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); thin = dark & ~cv2.dilate(cv2.morphologyEx(dark, cv2.MORPH_OPEN, k), np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(thin, connectivity=8); out = []
    for i in range(1, n):
        a = st[i, cv2.CC_STAT_AREA]
        if a < min_area: continue
        ys, xs = np.where(lab == i); c = np.cov(np.stack([xs, ys])) if len(xs) > 2 else np.eye(2); ev = np.sort(np.linalg.eigvalsh(c))[::-1]; el = float(np.sqrt(ev[0] / max(ev[1], 1e-6)))
        if el >= min_elong and 4 * np.sqrt(ev[0]) > 30: out.append((int(xs.mean()), int(ys.mean()), int(a), round(el, 1)))
    return out


def spike_check(name, d, max_spikes=0):
    res = {}
    for vn in SPIKE_VIEWS:
        im = cv2.imread(f'{d}/{name}_{vn}.png'); res[vn] = [] if im is None else spikes(im)
    tot = sum(len(v) for v in res.values()); return dict(spikes=res, total=tot, max=max_spikes, **{'pass': tot <= max_spikes})


if __name__ == '__main__':
    if sys.argv[1] == '--compare':
        r = compare(*sys.argv[2:6]); print(json.dumps(r)); sys.exit(0 if r['pass'] else 1)
    elif sys.argv[1] == '--spikes':
        r = spike_check(sys.argv[2], sys.argv[3]); print(json.dumps(r)); sys.exit(0 if r['pass'] else 1)
    elif sys.argv[1] == '--sheet':
        out = sys.argv[2]; board = sys.argv[4] if sys.argv[3] == '--board' else None; rest = sys.argv[5:] if board else sys.argv[3:]
        print(sheets(out, board, [tuple(a.split('=', 1)) for a in rest]))
    else:
        print(render_model(sys.argv[1], sys.argv[2], sys.argv[3]))
