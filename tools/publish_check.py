"""No-publish check (issue #69, rule R4): a GT40 model may appear in the viewer only if its candidate passes every gate.

Reads the GT40 entries of the viewer dropdowns (host/public/workbench/index.html, gt40.html), maps each to a candidate
in docs/published_models.json and reads every gate file in that candidate's evidence folder:
  gates_*.json (all_gates_pass / every gate's pass), photoreal_gate.json, contour_gate.json (summary.pass),
  reference_match.json and smoothness.json when present (pass).
Fails (exit 1) when a listed model has no candidate, a gate file fails, or a locked rule is marked broken.

    python tools/publish_check.py
"""
import glob, json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def gate_files(ev):
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, ev, '*.json'))):
        n = os.path.basename(f)
        if not (n.startswith('gates_') or n in ('photoreal_gate.json', 'contour_gate.json', 'reference_match.json', 'smoothness.json')): continue
        r = json.load(open(f))
        if 'summary' in r and 'pass' in r['summary']: ok = bool(r['summary']['pass'])
        elif 'all_gates_pass' in r: ok = bool(r['all_gates_pass']) and all(g.get('pass') for g in r.get('gates', []))
        elif 'gates' in r: ok = all(g.get('pass') for g in r['gates'])
        else: ok = bool(r.get('pass'))
        bad = [g['gate'] for g in r.get('gates', []) if not g.get('pass')]
        out.append((n, ok, bad))
    return out


def main():
    cfg = json.load(open(os.path.join(ROOT, 'docs', 'published_models.json')))
    owner = {m: k for k, c in cfg['candidates'].items() for m in c['models']}
    listed = set()
    for p in ('host/public/workbench/index.html', 'host/public/workbench/gt40.html'):
        listed |= set(re.findall(r'<option value="(gt40[^"]*)"', open(os.path.join(ROOT, p)).read()))
    fails = []
    for m in sorted(listed):
        k = owner.get(m)
        if k is None: fails.append(f'{m}: listed in the viewer but not a published candidate in docs/published_models.json'); continue
        c = cfg['candidates'][k]
        if c.get('rules_broken'): fails.append(f'{m}: candidate {k} breaks locked rules {c["rules_broken"]}')
        gf = gate_files(c['evidence'])
        if not gf: fails.append(f'{m}: no gate files in {c["evidence"]}')
        for n, ok, bad in gf:
            print(f'{"PASS" if ok else "FAIL"} {m} {c["evidence"]}/{n}' + (f' failing: {bad}' if bad else ''))
            if not ok: fails.append(f'{m}: {n} fails {bad}')
    for f in fails: print('BLOCK', f)
    print(f'{len(listed)} GT40 models listed, {len(fails)} blocking problems')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
