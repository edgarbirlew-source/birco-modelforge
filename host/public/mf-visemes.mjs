/* Speech mouth shapes (visemes) for Say a line (Workbench Say box, mf-say.js).
   A typed line becomes a timeline of the 15 standard speech mouth shapes (sil, PP, FF, TH, DD, kk, CH, SS, nn, RR, aa, E, I, O, U),
   each a mix of ARKit-named face shapes (VISEMES, the same table as tools/lifeucate/speech/visemes.json, which bakes viseme_*
   shapes into the file). With a sound (our voice engine's line, or a sound file) the timeline is fitted onto the stretches of the
   sound that are talking, and the loudness opens or closes the mouth on top. Brows follow the line: up at the end of a question,
   a lift on stressed words (CAPITALS, *stars*, "!") and at the start of each sentence.
   Pure functions, no DOM: host/test-visemes.mjs runs them in node. */

export const VISEMES = {
  sil: {},
  PP: { mouthPressLeft: 0.7, mouthPressRight: 0.7 },
  FF: { mouthRollLower: 0.8, jawOpen: 0.06 },
  TH: { jawOpen: 0.16, mouthStretchLeft: 0.12, mouthStretchRight: 0.12 },
  DD: { jawOpen: 0.2, mouthStretchLeft: 0.15, mouthStretchRight: 0.15 },
  kk: { jawOpen: 0.26, mouthStretchLeft: 0.1, mouthStretchRight: 0.1 },
  CH: { jawOpen: 0.14, mouthFunnel: 0.5, mouthPucker: 0.15 },
  SS: { jawOpen: 0.07, mouthStretchLeft: 0.4, mouthStretchRight: 0.4, mouthSmileLeft: 0.1, mouthSmileRight: 0.1 },
  nn: { jawOpen: 0.14, mouthStretchLeft: 0.12, mouthStretchRight: 0.12 },
  RR: { jawOpen: 0.14, mouthFunnel: 0.3, mouthPucker: 0.25 },
  aa: { jawOpen: 0.95, mouthStretchLeft: 0.05, mouthStretchRight: 0.05 },
  E: { jawOpen: 0.4, mouthStretchLeft: 0.4, mouthStretchRight: 0.4 },
  I: { jawOpen: 0.24, mouthStretchLeft: 0.5, mouthStretchRight: 0.5, mouthSmileLeft: 0.15, mouthSmileRight: 0.15 },
  O: { jawOpen: 0.3, mouthFunnel: 0.9 },
  U: { jawOpen: 0.05, mouthPucker: 1.0 },
};
export const BROWS = ['browInnerUp', 'browOuterUpLeft', 'browOuterUpRight', 'browDownLeft', 'browDownRight'];
export const SHAPES = [...new Set([...Object.values(VISEMES).flatMap(m => Object.keys(m)), ...BROWS])];
export const SAYS = { sil: 'rest', PP: 'm b p', FF: 'f v', TH: 'th', DD: 't d', kk: 'k g', CH: 'ch sh j', SS: 's z', nn: 'n l', RR: 'r', aa: 'ah', E: 'eh', I: 'ee', O: 'oh', U: 'oo w' };

const VOWEL = new Set(['aa', 'E', 'I', 'O', 'U']);
// English spelling to mouth shapes: longest match first. Good enough for a mouth (not a dictionary): silent letters are
// mostly harmless because the mouth only has to look right, and the sound itself comes from the voice.
const RULES = [
  ['tion', ['SS', 'CH', 'aa', 'nn']], ['igh', ['aa', 'I']], ['ough', ['O']], ['augh', ['aa']], ['eigh', ['E', 'I']],
  ['th', ['TH']], ['sh', ['CH']], ['ch', ['CH']], ['ph', ['FF']], ['wh', ['U']], ['ck', ['kk']], ['ng', ['nn']], ['qu', ['kk', 'U']],
  ['oo', ['U']], ['ee', ['I']], ['ea', ['I']], ['ou', ['aa', 'U']], ['ow', ['O', 'U']], ['oi', ['O', 'I']], ['oy', ['O', 'I']],
  ['ai', ['E', 'I']], ['ay', ['E', 'I']], ['oa', ['O']], ['au', ['aa']], ['aw', ['aa']], ['ew', ['I', 'U']], ['ie', ['I']], ['ue', ['U']],
  ['a', ['aa']], ['e', ['E']], ['i', ['I']], ['o', ['O']], ['u', ['aa']], ['y', ['I']],
  ['b', ['PP']], ['m', ['PP']], ['p', ['PP']], ['f', ['FF']], ['v', ['FF']], ['d', ['DD']], ['t', ['DD']],
  ['k', ['kk']], ['c', ['kk']], ['g', ['kk']], ['q', ['kk']], ['x', ['kk', 'SS']], ['j', ['CH']], ['s', ['SS']], ['z', ['SS']],
  ['n', ['nn']], ['l', ['nn']], ['r', ['RR']], ['w', ['U']], ['h', []],
];
const NUM = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'];

/* the mouth shapes for one word */
export function wordVisemes(word) {
  let w = word.toLowerCase().replace(/[0-9]/g, d => ' ' + NUM[+d] + ' ').replace(/[^a-z]/g, '');
  if (w.length > 3 && w.endsWith('e') && !/[aeiouy]e$/.test(w)) w = w.slice(0, -1);   // silent e
  const out = [];
  for (let i = 0; i < w.length;) {
    if (i > 0 && w[i] === w[i - 1] && !'aeiou'.includes(w[i])) { i++; continue; }  // doubled consonant: one shape
    const r = RULES.find(([k]) => w.startsWith(k, i)); i += r[0].length;
    for (const v of r[1]) if (out[out.length - 1] !== v) out.push(v);
  }
  return out;
}

/* A typed line -> { events: [{v, t0, t1, word}], words: [{text, t0, t1, at, stress}], brows: [...], duration }.
   rate 1 = everyday talking speed (about 3 words a second). */
export function lineTimeline(text, { rate = 1 } = {}) {
  const k = 1 / Math.max(0.3, rate), events = [], words = [], brows = [];
  let t = 0.08 * k;   // a breath before the first word
  const re = /([A-Za-z0-9'*]+)|([,;:]|[.!?]+|\s+-\s+)/g; let m, sentence = [];
  const close = (end) => {   // brows for the sentence just finished
    if (!sentence.length) return;
    const first = sentence[0], last = sentence[sentence.length - 1];
    brows.push({ t0: first.t0, t1: Math.min(first.t1, first.t0 + 0.45 * k), inner: 0.22, outer: 0.15 });
    if (end.includes('?')) brows.push({ t0: last.t0 - 0.1 * k, t1: last.t1 + 0.35 * k, inner: 0.55, outer: 0.35 });
    for (const w of sentence) if (w.stress || end.includes('!')) brows.push({ t0: w.t0, t1: w.t1, inner: w.stress ? 0.45 : 0.3, outer: w.stress ? 0.4 : 0.25 });
    sentence = [];
  };
  while ((m = re.exec(text))) {
    if (m[2]) { const p = m[2].trim(); t += (/[.!?]/.test(p) ? 0.42 : 0.24) * k; if (/[.!?]/.test(p)) close(p); continue; }
    const raw = m[1], stress = /^\*.+\*$/.test(raw) || (raw.length > 1 && raw === raw.toUpperCase() && /[A-Z]/.test(raw));
    const vs = wordVisemes(raw); if (!vs.length) continue;
    const w0 = t;
    for (const v of vs) {
      const d = (VOWEL.has(v) ? 0.12 : v === 'PP' ? 0.085 : 0.07) * k * (stress && VOWEL.has(v) ? 1.3 : 1);
      events.push({ v, t0: t, t1: t + d, word: words.length, stress }); t += d;
    }
    const w = { text: raw.replace(/\*/g, ''), t0: w0, t1: t, at: m.index, stress }; words.push(w); sentence.push(w);
    t += 0.035 * k;
  }
  close('.');
  return { events, words, brows, duration: t + 0.15 * k, rate };
}

const smooth = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);

/* weights of the ARKit shapes at time t (seconds on the line's own clock); gain scales the mouth (loudness), 0..1 */
export function sampleLine(tl, t, gain = 1) {
  const out = Object.fromEntries(SHAPES.map(s => [s, 0]));
  // each mouth shape fades in a little before its sound and out a little after (coarticulation): neighbours blend
  let total = 0; const mix = {};
  for (const e of tl.events) {
    const r = Math.min(0.06, (e.t1 - e.t0) * 0.7), lead = r * (e.v === 'PP' ? 0.6 : 1);
    if (t < e.t0 - lead || t > e.t1 + r) continue;
    const w = Math.min(smooth((t - (e.t0 - lead)) / (2 * lead || 1)), smooth(((e.t1 + r) - t) / (2 * r || 1)));
    if (w <= 0) continue; total += w;
    for (const [k, v] of Object.entries(VISEMES[e.v])) mix[k] = (mix[k] || 0) + w * v * (e.stress && k === 'jawOpen' ? 1.15 : 1);
    mix['__' + e.v] = (mix['__' + e.v] || 0) + w;
  }
  const n = Math.max(1, total);
  for (const [k, v] of Object.entries(mix)) if (!k.startsWith('__')) out[k] = Math.min(1, v / n * (k.startsWith('mouthPress') ? 1 : gain));
  // brows: soft rise and fall
  for (const b of tl.brows) {
    const r = 0.12; if (t < b.t0 - r || t > b.t1 + r) continue;
    const w = Math.min(smooth((t - (b.t0 - r)) / r), smooth((b.t1 + r - t) / r));
    out.browInnerUp = Math.max(out.browInnerUp, b.inner * w);
    out.browOuterUpLeft = Math.max(out.browOuterUpLeft, b.outer * w); out.browOuterUpRight = Math.max(out.browOuterUpRight, b.outer * w);
  }
  return out;
}

/* weights of the baked viseme_* shapes at time t (for files that have those and no ARKit mouth shapes) */
export function sampleVisemes(tl, t, gain = 1) {
  const out = Object.fromEntries(Object.keys(VISEMES).map(v => ['viseme_' + v, 0])); let total = 0; const acc = {};
  for (const e of tl.events) {
    const r = Math.min(0.06, (e.t1 - e.t0) * 0.7); if (t < e.t0 - r || t > e.t1 + r) continue;
    const w = Math.min(smooth((t - (e.t0 - r)) / (2 * r)), smooth(((e.t1 + r) - t) / (2 * r))); if (w <= 0) continue;
    acc[e.v] = (acc[e.v] || 0) + w; total += w;
  }
  for (const [v, w] of Object.entries(acc)) out['viseme_' + v] = Math.min(1, w / Math.max(1, total) * gain);
  out.viseme_sil = Math.max(0, 1 - total);
  return out;
}

/* loudness of a sound, 100 frames a second, scaled so loud talking is about 1 (mono Float32Array samples) */
export function envelope(samples, sampleRate, fps = 100) {
  const hop = Math.max(1, Math.round(sampleRate / fps)), n = Math.ceil(samples.length / hop), env = new Float32Array(n);
  for (let f = 0; f < n; f++) { let e = 0; const a = f * hop, b = Math.min(samples.length, a + hop); for (let i = a; i < b; i++) e += samples[i] * samples[i]; env[f] = Math.sqrt(e / Math.max(1, b - a)); }
  const sorted = Array.from(env).sort((x, y) => x - y), top = sorted[Math.floor(sorted.length * 0.95)] || 1e-9;
  for (let f = 0; f < n; f++) env[f] = Math.min(1.5, env[f] / top);
  return { env, fps };
}

/* talking stretches of a sound: frames over the threshold, short gaps (under 0.12 s) bridged, blips (under 0.06 s) dropped */
export function voiced({ env, fps }, threshold = 0.12) {
  const segs = []; let s = -1;
  for (let f = 0; f <= env.length; f++) {
    const on = f < env.length && env[f] > threshold;
    if (on && s < 0) s = f; if (!on && s >= 0) { segs.push([s / fps, f / fps]); s = -1; }
  }
  const merged = [];
  for (const g of segs) { const p = merged[merged.length - 1]; if (p && g[0] - p[1] < 0.12) p[1] = g[1]; else merged.push(g.slice()); }
  return merged.filter(([a, b]) => b - a >= 0.06);
}

/* Fit a line's timeline onto a sound: the line's talking time (pauses left out) is spread over the sound's talking time,
   in order, so word n lands on the n-th part of the talking. Returns a timeline on the sound's clock plus the loudness. */
export function fitToSound(tl, env) {
  const segs = voiced(env); if (!segs.length || !tl.events.length) return { ...tl, env };
  const talkT = segs.reduce((a, [x, y]) => a + (y - x), 0);
  // line clock -> fraction of the line's talking
  const spans = tl.words.map(w => [w.t0, w.t1]), lineTalk = spans.reduce((a, [x, y]) => a + (y - x), 0) || 1;
  const frac = t => { let a = 0; for (const [x, y] of spans) { if (t <= x) break; a += Math.min(t, y) - x; } return a / lineTalk; };
  const toSound = t => { let left = frac(t) * talkT; for (const [x, y] of segs) { if (left <= y - x + 1e-9) return x + left; left -= y - x; } return segs[segs.length - 1][1]; };
  const map = o => ({ ...o, t0: toSound(o.t0), t1: Math.max(toSound(o.t1), toSound(o.t0) + 0.03) });
  return { events: tl.events.map(map), words: tl.words.map(map), brows: tl.brows.map(map), duration: env.env.length / env.fps, rate: tl.rate, env, segs };
}

/* mouth gain at time t from the loudness (closes the mouth in silences, opens wider when loud) */
export function gainAt(fit, t) {
  if (!fit.env) return 1;
  const { env, fps } = fit.env, f = Math.min(env.length - 1, Math.max(0, Math.round(t * fps)));
  let m = 0; for (let i = Math.max(0, f - 3); i <= Math.min(env.length - 1, f + 3); i++) m = Math.max(m, env[i]);
  return Math.min(1.15, 0.25 + 0.9 * Math.min(1, m * 1.4)) * (m < 0.06 ? m / 0.06 : 1);
}
