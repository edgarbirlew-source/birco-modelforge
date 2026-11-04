"""Fit the F-350 front-end corrections to a real photograph's landmarks.

Parameters (metres or scale): hood_nose_drop_m, grille_top_dy_m, grille_bottom_dy_m, grille_hw_scale,
headlamp_outer_dx_m, headlamp_top_dy_m, headlamp_bottom_dy_m. Objective: mean landmark error in metres (camera re-solved
on the landmarks each time, focal from the outline fit) plus a small penalty on the size of each correction, so nothing
moves without evidence. One photo and hand-marked points: the result is an estimate and is recorded as such.
usage: python recon/fit_landmarks.py config.json fit.json landmarks.json out_config.json work_dir
"""
import json, sys, os, copy, contextlib, io
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loft_recon
from landmark_check import run as lcheck

KEYS = ['hood_nose_drop_m', 'grille_top_dy_m', 'grille_bottom_dy_m', 'grille_hw_scale', 'headlamp_outer_dx_m', 'headlamp_top_dy_m', 'headlamp_bottom_dy_m']
X0 = np.array([0, 0, 0, 1, 0, 0, 0], float)
STEP = np.array([0.06, 0.05, 0.05, 0.08, 0.05, 0.04, 0.04])
LO = np.array([-0.05, -0.10, -0.15, 0.85, -0.10, -0.10, -0.15]); HI = np.array([0.25, 0.20, 0.10, 1.35, 0.20, 0.15, 0.10])


def main(cfgp, fitp, lmp, outp, work):
    cfg0 = json.load(open(cfgp)); os.makedirs(work, exist_ok=True); hist = []
    def evaluate(x):
        x = np.clip(x, LO, HI); cfg = copy.deepcopy(cfg0)
        cfg['corrections'] = {'values': dict(zip(KEYS, map(float, x)))}
        with contextlib.redirect_stdout(io.StringIO()):
            loft_recon.run(cfg, work)
        R = lcheck(os.path.join(work, 'f350_loft_parts.glb'), fitp, lmp)['cameras']['landmarks']
        e = np.array([v['err_m'] for v in R['points'].values()])
        reg = 0.05 * np.abs((x - X0) / STEP).mean() * 0.01                    # 0.5 mm per step-size of change
        f = float(e.mean() + reg); hist.append({'x': x.round(4).tolist(), 'mean_err_m': round(float(e.mean()), 4), 'median_err_m': R['median_err_m'], 'max_err_m': R['max_err_m']})
        print(len(hist), np.round(x, 3).tolist(), 'mean %.3f median %.3f max %.3f' % (e.mean(), R['median_err_m'], R['max_err_m']), flush=True)
        return f
    simplex = np.vstack([X0] + [X0 + np.eye(len(X0))[i] * STEP[i] for i in range(len(X0))])
    r = minimize(evaluate, X0, method='Nelder-Mead', options={'initial_simplex': simplex, 'maxfev': 90, 'xatol': 0.004, 'fatol': 0.0005})
    best = min(hist, key=lambda h: h['mean_err_m']); x = np.array(best['x'])
    cfg = copy.deepcopy(cfg0)
    cfg['corrections'] = {'values': dict(zip(KEYS, map(float, x))),
        '_basis': 'fitted by recon/fit_landmarks.py to 13 hand-marked landmarks on the real owner photo 20241127 (one view, ~3 px marking uncertainty); estimated, not measured',
        'before': hist[0], 'after': best, 'evaluations': len(hist)}
    json.dump(cfg, open(outp, 'w'), indent=1)
    json.dump(hist, open(os.path.join(work, 'fit_history.json'), 'w'), indent=1)
    print('BEFORE', hist[0]); print('AFTER ', best)


if __name__ == '__main__':
    main(*sys.argv[1:6])
