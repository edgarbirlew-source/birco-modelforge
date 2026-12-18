// Apps API v1 (Edgar 2026-12-18: "set up ModelForge as a connector inside Perceptifx").
// Other BIRCO apps read the model library and ask for new models with their own key. Each app has its own key in its
// own env var (MF_APP_KEY_<APP>), so one app can be cut off without touching the others. Read-only for models:
// metadata and a link to the Models page, never the model file. A request only waits on the owner's Approve or
// Decline; NOTHING here starts a build or calls a paid service. The owner makes an approved model on the Uploads screen.
import { createHash, timingSafeEqual, randomBytes } from 'node:crypto';
import { readFile, writeFile, mkdir, rename } from 'node:fs/promises';
import { join } from 'node:path';
import { checkText } from './moderation.mjs';

const APPS = { perceptifx: 'MF_APP_KEY_PERCEPTIFX' }; // app id -> env var holding its key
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

/* Which app this bearer key belongs to, or null. An app with no key set can't sign in (fails closed). */
export function appFor(header) {
  const m = /^Bearer\s+(\S{16,256})$/.exec(String(header || ''));
  if (!m) return null;
  for (const [app, env] of Object.entries(APPS)) { const key = process.env[env] || ''; if (key.length >= 16 && same(m[1], key)) return app; }
  return null;
}
const anyKey = () => Object.values(APPS).some(env => (process.env[env] || '').length >= 16);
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

/* /api/apps/v1/* — app key only. Returns true when it answered. */
export async function handleApps(req, res, url, { json, root, origin }) {
  const path = url.pathname;
  if (!path.startsWith('/api/apps/v1/')) return false;
  if (!anyKey()) return json(res, 503, { error: 'App access is not set up yet.' }), true;
  const app = appFor(req.headers.authorization);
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
    const mine = (await readReqs()).filter(r => r.app === app).slice(-100).reverse().map(publicReq);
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
        status: 'waiting', moderation: mod.status || 'unchecked', created: new Date().toISOString() };
      list.push(r); await writeReqs(list.slice(-2000));
      return [201, { app, request: publicReq(r), message: 'Saved. It waits for the ModelForge owner to approve it. No build has started.' }];
    });
    return json(res, out[0], out[1]), true;
  }
  return json(res, 404, { error: 'Not found.' }), true;
}

/* /api/app-requests — the signed-in owner sees every app's requests and approves or declines them.
   Approve only marks the request: nothing is built or paid for until the owner starts it on the Uploads screen. */
export async function handleAppRequests(req, res, url, { json, authed }) {
  if (!authed(req)) return json(res, 401, { error: 'Sign in first.' });
  if (url.pathname === '/api/app-requests' && req.method === 'GET') return json(res, 200, { requests: (await readReqs()).slice().reverse() });
  if (url.pathname === '/api/app-requests/decide' && req.method === 'POST') {
    if (req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Missing X-MF header.' });
    let b; try { b = await body(req, 8192); } catch { return json(res, 413, { error: 'Too large.' }); }
    const id = clean(b?.id, 60), decision = b?.decision, note = clean(b?.note, 500);
    if (!['approved', 'declined'].includes(decision)) return json(res, 400, { error: 'Decision must be approved or declined.' });
    const out = await locked(async () => {
      const list = await readReqs(), r = list.find(x => x.id === id);
      if (!r) return [404, { error: 'No request with that id.' }];
      r.status = decision; r.note = note; r.decided = new Date().toISOString();
      await writeReqs(list); return [200, { request: r }];
    });
    return json(res, out[0], out[1]);
  }
  return json(res, 404, { error: 'Not found.' });
}
