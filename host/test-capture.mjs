// Capture page (Samsung / any phone, 2026-12-06; first use: the owner's children): the orbit maths, and that a private
// capture build never sends its photos to Claude, keeps its views from the phone's compass, never goes to the three-API
// review and leaves nothing but a cost record on the public mf-gen-jobs branch.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { mkdtempSync, writeFileSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import jpeg from 'jpeg-js';
import { aim, rel, gap, sharpness, coverage, wanted, pickViews, ringAt, ringOf, LOW_HOW, FLIP_NEED, DOME_BANDS, sweepRate, pace, missing, side, nearestGap, skipped, summary, arrowFor, domePatches, coverage as cov2, NEED, light, framing, plainSubject, videoTimes, pickVideoFrames } from './public/capture/capture-core.mjs';
import { gpuJob, keptJob, whyFailed } from '../tools/app_builds.mjs';

test('orbit maths: phone aim, angle round the subject, coverage, auto shutter, view picking', () => {
  const north = aim(0, 90, 0); assert.ok(Math.abs(north.heading) < 1e-6 && Math.abs(north.pitch) < 1e-6, 'upright phone looks level, north');
  const east = aim(270, 90, 0); assert.ok(Math.abs(east.heading - 90) < 1e-6, 'turning right (clockwise) adds 90');
  assert.ok(Math.abs(aim(0, 45, 0).pitch + 45) < 1e-6, 'tilted down 45');
  assert.equal(rel(10, 350), 20); assert.equal(gap(350, 10), 20);
  const blur = new Float32Array(100 * 100).fill(128), sharp = blur.map((_, i) => ((i % 100) + Math.floor(i / 100)) % 2 ? 255 : 0);
  assert.ok(sharpness(sharp, 100, 100) > 1000 * sharpness(blur, 100, 100) + 1000);
  const frames = Array.from({ length: 36 }, (_, i) => ({ rel: i * 10, pitch: 0, sharp: 100 + i }));
  assert.equal(coverage(frames).level, 1); assert.equal(coverage(frames).high, 0);
  assert.equal(wanted(frames, 5, 0, 10), false); assert.equal(wanted(frames, 5, -40, 10), true, 'the high ring is still empty');
  const holed = [{ rel: 8, pitch: 0 }, { rel: 21, pitch: 0 }];   // the 10-20 segment was skipped (a blurry frame)
  assert.equal(wanted(holed, 15, 0, 10), true, 'walking back fills a grey segment between two photos less than a step apart');
  assert.equal(wanted(holed, 9, 0, 10), false, 'but never repeats a photo that already fills its segment');
  assert.equal(wanted(holed, 20.5, 0, 10), false, 'or sits right beside one');
  assert.deepEqual(pickViews(frames), { front: 35, right: 11, back: 20, left: 29 }, 'sharpest frame within 25 deg of each view');
  assert.deepEqual(Object.keys(pickViews([{ pitch: 0 }, { pitch: 0 }, { pitch: 0 }, { pitch: 0 }])).sort(), ['back', 'front', 'left', 'right'], 'no compass: spread evenly');
});

test('live guidance: pace, dead band, gaps in words, skipped angles, end-of-capture check (truck scan 2026-12-08)', () => {
  assert.equal(ringAt(-21, 0), 0, 'just past -20 stays on the outer circle it was filling'); assert.equal(ringAt(-27, 0), 1); assert.equal(ringAt(-18, 1), 1); assert.equal(ringAt(-10, 1), 0); assert.equal(ringAt(-30), 1);
  const walk = (degPerS) => Array.from({ length: 11 }, (_, i) => ({ t: i * 100, heading: (350 + degPerS * i / 10) % 360 }));
  assert.ok(Math.abs(sweepRate(walk(10)) - 10) < 0.01, 'crosses 0 degrees cleanly'); assert.equal(pace(sweepRate(walk(10)), 10), 'good');
  assert.equal(pace(sweepRate(walk(20)), 10), 'good', 'two steps a second is fine (2026-12-10)'); assert.equal(pace(sweepRate(walk(25)), 10), 'slow'); assert.equal(pace(sweepRate(walk(40)), 10), 'fast');
  assert.equal(pace(15, 10, 0.4), 'slow', 'blur while moving says slow down'); assert.equal(pace(2, 10, 0.3), 'good', 'blur while standing still is focus or a plain background, not speed');
  const shaky = Array.from({ length: 49 }, (_, i) => ({ t: i * 16.7, heading: 100 + i * 0.1 + (i % 2 ? 2 : -2) }));
  assert.ok(sweepRate(shaky) < 10, 'hand shake / compass noise does not read as walking fast (coffee table centrepiece 2026-12-10)');
  assert.equal(sweepRate(walk(30).map(s => ({ ...s, pitch: -80 }))), 0, 'pointing straight down: no pace judged');
  const ring = new Array(36).fill(1); for (const i of [34, 35, 0, 1, 2, 18]) ring[i] = 0;
  assert.deepEqual(missing(ring), [[340, 390], [180, 190]], 'a gap across the start stays one piece, biggest first');
  assert.deepEqual(missing(new Array(36).fill(0)), [[0, 360]]); assert.equal(side(365), 'front'); assert.equal(side(100), 'right side'); assert.equal(side(225), 'back-left');
  assert.equal(nearestGap(ring, 170, 1), 15); assert.equal(nearestGap(ring, 170, -1), -15, 'walking the other way: the same gap is behind'); assert.equal(nearestGap(new Array(36).fill(1), 0), null);
  // the real truck capture: photo 11 landed 125 degrees round from photo 10 (frames 0-10 at chest height)
  const truck = [[0, -19], [358, -20], [11, -24], [332, -22], [330, -20], [327, -20], [336, -20], [302, -20], [303, -20], [299, -19], [295, -20]].map(([rel, pitch]) => ({ rel, pitch, ring: 0 }));
  assert.equal(skipped(truck, { rel: 170, pitch: -19, ring: 0 }, 8), 125); assert.equal(skipped(truck, { rel: 288, pitch: -19, ring: 0 }, 8), 0, 'the next step along is fine');
  const s = summary(truck, 'vehicle', { blurry: 5, skips: 1 });
  assert.equal(s.ready, false); assert.ok(s.items.some(i => /From above: 0%.*roof, hood and bed/.test(i.text)), 'tells a vehicle to go over the roof');
  assert.ok(s.items.some(i => /Missing: .*back/.test(i.text))); assert.ok(s.items.some(i => /5 blurry/.test(i.text)));
  const full = [...Array.from({ length: 45 }, (_, i) => ({ rel: i * 8, pitch: 0, ring: 0 })), ...Array.from({ length: 45 }, (_, i) => ({ rel: i * 8, pitch: -35, ring: 1 }))];
  const v2 = summary(full, 'vehicle');
  assert.equal(v2.ready, false, 'chest + above is not enough since 2026-12-10: the low lap is missing');
  assert.ok(v2.items.some(i => /From low down: 0%.*bumpers.*wheel wells/.test(i.text)), 'tells a vehicle to crouch for the bumpers and wheel wells');
  const lowLap = Array.from({ length: 45 }, (_, i) => ({ rel: i * 8, pitch: 15, ring: 2 }));
  assert.equal(summary([...full, ...lowLap], 'vehicle').ready, true);
  assert.equal(summary(full.map(f => ({ ...f, rel: NaN })), 'object').ready, false, 'no compass: cannot say it is complete');
});

test('capture build: Claude sees the photos (2026-12-10), compass views kept, still off the public GitHub copy', async () => {
  const up = mkdtempSync(join(tmpdir(), 'mf-cap-up-')), gen = mkdtempSync(join(tmpdir(), 'mf-cap-gen-'));
  process.env.MF_UPLOAD_DIR = up; process.env.MF_GEN_DIR = gen; delete process.env.MF_GITHUB_TOKEN;
  const seen = [];
  const fake = http.createServer(async (req, res) => { let b = ''; for await (const c of req) b += c; seen.push(JSON.parse(b));
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ id: 'msg_1', type: 'message', role: 'assistant', model: 'claude-opus-5-5', stop_reason: 'end_turn', usage: { input_tokens: 1, output_tokens: 1 },
      content: [{ type: 'text', text: JSON.stringify({ name: 'Girl, 9', kind: 'character', purpose: '', length_m: 0, height_m: 1.33, size_basis: 'typical 9-year-old', best_photo: 0, photo_reason: '', photos: [], summary: 'avatar' }) }] })); });
  await new Promise(r => fake.listen(0, '127.0.0.1', r));
  process.env.ANTHROPIC_API_KEY = 'test-key'; process.env.ANTHROPIC_BASE_URL = `http://127.0.0.1:${fake.address().port}`;
  try {
    const { createBuild } = await import('./builds.mjs');
    const img = jpeg.encode({ width: 8, height: 8, data: Buffer.alloc(8 * 8 * 4, 200) }, 90).data, names = [];
    for (let i = 0; i < 4; i++) { const n = `2026-12-06T20-00-0${i}-000Z_cap-20261206200000-ab12_00${i}.jpg`; writeFileSync(join(up, n), img);
      writeFileSync(join(up, n + '.meta.json'), JSON.stringify({ original: n, type: 'image/jpeg', private: true, capture: { session: 'cap-20261206200000-ab12', i } })); names.push(n); }
    let [code, out] = await createBuild({ instruction: 'make a full-body avatar of my daughter, 9 years old', uploads: names, labels: ['front', 'right', 'back', 'left'], private: true, faces: 300000, rig: 'humanoid', capture: { session: 'cap-20261206200000-ab12', frames: 40 } });
    assert.equal(code, 200, JSON.stringify(out));
    const job = JSON.parse(readFileSync(join(gen, out.job.id, 'job.json'), 'utf8'));
    assert.equal(job.private, true); assert.deepEqual(Object.keys(job.views).sort(), ['back', 'front', 'left', 'right']); assert.equal(job.capture.frames, 40);
    assert.ok(seen.length >= 1 && JSON.stringify(seen.at(-1).messages).includes('"image"'), 'Edgar 2026-12-10: the reviewers see captures too');
    // a private photo ticked on the Uploads screen keeps the build private even without the flag
    [code, out] = await createBuild({ instruction: 'make my daughter', uploads: names.slice(0, 1) });
    assert.equal(code, 200); assert.equal(JSON.parse(readFileSync(join(gen, out.job.id, 'job.json'), 'utf8')).private, true);
    // the builder: no names or words in the public copy, no review, no model kept on mf-gen-jobs
    const b = { id: job.id, name: job.name, instruction: job.instruction, private: true, kind: 'character', views: job.views, photos: job.inputs.map(x => ({ n: x.n, ext: x.ext })), faces: 300000 };
    const g = gpuJob(b, 'app_x_a1'), k = keptJob(g);
    assert.equal(g.model, 'hunyuan3d_2mv'); assert.ok(!JSON.stringify(g).includes('daughter'), 'GPU job carries no words'); assert.ok(!JSON.stringify(k).includes('daughter') && !k.images && !k.views, 'kept copy: no photos list, no words');
    assert.equal(keptJob(gpuJob({ ...b, private: false }, 'n')).app_build.instruction, job.instruction, 'ordinary builds keep everything as before');
    // Fine build (2026-12-07): every photo, full size, no Claude photo, photogrammetry job, private everywhere
    const many = [];
    for (let i = 0; i < 14; i++) { const n = `2026-12-07T15-15-${String(i).padStart(2, '0')}-000Z_cap-20261207151500-cd34_0${i}.jpg`; writeFileSync(join(up, n), img);
      writeFileSync(join(up, n + '.meta.json'), JSON.stringify({ original: n, type: 'image/jpeg', private: true, capture: { session: 'cap-20261207151500-cd34', i } })); many.push(n); }
    assert.equal((await createBuild({ instruction: 'make a full-body avatar of my daughter', fine: true, uploads: many.slice(0, 5) }))[0], 400, 'too few photos for a fine build');
    const n0 = seen.length;
    [code, out] = await createBuild({ instruction: 'make a full-body avatar of my daughter', fine: true, mode: 'person', front: many[3], uploads: many, faces: 300000, rig: 'humanoid', capture: { session: 'cap-20261207151500-cd34', frames: 14 } });
    assert.equal(code, 200, JSON.stringify(out));
    // a second tap with the same photos (Emerie's scan queued two identical $3 builds) gets the first build back
    const [c2, o2] = await createBuild({ instruction: 'make a full-body avatar of my daughter', fine: true, mode: 'person', front: many[3], uploads: [...many].reverse(), faces: 300000 });
    assert.equal(c2, 200); assert.equal(o2.job.id, out.job.id, 'same photos again = same build, no second GPU job'); assert.equal(o2.again, true);
    const fj = JSON.parse(readFileSync(join(gen, out.job.id, 'job.json'), 'utf8'));
    assert.equal(fj.type, 'photogrammetry'); assert.equal(fj.private, true); assert.equal(fj.inputs.length, 14); assert.equal(fj.front, 3); assert.equal(fj.mode, 'person');
    assert.deepEqual(readFileSync(join(gen, out.job.id, 'input_5.jpg')), img, 'photos go at full size, unchanged');
    const fineAsk = JSON.stringify(seen.slice(n0)[0].messages); assert.equal((fineAsk.match(/"image"/g) || []).length, 4, 'Claude sees four photos spread round the subject');
    assert.ok(!readdirSync(join(gen, out.job.id)).some(n => n.startsWith('peek_')), 'the small copies for Claude are deleted');
    const fb = { id: fj.id, name: fj.name, type: 'photogrammetry', private: true, mode: 'person', front: 3, kind: fj.kind, photos: fj.inputs.map(x => ({ n: x.n, ext: x.ext })), faces: 300000 };
    const fg = gpuJob(fb, 'app_f_a1'), fk = keptJob(fg);
    assert.equal(fg.model, 'colmap_mvs'); assert.equal(fg.capture_mode, true); assert.equal(fg.images.length, 14); assert.equal(fg.front, 'photo_3.jpg');
    assert.ok(!JSON.stringify(fg).includes('daughter') && !JSON.stringify(fk).includes('daughter') && !fk.images, 'no words in the GPU job or the kept copy');
    // an object turned over (2026-12-10): its own photos go to img_flip as a second solve; 12+ needed; never for a person
    const flips = [];
    for (let i = 0; i < 13; i++) { const n = `2026-12-10T03-00-${String(i).padStart(2, '0')}-000Z_cap-20261210030000-ef56_flip_0${i}.jpg`; writeFileSync(join(up, n), img);
      writeFileSync(join(up, n + '.meta.json'), JSON.stringify({ original: n, type: 'image/jpeg', private: true, capture: { session: 'cap-20261210030000-ef56', i, pass: 2 } })); flips.push(n); }
    const [c3, o3] = await createBuild({ instruction: 'make a pink slide', fine: true, mode: 'object', front: many[0], uploads: many, flip: flips, capture: { session: 'cap-20261210030000-ef56', frames: 27 } });
    assert.equal(c3, 200, JSON.stringify(o3)); assert.equal(o3.job.flip_photos, 13);
    const oj = JSON.parse(readFileSync(join(gen, o3.job.id, 'job.json'), 'utf8'));
    assert.equal(oj.inputs.filter(x => x.flip).length, 13); assert.equal(oj.inputs.length, 27);
    const og = gpuJob({ id: oj.id, type: 'photogrammetry', private: true, mode: 'object', front: 0, photos: oj.inputs.map(x => ({ n: x.n, ext: x.ext, flip: x.flip })) }, 'app_o_a1');
    assert.equal(og.images.length, 14); assert.equal(og.flip_images.length, 13); assert.ok(!og.images.some(f => og.flip_images.includes(f)), 'the two captures stay apart');
    assert.equal(og.max_pod_s, 10800, 'two solves get a longer pod life'); assert.ok(!keptJob(og).flip_images, 'kept copy lists no photos');
    const [c4, o4] = await createBuild({ instruction: 'make a mug', fine: true, mode: 'object', uploads: many, flip: flips.slice(0, 5), capture: { session: 'cap-20261210031000-gh78', frames: 19 } });
    assert.equal(c4, 200); assert.ok(!o4.job.flip_photos, 'fewer than 12 turned-over photos: not used');
    const [c5, o5] = await createBuild({ instruction: 'make my daughter', fine: true, mode: 'person', uploads: many.slice(1), flip: flips, capture: { session: 'cap-20261210032000-ij90', frames: 27 } });
    assert.equal(c5, 200); assert.ok(!o5.job.flip_photos, 'a person is never merged from a turned-over capture');
  } finally { fake.close(); delete process.env.ANTHROPIC_API_KEY; delete process.env.ANTHROPIC_BASE_URL; }
});

test('arrows and coverage paint (2026-12-10)', () => {
  const at = (rel, ring = 0) => ({ rel, pitch: ring ? -35 : 0, ring });
  const some = [0, 10, 20, 30].map(r => at(r));
  const c = cov2(some);
  assert.equal(arrowFor(c, 35, 0, NEED.object, 1).kind, 'left', 'gap at a bigger angle: walk left round it');
  assert.equal(arrowFor(c, 35, 0, NEED.object, 1).colour, 'green');
  assert.equal(arrowFor(c, 5, 0, NEED.object, -1).kind, 'right', 'nearest gap is at 355 (behind the start)');
  assert.equal(arrowFor(c, 5, 0, NEED.object, 1).colour, 'orange', 'walking the other way: go back');
  assert.equal(arrowFor(c, 45, 0).kind, 'hold', 'standing in a grey section: hold steady');
  assert.equal(arrowFor(c, 35, 1).kind, 'down', 'outer circle not done: lower the phone');
  const full = cov2(Array.from({ length: 36 }, (_, i) => at(i * 10 + 5)));
  assert.equal(arrowFor(full, 0, 0).kind, 'up', 'outer done: go up for the inner circle');
  const both = cov2([...Array.from({ length: 36 }, (_, i) => at(i * 10 + 5)), ...Array.from({ length: 36 }, (_, i) => at(i * 10 + 5, 1))]);
  assert.equal(arrowFor(both, 0, 1).kind, 'down', 'chest and above done: go low');
  assert.match(arrowFor(both, 0, 1).text, /tilted up/);
  assert.equal(arrowFor(both, 0, 1, NEED.scene).kind, 'done', 'a scene has no low lap');
  const all = cov2([...Array.from({ length: 36 }, (_, i) => at(i * 10 + 5)), ...Array.from({ length: 36 }, (_, i) => at(i * 10 + 5, 1)), ...Array.from({ length: 36 }, (_, i) => ({ rel: i * 10 + 5, pitch: 20, ring: 2 }))]);
  assert.equal(arrowFor(all, 0, 2).kind, 'done');
  const p = domePatches(0, 20);
  assert.ok(p.length > 20 && p.length < 72, 'only patches facing the camera are drawn');
  const front = p[p.length - 1]; assert.ok(front.i === 0 || front.i === 35, 'the patch nearest the camera is the section it is at');
  assert.ok(p.every(q => q.pts.every(([x, y]) => Math.abs(x) <= 1.001 && Math.abs(y) <= 1.001)));
  const left = domePatches(0, 10).find(q => q.ring === 0 && q.i === 6);   // 60-65 deg = a section to the walker's left
  assert.ok(left.pts[0][0] < 0, 'sections at a bigger angle are drawn on the left, the way the arrow points');
});

test('light, framing, plain subjects, walk-round video frames, plain failure words (2026-12-10)', () => {
  const W = 80, H = 60, img = f => { const g = new Float32Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) g[y * W + x] = f(x, y); return g; };
  assert.equal(light(img(() => 20)).verdict, 'dark');
  assert.equal(light(img(() => 255)).verdict, 'bright');
  assert.equal(light(img((x, y) => 60 + ((x + y) % 2) * 120)).verdict, 'ok');
  const checker = (x0, x1, y0, y1) => img((x, y) => x >= x0 && x < x1 && y >= y0 && y < y1 ? ((x + y) % 2) * 255 : 128);
  assert.equal(framing(checker(30, 50, 20, 40), W, H).off, null, 'subject in the middle');
  assert.equal(framing(checker(0, 12, 20, 40), W, H).off, 'left', 'subject at the left edge');
  assert.equal(framing(checker(68, 80, 20, 40), W, H).off, 'right');
  assert.equal(framing(checker(30, 50, 50, 60), W, H).off, 'down');
  const flat = framing(img(() => 128), W, H); assert.ok(flat.plain && flat.off === null, 'a plain wall says nothing about sides');
  assert.equal(plainSubject(Array.from({ length: 10 }, () => ({ sharp: 12 }))), true);
  assert.equal(plainSubject(Array.from({ length: 10 }, (_, i) => ({ sharp: 200 + i }))), false);
  assert.equal(plainSubject([{ sharp: 1 }, { sharp: 1 }]), false, 'too few photos to judge');
  const t = videoTimes(60, 2.5, 3, 200); assert.equal(t.length, 450); assert.ok(t[0] > 0 && t[t.length - 1] < 60);
  assert.equal(videoTimes(600, 2.5, 3, 200).length, 600, 'a long video still gives at most 200 photos x 3 tries');
  assert.deepEqual(videoTimes(0), []);
  // a 10 s walk: sharp frames everywhere except a shaky stretch at 4-5 s
  const samples = videoTimes(10, 2.5, 3).map((tt, i) => ({ t: tt, sharp: tt > 4 && tt < 5 ? 20 : 300 + (i % 3) * 10 }));
  const kept = pickVideoFrames(samples, { fps: 2.5 });
  assert.ok(kept.length >= 22 && kept.length <= 25, 'about 2.5 a second: ' + kept.length);
  assert.ok(kept.every(s => s.sharp >= 300), 'the shaky moment is dropped');
  assert.ok(kept.every((s, i) => !i || s.t > kept[i - 1].t), 'in time order');
  assert.equal(pickVideoFrames(samples, { fps: 2.5, max: 10 }).length, 10);
  const tb = 'Traceback (most recent call last):\n  File "pod_colmap.py", line 1\nRuntimeError: FEATURELESS: only 9 of 72 photos lined up (300 matched points). Lay a newspaper under it.';
  assert.match(whyFailed(tb), /^The photos did not line up, so the GPU stopped early to save money: only 9 of 72 photos lined up/);
  assert.match(whyFailed('CUDA unknown error'), /^The GPU builder did not finish: CUDA unknown error/);
  assert.match(whyFailed(null), /no model came back/);
});

test('low lap and turned-over pass (2026-12-10, Edgar: "Why doesn\'t it ask for under?")', () => {
  assert.equal(ringOf(15), 2, 'tilted up = the low circle'); assert.equal(ringOf(0), 0); assert.equal(ringOf(-30), 1);
  assert.equal(ringAt(6, 0), 0, 'dead band: just past +8 stays on the middle circle'); assert.equal(ringAt(14, 0), 2);
  assert.equal(ringAt(5, 2), 2, 'and the low circle holds until +3'); assert.equal(ringAt(1, 2), 0);
  assert.equal(ringAt(-22, 0), 0); assert.equal(ringAt(-26, 0), 1, 'the old -20 band is unchanged');
  const lap = (ring, pitch, pass = 1, n = 36) => Array.from({ length: n }, (_, i) => ({ rel: i * 10 + 5, pitch, ring, pass }));
  const c = coverage([...lap(0, 0), ...lap(2, 20)]);
  assert.equal(c.level, 1); assert.equal(c.low, 1); assert.equal(c.high, 0);
  assert.equal(wanted(lap(0, 0), 5, 20, 10, 36, 2), true, 'the low circle is still empty');
  // a turned-over pass is counted on its own and never fills the first capture's circles
  const flipped = lap(0, 0, 2);
  assert.equal(coverage(flipped, 36, 1).level, 0); assert.equal(coverage(flipped, 36, 2).level, 1);
  assert.equal(wanted([...lap(0, 0)], 5, 0, 10, 36, 0, 2), true, 'the turned-over capture starts with empty circles');
  assert.equal(skipped(lap(0, 0), { rel: 200, pitch: 0, ring: 0, pass: 2 }, 10), 0, 'its first photo is not a jump');
  assert.equal(pickViews([...flipped, ...lap(0, 0)]).front >= 36, true, 'the quick build views come from the standing capture');
  // the check, per kind
  const three = [...lap(0, 0), ...lap(1, -35), ...lap(2, 20)];
  const obj = summary(three, 'object');
  assert.equal(obj.ready, true, 'three laps are enough to build');
  assert.ok(obj.items.some(i => i.optional && /Turn the object over/.test(i.text)), 'an object is offered the turn-over pass');
  const objF = summary([...three, ...lap(0, 0, 2), ...lap(1, -35, 2)], 'object');
  assert.ok(objF.flipOk && objF.items.some(i => i.ok && /Turned over: 72 photos/.test(i.text)));
  const thin = summary([...three, ...lap(0, 0, 2, 10)], 'object');
  assert.equal(thin.ready, true, 'a thin turned-over pass never blocks the build'); assert.equal(thin.flipOk, false);
  const person = summary([...lap(0, 0), ...lap(1, -35)], 'person');
  assert.equal(person.ready, false); assert.ok(person.items.some(i => /knees.*chin and arms/.test(i.text)));
  assert.ok(!person.items.some(i => /Turn the object over/.test(i.text)), 'a person is never asked to turn over');
  assert.equal(summary([...lap(0, 0), ...lap(0, 0)].map((f, i) => ({ ...f, rel: (i * 5) % 360 })), 'scene').ready, true, 'a scene needs no low lap');
  for (const k of ['person', 'object', 'vehicle']) assert.ok(NEED[k].low > 0 && LOW_HOW[k], k + ' has a low lap');
  assert.ok(FLIP_NEED.photos >= 12);
  // the bowl: looking up from low down shows its low band
  const up = domePatches(0, -20);
  assert.ok(up.some(p => p.ring === 2), 'low band drawn'); assert.equal(DOME_BANDS.length, 3);
  assert.ok(up.every(q => q.pts.every(([x, y]) => Math.abs(x) <= 1.001 && Math.abs(y) <= 1.001)));
  const down = domePatches(0, 60), front = up.filter(p => p.ring === 2).pop();
  assert.ok(front.i === 0 || front.i === 35, 'the nearest low patch is the section the phone is at');
  assert.ok(down.length > 0);
});
