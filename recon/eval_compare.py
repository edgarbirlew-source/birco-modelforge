"""Score reconstructions against the reference photos, the same way for every candidate.

Metric: silhouette IoU per view, after normalising both silhouettes to their bounding boxes (so it measures shape,
not framing). Front, rear and top also accept the mirrored match, because the sheet's handedness is unverified. Two reference variants: 'raw' (GrabCut mask as is, includes antenna/exhaust/shadow) and 'clean' (thin
structures opened away, holes filled, largest component). A high IoU is necessary, not sufficient: it says nothing
about surface quality inside the outline, so every score is shown next to renders.
usage: python recon/eval_compare.py config.json name=path.glb [name=path.glb ...]
"""
import json, sys, os
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(__file__))
from vehicle_recon import render_mask, norm_ref, iou_shape
from ref_masks import silhouette
from hull_recon import sil


def load_all(path):
    s = trimesh.load(path, force='scene')
    return trimesh.util.concatenate([g.copy().apply_transform(s.graph.get(n)[0]) for n in s.graph.nodes_geometry
                                     for g in [s.geometry[s.graph.get(n)[1]]] if not n.startswith('inner')])


def score(m, refs):
    out = {}
    for variant, fn in (('raw', lambda p: silhouette(p)[0]), ('clean', lambda p: sil(p)[0])):
        out[variant] = {}
        for v, p in refs.items():
            a = norm_ref(fn(p))[0]; b = render_mask(m, v)[0]
            s = iou_shape(a, b)
            # front/rear/top: the sheet's left-right handedness is not verified, so a mirrored match also counts
            if v in ('front', 'rear', 'top'): s = max(s, iou_shape(a, b[:, ::-1] if v != 'top' else b[::-1]))
            out[variant][v] = round(s, 4)
        out[variant]['mean'] = round(float(np.mean(list(out[variant].values()))), 4)
    return out


if __name__ == '__main__':
    cfg = json.load(open(sys.argv[1])); res = {}
    for a in sys.argv[2:]:
        n, p = a.split('=', 1); res[n] = score(load_all(p), cfg['refs'])
    print(json.dumps(res, indent=1))
