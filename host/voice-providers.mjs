/* Voice providers behind one small adapter, so the engine can be swapped without touching the Say box or the store.
   Every call runs on the ModelForge server with OUR keys; users never need an account anywhere.
     mf: ModelForge's own voice engine (voice-engine/ in this repo: Chatterbox-Nano, MIT, on CPU) at MF_VOICE_ENGINE_URL,
         called with MF_VOICE_ENGINE_KEY. Clones from a 6-30 s sample, speed 0.5-2.0, pitch -6..+6 semitones.
     el: ElevenLabs (ELEVENLABS_API_KEY). Premade voices, instant voice cloning (POST /v1/voices/add, paid plans),
         voice design (POST /v1/text-to-voice/design, then POST /v1/text-to-voice), speed 0.7-1.2 (voice_settings.speed).
   Each provider: ready(), speak({text, voice, speed, pitch}) -> {audio, mime, meta}, and optional clone/design/remove/info.
   Errors are ProviderError with a plain-words message (never the key). */
export class ProviderError extends Error { constructor(msg, code = 502) { super(msg); this.code = code; } }

export const EL_MODEL = process.env.MF_SAY_MODEL || 'eleven_flash_v2_5';
const EL = 'https://api.elevenlabs.io';
const elKey = () => process.env.ELEVENLABS_API_KEY || '';
const engineUrl = () => (process.env.MF_VOICE_ENGINE_URL || '').replace(/\/+$/, '');
const engineKey = () => process.env.MF_VOICE_ENGINE_KEY || '';

async function elError(r) {
  let detail = ''; try { const j = await r.json(); detail = j?.detail?.status || j?.detail?.code || (typeof j?.detail === 'string' ? j.detail : j?.detail?.message) || ''; } catch (e) { }
  console.error('voice: ElevenLabs refused', r.status, String(detail).slice(0, 120));
  if (r.status === 401 && /permission|missing_permissions/i.test(detail)) return new ProviderError('The ElevenLabs key on the server is not allowed to do this (its permissions are limited).');
  if (r.status === 401) return new ProviderError('ElevenLabs did not accept the API key (it may have been deleted or replaced).');
  if (r.status === 429) return new ProviderError('ElevenLabs is busy or the plan’s limit is reached.', 429);
  if (/can_not_use_instant_voice_cloning|subscription|tier|upgrade/i.test(detail)) return new ProviderError('The ElevenLabs plan on the server does not include voice cloning. Use “Our engine” instead.', 402);
  if (/voice_limit|voice_slots/i.test(detail)) return new ProviderError('The ElevenLabs plan has no free voice slots left.', 402);
  if (/quota|credits/i.test(detail)) return new ProviderError('The ElevenLabs plan is out of credits for this month.', 402);
  return new ProviderError(`ElevenLabs could not do that (${r.status}).`);
}
async function elFetch(fetchImpl, path, init = {}, ms = 30000) {
  try { return await fetchImpl(EL + path, { ...init, headers: { 'xi-api-key': elKey(), ...(init.headers || {}) }, signal: AbortSignal.timeout(ms) }); }
  catch (e) { console.error('voice: ElevenLabs unreachable', e.name); throw new ProviderError('Could not reach ElevenLabs. Try again in a moment.'); }
}

export const elevenlabs = {
  id: 'el', label: 'ElevenLabs', speed: [0.7, 1.2], pitch: false,
  ready: () => !!elKey(),
  async speak({ text, voiceId, speed = 1 }, { fetchImpl = fetch } = {}) {
    const vs = { stability: 0.45, similarity_boost: 0.75 }; if (Math.abs(speed - 1) > 0.001) vs.speed = Math.min(1.2, Math.max(0.7, speed));
    const r = await elFetch(fetchImpl, `/v1/text-to-speech/${encodeURIComponent(voiceId)}?output_format=mp3_44100_64`, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'audio/mpeg' }, body: JSON.stringify({ text, model_id: EL_MODEL, voice_settings: vs }) });
    if (!r.ok) throw await elError(r);
    return { audio: Buffer.from(await r.arrayBuffer()), mime: 'audio/mpeg', meta: { credits: Math.ceil(text.length * 0.5) } };   // Flash v2.5: 0.5 credit per character
  },
  async clone({ name, audio, mime }, { fetchImpl = fetch } = {}) {
    const fd = new FormData(); fd.append('name', name); fd.append('remove_background_noise', 'false'); fd.append('description', 'Made in ModelForge');
    fd.append('files', new Blob([audio], { type: mime || 'application/octet-stream' }), 'sample' + extFor(mime));
    const r = await elFetch(fetchImpl, '/v1/voices/add', { method: 'POST', body: fd }, 60000);
    if (!r.ok) throw await elError(r);
    const j = await r.json(); if (!j.voice_id) throw new ProviderError('ElevenLabs did not return a voice.');
    if (j.requires_verification) throw new ProviderError('ElevenLabs says this sample matches a protected voice, so it cannot be cloned.', 409);
    return { providerId: j.voice_id };
  },
  async design({ description }, { fetchImpl = fetch } = {}) {
    const r = await elFetch(fetchImpl, '/v1/text-to-voice/design?output_format=mp3_44100_64', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ voice_description: description, auto_generate_text: true }) }, 90000);
    if (!r.ok) throw await elError(r);
    const j = await r.json();
    return { text: j.text || '', previews: (j.previews || []).slice(0, 3).map(p => ({ generatedId: p.generated_voice_id, audio_b64: p.audio_base_64, mime: p.media_type || 'audio/mpeg', seconds: p.duration_secs })) };
  },
  async saveDesign({ generatedId, name, description }, { fetchImpl = fetch } = {}) {
    const r = await elFetch(fetchImpl, '/v1/text-to-voice', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ voice_name: name, voice_description: description, generated_voice_id: generatedId }) }, 60000);
    if (!r.ok) throw await elError(r);
    const j = await r.json(); if (!j.voice_id) throw new ProviderError('ElevenLabs did not return a voice.');
    return { providerId: j.voice_id };
  },
  async remove({ providerId }, { fetchImpl = fetch } = {}) {
    const r = await elFetch(fetchImpl, `/v1/voices/${encodeURIComponent(providerId)}`, { method: 'DELETE' });
    if (!r.ok && r.status !== 404) throw await elError(r);
  },
  async info({ fetchImpl = fetch } = {}) {   // plan tier and whether cloning is allowed (no key in the answer)
    const r = await elFetch(fetchImpl, '/v1/user/subscription', {}, 10000);
    if (!r.ok) return { known: false, status: r.status };
    const j = await r.json();
    return { known: true, tier: j.tier, canClone: !!j.can_use_instant_voice_cloning, credits: { used: j.character_count, limit: j.character_limit, resetsUnix: j.next_character_count_reset_unix ?? null }, voiceSlots: { used: j.voice_slots_used, limit: j.voice_limit } };
  },
};

/* The engine sleeps when nobody talks for a while (Railway serverless); the first call wakes it, and while it boots the
   connection is refused or Railway answers 502/503. Keep trying for up to WAKE_MS. */
const WAKE_MS = +process.env.MF_VOICE_ENGINE_WAKE_MS || 100000;
async function engFetch(fetchImpl, path, body, ms) {
  let r; const until = Date.now() + WAKE_MS;
  for (let i = 0; ; i++) {
    try { r = await fetchImpl(engineUrl() + path, { method: 'POST', headers: { Authorization: 'Bearer ' + engineKey(), 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: AbortSignal.timeout(ms) }); }
    catch (e) { r = null; if (e.name === 'TimeoutError' || Date.now() > until) { console.error('voice: engine unreachable', e.name); throw new ProviderError('Our voice engine did not answer (it may be waking up). Try again in a moment.', 503); } }
    if (r && r.status !== 502 && r.status !== 503) break;
    if (Date.now() > until) break;
    await new Promise(ok => setTimeout(ok, Math.min(5000, 1000 * (i + 1))));
  }
  if (!r.ok) {
    let msg = ''; try { msg = (await r.json()).error || ''; } catch (e) { }
    console.error('voice: engine refused', r.status, msg.slice(0, 120));
    if (r.status === 400 && msg) throw new ProviderError(msg.startsWith('The voice sample') ? msg : 'Our voice engine could not read that audio. Try another recording.', 400);
    throw new ProviderError(`Our voice engine could not make the audio (${r.status}).`);
  }
  return r;
}

export const engine = {
  id: 'mf', label: 'ModelForge', speed: [0.5, 2.0], pitch: true,
  ready: () => !!engineUrl() && !!engineKey(),
  async speak({ text, sample, speed = 1, pitch = 0 }, { fetchImpl = fetch } = {}) {
    const r = await engFetch(fetchImpl, '/tts', { text, ref_b64: sample ? sample.toString('base64') : null, speed, pitch }, 180000);
    const gen = +r.headers.get('X-MF-Gen-Seconds') || 0;
    return { audio: Buffer.from(await r.arrayBuffer()), mime: 'audio/mpeg', meta: { genSeconds: gen, audioSeconds: +r.headers.get('X-MF-Audio-Seconds') || 0, estUsd: engineCost(gen) } };
  },
  async wake({ fetchImpl = fetch } = {}) {   // a streamed upload cannot be replayed, so wake the engine first
    const until = Date.now() + WAKE_MS;
    for (let i = 0; ; i++) {
      try { const r = await fetchImpl(engineUrl() + '/healthz', { signal: AbortSignal.timeout(10000) }); if (r.ok) return; } catch (e) { }
      if (Date.now() > until) throw new ProviderError('Our voice engine did not answer (it may be waking up). Try again in a moment.', 503);
      await new Promise(ok => setTimeout(ok, Math.min(5000, 1000 * (i + 1))));
    }
  },
  async extract({ body, length, type }, { fetchImpl = fetch } = {}) {   // video or audio file -> its sound track + the clearest talking
    await this.wake({ fetchImpl });
    let r;
    try { r = await fetchImpl(engineUrl() + '/extract', { method: 'POST', headers: { Authorization: 'Bearer ' + engineKey(), 'Content-Type': type || 'application/octet-stream', 'Content-Length': String(length) }, body, duplex: 'half', signal: AbortSignal.timeout(20 * 60e3) }); }
    catch (e) { if (e instanceof RangeError || e?.cause instanceof RangeError) throw new ProviderError('That file is too big (200 MB at most).', 413); console.error('voice: engine extract failed', e.name, e.message?.slice(0, 80)); throw new ProviderError('The upload stopped part way. Try again.', 503); }
    if (!r.ok) { let msg = ''; try { msg = (await r.json()).error || ''; } catch (e) { } throw new ProviderError(msg || `Our voice engine could not read that file (${r.status}).`, r.status === 413 ? 413 : 400); }
    return await r.json();
  },
  async cut({ audio, start, end, denoise }, { fetchImpl = fetch } = {}) {
    const r = await engFetch(fetchImpl, '/cut', { audio_b64: audio.toString('base64'), start, end, denoise: !!denoise }, 120000);
    return Buffer.from(await r.arrayBuffer());
  },
  async check({ audio }, { fetchImpl = fetch } = {}) {
    const r = await engFetch(fetchImpl, '/check', { ref_b64: audio.toString('base64') }, 120000);
    return await r.json();
  },
};

/* Railway compute for one line on our engine: vCPU-seconds and GB-seconds at Railway's list prices ($20 per vCPU-month,
   $10 per GB-month). Rough, for the usage log; the real bill is Railway's. */
const VCPU = +process.env.MF_VOICE_ENGINE_VCPU || 8, GB = +process.env.MF_VOICE_ENGINE_GB || 3;
export const engineCost = s => +(s * (VCPU * 20 + GB * 10) / (30 * 86400)).toFixed(6);

export function extFor(mime) { return /wav/i.test(mime) ? '.wav' : /mpeg|mp3/i.test(mime) ? '.mp3' : /webm/i.test(mime) ? '.webm' : /ogg/i.test(mime) ? '.ogg' : /mp4|m4a|aac/i.test(mime) ? '.m4a' : '.bin'; }
export const PROVIDERS = { el: elevenlabs, mf: engine };
