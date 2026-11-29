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
  let child;
  async function start() {
    child = spawn(process.execPath, ['server.mjs'], {
      cwd: new URL('.', import.meta.url),
      env: { ...process.env, PORT: String(port), MF_PASSWORD: password, MF_CANDIDATE_DECISIONS_DIR: storage },
    });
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
