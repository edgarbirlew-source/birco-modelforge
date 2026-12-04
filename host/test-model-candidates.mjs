import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createHash } from 'node:crypto';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

test('numbered work orders expose private, selectable kit members with exact source hashes', async () => {
  const root = await mkdtemp(join(tmpdir(), 'mf-work-order-kits-'));
  try {
    const version = 'v1';
    const doc = Buffer.from(JSON.stringify({
      asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }],
      nodes: [{ mesh: 0 }], meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
      buffers: [{ byteLength: 36 }], bufferViews: [{ buffer: 0, byteLength: 36 }],
      accessors: [{ bufferView: 0, componentType: 5126, count: 3, type: 'VEC3', min: [0, 0, 0], max: [1, 1, 0] }],
    }));
    const jsonLength = 4 * Math.ceil(doc.length / 4);
    const glb = Buffer.alloc(28 + jsonLength + 36);
    glb.write('glTF', 0);
    glb.writeUInt32LE(2, 4);
    glb.writeUInt32LE(glb.length, 8);
    glb.writeUInt32LE(jsonLength, 12);
    glb.write('JSON', 16);
    glb.fill(32, 20, 20 + jsonLength);
    doc.copy(glb, 20);
    glb.writeUInt32LE(36, 20 + jsonLength);
    glb.write('BIN\0', 24 + jsonLength);
    glb.writeFloatLE(1, 40 + jsonLength);
    glb.writeFloatLE(1, 56 + jsonLength);
    const sha256 = createHash('sha256').update(glb).digest('hex');
    const kit = {
      id: 'pdf-03-city', title: 'City buildings', category: 'world', spacing: 48,
      models: ['tower', 'office'].map(id => ({ id, title: id, version, levels: [{ id: 'lod0', sha256 }] })),
    };
    for (const model of kit.models) {
      const path = join(root, 'owner-review/numbered-pdfs', kit.id, model.id, version);
      await mkdir(path, { recursive: true });
      await writeFile(join(path, 'lod0.glb'), glb);
    }
    await mkdir(join(root, 'models'));
    for (const file of ['owner-review/batch-01.json', 'models/library.json', 'models/pending.json']) {
      await writeFile(join(root, file), JSON.stringify({ models: [] }));
    }
    await writeFile(join(root, 'owner-review/numbered-pdfs.json'), JSON.stringify({ kits: [kit] }));
    const { handleModelCandidates } = await import('./model-candidates.mjs');
    const route = '/api/model-candidates';
    const list = await handleModelCandidates({ method: 'GET' }, {}, new URL('http://example.test' + route), {
      root, json: (_res, status, body) => { assert.equal(status, 200); return body; },
    });
    assert.deepEqual(list.kits.map(entry => entry.memberIds), [['tower', 'office']]);
    assert.equal(list.candidates[0].levels[0].sha256, sha256);
    const bytes = await handleModelCandidates({ method: 'GET' }, {
      writeHead: (status, headers) => {
        assert.equal(status, 200);
        assert.equal(headers['Cache-Control'], 'private, no-store');
      },
      end: buffer => buffer,
    }, new URL('http://example.test' + list.kits[0].glb), { root });
    const packed = JSON.parse(bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)));
    const members = packed.extras.modelForgeKit.members;
    assert.deepEqual(members.map(member => packed.nodes[member.node].translation), [[0, 0, 0], [48, 0, 0]]);
    assert.deepEqual(members.map(member =>
      [member.assetId, member.revision, member.levels[0].sourceSha256]),
    list.candidates.map(candidate => [candidate.id, candidate.revision, sha256]));
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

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
      env: { ...process.env, PORT: String(port), MF_PASSWORD: password, MF_CANDIDATE_DECISIONS_DIR: storage, MF_REVIEW_GATE_DIR: join(storage, 'gate') },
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
    const batchKits = registered.kits.filter(kit => kit.id.startsWith('batch-01-'));
    assert.deepEqual(batchKits.map(({ category, memberIds }) => [category, memberIds.length]), [
      ['world', 3], ['building-materials', 2], ['objects', 5],
    ]);
    assert.deepEqual(batchKits.find(kit => kit.category === 'building-materials').memberIds, [
      'world-cmu-8x8x16-two-core', 'world-cmu-4x8x16-solid',
    ]);
    for (const kit of registered.kits.filter(kit => kit.id.startsWith('pdf-02-'))) {
      assert.equal(kit.category, 'trees');
      assert.equal(kit.collection, 'scn_trees');
    }
    for (const kit of registered.kits.filter(kit => kit.id.startsWith('pdf-03-city'))) {
      assert.equal(kit.category, 'buildings');
    }
    assert.equal(registered.kits.find(kit => kit.id === 'pdf-03-street-01')?.category, 'street-furniture');
    const memberIds = new Set();
    for (const kit of batchKits) {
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
        assert.equal(original.category, kit.category);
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
    // 2026-12-04 gate: not reviewed, needs correction, incomplete or stale = not in the approval queue; Deny stays open
    assert.equal(tennis.review.status, 'review incomplete');
    let refused = await vote('approve'); assert.equal(refused.status, 409); assert.equal((await refused.json()).gate, 'review incomplete');
    const sha = tennis.levels[0].sha256, gateFile = join(storage, 'gate', model + '.json');
    await mkdir(join(storage, 'gate'), { recursive: true });
    const gate = (status, sha256 = sha) => writeFile(gateFile, JSON.stringify({ id: model, sha256, status, passed: status === 'passed', reasons: [], majors: [],
      reviews: ['Claude', 'Gemini', 'OpenAI'].map(by => ({ by, verdict: status === 'passed' ? 'ready' : 'fix first', score: 7, problems: [] })) }));
    await gate('needs correction');
    refused = await vote('approve'); assert.equal(refused.status, 409); assert.equal((await refused.json()).gate, 'needs correction');
    assert.equal((await candidates()).find(item => item.id === model).review.status, 'needs correction');
    await gate('review incomplete');
    assert.equal((await vote('approve')).status, 409);
    await gate('passed', 'c'.repeat(64));
    assert.equal((await vote('approve')).status, 409, 'a pass for an older file does not count');
    assert.equal((await candidates()).find(item => item.id === model).review.stale, true);
    await gate('passed');
    assert.equal((await candidates()).find(item => item.id === model).review.status, 'passed');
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
