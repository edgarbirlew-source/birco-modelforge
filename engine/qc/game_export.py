"""Game-readiness export for a vehicle built in the record frame: moves it to the game frame (Y up, metres, front -Z,
ground at y = 0, length centred on z = 0), writes LOD GLBs and a check report. It never touches the game repository.
usage: python game_export.py IN_RECORD_FRAME.glb OUT_DIR NAME [ground_y]
Checks: triangle budget (game: body 60000, each wheel node 7000; owner spec 50000 total), wheel nodes named wheel_FL/
FR/RL/RR with origins at their geometry centre, file size <= 15 MB, open edges per part, overall size and axle data."""
import sys, os, json, numpy as np, trimesh
import fast_simplification as fs

src, out, name = sys.argv[1:4]; ground = float(sys.argv[4]) if len(sys.argv) > 4 else -0.405
os.makedirs(out, exist_ok=True)
s = trimesh.load(src)
lo, hi = s.bounds; shift = np.array([0, -ground, -(lo[2] + hi[2]) / 2])
WHEELS = ('wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR')


def parent_wheel(n):
    for w in WHEELS:
        if n.startswith(w): return w


def build(ratio):
    sc = trimesh.Scene(); info = {}
    centres = {}
    for n in s.graph.nodes_geometry:
        T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T); m.apply_translation(shift)
        if ratio < 1 and len(m.faces) > 200:
            v, f = fs.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_reduction=1 - ratio)
            vis = m.visual; m = trimesh.Trimesh(v, f); m.visual = trimesh.visual.TextureVisuals(material=getattr(vis, 'material', None))
        w = parent_wheel(n)
        if w:
            centres.setdefault(w, []).append(m)
        else:
            sc.add_geometry(m, node_name=n, geom_name=n)
        info[n] = len(m.faces)
    wc = {}
    for w, ms in centres.items():   # one node per wheel, origin at the wheel centre (both rear tyres in one node)
        b = np.concatenate([x.bounds for x in ms]); c = (b.min(0) + b.max(0)) / 2; wc[w] = c.round(3).tolist()
        sc.graph.update(frame_to=w, frame_from=sc.graph.base_frame, matrix=trimesh.transformations.translation_matrix(c))
        for i, m in enumerate(ms):
            m.apply_translation(-c); sc.add_geometry(m, node_name=f'{w}_{i}', geom_name=f'{w}_{i}', parent_node_name=w)
    return sc, info, wc


rep = {'source': src, 'frame': 'Y up, metres, front -Z, ground y=0, length centred', 'lods': {}}
for lod, ratio in (('LOD0', float(os.environ.get('LOD0', '1.0'))), ('LOD1', 0.45), ('LOD2', 0.18)):   # LOD0=0.83 kept Cleaned under 50k; C4 uses LAMP_LO=1 RSUB=1 + LOD0=0.75 (49,927)
    sc, info, wc = build(ratio); p = os.path.join(out, f'{name}_{lod}.glb'); sc.export(p)
    tris = sum(info.values()); wt = {w: sum(v for k, v in info.items() if k.startswith(w)) for w in WHEELS}
    body = tris - sum(wt.values())
    b = sc.bounds
    opens = {}
    if lod == 'LOD0':
        for k, g in sc.geometry.items():
            e = trimesh.grouping.group_rows(g.edges_sorted, require_count=1)
            if len(e): opens[k] = int(len(e))
    rep['lods'][lod] = dict(file=os.path.basename(p), bytes=os.path.getsize(p), tris=int(tris), body_tris=int(body), wheel_tris=wt,
                            wheel_centres=wc, size_m=(b[1] - b[0]).round(3).tolist(), y_min=round(float(b[0][1]), 3),
                            checks=dict(total_le_50000=bool(tris <= 50000), body_le_60000=bool(body <= 60000),
                                        wheels_le_7000=bool(all(v <= 7000 for v in wt.values())), wheel_nodes=sorted(wc) == sorted(WHEELS),
                                        size_le_15MB=bool(os.path.getsize(p) <= 15 * 2 ** 20),
                                        front_is_minus_z=bool(np.mean([g.bounds.mean(0)[2] for k, g in sc.geometry.items() if k.startswith('grille')]) < np.mean([g.bounds.mean(0)[2] for k, g in sc.geometry.items() if k.startswith('camper')]))),
                            **({'parts_with_open_edges': opens} if lod == 'LOD0' else {}))
wc = rep['lods']['LOD0']['wheel_centres']
if len(wc) == 4:
    rep['axles'] = dict(front_z=wc['wheel_FL'][2], rear_z=wc['wheel_RL'][2], wheelbase=round(wc['wheel_RL'][2] - wc['wheel_FL'][2], 3),
                        hub_y=wc['wheel_FL'][1], front_track=round(wc['wheel_FR'][0] - wc['wheel_FL'][0], 3))
json.dump(rep, open(os.path.join(out, f'{name}_game_check.json'), 'w'), indent=1)
print(json.dumps({k: (v['tris'], v['checks']) for k, v in rep['lods'].items()}), json.dumps(rep.get('axles')))
