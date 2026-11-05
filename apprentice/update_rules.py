"""Adds the Apprentice rules (MF-R006..R016) to apprentice/rules.json and fills their generalisation counts from the
unseen-vehicle transfer tests (evidence/apprentice_transfer/*_ab.json), then writes apprentice/transfer_results.json
for build_corrections.py. A rule counts as tested on an asset when that asset went through A and B; 'caught' = defects
it found there, 'repaired' = issues B fixed, 'made_worse' = rule/part pairs with more issues in B than A.
usage: python apprentice/update_rules.py"""
import json, os, glob
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..')
NEW = [
 ('MF-R006', 'Open boundaries judged after a position weld; small holes filled only where the fill adds no fold', 'COR-008 rear fenders/arches; v2 from the Chevy transfer test'),
 ('MF-R007', 'Collapsed faces removed only if no hole opens; needle triangles reported', 'COR-009 CSG faces'),
 ('MF-R008', 'Floating fragments judged after welding and only when clear of everything', 'COR-025 window frames'),
 ('MF-R009', 'Overlaps sampled both ways; the less visible part gives way (lift or axis compression), guarded against mesh damage', 'COR-011/012/019/021/024/026'),
 ('MF-R010', 'Closed parts with negative volume are flipped', 'COR-010 double flip'),
 ('MF-R011', 'Ray probes find slots, pockets and see-through gaps between panels', 'COR-004/005/017/020'),
 ('MF-R012', 'Knife edges: a sheet folded back on itself (projecting strips, flaps)', 'COR-006, COR-027'),
 ('MF-R013', 'Parts outside the declared change set must not change; restored from the baseline', 'COR-013 C4 drift'),
 ('MF-R014', 'Left/right pairs must mirror', 'COR-023 mirrors'),
 ('MF-R015', 'Coarse facets on curved panels', 'COR-016, COR-028 A-pillars'),
 ('MF-R016', 'Every part must touch another part (mirrors, trim, liners)', 'COR-029 mirror mounts'),
]
REPAIR = {'MF-R006', 'MF-R007', 'MF-R008', 'MF-R009', 'MF-R010', 'MF-R013'}
rules = json.load(open(os.path.join(D, 'rules.json')))
rules = [r for r in rules if r['id'] not in {n[0] for n in NEW}]
abs_ = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(R, 'evidence', 'apprentice_transfer', '*_ab.json')))]
tr = {}
for rid, title, origin in NEW:
    g = dict(unseen_assets_tested=0, assets=[], caught=0, repaired=0, new_defects=0, new_warnings=0, missed='unknown: no owner review of these assets yet',
             note='chevy excluded: it was used to make rules v2 (see docs/APPRENTICE_ENGINE.md)')
    for a in abs_:
        if a['vehicle'] == 'chevy': continue
        g['unseen_assets_tested'] += 1; g['assets'].append(a['vehicle'])
        g['caught'] += sum(s['count'] for s in a['A']['summary'] if s['rule'] == rid and s['severity'] == 'defect')
        g['repaired'] += sum(1 for x in a['B']['repairs'] if x['rule'] == rid and x.get('moved', True) is not None and x.get('loops_filled', 1) != 0)
        mine = {x.get('part') or x.get('moved') for x in a['B']['repairs'] if x['rule'] == rid}
        for w in a['parts_worse_by_metric']:
            if w['part'] in mine:
                if w['metric'] in ('open_edges', 'degenerate'): g['new_defects'] += 1
                else: g['new_warnings'] += 1
    rules.append(dict(id=rid, title=title, origin_correction=origin, check=f'engine/apprentice/rules.py ({rid})',
                      repair='automatic, guarded' if rid in REPAIR else 'none: reported to the owner',
                      test='tests/apprentice_test.py', evidence='evidence/apprentice_transfer/', generalisation=g))
    if rid in REPAIR or True:
        tr[rid] = dict(rule=rid, assets=g['assets'], caught=g['caught'], repaired=g['repaired'], new_defects=g['new_defects'],
                       new_warnings=g['new_warnings'], improved=g['repaired'] > 0 and g['new_defects'] == 0)
json.dump(rules, open(os.path.join(D, 'rules.json'), 'w'), indent=1)
json.dump(tr, open(os.path.join(D, 'transfer_results.json'), 'w'), indent=1)
print(json.dumps(tr, indent=0))
