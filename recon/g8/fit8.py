"""GT40 G8 joint fit: Kathy's reference sheet sets the shape, the spec sets the size, the photos refine (issue #66).

Starts from a spec-sized, smoothed G7 fit (recon.g8.shape8) and continues the G7 joint fit (recon.g7.fit7) with:
  - the sheet's four orthographic views (recon.g8.sheet8, stretched to the spec box) as extra outline targets, through
    fixed far-away cameras (parallel rays; 4 px per inch). Side / front / rear compare only above z = 9 in (the sheet's
    ground shadow fills the space under the car); weight `G8_WSHEET` per view (photos: 1 per position)
  - hard size limits (#68): length 164.5 and wheelbase 95.0 (sigma 0.2%), skin width 70.0 (sigma 0.5%), roof <= 40.5
  - fairness (#70): 10x the profile-curve smoothness weight and the offset lattice held fixed (G8_DISP=1 frees it with
    a 10x smoothness weight)

usage: python -m recon.g8.fit8 PHOTO_DIR REPORT_JSON CUTOUT_DIR SHEET_DIR START_FIT OUT_DIR
"""
import os, sys, json, time
import numpy as np, torch
from ..gt40_body import body2 as B2, run4, owner as OW
from ..g7 import tbody as TB, render as RD, fit7 as F7
from . import sheet8 as SH

PPI = 1.0 / SH.GRID; Z_CUT = 9.0; DIST = 300.0       # metres: rays parallel to 1e-4


def sheet_views(sheet_dir, x_mid):
    out = []
    for name in ('side', 'front', 'rear', 'top'):
        T = SH.sheet_target(sheet_dir, name); A, B = SH._extent(name); H0, W0 = T.shape
        pad = int(12 * PPI); img = np.zeros((H0 + 2 * pad, W0 + 2 * pad), bool); img[pad:pad + H0, pad:pad + W0] = T
        care = np.ones_like(img)
        if name != 'top':                     # ground row = pad + H0 (z = 0); drop rows below z = Z_CUT
            zrow = pad + H0 - int(round(Z_CUT * PPI)); img = img[:zrow]; care = care[:zrow]
        h, w = img.shape
        # the 3D point at the image centre
        if name == 'top':
            yaw, pitch, c3 = 90.0, 89.9, np.array([x_mid, 0.0, 30.0])
        else:
            zc = (pad + H0 - h / 2.0) / PPI                                                  # z of the image centre row
            yaw = {'side': 90.0, 'front': 0.0, 'rear': 180.0}[name]; pitch = 0.0
            c3 = np.array([x_mid if name == 'side' else 0.0, 0.0, zc])
        f = PPI * DIST / RD.IN
        prm = np.array([yaw, pitch, 0.0, DIST, f, 0.0, 0.0, c3[0] * RD.IN, c3[1] * RD.IN, c3[2] * RD.IN - 0.45, 0.0, 0.0])
        out.append(dict(file=f'sheet_{name}.png', pos=f'sheet_{name}', size=(w, h), mask=img, prm0=prm, sheet=True))
    return out


class Fit8(F7.Fit):
    def prior_spec(self):
        p = self.tb.p; lg = lambda a, b: torch.log(a / b); hinge = lambda a: torch.clamp(a, min=0) ** 2
        roof = torch.logsumexp(p['zcab'] * 10, 0) / 10
        return ((lg(p['x_nose'] - p['x_tail'], 164.5) / 0.002) ** 2 + (lg(p['wb'], 95.0) / 0.002) ** 2
                + (lg(p['od_f'], 25.0) / 0.01) ** 2 + (lg(p['od_r'], 26.5) / 0.01) ** 2
                + (lg(p['tr_f'], 57.5) / 0.005) ** 2 + (lg(p['tr_r'], 58.5) / 0.005) ** 2
                + 100 * hinge(roof - 40.5) + self.width_true_prior() * (0.03 / 0.005) ** 2)


def main():
    photo_dir, report, cut, sheet_dir, start, out = sys.argv[1:7]; os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count()); t0 = time.time(); log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    spec, _ = OW.merge(OW.load(None)); ws = OW.wheel_specs(spec)
    b0 = B2.Body2(crease=run4.CREASE, wheel_specs=ws)
    tb = TB.TBody(crease=run4.CREASE, wheel_specs=ws, ysc=b0.ysc)
    fj = json.load(open(start)); sh = fj['shape']; x_mid = 0.5 * (sh['x_nose'] + sh['x_tail'])
    views = F7.load_views(photo_dir, report, cut); nph = len(views); views += sheet_views(sheet_dir, x_mid)
    F = Fit8(views, tb, log=log)
    for v in views[nph:]: fj['cams'][v['file']] = v['prm0'].tolist()
    F.load(fj)
    if 'disp' in sh and not os.environ.get('G8_DISP'): pass
    F.reset_prior(); F.use_disp = bool(os.environ.get('G8_DISP')); F.w_disp = (20.0, 5.0)
    ws_ = float(os.environ.get('G8_WSHEET', 3.0))
    F.w = [w * float(os.environ.get('G8_WOUT', 20.0)) * (ws_ if v.get('sheet') else 1.0) for w, v in zip(F.w, views)]
    F.w_spec = float(os.environ.get('G8_WSPEC', 5.0))
    F.set_landmarks(json.load(open(os.environ.get('G8_LM', 'recon/g7/landmarks.json')))); F.w_lm = 0.5
    frozen = list(range(nph, len(views)))
    orig_run = F.run
    def run(**kw):              # sheet cameras are exact: keep their corrections at zero after every step
        z0 = [F.z[i] for i in frozen]
        for i in frozen: F.z[i] = torch.zeros(12, dtype=torch.float64, requires_grad=False)
        r = orig_run(**kw); return r
    w_s = float(os.environ.get('G8_WS', 400.0))
    plan = [dict(iters=int(os.environ.get('G8_IT1', 60)), stride=10, tau=0.6, w_s=w_s, w_d=w_s),
            dict(iters=int(os.environ.get('G8_IT2', 50)), stride=7, tau=0.45, w_s=w_s, w_d=w_s),
            dict(iters=int(os.environ.get('G8_IT3', 30)), stride=5, tau=0.35, full_every=6, w_s=w_s, w_d=w_s)]
    if os.environ.get('G8_QUICK'): plan = [dict(p, iters=max(2, p['iters'] // 20)) for p in plan]
    H = []
    for st in plan:
        h, ious = run(**st); H += h
        log('IoU per view: ' + ', '.join(f"{v['file'][-14:-4]} {i:.3f}" for v, i in zip(views, ious)))
        json.dump({'shape': tb.values(), 'cams': dict(zip([v['file'] for v in views[:nph]], F.cams()[:nph])),
                   'cams0': {v['file']: v['prm0'].tolist() for v in views[:nph]}, 'iou_last': dict(zip([v['file'] for v in views], ious)),
                   'crease': run4.CREASE, 'ysc0': b0.ysc, 'plan': plan, 'history': H, 'start': start,
                   'landmarks': F.landmark_report() if F.lm else None}, open(os.path.join(out, 'fit7.json'), 'w'), indent=1)
    log('done')


if __name__ == '__main__':
    main()
