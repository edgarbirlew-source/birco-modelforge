"""MF-KATHY2d test (synthetic, no renderings): a box seen by six orthographic cameras, each rendering one flat colour.
Every face must take its colour from the camera that faces it, and the GLB must carry a texture atlas."""
import os, sys, io
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import trimesh
from recon.kathy.bake import bake, TILE_ORDER

CAMS = {'01_front': ([0, 0, 1], [-1, 0, 0], [0, 1, 0]), '02_rear': ([0, 0, -1], [1, 0, 0], [0, 1, 0]),
        '03_left': ([1, 0, 0], [0, 0, 1], [0, 1, 0]), '04_right': ([-1, 0, 0], [0, 0, -1], [0, 1, 0]),
        '05_top': ([0, -1, 0], [0, 0, 1], [1, 0, 0]), '06_underside': ([0, 1, 0], [0, 0, 1], [-1, 0, 0])}
COL = {s: (40 * (i + 1), 255 - 40 * i, 30 * i) for i, s in enumerate(TILE_ORDER)}
S, W, H = 40.0, 200, 160


def projector(slot, v, derived):
    r = np.array(v['camera']['image_right'], float)
    up = np.array(v['camera']['image_up'], float)
    return lambda P: (W / 2 + S * (P @ r), H / 2 - S * (P @ up))


def main():
    box = trimesh.creation.box(extents=[2.0, 1.5, 3.0]).subdivide().subdivide()
    views, ims, masks = {}, {}, {}
    for s, (d, r, up) in CAMS.items():
        views[s] = {'camera': {'look_dir': d, 'image_right': r, 'image_up': up}}
        u, v = projector(s, views[s], {})(box.vertices)
        m = np.zeros((H, W), bool)
        m[int(v.min()):int(np.ceil(v.max())) + 1, int(u.min()):int(np.ceil(u.max())) + 1] = True
        im = np.full((H, W, 3), 200, np.uint8)
        im[m] = COL[s]
        ims[s], masks[s] = im, m
    parts, atlas, rep = bake({'body': box}, views, ims, masks, {}, projector)
    body = parts['body']
    tex = np.asarray(body.visual.material.baseColorTexture.convert('RGB'))[..., ::-1]
    uv = body.visual.uv.reshape(-1, 3, 2).mean(1)
    px = tex[np.clip(((1 - uv[:, 1]) * tex.shape[0]).astype(int), 0, tex.shape[0] - 1),
             np.clip((uv[:, 0] * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)]
    n = box.face_normals
    bad = 0
    for s, (d, _, _) in CAMS.items():
        facing = (n @ np.array(d, float)) < -0.9
        bad += int((np.abs(px[facing].astype(int) - np.array(COL[s])).max(1) > 2).sum())
    assert bad == 0, 'faces with the wrong colour: %d' % bad
    assert rep['faces_unseen_filled'] == 0, rep
    buf = io.BytesIO(trimesh.Scene(parts).export(file_type='glb'))
    back = trimesh.load(buf, file_type='glb')
    g = list(back.geometry.values())[0]
    assert g.visual.uv is not None and g.visual.material.baseColorTexture is not None
    for s, h in rep['holdout'].items():
        assert h['px'] > 0, s
    print('kathy_bake_test OK: %d faces, every face coloured by the camera facing it, GLB has a texture atlas'
          % rep['faces'])


if __name__ == '__main__':
    main()
