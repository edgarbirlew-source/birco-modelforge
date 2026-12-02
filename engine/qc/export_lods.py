"""Write High / Medium / Low (lod0 / lod1 / lod2) game copies of a ModelForge master GLB.

Workbench and review keep the master. This tool only writes lighter game files; it
never overwrites the input. Vehicles with named wheel nodes should keep using
game_export.py (same ratios, plus wheel packing). Use this for characters, scenery
and other props.

usage: python export_lods.py IN.glb OUT_DIR NAME [--kind character|prop|vehicle]
       python export_lods.py --self-test

BUDGET=N (env or --budget) caps the High (lod0) triangle count. Defaults by kind:
  vehicle 200000, character 200000, prop 80000.
Medium is 45% of that cap, Low 18%, matching game_export.py.
"""
from __future__ import annotations

import argparse, json, os, sys, tempfile
from pathlib import Path

RATIOS = (('lod0', 1.0), ('lod1', 0.45), ('lod2', 0.18))
DEFAULT_BUDGET = {'vehicle': 200000, 'character': 200000, 'prop': 80000}


def _simplify(mesh, ratio):
    import numpy as np
    import trimesh
    import fast_simplification as fs
    if ratio >= 1 or len(mesh.faces) <= 200:
        return mesh
    v, f = fs.simplify(mesh.vertices.astype(np.float32), mesh.faces.astype(np.int32), target_reduction=1 - ratio)
    out = trimesh.Trimesh(v, f, process=False)
    vis = getattr(mesh, 'visual', None)
    if vis is not None:
        try:
            out.visual = vis
        except Exception:
            pass
    return out


def _geometries(scene):
    import trimesh
    if isinstance(scene, trimesh.Trimesh):
        return [('mesh', scene)]
    parts = []
    for name in scene.graph.nodes_geometry:
        T, g = scene.graph[name]
        m = scene.geometry[g].copy()
        m.apply_transform(T)
        parts.append((name, m))
    return parts or [('mesh', next(iter(scene.geometry.values())))]


def _count(parts):
    return int(sum(len(m.faces) for _, m in parts))


def _budget_ratio(total, cap):
    if not cap or total <= cap:
        return 1.0
    return cap / total


def export_lods(src, out_dir, name, kind='prop', budget=None):
    import trimesh
    kind = kind if kind in DEFAULT_BUDGET else 'prop'
    cap = int(budget if budget is not None else os.environ.get('BUDGET', DEFAULT_BUDGET[kind]))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scene = trimesh.load(src, force='scene')
    base_parts = _geometries(scene)
    total = _count(base_parts)
    high_keep = _budget_ratio(total, cap)
    report = {'source': str(src), 'kind': kind, 'budget': cap, 'master_tris': total, 'lods': {}}
    for lod, ratio in RATIOS:
        keep = min(1.0, high_keep * ratio)
        sc = trimesh.Scene()
        info = {}
        for n, m in base_parts:
            simp = _simplify(m.copy(), keep)
            sc.add_geometry(simp, node_name=n, geom_name=n)
            info[n] = int(len(simp.faces))
        path = out / f'{name}_{lod}.glb'
        sc.export(path)
        tris = sum(info.values())
        report['lods'][lod] = {
            'file': path.name, 'bytes': path.stat().st_size, 'tris': int(tris),
            'parts': info, 'keep': keep,
            'within_budget': bool(tris <= cap * ratio + max(20, cap * ratio * 0.08)),
        }
    (out / f'{name}_lods.json').write_text(json.dumps(report, indent=1))
    return report


def _self_test():
    import numpy as np
    import trimesh
    # A dense icosphere: enough faces for the simplifier to have something to do.
    mesh = trimesh.creation.icosphere(subdivisions=4)
    assert len(mesh.faces) > 1000, len(mesh.faces)
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / 'master.glb'
        mesh.export(src)
        out = Path(td) / 'out'
        cap = 2000
        rep = export_lods(src, out, 'probe', kind='prop', budget=cap)
        assert rep['master_tris'] == len(mesh.faces), rep
        t0, t1, t2 = (rep['lods'][k]['tris'] for k in ('lod0', 'lod1', 'lod2'))
        assert t0 <= cap + 80, (t0, cap, rep)
        assert t1 < t0, (t1, t0)
        assert t2 < t1, (t2, t1)
        # Medium and Low should land near 45% and 18% of the High cap, not of the master.
        assert t1 <= cap * 0.45 + 120, (t1, cap)
        assert t2 <= cap * 0.18 + 80, (t2, cap)
        for lod in ('lod0', 'lod1', 'lod2'):
            assert (out / f'probe_{lod}.glb').is_file()
        print(json.dumps({k: v['tris'] for k, v in rep['lods'].items()}))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('src', nargs='?')
    p.add_argument('out_dir', nargs='?')
    p.add_argument('name', nargs='?')
    p.add_argument('--kind', choices=sorted(DEFAULT_BUDGET), default='prop')
    p.add_argument('--budget', type=int, default=None)
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args(argv)
    if args.self_test:
        return _self_test()
    if not (args.src and args.out_dir and args.name):
        p.error('IN.glb OUT_DIR NAME are required, or pass --self-test')
    rep = export_lods(args.src, args.out_dir, args.name, kind=args.kind, budget=args.budget)
    print(json.dumps({k: v['tris'] for k, v in rep['lods'].items()}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
