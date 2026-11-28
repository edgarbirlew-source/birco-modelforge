# Gates for a sedan-base build against the car it replaces (same size and stance), run before anything is published.
#   size      body length / width / height and wheel centres vs the reference file
#   outline   silhouette overlap (IoU) per view: side, front, top (ortho, 200 px/m), reference = the game's current car
#             (this is a shape-and-stance check against the file it replaces, not a photo test)
#   profile   centreline top line (roof, windshield, backlight, hood, deck) within 8 cm of the reference at every 5 cm station
#             (MF_PROFILE_TOL to change); catches a cabin in the wrong place that the area-based outline score hides
#   smooth    body paint skin: no visible crease sharper than 20 degrees between neighbouring faces (MF_FEATURES=OUT.features.json:
#             up to the declared max_deg within tol of the build's declared crisp feature lines; away from the wheel
#             arches; creases within 2 cm of glass, window trim (window_trim* or trim_surround*), lamps or black inserts are hidden and counted apart)
#   overlap / orphan   engine/fuse/integrity.py with the sedan seam list (engine/fuse/integrity_seams_sedan.json)
#   paint     no textures anywhere, paint_body is one flat colour (no photo pixels)
#   tris      LOD0 under 100k triangles
# usage: python3 recon/sedan/gates.py NEW.glb REF.glb OUT.json      (MF_SEAMS=engine/fuse/integrity_seams_monster.json for the monster truck)
import sys, os, json, math
import numpy as np
import bpy
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path.insert(0, ROOT)
PX = 200.0


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    parts = {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        me = o.data; M = np.array(o.matrix_world)
        V = np.array([v.co[:] for v in me.vertices]); V = V @ M[:3, :3].T + M[:3, 3]
        tris = []; mats = []
        me.calc_loop_triangles()
        for lt in me.loop_triangles: tris.append(lt.vertices[:]); mats.append(me.materials[lt.material_index].name if me.materials else '')
        parts[o.name] = (V, np.array(tris), mats, o)
    return parts


def silhouette(parts, view, box):
    (u0, u1), (v0, v1) = box
    W, H = int((u1 - u0) * PX), int((v1 - v0) * PX)
    im = Image.new('1', (W, H), 0); d = ImageDraw.Draw(im)
    ax = {'side': (1, 2), 'front': (0, 2), 'top': (0, 1)}[view]
    for V, T, _, _ in parts.values():
        p = V[:, ax]; px = (p[:, 0] - u0) * PX; py = (v1 - p[:, 1]) * PX
        for t in T: d.polygon([(px[i], py[i]) for i in t], fill=1)
    return np.array(im, bool)


def main():
    new, ref, out = sys.argv[1:4]
    R = load(ref); Rb = np.vstack([v[0] for v in R.values()])
    N = load(new); Nb = np.vstack([v[0] for v in N.values()])
    res = {}
    # ---- size (body = everything except wheels, mirrors and kit)
    def body_box(parts):
        keep = [v[0] for n, v in parts.items() if not n.startswith(('wheel', 'q_wheel', 'mirror', 'kit_'))]
        A = np.vstack(keep); return A.min(0), A.max(0)
    def wheels(parts):
        out_ = {}
        for n, v in parts.items():
            if n.startswith(('wheel_', 'q_wheel_')):
                k = n.replace('q_', '').split('.')[0].split('__')[0]
                k = {'wheel_FL': 'wheel_front_l', 'wheel_FR': 'wheel_front_r', 'wheel_RL': 'wheel_rear_l', 'wheel_RR': 'wheel_rear_r'}.get(k, k)   # car-game pony files
                c = (v[0].min(0) + v[0].max(0)) / 2; out_.setdefault(k, []).append(c)
        return {k: np.mean(c, 0).round(3).tolist() for k, c in out_.items()}
    rb0, rb1 = Rb.min(0), Rb.max(0); nb0, nb1 = Nb.min(0), Nb.max(0)
    res['size'] = dict(ref_overall=(rb1 - rb0).round(3).tolist(), new_overall=(nb1 - nb0).round(3).tolist(),
                       new_body=(body_box(N)[1] - body_box(N)[0]).round(3).tolist(), ref_wheels=wheels(R), new_wheels=wheels(N))
    dw = max(abs(np.array(res['size']['ref_wheels'][k]) - np.array(res['size']['new_wheels'][k])).max() for k in res['size']['new_wheels'])
    do = float(np.abs((nb1 - nb0) - (rb1 - rb0)).max())
    res['size']['wheel_centre_max_diff_m'] = round(float(dw), 4); res['size']['overall_max_diff_m'] = round(do, 3)
    res['size']['status'] = 'PASS' if dw <= 0.01 and do <= 0.05 else 'FAIL'
    # ---- profile: the centreline roof / hood / deck line against the car it replaces (L-CR1, cruiser v2 2026-11-27: the outline gate
    #      passed 0.94 while the roof ran 0.6 m too far back as a fastback; area scores hide where the cabin sits)
    def top_line(parts, step=0.05):
        pts = []
        for n, v in parts.items():                  # points spread over every triangle (a scan's big flat roof faces have no vertices inside)
            if n.startswith(('wheel', 'q_wheel', 'mirror', 'kit_', 'antenna')) or not len(v[1]): continue
            T = v[0][v[1]]; a = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
            m = np.minimum(np.ceil(a * 4000).astype(int), 400); rep = np.repeat(np.arange(len(T)), m)
            u, w = np.random.default_rng(0).random((2, len(rep))); f = u + w > 1; u[f], w[f] = 1 - u[f], 1 - w[f]
            pts.append(T[rep, 0] + u[:, None] * (T[rep, 1] - T[rep, 0]) + w[:, None] * (T[rep, 2] - T[rep, 0])); pts.append(v[0])
        A = np.vstack(pts)
        A = A[np.abs(A[:, 0]) < 0.30]; k = np.floor(A[:, 1] / step).astype(int)
        z = {}
        for kk, zz in zip(k, A[:, 2]): z[kk] = max(z.get(kk, -9), zz)
        return z
    tr, tn = top_line(R), top_line(N); ks = sorted(set(tr) & set(tn))
    ks = ks[2:-2]                                   # skip the bumper ends
    dz = [(round(float(tn[k] - tr[k]), 3), round((k + 0.5) * 0.05, 3)) for k in ks]
    worst = max(dz, key=lambda d: abs(d[0])) if dz else (0.0, 0.0)
    lim = float(os.environ.get('MF_PROFILE_TOL', '0.08'))
    res['profile'] = dict(max_dz_m=worst[0], at_y=worst[1], tol_m=lim, stations=len(dz),
                          off_stations=[d for d in dz if abs(d[0]) > lim][:12],
                          rule=f'centreline top line (roof, windshield, backlight, hood, deck) within {lim * 100:.0f} cm of the car it replaces at every 5 cm station',
                          status='PASS' if abs(worst[0]) <= lim else 'FAIL')
    # ---- outline per view
    lo = np.minimum(rb0, nb0) - 0.05; hi = np.maximum(rb1, nb1) + 0.05
    boxes = {'side': ((lo[1], hi[1]), (lo[2], hi[2])), 'front': ((lo[0], hi[0]), (lo[2], hi[2])), 'top': ((lo[0], hi[0]), (lo[1], hi[1]))}
    res['outline'] = {}
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    for v, b in boxes.items():
        a = silhouette(R, v, b); c = silhouette(N, v, b)
        iou = float((a & c).sum() / max(1, (a | c).sum()))
        res['outline'][v] = round(iou, 4)
        rgb = np.zeros(a.shape + (3,), np.uint8) + 255
        rgb[a & ~c] = (220, 60, 60); rgb[c & ~a] = (60, 90, 220); rgb[a & c] = (150, 150, 150)
        Image.fromarray(rgb).save(out.replace('.json', f'_outline_{v}.png'))
    res['outline']['status'] = 'PASS' if min(res['outline'][v] for v in boxes) >= 0.90 else 'FAIL'
    res['outline']['rule'] = 'IoU >= 0.90 in every view against the car it replaces (grey both, red only the old car, blue only the new one)'
    # ---- smoothness of the paint skin
    worst = []; nbad = 0; nedge = 0; hidden = 0
    from scipy.spatial import cKDTree
    cover = np.vstack([v[0] for n, v in N.items() if n.startswith(('window_trim', 'trim_surround', 'glass', 'lamp_', 'grille', 'front_black', 'rear_black', 'plate', 'fender_flares'))])
    ctree = cKDTree(cover)
    feat = None; fpath = os.environ.get('MF_FEATURES')    # deliberate crisp feature lines declared by the build (see monster_g1.py)
    if fpath:
        F_ = json.load(open(fpath)); pts = []
        for l in F_['lines']:
            l = np.asarray(l, float)
            for i in range(len(l) - 1):
                for t in np.linspace(0, 1, max(2, int(np.linalg.norm(l[i + 1] - l[i]) / 0.005) + 1)): pts.append(l[i] * (1 - t) + l[i + 1] * t)
        feat = (cKDTree(np.array(pts)), F_['tol'], F_['max_deg'])
    nfeat = 0
    for n, (V, T, mats, o) in N.items():
        if not n.startswith('body_shell'): continue
        me = o.data; me.calc_loop_triangles()
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        paint = {i for i, m in enumerate(me.materials) if m.name.startswith('paint')}
        for e in bm.edges:
            if len(e.link_faces) != 2: continue
            f0, f1 = e.link_faces
            if f0.material_index not in paint or f1.material_index not in paint: continue
            if any(len(v.link_faces) and any(f.material_index not in paint for f in v.link_faces) for v in e.verts): continue
            nedge += 1; a = math.degrees(f0.normal.angle(f1.normal, 0.0))
            mid = (np.array(e.verts[0].co) + np.array(e.verts[1].co)) / 2
            mid = mid @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
            if a > 20 and ctree.query(mid)[0] < 0.02: hidden += 1; continue      # under glass, window trim, lamps or black inserts
            if feat and 20 < a <= feat[2] and feat[0].query(mid)[0] < feat[1]: nfeat += 1; continue   # on a declared crisp feature line
            if a > 20: nbad += 1; worst.append((a, [round(float(x), 3) for x in mid]))
        bm.free()
    worst.sort(key=lambda w: -w[0])
    from collections import Counter
    where = Counter(tuple(round(c, 1) for c in p) for a, p in worst).most_common(12)      # where the creases are (10 cm cells)
    res['smooth'] = dict(edges=nedge, creases_over_20deg=nbad, creases_hidden_under_trim=hidden, feature_line_folds=nfeat, features=fpath, worst=[(round(a, 1), p) for a, p in worst[:8]],
                         where=[(list(k), n) for k, n in where],
                         status='PASS' if nbad == 0 else 'FAIL')
    # ---- paint / textures / triangles
    texs = len(bpy.data.images)
    tri = sum(len(v[1]) for v in N.values())
    res['paint'] = dict(textures=texs, status='PASS' if texs == 0 else 'FAIL')
    res['tris'] = dict(lod0=int(tri), status='PASS' if tri < 100000 else 'FAIL')
    # ---- integrity
    from engine.fuse import integrity
    ig = integrity.run(new, os.environ.get('MF_SEAMS') or os.path.join(ROOT, 'engine', 'fuse', 'integrity_seams_sedan.json'))   # MF_SEAMS: another body's seam list (monster truck: integrity_seams_monster.json)
    res['overlap'] = {k: ig['overlap'][k] for k in ('status', 'failing_pairs', 'seam_pairs', 'failures')}
    res['overlap']['seams'] = [dict(a=s['a'], b=s['b'], cross=s['crossing_points'], under1mm=s['points_under_1mm'], reason=s['seam']) for s in ig['overlap']['seams']]
    res['orphan'] = {k: ig['orphan'][k] for k in ('status', 'orphans', 'approved_small_pieces', 'failures')}
    res['all'] = 'PASS' if all(res[k]['status'] == 'PASS' for k in ('size', 'outline', 'profile', 'smooth', 'paint', 'tris', 'overlap', 'orphan')) else 'FAIL'
    json.dump(res, open(out, 'w'), indent=1, default=float)
    print('GATES', json.dumps({k: (res[k]['status'] if isinstance(res[k], dict) else res[k]) for k in res}))
    print('size', res['size']); print('outline', res['outline']); print('profile', {k: res['profile'][k] for k in ('max_dz_m', 'at_y', 'status')}); print('smooth', {k: res['smooth'][k] for k in ('edges', 'creases_over_20deg', 'worst', 'where')})
    print('tris', res['tris'], 'paint', res['paint'])
    print('overlap', res['overlap']['status'], res['overlap']['failing_pairs'], [(f['a'], f['b'], f['crossing_points'], f['points_under_1mm']) for f in res['overlap']['failures']])
    print('orphan', res['orphan']['status'], res['orphan']['failures'][:10])


if __name__ == '__main__':
    main()
