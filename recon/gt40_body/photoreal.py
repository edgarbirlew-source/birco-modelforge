"""Photoreal match gate (G4): every photo side by side with a render from the same camera in the same scene light.

Steps per photo (the 8 primary photo positions):
  1. Plate: the photo with the car painted out (dilated vehicle mask, OpenCV Telea inpainting). The plate is the
     background and the environment light of the render (see render_bpy4).
  2. Exposure: a quick render; the paint's median brightness is matched to the photo's (one exposure value per
     photo, as a photographer would set it). Then the final render, composited over the plate.
  2b. White balance (G5, PR_WB=1): the scene light (sun + environment) is tinted so the car's white areas (roundels,
     lettering) match the photo's white, as a photographer white-balances on a grey card. The paint is not used.
  3. Metrics on the Gulf-blue paint (pixels of blue hue inside the car in each image):
       * colour:  CIEDE2000 between the median paint colour of photo and render (tolerance 6)
       * shine:   gloss index = L*(99th percentile) - L*(median) of the paint; the render must reach at least 60 % of
                  the photo's (a flat paint scores near 0) and show specular highlights (>= 0.3 % of paint pixels
                  above L* 85).
usage: python -m recon.gt40_body.photoreal PHOTO_DIR REPORT_JSON RUN_DIR [SAMPLES]
"""
import os, sys, json, subprocess
import numpy as np, cv2
from skimage import color as skc
from . import views as VW

DE_TOL, GLOSS_FRAC = 6.0, 0.6


def blue_paint(rgb, mask):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(float); H, S, V = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    return mask & (H >= 180) & (H <= 215) & (S > 0.22) & (V > 0.25)


def paint_stats(rgb, sel):
    lab = skc.rgb2lab(rgb.astype(np.float32) / 255.0)[sel]
    L = lab[:, 0]
    return {'median_lab': np.median(lab, 0).round(2).tolist(), 'median_rgb': np.median(rgb[sel], 0).round(1).tolist(),
            'gloss_index': round(float(np.percentile(L, 99) - np.median(L)), 2), 'highlight_pct': round(float(100 * (L > 85).mean()), 3),
            'pixels': int(sel.sum())}


def white(rgb, mask):
    """Median colour of the car's white areas (low saturation, bright, no channel clipped), or None."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV); s, v = hsv[..., 1] / 255, hsv[..., 2] / 255
    sel = mask & (s < 0.15) & (v > 0.55) & (rgb.max(-1) < 250)
    return np.median(rgb[sel].astype(float), 0) if sel.sum() > 200 else None


def make_plates(views, out):
    plates = {}
    for v in views:
        img = cv2.imread(v['path']); m = cv2.resize(v['mask'].astype(np.uint8), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
        m = cv2.dilate(m, np.ones((31, 31), np.uint8))
        small = cv2.resize(img, (img.shape[1] // 4, img.shape[0] // 4), interpolation=cv2.INTER_AREA); ms = cv2.resize(m, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST)
        plate = cv2.inpaint(small, ms, 5, cv2.INPAINT_NS); plate = cv2.resize(plate, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC)
        # put back fine grain like the surrounding ground (the inpainted area is otherwise too smooth)
        ring = (cv2.dilate(m, np.ones((61, 61), np.uint8)) > 0) & (m == 0)
        hp = img.astype(np.float32) - cv2.GaussianBlur(img, (0, 0), 3).astype(np.float32)
        sd = float(hp[ring].std()) if ring.any() else 6.0
        grain = cv2.GaussianBlur(np.random.default_rng(3).normal(0, sd, img.shape[:2]).astype(np.float32), (0, 0), 0.8)[..., None]
        plate = np.where(m[..., None] > 0, np.clip(plate.astype(np.float32) + grain, 0, 255), img).astype(np.uint8)
        p = os.path.join(out, 'plate_' + v['file'][13:-4] + '.png'); cv2.imwrite(p, plate)
        plates['cam_' + v['file'][13:-4]] = {'plate': p}
    return plates


def render(glb, out, jobs, samples):
    jp = os.path.join(out, 'jobs.json'); json.dump(jobs, open(jp, 'w'))
    r = subprocess.run([sys.executable, '-m', 'recon.gt40_body.' + os.environ.get('PR_RENDER', 'render_bpy4'), glb, out, jp, str(samples)], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-3000:])


def composite(render_png, plate_png):
    r = cv2.imread(render_png, cv2.IMREAD_UNCHANGED); r = cv2.cvtColor(r, cv2.COLOR_BGRA2RGBA)
    p = cv2.cvtColor(cv2.imread(plate_png), cv2.COLOR_BGR2RGB); p = cv2.resize(p, (r.shape[1], r.shape[0]), interpolation=cv2.INTER_AREA)
    a = r[..., 3:4].astype(np.float32) / 255.0
    return (r[..., :3].astype(np.float32) * a + p.astype(np.float32) * (1 - a)).clip(0, 255).astype(np.uint8), r[..., 3] > 128


def main():
    photos, report, run = sys.argv[1:4]; samples = int(sys.argv[4]) if len(sys.argv) > 4 else 64
    out = os.path.join(run, 'photoreal'); os.makedirs(out, exist_ok=True)
    glb = os.path.join(run, os.environ.get('PR_GLB', 'gt40_candidate_G4_lod0.glb')); label = os.environ.get('PR_LABEL', 'G4')
    views = VW.primary(VW.load(photos, report)); V = {'cam_' + v['file'][13:-4]: v for v in views}
    if os.environ.get('PR_ONLY'): views = [v for v in views if 'cam_' + v['file'][13:-4] in os.environ['PR_ONLY'].split(',')]
    only = os.environ.get('PR_ONLY'); jobs = [j for j in json.load(open(os.path.join(run, 'render_jobs.json'))) if 'K' in j and (not only or j['name'] in only.split(','))]
    plates = make_plates(views, out)
    for k in plates: plates[k].update(exposure=0.0, env_strength=float(os.environ.get('PR_ENV', 0.5)))   # plate radiance vs sky + sun: 0.5 fitted on 4 views (a display-referred photo has no absolute scale)
    json.dump(plates, open(os.path.join(out, 'plates.json'), 'w'))
    # exposure match (quarter size, few samples), three passes
    for it in range(3):
        q = [dict(j, scale=0.25, samples=12) for j in jobs]; render(glb, out, q, 12)
        for j in jobs:
            v = V[j['name']]; ph = cv2.cvtColor(cv2.imread(v['path']), cv2.COLOR_BGR2RGB)
            comp, am = composite(os.path.join(out, j['name'] + '.png'), plates[j['name']]['plate'])
            phs = cv2.resize(ph, (comp.shape[1], comp.shape[0]), interpolation=cv2.INTER_AREA)
            pm = cv2.resize(v['mask'].astype(np.uint8), (comp.shape[1], comp.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
            a, b = blue_paint(phs, pm), blue_paint(comp, am)
            if a.sum() < 50 or b.sum() < 50: continue
            lp = np.median(skc.rgb2lab(phs / 255.0)[a][:, 0]); lr = np.median(skc.rgb2lab(comp / 255.0)[b][:, 0])
            plates[j['name']]['exposure'] = round(float(np.clip(plates[j['name']]['exposure'] + (lp - lr) / 22.0, -3, 3)), 3)
        json.dump(plates, open(os.path.join(out, 'plates.json'), 'w'))
    # white balance (PR_WB=1): the car's white areas (roundels, lettering: low saturation, bright, not clipped) in the
    # render are brought to the photo's white by tinting the scene light (sun + environment), two passes. The paint is
    # not used for this, so the paint colour check stays independent.
    if os.environ.get('PR_WB'):
        for it in range(2):
            q = [dict(j, scale=0.25, samples=12) for j in jobs]; render(glb, out, q, 12)
            for j in jobs:
                v = V[j['name']]; ph = cv2.cvtColor(cv2.imread(v['path']), cv2.COLOR_BGR2RGB)
                comp, am = composite(os.path.join(out, j['name'] + '.png'), plates[j['name']]['plate'])
                phs = cv2.resize(ph, (comp.shape[1], comp.shape[0]), interpolation=cv2.INTER_AREA)
                pm = cv2.resize(v['mask'].astype(np.uint8), (comp.shape[1], comp.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
                wa, wb_ = white(phs, pm), white(comp, am)
                if wa is None or wb_ is None: continue
                r = (wa / wa[1]) / (wb_ / wb_[1]); t = np.asarray(plates[j['name']].get('tint', [1.0, 1.0, 1.0])) * r ** 1.2   # sRGB ratio ~ linear^(1/2.2): push a little more
                t = np.clip(t / t[1], 0.6, 1.6)
                plates[j['name']]['tint'] = [round(float(x), 4) for x in t]
            json.dump(plates, open(os.path.join(out, 'plates.json'), 'w'))
    render(glb, out, jobs, samples)
    rows = []; tiles = []
    for j in jobs:
        v = V[j['name']]; ph = cv2.cvtColor(cv2.imread(v['path']), cv2.COLOR_BGR2RGB)
        comp, am = composite(os.path.join(out, j['name'] + '.png'), plates[j['name']]['plate'])
        cv2.imwrite(os.path.join(out, j['name'] + '_composite.jpg'), cv2.cvtColor(comp, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
        phs = cv2.resize(ph, (comp.shape[1], comp.shape[0]), interpolation=cv2.INTER_AREA)
        pm = cv2.resize(v['mask'].astype(np.uint8), (comp.shape[1], comp.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        sp, sr = paint_stats(phs, blue_paint(phs, pm)), paint_stats(comp, blue_paint(comp, am))
        de = float(skc.deltaE_ciede2000(np.array(sp['median_lab']), np.array(sr['median_lab'])))
        ok_c = de <= DE_TOL; ok_s = sr['gloss_index'] >= GLOSS_FRAC * sp['gloss_index'] and sr['highlight_pct'] >= 0.3
        rows.append({'photo': v['file'], 'exposure_ev': plates[j['name']]['exposure'], 'light_tint': plates[j['name']].get('tint'), 'photo_paint': sp, 'render_paint': sr,
                     'paint_dE2000': round(de, 2), 'colour_pass': bool(ok_c), 'shine_pass': bool(ok_s)})
        tiles.append((phs, comp, f"{v['file'][13:-4]}  |  dE {de:.1f}  gloss {sr['gloss_index']:.0f} vs photo {sp['gloss_index']:.0f}"))
    g = {'gate': 'photoreal match: paint colour within dE2000 6 of each photo, paint shine >= 60 % of the photo\'s',
         'pass': all(r['colour_pass'] and r['shine_pass'] for r in rows), 'rows': rows,
         'method': __doc__.split('Steps per photo')[1].strip()}
    json.dump(g, open(os.path.join(run, 'photoreal_gate.json'), 'w'), indent=1)
    # side-by-side sheet
    tw = 760; sheet = []
    for ph, cm, cap in tiles:
        th = int(tw * ph.shape[0] / ph.shape[1]); a_ = cv2.resize(ph, (tw, th)); b_ = cv2.resize(cm, (tw, th))
        bar = np.full((24, 2 * tw + 10, 3), 255, np.uint8); cv2.putText(bar, 'photo  |  ' + label + ' render, same camera, photo scene light  |  ' + cap, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
        sheet += [bar, np.hstack([a_, np.full((th, 10, 3), 255, np.uint8), b_])]
    cv2.imwrite(os.path.join(run, 'photoreal_side_by_side.jpg'), cv2.cvtColor(np.vstack(sheet), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(json.dumps({r['photo'][13:-4]: (r['paint_dE2000'], r['render_paint']['gloss_index'], r['photo_paint']['gloss_index']) for r in rows}))
    print('PASS' if g['pass'] else 'FAIL', g['gate'])


if __name__ == '__main__':
    main()
