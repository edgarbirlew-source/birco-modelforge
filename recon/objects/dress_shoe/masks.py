"""Silhouette masks for the dress shoe (ISNet, same helper as the mug test). Work res 750x1000 (portrait)."""
import os, sys, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'mug_wifey'))
import masks as mk
mk.S = 0.5
os.environ.setdefault('ISNET', os.path.join(HERE, '../../../.cache/isnet-general-use.onnx'))
W, H = 750, 1000
BOX = {  # loose box around the shoe incl. laces, 1500x2000 photo coords
    's01_side_toe_right': (175, 650, 1325, 1150),
    's02_top_toe_right': (100, 800, 1275, 1175),
    's03_front_low': (500, 550, 1075, 1475),
    's04_side_toe_left': (100, 575, 1375, 1125),
    's05_top_toe_left': (25, 625, 1325, 1225),
    's06_rear': (525, 575, 1025, 1475),
    's07_lying_outer_up': (75, 725, 1275, 1200),
    's08_sole_up': (75, 825, 1225, 1300),
    's09_lying_inner_up': (150, 675, 1300, 1200),
    's10_sole_oblique': (50, 700, 1325, 1100),
}
def soft(img, box, pad=0.15):
    """ISNet probability map (0..1) on the padded box, full image size."""
    if mk._SESS is None: mk.isnet_mask(img, box, pad)
    h, w = img.shape[:2]; x0, y0, x1, y1 = [v * mk.S for v in box]; px, py = (x1 - x0) * pad, (y1 - y0) * pad
    X0, Y0, X1, Y1 = int(max(0, x0 - px)), int(max(0, y0 - py)), int(min(w, x1 + px)), int(min(h, y1 + py))
    inp = cv2.resize(cv2.cvtColor(img[Y0:Y1, X0:X1], cv2.COLOR_BGR2RGB), (1024, 1024)).astype(np.float32) / 255.0
    pred = mk._SESS.run(None, {mk._SESS.get_inputs()[0].name: ((inp - 0.5).transpose(2, 0, 1)[None])})[0][0, 0]
    pred = (pred - pred.min()) / (pred.max() - pred.min() + 1e-9)
    out = np.zeros((h, w), np.float32); out[Y0:Y1, X0:X1] = cv2.resize(pred, (X1 - X0, Y1 - Y0)); return out


def clean(m):
    """Largest blob, holes filled, small notches closed (black leather on a black lid leaves gaps; a shoe's outline
    has no through-holes)."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1: m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    ff = m.copy(); cv2.floodFill(ff, None, (0, 0), 255); m = m | (255 - ff)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))


THRESH = {'s01_side_toe_right': 0.15, 's10_sole_oblique': 0.3}   # matte black quarters on the black lid score low
DEFAULT_T = 0.5

if __name__ == '__main__':
    os.makedirs(f'{HERE}/work/masks', exist_ok=True)
    tiles = []
    for n, box in BOX.items():
        img = cv2.resize(cv2.imread(f'{HERE}/photos/{n}.jpg'), (W, H), interpolation=cv2.INTER_AREA)
        p = soft(img, box); x0, y0, x1, y1 = [int(v * mk.S) for v in box]; lim = np.zeros_like(p); lim[max(0, y0 - 15):y1 + 15, max(0, x0 - 15):x1 + 15] = 1
        m = clean(((p * lim > THRESH.get(n, DEFAULT_T)) * 255).astype(np.uint8))
        cv2.imwrite(f'{HERE}/work/masks/{n}.png', m)
        vis = cv2.convertScaleAbs(img, alpha=1.6); cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); cv2.drawContours(vis, cs, -1, (0, 0, 255), 2)
        x0, y0, x1, y1 = [int(v * 0.5) for v in box]; cv2.rectangle(vis, (x0, y0), (x1, y1), (0, 255, 255), 1)
        tiles.append(cv2.resize(vis[200:850], (375, 325))); print(n, int((m > 0).sum()))
    cv2.imwrite(f'{HERE}/work/masks/_check.jpg', np.vstack([np.hstack(tiles[:5]), np.hstack(tiles[5:])]))
