"""Where did a change in results come from: the MODEL, the CAMERA estimates, or the photo MASKS (cut-outs)?

A per-photo score (outline overlap) depends on three inputs: the model, that photo's solved camera, and that photo's
cut-out. Between two runs any of them can move. This tool separates them.

1. Photo-free split (always possible, needs only the two GLBs and the two cameras.json files):
     model effect  = outline change from swapping the model while holding the camera fixed
                     (1 - IoU(sil(model A, cam), sil(model B, cam)), averaged over cam A and cam B)
     camera effect = outline change from swapping the camera while holding the model fixed
                     (1 - IoU(sil(model, cam A), sil(model, cam B)), averaged over model A and model B)
     camera drift  = how far fixed reference points (wheel centres, body extremes) move in the photo between cam A and B, px
   Masks are compared by hash when the run recorded a mask manifest (engine.trust.manifest); if neither model nor camera
   moved the outline but the score changed, the change is from the masks (or the scoring code).
2. Exact split (when the masks are on disk): Shapley values of the score over the 8 combinations of {model, camera, mask}
   from A and B, so model + camera + mask = score B - score A exactly (`shapley3`).

    python -m engine.trust.attribution RUN_A_DIR RUN_B_DIR [OUT.json]
RUN_DIR holds *_lod0.glb, cameras.json and a gates file with per-photo overlap (gates.json or *_gates.json).
"""
import os, sys, json, glob, itertools, math
import numpy as np, trimesh
from . import camera as C

MOVED = 0.002      # 0.2 % of the outline area: below this an input is treated as not having moved the outline
IN = 0.0254


def load_glb_inches(path, skip=()):
    """GLB (glTF frame: metres, +Y up, +Z car right) -> one mesh in the recon frame (inches, x nose, y left, z up)."""
    sc = trimesh.load(path, force='scene'); Vs, Fs, o = [], [], 0
    for node in sc.graph.nodes_geometry:
        T, gname = sc.graph[node]
        if any(node.startswith(s) or gname.startswith(s) for s in skip): continue
        g = sc.geometry[gname]; V = trimesh.transformations.transform_points(g.vertices, T)
        Vs.append(V); Fs.append(np.asarray(g.faces) + o); o += len(V)
    V = np.concatenate(Vs) / IN
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1), np.concatenate(Fs)


def ref_points(V):
    """Fixed points used to express camera drift in pixels: the 8 corners of the body box and its centre."""
    lo, hi = V.min(0), V.max(0)
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])] + [(lo + hi) / 2])


def run_files(d):
    glbs = sorted(glob.glob(os.path.join(d, '*_lod0.glb'))) or sorted(glob.glob(os.path.join(d, '*.glb')))
    gates = [p for p in [os.path.join(d, 'gates.json')] if os.path.exists(p)] or sorted(glob.glob(os.path.join(d, '*gates*.json')))
    man = os.path.join(d, 'manifest.json')
    return dict(glb=glbs[0], cameras=os.path.join(d, 'cameras.json'), gates=gates[0] if gates else None,
                manifest=man if os.path.exists(man) else None)


def scores(gates_path):
    if not gates_path: return {}
    g = json.load(open(gates_path)); return {r['photo']: r['overlap'] for r in g.get('contour', [])}


def mask_hashes(manifest_path):
    if not manifest_path: return None
    return json.load(open(manifest_path)).get('masks')


def verdict(model_e, cam_e, mask_changed, d_score):
    parts = {'model': model_e, 'camera estimate': cam_e}
    big = {k: v for k, v in parts.items() if v >= MOVED}
    if mask_changed is True: big['photo mask'] = None
    if not big:
        if d_score is not None and abs(d_score) >= MOVED:
            return 'photo mask (or scoring) - model and camera did not move the outline' if mask_changed is not False else 'scoring change - inputs unchanged'
        return 'no change'
    num = {k: v for k, v in big.items() if v is not None}
    lead = max(num, key=num.get) if num else 'photo mask'
    rest = [k for k in big if k != lead]
    return lead + (f' (also {", ".join(rest)})' if rest else '')


def compare(dirA, dirB, skip=('plate_', 'addon_')):
    A, B = run_files(dirA), run_files(dirB)
    VA, FA = load_glb_inches(A['glb'], skip); VB, FB = load_glb_inches(B['glb'], skip)
    camsA, rolesA = C.load_cameras(A['cameras']); camsB, rolesB = C.load_cameras(B['cameras'])
    sA, sB = scores(A['gates']), scores(B['gates']); mA, mB = mask_hashes(A['manifest']), mask_hashes(B['manifest'])
    P = ref_points(VA); rows = []
    for n in sorted(set(camsA) & set(camsB)):
        cA, cB = camsA[n], camsB[n]
        (aa, ba, ab, bb), _ = C.silhouettes([VA, VB, VA, VB], [FA, FB, FA, FB], [cA, cA, cB, cB])
        model_e = 0.5 * ((1 - C.iou(aa, ba)) + (1 - C.iou(ab, bb)))
        cam_e = 0.5 * ((1 - C.iou(aa, ab)) + (1 - C.iou(ba, bb)))
        drift = C.reproject_px(P, cA, cB)
        mc = None if (mA is None or mB is None) else (mA.get(n) != mB.get(n))
        d = None if (n not in sA or n not in sB) else round(sB[n] - sA[n], 4)
        rows.append(dict(photo=n, role=rolesB.get(n), score_a=sA.get(n), score_b=sB.get(n), score_change=d,
                         model_effect=round(model_e, 4), camera_effect=round(cam_e, 4),
                         camera_drift_px_median=round(float(np.median(drift)), 1), camera_drift_px_max=round(float(drift.max()), 1),
                         mask_changed='unrecorded' if mc is None else mc, cause=verdict(model_e, cam_e, mc, d)))
    tally = {}
    for r in rows: tally[r['cause'].split(' (')[0]] = tally.get(r['cause'].split(' (')[0], 0) + 1
    return dict(run_a=os.path.relpath(dirA), run_b=os.path.relpath(dirB), model_a=os.path.basename(A['glb']), model_b=os.path.basename(B['glb']),
                rule=f'an input "moved" the result when swapping it alone changes the outline by >= {MOVED:.1%} of its area',
                masks='compared by hash from manifest.json' if (mA and mB) else 'unrecorded for this pair: masks have no hashes in these runs (record them with engine.trust.manifest)',
                photos=rows, lead_cause_count=tally)


def shapley3(score):
    """score(m, c, k) for m, c, k in {0, 1} (0 = run A's model/camera/mask, 1 = run B's). Returns the exact Shapley split
    {model, camera, mask} that sums to score(1,1,1) - score(0,0,0)."""
    names = ('model', 'camera', 'mask'); out = {}
    for i, nm in enumerate(names):
        others = [j for j in range(3) if j != i]; tot = 0.0
        for sub in itertools.product((0, 1), repeat=2):
            k = sum(sub); w = math.factorial(k) * math.factorial(3 - k - 1) / math.factorial(3)
            x = [0, 0, 0]
            for j, b in zip(others, sub): x[j] = b
            x1 = list(x); x1[i] = 1
            tot += w * (score(*x1) - score(*x))
        out[nm] = tot
    return out


if __name__ == '__main__':
    r = compare(sys.argv[1], sys.argv[2])
    s = json.dumps(r, indent=1)
    if len(sys.argv) > 3: open(sys.argv[3], 'w').write(s)
    print(s)
