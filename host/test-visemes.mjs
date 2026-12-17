/* Speech mouth shapes (mf-visemes.mjs) and the speech candidate file: run with node --test host/test-visemes.mjs */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { VISEMES, SHAPES, wordVisemes, lineTimeline, sampleLine, sampleVisemes, envelope, voiced, fitToSound, gainAt } from './public/mf-visemes.mjs';

const here = new URL('.', import.meta.url);
const table = JSON.parse(readFileSync(new URL('../tools/lifeucate/speech/visemes.json', here))).visemes;

test('the Workbench table is the same as the one baked into files', () => {
  assert.deepEqual(VISEMES, table);
  assert.deepEqual(Object.keys(VISEMES), ['sil', 'PP', 'FF', 'TH', 'DD', 'kk', 'CH', 'SS', 'nn', 'RR', 'aa', 'E', 'I', 'O', 'U']);
});

test('words become mouth shapes', () => {
  assert.deepEqual(wordVisemes('mom'), ['PP', 'O', 'PP']);
  assert.deepEqual(wordVisemes('food'), ['FF', 'U', 'DD']);
  assert.deepEqual(wordVisemes('she'), ['CH', 'E']);
  assert.deepEqual(wordVisemes('the'), ['TH', 'E']);
  assert.ok(wordVisemes('Hello!').includes('O'));
  assert.deepEqual(wordVisemes('...'), []);
});

test('a line plays in order, closes for m/b/p and opens for ah', () => {
  const tl = lineTimeline('Bob, play ball!');
  for (let i = 1; i < tl.events.length; i++) assert.ok(tl.events[i].t0 >= tl.events[i - 1].t1 - 1e-9);
  const pp = tl.events.find(e => e.v === 'PP'), aa = tl.events.find(e => e.v === 'aa');
  const atP = sampleLine(tl, (pp.t0 + pp.t1) / 2), atA = sampleLine(tl, (aa.t0 + aa.t1) / 2);
  assert.ok(atP.mouthPressLeft > 0.3 && atP.jawOpen < 0.35, JSON.stringify(atP));
  assert.ok(atA.jawOpen > 0.5, JSON.stringify(atA));
  for (const w of [atP, atA]) for (const [k, v] of Object.entries(w)) { assert.ok(SHAPES.includes(k)); assert.ok(v >= 0 && v <= 1, k + ' ' + v); }
  const end = sampleLine(tl, tl.duration + 1); assert.ok(Object.values(end).every(v => v === 0), 'rest after the line');
});

test('brows lift at the end of a question and on a stressed word', () => {
  const q = lineTimeline('Are you ready?'), last = q.words.at(-1);
  assert.ok(sampleLine(q, last.t1).browInnerUp > 0.4);
  const s = lineTimeline('That was really GREAT and fun'), w = s.words.find(x => x.text === 'GREAT'), mid = s.words.find(x => x.text === 'really');
  assert.ok(sampleLine(s, (w.t0 + w.t1) / 2).browInnerUp > sampleLine(s, (mid.t0 + mid.t1) / 2).browInnerUp + 0.2);
});

test('baked viseme_* weights sum to about one', () => {
  const tl = lineTimeline('Hi there'), e = tl.events[1], w = sampleVisemes(tl, (e.t0 + e.t1) / 2);
  const sum = Object.values(w).reduce((a, b) => a + b, 0); assert.ok(sum > 0.95 && sum < 1.05, String(sum));
  assert.ok(w['viseme_' + e.v] > 0.5);
});

test('fitted to a sound: words land in the talking and the mouth shuts in the gap', () => {
  const sr = 16000, s = new Float32Array(sr * 3);   // talk 0.2-1.0 s, silence, talk 1.6-2.6 s
  for (let i = 0; i < s.length; i++) { const t = i / sr; if ((t > 0.2 && t < 1.0) || (t > 1.6 && t < 2.6)) s[i] = 0.3 * Math.sin(2 * Math.PI * 180 * t); }
  const env = envelope(s, sr), segs = voiced(env);
  assert.equal(segs.length, 2); assert.ok(Math.abs(segs[0][0] - 0.2) < 0.03 && Math.abs(segs[1][1] - 2.6) < 0.03);
  const fit = fitToSound(lineTimeline('one two three four'), env);
  for (const w of fit.words) assert.ok(segs.some(([a, b]) => w.t0 >= a - 0.02 && w.t0 <= b + 0.02), JSON.stringify(w));
  assert.ok(gainAt(fit, 1.3) < 0.05 && gainAt(fit, 0.6) > 0.8);
});

test('the speech candidate has the shapes and the same rest shape as milo_v5_face', { skip: !existsSync(new URL('public/models/data/milo_v5_speech.glb', here)) }, () => {
  const read = f => { const b = readFileSync(new URL('public/models/data/' + f, here)); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))); };
  const g = read('milo_v5_speech.glb'), base = read('milo_v5_face.glb');
  const body = g.meshes.find(m => m.name === 'body'), names = body.extras.targetNames;
  for (const k of ['mouthFunnel', 'mouthPucker', 'mouthStretchLeft', 'mouthStretchRight', 'mouthPressLeft', 'mouthPressRight', 'mouthRollLower', ...Object.keys(VISEMES).map(v => 'viseme_' + v)])
    assert.ok(names.includes(k), k);
  assert.equal(body.primitives[0].targets.length, names.length);
  assert.deepEqual(names.slice(0, 18), base.meshes.find(m => m.name === 'body').extras.targetNames, 'the 18 approved shapes are kept, in order');
  const P = (gl, m) => gl.accessors[gl.meshes.find(x => x.name === m).primitives[0].attributes.POSITION];
  assert.deepEqual([P(g, 'body').count, P(g, 'body').min, P(g, 'body').max], [P(base, 'body').count, P(base, 'body').min, P(base, 'body').max]);
  assert.deepEqual(g.nodes.find(n => n.extras?.faceRig).extras.faceRig.visemes, table);
});
