"""Honest records for the vehicle gates.

  replay    STORED CORRECTION HISTORY. Runs the gates on every past version of the vehicles the rules were written
            from (hot rod v1-v4, police v1-v4) and checks: does each version Edgar rejected fail the gate written for his
            complaint, and which gates fire on versions he accepted (false alarms or defects nobody called out).
            This only proves the rules remember; it is not evidence that new vehicles come out right.
  unseen    DEMONSTRATED IMPROVEMENT. A vehicle not used to write the rules is built once (its first run) and gated with the
            rules frozen at RULES_COMMIT. The first-run pass rate is counted only over these.

  python -m engine.vehicle.first_run replay --out evidence/vehicle_first_run/replay.json
  python -m engine.vehicle.first_run unseen --vehicle ccc_monster --glb FILE --recipe recipes/vehicles/ccc_monster.json --built-by "thread ..." 
"""
import argparse, json, os, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, ROOT)
from engine.vehicle import gates as G  # noqa: E402

LESSONS = os.path.join(ROOT, 'apprentice', 'defects', 'vehicle_review_lessons.json')
RECORD = os.path.join(ROOT, 'apprentice', 'vehicle_first_runs.json')
SEEN = ['ccc_hotrod', 'ccc_police']


def replay(out):
    lessons = {l['id']: l for l in json.load(open(LESSONS))['lessons']}
    rows = []
    for vid in SEEN:
        rp = os.path.join(ROOT, 'recipes', 'vehicles', vid + '.json'); r = json.load(open(rp))
        for h in r['history']:
            res = G.run(os.path.join(ROOT, h['glb']), rp)
            fails = {g['id'] for g in res['gates'] if g['status'] == 'FAIL' and g['stage'] == 'review'}
            want = sorted({gid for lid in h['lessons'] for gid in lessons[lid]['gates'] if gid.startswith('VG')})
            caught = [l for l in h['lessons'] if set(g for g in lessons[l]['gates'] if g.startswith('VG')) & fails]
            missed = [l for l in h['lessons'] if l not in caught and any(g.startswith('VG') and g not in ('VG16',) for g in lessons[l]['gates'])]
            rows.append(dict(vehicle=vid, version=h['version'], edgar=h['review'], words=h.get('edgar'), lessons=h['lessons'],
                             caught=caught, missed=missed, gates_failing=sorted(fails),
                             extra=sorted(fails - set(want))))
    rej = [x for x in rows if x['edgar'] == 'rejected']
    n_l = sum(len([l for l in x['lessons'] if l != 'L-PR6']) for x in rej); n_c = sum(len([l for l in x['caught'] if l != 'L-PR6']) for x in rej)
    summ = dict(kind='stored correction history (NOT demonstrated improvement)', ran=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()),
                rejected_versions=len(rej), complaints=n_l, complaints_caught_by_a_gate=n_c,
                rejected_versions_blocked=sum(bool(x['gates_failing']) for x in rej), rows=rows,
                note='L-PR6 (library pointing at the old file) is checked by VG16 at publish time, not on the model file.')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); json.dump(summ, open(out, 'w'), indent=1)
    return summ


def unseen(vehicle, glb, recipe, built_by, lod=None):
    rec = json.load(open(RECORD))
    res = G.run(glb, recipe, lod)
    commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    entry = dict(vehicle=vehicle, glb=os.path.relpath(os.path.abspath(glb), ROOT), built_by=built_by, gated=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()),
                 rules_commit_when_gated=commit, rules_frozen_at=rec['rules_frozen_at'], first_run_all=res['all'], failed=res['failed'],
                 passed=res['passed'], gates=len(res['gates']) - len(res['skipped']), warnings=res['warnings'])
    rec['unseen'] = [u for u in rec['unseen'] if not (u['vehicle'] == vehicle and u['glb'] == entry['glb'])] + [entry]
    n = len(rec['unseen']); p = sum(u['first_run_all'] == 'PASS' for u in rec['unseen'])
    rec['first_run_pass_rate'] = f'{p}/{n}' if n else 'no unseen vehicle gated yet'
    json.dump(rec, open(RECORD, 'w'), indent=1)
    return entry


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    a1 = sp.add_parser('replay'); a1.add_argument('--out', default=os.path.join(ROOT, 'evidence', 'vehicle_first_run', 'replay.json'))
    a2 = sp.add_parser('unseen'); a2.add_argument('--vehicle', required=True); a2.add_argument('--glb', required=True)
    a2.add_argument('--recipe', required=True); a2.add_argument('--built-by', required=True); a2.add_argument('--lod')
    a = ap.parse_args()
    if a.cmd == 'replay':
        s = replay(a.out)
        print(f"{s['complaints_caught_by_a_gate']}/{s['complaints']} of Edgar's complaints caught; {s['rejected_versions_blocked']}/{s['rejected_versions']} rejected versions blocked")
        for x in s['rows']: print(f" {x['vehicle']} {x['version']:3s} {x['edgar']:9s} caught {x['caught']} missed {x['missed']} extra {x['extra']}")
    else:
        print(json.dumps(unseen(a.vehicle, a.glb, a.recipe, a.built_by, a.lod), indent=1))
