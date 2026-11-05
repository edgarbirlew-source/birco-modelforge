"""MF-T29: attach landmark ids from recon/landmark_map.json to the photo_mark basis entry of each mapped parameter (idempotent).
usage: python recon/apply_landmark_map.py assembly.json object_record.json"""
import json, sys, os
here = os.path.dirname(os.path.abspath(__file__))
_L = json.load(open(os.path.join(here, 'landmark_map.json')))
M = {**_L['mapped'], **_L.get('mapped_by_year', {})}
def apply(params, points):
    n = 0
    for name, m in M.items():
        p = params.get(name)
        if not p or not isinstance(p.get('basis'), list): continue
        bad = [x for x in m['landmarks'] if x not in points]
        if bad: raise SystemExit(f'{name}: landmark(s) not in object record: {bad}')
        pm = next((e for e in p['basis'] if e.get('kind') == 'photo_mark'), None)
        if pm is None: continue
        if pm.get('landmarks') != m['landmarks']: pm['landmarks'] = list(m['landmarks']); n += 1
    return n
if __name__ == '__main__':
    A = json.load(open(sys.argv[1])); O = json.load(open(sys.argv[2]))
    n = apply(A['parameters'], O['points']); json.dump(A, open(sys.argv[1], 'w'), indent=1)
    print(sys.argv[1], n, 'parameters updated')
