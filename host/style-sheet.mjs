/* Style sheets (Edgar 2026-12-17: Lifeucate's bank, Town Hall and supply store are drawn "in the town's style" and sent to
   him for approval before anything is modelled). One picture of a new subject drawn in four views (front, front three-
   quarter, side, back), copying the look of sheets he already approved, which go to the image model as style examples.
   The picture is a drawing for the owner to approve, never paint and never a source of dimensions (MF-R003).
   Gemini's image model first, OpenAI's image model if Gemini cannot. About $0.04 to $0.07 a sheet on the owner's
   existing keys, which stay on Railway (request headers only, never logged). Nothing is stored here.
   One way in: POST /api/inbox/style-sheet from .github/workflows/style-sheet.yml with its GitHub Actions identity. */
import { verifyActionsToken } from './issues.mjs';
import { moderate } from './moderation.mjs';

export const AUDIENCE = 'modelforge-style-sheet';
const GEM = () => (process.env.MF_GEMINI_BASE_URL || 'https://generativelanguage.googleapis.com').replace(/\/$/, '');
const OAI = () => (process.env.MF_OPENAI_BASE_URL || 'https://api.openai.com').replace(/\/$/, '');
const MIMES = new Set(['image/png', 'image/jpeg', 'image/webp']);
const MAX_REF = 8 * 1024 * 1024, MAX_REFS = 3;

export function checkRequest(b) {
  const prompt = String(b?.prompt || '').trim();
  if (prompt.length < 20 || prompt.length > 4000) return { error: 'Say what to draw (20 to 4000 characters).' };
  const styles = Array.isArray(b?.styles) ? b.styles : [];
  if (!styles.length || styles.length > MAX_REFS) return { error: `Send 1 to ${MAX_REFS} approved sheets as the style examples.` };
  const refs = [];
  for (const s of styles) {
    const mime = String(s?.mime || '').toLowerCase(), data = String(s?.data || '');
    if (!MIMES.has(mime)) return { error: 'Style examples must be PNG, JPEG or WebP.' };
    if (!data || !/^[A-Za-z0-9+/=]+$/.test(data) || data.length * 0.75 > MAX_REF) return { error: 'Each style example must be base64 and 8 MB or less.' };
    refs.push({ mime, buf: Buffer.from(data, 'base64') });
  }
  return { prompt, refs, title: String(b?.title || 'sheet').replace(/[\r\n]+/g, ' ').slice(0, 80) };
}

async function gemini({ prompt, refs }, fetchImpl) {
  const key = process.env.GEMINI_API_KEY; if (!key) return null;
  const model = process.env.MF_GEMINI_IMAGE_MODEL || 'gemini-2.5-flash-image';
  const parts = [...refs.map(r => ({ inline_data: { mime_type: r.mime, data: r.buf.toString('base64') } })), { text: prompt }];
  const call = imageConfig => fetchImpl(`${GEM()}/v1beta/models/${encodeURIComponent(model)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(150_000),
    headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
    body: JSON.stringify({ contents: [{ role: 'user', parts }], generationConfig: { responseModalities: ['IMAGE'], ...(imageConfig ? { imageConfig } : {}) } }) });
  let r = await call({ aspectRatio: '16:9' });
  if (r.status === 400) r = await call(null);   // a model that takes no aspect ratio
  if (r.status === 429 || r.status === 503) { await new Promise(f => setTimeout(f, 15_000)); r = await call(null); }
  if (!r.ok) throw new Error('Gemini HTTP ' + r.status);
  const j = await r.json(), p = (j.candidates?.[0]?.content?.parts || []).find(p => p.inlineData || p.inline_data), d = p?.inlineData || p?.inline_data;
  if (!d?.data) throw new Error('Gemini gave no picture');
  return { by: 'Gemini', model, mime: d.mimeType || d.mime_type || 'image/png', data: d.data };
}
async function openai({ prompt, refs }, fetchImpl) {
  const key = process.env.OPENAI_API_KEY; if (!key) return null;
  const model = process.env.MF_OPENAI_IMAGE_MODEL || 'gpt-image-1', f = new FormData();
  f.append('model', model); f.append('prompt', prompt); f.append('size', '1536x1024'); f.append('quality', 'medium');
  refs.forEach((r, i) => f.append('image[]', new Blob([r.buf], { type: r.mime }), `style${i}.${r.mime === 'image/png' ? 'png' : 'jpg'}`));
  const r = await fetchImpl(`${OAI()}/v1/images/edits`, { method: 'POST', signal: AbortSignal.timeout(180_000), headers: { Authorization: 'Bearer ' + key }, body: f });
  if (!r.ok) throw new Error('OpenAI HTTP ' + r.status);
  const b = (await r.json()).data?.[0]?.b64_json; if (!b) throw new Error('OpenAI gave no picture');
  return { by: 'OpenAI', model, mime: 'image/png', data: b };
}

export async function drawSheet(req, { fetchImpl = fetch, check = moderate } = {}) {
  const fails = [];
  for (const f of [gemini, openai]) {
    try {
      const out = await f(req, fetchImpl); if (!out) continue;
      const m = await check({ texts: [req.prompt], images: [{ buf: Buffer.from(out.data, 'base64'), mime: out.mime }] });
      if (m.status === 'flagged') return { error: 'The drawing was flagged by the content check and was not kept.' };
      return { ...out, moderation: m.status };
    } catch (e) { fails.push(String(e?.message || e)); console.log('style sheet draw failed: ' + fails.at(-1)); }
  }
  return { error: fails.length ? fails.join('; ').slice(0, 300) : 'No Gemini or OpenAI key on the server.' };
}

async function readBody(req, limit) { let len = 0; const parts = []; for await (const c of req) { len += c.length; if (len <= limit) parts.push(c); } if (len > limit) throw new RangeError('too large'); return Buffer.concat(parts).toString('utf8'); }

export async function handleStyleSheet(req, res, url, { json, drawImpl = drawSheet, verify = verifyActionsToken }) {
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  const auth = String(req.headers.authorization || '');
  const ok = auth.startsWith('Bearer ') && await verify(auth.slice(7), { workflow: 'style-sheet.yml', audience: AUDIENCE }).catch(() => null);
  if (!ok) return json(res, 403, { error: 'Forbidden' });
  let b; try { b = JSON.parse(await readBody(req, 36 * 1024 * 1024)); } catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: 'This request is too large or damaged.' }); }
  const r = checkRequest(b); if (r.error) return json(res, 400, r);
  console.log(`style sheet: ${r.title}, ${r.refs.length} style example(s)`);
  const out = await drawImpl(r);
  return json(res, out.error ? 502 : 200, out);
}
