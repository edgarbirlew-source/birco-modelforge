"""GT40 candidate G7 tests (body fitted to the photos, Contour match gate).

    python tests/gt40_g7_test.py [RUN_DIR [CONTOUR_GATE_DIR]]

Part A (always, no photos needed): the G7 side scoop is deepest at its front wall and zero outside its box; the sail-panel
vent region is a closed polygon on side-facing skin only; the clearance pass removes body fragments, trims an
overlapping part clear of the body by at least 1 mm while keeping it attached (within 0.1 in), and logs each change;
per-pixel barycentric weights reproduce a point inside a face.
Part B (with a run of recon/g7/run7.py): every earlier gate passes (gates_G6.json), the game GLB is under 100k
triangles, and (with the Contour match output) the per-photo overlap report is present and states pass/fail honestly.
"""
import json, os, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
import manifold3d as mf, trimesh
from recon.gt40_body import body2 as B2, gates5 as G5
from recon.g7 import run7 as R7, gate7 as G7

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:400]}); print('PASS' if cond else 'FAIL', name, detail)


# --- A1 scoop profile
x = np.array([-19.0, -20.8, -24.0, -28.0, -32.0, -36.0]); d = B2.scoop7(x, np.full(6, 22.0))
ok('A scoop: steep front wall at the slot, full depth behind it, fading out at the rear (photos 03/07), zero outside',
   d[0] < 0.3 and d[1] > 0.6 * B2.SCOOP7['d'] and d[2] > 0.95 * B2.SCOOP7['d'] and d[3] > 0.95 * B2.SCOOP7['d'] and d[4] < d[3] and d[-1] < 1e-6,
   np.round(d, 3).tolist())
dz = B2.scoop7(np.full(4, -25.0), np.array([15.0, 18.5, 25.0, 29.0]))
ok('A scoop: crisp top and bottom edges (z 17.7 - 26.2 band)', dz[0] < 0.2 and dz[1] > 2.0 and dz[2] > 2.0 and dz[3] < 0.1, np.round(dz, 3).tolist())

# --- A2 sail vent polygon
pts = R7.VENTS7['sail']; Q = np.array(pts); e = np.roll(Q, -1, 0) - Q; cr = e[:, 0] * np.roll(e, -1, 0)[:, 1] - e[:, 1] * np.roll(e, -1, 0)[:, 0]
ok('A sail vent: convex polygon (photo 03 back-projection) behind the side window, z 33-36.5',
   (np.all(cr > 0) or np.all(cr < 0)) and Q[:, 1].min() > 32 and Q[:, 1].max() < 37, pts)

# --- A3 clearance pass on toy parts
box = lambda lo, hi: mf.Manifold.cube((np.array(hi) - np.array(lo)).tolist()).translate(list(lo))
def part(m, kind):
    V, T, fid = R7.B5._mesh(m); return dict(man=m, kind=kind, mesh=trimesh.Trimesh(V[:, :3], T, process=False), labels=fid)
P0 = {'body': part(box((0, 0, 0), (10, 10, 10)) + box((20, 0, 0), (21, 1, 1)), 'body'),
      'cabin_dash': part(box((9.9, 2, 2), (13, 4, 4)), 'cabin_dash')}
log = []; ch = R7.clearance7(P0, log=log.append)
gap = P0['cabin_dash']['man'].min_gap(P0['body']['man'], 1.0)
ok('A clearance: body fragment removed, overlapping part trimmed clear (>= 0.04 in) yet attached (<= 0.1 in), all logged',
   len(P0['body']['man'].decompose()) == 1 and 0.04 <= gap <= 0.1 and any('fragment' in c for c in ch) and any('cabin_dash' in c for c in ch),
   {'gap_in': round(gap, 3), 'changes': ch})
g = G5.overlaps(P0); ok('A clearance: overlap gate passes after the pass', g['pass'], g)

# --- A4 per-pixel interpolation
V = np.array([[0.0, 0, 0], [10, 0, 0], [0, 10, 0]]); F = np.array([[0, 1, 2]])
v = {'K': np.array([[100.0, 0, 50], [0, 100, 50], [0, 0, 1]]), 'R': np.eye(3), 't': np.array([0.0, 0, 5.0]), 'size': (100, 100)}
fid = G7.face_raster(V, F, v); ys, xs, f, w = G7.pixel_interp(fid, V, F, v)
ok('A per-pixel barycentric weights: in [0, 1], sum to 1, interpolate inside the face', len(w) > 10 and np.allclose(w.sum(1), 1) and (w >= 0).all(),
   {'pixels': len(w)})

# --- A5 mirrored body keeps per-side paint coordinates
Vt = np.array([[0, 1, 0], [1, 1, 0], [0, 2, 0], [0, -1, 0], [1, -1, 0], [0, -2, 0]], float); Ft = np.array([[0, 1, 2], [3, 5, 4]])
prt = np.array([[0.1, 0.2], [0.3, 0.2], [0.1, 0.3], [0.9, 0.9], [0.9, 0.9], [0.9, 0.9]])
po, nm_, nt_ = R7.mirror_props(Vt, Ft, prt)
ok('A mirror: right-half paint coordinates = left half with u -> 1 - u, face by face', nm_ == 1 and np.allclose(po[3:], [[0.1, 0.8], [0.3, 0.8], [0.1, 0.7]][:1] + [[0.3, 0.8], [0.1, 0.7]]) and np.allclose(po[:3], prt[:3]),
   po.round(2).tolist())

# --- Part B
run = sys.argv[1] if len(sys.argv) > 1 else None
if run:
    rep = json.load(open(os.path.join(run, 'gates_G6.json')))
    for gg in rep['gates']: ok('B ' + gg['gate'], gg['pass'], {k: v for k, v in gg.items() if k in ('triangles', 'rows', 'overlapping', 'too_close', 'floating', 'orphans', 'breaks')} if not gg['pass'] else '')
    gl = trimesh.load(os.path.join(run, 'gt40_candidate_G7_lod0.glb'), process=False)
    gp = [gg for n_, gg in gl.geometry.items() if n_ == 'body_paint'][0]; uv, Vg, Fg = gp.visual.uv, gp.vertices, gp.faces
    rr = np.max([np.linalg.norm(uv[Fg[:, j]] - uv[Fg[:, i]], axis=1) / np.maximum(np.linalg.norm(Vg[Fg[:, j]] - Vg[Fg[:, i]], axis=1), 1e-9) for i, j in ((0, 1), (1, 2), (2, 0))], 0)
    bad = rr > 5 * np.median(rr); zc = Vg[Fg].mean(1)[:, 2]
    ok('B paint UVs: no scrambled faces on either side (stretch > 5x median on < 1% of body faces, both sides alike)',
       bad.mean() < 0.01 and abs(int((bad & (zc > 0)).sum()) - int((bad & (zc < 0)).sum())) <= max(20, 0.5 * bad.sum()),
       {'stretched_faces': int(bad.sum()), 'of': len(Fg), 'side_a': int((bad & (zc > 0)).sum()), 'side_b': int((bad & (zc < 0)).sum())})
    s = json.load(open(os.path.join(run, 'spec_used.json'))) if os.path.exists(os.path.join(run, 'spec_used.json')) else None
    ok('B photo-fit vs spec table written (differences reported)', s is not None)
    cg = sys.argv[2] if len(sys.argv) > 2 else None
    if cg:
        c = json.load(open(os.path.join(cg, 'contour_gate.json')))
        rows = c['photos']; n = sum(r['pass'] for r in rows.values())
        ok('B Contour match report: overlap and pass/fail for every photo (preview while not all pass)', len(rows) == 12 and all('overlap' in r for r in rows.values()),
           {k[13:-4]: r['overlap'] for k, r in rows.items()} | {'passing': n})

print(f"{sum(r['pass'] for r in results)}/{len(results)} passed")
sys.exit(0 if all(r['pass'] for r in results) else 1)
