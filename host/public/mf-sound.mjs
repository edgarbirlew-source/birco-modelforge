/* ModelForge car sounds: turn a phone video or audio clip of a real engine into a sound set for that vehicle.
   Pure JS, no DOM: the Sounds page runs it in the browser (audio decoded by the browser), tools/sound/make_engine_sound.mjs
   runs it in Node (audio decoded by ffmpeg), and the same SampleEngine player can run in the game.

   What it does with a clip (mono samples + sample rate):
   1. cleans it: removes DC and the low wind rumble under the engine (high-pass), nothing that changes the engine's tone;
   2. follows the engine speed: the firing frequency (cylinders / 2 pulses per crank turn for a four-stroke) in short frames,
      held to a believable idle range first, then tracked from frame to frame;
   3. flags frames spoiled by wind gusts, talking, music or bangs (no clear firing tone, or a sudden burst of energy);
   4. cuts the steadiest clean idle into a loop that repeats without a click (loop end picked where the waveform matches the
      start, then a short equal-power crossfade), plus any steady higher-rpm stretch as a second loop, plus each rev as a one-shot;
   5. writes a manifest (format modelforge-sound/1) that says where every piece came from and which rpm it was recorded at.
   Nothing here invents engine sound: every layer is cut from the recording. Above the highest recorded layer the game blends into
   its own coded engine voice (engine.synth), and the manifest says so. */

export const SOUND_FORMAT = 'modelforge-sound/1';
// Which coded game voice to blend into above the recorded rpm range (car-game src/audio.js ENGINES keys).
export const SYNTH_FOR = { 1: 'single', 2: 'vtwin', 4: 'flat4', 6: 'bus_diesel', 8: 'muscle_v8' };

// ---------- small DSP helpers ----------
function fft(re, im) { // in-place radix-2
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } }
  for (let len = 2; len <= n; len <<= 1) {
    const a = -2 * Math.PI / len, wr = Math.cos(a), wi = Math.sin(a);
    for (let i = 0; i < n; i += len) { let cr = 1, ci = 0;
      for (let k = 0; k < len / 2; k++) { const p = i + k, q = p + len / 2, tr = re[q] * cr - im[q] * ci, ti = re[q] * ci + im[q] * cr;
        re[q] = re[p] - tr; im[q] = im[p] - ti; re[p] += tr; im[p] += ti; const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t; } }
  }
}
function biquad(x, sr, type, f, q = Math.SQRT1_2) { // RBJ cookbook, one pass
  const w = 2 * Math.PI * f / sr, cs = Math.cos(w), al = Math.sin(w) / (2 * q); let b0, b1, b2;
  if (type === 'hp') { b0 = (1 + cs) / 2; b1 = -(1 + cs); b2 = b0; } else { b0 = (1 - cs) / 2; b1 = 1 - cs; b2 = b0; }
  const a0 = 1 + al, a1 = -2 * cs, a2 = 1 - al, y = new Float32Array(x.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) { const v = (b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; }
  return y;
}
export function toMono(channels) { if (channels.length === 1) return Float32Array.from(channels[0]); const n = channels[0].length, y = new Float32Array(n);
  for (const c of channels) for (let i = 0; i < n; i++) y[i] += c[i] / channels.length; return y; }
const rmsOf = (x, a = 0, b = x.length) => { let s = 0; for (let i = a; i < b; i++) s += x[i] * x[i]; return Math.sqrt(s / Math.max(1, b - a)); };
const median = a => { const s = [...a].sort((p, q) => p - q); return s.length ? s[s.length >> 1] : 0; };
const dbOf = v => 20 * Math.log10(Math.max(1e-9, v));

// ---------- 1. clean ----------
export function clean(x, sr) {
  let y = biquad(x, sr, 'hp', 28); y = biquad(y, sr, 'hp', 28); // 4th-order high-pass: DC, handling thumps and the wind rumble below the engine
  return y;
}

// ---------- 2 + 3. analyse ----------
/* frames every 0.1 s: rms, firing Hz, rpm, harmonicity (how clearly the firing tone stands out), hiShare (talking / music band),
   flagged reason or null. cylinders = engine cylinders (four-stroke). */
export function analyse(x, sr, { cylinders = 8, idleRange = [550, 1300], redline = 6500 } = {}) {
  const ppr = cylinders / 2, dec = Math.max(1, Math.floor(sr / 4000)), asr = sr / dec;
  // analysis copy: low-passed then decimated to ~4 kHz (the firing tone and its first harmonics live under 1 kHz)
  const lp = biquad(biquad(x, sr, 'lp', asr * 0.4), sr, 'lp', asr * 0.4), a = new Float32Array(Math.floor(x.length / dec));
  for (let i = 0; i < a.length; i++) a[i] = lp[i * dec];
  const N = 2048, hop = Math.round(asr * 0.1), win = new Float32Array(N).map((_, i) => 0.5 - 0.5 * Math.cos(2 * Math.PI * i / (N - 1)));
  const df = asr / N, frames = [], fLo = idleRange[0] / 60 * ppr * 0.9, fHi = redline / 60 * ppr * 1.05;
  for (let s = 0; s + N <= a.length; s += hop) {
    const re = new Float64Array(N), im = new Float64Array(N); for (let i = 0; i < N; i++) re[i] = a[s + i] * win[i]; fft(re, im);
    const mag = new Float64Array(N / 2); for (let i = 0; i < N / 2; i++) mag[i] = Math.hypot(re[i], im[i]);
    const at = f => { const p = f / df, i = Math.floor(p), u = p - i; return i + 1 < mag.length ? mag[i] * (1 - u) + mag[i + 1] * u : 0; };
    const peakNear = f => Math.max(at(f * 0.985), at(f), at(f * 1.015));
    // harmonic sum: an engine's exhaust is a pulse train at the firing rate -> energy at f, 2f, 3f ...; half-firing-rate lines
    // (one bank / big-cam lope) are allowed but weigh less so the tracker does not lock an octave low
    const cand = []; for (let f = fLo; f <= Math.min(fHi, asr / 8); f *= 1.006) {
      let h = 0; for (let k = 1; k <= 6; k++) h += peakNear(f * k) / Math.sqrt(k); h -= 0.35 * peakNear(f * 0.5) + 0.35 * peakNear(f * 1.5);
      cand.push([f, h]); }
    let floor = 0; for (let i = Math.floor(20 / df); i < Math.floor(1000 / df); i++) floor += mag[i]; floor /= Math.max(1, Math.floor(1000 / df) - Math.floor(20 / df));
    const t = (s + N / 2) / asr, r = rmsOf(x, Math.floor((s) * dec), Math.floor((s + N) * dec));
    frames.push({ t, rms: r, cand, floor });
  }
  // band levels on the full-rate signal, per frame (0.2 s around its centre):
  //   mid = 60-600 Hz, where a car engine's exhaust note lives (a rev shows as a jump here)
  //   low = under 50 Hz, phone wind and handling rumble
  //   hi  = 300 Hz-3.4 kHz share of the total: talking and music
  const bandMid = biquad(biquad(x, sr, 'hp', 60), sr, 'lp', 600), bandLow = biquad(biquad(x, sr, 'lp', 50), sr, 'lp', 50), band = biquad(biquad(x, sr, 'hp', 300), sr, 'lp', 3400);
  for (const f of frames) { const c = Math.floor(f.t * sr), h = Math.floor(0.1 * sr), a0 = Math.max(0, c - h), b0 = Math.min(x.length, c + h);
    f.mid = dbOf(rmsOf(bandMid, a0, b0)); f.low = dbOf(rmsOf(bandLow, a0, b0)); f.hi = rmsOf(band, a0, b0) / Math.max(1e-9, rmsOf(x, a0, b0)); }
  // idle anchor: the firing frequency that wins most often inside the idle range
  const idleHz = [idleRange[0] / 60 * ppr, idleRange[1] / 60 * ppr], votes = new Map();
  for (const f of frames) { let best = null; for (const [hz, h] of f.cand) if (hz >= idleHz[0] && hz <= idleHz[1] && (!best || h > best[1])) best = [hz, h];
    if (best) { const k = Math.round(Math.log(best[0]) / Math.log(1.02)); votes.set(k, (votes.get(k) || 0) + best[1]); } }
  let anchorK = null, bv = -1; for (const [k, v] of votes) { const s = v + 0.6 * ((votes.get(k - 1) || 0) + (votes.get(k + 1) || 0)); if (s > bv) { bv = s; anchorK = k; } }
  const anchor = anchorK == null ? (idleHz[0] + idleHz[1]) / 2 : Math.pow(1.02, anchorK);
  // track: each frame picks the strongest candidate within a believable jump of the previous frame (revs rise fast, ~x1.6 per 0.1 s)
  let prev = anchor; const hiMed = median(frames.map(f => f.hi)), rmsMed = median(frames.map(f => f.rms));
  for (const f of frames) {
    let best = null; for (const [hz, h] of f.cand) { const j = Math.abs(Math.log(hz / prev)); if (j > Math.log(1.6)) continue;
      const sc = h * Math.exp(-j * 2.2) * (hz < anchor * 0.85 ? 0.5 : 1); if (!best || sc > best[2]) best = [hz, h, sc]; }
    const mean = f.cand.reduce((s, c) => s + Math.max(0, c[1]), 0) / Math.max(1, f.cand.length);
    f.hz = best ? best[0] : prev; f.harm = best ? best[1] / Math.max(1e-9, mean) : 0; prev = f.hz;
    f.rpm = Math.round(f.hz / ppr * 60);
    f.flag = null; // set below, once the clip's own idle levels are known
    f.candAll = f.cand; delete f.cand;
  }
  // levels at idle = the quieter, steadier half of the clip (a clip is mostly idle; revs and gusts are the loud outliers)
  const sortedMid = frames.map(f => f.mid).sort((p, q) => p - q), midIdle = sortedMid[Math.floor(sortedMid.length * 0.4)] ?? -60, lowIdle = median(frames.map(f => f.low)), hiMed2 = median(frames.map(f => f.hi));
  for (const f of frames) {
    f.rev = f.mid > midIdle + 6 && f.low - lowIdle < f.mid - midIdle - 2; // engine clearly louder than idle = revving (a wind gust lifts the rumble under 50 Hz far more)
    f.flag = f.low > lowIdle + 5 && !f.rev ? 'wind or phone handling (rumble under 50 Hz)'
      : f.hi > Math.max(0.35, hiMed2 * 2.2) && !f.rev ? 'talking, music or a bang (strong 300 Hz-3.4 kHz energy)'
      : f.harm < 1.3 && !f.rev ? 'no clear engine tone (wind, traffic or the engine hidden)' : null;
  }
  // smooth rpm (median of 5) so single-frame octave slips do not cut a loop in two
  const rp = frames.map(f => f.rpm); frames.forEach((f, i) => { f.rpm = median(rp.slice(Math.max(0, i - 2), i + 3)); });
  const idleRpm = Math.round(median(frames.filter(f => !f.flag && !f.rev && f.rpm < anchor / ppr * 60 * 1.25).map(f => f.rpm)) || anchor / ppr * 60);
  // rpm during revs: the tracker above is held to small steps, so re-read each rev frame freely in idle x1.2 .. redline
  for (const f of frames) if (f.rev && f.candAll) { let best = null; for (const [hz, h] of f.candAll) if (hz / ppr * 60 > idleRpm * 1.2 && (!best || h > best[1])) best = [hz, h]; if (best) f.revRpm = Math.round(best[0] / ppr * 60); }
  for (const f of frames) delete f.candAll;
  const midIdleDb = midIdle;
  return { frames, idleRpm, cylinders, ppr, hop: 0.1, seconds: x.length / sr, midIdleDb };
}

// ---------- 4. cut ----------
/* seamless loop from x[s .. s+len): the end is moved (within one engine cycle) to where the waveform best matches the start,
   then the head is crossfaded with what follows the end, so sample N-1 runs straight into sample 0. */
export function makeLoop(x, sr, s, len, cycleSec) {
  // seam crossfade: a quarter of one engine cycle (15-60 ms), short enough not to smear a pulse, long enough to hide the joint
  const W = Math.round(sr * 0.04), xf = Math.round(sr * Math.min(0.06, Math.max(0.015, (cycleSec || 0.16) / 4))), search = Math.round(sr * Math.max(0.02, cycleSec || 0.08));
  let bestE = s + len, best = -2;
  for (let e = s + len - search; e <= s + len + search; e++) {
    if (e + Math.max(W, xf) >= x.length || e - s < sr * 0.5) continue; let num = 0, da = 0, db = 0;
    for (let i = 0; i < W; i += 2) { const p = x[s + i], q = x[e + i]; num += p * q; da += p * p; db += q * q; }
    const c = num / Math.sqrt(da * db + 1e-12); if (c > best) { best = c; bestE = e; }
  }
  const n = bestE - s, y = new Float32Array(n);
  for (let i = 0; i < n; i++) y[i] = x[s + i];
  for (let i = 0; i < xf && i < n; i++) { const u = i / xf; y[i] = x[s + i] * Math.sin(u * Math.PI / 2) + x[bestE + i] * Math.cos(u * Math.PI / 2); }
  return { samples: y, match: best, start: s / sr, seconds: n / sr };
}
function fadeEdges(y, sr, ms = 15) { const n = Math.min(y.length >> 1, Math.round(sr * ms / 1000)); for (let i = 0; i < n; i++) { const g = i / n; y[i] *= g; y[y.length - 1 - i] *= g; } return y; }
function normalise(y, targetDb = -16, peakCap = 0.95) { const r = rmsOf(y); let g = Math.pow(10, targetDb / 20) / Math.max(1e-9, r);
  let pk = 0; for (const v of y) pk = Math.max(pk, Math.abs(v)); if (pk * g > peakCap) g = peakCap / pk; const o = new Float32Array(y.length); for (let i = 0; i < y.length; i++) o[i] = y[i] * g; return { y: o, gainDb: dbOf(g) }; }

/* the whole job: samples -> { manifest, buffers: { name: Float32Array } } */
export function buildSoundSet(raw, sr, { cylinders = 8, title = 'Engine', loopSeconds = 2.4, source = {}, hints = null, maxStretch = 1.5 } = {}) {
  const x = clean(raw, sr), A = analyse(x, sr, { cylinders }), F = A.frames, idle = A.idleRpm, notes = [], buffers = {}, layers = [], oneshots = [];
  const H = hints && hints.engineHeard !== false && Array.isArray(hints.segments) ? hints : null;
  if (hints && !H) notes.push('Gemini did not hear the engine clearly in this clip; its marks were not used.');
  if (H) for (const f of F) { // what Gemini heard as not the engine (wind, voices, music) is kept out of every loop
    const u = (H.notUsable || []).find(r => f.t >= r.start && f.t <= r.end) || H.segments.find(r => r.kind === 'noise' && f.t >= r.start && f.t <= r.end);
    if (u && !f.flag) f.flag = 'Gemini: ' + (u.why || u.note || 'not the engine'); }
  const ok = f => !f.flag, quiet = f => ok(f) && !f.rev && Math.abs(f.mid - A.midIdleDb) < 4, cycle = 120 / idle; // one 720-degree engine cycle at idle, in seconds
  // idle loop: the steadiest clean run of frames near idle rpm (low spread in rpm and loudness)
  const need = Math.ceil(loopSeconds / A.hop) + 2; let bestI = -1, bestScore = Infinity;
  for (let i = 0; i + need <= F.length; i++) { const run = F.slice(i, i + need); if (!run.every(quiet)) continue;
    const rr = run.map(f => f.rpm), lv = run.map(f => dbOf(f.rms)), sd = a => { const m = a.reduce((p, q) => p + q, 0) / a.length; return Math.sqrt(a.reduce((p, q) => p + (q - m) ** 2, 0) / a.length); };
    const score = sd(rr) / idle * 10 + sd(run.map(f => f.mid)) * 0.5 + sd(lv) * 0.2; if (score < bestScore) { bestScore = score; bestI = i; } }
  let idleLoop = null; const geminiSteady = [];
  if (H) { // Gemini's loop candidates, best first: our own rpm reading says which band each one is; the seam is still locked on the waveform
    for (const c of [...(H.loops || [])].sort((p, q) => q.confidence - p.confidence)) {
      const inside = F.filter(f => f.t >= c.start + 0.05 && f.t <= c.end - 0.05), good = inside.filter(ok);
      if (good.length < Math.max(8, inside.length * 0.7)) { notes.push(`Gemini's loop ${c.start}-${c.end} s skipped: ${inside.length - good.length} of ${inside.length} frames there are noisy.`); continue; }
      const measured = median(good.map(f => f.rpm)), len = Math.min(c.end - c.start - 0.15, 3.0); if (len < 0.8) continue;
      // idle if either reading says idle: a held rev is loud and clearly faster, while the pulse count can slip to a harmonic on a lumpy idle
      const gIdle = c.rpm && c.rpm < idle * 1.25 && !inside.some(f => f.rev), near = measured < idle * 1.25 || gIdle, rpm = near ? idle : measured;
      if (gIdle && measured >= idle * 1.25) notes.push(`Loop ${c.start}-${c.end} s: the pulse count read ${measured} rpm, but Gemini heard idle (about ${Math.round(c.rpm)} rpm) and the engine is no louder than idle there; used as idle.`);
      else if (c.rpm && Math.abs(Math.log(c.rpm / rpm)) > Math.log(1.3)) notes.push(`Loop ${c.start}-${c.end} s: Gemini heard about ${Math.round(c.rpm)} rpm, the pulse count says ${rpm}; using ${rpm}.`);
      const L = makeLoop(x, sr, Math.round((c.start + 0.05) * sr), Math.round(len * sr), 120 / rpm);
      if (near) { if (!idleLoop) idleLoop = { ...L, gemini: c }; }
      else if (!geminiSteady.some(g => Math.abs(Math.log(g.rpm / rpm)) < Math.log(1.12))) geminiSteady.push({ ...L, rpm, gemini: c });
    }
    if (!idleLoop) notes.push('Gemini marked no clean idle loop; the idle loop was picked from the pulse count instead.');
  }
  if (idleLoop) { /* from Gemini */ } else if (bestI >= 0) { const s = Math.round((F[bestI].t - A.hop / 2) * sr); idleLoop = makeLoop(x, sr, Math.max(0, s), Math.round(loopSeconds * sr), cycle); }
  else { // no clean idle run as long as asked: take the longest clean idle run there is (at least 1 s), and say so
    let runs = [], cur = []; for (const f of F) { if (quiet(f)) cur.push(f); else { if (cur.length) runs.push(cur); cur = []; } } if (cur.length) runs.push(cur);
    runs.sort((p, q) => q.length - p.length); const r = runs[0];
    if (r && r.length * A.hop >= 1.1) { idleLoop = makeLoop(x, sr, Math.round((r[0].t - A.hop / 2) * sr), Math.round((r.length - 1) * A.hop * sr) - Math.round(sr * 0.1), cycle); notes.push(`Idle loop is only ${idleLoop.seconds.toFixed(1)} s: no longer clean idle stretch in the clip.`); }
    else notes.push('No clean idle stretch of at least 1 second: no idle loop made. Record 15 seconds of steady idle with no wind or talking.');
  }
  const norm = []; // shared gain so layers keep their real loudness relative to each other
  if (idleLoop) norm.push(idleLoop.samples);
  // steady higher-rpm stretches (fast idle / held revs): >= 1 s within 7 % rpm, above 1.4 x idle
  const steady = []; { let i = 0; while (i < F.length) { if (!ok(F[i]) || F[i].rpm < idle * 1.4 || F[i].mid < A.midIdleDb + 3) { i++; continue; } let j = i; const r0 = F[i].rpm;
    while (j + 1 < F.length && ok(F[j + 1]) && F[j + 1].mid > A.midIdleDb + 3 && Math.abs(F[j + 1].rpm / r0 - 1) < 0.07) j++;
    if ((j - i) * A.hop >= 1.0) steady.push([i, j]); i = j + 1; } }
  const steadyLoops = H && geminiSteady.length ? geminiSteady.map(L => { norm.push(L.samples); return L; }) : steady.map(([i, j]) => { const rpm = median(F.slice(i, j + 1).map(f => f.rpm)), len = Math.min((j - i) * A.hop - 0.1, 2.0);
    const L = makeLoop(x, sr, Math.round((F[i].t - A.hop / 2) * sr), Math.round(len * sr), 120 / rpm); norm.push(L.samples); return { ...L, rpm }; });
  // revs: rpm climbs above 1.35 x idle and comes back; cut 0.2 s before the rise to 0.35 s after it settles
  // revs: the engine note (60-600 Hz) jumps 6 dB or more over idle; blips less than 0.8 s apart are one rev clip.
  // cut 0.25 s before the first rise to 0.4 s after the last, so each clip starts and ends at idle
  const revs = []; { let i = 0; while (i < F.length) { if (!F[i].rev) { i++; continue; } let b = i, j = i;
    while (j + 1 < F.length && (F[j + 1].rev || (j + 8 < F.length && F.slice(j + 1, j + 9).some(f => f.rev)))) { j++; if (F[j].rev) b = j; }
    const span = F.slice(i, b + 1), pk = Math.max(0, ...span.map(f => f.revRpm || 0)), blips = span.filter((f, k) => f.rev && (k === 0 || !span[k - 1].rev)).length;
    revs.push({ from: Math.max(0, F[i].t - 0.25), to: Math.min(A.seconds, F[b].t + 0.4), peakRpm: pk || null, blips, flaggedFrames: 0 }); i = b + 1; } }
  const shotsFromGemini = H ? H.segments.filter(r => r.clean && ['blip', 'crackle', 'pull_away'].includes(r.kind) && r.end - r.start >= 0.2).slice(0, 8) : [];
  if (shotsFromGemini.length) { revs.length = 0; for (const r of shotsFromGemini) revs.push({ from: Math.max(0, r.start - 0.15), to: Math.min(A.seconds, r.end + 0.2), kind: r.kind === 'pull_away' ? 'pull_away' : r.kind, peakRpm: r.rpm, blips: r.kind === 'blip' ? 1 : 0, flaggedFrames: 0, note: r.note }); }
  for (const r of revs) r.kind = r.kind || 'blip';
  // one gain for every piece: set by the idle loop's loudness (the loudest thing the player hears most of the time)
  const g = idleLoop ? normalise(idleLoop.samples).gainDb : -6, G = Math.pow(10, g / 20), scale = y => { const o = new Float32Array(y.length); let pk = 0; for (const v of y) pk = Math.max(pk, Math.abs(v * G)); const lim = pk > 0.98 ? 0.98 / pk : 1; for (let k = 0; k < y.length; k++) o[k] = y[k] * G * lim; return o; };
  if (idleLoop) { buffers['idle.wav'] = scale(idleLoop.samples); layers.push({ name: 'idle', file: 'idle.wav', rpm: idle, kind: 'loop', seconds: +idleLoop.seconds.toFixed(3), from: +idleLoop.start.toFixed(2), loopMatch: +idleLoop.match.toFixed(3) }); }
  steadyLoops.forEach((L, k) => { const f = `steady_${L.rpm}.wav`; buffers[f] = scale(L.samples); layers.push({ name: `steady ${L.rpm} rpm`, file: f, rpm: L.rpm, kind: 'loop', seconds: +L.seconds.toFixed(3), from: +L.start.toFixed(2), loopMatch: +L.match.toFixed(3) }); });
  const count = {}; revs.forEach((r, k) => { const n = (count[r.kind] = (count[r.kind] || 0) + 1), stem = { blip: 'rev', crackle: 'crackle', pull_away: 'pullaway' }[r.kind];
    const f = `${stem}_${n}.wav`, y = x.slice(Math.round(r.from * sr), Math.round(r.to * sr)); buffers[f] = fadeEdges(scale(y), sr);
    oneshots.push({ name: `${stem.replace('pullaway', 'pull-away')} ${n}`, kind: r.kind, file: f, peakRpm: r.peakRpm, peakRpmEstimated: true, blips: r.blips, seconds: +(r.to - r.from).toFixed(2), from: +r.from.toFixed(2), noisy: r.flaggedFrames > 0, ...(r.note ? { note: r.note } : {}) });
    if (r.flaggedFrames) notes.push(`Rev ${k + 1} (${r.from.toFixed(1)}-${r.to.toFixed(1)} s) has ${r.flaggedFrames} noisy frame(s) in it; kept, but marked.`); });
  layers.sort((p, q) => p.rpm - q.rpm);
  const top = layers.length ? layers[layers.length - 1].rpm : idle;
  if (top < idle * 1.8) notes.push(`Only recorded up to about ${top} rpm (held). Each loop is pitched at most ${maxStretch}x, so the recording covers up to about ${Math.round(top * maxStretch)} rpm. Record the engine held at about 2,000, 3,500 and 4,500 rpm to cover the rest.`);
  // flagged stretches, merged, for the report
  const flagged = []; for (const f of F) { if (!f.flag) continue; const l = flagged[flagged.length - 1];
    if (l && l.why === f.flag && f.t - l.to <= A.hop * 1.5) l.to = +f.t.toFixed(1); else flagged.push({ from: +f.t.toFixed(1), to: +f.t.toFixed(1), why: f.flag }); }
  const cleanShare = F.filter(ok).length / Math.max(1, F.length);
  const manifest = { format: SOUND_FORMAT, title, created: new Date().toISOString(), sampleRate: sr,
    engine: { cylinders, strokes: 4, idleRpm: idle, idleRpmMeasured: true, topRecordedRpm: top, maxStretch, coveredRpm: [Math.round((layers[0]?.rpm || idle) / maxStretch), Math.round(top * maxStretch)], synth: SYNTH_FOR[cylinders] || 'v8',
      synthNote: 'Above the top recorded layer the game blends into this coded voice. It is not from the recording.' },
    layers, oneshots, levelDb: +g.toFixed(1),
    source: { ...source, seconds: +A.seconds.toFixed(2), cleanShare: +cleanShare.toFixed(2) },
    report: { flagged, notes, rpmTrack: F.map(f => [+f.t.toFixed(1), f.rpm, f.flag ? 1 : 0]) },
    ...(H ? { listen: { by: H.by || 'Gemini', model: H.model || '', at: H.at || null, summary: H.summary || '', pulse: H.pulse || null, idleRpm: H.idleRpm ?? null, segments: H.segments, loops: H.loops } } : {}),
    approved: false, approvalNote: 'Not in the game until Edgar listens and approves.' };
  return { manifest, buffers, analysis: A };
}

/* Take voices and crowd murmur out from under an engine (Edgar 2026-11-29: "In all three I can hear background crowd noise").
   In a spectrogram exhaust pulses are vertical (every frequency at once, many times a second) and voices are horizontal
   (held tones and formants for a syllable). Median filters split the two; above `crossover` Hz only the vertical part is
   kept, below it (the engine's own low rumble) nothing is touched. Only samples in [from, to) seconds are changed, with a
   0.1 s blend at each end, so a blip or lift-off with rising pitch can be left as recorded. Nothing is added. */
export function devoice(x, sr, { from = 0, to = Infinity, crossover = 210, holdMs = 270, spreadHz = 330, power = 3 } = {}) {
  const N = sr > 32000 ? 2048 : 1024, H = N / 4, nb = N / 2 + 1, a = Math.max(0, Math.round(from * sr)), b = Math.min(x.length, Math.round(to * sr));
  if (b - a < N * 2) return Float32Array.from(x);
  const fft = (re, im) => { const n = re.length; for (let i = 1, j = 0; i < n; i++) { let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
    for (let len = 2; len <= n; len <<= 1) { const ang = -2 * Math.PI / len, wr = Math.cos(ang), wi = Math.sin(ang), h = len >> 1;
      for (let i = 0; i < n; i += len) { let cr = 1, ci = 0; for (let k = 0; k < h; k++) { const p = i + k, q = p + h, vr = re[q] * cr - im[q] * ci, vi = re[q] * ci + im[q] * cr;
        re[q] = re[p] - vr; im[q] = im[p] - vi; re[p] += vr; im[p] += vi; const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t; } } } };
  const s0 = Math.max(0, a - N), s1 = Math.min(x.length, b + N), F = Math.max(1, Math.floor((s1 - s0 - N) / H) + 1);
  const win = new Float64Array(N); for (let i = 0; i < N; i++) win[i] = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / N);
  const RE = [], IM = [], MAG = [];
  for (let f = 0; f < F; f++) { const re = new Float64Array(N), im = new Float64Array(N), m = new Float32Array(nb), o = s0 + f * H;
    for (let i = 0; i < N; i++) re[i] = (x[o + i] || 0) * win[i]; fft(re, im); for (let k = 0; k < nb; k++) m[k] = Math.hypot(re[k], im[k]); RE.push(re); IM.push(im); MAG.push(m); }
  const hL = Math.max(1, Math.round(holdMs / 1000 * sr / H / 2)), pL = Math.max(1, Math.round(spreadHz / (sr / N) / 2)), xb = crossover / (sr / N);
  const tmp = new Float32Array(2 * Math.max(hL, pL) + 1), med = n => { const v = tmp.subarray(0, n).sort(); return v[n >> 1]; };
  const y = new Float64Array(s1 - s0), ws = new Float64Array(s1 - s0);
  for (let f = 0; f < F; f++) { const re = RE[f], im = IM[f];
    for (let k = 0; k < nb; k++) { const t = Math.min(1, Math.max(0, (k - xb) / (xb * 0.4))); if (t <= 0) continue;
      for (let j = -hL; j <= hL; j++) tmp[j + hL] = MAG[Math.min(F - 1, Math.max(0, f + j))][k]; const hz = med(2 * hL + 1);
      for (let j = -pL; j <= pL; j++) tmp[j + pL] = MAG[f][Math.min(nb - 1, Math.max(0, k + j))]; const vt = med(2 * pL + 1);
      const g = (1 - t) + t * vt ** power / (hz ** power + vt ** power + 1e-20);
      re[k] *= g; im[k] *= g; if (k > 0 && k < N / 2) { re[N - k] *= g; im[N - k] *= g; } }
    for (let i = 0; i < N; i++) im[i] = -im[i]; fft(re, im);
    for (let i = 0, o = f * H; i < N && o + i < y.length; i++) { y[o + i] += re[i] / N * win[i]; ws[o + i] += win[i] * win[i]; } }
  const out = Float32Array.from(x), fade = Math.round(0.1 * sr);
  for (let i = a; i < b; i++) { const j = i - s0; if (ws[j] < 1e-3) continue; const w = Math.min(1, (i - a) / fade + (a === 0 ? 1 : 0), (b - i) / fade + (b === x.length ? 1 : 0));
    out[i] = (1 - w) * x[i] + w * y[j] / ws[j]; }
  return out;
}

// ---------- 5. WAV ----------
export function encodeWav(y, sr) { const n = y.length, b = new ArrayBuffer(44 + n * 2), v = new DataView(b), w = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  w(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); w(8, 'WAVE'); w(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, sr, true); v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, 'data'); v.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) v.setInt16(44 + i * 2, Math.max(-32768, Math.min(32767, Math.round(y[i] * 32767))), true); return new Uint8Array(b); }
export function decodeWav(bytes) { const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength); let o = 12, sr = 48000, bits = 16, ch = 1;
  while (o + 8 <= v.byteLength) { const id = String.fromCharCode(...bytes.subarray(o, o + 4)), len = v.getUint32(o + 4, true);
    if (id === 'fmt ') { ch = v.getUint16(o + 10, true); sr = v.getUint32(o + 12, true); bits = v.getUint16(o + 22, true); }
    if (id === 'data') { if (bits !== 16) throw new Error('only 16-bit WAV'); const n = len / 2 / ch, y = new Float32Array(n); for (let i = 0; i < n; i++) y[i] = v.getInt16(o + 8 + i * 2 * ch, true) / 32768; return { samples: y, sampleRate: sr }; }
    o += 8 + len + (len & 1); } throw new Error('no data chunk'); }

// ---------- player (browser Web Audio, also usable by the game) ----------
/* SampleEngine(ctx, manifest, buffers {file: AudioBuffer}, out): RPM-band loops + pitch + crossfade + one-shots.
   - Every loop layer (idle, held revs) plays all the time at rate rpm / layer.rpm, held to 1/maxStretch .. maxStretch
     (manifest engine.maxStretch, default 1.5) so the firing rhythm never stretches far from how it was recorded;
     neighbouring layers crossfade (equal power, on a log-rpm scale) across the band between them.
   - Above the top layer x maxStretch the recording cannot go higher without sounding wrong: a set with engine.handoff
     !== false hands over to the game's coded voice there (setRpm returns synthMix); a recorded-only set holds its pitch.
   - One-shots (manifest oneshots, kind blip | crackle | pull_away) are triggered on top: trigger('blip') for a quick
     throttle stab (the loops dip while it plays, the clip has its own idle in it), trigger('crackle') on lift-off.
   Same player as car-game src/engine_samples.js (keep them in step). */
const handoffOf = m => !(m.engine && m.engine.handoff === false);
export class SampleEngine {
  constructor(ctx, manifest, buffers, out, { handoff = true } = {}) {
    this.handoff = handoff && handoffOf(manifest); // false = recorded only: no coded voice to hand over to
    this.ctx = ctx; this.m = manifest; this.dest = out || ctx.destination; this.maxStretch = Math.min(2, Math.max(1.1, +(manifest.engine && manifest.engine.maxStretch) || 1.5));
    this.out = ctx.createGain(); this.out.gain.value = 0; this.out.connect(this.dest);
    this.tone = ctx.createBiquadFilter(); this.tone.type = 'lowpass'; this.tone.frequency.value = 6000; this.tone.connect(this.out);
    this.shotOut = ctx.createGain(); this.shotOut.gain.value = 1; this.shotOut.connect(this.dest); this.duckUntil = 0; this.vol = 1;
    this.layers = manifest.layers.filter(l => l.kind === 'loop' && buffers[l.file]).sort((a, b) => a.rpm - b.rpm).map(l => { const s = ctx.createBufferSource(), g = ctx.createGain();
      s.buffer = buffers[l.file]; s.loop = true; g.gain.value = 0; s.connect(g); g.connect(this.tone); s.start(0, Math.random() * Math.max(0.01, s.buffer.duration - 0.05)); return { ...l, s, g }; });
    this.shots = manifest.oneshots.filter(o => buffers[o.file]).map(o => ({ ...o, kind: o.kind || 'blip', buf: buffers[o.file] })); this.last = {}; this.buffers = buffers;
  }
  covered() { const L = this.layers; return L.length ? [L[0].rpm / this.maxStretch, L[L.length - 1].rpm * this.maxStretch] : [0, 0]; }
  has(kind) { return this.shots.some(o => o.kind === kind); }
  setRpm(rpm, gas = 0, vol = 1, t = this.ctx.currentTime) {
    const L = this.layers; if (!L.length) return 1; const top = L[L.length - 1].rpm, X = this.maxStretch, [, cap] = this.covered();
    const r = this.handoff ? rpm : Math.min(rpm, cap); // recorded only: never pitched past maxStretch
    let lo = L[0], hi = L[0]; for (const l of L) { if (l.rpm <= r) lo = l; if (l.rpm >= r) { hi = l; break; } hi = l; }
    const u = hi === lo ? 0 : Math.min(1, Math.max(0, (Math.log(r) - Math.log(lo.rpm)) / (Math.log(hi.rpm) - Math.log(lo.rpm))));
    for (const l of L) { const w = l === lo && l === hi ? 1 : l === lo ? Math.cos(u * Math.PI / 2) : l === hi ? Math.sin(u * Math.PI / 2) : 0;
      l.g.gain.setTargetAtTime(w, t, 0.04); l.s.playbackRate.setTargetAtTime(Math.min(X, Math.max(1 / X, r / l.rpm)), t, 0.03); }
    const synthMix = this.handoff ? Math.min(1, Math.max(0, (rpm / top - X * 0.85) / (X * 0.15 + 0.2))) : 0;
    this.vol = vol; const duck = t < this.duckUntil ? 0.12 : 1;
    this.out.gain.setTargetAtTime(vol * (0.85 + 0.3 * gas) * (1 - synthMix) * duck, t, 0.05); this.tone.frequency.setTargetAtTime(3500 + 6000 * Math.max(gas, Math.min(1, r / top - 1)), t, 0.06);
    return synthMix;
  }
  /* kind: 'blip' | 'crackle' | 'pull_away' (old sets: every one-shot is a blip). Picks a different clip from last time when there is more than one. */
  trigger(kind = 'blip', vol = this.vol, t = this.ctx.currentTime) {
    const all = this.shots.filter(o => o.kind === kind); if (!all.length || vol <= 0) return null;
    const pick = all.length > 1 ? all.filter(o => o !== this.last[kind]) : all, o = pick[Math.floor(Math.random() * pick.length)]; this.last[kind] = o;
    const s = this.ctx.createBufferSource(), g = this.ctx.createGain(); g.gain.value = vol; s.buffer = o.buf; s.connect(g); g.connect(this.shotOut); s.start(t);
    if (kind !== 'crackle') { this.duckUntil = t + Math.max(0.1, o.buf.duration - 0.25); this.out.gain.setTargetAtTime(vol * 0.12, t, 0.03); } // the clip carries its own idle: the loops step back
    return o;
  }
  play(name, vol = 1) { const o = this.shots.find(x => x.name === name) || this.shots[0]; return o ? this.trigger(o.kind, vol) : null; } // Sounds page: play one clip by name
  stop(t = this.ctx.currentTime) { this.out.gain.setTargetAtTime(0, t, 0.05); }
  dispose() { for (const l of this.layers) { try { l.s.stop(); } catch (e) { } } try { this.out.disconnect(); this.shotOut.disconnect(); } catch (e) { } }
}
