"""Defect register and regression gate.

A vehicle's register (apprentice/defects/<asset>.json) gives every owner-marked or previously corrected defect a
persistent id, the parts it concerns, where it is, what the geometry should be, and one or more measurable checks.
This module measures every check on a candidate, works out each defect's status and decides whether the candidate
may go forward.

Statuses (the only four):
  OPEN                    the defect is there, or nobody has fixed it on purpose
  FIXED_AWAITING_REVIEW   a candidate fixed it on purpose (its change log names the id) and every check passes;
                          this is a developer claim, nothing more
  VERIFIED                set only from an owner message id in the register (`verified_by`); code never sets it
  REGRESSED               it was FIXED_AWAITING_REVIEW or VERIFIED in an earlier candidate and a check fails again

Gate: the candidate is BLOCKED when
  - any defect is REGRESSED, or
  - a check marked critical measures worse than on the baseline candidate, or
  - a whole-vehicle measure (open edges, overlaps, gaps and see-throughs, knife edges, detached parts, collapsed
    faces, parts changed outside the change set) is worse than on the baseline,
unless the register lists an owner-approved exception (`exceptions`: id, check, owner message id).

Without a register (any other vehicle) only the whole-vehicle measures and the location-matched comparison against
the baseline run: an issue cluster of a critical rule that is new at a place where the baseline had none is a new
defect and blocks the candidate. That is how a correction made on one vehicle keeps protecting the next one.

usage: python -m engine.apprentice.regression CANDIDATE.glb OUT.json [--register R.json] [--baseline B.glb]
          [--change 'pat,..'] [--addresses 'F350-D001,..'] [--label C8] [--write-status]
"""
import sys, os, json, fnmatch, argparse, time
import numpy as np, trimesh
from . import geom
from .pipeline import inspect, _commit
from .rules import KNIFE_DEG, NEEDLE_ASPECT, WHEEL_PREFIX

STATUSES = ('OPEN', 'FIXED_AWAITING_REVIEW', 'VERIFIED', 'REGRESSED')
VIEW_AXIS = {'front': 2, 'rear': 2, 'left': 0, 'right': 0, 'top': 1}
MATCH_DIST = 0.06            # m: an issue within this distance (probe axis ignored for gaps) of a baseline issue is the same one
CRITICAL_RULES = ('MF-R006', 'MF-R009', 'MF-R011', 'MF-R016', 'MF-R013', 'MF-R017')


# ------------------------------------------------------------------ selection and metrics
def _match_parts(names, pats, mode='any'):
    hit = [any(n.startswith(p) or fnmatch.fnmatch(n, p) for n in names) for p in pats]
    return all(hit) if mode == 'all' else any(hit)


def _in_region(pt, reg, mirror_x, skip_axis=None):
    if reg is None: return True
    p = np.array(pt, float)
    if mirror_x: p[0] = abs(p[0])
    lo, hi = np.array(reg[0], float), np.array(reg[1], float)
    ok = (p >= lo - 1e-9) & (p <= hi + 1e-9)
    if skip_axis is not None: ok[skip_axis] = True
    return bool(ok.all())


def select(issues, chk):
    out = []
    for i in issues:
        if i['rule'] != chk['rule']: continue
        if chk.get('category') and i['category'] != chk['category']: continue
        if i['severity'] not in chk.get('severity', ['defect', 'warning']): continue
        if chk.get('parts') and not _match_parts(i['parts'], chk['parts'], chk.get('parts_mode', 'any')): continue
        m = i.get('measure', {})
        if chk.get('views') and m.get('view') not in chk['views']: continue
        ax = VIEW_AXIS.get(m.get('view')) if i['rule'] == 'MF-R011' else None
        if not _in_region(i['where'], chk.get('region'), chk.get('mirror_x', False), ax): continue
        out.append(i)
    return out


def _part_faces(parts, pats, reg, mirror_x, fn):
    tot = 0.0
    for n, p in parts.items():
        if n.startswith(WHEEL_PREFIX) or not _match_parts([n], pats): continue
        tot += fn(p.welded, reg, mirror_x)
    return tot


def _knife_len(w, reg, mirror_x):
    if len(w.faces) < 2: return 0.0
    sel = np.degrees(w.face_adjacency_angles) > KNIFE_DEG
    if not sel.any(): return 0.0
    e = w.face_adjacency_edges[sel]; a, b = w.vertices[e[:, 0]], w.vertices[e[:, 1]]
    mid = (a + b) / 2; L = np.linalg.norm(a - b, axis=1)
    keep = np.array([_in_region(m, reg, mirror_x) for m in mid])
    return float(L[keep].sum())


def _needles(w, reg, mirror_x):
    f = w.faces; area = w.area_faces
    e = np.linalg.norm(w.vertices[f[:, [1, 2, 0]]] - w.vertices[f], axis=2)
    asp = e.max(1) ** 2 / np.maximum(2 * area, 1e-18)
    sel = (area > 1e-12) & (asp > NEEDLE_ASPECT)
    if not sel.any(): return 0
    c = w.triangles_center[sel]
    return float(sum(_in_region(x, reg, mirror_x) for x in c))


def measure(chk, issues, parts, ref_parts=None):
    """one number per check (lower is better), plus the matching issues for the report"""
    kind = chk.get('metric', 'count')
    if kind == 'knife_length_m':
        return round(_part_faces(parts, chk['parts'], chk.get('region'), chk.get('mirror_x', False), _knife_len), 3), []
    if kind == 'needles':
        return int(_part_faces(parts, chk['parts'], chk.get('region'), chk.get('mirror_x', False), _needles)), []
    if kind == 'offset_cm':
        # largest move of the matching parts' bounds against the reference candidate (parts that must stay on marks)
        if ref_parts is None: return None, []
        worst = 0.0
        for n, p in parts.items():
            if not _match_parts([n], chk['parts']) or n not in ref_parts: continue
            worst = max(worst, float(np.abs(p.welded.bounds - ref_parts[n].welded.bounds).max()) * 100)
        return round(worst, 2), []
    if kind == 'mark_excess_cm':
        # distance from each photo mark to the parts that must sit on it, minus the limit for that mark (cm);
        # the check passes when no mark is beyond its limit
        worst = -1e9
        for mk in chk['marks']:
            tgt = [trimesh.Trimesh(p.welded.vertices, p.welded.faces, process=False) for n, p in parts.items() if _match_parts([n], mk['parts'])]
            if not tgt: return None, []
            tgt = trimesh.util.concatenate(tgt)
            for s in ((1, -1) if abs(mk['xyz'][0]) > 0.05 else (1,)):
                q = np.array(mk['xyz'], float) * [s, 1, 1]
                d = float(trimesh.proximity.closest_point(tgt, [q])[1][0]) * 100
                worst = max(worst, d - mk['limit_cm'])
        return round(worst, 2), []
    if kind == 'relief_shortfall_mm':
        # a raised or recessed feature measured by ray pairs: ray a must hit the parts sooner than ray b by min_mm
        # (a on the feature, b beside or inside it); value = the largest shortfall (0 = every pair has its relief)
        tgt = [trimesh.Trimesh(p.welded.vertices, p.welded.faces, process=False) for n, p in parts.items() if _match_parts([n], chk['parts'])]
        if not tgt: return float(max(q['min_mm'] for q in chk['pairs'])), []
        I = trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.util.concatenate(tgt)); worst = 0.0
        for q in chk['pairs']:
            for sx in ((1, -1) if chk.get('mirror_x') else (1,)):
                t = []
                for r in (q['a'], q['b']):
                    o = np.array(r['o'], float) * [sx, 1, 1]; d = np.array(r['d'], float) * [sx, 1, 1]
                    loc, _, _ = I.intersects_location([o], [d])
                    t.append(float(((loc - o) @ d).min()) if len(loc) else None)
                rel = (t[1] - t[0]) * 1000 if None not in t else -1e9
                worst = max(worst, q['min_mm'] - rel)
        return round(max(worst, 0.0), 1), []
    if kind == 'part_count_shortfall':
        n = sum(1 for k in parts if _match_parts([k], chk['parts']))
        return max(0, chk['min'] - n), []
    sel = select(issues, chk)
    if kind == 'count': return len(sel), sel
    key = {'area_cm2': 'area_cm2', 'length_m': 'length_m', 'depth_mm': 'depth_mm', 'gap_mm': 'gap_mm', 'edges': 'edges'}[kind]
    vals = [i['measure'].get(key) for i in sel]
    vals = [200.0 if v == '>200' else float(v) for v in vals if v is not None]
    if kind in ('depth_mm', 'gap_mm'): return (round(max(vals), 1) if vals else 0.0), sel
    return round(sum(vals), 3), sel


# ------------------------------------------------------------------ whole-vehicle measures and location matching
def vehicle_measures(issues, parts):
    def s(rule, sev=('defect',), key=None, cat=None):
        sel = [i for i in issues if i['rule'] == rule and i['severity'] in sev and (cat is None or i['category'] == cat)]
        return len(sel) if key is None else round(sum(float(i['measure'].get(key) or 0) for i in sel), 3)
    knife = sum(_knife_len(p.welded, None, False) for n, p in parts.items() if not n.startswith(WHEEL_PREFIX))
    return {
        'open_edges': s('MF-R006', ('defect', 'warning', 'note'), 'edges'),
        'overlaps_over_12mm': s('MF-R009'),
        'gap_and_see_through_area_cm2': s('MF-R011', ('defect',), 'area_cm2'),
        'knife_edge_length_m': round(knife, 3),
        'detached_parts': s('MF-R016'),
        'collapsed_face_groups': s('MF-R007', cat='degenerate_faces'),
        'inverted_parts': s('MF-R010'),
        'changed_outside_change_set': s('MF-R013', ('defect', 'warning', 'note')),
        'coincident_surface_area_cm2': s('MF-R017', ('defect',), 'area_cm2'),
    }


VEHICLE_TOL = {'knife_edge_length_m': 0.01, 'gap_and_see_through_area_cm2': 0.0, 'coincident_surface_area_cm2': 50.0}   # R017 is deterministic; 50 cm2 absorbs re-clustering when a neighbouring patch changes


def _key_point(i):
    p = np.array(i['where'], float)
    ax = VIEW_AXIS.get(i.get('measure', {}).get('view')) if i['rule'] == 'MF-R011' else None
    return p, ax


def new_issues(issues, base_issues, rules=CRITICAL_RULES, changed=None):
    """issues of a critical rule (severity defect) with no baseline issue of the same rule and category near them.
    With `changed` (names of parts that differ from the baseline), only issues touching a changed part count: two
    unchanged parts cannot have created a new defect between them (MF-R013 guards the unchanged parts themselves).
    Patch-type findings (coincident surfaces) match on the part pair within 0.15 m, since their cluster centres move
    when a neighbouring patch grows or shrinks."""
    out = []
    for i in issues:
        if i['rule'] not in rules or i['severity'] != 'defect' or i['rule'] == 'MF-R013': continue
        if changed is not None and not any(p in changed for p in i['parts']): continue
        p, ax = _key_point(i); found = False
        for b in base_issues:
            if b['rule'] != i['rule'] or b['category'] != i['category']: continue
            q, _ = _key_point(b); d = p - q
            if ax is not None: d[ax] = 0
            lim = MATCH_DIST
            if i['rule'] == 'MF-R017':
                if sorted(b['parts']) != sorted(i['parts']): continue
                lim = 0.15
            if np.linalg.norm(d) < lim: found = True; break
        if not found: out.append(i)
    return out


# ------------------------------------------------------------------ status
def next_status(prev, passed, addressed, verified):
    if verified and passed: return 'VERIFIED'
    if prev in ('VERIFIED', 'FIXED_AWAITING_REVIEW', 'REGRESSED'):
        return 'REGRESSED' if not passed else ('FIXED_AWAITING_REVIEW' if prev != 'VERIFIED' else 'VERIFIED')
    # OPEN: passing checks alone is not a fix; only a candidate that set out to fix it can claim it
    return 'FIXED_AWAITING_REVIEW' if (passed and addressed) else 'OPEN'


def evaluate(cand, register=None, baseline=None, change=None, addresses=(), label=None, issues=None, base_issues=None):
    t0 = time.time()
    parts = geom.load(cand)[0]
    base = geom.load(baseline)[0] if baseline else None
    ctx = dict(baseline=base, change_set=change, locked=[], asymmetric=tuple(register.get('asymmetric', ())) if register else ())
    if issues is None: issues = inspect(parts, ctx)
    if base is not None and base_issues is None:
        base_issues = inspect(base, dict(baseline=None, change_set=None, locked=[], asymmetric=ctx['asymmetric']))
    vm = vehicle_measures(issues, parts)
    vb = vehicle_measures(base_issues, base) if base is not None else None
    blocks, defects = [], []
    exc = {(e['id'], e.get('check')) for e in (register or {}).get('exceptions', []) if e.get('owner_message')}
    ref = None
    if register and register.get('reference_candidate') and os.path.exists(register['reference_candidate']):
        ref = geom.load(register['reference_candidate'])[0]
    for d in (register or {}).get('defects', []):
        res, passed = [], True
        for k, chk in enumerate(d['checks']):
            v, sel = measure(chk, issues, parts, ref)
            bv = measure(chk, base_issues, base, ref)[0] if base is not None and chk.get('metric') != 'offset_cm' else None
            ok = v is None or v <= chk.get('max', 0)
            worse = bv is not None and v is not None and v > bv + chk.get('tol', 1e-9)
            res.append(dict(check=k, what=chk['what'], value=v, max=chk.get('max', 0), baseline=bv, passed=ok,
                            worse_than_baseline=bool(worse), critical=bool(chk.get('critical')),
                            where=[i['where'] for i in sel][:12]))
            passed &= ok
            if worse and chk.get('critical') and (d['id'], k) not in exc and (d['id'], None) not in exc:
                blocks.append(f"{d['id']} check {k} ({chk['what']}) worse than baseline: {bv} -> {v}")
        st = next_status(d.get('status', 'OPEN'), passed, d['id'] in addresses, bool(d.get('verified_by')))
        if st == 'REGRESSED' and (d['id'], None) not in exc:
            blocks.append(f"{d['id']} {d['title']}: was {d.get('status')}, a check fails again")
        defects.append(dict(id=d['id'], title=d['title'], previous_status=d.get('status', 'OPEN'), status=st,
                            passed=passed, addressed=d['id'] in addresses, checks=res))
    vworse = {}
    if vb is not None:
        for k, v in vm.items():
            if k == 'changed_outside_change_set':
                if v > 0: vworse[k] = (0, v)
            elif v > vb[k] + VEHICLE_TOL.get(k, 0): vworse[k] = (vb[k], v)
        for k, (a, b) in vworse.items(): blocks.append(f'whole vehicle: {k} {a} -> {b}')
    changed = None
    if base is not None:
        from .rules import _same_shape
        changed = {n for n, p in parts.items() if n not in base or (base[n].ghash() != p.ghash() and not _same_shape(base[n], p))}
    fresh = new_issues(issues, base_issues, changed=changed) if base is not None else []
    for i in fresh: blocks.append(f"new {i['rule']} {i['category']} at {np.round(i['where'], 2).tolist()} ({', '.join(i['parts'][:3])})")
    return dict(candidate=cand, label=label, baseline=baseline, change_set=change, addresses=list(addresses),
                engine_commit=_commit(), seconds=round(time.time() - t0, 1), register=(register or {}).get('asset'),
                vehicle=vm, vehicle_baseline=vb, new_issues=fresh, defects=defects,
                counts={s: sum(x['status'] == s for x in defects) for s in STATUSES},
                gate='BLOCKED' if blocks else 'PASS', blocks=blocks)


def write_status(register_path, result):
    """store the statuses this run computed back into the register (VERIFIED is never written by code)"""
    R = json.load(open(register_path))
    by = {d['id']: d for d in result['defects']}
    for d in R['defects']:
        r = by.get(d['id'])
        if not r: continue
        if r['status'] != 'VERIFIED': d['status'] = r['status']
        d.setdefault('status_log', []).append(dict(candidate=result['label'], status=r['status'], passed=r['passed'],
                                                   at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
    json.dump(R, open(register_path, 'w'), indent=1)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cand'); ap.add_argument('out')
    ap.add_argument('--register'); ap.add_argument('--baseline'); ap.add_argument('--change')
    ap.add_argument('--addresses', default=''); ap.add_argument('--label'); ap.add_argument('--write-status', action='store_true')
    a = ap.parse_args()
    R = json.load(open(a.register)) if a.register else None
    res = evaluate(a.cand, R, a.baseline, a.change.split(',') if a.change else None,
                   [x for x in a.addresses.split(',') if x], a.label)
    json.dump(res, open(a.out, 'w'), indent=1, default=float)
    if a.write_status and a.register: write_status(a.register, res)
    print('GATE', res['gate']); [print('  BLOCK', b) for b in res['blocks']]
    print('statuses', res['counts']); print('vehicle', res['vehicle'])
    sys.exit(0 if res['gate'] == 'PASS' else 3)
