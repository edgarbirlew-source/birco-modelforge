import assert from 'node:assert/strict';
import { copyFile, mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Readable } from 'node:stream';
import { spawnSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import { test } from 'node:test';
import sharp from 'sharp';
import { cropBox, preprocessTurnaroundInput } from './turnaround_preprocessor.mjs';
import { gpuJob } from '../tools/app_builds.mjs';

const bbox = { xmin: 50, ymin: 100, xmax: 250, ymax: 900 };
const hit = { is_turnaround: true, front_view_bbox: bbox };
const miss = { is_turnaround: false, front_view_bbox: null };
const reply = data => ({ choices: [{ finish_reason: 'stop', message: { content: JSON.stringify(data) } }] });
const client = fn => ({ chat: { completions: { create: fn } } });
const square = (r, g, b) => ({ r, g, b });
async function sheet(path, metadata = {}) {
  const mark = await sharp({ create: { width: 350, height: 300, channels: 3, background: square(240, 10, 20) } }).png().toBuffer();
  await sharp({ create: { width: 600, height: 400, channels: 3, background: square(20, 240, 20) } })
    .composite([{ input: mark, left: 250, top: 50 }]).withMetadata(metadata).jpeg().toFile(path);
}
async function folder(t) {
  const dir = await mkdtemp(join(tmpdir(), 'mf-turnaround-test-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  return dir;
}
function dimensions(meta) { return { width: meta.width, height: meta.height }; }

test('crop math adds 5 percent per edge, clips safely, and rejects inverted/out-of-range boxes', () => {
  assert.deepEqual(cropBox(bbox, 600, 400), { left: 24, top: 24, width: 132, height: 352 });
  assert.deepEqual(cropBox({ xmin: 0, ymin: 0, xmax: 1000, ymax: 1000 }, 600, 400),
    { left: 0, top: 0, width: 600, height: 400 });
  for (const value of [null, {}, { ...bbox, xmin: -1 }, { ...bbox, xmax: 1 }, { ...bbox, xmax: '250' }])
    assert.equal(cropBox(value, 600, 400), null);
});

test('vision JSON and exact crop exclude the adjacent red panel; original is unchanged', async t => {
  const dir = await folder(t), input = join(dir, 'sheet.jpg');
  await sheet(input);
  const before = await readFile(input);
  const output = await preprocessTurnaroundInput('crop1', input, client(async request => {
    assert.equal(request.model, 'gpt-4o-mini');
    assert.equal(request.store, false);
    assert.deepEqual(request.response_format, { type: 'json_object' });
    assert.match(request.messages[0].content[1].image_url.url, /^data:image\/jpeg;base64,/);
    return reply(hit);
  }));
  assert.equal(output, join(dir, 'single_front_view_crop1.png'));
  assert.deepEqual(dimensions(await sharp(output).metadata()), { width: 132, height: 352 });
  const rgb = await sharp(output).removeAlpha().raw().toBuffer();
  for (let i = 0; i < rgb.length; i += 3) assert.ok(rgb[i + 1] > rgb[i] + 100);
  assert.deepEqual(await readFile(input), before);
});

test('EXIF rotated preview and output use the same coordinate frame', async t => {
  const dir = await folder(t), input = join(dir, 'rotated.jpg');
  await sheet(input, { orientation: 6 });
  const output = await preprocessTurnaroundInput('crop2', input, client(async req => {
    const bytes = Buffer.from(req.messages[0].content[1].image_url.url.split(',')[1], 'base64');
    assert.deepEqual(dimensions(await sharp(bytes).metadata()), { width: 400, height: 600 });
    return reply(hit);
  }));
  assert.notEqual(output, input);
  assert.deepEqual(dimensions(await sharp(output).metadata()), { width: 88, height: 528 });
});

test('non-sheet, invalid JSON, no clean front, refusal and provider error keep original', async t => {
  const dir = await folder(t), input = join(dir, 'ordinary.jpg');
  await sheet(input);
  for (const fn of [
    async () => reply(miss),
    async () => ({ choices: [{ finish_reason: 'stop', message: { content: 'broken' } }] }),
    async () => reply({ is_turnaround: true, front_view_bbox: null }),
    async () => reply({ is_turnaround: true, front_view_bbox: { ...bbox, xmin: -3 } }),
    async () => ({ choices: [{ finish_reason: 'stop', message: { refusal: 'no' } }] }),
    async () => { throw new Error('fake timeout'); }
  ]) assert.equal(await preprocessTurnaroundInput('none', input, client(fn)), input);
  assert.equal(await preprocessTurnaroundInput('../not-a-job', input, client(async () => reply(hit))), input);
  assert.equal(await preprocessTurnaroundInput('disabled', input, null), input);
});

test('Rodin keeps distinct photos and removes duplicate sheets; GPU handoff remains isolated', async t => {
  const dir = await folder(t), file = join(dir, 'sheet.jpg');
  await sheet(file);
  process.env.MF_GEN_DIR = join(dir, 'gen');
  process.env.MF_UPLOAD_DIR = join(dir, 'uploads');
  process.env.MF_MODERATION_DIR = join(dir, 'moderation');
  process.env.MF_TURNAROUND_VISION = '1';
  process.env.OPENAI_API_KEY = 'test-only';
  process.env.REPLICATE_API_TOKEN = 'test-only';
  process.env.MF_REPLICATE_API = 'https://replicate.invalid';
  for (const key of ['ANTHROPIC_API_KEY', 'MF_GITHUB_TOKEN']) delete process.env[key];
  const originalFetch = globalThis.fetch;
  t.after(() => { globalThis.fetch = originalFetch; });
  let detected = hit, calls = 0;
  const uploadDimensions = [], providerBytes = [], predictions = [];
  globalThis.fetch = async (input, init) => {
    const url = new URL(typeof input === 'string' || input instanceof URL ? input : input.url);
    if (url.pathname.endsWith('/moderations')) return Response.json({ results: [{ categories: {}, category_scores: {} }] });
    if (url.pathname.endsWith('/chat/completions')) { calls++; return Response.json(reply(detected)); }
    if (url.pathname === '/files') {
      const bytes = Buffer.from(await init.body.get('content').arrayBuffer());
      providerBytes.push(bytes);
      uploadDimensions.push(dimensions(await sharp(bytes).metadata()));
      return Response.json({ urls: { get: `https://replicate.invalid/view_${providerBytes.length}.jpg` } });
    }
    if (url.pathname.endsWith('/predictions')) {
      predictions.push(JSON.parse(init.body).input);
      return Response.json({ id: 'fake-rodin', status: 'starting' });
    }
    throw new Error('Unexpected external request: ' + url.pathname);
  };
  const { handleGen } = await import('./gen.mjs');
  const { createBuild, createFromImages, handleBuilds } = await import('./builds.mjs');
  const raw = await readFile(file), data = 'data:image/jpeg;base64,' + raw.toString('base64');
  const side = await sharp(raw).extract({ left: 280, top: 40, width: 130, height: 320 }).jpeg().toBuffer();
  const sideData = 'data:image/jpeg;base64,' + side.toString('base64');
  const url = new URL('http://test.invalid/api/gen/jobs');
  const request = Readable.from([Buffer.from(JSON.stringify({
    images: [data, sideData, data], kind: 'character', confirm: { est: .8, spent: 1.6 }
  }))]);
  request.method = 'POST';
  let status, started;
  const json = (_res, code, payload) => { status = code; started = payload; };
  await handleGen(request, {}, url, { json, security: {} });
  assert.equal(status, 200, JSON.stringify(started));
  assert.deepEqual(uploadDimensions, [{ width: 132, height: 352 }, { width: 130, height: 320 }]);
  assert.deepEqual(providerBytes[1], side);
  assert.deepEqual(predictions[0].images, ['https://replicate.invalid/view_1.jpg', 'https://replicate.invalid/view_2.jpg']);
  assert.equal(started.job.recipe.referenceCount, 2);

  const [code, queued] = await createBuild({ instruction: 'make a character', files: [
    { file, ext: 'jpg' }, { file, ext: 'jpg' }
  ], faces: 80_000, labels: ['front', 'left'] });
  assert.equal(code, 200);
  await handleBuilds({ method: 'GET', headers: {} }, {}, new URL('http://test.invalid/api/inbox/builds'),
    { json, inboxKeyOk: () => true });
  const pending = started.builds.find(b => b.id === queued.job.id);
  const manifest = gpuJob(pending, queued.job.id);
  assert.deepEqual(manifest.images, ['photo_0.png']);
  assert.equal(manifest.views, undefined);
  assert.equal(manifest.model, 'hunyuan3d_2');
  assert.equal(manifest.gpu_max_faces, 80_000);
  assert.deepEqual(dimensions(await sharp(join(dir, 'gen', queued.job.id, 'input_0.png')).metadata()),
    { width: 132, height: 352 });

  const beforePrivate = calls;
  const [privateCode, privateJob] = await createFromImages({ images: [raw, raw], kind: 'character', privateBuild: true });
  assert.equal(privateCode, 200);
  assert.equal(privateJob.job.images.length, 2);
  assert.equal(calls, beforePrivate);
  detected = miss;
  const [normalCode, normalJob] = await createBuild({ instruction: 'make a character', files: [
    { file, ext: 'jpg' }, { file, ext: 'jpg' }
  ], labels: ['front', 'left'] });
  assert.equal(normalCode, 200);
  await handleBuilds({ method: 'GET', headers: {} }, {}, new URL('http://test.invalid/api/inbox/builds'),
    { json, inboxKeyOk: () => true });
  const normal = gpuJob(started.builds.find(b => b.id === normalJob.job.id), normalJob.job.id);
  assert.equal(normal.model, 'hunyuan3d_2mv');
  assert.deepEqual(normal.views, { front: 'photo_0.jpg', left: 'photo_1.jpg' });
});

test('Node falls back to Pillow when sharp cannot be imported', async t => {
  const python = process.env.MF_TURNAROUND_PYTHON || 'python3';
  if (spawnSync(python, ['-c', 'import PIL']).status !== 0) return t.skip('Optional Pillow unavailable');
  const dir = await folder(t), input = join(dir, 'sheet.jpg');
  await sheet(input);
  const module = join(dir, 'turnaround_preprocessor.mjs');
  await copyFile(new URL('./turnaround_preprocessor.mjs', import.meta.url), module);
  await copyFile(new URL('./turnaround_preprocessor.py', import.meta.url), join(dir, 'turnaround_preprocessor.py'));
  const isolated = await import(pathToFileURL(module));
  const output = await isolated.preprocessTurnaroundInput('pil', input, client(async () => reply(hit)));
  assert.notEqual(output, input);
  assert.deepEqual(dimensions(await sharp(output).metadata()), { width: 132, height: 352 });
});

test('character intake adds blank margin without importing tightly spaced neighboring ink', async t => {
  const dir = await folder(t), input = join(dir, 'tight-sheet.png');
  const before = await sharp({create: {width: 600, height: 400, channels: 3, background: '#00aa00'}})
    .composite([{ input: {create: {width: 450, height: 400, channels: 3, background: '#ff0000'}}, left: 150, top: 0 }])
    .png().toFile(input);
  assert.equal(before.width, 600);
  const expanded = await preprocessTurnaroundInput('normal_margin', input, client(async () => reply(hit)));
  const isolated = await preprocessTurnaroundInput('isolated_margin', input, client(async () => reply(hit)), { isolate: true });
  const raw = async path => sharp(path).removeAlpha().raw().toBuffer();
  const hasRed = buf => buf.some((r, i) => i % 3 === 0 && r === 255 && buf[i+1] === 0 && buf[i+2] === 0);
  assert.equal(hasRed(await raw(expanded)), true);
  const clean = await raw(isolated);
  assert.equal(hasRed(clean), false);
  assert.deepEqual([...clean.subarray(0, 3)], [255, 255, 255]);
  assert.deepEqual([...clean.subarray((16 * 132 + 6) * 3, (16 * 132 + 7) * 3)], [0, 170, 0]);
});

test('transparent hero-sheet isolation removes detached ruler ink, labels and other views', async t => {
  const { isolateTurnaroundSilhouette } = await import('./turnaround-silhouette.mjs');
  const { createHash } = await import('node:crypto');
  const { planCharacter } = await import('./character-worker-plan.mjs');
  const fixture = await folder(t);
  const svg = Buffer.from(`<svg width="600" height="900" xmlns="http://www.w3.org/2000/svg">
    <path fill="#118855" d="M260 60H345V148L360 158V251H345V352H315V250H291V352H261V251H245V158L260 148Z"/>
    <path fill="#ff0000" d="M238 110H258V117H238Z M171 198H237V284H171Z M215 12H393V40H215Z M19 365H104V400H19Z M87 405H167V608H87Z M240 405H320V608H240Z M411 405H491V608H411Z"/>
  </svg>`);
  const path = join(fixture, 'sheet.png');
  const original = await sharp(svg).png().toBuffer();
  await sharp(original).toFile(path);
  const isolated = await isolateTurnaroundSilhouette(path);
  assert.ok(isolated);
  const image = await sharp(isolated).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  assert.deepEqual([...image.data.subarray(0, 3)], [255, 255, 255]);
  let red = 0, green = 0;
  for (let i = 0; i < image.data.length; i += 3) {
    const [r, g, b] = image.data.subarray(i, i+3);
    if (r > 135 && r > g + 35 && r > b + 35) red++;
    if (g > r + 30 && g > b + 15) green++;
  }
  assert.equal(red, 0);
  assert.ok(green > 15000);
  const checked = [];
  const names = { claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' };
  const result = await planCharacter({
    source: original, instruction: 'Single full front view.',
    makeCandidate: () => ({ bytes: isolated, source: 'crop' }),
    review(key, _, pics) { checked.push(key); assert.deepEqual(Buffer.from(pics[1].data, 'base64'), isolated);
      return { by: names[key], verdict: 'ready', problems: [], missing_references: [] }; }
  });
  assert.equal(checked.length, 3);
  assert.equal(result.plan.sha256, createHash('sha256').update(isolated).digest('hex'));
  const flat = join(fixture, 'flat.jpeg');
  await sharp(original).flatten({ background: '#ffffff' }).jpeg().toFile(flat);
  assert.equal(await isolateTurnaroundSilhouette(flat), null);
  const one = join(fixture, 'single.png');
  await sharp(original).extract({ left: 245, top: 60, width: 115, height: 292 }).png().toFile(one);
  assert.equal(await isolateTurnaroundSilhouette(one), null);
});
