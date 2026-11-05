"""Transfer test: the same input vehicle through pipeline A (the pre-Apprentice steps) and pipeline B (A + the
Apprentice pass with the frozen F-350-derived rules), both measured by the same full detector suite.
usage: python -m engine.apprentice.transfer_ab IN.glb OUT_DIR NAME
A = per-part clean() as used for every F-350 candidate before this work (weld, drop collapsed/duplicate faces, flip
    inverted closed parts). B = A, then engine.apprentice.pipeline.run with repairs on.
Measured on both: every rule's issues (count, severity), what B repaired, issues present in B but not in A (made worse),
parts whose geometry changed and by how much, silhouette agreement with the input from 3 orthographic views (there are
no reference photos for these assets, so the input model is the reference), and wall time. Nothing is blended."""
import sys, os, json, time
import numpy as np, trimesh
from . import geom
from .pipeline import inspect, summary, run, _commit

def clean(m):   # copied from engine/hardsurface/f350_c.py clean(): the existing step (A)
    vis = m.visual
    m = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.faces), process=False); m.merge_vertices(digits_vertex=6)
    f = m.faces; keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    fs = np.sort(m.faces, 1); _, first = np.unique(fs, axis=0, return_index=True)
    uniq = np.zeros(len(m.faces), bool); uniq[first] = True
    m.update_faces(keep & uniq); m.remove_unreferenced_vertices()
    if m.is_watertight and m.volume < 0: m.invert()
    if hasattr(vis, 'material'): m.visual = trimesh.visual.TextureVisuals(material=vis.material)
    return m


def silhouette_iou(pa, pb, step=0.01):
    Ma, _, _ = geom.scene_mesh(pa); Mb, _, _ = geom.scene_mesh(pb)
    lo = np.minimum(Ma.bounds[0], Mb.bounds[0]); hi = np.maximum(Ma.bounds[1], Mb.bounds[1]); out = {}
    for name, ax in (('front', 2), ('side', 0), ('top', 1)):
        u, w = [k for k in range(3) if k != ax]
        gu, gw = np.meshgrid(np.arange(lo[u], hi[u], step), np.arange(lo[w], hi[w], step))
        o = np.zeros((gu.size, 3)); o[:, u] = gu.ravel(); o[:, w] = gw.ravel(); o[:, ax] = lo[ax] - 1
        d = np.zeros_like(o); d[:, ax] = 1
        ha = geom.first_hits(Ma, o, d)[0] >= 0; hb = geom.first_hits(Mb, o, d)[0] >= 0
        out[name] = round(float((ha & hb).sum() / max((ha | hb).sum(), 1)), 4)
    return out


def part_metrics(parts):
    """order-independent counts per part: open boundary edges, knife-edge edges, collapsed faces, needle faces.
    (Boundary *loop* counts depend on how loops are traced through shared vertices, so they are not compared.)"""
    from .rules import _quality, KNIFE_DEG
    out = {}
    for n, p in parts.items():
        w = p.welded; q = _quality(w)
        out[n] = dict(open_edges=int(len(trimesh.grouping.group_rows(w.edges_sorted, require_count=1))),
                      knife_edges=int((w.face_adjacency_angles > np.radians(KNIFE_DEG)).sum()) if len(w.faces) > 1 else 0,
                      degenerate=q['degenerate'], needles=q['needles'])
    return out


def key(i): return (i['rule'], i['category'], tuple(sorted(i['parts'])))


def main(src, out, name):
    os.makedirs(out, exist_ok=True)
    raw, scene = geom.load(src)
    # A
    t = time.time(); A, _ = geom.load(src)
    for p in A.values(): p.set_mesh(clean(p.mesh))
    fa = os.path.join(out, f'{name}_A.glb'); geom.save(A, scene, fa); ta = time.time() - t
    # B = A + Apprentice
    t = time.time(); fb = os.path.join(out, f'{name}_B.glb')
    rep = run(fa, fb, os.path.join(out, f'{name}_B_apprentice.json')); tb = ta + time.time() - t
    B, _ = geom.load(fb); A, _ = geom.load(fa)
    ia = inspect(A, {}); ib = inspect(B, {})
    ka = {}; kb = {}
    for i in ia: ka.setdefault(key(i), []).append(i)
    for i in ib: kb.setdefault(key(i), []).append(i)
    # made worse: a rule/part pair that is new in B, or that has more issues in B than in A (defects and warnings)
    worse = [dict(rule=k[0], category=k[1], parts=list(k[2]), severity=v[0]['severity'], count_A=len(ka.get(k, [])), count_B=len(v))
             for k, v in kb.items() if len(v) > len(ka.get(k, [])) and v[0]['severity'] in ('defect', 'warning')]
    reduced = [dict(rule=k[0], category=k[1], parts=list(k[2]), count_A=len(v), count_B=len(kb.get(k, [])))
               for k, v in ka.items() if len(kb.get(k, [])) < len(v) and v[0]['severity'] == 'defect']
    fixed = [dict(rule=k[0], category=k[1], parts=list(k[2]), measure=v[0]['measure']) for k, v in ka.items() if k not in kb and v[0]['severity'] == 'defect']
    changed = []
    for n in A:
        if n in B and A[n].ghash() != B[n].ghash():
            d = trimesh.proximity.closest_point(A[n].welded, B[n].welded.vertices)[1]
            changed.append(dict(part=n, max_shift_mm=round(float(d.max()) * 1000, 1), p95_shift_mm=round(float(np.percentile(d, 95)) * 1000, 1)))
    ma, mb = part_metrics(A), part_metrics(B)
    tot = lambda m, k: int(sum(v[k] for v in m.values()))
    metrics = {k: dict(A=tot(ma, k), B=tot(mb, k)) for k in ('open_edges', 'knife_edges', 'degenerate', 'needles')}
    worse_parts = [dict(part=n, metric=k, A=ma[n][k], B=mb[n][k]) for n in ma if n in mb for k in ma[n] if mb[n][k] > ma[n][k]]
    dfx = lambda iss: sum(i['severity'] == 'defect' for i in iss)
    res = dict(vehicle=name, source=src, engine_commit=_commit(), input_triangles=int(sum(len(p.mesh.faces) for p in raw.values())),
               A=dict(seconds=round(ta, 1), summary=summary(ia), defects=dfx(ia), warnings=sum(i['severity'] == 'warning' for i in ia),
                      owner_review=[dict(rule=i['rule'], category=i['category'], parts=i['parts'], where=i['where'], measure=i['measure']) for i in ia if i['severity'] == 'defect']),
               B=dict(seconds=round(tb, 1), summary=summary(ib), defects=dfx(ib), warnings=sum(i['severity'] == 'warning' for i in ib), repairs=rep['repairs'],
                      owner_review=[dict(rule=i['rule'], category=i['category'], parts=i['parts'], where=i['where'], measure=i['measure']) for i in ib if i['severity'] == 'defect']),
               mesh_metrics=metrics, parts_worse_by_metric=worse_parts,
               defects_prevented=fixed, defects_reduced=reduced, new_in_B=worse, parts_changed=changed,
               silhouette_iou_vs_input=dict(A=silhouette_iou(raw, A), B=silhouette_iou(raw, B)),
               triangles=dict(A=int(sum(len(p.mesh.faces) for p in A.values())), B=int(sum(len(p.mesh.faces) for p in B.values()))))
    json.dump(res, open(os.path.join(out, f'{name}_ab.json'), 'w'), indent=1, default=float)
    print(json.dumps(dict(vehicle=name, metrics=metrics, worse_parts=len(worse_parts), A_defects=res['A']['defects'], B_defects=res['B']['defects'], prevented=len(fixed), reduced=len(reduced), new_in_B=len(worse),
                          changed=len(changed), iou=res['silhouette_iou_vs_input'], t=(res['A']['seconds'], res['B']['seconds']))))
    return res


if __name__ == '__main__':
    main(*sys.argv[1:4])
