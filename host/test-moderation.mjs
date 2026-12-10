// Content safety (Edgar 2026-12-10): every upload, capture photo, note and build request is checked; a flagged item and
// everything made from it is removed for everyone, its files are blocked from coming back, and only an audit record is kept
// (never the picture or the words). The AI reviewers' own content concern does the same. Fake OpenAI moderation server.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtempSync, writeFileSync, readFileSync, existsSync, mkdirSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import jpeg from 'jpeg-js';

const root = mkdtempSync(join(tmpdir(), 'mf-mod-'));
const UP = join(root, 'uploads'), GEN = join(root, 'gen'), MOD = join(root, 'moderation');
mkdirSync(UP); mkdirSync(GEN);
Object.assign(process.env, { MF_UPLOAD_DIR: UP, MF_GEN_DIR: GEN, MF_MODERATION_DIR: MOD });
delete process.env.MF_GITHUB_TOKEN; delete process.env.ANTHROPIC_API_KEY; delete process.env.GEMINI_API_KEY; delete process.env.MF_GEMINI_PAID_TIER;

const good = Buffer.from(jpeg.encode({ width: 8, height: 8, data: Buffer.alloc(256, 200) }, 90).data);
const bad = Buffer.from(jpeg.encode({ width: 8, height: 8, data: Buffer.alloc(256, 30) }, 90).data);
const BAD64 = bad.toString('base64');
const asked = [];
const fake = http.createServer(async (req, res) => {
  let b = ''; for await (const c of req) b += c; const body = JSON.parse(b || '{}'); asked.push(body);
  const text = JSON.stringify(body.input);
  const flagged = text.includes('BADWORDS') || text.includes(BAD64);
  const cats = { sexual: flagged, 'sexual/minors': false, violence: false }, scores = { sexual: flagged ? 0.97 : 0.001, 'sexual/minors': 0.0001, violence: 0.01 };
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({ id: 'modr-1', model: 'omni-moderation-test', results: [{ flagged, categories: cats, category_scores: scores }] }));
});
await new Promise(r => fake.listen(0, '127.0.0.1', r));
process.env.OPENAI_API_KEY = 'test-key'; process.env.MF_OPENAI_BASE_URL = `http://127.0.0.1:${fake.address().port}`;
test.after(() => fake.close());

const { judge, moderate, blockAndRemove, blockedHash } = await import('./moderation.mjs');

test('policy: strict categories block on a flag, broad ones only when very sure, minors well below the flag line', () => {
  assert.deepEqual(judge({ categories: { sexual: true }, category_scores: { sexual: 0.8 } }).categories, ['sexual']);
  assert.equal(judge({ categories: { violence: true }, category_scores: { violence: 0.6 } }).flagged, false, 'a monster-truck crash is not blocked');
  assert.equal(judge({ categories: { violence: true }, category_scores: { violence: 0.95 } }).flagged, true);
  assert.deepEqual(judge({ categories: {}, category_scores: { 'sexual/minors': 0.25 } }).categories, ['sexual/minors'], 'conservative for children');
  assert.equal(judge({ categories: {}, category_scores: {} }).flagged, false);
});

test('no key or a failed check is "unchecked", never "passed"', async () => {
  const key = process.env.OPENAI_API_KEY; delete process.env.OPENAI_API_KEY;
  try { assert.equal((await moderate({ texts: ['a buffalo'] })).status, 'unchecked'); } finally { process.env.OPENAI_API_KEY = key; }
  assert.equal((await moderate({ texts: ['a buffalo'], images: [{ buf: good, mime: 'image/jpeg' }] })).status, 'passed');
  assert.equal((await moderate({ texts: ['make BADWORDS'] })).status, 'flagged');
});

test('a flagged build request is refused and logged without the words', async () => {
  const { createBuild } = await import('./builds.mjs');
  const [code, out] = await createBuild({ instruction: 'make BADWORDS for the forest maps' });
  assert.equal(code, 422); assert.equal(out.blocked, true);
  const log = readFileSync(join(MOD, 'blocked.json'), 'utf8');
  assert.ok(!log.includes('BADWORDS') && !log.includes('forest'), 'the audit record never keeps the words');
  assert.equal(readdirSync(GEN).length, 0, 'nothing was built');
});

test('a flagged capture photo removes the whole capture and the build made from it; the files cannot come back; the owner can lift it', async () => {
  const sess = 'cap-20261210010000-zz99', names = [];
  const { createHash } = await import('node:crypto');
  for (const [i, buf] of [good, good, bad].entries()) { const n = `2026-12-10T01-00-0${i}-000Z_${sess}_00${i}.jpg`; writeFileSync(join(UP, n), buf);
    writeFileSync(join(UP, n + '.meta.json'), JSON.stringify({ original: n, type: 'image/jpeg', private: true, sha256: createHash('sha256').update(buf).digest('hex'), capture: { session: sess, i } })); names.push(n); }
  const { createBuild } = await import('./builds.mjs');
  // a build from the first two (good) photos runs; the third photo is then found bad when the next build checks it
  let [code, out] = await createBuild({ instruction: 'make my daughter', uploads: names.slice(0, 2), private: true });
  assert.equal(code, 200, JSON.stringify(out)); const builtId = out.job.id; assert.ok(existsSync(join(GEN, builtId, 'job.json')));
  [code, out] = await createBuild({ instruction: 'make my daughter', uploads: names, private: true });
  assert.equal(code, 422); assert.equal(out.blocked, true);
  for (const n of names) assert.ok(!existsSync(join(UP, n)) && !existsSync(join(UP, n + '.meta.json')), 'every photo of the capture is gone');
  assert.ok(!existsSync(join(GEN, builtId)), 'the build made from that capture is gone for everyone');
  const badHash = createHash('sha256').update(bad).digest('hex'), goodHash = createHash('sha256').update(good).digest('hex');
  assert.ok(await blockedHash(badHash) && await blockedHash(goodHash), 'the files are on the block list');
  const raw = readFileSync(join(MOD, 'blocked.json'), 'utf8'); assert.ok(!raw.includes(BAD64.slice(0, 40)) && !raw.includes('daughter'), 'no picture, no words kept');

  // the live server: the same file is refused on upload, a new flagged upload is removed, the audit list shows no material
  const port = await new Promise(r => { const s = http.createServer(); s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => r(p)); }); });
  const child = spawn(process.execPath, [new URL('server.mjs', import.meta.url).pathname], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'pw', MF_SECRET: 's' }, stdio: ['ignore', 'pipe', 'inherit'] });
  try {
    await once(child.stdout, 'data');
    const url = `http://127.0.0.1:${port}`;
    const login = await fetch(url + '/login', { method: 'POST', body: new URLSearchParams({ password: 'pw' }), redirect: 'manual' });
    const cookie = login.headers.get('set-cookie').split(';')[0];
    const put = (buf, name, extra = {}) => fetch(url + '/api/uploads', { method: 'POST', headers: { cookie, 'X-MF': '1', 'Content-Type': 'image/jpeg', 'X-Filename': name, ...extra }, body: buf });
    let r = await put(good, 'again.jpg'); assert.equal(r.status, 403, 'a blocked file never comes back in');
    const other = Buffer.from(jpeg.encode({ width: 8, height: 8, data: Buffer.alloc(256, 120) }, 90).data);
    r = await put(other, 'fine.jpg', { 'X-Note': 'a red truck' }); assert.equal(r.status, 200);
    const fine = (await r.json()).name; assert.equal(JSON.parse(readFileSync(join(UP, fine + '.meta.json'), 'utf8')).moderation.status, 'passed');
    r = await put(Buffer.concat([other, Buffer.from('x')]), 'note.jpg', { 'X-Note': encodeURIComponent('BADWORDS') }); assert.equal(r.status, 422);
    assert.equal(readdirSync(UP).filter(n => n.includes('note.jpg')).length, 0, 'the flagged upload is removed');
    const list = await (await fetch(url + '/api/moderation', { headers: { cookie } })).json();
    assert.ok(list.entries.length >= 3); assert.ok(!JSON.stringify(list).includes('BADWORDS') && !JSON.stringify(list).includes('daughter'));
    const capEntry = list.entries.find(e => e.removed.capture_sessions === 1);
    r = await fetch(url + '/api/moderation/lift', { method: 'POST', headers: { cookie, 'X-MF': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ id: capEntry.id }) });
    assert.equal(r.status, 200);
    r = await put(good, 'again.jpg'); assert.equal(r.status, 200, 'a lifted block lets the file in again');
  } finally { child.kill(); }
});

test('AI reviewers: a content concern removes the build; a capture is not sent to Gemini until the key is confirmed paid tier', async () => {
  const { handleOwnerReview } = await import('./release-review.mjs');
  const { createHash } = await import('node:crypto');
  const mk = (id, extra = {}) => { mkdirSync(join(GEN, id), { recursive: true }); const glb = Buffer.from('glTF fake model');
    writeFileSync(join(GEN, id, 'model.glb'), glb); writeFileSync(join(GEN, id, 'input_0.jpg'), good);
    writeFileSync(join(GEN, id, 'job.json'), JSON.stringify({ id, route: 'gpu', status: 'succeeded', model: 'model.glb', name: 'Test', instruction: 'make a test', sha256: createHash('sha256').update(glb).digest('hex'), ...extra })); };
  const answer = (by, concern = false) => async (user, pics) => ({ by, model: 'm', verdict: 'ready', score: 8, looks_like: 'x', problems: [], missing_references: [], summary: 's', content_concern: concern, content_reason: concern ? 'nudity' : '', _pics: pics.length });
  const call = async (id, ask) => { let code, body; const res = {}; const json = (r, c, o) => { code = c; body = o; };
    const req = (async function* () { yield Buffer.from(JSON.stringify({ id: 'job-' + id, renders: [{ label: 'front', data: 'data:image/jpeg;base64,' + good.toString('base64') }] })); })();
    await handleOwnerReview(req, res, null, { json, buildEdit: async () => null, ask }); return [code, body]; };
  const id1 = '20261210T020000Z-aaaaaa'; mk(id1, { private: true });
  let gem = 0;
  let [code, out] = await call(id1, { claude: answer('Claude'), gemini: async () => { gem++; return answer('Gemini')(); }, openai: answer('OpenAI') });
  assert.equal(code, 200); assert.equal(gem, 0, 'the capture never reached Gemini');
  assert.equal(out.gate.passed, false); assert.ok(out.reviews.find(r => r.by === 'Gemini').error.includes('paid tier'));
  assert.equal(out.inputs.sources.length, 1, 'the reviewers saw the build\'s own photo');
  const id2 = '20261210T020001Z-bbbbbb'; mk(id2);
  [code, out] = await call(id2, { claude: answer('Claude', true), gemini: answer('Gemini'), openai: answer('OpenAI') });
  assert.equal(code, 200); assert.equal(out.removed, true); assert.ok(!existsSync(join(GEN, id2)), 'removed for everyone');
  const raw = readFileSync(join(MOD, 'blocked.json'), 'utf8'); assert.ok(raw.includes('nudity') && raw.includes('AI reviewers'));
});
