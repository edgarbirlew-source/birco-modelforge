import numpy as np, torch
import torch.nn.functional as Fnn
from ultralytics.models.sam import SAM2Predictor
class Sam:
    def __init__(s, weights):
        s.P = SAM2Predictor(overrides=dict(task='segment', mode='predict', model=weights, verbose=False, imgsz=1024))
    def masks(s, img_rgb, fid, stride=24, batch=48, score_min=0.80, stab_min=0.90):
        """Point-prompted 'segment everything' with prompts only on the model; returns list of (bool mask, score)."""
        P = s.P; bgr = img_rgb[..., ::-1].copy(); P.set_image(bgr); P.batch = [['img'], [bgr]]
        im = P.preprocess([bgr]); H, W = fid.shape
        ys, xs = np.mgrid[stride // 2:H:stride, stride // 2:W:stride]; on = fid[ys, xs] >= 0
        pts = np.stack([xs[on], ys[on]], 1).astype(np.float32); out = []
        with torch.no_grad():
            for i in range(0, len(pts), batch):
                p = pts[i:i + batch]
                m, sc = P.prompt_inference(im, points=p[:, None, :], labels=np.ones((len(p), 1)), multimask_output=True)[:2]
                # m: (n*3?, h, w) logits at input res; reshape per prompt
                m = m.reshape(len(p), -1, *m.shape[-2:]); sc = sc.reshape(len(p), -1)
                hi = (m > 1.0).float().flatten(2).sum(-1); lo = (m > -1.0).float().flatten(2).sum(-1); stab = hi / lo.clamp(min=1)
                for j in range(len(p)):
                    for k in range(m.shape[1]):
                        if sc[j, k] < score_min or stab[j, k] < stab_min: continue
                        out.append((m[j, k], float(sc[j, k])))
        # to image size (letterbox: top-left, scale = 1024/max(H,W))
        res = []; g = 1024 / max(H, W)
        for lg, scv in out:
            lg = lg[None, None]
            if lg.shape[-1] != 1024: lg = Fnn.interpolate(lg, (1024, 1024), mode='bilinear', align_corners=False)
            lg = lg[..., :round(H * g), :round(W * g)]
            mk = Fnn.interpolate(lg, (H, W), mode='bilinear', align_corners=False)[0, 0] > 0
            res.append((mk.numpy(), scv))
        return res
