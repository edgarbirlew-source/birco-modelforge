// Build from words alone (2026-11-28, Edgar: "just search and make what I tell it without me loading a picture").
//
// What the three keys can and cannot do:
//   - None of them hands back photo files from a web search. Gemini's Google Search grounding (and Claude's or
//     OpenAI's web search) return text and page links, not pictures, and copying photos off web pages has unclear
//     rights. So ModelForge does not download pictures.
//   - Gemini (search grounding) looks up what the subject really looks like and writes a short visual description.
//   - An image model draws clean reference views from that description: Gemini's image model first (front view from
//     the words, then the left side, back and right side drawn from that front view so they stay the same subject),
//     OpenAI's image model if Gemini cannot. These are guidance for the 3D builder only, never used as paint.
//   - Claude then checks the drawn views exactly as it checks uploaded photos (which way each faces, whole subject in
//     view); a view that came out wrong is dropped, and two or more good straight views make a multi-view build.
// Cost: about $0.04 per drawn view (4 views, about $0.16) on the owner's Gemini or OpenAI account, plus the usual
// GPU build (inside the $100/month cap). Keys stay on the server, in request headers only, never logged.

const GEM = () => (process.env.MF_GEMINI_BASE_URL || 'https://generativelanguage.googleapis.com').replace(/\/$/, '');
const OAI = () => (process.env.MF_OPENAI_BASE_URL || 'https://api.openai.com').replace(/\/$/, '');
export const REF_COST_PER_VIEW = 0.04;

// A short visual description of the subject, looked up with Google Search through Gemini. null when unavailable.
export async function lookUp(subject) {
  const key = process.env.GEMINI_API_KEY; if (!key) return null;
  const model = process.env.MF_GEMINI_MODEL || 'gemini-2.5-flash';
  try {
    const r = await fetch(`${GEM()}/v1beta/models/${encodeURIComponent(model)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(60_000),
      headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
      body: JSON.stringify({ tools: [{ google_search: {} }], generationConfig: { temperature: 0.2 },
        contents: [{ role: 'user', parts: [{ text: `Look up what "${subject}" really looks like and describe its outside appearance for a 3D artist in at most 120 words: ` +
          'overall shape and proportions, distinctive features seen from the front, side and back, usual colours and materials. Plain sentences, no links, no lists of sources.' }] }] }) });
    if (!r.ok) return null;
    const j = await r.json(); const t = (j.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join(' ').replace(/\s+/g, ' ').trim();
    return t ? t.slice(0, 1200) : null;
  } catch { return null; }
}

const LOOK = 'Product reference picture for a 3D modeller: the whole subject in frame with a small margin, plain pure white background, soft even light, no shadow on the ground, ' +
  'no text, no logos added, no other objects or people, camera at the subject\'s mid height with a long lens so it looks nearly flat (orthographic).';
export const VIEW_WORDS = {
  front: 'Straight-on FRONT view: the subject faces the camera directly.',
  left: 'Straight SIDE view of the same subject: it faces the LEFT edge of the picture (its front points left).',
  back: 'Straight-on BACK view of the same subject: seen from directly behind.',
  right: 'Straight SIDE view of the same subject: it faces the RIGHT edge of the picture (its front points right).',
};

// Park benches and other long slatted seats: a "side" view must be the long profile so slats stay visible.
// End-on elevations hide the slats behind the iron frame (AI review of the Victorian park bench, 2026-11-30).
export function viewWordsFor(subject) {
  const s = String(subject || '').toLowerCase();
  const slatted = /\b(bench|pew|bleacher)\b/.test(s) || (/\bslats?\b/.test(s) && /\b(seat|chair|bench)\b/.test(s));
  if (!slatted) return VIEW_WORDS;
  return {
    front: 'Straight-on FRONT view of the long face: the run of seat and back slats faces the camera, not the narrow end.',
    left: 'Straight LONG-SIDE profile of the same subject: the camera looks at the long side so the thickness and gaps of the wood slats stay visible. Do not use the narrow end elevation as this view.',
    back: 'Straight-on BACK view of the long face: seen from directly behind the backrest, slats still visible.',
    right: 'Straight LONG-SIDE profile from the other long side: slat thickness and gaps stay visible. Do not use the narrow end elevation as this view.',
  };
}

// Why a provider refused, in plain words, from its error body (never includes the key). 429 means either a short-term
// rate limit (worth one retry) or a used-up quota/billing limit (not worth retrying; move to the next provider).
async function refusal(r, who) {
  let body = null; try { body = await r.json(); } catch {}
  const er = body?.error || {}, code = String(er.code || ''), st = String(er.status || er.type || ''), msg = String(er.message || '').slice(0, 700);
  const quota = /insufficient_quota|billing|quota|limit: 0|exceeded your current/i.test(code + ' ' + st + ' ' + msg);
  const plain = r.status === 429 ? (quota ? 'its quota or billing limit is used up' : 'it is busy (rate limit)')
    : r.status === 401 || r.status === 403 ? 'the key was refused' : r.status === 400 ? 'it rejected the request' : `error ${r.status}`;
  const wait = Math.min(20, +(r.headers.get('retry-after') || 0) || (/retry in ([\d.]+)s/i.exec(msg)?.[1] | 0) || 8);
  return Object.assign(new Error(who + ' image'), { status: r.status, who, plain, quota, wait, detail: `${who} ${r.status} ${st || code}`.trim() + (msg ? ': ' + msg.replace(/\s+/g, ' ') : '') });
}
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function withRetry(f) { // one retry for a short-term rate limit
  try { return await f(); } catch (e) { if (e?.status !== 429 || e.quota) throw e; await sleep(e.wait * 1000); return f(); }
}

async function geminiImage(text, ref) {
  const key = process.env.GEMINI_API_KEY; if (!key) return null;
  const model = process.env.MF_GEMINI_IMAGE_MODEL || 'gemini-2.5-flash-image';
  const parts = [...(ref ? [{ inline_data: { mime_type: ref.mime, data: ref.buf.toString('base64') } }] : []), { text }];
  const r = await fetch(`${GEM()}/v1beta/models/${encodeURIComponent(model)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(120_000),
    headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
    body: JSON.stringify({ contents: [{ role: 'user', parts }], generationConfig: { responseModalities: ['IMAGE'] } }) });
  if (!r.ok) throw await refusal(r, 'Gemini');
  const j = await r.json(); const p = (j.candidates?.[0]?.content?.parts || []).find(p => p.inlineData || p.inline_data);
  const d = p?.inlineData || p?.inline_data; if (!d?.data) throw Object.assign(new Error('gemini gave no picture'), { status: 'empty' });
  return { buf: Buffer.from(d.data, 'base64'), mime: d.mimeType || d.mime_type || 'image/png', by: 'Gemini' };
}
async function openaiImage(text, ref) {
  const key = process.env.OPENAI_API_KEY; if (!key) return null;
  const model = process.env.MF_OPENAI_IMAGE_MODEL || 'gpt-image-1', H = { Authorization: 'Bearer ' + key };
  let r;
  if (ref) { const f = new FormData(); f.append('model', model); f.append('prompt', text); f.append('size', '1024x1024'); f.append('quality', 'medium');
    f.append('image[]', new Blob([ref.buf], { type: ref.mime }), ref.mime === 'image/png' ? 'front.png' : 'front.jpg');
    r = await fetch(`${OAI()}/v1/images/edits`, { method: 'POST', signal: AbortSignal.timeout(180_000), headers: H, body: f }); }
  else r = await fetch(`${OAI()}/v1/images/generations`, { method: 'POST', signal: AbortSignal.timeout(180_000), headers: { ...H, 'Content-Type': 'application/json' },
    body: JSON.stringify({ model, prompt: text, size: '1024x1024', quality: 'medium', n: 1 }) });
  if (!r.ok) throw await refusal(r, 'OpenAI');
  const j = await r.json(); const b = j.data?.[0]?.b64_json; if (!b) throw Object.assign(new Error('openai gave no picture'), { status: 'empty' });
  return { buf: Buffer.from(b, 'base64'), mime: 'image/png', by: 'OpenAI' };
}
async function draw(text, ref, prefer) {
  const order = prefer === 'OpenAI' ? [openaiImage, geminiImage] : [geminiImage, openaiImage]; const fails = [];
  for (const f of order) { try { const r = await withRetry(() => f(text, ref)); if (r) return r; }
    catch (e) { fails.push(e); console.log('mf-refs draw failed: ' + String(e?.detail || e?.status || e?.name || 'error')); } }
  if (fails.length) { const e = fails[fails.length - 1]; e.why = fails.map(x => x.who ? `${x.who}: ${x.plain}` : String(x?.status || x?.name || 'error')).join('; '); throw e; }
  return null;
}
export const canDraw = () => !!(process.env.GEMINI_API_KEY || process.env.OPENAI_API_KEY);

// Draws the four views. Returns { views: [{ view, buf, ext, by }], description, by, cost }. Throws when nothing can be drawn.
export async function drawReferences(subject, { onStep = () => {}, boundedPilot = false } = {}) {
  // The owner-start pilot reserves four images. No search, retries, or cross-provider fallback here.
  const oneProvider = process.env.GEMINI_API_KEY ? geminiImage : openaiImage;
  const drawView = boundedPilot ? oneProvider : draw;
  if (!boundedPilot) await onStep('Looking up what it looks like');
  const description = boundedPilot ? null : await lookUp(subject);
  const about = `Subject: ${subject}.` + (description ? ` What it looks like: ${description}` : '');
  const views = viewWordsFor(subject);
  await onStep('Drawing the front view');
  const front = await drawView(`${about}\n${views.front}\n${LOOK}`, null);
  if (!front) throw Object.assign(new Error('no image key'), { status: 'nokey' });
  const out = [{ view: 'front', buf: front.buf, ext: front.mime.includes('png') ? 'png' : front.mime.includes('webp') ? 'webp' : 'jpg', by: front.by }];
  for (const v of ['left', 'back', 'right']) {
    await onStep(`Drawing the ${v === 'back' ? 'back' : v + ' side'} view`);
    try { const im = await drawView(`This picture shows ${subject}. Draw the very same ${subject} (same model, colours, wheels, details and proportions) from another angle.\n${views[v]}\n${LOOK}`, { buf: front.buf, mime: front.mime }, front.by);
      out.push({ view: v, buf: im.buf, ext: im.mime.includes('png') ? 'png' : im.mime.includes('webp') ? 'webp' : 'jpg', by: im.by }); }
    catch { /* a missing view is fine: the build uses the views that came out */ }
  }
  const by = [...new Set(out.map(o => o.by))].join(' and ');
  return { views: out, description, by, cost: +(out.length * REF_COST_PER_VIEW).toFixed(2) };
}

// One-off key check (runs at start-up only when MF_KEYCHECK=1): which account each key belongs to, and one tiny drawing
// per key with the exact refusal text. Logs org/project ids and error text only, never the keys. Costs at most about
// $0.04 (Gemini) + $0.01 (OpenAI low quality) per run.
export async function keyCheck(log = console.log) {
  if (process.env.OPENAI_API_KEY) {
    try { const r = await fetch(`${OAI()}/v1/models`, { headers: { Authorization: 'Bearer ' + process.env.OPENAI_API_KEY }, signal: AbortSignal.timeout(30_000) });
      log('mf-keycheck OpenAI key: ' + JSON.stringify({ models: r.status, organization: r.headers.get('openai-organization'), project: r.headers.get('openai-project') })); } catch (e) { log('mf-keycheck OpenAI models failed ' + (e?.name || '')); }
    try { const r = await fetch(`${OAI()}/v1/images/generations`, { method: 'POST', signal: AbortSignal.timeout(180_000), headers: { Authorization: 'Bearer ' + process.env.OPENAI_API_KEY, 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: process.env.MF_OPENAI_IMAGE_MODEL || 'gpt-image-1', prompt: 'a small red cube on white', size: '1024x1024', quality: 'low', n: 1 }) });
      const t = await r.text(); log('mf-keycheck OpenAI image: ' + r.status + ' ' + (r.ok ? 'drew a picture' : t.replace(/\s+/g, ' ').slice(0, 900))); } catch (e) { log('mf-keycheck OpenAI image failed ' + (e?.name || '')); }
  } else log('mf-keycheck OpenAI: no key');
  if (process.env.GEMINI_API_KEY) {
    const model = process.env.MF_GEMINI_IMAGE_MODEL || 'gemini-2.5-flash-image';
    try { const r = await fetch(`${GEM()}/v1beta/models/${encodeURIComponent(model)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(120_000),
        headers: { 'Content-Type': 'application/json', 'x-goog-api-key': process.env.GEMINI_API_KEY },
        body: JSON.stringify({ contents: [{ role: 'user', parts: [{ text: 'a small red cube on white' }] }], generationConfig: { responseModalities: ['IMAGE'] } }) });
      const t = await r.text(); log('mf-keycheck Gemini image (' + model + '): ' + r.status + ' ' + (r.ok ? 'drew a picture' : t.replace(/\s+/g, ' ').slice(0, 1500))); } catch (e) { log('mf-keycheck Gemini image failed ' + (e?.name || '')); }
  } else log('mf-keycheck Gemini: no key');
}
