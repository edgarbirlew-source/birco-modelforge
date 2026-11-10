"""Silhouette masks for the teacup candy bucket (ISNet, same helper as the mug test). Work res 1000x750."""
import os, sys, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'mug_wifey'))
import masks as mk
mk.S = 0.5
os.environ.setdefault('ISNET', os.path.join(HERE, '../../../.cache/isnet-general-use.onnx'))
BOX = {  # loose box incl. handle, 2000x1500 photo coords
    't1_face_front': (470, 80, 1240, 1280),
    't2_eye_side': (750, 200, 1320, 1110),
    't3_back': (470, 165, 1275, 1210),
    't4_back_low': (770, 0, 1500, 1140),
    't5_face_left': (690, 50, 1440, 1290),
}
if __name__ == '__main__':
    os.makedirs(f'{HERE}/work/masks', exist_ok=True)
    tiles = []
    for n, box in BOX.items():
        img = cv2.resize(cv2.imread(f'{HERE}/photos/{n}.jpg'), (1000, 750), interpolation=cv2.INTER_AREA)
        m = mk.isnet_mask(img, box, pad=0.15)
        cv2.imwrite(f'{HERE}/work/masks/{n}.png', m)
        vis = img.copy(); cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); cv2.drawContours(vis, cs, -1, (0, 0, 255), 2)
        tiles.append(cv2.resize(vis, (500, 375))); print(n, int((m > 0).sum()))
    cv2.imwrite(f'{HERE}/work/masks/_check.jpg', np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:] + [tiles[0] * 0])]))
