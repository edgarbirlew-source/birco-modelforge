// Style sheets (style-sheet.mjs): request checks, the Actions sign-in on /api/inbox/style-sheet, Gemini first then OpenAI,
// and a flagged drawing is never handed back. Fake APIs only, nothing paid. Run: node --test test-style-sheet.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Readable } from 'node:stream';
import { checkRequest, drawSheet, handleStyleSheet } from './style-sheet.mjs';

const png = Buffer.from('89504e470d0a1a0a', 'hex').toString('base64');
const good = { prompt: 'Draw a small-town bank in four views, same style as the examples.', styles: [{ mime: 'image/png', data: png }], title: 'bank' };

test('checkRequest refuses empty prompts, missing or odd style examples', () => {
  assert.ok(checkRequest({ ...good, prompt: 'bank' }).error);
  assert.ok(checkRequest({ ...good, styles: [] }).error);
  assert.ok(checkRequest({ ...good, styles: [1, 2, 3, 4].map(() => good.styles[0]) }).error);
  assert.ok(checkRequest({ ...good, styles: [{ mime: 'image/gif', data: png }] }).error);
  assert.ok(checkRequest({ ...good, styles: [{ mime: 'image/png', data: 'not base64!' }] }).error);
  const r = checkRequest(good); assert.equal(r.error, undefined); assert.equal(r.refs.length, 1); assert.equal(r.title, 'bank');
});

const call = async (headers, body, verify) => {
  let out; const req = Readable.from([Buffer.from(JSON.stringify(body))]); req.method = 'POST'; req.headers = headers;
  await handleStyleSheet(req, {}, new URL('http://x/api/inbox/style-sheet'), { json: (r, code, obj) => { out = { code, obj }; },
    drawImpl: async r => ({ by: 'Gemini', mime: 'image/png', data: png, prompt: r.prompt }), verify });
  return out;
};
test('the route needs the workflow identity', async () => {
  assert.equal((await call({}, good, async () => ({}))).code, 403);
  assert.equal((await call({ authorization: 'Bearer bad' }, good, async () => null)).code, 403);
  let asked; const ok = await call({ authorization: 'Bearer ok' }, good, async (t, o) => { asked = o; return t === 'ok' ? {} : null; });
  assert.equal(ok.code, 200); assert.equal(ok.obj.by, 'Gemini');
  assert.deepEqual(asked, { workflow: 'style-sheet.yml', audience: 'modelforge-style-sheet' });
  assert.equal((await call({ authorization: 'Bearer ok' }, { ...good, prompt: '' }, async () => ({}))).code, 400);
});

test('Gemini first, OpenAI when Gemini fails, flagged drawings dropped', async () => {
  process.env.GEMINI_API_KEY = 'g'; process.env.OPENAI_API_KEY = 'o';
  process.env.MF_GEMINI_BASE_URL = 'http://gem'; process.env.MF_OPENAI_BASE_URL = 'http://oai';
  const req = checkRequest(good), seen = [];
  const gemOk = async u => { seen.push(u); return new Response(JSON.stringify({ candidates: [{ content: { parts: [{ inlineData: { mimeType: 'image/png', data: png } }] } }] })); };
  const passed = async () => ({ status: 'passed' });
  let r = await drawSheet(req, { fetchImpl: gemOk, check: passed });
  assert.equal(r.by, 'Gemini'); assert.match(seen[0], /^http:\/\/gem\//);
  const gemDown = async u => u.startsWith('http://gem') ? new Response('{}', { status: 500 }) : new Response(JSON.stringify({ data: [{ b64_json: png }] }));
  r = await drawSheet(req, { fetchImpl: gemDown, check: passed });
  assert.equal(r.by, 'OpenAI');
  r = await drawSheet(req, { fetchImpl: gemOk, check: async () => ({ status: 'flagged' }) });
  assert.ok(r.error); assert.equal(r.data, undefined);
  delete process.env.GEMINI_API_KEY; delete process.env.OPENAI_API_KEY;
  r = await drawSheet(req, { fetchImpl: gemOk, check: passed });
  assert.match(r.error, /No Gemini or OpenAI key/);
});
