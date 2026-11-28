"""Split a one-piece photo/words build into named parts, so a tap in the Workbench selects a whole part.

  python -m engine.parts.split_parts SRC.glb OUT.glb --report REPORT.json [--kind vehicle|object] [--spec SPEC.json] [--preview P.jpg]

1. Render the textured model from 15 directions (open3d ray casting; every pixel knows which triangle it shows).
2. Segment each render with SAM 2.1 (free, runs on the CPU, weights from the Ultralytics GitHub release), prompting
   only on the model; each pixel takes the smallest region that covers it.
3. Join the regions across views by how many triangles they share; every triangle gets the region it was seen in
   most; unseen triangles (interior, underside) take their neighbours'; tiny islands are folded in.
4. Vehicles: name the regions (wheels, glass, headlamps, tail lamps, grille, bumpers, mirrors, hood scoop, exhausts)
   and cut the plain body into panels (hood, roof, deck lid, fenders, doors, quarters, nose, tail, underbody).
   Other subjects: the main body plus numbered parts by position.
5. Write a GLB with one node per part: the same triangles, the same texture (stored once, as built), smooth normals
   computed on the whole model so the seams do not show. The input file is never changed.
6. With --spec (the subject's published dimensions), measure the split model and report each check.
"""
import sys, os, json, time, argparse, numpy as np
from . import views as V, seg3d, name_parts, export_parts
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--report'); ap.add_argument('--kind', default='vehicle')
    ap.add_argument('--spec'); ap.add_argument('--preview'); ap.add_argument('--weights', default=os.environ.get('MF_SAM_WEIGHTS', 'sam2.1_b.pt')); ap.add_argument('--stride', type=int, default=24)
    a = ap.parse_args(); t0 = time.time()
    m = V.load(a.src); nF = len(m.faces); C = V.Caster(m)
    c, vs = V.car_views(m) if a.kind == 'vehicle' else V.orbit_views(m)
    from .samgen import Sam
    S = Sam(a.weights); mats = []
    for k, eye in vs.items():
        img, fid = C.view(eye, c); masks = S.masks(img, fid, stride=a.stride)
        mats.append(seg3d.regions_to_faces(seg3d.view_partition(masks, fid), fid, nF)); print(f'{k}: {len(masks)} regions ({time.time() - t0:.0f} s)', flush=True)
    votes, _ = seg3d.fuse(mats, nF); adj = m.face_adjacency; fl = seg3d.assign(votes, adj, nF); seen = fl >= 0
    fl = seg3d.fill_unseen(fl, adj); fl = seg3d.smooth(fl, adj, nF); area = m.area_faces
    fl = seg3d.islands(fl, adj, nF, area, area.sum() * 0.0004); fl = np.unique(fl, return_inverse=True)[1]
    if a.kind == 'vehicle': names, info = name_parts.name_vehicle(m, fl, seen); names = name_parts.main_island_only(m, name_parts.tidy(m, names, iters=10))
    else: names, info = name_parts.name_generic(m, fl, seen); names = name_parts.tidy(m, names, keep=(), iters=4)
    info = {k: (float(v) if isinstance(v, (np.floating,)) else [float(x) for x in v] if isinstance(v, list) else v) for k, v in info.items()}
    n = export_parts.write(m, names, a.out, extras={'mf_split': {'from': os.path.basename(a.src), **info}}, image=export_parts.source_image(a.src))
    tot = area.sum(); parts = {nm: {'triangles': int((names == nm).sum()), 'surface_pct': round(float(area[names == nm].sum() / tot * 100), 2)} for nm in sorted(set(names))}
    rep = {'source': a.src, 'out': a.out, 'parts': parts, 'count': n, 'triangles': nF, 'seen_pct': round(float(area[seen].sum() / tot * 100), 1), 'info': info, 'seconds': round(time.time() - t0)}
    if a.spec and a.kind == 'vehicle' and os.path.exists(a.spec): rep['spec_check'] = name_parts.spec_check(m, names, json.load(open(a.spec)))
    if a.preview: name_parts.preview(m, names, C, c, vs, a.preview)
    if a.report: json.dump(rep, open(a.report, 'w'), indent=1)
    print(json.dumps({k: rep[k] for k in ('count', 'seconds', 'seen_pct')}), *(f'\n  {k}: {v["surface_pct"]}%' for k, v in parts.items()))
    for chk in rep.get('spec_check', []): print('  spec', chk)
if __name__ == '__main__': main()
