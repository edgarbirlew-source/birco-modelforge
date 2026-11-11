"""Reconcile the defect register with every committed F-350 candidate.

Runs the same Apprentice detectors on each candidate (C, Cleaned, C4, C5, C6, C7, C8, C9), measures every register check, and
classifies each defect: previously reported, previously claimed fixed, newly introduced (in which version), never
resolved, or recurring (claimed fixed, then failing again later).

usage: python apprentice/defect_history.py REGISTER.json OUT_DIR
Issue lists are cached in OUT_DIR/issues_<version>.json so later runs and the regression gate can reuse them."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine.apprentice import geom
from engine.apprentice.pipeline import inspect
from engine.apprentice.regression import measure

VERSIONS = [('C', 'evidence/f350_correction/f350_candidate_C.glb'),
            ('Cleaned', 'evidence/f350_correction/cleanup/f350_candidate_C_cleanup.glb'),
            ('C4', 'evidence/f350_correction/c4/f350_candidate_C4.glb'),
            ('C5', 'evidence/f350_correction/c5/f350_candidate_C5.glb'),
            ('C6', 'evidence/f350_correction/c6/f350_candidate_C6.glb'),
            ('C7', 'evidence/f350_correction/c7/f350_candidate_C7.glb'),
            ('C8', 'evidence/f350_correction/c8/f350_candidate_C8.glb'),
            ('C9', 'evidence/f350_correction/c9/f350_candidate_C9.glb')]
NOTE = {'C4': 'rejected by the owner (design drift); not in the C5 line, shown for completeness',
        'C7': 'rejected by the owner 2026-11-05', 'C8': 'draft, blocked by the regression gate', 'C9': 'draft, blocked by the regression gate'}


def issues_for(v, path, out):
    cache = os.path.join(out, f'issues_{v}.json')
    if os.path.exists(cache): return json.load(open(cache))
    parts = geom.load(path)[0]
    iss = inspect(parts, dict(baseline=None, change_set=None, locked=[], asymmetric=()))
    json.dump(iss, open(cache, 'w'), default=float); return iss


def classify(d, fails):
    """fails: version -> bool (True = a check fails), in version order (C4 left out: rejected side branch)"""
    line = [v for v, _ in VERSIONS if v != 'C4' and v in fails and fails[v] is not None]
    seen = [v for v in line if fails[v]]
    out = dict(previously_reported=any('2026-11-05' not in r for r in d['owner_reports']) and bool(d['owner_reports']),
               previously_claimed_fixed=bool(d['claimed_fixed_in']), first_failing=seen[0] if seen else None)
    if not seen:
        out['history'] = 'passes in every version'
    elif seen[0] != line[0] and not fails[line[0]]:
        out['history'] = f'introduced in {seen[0]}'
    else:
        out['history'] = 'present since C'
    if seen and all(fails[v] for v in line[line.index(seen[0]):]):
        out['history'] += ', never resolved'
    elif seen:
        gaps = [v for v in line[line.index(seen[0]):] if not fails[v]]
        back = [v for v in line if fails[v] and gaps and line.index(v) > line.index(gaps[0])]
        if back: out['history'] += f', passed in {gaps[0]}, failed again in {back[0]}'
        elif gaps: out['history'] += f', resolved in {gaps[0]}'
    claimed = [c.split(' ')[0] for c in d['claimed_fixed_in']]
    rec = [v for v in line if v in claimed]
    out['recurring_after_claim'] = bool(rec) and any(fails[v] for v in line if line.index(v) >= line.index(rec[0]))
    return out


def main(reg_path, out):
    os.makedirs(out, exist_ok=True)
    R = json.load(open(reg_path))
    ref = geom.load(R['reference_candidate'])[0]
    rows = {}
    for v, path in VERSIONS:
        iss = issues_for(v, path, out); parts = geom.load(path)[0]
        for d in R['defects']:
            vals = [measure(c, iss, parts, ref)[0] for c in d['checks']]
            fail = any(x is not None and x > c.get('max', 0) for x, c in zip(vals, d['checks']))
            if d['id'] == 'F350-D030': vals, fail = [None], None     # needs a baseline and a change set: gate only
            rows.setdefault(d['id'], {})[v] = dict(values=vals, fails=fail)
    res = []
    for d in R['defects']:
        h = rows[d['id']]
        c = classify(d, {v: h[v]['fails'] for v in h}) if d['id'] != 'F350-D030' else dict(history='checked by the gate against each baseline')
        res.append(dict(id=d['id'], title=d['title'], checks=[c_['what'] for c_ in d['checks']], by_version=h, **c))
    json.dump(dict(register=reg_path, versions=[v for v, _ in VERSIONS], notes=NOTE, defects=res), open(os.path.join(out, 'history.json'), 'w'), indent=1, default=float)
    for r in res:
        print(r['id'], '|', r.get('history'), '|', ' '.join(f"{v}:{'F' if r['by_version'][v]['fails'] else ('.' if r['by_version'][v]['fails'] is False else '-')}" for v, _ in VERSIONS))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
