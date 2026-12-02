// Voices (Edgar 2026-11-30): our own engine and ElevenLabs behind one adapter, per-character voice + speed, cloning from a
// sample with a consent box, voice design, caps and the usage log. Fake providers only (no paid calls, no real keys).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

process.env.MF_SAY_DIR = await mkdtemp(join(tmpdir(), 'mf-voice-'));
process.env.MF_VOICE_CLONES_PER_DAY = '3';
const { handleSay, LIMITS } = await import('./say.mjs');

function call(method, path, body, fetchImpl) {
  const url = new URL('http://x' + path); let code = 0, out = null, headers = {};
  const req = (async function* () { if (body) yield Buffer.from(JSON.stringify(body)); })(); req.method = method; req.headers = { 'content-type': 'application/json' };
  const json = (r, c, o) => { code = c; out = o; }, send = (r, c, b, h) => { code = c; out = b; headers = h; };
  return handleSay(req, {}, url, { json, send, ...(fetchImpl ? { fetchImpl } : {}) }).then(() => ({ code, out, headers }));
}
const G = p => call('GET', p), P = (p, b, f) => call('POST', p, b, f);
const mp3 = () => new Response(Buffer.from('ID3fake'), { status: 200, headers: { 'Content-Type': 'audio/mpeg', 'X-MF-Gen-Seconds': '3.2', 'X-MF-Audio-Seconds': '3.0' } });
const SAMPLE = Buffer.alloc(40 * 1024, 7).toString('base64');

test('engines off: nothing is ready and the reason is plain', async () => {
  delete process.env.ELEVENLABS_API_KEY; delete process.env.MF_VOICE_ENGINE_URL; delete process.env.MF_VOICE_ENGINE_KEY;
  let r = await G('/api/say/status?model=cohen_talk_v1'); assert.equal(r.out.ready, false); assert.equal(r.out.voices.length, 0);
  r = await P('/api/say', { text: 'Hi', voice: 'ours' }); assert.equal(r.code, 503); assert.match(r.out.error, /MF_VOICE_ENGINE_URL/);
});

test('ElevenLabs path: speed goes to voice_settings.speed (0.7-1.2), cached per speed, old cache names kept at 1×', async () => {
  process.env.ELEVENLABS_API_KEY = 'el-test-key';
  const seen = []; const f = async (u, o) => { seen.push({ u, o }); return mp3(); };
  let r = await P('/api/say', { text: 'Speed test', model: 'cohen_talk_v1' }, f); assert.equal(r.code, 200); assert.equal(JSON.parse(seen[0].o.body).voice_settings.speed, undefined, '1× sends no speed (same request as before)');
  r = await P('/api/say', { text: 'Speed test', model: 'cohen_talk_v1', speed: 1.5 }, f); assert.equal(r.code, 200); assert.equal(JSON.parse(seen[1].o.body).voice_settings.speed, 1.2, 'clamped to the documented range');
  r = await P('/api/say', { text: 'Speed test', model: 'cohen_talk_v1', speed: 0.8 }, f); assert.equal(JSON.parse(seen[2].o.body).voice_settings.speed, 0.8);
  r = await P('/api/say', { text: 'Speed test', model: 'cohen_talk_v1', speed: 0.8 }, f); assert.equal(seen.length, 3); assert.equal(r.headers['X-MF-Cached'], '1');
  assert.ok(!JSON.stringify(r.headers).includes('el-test-key'));
});

test('our engine: clone needs the consent box, a real-length sample, and then speaks with speed and pitch', async () => {
  process.env.MF_VOICE_ENGINE_URL = 'http://engine.internal:8080/'; process.env.MF_VOICE_ENGINE_KEY = 'eng-test-key';
  const seen = []; const f = async (u, o) => { const b = JSON.parse(o.body); seen.push({ u, b, auth: o.headers.Authorization });
    if (u.endsWith('/check')) return new Response(JSON.stringify(Buffer.from(b.ref_b64, 'base64').length > 50000 ? { ok: true, seconds: 12.5 } : { error: 'The voice sample is 2.0 seconds; it needs at least 6 seconds of speech.' }), { status: Buffer.from(b.ref_b64, 'base64').length > 50000 ? 200 : 400 });
    return mp3(); };
  let r = await G('/api/say/status'); assert.equal(r.out.engines.mf.ready, true); assert.ok(r.out.voices.some(v => v.key === 'ours')); assert.match(r.out.consent, /permission/);
  r = await P('/api/voice/clone', { name: 'Test', audio_b64: SAMPLE, mime: 'audio/webm' }, f); assert.equal(r.code, 400); assert.match(r.out.error, /Tick the box/);
  r = await P('/api/voice/clone', { name: 'Test', consent: true, audio_b64: 'AAAA', mime: 'audio/webm' }, f); assert.equal(r.code, 400); assert.match(r.out.error, /too short/);
  r = await P('/api/voice/clone', { name: 'Test', consent: true, audio_b64: SAMPLE, mime: 'text/html' }, f); assert.equal(r.code, 400);
  r = await P('/api/voice/clone', { name: 'Short', consent: true, audio_b64: SAMPLE, mime: 'audio/webm' }, f); assert.equal(r.code, 400); assert.match(r.out.error, /6 seconds/, 'the engine measures the length');
  const big = Buffer.alloc(60 * 1024, 3).toString('base64');
  r = await P('/api/voice/clone', { name: 'Kid voice', consent: true, audio_b64: big, mime: 'audio/webm;codecs=opus' }, f); assert.equal(r.code, 201); assert.equal(r.out.voice.engine, 'mf'); assert.equal(r.out.seconds, 12.5);
  const key = r.out.voice.key; assert.match(key, /^v_[0-9a-f]{10}$/);
  r = await P('/api/voice/assign', { model: 'cohen_talk_v1', voice: key, speed: 1.6, pitch: 2 }); assert.equal(r.code, 200); assert.equal(r.out.current.speed, 1.6); assert.equal(r.out.current.pitch, 2);
  r = await G('/api/say/status?model=cohen_talk_v1'); assert.equal(r.out.current.voice, key); assert.equal(r.out.voice, 'Kid voice'); assert.equal(r.out.current.saved, true);
  seen.length = 0; r = await P('/api/say', { text: 'Hello from our engine', model: 'cohen_talk_v1' }, f); assert.equal(r.code, 200);
  assert.equal(seen[0].u, 'http://engine.internal:8080/tts'); assert.equal(seen[0].auth, 'Bearer eng-test-key'); assert.equal(seen[0].b.speed, 1.6); assert.equal(seen[0].b.pitch, 2); assert.equal(seen[0].b.ref_b64, big);
  r = await G('/api/say/status?model=other_model'); assert.notEqual(r.out.current.voice, key, 'saved per model');
  r = await P('/api/voice/assign', { model: 'cohen_talk_v1', voice: 'liam', speed: 1.9, pitch: 4 }); assert.equal(r.out.current.speed, 1.2); assert.equal(r.out.current.pitch, 0, 'ElevenLabs: no pitch, speed within its range');
  r = await G('/api/voice/usage'); assert.ok(r.out.today.mfLines >= 1); assert.ok(r.out.today.mfUsd > 0); assert.equal(r.out.today.clones, 1);
  r = await P('/api/voice/remove', { voice: key }); assert.equal(r.code, 200);
  r = await G('/api/say/status'); assert.ok(!r.out.voices.some(v => v.key === key));
  r = await P('/api/voice/remove', { voice: 'liam' }); assert.equal(r.code, 400, 'built-in voices stay');
});

test('ElevenLabs clone and design go through our server; the daily clone cap holds', async () => {
  const seen = []; const f = async (u, o) => { seen.push({ u, o });
    if (u.endsWith('/check')) return new Response(JSON.stringify({ ok: true, seconds: 9 }), { status: 200 });
    if (u.includes('/v1/voices/add')) return new Response(JSON.stringify({ voice_id: 'elv123', requires_verification: false }), { status: 200 });
    if (u.includes('/v1/text-to-voice/design')) return new Response(JSON.stringify({ text: 't', previews: [{ generated_voice_id: 'gen_1', audio_base_64: 'SUQz', media_type: 'audio/mpeg', duration_secs: 4 }] }), { status: 200 });
    if (u.endsWith('/v1/text-to-voice')) return new Response(JSON.stringify({ voice_id: 'elv456' }), { status: 200 });
    return mp3(); };
  let r = await P('/api/voice/clone', { name: 'EL clone', consent: true, audio_b64: SAMPLE, mime: 'audio/mpeg', engine: 'el' }, f); assert.equal(r.code, 201);
  const add = seen.find(x => x.u.includes('/v1/voices/add')); assert.ok(add.o.body instanceof FormData); assert.equal(add.o.body.get('name'), 'EL clone'); assert.equal(add.o.headers['xi-api-key'], 'el-test-key');
  r = await P('/api/voice/design', { description: 'short' }, f); assert.equal(r.code, 400);
  r = await P('/api/voice/design', { description: 'A cheerful ten year old American boy, bright and quick' }, f); assert.equal(r.code, 200); assert.equal(r.out.previews[0].generatedId, 'gen_1');
  r = await P('/api/voice/design/save', { generatedId: 'gen_1', name: 'Designed', description: 'A cheerful ten year old' }, f); assert.equal(r.code, 201); assert.equal(r.out.voice.kind, 'design');
  r = await P('/api/voice/clone', { name: 'Third', consent: true, audio_b64: SAMPLE, mime: 'audio/mpeg' }, f); assert.equal(r.code, 201);
  r = await P('/api/voice/clone', { name: 'Fourth', consent: true, audio_b64: SAMPLE, mime: 'audio/mpeg' }, f); assert.equal(r.code, 429, `cap of ${LIMITS.clonesPerDay} a day`);
  r = await P('/api/voice/clone', { name: 'x', consent: true, audio_b64: Buffer.alloc(7 * 1024 * 1024).toString('base64'), mime: 'audio/mpeg' }, f); assert.ok(r.code === 413);
  const plan = async () => new Response(JSON.stringify({ tier: 'free', can_use_instant_voice_cloning: false, character_count: 10, character_limit: 10000, voice_slots_used: 0, voice_limit: 3 }), { status: 200 });
  r = await call('GET', '/api/say/status?plan=1', null, plan); assert.equal(r.out.elPlan.tier, 'free'); assert.equal(r.out.elPlan.canClone, false);
  r = await P('/api/voice/clone', { name: 'nope', consent: true, audio_b64: SAMPLE, mime: 'audio/mpeg', engine: 'el' }, async u => u.endsWith('/check') ? new Response('{"ok":true,"seconds":9}') : new Response(JSON.stringify({ detail: { status: 'can_not_use_instant_voice_cloning' } }), { status: 401 }));
  assert.ok([402, 429].includes(r.code));
});

test('voice from a video: upload goes to our engine, the clearest part is picked, a stretch is cut and cloned (Edgar 2026-11-30)', async () => {
  process.env.MF_VOICE_ENGINE_URL = 'http://engine.internal:8080'; process.env.MF_VOICE_ENGINE_KEY = 'eng-test-key'; LIMITS.clonesPerDay = 99;
  const raw = (path, bytes, type, len) => { const url = new URL('http://x' + path); let code = 0, out = null, headers = {};
    const req = (async function* () { yield bytes; })(); req.method = 'POST'; req.headers = { 'content-type': type, 'content-length': String(len ?? bytes.length) };
    return handleSay(req, {}, url, { json: (r, c, o) => { code = c; out = o; }, send: (r, c, b, h) => { code = c; out = b; headers = h; }, fetchImpl: fake }).then(() => ({ code, out, headers })); };
  const seen = []; let streamed = 0;
  const fake = async (u, o = {}) => { seen.push(u);
    if (u.endsWith('/healthz')) return new Response('{"ok":true}');
    if (u.endsWith('/extract')) { for await (const c of o.body) streamed += c.length; return new Response(JSON.stringify({ seconds: 28.8, span: [7.5, 24.3], audio_b64: Buffer.alloc(300000, 1).toString('base64') })); }
    if (u.endsWith('/cut')) { const b = JSON.parse(o.body); assert.equal(b.start, 7.5); assert.equal(b.end, 24.3); assert.equal(b.denoise, true); return new Response(Buffer.alloc(80000, 2)); }
    if (u.endsWith('/check')) return new Response(JSON.stringify({ ok: true, seconds: 16.8 }));
    return mp3(); };
  let r = await raw('/api/voice/extract', Buffer.from('<html>'), 'text/html'); assert.equal(r.code, 415);
  r = await raw('/api/voice/extract', Buffer.from('x'), 'video/mp4', 300 * 1024 * 1024); assert.equal(r.code, 413);
  r = await raw('/api/voice/extract', Buffer.alloc(5000, 9), 'video/quicktime'); assert.equal(r.code, 200); assert.equal(streamed, 5000); assert.deepEqual(r.out.span, [7.5, 24.3]); assert.match(r.out.extractId, /^x_[0-9a-f]{12}$/);
  const id = r.out.extractId;
  let a = await call('GET', '/api/voice/extract/audio?id=' + id); assert.equal(a.code, 200); assert.equal(a.headers['Content-Type'], 'audio/mpeg');
  a = await call('GET', '/api/voice/extract/audio?id=../../etc'); assert.equal(a.code, 400);
  r = await P('/api/voice/clone', { name: 'From video', extractId: id, start: 7.5, end: 24.3, denoise: true }, fake); assert.equal(r.code, 400, 'consent box still required');
  r = await P('/api/voice/clone', { name: 'From video', consent: true, extractId: id, start: 1, end: 3 }, fake); assert.equal(r.code, 400, '6-30 s only');
  r = await P('/api/voice/clone', { name: 'From video', consent: true, extractId: id, start: 7.5, end: 24.3, denoise: true }, fake); assert.equal(r.code, 201); assert.equal(r.out.seconds, 16.8);
  r = await P('/api/voice/clone', { name: 'Gone', consent: true, extractId: 'x_000000000000', start: 0, end: 10 }, fake); assert.equal(r.code, 404);
  r = await G('/api/voice/usage'); assert.ok(r.out.today.extracts >= 1);
});

test('upload in parts: each part is kept, a retried part is harmless, the last one runs the extract once (Edgar 2026-11-30 Android)', async () => {
  process.env.MF_VOICE_ENGINE_URL = 'http://engine.internal:8080'; process.env.MF_VOICE_ENGINE_KEY = 'eng-test-key';
  let got = null, calls = 0;
  const fake = async (u, o = {}) => { if (u.endsWith('/healthz')) return new Response('{"ok":true}');
    if (u.endsWith('/extract')) { calls++; const bufs = []; for await (const c of o.body) bufs.push(Buffer.from(c)); got = Buffer.concat(bufs); return new Response(JSON.stringify({ seconds: 99.3, span: [78.2, 98.2], audio_b64: 'AAAA' })); }
    return new Response('{}'); };
  const part = (q, bytes) => { const url = new URL('http://x/api/voice/extract?' + q); let code = 0, out = null;
    const req = (async function* () { yield bytes; })(); req.method = 'POST'; req.headers = { 'content-type': 'application/octet-stream', 'content-length': String(bytes.length) };
    return handleSay(req, {}, url, { json: (r, c, o) => { code = c; out = o; }, send: () => { }, fetchImpl: fake }).then(() => ({ code, out })); };
  const up = 'u_0123456789abcdef', q = i => `up=${up}&part=${i}&parts=3&type=audio%2Fmpeg`;
  let r = await part(q(0), Buffer.from('AAA')); assert.equal(r.code, 200); assert.equal(r.out.have, 1);
  r = await part(q(0), Buffer.from('AAA')); assert.equal(r.out.have, 1, 'a retried part is not counted twice');
  r = await part(q(1), Buffer.from('BBB')); assert.equal(r.out.have, 2);
  r = await part(q(2), Buffer.from('CC')); assert.equal(r.code, 200); assert.match(r.out.extractId, /^x_/); assert.equal(got.toString(), 'AAABBBCC');
  const again = await part(q(2), Buffer.from('CC')); assert.equal(again.out.extractId, r.out.extractId); assert.equal(calls, 1, 'retrying the last part does not extract twice');
  r = await part('up=bad&part=0&parts=1', Buffer.from('x')); assert.equal(r.code, 400);
  r = await part('up=u_0123456789abcdee&part=0&parts=1&type=text%2Fhtml', Buffer.from('x')); assert.equal(r.code, 415);
});

test('a slow line: the phone gets 202 and asks again; the line is made once and picked up (Edgar 2026-11-30 9:24 PM)', async () => {
  process.env.MF_VOICE_ENGINE_URL = 'http://engine.internal:8080'; process.env.MF_VOICE_ENGINE_KEY = 'eng-test-key';
  let tts = 0;
  const slow = async (u, o = {}) => { if (u.endsWith('/healthz')) return new Response('{"ok":true}');
    if (u.endsWith('/tts')) { tts++; await new Promise(z => setTimeout(z, 400)); return mp3(); } return new Response('{}'); };
  const body = { text: 'A slow line ' + Date.now(), voice: 'ours', wait: 0.1 };
  let r = await P('/api/say', body, slow); assert.equal(r.code, 202); assert.equal(r.out.pending, true);
  r = await P('/api/say', body, slow); assert.equal(r.code, 202, 'still going, same job');
  await new Promise(z => setTimeout(z, 500));
  r = await P('/api/say', body, slow); assert.equal(r.code, 200); assert.equal(tts, 1, 'made once');
});
