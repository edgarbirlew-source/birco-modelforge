"""G7 step 2: fit the body cross-sections to the photo outlines, all photos at once (silhouette bundle adjustment).

Unknowns
  shape    every knot of the G2 profile curves (zb, hw, zsw, yfen, zfen, zd over 15 stations; zcab, wcab over 12),
           the nose / tail ends, the section constants (tuck, tumblehome, deck crown, cabin bubble exponent, arch
           flare, fender fall-off, tail lip), the width scale and the wheelbase. Left-right symmetric by construction.
  cameras  each photo's 10 camera numbers (recon.g7.render.camera_t), starting from the full 8-angle solve.
Loss
  outline  per photo: sum of (soft model occupancy - photo cut-out fraction)^2 over the ray blocks, divided by the
           photo cut-out area (so ~ (1 - overlap)); photos of the same position share one weight (8 positions count
           equally). The 'body' cut-out is used (door mirrors and thin under-car pieces removed, recon.g7.cutout).
  smooth   squared second differences of each profile curve (as slope change per inch), and of their change from
           the G6 start, so the curves stay smooth and keep the GT40 section logic.
  cameras  priors: angles 2 deg, distance 3 %, focal 5 %, principal point 2 % of width, target 5 cm.
  spec     soft: length 164.5 (sigma 3 in), width 70.0 (1.5 in), wheelbase 95.0 (1 in). Height is left to the photos
           (Edgar 2026-11-07: the photos are the authority; their roof is ~44.5 in).
  validity hinge terms keep the section well formed (widest line between floor and crest, crest inside the plan
           width, constants in range).
No photo is fitted alone: one shape, 12 photos, the photos' 5-10 % drift goes into the per-photo camera corrections
and the residual, which the gate reports per photo.

usage: python -m recon.g7.fit7 PHOTO_DIR REPORT_JSON CUTOUT_DIR OUT_DIR
"""
import os, sys, json, time
import numpy as np, torch, cv2
from ..gt40_body import body2 as B2, run4, owner as OW
from . import tbody as TB, render as RD
from .tbody import T

SHAPE_CURVES = TB.CURVES_REF + TB.CURVES_CAB
GLOBALS = list(TB.GLOBALS0) + ['cf', 'lip']
G_RANGE = {'crown': (-1.5, 3.0), 'p_cab': (1.6, 5.0), 'flare': (0.0, 4.0),
           'cf': (0.02, 0.25), 'lip': (0.0, 2.0)}


def load_views(photo_dir, report, cut_dir, which='body'):
    rep = json.load(open(report)); out = []
    for c in rep['cameras']:
        f = c['file']; m = cv2.imread(os.path.join(cut_dir, f'{which}_{f}'), 0) > 127
        h, w = m.shape
        out.append(dict(file=f, pos=c['pos'], size=(w, h), mask=m, prm0=np.r_[np.asarray(c['params'], float), 0, 0, 0, 0, 0]))
    return out


def d2(y, x):
    s = (y[1:] - y[:-1]) / (x[1:] - x[:-1]); return s[1:] - s[:-1]


class Fit:
    def __init__(self, views, tb, log=print):
        self.views = views; self.tb = tb; self.log = log
        npos = {}
        for v in views: npos[v['pos']] = npos.get(v['pos'], 0) + 1
        self.w = [1.0 / npos[v['pos']] for v in views]
        # camera = start + unit * z, z in natural units: degrees, % of distance / focal / width, cm
        self.unit = [torch.tensor([1, 1, 1, 0.01 * v['prm0'][3], 0.01 * v['prm0'][4], 0.01 * v['size'][0], 0.01 * v['size'][0], 0.01, 0.01, 0.01, 0.01, 0.01], dtype=T) for v in views]
        self.z = [torch.zeros(12, dtype=T, requires_grad=True) for v in views]
        # sigmas: deg x3, % distance, % focal, % width x2, cm x3, % aspect (the AI photos' own stretch, 5-10 % drift)
        self.sig = torch.tensor([2.0, 2.0, 2.0, 3.0, 5.0, 2.0, 2.0, 5.0, 5.0, 5.0, 3.0, 8.0], dtype=T)   # + k1 radial (%)
        self.p0 = {k: v.detach().clone() for k, v in tb.p.items()}
        self.cache = {}; self.wheels = True; self.use_disp = False; self.disp_lr = 1.0; self.w_disp = (2.0, 1.0); self.w_spec = 0.0; self.lm = None; self.w_lm = 0.0; self.l_sig = 0.01; self.use_k1 = False

    def reset_prior(self):
        self.p0 = {k: v.detach().clone() for k, v in self.tb.p.items()}

    def load(self, fit):
        for k, v in fit['shape'].items():
            if k in self.tb.p: self.tb.p[k] = torch.tensor(v, dtype=T)
        if 'xk' in fit['shape']: self.tb.xk = torch.tensor(fit['shape']['xk'], dtype=T); self.tb.xc = torch.tensor(fit['shape']['xc'], dtype=T)
        for i, v in enumerate(self.views):
            prm = np.asarray(fit['cams'][v['file']], float); prm = np.r_[prm, np.zeros(12 - len(prm))]
            self.z[i] = torch.tensor((prm - v['prm0']) / self.unit[i].numpy(), dtype=T, requires_grad=True)

    def cam(self, i):
        return torch.tensor(self.views[i]['prm0'], dtype=T) + self.unit[i] * self.z[i]

    def cams(self):
        return [self.cam(i).detach().numpy().tolist() for i in range(len(self.views))]

    def prior_cam(self):
        return sum(((z / self.sig) ** 2).sum() for z in self.z)

    def prior_shape(self, w_s, w_d, w_0):
        tb = self.tb; L = 0
        for k in SHAPE_CURVES:
            x = tb.xc if k in TB.CURVES_CAB else tb.xk
            y = tb.p[k]; y0 = self.p0[k]
            L = L + w_s * (d2(y, x) ** 2).sum() + w_d * ((d2(y, x) - d2(y0, x)) ** 2).sum() * 4 + w_0 * (((y - y0) / 3.0) ** 2).sum()
        p = tb.p
        Lb = p['x_nose'] - p['x_tail']
        L = L + ((Lb - 164.5) / 3.0) ** 2 + ((p['wb'] - 95.0) / 1.0) ** 2
        for k, v0, sg in (('od_f', 25.0, 1.5), ('od_r', 26.5, 1.5), ('tr_f', 57.5, 1.0), ('tr_r', 58.5, 1.0)):
            L = L + ((p[k] - v0) / sg) ** 2
        Wd = 2 * p['ysc'] * torch.logsumexp(p['hw'] * 20, 0) / 20
        L = L + ((Wd - 70.0) / 1.5) ** 2
        hinge = lambda a: (torch.clamp(a, min=0) ** 2).sum()
        if self.use_disp:      # offset lattice: smooth (second differences along x, y, z) and small (sigma 3 in)
            C = tb.disp.full(p['disp']); ws_, wm = self.w_disp
            sm = sum(((C.narrow(a, 2, C.shape[a] - 2) - 2 * C.narrow(a, 1, C.shape[a] - 2) + C.narrow(a, 0, C.shape[a] - 2)) ** 2).sum() for a in range(3))
            L = L + ws_ * sm + wm * ((p['disp'] / 3.0) ** 2).sum()
        L = L + 10 * (hinge(p['zb'] + 3 - p['zsw']) + hinge(p['zsw'] + 2 - p['zfen']) + hinge(p['yfen'] + 2 - p['hw']) + hinge(5 - p['wcab']))
        for k, (a, b) in G_RANGE.items(): L = L + 100 * (hinge(a - p[k]) + hinge(p[k] - b))
        L = L + 100 * (hinge(-1.0 - p['tuck_c']) + hinge(p['tuck_c'] - 9.0) + hinge(-4.0 - p['tumble_c']) + hinge(p['tumble_c'] - 8.0))
        return L

    # ---- landmarks: features read off the photos (tail lamps, grilles, exhaust, tail-panel edges). Each is a free 3D
    # point that must project onto its pixel in every photo that shows it and lie on the body surface. They carry the
    # shape inside the outline that silhouettes cannot see (an upright tail panel and a sloped ramp cast one outline).
    def set_landmarks(self, LM, sigma_px=8.0, sigma_surf=0.5):
        idx = {v['file'][13:-4]: i for i, v in enumerate(self.views)}; self.lm = []; X0 = []; single = []
        cams = {i: RD.numpy_camera(self.cam(i).detach().numpy(), self.views[i]['size']) for i in idx.values()}
        for name, obs in LM.items():
            if name.startswith('_'): continue
            ob = [(idx[k], torch.tensor(uv, dtype=T)) for k, uv in obs.items() if k in idx]
            if not ob: continue
            if len(ob) < 2: single.append((name, ob)); continue
            if len(ob) >= 2:                         # linear triangulation with the current cameras
                A = []
                for i, uv in ob:
                    K, R, t, C = cams[i]; P = K @ np.hstack([R, t.reshape(3, 1)]); u, v = uv.numpy()
                    A += [u * P[2] - P[0], v * P[2] - P[1]]
                X = np.linalg.svd(np.array(A))[2][-1]; X = X[:3] / X[3] / RD.IN
            self.lm.append((name, ob)); X0.append(X)
        # one-photo features (tail-panel edges): start where the ray crosses the plane of the triangulated tail points
        xt = float(np.median([X[0] for X in X0])) if X0 else float(self.tb.p['x_tail'])
        for name, ob in single:
            i, uv = ob[0]; K, R, t, C = RD.camera_t(self.cam(i).detach(), self.views[i]['size'])
            d = RD.ray_dirs(K, R, C, uv[None])[0]; s_ = (xt * RD.IN - C[0]) / d[0]
            self.lm.append((name, ob)); X0.append(((C + s_ * d) / RD.IN).numpy())
        self.lm_X = torch.tensor(np.array(X0), dtype=T, requires_grad=True); self.lm_sig = sigma_px; self.lm_ss = sigma_surf
        pf = LM.get('_panel_flat')
        if pf:   # the tail panel stays flat out to y_max: points just in front of the panel face must be inside the body
            yy, zz = np.meshgrid(np.linspace(0.0, pf['y_max'], 10), np.linspace(*pf['z'], 6)); self.lm_flat = (
                torch.tensor(yy.ravel(), dtype=torch.float64), torch.tensor(zz.ravel(), dtype=torch.float64), float(pf['dx']), float(pf['sigma']))
        else: self.lm_flat = None
        names = [n for n, _ in self.lm]; self.lm_panel = torch.tensor([names.index(n) for n in LM.get('_panel', []) if n in names], dtype=torch.long)
        self.log(f'landmarks: {len(self.lm)} ({sum(len(o) for _, o in self.lm)} observations)')

    def proj(self, i, K, R, t, X):
        xc = R @ (X * RD.IN) + t; xn, yn = xc[0] / xc[2], xc[1] / xc[2]
        if self.use_k1: xn, yn = RD.distort(xn, yn, self.cam(i)[11])
        return torch.stack([K[0, 0] * xn + K[0, 2], K[1, 1] * yn + K[1, 2]])

    def landmark_loss(self):
        rep = 0; n = 0; X = self.lm_X
        for j, (name, ob) in enumerate(self.lm):
            for i, uv in ob:
                K, R, t, C = RD.camera_t(self.cam(i), self.views[i]['size'])
                q = self.proj(i, K, R, t, X[j])
                rep = rep + (((q - uv) / self.lm_sig) ** 2).sum(); n += 1
        f = self.tb.phi(X[:, 0], X[:, 1], X[:, 2]); Ls = (f / self.lm_ss) ** 2
        if len(self.lm_panel):              # tail-panel features: one upright plane, at the body's tail
            xp = X[self.lm_panel, 0]; xt = self.tb.p['x_tail'] + self.tb.r_tail * 0.3
            Ls = torch.cat([Ls, ((xp - xt) / 1.5) ** 2])
        if self.lm_flat is not None:
            yy, zz, dx, sg = self.lm_flat; xf = (self.tb.p['x_tail'] + dx).expand_as(yy)
            Ls = torch.cat([Ls, (torch.clamp(self.tb.phi(xf, yy, zz), min=0) / sg) ** 2])
        return rep / n, Ls

    def landmark_report(self):
        with torch.no_grad():
            out = {}
            for j, (name, ob) in enumerate(self.lm):
                X = self.lm_X[j]; e = []
                for i, uv in ob:
                    K, R, t, C = RD.camera_t(self.cam(i), self.views[i]['size'])
                    q = self.proj(i, K, R, t, X); e.append(round(float((q - uv).norm()), 1))
                f = float(self.tb.phi(X[None, 0], X[None, 1], X[None, 2])[0])
                out[name] = {'xyz_in': [round(float(c), 2) for c in X], 'reproj_px': e, 'off_surface_in': round(f, 2)}
            return out

    def prior_spec(self):
        """Absolute scale. Silhouettes cannot fix it (a bigger car further away looks the same), so length and
        wheelbase are pinned to the GT40 spec (sigma 1%) and width held loosely (sigma 3%); height and every
        proportion inside the outline stay free for the photos to set."""
        p = self.tb.p; lg = lambda a, b: torch.log(a / b)
        Wd = 2 * p['ysc'] * torch.logsumexp(p['hw'] * 20, 0) / 20
        return ((lg(p['x_nose'] - p['x_tail'], 164.5) / self.l_sig) ** 2 + (lg(p['wb'], 95.0) / 0.01) ** 2
                + (lg(Wd, 70.0) / 0.03) ** 2
                # tyre sizes: the tyres are small in every photo, so their outline gradient is drowned by the body's;
                # hold them loosely (sigma 5%) to the spec tyres so they cannot shrink away
                + (lg(p['od_f'], 25.0) / 0.05) ** 2 + (lg(p['od_r'], 26.5) / 0.05) ** 2
                # tracks: the photos show the tyres flush with the fenders (photo 05); without this the fit tucks them
                # 2-3 in inside the body, which no outline sees head-on
                + (lg(p['tr_f'], 57.5) / 0.03) ** 2 + (lg(p['tr_r'], 58.5) / 0.03) ** 2
                + self.width_true_prior())

    def width_true_prior(self):
        """Width of the actual side wall (tumblehome can go negative and the offset lattice pushes out): the hw-only
        width let the built body reach 74.9 in. Side wall sampled x -45..45, sill to fender top; sigma 3% (spec W is a soft limit)."""
        tb = self.tb; p = tb.p
        xs = torch.linspace(-45.0, 45.0, 31, dtype=torch.float64); ts = torch.linspace(0.0, 1.0, 12, dtype=torch.float64)
        X, T = torch.meshgrid(xs, ts, indexing='ij'); X, T = X.reshape(-1), T.reshape(-1)
        zb, zf = tb.g('zb', X), tb.g('zfen', X); Z = zb + (zf - zb) * T          # sill to fender top
        w = tb.hwall(X, Z) * p['ysc']
        if self.use_disp and tb._G is not None: w = w + tb.disp.eval_t(tb._G, X, w, Z)
        with torch.no_grad(): on = tb.phi(X, w - 0.05, Z) < 0                  # only where the wall is the skin (not cut by the top)
        Wt = 2 * torch.logsumexp(w[on] * 5.0, 0) / 5.0
        return (torch.log(Wt / 70.0) / 0.03) ** 2

    def outline(self, v_i, stride, tau, full_every, it):
        v = self.views[v_i]; key = (v_i, stride)
        if key not in self.cache: self.cache[key] = {'rays': RD.Rays(v['mask'], v['size'], stride), 'S': None}
        c = self.cache[key]; rays = c['rays']
        K, R, t, C = RD.camera_t(self.cam(v_i), v['size'])
        prm = self.cam(v_i); d = RD.ray_dirs(K, R, C, rays.uv, prm[11] if self.use_k1 else None)
        if c['S'] is None or it % full_every == 0:
            c['S'], c['hit'] = RD.ray_min(self.tb.phi_all, C.detach(), d.detach())
        else:                                   # warm start: local sweep round last iteration's minimum
            c['S'], c['hit'] = local_min(self.tb.phi_all, C.detach(), d.detach(), c['S'], c['hit'])
        S, hit = c['S'], c['hit']
        with torch.no_grad():
            P = (C[None, :] + S[:, None] * d) / RD.IN; f0 = self.tb.phi_all(P[:, 0], P[:, 1], P[:, 2])
            f0 = torch.where(hit, f0, torch.full_like(f0, 50.0))
            foot = (S * stride / K[0, 0]) / RD.IN
            o0 = torch.sigmoid(-f0 / (tau * foot))
            sel = torch.nonzero(((o0 - rays.tgt).abs() > 0.02) | ((o0 > 0.02) & (o0 < 0.98)))[:, 0]
        Ps = (C[None, :] + S[sel, None] * d[sel]) / RD.IN
        f = self.tb.phi_all(Ps[:, 0], Ps[:, 1], Ps[:, 2]); f = torch.where(hit[sel], f, torch.full_like(f, 50.0))
        o = torch.sigmoid(-f / (tau * foot[sel]))
        area = rays.tgt.sum()
        L = ((o - rays.tgt[sel]) ** 2).sum() / area
        with torch.no_grad():
            hard = (f0 < 0); tg = rays.tgt > 0.5
            iou = float((hard & tg).sum() / (hard | tg).sum())
        return L, iou

    def run(self, iters, stride, tau, lr_shape=0.08, lr_cam=1.0, w_s=40.0, w_d=40.0, w_0=0.02, w_cam=0.002, full_every=10,
            shape=True, cams=True, log_every=10):
        tb = self.tb; groups = []
        if shape:
            groups.append({'params': tb.params(SHAPE_CURVES), 'lr': lr_shape})
            groups.append({'params': tb.params(['x_tail', 'x_nose', 'wb']), 'lr': lr_shape})
            if self.use_disp: groups.append({'params': tb.params(['disp']), 'lr': lr_shape * self.disp_lr})
            if self.wheels: groups.append({'params': tb.params(['od_f', 'od_r', 'tr_f', 'tr_r']), 'lr': lr_shape * 0.5})
            groups.append({'params': tb.params(['crown', 'flare', 'lip']), 'lr': lr_shape * 0.3})
            groups.append({'params': tb.params(['p_cab']), 'lr': lr_shape * 0.1})
            groups.append({'params': tb.params(['cf', 'ysc']), 'lr': lr_shape * 0.004})
        if cams:
            groups.append({'params': self.z, 'lr': lr_cam * 0.05})
        if self.lm and self.w_lm > 0: groups.append({'params': [self.lm_X], 'lr': 0.3})
        opt = torch.optim.Adam(groups)
        hist = []; t0 = time.time()
        for it in range(iters):
            opt.zero_grad(); Lo = 0; ious = []
            tb.begin()
            for i in range(len(self.views)):
                L, iou = self.outline(i, stride, tau, full_every, it); Lo = Lo + self.w[i] * L; ious.append(iou)
            Lp = self.prior_shape(w_s, w_d, w_0) if shape else 0
            Lc = w_cam * self.prior_cam() if cams else 0
            loss = Lo + 1e-3 * Lp + Lc + (self.w_spec * self.prior_spec() if shape else 0)
            if self.lm and self.w_lm > 0:
                Lr, Ls = self.landmark_loss(); Llm = self.w_lm * (Lr + (Ls.mean() if shape else 0)); loss = loss + Llm
            loss.backward()
            opt.step()
            hist.append({'it': it, 'loss': float(loss), 'outline': float(Lo), 'iou_min': min(ious), 'iou_mean': float(np.mean(ious))})
            if it % log_every == 0 or it == iters - 1:
                self.log(f'it {it:4d} stride {stride} tau {tau:.2f} loss {float(loss):.4f} outline {float(Lo):.4f} '
                         f'IoU min {min(ious):.3f} mean {np.mean(ious):.3f} [{time.time() - t0:.0f}s] '
                         f'L {float(tb.p["x_nose"] - tb.p["x_tail"]):.1f} WB {float(tb.p["wb"]):.1f}'
                         + (f' landmarks reproj {float(Lr) ** 0.5 * self.lm_sig:.1f} px, off-surface {float(Ls.mean()) ** 0.5 * self.lm_ss:.2f} in' if self.lm and self.w_lm > 0 else ''))
        return hist, ious


def local_min(field, C, d, S, hit, n=9, span=0.08):
    """Local sweep (+-span m) round the previous minimum, then parabolic refinement."""
    with torch.no_grad():
        q = torch.linspace(-span, span, n, dtype=T)
        s = S[:, None] + q[None, :]
        P = (C[None, None, :] + s[..., None] * d[:, None, :]) / RD.IN
        f = field(P[..., 0], P[..., 1], P[..., 2]); j = f.argmin(1).clamp(1, n - 2)
        s3 = s.gather(1, j[:, None])[:, 0]; st = q[1] - q[0]
        f3 = f.gather(1, torch.stack([j - 1, j, j + 1], 1))
        den = f3[:, 0] - 2 * f3[:, 1] + f3[:, 2]
        off = torch.where(den > 1e-9, 0.5 * (f3[:, 0] - f3[:, 2]) / den, torch.zeros_like(den)).clamp(-1, 1)
        sr = s3 + off * st
        # the parabola can land worse than the best sample at a kink (smax / min of parts): keep the better one
        Pr = (C[None, :] + sr[:, None] * d) / RD.IN; fr = field(Pr[:, 0], Pr[:, 1], Pr[:, 2])
        return torch.where(hit, torch.where(fr <= f3[:, 1], sr, s3), S), hit     # rays that miss the box keep S = 0


def main():
    photo_dir, report, cut, out = sys.argv[1:5]; os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count())
    t0 = time.time(); log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    spec, _ = OW.merge(OW.load(None)); ws = OW.wheel_specs(spec)
    b0 = B2.Body2(crease=run4.CREASE, wheel_specs=ws)
    tb = TB.TBody(crease=run4.CREASE, wheel_specs=ws, ysc=b0.ysc)
    views = load_views(photo_dir, report, cut)
    F = Fit(views, tb, log=log)
    resume = os.environ.get('G7_RESUME')
    if resume:
        fj = json.load(open(resume))
        if 'tuck_c' not in fj['shape']: fj['shape']['tuck_c'] = [fj['shape']['tuck']] * len(fj['shape']['xk']); fj['shape']['tumble_c'] = [fj['shape']['tumble']] * len(fj['shape']['xk'])
        F.load(fj)
        if os.environ.get('G7_REFINE') and 'xk' not in fj['shape']: tb.refine_knots(); log(f'knots refined: {len(tb.xk)} + {len(tb.xc)} stations')
        F.reset_prior()
        F.use_disp = bool(os.environ.get('G7_DISP'))
        F.w = [w * float(os.environ.get('G7_WOUT', 1.0)) for w in F.w]     # outline weight against the priors
        F.w_spec = float(os.environ.get('G7_WSPEC', 0.0))
        if os.environ.get('G7_LM'):
            F.set_landmarks(json.load(open(os.environ['G7_LM']))); F.w_lm = float(os.environ.get('G7_WLM', 5.0))
            log('landmarks at start: ' + json.dumps(F.landmark_report()))
        F.l_sig = float(os.environ.get('G7_LSIG', 0.01)); F.use_k1 = bool(os.environ.get('G7_K1'))
        if os.environ.get('G7_WDISP'): F.w_disp = tuple(float(q) for q in os.environ['G7_WDISP'].split(','))
        plan = ([dict(iters=int(os.environ['G7_CAMLM']), stride=10, tau=0.6, shape=False, cams=True, lr_cam=4.0, w_cam=0.0005)]
                if os.environ.get('G7_CAMLM') else []) + [
                dict(iters=int(os.environ.get('G7_IT1', 120)), stride=10, tau=0.6),
                dict(iters=int(os.environ.get('G7_IT2', 100)), stride=7, tau=0.45),
                dict(iters=int(os.environ.get('G7_IT3', 50)), stride=5, tau=0.35, full_every=6)]
    else: plan = [dict(iters=40, stride=16, tau=1.0, shape=False, cams=True),          # cameras first on the G6 shape
            dict(iters=160, stride=12, tau=0.8),
            dict(iters=120, stride=8, tau=0.5),
            dict(iters=60, stride=6, tau=0.35, full_every=6)]
    if os.environ.get('G7_QUICK'): plan = [dict(p, iters=max(3, p['iters'] // 20)) for p in plan]
    H = []
    for st in plan:
        h, ious = F.run(**st); H += h
        json.dump({'shape': tb.values(), 'cams': dict(zip([v['file'] for v in views], F.cams())),
                   'cams0': {v['file']: v['prm0'].tolist() for v in views}, 'iou_last': dict(zip([v['file'] for v in views], ious)),
                   'crease': run4.CREASE, 'ysc0': b0.ysc, 'plan': plan, 'history': H,
                   'landmarks': F.landmark_report() if F.lm else None}, open(os.path.join(out, 'fit7.json'), 'w'), indent=1)
    log('done')


if __name__ == '__main__':
    main()
