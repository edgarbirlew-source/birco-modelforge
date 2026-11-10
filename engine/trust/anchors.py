"""Stable reference points: points recorded on ACCEPTED geometry that every later candidate must still pass through.

When a candidate (or a region of it) is accepted, `record` samples reference points on it: the body box extremes
(nose tip, tail, roof peak, widest points left/right, lowest body point), wheel centres when wheel/tyre parts exist,
any named landmarks given (e.g. the F-350's 58 points solved from the owner photos) and an even spread of surface points
per named part. Each point keeps its part name and a tolerance.

`check` measures every reference point against a new candidate: distance from the point to the candidate's surface
(same part when the part still exists). A point outside the edit's declared scope that moved more than its tolerance is
a FAIL: accepted geometry changed. Points inside the declared scope are reported, not failed.

The same points give the camera solver fixed targets: `camera.reproject_px(points, camA, camB)` says how far a new
camera estimate moved them in the photo (engine.trust.attribution reports it per photo).

    python -m engine.trust.anchors record GLB OUT.json [--per-part N] [--tol-mm 2] [--landmarks L.json]
    python -m engine.trust.anchors check ANCHORS.json GLB [--scope 'hood*,grille*'] [OUT.json]
"""
import os, sys, json, fnmatch, hashlib
import numpy as np, trimesh

WHEELISH = ('wheel', 'tyre', 'tire', 'rim')


def parts(glb):
    """GLB -> {node name: trimesh in world frame (glTF metres)}"""
    sc = trimesh.load(glb, force='scene'); out = {}
    for node in sc.graph.nodes_geometry:
        T, g = sc.graph[node]; m = sc.geometry[g].copy(); m.apply_transform(T); out[node] = m
    return out


def in_scope(name, scope):
    return any(fnmatch.fnmatch(name, s) for s in scope)


def record(glb, per_part=12, tol_mm=2.0, landmarks=None, seed=0, per_m2=0.02):
    P = parts(glb); rng = np.random.default_rng(seed); pts = []
    body = [m for n, m in P.items() if not any(w in n.lower() for w in WHEELISH)]
    bn = [n for n in P if not any(w in n.lower() for w in WHEELISH)] or list(P)
    Vb = np.concatenate([P[n].vertices for n in bn]); owner = np.concatenate([[n] * len(P[n].vertices) for n in bn])
    names = ['x_min', 'x_max', 'y_min', 'y_max', 'z_min', 'z_max']
    for ax in range(3):
        for k, i in enumerate((Vb[:, ax].argmin(), Vb[:, ax].argmax())):   # the extreme belongs to the part that holds it
            pts.append(dict(id=f'extreme_{names[2 * ax + k]}', kind='extreme', part=str(owner[i]), xyz=Vb[i].round(5).tolist(), tol_mm=tol_mm))
    for n, m in P.items():
        if any(w in n.lower() for w in WHEELISH) and len(m.vertices) > 20:
            pts.append(dict(id=f'centre_{n}', kind='wheel_centre', part=n, xyz=m.bounds.mean(0).round(5).tolist(), tol_mm=tol_mm))
        if m.area <= 0 or len(m.faces) < 4: continue
        k = int(np.clip(m.area / per_m2, per_part, 400))    # big panels get more points: one per 0.02 m2 by default
        s, _ = trimesh.sample.sample_surface(m, k, seed=int(rng.integers(1 << 30))) if len(m.faces) > k else (m.vertices[:k], None)
        for j, x in enumerate(np.asarray(s)):
            pts.append(dict(id=f'{n}#{j}', kind='surface', part=n, xyz=np.round(x, 6).tolist(), tol_mm=tol_mm))
    for L in (landmarks or []):
        pts.append(dict(id=f"landmark_{L['name']}", kind='landmark', part=L.get('part'), xyz=L['xyz'], tol_mm=L.get('tol_mm', tol_mm)))
    return dict(source=os.path.basename(glb), source_sha256=hashlib.sha256(open(glb, 'rb').read()).hexdigest()[:16],
                frame='glTF metres', n=len(pts), points=pts)


def check(anchors, glb, scope=()):
    from .dist import Surface
    P = parts(glb); rows = []; fails = 0; pq = {}; lazy = {}
    def pq_all():
        if 'all' not in lazy: lazy['all'] = Surface(trimesh.util.concatenate(list(P.values())))
        return lazy['all']
    for a in anchors['points']:
        x = np.asarray([a['xyz']]); scoped = bool(a['part'] and in_scope(a['part'], scope))
        if a['kind'] == 'extreme':
            V = np.concatenate([m.vertices for n, m in P.items() if not any(w in n.lower() for w in WHEELISH)])
            ax = 'xyz'.index(a['id'][8]); fn = np.min if a['id'].endswith('min') else np.max
            d = float(abs(fn(V[:, ax]) - a['xyz'][ax]) * 1000); where = 'body box (extreme held by ' + str(a['part']) + ')'
        elif a['part'] and a['part'] in P:
            if a['kind'] == 'wheel_centre': d = float(np.linalg.norm(P[a['part']].bounds.mean(0) - x[0])) * 1000
            else:
                q = pq.get(a['part']) or pq.setdefault(a['part'], Surface(P[a['part']])); d = float(q.dist(x)[0]) * 1000
            where = a['part']
        else:
            d = float(pq_all().dist(x)[0]) * 1000; where = 'part missing, nearest surface' if a['part'] else 'nearest surface'
        ok = bool(d <= a['tol_mm'] or scoped)
        fails += 0 if ok else 1
        rows.append(dict(id=a['id'], kind=a['kind'], part=a['part'], moved_mm=round(d, 2), tol_mm=a['tol_mm'], in_edit_scope=scoped,
                         measured_on=where, pass_=ok))
    out_rows = [r for r in rows if not r['pass_']] + [r for r in rows if r['pass_'] and r['moved_mm'] > r['tol_mm']]
    by_part = {}
    for r in rows:
        k = r['part'] or '(body box)'; b = by_part.setdefault(k, dict(n=0, moved=0, max_mm=0.0, in_scope=r['in_edit_scope']))
        b['n'] += 1; b['moved'] += int(r['moved_mm'] > r['tol_mm']); b['max_mm'] = max(b['max_mm'], r['moved_mm'])
    return dict(candidate=os.path.basename(glb), anchors_from=anchors['source'], scope=list(scope), n=len(rows), failing=fails,
                pass_=fails == 0, moved_parts={k: v for k, v in by_part.items() if v['moved']}, failing_or_moved=out_rows[:200])


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[0] == 'record':
        L = json.load(open(opt('--landmarks'))) if opt('--landmarks') else None
        r = record(a[1], int(opt('--per-part', 12)), float(opt('--tol-mm', 2.0)), L); json.dump(r, open(a[2], 'w'), indent=0); print(r['n'], 'points')
    else:
        sc = [s for s in opt('--scope', '').split(',') if s]
        r = check(json.load(open(a[1])), a[2], sc); pos = [x for x in a[3:] if not x.startswith('--') and x not in sc and x != opt('--scope')]
        if pos: json.dump(r, open(pos[-1], 'w'), indent=1)
        print(json.dumps({k: r[k] for k in ('candidate', 'n', 'failing', 'pass_', 'moved_parts')}, indent=1))
