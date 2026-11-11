"""Apprentice pass: inspect -> repair what can be repaired without changing the intended shape -> inspect again ->
report only what is left for the owner.

usage: python -m engine.apprentice.pipeline IN.glb OUT.glb REPORT.json [--baseline BASE.glb --change 'pat,pat']
                                            [--locked 'pat,pat'] [--no-repair] [--rules MF-R006,...]
  --baseline/--change  the previous version and the parts this version was meant to change (glob patterns);
                       any other part that differs is restored (MF-R013)
  --locked             parts the overlap repair may never move
  --no-repair          inspect only (pipeline A in an A/B comparison)
The report never blends measurements into a score: it lists counts per rule and category, the repairs made, and the
remaining issues."""
import sys, os, json, time, fnmatch, argparse, subprocess
from collections import Counter
import numpy as np
from . import geom
from .rules import RULES

REPAIR_ORDER = ['MF-R013', 'MF-R010', 'MF-R007', 'MF-R008', 'MF-R006', 'MF-R009']


def inspect(parts, ctx, only=None):
    issues = []
    for rid, det, _ in RULES:
        if only and rid not in only: continue
        t = time.time(); found = det(parts, **ctx)
        for f in found: f['t_s'] = round(time.time() - t, 2)
        issues += found
    return issues


def summary(issues):
    c = Counter((i['rule'], i['category'], i['severity']) for i in issues)
    return [dict(rule=r, category=k, severity=s, count=n) for (r, k, s), n in sorted(c.items())]


def run(src, dst=None, report=None, baseline=None, change=None, locked=(), repair=True, only=None, asymmetric=()):
    t0 = time.time()
    parts, scene = geom.load(src)
    base = geom.load(baseline)[0] if baseline else None
    lockset = [n for n in parts if any(fnmatch.fnmatch(n, p) for p in locked)]
    ctx = dict(baseline=base, change_set=change, locked=lockset, asymmetric=asymmetric)
    before = inspect(parts, ctx, only)
    log = []
    if repair:
        fixers = {rid: fx for rid, _, fx in RULES if fx}; dets = {rid: d for rid, d, _ in RULES}
        for rid in REPAIR_ORDER:
            if only and rid not in only: continue
            mine = [i for i in before if i['rule'] == rid and i['repairable']]
            if not mine: continue
            # re-detect just before repairing: an earlier repair may have changed this rule's findings
            cur = [i for i in dets[rid](parts, **ctx) if i['repairable']]
            if change and rid != 'MF-R013':
                # with a declared change set, repairs touch only parts inside it; the rest is reported, not edited
                inset = lambda n: any(fnmatch.fnmatch(n, p) for p in change)
                cur = [i for i in cur if inset(i.get('mover') or i['parts'][0])]
            if cur: log += fixers[rid](parts, cur, **({'baseline': base} if rid == 'MF-R013' else {}))
    after = inspect(parts, ctx, only) if repair else before
    if dst and repair: geom.save(parts, scene, dst)
    rep = dict(source=src, output=dst if repair else None, baseline=baseline, change_set=change, repair=repair,
               engine_commit=_commit(), seconds=round(time.time() - t0, 1),
               before=summary(before), repairs=log, after=summary(after),
               owner_review=[i for i in after if i['severity'] in ('defect', 'warning')],
               counts=dict(before=len(before), after=len(after), defects_before=sum(i['severity'] == 'defect' for i in before),
                           defects_after=sum(i['severity'] == 'defect' for i in after)))
    if report: json.dump(rep, open(report, 'w'), indent=1, default=float)
    return rep


def _commit():
    try:
        return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=os.path.dirname(__file__), text=True).strip()
    except Exception:
        return None


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('report')
    ap.add_argument('--baseline'); ap.add_argument('--change'); ap.add_argument('--locked', default='')
    ap.add_argument('--no-repair', action='store_true'); ap.add_argument('--rules'); ap.add_argument('--asymmetric', default='')
    a = ap.parse_args()
    r = run(a.src, a.dst, a.report, a.baseline, a.change.split(',') if a.change else None,
            [x for x in a.locked.split(',') if x], not a.no_repair, a.rules.split(',') if a.rules else None,
            [x for x in a.asymmetric.split(',') if x])
    print(json.dumps(dict(counts=r['counts'], seconds=r['seconds'], repairs=len(r['repairs'])), indent=0))
    for s in r['after']: print(s)
