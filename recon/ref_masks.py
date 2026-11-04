"""Reference-image silhouettes for render-and-compare.
Each reference view (front/left/right/rear/top) is segmented from its studio background with OpenCV GrabCut,
initialised from the image minus a thin border (the subject fills the crop). Output: boolean mask, tight bbox."""
import cv2, numpy as np

import functools

@functools.lru_cache(maxsize=64)
def silhouette(path, iters=6):
    cv2.setRNGSeed(0)  # GrabCut's GMM init is random: fix it so scores are reproducible
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    h, w = img.shape[:2]
    m = 3
    mask = np.zeros((h, w), np.uint8)
    bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(img, mask, (m, m, w - 2 * m, h - 2 * m), bgd, fgd, iters, cv2.GC_INIT_WITH_RECT)
    fg = np.isin(mask, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    # keep the largest component, fill holes (windows/wheels reflect background colour)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    if n > 1:
        k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); fg = (lab == k).astype(np.uint8)
    ff = fg.copy(); pad = np.zeros((h + 2, w + 2), np.uint8); cv2.floodFill(ff, pad, (0, 0), 1)
    fg = fg | (1 - ff)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    ys, xs = np.nonzero(fg)
    return fg.astype(bool), (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1), img
