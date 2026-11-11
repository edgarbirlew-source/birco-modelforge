# Even out lighting on the slide's own material: the slide is one pink foam, so shade/tint differences between its sides
# come from the room light. Pixels close to the material colour are pulled part way to it; the charm, vents and dirt
# (far from the material colour) keep their photo colour. Strength is recorded.
import numpy as np, cv2, sys, json
W, KL, KAB = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
z = dict(np.load(W + '/mesh_v6.npz')); C = np.clip(z['C'], 0, 1)
lab = cv2.cvtColor(C.astype(np.float32).reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3)
med = np.median(lab, 0); dab0 = None; dab = np.linalg.norm(lab[:, 1:] - med[1:], axis=1)
mat = dab < 22; med[0] = np.percentile(lab[mat, 0], 70)   # target lightness = the well-lit side
w = np.clip(1 - dab / 22, 0, 1)[:, None] * mat[:, None]
lab2 = lab.copy(); lab2[:, 0] += w[:, 0] * KL * (med[0] - lab[:, 0]); lab2[:, 1:] += w * KAB * (med[1:] - lab[:, 1:])
z['C'] = np.clip(cv2.cvtColor(lab2.astype(np.float32).reshape(-1, 1, 3), cv2.COLOR_LAB2RGB).reshape(-1, 3), 0, 1)
np.savez(W + '/mesh_v6.npz', **z)
st = dict(material_lab=med.round(1).tolist(), material_share=round(float(mat.mean()), 3), pull_L=KL, pull_ab=KAB)
json.dump(st, open(W + '/v6_delight.json', 'w')); print(st)
