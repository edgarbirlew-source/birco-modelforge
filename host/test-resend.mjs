// Re-sending finished GPU results kept on mf-gen-jobs (app-builds input `resend`), and the retry when the app answers 502.
import assert from 'node:assert/strict';
import test from 'node:test';
import http from 'node:http';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, existsSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { once } from 'node:events';
import { createHash } from 'node:crypto';
import { execFile, spawn } from 'node:child_process';
import { resendIds } from '../tools/app_builds.mjs';

const glb = () => { // smallest valid GLB: one triangle
  const bin = Buffer.alloc(36); [0, 0, 0, 1, 0, 0, 0, 1, 0].forEach((v, i) => bin.writeFloatLE(v, i * 4));
  const j = Buffer.from(JSON.stringify({ asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }], meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
    accessors: [{ bufferView: 0, componentType: 5126, count: 3, type: 'VEC3', min: [0, 0, 0], max: [1, 1, 0] }], bufferViews: [{ buffer: 0, byteLength: 36 }], buffers: [{ byteLength: 36 }] }).padEnd(4 * Math.ceil(JSON.stringify({}).length / 4)));
  const js = Buffer.concat([j, Buffer.alloc((4 - j.length % 4) % 4, 0x20)]);
  const h = Buffer.alloc(12); h.write('glTF'); h.writeUInt32LE(2, 4); h.writeUInt32LE(12 + 8 + js.length + 8 + 36, 8);
  const c = (b, t) => { const x = Buffer.alloc(8); x.writeUInt32LE(b.length, 0); x.writeUInt32LE(t, 4); return Buffer.concat([x, b]); };
  return Buffer.concat([h, c(js, 0x4e4f534a), c(bin, 0x004e4942)]);
};
const run = (args, env) => new Promise(ok => execFile(process.execPath, args, { env: { ...process.env, ...env } }, (e, out, err) => ok({ code: e ? e.code : 0, out: out + err })));

test('resend ids are cleaned', () => {
  assert.deepEqual(resendIds('job-20261130T194649Z-1f4a32, 20261130T195221Z-11b793 20261130T194649Z-1f4a32,../x'), ['20261130T194649Z-1f4a32', '20261130T195221Z-11b793']);
  assert.deepEqual(resendIds(''), []);
});

test('a result kept on mf-gen-jobs is re-sent after the app answers 502 once; an unknown id is reported', async () => {
  const got = []; let first = true;
  const srv = http.createServer((req, res) => {
    const u = new URL(req.url, 'http://x'); const parts = [];
    req.on('data', c => parts.push(c)); req.on('end', () => {
      if (u.pathname === '/token') return res.end(JSON.stringify({ value: 'tok' }));
      if (u.pathname === '/api/inbox/builds/result') {
        if (first) { first = false; res.writeHead(502); return res.end('{"message":"Application failed to respond"}'); }
        got.push({ id: u.searchParams.get('id'), cost: u.searchParams.get('cost'), bytes: Buffer.concat(parts).length, auth: req.headers.authorization });
        return res.end('{"ok":true}');
      }
      res.writeHead(404); res.end('{}');
    });
  });
  await new Promise(ok => srv.listen(0, ok));
  const base = 'http://127.0.0.1:' + srv.address().port;
  const tmp = mkdtempSync(join(tmpdir(), 'mf-resend-')), GJ = join(tmp, 'gj'), W = join(tmp, 'w');
  const id = '20261130T194649Z-1f4a32', name = 'app_' + id + '_a1', src = join(GJ, 'jobs', name, 'out_gpu');
  mkdirSync(src, { recursive: true });
  writeFileSync(join(GJ, 'jobs', name, 'job.json'), JSON.stringify({ id: name, app_build: { id, name: 'Clinic Casework Run', kind: 'object', type: 'model', attempt: 1 } }));
  writeFileSync(join(src, 'meta.json'), JSON.stringify({ status: 'done', cost_usd_estimate: 0.1449 }));
  writeFileSync(join(src, 'textured.glb'), glb());
  const r = await run(['../tools/app_builds.mjs', 'resend', W, GJ], { MF_APP_URL: base, MF_RESEND: id + ',20990101T000000Z-nope00', MF_APP_RETRY_MS: '10',
    ACTIONS_ID_TOKEN_REQUEST_URL: base + '/token?x=1', ACTIONS_ID_TOKEN_REQUEST_TOKEN: 't' });
  srv.close();
  assert.equal(got.length, 1, r.out); assert.equal(got[0].id, id); assert.equal(got[0].cost, '0.1449'); assert.equal(got[0].auth, 'Bearer tok'); assert.ok(got[0].bytes > 100);
  assert.match(r.out, /app busy, retrying/); assert.match(r.out, /re-sent from app_20261130T194649Z-1f4a32_a1/); assert.match(r.out, /nope00 no kept GPU result/);
  assert.equal(r.code, 1, 'an id that could not be re-sent fails the job so it is seen');
  assert.deepEqual(JSON.parse(readFileSync(join(W, 'succeeded-ids.json'), 'utf8')), [id]);
  assert.ok(existsSync(join(src, 'app_model.glb')));
});

test('a requested rig whose delivery fails keeps a valid base and records the exact attempt separately', async t => {
  const tmp = mkdtempSync(join(tmpdir(), 'mf-rig-receipt-'));
  const id = '20261216T190000Z-ea7100', dir = join(tmp, 'gen', id);
  const work = join(tmp, 'work'), runs = join(tmp, 'run'), archive = join(tmp, 'archive');
  const src = join(runs, 'app_' + id + '_a1'), bytes = glb();
  for (const d of [dir, work, archive, join(src, 'out_gpu')]) mkdirSync(d, { recursive: true });
  const build = { id, name: 'Synthetic non-humanoid preview', route: 'gpu', status: 'building', kind: 'character', attempt: 1, private: true, rig: 'humanoid' };
  writeFileSync(join(dir, 'job.json'), JSON.stringify(build));
  writeFileSync(join(work, 'builds.json'), JSON.stringify([build]));
  writeFileSync(join(src, 'job.json'), '{}');
  writeFileSync(join(src, 'out_gpu', 'meta.json'), '{"status":"done"}');
  writeFileSync(join(src, 'out_gpu', 'mesh.glb'), bytes);
  const reserve = http.createServer(); await new Promise(r => reserve.listen(0, '127.0.0.1', r));
  const port = reserve.address().port; await new Promise(r => reserve.close(r));
  const base = 'http://127.0.0.1:' + port, key = 'loopback-rig-fixture';
  const app = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_GEN_DIR: join(tmp, 'gen'),
    MF_UPLOAD_DIR: join(tmp, 'uploads'), MF_INBOX_KEY: key, MF_PASSWORD: key, MF_SECRET: key }, stdio: ['ignore', 'pipe', 'pipe'] });
  t.after(async () => {
    if (app.exitCode === null && app.signalCode === null) { const done = once(app,'exit'); app.kill(); await done; }
    rmSync(tmp, { recursive: true, force: true });
  });
  await new Promise((resolve, reject) => {
    app.once('exit', c => reject(Error('fixture server exited with ' + c)));
    app.stdout.on('data', d => { if (String(d).includes('listening')) resolve(); });
  });
  const routes = [];
  const proxy = http.createServer(async (request, res) => {
    try {
      const reqURL = new URL(request.url, base);
      if (reqURL.pathname === '/token') return res.end('{"value":"only-loopback"}');
      const parts = []; for await (const chunk of request) parts.push(chunk);
      if (reqURL.pathname === '/api/inbox/builds/file') {
        // Only sidecar delivery fails; the valid base and meta use the real server.
        routes.push([reqURL.pathname, 503]); res.writeHead(503); return res.end('{}');
      }
      reqURL.searchParams.set('key', key);
      const result = await fetch(reqURL, { method: request.method, headers: {'content-type': request.headers['content-type'] || 'application/json'}, body: Buffer.concat(parts) });
      routes.push([reqURL.pathname, result.status]); res.writeHead(result.status); res.end(await result.text());
    } catch (e) { res.writeHead(500); res.end(e.message); }
  });
  await new Promise(r => proxy.listen(0, '127.0.0.1', r));
  t.after(() => { proxy.closeAllConnections(); proxy.close(); });
  const target = 'http://127.0.0.1:' + proxy.address().port;
  const l = await run(['../tools/app_builds.mjs', 'finish', work, archive, runs], { MF_APP_URL: target, MF_APP_TRIES: '1',
    ACTIONS_ID_TOKEN_REQUEST_URL: target + '/token?fixture=1', ACTIONS_ID_TOKEN_REQUEST_TOKEN: 't' });
  assert.equal(l.code, 0, l.out);
  assert.deepEqual(routes, [['/api/inbox/builds/result', 200], ['/api/inbox/builds/file', 503], ['/api/inbox/builds/meta', 200]]);
  const record = () => JSON.parse(readFileSync(join(dir,'job.json'),'utf8'));
  const done = record();
  assert.equal(done.status, 'succeeded');
  assert.equal(done.rigged.file, null);
  assert.equal(done.rigged.failed, true);
  assert.equal(done.rigged.baseSha256, createHash('sha256').update(bytes).digest('hex'));
  assert.equal(done.rigged.attempt, 1);
  assert.match(done.step, /Base preview kept.*did not finish/);
  assert.deepEqual(readFileSync(join(dir,'model.glb')), bytes);
  assert.equal(existsSync(join(dir,'model_rigged.glb')), false);
  const stale = await fetch(base + '/api/inbox/builds/meta?' + new URLSearchParams({ id, key }), {
    method: 'POST', headers: {'content-type':'application/json'},
    body: JSON.stringify({rigFailure:{attempt:2,baseSha256:done.sha256,reason:'Stale receipt must not replace the current result'}}),
  });
  assert.equal(stale.status, 409);
  assert.deepEqual(record(), done);
});
