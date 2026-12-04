// Scene kits made from app builds (build-kits.mjs): node --test test-build-kits.mjs
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { Readable } from 'node:stream';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

const base = await mkdtemp(join(tmpdir(), 'mf-build-kits-'));
process.env.MF_GEN_DIR = join(base, 'gen');
process.env.MF_BUILD_KITS_DIR = join(base, 'kits');
const { createBuildKit, buildKitCatalog, memberId } = await import('./build-kits.mjs');
const { handleModelCandidates } = await import('./model-candidates.mjs');
const { handleBuilds } = await import('./builds.mjs');
const { parseKit } = await import('../tools/app_builds.mjs');

function glbOf(x) { // one triangle; x moves it so each build has its own bytes and hash
  const doc = Buffer.from(JSON.stringify({
    asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }], buffers: [{ byteLength: 36 }],
    bufferViews: [{ buffer: 0, byteLength: 36 }],
    accessors: [{ bufferView: 0, componentType: 5126, count: 3, type: 'VEC3', min: [0, 0, 0], max: [1 + x, 1, 0] }],
  }));
  const jl = 4 * Math.ceil(doc.length / 4), glb = Buffer.alloc(28 + jl + 36);
  glb.write('glTF', 0); glb.writeUInt32LE(2, 4); glb.writeUInt32LE(glb.length, 8); glb.writeUInt32LE(jl, 12); glb.write('JSON', 16);
  glb.fill(32, 20, 20 + jl); doc.copy(glb, 20); glb.writeUInt32LE(36, 20 + jl); glb.write('BIN\0', 24 + jl);
  glb.writeFloatLE(1 + x, 40 + jl); glb.writeFloatLE(1, 56 + jl);
  return glb;
}
const sha = b => createHash('sha256').update(b).digest('hex');
async function job(id, fields = {}, x = 0) {
  const dir = join(process.env.MF_GEN_DIR, id); await mkdir(dir, { recursive: true });
  const glb = glbOf(x); await writeFile(join(dir, 'model.glb'), glb);
  const j = { id, route: 'gpu', status: 'succeeded', model: 'model.glb', sha256: sha(glb), name: 'Build ' + id.slice(-6), attempt: 1, faces: 300000, ...fields };
  await writeFile(join(dir, 'job.json'), JSON.stringify(j)); return j;
}
const readJob = async id => JSON.parse(await readFile(join(process.env.MF_GEN_DIR, id, 'job.json'), 'utf8'));
const root = join(base, 'public');
await mkdir(join(root, 'models'), { recursive: true }); await mkdir(join(root, 'owner-review'), { recursive: true });
for (const f of ['owner-review/batch-01.json', 'models/library.json', 'models/pending.json']) await writeFile(join(root, f), JSON.stringify({ models: [] }));
const call = async (method, path, body, headers = {}) => {
  let out; const req = Readable.from(body ? [JSON.stringify(body)] : []); req.method = method; req.headers = headers;
  const res = { writeHead: (s, h) => { out = { status: s, headers: h }; }, end: b => { out.bytes = b; return out; } };
  const r = await handleModelCandidates(req, res, new URL('http://t' + path), { root,
    json: (_r, status, b) => ({ status, body: b }), serveFile: (_q, _s, p, file) => ({ status: 200, file }) });
  return r ?? out;
};
const A = '20261130T024327Z-d139cc', B = '20261130T032117Z-0009db', C = '20261130T032129Z-db0afb', D = '20261130T032131Z-75d7a7';
const FOLDER = 'PDF 19 Architectural Specialty Interiors/Dental Operatory';

test('a kit needs two or more finished builds and never files anything when one is missing', async () => {
  await job(A); await job(D, { status: 'building', model: null });
  assert.equal((await createBuildKit({ title: 'Dental Operatory', folder: FOLDER, members: [A] }))[0], 400);
  const [code, out] = await createBuildKit({ title: 'Dental Operatory', folder: FOLDER, members: [A, D] });
  assert.equal(code, 409); assert.match(out.error, /not finished/);
  assert.equal((await readJob(A)).folder, undefined);
  assert.equal((await buildKitCatalog()).kits.length, 0);
});

test('making a kit files every member in its folder and the Models list shows one kit with selectable assets', async () => {
  await job(B, { folder: null }, 1); await job(C, { folder: 'Old place' }, 2);
  const [code, out] = await createBuildKit({ title: 'Dental Operatory', folder: FOLDER, members: ['job-' + A, B, C] });
  assert.equal(code, 200); assert.equal(out.kit.id, 'bk-dental-operatory'); assert.equal(out.kit.category, 'folder:PDF 19 Architectural Specialty Interiors');
  for (const id of [A, B, C]) assert.equal((await readJob(id)).folder, FOLDER);
  assert.match((await readJob(C)).log.at(-1).text, /was Old place/);
  const list = (await call('GET', '/api/model-candidates')).body;
  const kit = list.kits.find(k => k.id === 'bk-dental-operatory');
  assert.deepEqual(kit.memberIds, [A, B, C].map(memberId)); assert.equal(kit.folder, FOLDER); assert.ok(kit.glb.includes('bk-dental-operatory'));
  const asset = list.candidates.find(c => c.id === memberId(B));
  assert.equal(asset.levels[0].sha256, (await readJob(B)).sha256); assert.equal(asset.levels[0].file, undefined, 'volume paths stay private');
  assert.equal(asset.decision, null); assert.equal(asset.faces, 300000);
});

test('the kit file packs each build unchanged, one named member per build, and each level file is served', async () => {
  const r = await call('GET', '/api/model-candidates/kit?id=bk-dental-operatory');
  assert.equal(r.status, 200); assert.equal(r.headers['Content-Type'], 'model/gltf-binary');
  const b = r.bytes, d = JSON.parse(b.toString('utf8', 20, 20 + b.readUInt32LE(12)));
  const list = (await call('GET', '/api/model-candidates')).body;
  assert.deepEqual(d.extras.modelForgeKit.members.map(m => [m.assetId, m.revision, m.levels[0].sourceSha256]),
    list.kits.find(k => k.id === 'bk-dental-operatory').memberIds.map(id => { const c = list.candidates.find(x => x.id === id); return [id, c.revision, c.levels[0].sha256]; }));
  const a = list.candidates.find(c => c.id === memberId(A));
  const f = await call('GET', `/api/model-candidates/file?id=${a.id}&revision=${a.revision}&lod=lod0`);
  assert.equal(f.file, join(process.env.MF_GEN_DIR, A, 'model.glb'));
});

test('Approve / Deny on a kit asset is the build’s own decision, bound to its exact file', async () => {
  let list = (await call('GET', '/api/model-candidates')).body;
  const a = list.candidates.find(c => c.id === memberId(A));
  assert.equal((await call('POST', '/api/model-candidates/decision', { id: a.id, revision: a.revision, decision: 'approve' })).status, 403, 'needs the Models screen header');
  // 2026-12-04 gate: no passed three-reviewer check on this file yet, so Approve is refused
  const no = await call('POST', '/api/model-candidates/decision', { id: a.id, revision: a.revision, decision: 'approve' }, { 'x-mf': '1' });
  assert.equal(no.status, 409); assert.equal(no.body.gate, 'review incomplete');
  { const j0 = await readJob(A), ok = by => ({ by, model: 'm', verdict: 'ready', score: 8, problems: [], missing_references: [], summary: 's' });
    await writeFile(join(process.env.MF_GEN_DIR, A, 'job.json'), JSON.stringify({ ...j0, review: { sha256: j0.sha256, at: '2026-12-04T00:00:00.000Z',
      inputs: { sources: ['SOURCE PHOTO 1: front'], renders: ['RENDER 1: front'] }, reviews: ['Claude', 'Gemini', 'OpenAI'].map(ok) } })); }
  const r = await call('POST', '/api/model-candidates/decision', { id: a.id, revision: a.revision, decision: 'approve' }, { 'x-mf': '1' });
  assert.equal(r.status, 200, JSON.stringify(r.body)); assert.equal(r.body.decision.decision, 'approve'); assert.equal(r.body.decision.id, a.id); assert.equal(r.body.decision.version, 'v1');
  const j = await readJob(A); assert.equal(j.decision.decision, 'approve'); assert.equal(j.decision.sha256, j.sha256);
  list = (await call('GET', '/api/model-candidates')).body;
  assert.deepEqual(list.candidates.find(c => c.id === a.id).decision, { decision: 'approve', id: a.id, version: 'v1', at: j.decision.at });
  // a rebuild (new file, new attempt) is a new revision with no decision yet
  const glb = glbOf(5); await writeFile(join(process.env.MF_GEN_DIR, A, 'model.glb'), glb);
  await writeFile(join(process.env.MF_GEN_DIR, A, 'job.json'), JSON.stringify({ ...j, sha256: sha(glb), attempt: 2 }));
  list = (await call('GET', '/api/model-candidates')).body;
  const a2 = list.candidates.find(c => c.id === a.id);
  assert.notEqual(a2.revision, a.revision); assert.equal(a2.version, 'v2'); assert.equal(a2.decision, null);
  assert.equal((await call('POST', '/api/model-candidates/decision', { id: a.id, revision: a.revision, decision: 'deny' }, { 'x-mf': '1' })).status, 409, 'an old revision cannot be decided');
});

test('the workflow input and the builder inbox route make the same kit', async () => {
  assert.deepEqual(parseKit(`Dental Operatory | ${FOLDER} | ${A}, job-${B}`), { title: 'Dental Operatory', folder: FOLDER, members: [A, B] });
  assert.equal(parseKit('Only a title'), null);
  let out; const req = Readable.from([Buffer.from(JSON.stringify({ title: 'Two Chairs', folder: 'PDF 19 Architectural Specialty Interiors/Salon', members: [B, C] }))]);
  req.method = 'POST'; req.headers = {};
  await handleBuilds(req, {}, new URL('http://t/api/inbox/builds/kit?key=k'), { json: (_r, s, b) => { out = { s, b }; }, send: () => assert.fail('refused'),
    security: {}, authed: () => false, inboxKeyOk: k => k === 'k' });
  assert.equal(out.s, 200); assert.equal(out.b.kit.id, 'bk-two-chairs');
  assert.equal((await readJob(B)).folder, 'PDF 19 Architectural Specialty Interiors/Salon', 'a build moves with the latest kit it joins');
  let refused = false; const req2 = Readable.from([Buffer.from('{}')]); req2.method = 'POST'; req2.headers = {};
  await handleBuilds(req2, {}, new URL('http://t/api/inbox/builds/kit'), { json: () => assert.fail('no auth'), send: (_r, s) => { refused = s === 403; }, security: {}, authed: () => false, inboxKeyOk: () => false });
  assert.ok(refused, 'needs the workflow identity or the inbox key');
});


test('a kit member shows the build’s 3-API vote when it matches the file on screen', async () => {
  const E = '20261130T160000Z-ee11ff', F = '20261130T160001Z-ff22ee';
  const shaE = (await job(E, { name: 'Chair A' }, 8)).sha256;
  await job(F, { name: 'Chair B' }, 9);
  const review = {
    at: '2026-11-30T16:17:00.000Z', sha256: shaE, ready_votes: 0, all_answered: true, passed: false,
    reviews: [
      { by: 'Claude', verdict: 'fix first', score: 4, problems: [{ part: 'seat', problem: 'melted', severity: 'major' }] },
      { by: 'Gemini', verdict: 'fix first', score: 5 },
      { by: 'OpenAI', verdict: 'fix first', score: 6 },
    ],
  };
  const j = await readJob(E); j.review = review; await writeFile(join(process.env.MF_GEN_DIR, E, 'job.json'), JSON.stringify(j));
  const [code] = await createBuildKit({ title: 'Two Review Chairs', folder: 'PDF 19 Architectural Specialty Interiors/Salon', members: [E, F] });
  assert.equal(code, 200);
  const list = await buildKitCatalog();
  const a = list.candidates.find(c => c.build === E);
  const b = list.candidates.find(c => c.build === F);
  assert.equal(a.review.passed, false);
  assert.equal(a.review.ready_votes, 0);
  assert.equal(a.review.reviews[0].by, 'Claude');
  assert.equal(b.review, null, 'a build with no vote is flagged as unreviewed, not invented');
  j.review = { ...review, sha256: 'b'.repeat(64) };
  await writeFile(join(process.env.MF_GEN_DIR, E, 'job.json'), JSON.stringify(j));
  const stale = (await buildKitCatalog()).candidates.find(c => c.build === E);
  assert.equal(stale.review, null, 'a vote bound to a different file is not shown on this revision');
});

test.after(() => rm(base, { recursive: true, force: true }));
