// Problem reports with screenshots: save, list, pictures, state, GitHub sync sign-in, and "fix this" aimed at the circled part.
import assert from 'node:assert/strict';
import test from 'node:test';
import { spawn } from 'node:child_process';
import { generateKeyPairSync, createSign } from 'node:crypto';
import { mkdtemp, readFile, rm, readdir } from 'node:fs/promises';
import { once } from 'node:events';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createServer } from 'node:net';
import { cleanReport, verifyActionsToken } from './issues.mjs';
import { plan, runEdit } from './edit-plan.mjs';
import { readGLB, bbox } from './edit-engine.mjs';

const PNG = 'data:image/png;base64,' + Buffer.from('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082', 'hex').toString('base64');
const HTML = 'data:image/png;base64,' + Buffer.from('<html><script>alert(1)</script></html>').toString('base64');

test('reports are cleaned: real pictures only, size and count limits, a note or picture required', () => {
  assert.throws(() => cleanReport({ source: 'library', modelId: 'x' }), /picture or write/);
  assert.throws(() => cleanReport({ note: 'x', images: [{ data: HTML }] }), /not a real PNG/);
  assert.throws(() => cleanReport({ note: 'x', images: [{ data: 'data:image/svg+xml;base64,AAAA' }] }), /not a JPEG/);
  assert.throws(() => cleanReport({ note: 'x', images: Array(7).fill({ data: PNG }) }), /Up to 6/);
  const r = cleanReport({ source: 'library', modelId: 'ccc_hotrod_v3', note: ' grille is flat ', images: [{ data: PNG, kind: 'snapshot', marks: [{ x: 0.5, y: 0.4, r: 0.1 }], hits: [{ name: 'grille_shell', node: 10, local: [0, 1, 2] }], camera: { position: [1, 2, 3], target: [0, 0, 0], fov: 40 } }] });
  assert.equal(r.note, 'grille is flat'); assert.equal(r.images[0].ext, 'png'); assert.equal(r.images[0].hits[0].node, 10); assert.equal(r.images[0].kind, 'snapshot');
});

test('GitHub sync sign-in: only this repo, main branch, the app-issues workflow, our audience, a valid signature', async () => {
  const { privateKey, publicKey } = generateKeyPairSync('rsa', { modulusLength: 2048 });
  const jwk = { ...publicKey.export({ format: 'jwk' }), kid: 'k1', alg: 'RS256' };
  const getKeys = async () => [jwk], now = 1_900_000_000;
  const tok = (claims, key = privateKey) => { const h = Buffer.from(JSON.stringify({ alg: 'RS256', kid: 'k1' })).toString('base64url'), c = Buffer.from(JSON.stringify(claims)).toString('base64url'); const s = createSign('RSA-SHA256'); s.update(h + '.' + c); return h + '.' + c + '.' + s.sign(key).toString('base64url'); };
  const good = { iss: 'https://token.actions.githubusercontent.com', aud: 'modelforge-issues', exp: now + 300, repository: 'edgarbirlew-source/birco-modelforge', ref: 'refs/heads/main', job_workflow_ref: 'edgarbirlew-source/birco-modelforge/.github/workflows/app-issues.yml@refs/heads/main' };
  assert.ok(await verifyActionsToken(tok(good), { getKeys, now }));
  for (const bad of [{ repository: 'someone/else' }, { ref: 'refs/heads/feature' }, { aud: 'other' }, { exp: now - 1 }, { iss: 'https://evil' }, { job_workflow_ref: 'edgarbirlew-source/birco-modelforge/.github/workflows/other.yml@refs/heads/main' }])
    assert.equal(await verifyActionsToken(tok({ ...good, ...bad }), { getKeys, now }), null, JSON.stringify(bad));
  const other = generateKeyPairSync('rsa', { modulusLength: 2048 }).privateKey;
  assert.equal(await verifyActionsToken(tok(good, other), { getKeys, now }), null, 'wrong signature');
  assert.equal(await verifyActionsToken('a.b.c', { getKeys, now }), null);
});

test('a circled part becomes the target of "make this bigger"; nothing circled keeps the old meaning', async () => {
  const src = await readFile(new URL('./public/models/data/ccc_hotrod_v3.glb', import.meta.url));
  const doc = await readGLB(Buffer.from(src)), lamp = doc.parts.find(p => p.name === 'lamp_chrome');
  const focus = { hits: [{ node: lamp.node, name: lamp.name, local: [0, 0, 0] }] };
  assert.deepEqual(plan('make this bigger', doc, focus).steps.map(s => [s.op, s.label]), [['scale', 'lamp_chrome']]);
  assert.deepEqual(plan('make this bigger', doc).steps.map(s => [s.op, s.label]), [['scale', 'the whole model']]);
  // a named part still wins over the circle
  assert.deepEqual(plan('make the mirror bigger', doc, focus).steps.map(s => s.label), ['mirror']);
  // a node index that no longer matches its name falls back to the name
  assert.deepEqual(plan('make it bigger', doc, { hits: [{ node: 999, name: 'mirror' }] }).steps.map(s => s.label), ['mirror']);
  const r = await runEdit(src, 'this is too small', { focus });
  assert.equal(r.changed, true); assert.ok(r.changedParts.includes('lamp_chrome'));
  const named = await runEdit(src, 'make the lamp_chrome bigger');
  assert.deepEqual(r.changedParts, named.changedParts, 'same as naming the part (parts riding on it move with it)');
  assert.ok(!r.changedParts.includes('body_shell') && !r.changedParts.some(n => /wheel/.test(n)));
});

test('on a one-piece model the circle picks the area around it, not the whole model', async () => {
  const src = await readFile(new URL('./public/models/data/ccc_hotrod_v3.glb', import.meta.url));
  const doc = await readGLB(Buffer.from(src)); doc.parts.forEach(p => { if (p.name !== 'body_shell') p.removed = true; });
  const body = doc.parts.find(p => p.name === 'body_shell'), b = bbox([body]);
  const local = (() => { const m = body.matrix, w = b.center; return [w[0] - m[12], w[1] - m[13], w[2] - m[14]]; })(); // body_shell has no rotation or scale
  const s = plan('this is lumpy', doc, { hits: [{ node: body.node, name: body.name, local }] }).steps;
  assert.equal(s[0].op, 'smooth'); assert.ok(s[0].region, 'has an area'); assert.ok(s[0].region.size[2] < b.size[2] * 0.9, 'smaller than the model');
});

test('signed-in pages save and list reports with pictures; builders read them only with a key or the GitHub sign-in', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'mf-issues-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const free = createServer(); free.listen(0, '127.0.0.1'); await once(free, 'listening'); const port = free.address().port; await new Promise(ok => free.close(ok));
  const url = 'http://127.0.0.1:' + port;
  const srv = spawn(process.execPath, ['server.mjs'], { cwd: new URL('.', import.meta.url), env: { ...process.env, PORT: String(port), MF_PASSWORD: 'pw', MF_SECRET: 's', MF_ISSUES_DIR: dir, MF_INBOX_KEY: 'inbox-key', MF_CORRECTIONS_DIR: join(dir, 'c'), MF_GEN_DIR: join(dir, 'g') }, stdio: ['ignore', 'pipe', 'inherit'] });
  t.after(() => srv.kill());
  let log = ''; srv.stdout.on('data', d => { log += d; });
  for (let i = 0; i < 50 && !log.includes('listening'); i++) await new Promise(r => setTimeout(r, 100));
  const login = await fetch(url + '/login', { method: 'POST', body: 'password=pw', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
  const cookie = login.headers.get('set-cookie').split(';')[0];
  const post = (p, b, h = {}) => fetch(url + p, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-MF': '1', Cookie: cookie, ...h }, body: JSON.stringify(b) });
  assert.equal((await fetch(url + '/api/issues?source=library&modelId=ccc_hotrod_v3')).status, 401, 'needs sign-in');
  assert.equal((await post('/api/issues', { note: 'x' }, { 'X-MF': '' })).status, 403, 'needs the app header');
  assert.equal((await post('/api/issues', { note: 'x', images: [{ data: HTML }] })).status, 400);
  const r = await post('/api/issues', { source: 'library', modelId: 'ccc_hotrod_v3', title: 'Hot rod v3', version: 2, view: 'front', note: 'The grille looks flat.', images: [{ data: PNG, kind: 'snapshot', hits: [{ name: 'grille_shell', node: 10, local: [0, 0, 0] }] }, { data: PNG }] });
  assert.equal(r.status, 201); const { issue } = await r.json();
  assert.equal(issue.images.length, 2); assert.equal(issue.state, 'open'); assert.equal(issue.model.version, 2);
  const list = await (await fetch(url + '/api/issues?source=library&modelId=ccc_hotrod_v3', { headers: { Cookie: cookie } })).json();
  assert.equal(list.issues.length, 1); assert.equal(list.issues[0].note, 'The grille looks flat.');
  const other = await (await fetch(url + '/api/issues?source=library&modelId=recon_v7', { headers: { Cookie: cookie } })).json();
  assert.equal(other.issues.length, 0, 'reports stay with their model');
  const img = await fetch(url + issue.images[0].url, { headers: { Cookie: cookie } });
  assert.equal(img.status, 200); assert.equal(img.headers.get('content-type'), 'image/png'); assert.match(img.headers.get('content-security-policy'), /default-src 'none'/);
  const st = await post('/api/issues/state', { id: issue.id, state: 'fixed', note: 'done' });
  assert.equal((await st.json()).issue.state, 'fixed');
  assert.match(log, /mf-issue .*grille_shell/, 'one log line per report');
  // builders: no key, wrong key, forged token refused; the key works and sync marks the report
  assert.equal((await fetch(url + '/api/inbox/issues')).status, 403);
  assert.equal((await fetch(url + '/api/inbox/issues?key=nope')).status, 403);
  assert.equal((await fetch(url + '/api/inbox/issues', { headers: { Authorization: 'Bearer a.b.c' } })).status, 403);
  const inbox = await (await fetch(url + '/api/inbox/issues?unsynced=1&key=inbox-key')).json();
  assert.equal(inbox.issues.length, 1);
  assert.equal((await fetch(url + '/api/inbox/issues/image?key=inbox-key&id=' + issue.id + '&n=2')).status, 200);
  assert.equal((await fetch(url + '/api/inbox/issues/synced?key=inbox-key', { method: 'POST', body: JSON.stringify({ id: issue.id, number: 301, url: 'https://github.com/x/y/issues/301' }) })).status, 200);
  assert.equal((await (await fetch(url + '/api/inbox/issues?unsynced=1&key=inbox-key')).json()).issues.length, 0);
  assert.ok((await readdir(join(dir, issue.id))).includes('2.png'));
});

test('a circle on a one-piece body never resizes the whole model', async () => {
  const src = await readFile(new URL('./public/models/data/ccc_hotrod_v3.glb', import.meta.url));
  const doc = await readGLB(Buffer.from(src)), body = doc.parts.find(p => p.name === 'body_shell');
  const p = plan('make this bigger', doc, { hits: [{ node: body.node, name: body.name, local: [0, 0, 0] }] });
  assert.equal(p.steps.length, 0); assert.match(p.skipped[0].reason, /one piece/);
});
