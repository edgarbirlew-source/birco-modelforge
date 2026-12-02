// Problem reports with screenshots (2026-11-26). The owner reports a problem on a model from the Models page, the
// Workbench or the Edit with instructions dialog: one or more pictures (a snapshot of the viewer, or images picked or
// pasted from the phone), drawn-on marks, a plain-English note, and where the problem is (model, version, view, the
// parts the marks circle). Each report is stored with the model on the Railway volume. Builder threads read them
// through GitHub: the app-issues workflow signs in with its GitHub Actions identity token (no shared secret), copies
// new reports to the app-issues branch and files a GitHub issue for each. Node standard library only.
import { createHash, createPublicKey, createVerify, randomBytes } from 'node:crypto';
import { mkdir, readFile, readdir, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { FULL_MESSAGE, hasRoom, isFull } from './storage.mjs';

const DIR = process.env.MF_ISSUES_DIR || '/data/issues';
const REPO = process.env.MF_GITHUB_REPO || 'edgarbirlew-source/birco-modelforge';
const AUDIENCE = 'modelforge-issues';
const ISSUER = 'https://token.actions.githubusercontent.com';
const ISSUE_ID = /^\d{8}T\d{6}Z-[a-f0-9]{6}$/;
const MODEL_ID = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,99}$/;
const SOURCES = new Set(['library', 'workbench', 'generated', 'archive', 'draft', 'page', 'upload']);
const MAX_BODY = 16 * 1024 * 1024; // up to 6 pictures, each shrunk on the phone before sending
const MAX_IMAGE = 3 * 1024 * 1024, MAX_IMAGES = 6;
const IMG = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp' };
const MAGIC = { jpg: b => b[0] === 0xff && b[1] === 0xd8, png: b => b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47, webp: b => b.slice(0, 4).toString() === 'RIFF' && b.slice(8, 12).toString() === 'WEBP' };
const STATES = new Set(['open', 'fixed', 'closed']);

const str = (v, n) => typeof v === 'string' ? v.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').slice(0, n) : '';
const num = v => Number.isFinite(v) ? Math.round(v * 1e4) / 1e4 : null;
const vec = (v, n = 3) => Array.isArray(v) && v.length === n && v.every(Number.isFinite) ? v.map(num) : null;

async function body(req, limit) {
  let len = 0; const parts = [];
  for await (const c of req) { len += c.length; if (len <= limit) parts.push(c); }
  if (len > limit) throw new RangeError('too large');
  return JSON.parse(Buffer.concat(parts).toString('utf8'));
}
const newId = () => new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z') + '-' + randomBytes(3).toString('hex');
async function saveJSON(file, obj) { const t = file + '.' + randomBytes(4).toString('hex') + '.tmp'; await writeFile(t, JSON.stringify(obj, null, 1)); await rename(t, file); }
async function load(id) { if (!ISSUE_ID.test(id || '')) return null; try { return JSON.parse(await readFile(join(DIR, id, 'issue.json'), 'utf8')); } catch (e) { if (e.code === 'ENOENT') return null; throw e; } }
async function all() {
  const names = await readdir(DIR).catch(e => { if (e.code === 'ENOENT') return []; throw e; });
  const out = [];
  for (const n of names.filter(n => ISSUE_ID.test(n))) { const i = await load(n).catch(() => null); if (i) out.push(i); }
  return out.sort((a, b) => b.created.localeCompare(a.created));
}

/* Clean one report from the phone. Throws a plain-English Error for anything unusable. */
export function cleanReport(b) {
  if (!b || typeof b !== 'object') throw new Error('Send a note or a picture.');
  const source = SOURCES.has(b.source) ? b.source : 'page';
  const modelId = MODEL_ID.test(b.modelId || '') ? b.modelId : '';
  const note = str(b.note, 4000).trim();
  const imgs = Array.isArray(b.images) ? b.images : [];
  if (!note && !imgs.length) throw new Error('Add a picture or write what is wrong.');
  if (imgs.length > MAX_IMAGES) throw new Error(`Up to ${MAX_IMAGES} pictures per report.`);
  const images = imgs.map((im, i) => {
    const m = /^data:(image\/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$/.exec(String(im?.data || ''));
    if (!m) throw new Error(`Picture ${i + 1} is not a JPEG, PNG or WebP image.`);
    const ext = IMG[m[1]], bytes = Buffer.from(m[2], 'base64');
    if (!bytes.length || bytes.length > MAX_IMAGE) throw new Error(`Picture ${i + 1} is too large (3 MB each after shrinking).`);
    if (!MAGIC[ext](bytes)) throw new Error(`Picture ${i + 1} is not a real ${ext.toUpperCase()} file.`);
    const marks = (Array.isArray(im.marks) ? im.marks : []).slice(0, 20).map(k => ({ x: num(k?.x), y: num(k?.y), r: num(k?.r) })).filter(k => k.x != null && k.y != null);
    const hits = (Array.isArray(im.hits) ? im.hits : []).slice(0, 20).map(h => ({ name: str(h?.name, 120), node: Number.isInteger(h?.node) && h.node >= 0 ? h.node : null, point: vec(h?.point), local: vec(h?.local) })).filter(h => h.name || h.node != null);
    const cam = im.camera && typeof im.camera === 'object' ? { position: vec(im.camera.position), target: vec(im.camera.target), fov: num(im.camera.fov) } : null;
    return { bytes, ext, kind: im.kind === 'snapshot' ? 'snapshot' : 'picture', name: str(im.name, 120), marks, hits, camera: cam, view: str(im.view, 60), width: Number.isInteger(im.width) ? im.width : null, height: Number.isInteger(im.height) ? im.height : null };
  });
  return {
    model: { source, id: modelId, title: str(b.title, 140), sha256: /^[a-f0-9]{64}$/.test(b.sha256 || '') ? b.sha256 : null, version: Number.isInteger(b.version) ? b.version : null },
    page: str(b.page, 200), view: str(b.view, 60), part: str(b.part, 120), note, images,
    from: b.from === 'edit' ? 'edit' : 'report', correctionId: str(b.correctionId, 40) || null,
  };
}

export async function saveReport(r) {
  const id = newId(), d = join(DIR, id);
  await mkdir(d, { recursive: true, mode: 0o700 });
  const images = [];
  for (const [i, im] of r.images.entries()) {
    const file = `${i + 1}.${im.ext}`;
    await writeFile(join(d, file), im.bytes, { mode: 0o600 });
    const { bytes, ext, ...meta } = im;
    images.push({ n: i + 1, file, bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex'), ...meta });
  }
  const issue = { id, created: new Date().toISOString(), state: 'open', model: r.model, page: r.page, view: r.view, part: r.part, note: r.note, from: r.from, correctionId: r.correctionId, images, github: null, history: [], ...(r.builder ? { builder: r.builder } : {}) };
  await saveJSON(join(d, 'issue.json'), issue);
  // one log line per report, so a builder can also see it in the Railway logs
  console.log('mf-issue ' + JSON.stringify({ id, model: r.model.source + ':' + r.model.id, view: r.view, parts: [...new Set(images.flatMap(i => i.hits.map(h => h.name)))], pictures: images.length, note: r.note.slice(0, 300) }));
  return issue;
}

const pub = i => ({ ...i, images: i.images.map(({ sha256, ...m }) => ({ ...m, url: `/api/issues/image?id=${i.id}&n=${m.n}` })) });

/* ---------- GitHub Actions sign-in (OIDC), so the sync workflow needs no stored secret ---------- */
let jwks = null, jwksAt = 0;
async function keys(force) {
  if (jwks && !force && Date.now() - jwksAt < 36e5) return jwks;
  const r = await fetch(ISSUER + '/.well-known/jwks'); if (!r.ok) throw new Error('jwks ' + r.status);
  jwks = (await r.json()).keys || []; jwksAt = Date.now(); return jwks;
}
const b64 = s => Buffer.from(s, 'base64url');
export async function verifyActionsToken(tok, { getKeys = keys, now = Date.now() / 1000, workflow = 'app-issues.yml', audience = AUDIENCE } = {}) {
  const parts = String(tok || '').split('.'); if (parts.length !== 3) return null;
  let head, claims; try { head = JSON.parse(b64(parts[0])); claims = JSON.parse(b64(parts[1])); } catch { return null; }
  if (head.alg !== 'RS256' || !head.kid) return null;
  let jwk = (await getKeys(false)).find(k => k.kid === head.kid);
  if (!jwk) jwk = (await getKeys(true)).find(k => k.kid === head.kid);
  if (!jwk) return null;
  const v = createVerify('RSA-SHA256'); v.update(parts[0] + '.' + parts[1]);
  if (!v.verify(createPublicKey({ key: jwk, format: 'jwk' }), b64(parts[2]))) return null;
  const aud = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
  if (claims.iss !== ISSUER || !aud.includes(audience) || !(claims.exp > now) || (claims.nbf && claims.nbf > now + 60)) return null;
  if (claims.repository !== REPO || claims.ref !== 'refs/heads/main') return null;
  if (!String(claims.job_workflow_ref || '').startsWith(REPO + '/.github/workflows/' + workflow + '@')) return null;
  return claims;
}

/* ---------- routes ---------- */
export async function handleIssues(req, res, url, { json, send, security, authed, inboxKeyOk }) {
  const p = url.pathname;
  if (p.startsWith('/api/inbox/issues')) { // the sync workflow (GitHub Actions identity) or a session holding the inbox key
    const auth = String(req.headers.authorization || '');
    const ok = inboxKeyOk(url.searchParams.get('key')) || (auth.startsWith('Bearer ') && await verifyActionsToken(auth.slice(7)).catch(() => null));
    if (!ok) return send(res, 403, 'Forbidden');
    if (p === '/api/inbox/issues' && req.method === 'GET') {
      const list = await all(), only = url.searchParams.get('unsynced') === '1';
      return json(res, 200, { issues: list.filter(i => !only || !i.github).map(pub) });
    }
    if (p === '/api/inbox/issues/image' && req.method === 'GET') return sendImage(req, res, url, send, security);
    if (p === '/api/inbox/issues/synced' && req.method === 'POST') {
      let b; try { b = await body(req, 4096); } catch { return json(res, 400, { error: 'bad request' }); }
      const i = await load(b.id); if (!i) return json(res, 404, { error: 'not found' });
      if (!Number.isInteger(b.number) || b.number < 1) return json(res, 400, { error: 'issue number required' });
      i.github = { number: b.number, url: str(b.url, 300), branchPath: str(b.path, 200), synced: new Date().toISOString() };
      await saveJSON(join(DIR, i.id, 'issue.json'), i);
      return json(res, 200, { ok: true });
    }
    return json(res, 404, { error: 'not found' });
  }
  if (!authed(req)) return json(res, 401, { error: 'Sign in to report problems.' });
  if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
  try {
    if (p === '/api/issues' && req.method === 'GET') {
      const src = url.searchParams.get('source') || '', mid = url.searchParams.get('modelId') || '';
      const list = (await all()).filter(i => url.searchParams.has('all') || (i.model.source === src && i.model.id === mid));
      return json(res, 200, { issues: list.slice(0, 100).map(pub) });
    }
    if (p === '/api/issues' && req.method === 'POST') {
      if (!/^application\/json/i.test(String(req.headers['content-type'] || ''))) return json(res, 415, { error: 'Use JSON.' });
      let b; try { b = await body(req, MAX_BODY); } catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: e instanceof RangeError ? 'The pictures are too large together. Send fewer at a time.' : 'That report could not be read.' }); }
      let r; try { r = cleanReport(b); } catch (e) { return json(res, 400, { error: e.message }); }
      const need = r.images.reduce((n, im) => n + im.bytes.length, 0) + 64 * 1024;
      if (!await hasRoom(need, DIR.replace(/\/issues$/, '') || DIR)) { console.error('issues: storage full, report not saved'); return json(res, 507, { error: FULL_MESSAGE, full: true }); }
      return json(res, 201, { issue: pub(await saveReport(r)) });
    }
    if (p === '/api/issues/image' && req.method === 'GET') return sendImage(req, res, url, send, security);
    if (p === '/api/issues/state' && req.method === 'POST') {
      let b; try { b = await body(req, 8192); } catch { return json(res, 400, { error: 'Bad request.' }); }
      const i = await load(b.id); if (!i) return json(res, 404, { error: 'That report no longer exists.' });
      if (!STATES.has(b.state)) return json(res, 400, { error: 'Choose open, fixed or closed.' });
      i.history.push({ at: new Date().toISOString(), from: i.state, to: b.state, note: str(b.note, 1000) });
      i.state = b.state; await saveJSON(join(DIR, i.id, 'issue.json'), i);
      return json(res, 200, { issue: pub(i) });
    }
    return json(res, 404, { error: 'Not found.' });
  } catch (e) {
    console.error('issues:', e.code || e.name, e.message);
    if (await isFull(e, DIR.replace(/\/issues$/, '') || DIR).catch(() => false)) return json(res, 507, { error: FULL_MESSAGE, full: true });
    return json(res, 503, { error: 'The report could not be saved (' + String(e.code || e.name || 'error').slice(0, 30) + '). Nothing was saved; try again.' });
  }
}

async function sendImage(req, res, url, send, security) {
  const i = await load(url.searchParams.get('id')); const n = +url.searchParams.get('n');
  const im = i?.images.find(x => x.n === n); if (!im) return send(res, 404, 'Not found');
  try {
    const b = await readFile(join(DIR, i.id, im.file));
    const type = { jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp' }[im.file.split('.').pop()];
    res.writeHead(200, { ...security, 'Content-Type': type, 'Content-Length': b.length, 'Cache-Control': 'private, max-age=86400', 'Content-Security-Policy': "default-src 'none'" });
    res.end(req.method === 'HEAD' ? undefined : b);
  } catch { send(res, 404, 'Not found'); }
}

/* Edit with instructions could not do part of a request ("that's not how a tailgate works"): hand it to a builder.
   The screenshots report sent with the edit gets the clauses added; with no screenshots a new report is made. */
export async function fileForBuilder({ issueId, model, instructions, correctionId, notDone }) {
  const builder = { correctionId, at: new Date().toISOString(), clauses: notDone.slice(0, 12).map(d => ({ text: str(d.text, 600), parts: (d.parts || []).slice(0, 12).map(p => str(p, 120)), reason: str(d.reason, 600) })) };
  const i = issueId ? await load(issueId) : null;
  if (i && i.model?.source === model.source && i.model?.id === model.id) {
    i.builder = builder; i.correctionId = i.correctionId || correctionId;
    if (i.state !== 'open') { i.history.push({ at: builder.at, from: i.state, to: 'open', note: 'Edit with instructions needs a builder' }); i.state = 'open'; }
    await saveJSON(join(DIR, i.id, 'issue.json'), i);
    console.log('mf-issue ' + JSON.stringify({ id: i.id, model: model.source + ':' + model.id, builder: builder.clauses.map(c => c.text.slice(0, 200)) }));
    return i.id;
  }
  const saved = await saveReport({ model: { source: model.source, id: model.id, title: str(model.title, 140), sha256: model.sha256 || null, version: Number.isInteger(model.version) ? model.version : null },
    page: 'Edit with instructions', view: '', part: '', note: str(instructions, 4000), images: [], from: 'edit', correctionId, builder });
  return saved.id;
}

/* For the edit dialog: the parts and points a report's marks circled, to aim "fix this" at them. */
export async function focusOf(id) {
  const i = await load(id); if (!i) return null;
  const hits = i.images.flatMap(im => im.hits).filter(h => h.node != null || h.name);
  return hits.length ? { issueId: i.id, hits, model: i.model } : { issueId: i.id, hits: [], model: i.model };
}
/* The report's pictures themselves (2026-11-28, Edgar: edits from screenshots "utilizing the attached APIs"): the bytes
   go to the vision model on the server so it can see what was circled. Up to four pictures, marks burned in. */
const MIME = { jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp' };
export async function picturesOf(id, max = 4) {
  const i = await load(id); if (!i) return [];
  const out = [];
  for (const im of i.images.slice(0, max)) {
    const ext = String(im.file).split('.').pop(); if (!MIME[ext] || !/^\d+\.(jpg|png|webp)$/.test(im.file)) continue;
    const bytes = await readFile(join(DIR, i.id, im.file)).catch(() => null); if (!bytes) continue;
    out.push({ mime: MIME[ext], data: bytes.toString('base64'), kind: im.kind, marks: (im.marks || []).length, view: im.view || '', note: i.note || '' });
  }
  return out;
}
