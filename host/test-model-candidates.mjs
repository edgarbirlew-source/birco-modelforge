import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createHash } from 'node:crypto';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

test('signed-in candidate reviews persist on storage and bind to exact revisions', async () => {
  const storage = await mkdtemp(join(tmpdir(), 'mf-candidate-test-'));
  const port = 20000 + Math.floor(Math.random() * 10000);
  const base = 'http://127.0.0.1:' + port;
  const route = '/api/model-candidates';
  const password = 'isolated-review-test';
  const model = 'sports-ball-tennis-type-2';
  const link = '/models/?m=candidate-' + model;
  const login = '/login?next=models&m=candidate-' + model;
  let child, stderr = '';
  async function start() {
    child = spawn(process.execPath, ['server.mjs'], {
      cwd: new URL('.', import.meta.url),
      env: { ...process.env, PORT: String(port), MF_PASSWORD: password, MF_CANDIDATE_DECISIONS_DIR: storage },
    });
    child.stderr.on('data', chunk => { stderr = (stderr + chunk).slice(-4000); });
    await Promise.race([
      once(child.stdout, 'data'),
      once(child, 'exit').then(() => { throw new Error('Test server stopped before listening'); }),
    ]);
  }
  async function stop() {
    if (child?.exitCode === null && child.signalCode === null) {
      const exited = once(child, 'exit');
      child.kill();
      await exited;
    }
  }
  const request = (path, options) => fetch(base + path, { redirect: 'manual', ...options });
  try {
    await start();
    assert.equal((await request(route)).status, 401);
    assert.equal((await request(link)).headers.get('location'), login);
    const signedIn = await request(login, { method: 'POST', body: new URLSearchParams({ password }) });
    assert.equal(signedIn.headers.get('location'), link);
    const cookie = signedIn.headers.get('set-cookie').split(';')[0];
    const headers = { cookie };
    async function candidates() {
      const response = await request(route, { headers });
      assert.equal(response.headers.get('cache-control'), 'no-store');
      return (await response.json()).candidates;
    }
    const items = await candidates();
    const tennis = items.find(item => item.id === model);
    assert.equal(tennis.version, 'v3');
    assert.equal(tennis.decision, null);
    assert.equal(items.filter(item => item.batch === '01' && item.decision?.decision === 'approve').length, 9);
    assert.equal(items.find(item => item.id === 'sports-ball-table-tennis-40mm').decision.decision, 'approve');
    assert.equal((await request(tennis.levels[0].glb)).status, 401);
    for (const level of tennis.levels) {
      const file = await request(level.glb, { headers });
      assert.equal(file.headers.get('cache-control'), 'private, no-store');
      assert.equal(createHash('sha256').update(Buffer.from(await file.arrayBuffer())).digest('hex'), level.sha256);
    }
    const registered = await request(route, { headers }).then(response => response.json());
    assert.equal(registered.kits.length, 2);
    const memberIds = new Set();
    for (const kit of registered.kits) {
      assert.equal(kit.memberIds.length, 5);
      assert.equal((await request(kit.glb)).status, 401);
      const response = await request(kit.glb, { headers });
      assert.equal(response.status, 200, kit.id + ': ' + stderr);
      assert.equal(response.headers.get('cache-control'), 'private, no-store');
      const file = Buffer.from(await response.arrayBuffer());
      assert.equal(file.toString('ascii', 0, 4), 'glTF');
      assert.equal(file.readUInt32LE(8), file.length);
      const gltf = JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12)));
      const members = gltf.extras.modelForgeKit.members;
      assert.equal(members.length, kit.memberIds.length);
      for (const member of members) {
        assert.equal(memberIds.has(member.assetId), false);
        memberIds.add(member.assetId);
        const original = items.find(item => item.id === member.assetId);
        assert.equal(member.revision, original.revision);
        assert.deepEqual(member.levels.map(({id,sourceSha256}) => [id,sourceSha256]), original.levels.map(({id,sha256}) => [id,sha256]));
        assert.equal(gltf.nodes[member.node].extras.modelForgeMember.assetId, original.id);
        assert.deepEqual(gltf.nodes[member.node].children, member.levels.map(level => level.node));
      }
      const head = await request(kit.glb, { headers, method: 'HEAD' });
      assert.equal(head.status, 200);
      assert.equal(head.headers.get('content-length'), String(file.length));
    }
    assert.equal(memberIds.size, 10);
    assert.equal((await request(route + '/kit?id=unknown', { headers })).status, 404);
    const vote = (decision, revision = tennis.revision, extra = { 'X-MF': '1' }) => request(route + '/decision', {
      method: 'POST', headers: { ...headers, ...extra, 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: model, revision, decision }),
    });
    assert.equal((await vote('approve', tennis.revision, {})).status, 403);
    assert.equal((await vote('approve', 'a'.repeat(64))).status, 409);
    assert.equal((await vote('approve')).status, 200);
    assert.equal((await candidates()).find(item => item.id === model).decision.decision, 'approve');
    assert.equal((await vote('deny')).status, 200);
    await stop();
    await start();
    assert.equal((await candidates()).find(item => item.id === model).decision.decision, 'deny');
  } finally {
    await stop();
    await rm(storage, { recursive: true, force: true });
  }
});
