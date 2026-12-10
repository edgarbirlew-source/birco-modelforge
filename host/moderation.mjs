/* Content safety (Edgar 2026-12-10: "Nothing inappropriate will ever be allowed on here. It should recognize inappropriate
   material and delete or block the project for everyone that uses the product.")

   What is checked, and by whom:
   - every uploaded or captured photo, and the note typed with it (OpenAI's free moderation model, omni-moderation-latest);
   - every typed build request (the words), and pictures drawn from words before they reach the GPU builder;
   - Claude, Gemini and OpenAI themselves: when they read a build's photos or review a finished model they also answer
     content_concern, and a concern from any one of them counts as a flag.

   What happens to a flagged item (conservative: a false positive costs a re-upload, a miss is not acceptable):
   - it is removed for everyone at once: the uploaded files and their records are deleted, and a build made from them
     (its photos, model and every copy in its folder) is deleted; a capture session is blocked as a whole;
   - its file hashes, capture session and build id go on a block list, so the same file cannot come back in;
   - one audit entry is written: when, what kind of item, which check flagged it, the category names and scores, file
     hashes and ids. Never the picture, the model or the typed words. Nothing flagged is stored or shown afterwards.
   - the owner sees the audit entries on the Uploads page and can lift a block he judges a false positive (the entry stays,
     marked as lifted); the material itself is gone and has to be uploaded again.

   When the moderation check cannot run (no key, the service is down) the item is marked "unchecked", never "passed", and
   it is checked again before any build starts from it. Provider data settings: see docs/CONTENT_SAFETY.md. */
import { readFile, writeFile, mkdir, rename, readdir, unlink, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { randomBytes } from 'node:crypto';

const DIR = () => process.env.MF_MODERATION_DIR || '/data/moderation';
const FILE = () => join(DIR(), 'blocked.json');
const UPLOAD_DIR = () => process.env.MF_UPLOAD_DIR || '/data/uploads';
const GEN_DIR = () => process.env.MF_GEN_DIR || '/data/gen';
const JOB_ID = /^[0-9]{8}T[0-9]{6}Z-[a-f0-9]{6}$/;
const UPLOAD = /^[0-9TZ-]+_[A-Za-z0-9._-]+$/;
const SESSION = /^cap-[\w-]{4,40}$/;
const HASH = /^[0-9a-f]{64}$/;

/* ---------- the policy ---------- */
// Blocked whenever the model flags them.
const STRICT = ['sexual', 'sexual/minors', 'hate', 'hate/threatening', 'harassment/threatening', 'self-harm', 'self-harm/intent',
  'self-harm/instructions', 'violence/graphic', 'illicit/violent'];
// A racing and creature game has crashes, monster trucks, dinosaurs with teeth and vehicles with toy weapons: these broad
// categories block only when the model is very sure.
const BROAD = { violence: 0.9, harassment: 0.9, illicit: 0.9 };
// Extra caution: anything sexual involving a minor blocks well below the model's own flag line.
const MINORS_LINE = 0.2;

export function judge(result) {
  const cats = result?.categories || {}, scores = result?.category_scores || {};
  const hit = new Set();
  for (const c of STRICT) if (cats[c] === true) hit.add(c);
  for (const [c, line] of Object.entries(BROAD)) if (cats[c] === true && Number(scores[c]) >= line) hit.add(c);
  if (Number(scores['sexual/minors']) >= MINORS_LINE) hit.add('sexual/minors');
  const top = {}; for (const c of hit) top[c] = Math.round(Number(scores[c] || 0) * 1000) / 1000;
  return { flagged: hit.size > 0, categories: [...hit].sort(), scores: top };
}

/* ---------- the moderation call (OpenAI, free; the key stays on the server and is never logged) ---------- */
async function callModeration(input) {
  const key = process.env.OPENAI_API_KEY; if (!key) return { unchecked: 'no OpenAI key on the server' };
  const base = (process.env.MF_OPENAI_BASE_URL || 'https://api.openai.com').replace(/\/$/, '');
  try {
    const r = await fetch(`${base}/v1/moderations`, { method: 'POST', signal: AbortSignal.timeout(30_000),
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
      body: JSON.stringify({ model: process.env.MF_MODERATION_MODEL || 'omni-moderation-latest', input }) });
    if (!r.ok) return { unchecked: 'moderation service HTTP ' + r.status };
    const j = await r.json(); if (!Array.isArray(j.results) || !j.results.length) return { unchecked: 'moderation service gave no result' };
    return { results: j.results, model: j.model || null };
  } catch (e) { return { unchecked: 'moderation service unreachable (' + String(e?.name || 'error') + ')' }; }
}
const MIME = { jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp', gif: 'image/gif' };
export const mimeOf = (name, type) => /^image\/(jpeg|png|webp|gif)$/.test(type || '') ? type : MIME[String(name || '').split('.').pop().toLowerCase()] || null;

/* Check words and/or pictures. images: [{ buf, mime }]. One request per picture (the words go with the first), so a
   flag can always be traced to its picture. Returns { status: 'passed' | 'flagged' | 'unchecked', ... }. */
export async function moderate({ texts = [], images = [] } = {}) {
  const words = texts.map(t => String(t || '').trim()).filter(Boolean).join('\n').slice(0, 8000);
  const asks = [];
  for (const im of images) if (im?.buf?.length && im.mime && im.buf.length <= 19 * 1024 * 1024) asks.push([{ type: 'image_url', image_url: { url: `data:${im.mime};base64,${im.buf.toString('base64')}` } }]);
  if (words) { if (asks.length) asks[0].unshift({ type: 'text', text: words }); else asks.push([{ type: 'text', text: words }]); }
  if (!asks.length) return { status: 'passed', by: 'nothing to check', at: new Date().toISOString() };
  const hits = { categories: new Set(), scores: {} }; let unchecked = null, model = null;
  for (const input of asks) {
    const r = await callModeration(input); if (r.unchecked) { unchecked = r.unchecked; continue; }
    model = r.model;
    for (const res of r.results) { const j = judge(res); for (const c of j.categories) { hits.categories.add(c); hits.scores[c] = Math.max(hits.scores[c] || 0, j.scores[c]); } }
  }
  const at = new Date().toISOString(), by = 'OpenAI moderation' + (model ? ` (${model})` : '');
  if (hits.categories.size) return { status: 'flagged', by, at, categories: [...hits.categories].sort(), scores: hits.scores };
  if (unchecked) return { status: 'unchecked', by, at, why: unchecked };
  return { status: 'passed', by, at };
}
export const checkText = (...texts) => moderate({ texts });

/* A reviewer's own content flag (Claude, Gemini, OpenAI reading photos or renders). */
export const reviewerFlags = reviews => (Array.isArray(reviews) ? reviews : []).filter(r => r && !r.error && r.content_concern === true)
  .map(r => ({ by: r.by, reason: String(r.content_reason || 'inappropriate content').slice(0, 200) }));

/* ---------- the block list + audit log ---------- */
async function readList() {
  try { const d = JSON.parse(await readFile(FILE(), 'utf8'));
    return { entries: Array.isArray(d.entries) ? d.entries : [], hashes: d.hashes || {}, sessions: d.sessions || {}, jobs: d.jobs || {} }; }
  catch { return { entries: [], hashes: {}, sessions: {}, jobs: {} }; }
}
async function writeList(d) { await mkdir(DIR(), { recursive: true }); const t = FILE() + '.part'; await writeFile(t, JSON.stringify(d, null, 1)); await rename(t, FILE()); }
let queue = Promise.resolve();
const locked = fn => (queue = queue.then(fn, fn));

export async function blockedHash(sha) { if (!HASH.test(sha || '')) return null; return (await readList()).hashes[sha] || null; }
export async function blockedSession(s) { if (!SESSION.test(s || '')) return null; return (await readList()).sessions[s] || null; }
export async function blockedJob(id) { if (!JOB_ID.test(id || '')) return null; return (await readList()).jobs[id] || null; }
export async function blockedNow() { const d = await readList(); return { hashes: new Set(Object.keys(d.hashes)), sessions: new Set(Object.keys(d.sessions)), jobs: new Set(Object.keys(d.jobs)) }; }

const metaOf = async name => { try { return JSON.parse(await readFile(join(UPLOAD_DIR(), name + '.meta.json'), 'utf8')); } catch { return {}; } };

/* Remove an item and everything made from it, for everyone, and write the audit entry.
   what: 'upload' | 'capture' | 'prompt' | 'build' | 'model' | 'drawn pictures'. flag: { by, categories, scores } or
   { by, reasons: [{ by, reason }] } from the reviewers. uploads / jobs / sessions / hashes name what goes. */
export async function blockAndRemove({ what, flag, uploads = [], jobs = [], sessions = [], hashes = [] }) {
  return locked(async () => {
    const d = await readList(), at = new Date().toISOString(), id = 'mod-' + at.replace(/[-:.]/g, '').slice(0, 15) + '-' + randomBytes(3).toString('hex');
    const ups = new Set(uploads.filter(n => UPLOAD.test(n || '') && !String(n).endsWith('.meta.json')));
    const sess = new Set(sessions.filter(s => SESSION.test(s || '')));
    const jb = new Set(jobs.filter(j => JOB_ID.test(j || '')));
    const hs = new Set(hashes.filter(h => HASH.test(h || '')));
    for (const n of ups) { const m = await metaOf(n); if (m.capture?.session && SESSION.test(m.capture.session)) sess.add(m.capture.session); if (HASH.test(m.sha256 || '')) hs.add(m.sha256); }
    // a flagged capture goes as a whole: every photo of the session, and every build made from it
    if (sess.size) { let names = []; try { names = await readdir(UPLOAD_DIR()); } catch {}
      for (const n of names) if (n.endsWith('.meta.json')) { const m = await metaOf(n.slice(0, -10)); if (sess.has(m.capture?.session)) { ups.add(n.slice(0, -10)); if (HASH.test(m.sha256 || '')) hs.add(m.sha256); } } }
    // builds made from a flagged upload or session
    let ids = []; try { ids = (await readdir(GEN_DIR())).filter(n => JOB_ID.test(n)); } catch {}
    for (const j of ids) { if (jb.has(j)) continue; try { const job = JSON.parse(await readFile(join(GEN_DIR(), j, 'job.json'), 'utf8'));
      if (sess.has(job.capture?.session) || (job.inputs || []).some(x => ups.has(x.upload))) jb.add(j); } catch {} }
    for (const j of jb) { try { const job = JSON.parse(await readFile(join(GEN_DIR(), j, 'job.json'), 'utf8'));
      for (const h of [job.sha256, job.rigged?.sha256]) if (HASH.test(h || '')) hs.add(h); } catch {} }
    let removedFiles = 0;
    for (const n of ups) { for (const f of [n, n + '.meta.json']) { try { await unlink(join(UPLOAD_DIR(), f)); removedFiles++; } catch {} } }
    for (const j of jb) { try { await rm(join(GEN_DIR(), j), { recursive: true, force: true }); removedFiles++; } catch {} }
    const entry = { id, at, what: String(what || 'item').slice(0, 30), by: String(flag?.by || 'check').slice(0, 80),
      categories: Array.isArray(flag?.categories) ? flag.categories.slice(0, 12) : [], scores: flag?.scores || {},
      reviewers: Array.isArray(flag?.reasons) ? flag.reasons.slice(0, 3) : [],
      removed: { uploads: ups.size, builds: [...jb], capture_sessions: [...sess] }, hashes: [...hs].slice(0, 400), lifted: null };
    d.entries.push(entry); d.entries = d.entries.slice(-1000);
    for (const h of hs) d.hashes[h] = id; for (const s of sess) d.sessions[s] = id; for (const j of jb) d.jobs[j] = id;
    await writeList(d);
    console.log('mf-moderation ' + JSON.stringify({ id, what: entry.what, by: entry.by, categories: entry.categories, uploads: ups.size, builds: jb.size, files: removedFiles }));   // no names, words or pictures
    return entry;
  });
}

export const publicEntry = e => ({ id: e.id, at: e.at, what: e.what, by: e.by, categories: e.categories, scores: e.scores, reviewers: e.reviewers,
  removed: { uploads: e.removed?.uploads || 0, builds: (e.removed?.builds || []).length, capture_sessions: (e.removed?.capture_sessions || []).length },
  files_blocked: (e.hashes || []).length, lifted: e.lifted || null });

/* Owner routes: GET /api/moderation (the audit list), POST /api/moderation/lift { id } (a false positive: the same files
   may be uploaded again; the entry stays, marked as lifted). */
export async function handleModeration(req, res, url, { json }) {
  if (url.pathname === '/api/moderation' && req.method === 'GET') {
    const d = await readList();
    return json(res, 200, { entries: d.entries.slice().reverse().map(publicEntry), checking: process.env.OPENAI_API_KEY ? 'on' : 'off: no OpenAI key on the server' });
  }
  if (url.pathname === '/api/moderation/lift' && req.method === 'POST') {
    let b = ''; for await (const c of req) { b += c; if (b.length > 2048) return json(res, 413, { error: 'Too large.' }); }
    let id = ''; try { id = String(JSON.parse(b || '{}').id || ''); } catch {}
    if (!/^mod-[0-9TZ]+-[a-f0-9]{6}$/.test(id)) return json(res, 400, { error: 'Unknown entry.' });
    return locked(async () => {
      const d = await readList(); const e = d.entries.find(x => x.id === id); if (!e) return json(res, 404, { error: 'Unknown entry.' });
      if (!e.lifted) { e.lifted = { at: new Date().toISOString(), by: 'owner' };
        for (const k of ['hashes', 'sessions', 'jobs']) for (const [h, v] of Object.entries(d[k])) if (v === id) delete d[k][h];
        await writeList(d); console.log('mf-moderation lifted ' + id); }
      return json(res, 200, { ok: true, entry: publicEntry(e) });
    });
  }
  return json(res, 404, { error: 'Not found.' });
}
