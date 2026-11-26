"""Build the website Status page (host/public/status/index.html) and the CURRENT block of docs/STATUS.md from
docs/status.json and the candidates' gate files in evidence/. Open issues come from docs/status_issues.json, which
`python tools/status_page.py --issues` refreshes from GitHub (needs the gh CLI).

    python tools/status_page.py [--issues]
"""
import json, os, sys, html, subprocess
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
P = lambda *a: os.path.join(ROOT, *a)
E = html.escape


def gate_rows(path):
    if not path or not os.path.exists(P(path)): return None
    r = json.load(open(P(path)))
    if 'gates' in r: return [(g['gate'], bool(g['pass'])) for g in r['gates']]
    if 'rows' in r: return [(r['gate'], bool(r['pass']))]
    if 'summary' in r:
        s = r['summary']; n = sum(v['pass'] for v in r['photos'].values())
        return [(f"Contour match: overlap >= 95% in every photo ({n}/{len(r['photos'])}, min {s['overlap_min']}) and body lines within 1 in", bool(s['pass']))]
    return None


def independence(c):
    """plain line: which photos the candidate's scores are on (engine.trust.independence)"""
    import sys as _s; _s.path.insert(0, ROOT)
    from engine.trust.independence import summary_line
    for k in ('gates', 'contour'):
        f = c.get(k)
        if f and os.path.exists(P(f)):
            r = json.load(open(P(f)))
            if r.get('contour'): return summary_line(r, c.get('asset', 'gt40'))
    return None


def issues(refresh):
    f = P('docs', 'status_issues.json')
    if refresh:
        out = subprocess.run(['gh', 'api', 'repos/edgarbirlew-source/birco-modelforge/issues?state=open&per_page=100',
                              '--jq', '[.[] | select(.pull_request == null) | {number, title, labels: [.labels[].name], updated_at}]'],
                             capture_output=True, text=True, check=True).stdout
        json.dump(json.loads(out), open(f, 'w'), indent=1)
    return json.load(open(f)) if os.path.exists(f) else []


def vehicle_pipeline():
    """Vehicle recipe + first-run gates (engine/vehicle): latest batch, replay of past complaints, unseen first runs."""
    import glob
    runs = sorted(glob.glob(P('evidence', 'vehicle_batch', '*', 'summary.json')))
    if not runs: return '', []
    b = json.load(open(runs[-1]))
    rp = P('evidence', 'vehicle_first_run', 'replay.json'); r = json.load(open(rp)) if os.path.exists(rp) else None
    fr = json.load(open(P('apprentice', 'vehicle_first_runs.json')))
    rows = ''.join(f'<tr><td>{E(x.get("title") or x["vehicle"])}</td><td class="{"ok" if x["verdict"] == "PASSED ALL GATES" else "bad"}">{E(x["verdict"])}</td>'
                   f'<td>{x.get("gates_passed", "-")}/{x.get("gates_run", "-")}</td><td><small>{E("; ".join(x.get("why") or [])[:300])}</small></td></tr>' for x in b['rows'])
    rep = (f'Stored correction history (not proof of improvement): {r["complaints_caught_by_a_gate"]} of {r["complaints"]} complaints Edgar made on the hot rod and police car '
           f'are caught by a gate; {r["rejected_versions_blocked"]} of {r["rejected_versions"]} rejected versions would have been blocked.') if r else ''
    un = fr['unseen']
    unl = ''.join(f'<li>{E(u["vehicle"])}: first run {E(u["first_run_all"])} ({u["passed"]}/{u["gates"]} gates; failed: {E(", ".join(u["failed"]) or "none")})</li>' for u in un) or '<li>No unseen vehicle gated yet (monster truck is next).</li>'
    html_ = (f'<h2>Vehicle pipeline: right on the first run</h2><div class="card"><p class="sub">Every vehicle goes through a recipe (recipes/vehicles), 17 automatic gates '
             f'and a phone-size self-review before Edgar sees it (engine/vehicle, docs/VEHICLE_RECIPE.md). {E(rep)}</p>'
             f'<p><b>First-run pass rate on vehicles not used to write the rules: {E(fr["first_run_pass_rate"])}</b></p><ul>{unl}</ul>'
             f'<p class="sub">Latest batch ({E(b["ran"])}): {b["passed"]} of {b["jobs"]} passed every gate.</p>'
             f'<table><tr><th>Vehicle</th><th>Result</th><th>Gates</th><th>What needs a look</th></tr>{rows}</table></div>')
    md = [f'- Vehicle pipeline: batch {b["ran"]} {b["passed"]}/{b["jobs"]} passed every gate; {rep} First-run pass rate on unseen vehicles: {fr["first_run_pass_rate"]}.']
    return html_, md


def main():
    S = json.load(open(P('docs', 'status.json'))); iss = issues('--issues' in sys.argv)
    qc = [i for i in iss if set(i['labels']) & {'tom-qc', 'needs-cliff', 'needs-kathy', 'owner-decision', 'regression', 'fixed-awaiting-recheck'}]
    cards = []; md = []
    for c in S['candidates']:
        rows = []
        for k in ('gates', 'contour', 'photoreal'):
            rows += gate_rows(c.get(k)) or []
        n = sum(p for _, p in rows)
        tr = ''.join(f'<tr><td>{E(g)}</td><td class="{"ok" if p else "bad"}">{"PASS" if p else "FAIL"}</td></tr>' for g, p in rows)
        best = ' <span class="tag">current best</span>' if c['id'] == S['current_best'] else ''
        cards.append(f'<details class="card"{" open" if c["id"] in (S["current_best"], S["candidates"][0]["id"]) else ""}><summary><b>{E(c["name"])}</b>{best} '
                     f'<span class="{"ok" if rows and n == len(rows) else "bad"}">{n}/{len(rows)} gates pass</span><br><small>{E(c["status"])}</small></summary>'
                     + (f'<p class="sub">{E(c["extra"])}</p>' if c.get('extra') else '') + f'<table>{tr}</table></details>')
        ind = independence(c)
        if ind: cards[-1] = cards[-1].replace('<table>', f'<p class="sub">{E(ind)}</p><table>', 1)
        md.append(f'  - {c["name"]}: {n}/{len(rows)} gates pass; {c["status"]}' + (f' ({ind})' if ind else ''))
    fnd = ''.join(f'<tr><td>{E(f["id"])}</td><td>{E(f["rule"])}</td><td>{E(f["title"])}</td><td>{E(f["state"])}</td></tr>' for f in S['findings'])
    il = ''.join(f'<li><a href="https://github.com/edgarbirlew-source/birco-modelforge/issues/{i["number"]}">#{i["number"]}</a> {E(i["title"])} '
                 f'<small>{E(", ".join(i["labels"]))}</small></li>' for i in qc) or '<li>None filed yet.</li>'
    nav = open(P('tools', 'status_nav.html')).read()
    ss = S.get('self_service'); selfserv = ''
    if ss:
        w = ''.join(f'<li>{E(x)}</li>' for x in ss['works']); t = ''.join(f'<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td></tr>' for a, b, c in ss['steps'])
        selfserv = (f'<h2>Working in ModelForge yourself</h2><div class="card"><p class="sub">Checked {E(ss["updated"])}. Works in the app now, no Claude and no cost:</p><ul>{w}</ul>'
                    f'<p class="sub">Still done through Claude, with the plan to make each a button (dates marked estimate can move):</p>'
                    f'<table><tr><th>Step</th><th>State</th><th>First testable build</th></tr>{t}</table>'
                    f'<p class="sub">Full gap analysis and costs: <a href="{E(ss["doc"])}">WORK_IN_MODELFORGE.md</a></p></div>\n')
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>ModelForge status</title><link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/icons/icon-192.png"><meta name="theme-color" content="#15171a">
<style>
:root{{--bg:#f4f3ef;--panel:#fff;--ink:#1d1f22;--mute:#5d6168;--line:#d9d7d0;--accent:#c2410c;--ok:#2f7d32;--bad:#b42318}}
@media (prefers-color-scheme:dark){{:root{{--bg:#15171a;--panel:#1d2024;--ink:#e9e7e2;--mute:#a3a7ad;--line:#33373d;--accent:#f97316;--ok:#6cc070;--bad:#f0645a}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}}
.wrap{{max-width:860px;margin:0 auto;padding:16px max(16px,env(safe-area-inset-left,0px)) 40px}}h1{{font-size:22px;margin:4px 0}}h2{{font-size:17px;margin:18px 0 6px}}
.sub{{color:var(--mute);margin:4px 0 10px}}.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-bottom:10px}}
summary{{cursor:pointer}}table{{border-collapse:collapse;width:100%;font-size:13px;margin-top:8px}}td,th{{padding:4px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
.ok{{color:var(--ok);font-weight:600}}.bad{{color:var(--bad);font-weight:600}}.tag{{background:var(--accent);color:#fff;border-radius:999px;padding:1px 8px;font-size:12px}}
a{{color:var(--accent)}}ul{{padding-left:18px}}small{{color:var(--mute)}}</style></head><body>
{nav}
<div class="wrap"><h1>ModelForge status</h1><p class="sub">Updated {E(S["updated"])}. Pilot: {E(S["pilot"])}.</p>
<div class="card"><b>Current best:</b> {E(S["viewer_default"])}<p class="sub">{E(S["note"])}</p></div>
{selfserv}<h2>Open findings</h2><div class="card"><table><tr><th>ID</th><th>Rule</th><th>Finding</th><th>State</th></tr>{fnd}</table>
<p class="sub">QC issues on GitHub (<a href="{E(S["issues_url"])}">all</a>):</p><ul>{il}</ul></div>
<h2>Gates by candidate</h2>{"".join(cards)}
<h2>Locked rules</h2><div class="card"><small>R1 specs win on size (L 164.5, W 70.0, H 40.5, WB 95.0, track 57.5/58.5 in) · R2 no photo pixels in the paint ·
R3 never go backward · R4 failing gates are not published · R5 one baseline · R6 nothing to the game without all gates, Tom's check and Edgar's approval ·
R7 every fix works for any customer's photos · R8 LOD0 under 100k triangles</small></div></div></body></html>'''
    open(P('host', 'public', 'status', 'index.html'), 'w').write(page)
    st = open(P('docs', 'STATUS.md')).read(); a, b = '<!-- CURRENT:BEGIN -->', '<!-- CURRENT:END -->'
    blk = (f'{a}\nCURRENT ({S["updated"]}, generated by tools/status_page.py; also on the website /status/):\n'
           f'- Current best / viewer default: {S["viewer_default"]}\n- {S["note"]}\n- Candidates:\n' + '\n'.join(md) +
           '\n- Open findings:\n' + '\n'.join(f'  - {f["id"]} ({f["rule"]}): {f["title"]} [{f["state"]}]' for f in S['findings']) +
           '\n- QC issues: ' + (', '.join(f'#{i["number"]}' for i in qc) or 'none filed yet') + f'\n{b}\n')
    st = (st[:st.index(a)] + blk + st[st.index(b) + len(b) + 1:]) if a in st else (st.split('\n', 1)[0] + '\n\n' + blk + '\n' + st.split('\n', 1)[1])
    open(P('docs', 'STATUS.md'), 'w').write(st)
    print('status page written;', len(S['candidates']), 'candidates,', len(qc), 'QC issues')


def inject_vehicle():
    """Refresh only the vehicle-pipeline card on the live Status page (host/public/status/index.html) and its line in
    docs/STATUS.md, between VEHICLE markers, leaving the rest of the hand-maintained page as it is."""
    h, md = vehicle_pipeline()
    a, b = '<!-- VEHICLE:BEGIN -->', '<!-- VEHICLE:END -->'
    f = P('host', 'public', 'status', 'index.html'); pg = open(f).read(); blk = a + h + b
    pg = pg[:pg.index(a)] + blk + pg[pg.index(b) + len(b):] if a in pg else pg.replace('<h2>Open findings', blk + '\n<h2>Open findings', 1)
    open(f, 'w').write(pg)
    f = P('docs', 'STATUS.md'); st = open(f).read(); blk = a + '\n' + '\n'.join(md) + '\n' + b
    st = st[:st.index(a)] + blk + st[st.index(b) + len(b):] if a in st else st.replace('<!-- CURRENT:BEGIN -->', blk + '\n<!-- CURRENT:BEGIN -->', 1)
    open(f, 'w').write(st)
    print('vehicle pipeline card refreshed')


if __name__ == '__main__':
    inject_vehicle() if '--vehicle' in sys.argv else main()
