"""Landmark-to-surface check: for every photo-measured landmark in an object record, the distance from the landmark to
the nearest surface of a candidate mesh (after its transform into the record frame).
usage: python landmark_distance.py GLB XFORM.json RECORD.json OUT.csv [LABEL]
Only landmarks seen in two photos ('two_views') count toward the summary; one-view and assumption-based points are
listed but marked, because their own uncertainty is larger than the effect being measured.
"""
import sys, json, csv
import numpy as np, trimesh

glb, xf, recp, outp = sys.argv[1:5]; label = sys.argv[5] if len(sys.argv) > 5 else glb
T = np.array(json.load(open(xf))['T'], float)
m = trimesh.load(glb, force='mesh'); m.apply_transform(T)
rec = json.load(open(recp)); rows = []
names = list(rec['points']); P = np.array([rec['points'][n]['xyz_m'] for n in names])
for side in (1, -1):   # landmarks are stored on the passenger side (+x); check the mirrored driver side too
    Q = P * [side, 1, 1]; _, d, _ = trimesh.proximity.closest_point(m, Q)
    for n, q, di in zip(names, Q, d):
        p = rec['points'][n]
        rows.append(dict(model=label, point=n, side='passenger' if side > 0 else 'driver', evidence=p.get('evidence'),
                         sigma_cm=max(p.get('sigma_cm') or [0]), dist_cm=round(float(di) * 100, 1)))
with open(outp, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
tv = [r['dist_cm'] for r in rows if r['evidence'] == 'two_views']
print(json.dumps(dict(model=label, two_view_landmarks=len(tv), median_cm=float(np.median(tv)), p90_cm=float(np.percentile(tv, 90)),
                      over_10cm=int(sum(x > 10 for x in tv)))))
