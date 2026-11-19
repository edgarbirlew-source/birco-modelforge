// ModelForge Connect provider (BIRCO-APPLINK-HUB v1) + ask API (BIRCO-ASK v1). Node standard library only.
// OAuth 2.0 code + PKCE S256 for PontiMax Assistant IQ. Read-only. Tokens are stored only as SHA-256 hashes,
// each bound to one company. Company data comes from connect-companies.json (ProPorMit stays the building
// source of truth; ModelForge only reports its own models). Drawings: until the shared plan-reading library
// answers, sheets and labels come back as "not read, needs review".
import { createHash, randomBytes, timingSafeEqual } from 'node:crypto';
import { readFileSync, mkdirSync, appendFileSync, writeFileSync, renameSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = fileURLToPath(new URL('.', import.meta.url));
const APP_ID = 'modelforge', APP_NAME = 'ModelForge';
const HUB_ORIGINS = ['https://pm-assistant-iq-production.up.railway.app', 'https://app.pontimaxassistant.com',
  ...String(process.env.MF_CONNECT_EXTRA_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean)];
const SCOPES = ['read', 'ask:read'];
const DIR = process.env.MF_CONNECT_DIR || '/data/connect';
const STORE = () => join(DIR, 'connect.json');
const sha = v => createHash('sha256').update(String(v)).digest('hex');
const b64u = b => Buffer.from(b).toString('base64url');
const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && timingSafeEqual(x, y); };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export function companies() {
  try { return JSON.parse(readFileSync(process.env.MF_CONNECT_COMPANIES || join(HERE, 'connect-companies.json'), 'utf8')).companies || []; } catch { return []; }
}
let mem = null;
function load() {
  if (mem) return mem;
  try { mem = JSON.parse(readFileSync(STORE(), 'utf8')); } catch { mem = {}; }
  mem.clients ||= {}; mem.tokens ||= {}; return mem;
}
function save() { try { mkdirSync(DIR, { recursive: true }); writeFileSync(STORE() + '.tmp', JSON.stringify(mem)); renameSync(STORE() + '.tmp', STORE()); } catch {} }
function audit(entry) { try { mkdirSync(DIR, { recursive: true }); appendFileSync(join(DIR, 'audit.log'), JSON.stringify({ at: new Date().toISOString(), ...entry }) + '\n'); } catch {} }
const codes = new Map(); // code hash -> { client_id, redirect_uri, challenge, company, scope, exp }
const rate = new Map();  // token hash -> [count, windowStart]

const okRedirect = u => { try { const x = new URL(u); return HUB_ORIGINS.includes(x.origin) && x.pathname === `/oauth/cb/${APP_ID}` && !x.hash; } catch { return false; } };
const SEC = { 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY' };
const send = (res, code, body, h = {}) => { res.writeHead(code, { ...SEC, ...h }); res.end(body); };
const json = (res, code, obj, h = {}) => send(res, code, JSON.stringify(obj), { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ...h });
async function body(req) {
  let s = ''; for await (const c of req) { s += c; if (s.length > 8192) throw new Error('too large'); }
  if (String(req.headers['content-type'] || '').includes('application/json')) { try { return JSON.parse(s || '{}'); } catch { return {}; } }
  return Object.fromEntries(new URLSearchParams(s));
}
const origin = req => (process.env.MF_PUBLIC_URL || `https://${req.headers['x-forwarded-host'] || req.headers.host}`).replace(/\/$/, '');
const link = (req, path) => `${origin(req)}${path}${path.includes('?') ? '&' : '?'}from=pmiq`;

function bearer(req) {
  const m = String(req.headers.authorization || '').match(/^Bearer\s+([A-Za-z0-9_-]{20,200})$/); if (!m) return null;
  const h = sha(m[1]), t = load().tokens[h]; if (!t) return null;
  const co = companies().find(c => c.id === t.company); if (!co) return null;
  return { hash: h, ...t, co };
}
function limited(h) { const now = Date.now(), r = rate.get(h); if (!r || now - r[1] > 60000) { rate.set(h, [1, now]); return false; } r[0]++; return r[0] > 60; }

function page(title, inner) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#0F2437"><title>${esc(title)}</title>
<style>body{margin:0;font:16px/1.45 system-ui,-apple-system,sans-serif;background:#F4F6F8;color:#0F2437}main{max-width:420px;margin:0 auto;padding:24px 16px}
h1{font:800 20px Montserrat,system-ui,sans-serif;margin:0 0 12px}.card{background:#fff;border:1px solid #D9DEE3;border-radius:12px;padding:16px}
label{display:block;margin:12px 0 4px;font-weight:600}select,button{font:inherit;width:100%;padding:12px;border-radius:10px;border:1px solid #C0C6CC;box-sizing:border-box}
button{background:#007BFF;border-color:#007BFF;color:#fff;font-weight:700;margin-top:16px;cursor:pointer}button.sec{background:#fff;color:#0F2437;border-color:#C0C6CC}ul{padding-left:20px}</style></head>
<body><main><h1>${esc(title)}</h1><div class="card">${inner}</div></main></body></html>`;
}

// ---------- ask data (company-scoped, short, already summarized) ----------
function modelFacts(m) {
  return [{ label: 'Project', value: m.project }, { label: 'Status', value: m.status }, { label: 'Units', value: m.units || 'millimetres' },
    { label: 'Components', value: String((m.components || []).length) },
    ...(m.components || []).slice(0, 10).map(c => ({ label: c.name, value: `${c.quantity} ${c.unit || 'each'}` })),
    { label: 'Source drawing', value: m.source_drawing ? `${m.source_drawing.sheet}: ${m.source_drawing.read ? 'read' : 'not read, needs review'}` : 'none on file' },
    { label: 'Open issues', value: String((m.issues || []).length) }].slice(0, 20);
}
function summary(req, co) {
  const models = co.models || [], projects = [...new Set(models.map(m => m.project))];
  const issues = models.flatMap(m => (m.issues || []).map(i => ({ m, i })));
  const last = models.map(m => m.updated_at).sort().pop() || null;
  return { app: APP_ID, company: { id: co.id, name: co.name }, as_of: new Date().toISOString(),
    headline: `${models.length} model${models.length === 1 ? '' : 's'} in ${projects.length} project${projects.length === 1 ? '' : 's'}, ${issues.length} open issue${issues.length === 1 ? '' : 's'}`,
    facts: [{ label: 'Models', value: String(models.length) }, { label: 'Projects', value: String(projects.length) }, { label: 'Open issues', value: String(issues.length) },
      { label: 'Last updated', value: last || 'never' },
      ...projects.slice(0, 8).map(p => ({ label: `Models in ${p}`, value: String(models.filter(m => m.project === p).length) }))].slice(0, 12),
    attention: issues.slice(0, 10).map(({ m, i }) => ({ title: i.title, detail: `${m.title} (${m.project})`, url: link(req, `/workbench/?model=${encodeURIComponent(m.id)}`), due: i.due || null })) };
}
function findModel(co, ref) {
  const q = String(ref || '').toLowerCase().trim(); const ms = co.models || [];
  return ms.find(m => m.id.toLowerCase() === q) || ms.find(m => m.title.toLowerCase() === q) || null;
}
function candidates(list, q) { q = String(q || '').toLowerCase(); return list.filter(x => x.title.toLowerCase().includes(q) || q.split(/\s+/).some(w => w && x.title.toLowerCase().includes(w))).slice(0, 5); }
function status(req, co, ref, kind) {
  kind = kind || 'model';
  if (kind === 'model') {
    const m = findModel(co, ref);
    if (!m) return { found: false, kind, candidates: candidates(co.models || [], ref).map(x => ({ kind: 'model', id: x.id, title: x.title })) };
    return { found: true, kind, id: m.id, title: m.title, status: m.status, as_of: m.updated_at, facts: modelFacts(m),
      next_steps: (m.issues || []).slice(0, 5).map(i => i.title), url: link(req, `/workbench/?model=${encodeURIComponent(m.id)}`) };
  }
  if (kind === 'project') {
    const projects = [...new Set((co.models || []).map(m => m.project))].map(p => ({ id: p, title: p }));
    const p = projects.find(x => x.id.toLowerCase() === String(ref || '').toLowerCase().trim());
    if (!p) return { found: false, kind, candidates: candidates(projects, ref).map(x => ({ kind: 'project', id: x.id, title: x.title })) };
    const ms = co.models.filter(m => m.project === p.id);
    return { found: true, kind, id: p.id, title: p.title, status: ms.every(m => m.status === 'published') ? 'all models published' : 'in progress',
      as_of: ms.map(m => m.updated_at).sort().pop(), facts: ms.slice(0, 20).map(m => ({ label: m.title, value: m.status })),
      next_steps: ms.flatMap(m => (m.issues || []).map(i => `${m.title}: ${i.title}`)).slice(0, 5), url: link(req, '/workbench/') };
  }
  return { found: false, kind, candidates: [], note: 'ModelForge answers kind=model or kind=project.' };
}
function search(req, co, q, limit) {
  q = String(q || '').toLowerCase().trim(); limit = Math.min(Math.max(+limit || 10, 1), 10); if (!q) return { results: [] };
  const out = [];
  for (const m of co.models || []) {
    if ((m.title + ' ' + m.project + ' ' + m.id).toLowerCase().includes(q)) out.push({ kind: 'model', id: m.id, title: m.title, snippet: `${m.project}, ${m.status}`, url: link(req, `/workbench/?model=${encodeURIComponent(m.id)}`), updated_at: m.updated_at });
    for (const c of m.components || []) if (c.name.toLowerCase().includes(q)) out.push({ kind: 'component', id: `${m.id}:${c.id}`, title: c.name, snippet: `${c.quantity} ${c.unit || 'each'} in ${m.title}`, url: link(req, `/workbench/?model=${encodeURIComponent(m.id)}`), updated_at: m.updated_at });
    const s = m.source_drawing; if (s && (s.sheet.toLowerCase().includes(q) || q.includes('sheet') || q.includes('drawing'))) out.push({ kind: 'sheet', id: `${m.id}:${s.sheet}`, title: s.sheet, snippet: s.read ? `read, used by ${m.title}` : 'not read, needs review', url: link(req, `/workbench/?model=${encodeURIComponent(m.id)}`), updated_at: m.updated_at });
  }
  return { results: out.slice(0, limit) };
}
const cap = obj => { let s = JSON.stringify(obj); while (Buffer.byteLength(s) > 8000) { for (const k of ['facts', 'attention', 'results', 'candidates']) if (Array.isArray(obj[k]) && obj[k].length) obj[k].pop(); s = JSON.stringify(obj); } return obj; };

// ---------- router ----------
export async function handleConnect(req, res, url, { authed }) {
  const p = url.pathname;
  if (p === '/.well-known/oauth-authorization-server' && req.method === 'GET') {
    const o = origin(req);
    return json(res, 200, { issuer: o, authorization_endpoint: o + '/oauth/authorize', token_endpoint: o + '/oauth/token', registration_endpoint: o + '/oauth/register',
      revocation_endpoint: o + '/oauth/revoke', scopes_supported: SCOPES, response_types_supported: ['code'], grant_types_supported: ['authorization_code'],
      code_challenge_methods_supported: ['S256'], token_endpoint_auth_methods_supported: ['none'] }), true;
  }
  if (p === '/.well-known/birco-ask.json' && req.method === 'GET') {
    return json(res, 200, { app: APP_ID, name: APP_NAME, version: 1, topics: ['3D models', 'model status', 'components', 'quantities', 'units', 'source drawings', 'sheets'],
      examples: ['What models are open on the GT40 project?', 'What are the components and quantities in the GT40 G6 model?', 'Which drawing sheets still need review?'],
      endpoints: { summary: '/api/connect/v1/ask/summary', status: '/api/connect/v1/ask/status', search: '/api/connect/v1/ask/search' },
      status_kinds: ['model', 'project'], search_kinds: ['model', 'component', 'sheet'], actions: [], scopes: ['ask:read'] }), true;
  }
  if (p === '/oauth/register' && req.method === 'POST') {
    let b; try { b = await body(req); } catch { return json(res, 413, { error: 'invalid_client_metadata' }), true; }
    const uris = Array.isArray(b.redirect_uris) ? b.redirect_uris : [];
    if (!uris.length || !uris.every(okRedirect)) return json(res, 400, { error: 'invalid_redirect_uri', error_description: `redirect_uris must be ${HUB_ORIGINS[0]}/oauth/cb/${APP_ID} or the app.pontimaxassistant.com equivalent` }), true;
    const id = 'mfc_' + b64u(randomBytes(12)); const db = load();
    db.clients[id] = { client_name: String(b.client_name || 'PontiMax Assistant IQ').slice(0, 80), redirect_uris: uris, created: new Date().toISOString() }; save();
    return json(res, 201, { client_id: id, client_id_issued_at: Math.floor(Date.now() / 1000), client_name: db.clients[id].client_name, redirect_uris: uris,
      token_endpoint_auth_method: 'none', grant_types: ['authorization_code'], response_types: ['code'], scope: SCOPES.join(' ') }), true;
  }
  if (p === '/oauth/authorize') {
    const q = req.method === 'POST' ? await body(req).catch(() => ({})) : Object.fromEntries(url.searchParams);
    const c = load().clients[q.client_id];
    if (!c || !c.redirect_uris.includes(q.redirect_uri)) return send(res, 400, page('Connect', '<p>This connect link is not valid. Start again from PontiMax Assistant IQ.</p>'), { 'Content-Type': 'text/html; charset=utf-8' }), true;
    const back = (params) => { const u = new URL(q.redirect_uri); for (const [k, v] of Object.entries(params)) if (v != null) u.searchParams.set(k, v); return send(res, 302, '', { Location: u.toString() }), true; };
    if (q.response_type !== 'code' || q.code_challenge_method !== 'S256' || !/^[A-Za-z0-9_-]{43,128}$/.test(q.code_challenge || '')) return back({ error: 'invalid_request', error_description: 'PKCE S256 is required', state: q.state });
    const scope = String(q.scope || 'read ask:read').split(/\s+/).filter(s => SCOPES.includes(s)).join(' ') || 'read';
    // ModelForge has one owner sign-in today; that person is the Owner and the only one who can approve.
    if (!authed(req)) return send(res, 200, page('Sign in to ModelForge', `<p>Sign in to ModelForge first, then go back to PontiMax Assistant IQ and press Connect again.</p><p><a href="/login">Sign in</a></p>`), { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' }), true;
    const cos = companies();
    if (req.method === 'GET') {
      const hidden = ['client_id', 'redirect_uri', 'state', 'code_challenge', 'code_challenge_method', 'response_type'].map(k => `<input type="hidden" name="${k}" value="${esc(q[k] || '')}">`).join('') + `<input type="hidden" name="scope" value="${esc(scope)}">`;
      return send(res, 200, page('Connect ModelForge', `<form method="post" action="/oauth/authorize">${hidden}
<p>Allow <b>${esc(c.client_name)}</b> to see your company in ModelForge? Read only.</p>
<ul><li>See your models, components and quantities</li>${scope.includes('ask:read') ? '<li>Let PontiMax Assistant IQ read summaries and answer questions</li>' : ''}</ul>
<label for="co">Company</label><select id="co" name="company">${cos.map(x => `<option value="${esc(x.id)}">${esc(x.name)}</option>`).join('')}</select>
<button name="decision" value="allow">Allow</button><button class="sec" name="decision" value="deny">Cancel</button></form>`), { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' }), true;
    }
    if (q.decision !== 'allow') return back({ error: 'access_denied', state: q.state });
    if (!cos.some(x => x.id === q.company)) return back({ error: 'invalid_request', error_description: 'unknown company', state: q.state });
    const code = b64u(randomBytes(32));
    codes.set(sha(code), { client_id: q.client_id, redirect_uri: q.redirect_uri, challenge: q.code_challenge, company: q.company, scope, exp: Date.now() + 600000 });
    return back({ code, state: q.state });
  }
  if (p === '/oauth/token' && req.method === 'POST') {
    const b = await body(req).catch(() => ({})); const k = sha(b.code || ''); const c = codes.get(k); codes.delete(k); // one-time
    if (b.grant_type !== 'authorization_code' || !c || c.exp < Date.now() || c.client_id !== b.client_id || c.redirect_uri !== b.redirect_uri) return json(res, 400, { error: 'invalid_grant' }), true;
    if (!same(b64u(createHash('sha256').update(String(b.code_verifier || '')).digest()), c.challenge)) return json(res, 400, { error: 'invalid_grant', error_description: 'PKCE check failed' }), true;
    const tok = 'mft_' + b64u(randomBytes(32)); const db = load();
    db.tokens[sha(tok)] = { company: c.company, client_id: c.client_id, scope: c.scope, created: new Date().toISOString(), id: b64u(randomBytes(6)) }; save();
    audit({ event: 'connect', company: c.company, client_id: c.client_id });
    return json(res, 200, { access_token: tok, token_type: 'Bearer', scope: c.scope, company: (() => { const co = companies().find(x => x.id === c.company); return { id: co.id, name: co.name }; })() }), true;
  }
  if (p === '/oauth/revoke' && req.method === 'POST') {
    const b = await body(req).catch(() => ({})); const db = load(); const h = sha(b.token || '');
    if (db.tokens[h]) { audit({ event: 'revoke', company: db.tokens[h].company, token: db.tokens[h].id }); delete db.tokens[h]; save(); }
    return send(res, 200, ''), true; // RFC 7009: 200 even for unknown tokens
  }
  // Owner's Integrations list (signed-in ModelForge owner): see and disconnect hub links.
  if (p === '/api/connect/v1/connections' && req.method === 'GET') {
    if (!authed(req)) return json(res, 401, { error: 'signed out' }), true;
    const db = load(), names = Object.fromEntries(companies().map(x => [x.id, x.name])); return json(res, 200, Object.values(db.tokens).map(t => ({ id: t.id, company: t.company, company_name: names[t.company] || t.company, client: db.clients[t.client_id]?.client_name || 'unknown', scope: t.scope, created: t.created }))), true;
  }
  if (p === '/api/connect/v1/connections/disconnect' && req.method === 'POST') {
    if (!authed(req)) return json(res, 401, { error: 'signed out' }), true;
    if (req.headers['x-mf'] !== '1') return json(res, 403, { error: 'bad request' }), true;
    const id = url.searchParams.get('id'); const db = load(); const h = Object.keys(db.tokens).find(k => db.tokens[k].id === id);
    if (!h) return json(res, 404, { error: 'not found' }), true;
    audit({ event: 'disconnect', company: db.tokens[h].company, token: id }); delete db.tokens[h]; save(); return json(res, 200, { ok: true }), true;
  }
  if (p.startsWith('/api/connect/v1/')) {
    const t = bearer(req); if (!t) return json(res, 401, { error: 'invalid_token' }, { 'WWW-Authenticate': 'Bearer' }), true;
    if (req.method !== 'GET') return json(res, 405, { error: 'read only' }), true;
    if (limited(t.hash)) return json(res, 429, { error: 'rate limited, 60 per minute' }), true;
    const need = p.startsWith('/api/connect/v1/ask/') ? 'ask:read' : 'read';
    if (!t.scope.split(' ').includes(need)) return json(res, 403, { error: 'insufficient_scope', scope: need }), true;
    audit({ event: 'read', company: t.company, token: t.id, endpoint: p });
    const co = t.co;
    if (p === '/api/connect/v1/hub-card') {
      const s = summary(req, co);
      return json(res, 200, { format: 'BIRCO-HUB-CARD', version: 1, app: { id: APP_ID, name: APP_NAME, open_url: link(req, '/workbench/') }, company: s.company, headline: s.headline,
        counts: s.facts.slice(0, 3).map(f => ({ label: f.label, value: +f.value })), attention: s.attention.slice(0, 5).map(a => ({ title: a.title, due: a.due, url: a.url })), updated_at: s.as_of }), true;
    }
    if (p === '/api/connect/v1/ask/summary') return json(res, 200, cap(summary(req, co))), true;
    if (p === '/api/connect/v1/ask/status') return json(res, 200, cap(status(req, co, url.searchParams.get('ref'), url.searchParams.get('kind')))), true;
    if (p === '/api/connect/v1/ask/search') return json(res, 200, cap(search(req, co, url.searchParams.get('q'), url.searchParams.get('limit')))), true;
    return json(res, 404, { error: 'not found' }), true;
  }
  return false;
}
