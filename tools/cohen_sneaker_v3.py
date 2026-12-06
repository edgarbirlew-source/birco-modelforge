"""Cohen v3 round 11 (issue #663): clean modelled sneakers in place of the scanned shoes.
Reviewers (rounds 8-10): "slipper-like blobs", "loaf shapes without collars, tongues, laces or sole definition", "lace panel a
crumpled smear", flakes at the tongue. Each shoe is lofted along its own footprint (taken from the old sole, so it stands
where his feet are): a flat cupsole with a raised rim, an upper with a toe box, an open collar for the sock, a tongue, a lace
panel with laces, a heel tab and a side stripe. Colours are painted on a regular grid, so every line is crisp."""
import os
import numpy as np


def env(k, d): return os.environ.get(k, d)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lin(c): c = np.asarray(c, float) / 255; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _grid_faces(nu, nv, closed_v):
    F = []
    for i in range(nu - 1):
        for j in range(nv if closed_v else nv - 1):
            a = i * nv + j; b = i * nv + (j + 1) % nv; c = (i + 1) * nv + (j + 1) % nv; d = (i + 1) * nv + j
            F += [[a, d, c], [a, c, b]]
    return np.array(F, np.int64)


def build(sole_pts, upper_pts, ankle=None):
    """sole_pts, upper_pts: old shoe points of ONE foot. Returns (upper P, F, C), (sole P, F, C)."""
    xz = sole_pts[:, [0, 2]]; mu = xz.mean(0); U, S, Vt = np.linalg.svd(xz - mu, full_matrices=False)
    fwd = Vt[0] if Vt[0][1] > 0 else -Vt[0]; side = np.array([fwd[1], -fwd[0]])
    s_ = (xz - mu) @ fwd; w_ = (xz - mu) @ side
    s0, s1 = s_.min(), s_.max()
    if ankle is not None:   # round 12: the heel reaches behind his ankle, so the sock goes into the shoe, not behind it
        sa = (np.asarray(ankle)[[0, 2]] - mu) @ fwd; s0 = min(s0, sa - float(env('SNK_HEEL_BACK', '0.05')))
    L = s1 - s0
    nb = 24; edges = np.linspace(s_.min(), s1, nb + 1); cen = 0.5 * (edges[1:] + edges[:-1])
    wl = np.array([np.percentile(-w_[(s_ >= a) & (s_ <= b)], 97) if ((s_ >= a) & (s_ <= b)).sum() > 3 else np.nan for a, b in zip(edges[:-1], edges[1:])])
    wr = np.array([np.percentile(w_[(s_ >= a) & (s_ <= b)], 97) if ((s_ >= a) & (s_ <= b)).sum() > 3 else np.nan for a, b in zip(edges[:-1], edges[1:])])
    ok = ~np.isnan(wl) & ~np.isnan(wr)
    us = (upper_pts[:, [0, 2]] - mu) @ fwd
    ht = np.array([upper_pts[(us >= a) & (us <= b), 1].max() if ((us >= a) & (us <= b)).any() else np.nan for a, b in zip(edges[:-1], edges[1:])])
    okh = ~np.isnan(ht)
    ybot = sole_pts[:, 1].min(); SOLE = float(env('SNK_SOLE', '0.024'))
    ytop_sole = ybot + SOLE
    def W(t, sgn):   # half width at fraction t (0 heel, 1 toe), the toe and heel rounded
        s = s0 + t * L; base = np.interp(s, cen[ok], (wl if sgn < 0 else wr)[ok])
        return base * np.clip(1 - ((2 * t - 1) ** 4), 0.05, 1) ** 0.5 * float(env('SNK_W', '1.0'))
    def H(t):        # upper height above the sole: heel collar, instep, toe box
        prof = np.interp(t, [0, 0.12, 0.35, 0.55, 0.75, 0.9, 1.0], [0.078, 0.084, 0.082, 0.072, 0.052, 0.034, 0.012])
        return prof * float(env('SNK_H', '1.0'))
    def P3(s, w, y): return np.c_[mu[0] + fwd[0] * s + side[0] * w, y, mu[1] + fwd[1] * s + side[1] * w]
    # ---- sole: a flat bottom, rounded sides, a raised rim ----
    nu, nv = 48, 32
    t = (1 - np.cos(np.linspace(0, np.pi, nu))) / 2
    th = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    rows = []
    for ti in t:
        wl_, wr_ = W(ti, -1) + 0.003, W(ti, 1) + 0.003; spring = 0.012 * sstep(0.8, 1.0, ti)
        rr = []
        for a in th:   # cross-section: a rounded rectangle, a = 0 outer side, pi/2 top, pi inner side, 3pi/2 bottom
            ca, sa = np.cos(a), np.sin(a); ex = 6
            r = 1 / (abs(ca) ** ex + abs(sa) ** ex) ** (1 / ex)
            x = r * ca * (wr_ if ca >= 0 else wl_); y = ybot + spring + SOLE * 0.5 * (1 + r * sa)
            rr.append([x, y])
        rows.append(np.array(rr))
    Ps = np.vstack([P3(s0 + ti * L * 1.0 + (-0.004 if ti == 0 else 0.004 if ti == 1 else 0), r[:, 0], r[:, 1]) for ti, r in zip(t, rows)])
    Fs = _grid_faces(nu, nv, True)
    # caps at heel and toe
    capF = []
    for row, flip in ((0, True), (nu - 1, False)):
        c = len(Ps); Ps = np.vstack([Ps, Ps[row * nv:(row + 1) * nv].mean(0, keepdims=True)])
        for j in range(nv):
            a, b = row * nv + j, row * nv + (j + 1) % nv
            capF.append([c, b, a] if flip else [c, a, b])
    Fs = np.vstack([Fs, np.array(capF)])
    sv = np.r_[np.repeat(np.sin(th)[None], nu, 0).ravel(), [0, 0]]
    Cs = np.tile(lin([238, 238, 234]), (len(Ps), 1))
    Cs[np.abs(sv) < 0.35] = lin([222, 222, 218])   # the sole's side wall
    Cs[sv < -0.6] = lin([120, 120, 124])           # tread
    rowi = np.r_[np.repeat(np.arange(nu), nv), [0, nu - 1]]
    band = (np.abs(sv) < 0.12) & (rowi > 2) & (rowi < nu - 3)
    Cs[band] = lin([196, 40, 48])                  # a thin red line round the sole
    # ---- upper: lofted rings, open at the collar ----
    nu2, nv2 = 60, 44
    t2 = np.linspace(0, 1, nu2) ** 1.0
    phi = np.linspace(0, np.pi, nv2)   # 0 outer side at the sole, pi/2 top, pi inner side at the sole
    PU = []; TT = []; PH = []
    for ti in t2:
        wl_, wr_ = W(ti, -1), W(ti, 1); h = H(ti); spring = 0.012 * sstep(0.8, 1.0, ti)
        tip = np.clip(1 - ((2 * ti - 1) ** 6), 0.05, 1) ** 0.5
        for p in phi:
            cp, sp_ = np.cos(p), np.sin(p); ex = 3.0
            r = 1 / (abs(cp) ** ex + abs(sp_) ** ex) ** (1 / ex)
            x = r * cp * (wr_ if cp >= 0 else wl_) * (0.97 + 0.03 * tip)
            y = ytop_sole - 0.003 + spring + h * r * sp_ * tip
            PU.append(P3(s0 + ti * L, np.array([x]), np.array([y]))[0]); TT.append(ti); PH.append(p)
    PU = np.array(PU); TT = np.array(TT); PH = np.array(PH)
    FU = _grid_faces(nu2, nv2, False)
    # the collar opening (for the sock) behind the tongue: drop faces at the top of the rear part
    top = np.abs(PH - np.pi / 2) < float(env('SNK_OPEN_W', '0.62'))
    opening = (TT > 0.10) & (TT < float(env('SNK_OPEN_T', '0.0'))) & top
    FU = FU[~opening[FU].all(1) & ~(opening[FU].sum(1) >= 2)]
    # heel and toe end caps (closed shoe)
    capU = []
    for row, flip in ((0, True), (nu2 - 1, False)):
        c = len(PU); PU = np.vstack([PU, PU[row * nv2:(row + 1) * nv2].mean(0, keepdims=True)]); TT = np.r_[TT, row / (nu2 - 1)]; PH = np.r_[PH, np.pi / 2]
        for j in range(nv2 - 1):
            a, b = row * nv2 + j, row * nv2 + j + 1
            capU.append([c, b, a] if flip else [c, a, b])
    FU = np.vstack([FU, np.array(capU)])
    # ---- paint ----
    WH = lin([244, 244, 240]); GREY = lin([168, 170, 176]); RED = lin([168, 26, 36]); DARK = lin([46, 46, 50]); LACE = lin([250, 250, 250])
    C = np.tile(WH, (len(PU), 1))
    q = np.abs(PH - np.pi / 2)   # 0 on top, pi/2 at the sole
    tongue = (TT >= 0.44) & (TT <= 0.80) & (q < 0.40)
    C[tongue] = GREY
    for k in range(int(env('SNK_LACES', '6'))):
        tk = 0.48 + k * 0.052
        C[tongue & (np.abs(TT - tk) < 0.010)] = LACE
    C[(TT < 0.07) & (q < 1.05)] = RED                                  # heel tab
    collar_edge = (TT > 0.08) & (TT < 0.50) & (np.abs(q - float(env('SNK_OPEN_W', '0.62'))) < 0.07)
    C[collar_edge] = DARK                                                # collar lining edge
    stripe = (q > 1.02) & (q < 1.16) & (TT > 0.12) & (TT < 0.70)
    C[stripe] = RED                                                      # side stripe (plain, no brand)
    C[(TT > 0.86) & (q > 1.25)] = lin([226, 226, 222])                  # toe bumper
    return (PU, FU, C), (Ps, Fs, Cs)
