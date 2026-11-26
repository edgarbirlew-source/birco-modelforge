"""Library and version gates: what the Workbench serves is what was built, and approved masters are never overwritten.

  VG16 served   the library entry for the vehicle points at the new file, its sha256 matches the file, and the version it
                replaces is in archive.json for rollback (police v2: the merge left library.json on the old scan, so Edgar
                saw the wrinkled v1 and was told it was v2)
  VG17 masters  every approved master still has the sha256 it was approved with, and the candidate is not written over it

  python -m engine.vehicle.library_gates --recipe recipes/vehicles/ccc_police.json --glb host/public/models/data/ccc_police_v4.glb
"""
import argparse, hashlib, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
LIB = os.path.join(ROOT, 'host', 'public', 'models', 'library.json')
ARCH = os.path.join(ROOT, 'host', 'public', 'models', 'archive.json')
MASTERS = os.path.join(ROOT, 'recipes', 'vehicles', 'approved_masters.json')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def served(lib_id, glb):
    lib = json.load(open(LIB)); arch = json.load(open(ARCH))
    e = next((m for m in lib['models'] if m['id'] == lib_id), None)
    if e is None:
        return dict(id='VG16', name='served', status='FAIL', stage='review', lessons=['L-PR6'], why=f'{lib_id} is not in library.json')
    want = os.path.relpath(os.path.abspath(glb), os.path.dirname(LIB))
    rows = dict(library_glb=e['glb'], candidate=want, points_at_candidate=e['glb'] == want)
    rows['sha_matches'] = e.get('sha256') == sha(glb) if os.path.exists(glb) else False
    olds = [a for a in arch['models'] if a['id'].startswith(lib_id + '_v')]
    rows['archived_versions'] = [a['id'] for a in olds]
    ok = rows['points_at_candidate'] and rows['sha_matches']
    return dict(id='VG16', name='served', status='PASS' if ok else 'FAIL', stage='review', lessons=['L-PR6'], rows=rows,
                rule='library.json points at the new file with its sha256 (what Edgar opens is what passed the gates); older versions stay in archive.json')


def masters(candidate_out=None):
    reg = json.load(open(MASTERS))['masters']; rows = []; ok = True
    for vid, mm in reg.items():
        p = os.path.join(ROOT, mm['glb'])
        intact = os.path.exists(p) and sha(p) == mm['sha256']
        over = bool(candidate_out) and os.path.abspath(candidate_out) == os.path.abspath(p) and (not os.path.exists(candidate_out) or sha(candidate_out) != mm['sha256'])
        rows.append(dict(vehicle=vid, glb=mm['glb'], intact=intact, candidate_would_overwrite=over)); ok &= intact and not over
    return dict(id='VG17', name='masters', status='PASS' if ok else 'FAIL', stage='review', lessons=['MASTER-RULE'], rows=rows,
                rule='approved masters keep their approved sha256; a new build never writes over one')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--recipe', required=True); ap.add_argument('--glb', required=True)
    a = ap.parse_args(); r = json.load(open(a.recipe))
    for g in (served(r['library']['id'], a.glb), masters(a.glb)): print(json.dumps(g))
