"""No-publish check (issue #69, rule R4): a GT40 model may appear in the viewer only if its candidate passes every gate.

Reads the GT40 entries of the viewer dropdowns (host/public/workbench/index.html, gt40.html), maps each to a candidate
in docs/published_models.json and reads every gate file in that candidate's evidence folder:
  gates_*.json (all_gates_pass / every gate's pass), photoreal_gate.json, contour_gate.json (summary.pass),
  reference_match.json and smoothness.json when present (pass).
Fails (exit 1) when a listed model has no candidate, a gate file fails, or a locked rule is marked broken.

Issue #72: host/qc_public.json is the list of GLBs the web server serves without sign-in (read-only QC access). It
must equal the published models listed in the viewer, so a withdrawn or unpublished model can never become public.
`--write` regenerates it; CI fails when it is out of date.

MF-T43 hardening (audit MF-T42): a candidate in docs/published_models.json may carry
  required_gates: gate file names that must exist in its evidence folder (deleting a failing gate file no longer helps);
  glb_sha256: {model: sha256} of the served GLB, so gates cannot be reused on a rebuilt GLB (MF-R002 binding);
  owner_review: {"sha256": ..., "by": ..., "date": ...} recorded by the owner only, must match a served hash.
A candidate without required_gates or glb_sha256 is reported as WARN (not yet bound). `--strict` turns WARN into BLOCK.

MF-T46 (rule MF-R003, audit MF-T42 gap 1): a candidate may carry "provenance": a path to a JSON file
  {"parameters": [{"name", "value", "status", "source"}]} in its evidence folder. Every parameter needs a status from
  PROVENANCE_STATUSES and a source; a source of kind ai_render/ai_image/generated_image can never be a dimension source.
A candidate with no provenance file is WARN (BLOCK with --strict); a present but malformed or AI-sourced file always BLOCKs.

MF-T44 (audit MF-T42 gap 5, GT40-only scope): every non-GT40 viewer entry (candidate_*, approach_*, game_current) must be
registered in docs/published_models.json under "legacy_unvetted": {model: {"status", "note"}}. An unregistered entry BLOCKs.
A registered one is WARN ("no gate evidence yet"; BLOCK with --strict) so the gap stays visible without failing CI today.
A model may leave legacy_unvetted only by becoming a full candidate (gates, provenance) like the GT40 ones.

    python tools/publish_check.py [--write] [--strict]
"""
import glob, hashlib, json, os, re, sys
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


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


PROVENANCE_STATUSES = {'measured', 'spec', 'reference', 'estimated', 'assumed', 'unverified'}
AI_SOURCES = {'ai_render', 'ai_image', 'generated_image', 'ai'}


def provenance_problems(m, c, root=ROOT):
    """Returns (blocking, warnings) for the provenance file of model m's candidate (MF-R003)."""
    block, warn = [], []
    rel = c.get('provenance')
    if not rel: return block, [f'{m}: candidate has no provenance file (MF-R003: every parameter needs a provenance status)']
    path = os.path.join(root, rel)
    if not os.path.isfile(path): return [f'{m}: provenance file {rel} does not exist'], warn
    try: params = json.load(open(path)).get('parameters')
    except (ValueError, AttributeError): return [f'{m}: provenance file {rel} is not valid JSON object'], warn
    if not isinstance(params, list) or not params: return [f'{m}: provenance file {rel} lists no parameters'], warn
    for i, q in enumerate(params):
        name = q.get('name', f'#{i}') if isinstance(q, dict) else f'#{i}'
        if not isinstance(q, dict): block.append(f'{m}: provenance entry {name} is not an object'); continue
        if q.get('status') not in PROVENANCE_STATUSES: block.append(f'{m}: provenance {name} has status {q.get("status")!r}, expected one of {sorted(PROVENANCE_STATUSES)}')
        src = q.get('source')
        if not src: block.append(f'{m}: provenance {name} has no source')
        elif str(q.get('source_kind', src)).lower() in AI_SOURCES: block.append(f'{m}: provenance {name} comes from an AI render (MF-R003: never a dimension source)')
    return block, warn


def binding_problems(m, c, have_gate_names):
    """Returns (blocking, warnings) for required gates and GLB hash binding of model m."""
    block, warn = [], []
    if 'required_gates' not in c: warn.append(f'{m}: candidate has no required_gates (a deleted failing gate file would pass)')
    for g in c.get('required_gates', []):
        if g not in have_gate_names: block.append(f'{m}: required gate file {g} is missing from {c["evidence"]}')
    glb = os.path.join(ROOT, 'host/public/workbench/data', m + '.glb')
    pins = c.get('glb_sha256')
    if pins is None: warn.append(f'{m}: candidate has no glb_sha256 (gates not bound to the served GLB)')
    elif os.path.isfile(glb):
        want = pins.get(m)
        if want is None: block.append(f'{m}: served GLB has no pinned sha256 in glb_sha256')
        elif sha256(glb) != want: block.append(f'{m}: served GLB sha256 {sha256(glb)[:12]} != pinned {want[:12]} (gates were measured on another GLB)')
    rev = c.get('owner_review')
    if rev and rev.get('sha256') not in (pins or {}).values(): block.append(f'{m}: owner_review sha256 matches no pinned GLB (review is for another version)')
    return block, warn


NON_GT40_RE = r'<option value="((?:candidate_|approach_|game_current)[^"]*)"'


def legacy_problems(listed_other, cfg):
    """Returns (blocking, warnings) for non-GT40 viewer entries (MF-T44)."""
    block, warn = [], []
    legacy = cfg.get('legacy_unvetted', {})
    owned = {m for c in cfg['candidates'].values() for m in c['models']}
    for m in sorted(listed_other):
        if m in owned: continue
        e = legacy.get(m)
        if e is None: block.append(f'{m}: listed in the viewer but neither a candidate nor in legacy_unvetted in docs/published_models.json')
        elif not isinstance(e, dict) or not e.get('status') or not e.get('note'): block.append(f'{m}: legacy_unvetted entry needs a status and a note')
        else: warn.append(f'{m}: legacy entry ({e["status"]}) has no gate evidence or provenance (MF-T44)')
    return block, warn


def main():
    cfg = json.load(open(os.path.join(ROOT, 'docs', 'published_models.json')))
    owner = {m: k for k, c in cfg['candidates'].items() for m in c['models']}
    listed, other = set(), set()
    for p in ('host/public/workbench/index.html', 'host/public/workbench/gt40.html'):
        listed |= set(re.findall(r'<option value="(gt40[^"]*)"', open(os.path.join(ROOT, p)).read()))
        other |= set(re.findall(NON_GT40_RE, open(os.path.join(ROOT, p)).read()))
    fails, warns = [], []
    for m in sorted(listed):
        k = owner.get(m)
        if k is None: fails.append(f'{m}: listed in the viewer but not a published candidate in docs/published_models.json'); continue
        c = cfg['candidates'][k]
        if c.get('rules_broken'): fails.append(f'{m}: candidate {k} breaks locked rules {c["rules_broken"]}')
        gf = gate_files(c['evidence'])
        if not gf: fails.append(f'{m}: no gate files in {c["evidence"]}')
        b, w = binding_problems(m, c, {n for n, _, _ in gf})
        fails += b
        warns += [x for x in w if x not in warns]
        b, w = provenance_problems(m, c)
        fails += b
        warns += [x for x in w if x not in warns]
        for n, ok, bad in gf:
            print(f'{"PASS" if ok else "FAIL"} {m} {c["evidence"]}/{n}' + (f' failing: {bad}' if bad else ''))
            if not ok: fails.append(f'{m}: {n} fails {bad}')
    b, w = legacy_problems(other, cfg)
    fails += b; warns += w
    pub = sorted(m for m in listed if m in owner and os.path.isfile(os.path.join(ROOT, 'host/public/workbench/data', m + '.glb')))
    qp = os.path.join(ROOT, 'host', 'qc_public.json')
    want = {'_doc': 'GLBs served without sign-in for QC (issue #72). Generated by tools/publish_check.py --write; CI checks it.', 'models': pub}
    if '--write' in sys.argv: json.dump(want, open(qp, 'w'), indent=1); print('wrote host/qc_public.json', pub)
    have = json.load(open(qp)).get('models') if os.path.isfile(qp) else None
    if have != pub: fails.append(f'host/qc_public.json is {have}, published viewer models are {pub} (run tools/publish_check.py --write)')
    if '--strict' in sys.argv: fails += warns; warns = []
    for w in warns: print('WARN', w)
    for f in fails: print('BLOCK', f)
    print(f'{len(listed)} GT40 + {len(other)} non-GT40 models listed, {len(fails)} blocking problems')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
