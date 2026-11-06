"""Photo cameras and vehicle masks for the GT40 body build.

Cameras come from the full 8-angle run (PR #51, report.json): each photo's solved parameters are turned back into
K, R, t with recon.photoset.pose.camera, so the body is built in the same vehicle frame the cameras were solved in
(x forward, y left, z up, ground z = 0, origin midway between the axles; wheels at x = +-WB/2).
Masks: YOLOv8x-seg subject masks (recon.photoset.segment), cached as PNG next to the photos.
"""
import os, json, glob
import numpy as np, cv2
from recon.photoset import pose

IN = 0.0254
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = json.load(open(os.path.join(REPO, 'fixtures/gt40/accepted_dimensions.json')))
AZ_NAME = {'01': '01 front', '02': '02 front-left', '03': '03 left', '04': '04 rear-left', '05': '05 rear',
           '06': '06 rear-right', '07': '07 right', '08': '08 front-right'}


def spec_m():
    a = SPEC['accepted']
    return dict(L=a['length']['value_in'] * IN, W=a['width']['value_in'] * IN, H=a['height']['value_in'] * IN,
                WB=a['wheelbase']['value_in'] * IN)


def load(photo_dir, report_path, mask_dir=None, need_masks=True):
    rep = json.load(open(report_path)); views = []
    mask_dir = mask_dir or os.path.join(photo_dir, '_masks')
    for c in rep['cameras']:
        path = os.path.join(photo_dir, c['file']); img = cv2.imread(path); h, w = img.shape[:2]
        K, R, t, C = pose.camera(np.array(c['params']), (w, h))
        v = dict(file=c['file'], pos=c['pos'], path=path, size=(w, h), K=K, R=R, t=t, C=C,
                 confidence=c['confidence'], wheel_identity=c['wheel_identity'])
        if need_masks:
            mp = os.path.join(mask_dir, c['file'])
            if not os.path.exists(mp):
                from recon.photoset import segment
                os.makedirs(mask_dir, exist_ok=True); sg = segment.segment(path)
                cv2.imwrite(mp, sg['mask'].astype(np.uint8) * 255)
            v['mask'] = cv2.imread(mp, 0) > 127
        views.append(v)
    return views


def primary(views):
    """First photo of each position (01, 02, ... 08), the one shown in the side-by-side sheet."""
    by = {}
    for v in sorted(views, key=lambda v: v['file']): by.setdefault(v['pos'], v)
    return [by[k] for k in sorted(by)]
