"""Transfer test: is the F-350 windshield fold (F350-D003/D004/D007) prevented automatically on vehicles the rules
never saw?

Protocol (fixed before any unseen vehicle is opened):
- The field is the shape of the C6 windshield move, written relative to each vehicle's bounding box: the upper part
  of the body moves along the length axis by RAKE x length, ramping in over BAND x height above LEVEL x height, with
  a plan sag that grows with the lateral distance from the centre line. Nothing in it names a vehicle.
- Every non-wheel part of the vehicle takes the field (as C6 moved body, frames and glass together), twice: naively
  (vertices + field, what C6 did) and through engine/hardsurface/deform.displace (fold-safe).
- Both results go through the regression gate (engine/apprentice/regression.evaluate) against the untouched vehicle,
  with the moved parts as the declared change. Expected: naive BLOCKED (knife edges grow), fold-safe PASS on knife edges.
- Also reported per vehicle: MF-R017 coincident-surface patches found on the untouched vehicle (rule transfer).

usage: python apprentice/transfer_fold_test.py OUT_DIR VEHICLE.glb [VEHICLE.glb ...]
Vehicle files are read only; outputs go to OUT_DIR."""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine', 'hardsurface'))
import numpy as np, trimesh
from engine.apprentice import geom
from engine.apprentice.regression import evaluate
from deform import displace, FOLD_DEG

RAKE, LEVEL, BAND, SAG = 0.012, 0.62, 0.05, 0.4     # fixed on the F-350 C5 body before the unseen vehicles were run


def axes(m):
    ext = m.bounds[1] - m.bounds[0]
    up = 1                                               # glTF: y up
    horiz = [a for a in (0, 2) if a != up]
    length = max(horiz, key=lambda a: ext[a]); lat = [a for a in horiz if a != length][0]
    return length, up, lat, ext


def field(V, m):
    L, U, X, ext = axes(m)
    y = (V[:, U] - m.bounds[0][U]) / ext[U]
    s = np.clip((y - LEVEL) / BAND, 0, 1); s = s * s * (3 - 2 * s)
    x = (V[:, X] - (m.bounds[0][X] + m.bounds[1][X]) / 2) / (ext[X] / 2)
    D = np.zeros_like(V); D[:, L] = RAKE * ext[L] * s * (1 + SAG * x * x)
    return D


def new_folds(m0, V1):
    adj = m0.face_adjacency
    def ang(V):
        n = trimesh.Trimesh(V, m0.faces, process=False).face_normals
        return np.degrees(np.arccos(np.clip((n[adj[:, 0]] * n[adj[:, 1]]).sum(1), -1, 1)))
    a0, a1 = ang(m0.vertices), ang(V1)
    return int(((a1 > FOLD_DEG) & (a1 > a0 + 1.0)).sum())


def body_of(parts):
    cand = [n for n in parts if not n.startswith(geom.WHEEL_PREFIX)]
    return max(cand, key=lambda n: trimesh.Trimesh(parts[n].mesh.vertices, parts[n].mesh.faces, process=False).area)


def run(path, out):
    """every non-wheel part takes the same field (as the C6 routine moved body, frames and glass together), so the
    parts stay together and only the folds differ between the two modes"""
    name = os.path.splitext(os.path.basename(path))[0]
    parts, scene = geom.load(path)
    names = [n for n in parts if not n.startswith(geom.WHEEL_PREFIX) and len(parts[n].mesh.faces) >= 4]
    ref = parts[body_of(parts)].welded           # the body's bounding box sets the field for every part
    welded = {n: parts[n].welded.copy() for n in names}
    rec = dict(vehicle=name, body_part=body_of(parts), moved_parts=len(names),
               largest_move_m=round(float(max(np.linalg.norm(field(np.asarray(w.vertices, float), ref), axis=1).max() for w in welded.values())), 4))
    for mode in ('naive', 'fold_safe'):
        P = {n: geom.Part(n, p.mesh.copy(), parent=p.parent) for n, p in parts.items()}; folds = 0; relaxed = 0; left = 0
        for n in names:
            w = welded[n]; D = field(np.asarray(w.vertices, float), ref)
            if not np.abs(D).max(): continue
            if mode == 'naive':
                m1 = trimesh.Trimesh(np.asarray(w.vertices) + D, w.faces, process=False)
            else:
                m1, lg = displace(w, D); relaxed += lg['vertices_relaxed']; left += lg['folds_left'] or 0
            mat = P[n].mesh.visual.material if hasattr(P[n].mesh.visual, 'material') else None
            if mat is not None: m1.visual = trimesh.visual.TextureVisuals(material=mat)
            folds += new_folds(w, np.asarray(m1.vertices)); P[n].set_mesh(m1)
        dst = os.path.join(out, f'{name}_{mode}.glb'); geom.save(P, scene, dst)
        t = time.time()
        g = evaluate(dst, baseline=path, change=names, label=f'{name} {mode}')
        rec[mode] = dict(new_folds=folds, gate=g['gate'], vertices_relaxed=relaxed, folds_left_after_relaxing=left,
                         knife_edge_length_m=[g['vehicle_baseline']['knife_edge_length_m'], g['vehicle']['knife_edge_length_m']],
                         blocks=g['blocks'][:10], gate_seconds=round(time.time() - t, 1))
        rec['r017_coincident_area_on_untouched_cm2'] = g['vehicle_baseline']['coincident_surface_area_cm2']
        os.remove(dst)
        print(name, mode, rec[mode]['gate'], 'folds', folds, 'knife', rec[mode]['knife_edge_length_m'], rec[mode]['blocks'][:3], flush=True)
    return rec


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    res = [run(p, out) for p in sys.argv[2:]]
    json.dump(dict(field=dict(rake=RAKE, level=LEVEL, band=BAND, sag=SAG), vehicles=res),
              open(os.path.join(out, 'transfer_fold.json'), 'w'), indent=1, default=float)
