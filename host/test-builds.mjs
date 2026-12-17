// Offline test of builds started from the Uploads screen (node test-builds.mjs): read the instruction, queue a build
// from uploaded photos, the builder's inbox (list, photo, status, result), the model showing in the Made list, retry,
// and the real-size scaling the builder applies. No GPU or network is used.
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';
import http from 'node:http';
import { writeFileSync } from 'node:fs';
import { readInstruction, understand, facesOf, pickViews, heightOf, folderOf, rigOf, materialOf } from './builds.mjs';
import { VIEW_WORDS, viewWordsFor } from './references.mjs';
import { scaleGlb, gpuJob } from '../tools/app_builds.mjs';
import { execFileSync } from 'node:child_process';
import { readFileSync, mkdirSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { jpegOrientation, uprightPhoto } from './photo-prep.mjs';
import jpeg from 'jpeg-js';

// 1. reading the owner's words
let r = readInstruction('make a buffalo for the forest maps');
assert.equal(r.name, 'Buffalo'); assert.equal(r.kind, 'creature'); assert.equal(r.purpose, 'forest maps'); assert.equal(r.size.length_m, 3);
r = readInstruction('Please build me an old red barn with a silo, for the farm map');
assert.equal(r.kind, 'building'); assert.equal(r.purpose, 'farm map'); assert.ok(/Old Red Barn/.test(r.name), r.name);
r = readInstruction('can you make a 3d model of this mailbox'); assert.equal(r.name, 'This Mailbox'); assert.equal(r.kind, 'object'); assert.equal(r.size, null);
r = readInstruction('Bison'); assert.equal(r.name, 'Bison'); assert.equal(r.kind, 'creature');
console.log('ok instruction reading');

// 2. real-size scaling of a returned model (one triangle, 2 units long on x, standing below the ground)
const js = Buffer.from(JSON.stringify({ asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }], meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
  accessors: [{ bufferView: 0, componentType: 5126, count: 3, type: 'VEC3', min: [-1, -0.5, -0.2], max: [1, 0.5, 0.2] }], bufferViews: [{ buffer: 0, byteLength: 36 }], buffers: [{ byteLength: 36 }] }));
const jsp = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 0x20)]), bin = Buffer.alloc(36);
const h = Buffer.alloc(20); h.write('glTF', 0, 'latin1'); h.writeUInt32LE(2, 4); h.writeUInt32LE(20 + jsp.length + 8 + 36, 8); h.writeUInt32LE(jsp.length, 12); h.write('JSON', 16, 'latin1');
const bh = Buffer.alloc(8); bh.writeUInt32LE(36, 0); bh.write('BIN\0', 4, 'latin1');
const glb = Buffer.concat([h, jsp, bh, bin]);
const sc = scaleGlb(glb, 3);
assert.ok(Math.abs(sc.scale - 1.5) < 1e-9 && Math.abs(sc.size[0] - 3) < 1e-9);
const j2 = JSON.parse(sc.glb.toString('utf8', 20, 20 + sc.glb.readUInt32LE(12)));
assert.deepEqual(j2.scenes[0].nodes, [1]); assert.deepEqual(j2.nodes[1].translation.map(v => v + 0), [0, 0.75, 0]); assert.equal(sc.glb.readUInt32LE(8), sc.glb.length);
assert.equal(scaleGlb(Buffer.from('nope'), 3), null);
// a builder material without metallicFactor (glTF default 1.0 = metal, renders near-black) is set to not metal
{ const jm = JSON.parse(js.toString()); jm.materials = [{ pbrMetallicRoughness: { roughnessFactor: 0.9 } }, { pbrMetallicRoughness: { metallicFactor: 0.5 } }];
  let jb = Buffer.from(JSON.stringify(jm)); jb = Buffer.concat([jb, Buffer.alloc((4 - jb.length % 4) % 4, 0x20)]);
  const hm = Buffer.alloc(20); hm.write('glTF', 0, 'latin1'); hm.writeUInt32LE(2, 4); hm.writeUInt32LE(20 + jb.length + 8 + 36, 8); hm.writeUInt32LE(jb.length, 12); hm.write('JSON', 16, 'latin1');
  const out = scaleGlb(Buffer.concat([hm, jb, bh, bin]), 3), jo = JSON.parse(out.glb.toString('utf8', 20, 20 + out.glb.readUInt32LE(12)));
  assert.equal(jo.materials[0].pbrMetallicRoughness.metallicFactor, 0); assert.equal(jo.materials[1].pbrMetallicRoughness.metallicFactor, 0.5); }
// a person is sized by height: the triangle above is 1 unit tall and 2 long, so it reads as lying down
const sh = scaleGlb(glb, { height_m: 1.5, length_m: 0.5 });
assert.equal(sh.by, 'height'); assert.ok(Math.abs(sh.scale - 1.5) < 1e-9 && Math.abs(sh.size[1] - 1.5) < 1e-9); assert.equal(sh.lying, true);
assert.equal(scaleGlb(glb, { length_m: 3 }).by, 'length');
console.log('ok real-size scaling (length, or height for people)');

// 2a. people: height from the words; phone photos stood upright (EXIF turn note) and cut to the subject
r = readInstruction('Make a 3d avatar of Cohen, 1.4 to 1.6 m tall'); assert.equal(r.kind, 'character'); assert.equal(r.size.height_m, 1.5);
assert.equal(heightOf('150 cm'), 1.5); assert.equal(heightOf('a car'), null); assert.equal(readInstruction('make a boy').size.height_m, 1.7);
{
  const w = 40, hh = 20, px = Buffer.alloc(w * hh * 4); // left half red, right half blue, stored sideways
  for (let y = 0; y < hh; y++) for (let x = 0; x < w; x++) { const q = (y * w + x) * 4; px[q] = x < w / 2 ? 250 : 0; px[q + 2] = x < w / 2 ? 0 : 250; px[q + 3] = 255; }
  const raw = Buffer.from(jpeg.encode({ data: px, width: w, height: hh }, 95).data);
  const tiff = Buffer.from([0x4d, 0x4d, 0, 42, 0, 0, 0, 8, 0, 1, 0x01, 0x12, 0, 3, 0, 0, 0, 1, 0, 6, 0, 0, 0, 0, 0, 0, 0, 0]);
  const app1 = Buffer.concat([Buffer.from([0xff, 0xe1]), Buffer.from([0, 0]), Buffer.from('Exif\0\0', 'latin1'), tiff]); app1.writeUInt16BE(app1.length - 2, 2);
  const turned = Buffer.concat([raw.subarray(0, 2), app1, raw.subarray(2)]);
  assert.equal(jpegOrientation(turned), 6); assert.equal(jpegOrientation(raw), 1); assert.equal(jpegOrientation(Buffer.from('png')), null);
  const u = await uprightPhoto(turned, 1600); assert.ok(u.changed); assert.equal(u.width, 20); assert.equal(u.height, 40, 'stood upright: taller than wide');
  const d = jpeg.decode(u.buf, { formatAsRGBA: true }); // rotated clockwise: the red (left) half is now on top
  assert.ok(d.data[(2 * 20 + 10) * 4] > 200 && d.data[(37 * 20 + 10) * 4 + 2] > 200, 'red on top, blue below');
  const c = await uprightPhoto(raw, 1600, [0, 0, 0.5, 1]); assert.ok(c.changed); assert.equal(c.width, 20, 'cut to the box');
  assert.equal((await uprightPhoto(raw, 1600)).changed, false, 'an upright small photo is left alone');
}
// views: two or more straight, whole views make a multi-view build
assert.deepEqual(pickViews([{ view: 'three_quarter', whole: true }, { view: 'left', whole: true }, { view: 'right', whole: true }, { view: 'front', whole: false }]), { left: 1, right: 2 });
assert.equal(pickViews([{ view: 'front', whole: true }, { view: 'three_quarter', whole: true }]), null);
{
  const b = { id: 'x', instruction: 'make a car', faces: 400000, views: { left: 1, right: 2 }, photos: [0, 1, 2].map(n => ({ n, ext: 'jpg' })) };
  const g = gpuJob(b, 'app_x'); assert.equal(g.model, 'hunyuan3d_2mv'); assert.deepEqual(g.views, { left: 'photo_1.jpg', right: 'photo_2.jpg' });
  assert.equal(g.gpu_octree_resolution, 512); assert.equal(g.gpu_max_faces, 400000);
  const g1 = gpuJob({ ...b, views: null, faces: null }, 'app_x'); assert.equal(g1.model, 'hunyuan3d_2'); assert.equal(g1.views, undefined); assert.equal(g1.gpu_max_faces, 150000); assert.equal(g1.gpu_octree_resolution, undefined);
}
console.log('ok people: height, upright photos, views, multi-view GPU job');

// 2b. Claude reading the instruction and picking the photo (fake API on localhost; no key leaves the process)
{
  const seen = [];
  const fake = http.createServer(async (req, res) => { let b = ''; for await (const c of req) b += c; seen.push({ url: req.url, h: req.headers, body: JSON.parse(b) });
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ id: 'msg_1', type: 'message', role: 'assistant', model: 'claude-opus-5-5', stop_reason: 'end_turn', usage: { input_tokens: 1, output_tokens: 1 },
      content: [{ type: 'text', text: JSON.stringify({ name: 'American Bison', kind: 'creature', purpose: 'forest maps', length_m: 3.2, size_basis: 'typical adult bull', best_photo: 1, photo_reason: 'whole animal, side view', summary: 'A life-size bison.' }) }] })); });
  await new Promise(r => fake.listen(0, '127.0.0.1', r));
  const dir = mkdtempSync(join(tmpdir(), 'mf-u-')); const f0 = join(dir, 'a.jpg'), f1 = join(dir, 'b.png');
  writeFileSync(f0, Buffer.from([0xff, 0xd8, 0xff, 1])); writeFileSync(f1, Buffer.from([0x89, 0x50, 0x4e, 0x47]));
  process.env.ANTHROPIC_API_KEY = 'test-key'; process.env.ANTHROPIC_BASE_URL = `http://127.0.0.1:${fake.address().port}`;
  const u = await understand('make a buffalo for the forest maps', [{ file: f0, ext: 'jpg' }, { file: f1, ext: 'png' }]);
  assert.equal(u.by, 'Claude'); assert.equal(u.name, 'American Bison'); assert.equal(u.best_photo, 1); assert.equal(u.size.length_m, 3.2); assert.match(u.size.basis, /not measured/);
  const call = seen[0].body; assert.equal(call.model, 'claude-opus-5-5'); assert.equal(call.output_config.format.type, 'json_schema');
  assert.equal(call.messages[0].content.filter(c => c.type === 'image').length, 2); assert.ok(seen[0].h['x-api-key'] === 'test-key' || String(seen[0].h.authorization).endsWith('test-key'));
  assert.equal(u.photos.length, 2); assert.equal(u.photos[0].view, 'other', 'no labels: other');
  assert.ok(call.output_config.format.schema.required.includes('photos') && call.output_config.format.schema.required.includes('height_m'));
  fake.close(); process.env.ANTHROPIC_BASE_URL = 'http://127.0.0.1:9';
  const v = await understand('make a deer', [{ file: f0, ext: 'jpg' }]); assert.equal(v.by, 'word reader'); assert.equal(v.name, 'Deer');
  delete process.env.ANTHROPIC_API_KEY; delete process.env.ANTHROPIC_BASE_URL;
  console.log('ok Claude reads the instruction and picks the photo; falls back to the word reader');
}

// 2d. build from words alone: Gemini looks it up and draws the views (fake Gemini on localhost; key only in a header)
const gemSeen = []; let gemQuota = false;
const tinyPng = jpeg.encode({ data: Buffer.alloc(8 * 8 * 4, 200), width: 8, height: 8 }, 90).data;
const fakeGem = http.createServer(async (req, res) => { let b = ''; for await (const c of req) b += c; const body = JSON.parse(b); gemSeen.push({ url: req.url, key: req.headers['x-goog-api-key'], body });
  if (gemQuota && !body.tools) { res.writeHead(429, { 'Content-Type': 'application/json' }); return res.end(JSON.stringify({ error: { code: 429, status: 'RESOURCE_EXHAUSTED', message: 'You exceeded your current quota. limit: 0' } })); }
  res.writeHead(200, { 'Content-Type': 'application/json' });
  if (body.tools) return res.end(JSON.stringify({ candidates: [{ content: { parts: [{ text: 'A long, low black fastback with a big hood scoop.' }] } }] }));
  res.end(JSON.stringify({ candidates: [{ content: { parts: [{ inlineData: { mimeType: 'image/jpeg', data: Buffer.from(tinyPng).toString('base64') } }] } }] })); });
await new Promise(r => fakeGem.listen(0, '127.0.0.1', r));
{
  const { drawReferences, canDraw } = await import('./references.mjs');
  assert.equal(canDraw(), false);
  process.env.GEMINI_API_KEY = 'gem-key'; process.env.MF_GEMINI_BASE_URL = `http://127.0.0.1:${fakeGem.address().port}`;
  const steps = [], d = await drawReferences('1969 Boss 429 Mustang', { onStep: t => steps.push(t) });
  assert.deepEqual(d.views.map(v => v.view), ['front', 'left', 'back', 'right']); assert.equal(d.by, 'Gemini'); assert.equal(d.cost, 0.16); assert.match(d.description, /hood scoop/);
  assert.ok(gemSeen[0].body.tools[0].google_search, 'looked up with Google Search'); assert.ok(gemSeen.every(x => x.key === 'gem-key'));
  assert.match(gemSeen[2].body.contents[0].parts[1].text, /LEFT edge/); assert.ok(gemSeen[2].body.contents[0].parts[0].inline_data, 'side views are drawn from the front view');
  assert.ok(steps.length >= 4);
  delete process.env.GEMINI_API_KEY; delete process.env.MF_GEMINI_BASE_URL; gemSeen.length = 0;
  console.log('ok words alone: looked up and four views drawn');
}
{ // Gemini's image quota used up: says why, and falls back to OpenAI on its own
  const { drawReferences } = await import('./references.mjs');
  const oaiSeen = [], fakeOai = http.createServer(async (req, res) => { for await (const _ of req); oaiSeen.push({ url: req.url, auth: req.headers.authorization });
    res.writeHead(200, { 'Content-Type': 'application/json' }); res.end(JSON.stringify({ data: [{ b64_json: Buffer.from(tinyPng).toString('base64') }] })); });
  await new Promise(r => fakeOai.listen(0, '127.0.0.1', r));
  gemQuota = true; process.env.GEMINI_API_KEY = 'gem-key'; process.env.MF_GEMINI_BASE_URL = `http://127.0.0.1:${fakeGem.address().port}`;
  await assert.rejects(drawReferences('a timber wolf'), e => /Gemini: its quota or billing limit is used up/.test(e.why) && !/gem-key/.test(e.why));
  process.env.OPENAI_API_KEY = 'oai-key'; process.env.MF_OPENAI_BASE_URL = `http://127.0.0.1:${fakeOai.address().port}`;
  const d = await drawReferences('a timber wolf'); assert.equal(d.views.length, 4); assert.equal(d.by, 'OpenAI');
  assert.ok(oaiSeen.some(x => x.url === '/v1/images/edits') && oaiSeen.every(x => x.auth === 'Bearer oai-key'));
  gemQuota = false; fakeOai.close(); for (const k of ['GEMINI_API_KEY', 'MF_GEMINI_BASE_URL', 'OPENAI_API_KEY', 'MF_OPENAI_BASE_URL']) delete process.env[k]; gemSeen.length = 0;
  console.log('ok words alone: Gemini quota used up -> plain reason, falls back to OpenAI');
}

// 3. the server flow
const tmp = mkdtempSync(join(tmpdir(), 'mf-builds-'));
const port = 19900 + Math.floor(Math.random() * 90), base = `http://127.0.0.1:${port}`;
const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'p', MF_GEN_DIR: join(tmp, 'gen'), MF_UPLOAD_DIR: join(tmp, 'up'),
  MF_INBOX_KEY: 'inbox-key', MF_GITHUB_TOKEN: '', ANTHROPIC_API_KEY: '', GEMINI_API_KEY: 'gem-key', MF_GEMINI_BASE_URL: `http://127.0.0.1:${fakeGem.address().port}` }, stdio: ['ignore', 'inherit', 'inherit'] });
await new Promise(r => setTimeout(r, 700));
try {
  let res = await fetch(base + '/login', { method: 'POST', body: 'password=p', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
  const cookie = res.headers.get('set-cookie').split(';')[0], H = { cookie, 'X-MF': '1' };
  const up = async (name, type, body) => (await (await fetch(base + '/api/uploads', { method: 'POST', headers: { ...H, 'X-Filename': name, 'X-Note': 'Buffalo', 'Content-Type': type }, body })).json()).name;
  const jpg = Buffer.concat([Buffer.from([0xff, 0xd8, 0xff]), Buffer.alloc(400, 9)]);
  const a = await up('buffalo1.jpg', 'image/jpeg', jpg), b = await up('buffalo2.png', 'image/png', Buffer.alloc(300, 1)), t = await up('notes.txt', 'text/plain', 'hello');
  assert.ok(a && b && t);

  res = await fetch(base + '/api/builds', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a buffalo for the forest maps', uploads: [t] }) });
  assert.equal(res.status, 400, 'a build needs a photo');
  res = await fetch(base + '/api/builds', { method: 'POST', headers: { cookie, 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'x', uploads: [a] }) });
  assert.equal(res.status, 403, 'app header required');
  res = await fetch(base + '/api/builds', { method: 'POST', headers: { 'X-MF': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'x', uploads: [a] }) });
  assert.equal(res.status, 401, 'sign-in required');
  res = await fetch(base + '/api/builds', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a buffalo for the forest maps', uploads: [a, b, t, '../../etc/passwd'], faces: '100000' }) });
  let d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d));
  const id = d.job.id; assert.equal(d.job.status, 'queued'); assert.equal(d.job.name, 'Buffalo'); assert.equal(d.job.images.length, 2); assert.match(d.job.step, /every hour/);
  assert.equal(d.job.faces, 100000, 'the polygon count chosen in the box');
  console.log('ok build queued from the Uploads screen');
  // polygon count: the box, or typed in the words; kept within 10,000 to 400,000
  assert.equal(facesOf('250000'), 250000); assert.equal(facesOf('', 'make a mustang at 300k triangles'), 300000); assert.equal(facesOf(null, 'use 100,000 polygons'), 100000);
  assert.equal(facesOf('9000000'), 400000); assert.equal(facesOf('5'), 10000); assert.equal(facesOf('', 'make a buffalo'), null);
  console.log('ok polygon count from the box or typed in the words');

  d = await (await fetch(base + '/api/gen/jobs', { headers: { cookie } })).json();
  assert.ok(d.jobs.some(j => j.id === id && j.status === 'queued' && j.route === 'gpu'), 'shows in the Made list');
  res = await fetch(base + d.jobs[0].images[1], { headers: { cookie } }); assert.equal(res.headers.get('content-type'), 'image/png');

  assert.equal((await fetch(base + '/api/inbox/builds')).status, 403, 'inbox needs the key or the workflow identity');
  assert.equal((await fetch(base + '/api/inbox/builds', { headers: { Authorization: 'Bearer a.b.c' } })).status, 403);
  const K = '?key=inbox-key';
  d = await (await fetch(base + '/api/inbox/builds' + K)).json();
  assert.equal(d.builds.length, 1); assert.equal(d.builds[0].photos.length, 2); assert.equal(d.builds[0].size.length_m, 3); assert.equal(d.builds[0].faces, 100000, 'the builder gets the polygon count');
  const ph = Buffer.from(await (await fetch(base + d.builds[0].photos[0].url + '&key=inbox-key')).arrayBuffer()); assert.ok(ph.equals(jpg), 'photo comes back unchanged');
  res = await fetch(base + '/api/inbox/builds/status' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, status: 'building', step: 'Building on the GPU' }) });
  assert.equal(res.status, 200);
  d = await (await fetch(base + '/api/inbox/builds' + K)).json(); assert.equal(d.builds.length, 0, 'a building build is not handed out twice');
  res = await fetch(base + `/api/inbox/builds/result${K}&id=${id}`, { method: 'POST', body: Buffer.from('not a model') }); assert.equal(res.status, 400);
  res = await fetch(base + `/api/inbox/builds/result${K}&id=${id}&cost=0.07&scaled=1`, { method: 'POST', body: glb }); assert.equal(res.status, 200);
  d = await (await fetch(base + '/api/builds', { headers: { cookie } })).json();
  const done = d.builds.find(x => x.id === id);
  assert.equal(done.status, 'succeeded'); assert.equal(done.cost, 0.07); assert.ok(done.size.applied); assert.equal(d.gpu.cap, 100);
  const m = Buffer.from(await (await fetch(base + done.model, { headers: { cookie } })).arrayBuffer()); assert.ok(m.equals(glb), 'model served for the Workbench');
  res = await fetch(base + '/api/builds/retry?id=' + id, { method: 'POST', headers: H }); assert.equal(res.status, 409, 'a finished build is not rerun');
  console.log('ok builder inbox: list, photos, status, result; model ready');

  // part splitting: the split copy is a second file; the build as made is never replaced
  d = await (await fetch(base + `/api/inbox/builds/unsplit${K}&ids=job-${id}`)).json(); assert.equal(d.builds.length, 1); assert.equal(d.builds[0].id, id);
  const back = Buffer.from(await (await fetch(base + d.builds[0].model + '&key=inbox-key')).arrayBuffer()); assert.ok(back.equals(glb), 'builder fetches the one-piece model');
  res = await fetch(base + `/api/inbox/builds/parts${K}&id=${id}&count=3`, { method: 'POST', body: Buffer.from('nope') }); assert.equal(res.status, 400);
  const pglb = Buffer.concat([Buffer.from('glTF'), Buffer.alloc(40, 7)]);
  res = await fetch(base + `/api/inbox/builds/parts${K}&id=${id}&count=3`, { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: pglb }); assert.equal(res.status, 200);
  res = await fetch(base + `/api/inbox/builds/parts${K}&id=${id}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ names: ['hood', 'headlamp_left', 'wheel_front_left'], spec: [{ check: 'width', expected_m: 1.821, measured_m: 2.267, off_pct: 24.5, pass: false, source: 'https://example.org' }], subject: 'test car' }) });
  assert.equal(res.status, 200);
  d = await (await fetch(base + '/api/builds', { headers: { cookie } })).json(); const sp = d.builds.find(x => x.id === id);
  assert.equal(sp.parts.count, 3); assert.deepEqual(sp.parts.names, ['hood', 'headlamp_left', 'wheel_front_left']); assert.equal(sp.parts.spec[0].pass, false);
  assert.ok(Buffer.from(await (await fetch(base + sp.parts.model, { headers: { cookie } })).arrayBuffer()).equals(pglb), 'split copy served');
  assert.ok(Buffer.from(await (await fetch(base + sp.model, { headers: { cookie } })).arrayBuffer()).equals(glb), 'one-piece model unchanged');
  res = await fetch(base + `/api/inbox/builds/parts?id=${id}`, { method: 'POST', body: pglb }); assert.equal(res.status, 403, 'parts need the builder identity');
  d = await (await fetch(base + `/api/inbox/builds/unsplit${K}`)).json(); assert.ok(!d.builds.some(x => x.id === id), 'a split build is not split again');
  console.log('ok part splitting: fetch model, split copy kept beside the build, report and spec checks shown');

  res = await fetch(base + '/api/builds', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a deer', uploads: [a] }) });
  const id2 = (await res.json()).job.id;
  await fetch(base + '/api/inbox/builds/status' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: id2, status: 'failed', error: 'no GPU available' }) });
  res = await fetch(base + '/api/builds/retry?id=' + id2, { method: 'POST', headers: H }); d = await res.json();
  assert.equal(res.status, 200); assert.equal(d.job.status, 'queued');
  d = await (await fetch(base + '/api/inbox/builds' + K)).json(); assert.equal(d.builds[0].attempt, 2, 'retry is a new paid attempt');
  // no GPU free (2026-12-14): back in the queue with a count, failed after 6 hourly tries, a retry starts the count again
  const st2 = body => fetch(base + '/api/inbox/builds/status' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: id2, ...body }) });
  await st2({ status: 'queued', nogpu: true });
  let j2 = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(b => b.id === id2);
  assert.equal(j2.status, 'queued'); assert.equal(j2.nogpu, 1); assert.match(j2.step, /No GPU was free.*try 2 of 6/); assert.ok(j2.started);
  for (let i = 0; i < 5; i++) await st2({ status: 'queued', nogpu: true });
  j2 = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(b => b.id === id2);
  assert.equal(j2.status, 'failed'); assert.match(j2.error, /No GPU was free on RunPod after 6 tries/);
  await fetch(base + '/api/builds/retry?id=' + id2, { method: 'POST', headers: H });
  j2 = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(b => b.id === id2);
  assert.equal(j2.status, 'queued'); assert.equal(j2.nogpu, 0);
  console.log('ok no GPU free: requeued hourly with a count, failed after 6, retry starts again');
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a bison', match: 'buffalo' }) });
  d = await res.json(); assert.equal(res.status, 200); assert.equal(d.job.images.length, 2, 'builder queues from uploads whose note matches');
  // photos the owner sent in chat: the builder hands them over, they become uploads, and the build uses them
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ instruction: 'make a bison', faces: 400000, note: 'Bison sample', photos: [{ name: 'c1.jpg', ext: 'jpg', data: jpg.toString('base64') }, { name: '../x.exe', ext: 'exe', data: 'AAAA' }] }) });
  d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d)); assert.equal(d.job.images.length, 1, 'only photos are kept'); assert.equal(d.job.faces, 400000); assert.equal(d.job.size.length_m, 3);
  const ups = await (await fetch(base + '/api/uploads', { headers: { cookie } })).json();
  assert.ok((ups.files || ups.uploads || ups).some?.(u => u.note === 'Bison sample' && u.original === 'c1.jpg'), 'shows on the Uploads screen');
  // a builder can reuse the photos kept with an earlier build (Uploads copies gone): match "build:<id>[:n,n]"
  const kid = d.job.id;
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a bison', match: 'build:' + kid }) });
  d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d)); assert.equal(d.job.images.length, 1, 'kept photos of the earlier build are reused');
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a bison', match: 'build:' + kid + ':7' }) });
  assert.equal(res.status, 400, 'a pick with no such photo is refused');
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a bison', match: 'build:../etc' }) });
  assert.equal(res.status, 400, 'bad ids are refused');
  console.log('ok retry and builder-queued builds');
  // A fresh single-character upload takes the reviewed intake path instead of entering the paid queue.
  const { default: sharp } = await import('sharp');
  const refPng = await sharp({ create: { width: 100, height: 160, channels: 3, background: '#6484a2' } }).png().toBuffer();
  const uploaded = await up('one-character.png', 'image/png', refPng);
  assert.ok(uploaded);
  res = await fetch(base + '/api/builds', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' },
    body: JSON.stringify({ instruction: 'make a boy, 1.5 m tall', uploads: [uploaded], faces: 80000 }) });
  const planned = (await res.json()).job;
  assert.equal(res.status, 200); assert.equal(planned.status, 'preparing');
  assert.equal(planned.characterWorker.state, 'planning');
  assert.equal(planned.faces, 80000); assert.equal(planned.size.height_m, 1.5);
  const queued = await (await fetch(base + '/api/inbox/builds' + K)).json();
  assert.ok(!queued.builds.some(x => x.id === planned.id), 'unreviewed character never enters worker queue');
  let blocked;
  for (let i = 0; i < 40; i++) {
    const list = await (await fetch(base + '/api/builds', { headers: { cookie } })).json();
    blocked = list.builds.find(x => x.id === planned.id);
    if (blocked?.status === 'failed') break;
    await new Promise(r => setTimeout(r, 50));
  }
  assert.equal(blocked?.characterWorker?.state, 'blocked');
  assert.match(blocked?.error, /No GPU was started/);
  console.log('ok single-character upload stops before queue when the reviewers are unavailable');
  // 2026-12-08 (pink slide): a finished Fine build can be built again from its kept photos, and its kind changed; a
  // capture left on "A person" loses the avatar words, the People folder and the humanoid rig, and its old rigged copy
  const fid = '20261207T231817Z-abc123', fdir = join(tmp, 'gen', fid); mkdirSync(fdir, { recursive: true });
  writeFileSync(join(fdir, 'job.json'), JSON.stringify({ id: fid, route: 'gpu', type: 'photogrammetry', name: 'Pink Croc Slide', kind: 'object', private: true, mode: 'person',
    instruction: 'make a full-body avatar of pink right croc slide', folder: folderOf('People'), rig: 'humanoid', rigged: { file: 'model_rigged.glb', clips: ['Idle'] },
    capture: { session: null, frames: 72, fine: true }, status: 'succeeded', attempt: 1, created: new Date().toISOString(), inputs: [], images: [], log: [] }));
  writeFileSync(join(fdir, 'model.glb'), glb); writeFileSync(join(fdir, 'model_rigged.glb'), glb);
  d = await (await fetch(base + '/api/builds', { headers: { cookie } })).json(); assert.equal(d.builds.find(x => x.id === fid).mode, 'person', 'the kind shows on Uploads');
  res = await fetch(base + '/api/builds/retry?id=' + fid + '&mode=object', { method: 'POST', headers: H }); d = await res.json();
  assert.equal(res.status, 200, JSON.stringify(d)); assert.equal(d.job.status, 'queued');
  const fj = JSON.parse(readFileSync(join(fdir, 'job.json'), 'utf8'));
  assert.equal(fj.attempt, 2, 'a new paid attempt'); assert.equal(fj.mode, 'object'); assert.equal(fj.rig, null); assert.equal(fj.rigged, null); assert.equal(fj.folder, null);
  assert.equal(fj.instruction, 'make pink right croc slide'); assert.ok(!existsSync(join(fdir, 'model_rigged.glb')), 'old rigged copy removed');
  res = await fetch(base + '/api/builds/retry?id=' + fid, { method: 'POST', headers: H }); assert.equal(res.status, 409, 'not twice while it is queued');
  console.log('ok a finished Fine build can be built again, as another kind');
  // A serialized GPU queue can exceed 20 minutes. Elapsed time alone cannot authorize a duplicate.
  { const sj = JSON.parse(readFileSync(join(fdir, 'job.json'), 'utf8')); const old = new Date(Date.now() - 25 * 60e3).toISOString();
    sj.log = [{ at: old, text: 'queued' }]; writeFileSync(join(fdir, 'job.json'), JSON.stringify(sj));
    d = await (await fetch(base + '/api/builds', { headers: { cookie } })).json(); assert.equal(d.builds.find(x => x.id === fid).updated, old, 'last progress time shown');
    res = await fetch(base + '/api/builds/retry?id=' + fid, { method: 'POST', headers: H }); assert.equal(res.status, 409, 'an old queued build stays queued');
    assert.match((await res.json()).error, /already queued/);
    assert.deepEqual(JSON.parse(readFileSync(join(fdir, 'job.json'), 'utf8')), sj, 'no new attempt or queue mutation');
    console.log('ok an old queued build cannot be started twice'); }
  // 2026-12-08 (Edgar's truck): a failed Fine build left on "A person" is tried again as a vehicle, renamed, and a saved
  // job with the same capture session stops a second build after a restart (the in-memory guard is gone then)
  const tid = '20261208T143411Z-aaa111', tdir = join(tmp, 'gen', tid); mkdirSync(tdir, { recursive: true });
  writeFileSync(join(tdir, 'job.json'), JSON.stringify({ id: tid, route: 'gpu', type: 'photogrammetry', name: 'Person Avatar', kind: 'character', private: true, mode: 'person',
    instruction: 'make a full-body avatar of a person', folder: folderOf('People'), rig: 'humanoid',
    capture: { session: 'cap-20261208142836-test', frames: 72, fine: true }, status: 'queued', attempt: 1, created: new Date().toISOString(), inputs: [], images: [], log: [] }));
  res = await fetch(base + '/api/builds', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a full-body avatar of a person', fine: true,
    uploads: ['nope.jpg'], private: true, capture: { session: 'cap-20261208142836-test', frames: 72 } }) }); d = await res.json();
  assert.equal(res.status, 200, JSON.stringify(d)); assert.equal(d.job.id, tid, 'same capture session: the saved build comes back'); assert.ok(d.again);
  const tj0 = JSON.parse(readFileSync(join(tdir, 'job.json'), 'utf8')); tj0.status = 'failed'; tj0.error = 'CUDA unknown error'; writeFileSync(join(tdir, 'job.json'), JSON.stringify(tj0));
  res = await fetch(base + '/api/builds/retry?id=' + tid + '&mode=vehicle', { method: 'POST', headers: H }); assert.equal(res.status, 200);
  let tj = JSON.parse(readFileSync(join(tdir, 'job.json'), 'utf8'));
  assert.equal(tj.mode, 'vehicle'); assert.equal(tj.name, 'Vehicle scan', 'the generic avatar name goes'); assert.equal(tj.status, 'queued'); assert.equal(tj.rig, null);
  tj.status = 'failed'; writeFileSync(join(tdir, 'job.json'), JSON.stringify(tj));
  res = await fetch(base + '/api/builds/retry?id=' + tid + '&mode=vehicle&name=' + encodeURIComponent('My F-350 <b>'), { method: 'POST', headers: H }); assert.equal(res.status, 200);
  tj = JSON.parse(readFileSync(join(tdir, 'job.json'), 'utf8')); assert.equal(tj.name, 'My F-350 b', 'owner name, cleaned');
  console.log('ok a failed Fine build can be retried as another kind and renamed; one build per capture across restarts');
  // 2026-12-08 scan finishing: a Fine build is complete only once smoothed and gap-filled (tools/app_builds.mjs smoothGlb);
  // the raw scan is kept as model_raw.glb for smoothing again or Undo; Approve waits for it
  const sid = '20261208T120000Z-def456', sdir = join(tmp, 'gen', sid); mkdirSync(sdir, { recursive: true });
  writeFileSync(join(sdir, 'job.json'), JSON.stringify({ id: sid, route: 'gpu', type: 'photogrammetry', name: 'Slide', kind: 'object', private: true, mode: 'object',
    capture: { session: null, frames: 72, fine: true }, status: 'building', attempt: 1, created: new Date().toISOString(), inputs: [], images: [], log: [] }));
  res = await fetch(base + '/api/builds/smooth?id=' + sid, { method: 'POST', headers: H }); assert.equal(res.status, 409, 'only a finished Fine build');
  const smoothGlb = Buffer.concat([glb, Buffer.from('smooth')]);
  res = await fetch(base + `/api/inbox/builds/result${K}&id=${sid}&cost=0.2`, { method: 'POST', body: smoothGlb }); assert.equal(res.status, 200);
  let sj = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(x => x.id === sid);
  assert.equal(sj.status, 'succeeded'); assert.equal(sj.smoothed, null); assert.match(sj.step, /smoothing/);
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: sid, decision: 'approve', sha256: sj.sha256 }) });
  assert.equal(res.status, 409); assert.match((await res.json()).error, /not been finished/, 'no Approve before smoothing');
  res = await fetch(base + `/api/inbox/builds/file${K}&id=${sid}&f=model_raw.glb`, { method: 'POST', body: glb }); assert.equal(res.status, 200);
  res = await fetch(base + `/api/inbox/builds/meta${K}&id=${sid}`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ smoothed: { ok: true, report: { crumbs_removed: { pieces: 3 }, gaps_filled: { gaps: 7, left_open: 1 }, smoothing: { passes: 12, moved_mm_median: 0.4, moved_mm_p99: 1.1 }, colour_flecks_fixed: 210, open_edges: { before: 900, after: 300 }, openings: { underside_open: true, underside_open_pct: 12.5, underside_openings: 1, other_openings: 2, largest_other_mm: 41 } } } }) });
  assert.equal(res.status, 200);
  sj = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(x => x.id === sid);
  assert.ok(sj.smoothed.ok && sj.smoothed.current, 'complete'); assert.equal(sj.smoothed.gaps, 7); assert.equal(sj.smoothed.flecks, 210); assert.deepEqual(sj.smoothed.openings, { underside_open: true, underside_open_pct: 12.5, other: 2, largest_other_mm: 41 }, 'what is still open underneath is kept (2026-12-10)');
  res = await fetch(base + `/api/inbox/builds/meta${K}&id=${sid}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ coverage: { flip: { photos: 30, registered: 29, merged: true, overlap: 0.62, fit_mm: 0.8, points_added: 40000, ambiguous: false } } }) });
  assert.equal(res.status, 200);
  sj = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(x => x.id === sid);
  assert.equal(sj.coverage.flip.merged, true); assert.equal(sj.coverage.flip.photos, 30); assert.equal(sj.coverage.flip.added, 40000); assert.match(sj.step, /^Ready: smoothed/);
  assert.ok(Buffer.from(await (await fetch(base + sj.smoothed.raw, { headers: { cookie } })).arrayBuffer()).equals(glb), 'raw scan served');
  assert.ok(Buffer.from(await (await fetch(base + `/api/inbox/builds/model${K}&id=${sid}&f=model_raw.glb`)).arrayBuffer()).equals(glb), 'builder fetches the raw scan to smooth again');
  assert.ok(Buffer.from(await (await fetch(base + `/api/inbox/builds/model${K}&id=${sid}`)).arrayBuffer()).equals(smoothGlb), 'model.glb is the smoothed one');
  res = await fetch(base + '/api/builds/smooth?id=' + sid, { method: 'POST', headers: H }); assert.equal(res.status, 503, 'needs the GitHub token to start the runner');
  res = await fetch(base + '/api/builds/unsmooth?id=' + sid, { method: 'POST' }); assert.equal(res.status, 401, 'owner only');
  res = await fetch(base + '/api/builds/unsmooth?id=' + sid, { method: 'POST', headers: H }); d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d));
  assert.ok(!d.job.smoothed.current && d.job.smoothed.undone); assert.ok(readFileSync(join(sdir, 'model.glb')).equals(glb), 'raw scan put back');
  res = await fetch(base + `/api/inbox/builds/result${K}&id=${sid}&keep=1`, { method: 'POST', body: smoothGlb }); assert.equal(res.status, 200);
  assert.ok(existsSync(join(sdir, 'model_raw.glb')), 'smoothing again keeps the raw scan');
  res = await fetch(base + `/api/inbox/builds/result${K}&id=${sid}`, { method: 'POST', body: smoothGlb }); assert.equal(res.status, 200);
  assert.ok(!existsSync(join(sdir, 'model_raw.glb')), 'a new GPU result drops the old raw scan');
  res = await fetch(base + `/api/inbox/builds/meta${K}&id=${sid}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ smoothed: { ok: false, error: 'boom' } }) });
  sj = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(x => x.id === sid);
  assert.ok(!sj.smoothed.current); assert.match(sj.step, /^Not complete/);
  console.log('ok a Fine build is complete only once smoothed; raw kept, smooth again, undo');
  // 2026-12-17 optional clean-quads copy (tools/pipeline/mf_postprocess.py --keep-shape): a Fine scan must be finished
  // first; the copy goes beside model.glb as model_retopo.glb, never in its place, and does not clear the decision
  res = await fetch(base + '/api/builds/retopo?id=' + sid, { method: 'POST', headers: H }); assert.equal(res.status, 409); assert.match((await res.json()).error, /Finish the scan first/);
  res = await fetch(base + '/api/builds/retopo?id=' + sid, { method: 'POST' }); assert.equal(res.status, 401, 'owner only');
  const modelBefore = readFileSync(join(sdir, 'model.glb')), rq = Buffer.concat([glb, Buffer.from('quads')]);
  const jr = JSON.parse(readFileSync(join(sdir, 'job.json'), 'utf8')); jr.decision = { decision: 'deny', at: 'x' }; writeFileSync(join(sdir, 'job.json'), JSON.stringify(jr));
  res = await fetch(base + `/api/inbox/builds/file${K}&id=${sid}&f=model_retopo.glb`, { method: 'POST', body: rq }); assert.equal(res.status, 200);
  res = await fetch(base + `/api/inbox/builds/meta${K}&id=${sid}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ retopo: { ok: true, source_sha256: jr.sha256,
    report: { faces: 18829, tris: 37658, quad_ratio: 1, holes_filled: 0, openings_left: 1, lost_mm: { p99: 15.5, max: 113.9 }, invented_mm: { p99: 1, max: 37.8 }, allowed_mm: { p99: 33, max: 165 } } } }) });
  assert.equal(res.status, 200);
  sj = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(x => x.id === sid);
  assert.ok(sj.retopo.current && sj.retopo.model, 'copy offered'); assert.equal(sj.retopo.faces, 18829); assert.deepEqual(sj.retopo.lost_mm, { p99: 15.5, max: 113.9 });
  assert.ok(Buffer.from(await (await fetch(base + sj.retopo.model, { headers: { cookie } })).arrayBuffer()).equals(rq), 'copy served');
  assert.ok(readFileSync(join(sdir, 'model.glb')).equals(modelBefore), 'model.glb untouched'); assert.equal(sj.decision?.decision, 'deny', 'decision kept');
  res = await fetch(base + `/api/inbox/builds/meta${K}&id=${sid}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ retopo: { ok: false, error: 'Not offered: shape kept' } }) });
  sj = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(x => x.id === sid);
  assert.ok(!sj.retopo.current && !sj.retopo.model); assert.match(sj.retopo.error, /shape kept/);
  console.log('ok optional clean quads copy: Fine scans finished first, kept beside the model, model and decision untouched');
  // 2026-12-10 photo-checked finishing: the builder reads the build's photos (info), "Finish again" keeps the version it
  // replaces for Undo (which swaps back and forth), the quality gate decides Complete and blocks Approve, previews served
  d = await (await fetch(base + `/api/inbox/builds/info${K}&id=${sid}`)).json(); assert.equal(d.type, 'photogrammetry'); assert.ok(Array.isArray(d.photos)); assert.equal(d.attempt, 1);
  const v1 = readFileSync(join(sdir, 'model.glb')), v2 = Buffer.concat([glb, Buffer.from('finished-v2')]);
  res = await fetch(base + `/api/inbox/builds/result${K}&id=${sid}&keep=1`, { method: 'POST', body: v2 }); assert.equal(res.status, 200);
  assert.ok(readFileSync(join(sdir, 'model_prev.glb')).equals(v1), 'the replaced version is kept');
  const qrep = { crumbs_removed: { pieces: 1 }, gaps_filled: { gaps: 2 }, smoothing: { passes: 40 }, quality: { photo_check: true, photos_used: 72, agreement: 0.41, fog_pct: 12.5, fog_before_pct: 30.1, thin_kept_pct: 97, unseen_pct: 6 },
    fog_faces_removed: 5000, cameras: { how: 'solved again on the CPU' }, complete: { ok: false, why: ['12.5% of the surface is still fog (needs 8% or less)'] } };
  res = await fetch(base + `/api/inbox/builds/meta${K}&id=${sid}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ smoothed: { ok: true, report: qrep } }) }); assert.equal(res.status, 200);
  const pjpg = Buffer.concat([Buffer.from([0xff, 0xd8, 0xff, 0xe0]), Buffer.alloc(100)]);
  res = await fetch(base + `/api/inbox/builds/file${K}&id=${sid}&f=finish_previews.jpg`, { method: "POST", body: pjpg }); assert.equal(res.status, 200);
  sj = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(x => x.id === sid);
  assert.ok(sj.smoothed.current && sj.smoothed.prev && sj.smoothed.previews); assert.equal(sj.smoothed.quality.fog_pct, 12.5); assert.equal(sj.smoothed.fog_faces, 5000);
  assert.equal(sj.smoothed.complete.ok, false); assert.match(sj.step, /^Not complete: 12.5% of the surface is still fog/);
  assert.ok(Buffer.from(await (await fetch(base + sj.smoothed.previews, { headers: { cookie } })).arrayBuffer()).equals(pjpg), "previews served");
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: sid, decision: 'approve', sha256: sj.sha256 }) });
  assert.equal(res.status, 409); assert.match((await res.json()).error, /still fog/, 'the quality gate blocks Approve');
  res = await fetch(base + '/api/builds/unfinish?id=' + sid, { method: 'POST' }); assert.equal(res.status, 401, 'owner only');
  res = await fetch(base + '/api/builds/unfinish?id=' + sid, { method: 'POST', headers: H }); d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d));
  assert.ok(readFileSync(join(sdir, 'model.glb')).equals(v1) && readFileSync(join(sdir, 'model_prev.glb')).equals(v2), 'undo swaps the versions');
  assert.equal(d.job.smoothed.quality, undefined, 'the earlier version comes back with its own report'); assert.ok(d.job.smoothed.prev);
  res = await fetch(base + '/api/builds/unfinish?id=' + sid, { method: 'POST', headers: H }); d = await res.json();
  assert.ok(readFileSync(join(sdir, 'model.glb')).equals(v2) && d.job.smoothed.quality.fog_pct === 12.5, 'undo again switches back');
  { const jf = join(sdir, 'job.json'), jj = JSON.parse(readFileSync(jf, 'utf8')); jj.attempt = 2; writeFileSync(jf, JSON.stringify(jj)); }   // "Build again" on the GPU
  const v3 = Buffer.concat([glb, Buffer.from('gpu-rebuild-v3')]);
  res = await fetch(base + `/api/inbox/builds/result${K}&id=${sid}`, { method: 'POST', body: v3 }); assert.equal(res.status, 200);
  assert.ok(readFileSync(join(sdir, 'model.glb')).equals(v3) && readFileSync(join(sdir, 'model_prev.glb')).equals(v2), 'a GPU rebuild keeps the model it replaces for Undo');
  console.log('ok photo-checked finishing: info, kept earlier version with Undo, quality gate, previews, rebuild keeps the earlier model');
  // words alone through the app: shows at once as preparing, then queued with the drawn views
  d = await (await fetch(base + '/api/builds/read?text=' + encodeURIComponent('make a 1969 Boss 429 Mustang'), { headers: { cookie } })).json();
  assert.equal(d.words.by, 'Gemini');
  res = await fetch(base + '/api/builds', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a 1969 Boss 429 Mustang at 300k triangles', uploads: [] }) });
  d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d)); assert.equal(d.job.status, 'preparing'); assert.ok(d.job.from_words); assert.equal(d.job.faces, 300000);
  const wid = d.job.id; let w;
  for (let i = 0; i < 40; i++) { await new Promise(r => setTimeout(r, 100)); w = (await (await fetch(base + '/api/builds', { headers: { cookie } })).json()).builds.find(x => x.id === wid); if (w.status !== 'preparing') break; }
  assert.equal(w.status, 'queued', JSON.stringify(w)); assert.equal(w.images.length, 4); assert.equal(w.refs.by, 'Gemini'); assert.match(w.step, /drawn by Gemini/); assert.deepEqual(w.views, ['front', 'left', 'back', 'right'], 'multi-view from the drawn views');
  d = await (await fetch(base + '/api/inbox/builds' + K)).json(); assert.ok(d.builds.some(x => x.id === wid && x.photos.length === 4), 'the builder gets the drawn views');
  console.log('ok build from words alone through the app');
  // a builder run can queue a words build too (instruction only), and a match with no uploads is refused, never a paid words build
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a Tyrannosaurus rex', faces: 300000 }) });
  d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d)); assert.equal(d.job.status, 'preparing'); assert.ok(d.job.from_words);
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a moose', match: 'no-such-upload' }) });
  assert.equal(res.status, 400);
  console.log('ok builder-queued words build');
  // 4. category folders, materials (PDF 17), auto-rig and Approve / Deny (2026-11-29)
  assert.equal(folderOf('PDF 19 Architectural Specialty Interiors/Dental Operatory'), 'PDF 19 Architectural Specialty Interiors/Dental Operatory');
  assert.equal(folderOf('../../etc//passwd'), 'etc/passwd'); assert.equal(folderOf(''), null); assert.equal(rigOf('Quadruped'), 'quadruped'); assert.equal(rigOf('snake'), null);
  assert.deepEqual(materialOf('2k, 0.6 m', 'white oak plank flooring'), { res: '2k', tile_m: 0.6, class: 'wood' });
  assert.deepEqual(materialOf('4k 24 in', 'brushed stainless steel'), { res: '4k', tile_m: 0.6096, class: 'metal' }); assert.equal(materialOf('', 'x'), null);
  assert.equal(materialOf('2k, 1 m', 'Brown Leather').class, 'leather');
  assert.equal(materialOf('2k, 1 m', 'linen fabric').class, 'fabric');
  assert.ok(!/LONG-SIDE/.test(viewWordsFor('red sports car').left));
  assert.equal(viewWordsFor('red sports car').left, VIEW_WORDS.left);
  assert.match(viewWordsFor('Victorian park bench').left, /LONG-SIDE/);
  assert.match(viewWordsFor('Victorian park bench').right, /narrow end elevation/);

  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ instruction: 'make white oak plank flooring', material: '2k, 0.6 m', category: 'PDF 17 Universal Materials and Textures/Wood' }) });
  d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d));
  const mid = d.job.id; assert.equal(d.job.type, 'material'); assert.equal(d.job.status, 'queued', 'a material needs no reference views'); assert.equal(d.job.folder, 'PDF 17 Universal Materials and Textures/Wood');
  d = await (await fetch(base + '/api/inbox/builds' + K)).json(); const mb = d.builds.find(x => x.id === mid);
  assert.equal(mb.type, 'material'); assert.deepEqual(mb.material, { res: '2k', tile_m: 0.6, class: 'wood' }); assert.equal(mb.photos.length, 0);
  const mj = gpuJob(mb, 'app_m'); assert.equal(mj.model, 'material_sdxl'); assert.equal(mj.max_pod_s, 1800); assert.equal(mj.device, 'gpu');
  // the same monthly cap gates a material run: $99.80 spent of $100 -> not started; nothing spent -> one GPU job written
  for (const [spent, want] of [[99.8, '0'], [0, '1']]) {
    const W = join(tmp, 'w' + spent), GJ = join(tmp, 'gj' + spent), RUN = join(tmp, 'run' + spent), outF = join(tmp, 'out' + spent);
    mkdirSync(join(W, mid), { recursive: true }); mkdirSync(join(GJ, 'jobs', 'old'), { recursive: true });
    writeFileSync(join(W, 'builds.json'), JSON.stringify([mb])); writeFileSync(outF, '');
    writeFileSync(join(GJ, 'jobs', 'old', 'gpu_attempts.jsonl'), JSON.stringify({ cost_usd_estimate: spent, finished_utc: new Date().toISOString() }) + '\n');
    execFileSync(process.execPath, ['../tools/app_builds.mjs', 'prepare', W, GJ, RUN], { env: { ...process.env, GITHUB_OUTPUT: outF, MF_APP_URL: base }, stdio: 'pipe' });
    assert.match(readFileSync(outF, 'utf8'), new RegExp('count=' + want), 'cap check for materials at $' + spent);
    if (want === '1') assert.equal(JSON.parse(readFileSync(join(RUN, 'app_' + mid + '_a1', 'job.json'), 'utf8')).model, 'material_sdxl');
    else assert.ok(!existsSync(join(RUN, 'app_' + mid + '_a1', 'job.json')), 'no GPU job written over the cap');
  }
  console.log('ok material build queued in its folder; GPU job; the $100 cap gates it');
  // the maps from a base colour (CPU), then the preview, maps and material.json reach the app
  const alb = join(tmp, 'albedo.png'), mo = join(tmp, 'mat');
  { const w = 256, px = Buffer.alloc(w * w * 4); for (let y = 0; y < w; y++) for (let x = 0; x < w; x++) { const q = (y * w + x) * 4, g = 128 + 60 * Math.sin(x / 5 + Math.sin(y / 13)); px[q] = g + 40; px[q + 1] = g; px[q + 2] = g - 50; px[q + 3] = 255; }
    writeFileSync(alb + '.jpg', jpeg.encode({ data: px, width: w, height: w }, 95).data); }
  execFileSync('python3', ['-c', `from PIL import Image; Image.open(${JSON.stringify(alb + '.jpg')}).save(${JSON.stringify(alb)})`]);
  execFileSync('python3', ['../engine/materials/derive_pbr.py', alb, mo, '--res', '1k', '--tile-m', '0.6', '--class', 'wood', '--name', 'White Oak'], { stdio: 'pipe' });
  const mjson = JSON.parse(readFileSync(join(mo, 'material.json'), 'utf8'));
  assert.deepEqual(Object.keys(mjson.maps).sort(), ['ao', 'basecolor', 'height', 'metallic', 'normal', 'roughness'].map(k => `mat_${k}_1k.png`).sort());
  assert.ok(mjson.checks[0].pass && mjson.checks[1].pass, 'maps tile without a seam'); assert.equal(mjson.tile_m, 0.6); assert.equal(mjson.flags.transmission, false);
  const prev = readFileSync(join(mo, 'preview.glb')); assert.equal(prev.toString('latin1', 0, 4), 'glTF');
  const pj = JSON.parse(prev.toString('utf8', 20, 20 + prev.readUInt32LE(12))); assert.equal(pj.images.length, 3); assert.equal(pj.materials[0].normalTexture.index, 1);
  res = await fetch(base + `/api/inbox/builds/file${K}&id=${mid}&f=mat_normal_1k.png`, { method: 'POST', body: readFileSync(join(mo, 'mat_normal_1k.png')) }); assert.equal(res.status, 409, 'maps only after the preview arrives');
  res = await fetch(base + `/api/inbox/builds/result${K}&id=${mid}&scaled=0&cost=0.05`, { method: 'POST', body: prev }); assert.equal(res.status, 200);
  for (const f of [...Object.keys(mjson.maps), 'material.json']) { res = await fetch(base + `/api/inbox/builds/file${K}&id=${mid}&f=${f}`, { method: 'POST', body: readFileSync(join(mo, f)) }); assert.equal(res.status, 200, f); }
  res = await fetch(base + `/api/inbox/builds/file${K}&id=${mid}&f=mat_ao_1k.png`, { method: 'POST', body: Buffer.from('not a png') }); assert.equal(res.status, 400, 'checked by its first bytes');
  res = await fetch(base + `/api/inbox/builds/file${K}&id=${mid}&f=../server.mjs`, { method: 'POST', body: Buffer.from('x') }); assert.equal(res.status, 404, 'only known file names');
  res = await fetch(base + `/api/inbox/builds/meta${K}&id=${mid}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ material: { checks: mjson.checks } }) }); assert.equal(res.status, 200);
  d = await (await fetch(base + '/api/gen/jobs', { headers: { cookie } })).json(); const mjob = d.jobs.find(j => j.id === mid);
  assert.equal(mjob.status, 'succeeded'); assert.equal(mjob.type, 'material'); assert.equal(mjob.material.files.length, 6); assert.ok(mjob.material.json);
  assert.ok(Buffer.from(await (await fetch(base + mjob.material.files.find(f => f.name === 'mat_normal_1k.png').url, { headers: { cookie } })).arrayBuffer()).equals(readFileSync(join(mo, 'mat_normal_1k.png'))), 'map served');
  assert.equal((await fetch(base + mjob.material.json, { headers: { cookie } })).headers.get('content-type'), 'application/json');
  assert.equal(mjob.sha256, createHash('sha256').update(prev).digest('hex'), 'the decision hash is the preview file');
  console.log('ok material maps derived, preview + maps + material.json in the app');
  // Approve / Deny binds to the exact file; a stale hash is refused; only the signed-in owner
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: mid, decision: 'approve', sha256: 'stale' }) }); assert.equal(res.status, 409);
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { 'X-MF': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ id: mid, decision: 'approve', sha256: mjob.sha256 }) }); assert.equal(res.status, 401);
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: mid, decision: 'deny', sha256: mjob.sha256 }) });
  d = await res.json(); assert.equal(res.status, 200, JSON.stringify(d)); assert.equal(d.decision.decision, 'deny'); assert.equal(d.decision.sha256, mjob.sha256);
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: id2, decision: 'approve', sha256: 'x' }) }); assert.equal(res.status, 409, 'an unfinished build cannot be decided');
  // auto-rig: the rigged copy goes beside the build; the decision then binds to it, and the earlier decision is cleared
  const rglb = Buffer.concat([Buffer.from('glTF'), Buffer.alloc(60, 3)]);
  res = await fetch(base + `/api/inbox/builds/file${K}&id=${id}&f=model_rigged.glb`, { method: 'POST', body: rglb }); assert.equal(res.status, 200);
  res = await fetch(base + `/api/inbox/builds/meta${K}&id=${id}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ rigged: { type: 'quadruped', clips: ['Idle', 'Walk', 'Jog', 'Swim'], bones: 16, sockets: [], root_motion: { Walk: { speed_mps: 1.1, axis: 'forward' } }, checks: [{ name: 'Skeleton built', pass: true, detail: '16 bones' }] } }) });
  assert.equal(res.status, 200);
  d = await (await fetch(base + '/api/gen/jobs', { headers: { cookie } })).json(); const rj = d.jobs.find(j => j.id === id);
  assert.deepEqual(rj.rigged.clips, ['Idle', 'Walk', 'Jog', 'Swim']); assert.equal(rj.rigged.root_motion.Walk.speed_mps, 1.1);
  assert.ok(Buffer.from(await (await fetch(base + rj.rigged.model, { headers: { cookie } })).arrayBuffer()).equals(rglb), 'rigged copy served');
  assert.ok(Buffer.from(await (await fetch(base + rj.model, { headers: { cookie } })).arrayBuffer()).equals(glb), 'build as made unchanged');
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ id, decision: 'approve', sha256: rj.sha256 }) }); assert.equal(res.status, 409, 'must decide on the rigged file shown');
  // 2026-12-04 gate: no passed three-reviewer check on this file, so Approve is refused (Deny stays open)
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ id, decision: 'approve', sha256: rj.rigged.sha256 }) });
  assert.equal(res.status, 409, 'not reviewed: not in the approval queue'); assert.equal((await res.json()).gate, 'review incomplete');
  { const jf = join(tmp, 'gen', id, 'job.json'), job = JSON.parse(readFileSync(jf, 'utf8'));
    const ok = by => ({ by, model: 'm', verdict: 'ready', score: 8, problems: [], missing_references: [], summary: 's' });
    job.review = { sha256: rj.rigged.sha256, at: new Date().toISOString(), inputs: { sources: ['front photo'], renders: ['front'] }, reviews: ['Claude', 'Gemini', 'OpenAI'].map(ok) };
    writeFileSync(jf, JSON.stringify(job)); }
  res = await fetch(base + '/api/builds/decision', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ id, decision: 'approve', sha256: rj.rigged.sha256 }) });
  assert.equal((await res.json()).decision.file, 'model_rigged.glb');
  // category and rig flow from the workflow inputs into the build the builder collects
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a dental operatory chair', faces: 300000, category: 'PDF 19 Architectural Specialty Interiors/Dental Operatory', rig: 'none' }) });
  d = await res.json(); assert.equal(d.job.folder, 'PDF 19 Architectural Specialty Interiors/Dental Operatory'); assert.equal(d.job.rig, null);
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a wolf', match: 'buffalo', rig: 'quadruped', category: 'PDF 18/Animals' }) });
  d = await res.json(); const wolf = d.job.id;
  d = await (await fetch(base + '/api/inbox/builds' + K)).json(); const wb = d.builds.find(x => x.id === wolf); assert.equal(wb.rig, 'quadruped'); assert.equal(wb.folder, 'PDF 18/Animals'); assert.equal(wb.type, 'model');
  console.log('ok Approve / Deny on the exact file; auto-rigged copy beside the build; category and rig reach the builder');
  console.log('PASS test-builds');
} finally { srv.kill(); fakeGem.close(); }
