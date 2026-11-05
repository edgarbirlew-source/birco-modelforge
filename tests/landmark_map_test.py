"""MF-T29: every mapped landmark exists in the G3 object record and is applied in both assembly records."""
import json, os, sys
r = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(r, 'recon'))
_L = json.load(open(os.path.join(r, 'recon', 'landmark_map.json'))); M = _L['mapped']; MY = _L.get('mapped_by_year', {})
O = json.load(open(os.path.join(r, 'evidence/whole_truck_g3/f350_object_g3.json')))['points']
res = []
def t(n, c): res.append(bool(c)); print('PASS' if c else 'FAIL', n)
for k, m in M.items(): t(f'{k}: all landmarks exist', all(x in O for x in m['landmarks']))
for k, m in MY.items(): t(f'{k}: all landmarks exist', all(x in O for x in m['landmarks']))
for y in ('2024', '2026'):
    A = json.load(open(os.path.join(r, f'evidence/whole_truck_g3/f350_g3_assembly_{y}.json')))['parameters']
    for k, m in M.items():
        pm = next(e for e in A[k]['basis'] if e['kind'] == 'photo_mark')
        t(f'{y} {k}: landmarks applied', pm.get('landmarks') == m['landmarks'])
    for k, m in MY.items():
        if not k.endswith(y): continue
        pm = next(e for e in A[k]['basis'] if e['kind'] == 'photo_mark'); t(f'{y} {k}: landmarks applied', pm.get('landmarks') == m['landmarks'])
print(f'{sum(res)}/{len(res)} passed'); sys.exit(0 if all(res) else 1)
