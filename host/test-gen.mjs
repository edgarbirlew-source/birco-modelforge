// Offline test of the on-screen image to 3D flow (node test-gen.mjs). A fake Replicate API on localhost stands in
// for the paid service, so no money is spent: upload, start, poll, model saved, spend ledger, cap refusal.
import { spawn } from 'node:child_process';
import http from 'node:http';
import { mkdtempSync, rmSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';
import { replaceRodinCharacterView, rodinCharacterRecipe } from './gen.mjs';
const jpgBytes = v => Buffer.from([0xff, 0xd8, 0xff, v]);
const threeViews = [jpgBytes(0), jpgBytes(1), jpgBytes(2)];
const croppedSheet = jpgBytes(3);
assert.deepEqual(replaceRodinCharacterView(threeViews, 1, croppedSheet), [threeViews[0], croppedSheet, threeViews[2]]);
assert.deepEqual(replaceRodinCharacterView(threeViews.slice(0, 1), 0, croppedSheet), [croppedSheet]);
assert.equal(replaceRodinCharacterView(threeViews, -1, croppedSheet), threeViews);
assert.equal(replaceRodinCharacterView(threeViews, 1, Buffer.from('not a JPEG')), threeViews);
assert.deepEqual(threeViews, [jpgBytes(0), jpgBytes(1), jpgBytes(2)]);
const storedRodinJob = { kind: 'character', prediction: 'prior-prediction', images: ['first', 'second', 'third'],
  input: { tier: 'Gen-2', quality: 'high', material: 'PBR', mesh_mode: 'Quad',
    geometry_file_format: 'glb', tapose: true, images: 3, prompt: 'private work note' } };
assert.deepEqual(rodinCharacterRecipe(storedRodinJob), { version: 'rodin-character-gen2-v1', provider: 'hyper3d/rodin',
  tier: 'Gen-2', quality: 'high', material: 'PBR', meshMode: 'Quad', format: 'glb', tPose: true, referenceCount: 3 });
assert.equal(rodinCharacterRecipe({ ...storedRodinJob, route: 'gpu' }), null);
assert.equal(rodinCharacterRecipe({ ...storedRodinJob, images: ['first'] }), null);
assert.equal(rodinCharacterRecipe({ ...storedRodinJob, input: { ...storedRodinJob.input, tapose: false } }), null);
console.log('ok character crop preserves separate references; exact source recipe is safe to display');

const gen = mkdtempSync(join(tmpdir(), 'mf-gen-'));
const GLB = Buffer.from('glTF fake model bytes');
const seen = { files: 0, predictions: [], auth: new Set() }; let polls = 0;
const fake = http.createServer(async (req, res) => {
  seen.auth.add(req.headers.authorization); let body = ''; for await (const c of req) body += c;
  const j = o => { res.writeHead(200, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(o)); };
  if (req.method === 'POST' && req.url === '/files') { seen.files++; return j({ urls: { get: 'https://api.replicate.com/v1/files/f' + seen.files } }); }
  if (req.method === 'POST' && req.url === '/models/hyper3d/rodin/predictions') { const p = JSON.parse(body); seen.predictions.push(p.input); return j({ id: 'pred' + seen.predictions.length, status: 'starting' }); }
  if (req.method === 'GET' && req.url.startsWith('/predictions/')) { polls++; return j(polls < 2 ? { status: 'processing' } : { status: 'succeeded', output: { geometry: [`http://127.0.0.1:${fp}/out.glb`] } }); }
  if (req.url === '/out.glb') { res.writeHead(200); return res.end(GLB); }
  res.writeHead(404); res.end('{}');
});
await new Promise(r => fake.listen(0, '127.0.0.1', r)); const fp = fake.address().port;
const port = 19100 + Math.floor(Math.random() * 800), base = `http://127.0.0.1:${port}`;
const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'p', MF_GEN_DIR: gen, MF_UPLOAD_DIR: join(gen, 'up'),
  REPLICATE_API_TOKEN: 'fake-token', MF_REPLICATE_API: `http://127.0.0.1:${fp}`, MF_SPEND_CAP_USD: '4', MF_EFFORT_CAP_USD: '1' }, stdio: 'inherit' });
await new Promise(r => setTimeout(r, 600));
const ok = (c, m) => { if (!c) { console.error('FAIL', m); srv.kill(); fake.close(); process.exit(1); } console.log('ok', m); };
try {
  let r = await fetch(base + '/login', { method: 'POST', body: 'password=p', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
  const cookie = r.headers.get('set-cookie').split(';')[0], H = { cookie, 'X-MF': '1', 'Content-Type': 'application/json' };
  let q = await (await fetch(base + '/api/gen/quote', { headers: { cookie } })).json();
  ok(q.token_set && q.spent === 1.6 && q.cap === 4 && q.effort_cap === 1 && q.effort_spent === 0 && q.allowed, 'quote with key: $1.60 prior spend of $4.00, effort cap $1.00 with $0 spent since 2026-12-14');
  const jpg = 'data:image/jpeg;base64,' + Buffer.concat([Buffer.from([0xff, 0xd8, 0xff]), Buffer.alloc(300, 7)]).toString('base64');
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: H, body: JSON.stringify({ images: ['data:text/html;base64,PHA+'], kind: 'object', confirm: { est: .8, spent: 1.6 } }) }); ok(r.status === 400, 'non-JPEG refused');
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: H, body: JSON.stringify({ images: [jpg], kind: 'object', confirm: { est: .8, spent: 1.0 } }) }); ok(r.status === 409 && seen.predictions.length === 0, 'stale confirm (spend changed) refused, nothing sent');
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: H, body: JSON.stringify({ images: [jpg, jpg], kind: 'vehicle', name: 'Test car <b>', prompt: 'red', confirm: { est: .8, spent: 1.6 } }) });
  let d = await r.json(); ok(r.ok && d.job.status === 'starting' && d.quote.spent === 2.4, 'run started after confirm; ledger now $2.40');
  ok(seen.files === 2 && seen.predictions[0].mesh_mode === 'Raw' && seen.predictions[0].tapose === false && seen.predictions[0].tier === 'Gen-2' && seen.predictions[0].prompt === 'red' && seen.auth.has('Bearer fake-token'), 'vehicle run: 2 images uploaded, Gen-2 Raw mesh, key sent only to the API');
  ok(d.job.name === 'Test car b', 'name cleaned');
  const L = JSON.parse(readFileSync(join(gen, 'spend.json'), 'utf8')); ok(L.runs.length === 1 && L.runs[0].prediction === 'pred1' && L.runs[0].confirmed_on_screen, 'ledger records the run with its prediction');
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: H, body: JSON.stringify({ images: [jpg], kind: 'character', confirm: { est: .8, spent: 2.4 } }) });
  ok(r.status === 402 && /REFUSED.*effort cap/.test((await r.json()).error) && seen.predictions.length === 1, 'run over the effort cap refused before anything is sent (overall cap not yet reached; prior runs do not count toward the effort)');
  let jobs; for (let i = 0; i < 6; i++) { await new Promise(r => setTimeout(r, 4200)); jobs = (await (await fetch(base + '/api/gen/jobs', { headers: { cookie } })).json()).jobs; if (jobs[0].status === 'succeeded') break; }
  ok(jobs.length === 1 && jobs[0].status === 'succeeded' && jobs[0].model, 'job finishes and lands in the model list');
  r = await fetch(base + jobs[0].model, { headers: { cookie } }); ok(r.ok && Buffer.from(await r.arrayBuffer()).equals(GLB) && r.headers.get('content-type') === 'model/gltf-binary', 'model file served');
  r = await fetch(base + jobs[0].images[1], { headers: { cookie } }); ok(r.ok && r.headers.get('content-type') === 'image/jpeg', 'input picture served');
  r = await fetch(base + jobs[0].model, { redirect: 'manual' }); ok(r.status === 401, 'model file private without sign-in');
  console.log('gen: all checks passed');
} finally { srv.kill(); fake.close(); rmSync(gen, { recursive: true, force: true }); }
