/* Release review (Edgar 2026-11-29: "before all of the cars or any of the cars are released, they have to be ran through
   the 3 different APIs that are already attached to Model Forge"). Pictures of a finished model go to Claude, Gemini and
   OpenAI side by side (not a fallback chain: all three must answer), and each one says whether the model is ready for
   the game, what is wrong with it and how it scores. Nothing is decided here; the three answers are reported per vehicle.
   Reached by .github/workflows/release-review.yml with its GitHub Actions identity (audience modelforge-release-review),
   so no secret leaves Railway. Keys are sent only in their own provider's request header and never logged. */
import { client, buildPhotos } from './builds.mjs';
import { verifyActionsToken } from './issues.mjs';
import { GEN_DIR, ID, readJob, saveJob, publicReview } from './gen.mjs';
import { readFile, readdir } from 'node:fs/promises';
import { uprightPhoto } from './photo-prep.mjs';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { strictAnswer, decide, saveGate } from './review-gate.mjs';
import { reviewerFlags, blockAndRemove } from './moderation.mjs';
import { REVIEWER_CONTEXT } from './reviewer-guide.mjs';

export const AUDIENCE = 'modelforge-release-review';
const MAX_PICTURES = 12, MAX_SOURCES = 12, MAX_BYTES = 4 * 1024 * 1024;   // 2026-12-04: renders and source photos
const MIMES = new Set(['image/jpeg', 'image/png', 'image/webp']);

const SCHEMA = { type: 'object', additionalProperties: false, required: ['verdict', 'score', 'looks_like', 'problems', 'missing_references', 'summary', 'content_concern', 'content_reason'], properties: {
  // content safety (Edgar 2026-12-10): any reviewer can stop inappropriate material; a concern removes the build for everyone
  content_concern: { type: 'boolean', description: 'true only if any picture shows nudity or sexual content, anything sexual involving a child, graphic gore, hate symbols, or other material not suitable for a family 3D-modelling app. Ordinary people, children fully clothed, cartoon violence, crashes, monsters and toy weapons are fine: false.' },
  content_reason: { type: 'string', description: 'If content_concern is true, a few words naming the kind of content (no description of the person). Otherwise an empty string.' },
  missing_references: { type: 'array', items: { type: 'string' }, description: 'Views or details of the real subject you would need to judge the model but were not given. Empty if none.' },
  verdict: { type: 'string', enum: ['ready', 'fix first'], description: '"ready" if no major defect is visible for the intended use; "fix first" otherwise.' },
  score: { type: 'integer', description: 'Overall visible quality for the intended use, 1 (broken) to 10 (excellent).' },
  looks_like: { type: 'string', description: 'One sentence: what the model reads as, and how well it matches what it is meant to be.' },
  problems: { type: 'array', items: { type: 'object', additionalProperties: false, properties: {
    view: { type: 'string', description: 'Which attached picture shows it (its number and label).' },
    part: { type: 'string' }, problem: { type: 'string' },
    evidence: { type: 'string', description: 'Which source photo shows how it should look (its number and label), or "none".' },
    severity: { type: 'string', enum: ['major', 'minor'] } },
    required: ['view', 'part', 'problem', 'evidence', 'severity'] },
    description: 'Visible defects: floating or loose pieces, holes, gaps, parts in the wrong place or at the wrong size, lumpy or faceted surfaces, z-fighting, stretched or wrong colours, missing parts. Empty if none.' },
  summary: { type: 'string', description: 'Two or three plain sentences for the owner.' },
} };

const SYSTEM = 'You are a strict 3D art reviewer for Cross Country Chaos, a colourful arcade racing game. You are shown renders of one finished 3D model ' +
  'before it goes into the game, with a description of what it is meant to be. Judge only what you can see in the pictures. ' +
  'Look for: pieces floating off the body or poking through it, holes or gaps, parts at the wrong place, size or angle, wheels not touching or not centred in their arches, ' +
  'lumpy, wavy or faceted surfaces where it should be smooth, flickering overlaps, wrong or muddy colours, missing parts the real or intended vehicle has, and anything that looks unfinished. ' +
  'A deliberately cartoon or novelty design is not a defect: judge it against its own design. Be specific about which part and where. ' +
  'Say "ready" only if there is no major problem.';
const LIBRARY_SYSTEM = 'You are a strict 3D art reviewer for the ModelForge asset library. Judge the renders against the stated subject and intended use. ' +
  'Look for visible defects in shape, proportions, surfaces, alignment, materials, textures and missing or floating components. ' +
  'Give the location of each defect. Do not infer physical dimensions, rig quality, or topology that cannot be judged from the pictures. ' +
  'Say "ready" only if there is no major visible problem.';

// 2026-12-04: when labelled source photos of the real subject come with the renders, the review is a match check
const SOURCE_RULES = ' SOURCE PHOTOS of the real subject are attached first and are the truth; the RENDERS that follow are made from the candidate 3D file. ' +
  'Compare the renders with the source photos view by view: overall proportions, cabin and roof shape, pillar angles, panel lines, lamps, grille, bumpers, trim and how parts meet. ' +
  'Report every visible mismatch with the render it shows in (view), the source photo that shows the real shape (evidence) and a severity: major when the part reads clearly different ' +
  'from the real subject or is broken, minor when it is a small detail. Do not excuse a mismatch with paint, reflections or polygon count. ' +
  'If you need a view or detail of the real subject that is not among the source photos to judge part of the model, list it in missing_references. ' +
  'Say "ready" only if there is no major mismatch and nothing you needed is missing.';
const clean = (o, by, model) => strictAnswer(o, by, model);
const why = async (r, name) => {
  let m = '', code = '';
  try { const j = await r.json(); m = j?.error?.message || j?.error?.status || ''; code = j?.error?.code || j?.error?.type || ''; } catch {}
  // which account answered (names only, never the key), so the owner can fix the right OpenAI organisation / project
  const acct = ['openai-organization', 'openai-project'].map(h => r.headers?.get?.(h) ? h.replace('openai-', '') + ' ' + r.headers.get(h) : '').filter(Boolean).join(', ');
  return { by: name, error: ('HTTP ' + r.status + (code ? ' ' + code : '') + (m ? ': ' + String(m) : '') + (acct ? ' [' + acct + ']' : '')).replace(/\s+/g, ' ').slice(0, 300) };
};
const pause = ms => new Promise(r => setTimeout(r, ms));
let geminiPick = null;
/* The configured Gemini model can be retired (HTTP 404): then use the newest Gemini pro/flash model the key can call. */
export async function geminiModels(base, key) {
  const r = await fetch(`${base}/v1beta/models?pageSize=200`, { headers: { 'x-goog-api-key': key }, signal: AbortSignal.timeout(30_000) });
  if (!r.ok) return [];
  const ver = n => (n.match(/gemini-(\d+(?:\.\d+)?)/) || [0, '0'])[1] * 1;
  return ((await r.json()).models || []).filter(m => (m.supportedGenerationMethods || []).includes('generateContent'))
    .map(m => String(m.name).replace(/^models\//, '')).filter(n => /^gemini-\d+(\.\d+)?-(pro|flash)(-latest)?$/.test(n))
    .sort((a, b) => ver(b) - ver(a) || (/pro/.test(b) ? 1 : 0) - (/pro/.test(a) ? 1 : 0));
}
const jsonOf = t => { const m = String(t || '').match(/\{[\s\S]*\}/); return JSON.parse(m ? m[0] : t); };

async function askClaude(user, pics, system = SYSTEM) {
  const c = await client().catch(() => null); if (!c) return { by: 'Claude', error: 'ANTHROPIC_API_KEY is not set' };
  const model = process.env.MF_REVIEW_CLAUDE_MODEL || 'claude-opus-5-5';
  const r = await c.beta.messages.create({ model, max_tokens: 4000, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
    output_config: { effort: 'medium', format: { type: 'json_schema', schema: SCHEMA } }, system,
    messages: [{ role: 'user', content: [...pics.map(p => ({ type: 'image', source: { type: 'base64', media_type: p.mime, data: p.data } })), { type: 'text', text: user }] }] }, { timeout: 170_000 });
  if (r.stop_reason === 'refusal') return { by: 'Claude', error: 'declined' };
  let o; try { o = JSON.parse(r.content.find(b => b.type === 'text')?.text); } catch { return { by: 'Claude', model: r.model || model, error: 'text-only answer' }; }
  return clean(o, 'Claude', r.model || model);
}
async function askGemini(user, pics, system = SYSTEM) {
  const key = process.env.GEMINI_API_KEY; if (!key) return { by: 'Gemini', error: 'GEMINI_API_KEY is not set' };
  const base = (process.env.MF_GEMINI_BASE_URL || 'https://generativelanguage.googleapis.com').replace(/\/$/, '');
  const call = model => fetch(`${base}/v1beta/models/${encodeURIComponent(model)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(170_000), headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
    body: JSON.stringify({ systemInstruction: { parts: [{ text: system }] }, contents: [{ role: 'user', parts: [...pics.map(p => ({ inline_data: { mime_type: p.mime, data: p.data } })),
      { text: user + '\n\nAnswer with one JSON object with the keys verdict ("ready" or "fix first"), score (1-10), looks_like, problems (list of {view, part, problem, evidence, severity "major"|"minor"}), missing_references (list of strings), summary, content_concern (true only for nudity, sexual content, anything sexual involving a child, graphic gore or hate symbols; otherwise false) and content_reason (a few words, or "").' }] }],
      generationConfig: { responseMimeType: 'application/json', temperature: 0.2 } }) });
  let model = geminiPick || process.env.MF_REVIEW_GEMINI_MODEL || process.env.MF_GEMINI_MODEL || 'gemini-2.5-flash', r = await call(model);
  if (r.status === 404 && !geminiPick) {
    for (const m of (await geminiModels(base, key)).slice(0, 4)) { r = await call(m); if (r.status !== 404) { model = m; if (r.ok) geminiPick = m; break; } }
  }
  if (r.status === 429 || r.status === 503) { await pause(20_000); r = await call(model); }
  if (!r.ok) return why(r, 'Gemini');
  const j = await r.json(), t = (j.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join('');
  let o; try { o = jsonOf(t); } catch { return { by: 'Gemini', model, error: 'text-only answer' }; }
  return clean(o, 'Gemini', model);
}
async function askOpenAI(user, pics, system = SYSTEM) {
  const key = process.env.OPENAI_API_KEY; if (!key) return { by: 'OpenAI', error: 'OPENAI_API_KEY is not set' };
  const base = (process.env.MF_OPENAI_BASE_URL || 'https://api.openai.com').replace(/\/$/, ''), model = process.env.MF_REVIEW_OPENAI_MODEL || process.env.MF_OPENAI_MODEL || 'gpt-4.1';
  const call = () => fetch(`${base}/v1/chat/completions`, { method: 'POST', signal: AbortSignal.timeout(170_000), headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
    body: JSON.stringify({ model, temperature: 0.2, store: false, response_format: { type: 'json_schema', json_schema: { name: 'release_review', strict: true, schema: SCHEMA } },
      messages: [{ role: 'system', content: system }, { role: 'user', content: [...pics.map(p => ({ type: 'image_url', image_url: { url: `data:${p.mime};base64,${p.data}` } })), { type: 'text', text: user }] }] }) });
  let r = await call();
  for (let i = 0; i < 2 && (r.status === 429 || r.status >= 500); i++) {
    if (r.status === 429) { const e = await why(r.clone(), 'OpenAI'); if (/quota|billing/i.test(e.error)) return e; }
    await pause(20_000 * (i + 1)); r = await call();
  }
  if (!r.ok) return why(r, 'OpenAI');
  const j = await r.json();
  let o; try { o = jsonOf(j.choices?.[0]?.message?.content); } catch { return { by: 'OpenAI', model, error: 'text-only answer' }; }
  return clean(o, 'OpenAI', model);
}
export const ASK = { claude: askClaude, gemini: askGemini, openai: askOpenAI };

export function checkRequest(b) {
  const id = String(b?.id || '').trim();
  if (!/^[A-Za-z0-9_.-]{1,80}$/.test(id)) return { error: 'id must be a library id' };
  const take = (list, n) => (Array.isArray(list) ? list : []).slice(0, n).map(p => ({ mime: String(p?.mime || ''), data: String(p?.data || ''), label: String(p?.label || '').slice(0, 80) }));
  const pics = take(b?.pictures, MAX_PICTURES), sources = take(b?.sources, MAX_SOURCES);
  if (!pics.length) return { error: 'at least one picture is needed' };
  for (const p of [...pics, ...sources]) { if (!MIMES.has(p.mime) || !/^[A-Za-z0-9+/=]+$/.test(p.data) || p.data.length * 0.75 > MAX_BYTES) return { error: 'pictures must be JPEG, PNG or WebP, base64, 4 MB or less each' }; }
  // source photos kept on the volume (owner uploads, never in the repo): named here, read by the server
  const source_uploads = (Array.isArray(b?.source_uploads) ? b.source_uploads : []).slice(0, MAX_SOURCES)
    .map(s => ({ name: String(s?.name || ''), label: String(s?.label || '').slice(0, 80) })).filter(s => /^[0-9TZ-]+_[A-Za-z0-9._-]+$/.test(s.name) && !s.name.endsWith('.meta.json'));
  const sha256 = /^[0-9a-f]{64}$/.test(String(b?.sha256 || '')) ? b.sha256 : null;
  // or a tag the owner wrote in the upload note (e.g. "comet source"): every photo uploaded with that note is a source photo
  const source_tag = /^[A-Za-z0-9 _-]{3,40}$/.test(String(b?.source_tag || '')) ? String(b.source_tag).trim() : null;
  // or the photos kept with an earlier build ("<build id>" or "<build id>:0,1,8"), when the uploads themselves are gone
  const sb = String(b?.source_build || '').trim().match(/^([0-9]{8}T[0-9]{6}Z-[a-f0-9]{6})(?::([\d,]+))?$/);
  const source_build = sb ? { id: sb[1], pick: sb[2] || null } : null;
  return { id, title: String(b?.title || id).slice(0, 120), about: String(b?.about || '').slice(0, 3000), pics, sources, source_uploads, source_tag, source_build, sha256,
    target: b?.target === 'library' ? 'library' : 'game' };
}

export async function reviewModel({ id, title, about, pics, sources = [], sha256 = null, target }, ask = ASK) {
  const library = target === 'library';
  // every reviewer gets the same pictures in the same order: the source photos first, then the renders of the file
  const all = [...sources.map((p, i) => ({ ...p, label: `SOURCE PHOTO ${i + 1}: ${p.label || 'photo'}` })),
    ...pics.map((p, i) => ({ ...p, label: `RENDER ${i + 1}: ${p.label || 'render'}` }))];
  const user = `Model: ${title} (library id ${id})${sha256 ? `, file sha256 ${sha256.slice(0, 12)}` : ''}\nWhat it is meant to be:\n${about || '(no description)'}\n\n` +
    `${all.length} picture${all.length > 1 ? 's' : ''} attached, in this order: ${all.map((p, i) => `${i + 1}. ${p.label}`).join('; ')}.\n` +
    (sources.length ? 'Compare the renders with the source photos. ' : 'No source photos of the real subject were sent. ') +
    (library ? 'Review the visible quality of this ModelForge library candidate.' : 'Review it for release into the game.');
  const character = sources.some(p => p.label === 'Original character reference');
  const characterRules = ' Check the actual GPU conditioning against the original character reference, then check the 3D renders for one intact head-to-toe body, no sheet labels, no repeated heads or limbs, no fragments, and no merged figures. The GPU image is evidence of what the generator saw, not a substitute for the original. Mark fix first unless all evidence is present and consistent.';
  const system = (library ? LIBRARY_SYSTEM : SYSTEM) + (sources.length ? (character ? characterRules : SOURCE_RULES) : '') + REVIEWER_CONTEXT;   // docs/AI_OPERATING_GUIDE.md
  const names = ['claude', 'gemini', 'openai'];
  const out = await Promise.all(names.map(n => ask[n](user, all, system).then(r => r?.error ? r : strictAnswer(r, r?.by || { claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' }[n], r?.model))
    .catch(e => ({ by: { claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' }[n], error: String(e?.status || e?.name || 'error').slice(0, 60) }))));
  const answered = out.filter(r => !r.error);
  // Edgar 2026-12-04: a gate, not a vote. Any major finding or missing reviewer/reference keeps the model back.
  const gate = decide(out, { sha256, sources: sources.length, renders: pics.length });
  const concerns = reviewerFlags(out);
  if (concerns.length) { gate.passed = false; gate.status = 'blocked: content'; (gate.reasons ||= []).push('content concern from ' + concerns.map(c => c.by).join(', ')); }
  return { id, title, at: new Date().toISOString(), sha256, inputs: { sources: all.slice(0, sources.length).map(p => p.label), renders: all.slice(sources.length).map(p => p.label) },
    reviews: out, all_answered: answered.length === 3, all_ready: answered.length === 3 && answered.every(r => r.verdict === 'ready'),
    ready_votes: answered.filter(r => r.verdict === 'ready').length, gate, release: !library && gate.passed, ...(concerns.length ? { content_concerns: concerns } : {}) };
}


export function jobIdOf(id) {
  const s = String(id || '').trim();
  const m = s.match(/^job-([0-9]{8}T[0-9]{6}Z-[a-f0-9]{6})$/i);
  if (m) return m[1];
  return ID.test(s) ? s : null;
}

/* Bind a 3-API vote to a finished build so the Models page can show it next to Approve / Deny.
   sha256 is the file that was reviewed (glb_sha256 from the client, else the rigged or as-made hash). */
export async function recordBuildReview(id, result) {
  const jobId = jobIdOf(id);
  if (!jobId) return null;
  let job; try { job = await readJob(jobId); } catch { return null; }
  if (!job || job.status !== 'succeeded') return null;
  const given = (typeof result?.sha256 === 'string' && /^[0-9a-f]{64}$/.test(result.sha256)) ? result.sha256
    : (typeof result?.glb_sha256 === 'string' && /^[0-9a-f]{64}$/.test(result.glb_sha256) ? result.glb_sha256 : null);
  const sha256 = given || job.rigged?.sha256 || job.sha256 || null;
  if (job.characterWorker && (sha256 !== (job.rigged?.sha256 || job.sha256) || !result.characterEvidence)) return null;
  const stored = publicReview({ ...result, sha256, at: result?.at || new Date().toISOString() });
  if (!stored) return null;
  job.review = stored;
  if (job.characterWorker) {
    job.characterWorker.state = stored.passed ? 'review_passed' : stored.status === 'needs correction' ? 'needs_correction' : 'review_incomplete';
    job.step = stored.passed ? 'The three reviewers passed this model. Open Workbench for your final decision.' :
      stored.status === 'needs correction' ? 'Needs correction. The reviewers found defects; no GPU retry was started.' :
      'Review incomplete. ModelForge has not cleared this character.';
  }
  (job.log ||= []).push({ at: new Date().toISOString(), text: stored.passed
    ? `AI review passed ${stored.ready_votes} of 3`
    : `AI review: ${stored.ready_votes} of 3 ready` });
  await saveJob(job);
  return stored;
}

async function readBody(req, limit) {
  let len = 0; const parts = [];
  for await (const c of req) { len += c.length; if (len <= limit) parts.push(c); }
  if (len > limit) throw new RangeError('too large');
  return Buffer.concat(parts).toString('utf8');
}

async function sendBuildForReview(res, url, { json, send, buildEdit }) {
  const id = url.searchParams.get('build') || '';
  if (!ID.test(id)) return json(res, 400, { error: 'Invalid build ID' });
  const job = await readJob(id).catch(error => {
    if (error.code === 'ENOENT') return null;
    throw error;
  });
  if (!job || job.status !== 'succeeded' || !job.model) return json(res, 404, { error: 'Finished build not found' });
  // A capture build (people, the owner's children) is reviewed inside the app (Workbench: Ask the AI reviewers), never through this
  // workflow: its renders and the reviewers' words would land in public GitHub Actions logs and on the public release-reviews branch.
  if (job.private) return json(res, 403, { error: 'Capture build: reviewed in the app (Workbench > Ask the AI reviewers), never through the public GitHub workflow' });
  const rigged = job.rigged?.file === 'model_rigged.glb';
  const file = rigged ? 'model_rigged.glb' : 'model.glb';
  const edit = rigged ? null : await buildEdit(id);
  const bytes = await readFile(edit || join(GEN_DIR, id, file)).catch(error => {
    if (error.code === 'ENOENT') return null;
    throw error;
  });
  if (!bytes) return json(res, 404, { error: 'Model file not found' });
  const sha256 = createHash('sha256').update(bytes).digest('hex');
  const savedHash = rigged ? job.rigged.sha256 : job.sha256;
  if (!edit && savedHash && savedHash !== sha256) return json(res, 409, { error: 'Build changed. Retry after it finishes saving.' });
  const metadata = Buffer.from(JSON.stringify({
    sha256, file: edit ? 'edited-model.glb' : file, title: String(job.name || id).slice(0, 120), kind: job.kind,
    summary: [job.instruction || job.prompt, job.purpose].filter(Boolean).join('\n').slice(0, 1500),
  })).toString('base64url');
  return send(res, 200, bytes, { 'Content-Type': 'model/gltf-binary', 'Cache-Control': 'private, no-store',
    'X-MF-Review-Model': metadata });
}

export async function handleReleaseReview(req, res, url, opts) {
  const { json, send, buildEdit, verifyToken = verifyActionsToken } = opts;
  if (url.pathname !== '/api/inbox/release-review' || !['GET', 'POST'].includes(req.method)) return json(res, 404, { error: 'Not found' });
  const auth = String(req.headers.authorization || '');
  const ok = auth.startsWith('Bearer ') && await verifyToken(auth.slice(7), { workflow: 'release-review.yml', audience: AUDIENCE }).catch(() => null);
  if (!ok) return json(res, 403, { error: 'Forbidden' });
  if (req.method === 'GET') return sendBuildForReview(res, url, { json, send, buildEdit });
  let b; try { b = JSON.parse(await readBody(req, 30 * 1024 * 1024)); } catch { return json(res, 400, { error: 'Bad request' }); }
  if (b && b.record === true) {
    const id = jobIdOf(b.id);
    if (id && (await readJob(id).catch(() => null))?.characterWorker) return json(res, 409, { error: 'Managed character results need worker evidence' });
    if (!b.id || !Array.isArray(b.reviews)) return json(res, 400, { error: 'record needs id and reviews' });
    const saved = await recordBuildReview(b.id, b);
    if (!saved) return json(res, 404, { error: 'Finished build not found' });
    return json(res, 200, { ok: true, review: saved });
  }
  const r = checkRequest(b); if (r.error) return json(res, 400, r);
  const missingSources = [];
  if (r.source_tag && opts.listUploads) {
    const tag = r.source_tag.toLowerCase();
    const found = (await opts.listUploads().catch(() => [])).filter(u => /^image\/(jpeg|png|webp)$/.test(u.type || '') || /\.(jpe?g|png|webp)$/i.test(u.name))
      .filter(u => !u.private && String(u.note || '').toLowerCase().includes(tag)).sort((a, b) => String(a.original).localeCompare(String(b.original)));
    for (const u of found) if (!r.source_uploads.some(s => s.name === u.name)) r.source_uploads.push({ name: u.name, label: `${String(u.note).slice(0, 50)} (${String(u.original).slice(0, 28)})` });
    if (!found.length) missingSources.push(`no uploads with the note "${r.source_tag}"`);
  }
  const privateUploads = new Set(opts.listUploads ? (await opts.listUploads().catch(() => [])).filter(u => u.private).map(u => u.name) : []);
  for (const s of r.source_uploads) {          // owner's source photos from the volume; a missing one is reported, never skipped silently
    const bytes = opts.readUpload ? await opts.readUpload(s.name).catch(() => null) : null;
    const mime = /\.png$/i.test(s.name) ? 'image/png' : /\.webp$/i.test(s.name) ? 'image/webp' : 'image/jpeg';
    if (privateUploads.has(s.name) || !bytes || bytes.length > MAX_BYTES || r.sources.length >= MAX_SOURCES) { missingSources.push(s.label || s.name); continue; }
    r.sources.push({ mime, data: bytes.toString('base64'), label: s.label || 'photo' });
  }
  if (r.source_build && (await readJob(r.source_build.id).catch(() => null))?.private) return json(res, 403, { error: 'Capture build: its photos are reviewed in the app (Workbench > Ask the AI reviewers), never through the public GitHub workflow' });
  if (r.source_build) {
    const kept = await (opts.buildPhotos || buildPhotos)(r.source_build.id, r.source_build.pick).catch(() => []);
    if (!kept.length) missingSources.push(`no photos kept with build ${r.source_build.id}`);
    for (const k of kept) {
      const bytes = await readFile(k.file).catch(() => null);
      if (!bytes || bytes.length > MAX_BYTES || r.sources.length >= MAX_SOURCES) { missingSources.push(`build ${r.source_build.id} ${k.name}`); continue; }
      r.sources.push({ mime: k.ext === 'png' ? 'image/png' : k.ext === 'webp' ? 'image/webp' : 'image/jpeg', data: bytes.toString('base64'), label: `owner photo ${k.name.replace(/\..*$/, '').replace('input_', '')} (kept with build ${r.source_build.id})` });
    }
  }
  console.log(`release review: ${r.id}, ${r.sources.length} source photo(s), ${r.pics.length} render(s)`);
  const buildId = jobIdOf(r.id);
  const build = buildId ? await readJob(buildId).catch(() => null) : null;
  const scopedSources = build?.characterWorker ? await characterEvidence(build) : null;
  if (scopedSources && (!r.sha256 || r.sha256 !== (build.rigged?.sha256 || build.sha256))) return json(res, 409, { error: 'Renders do not match the current character file' });
  if (scopedSources) { r.sources = scopedSources; r.target = 'library'; r.about = [build.instruction, build.purpose, build.kind].filter(Boolean).join('\n'); }
  if (scopedSources && !scopedSources.length) return json(res, 409, { error: 'Missing original reference or actual GPU input. Review incomplete.' });
  const result = await reviewModel(r, scopedSources ? protectedCharacterAsk(opts.ask || ASK) : opts.ask);
  if (scopedSources) result.characterEvidence = true;
  if (missingSources.length && !scopedSources) { result.gate.reasons.push('source photos not found: ' + missingSources.join(', ')); if (result.gate.status === 'passed') { result.gate.status = 'review incomplete'; result.gate.passed = false; result.release = false; } }
  await removeFlagged(r.id, result);
  if (result.removed) return json(res, 200, result);
  if (r.sha256) { try { await saveGate(r.id, result); } catch (e) { console.log('release review: could not save gate result: ' + String(e?.message || e).slice(0, 200)); } }
  try { await recordBuildReview(r.id, result); } catch (e) { console.log('release review: could not save vote on the build: ' + String(e?.message || e).slice(0, 200)); }
  return json(res, 200, result);
}

/* A reviewer's content concern about a finished build removes it for everyone (moderation.mjs). A library model lives in
   the repository, so it cannot be deleted here: its gate fails ('blocked: content') and an audit entry is written. */
async function removeFlagged(id, result) {
  const concerns = result?.content_concerns || []; if (!concerns.length) return;
  const jobId = jobIdOf(id);
  const entry = await blockAndRemove({ what: jobId ? 'build' : 'library model', flag: { by: 'AI reviewers', reasons: concerns }, jobs: jobId ? [jobId] : [] }).catch(() => null);
  result.removed = !!jobId; result.reviews = result.reviews.map(r => ({ by: r.by, model: r.model, ...(r.error ? { error: r.error } : { verdict: r.verdict, content_concern: !!r.content_concern }) }));
  if (entry) result.moderation = entry.id;
}

/* Workbench "Ask the AI reviewers" (Edgar 2026-12-10: "The reviewers need to see and help with everything"). The signed-in
   owner's page sends renders of the open build; the server adds the photos kept with the build (for a capture: up to eight
   photos spread round the subject, starting at the front), sends them all to Claude, Gemini and OpenAI, and keeps the answer
   on the build, on the ModelForge server only. Nothing goes to GitHub. Gemini gets a capture build's pictures only when the
   owner has confirmed the Gemini key is on the paid tier (MF_GEMINI_PAID_TIER=1): on Google's free tier the pictures may be
   used to improve Google's products. Without it the review says Gemini was not sent and the gate stays incomplete.
   Edgar confirmed paid tier 2026-12-10 01:42Z ("Yes it's paid"); the variable is set on Railway modelforge-web. */
async function characterEvidence(job) {
  const source = await readFile(join(GEN_DIR, job.id, 'character_reference.jpg')).catch(() => null);
  const plan = job.characterWorker?.plan;
  if (plan?.version === 2) {
    if (!source?.length || source.length > MAX_BYTES || job.characterWorker.inputSha256 !== plan.sha256 ||
        !Array.isArray(plan.views) || plan.views.length < 2 || plan.views.length > 4) return [];
    const files = [{mime:'image/jpeg',data:source.toString('base64'),label:'Original whole character sheet'}];
    for (const {view} of plan.views) {
      if (!['front','left','right','back'].includes(view)) return [];
      const name = 'gpu_input_' + view + '.png';
      const image = await readFile(join(GEN_DIR,job.id,name)).catch(()=>null);
      if (!image?.length || image.length > MAX_BYTES ||
          createHash('sha256').update(image).digest('hex') !== job.files?.[name]?.sha256) return [];
      files.push({mime:'image/png',data:image.toString('base64'),label:'Actual '+view+' GPU geometry input after preprocessing'+(view==='front'?' (also used for texture)':'')});
    }
    return files;
  }
  const seen = await readFile(join(GEN_DIR, job.id, 'gpu_input.png')).catch(() => null);
  if (!source?.length || source.length > MAX_BYTES || !seen?.length || seen.length > MAX_BYTES ||
      createHash('sha256').update(seen).digest('hex') !== job.files?.['gpu_input.png']?.sha256) return [];
  return [
    { mime: 'image/jpeg', data: source.toString('base64'), label: 'Original character reference' },
    { mime: 'image/png', data: seen.toString('base64'), label: 'Actual GPU conditioning after worker preprocessing' }
  ];
}

function protectedCharacterAsk(ask) {
  return process.env.MF_GEMINI_PAID_TIER === '1' ? ask : { ...ask, gemini: async () => ({
    by: 'Gemini', error: 'Paid-tier privacy setting not confirmed'
  }) };
}

export async function handleOwnerReview(req, res, url, { json, buildEdit, ask = ASK }) {
  let b; try { b = JSON.parse(await readBody(req, 30 * 1024 * 1024)); } catch { return json(res, 400, { error: 'Bad request' }); }
  const id = jobIdOf(b?.id); if (!id) return json(res, 400, { error: 'Pick a finished build first.' });
  const job = await readJob(id).catch(() => null);
  if (!job || job.status !== 'succeeded' || !job.model) return json(res, 404, { error: 'Finished build not found.' });
  const pics = (Array.isArray(b.renders) ? b.renders : []).slice(0, MAX_PICTURES).map(p => {
    const m = String(p?.data || '').match(/^data:(image\/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$/);
    return m && m[2].length * 0.75 <= MAX_BYTES ? { mime: m[1], data: m[2], label: String(p?.label || 'render').slice(0, 80) } : null; }).filter(Boolean);
  if (!pics.length) return json(res, 400, { error: 'No pictures of the model came through.' });
  const rigged = job.rigged?.file === 'model_rigged.glb', edit = rigged ? null : await buildEdit(id);
  const bytes = await readFile(edit || join(GEN_DIR, id, rigged ? 'model_rigged.glb' : 'model.glb')).catch(() => null);
  if (!bytes) return json(res, 404, { error: 'Model file not found.' });
  const sha256 = createHash('sha256').update(bytes).digest('hex');
  let kept = await buildPhotos(id).catch(() => []);
  if (job.type === 'photogrammetry') { const names = (await readdir(join(GEN_DIR, id)).catch(() => [])).filter(n => /^input_\d+\.jpg$/.test(n)).sort((x, y) => +x.match(/\d+/)[0] - +y.match(/\d+/)[0]);
    const f = Number.isInteger(job.front) ? job.front : 0, n = names.length, take = Math.min(8, n);
    kept = Array.from({ length: take }, (_, i) => names[(f + Math.round(i * n / take)) % n]).filter((v, i, a) => v && a.indexOf(v) === i).map(nm => ({ file: join(GEN_DIR, id, nm), ext: 'jpg', name: nm })); }
  const sources = [];
  for (const k of kept.slice(0, MAX_SOURCES)) { let buf = await readFile(k.file).catch(() => null); if (!buf) continue;
    if (buf.length > MAX_BYTES && k.ext === 'jpg') buf = (await uprightPhoto(buf, 1600).catch(() => null))?.buf || buf;
    if (buf.length <= MAX_BYTES) sources.push({ mime: k.ext === 'png' ? 'image/png' : k.ext === 'webp' ? 'image/webp' : 'image/jpeg', data: buf.toString('base64'), label: `owner photo ${k.name.replace(/\..*$/, '').replace('input_', '')}` }); }
  const paidGemini = process.env.MF_GEMINI_PAID_TIER === '1';
  const askNow = job.private && !paidGemini ? { ...ask, gemini: async () => ({ by: 'Gemini', error: 'not sent: the Gemini key is not confirmed as paid tier (free-tier pictures may be used by Google); set MF_GEMINI_PAID_TIER=1 once checked' }) } : ask;
  const about = [job.instruction, job.purpose, job.kind && `kind: ${job.kind}`, job.type === 'photogrammetry' && 'built by photogrammetry from a phone walk-round capture'].filter(Boolean).join('\n').slice(0, 1500);
  console.log(`owner review: build ${id}, ${sources.length} source photo(s), ${pics.length} render(s)`);
  const scopedSources = job.characterWorker ? await characterEvidence(job) : null;
  if (scopedSources && !scopedSources.length) return json(res, 409, { error: 'Missing original reference or actual GPU input. Review incomplete.' });
  const result = await reviewModel({ id: 'job-' + id, title: String(job.name || id).slice(0, 120), about, pics, sources: scopedSources || sources, sha256, target: 'library' }, scopedSources ? protectedCharacterAsk(askNow) : askNow);
  if (scopedSources) result.characterEvidence = true;
  await removeFlagged('job-' + id, result);
  if (result.removed) return json(res, 200, { removed: true, error: 'The AI reviewers flagged this build as inappropriate, so it has been removed for everyone. The owner can see the record on the Uploads page.' });
  try { await recordBuildReview('job-' + id, result); } catch (e) { console.log('owner review: could not save on the build: ' + String(e?.message || e).slice(0, 200)); }
  return json(res, 200, result);
}
