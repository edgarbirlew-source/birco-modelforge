// Re-sending finished GPU results kept on mf-gen-jobs (app-builds input `resend`), and the retry when the app answers 502.
import assert from 'node:assert/strict';
import test from 'node:test';
import http from 'node:http';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { execFile } from 'node:child_process';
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
