import numpy as np, sys
from r2c import *

COLLAR = [(87.6, 7.6, -4.2, 8.2), (88.3, 6.2, -4.4, 6.9), (88.3, 5.0, -3.4, 5.3), (87.4, 4.2, -1.8, 4.2), (86.4, 3.6, -0.8, 3.5)]
def build_parts(E):
    fr, sd = E.fr, E.sd
    parts = []
    # ---------- head (face + hair mass) ----------
    ys_h = np.arange(90.0, 125.01, 0.25)
    def lr(y):
        r = fr.runs(y / HC, 0.0004)
        return (r[0][0] * HC, r[-1][1] * HC) if r else (0.0, 0.0)
    L_raw = np.array([lr(y)[0] for y in ys_h]); R_raw = np.array([lr(y)[1] for y in ys_h])
    hw_raw = np.array([E.hw(y) for y in ys_h])
    env_L = smooth_env(ys_h, -L_raw, 0.6, 0.7); env_R = smooth_env(ys_h, R_raw, 0.6, 0.7)
    zb_raw = np.array([E.zext(y)[0] for y in ys_h]); zf_raw = np.array([E.zext(y)[1] for y in ys_h])
    env_hw = smooth_env(ys_h, hw_raw, 0.6, 0.7); env_zb = smooth_env(ys_h, -zb_raw, 0.25, 0.5); env_zf = smooth_env(ys_h, zf_raw, 0.5, 0.6)
    jaw = lerp_tab([(90.4, 0.0), (90.9, 4.6), (91.4, 7.77), (92.4, 8.63), (93.4, 9.31), (95.0, 10.3), (97.0, 10.9), (99.5, 11.2)])
    def head_a(y):
        if y <= 99.5: return jaw(y)[0]
        h = float(env_hw(y))
        if y < 105: w = (y - 99.5) / 5.5; return (1 - w) * 11.2 + w * max(h, 11.4)
        return h
    # nose bump from the side silhouette
    plane = lambda y: np.interp(y, [95.2, 102.2], [float(env_zf(95.2)), float(env_zf(102.2))]) if 95.2 <= y <= 102.2 else float(env_zf(y))
    def nose(y):
        if y < 95.2 or y > 102.2: return (0.0, 1.0)
        amp = max(0.0, float(env_zf(y)) - plane(y)); sg = 1.15 + 0.9 * np.clip((102.0 - y) / 5.0, 0, 1)
        return (amp, sg)
    rows = [90.4, 90.9, 91.4, 92.4, 93.4, 95, 96, 97, 98, 99, 100, 101.5, 103, 104.5, 106, 107.5, 109, 110.5, 112, 113.5, 115, 116.5, 118, 119.5, 120.8, 122, 123, 123.9, 124.5, 125.0]
    rings = []
    for y in rows:
        a = head_a(y)
        if y >= 105 and 0 < y < 124.99:
            l_, r_ = float(env_L(y)), float(env_R(y)); a = (l_ + r_) / 2; hcx = (r_ - l_) / 2
        else: hcx = 0.0
        if y >= 124.99 or y <= 90.41: a = 0.0; zb = zf = float(env_zf(min(max(y, 91), 124.5))) * 0 + (float(env_zf(124.0)) + -float(env_zb(124.0))) / 2 if y > 100 else None
        yy = min(max(y, 91.0), 124.6)
        zf = float(plane(yy)); zb = -float(env_zb(yy))
        if y < 99: zf = float(env_zf(yy)) if y < 95.2 else float(plane(yy))
        rings.append(dict(y=y, cx=hcx, cz=(zf + zb) / 2, a=a, b=(zf - zb) / 2))
    # poles: collapse radii
    for r in (rings[0], rings[-1]): r['a'] = 0.0; r['b'] = 0.0
    parts.append(Part('head', rings, 48, e=2.35)); parts[-1].nose = nose
    # ---------- ears ----------
    for sg in (1, -1):
        xs = [11.2, 12.3, 13.4, 14.3, 14.6]; sc = [0.55, 1.0, 1.0, 0.8, 0.0]
        r = []
        # ring axis is horizontal rings (y) in this builder, so build ear as stacked y rings of elliptical sections (x thickness, z depth)
        ys = [93.75, 94.8, 96.6, 98.6, 100.4, 101.25]; zc = -4.4; hz = [0.0, 2.6, 3.5, 3.5, 2.6, 0.0]
        for y, h in zip(ys, hz):
            # ear leans outward 18 deg: lower part sits further out than the top? painted ears flare out at the top
            xo = 11.4 + (y - 93.75) * 0.18
            r.append(dict(y=y, cx=sg * (xo + 0.6), cz=zc, a=min(2.4, h * 0.72), b=h))
        parts.append(Part('ear_l' if sg > 0 else 'ear_r', r, 14, e=2.0))
    # ---------- neck ----------
    nrows = [84.0, 86.5, 88.5, 90.4, 92.0]
    parts.append(Part('neck', [dict(y=y, cx=0, cz=-0.6, a=3.95, b=3.95) for y in nrows], 20, e=2.0))
    # ---------- torso (hoodie + hips) ----------
    thw = lerp_tab([(33.6, 0.0), (34.5, 13.0), (36, 14.0), (41, 13.7), (44, 13.0), (47, 12.4), (50, 11.9), (53, 11.7), (56, 11.7), (62, 11.4), (68, 11.2), (74, 10.9), (78, 10.9), (82, 11.5), (84.5, 11.6), (86, 11.0), (87.3, 8.5), (88.2, 5.0), (88.8, 0.0)])
    def tz(y):
        yy = min(max(y, 34.5), 87.0); zb, zf = E.zext(yy)
        if y <= 34.5: zb, zf = E.zext(34.5)
        return zb, zf
    trows = [33.6, 34.5, 36, 38.5, 41, 44, 47, 50, 53, 56, 59, 62, 65, 68, 71, 74, 77, 80, 82, 84, 86, 87.0]
    r = []
    zsm = smooth_env(np.arange(34, 88.01, 0.25), [E.zext(y)[1] for y in np.arange(34, 88.01, 0.25)], 0.25, 0.8)
    zbs = smooth_env(np.arange(34, 88.01, 0.25), [-E.zext(y)[0] for y in np.arange(34, 88.01, 0.25)], 0.25, 0.8)
    for y in trows:
        yy = min(max(y, 34.5), 87.6); zf, zb = float(zsm(yy)), -float(zbs(yy))
        a = thw(y)[0]
        if y <= 33.6: a = 0.0
        r.append(dict(y=y, cx=0, cz=(zf + zb) / 2, a=a, b=max((zf - zb) / 2 if a > 0 else 0.0, 0.0)))
    # collar: hood rim around the neck, then an inner wall running back down onto the neck (inward facing)
    for y, a, cz, b in COLLAR: r.append(dict(y=y, cx=0, cz=cz, a=a, b=b))
    parts.append(Part('torso', r, 40, e=2.3))
    # ---------- arms ----------
    A = [  # y, x_outer, a, z_c, b
        (37.8, 19.6, 0.0, 0.0, 0.0), (38.8, 20.0, 1.0, 0.0, 1.0), (41, 21.5, 2.1, 0.0, 2.3), (44, 22.5, 3.4, 0.0, 4.2), (47, 22.6, 3.4, -0.5, 4.2), (50, 22.0, 2.9, -1.0, 3.6), (53, 21.4, 2.4, -1.5, 2.8),
        (56, 21.0, 3.2, -2.4, 3.2), (59, 21.3, 4.0, -3.0, 3.9), (62, 22.1, 4.4, -3.6, 5.0), (65, 21.0, 4.4, -3.8, 5.2), (68, 20.4, 4.3, -3.4, 5.0), (71, 18.5, 4.1, -3.0, 4.8),
        (74, 17.3, 3.9, -2.6, 4.6), (77, 16.0, 3.7, -2.3, 4.4), (80, 14.4, 3.2, -1.8, 4.0), (82, 13.0, 2.0, -1.5, 3.0), (83, 12.0, 0.0, -1.5, 0.0)]
    for sg in (1, -1):
        r = [dict(y=y, cx=sg * (xo - a), cz=zc, a=a, b=b) for y, xo, a, zc, b in A]
        parts.append(Part('arm_l' if sg > 0 else 'arm_r', r, 18, e=2.0))
    # ---------- legs (sock / shin / shorts) ----------
    def leg_row(y):
        rr = [(a, b) for a, b in E.runs_x(y) if a > 0 and b > 0]
        x0, x1 = rr[-1]
        zb, zf = E.zext(y)
        return (x0 + x1) / 2, (x1 - x0) / 2, (zb + zf) / 2, (zf - zb) / 2
    for sg in (1, -1):
        r = []
        for y in [43, 40, 37, 34.5, 32.5, 31, 30, 28, 26, 24, 22, 20, 18, 16, 14, 12.5, 11.0]:
            if y > 34.5: c, a, zc, b = 7.6, 6.5, -0.1, 8.0
            elif y >= 31: c, a, zc, b = leg_row(y)
            else: c, a, zc, b = leg_row(y)
            if y >= 34.5: c, a = 7.6, 6.7
            r.append(dict(y=y, cx=sg * c, cz=zc, a=a, b=b))
        parts.append(Part('leg_l' if sg > 0 else 'leg_r', r, 20, e=2.1))
    # ---------- shoes: rotated outward by THETA (toe out) ----------
    TH = np.radians(17.0); cT, sT = np.cos(TH), np.sin(TH); M = np.array([[cT, sT], [sT, cT]])
    for sg in (1, -1):
        r = []
        rows = [0.0, 0.0, 0.6, 1.6, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5, 11.9]
        for j, y in enumerate(rows):
            yy = max(y, 0.8); rr = [(a, b) for a, b in E.runs_x(min(yy, 11.0)) if a > 0 and b > 0]
            x0, x1 = rr[-1]; zb, zf = E.zext(min(yy, 11.0))
            Hz, Hx = (zf - zb) / 2, (x1 - x0) / 2
            a2, b2 = np.linalg.solve(np.array([[sT ** 2, cT ** 2], [cT ** 2, sT ** 2]]), np.array([Hz ** 2, Hx ** 2]))
            L = 2 * np.sqrt(max(b2, 1.0)); W = 2 * np.sqrt(max(a2, 1.0))
            if y > 6.5: W = min(W, 10.5)
            k = 0.82 if j == 0 else 1.0
            cxs = (x0 + x1) / 2; czs = (zf + zb) / 2
            r.append(dict(y=y, cx=sg * cxs, cz=czs, a=W / 2 * k, b=L / 2 * k, rot=sg * TH))
        r[0] = dict(r[0], a=0.0, b=0.0)
        parts.append(Part('shoe_l' if sg > 0 else 'shoe_r', r, 28, e=2.15))
    return parts
