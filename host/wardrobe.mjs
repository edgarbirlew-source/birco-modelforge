/* Wardrobe on command (Edgar 2026-11-30: "full wardrobe but also a wardrobe on command. Take a picture then the avatar wears
   what's in the picture"; 9:31 PM: the APIs must be used inside ModelForge). The Workbench closet sends a photo (or a few typed
   words) and the list of pieces this model can wear; ModelForge's own AI readers (Claude, then Gemini, then OpenAI, or the one
   picked) say which of those pieces and which colours match what is in the photo. Nothing is stored; keys stay on the server. */
import { client } from './builds.mjs';
import { geminiModels } from './release-review.mjs';

export const LAYER_KEYS = ['hair', 'top', 'bottoms', 'shoes', 'acc'];
const KEYS = { claude: 'ANTHROPIC_API_KEY', gemini: 'GEMINI_API_KEY', openai: 'OPENAI_API_KEY' };
export const READERS = { claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' };
const str = d => ({ type: 'string', description: d });
export const SCHEMA = { type: 'object', additionalProperties: false, required: ['understood', 'layers', 'colors'], properties: {
  understood: str('One short plain sentence: what the person in the photo (or the words) is wearing.'),
  layers: { type: 'object', additionalProperties: false, required: LAYER_KEYS, properties: Object.fromEntries(LAYER_KEYS.map(L => [L, str(`The id of the closest ${L} piece from the list, or "" to keep the model's own.`)])) },
  colors: { type: 'object', additionalProperties: false, required: LAYER_KEYS, properties: Object.fromEntries(LAYER_KEYS.map(L => [L, str(`The ${L} colour seen, as #rrggbb, or "" to keep the piece's own colour.`)])) },
} };
const SYSTEM = 'You dress a 3D avatar in ModelForge. You get a photo of clothes or of a person (or a few words), and the list of pieces this avatar can wear, by layer. ' +
  'For each layer pick the ONE listed piece id closest to what is worn (a hoodie or sweatshirt is closest to a long-sleeve or hoodie piece, jeans to trousers, sneakers to sneakers or high-tops, any hat to the cap or beanie). ' +
  'Use "" for a layer when nothing in the photo matches or it cannot be seen. Give each picked piece the main colour seen as #rrggbb. Only use ids from the list.';

export function cleanRequest(b) {
  if (!b || typeof b !== 'object') return { error: 'Bad request.' };
  const options = {};
  for (const L of LAYER_KEYS) {
    const list = Array.isArray(b.options?.[L]) ? b.options[L] : [];
    const ok = list.filter(o => o && typeof o.id === 'string' && /^[\w-]{1,40}$/.test(o.id)).slice(0, 24).map(o => ({ id: o.id, label: String(o.label || o.id).slice(0, 60) }));
    if (ok.length) options[L] = ok;
  }
  if (!Object.keys(options).length) return { error: 'This model has no closet pieces to dress.' };
  const text = typeof b.text === 'string' ? b.text.replace(/\s+/g, ' ').trim().slice(0, 400) : '';
  let picture = null;
  if (b.picture) {
    if (typeof b.picture.data !== 'string' || !/^image\/(jpeg|png|webp)$/.test(b.picture.mime || '')) return { error: 'Send a JPEG, PNG or WebP photo.' };
    if (b.picture.data.length > 8 * 1024 * 1024) return { error: 'That photo is too large; use one under 6 MB.' };
    if (!/^[A-Za-z0-9+/=]+$/.test(b.picture.data.slice(0, 2000))) return { error: 'Bad photo.' };
    picture = { mime: b.picture.mime, data: b.picture.data };
  }
  if (!picture && !text) return { error: 'Take or pick a photo, or type what to wear.' };
  const ai = b.ai && b.ai !== 'auto' ? b.ai : 'auto';
  if (ai !== 'auto' && !Object.hasOwn(READERS, ai)) return { error: 'Pick Auto, Claude, Gemini or OpenAI.' };
  return { options, text, picture, ai };
}
/* keep only ids that were offered and real hex colours */
export function cleanAnswer(o, options, by) {
  const layers = {}, colors = {};
  for (const L of LAYER_KEYS) {
    const id = String(o?.layers?.[L] || '').trim(), c = String(o?.colors?.[L] || '').trim().toLowerCase();
    if (id && (options[L] || []).some(x => x.id === id)) layers[L] = id;
    if (/^#[0-9a-f]{6}$/.test(c) && (layers[L] || options[L])) colors[L] = c;
  }
  return { understood: String(o?.understood || '').slice(0, 300), layers, colors, by };
}
const jsonOf = t => { const m = String(t || '').match(/\{[\s\S]*\}/); return JSON.parse(m ? m[0] : t); };
const userText = r => `Pieces this avatar can wear (layer: id = name):\n${Object.entries(r.options).map(([L, l]) => `${L}: ${l.map(o => `${o.id} = ${o.label}`).join('; ')}`).join('\n')}\n\n` +
  (r.picture ? 'Dress the avatar in what is worn in the attached photo.' : '') + (r.text ? ` The owner says: "${r.text}"` : '');

async function askClaude(r) {
  const c = await client().catch(() => null); if (!c) return null;
  const content = [...(r.picture ? [{ type: 'image', source: { type: 'base64', media_type: r.picture.mime, data: r.picture.data } }] : []), { type: 'text', text: userText(r) }];
  const m = await c.beta.messages.create({ model: 'claude-opus-5-5', max_tokens: 1500, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
    output_config: { effort: 'low', format: { type: 'json_schema', schema: SCHEMA } }, system: SYSTEM, messages: [{ role: 'user', content }] });
  if (m.stop_reason === 'refusal') throw Object.assign(new Error('declined'), { status: 'declined' });
  return jsonOf(m.content.find(b => b.type === 'text').text);
}
let geminiPick = null;
async function askGemini(r) {
  const key = process.env.GEMINI_API_KEY; if (!key) return null;
  const base = (process.env.MF_GEMINI_BASE_URL || 'https://generativelanguage.googleapis.com').replace(/\/$/, '');
  const body = { systemInstruction: { parts: [{ text: SYSTEM }] }, contents: [{ role: 'user', parts: [...(r.picture ? [{ inline_data: { mime_type: r.picture.mime, data: r.picture.data } }] : []), { text: userText(r) + '\n\nAnswer with one JSON object with the keys understood, layers and colors.' }] }],
    generationConfig: { responseMimeType: 'application/json', temperature: 0.2 } };
  const call = m => fetch(`${base}/v1beta/models/${encodeURIComponent(m)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(90_000), headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key }, body: JSON.stringify(body) });
  let res = await call(geminiPick || process.env.MF_GEMINI_MODEL || 'gemini-2.5-flash');
  if (res.status === 404) for (const m of (await geminiModels(base, key).catch(() => [])).slice(0, 4)) { res = await call(m); if (res.status !== 404) { if (res.ok) geminiPick = m; break; } }
  if (!res.ok) throw Object.assign(new Error('gemini'), { status: res.status });
  const j = await res.json(); return jsonOf((j.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join(''));
}
async function askOpenAI(r) {
  const key = process.env.OPENAI_API_KEY; if (!key) return null;
  const base = (process.env.MF_OPENAI_BASE_URL || 'https://api.openai.com').replace(/\/$/, ''), model = process.env.MF_OPENAI_MODEL || 'gpt-4.1';
  const res = await fetch(`${base}/v1/chat/completions`, { method: 'POST', signal: AbortSignal.timeout(90_000), headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
    body: JSON.stringify({ model, temperature: 0.2, response_format: { type: 'json_schema', json_schema: { name: 'outfit', strict: true, schema: SCHEMA } },
      messages: [{ role: 'system', content: SYSTEM }, { role: 'user', content: [...(r.picture ? [{ type: 'image_url', image_url: { url: `data:${r.picture.mime};base64,${r.picture.data}` } }] : []), { type: 'text', text: userText(r) }] }] }) });
  if (!res.ok) throw Object.assign(new Error('openai'), { status: res.status });
  const j = await res.json(); return jsonOf(j.choices?.[0]?.message?.content);
}
export const ASK = { claude: askClaude, gemini: askGemini, openai: askOpenAI };

export async function dressFrom(r, ask = ASK) {
  const order = r.ai === 'auto' ? ['claude', 'gemini', 'openai'] : [r.ai], tried = [];
  for (const k of order) {
    if (!process.env[KEYS[k]] && ask === ASK) { tried.push(`${READERS[k]}: not connected`); continue; }
    try { const o = await ask[k](r); if (o) { const a = cleanAnswer(o, r.options, READERS[k]); if (Object.keys(a.layers).length || Object.keys(a.colors).length) return a; tried.push(`${READERS[k]}: nothing matched`); continue; } tried.push(`${READERS[k]}: no answer`); }
    catch (e) { tried.push(`${READERS[k]}: ${String(e?.status || e?.name || 'error').slice(0, 40)}`); console.log(`wardrobe: ${k} unavailable (${String(e?.status || e?.name || 'error').slice(0, 40)})`); }
  }
  return { error: 'No AI reader could dress the model (' + tried.join('; ') + ').', tried };
}

async function readBody(req, limit) { let len = 0; const parts = []; for await (const c of req) { len += c.length; if (len > limit) throw new RangeError('too large'); parts.push(c); } return Buffer.concat(parts).toString('utf8'); }
export async function handleWardrobe(req, res, url, { json }) {
  if (url.pathname === '/api/wardrobe/readers' && req.method === 'GET') return json(res, 200, { readers: Object.fromEntries(Object.keys(READERS).map(k => [k, !!process.env[KEYS[k]]])) });
  if (url.pathname !== '/api/wardrobe/dress') return json(res, 404, { error: 'Not found.' });
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  let b; try { b = JSON.parse(await readBody(req, 10 * 1024 * 1024)); } catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: e instanceof RangeError ? 'That photo is too large.' : 'Bad request.' }); }
  const r = cleanRequest(b); if (r.error) return json(res, 400, r);
  console.log(`wardrobe: dress from ${r.picture ? 'photo' : 'words'} (${r.ai})`);   // never the photo or the words
  const a = await dressFrom(r);
  return json(res, a.error ? 502 : 200, a);
}
