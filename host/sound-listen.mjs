/* Gemini listens to an engine clip (Edgar 2026-11-29: "use our Gemini API integration to do the audio/rhythm listening and
   loop-locking work"). The clip goes to Gemini as audio; Gemini says where the engine is heard cleanly (idle, held revs, blips,
   lift-off crackle, pull-away), where it is spoiled (wind, voices, music), the pulse timing of the exhaust and which stretches
   should loop. The sound maker (public/mf-sound.mjs buildSoundSet, option hints) then locks each loop seam itself on the
   waveform (start and end at the same point of the firing cycle) and crossfades it, so Gemini's timestamps only have to be
   close. Nothing is generated: every piece is still cut from the owner's recording.
   Two ways in, the key never leaves Railway:
     POST /api/sounds/listen         the Sounds page (signed in, X-MF header)
     POST /api/inbox/sound-listen    .github/workflows/sound-listen.yml with its GitHub Actions identity (audience below) */
import { verifyActionsToken } from './issues.mjs';
import { geminiModels } from './release-review.mjs';

export const AUDIENCE = 'modelforge-sound-listen';
const MAX_BYTES = 18 * 1024 * 1024; // Gemini takes inline audio up to 20 MB per request
const MIMES = new Set(['audio/wav', 'audio/x-wav', 'audio/mpeg', 'audio/mp3', 'audio/ogg', 'audio/flac', 'audio/aac', 'audio/mp4', 'video/mp4']);
const KINDS = ['idle', 'steady', 'blip', 'crackle', 'pull_away', 'noise', 'other'];

const SYSTEM = 'You are an automotive sound engineer preparing recorded engine audio for a racing game. You listen to a phone recording of a real car ' +
  'and log, with timestamps in seconds (one decimal place), exactly what the ENGINE is doing. Listen to the exhaust note itself: its pulse rhythm, ' +
  'the lope (uneven pulses from a big cam), pitch and loudness. Ignore and flag anything that is not the engine: wind on the microphone, voices, music, ' +
  'other cars, footsteps, the phone being handled. Only call a stretch clean if the engine is the main thing heard. Never guess at sounds that are not in ' +
  'the clip: if the car never drives off, there is no pull_away. Estimate rpm from the firing rhythm (a four-stroke engine fires cylinders/2 times per turn).';

const SCHEMA_TEXT = `Answer with one JSON object:
{
 "engine_heard": true|false,
 "summary": "two or three plain sentences: what the engine does in this clip and how clean the recording is",
 "idle_rpm_estimate": number|null,
 "pulse": { "firing_interval_ms": number|null, "cycle_ms": number|null, "lope": "how even or lumpy the idle rhythm is" },
 "segments": [ { "start": s, "end": s, "kind": "idle"|"steady"|"blip"|"crackle"|"pull_away"|"noise"|"other", "rpm_estimate": number|null, "clean": true|false, "note": "short" } ],
 "loop_candidates": [ { "start": s, "end": s, "rpm_estimate": number|null, "confidence": 0..1, "why": "short" } ],
 "not_usable": [ { "start": s, "end": s, "why": "short" } ]
}
segments cover the whole clip in order. kind: idle = engine idling on its own; steady = engine held at one higher rpm; blip = a quick throttle stab
from idle and back (start just before the rise, end when it is back at idle); crackle = pops, crackle or burble from the exhaust when the throttle is
released; pull_away = the car driving off under load; noise = engine buried by something else. loop_candidates are stretches of 1.5 to 4 seconds where
the engine rhythm is steady at one speed with no other sound: the best ones to repeat as a seamless loop, best first.`;

const num = (v, lo, hi) => { const n = Number(v); return Number.isFinite(n) && n >= lo && n <= hi ? n : null; };
const span = (o, dur) => { const a = num(o?.start, 0, dur + 1), b = num(o?.end, 0, dur + 1); return a != null && b != null && b > a ? { start: +a.toFixed(2), end: +Math.min(b, dur).toFixed(2) } : null; };
/* Keep only well-formed, in-range answers (Gemini's JSON is checked, never trusted). dur = clip length in seconds. */
export function cleanHints(o, dur, by = 'Gemini', model = '') {
  const segments = (Array.isArray(o?.segments) ? o.segments : []).slice(0, 80).map(s => { const t = span(s, dur); if (!t) return null;
    return { ...t, kind: KINDS.includes(s.kind) ? s.kind : 'other', rpm: num(s.rpm_estimate, 200, 9000), clean: s.clean === true, note: String(s.note || '').slice(0, 160) }; }).filter(Boolean);
  const loops = (Array.isArray(o?.loop_candidates) ? o.loop_candidates : []).slice(0, 12).map(s => { const t = span(s, dur); if (!t || t.end - t.start < 0.8) return null;
    return { ...t, rpm: num(s.rpm_estimate, 200, 9000), confidence: num(s.confidence, 0, 1) ?? 0.5, why: String(s.why || '').slice(0, 160) }; }).filter(Boolean);
  const notUsable = (Array.isArray(o?.not_usable) ? o.not_usable : []).slice(0, 40).map(s => { const t = span(s, dur); return t && { ...t, why: String(s.why || '').slice(0, 160) }; }).filter(Boolean);
  return { by, model, at: new Date().toISOString(), seconds: +dur.toFixed(2), engineHeard: o?.engine_heard !== false, summary: String(o?.summary || '').slice(0, 600),
    idleRpm: num(o?.idle_rpm_estimate, 200, 3000), pulse: { firingMs: num(o?.pulse?.firing_interval_ms, 1, 500), cycleMs: num(o?.pulse?.cycle_ms, 5, 2000), lope: String(o?.pulse?.lope || '').slice(0, 200) },
    segments, loops, notUsable };
}

const jsonOf = t => { const m = String(t || '').match(/\{[\s\S]*\}/); return JSON.parse(m ? m[0] : t); };
const pause = ms => new Promise(r => setTimeout(r, ms));
let pick = null;
/* fetchImpl is swappable for tests. Returns cleanHints(...) or { error }. */
export async function listen({ mime, data, seconds, title = 'engine', cylinders = 8 }, { fetchImpl = fetch } = {}) {
  const key = process.env.GEMINI_API_KEY; if (!key) return { error: 'GEMINI_API_KEY is not set on the server' };
  const base = (process.env.MF_GEMINI_BASE_URL || 'https://generativelanguage.googleapis.com').replace(/\/$/, '');
  const user = `Clip: ${title}. Engine: ${cylinders} cylinders, four-stroke. Clip length: ${seconds.toFixed(1)} s.\n\n${SCHEMA_TEXT}`;
  const call = model => fetchImpl(`${base}/v1beta/models/${encodeURIComponent(model)}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(170_000),
    headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
    body: JSON.stringify({ systemInstruction: { parts: [{ text: SYSTEM }] }, contents: [{ role: 'user', parts: [{ inline_data: { mime_type: mime === 'audio/x-wav' ? 'audio/wav' : mime, data } }, { text: user }] }],
      generationConfig: { responseMimeType: 'application/json', temperature: 0.1 } }) });
  let model = pick || process.env.MF_LISTEN_GEMINI_MODEL || process.env.MF_REVIEW_GEMINI_MODEL || process.env.MF_GEMINI_MODEL || 'gemini-2.5-flash', r = await call(model);
  if (r.status === 404 && !pick) for (const m of (await geminiModels(base, key).catch(() => [])).slice(0, 4)) { r = await call(m); if (r.status !== 404) { model = m; if (r.ok) pick = m; break; } }
  if (r.status === 429 || r.status === 503) { await pause(15_000); r = await call(model); }
  if (!r.ok) { let m = ''; try { const j = await r.json(); m = j?.error?.message || ''; } catch { } return { error: ('Gemini HTTP ' + r.status + (m ? ': ' + m : '')).slice(0, 200) }; }
  const j = await r.json(), t = (j.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join('');
  try { return cleanHints(jsonOf(t), seconds, 'Gemini', model); } catch { return { error: 'Gemini did not answer in the expected form' }; }
}

export function checkRequest(b) {
  const mime = String(b?.mime || '').toLowerCase(), data = String(b?.data || ''), seconds = Number(b?.seconds);
  if (!MIMES.has(mime)) return { error: 'Send WAV, MP3, OGG, FLAC, AAC or MP4 audio.' };
  if (!data || !/^[A-Za-z0-9+/=]+$/.test(data) || data.length * 0.75 > MAX_BYTES) return { error: 'The clip must be base64 and 18 MB or less.' };
  if (!(seconds > 0.5 && seconds <= 300)) return { error: 'Give the clip length in seconds (up to 5 minutes).' };
  const cyl = [1, 2, 3, 4, 5, 6, 8, 10, 12].includes(+b?.cylinders) ? +b.cylinders : 8;
  return { mime, data, seconds, cylinders: cyl, title: String(b?.title || 'engine').replace(/[\r\n]+/g, ' ').slice(0, 100) };
}

async function readBody(req, limit) { let len = 0; const parts = []; for await (const c of req) { len += c.length; if (len <= limit) parts.push(c); } if (len > limit) throw new RangeError('too large'); return Buffer.concat(parts).toString('utf8'); }

/* p = '/api/sounds/listen' (caller already checked sign-in) or '/api/inbox/sound-listen' (checks the Actions token here) */
export async function handleSoundListen(req, res, url, { json, listenImpl = listen, verify = verifyActionsToken }) {
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  if (url.pathname === '/api/inbox/sound-listen') {
    const auth = String(req.headers.authorization || '');
    const ok = auth.startsWith('Bearer ') && await verify(auth.slice(7), { workflow: 'sound-listen.yml', audience: AUDIENCE }).catch(() => null);
    if (!ok) return json(res, 403, { error: 'Forbidden' });
  }
  let b; try { b = JSON.parse(await readBody(req, 26 * 1024 * 1024)); } catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: 'This clip is too large or damaged.' }); }
  const r = checkRequest(b); if (r.error) return json(res, 400, r);
  console.log(`sound listen: ${r.title}, ${r.seconds.toFixed(1)} s ${r.mime}`);
  const out = await listenImpl(r);
  return json(res, out.error ? 502 : 200, out);
}
