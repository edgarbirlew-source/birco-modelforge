# Outline overlay of a new build against the game car it replaces: side, front and top silhouettes (ortho), game in red,
# new in blue, overlap in dark grey, with the IoU per view. usage: python3 outline.py NEW.glb GAME.glb out.png
import sys, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from engine.vehicle.glb import Model

PX = 120.0


def tris(path):
    m = Model(path); T = []
    for p in m.parts: T.append(p.V[p.F])
    return np.vstack(T)


def sil(T, ax, box):
    (u0, u1), (v0, v1) = box; W, H = int((u1 - u0) * PX), int((v1 - v0) * PX)
    im = Image.new('1', (W, H), 0); d = ImageDraw.Draw(im)
    P = T[:, :, ax]; px = (P[:, :, 0] - u0) * PX; py = (v1 - P[:, :, 1]) * PX
    for a, b in zip(px, py): d.polygon(list(zip(a, b)), fill=1)
    return np.array(im, bool)


def main(new, ref, out):
    A, B = tris(new), tris(ref)
    lo = np.minimum(A.reshape(-1, 3).min(0), B.reshape(-1, 3).min(0)) - 0.05
    hi = np.maximum(A.reshape(-1, 3).max(0), B.reshape(-1, 3).max(0)) + 0.05
    tiles, txt = [], []
    for name, ax in (('side', (1, 2)), ('front', (0, 2)), ('top', (0, 1))):
        box = ((lo[ax[0]], hi[ax[0]]), (lo[ax[1]], hi[ax[1]]))
        a, b = sil(A, ax, box), sil(B, ax, box)
        iou = (a & b).sum() / max((a | b).sum(), 1)
        im = np.full(a.shape + (3,), 255, np.uint8)
        im[b & ~a] = (220, 40, 40); im[a & ~b] = (40, 90, 230); im[a & b] = (120, 120, 120)
        tiles.append((name, iou, Image.fromarray(im))); txt.append('%s %.3f' % (name, iou))
    W = sum(t[2].width for t in tiles) + 20 * len(tiles); H = max(t[2].height for t in tiles) + 24
    S = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(S); x = 0
    for name, iou, im in tiles:
        d.text((x + 4, 4), '%s IoU %.3f  (red game only, blue new only)' % (name, iou), fill=(0, 0, 0)); S.paste(im, (x, 22)); x += im.width + 20
    S.save(out); print(' '.join(txt))


if __name__ == '__main__':
    main(*sys.argv[1:4])
