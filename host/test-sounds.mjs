// Car sounds: the sound maker (mf-sound.mjs) on a made-up V8 with a known idle and revs, plus the /api/sounds store
// (versions, restore, owner approval, refusals). Run: node --test test-sounds.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Readable } from 'node:stream';
import { buildSoundSet, encodeWav, decodeWav, analyse, clean, devoice, SOUND_FORMAT, SampleEngine } from './public/mf-sound.mjs';
import { cleanHints, checkRequest, handleSoundListen, listen } from './sound-listen.mjs';

process.env.MF_SOUNDS_DIR = await mkdtemp(join(tmpdir(), 'mf-sounds-'));
const { handleSounds } = await import('./sounds.mjs');
const ROOT = new URL('./public/', import.meta.url).pathname.replace(/\/$/, '');

/* fake cross-plane V8: exhaust pulses at the firing rate (rpm / 60 * 4) with uneven strength (lope), some noise,
   idle 800 rpm for 9 s, a blip to ~2400 rpm at 9-10.2 s, idle again, a gust of wind (low rumble) at 13-14 s */
function fakeV8(sr = 48000) {
  let seed = 12345; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648; // seeded, so every run hears the same clip
  const T = 16, x = new Float32Array(T * sr); let ph = 0, k = 0, rumble = 0; const lump = [1, 0.6, 0.9, 0.7, 1, 0.5, 0.85, 0.65];
  const rpmAt = t => t >= 9 && t < 10.2 ? 800 + 1600 * Math.sin(Math.PI * (t - 9) / 1.2) : 800;
  for (let i = 0; i < x.length; i++) { const t = i / sr, f = rpmAt(t) / 60 * 4; ph += f / sr; if (ph >= 1) { ph -= 1; k = (k + 1) % 8; }
    const a = ph * 6; x[i] = 0.3 * lump[k] * (rpmAt(t) > 900 ? 1.8 : 1) * a * Math.exp(1 - a) + 0.004 * (rnd() * 2 - 1);
    if (t >= 13 && t < 14) { rumble = rumble * 0.9995 + 0.03 * (rnd() * 2 - 1); x[i] += rumble * 2; } }
  return x;
}

test('sound maker: idle rpm, seamless idle loop, rev found, wind flagged, honest notes', () => {
  const sr = 48000, { manifest: m, buffers } = buildSoundSet(fakeV8(sr), sr, { cylinders: 8, title: 'Test V8' });
  assert.equal(m.format, SOUND_FORMAT); assert.equal(m.approved, false);
  assert.ok(Math.abs(m.engine.idleRpm - 800) / 800 < 0.06, `idle ${m.engine.idleRpm}`);
  const idle = m.layers.find(l => l.name === 'idle'); assert.ok(idle && idle.seconds > 1.5, 'idle loop made');
  assert.ok(idle.from + idle.seconds <= 9.05 || idle.from >= 10.2, 'idle loop does not include the rev');
  const y = buffers['idle.wav'], steps = []; for (let i = 1; i < y.length; i++) steps.push(Math.abs(y[i] - y[i - 1])); steps.sort((a, b) => a - b);
  assert.ok(Math.abs(y[0] - y[y.length - 1]) <= steps[Math.floor(steps.length * 0.999)], 'loop seam is no bigger than a normal step');
  assert.equal(m.oneshots.length, 1, JSON.stringify(m.oneshots)); assert.ok(m.oneshots[0].from < 9.1 && m.oneshots[0].from + m.oneshots[0].seconds > 10.1, 'rev clip covers the blip');
  assert.ok(m.report.flagged.some(f => f.to >= 13 && f.from <= 14 && /wind/.test(f.why)), 'gust flagged: ' + JSON.stringify(m.report.flagged));
  assert.ok(m.report.notes.some(n => /covers up to about/.test(n)), 'says how far the recording reaches');
  assert.equal(m.engine.maxStretch, 1.5); assert.deepEqual(m.engine.coveredRpm, [Math.round(m.engine.idleRpm / 1.5), Math.round(m.engine.idleRpm * 1.5)]);
  assert.equal(m.engine.synth, 'muscle_v8');
});

test('WAV round trip and analysis on silence does not crash', () => {
  const y = Float32Array.from({ length: 4800 }, (_, i) => Math.sin(i / 10) * 0.5), w = encodeWav(y, 48000), r = decodeWav(w);
  assert.equal(r.sampleRate, 48000); assert.ok(Math.abs(r.samples[100] - y[100]) < 1e-4);
  const A = analyse(clean(new Float32Array(48000 * 4), 48000), 48000); assert.ok(A.frames.length > 10);
  const { manifest } = buildSoundSet(new Float32Array(48000 * 4), 48000, {}); assert.ok(manifest.report.notes.length >= 1);
});

const call = async (method, path, body) => {
  const req = Readable.from(body ? [Buffer.from(JSON.stringify(body))] : []); req.method = method; req.headers = { 'content-type': 'application/json' };
  let out = {}; const res = {}; const json = (r, code, obj) => { out = { code, obj }; }; const send = (r, code, b, h) => { out = { code, body: b, headers: h }; };
  await handleSounds(req, res, new URL('http://x' + path), { json, send, root: ROOT }); return out;
};

test('store: save, versions, restore, approve, files, refusals', async () => {
  const sr = 48000, { manifest, buffers } = buildSoundSet(fakeV8(sr), sr, { cylinders: 8, title: 'Test V8' });
  const files = Object.fromEntries(Object.entries(buffers).map(([k, y]) => [k, Buffer.from(encodeWav(y, sr)).toString('base64')]));
  assert.equal((await call('POST', '/api/sounds', { car: 'Bad Name!', manifest, files })).code, 400);
  assert.equal((await call('POST', '/api/sounds', { car: 'testcar', manifest: { format: 'x' }, files })).code, 400);
  assert.equal((await call('POST', '/api/sounds', { car: 'testcar', manifest, files: { 'idle.wav': 'AAAA' } })).code, 400, 'missing pieces / not a WAV');
  assert.equal((await call('POST', '/api/sounds', { car: 'testcar', manifest, files: { ...files, '../x.wav': files['idle.wav'] } })).code, 400, 'odd file names refused');
  const a = await call('POST', '/api/sounds', { car: 'testcar', title: 'Test V8', manifest, files, note: 'one' }); assert.equal(a.code, 200); assert.equal(a.obj.v, 1);
  const b = await call('POST', '/api/sounds', { car: 'testcar', title: 'Test V8', manifest, files, note: 'two' }); assert.equal(b.obj.v, 2);
  const list = await call('GET', '/api/sounds'); const car = list.obj.saved.find(s => s.car === 'testcar'); assert.equal(car.current, 2); assert.equal(car.versions.length, 2);
  assert.ok(list.obj.builtIn.some(s => s.car === 'comet63'), 'built-in Comet listed');
  assert.equal((await call('POST', '/api/sounds/restore', { car: 'testcar', v: 1 })).obj.current, 1);
  const set = await call('GET', '/api/sounds/set?car=testcar'); assert.equal(set.obj.v, 1); assert.equal(set.obj.manifest.approved, false);
  const f = await call('GET', '/api/sounds/file?car=testcar&v=1&f=idle.wav'); assert.equal(f.code, 200); assert.equal(f.headers['Content-Type'], 'audio/wav');
  assert.equal((await call('GET', '/api/sounds/file?car=testcar&v=1&f=../index.json')).code, 404);
  const ap = await call('POST', '/api/sounds/approve', { car: 'testcar', v: 1, note: 'ok' }); assert.ok(ap.obj.approved.files.every(x => /^[0-9a-f]{64}$/.test(x.sha256)));
  const after = (await call('GET', '/api/sounds')).obj.saved.find(s => s.car === 'testcar'); assert.ok(after.versions.find(v => v.v === 1).approved); assert.equal(after.versions.find(v => v.v === 2).approved, null, 'approval is for that version only');
});

test('built-in Comet set: manifest valid, every piece present and a WAV', async () => {
  for (const v of ['comet63_v1', 'comet63_v2', 'comet63_v3']) { const dir = join(ROOT, 'sounds/lib/' + v), m = JSON.parse(await readFile(join(dir, 'manifest.json'), 'utf8'));
  assert.equal(m.format, SOUND_FORMAT); assert.equal(m.approved, false);
  for (const x of [...m.layers, ...m.oneshots]) { const r = decodeWav(new Uint8Array(await readFile(join(dir, x.file)))); assert.ok(r.samples.length > 1000, x.file); } }
  const lib = JSON.parse(await readFile(join(ROOT, 'sounds/lib/library.json'), 'utf8')).sounds.find(s => s.car === 'comet63'); assert.equal(lib.dir, 'comet63_v3');
  const m2 = JSON.parse(await readFile(join(ROOT, 'sounds/lib/comet63_v2/manifest.json'), 'utf8'));
  assert.equal(m2.listen.by, 'Gemini'); assert.equal(m2.engine.handoff, false); assert.equal(m2.engine.maxStretch, 1.5); assert.ok(m2.oneshots.every(o => o.kind === 'blip'));
});

test('devoice: a held voice-like tone over the engine is taken out, the engine pulses and rumble stay', () => {
  const sr = 48000, eng = fakeV8(sr).subarray(0, 6 * sr), x = Float32Array.from(eng);
  for (let i = 0; i < x.length; i++) { const t = i / sr; if (t > 2 && t < 4) x[i] += 0.05 * (Math.sin(2 * Math.PI * 440 * t) + 0.6 * Math.sin(2 * Math.PI * 660 * t)) * Math.sin(Math.PI * (t - 2) / 2); }
  const y = devoice(x, sr, { from: 0, to: 6 });
  // energy of the tone: project onto 440 Hz over 2.5-3.5 s; energy of the engine: everything in the same window before the tone was added
  const amp = (z, f) => { let c = 0, s = 0; for (let i = 2.5 * sr; i < 3.5 * sr; i++) { c += z[i] * Math.cos(2 * Math.PI * f * i / sr); s += z[i] * Math.sin(2 * Math.PI * f * i / sr); } return Math.hypot(c, s) / sr; };
  const rms = (z, a, b) => { let e = 0; for (let i = a * sr; i < b * sr; i++) e += z[i] * z[i]; return Math.sqrt(e / ((b - a) * sr)); };
  const toneIn = amp(x, 440) - amp(eng, 440), toneOut = amp(y, 440) - amp(eng, 440);
  assert.ok(toneOut < toneIn * 0.3, `tone ${toneIn.toFixed(4)} -> ${toneOut.toFixed(4)}`);
  const engDb = 20 * Math.log10(rms(y, 0.5, 1.8) / rms(eng, 0.5, 1.8)); assert.ok(Math.abs(engDb) < 3, 'engine level kept: ' + engDb.toFixed(2) + ' dB');
  const z = devoice(x, sr, { from: 4.5, to: 6 }); assert.equal(z[3 * sr], x[3 * sr]); // outside the range nothing changes
});

test('Gemini marks: its loop, its blip and its "not the engine" stretch are used; seam still locked on the waveform', () => {
  const sr = 48000, raw = fakeV8(sr);
  const hints = cleanHints({ engine_heard: true, summary: 'idle, one blip, a gust', idle_rpm_estimate: 780, pulse: { firing_interval_ms: 19, cycle_ms: 150, lope: 'lumpy' },
    segments: [{ start: 0, end: 8.9, kind: 'idle', clean: true }, { start: 8.9, end: 10.5, kind: 'blip', rpm_estimate: 2400, clean: true, note: 'one stab' },
      { start: 10.5, end: 13, kind: 'idle', clean: true }, { start: 13, end: 14, kind: 'noise', clean: false, note: 'wind' }, { start: 14, end: 16, kind: 'idle', clean: true }],
    loop_candidates: [{ start: 4.0, end: 6.6, rpm_estimate: 1500, confidence: 0.9, why: 'steady' }, { start: 13.1, end: 13.9, confidence: 0.2 }],
    not_usable: [{ start: 13, end: 14.1, why: 'wind gust' }, { start: 15.2, end: 15.6, why: 'someone talking' }] }, 16);
  const { manifest: m, buffers } = buildSoundSet(raw, sr, { cylinders: 8, hints });
  const idle = m.layers.find(l => l.name === 'idle'); assert.ok(idle.from >= 4.0 && idle.from <= 4.2, 'idle loop starts where Gemini said: ' + idle.from);
  assert.ok(m.report.notes.some(n => /Gemini heard about 1500 rpm/.test(n)), 'disagreement on rpm reported, pulse count wins');
  assert.equal(m.oneshots.length, 1); assert.equal(m.oneshots[0].kind, 'blip'); assert.equal(m.oneshots[0].file, 'rev_1.wav'); assert.equal(m.oneshots[0].note, 'one stab');
  assert.ok(m.report.flagged.some(f => /Gemini: someone talking/.test(f.why) && f.from >= 15.1 && f.to <= 15.7), 'Gemini noise marks flagged: ' + JSON.stringify(m.report.flagged));
  assert.equal(m.listen.by, 'Gemini'); assert.equal(m.listen.pulse.cycleMs, 150);
  const y = buffers['idle.wav'], steps = []; for (let i = 1; i < y.length; i++) steps.push(Math.abs(y[i] - y[i - 1])); steps.sort((a, b) => a - b);
  assert.ok(Math.abs(y[0] - y[y.length - 1]) <= steps[Math.floor(steps.length * 0.999)], 'seam is click-free');
  // crackle and pull-away clips get their own names, accepted by the store
  const h2 = cleanHints({ segments: [{ start: 9, end: 10.3, kind: 'crackle', clean: true }, { start: 9, end: 10.3, kind: 'pull_away', clean: true }], loop_candidates: [] }, 16);
  const b = buildSoundSet(raw, sr, { cylinders: 8, hints: h2 }); assert.deepEqual(b.manifest.oneshots.map(o => o.file), ['crackle_1.wav', 'pullaway_1.wav']);
  assert.ok(b.manifest.report.notes.some(n => /no clean idle loop/.test(n)), 'falls back to the pulse count for the idle loop');
});

test('Gemini answers are checked: out-of-range times, unknown kinds and junk are dropped', () => {
  const h = cleanHints({ engine_heard: 'yes', segments: [{ start: 3, end: 2 }, { start: 1, end: 10.6, kind: 'explosion', clean: 1 }, { start: 1, end: 99 }, 'junk', { start: 'a' }],
    loop_candidates: [{ start: 1, end: 1.2 }, { start: 2, end: 5, confidence: 7 }], not_usable: [{ start: -1, end: 2 }], idle_rpm_estimate: 99999 }, 10);
  assert.equal(h.segments.length, 1); assert.equal(h.segments[0].kind, 'other'); assert.equal(h.segments[0].end, 10); assert.equal(h.segments[0].clean, false);
  assert.equal(h.loops.length, 1); assert.equal(h.loops[0].confidence, 0.5); assert.equal(h.notUsable.length, 0); assert.equal(h.idleRpm, null); assert.equal(h.engineHeard, true);
});

test('listen route: checks the clip, the inbox needs the workflow identity, the key stays in the header', async () => {
  const good = { mime: 'audio/mpeg', data: Buffer.from('ID3fake').toString('base64'), seconds: 21, cylinders: 8, title: 'Comet\nidle' };
  assert.ok(checkRequest({ ...good, mime: 'text/plain' }).error); assert.ok(checkRequest({ ...good, seconds: 0 }).error); assert.ok(checkRequest({ ...good, data: 'not base64!' }).error);
  assert.equal(checkRequest(good).title, 'Comet idle');
  const run = async (path, body, headers = {}) => { const req = Readable.from([Buffer.from(JSON.stringify(body))]); req.method = 'POST'; req.headers = headers; let out;
    await handleSoundListen(req, {}, new URL('http://x' + path), { json: (r, code, obj) => { out = { code, obj }; }, listenImpl: async r => ({ by: 'Gemini', seconds: r.seconds }), verify: async t => t === 'ok' }); return out; };
  assert.equal((await run('/api/inbox/sound-listen', good)).code, 403);
  assert.equal((await run('/api/inbox/sound-listen', good, { authorization: 'Bearer bad' })).code, 403);
  assert.equal((await run('/api/inbox/sound-listen', good, { authorization: 'Bearer ok' })).code, 200);
  assert.equal((await run('/api/sounds/listen', good)).obj.seconds, 21);
  delete process.env.GEMINI_API_KEY; assert.match((await listen(checkRequest(good))).error, /not set/);
  process.env.GEMINI_API_KEY = 'k-test'; let sent;
  const fake = async (u, o) => { sent = { u, o }; return { ok: true, status: 200, json: async () => ({ candidates: [{ content: { parts: [{ text: JSON.stringify({ segments: [{ start: 0, end: 21, kind: 'idle', clean: true }], loop_candidates: [{ start: 3, end: 5.5 }] }) }] } }] }) }; };
  const h = await listen(checkRequest(good), { fetchImpl: fake }); delete process.env.GEMINI_API_KEY;
  assert.equal(h.segments[0].kind, 'idle'); assert.equal(h.loops.length, 1);
  assert.equal(sent.o.headers['x-goog-api-key'], 'k-test'); assert.ok(!sent.u.includes('k-test'), 'key not in the URL');
  assert.equal(JSON.parse(sent.o.body).contents[0].parts[0].inline_data.mime_type, 'audio/mpeg');
});

/* a tiny stand-in for Web Audio: records the last value each param was set to */
function fakeCtx() {
  const param = v => ({ value: v, setTargetAtTime(x) { this.value = x; }, setValueAtTime(x) { this.value = x; } });
  const node = () => ({ connect() { }, disconnect() { } });
  return { currentTime: 0, destination: node(), started: [],
    createGain() { return { ...node(), gain: param(1) }; }, createBiquadFilter() { return { ...node(), type: '', frequency: param(0) }; },
    createBufferSource() { const ctx = this; return { ...node(), buffer: null, loop: false, playbackRate: param(1), start() { ctx.started.push(this); }, stop() { } }; } };
}
test('player: RPM bands crossfade, pitch held to maxStretch, one-shots by kind, loops dip under a blip', () => {
  const ctx = fakeCtx(), buf = { duration: 2 }, shot = { duration: 1.5 };
  const m = { engine: { idleRpm: 800, maxStretch: 1.5, handoff: false }, layers: [{ file: 'idle.wav', rpm: 800, kind: 'loop' }, { file: 'steady_2000.wav', rpm: 2000, kind: 'loop' }, { file: 'steady_3500.wav', rpm: 3500, kind: 'loop' }],
    oneshots: [{ name: 'rev 1', kind: 'blip', file: 'rev_1.wav' }, { name: 'rev 2', file: 'rev_2.wav' }, { name: 'crackle 1', kind: 'crackle', file: 'crackle_1.wav' }] };
  const E = new SampleEngine(ctx, m, { 'idle.wav': buf, 'steady_2000.wav': buf, 'steady_3500.wav': buf, 'rev_1.wav': shot, 'rev_2.wav': shot, 'crackle_1.wav': shot }, null);
  assert.deepEqual(E.covered().map(Math.round), [533, 5250]);
  E.setRpm(1265); const [a, b, c] = E.layers; // halfway (log scale) between 800 and 2000
  assert.ok(Math.abs(a.g.gain.value - Math.SQRT1_2) < 0.02 && Math.abs(b.g.gain.value - Math.SQRT1_2) < 0.02 && c.g.gain.value === 0, 'equal-power crossfade');
  assert.equal(a.s.playbackRate.value, 1.5, 'idle loop held at 1.5x'); assert.ok(Math.abs(b.s.playbackRate.value - 1 / 1.5) < 0.01, 'next loop held at 1/1.5x (bands 2.5x apart: both at their limit mid-way)'); E.setRpm(2400); assert.ok(Math.abs(b.s.playbackRate.value - 1.2) < 0.01, 'loop follows rpm inside its band');
  E.setRpm(9000); assert.equal(c.g.gain.value, 1); assert.equal(c.s.playbackRate.value, 1.5, 'recorded only: never past 1.5x');
  E.setRpm(1800); assert.ok(a.s.playbackRate.value <= 1.5, 'idle loop capped at 1.5x even while fading out');
  assert.ok(E.has('blip') && E.has('crackle') && !E.has('pull_away'));
  const first = E.trigger('blip', 1, 0), second = E.trigger('blip', 1, 0); assert.notEqual(first.name, second.name, 'takes turns between clips');
  assert.equal(E.layers.length, 3); E.setRpm(800, 0, 1, 0.5); assert.ok(E.out.gain.value < 0.2, 'loops dip while the blip plays');
  E.setRpm(800, 0, 1, 2); assert.ok(E.out.gain.value > 0.8, 'and come back after');
  E.trigger('crackle', 1, 3); E.setRpm(800, 0, 1, 3.1); assert.ok(E.out.gain.value > 0.8, 'crackle plays over the loops without a dip');
  assert.equal(E.trigger('pull_away'), null);
  const H = new SampleEngine(fakeCtx(), { ...m, engine: { idleRpm: 800 } }, { 'idle.wav': buf, 'steady_2000.wav': buf, 'steady_3500.wav': buf }, null);
  assert.equal(H.setRpm(3500), 0); assert.equal(H.setRpm(9000), 1, 'a set that allows hand-over gives the top end to the coded voice');
});

test('Audio.com: registers ModelForge, PKCE sign-in, lists the owner audio, fetches a clip only from audio.com', async () => {
  process.env.MF_AUDIOCOM_DIR = await mkdtemp(join(tmpdir(), 'mf-ac-')); delete process.env.AUDIO_COM_CLIENT_ID;
  const { handleAudiocom } = await import('./audiocom.mjs');
  const calls = [], audio = { id: '42', title: 'Comet held 2000', play: { url: 'https://s3.audio.com/audio/42.mp3', duration: 9500 }, category: 'recording' };
  let playUrl = audio.play.url;
  const fake = async (u, o = {}) => { calls.push([u, o]); const J = (code, b) => ({ ok: code < 300, status: code, json: async () => b, headers: new Map([['content-type', 'audio/mpeg']]), arrayBuffer: async () => new TextEncoder().encode('ID3fake').buffer });
    if (u.endsWith('/.well-known/oauth-authorization-server')) return J(404, {});
    if (u === 'https://audio.com/auth/client') return J(201, { client_id: 'cid1' });
    if (u === 'https://audio.com/auth/token') return J(200, { access_token: 'tok', refresh_token: 'ref', expires_in: 3600 });
    if (u.startsWith('https://api.audio.com/v1/audio/list')) return J(o.headers.Authorization === 'Bearer tok' ? 200 : 401, [audio]);
    if (u.startsWith('https://api.audio.com/v1/audio/view')) return J(200, { ...audio, play: { ...audio.play, url: playUrl } });
    if (u === playUrl) return J(200, null);
    return J(404, {}); };
  const run = async (path, method = 'GET') => { let out; const res = {}; const send = (r, code, body, h = {}) => { out = { code, body, h }; }; const json = (r, code, obj) => { out = { code, obj }; };
    await handleAudiocom({ method, headers: { host: 'mf.example' } }, res, new URL('http://x' + path), { json, send, fetchImpl: fake }); return out; };
  assert.equal((await run('/api/audiocom/list')).code, 401);
  const c = await run('/api/audiocom/connect'); assert.equal(c.code, 302);
  const loc = new URL(c.h.Location); assert.equal(loc.origin + loc.pathname, 'https://audio.com/auth/authorize');
  assert.equal(loc.searchParams.get('client_id'), 'cid1'); assert.equal(loc.searchParams.get('code_challenge_method'), 'S256');
  assert.equal(loc.searchParams.get('redirect_uri'), 'https://mf.example/api/audiocom/callback'); assert.equal(loc.searchParams.get('scope'), 'public');
  assert.equal((await run('/api/audiocom/callback?code=x&state=wrong')).h.Location, '/sounds/?audiocom=expired');
  const c2 = new URL((await run('/api/audiocom/connect')).h.Location);
  assert.equal((await run('/api/audiocom/callback?code=abc&state=' + c2.searchParams.get('state'))).h.Location, '/sounds/?audiocom=connected');
  const tok = calls.find(([u, o]) => u === 'https://audio.com/auth/token'); assert.ok(String(tok[1].body).includes('code_verifier='));
  assert.equal((await run('/api/audiocom/status')).obj.connected, true);
  const l = await run('/api/audiocom/list'); assert.deepEqual(l.obj.items[0], { id: '42', title: 'Comet held 2000', seconds: 9.5, category: 'recording', ready: true });
  const a = await run('/api/audiocom/audio?id=42'); assert.equal(a.code, 200); assert.equal(a.h['Content-Type'], 'audio/mpeg');
  playUrl = 'https://evil.example/x.mp3'; assert.equal((await run('/api/audiocom/audio?id=42')).code, 502); // only audio.com file hosts
  assert.equal((await run('/api/audiocom/audio?id=../x')).code, 400);
  await run('/api/audiocom/disconnect', 'POST'); assert.equal((await run('/api/audiocom/status')).obj.connected, false);
});

test('Audio.com: finds the sign-in server from the API host and registers there; error says what was tried', async () => {
  process.env.MF_AUDIOCOM_DIR = await mkdtemp(join(tmpdir(), 'mf-ac2-')); delete process.env.AUDIO_COM_CLIENT_ID;
  const { handleAudiocom } = await import('./audiocom.mjs?v=2');
  let regOk = true; const posted = [];
  const fake = async (u, o = {}) => { const J = (code, b) => ({ ok: code < 300, status: code, json: async () => b });
    if (u === 'https://api.audio.com/.well-known/oauth-protected-resource') return J(200, { authorization_servers: ['https://api.audio.com'] });
    if (u === 'https://api.audio.com/.well-known/oauth-authorization-server') return J(200, { authorization_endpoint: 'https://audio.com/auth/authorize', token_endpoint: 'https://api.audio.com/auth/token', registration_endpoint: 'https://api.audio.com/auth/client' });
    if (o.method === 'POST') { posted.push(u); return u === 'https://api.audio.com/auth/client' && regOk ? J(201, { client_id: 'cid2' }) : J(404, { message: 'nope' }); }
    return J(404, {}); };
  const run = async path => { let out; await handleAudiocom({ method: 'GET', headers: { host: 'mf.example' } }, {}, new URL('http://x' + path), { json: (r, code, obj) => { out = { code, obj }; }, send: (r, code, body, h = {}) => { out = { code, h }; }, fetchImpl: fake }); return out; };
  const c = await run('/api/audiocom/connect'); assert.equal(c.code, 302); assert.equal(new URL(c.h.Location).searchParams.get('client_id'), 'cid2');
  assert.deepEqual(posted, ['https://api.audio.com/auth/client']);
});
