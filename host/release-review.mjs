/* Release review (Edgar 2026-11-29: "before all of the cars or any of the cars are released, they have to be ran through
   the 3 different APIs that are already attached to Model Forge"). Pictures of a finished model go to Claude, Gemini and
   OpenAI side by side (not a fallback chain: all three must answer), and each one says whether the model is ready for
   the game, what is wrong with it and how it scores. Nothing is decided here; the three answers are reported per vehicle.
   Reached by .github/workflows/release-review.yml with its GitHub Actions identity (audience modelforge-release-review),
   so no secret leaves Railway. Keys are sent only in their own provider's request header and never logged. */
import { client } from './builds.mjs';
import { verifyActionsToken } from './issues.mjs';
import { GEN_DIR, ID, readJob, saveJob, publicReview } from './gen.mjs';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { createHash } from 'node:crypto';

export const AUDIENCE = 'modelforge-release-review';
const MAX_PICTURES = 6, MAX_BYTES = 4 * 1024 * 1024;
const MIMES = new Set(['image/jpeg', 'image/png', 'image/webp']);

const SCHEMA = { type: 'object', additionalProperties: false, required: ['verdict', 'score', 'looks_like', 'problems', 'summary'], properties: {
  verdict: { type: 'string', enum: ['ready', 'fix first'], description: '"ready" if no major defect is visible for the intended use; "fix first" otherwise.' },
  score: { type: 'integer', description: 'Overall visible quality for the intended use, 1 (broken) to 10 (excellent).' },
  looks_like: { type: 'string', description: 'One sentence: what the model reads as, and how well it matches what it is meant to be.' },
  problems: { type: 'array', items: { type: 'object', additionalProperties: false, required: ['part', 'problem', 'severity'], properties: {
    part: { type: 'string' }, problem: { type: 'string' }, severity: { type: 'string', enum: ['major', 'minor'] } } },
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

const clean = (o, by, model) => {
  const sev = s => (s === 'major' ? 'major' : 'minor');
  const problems = (Array.isArray(o?.problems) ? o.problems : []).slice(0, 20).map(p => ({ part: String(p?.part || '').slice(0, 80), problem: String(p?.problem || '').slice(0, 300), severity: sev(p?.severity) })).filter(p => p.problem);
  const score = Math.max(1, Math.min(10, Math.round(Number(o?.score) || 0) || 1));
  const verdict = o?.verdict === 'ready' && !problems.some(p => p.severity === 'major') ? 'ready' : 'fix first';
  return { by, model, verdict, score, looks_like: String(o?.looks_like || '').slice(0, 300), problems, summary: String(o?.summary || '').slice(0, 800) };
};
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
  return clean(JSON.parse(r.content.find(b => b.type === 'text').text), 'Claude', r.model || model);
}
async function askGemini(user, pics, system = SYSTEM) {
  const key = process.env.GEMINI_API_KEY; if (!key) return { by: 'Gemini', error: 'GEMINI_API_KEY is not set' };
  const base = (process.env.MF_GEMINI_BASE_URL || 'https://generativelanguage.googleapis.com').replace(/\/$/, '');
  const call = model => fetch(`${base}/v1beta/models/${encodeURIComponent(model)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(170_000), headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
    body: JSON.stringify({ systemInstruction: { parts: [{ text: system }] }, contents: [{ role: 'user', parts: [...pics.map(p => ({ inline_data: { mime_type: p.mime, data: p.data } })),
      { text: user + '\n\nAnswer with one JSON object with the keys verdict ("ready" or "fix first"), score (1-10), looks_like, problems (list of {part, problem, severity "major"|"minor"}) and summary.' }] }],
      generationConfig: { responseMimeType: 'application/json', temperature: 0.2 } }) });
  let model = geminiPick || process.env.MF_REVIEW_GEMINI_MODEL || process.env.MF_GEMINI_MODEL || 'gemini-2.5-flash', r = await call(model);
  if (r.status === 404 && !geminiPick) {
    for (const m of (await geminiModels(base, key)).slice(0, 4)) { r = await call(m); if (r.status !== 404) { model = m; if (r.ok) geminiPick = m; break; } }
  }
  if (r.status === 429 || r.status === 503) { await pause(20_000); r = await call(model); }
  if (!r.ok) return why(r, 'Gemini');
  const j = await r.json(), t = (j.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join('');
  return clean(jsonOf(t), 'Gemini', model);
}
async function askOpenAI(user, pics, system = SYSTEM) {
  const key = process.env.OPENAI_API_KEY; if (!key) return { by: 'OpenAI', error: 'OPENAI_API_KEY is not set' };
  const base = (process.env.MF_OPENAI_BASE_URL || 'https://api.openai.com').replace(/\/$/, ''), model = process.env.MF_REVIEW_OPENAI_MODEL || process.env.MF_OPENAI_MODEL || 'gpt-4.1';
  const call = () => fetch(`${base}/v1/chat/completions`, { method: 'POST', signal: AbortSignal.timeout(170_000), headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
    body: JSON.stringify({ model, temperature: 0.2, response_format: { type: 'json_schema', json_schema: { name: 'release_review', strict: true, schema: SCHEMA } },
      messages: [{ role: 'system', content: system }, { role: 'user', content: [...pics.map(p => ({ type: 'image_url', image_url: { url: `data:${p.mime};base64,${p.data}` } })), { type: 'text', text: user }] }] }) });
  let r = await call();
  for (let i = 0; i < 2 && (r.status === 429 || r.status >= 500); i++) {
    if (r.status === 429) { const e = await why(r.clone(), 'OpenAI'); if (/quota|billing/i.test(e.error)) return e; }
    await pause(20_000 * (i + 1)); r = await call();
  }
  if (!r.ok) return why(r, 'OpenAI');
  const j = await r.json(); return clean(jsonOf(j.choices?.[0]?.message?.content), 'OpenAI', model);
}
export const ASK = { claude: askClaude, gemini: askGemini, openai: askOpenAI };

export function checkRequest(b) {
  const id = String(b?.id || '').trim();
  if (!/^[A-Za-z0-9_.-]{1,80}$/.test(id)) return { error: 'id must be a library id' };
  const pics = (Array.isArray(b?.pictures) ? b.pictures : []).slice(0, MAX_PICTURES).map(p => ({ mime: String(p?.mime || ''), data: String(p?.data || ''), label: String(p?.label || '').slice(0, 80) }));
  if (!pics.length) return { error: 'at least one picture is needed' };
  for (const p of pics) { if (!MIMES.has(p.mime) || !/^[A-Za-z0-9+/=]+$/.test(p.data) || p.data.length * 0.75 > MAX_BYTES) return { error: 'pictures must be JPEG, PNG or WebP, base64, 4 MB or less each' }; }
  return { id, title: String(b?.title || id).slice(0, 120), about: String(b?.about || '').slice(0, 3000), pics,
    target: b?.target === 'library' ? 'library' : 'game' };
}

export async function reviewModel({ id, title, about, pics, target }, ask = ASK) {
  const library = target === 'library';
  const user = `Model: ${title} (library id ${id})\nWhat it is meant to be:\n${about || '(no description)'}\n\n` +
    `${pics.length} picture${pics.length > 1 ? 's' : ''} attached: ${pics.map((p, i) => `${i + 1}. ${p.label || 'render'}`).join('; ')}.\n` +
    (library ? 'Review the visible quality of this ModelForge library candidate.' : 'Review it for release into the game.');
  const names = ['claude', 'gemini', 'openai'];
  const out = await Promise.all(names.map(n => ask[n](user, pics, library ? LIBRARY_SYSTEM : SYSTEM).catch(e => ({ by: { claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' }[n], error: String(e?.status || e?.name || 'error').slice(0, 60) }))));
  const answered = out.filter(r => !r.error);
  return { id, title, at: new Date().toISOString(), reviews: out, all_answered: answered.length === 3, all_ready: answered.length === 3 && answered.every(r => r.verdict === 'ready'),
    // Edgar 2026-11-29: a vote. Two of the three reviewers saying ready releases the car.
    ready_votes: answered.filter(r => r.verdict === 'ready').length, release: !library && answered.filter(r => r.verdict === 'ready').length >= 2 };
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
  const stored = publicReview({ ...result, sha256, at: result?.at || new Date().toISOString() });
  if (!stored) return null;
  job.review = stored;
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
    if (!b.id || !Array.isArray(b.reviews)) return json(res, 400, { error: 'record needs id and reviews' });
    const saved = await recordBuildReview(b.id, b);
    if (!saved) return json(res, 404, { error: 'Finished build not found' });
    return json(res, 200, { ok: true, review: saved });
  }
  const r = checkRequest(b); if (r.error) return json(res, 400, r);
  console.log(`release review: ${r.id}, ${r.pics.length} picture(s)`);
  const result = await reviewModel(r, opts.ask);
  try { await recordBuildReview(r.id, result); } catch (e) { console.log('release review: could not save vote on the build: ' + String(e?.message || e).slice(0, 200)); }
  return json(res, 200, result);
}
