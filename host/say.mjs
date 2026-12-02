/* Say and voices (Edgar 2026-11-30: "Yes, add an ElevenLabs voice to Cohen", then "there needs to be a way to create the
   voice and speed it up and slow it down and upload the new voice ... we're not going to ask people to buy our software and
   somebody else's software", and "Can we create our own voice mimic apparatus to go into our software?").
   Everything goes through this server with OUR keys; nobody needs an ElevenLabs (or any) account. Providers sit behind the
   adapter in voice-providers.mjs: 'mf' = our own engine (voice-engine/, Chatterbox-Nano, MIT), 'el' = ElevenLabs.
   GET  /api/say/status?model=KEY[&plan=1]   {ready, voice, voices[], current{voice,speed,pitch}, engines, limits, usage}
   POST /api/say            {text, voice?, speed?, pitch?, model?}  -> audio/mpeg (cached: a line said before is free)
   POST /api/voice/assign   {model, voice, speed, pitch}             the character's voice, saved per model
   POST /api/voice/clone    {name, consent:true, audio_b64, mime, engine:'mf'|'el'}   new voice from a 6-30 s sample
                            or {name, consent:true, extractId, start, end, denoise, engine}   from a video/audio file's talking
   POST /api/voice/extract  raw video or audio file (mp4, mov, webm, m4a…, up to 200 MB)   -> {extractId, seconds, span}
                            (Edgar 2026-11-30: "Will it extract voice from a video to clone it?")
   GET  /api/voice/extract/audio?id=   the extracted sound track, to listen and pick the stretch
   POST /api/voice/design   {description}                            3 ElevenLabs previews from words
   POST /api/voice/design/save {generatedId, name, description}      keep one preview as a voice
   POST /api/voice/remove   {voice}                                  remove a voice made here
   GET  /api/voice/usage                                            lines, characters, clones and cost, today and 30 days */
import { createHash, randomUUID } from 'node:crypto';
import { appendFile, mkdir, readFile, readdir, rename, rm, stat, unlink, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { PROVIDERS, ProviderError, EL_MODEL, extFor } from './voice-providers.mjs';

const DIR = process.env.MF_SAY_DIR || '/data/say';
const VDIR = process.env.MF_VOICE_DIR || join(DIR, 'voices');
export const MAX_CHARS = 240;
// ElevenLabs premade voices work on the free plan through the API. Default: Liam (young American man, articulate).
export const VOICES = { liam: { id: 'TX3LPaxmHKxFdv7VOQHJ', label: 'Liam' }, will: { id: 'bIHbv24MWmeRgasZH58o', label: 'Will' }, chris: { id: 'iP95p4xoKVk53GoZ742B', label: 'Chris' } };
const BUILTIN = { ...Object.fromEntries(Object.entries(VOICES).map(([k, v]) => [k, { key: k, label: v.label, engine: 'el', providerId: v.id, kind: 'premade' }])), ours: { key: 'ours', label: 'ModelForge voice', engine: 'mf', kind: 'premade' } };
const DEFAULT_VOICE = process.env.MF_SAY_VOICE && VOICES[process.env.MF_SAY_VOICE] ? process.env.MF_SAY_VOICE : 'liam';
export const CONSENT = 'I own this voice or have the speaker’s permission to copy it, and it is not a famous or public person’s voice used without permission.';
const N = (k, d) => +process.env[k] > 0 ? +process.env[k] : d;
export const LIMITS = {
  elLinesPerHour: N('MF_VOICE_EL_PER_HOUR', 40),      // new (uncached) ElevenLabs lines per hour, so a stuck button cannot spend the month's credits
  elCharsPerDay: N('MF_VOICE_EL_DAY_CHARS', 20000),   // 10,000 credits a day on Flash v2.5
  mfLinesPerHour: N('MF_VOICE_MF_PER_HOUR', 120),     // our engine: CPU time only
  clonesPerDay: N('MF_VOICE_CLONES_PER_DAY', 10), extractsPerDay: N('MF_VOICE_EXTRACTS_PER_DAY', 30), designsPerDay: N('MF_VOICE_DESIGNS_PER_DAY', 15), maxVoices: N('MF_VOICE_MAX', 40),
  sampleMinBytes: 20 * 1024, sampleMaxBytes: 6 * 1024 * 1024, sampleMinSeconds: 6, sampleMaxSeconds: 30,
};
export const cleanText = t => String(t ?? '').replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim();
export const MAX_MEDIA = 200 * 1024 * 1024;
const EXTRACT_RE = /^x_[0-9a-f]{12}$/, xdir = () => join(VDIR, 'extract');
const MODEL_RE = /^[\w:.\-\/]{1,160}$/, VOICE_RE = /^(liam|will|chris|ours|v_[0-9a-f]{10})$/;

async function body(req, max = 16384) { let n = 0; const c = []; for await (const x of req) { n += x.length; if (n > max) throw new RangeError('too large'); c.push(x); } return JSON.parse(Buffer.concat(c).toString('utf8')); }
async function rawBody(req, max) { let n = 0; const c = []; for await (const x of req) { n += x.length; if (n > max) throw new RangeError('too large'); c.push(Buffer.from(x)); } return Buffer.concat(c); }
async function readJSON(f, d) { try { return JSON.parse(await readFile(f, 'utf8')); } catch (e) { if (e.code !== 'ENOENT') console.error('voice store read:', e.code || e.name); return d; } }
async function writeJSON(f, v) { await mkdir(VDIR, { recursive: true, mode: 0o700 }); const t = join(VDIR, '.' + randomUUID() + '.tmp'); await writeFile(t, JSON.stringify(v)); await rename(t, f); }
let chain = Promise.resolve(); const locked = fn => (chain = chain.then(fn, fn));   // one store write at a time
const vfile = () => join(VDIR, 'voices.json'), afile = () => join(VDIR, 'assign.json'), ufile = () => join(VDIR, 'usage.jsonl');
const loadVoices = async () => (await readJSON(vfile(), { voices: [] })).voices || [];
const loadAssign = async () => await readJSON(afile(), {});

/* usage log: one line per paid or CPU action; caps are counted from it (one shared site login, so caps are for the whole site) */
let usage = null;
async function usageRows() {
  if (!usage) { usage = []; try { const cut = Date.now() - 31 * 86400e3; for (const l of (await readFile(ufile(), 'utf8')).split('\n')) { if (!l) continue; try { const r = JSON.parse(l); if (r.at > cut) usage.push(r); } catch (e) { } } } catch (e) { if (e.code !== 'ENOENT') console.error('voice usage read:', e.code); } }
  const cut = Date.now() - 31 * 86400e3; if (usage.length && usage[0].at < cut) usage = usage.filter(r => r.at > cut);
  return usage;
}
async function logUse(row) { const r = { at: Date.now(), ...row }; (await usageRows()).push(r); try { await mkdir(VDIR, { recursive: true, mode: 0o700 }); await appendFile(ufile(), JSON.stringify(r) + '\n'); } catch (e) { console.error('voice usage write:', e.code); } }
const since = async (ms, pred) => (await usageRows()).filter(r => r.at > Date.now() - ms && pred(r));
export async function usageSummary() {
  const sum = rows => { const o = { lines: 0, cached: 0, elChars: 0, elCredits: 0, mfLines: 0, mfSeconds: 0, mfUsd: 0, clones: 0, designs: 0, extracts: 0 }; for (const r of rows) { if (r.kind === 'line') { o.lines++; if (r.engine === 'el') { o.elChars += r.chars || 0; o.elCredits += r.credits || 0; } else { o.mfLines++; o.mfSeconds += r.genSeconds || 0; o.mfUsd += r.estUsd || 0; } } else if (r.kind === 'clone') o.clones++; else if (r.kind === 'design') o.designs++; else if (r.kind === 'extract') o.extracts++; } o.mfSeconds = +o.mfSeconds.toFixed(1); o.mfUsd = +o.mfUsd.toFixed(4); return o; };
  return { today: sum(await since(86400e3, () => true)), last30Days: sum(await since(30 * 86400e3, () => true)) };
}

async function cleanExtracts() {   // uploaded sound tracks are kept for a day, only so the stretch can be picked
  const cut = Date.now() - 86400e3;
  for (const f of await readdir(xdir()).catch(() => [])) {
    if (/^u_[0-9a-f]{16}$/.test(f)) { const t = await stat(join(xdir(), f)).catch(() => null); if (t && t.mtimeMs < cut) await rm(join(xdir(), f), { recursive: true, force: true }).catch(() => { }); continue; }
    if (!f.endsWith('.json')) continue;
    const m = await readJSON(join(xdir(), f), {}); if ((m.at || 0) < cut) { const id = f.slice(0, -5); await unlink(join(xdir(), id + '.json')).catch(() => { }); await unlink(join(xdir(), id + '.mp3')).catch(() => { }); } }
}
async function allVoices() { return [...Object.values(BUILTIN), ...(await loadVoices()).map(v => ({ ...v, custom: true }))]; }
const pub = v => ({ key: v.key, label: v.label, engine: v.engine, kind: v.kind, custom: !!v.custom, hasSample: !!v.sample, created: v.created || null });
const defaultVoice = () => PROVIDERS.el.ready() || !PROVIDERS.mf.ready() ? DEFAULT_VOICE : 'ours';
const range = (engine) => PROVIDERS[engine]?.speed || [0.7, 1.2];
const clamp = (x, lo, hi, d) => { const n = Number(x); return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : d; };
const sid = s => createHash('sha256').update(s).digest('hex').slice(0, 40);

const INFLIGHT = new Map(), PENDING = Symbol('pending');   // lines being made right now, by cache name
const UP_RE = /^u_[0-9a-f]{16}$/, UP_CHUNK = 4 * 1024 * 1024 + 1024;
async function saveExtract(x, length, type) {
  const id = 'x_' + randomUUID().replace(/-/g, '').slice(0, 12);
  await mkdir(xdir(), { recursive: true, mode: 0o700 }); await writeFile(join(xdir(), id + '.mp3'), Buffer.from(x.audio_b64 || '', 'base64'));
  await writeFile(join(xdir(), id + '.json'), JSON.stringify({ seconds: x.seconds, span: x.span, at: Date.now(), bytes: length, type }));
  await logUse({ kind: 'extract', engine: 'mf', bytes: length, seconds: x.seconds });
  cleanExtracts().catch(() => { });
  return { extractId: id, seconds: x.seconds, span: x.span, audio: '/api/voice/extract/audio?id=' + id, limits: [LIMITS.sampleMinSeconds, LIMITS.sampleMaxSeconds] };
}

export async function handleSay(req, res, url, { json, send, fetchImpl = fetch }) {
  const p = url.pathname, opts = { fetchImpl };
  const fail = e => { if (e instanceof ProviderError) return json(res, e.code === 503 || e.code === 400 || e.code === 402 || e.code === 409 || e.code === 429 ? e.code : 502, { error: e.message }); console.error('voice:', e.name, e.message?.slice(0, 120)); return json(res, 500, { error: 'Something went wrong with the voice.' }); };
  try {
    if (p === '/api/say/status' || p === '/api/voice/status') {
      const model = MODEL_RE.test(url.searchParams.get('model') || '') ? url.searchParams.get('model') : null;
      const voices = await allVoices(), a = model ? (await loadAssign())[model] : null;
      const cur = a && voices.find(v => v.key === a.voice) ? a : { voice: defaultVoice(), speed: 1, pitch: 0 };
      const cv = voices.find(v => v.key === cur.voice);
      const out = { ready: PROVIDERS.el.ready() || PROVIDERS.mf.ready(), voice: cv.label, current: { voice: cur.voice, speed: cur.speed ?? 1, pitch: cur.pitch ?? 0, saved: !!a },
        voices: voices.filter(v => PROVIDERS[v.engine].ready() || v.custom).map(pub), maxChars: MAX_CHARS, model: EL_MODEL, consent: CONSENT,
        engines: Object.fromEntries(Object.values(PROVIDERS).map(x => [x.id, { label: x.label, ready: x.ready(), speed: x.speed, pitch: x.pitch }])),
        limits: { elLinesPerHour: LIMITS.elLinesPerHour, elCharsPerDay: LIMITS.elCharsPerDay, mfLinesPerHour: LIMITS.mfLinesPerHour, clonesPerDay: LIMITS.clonesPerDay, designsPerDay: LIMITS.designsPerDay, sampleSeconds: [LIMITS.sampleMinSeconds, LIMITS.sampleMaxSeconds], sampleMaxBytes: LIMITS.sampleMaxBytes, mediaMaxBytes: MAX_MEDIA, extractsPerDay: LIMITS.extractsPerDay } };
      if (url.searchParams.get('plan') === '1' && PROVIDERS.el.ready()) out.elPlan = await PROVIDERS.el.info(opts).catch(() => ({ known: false }));
      if (url.searchParams.get('usage') === '1') out.usage = await usageSummary();
      return json(res, 200, out);
    }
    if (p === '/api/voice/usage') return json(res, 200, await usageSummary());
    if (p === '/api/voice/extract/audio') {
      const id = url.searchParams.get('id') || ''; if (!EXTRACT_RE.test(id)) return json(res, 400, { error: 'Bad id.' });
      try { const a = await readFile(join(xdir(), id + '.mp3')); return send(res, 200, a, { 'Content-Type': 'audio/mpeg', 'Content-Length': a.length, 'Cache-Control': 'private, max-age=3600' }); }
      catch (e) { return json(res, 404, { error: 'That file has expired. Upload it again.' }); }
    }
    if (p === '/api/voice/wake') {   // the phone opens the voice sheet: start the engine now so the upload does not wait for it
      if (PROVIDERS.mf.ready() && PROVIDERS.mf.wake) PROVIDERS.mf.wake(opts).catch(() => { });
      return json(res, 200, { ok: true });
    }
    if (p === '/api/voice/extract' && url.searchParams.has('up')) {   // the same upload in small parts, each one retried by the phone
      if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
      if (!PROVIDERS.mf.ready()) return json(res, 503, { error: 'Taking a voice out of a file needs our voice engine, which is not switched on yet.' });
      const up = url.searchParams.get('up') || '', part = +url.searchParams.get('part'), parts = +url.searchParams.get('parts');
      const type = String(url.searchParams.get('type') || 'application/octet-stream').toLowerCase();
      if (!UP_RE.test(up) || !Number.isInteger(part) || !Number.isInteger(parts) || parts < 1 || parts > 256 || part < 0 || part >= parts) return json(res, 400, { error: 'That upload part is damaged. Try again.' });
      if (!/^(video|audio)\/[\w.+-]+$/.test(type) && !/^application\/(octet-stream|ogg|mp4)$/.test(type)) return json(res, 415, { error: 'That is not a video or audio file.' });
      const udir = join(xdir(), up), done = join(xdir(), up + '.done.json');
      const prev = await readFile(done, 'utf8').catch(() => null); if (prev) return json(res, 200, JSON.parse(prev));
      let chunk; try { chunk = await rawBody(req, UP_CHUNK); } catch (e) { return json(res, 413, { error: 'That upload part is too big.' }); }
      await mkdir(udir, { recursive: true, mode: 0o700 }); await writeFile(join(udir, String(part)), chunk);
      const have = (await readdir(udir)).filter(n => /^\d+$/.test(n));
      if (have.length < parts) return json(res, 200, { ok: true, part, have: have.length, parts });
      const sizes = []; for (let i = 0; i < parts; i++) sizes.push((await stat(join(udir, String(i)))).size);
      const length = sizes.reduce((a, b) => a + b, 0);
      if (length > MAX_MEDIA) { await rm(udir, { recursive: true, force: true }); return json(res, 413, { error: 'That file is too big (200 MB at most). Trim the video first.' }); }
      if ((await since(86400e3, r => r.kind === 'extract')).length >= LIMITS.extractsPerDay) return json(res, 429, { error: `That is ${LIMITS.extractsPerDay} uploads today. Try again tomorrow.` });
      const stream = (async function* () { for (let i = 0; i < parts; i++) yield await readFile(join(udir, String(i))); })();
      let x; try { x = await PROVIDERS.mf.extract({ body: stream, length, type }, opts); } finally { await rm(udir, { recursive: true, force: true }).catch(() => { }); }
      const out = await saveExtract(x, length, type);
      await writeFile(done, JSON.stringify(out)).catch(() => { });
      return json(res, 200, out);
    }
    if (p === '/api/voice/extract') {
      if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
      if (!PROVIDERS.mf.ready()) return json(res, 503, { error: 'Taking a voice out of a video needs our voice engine, which is not switched on yet.' });
      const type = String(req.headers['content-type'] || '').toLowerCase().split(';')[0], length = +req.headers['content-length'] || 0;
      if (!/^(video|audio)\/[\w.+-]+$/.test(type) && !/^application\/(octet-stream|ogg|mp4)$/.test(type)) return json(res, 415, { error: 'That is not a video or audio file.' });
      if (!length) return json(res, 411, { error: 'The upload needs its size. Try again.' });
      if (length > MAX_MEDIA) return json(res, 413, { error: 'That file is too big (200 MB at most). Trim the video first.' });
      if ((await since(86400e3, r => r.kind === 'extract')).length >= LIMITS.extractsPerDay) return json(res, 429, { error: `That is ${LIMITS.extractsPerDay} uploads today. Try again tomorrow.` });
      let seen = 0; const body = (async function* () { for await (const c of req) { seen += c.length; if (seen > MAX_MEDIA) throw new RangeError('too large'); yield c; } })();
      const x = await PROVIDERS.mf.extract({ body, length, type }, opts);
      return json(res, 200, await saveExtract(x, length, type));
    }
    if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
    if (!/^application\/json/i.test(String(req.headers['content-type'] || ''))) return json(res, 415, { error: 'Use JSON.' });
    let b; try { b = await body(req, p === '/api/voice/clone' ? 9 * 1024 * 1024 : 16384); } catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: p === '/api/voice/clone' ? 'That recording is too big (6 MB at most).' : 'That line is too long or damaged.' }); }

    if (p === '/api/say') {
      const text = cleanText(b.text);
      if (!text) return json(res, 400, { error: 'Type what he should say first.' });
      if (text.length > MAX_CHARS) return json(res, 400, { error: `Keep it under ${MAX_CHARS} characters (this is ${text.length}).` });
      const model = MODEL_RE.test(b.model || '') ? b.model : null, a = model ? (await loadAssign())[model] : null;
      const voices = await allVoices(), want = b.voice || a?.voice || defaultVoice();
      const v = voices.find(x => x.key === want) || voices.find(x => x.key === defaultVoice());
      const P = PROVIDERS[v.engine], [lo, hi] = range(v.engine);
      const speed = +clamp(b.speed ?? a?.speed ?? 1, lo, hi, 1).toFixed(2), pitch = P.pitch ? +clamp(b.pitch ?? a?.pitch ?? 0, -6, 6, 0).toFixed(1) : 0;
      const legacy = v.engine === 'el' && speed === 1;   // same cache name as before voices existed, so lines Cohen already said stay free
      const id = legacy ? sid(v.providerId + '\n' + EL_MODEL + '\n' + text) : sid(JSON.stringify([v.engine, v.providerId || v.sampleSha || 'builtin', v.engine === 'el' ? EL_MODEL : 'nano', speed, pitch, text]));
      const file = join(DIR, id + '.mp3');
      try { const au = await readFile(file); return send(res, 200, au, { 'Content-Type': 'audio/mpeg', 'Content-Length': au.length, 'Cache-Control': 'private, max-age=86400', 'X-MF-Cached': '1', 'X-MF-Voice': v.key, 'X-MF-Speed': String(speed) }); } catch (e) { if (e.code !== 'ENOENT') console.error('say cache:', e.code); }
      const sendAudio = (au, extra = {}) => send(res, 200, au, { 'Content-Type': 'audio/mpeg', 'Content-Length': au.length, 'Cache-Control': 'private, max-age=86400', 'X-MF-Voice': v.key, 'X-MF-Speed': String(speed), ...extra });
      const waitFor = async job => {   // the line keeps being made even if the phone leaves; the phone asks again and picks it up
        const w = Math.min(25, Math.max(0, +b.wait || 0));
        const r = w ? await Promise.race([job.p, new Promise(z => setTimeout(() => z(PENDING), w * 1000))]) : await job.p;
        if (r === PENDING) return json(res, 202, { pending: true, seconds: Math.round((Date.now() - job.at) / 1000) });
        return sendAudio(r.audio, r.meta?.genSeconds ? { 'X-MF-Gen-Seconds': String(r.meta.genSeconds) } : {});
      };
      if (INFLIGHT.has(id)) return await waitFor(INFLIGHT.get(id));
      if (!P.ready()) return json(res, 503, { error: v.engine === 'el' ? 'The voice is not switched on yet: ELEVENLABS_API_KEY is not set on the ModelForge server (Railway).' : 'Our voice engine is not switched on yet (MF_VOICE_ENGINE_URL is not set on the server).' });
      if (v.engine === 'el') {
        if ((await since(3600e3, r => r.kind === 'line' && r.engine === 'el')).length >= LIMITS.elLinesPerHour) return json(res, 429, { error: 'That is a lot of new lines this hour. Wait a bit (lines he said before still play).' });
        const day = (await since(86400e3, r => r.kind === 'line' && r.engine === 'el')).reduce((s, r) => s + (r.chars || 0), 0);
        if (day + text.length > LIMITS.elCharsPerDay) return json(res, 429, { error: 'Today’s ElevenLabs allowance is used up. Lines he said before still play, or switch him to the ModelForge voice.' });
      } else if ((await since(3600e3, r => r.kind === 'line' && r.engine === 'mf')).length >= LIMITS.mfLinesPerHour) return json(res, 429, { error: 'That is a lot of new lines this hour. Wait a bit (lines he said before still play).' });
      let sample = null; if (v.engine === 'mf' && v.sample) { try { sample = await readFile(join(VDIR, v.sample)); } catch (e) { return json(res, 410, { error: 'This voice’s sample is missing. Make the voice again.' }); } }
      const job = { at: Date.now() };
      job.p = (async () => {
        const out = await P.speak({ text, voiceId: v.providerId, sample, speed, pitch }, opts);
        await logUse({ kind: 'line', engine: v.engine, voice: v.key, model, chars: text.length, speed, pitch, ...out.meta });
        try { await mkdir(DIR, { recursive: true, mode: 0o700 }); const t = join(DIR, '.' + randomUUID() + '.tmp'); await writeFile(t, out.audio); await rename(t, file); } catch (e) { console.error('say cache write:', e.code); }
        return out;
      })();
      job.p.catch(() => { }).finally(() => setTimeout(() => INFLIGHT.delete(id), 60e3).unref?.());
      INFLIGHT.set(id, job);
      return await waitFor(job);
    }

    if (p === '/api/voice/assign') {
      if (!MODEL_RE.test(b.model || '')) return json(res, 400, { error: 'Which character? (model missing)' });
      const v = (await allVoices()).find(x => x.key === b.voice); if (!v) return json(res, 404, { error: 'That voice is not here any more.' });
      const [lo, hi] = range(v.engine), rec = { voice: v.key, speed: +clamp(b.speed ?? 1, lo, hi, 1).toFixed(2), pitch: PROVIDERS[v.engine].pitch ? +clamp(b.pitch ?? 0, -6, 6, 0).toFixed(1) : 0, at: Date.now() };
      await locked(async () => { const A = await loadAssign(); A[b.model] = rec; await writeJSON(afile(), A); });
      return json(res, 200, { ok: true, current: { ...rec, saved: true }, voice: v.label });
    }

    if (p === '/api/voice/clone') {
      if (b.consent !== true) return json(res, 400, { error: 'Tick the box to confirm you have the right to use this voice.' });
      const name = cleanText(b.name).slice(0, 40); if (!name) return json(res, 400, { error: 'Give the voice a name.' });
      const eng = b.engine === 'el' ? 'el' : 'mf', P = PROVIDERS[eng];
      if (!P.ready()) return json(res, 503, { error: eng === 'el' ? 'ElevenLabs is not switched on for this server.' : 'Our voice engine is not switched on yet (MF_VOICE_ENGINE_URL is not set on the server).' });
      let mime = String(b.mime || '').toLowerCase().split(';')[0], audio;
      if (b.extractId) {   // a stretch of a video's (or long recording's) sound, cut and optionally cleaned by our engine
        if (!EXTRACT_RE.test(b.extractId)) return json(res, 400, { error: 'Bad upload id.' });
        if (!PROVIDERS.mf.ready()) return json(res, 503, { error: 'Our voice engine is not switched on yet.' });
        let full; try { full = await readFile(join(xdir(), b.extractId + '.mp3')); } catch (e) { return json(res, 404, { error: 'That upload has expired. Upload the file again.' }); }
        const start = clamp(b.start, 0, 36000, 0), end = clamp(b.end, 0, 36000, 0), len = end - start;
        if (len < LIMITS.sampleMinSeconds - 0.05 || len > LIMITS.sampleMaxSeconds + 0.05) return json(res, 400, { error: `Pick ${LIMITS.sampleMinSeconds} to ${LIMITS.sampleMaxSeconds} seconds of talking.` });
        audio = await PROVIDERS.mf.cut({ audio: full, start, end, denoise: !!b.denoise }, opts); mime = 'audio/mpeg';
      } else {
        if (!/^audio\/[\w.+-]+$/.test(mime) && mime !== 'video/webm') return json(res, 400, { error: 'That file is not audio.' });
        try { audio = Buffer.from(String(b.audio_b64 || ''), 'base64'); } catch (e) { audio = Buffer.alloc(0); }
      }
      if (audio.length < LIMITS.sampleMinBytes) return json(res, 400, { error: `That recording is too short. Record ${LIMITS.sampleMinSeconds} to ${LIMITS.sampleMaxSeconds} seconds of clear talking.` });
      if (audio.length > LIMITS.sampleMaxBytes) return json(res, 413, { error: 'That recording is too big (6 MB at most).' });
      if ((await since(86400e3, r => r.kind === 'clone')).length >= LIMITS.clonesPerDay) return json(res, 429, { error: `That is ${LIMITS.clonesPerDay} new voices today. Try again tomorrow.` });
      if ((await loadVoices()).length >= LIMITS.maxVoices) return json(res, 409, { error: `There are already ${LIMITS.maxVoices} voices. Remove one first.` });
      let seconds = null;
      if (PROVIDERS.mf.ready()) { const c = await PROVIDERS.mf.check({ audio }, opts); seconds = c.seconds; }   // measures the real length (and refuses under 6 s)
      const key = 'v_' + randomUUID().replace(/-/g, '').slice(0, 10), sample = 'samples/' + key + extFor(mime);
      let providerId = null; if (eng === 'el') providerId = (await P.clone({ name, audio, mime }, opts)).providerId;
      await mkdir(join(VDIR, 'samples'), { recursive: true, mode: 0o700 }); await writeFile(join(VDIR, sample), audio);
      const v = { key, label: name, engine: eng, kind: 'clone', providerId, sample, ...(b.extractId ? { from: 'file', span: [b.start, b.end], denoise: !!b.denoise } : {}), sampleSha: createHash('sha256').update(audio).digest('hex'), sampleSeconds: seconds, created: new Date().toISOString(), consent: { statement: CONSENT, at: new Date().toISOString() } };
      await locked(async () => { const V = await loadVoices(); V.push(v); await writeJSON(vfile(), { voices: V }); });
      await logUse({ kind: 'clone', engine: eng, voice: key, bytes: audio.length, seconds });
      return json(res, 201, { ok: true, voice: pub({ ...v, custom: true }), seconds });
    }

    if (p === '/api/voice/design') {
      const description = cleanText(b.description).slice(0, 1000);
      if (description.length < 20) return json(res, 400, { error: 'Describe the voice in at least 20 characters (age, accent, tone…).' });
      if (!PROVIDERS.el.ready()) return json(res, 503, { error: 'Describing a voice needs ElevenLabs on the server. Record or upload a sample for our engine instead.' });
      if ((await since(86400e3, r => r.kind === 'design')).length >= LIMITS.designsPerDay) return json(res, 429, { error: `That is ${LIMITS.designsPerDay} voice designs today. Try again tomorrow.` });
      const d = await PROVIDERS.el.design({ description }, opts);
      await logUse({ kind: 'design', engine: 'el', chars: description.length });
      return json(res, 200, d);
    }
    if (p === '/api/voice/design/save') {
      const name = cleanText(b.name).slice(0, 40), description = cleanText(b.description).slice(0, 1000);
      if (!name || !/^[\w-]{4,80}$/.test(b.generatedId || '')) return json(res, 400, { error: 'Pick a preview and give the voice a name.' });
      if ((await loadVoices()).length >= LIMITS.maxVoices) return json(res, 409, { error: `There are already ${LIMITS.maxVoices} voices. Remove one first.` });
      const { providerId } = await PROVIDERS.el.saveDesign({ generatedId: b.generatedId, name, description: description || name }, opts);
      const v = { key: 'v_' + randomUUID().replace(/-/g, '').slice(0, 10), label: name, engine: 'el', kind: 'design', providerId, description, created: new Date().toISOString() };
      await locked(async () => { const V = await loadVoices(); V.push(v); await writeJSON(vfile(), { voices: V }); });
      return json(res, 201, { ok: true, voice: pub({ ...v, custom: true }) });
    }
    if (p === '/api/voice/remove') {
      if (!VOICE_RE.test(b.voice || '') || !b.voice.startsWith('v_')) return json(res, 400, { error: 'Only voices made here can be removed.' });
      const V = await loadVoices(), v = V.find(x => x.key === b.voice); if (!v) return json(res, 404, { error: 'That voice is not here any more.' });
      if (v.engine === 'el' && v.providerId) await PROVIDERS.el.remove({ providerId: v.providerId }, opts).catch(e => console.error('voice remove at ElevenLabs:', e.message));
      await locked(async () => {
        const W = (await loadVoices()).filter(x => x.key !== v.key); await writeJSON(vfile(), { voices: W });
        const A = await loadAssign(); let ch = false; for (const k of Object.keys(A)) if (A[k].voice === v.key) { delete A[k]; ch = true; } if (ch) await writeJSON(afile(), A);
      });
      if (v.sample) await unlink(join(VDIR, v.sample)).catch(() => { });
      return json(res, 200, { ok: true });
    }
    return json(res, 404, { error: 'Not found.' });
  } catch (e) { return fail(e); }
}
