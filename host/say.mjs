/* Say (Edgar 2026-11-30: "Can I make him talk? ... Use eleven labs?" and "Yes, add an ElevenLabs voice to Cohen").
   The Workbench Say box sends a short line here; the server asks ElevenLabs text-to-speech for it with the key in the
   Railway variable ELEVENLABS_API_KEY (never sent to the browser, never logged) and keeps the audio, so the same line
   is free the second time. The page plays it and moves his mouth with the sound.
   GET  /api/say/status          {ready, voice, maxChars}
   POST /api/say  {text, voice?}  -> audio/mpeg (cached by voice + model + text) */
import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const DIR = process.env.MF_SAY_DIR || '/data/say';
export const MAX_CHARS = 240;
// ElevenLabs premade voices work on the free plan through the API. Default: Liam (young American man, articulate).
export const VOICES = { liam: { id: 'TX3LPaxmHKxFdv7VOQHJ', label: 'Liam' }, will: { id: 'bIHbv24MWmeRgasZH58o', label: 'Will' }, chris: { id: 'iP95p4xoKVk53GoZ742B', label: 'Chris' } };
const DEFAULT_VOICE = process.env.MF_SAY_VOICE && VOICES[process.env.MF_SAY_VOICE] ? process.env.MF_SAY_VOICE : 'liam';
const MODEL = process.env.MF_SAY_MODEL || 'eleven_flash_v2_5';   // the lowest-cost ElevenLabs model (fits the free plan's monthly credits best)
const PER_HOUR = 40;   // new (uncached) lines per hour, so a stuck button cannot spend the month's credits
let recent = [];
export const cleanText = t => String(t ?? '').replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim();

async function body(req) { let n = 0; const c = []; for await (const x of req) { n += x.length; if (n > 16384) throw new RangeError('too large'); c.push(x); } return JSON.parse(Buffer.concat(c).toString('utf8')); }

export async function handleSay(req, res, url, { json, send, fetchImpl = fetch }) {
  const key = process.env.ELEVENLABS_API_KEY || '';
  if (url.pathname === '/api/say/status') return json(res, 200, { ready: !!key, voice: VOICES[DEFAULT_VOICE].label, voices: Object.entries(VOICES).map(([k, v]) => ({ key: k, label: v.label })), maxChars: MAX_CHARS, model: MODEL });
  if (url.pathname !== '/api/say') return json(res, 404, { error: 'Not found.' });
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  if (!/^application\/json/i.test(String(req.headers['content-type'] || ''))) return json(res, 415, { error: 'Use JSON.' });
  let b; try { b = await body(req); } catch (e) { return json(res, 400, { error: 'That line is too long or damaged.' }); }
  const text = cleanText(b.text);
  if (!text) return json(res, 400, { error: 'Type what he should say first.' });
  if (text.length > MAX_CHARS) return json(res, 400, { error: `Keep it under ${MAX_CHARS} characters (this is ${text.length}).` });
  const vk = VOICES[b.voice] ? b.voice : DEFAULT_VOICE, voice = VOICES[vk];
  const id = createHash('sha256').update(voice.id + '\n' + MODEL + '\n' + text).digest('hex').slice(0, 40), file = join(DIR, id + '.mp3');
  try { const a = await readFile(file); return send(res, 200, a, { 'Content-Type': 'audio/mpeg', 'Content-Length': a.length, 'Cache-Control': 'private, max-age=86400', 'X-MF-Cached': '1' }); } catch (e) { if (e.code !== 'ENOENT') console.error('say cache:', e.code); }
  if (!key) return json(res, 503, { error: 'The voice is not switched on yet: ELEVENLABS_API_KEY is not set on the ModelForge server (Railway).' });
  const now = Date.now(); recent = recent.filter(t => now - t < 3600e3);
  if (recent.length >= PER_HOUR) return json(res, 429, { error: 'That is a lot of new lines this hour. Wait a bit (lines he said before still play).' });
  recent.push(now);
  let r;
  try {
    r = await fetchImpl(`https://api.elevenlabs.io/v1/text-to-speech/${voice.id}?output_format=mp3_44100_64`, { method: 'POST', headers: { 'xi-api-key': key, 'Content-Type': 'application/json', Accept: 'audio/mpeg' },
      body: JSON.stringify({ text, model_id: MODEL, voice_settings: { stability: 0.45, similarity_boost: 0.75 } }), signal: AbortSignal.timeout(30000) });
  } catch (e) { console.error('say: ElevenLabs unreachable', e.name); return json(res, 502, { error: 'Could not reach ElevenLabs. Try again in a moment.' }); }
  if (!r.ok) {
    let detail = ''; try { const j = await r.json(); detail = j?.detail?.status || j?.detail?.code || ''; } catch (e) { }
    console.error('say: ElevenLabs refused', r.status, detail);
    const why = r.status === 401 ? 'ElevenLabs did not accept the API key (it may have been deleted or replaced).' : r.status === 429 ? 'ElevenLabs is busy or the plan’s limit is reached.' : /quota|credits/i.test(detail) ? 'The ElevenLabs plan is out of credits for this month.' : `ElevenLabs could not make the audio (${r.status}).`;
    return json(res, 502, { error: why });
  }
  const audio = Buffer.from(await r.arrayBuffer());
  try { await mkdir(DIR, { recursive: true, mode: 0o700 }); const t = join(DIR, '.' + randomUUID() + '.tmp'); await writeFile(t, audio); await rename(t, file); } catch (e) { console.error('say cache write:', e.code); }
  return send(res, 200, audio, { 'Content-Type': 'audio/mpeg', 'Content-Length': audio.length, 'Cache-Control': 'private, max-age=86400' });
}
