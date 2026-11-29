/* Audio.com in ModelForge (Edgar 2026-11-29: "How can we connect the audio.com directly into Model Forge?").
   The owner signs in to audio.com once (OAuth 2.1 + PKCE, scope "public"); ModelForge then lists his audio and fetches one
   clip so the Sounds page can make a car sound from it. Tokens stay on the server (MF_AUDIOCOM_DIR, default /data/audiocom).
   API: the audio.com Public API (OpenAPI 3.0 the owner shared): GET /v1/audio/list, GET /v1/audio/view?id -> play.url.
   Client: AUDIO_COM_CLIENT_ID (+ AUDIO_COM_CLIENT_SECRET) when set on Railway, otherwise ModelForge registers itself
   (dynamic client registration, which the API docs say is supported) and keeps that registration.
     GET  /api/audiocom/status       {connected, client}
     GET  /api/audiocom/connect      -> audio.com sign-in
     GET  /api/audiocom/callback     <- audio.com sign-in (code, state)
     GET  /api/audiocom/list?page    the owner's audio (id, title, seconds, category)
     GET  /api/audiocom/audio?id     the clip's bytes (from its play url, audio.com hosts only)
     POST /api/audiocom/disconnect   forget the tokens */
import { createHash, randomBytes, randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const AUTH = 'https://audio.com', API = 'https://api.audio.com';
const MAX_CLIP = 60 * 1024 * 1024;
const dir = () => process.env.MF_AUDIOCOM_DIR || '/data/audiocom';
const b64url = b => Buffer.from(b).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
async function load() { try { return JSON.parse(await readFile(join(dir(), 'state.json'), 'utf8')); } catch { return {}; } }
async function save(s) { const d = dir(), t = join(d, '.' + randomUUID() + '.tmp'); await mkdir(d, { recursive: true, mode: 0o700 }); await writeFile(t, JSON.stringify(s), { mode: 0o600 }); await rename(t, join(d, 'state.json')); }
const redirectFor = req => `https://${String(req.headers['x-forwarded-host'] || req.headers.host || '').split(',')[0].trim()}/api/audiocom/callback`;
const okHost = u => { try { const x = new URL(u); return x.protocol === 'https:' && (x.hostname === 'audio.com' || x.hostname.endsWith('.audio.com')); } catch { return false; } };

async function meta(f, u) { try { const r = await f(u, { headers: { Accept: 'application/json' }, signal: AbortSignal.timeout(15_000) }); if (r.ok) { const j = await r.json(); if (j && typeof j === 'object') return j; } } catch { } return null; }
let found = null; // discovery result, kept for the process lifetime
async function endpoints(f) { // discovery: the API's protected-resource note names the sign-in server; then that server's own metadata
  if (found) return found;
  const bases = [];
  for (const u of [API + '/.well-known/oauth-protected-resource', API + '/.well-known/oauth-protected-resource/mcp']) {
    const pr = await meta(f, u); for (const a of pr?.authorization_servers || []) if (okHost(a)) bases.push(String(a).replace(/\/$/, '')); }
  bases.push(API, AUTH);
  let m = {};
  for (const base of [...new Set(bases)]) { for (const w of ['/.well-known/oauth-authorization-server', '/.well-known/openid-configuration']) { const j = await meta(f, base + w); if (j?.authorization_endpoint || j?.registration_endpoint) { m = j; break; } } if (m.authorization_endpoint || m.registration_endpoint) break; }
  const pick = (k, d) => okHost(m[k]) ? m[k] : d;
  // the API docs: "dynamic client registration is supported (POST /auth/client, discovery at /.well-known/oauth-authorization-server)"
  const register = [...new Set([m.registration_endpoint, API + '/auth/client', AUTH + '/auth/client', API + '/auth/register', AUTH + '/auth/register'].filter(okHost))];
  const out = { authorize: pick('authorization_endpoint', AUTH + '/auth/authorize'), token: pick('token_endpoint', AUTH + '/auth/token'), register, discovered: !!(m.authorization_endpoint || m.registration_endpoint) };
  if (out.discovered) found = out;
  return out;
}

async function client(s, redirect, f, ep) {
  if (process.env.AUDIO_COM_CLIENT_ID) return { client_id: process.env.AUDIO_COM_CLIENT_ID, client_secret: process.env.AUDIO_COM_CLIENT_SECRET || '', redirect };
  if (s.client?.client_id && s.client.redirect === redirect) return s.client;
  const tried = [];
  for (const u of ep.register) {
    const r = await f(u, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, signal: AbortSignal.timeout(20_000),
      body: JSON.stringify({ client_name: 'ModelForge', redirect_uris: [redirect], grant_types: ['authorization_code', 'refresh_token'], response_types: ['code'], token_endpoint_auth_method: 'none', scope: 'public' }) });
    const j = await r.json().catch(() => ({}));
    if (r.ok && j.client_id) { s.client = { client_id: String(j.client_id), client_secret: j.client_secret ? String(j.client_secret) : '', redirect }; await save(s); return s.client; }
    tried.push(new URL(u).host + new URL(u).pathname + ' ' + r.status + (j?.message || j?.error_description || j?.error ? ' (' + String(j.message || j.error_description || j.error).slice(0, 80) + ')' : ''));
    if (r.status !== 404 && r.status !== 405) break; // a real answer (e.g. 400/422): that is the endpoint, stop guessing
  }
  console.error('audiocom register failed:', tried.join('; '));
  throw new Error('audio.com would not register ModelForge: ' + tried.join('; '));
}

async function tokenCall(s, form, f) {
  const ep = await endpoints(f), c = s.client || {}, body = new URLSearchParams({ ...form, client_id: c.client_id });
  if (c.client_secret) body.set('client_secret', c.client_secret);
  const r = await f(ep.token, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', Accept: 'application/json' }, body, signal: AbortSignal.timeout(20_000) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || !j.access_token) throw new Error('audio.com sign-in did not finish (HTTP ' + r.status + ')');
  s.token = { access_token: j.access_token, refresh_token: j.refresh_token || s.token?.refresh_token || '', expires_at: Date.now() + (Number(j.expires_in) || 3600) * 1000 };
  await save(s);
}

async function api(s, path, f) { // one call to the Public API, refreshing the token once if it ran out
  if (!s.token?.access_token) return { status: 401 };
  if (s.token.expires_at < Date.now() + 30_000 && s.token.refresh_token) await tokenCall(s, { grant_type: 'refresh_token', refresh_token: s.token.refresh_token }, f).catch(() => {});
  let r = await f(API + path, { headers: { Authorization: 'Bearer ' + s.token.access_token, Accept: 'application/json' }, signal: AbortSignal.timeout(30_000) });
  if (r.status === 401 && s.token.refresh_token) { try { await tokenCall(s, { grant_type: 'refresh_token', refresh_token: s.token.refresh_token }, f); r = await f(API + path, { headers: { Authorization: 'Bearer ' + s.token.access_token, Accept: 'application/json' }, signal: AbortSignal.timeout(30_000) }); } catch { } }
  return { status: r.status, body: await r.json().catch(() => null) };
}

/* caller has checked sign-in (and X-MF on POST). fetchImpl swappable for tests. */
export async function handleAudiocom(req, res, url, { json, send, fetchImpl = fetch }) {
  const p = url.pathname, f = fetchImpl, s = await load();
  try {
    if (p === '/api/audiocom/status') return json(res, 200, { connected: !!s.token?.access_token, client: process.env.AUDIO_COM_CLIENT_ID ? 'railway' : s.client?.client_id ? 'registered' : 'none' });
    if (p === '/api/audiocom/connect' && req.method === 'GET') {
      const redirect = redirectFor(req), ep = await endpoints(f), c = await client(s, redirect, f, ep);
      const verifier = b64url(randomBytes(32)), state = b64url(randomBytes(16));
      s.client = c; s.pending = { state, verifier, at: Date.now() }; await save(s);
      const q = new URLSearchParams({ response_type: 'code', client_id: c.client_id, redirect_uri: redirect, scope: 'public', state, code_challenge: b64url(createHash('sha256').update(verifier).digest()), code_challenge_method: 'S256' });
      return send(res, 302, '', { Location: ep.authorize + '?' + q });
    }
    if (p === '/api/audiocom/callback' && req.method === 'GET') {
      const back = m => send(res, 302, '', { Location: '/sounds/?audiocom=' + encodeURIComponent(m) });
      const pend = s.pending; delete s.pending; await save(s);
      if (url.searchParams.get('error')) return back('declined');
      if (!pend || pend.state !== url.searchParams.get('state') || Date.now() - pend.at > 15 * 60_000) return back('expired');
      await tokenCall(s, { grant_type: 'authorization_code', code: url.searchParams.get('code') || '', redirect_uri: s.client.redirect, code_verifier: pend.verifier }, f);
      return back('connected');
    }
    if (p === '/api/audiocom/disconnect' && req.method === 'POST') { delete s.token; await save(s); return json(res, 200, { ok: true }); }
    if (p === '/api/audiocom/list' && req.method === 'GET') {
      const page = Math.max(1, Math.min(999, parseInt(url.searchParams.get('page') || '1', 10) || 1));
      const r = await api(s, `/v1/audio/list?sort=newest&page=${page}&per-page=50`, f);
      if (r.status === 401) return json(res, 401, { error: 'Connect Audio.com first.' });
      if (r.status !== 200 || !Array.isArray(r.body)) return json(res, 502, { error: 'audio.com did not list your audio (HTTP ' + r.status + ').' });
      return json(res, 200, { page, items: r.body.map(a => ({ id: String(a.id), title: String(a.title || a.slug || a.id), seconds: Math.round((a.play?.duration || 0) / 100) / 10, category: a.category || '', ready: !!a.play?.url })) });
    }
    if (p === '/api/audiocom/audio' && req.method === 'GET') {
      const id = String(url.searchParams.get('id') || ''); if (!/^[0-9]{1,30}$/.test(id)) return json(res, 400, { error: 'Bad audio id.' });
      const v = await api(s, '/v1/audio/view?id=' + id, f);
      if (v.status === 401) return json(res, 401, { error: 'Connect Audio.com first.' });
      const u = v.body?.play?.url; if (v.status !== 200 || !u) return json(res, 404, { error: 'That audio is not ready to play on audio.com yet.' });
      if (!okHost(u)) return json(res, 502, { error: 'audio.com gave a file address ModelForge does not trust.' });
      const r = await f(u, { signal: AbortSignal.timeout(120_000), redirect: 'follow' });
      if (!r.ok) return json(res, 502, { error: 'Could not download that audio (HTTP ' + r.status + ').' });
      const b = Buffer.from(await r.arrayBuffer()); if (b.length > MAX_CLIP) return json(res, 413, { error: 'That audio is over 60 MB.' });
      return send(res, 200, b, { 'Content-Type': (r.headers.get('content-type') || 'audio/mpeg').split(';')[0], 'Cache-Control': 'no-store', 'X-Audio-Title': encodeURIComponent(String(v.body.title || id)).slice(0, 200) });
    }
    return json(res, 404, { error: 'Not found.' });
  } catch (e) { console.error('audiocom:', e.message); if (!res.headersSent) return json(res, 502, { error: e.message.slice(0, 200) }); }
}
