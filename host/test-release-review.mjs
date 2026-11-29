// Release review: request checks, all three reviewers asked side by side, verdict rules, sign-in limited to its workflow.
import assert from 'node:assert/strict';
import test from 'node:test';
import { generateKeyPairSync, createSign } from 'node:crypto';
import { checkRequest, reviewModel } from './release-review.mjs';
import { verifyActionsToken } from './issues.mjs';

const PNG = Buffer.from('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082', 'hex').toString('base64');

test('requests: a library id and real pictures only', () => {
  assert.match(checkRequest({ id: '../x', pictures: [{ mime: 'image/png', data: PNG }] }).error, /library id/);
  assert.match(checkRequest({ id: 'ccc_hot_dog', pictures: [] }).error, /picture/);
  assert.match(checkRequest({ id: 'ccc_hot_dog', pictures: [{ mime: 'image/svg+xml', data: PNG }] }).error, /JPEG/);
  const r = checkRequest({ id: 'ccc_hot_dog', title: 'Hot Dog Car v3', pictures: Array(9).fill({ mime: 'image/png', data: PNG, label: 'front' }) });
  assert.equal(r.pics.length, 6); assert.equal(r.title, 'Hot Dog Car v3');
});

test('all three are asked; ready only when all three answer ready with no major problem', async () => {
  const seen = [];
  const fake = (by, o) => async (user, pics) => { seen.push(by); assert.match(user, /Hot Dog/); assert.equal(pics.length, 1); return { by, model: 'm', verdict: 'ready', score: 8, looks_like: '', summary: 's', problems: [], ...o }; };
  const req = checkRequest({ id: 'ccc_hot_dog', title: 'Hot Dog Car v3', pictures: [{ mime: 'image/png', data: PNG }] });
  let r = await reviewModel(req, { claude: fake('Claude'), gemini: fake('Gemini'), openai: fake('OpenAI') });
  assert.deepEqual(seen.sort(), ['Claude', 'Gemini', 'OpenAI']); assert.ok(r.all_answered && r.all_ready && r.release); assert.equal(r.ready_votes, 3);
  r = await reviewModel(req, { claude: fake('Claude'), gemini: fake('Gemini', { verdict: 'fix first' }), openai: fake('OpenAI') });
  assert.ok(r.all_answered && !r.all_ready); assert.equal(r.ready_votes, 2); assert.ok(r.release, 'two of three ready releases (Edgar 2026-11-29)');
  r = await reviewModel(req, { claude: fake('Claude'), gemini: async () => { throw Object.assign(new Error('x'), { status: 500 }); }, openai: fake('OpenAI') });
  assert.ok(!r.all_answered && !r.all_ready); assert.equal(r.reviews[1].by, 'Gemini'); assert.equal(r.reviews[1].error, '500');
});

test('sign-in: only the release-review workflow with its own audience', async () => {
  const { privateKey, publicKey } = generateKeyPairSync('rsa', { modulusLength: 2048 });
  const jwk = { ...publicKey.export({ format: 'jwk' }), kid: 'k1', alg: 'RS256' };
  const getKeys = async () => [jwk], now = 1_900_000_000;
  const tok = c => { const h = Buffer.from(JSON.stringify({ alg: 'RS256', kid: 'k1' })).toString('base64url'), b = Buffer.from(JSON.stringify(c)).toString('base64url'); const s = createSign('RSA-SHA256'); s.update(h + '.' + b); return h + '.' + b + '.' + s.sign(privateKey).toString('base64url'); };
  const good = { iss: 'https://token.actions.githubusercontent.com', aud: 'modelforge-release-review', exp: now + 300, repository: 'edgarbirlew-source/birco-modelforge', ref: 'refs/heads/main', job_workflow_ref: 'edgarbirlew-source/birco-modelforge/.github/workflows/release-review.yml@refs/heads/main' };
  const opt = { getKeys, now, workflow: 'release-review.yml', audience: 'modelforge-release-review' };
  assert.ok(await verifyActionsToken(tok(good), opt));
  assert.equal(await verifyActionsToken(tok({ ...good, aud: 'modelforge-issues' }), opt), null);
  assert.equal(await verifyActionsToken(tok({ ...good, job_workflow_ref: good.job_workflow_ref.replace('release-review', 'app-issues') }), opt), null);
  assert.equal(await verifyActionsToken(tok(good), { getKeys, now }), null, 'the issues default does not accept it');
});

test('Gemini: a retired model (404) moves to the newest pro/flash model the key can call; errors carry the reason', async () => {
  const http = await import('node:http');
  const calls = [];
  const srv = http.createServer((req, res) => {
    calls.push(req.method + ' ' + req.url.split('?')[0]);
    if (req.method === 'GET') { res.end(JSON.stringify({ models: [{ name: 'models/gemini-2.0-flash', supportedGenerationMethods: ['generateContent'] }, { name: 'models/gemini-3.0-pro', supportedGenerationMethods: ['generateContent'] }, { name: 'models/gemini-3.0-pro-tts', supportedGenerationMethods: ['generateContent'] }, { name: 'models/text-embedding-9', supportedGenerationMethods: ['embedContent'] }] })); return; }
    if (req.url.includes('gemini-3.0-pro:')) { res.end(JSON.stringify({ candidates: [{ content: { parts: [{ text: '{"verdict":"ready","score":9,"looks_like":"a van","problems":[],"summary":"ok"}' }] } }] })); return; }
    res.statusCode = 404; res.end(JSON.stringify({ error: { message: 'model not found' } }));
  });
  await new Promise(r => srv.listen(0, r));
  const env = { ...process.env };
  Object.assign(process.env, { GEMINI_API_KEY: 'k', MF_GEMINI_BASE_URL: 'http://127.0.0.1:' + srv.address().port, MF_GEMINI_MODEL: 'gemini-1.0-old' });
  delete process.env.MF_REVIEW_GEMINI_MODEL;
  try {
    const { ASK } = await import('./release-review.mjs');
    const r = await ASK.gemini('Model: van', [{ mime: 'image/png', data: PNG }]);
    assert.equal(r.verdict, 'ready'); assert.equal(r.model, 'gemini-3.0-pro');
    assert.deepEqual(calls.slice(0, 3), ['POST /v1beta/models/gemini-1.0-old:generateContent', 'GET /v1beta/models', 'POST /v1beta/models/gemini-3.0-pro:generateContent']);
  } finally { process.env = env; srv.close(); }
});
