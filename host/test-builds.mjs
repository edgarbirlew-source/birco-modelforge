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
import { readInstruction, understand, facesOf } from './builds.mjs';
import { scaleGlb } from '../tools/app_builds.mjs';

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
console.log('ok real-size scaling');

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
  fake.close(); process.env.ANTHROPIC_BASE_URL = 'http://127.0.0.1:9';
  const v = await understand('make a deer', [{ file: f0, ext: 'jpg' }]); assert.equal(v.by, 'word reader'); assert.equal(v.name, 'Deer');
  delete process.env.ANTHROPIC_API_KEY; delete process.env.ANTHROPIC_BASE_URL;
  console.log('ok Claude reads the instruction and picks the photo; falls back to the word reader');
}

// 3. the server flow
const tmp = mkdtempSync(join(tmpdir(), 'mf-builds-'));
const port = 19900 + Math.floor(Math.random() * 90), base = `http://127.0.0.1:${port}`;
const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'p', MF_GEN_DIR: join(tmp, 'gen'), MF_UPLOAD_DIR: join(tmp, 'up'),
  MF_INBOX_KEY: 'inbox-key', MF_GITHUB_TOKEN: '', ANTHROPIC_API_KEY: '' }, stdio: ['ignore', 'inherit', 'inherit'] });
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
  assert.equal(done.status, 'succeeded'); assert.equal(done.cost, 0.07); assert.ok(done.size.applied); assert.equal(d.gpu.cap, 10);
  const m = Buffer.from(await (await fetch(base + done.model, { headers: { cookie } })).arrayBuffer()); assert.ok(m.equals(glb), 'model served for the Workbench');
  res = await fetch(base + '/api/builds/retry?id=' + id, { method: 'POST', headers: H }); assert.equal(res.status, 409, 'a finished build is not rerun');
  console.log('ok builder inbox: list, photos, status, result; model ready');

  res = await fetch(base + '/api/builds', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a deer', uploads: [a] }) });
  const id2 = (await res.json()).job.id;
  await fetch(base + '/api/inbox/builds/status' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: id2, status: 'failed', error: 'no GPU available' }) });
  res = await fetch(base + '/api/builds/retry?id=' + id2, { method: 'POST', headers: H }); d = await res.json();
  assert.equal(res.status, 200); assert.equal(d.job.status, 'queued');
  d = await (await fetch(base + '/api/inbox/builds' + K)).json(); assert.equal(d.builds[0].attempt, 2, 'retry is a new paid attempt');
  res = await fetch(base + '/api/inbox/builds/create' + K, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: 'make a bison', match: 'buffalo' }) });
  d = await res.json(); assert.equal(res.status, 200); assert.equal(d.job.images.length, 2, 'builder queues from uploads whose note matches');
  console.log('ok retry and builder-queued builds');
  console.log('PASS test-builds');
} finally { srv.kill(); }
