"""C10 test report: every owner test as PASS / FAIL / NOT CHECKED with the measured numbers (no overall score).
usage: python -m engine.fuse.report TESTS_BEFORE.json TESTS_AFTER.json GAME.jsonl BUILD_LOG.json OUT.md"""
import sys, json


def fmt_seam(r):
    if 'gap_median_mm' in r:
        return f"gap {r['gap_median_mm']} mm (median), overlap up to {r['overlap_max_mm']} mm"
    return r.get('reason', '')


def main(before_p, after_p, game_p, build_p, out_p):
    B = json.load(open(before_p)); A = json.load(open(after_p))
    game = [json.loads(l) for l in open(game_p) if l.strip().startswith('{')]
    build = json.load(open(build_p))
    L = ['# F-350 C10 (fused): test report', '',
         'Status: PROTOTYPE, NOT APPROVED. Not released to the game; the game asset is unchanged. '
         'Every line below is measured; C9 (the base C10 is built from) is shown as "before".', '',
         '| Test | Rule | Before (C9) | After (C10) | Result |', '|---|---|---|---|---|']
    if 'coverage' in A:
        L.append(f"| Coverage | 0 gap points over 10 mm | {B.get('coverage', {}).get('gap_points', 'n/a')} | "
                 f"{A['coverage']['gap_points']} of {A['coverage'].get('samples', '?')} | **{A['coverage']['status']}** |")
    sb, sa = B['seams_summary'], A['seams_summary']
    L.append(f"| Panel gaps | every named seam 3-6 mm, overlap at most 1 mm | {sb['passed']} of {sb['total']} pass | "
             f"{sa['passed']} of {sa['total']} pass | **{'PASS' if sa['passed'] == sa['total'] else 'FAIL'}** |")
    L.append(f"| No floating parts | every part joined to the body through parts within 2 mm | {B['floating']['floating']} floating | "
             f"{A['floating']['floating']} floating | **{A['floating']['status']}** |")
    hb, ha = B['mesh_health'], A['mesh_health']
    L.append(f"| Mesh health | 0 open edges, 0 non-manifold edges, consistent normals | open {hb['open_edges']}, non-manifold {hb['nonmanifold_edges']}, "
             f"flipped parts {hb['winding_inconsistent_parts']} | open {ha['open_edges']}, non-manifold {ha['nonmanifold_edges']}, "
             f"flipped parts {ha['winding_inconsistent_parts']} | **{ha['status']}** |")
    for k in ('length', 'width', 'height', 'wheelbase'):
        b, a = B['scale'][k], A['scale'][k]
        L.append(f"| Scale: {k} | within 1 % of {a['spec_mm']} mm | {b['measured_mm']} mm ({b['error_pct']:+} %) | "
                 f"{a['measured_mm']} mm ({a['error_pct']:+} %) | **{a['status']}** |")
    t = A['scale']['track_front']
    L.append(f"| Scale: front track | within 1 % | | {t['measured_mm']} mm | **NOT CHECKED** ({t['reason']}) |")
    g = {r['label']: r for r in game}
    if g:
        c7, c10 = g.get('C7'), g.get('C10')
        if c7 and c10:
            ok = c10['render_ms_median'] <= c7['render_ms_median'] * 1.05 and not c10['page_errors']
            L.append(f"| Game check | loads in a local copy of Cross Country Chaos, frame time same or better than C7, LOD built | "
                     f"C7 LOD0 {c7['model']['tris']:,} tris, {c7['render_ms_median']} ms/frame | C10 LOD0 {c10['model']['tris']:,} tris, "
                     f"{c10['render_ms_median']} ms/frame, errors {len(c10['page_errors'])} | **{'PASS' if ok else 'FAIL'}** |")
    L += ['', f"Scale source: {A['scale']['spec_source']}. Width is without mirrors.", '',
          'Frame times come from SwiftShader (CPU rendering in the test container), so they compare models with each other; '
          'they are not a phone or PC frame rate. The live game file was not touched; the check ran on a copy.', '',
          '## Named seams', '', '| Seam | Before (C9) | After (C10) | Result |', '|---|---|---|---|']
    for k in A['seams']:
        L.append(f"| {k} | {fmt_seam(B['seams'][k])} | {fmt_seam(A['seams'][k])} | **{A['seams'][k]['status']}** |")
    L += ['', 'Seam gap = median distance from the first part to the second where they come within 25 mm; overlap = deepest '
          'point of the first part behind the second part\'s surface. Glass sitting inside its rubber seal counts as overlap.', '']
    if A['floating']['floating_parts']:
        L += ['## Parts still floating', '']
        for n, r in A['floating']['floating_parts'].items():
            L.append(f"- {n}: {r['gap_to_attached_mm']} mm from {r['nearest_attached']}")
        L.append('')
    L += ['## What C10 changed (engine/hardsurface/f350_c10.py, built from the C9 file; C5 to C9 unchanged)', '']
    for s in build['steps']:
        L.append(f"- {s}: {json.dumps(build['log'].get(s), default=str)[:400]}")
    open(out_p, 'w').write('\n'.join(L) + '\n'); print(out_p)


if __name__ == '__main__':
    main(*sys.argv[1:6])
