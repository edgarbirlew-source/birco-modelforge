// Connect + ask smoke test: node test-connect.mjs (BIRCO-APPLINK-HUB v1, BIRCO-ASK v1 acceptance).
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createHash, randomBytes } from 'node:crypto';
const tmp = mkdtempSync(join(tmpdir(), 'mf-cx-'));
const port = 19080 + Math.floor(Math.random() * 800), base = `http://127.0.0.1:${port}`;
const HUB = 'https://pm-assistant-iq-production.up.railway.app', CB = HUB + '/oauth/cb/modelforge';
const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass', MF_CONNECT_DIR: tmp, MF_UPLOAD_DIR: tmp, MF_PUBLIC_URL: 'https://mf.test' }, stdio: 'inherit' });
await new Promise(r => setTimeout(r, 600));
const ok = (c, m) => { if (!c) { console.error('FAIL', m); srv.kill(); process.exit(1); } console.log('ok', m); };
const form = o => ({ method: 'POST', body: new URLSearchParams(o).toString(), headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
try {
  let r = await fetch(base + '/.well-known/oauth-authorization-server'); let d = await r.json();
  ok(r.ok && d.registration_endpoint === 'https://mf.test/oauth/register' && d.code_challenge_methods_supported.includes('S256') && d.scopes_supported.includes('ask:read'), 'discovery answers');
  r = await fetch(base + '/.well-known/birco-ask.json'); d = await r.json();
  ok(r.ok && d.app === 'modelforge' && d.version === 1 && d.endpoints.summary === '/api/connect/v1/ask/summary' && d.actions.length === 0, 'ask manifest answers (public, read-only)');
  r = await fetch(base + '/oauth/register', { method: 'POST', body: JSON.stringify({ client_name: 'PontiMax Assistant IQ', redirect_uris: ['https://evil.example/oauth/cb/modelforge'] }), headers: { 'content-type': 'application/json' } });
  ok(r.status === 400, 'register refuses an outside redirect');
  r = await fetch(base + '/oauth/register', { method: 'POST', body: JSON.stringify({ client_name: 'PontiMax Assistant IQ', redirect_uris: [CB] }), headers: { 'content-type': 'application/json' } });
  const client = await r.json(); ok(r.status === 201 && client.client_id, 'registration answers');
  r = await fetch(base + '/login', form({ password: 'test-pass' })); const cookie = r.headers.get('set-cookie').split(';')[0];
  async function connect(company) {
    const verifier = randomBytes(32).toString('base64url'), challenge = createHash('sha256').update(verifier).digest('base64url');
    const q = { response_type: 'code', client_id: client.client_id, redirect_uri: CB, state: 's1', code_challenge: challenge, code_challenge_method: 'S256', scope: 'read ask:read' };
    let r = await fetch(base + '/oauth/authorize?' + new URLSearchParams(q), { redirect: 'manual' }); const signedOut = await r.text();
    ok(signedOut.includes('Sign in to ModelForge') && !signedOut.includes('name="decision"'), 'approve needs the ModelForge owner sign-in');
    r = await fetch(base + '/oauth/authorize?' + new URLSearchParams(q), { headers: { cookie } }); const html = await r.text();
    ok(html.includes('Read only') && html.includes('Let PontiMax Assistant IQ read summaries and answer questions'), 'approve screen in plain words');
    r = await fetch(base + '/oauth/authorize', { ...form({ ...q, company, decision: 'allow' }), headers: { 'content-type': 'application/x-www-form-urlencoded', cookie } });
    const loc = new URL(r.headers.get('location')); ok(r.status === 302 && loc.origin + loc.pathname === CB && loc.searchParams.get('state') === 's1', 'code goes back to the hub');
    const code = loc.searchParams.get('code');
    r = await fetch(base + '/oauth/token', form({ grant_type: 'authorization_code', code, redirect_uri: CB, client_id: client.client_id, code_verifier: 'wrong'.padEnd(43, 'x') }));
    ok(r.status === 400, 'wrong PKCE verifier refused (and code burned)');
    // fresh code for the real exchange
    r = await fetch(base + '/oauth/authorize', { ...form({ ...q, company, decision: 'allow' }), headers: { 'content-type': 'application/x-www-form-urlencoded', cookie } });
    const code2 = new URL(r.headers.get('location')).searchParams.get('code');
    r = await fetch(base + '/oauth/token', form({ grant_type: 'authorization_code', code: code2, redirect_uri: CB, client_id: client.client_id, code_verifier: verifier }));
    const t = await r.json(); ok(r.ok && t.access_token && t.company.id === company, 'token for ' + company);
    r = await fetch(base + '/oauth/token', form({ grant_type: 'authorization_code', code: code2, redirect_uri: CB, client_id: client.client_id, code_verifier: verifier }));
    ok(r.status === 400, 'code is one-time');
    return t.access_token;
  }
  const A = await connect('demo-a'), B = await connect('demo-b');
  const get = (tok, p) => fetch(base + p, { headers: { authorization: 'Bearer ' + tok } });
  r = await get(A, '/api/connect/v1/hub-card'); d = await r.json();
  ok(r.ok && d.format === 'BIRCO-HUB-CARD' && d.company.id === 'demo-a' && d.counts.length <= 3 && d.attention.length <= 5 && d.app.open_url.endsWith('from=pmiq'), 'demo company gets a hub card: ' + d.headline);
  r = await get(A, '/api/connect/v1/ask/summary'); let txt = await r.text(); d = JSON.parse(txt);
  ok(r.ok && d.company.id === 'demo-a' && Buffer.byteLength(txt) < 8192 && d.facts.length <= 12, 'summary under 8 KB: ' + d.headline);
  r = await get(A, '/api/connect/v1/ask/status?kind=model&ref=demo-a-shed-01'); txt = await r.text(); d = JSON.parse(txt);
  ok(r.ok && d.found && d.facts.some(f => f.label === 'Source drawing' && f.value.includes('not read, needs review')) && d.facts.some(f => f.label === 'Roof truss' && f.value === '6 each') && d.url.includes('from=pmiq') && Buffer.byteLength(txt) < 8192, 'model status: components, quantities, units, source drawing');
  r = await get(A, '/api/connect/v1/ask/status?kind=project&ref=Demo%20Yard'); d = await r.json(); ok(d.found && d.facts.length === 2, 'project status');
  r = await get(A, '/api/connect/v1/ask/status?kind=model&ref=shed'); d = await r.json(); ok(!d.found && d.candidates.some(c => c.id === 'demo-a-shed-01'), 'not found gives candidates');
  r = await get(A, '/api/connect/v1/ask/search?q=truss'); d = await r.json(); ok(d.results.length === 1 && d.results[0].kind === 'component', 'search finds components');
  r = await get(A, '/api/connect/v1/ask/search?q=A-101'); d = await r.json(); ok(d.results.some(x => x.kind === 'sheet' && x.snippet === 'not read, needs review'), 'search finds sheets, unread ones flagged');
  // company A cannot read company B
  r = await get(A, '/api/connect/v1/ask/status?kind=model&ref=demo-b-kiosk-01'); d = await r.json(); ok(!d.found && !JSON.stringify(d).includes('kiosk'), 'company A token cannot read company B (status)');
  r = await get(A, '/api/connect/v1/ask/search?q=kiosk'); d = await r.json(); ok(d.results.length === 0, 'company A token cannot read company B (search)');
  r = await get(B, '/api/connect/v1/ask/summary'); d = await r.json(); ok(d.company.id === 'demo-b' && !JSON.stringify(d).includes('shed'), 'company B sees only its own');
  r = await get('x'.repeat(30), '/api/connect/v1/ask/summary'); ok(r.status === 401, 'unknown token refused');
  r = await fetch(base + '/api/connect/v1/ask/summary', { method: 'POST', headers: { authorization: 'Bearer ' + A } }); ok(r.status === 405, 'ask API is read-only');
  r = await fetch(base + '/workbench/?from=pmiq', { redirect: 'manual' }); ok(r.status === 303, 'deep links still need the ModelForge sign-in');
  r = await fetch(base + '/api/connect/v1/connections', { headers: { cookie } }); const conns = await r.json(); ok(conns.length === 2, 'owner sees connections');
  // MF-HUB2: Settings > Connections page (BIRCO-CONNECTIONS-SPEC-v1) for the signed-in owner.
  ok(conns.every(c => typeof c.company_name === 'string' && c.company_name.length) && conns.some(c => c.company === 'demo-a' && c.company_name !== 'demo-a'), 'connections list carries the company name');
  r = await fetch(base + '/settings/connections/', { redirect: 'manual' }); ok(r.status === 303, 'Connections page needs the ModelForge sign-in');
  r = await fetch(base + '/settings/connections/', { headers: { cookie } }); const cxHtml = await r.text();
  const { decodeText } = await import('./test-utils.mjs'); const cxText = decodeText(cxHtml.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/g, ''));
  ok(r.ok && cxText.includes("Your company connects its own accounts. You sign in on the service's own page and approve; ModelForge keeps a token you can cancel any time, never your password.") && cxText.includes('BIRCO products The rest of the BIRCO family.'), 'Connections page: spec wording for Your accounts and the BIRCO products group');
  ok(['Connected', 'Not connected', 'Needs attention', 'Needs setup by BIRCO'].every(p => cxText.includes(p)) && cxHtml.includes('src="/mf-shell.js?v=') && /name="theme-color" content="#0F2437"/i.test(cxHtml), 'Connections page: four status pills, shell and theme-color');
  ok(!/\b(simulated|Preview|prototype|Unlink|Linked)\b/.test(cxText) && !/\bLink\b/.test(cxText), 'Connections page: no words the spec keeps from customers');
  { const vm = await import('node:vm'); const js = /<script>([\s\S]*?)<\/script>/.exec(cxHtml)[1]; const ctx = {}; vm.runInNewContext(js, ctx); const M = ctx.MF_CX;
    ok(M.statusLine({ company: 'demo-a', company_name: 'Demo Yard', created: '2026-11-19T15:00:00Z' }) === 'Connected as Demo Yard · since Nov 19' && M.countLine(1) === '1 connected.', 'Connections card status line in spec words');
    ok(cxHtml.includes("'/api/connect/v1/connections/disconnect?id='") && cxHtml.includes("'X-MF': '1'") && cxHtml.includes('Test connection'), 'Connections card: Disconnect (with app header) and Test connection'); }
  r = await fetch(base + '/api/connect/v1/connections/disconnect?id=' + conns.find(c => c.company === 'demo-b').id, { method: 'POST', headers: { cookie, 'X-MF': '1' } }); ok(r.ok, 'owner disconnects from ModelForge');
  r = await get(B, '/api/connect/v1/hub-card'); ok(r.status === 401, 'disconnected token stops working');
  r = await fetch(base + '/oauth/revoke', form({ token: A })); ok(r.ok, 'hub revokes');
  r = await get(A, '/api/connect/v1/hub-card'); ok(r.status === 401, 'revoked token stops working');
  const { loadScript } = await import('./test-utils.mjs'); const sh = (await loadScript('public/mf-shell.js')).__mfShellModel;
  ok(sh.fromHub('?from=pmiq', null) && sh.fromHub('?a=1&from=pmiq', null) && sh.fromHub('', '1') && !sh.fromHub('?from=pmiqx', null) && !sh.fromHub('', null), 'Back link shows only when opened from the hub');
  ok(sh.hubUrl('https://app.pontimaxassistant.com/x') === 'https://app.pontimaxassistant.com/' && sh.hubUrl('https://evil.example/') === HUB + '/', 'Back link goes only to a hub address');
  ok(sh.SETTINGS_LINKS.Connections === '/settings/connections/' && sh.SETTINGS.includes('Connections'), 'Settings sheet opens Connections');
  console.log('connect: all checks passed');
} finally { srv.kill(); }
