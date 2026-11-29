/* Face expression review (Edgar 2026-11-29 01:44Z, approved sending face-only crops 01:48Z): the private person-avatar
   pipeline sends face crops of the reference video next to the matching renders (front and three-quarter), plus the
   tracked blendshape curves as text, to Claude, Gemini and OpenAI side by side. Each answers with structured fixes:
   per-shape gain/clamp, corrective couplings (e.g. blink -> cheek/squint), smoothing per shape group and skin/eye/mouth
   shader levels. The answers are merged (median) so no single provider decides.
   Owner session only (password cookie + x-mf header). Pictures are held in memory for the request only: nothing is
   written to disk or logged. Keys stay on Railway and go only in their own provider's request header. */
import { client } from './builds.mjs';

const MAX_PICTURES = 12, MAX_BYTES = 3 * 1024 * 1024;
const MIMES = new Set(['image/jpeg', 'image/png', 'image/webp']);
export const SHADER_KEYS = ['skin_pores', 'skin_mottle', 'freckles', 'cheek_nose_redness', 'skin_sheen', 'lip_grain', 'eye_wetness', 'eye_catchlight', 'iris_detail', 'mouth_depth', 'teeth_shading',
  // Edgar 02:22Z: upper-lip border, eye definition and the hair layer get their own levels
  'lip_border', 'lip_roll', 'lash_line', 'lid_crease', 'socket_shadow', 'hair_strands', 'hair_sheen'];

export const SCHEMA = { type: 'object', additionalProperties: false, required: ['score', 'summary', 'problems', 'channels', 'couplings', 'smoothing', 'shader'], properties: {
  score: { type: 'integer', description: 'How natural the avatar\'s expressions look against the reference, 1 (uncanny) to 10 (indistinguishable).' },
  summary: { type: 'string', description: 'Two or three plain sentences.' },
  problems: { type: 'array', items: { type: 'object', additionalProperties: false, required: ['area', 'moment', 'problem', 'severity'], properties: {
    area: { type: 'string', description: 'eyes, brows, cheeks, mouth corners, lips, jaw, teeth, inner mouth, skin, nose, jawline, hairline...' },
    moment: { type: 'string', description: 'blink, smile, speech, rest, or a picture label' },
    problem: { type: 'string' }, severity: { type: 'string', enum: ['major', 'minor'] } } } },
  channels: { type: 'array', description: 'Per blendshape: multiply its weight by gain (0.3-2.0) and never exceed clamp (0-1). Only shapes that need a change.',
    items: { type: 'object', additionalProperties: false, required: ['shape', 'gain', 'clamp', 'why'], properties: {
      shape: { type: 'string', description: 'An ARKit blendshape name from the list given.' }, gain: { type: 'number' }, clamp: { type: 'number' }, why: { type: 'string' } } } },
  couplings: { type: 'array', description: 'Corrective couplings: when driver is active, add amount x driver weight to target (amount -1..1).',
    items: { type: 'object', additionalProperties: false, required: ['driver', 'target', 'amount', 'why'], properties: {
      driver: { type: 'string' }, target: { type: 'string' }, amount: { type: 'number' }, why: { type: 'string' } } } },
  smoothing: { type: 'array', description: 'Per group (eyes, brows, mouth, jaw): blend factor toward the new frame value, 0.2 (very smooth) to 1 (no smoothing).',
    items: { type: 'object', additionalProperties: false, required: ['group', 'alpha'], properties: { group: { type: 'string', enum: ['eyes', 'brows', 'mouth', 'jaw'] }, alpha: { type: 'number' } } } },
  shader: { type: 'object', additionalProperties: false, required: SHADER_KEYS, description: 'Multipliers for the current level of each skin/eye/mouth detail: 1 = keep, 0 = remove, 2 = double (0-3).',
    properties: Object.fromEntries(SHADER_KEYS.map(k => [k, { type: 'number' }])) },
} };

export const SYSTEM = 'You are a facial animation supervisor reviewing a realistic 3D head of a real boy, animated from a reference video of him. ' +
  'Pictures come in pairs: a face crop of the reference video frame, then the avatar render of the same frame (front and three-quarter). ' +
  'You also get the tracked blendshape weights that drive the avatar. Find what makes the avatar look goofy or uncanny compared with the real face: ' +
  'over- or under-driven mouth corners, lip compression, cheek lift, jaw opening, blink depth, lids that do not follow through with the cheek and squint, ' +
  'glassy or stiff eyes, flat inner mouth and teeth, waxy or airbrushed skin; upper-lip definition (Cupid\'s bow, vermilion border contrast, lift and roll), ' +
  'eye definition (lid and lash line, crease and socket depth, iris and pupil depth, blink/gaze/squint follow-through) and the hairline and hair layer. Close-up pairs of lips, eyes and hair may follow. Answer with concrete numeric fixes that the pipeline can apply: ' +
  'per-blendshape gain and clamp, corrective couplings, smoothing per group and shader multipliers. Use only shape names from the given list. Be conservative: change only what you can see.';

const num = (v, lo, hi, d) => { const n = Number(v); return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : d; };
export function clean(o, by, model, shapes) {
  const ok = new Set(shapes);
  return { by, model, score: Math.round(num(o?.score, 1, 10, 1)), summary: String(o?.summary || '').slice(0, 800),
    problems: (Array.isArray(o?.problems) ? o.problems : []).slice(0, 25).map(p => ({ area: String(p?.area || '').slice(0, 60), moment: String(p?.moment || '').slice(0, 60), problem: String(p?.problem || '').slice(0, 300), severity: p?.severity === 'major' ? 'major' : 'minor' })).filter(p => p.problem),
    channels: (Array.isArray(o?.channels) ? o.channels : []).filter(c => ok.has(c?.shape)).slice(0, 40).map(c => ({ shape: c.shape, gain: num(c.gain, 0.3, 2, 1), clamp: num(c.clamp, 0, 1, 1), why: String(c?.why || '').slice(0, 200) })),
    couplings: (Array.isArray(o?.couplings) ? o.couplings : []).filter(c => ok.has(c?.driver) && ok.has(c?.target) && c.driver !== c.target).slice(0, 20).map(c => ({ driver: c.driver, target: c.target, amount: num(c.amount, -1, 1, 0), why: String(c?.why || '').slice(0, 200) })),
    smoothing: (Array.isArray(o?.smoothing) ? o.smoothing : []).filter(s => ['eyes', 'brows', 'mouth', 'jaw'].includes(s?.group)).map(s => ({ group: s.group, alpha: num(s.alpha, 0.2, 1, 1) })),
    shader: Object.fromEntries(SHADER_KEYS.map(k => [k, num(o?.shader?.[k], 0, 3, 1)])) };
}
const jsonOf = t => { const m = String(t || '').match(/\{[\s\S]*\}/); return JSON.parse(m ? m[0] : t); };

async function askClaude(user, pics, shapes) {
  const c = await client().catch(() => null); if (!c) return { by: 'Claude', error: 'ANTHROPIC_API_KEY is not set' };
  const model = process.env.MF_REVIEW_CLAUDE_MODEL || 'claude-opus-5-5';
  const r = await c.beta.messages.create({ model, max_tokens: 6000, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
    output_config: { effort: 'medium', format: { type: 'json_schema', schema: SCHEMA } }, system: SYSTEM,
    messages: [{ role: 'user', content: [...pics.flatMap(p => [{ type: 'text', text: p.label }, { type: 'image', source: { type: 'base64', media_type: p.mime, data: p.data } }]), { type: 'text', text: user }] }] }, { timeout: 170_000 });
  if (r.stop_reason === 'refusal') return { by: 'Claude', error: 'declined' };
  return clean(JSON.parse(r.content.find(b => b.type === 'text').text), 'Claude', r.model || model, shapes);
}
async function askGemini(user, pics, shapes) {
  const key = process.env.GEMINI_API_KEY; if (!key) return { by: 'Gemini', error: 'GEMINI_API_KEY is not set' };
  const base = (process.env.MF_GEMINI_BASE_URL || 'https://generativelanguage.googleapis.com').replace(/\/$/, ''), model = process.env.MF_REVIEW_GEMINI_MODEL || process.env.MF_GEMINI_MODEL || 'gemini-2.5-flash';
  const r = await fetch(`${base}/v1beta/models/${encodeURIComponent(model)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(170_000), headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
    body: JSON.stringify({ systemInstruction: { parts: [{ text: SYSTEM }] }, contents: [{ role: 'user', parts: [...pics.flatMap(p => [{ text: p.label }, { inline_data: { mime_type: p.mime, data: p.data } }]),
      { text: user + '\n\nAnswer with one JSON object with the keys score, summary, problems, channels, couplings, smoothing and shader as described.' }] }],
      generationConfig: { responseMimeType: 'application/json', temperature: 0.2 } }) });
  if (!r.ok) return { by: 'Gemini', error: 'HTTP ' + r.status };
  const j = await r.json(), t = (j.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join('');
  return clean(jsonOf(t), 'Gemini', model, shapes);
}
async function askOpenAI(user, pics, shapes) {
  const key = process.env.OPENAI_API_KEY; if (!key) return { by: 'OpenAI', error: 'OPENAI_API_KEY is not set' };
  const base = (process.env.MF_OPENAI_BASE_URL || 'https://api.openai.com').replace(/\/$/, ''), model = process.env.MF_REVIEW_OPENAI_MODEL || process.env.MF_OPENAI_MODEL || 'gpt-4.1';
  const r = await fetch(`${base}/v1/chat/completions`, { method: 'POST', signal: AbortSignal.timeout(170_000), headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
    body: JSON.stringify({ model, temperature: 0.2, response_format: { type: 'json_schema', json_schema: { name: 'face_review', strict: true, schema: SCHEMA } },
      messages: [{ role: 'system', content: SYSTEM }, { role: 'user', content: [...pics.flatMap(p => [{ type: 'text', text: p.label }, { type: 'image_url', image_url: { url: `data:${p.mime};base64,${p.data}` } }]), { type: 'text', text: user }] }] }) });
  if (!r.ok) return { by: 'OpenAI', error: 'HTTP ' + r.status };
  const j = await r.json(); return clean(jsonOf(j.choices?.[0]?.message?.content), 'OpenAI', model, shapes);
}
export const ASK = { claude: askClaude, gemini: askGemini, openai: askOpenAI };

export function checkRequest(b) {
  const shapes = (Array.isArray(b?.shapes) ? b.shapes : []).map(String).filter(s => /^[A-Za-z]{3,40}$/.test(s)).slice(0, 60);
  if (!shapes.length) return { error: 'shapes (the rig blendshape names) are needed' };
  const pics = (Array.isArray(b?.pictures) ? b.pictures : []).slice(0, MAX_PICTURES).map(p => ({ mime: String(p?.mime || ''), data: String(p?.data || ''), label: String(p?.label || 'picture').slice(0, 120) }));
  if (!pics.length) return { error: 'at least one picture is needed' };
  for (const p of pics) { if (!MIMES.has(p.mime) || !/^[A-Za-z0-9+/=]+$/.test(p.data) || p.data.length * 0.75 > MAX_BYTES) return { error: 'pictures must be JPEG, PNG or WebP, base64, 3 MB or less each' }; }
  return { title: String(b?.title || 'avatar').slice(0, 120), context: String(b?.context || '').slice(0, 20000), shapes, pics };
}

const median = a => { const s = [...a].sort((x, y) => x - y), n = s.length; return n ? (n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2) : undefined; };
// merge: a channel/coupling change is kept only when at least two providers asked for it; values are medians (a missing answer counts as "no change")
export function merge(reviews) {
  const ok = reviews.filter(r => !r.error), n = ok.length, out = { answered: n, channels: [], couplings: [], smoothing: [], shader: {} };
  if (!n) return out;
  const need = Math.min(2, n);
  const shapes = new Set(ok.flatMap(r => r.channels.map(c => c.shape)));
  for (const s of shapes) { const hits = ok.map(r => r.channels.find(c => c.shape === s)).filter(Boolean); if (hits.length < need) continue;
    const pad = k => [...hits.map(h => h[k]), ...Array(n - hits.length).fill(1)];
    out.channels.push({ shape: s, gain: +median(pad('gain')).toFixed(3), clamp: +median(pad('clamp')).toFixed(3), votes: hits.length }); }
  const pairs = new Set(ok.flatMap(r => r.couplings.map(c => c.driver + '>' + c.target)));
  for (const p of pairs) { const [d, t] = p.split('>'); const hits = ok.map(r => r.couplings.find(c => c.driver === d && c.target === t)).filter(Boolean); if (hits.length < need) continue;
    out.couplings.push({ driver: d, target: t, amount: +median([...hits.map(h => h.amount), ...Array(n - hits.length).fill(0)]).toFixed(3), votes: hits.length }); }
  for (const g of ['eyes', 'brows', 'mouth', 'jaw']) { const v = ok.map(r => r.smoothing.find(s => s.group === g)?.alpha ?? 1); out.smoothing.push({ group: g, alpha: +median(v).toFixed(3) }); }
  for (const k of SHADER_KEYS) out.shader[k] = +median(ok.map(r => r.shader[k])).toFixed(3);
  return out;
}

export async function reviewFace({ title, context, shapes, pics }, ask = ASK) {
  const user = `Avatar: ${title}\nBlendshapes in the rig: ${shapes.join(', ')}\n\n${context}\n\n${pics.length} pictures, each preceded by its label.`;
  const names = ['claude', 'gemini', 'openai'];
  const reviews = await Promise.all(names.map(nm => ask[nm](user, pics, shapes).catch(e => ({ by: { claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' }[nm], error: String(e?.status || e?.name || 'error').slice(0, 60) }))));
  return { title, at: new Date().toISOString(), reviews, merged: merge(reviews) };
}

async function readBody(req, limit) {
  let len = 0; const parts = [];
  for await (const c of req) { len += c.length; if (len <= limit) parts.push(c); }
  if (len > limit) throw new RangeError('too large');
  return Buffer.concat(parts).toString('utf8');
}
export async function handleFaceReview(req, res, { json }) {
  if (req.method !== 'POST') return json(res, 405, { error: 'method not allowed' });
  let b; try { b = JSON.parse(await readBody(req, 45 * 1024 * 1024)); } catch { return json(res, 400, { error: 'Bad request' }); }
  const r = checkRequest(b); if (r.error) return json(res, 400, r);
  console.log(`face review: ${r.pics.length} picture(s)`);   // never the pictures or their labels
  return json(res, 200, await reviewFace(r));
}
