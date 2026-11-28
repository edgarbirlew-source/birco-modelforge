"""Perceptifx publish gate for ModelForge: checks library models before they go live.

  python gate.py --library host/public/models/library.json --changed-since origin/main --out qc-out [--ai] [--repair-orders]
  python gate.py --library host/public/models/library.json --all --out qc-out
  python gate.py --library host/public/models/library.json --ids ccc_supercar --out qc-out

For each model: flatten the GLB (node flatten_glb.mjs), run model_qc (renders, paint, texture, mesh rules).
A model this change adds or changes is BLOCKED when a block-severity rule fails (exit 1). Models already live
that this change did not touch are reported, never blocked. With --ai (GitHub Actions only), renders go to
Perceptifx's model review on perceptifx-web, where Claude and OpenAI review them (advisory): their findings and
disagreements are listed for Edgar. With --repair-orders, each failing checked model gets a GitHub issue
(label perceptifx-repair) that the ModelForge builder works as a repair order. Writes <out>/gate.json and <out>/summary.md (also to the job summary).
"""
import argparse, base64, hashlib, io, json, os, subprocess, sys, urllib.request
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model_qc as Q  # noqa: E402

REVIEW_URL = os.environ.get('PERCEPTIFX_URL', 'https://perceptifx.com') + '/api/model-review'
AUDIENCE = 'perceptifx-model-review'
KIND = {'vehicle': 'vehicle', 'character': 'character'}


def load_library(path):
    lib = json.load(open(path))
    base = os.path.dirname(os.path.abspath(path))
    out = []
    for m in lib.get('models', []):
        if not m.get('glb'):
            continue
        out.append({'id': m['id'], 'kind': KIND.get(m.get('kind'), 'prop'), 'glb': os.path.normpath(os.path.join(base, m['glb'])),
                    'glb_rel': m['glb'], 'sha256': m.get('sha256'), 'viewer': m.get('use') == 'viewer'})
    return out


def changed_ids(models, library_path, ref):
    """Models whose library entry or GLB changed since ref (new ones included)."""
    repo = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
    rel = os.path.relpath(os.path.abspath(library_path), repo)
    try:
        old = json.loads(subprocess.run(['git', 'show', f'{ref}:{rel}'], capture_output=True, text=True, check=True).stdout)
        old = {m['id']: m for m in old.get('models', [])}
    except subprocess.CalledProcessError:
        old = {}
    files = set(subprocess.run(['git', 'diff', '--name-only', f'{ref}...HEAD'], capture_output=True, text=True).stdout.split())
    now = {m['id']: m for m in json.load(open(library_path)).get('models', [])}
    ids = []
    for m in models:
        o, n = old.get(m['id']), now[m['id']]
        if o is None or o.get('glb') != n.get('glb') or o.get('sha256') != n.get('sha256') or os.path.relpath(m['glb'], repo) in files:
            ids.append(m['id'])
    return ids


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def oidc_token():
    url, tok = os.environ.get('ACTIONS_ID_TOKEN_REQUEST_URL'), os.environ.get('ACTIONS_ID_TOKEN_REQUEST_TOKEN')
    if not url or not tok:
        return None
    req = urllib.request.Request(url + '&audience=' + AUDIENCE, headers={'Authorization': 'Bearer ' + tok})
    return json.load(urllib.request.urlopen(req, timeout=30))['value']


def review_images(out_dir, rep):
    want = (['white_three_quarter', 'white_side_left', 'white_front', 'white_rear', 'red_three_quarter', 'white_top']
            if rep['kind'] == 'vehicle' else ['look_three_quarter', 'look_front', 'look_side_left', 'look_rear'])
    imgs = []
    for w in want:
        fn = f"{rep['model_id']}_{w}.png"
        p = os.path.join(out_dir, fn)
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGB')
        if im.width > 768:
            im = im.resize((768, round(im.height * 768 / im.width)), Image.LANCZOS)
        buf = io.BytesIO(); im.save(buf, 'PNG', optimize=True)
        imgs.append({'name': w.replace('_', ' '), 'png_base64': base64.b64encode(buf.getvalue()).decode()})
    return imgs


def ai_review(rep, out_dir, rules_path):
    tok = oidc_token()
    if not tok:
        return {'status': 'skipped', 'message': 'no GitHub OIDC token (needs permissions id-token: write; forks get none)'}
    rules = json.load(open(rules_path))['rules']
    kind = rep['kind']
    payload = {
        'model_id': rep['model_id'], 'kind': kind, 'images': review_images(out_dir, rep),
        'rules': [{'id': r['id'], 'title': r['title'], 'words': r['from'].get('words'), 'question': r['check'].get('params', {}).get('question')}
                  for r in rules if r.get('status') == 'active' and (kind in r.get('applies_to', []) or 'all' in r.get('applies_to', []))],
        'measured': [{'rule': r['rule'], 'verdict': r['verdict'], 'actual': r['actual']} for r in rep['rows'] if r['check'] != 'ai_look_review'],
    }
    req = urllib.request.Request(REVIEW_URL, data=json.dumps(payload).encode(), method='POST',
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=240))
    except urllib.error.HTTPError as e:
        return {'status': 'error', 'message': f'HTTP {e.code}: {e.read()[:300].decode("utf8", "replace")}'}
    except Exception as e:  # advisory: never blocks
        return {'status': 'error', 'message': f'{type(e).__name__}: {e}'}


def print_ai(ai):
    """One line per AI reviewer in the job log, so the result is visible without opening the summary."""
    if ai.get('status') in ('skipped', 'error'):
        print(f"  AI   review {ai['status']}: {ai.get('message')}")
        return
    for who in ('claude', 'openai'):
        x = ai.get(who) or {}
        if x.get('status') == 'ok':
            fails = [r['id'] for r in x.get('rules', []) if r.get('verdict') == 'FAIL']
            print(f"  AI   {who} ({x.get('model')}): {x.get('verdict')}" + (f" (fails {', '.join(fails)})" if fails else '') + f". {x.get('summary', '')}"[:400])
        else:
            print(f"  AI   {who}: {x.get('status', 'missing')}: {x.get('message', '')}")
    for it in ai.get('items', []):
        print(f"  AI   for Edgar ({it.get('type')}): {it.get('problem') or it.get('rule')}")


def summarize(results, rules_version):
    L = [f'## Perceptifx model gate ({rules_version})', '']
    blocked = [r for r in results if r['blocking'] and r['qc']['verdict'] == 'FAIL']
    L.append(f"**{'BLOCKED' if blocked else 'PASS'}**: {len([r for r in results if r['blocking']])} changed model(s) checked, {len(blocked)} blocked.")
    L.append('')
    for r in results:
        q = r['qc']
        tag = 'checked (blocks if it fails)' if r['blocking'] else 'already live, report only'
        L.append(f"### {q['model_id']} ({q['kind']}): {q['verdict']}  _{tag}_")
        for row in q['rows']:
            mark = {'PASS': 'ok', 'FAIL': 'FAIL', 'UNVERIFIED': 'n/a'}[row['verdict']]
            L.append(f"- {mark} {row['rule']} {row['title']}: {row['actual']}")
            for d in (row.get('detail') or [])[:4] if row['verdict'] == 'FAIL' else []:
                L.append(f'  - {d}')
        ai = r.get('ai')
        if ai:
            for who in ('claude', 'openai'):
                x = ai.get(who)
                if not x:
                    continue
                if x.get('status') == 'ok':
                    L.append(f"- AI {who} ({x.get('model')}): {x.get('verdict')}. {x.get('summary', '')}")
                    for rr in x.get('rules', []):
                        if rr['verdict'] == 'FAIL':
                            L.append(f"  - {rr['id']} FAIL: {rr['why']}")
                else:
                    L.append(f"- AI {who}: {x.get('message')}")
            if ai.get('status') in ('skipped', 'error'):
                L.append(f"- AI review {ai['status']}: {ai.get('message')}")
            for it in ai.get('items', []):
                L.append(f"- For Edgar ({it['type']}): {it.get('problem') or it.get('rule')}: {it['ask']}")
        L.append('')
    return '\n'.join(L)


# ---------------------------------------------------------------- repair work orders (Edgar 2026-11-23: "Add repair work orders")

REPAIR_LABEL = 'perceptifx-repair'


def _gh(method, path, body=None):
    """GitHub REST call with the job's own token (needs permissions issues: write)."""
    api = os.environ.get('GITHUB_API_URL', 'https://api.github.com')
    req = urllib.request.Request(api + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json',
                                          'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        txt = r.read()
    return json.loads(txt) if txt else None


def order_title(r):
    tag = (r['qc'].get('glb_sha256') or '')[:8] or 'no-hash'
    return f"Perceptifx repair: {r['id']} ({tag})"


def order_body(r, rules_version, run_url):
    q = r['qc']
    L = [f"Perceptifx failed **{r['id']}** ({q['kind']}) under rules {rules_version}, so the publish gate blocks it.",
         '', f"- Model file: `{r['glb']}`", f"- GLB sha256: `{q.get('glb_sha256') or 'unknown'}`",
         f"- Run with evidence: {run_url} (artifact `perceptifx-model-gate`, folder `{r['id']}/`)", '', '## What failed and why']
    for row in q['rows']:
        if row['verdict'] == 'FAIL':
            L.append(f"- **{row['rule']} {row['title']}**: {row['actual']}")
            for d in ((row.get('detail') or [])[:6] if isinstance(row.get('detail'), list) else []):
                L.append(f'  - {d}')
    ai = r.get('ai') or {}
    seen = []
    for who in ('claude', 'openai'):
        x = ai.get(who) or {}
        if x.get('status') == 'ok' and x.get('verdict') == 'FAIL':
            seen.append(f"- AI {who} ({x.get('model')}): {x.get('summary', '')}")
            seen += [f"  - {rr['id']}: {rr['why']}" for rr in x.get('rules', []) if rr.get('verdict') == 'FAIL']
    if seen:
        L += ['', '## AI reviewers also saw (advisory)'] + seen
    ev = q.get('evidence') or []
    shots = [f for f in q.get('renders', []) if f.endswith(('_three_quarter.png', '_side_left.png', '_rear.png', '_front.png'))]
    L += ['', '## Evidence', 'In the run artifact, folder `' + r['id'] + '/`:']
    L += [f'- `{f}` (problem areas marked magenta)' for f in ev] + [f'- `{f}`' for f in shots[:8]]
    L += ['', '## What a pass looks like']
    for row in q['rows']:
        if row['verdict'] == 'FAIL':
            L.append(f"- {row['rule']}: {row['expected']}")
    L += ['- The Perceptifx gate passes on the fixed model (dispatch publish-check with `ids` = this model, or the PR check).',
          '', '## Rules for this order',
          '- Owner: the ModelForge builder. Log it in the ModelForge Drive inbox as an OWNER-REQUEST-MODELFORGE file, fix it, then file the -DONE receipt.',
          "- No paid generation runs (Replicate or any other paid 3D/image service) without Edgar's yes.",
          '- Fix in a PR; merge once tests and the Perceptifx gate pass. This order closes itself when the gate passes the model.',
          '', '_Filed automatically by the Perceptifx model gate._']
    return '\n'.join(L)


def repair_orders(results, rules_version):
    """Open one repair issue per failing checked model (deduped by model + GLB hash); close a model's open
    orders once it passes. Never raises: work orders must not break the gate."""
    if not (os.environ.get('GITHUB_TOKEN') and os.environ.get('GITHUB_REPOSITORY')):
        print('Perceptifx repair orders: skipped (no GITHUB_TOKEN / GITHUB_REPOSITORY)')
        return []
    repo = os.environ['GITHUB_REPOSITORY']
    run_url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{repo}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
    done = []
    try:
        try:
            _gh('POST', f'/repos/{repo}/labels', {'name': REPAIR_LABEL, 'color': 'd93f0b', 'description': 'Repair work order filed by the Perceptifx model gate'})
        except urllib.error.HTTPError:
            pass  # exists already
        open_orders = _gh('GET', f'/repos/{repo}/issues?labels={REPAIR_LABEL}&state=open&per_page=100') or []
        for r in results:
            if not r['blocking']:
                continue
            mine = [i for i in open_orders if i['title'].startswith(f"Perceptifx repair: {r['id']} (")]
            if r['qc']['verdict'] == 'FAIL':
                title = order_title(r)
                same = [i for i in mine if i['title'] == title]
                if same:
                    _gh('POST', f"/repos/{repo}/issues/{same[0]['number']}/comments", {'body': f'Still failing in {run_url}.'})
                    print(f"Perceptifx repair order already open: #{same[0]['number']} {title}")
                    done.append(same[0]['html_url'])
                    continue
                iss = _gh('POST', f'/repos/{repo}/issues', {'title': title, 'body': order_body(r, rules_version, run_url), 'labels': [REPAIR_LABEL]})
                print(f"Perceptifx repair order filed: #{iss['number']} {title} {iss['html_url']}")
                done.append(iss['html_url'])
            elif r['qc']['verdict'] == 'PASS':
                for i in mine:
                    _gh('POST', f"/repos/{repo}/issues/{i['number']}/comments", {'body': f"{r['id']} passes the Perceptifx gate now: {run_url}. Closing."})
                    _gh('PATCH', f"/repos/{repo}/issues/{i['number']}", {'state': 'closed', 'state_reason': 'completed'})
                    print(f"Perceptifx repair order closed: #{i['number']} ({r['id']} passes)")
    except Exception as e:  # never break the gate over a work order
        print(f'Perceptifx repair orders: error {type(e).__name__}: {e}')
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description='Perceptifx publish gate for ModelForge library models.')
    ap.add_argument('--library', required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--changed-since')
    g.add_argument('--all', action='store_true')
    g.add_argument('--ids')
    ap.add_argument('--report-all', action='store_true', help='also report (never block) models this change did not touch')
    ap.add_argument('--out', required=True)
    ap.add_argument('--rules', default=Q.DEFAULT_RULES)
    ap.add_argument('--width', type=int, default=1024)
    ap.add_argument('--ai', action='store_true')
    ap.add_argument('--repair-orders', action='store_true', help='file a GitHub repair issue per failing checked model (GitHub Actions)')
    a = ap.parse_args(argv)
    models = load_library(a.library)
    if a.all:
        block = [m['id'] for m in models]
    elif a.ids:
        block = [i.strip() for i in a.ids.split(',') if i.strip()]
    else:
        block = changed_ids(models, a.library, a.changed_since)
    todo = [m for m in models if m['id'] in block or a.report_all]
    os.makedirs(a.out, exist_ok=True)
    results = []
    for m in todo:
        mdir = os.path.join(a.out, m['id']); flat = os.path.join(mdir, 'flat')
        os.makedirs(mdir, exist_ok=True)
        res = {'id': m['id'], 'blocking': m['id'] in block, 'glb': m['glb_rel']}
        if not os.path.exists(m['glb']):
            rep = {'model_id': m['id'], 'kind': m['kind'], 'verdict': 'FAIL', 'rows': [{'rule': 'GLB', 'check': 'file', 'title': 'GLB file exists', 'verdict': 'FAIL', 'severity': 'block', 'actual': f"missing {m['glb_rel']}"}]}
        elif m['sha256'] and sha256(m['glb']) != m['sha256']:
            rep = {'model_id': m['id'], 'kind': m['kind'], 'verdict': 'FAIL', 'rows': [{'rule': 'GLB', 'check': 'file', 'title': 'GLB matches its library hash', 'verdict': 'FAIL', 'severity': 'block', 'actual': 'sha256 differs from library.json'}]}
        else:
            subprocess.run(['node', os.path.join(HERE, 'flatten_glb.mjs'), m['glb'], flat], check=True, stdout=subprocess.DEVNULL)
            rep = Q.run(flat, m['kind'], m['id'], mdir, a.rules, width=a.width, viewer=m.get('viewer', False))
            rep['glb_sha256'] = m['sha256'] or sha256(m['glb'])
            if a.ai and res['blocking']:  # AI review only for models this change adds or alters (cost)
                res['ai'] = ai_review(rep, mdir, a.rules)
            for f in os.listdir(flat):
                os.remove(os.path.join(flat, f))
            os.rmdir(flat)
        res['qc'] = rep
        results.append(res)
        Q.print_report(rep) if 'qc_version' in rep else print(rep)
        if res.get('ai'):
            print_ai(res['ai'])
    rules_version = json.load(open(a.rules)).get('version')
    if a.repair_orders:
        repair_orders(results, rules_version)
    json.dump({'rules_version': rules_version, 'results': results}, open(os.path.join(a.out, 'gate.json'), 'w'), indent=1)
    md = summarize(results, rules_version)
    open(os.path.join(a.out, 'summary.md'), 'w').write(md)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write(md + '\n')
    if not todo:
        print('Perceptifx gate: no library model added or changed; nothing to check.')
    blocked = [r['id'] for r in results if r['blocking'] and r['qc']['verdict'] == 'FAIL']
    if blocked:
        print('Perceptifx gate BLOCKED: ' + ', '.join(blocked) + ' (see summary for why)')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
