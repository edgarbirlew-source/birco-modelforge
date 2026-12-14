"""Face feature detection on the front view of a character sheet (colour masks, no learned model).
Returns dict in H units from the body centre line: eyes (centre, iris diameter, pupil diameter, white extents), brows, mouth."""
import numpy as np, cv2
def detect(fr, Y, F):
    hsv = cv2.cvtColor(fr.rgb, cv2.COLOR_BGR2HSV); rgb = fr.rgb.astype(int)
    out = {}
    y0, y1 = fr.row(Y["eye_line"] + 0.035), fr.row(Y["eye_line"] - 0.035)
    res = {}
    for side in (-1, 1):
        xa, xb = fr.cx + (side * 0.012) * fr.H, fr.cx + (side * 0.095) * fr.H
        xa, xb = int(min(xa, xb)), int(max(xa, xb))
        box = (slice(y0, y1), slice(xa, xb))
        h, s, v = [hsv[:, :, k][box].astype(int) for k in range(3)]
        iris = ((h >= 3) & (h <= 22) & (s >= 110) & (v >= 55) & (v <= 190)).astype(np.uint8)
        iris = cv2.morphologyEx(iris, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(iris, 8)
        if n < 2: continue
        k = 1 + int(np.argmax(st[1:, 4])); area = st[k, 4]
        # iris fills a circle; use equivalent diameter of the filled component plus its hull
        comp = (lab == k).astype(np.uint8)
        cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); hull = cv2.convexHull(cnts[0])
        (cx_, cy_), rad = cv2.minEnclosingCircle(hull)
        cxp, cyp = xa + cx_, y0 + cy_
        yy0, xx0 = np.mgrid[0:v.shape[0], 0:v.shape[1]]
        incirc = ((xx0 - cx_) ** 2 + (yy0 - cy_) ** 2) < (0.8 * rad) ** 2
        dark = ((v < 75) & incirc).astype(np.uint8)
        pup = 2 * np.sqrt(max(dark.sum(), 1) / np.pi)
        white = ((v >= 205) & (s <= 55)).astype(np.uint8)
        # eye opening: white pixels within 2.2 radii of the iris
        yy, xx = np.mgrid[0:white.shape[0], 0:white.shape[1]]
        near = ((xx - cx_) ** 2 + (yy - cy_) ** 2) < (2.2 * rad) ** 2
        wm = (white > 0) & near
        ys_, xs_ = np.where(wm)
        res[side] = {"cx": (cxp - fr.cx) / fr.H, "cy": fr.frac_of_row(cyp), "iris_d": 2 * rad / fr.H, "pupil_d": pup / fr.H,
                     "white_x": ((xa + xs_.min() - fr.cx) / fr.H, (xa + xs_.max() - fr.cx) / fr.H) if len(xs_) else None,
                     "white_y": (fr.frac_of_row(y0 + ys_.max()), fr.frac_of_row(y0 + ys_.min())) if len(ys_) else None}
    out["eyes"] = res
    # brows: very dark brown pixels in a band above the eyes, per side, excluding hair (above hairline) by taking the component nearest the eye
    brows = {}
    by0, by1 = fr.row(Y["eye_line"] + 0.075), fr.row(Y["eye_line"] + 0.02)
    for side in (-1, 1):
        xa, xb = fr.cx + (side * 0.005) * fr.H, fr.cx + (side * 0.12) * fr.H
        xa, xb = int(min(xa, xb)), int(max(xa, xb))
        v = hsv[by0:by1, xa:xb, 2]; s = hsv[by0:by1, xa:xb, 1]
        m = ((v < 78) & (s > 40)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
        best = None
        for k in range(1, n):
            x_, y_, w_, h_, a_ = st[k]
            if w_ > 0.03 * fr.H and h_ < 0.05 * fr.H and a_ > 600:
                if best is None or (y_ + h_ / 2) > (st[best][1] + st[best][3] / 2): best = k   # lowest wide dark blob = the brow
        if best is not None:
            x_, y_, w_, h_, a_ = st[best]
            cols = np.where((lab == best).any(axis=0))[0]
            thick = np.median([(lab[:, c] == best).sum() for c in cols])
            ys = [np.where(lab[:, c] == best)[0].mean() for c in cols]
            brows[side] = {"x": ((xa + x_ - fr.cx) / fr.H, (xa + x_ + w_ - fr.cx) / fr.H), "y": fr.frac_of_row(by0 + float(np.where(lab == best)[0].mean())),
                           "thick": thick / fr.H, "arch": (max(ys) - min(ys)) / fr.H}
    out["brows"] = brows
    # mouth: soft red smile line, darkest pixel per column in the mouth band
    my0, my1 = fr.row(Y["mouth"] + 0.022), fr.row(Y["mouth"] - 0.012)
    xa, xb = int(fr.cx - 0.065 * fr.H), int(fr.cx + 0.065 * fr.H)
    sub = hsv[my0:my1, xa:xb]
    ys = np.full(sub.shape[1], -1.0)
    for c in range(sub.shape[1]):
        col = sub[:, c, 2].astype(int); k = int(np.argmin(col))
        if col[k] < 190 and sub[k, c, 1] > 85: ys[c] = k
    ok = ys >= 0
    if ok.sum() > 20:
        med = np.median(ys[ok]); ok &= np.abs(ys - med) < 0.014 * fr.H
        # longest contiguous run of ok columns (allow gaps of 3)
        best = (0, 0); s0 = None; gap = 0
        for c in range(len(ok)):
            if ok[c]:
                if s0 is None: s0 = c
                last = c; gap = 0
            elif s0 is not None:
                gap += 1
                if gap > 4:
                    if last - s0 > best[1] - best[0]: best = (s0, last)
                    s0 = None
        if s0 is not None and last - s0 > best[1] - best[0]: best = (s0, last)
        c0, c1 = best; yy = ys[c0:c1 + 1][ok[c0:c1 + 1]]
        out["mouth"] = {"x": ((xa + c0 - fr.cx) / fr.H, (xa + c1 - fr.cx) / fr.H), "y_mid": fr.frac_of_row(my0 + np.median(yy)),
                        "y_corner": fr.frac_of_row(my0 + np.mean(np.r_[yy[:6], yy[-6:]]))}
    return out
