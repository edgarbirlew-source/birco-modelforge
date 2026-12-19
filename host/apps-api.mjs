// Apps API v1 (Edgar 2026-12-18: "set up ModelForge as a connector inside Perceptifx").
// Other BIRCO apps read the model library and ask for new models with their own key. Each app has its own key in its
// key. Keys are made by the owner on Settings > Connections (Edgar 2026-12-18: "the same way we setup the API for
// HashRecall IQ"): mfk_... shown once, stored only as a SHA-256 hash in /data/app-keys, revocable one by one. The older
// env var (MF_APP_KEY_<APP>) still works if set, so nothing breaks; it is no longer needed. Read-only for models:
// metadata and a link to the Models page, never the model file. A request only waits on the owner's Approve or
// Decline. An app credential can never start a build. A signed-in owner can explicitly approve and start a text build when enabled.
import { createHash, timingSafeEqual, randomBytes } from 'node:crypto';
import { readFile, writeFile, mkdir, rename, unlink } from 'node:fs/promises';
import { join } from 'node:path';
import { checkText } from './moderation.mjs';
import { readJob, ID as BUILD_ID } from './gen.mjs';
import { canDraw, REF_COST_PER_VIEW } from './references.mjs';

const APPS = { perceptifx: 'MF_APP_KEY_PERCEPTIFX' }; // app id -> optional env var holding a hand-set key (old way)
const APP_NAMES = { perceptifx: 'Perceptifx' };
const KEY_PREFIX = 'mfk_', MAX_KEYS = 20;
const KEYS = () => join(process.env.MF_APP_KEYS_DIR || '/data/app-keys', 'keys.json');
const DIR = () => process.env.MF_APP_REQUESTS_DIR || '/data/app-requests';
const FILE = () => join(DIR(), 'requests.json');
const REMOVED = () => join(process.env.MF_REMOVED_DIR || '/data/removed', 'removed.json');
const MOVES = () => join(process.env.MF_CATEGORIES_DIR || '/data/categories', 'moves.json');
const PER_DAY = 20, MAX_OPEN = 50, PER_MIN = 60;
const ID = /^[A-Za-z0-9][A-Za-z0-9_.~-]{0,119}$/;
const sha = v => createHash('sha256').update(String(v)).digest();
const same = (a, b) => timingSafeEqual(sha(a), sha(b)); // equal-length digests, so the compare never leaks length
const clean = (s, n) => String(s ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const rate = new Map(); // app -> [count, windowStart]
// One-tap Connect (Edgar 2026-12-18: "We want a one-tap connector for all of the connectors"). The app sends the owner
// here, the signed-in owner taps Allow, and the app swaps a 5-minute one-time code (PKCE S256) for its own mfk_ key.
// Only these exact return addresses are allowed; more can be added in MF_APP_CONNECT_REDIRECTS (comma separated, exact).
const CONNECT_REDIRECTS = { perceptifx: ['https://perceptifx.com/api/hub/connectors/modelforge/callback'] };
const redirectsFor = app => [...(CONNECT_REDIRECTS[app] || []),
  ...String(process.env.MF_APP_CONNECT_REDIRECTS || '').split(',').map(x => x.trim()).filter(Boolean)];
const codes = new Map(); // sha256(code) -> { app, redirect_uri, challenge, exp }

const hashHex = v => createHash('sha256').update(String(v)).digest('hex');
async function readKeys() { const d = await readJson(KEYS(), {}); return Array.isArray(d.keys) ? d.keys : []; }
async function writeKeys(list) {
  await mkdir(join(KEYS(), '..'), { recursive: true });
  const tmp = KEYS() + '.part'; await writeFile(tmp, JSON.stringify({ keys: list }, null, 1), { mode: 0o600 }); await rename(tmp, KEYS());
}
/* Which app this bearer key belongs to, or null. With no key made and no env key set, nothing can sign in (fails closed). */
export async function appFor(header) {
  const m = /^Bearer\s+(\S{16,256})$/.exec(String(header || ''));
  if (!m) return null;
  if (m[1].startsWith(KEY_PREFIX)) {
    const h = Buffer.from(hashHex(m[1]), 'hex');
    const hit = (await readKeys()).find(k => !k.revoked && APPS[k.app] && /^[0-9a-f]{64}$/.test(k.hash || '') && timingSafeEqual(Buffer.from(k.hash, 'hex'), h));
    return hit ? hit.app : null;
  }
  for (const [app, env] of Object.entries(APPS)) { const key = process.env[env] || ''; if (key.length >= 16 && same(m[1], key)) return app; }
  return null;
}
const anyKey = async () => Object.values(APPS).some(env => (process.env[env] || '').length >= 16) || (await readKeys()).some(k => !k.revoked);
function limited(app) {
  const now = Date.now(), r = rate.get(app);
  if (!r || now - r[1] > 60_000) { rate.set(app, [1, now]); return false; }
  return ++r[0] > PER_MIN;
}
async function readJson(file, fallback) { try { return JSON.parse(await readFile(file, 'utf8')); } catch { return fallback; } }
async function body(req, max = 64 * 1024) {
  let b = ''; for await (const c of req) { b += c; if (b.length > max) throw Object.assign(new Error('too large'), { code: 413 }); }
  try { return JSON.parse(b || '{}'); } catch { return null; }
}
async function readReqs() { const d = await readJson(FILE(), {}); return Array.isArray(d.requests) ? d.requests : []; }
async function writeReqs(list) {
  await mkdir(DIR(), { recursive: true });
  const tmp = FILE() + '.part'; await writeFile(tmp, JSON.stringify({ requests: list }, null, 1)); await rename(tmp, FILE());
}
let queue = Promise.resolve(); // one change at a time
const locked = fn => (queue = queue.then(fn, fn));

/* The Models page's list as an app should see it: deleted models hidden, the owner's category moves applied. */
async function models(root, origin) {
  const lib = await readJson(join(root, 'models', 'library.json'), { models: [], categories: [] });
  const removed = (await readJson(REMOVED(), {})).removed || {}, moves = (await readJson(MOVES(), {})).moves || {};
  const out = (lib.models || []).filter(m => m && ID.test(m.id || '') && !removed[m.id]).map(m => {
    const checks = Array.isArray(m.checks) ? m.checks : [];
    return { id: m.id, title: clean(m.title, 120), category: moves[m.id] || m.category || '', date: m.date || '', kind: m.kind || '',
      summary: clean(m.summary, 400), use: clean(m.use, 200), checks_passed: checks.filter(c => Array.isArray(c) && c[1] === true).length,
      checks_total: checks.length, sha256: m.sha256 || '', view_url: `${origin}/models/?m=${encodeURIComponent(m.id)}` };
  });
  return { models: out, categories: (lib.categories || []).map(c => ({ id: c.id, label: c.label })) };
}
const publicReq = r => ({ id: r.id, title: r.title, details: r.details, category: r.category, purpose: r.purpose, references: r.references,
  deadline: r.deadline, requested_by: r.requested_by, status: r.status, note: r.note || '', created: r.created, decided: r.decided || '' });

const REF_ESTIMATE = Math.ceil(400 * REF_COST_PER_VIEW); // 4 attempted image views, estimated cents
const REQUEST_ID = /^req-[0-9]{8}-[a-f0-9]{8}$/;
function moneyCents(value) {
  if (!/^\d{1,4}(?:\.\d{1,2})?$/.test(String(value || ''))) return 0;
  return Math.round(Number(value) * 100);
}
function referencePlan() {
  const cap = moneyCents(process.env.MF_APP_REFERENCE_BUDGET_USD);
  const reserve = moneyCents(process.env.MF_APP_REFERENCE_RESERVE_USD);
  return reserve >= REF_ESTIMATE && cap >= reserve ? { cap, reserve } : null;
}
const buildEnabled = () => process.env.MF_APP_OWNER_BUILDS === '1' && Boolean(referencePlan()) && canDraw();

// A durable slot is deliberately retained after any admitted start, even when the bill or result is unknown.
// The first reservation fixes this month's estimate and ceiling; reducing the configured ceiling still takes effect.
// Changing the reserve or raising the ceiling requires the next month rather than resetting spend already authorized.
async function reserveReferenceSlot(jobId, now) {
  const plan = referencePlan();
  if (!plan) return false;
  const month = now.toISOString().slice(0, 7);
  const dir = join(DIR(), 'reference-reservations', month);
  await mkdir(dir, {recursive:true});
  const policyFile = join(dir, 'policy.json');
  try { await writeFile(policyFile, JSON.stringify(plan), {flag:'wx'}); }
  catch (e) { if (e.code !== 'EEXIST') throw e; }
  const policy = await readJson(policyFile, null);
  if (!policy || !Number.isSafeInteger(policy.cap) || policy.reserve !== plan.reserve) return false;
  const slots = Math.floor(Math.min(policy.cap, plan.cap) / policy.reserve);
  for (let i = 0; i < slots; i++) {
    try { await writeFile(join(dir, String(i)), jobId, {flag:'wx'}); return true; }
    catch (e) { if (e.code !== 'EEXIST') throw e; }
  }
  return false;
}
const requestFingerprint = req => hashHex(String(req.headers.authorization || '').replace(/^Bearer\s+/i, ''));
const buildStates = new Set(['preparing','queued','building','succeeded','failed','canceled','cancelled']);
async function requestWithBuild(r, origin, allowed) {
  const base = publicReq(r);
  if (!allowed || !BUILD_ID.test(r.build_id || '')) return base;
  const job = await readJob(r.build_id).catch(() => null);
  const status = job && buildStates.has(job.status) ? job.status : r.build_start_failed ? 'failed' : 'start-unconfirmed';
  return {...base, build: { status, id: r.build_id, ...(status === 'succeeded' && job?.model ? {
    workbench_url: `${origin}/workbench/?model=job-${encodeURIComponent(r.build_id)}`,
  } : {}) }};
}

/* /api/apps/v1/* — app key only. Returns true when it answered. */
export async function handleApps(req, res, url, { json, root, origin }) {
  const path = url.pathname;
  if (!path.startsWith('/api/apps/v1/')) return false;
  if (!(await anyKey())) return json(res, 503, { error: 'App access is not set up yet. Make a key on Settings > Connections.' }), true;
  const app = await appFor(req.headers.authorization);
  if (!app) return json(res, 401, { error: 'Bad or missing app key.' }), true;
  if (limited(app)) return json(res, 429, { error: 'Too many requests. Wait a minute.' }), true;
  const sub = path.slice('/api/apps/v1/'.length);
  if (sub === 'models' && req.method === 'GET') {
    const { models: all, categories } = await models(root, origin);
    const q = clean(url.searchParams.get('q'), 80).toLowerCase(), cat = clean(url.searchParams.get('category'), 200);
    const limit = Math.min(Math.max(+url.searchParams.get('limit') || 50, 1), 200);
    let list = all;
    if (cat) list = list.filter(m => m.category === cat);
    if (q) list = list.filter(m => (m.title + ' ' + m.summary + ' ' + m.id + ' ' + m.category).toLowerCase().includes(q));
    return json(res, 200, { app, total: list.length, models: list.slice(0, limit), categories }), true;
  }
  if (sub.startsWith('models/') && req.method === 'GET') {
    const id = decodeURIComponent(sub.slice(7));
    const m = ID.test(id) ? (await models(root, origin)).models.find(x => x.id === id) : null;
    return m ? json(res, 200, { app, model: m }) : json(res, 404, { error: 'No model with that id.' }), true;
  }
  if (sub === 'requests' && req.method === 'GET') {
    const fingerprint = requestFingerprint(req);
    // The app id is shared by many individual keys. The owner UI alone can see legacy rows with no key binding.
    const mine = await Promise.all((await readReqs()).filter(r => r.app === app && r.request_key_hash === fingerprint).slice(-100).reverse()
      .map(r => requestWithBuild(r, origin, true)));
    return json(res, 200, { app, requests: mine }), true;
  }
  if (sub === 'requests' && req.method === 'POST') {
    let b; try { b = await body(req); } catch (e) { return json(res, e.code || 400, { error: 'Request is too large.' }), true; }
    if (!b || typeof b !== 'object') return json(res, 400, { error: 'Send JSON.' }), true;
    const title = clean(b.title, 120), details = clean(b.details, 2000);
    if (!title || !details) return json(res, 400, { error: 'A title and details are needed.' }), true;
    const references = (Array.isArray(b.references) ? b.references : []).slice(0, 10).map(u => clean(u, 500))
      .filter(u => { try { return new URL(u).protocol === 'https:'; } catch { return false; } });
    const deadline = /^\d{4}-\d{2}-\d{2}$/.test(String(b.deadline || '')) ? b.deadline : '';
    const mod = await checkText(title, details, clean(b.purpose, 500)).catch(() => ({ status: 'unchecked' }));
    if (mod.status === 'flagged') return json(res, 422, { error: 'This request was not accepted by the content check.' }), true;
    const out = await locked(async () => {
      const list = await readReqs(), day = Date.now() - 86_400_000, mine = list.filter(r => r.app === app);
      if (mine.filter(r => Date.parse(r.created) > day).length >= PER_DAY) return [429, { error: `Daily limit of ${PER_DAY} requests reached.` }];
      if (mine.filter(r => r.status === 'waiting').length >= MAX_OPEN) return [429, { error: `${MAX_OPEN} requests are already waiting for the owner.` }];
      const r = { id: 'req-' + new Date().toISOString().slice(0, 10).replace(/-/g, '') + '-' + randomBytes(4).toString('hex'), app, title, details,
        category: clean(b.category, 80), purpose: clean(b.purpose, 500), references, deadline, requested_by: clean(b.requested_by, 80),
        status: 'waiting', moderation: mod.status || 'unchecked', created: new Date().toISOString(), request_key_hash: requestFingerprint(req) };
      list.push(r); await writeReqs(list.slice(-2000));
      return [201, { app, request: publicReq(r), message: 'Saved. It waits for the ModelForge owner to approve it. No build has started.' }];
    });
    return json(res, out[0], out[1]), true;
  }
  return json(res, 404, { error: 'Not found.' }), true;
}

/* Only the signed-in browser owner can explicitly start a paid text build. Old Approve stays a no-spend action. */
const startOwnerBuild = async (args, options) => (await import('./builds.mjs')).createBuild(args, options);
export async function handleAppRequests(req, res, url, { json, authed, startBuild = startOwnerBuild }) {
  if (!authed(req)) return json(res, 401, { error: 'Sign in first.' });
  if (url.pathname.startsWith('/api/app-keys')) return appKeys(req, res, url, json);
  if (url.pathname === '/api/app-requests' && req.method === 'GET') {
    const rows = (await readReqs()).slice(-100).reverse();
    return json(res, 200, { owner_builds_enabled: buildEnabled(), reference_estimate_usd: (referencePlan()?.reserve || REF_ESTIMATE) / 100,
      requests: await Promise.all(rows.map(async r => ({...await requestWithBuild(r, '', true), app:r.app, can_start_text_build: !!r.request_key_hash && !r.references?.length}))) });
  }
  if (url.pathname === '/api/app-requests/decide' && req.method === 'POST') {
    if (req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Missing X-MF header.' });
    let b; try { b = await body(req, 8192); } catch { return json(res, 413, { error: 'Too large.' }); }
    const id = clean(b?.id, 60), decision = b?.decision, note = clean(b?.note, 500);
    if (!['approved', 'declined', 'approve-and-build'].includes(decision)) return json(res, 400, { error: 'Unknown request decision.' });
    if (decision === 'approve-and-build') {
      if (b.confirm_build !== true) return json(res, 400, { error: 'Confirm the build and its potential cost.' });
      if (!REQUEST_ID.test(id)) return json(res, 404, { error: 'No request with that id.' });
      const result = await locked(async () => {
        const list = await readReqs(), r = list.find(x => x.id === id);
        if (!r || r.app !== 'perceptifx') return [404, { error: 'No request with that id.' }];
        if (r.build_id) return [200, {request: await requestWithBuild(r, '', true)}];
        if (!buildEnabled()) return [503, { error: 'Text builds need an enabled pilot and explicit reference budget and reservation.' }];
        if (!['waiting', 'approved'].includes(r.status)) return [409, { error: 'This request cannot be built.' }];
        if (!r.request_key_hash || r.references?.length) return [422, { error: 'This starter route needs a new text-only request; use Uploads for a reference-based model.' }];
        const workspace = join(DIR(), 'build-starts');
        await mkdir(workspace, { recursive: true });
        const now = new Date();
        const jobId = now.toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z') + '-' + randomBytes(3).toString('hex');
        const marker = join(workspace, r.id);
        try { await writeFile(marker, jobId, { flag:'wx' }); }
        catch (e) { if(e.code === 'EEXIST') return [409, {error:'A start is already recorded. Check ModelForge Uploads before trying again.'}]; throw e; }
        if (!await reserveReferenceSlot(jobId, now)) {
          await unlink(marker); // budget denial is known to be before a build or any provider call
          return [429, { error: 'The pilot’s monthly reference allowance cannot admit this build. Nothing started.' }];
        }
        r.status = 'approved'; r.decided = now.toISOString(); r.build_id = jobId;
        await writeReqs(list);
        try {
          const [code, out] = await startBuild({ instruction: `Make ${r.title}. ${r.details}` }, { appBuildId: jobId });
          if (code >= 400 || out?.job?.id !== jobId) {
            r.build_start_failed = true; await writeReqs(list);
            return [code >= 400 ? code : 502, {error: out?.error || 'The build did not start. Check Uploads.'}];
          }
          return [202, {request: await requestWithBuild(r, '', true)}];
        } catch {
          return [502, {error:'Could not confirm that the build started. Check Uploads; it will not be restarted automatically.'}];
        }
      });
      return json(res, result[0], result[1]);
    }
    const out = await locked(async () => {
      const list = await readReqs(), r = list.find(x => x.id === id);
      if (!r) return [404, { error: 'No request with that id.' }];
      if (r.build_id) return [409, { error: 'This request is already tied to a build.' }];
      r.status = decision; r.note = note; r.decided = new Date().toISOString();
      await writeReqs(list); return [200, { request: publicReq(r) }];
    });
    return json(res, out[0], out[1]);
  }
  return json(res, 404, { error: 'Not found.' });
}

/* /api/app-keys — the signed-in owner makes, lists and revokes app keys (same pattern as HashRecall IQ's /admin keys).
   A new key is returned ONCE in the create answer and never again; only its hash and last 4 characters are kept. */
const publicKey = k => ({ id: k.id, app: k.app, app_name: APP_NAMES[k.app] || k.app, tail: k.tail, created: k.created, revoked: k.revoked || '', via: k.via || 'settings' });
/* Make one app key. The key itself is returned once and only its hash and last 4 characters are kept. */
const mintKey = (app, via) => locked(async () => {
  const list = await readKeys();
  if (list.filter(k => !k.revoked).length >= MAX_KEYS) return [429, { error: `${MAX_KEYS} keys are already active. Revoke one first.` }];
  const key = KEY_PREFIX + randomBytes(32).toString('base64url');
  const k = { id: 'key-' + randomBytes(6).toString('hex'), app, hash: hashHex(key), tail: key.slice(-4), created: new Date().toISOString(), via };
  list.push(k); await writeKeys(list);
  return [201, { key, ...publicKey(k) }];
});
async function appKeys(req, res, url, json) {
  if (url.pathname === '/api/app-keys' && req.method === 'GET') {
    const keys = (await readKeys()).slice().reverse().map(publicKey);
    return json(res, 200, { keys, apps: Object.entries(APP_NAMES).map(([id, name]) => ({ id, name })) });
  }
  if (req.method !== 'POST' || !['/api/app-keys', '/api/app-keys/revoke'].includes(url.pathname)) return json(res, 404, { error: 'Not found.' });
  if (req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Missing X-MF header.' });
  let b; try { b = await body(req, 4096); } catch { return json(res, 413, { error: 'Too large.' }); }
  if (url.pathname === '/api/app-keys') {
    const app = clean(b?.app, 40);
    if (!APPS[app]) return json(res, 400, { error: 'Unknown app.' });
    const out = await mintKey(app, 'settings');
    return json(res, out[0], out[0] === 201 ? { ...out[1], message: 'Copy this key now. It will not be shown again.' } : out[1]);
  }
  const id = clean(b?.id, 40);
  const out = await locked(async () => {
    const list = await readKeys(), k = list.find(x => x.id === id);
    if (!k) return [404, { error: 'No key with that id.' }];
    if (!k.revoked) { k.revoked = new Date().toISOString(); await writeKeys(list); }
    return [200, { key: publicKey(k) }];
  });
  return json(res, out[0], out[1]);
}

/* /api/apps/connect/* — one-tap Connect for a BIRCO app (Perceptifx). authorize: GET shows Allow / Cancel to the signed-in
   owner, POST answers with a one-time code on the app's exact return address. token: the app swaps code + PKCE verifier
   for its own mfk_ key, which shows up (and can be revoked) on Settings > Connections. Nothing else is reachable. */
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const CONNECT_HEAD = { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', 'X-Frame-Options': 'DENY',
  'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'", 'Referrer-Policy': 'no-referrer' };
const connectPage = (title, inner) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title>
<style>body{margin:0;font:16px/1.45 system-ui,sans-serif;background:#F4F6F8;color:#0F2437}main{max-width:420px;margin:0 auto;padding:24px 16px}h1{font-size:20px;margin:0 0 12px}
.card{background:#fff;border:1px solid #D9DEE3;border-radius:12px;padding:16px}button{font:inherit;width:100%;padding:12px;border-radius:10px;border:1px solid #007BFF;background:#007BFF;color:#fff;font-weight:700;margin-top:12px}
button.sec{background:#fff;color:#0F2437;border-color:#C0C6CC}a{color:#007BFF}</style></head><body><main><h1>${esc(title)}</h1><div class="card">${inner}</div></main></body></html>`;
async function formBody(req) {
  let s = ''; for await (const c of req) { s += c; if (s.length > 8192) throw new Error('too large'); }
  return Object.fromEntries(new URLSearchParams(s));
}
const S256 = /^[A-Za-z0-9_-]{43,128}$/;
export async function handleAppConnect(req, res, url, { json, authed }) {
  const send = (code, html, h = {}) => { res.writeHead(code, { ...CONNECT_HEAD, ...h }); res.end(html); };
  if (url.pathname === '/api/apps/connect/authorize' && (req.method === 'GET' || req.method === 'POST')) {
    let q; try { q = req.method === 'POST' ? await formBody(req) : Object.fromEntries(url.searchParams); } catch { return send(413, connectPage('Connect', '<p>Too large.</p>')); }
    const app = clean(q.app, 40);
    if (!APPS[app] || !redirectsFor(app).includes(q.redirect_uri)) return send(400, connectPage('Connect', '<p>This connect link is not valid. Start again from the app.</p>'));
    const back = params => { const u = new URL(q.redirect_uri); for (const [k, v] of Object.entries(params)) if (v) u.searchParams.set(k, v); res.writeHead(302, { Location: u.toString(), 'Cache-Control': 'no-store' }); res.end(); };
    const state = clean(q.state, 200);
    if (q.code_challenge_method !== 'S256' || !S256.test(q.code_challenge || '')) return back({ error: 'invalid_request', state });
    const name = APP_NAMES[app];
    if (!authed(req)) return send(200, connectPage('Sign in to ModelForge', `<p>Sign in to ModelForge first, then go back to ${esc(name)} and tap Connect again.</p><p><a href="/login">Sign in</a></p>`));
    if (req.method === 'GET') {
      const hidden = ['app', 'redirect_uri', 'state', 'code_challenge', 'code_challenge_method'].map(k => `<input type="hidden" name="${k}" value="${esc(q[k])}">`).join('');
      // Chrome applies CSP form-action to the redirect after a form posts too, so 'self' alone silently blocks the 302 back
      // to the app and Allow / Cancel look dead (Edgar 2026-12-18, Fold). Allow only this app's own return-address origins.
      const origins = [...new Set(redirectsFor(app).map(r => { try { return new URL(r).origin; } catch { return ''; } }).filter(Boolean))];
      const csp = CONNECT_HEAD['Content-Security-Policy'].replace("form-action 'self'", `form-action 'self' ${origins.join(' ')}`);
      return send(200, connectPage('Connect ModelForge', `<form method="post" action="/api/apps/connect/authorize">${hidden}
<p>Let <b>${esc(name)}</b> use ModelForge?</p><p>It can list your models and ask you for new ones. Nothing is built or paid for without you. You can cut it off on Settings › Connections.</p>
<button name="decision" value="allow">Allow</button><button class="sec" name="decision" value="deny">Cancel</button></form>`), { 'Content-Security-Policy': csp });
    }
    if (q.decision !== 'allow') return back({ error: 'access_denied', state });
    for (const [k, v] of codes) if (v.exp < Date.now()) codes.delete(k);
    const code = randomBytes(32).toString('base64url');
    codes.set(hashHex(code), { app, redirect_uri: q.redirect_uri, challenge: q.code_challenge, exp: Date.now() + 300_000 });
    return back({ code, state });
  }
  if (url.pathname === '/api/apps/connect/token' && req.method === 'POST') {
    let b; try { b = String(req.headers['content-type'] || '').includes('json') ? await body(req, 8192) : await formBody(req); } catch { return json(res, 413, { error: 'invalid_request' }); }
    b = b || {};
    const k = hashHex(String(b.code || '')), c = codes.get(k); codes.delete(k); // one-time, even when the rest is wrong
    if (!c || c.exp < Date.now() || c.app !== b.app || c.redirect_uri !== b.redirect_uri) return json(res, 400, { error: 'invalid_grant' });
    const got = createHash('sha256').update(String(b.code_verifier || '')).digest('base64url');
    if (got.length !== c.challenge.length || !timingSafeEqual(Buffer.from(got), Buffer.from(c.challenge))) return json(res, 400, { error: 'invalid_grant' });
    const out = await mintKey(c.app, 'connect');
    if (out[0] !== 201) return json(res, out[0], out[1]);
    return json(res, 200, { key: out[1].key, app: c.app, app_name: out[1].app_name, tail: out[1].tail });
  }
  return json(res, 404, { error: 'Not found.' });
}
