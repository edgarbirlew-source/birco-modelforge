// Apps API v1 smoke test: node test-apps-api.mjs (Perceptifx key, models list, requests that never start a build).
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const t = p => mkdtempSync(join(tmpdir(), p));
const reqDir = t('mf-areq-'), rmDir = t('mf-rm-'), catDir = t('mf-cat-'), upDir = t('mf-up-'), genDir = t('mf-gen-');
const lib = JSON.parse(readFileSync(new URL('./public/models/library.json', import.meta.url), 'utf8'));
const [a, b] = lib.models;
writeFileSync(join(rmDir, 'removed.json'), JSON.stringify({ removed: { [b.id]: { at: 'x' } } }));
writeFileSync(join(catDir, 'moves.json'), JSON.stringify({ moves: { [a.id]: 'vehicles' } }));
const KEY = 'pfx-test-key-0123456789abcdef';
const port = 20080 + Math.floor(Math.random() * 800), base = `http://127.0.0.1:${port}`;
const env = { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass', MF_UPLOAD_DIR: upDir, MF_GEN_DIR: genDir, MF_REMOVED_DIR: rmDir,
  MF_CATEGORIES_DIR: catDir, MF_APP_REQUESTS_DIR: reqDir, MF_APP_KEY_PERCEPTIFX: KEY, MF_PUBLIC_URL: 'https://mf.test', OPENAI_API_KEY: '', REPLICATE_API_TOKEN: '', MF_INBOX_KEY: '' };
const srv = spawn(process.execPath, ['server.mjs'], { env, stdio: 'inherit' });
await new Promise(r => setTimeout(r, 700));
const ok = (c, m) => { if (!c) { console.error('FAIL', m); srv.kill(); process.exit(1); } console.log('ok', m); };
const auth = { authorization: 'Bearer ' + KEY };
try {
  let r = await fetch(base + '/api/apps/v1/models'); ok(r.status === 401, 'no key is refused');
  r = await fetch(base + '/api/apps/v1/models', { headers: { authorization: 'Bearer wrong-key-0123456789abcdef' } }); ok(r.status === 401, 'wrong key is refused');
  r = await fetch(base + '/api/apps/v1/models', { headers: { authorization: 'Bearer ' + 'test-pass' } }); ok(r.status === 401, 'the site password is not an app key');
  r = await fetch(base + '/api/apps/v1/models?limit=500', { headers: auth }); let d = await r.json();
  ok(r.ok && d.app === 'perceptifx' && d.total === lib.models.length - 1, 'models list answers, deleted model hidden');
  ok(!d.models.some(m => m.id === b.id) && d.models.length <= 200, 'deleted model is not listed, limit capped');
  const ma = d.models.find(m => m.id === a.id);
  ok(ma && ma.category === 'vehicles' && ma.view_url === 'https://mf.test/models/?m=' + encodeURIComponent(a.id), 'owner category move applied, view link on the public URL');
  ok(!('glb' in ma) && !('photos' in ma), 'no model file paths are shared');
  r = await fetch(base + '/api/apps/v1/models?q=' + encodeURIComponent(a.title.split(' ')[0]), { headers: auth }); d = await r.json();
  ok(r.ok && d.models.some(m => m.id === a.id), 'search finds a model by title');
  r = await fetch(base + '/api/apps/v1/models/' + encodeURIComponent(a.id), { headers: auth }); d = await r.json();
  ok(r.ok && d.model.id === a.id, 'one model answers');
  r = await fetch(base + '/api/apps/v1/models/' + encodeURIComponent(b.id), { headers: auth }); ok(r.status === 404, 'deleted model is not found');
  r = await fetch(base + '/api/apps/v1/requests', { method: 'POST', headers: { ...auth, 'content-type': 'application/json' }, body: JSON.stringify({ title: 'x' }) });
  ok(r.status === 400, 'request without details is refused');
  r = await fetch(base + '/api/apps/v1/requests', { method: 'POST', headers: { ...auth, 'content-type': 'application/json' }, body: 'x'.repeat(70 * 1024) });
  ok(r.status === 413, 'oversized request is refused');
  r = await fetch(base + '/api/apps/v1/requests', { method: 'POST', headers: { ...auth, 'content-type': 'application/json' },
    body: JSON.stringify({ title: 'Dental chair', details: 'A standard dental operatory chair for QC demos.', category: 'furniture', references: ['https://example.com/a.jpg', 'javascript:alert(1)'], deadline: '2027-01-15', requested_by: 'Perceptifx head agent' }) });
  d = await r.json(); ok(r.status === 201 && d.request.status === 'waiting' && d.request.references.length === 1, 'request saved as waiting, unsafe link dropped');
  const rid = d.request.id;
  ok(readdirSync(genDir).length === 0 && readdirSync(upDir).length === 0, 'a request starts no build (generator and uploads folders untouched)');
  r = await fetch(base + '/api/apps/v1/requests', { headers: auth }); d = await r.json(); ok(r.ok && d.requests[0].id === rid, 'app sees its own requests');
  r = await fetch(base + '/api/app-requests'); ok(r.status === 401, 'owner list needs sign-in');
  r = await fetch(base + '/login', { method: 'POST', body: 'password=test-pass', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
  const cookie = r.headers.get('set-cookie').split(';')[0];
  r = await fetch(base + '/api/app-requests', { headers: { cookie } }); d = await r.json(); ok(r.ok && d.requests[0].id === rid, 'owner sees the request');
  r = await fetch(base + '/api/app-requests/decide', { method: 'POST', headers: { cookie, 'content-type': 'application/json' }, body: JSON.stringify({ id: rid, decision: 'approved' }) });
  ok(r.status === 403, 'decide needs the X-MF header');
  r = await fetch(base + '/api/app-requests/decide', { method: 'POST', headers: { cookie, 'x-mf': '1', 'content-type': 'application/json' }, body: JSON.stringify({ id: rid, decision: 'approved', note: 'ok' }) });
  ok(r.ok && (await r.json()).request.status === 'approved', 'owner approves');
  r = await fetch(base + '/api/apps/v1/requests', { headers: auth }); d = await r.json(); ok(d.requests[0].status === 'approved' && d.requests[0].note === 'ok', 'app sees the decision');
  ok(readdirSync(genDir).length === 0 && readdirSync(upDir).length === 0, 'approving starts no build either');
  r = await fetch(base + '/settings/connections/', { headers: { cookie } }); ok(r.ok && (await r.text()).includes('Model requests from apps'), 'owner page shows the requests panel');
  for (let i = 0; i < 70; i++) r = await fetch(base + '/api/apps/v1/models?limit=1', { headers: auth });
  ok(r.status === 429, 'rate limit after 60 a minute');
} finally { srv.kill(); }
// No key set: the API fails closed.
const port2 = port + 1, srv2 = spawn(process.execPath, ['server.mjs'], { env: { ...env, PORT: String(port2), MF_APP_KEY_PERCEPTIFX: '' }, stdio: 'inherit' });
await new Promise(r => setTimeout(r, 700));
try { const r = await fetch(`http://127.0.0.1:${port2}/api/apps/v1/models`, { headers: auth }); if (r.status !== 503) { console.error('FAIL no key set should be 503'); process.exit(1); } console.log('ok no key set: 503'); }
finally { srv2.kill(); }
console.log('apps api: all ok');
