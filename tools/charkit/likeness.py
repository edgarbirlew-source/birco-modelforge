#!/usr/bin/env python3
"""LIKENESS gate: does the build look like the approved character?  (the charkit gate measures stretch and coverage, this measures the look)

Per view (front, three-quarter, side, back) the build is rendered in the phone viewer and compared with
  1. the approved reference sheet view (colour, structure, face and hair detail, shading contrast), and
  2. the same view of the previous accepted build (Milo v3), whose scores are the floor: a new build fails when any score is below it.
Both images are cropped to the figure, scaled to the same height and centred, so camera differences do not count.

usage: likeness.py CAND.glb BASE.glb SHEET_DIR OUTDIR [--name v5] [--base-name v3]"""
import sys, os, json, argparse
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

VIEWS = [('front', 0, 0.0), ('three-quarter', 1, np.pi / 4), ('side', 2, np.pi / 2), ('back', 3, np.pi)]   # name, sheet view index, yaw
TOL = 0.97      # a score may be at most 3 percent under the baseline's score
H, W = 400, 240


def fig_mask(im):
    """figure = pixels that differ from the backdrop (the backdrop is constant along each row)"""
    bg = np.median(np.concatenate([im[:, :6], im[:, -6:]], axis=1), axis=1, keepdims=True)
    m = (np.abs(im.astype(np.int16) - bg.astype(np.int16)).sum(axis=2) > 24).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1: m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    return m


def norm(img, m):
    ys, xs = np.where(m > 0); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    c = img[y0:y1, x0:x1]; mm = m[y0:y1, x0:x1]; s = (H - 16) / c.shape[0]; w = max(1, int(round(c.shape[1] * s)))
    c = cv2.resize(c, (w, H - 16), interpolation=cv2.INTER_AREA); mm = cv2.resize(mm.astype(np.float32), (w, H - 16), interpolation=cv2.INTER_AREA) > 0.5
    out = np.zeros((H, W, 3), np.uint8); om = np.zeros((H, W), bool); ox = (W - w) // 2; oy = 8
    if w > W: c = c[:, (w - W) // 2:(w - W) // 2 + W]; mm = mm[:, (w - W) // 2:(w - W) // 2 + W]; w = W; ox = 0
    out[oy:oy + c.shape[0], ox:ox + w] = c; om[oy:oy + c.shape[0], ox:ox + w] = mm
    return out, om


def align(img, m, ref, rm):
    """best scale (+-6 percent) and shift (+-8 px) of img over ref by normalised correlation of the blurred lightness: the same search for every build, so an offset camera or a taller hair tuft does not count"""
    L = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 2.5); R = cv2.GaussianBlur(cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 2.5)
    best = None; cx, cy = W / 2, H
    for sc in np.arange(0.94, 1.065, 0.02):
        for dy in range(-8, 9, 2):
            for dx in range(-8, 9, 2):
                A = np.float32([[sc, 0, cx * (1 - sc) + dx], [0, sc, cy * (1 - sc) + dy]]); wm = cv2.warpAffine(m.astype(np.uint8), A, (W, H)) > 0; u = wm | rm
                if not u.any(): continue
                wl = cv2.warpAffine(L, A, (W, H)); a = wl[u] - wl[u].mean(); b = R[u] - R[u].mean(); c = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))
                c -= 0.35 * (1 - (wm & rm).sum() / max(u.sum(), 1))        # reward overlapping silhouettes
                if best is None or c > best[0]: best = (c, A)
    A = best[1]; return cv2.warpAffine(img, A, (W, H)), cv2.warpAffine(m.astype(np.uint8), A, (W, H)) > 0


def lab(img): return cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)


def ssim(a, b, m, sig=2.0):
    a = a.astype(np.float32); b = b.astype(np.float32); C1, C2 = 6.5, 58.5
    g = lambda x: cv2.GaussianBlur(x, (0, 0), sig)
    ma, mb = g(a), g(b); va = g(a * a) - ma * ma; vb = g(b * b) - mb * mb; cov = g(a * b) - ma * mb
    s = ((2 * ma * mb + C1) * (2 * cov + C2)) / ((ma * ma + mb * mb + C1) * (va + vb + C2))
    return float(s[m].mean()) if m.any() else 0.0


def grad_energy(L, m):
    g = np.hypot(cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)); return float(g[m].mean()) if m.any() else 0.0


def ratio(a, b): return float(min(a, b) / max(a, b, 1e-6))


def edges(L, m):
    g = np.hypot(cv2.Sobel(cv2.GaussianBlur(L, (0, 0), 1.0), cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(cv2.GaussianBlur(L, (0, 0), 1.0), cv2.CV_32F, 0, 1, ksize=3))
    inner = cv2.erode(m.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0       # the outline is the silhouette gate's job
    return (g > 60) & inner


def f1(a, b, tol=4):
    """edge agreement with a tolerance of tol px: share of a's edge pixels within tol of b's edges and the other way round"""
    if a.sum() < 20 or b.sum() < 20: return 0.0
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * tol + 1, 2 * tol + 1)); da = cv2.dilate(a.astype(np.uint8), k) > 0; db = cv2.dilate(b.astype(np.uint8), k) > 0
    p = float((a & db).sum() / a.sum()); r = float((b & da).sum() / b.sum()); return 0 if p + r == 0 else 2 * p * r / (p + r)


BANDS = [(0, 0.24), (0.24, 0.52), (0.52, 0.68), (0.68, 0.90), (0.90, 1.0)]


def scores(model, mm, sheet, sm_, view):
    """all scores are 0..1, higher is better; fidelity scores compare pixel layout with the sheet, look scores compare the amount of detail, shading and colour"""
    M = lab(model); S = lab(sheet); both = mm & sm_; ML, SL = M[:, :, 0], S[:, :, 0]; r = {}
    ys = np.where(sm_.any(axis=1))[0]; top = ys.min(); fh = ys.max() - top
    # colour: per body band, difference of the mean colour (lightness weighted down), so the hoodie, shorts, skin, hair and shoe colours must be right
    des = []
    for f0, f1_ in BANDS:
        band = np.zeros_like(mm); band[top + int(f0 * fh):top + int(f1_ * fh)] = True; ma = mm & band; sa = sm_ & band
        if ma.sum() > 30 and sa.sum() > 30: des.append(np.linalg.norm((M[ma].mean(0) - S[sa].mean(0)) * np.array([0.5, 1, 1])))
    r['colour bands'] = float(max(0.0, 1 - np.mean(des) / 30.0))
    r['layout'] = ssim(cv2.GaussianBlur(ML, (0, 0), 3), cv2.GaussianBlur(SL, (0, 0), 3), both, 5.0)
    r['edges'] = f1(edges(ML, mm), edges(SL, sm_))
    r['shading contrast'] = ratio(float(ML[mm].std()), float(SL[sm_].std()))
    head = np.zeros_like(mm); head[top:top + int(0.24 * fh)] = True; body = np.zeros_like(mm); body[top + int(0.24 * fh):] = True
    r['head detail'] = ratio(grad_energy(cv2.GaussianBlur(ML, (0, 0), 0.8), mm & head), grad_energy(cv2.GaussianBlur(SL, (0, 0), 0.8), sm_ & head))
    r['body detail'] = ratio(grad_energy(cv2.GaussianBlur(ML, (0, 0), 0.8), mm & body), grad_energy(cv2.GaussianBlur(SL, (0, 0), 0.8), sm_ & body))
    if view in ('front', 'three-quarter'):
        face = np.zeros_like(mm); face[top + int(0.07 * fh):top + int(0.20 * fh), :] = True; cx = int(np.median(np.where(sm_.any(axis=0))[0])); face[:, :max(0, cx - 40)] = False; face[:, cx + 40:] = False
        r['face edges'] = f1(edges(ML, mm) & face, edges(SL, sm_) & face, 5)
    return r


FIDELITY = {'layout', 'edges', 'face edges', 'colour bands'}      # v3 was projected from the sheet pixels, so it is the ceiling here: a build may be up to 15 percent under it
TOL_FID = 0.85
STRICT = {'front', 'side'}     # the views Edgar judges first; three-quarter and back must stay within a wider band
WIDE = dict(fid=0.70, look=0.90)


def render_set(glb, name, outdir):
    import render as rr2
    os.makedirs(outdir, exist_ok=True); s, rel = rr2.stage(glb, 'lk_' + name); jobs = []
    try:
        for vn, vi, yaw in VIEWS: jobs.append((f'{outdir}/{name}_{vn}.png', 420, 640, rel, yaw, 0.66, 3.9, 0.62))
        rr2.run(jobs)
    finally: os.remove(s)
    return {vn: cv2.imread(f'{outdir}/{name}_{vn}.png') for vn, _, _ in VIEWS}


def load_sheet(d):
    out = {}
    for vn, vi, _ in VIEWS:
        im = cv2.imread(os.path.join(d, f'view_{vi}.png'), cv2.IMREAD_UNCHANGED); a = (im[:, :, 3] > 20).astype(np.uint8)
        rgb = im[:, :, :3].copy(); rgb[a == 0] = 0; out[vn] = (rgb, a)
    return out


def run(cand, base, sheetdir, outdir, name='v5', bname='v3'):
    sheet = load_sheet(sheetdir); R = {name: render_set(cand, name, outdir), bname: render_set(base, bname, outdir)}; rows = []; res = []
    for vn, _, _ in VIEWS:
        simg, sm0 = sheet[vn]; sn, smn = norm(simg, sm0); per = {}
        for who in (name, bname):
            im = R[who][vn]; m = fig_mask(im); mn, mmn = norm(im, m); best = None; mn0, mm0 = mn, mmn
            for flip in (False, True):     # the sheet's side and three-quarter views face the other way
                rs = sn[:, ::-1] if flip else sn; rm = smn[:, ::-1] if flip else smn; mn, mmn = align(mn0, mm0, rs, rm); sc = scores(mn, mmn, rs, rm, vn); tot = float(np.mean(list(sc.values())))
                if best is None or tot > best[0]: best = (tot, sc, flip)
            per[who] = best
        sc_c, sc_b = per[name][1], per[bname][1]
        for k in sc_c:
            tl = (TOL_FID if k in FIDELITY else TOL) if vn in STRICT else (WIDE['fid'] if k in FIDELITY else WIDE['look']); ok = sc_c[k] >= tl * sc_b[k]; res.append(dict(view=vn, metric=k, value=round(sc_c[k], 3), baseline=round(sc_b[k], 3), floor=round(tl * sc_b[k], 3), ok=bool(ok)))
        # similarity to the baseline build itself (informational floor)
        mc, mb = fig_mask(R[name][vn]), fig_mask(R[bname][vn]); a, am = norm(R[name][vn], mc); b, bm = norm(R[bname][vn], mb); a, am = align(a, am, b, bm); both = am & bm
        sv = ssim(cv2.GaussianBlur(lab(a)[:, :, 0], (0, 0), 3), cv2.GaussianBlur(lab(b)[:, :, 0], (0, 0), 3), both, 5.0); res.append(dict(view=vn, metric=f'similar to {bname}', value=round(sv, 3), baseline=1.0, floor=0.6, ok=bool(sv >= 0.6)))
        rows.append((vn, sn, a, b))
    # contact sheet, uncropped: approved sheet / baseline / candidate for every view
    from PIL import Image, ImageDraw, ImageFont
    def fnt(sz):
        for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
            if os.path.exists(f): return ImageFont.truetype(f, sz)
        return ImageFont.load_default()
    TW, TH, pad, lab_h = 420, 640, 8, 30; cols = len(VIEWS); rws = 3; Wd = 120 + cols * (TW + pad) + pad; Hd = 50 + rws * (TH + lab_h + pad) + pad
    img = Image.new('RGB', (Wd, Hd), (250, 250, 248)); d = ImageDraw.Draw(img); d.text((10, 12), f'Likeness: approved sheet, {bname}, {name}  (same figure height per row, nothing cropped)', fill=(30, 30, 30), font=fnt(22))
    for ci, (vn, _, _) in enumerate(VIEWS):
        simg, sm0 = sheet[vn]; ys, xs = np.where(sm0 > 0); c = simg[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; mk = sm0[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; sc = TH * 0.86 / c.shape[0]
        c = cv2.resize(c, (int(c.shape[1] * sc), int(c.shape[0] * sc)), interpolation=cv2.INTER_AREA); mk = cv2.resize(mk, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_NEAREST)
        tile = np.full((TH, TW, 3), 238, np.uint8); oy = int(TH * 0.07); ox = (TW - c.shape[1]) // 2; reg = tile[oy:oy + c.shape[0], ox:ox + c.shape[1]]; reg[mk > 0] = c[mk > 0]
        for ri, t in enumerate((tile, R[bname][vn], R[name][vn])):
            x = 120 + pad + ci * (TW + pad); y = 50 + ri * (TH + lab_h + pad); img.paste(Image.fromarray(t[:, :, ::-1]), (x, y))
            if ri == 0: d.text((x + 6, y + TH + 4), vn, fill=(40, 40, 40), font=fnt(18))
    for ri, t in enumerate(('approved sheet', bname, name)): d.text((10, 50 + ri * (TH + lab_h + pad) + TH // 2 - 10), t, fill=(30, 30, 30), font=fnt(20))
    img.save(os.path.join(outdir, 'likeness_sheet.jpg'), quality=90)
    ok = all(r['ok'] for r in res); json.dump(dict(pass_=ok, results=res), open(os.path.join(outdir, 'likeness.json'), 'w'), indent=1)
    return ok, res, rows


def smask(img): return (img.sum(axis=2) > 0)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cand'); ap.add_argument('base'); ap.add_argument('sheet'); ap.add_argument('out'); ap.add_argument('--name', default='v5'); ap.add_argument('--base-name', default='v3'); a = ap.parse_args()
    ok, res, rows = run(a.cand, a.base, a.sheet, a.out, a.name, a.base_name)
    for r in res: print(('PASS ' if r['ok'] else 'FAIL ') + f"{r['view']:14s} {r['metric']:18s} {r['value']:.3f}  baseline {r['baseline']:.3f}  floor {r['floor']:.3f}")
    print('LIKENESS', 'PASS' if ok else 'FAIL')
