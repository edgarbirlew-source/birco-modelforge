// Funding and stall indicator tests (providers.mjs): state mapping, thresholds, sticky Out of credit, stall reasons, cache, fake mode, no key leaks.
import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const dir = await mkdtemp(join(tmpdir(), 'mfprov-'));
process.env.MF_GEN_DIR = dir;
const RUNPOD_KEY = 'rpa_TESTKEY1234567890', REP_KEY = 'r8_TESTTOKEN1234567890';
let hits = { runpod: 0, replicate: 0, graphql: 0 }, mode = { runpod: 'ok', balance: 20, replicate: 200 };
const srv = http.createServer((req, res) => {
  const send = (c, o) => { res.writeHead(c, { 'content-type': 'application/json' }); res.end(JSON.stringify(o)); };
  if (req.url === '/v2/billing/balance') { hits.runpod++; if (req.headers.authorization !== 'Bearer ' + RUNPOD_KEY) return send(401, {}); if (mode.runpod === 'noscope') return send(403, {}); return send(200, { balanceAmount: mode.balance, billingMode: 'prepaid' }); }
  if (req.url === '/graphql') { hits.graphql++; return send(200, { data: { myself: { clientBalance: 7.5 } } }); }
  if (req.url === '/account') { hits.replicate++; return send(mode.replicate, {}); }
  if (req.url.startsWith('/predictions') || req.url.startsWith('/models/')) return send(mode.pred || 200, mode.pred === 402 ? { title: 'Insufficient credit', detail: 'You have insufficient credit to run this model. ' + REP_KEY } : { id: 'p1', status: 'processing' });
  send(404, {});
});
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const base = 'http://127.0.0.1:' + srv.address().port;
process.env.MF_RUNPOD_API = base; process.env.MF_REPLICATE_API = base; process.env.MF_PROVIDER_CACHE_MS = '30000';
const P = await import('./providers.mjs');
test.after(async () => { srv.close(); await rm(dir, { recursive: true, force: true }); });

test('RunPod state mapping and the low balance threshold', () => {
  assert.equal(P.runpodState({ keySet: false }).state, 'key_invalid');
  assert.equal(P.runpodState({ keySet: true, http: 401 }).state, 'key_invalid');
  assert.equal(P.runpodState({ keySet: true, http: 403 }).state, 'unknown');
  assert.equal(P.runpodState({ keySet: true, http: 0 }).state, 'unknown');
  assert.equal(P.runpodState({ keySet: true, http: 200, balance: 0 }).state, 'out_of_credit');
  assert.equal(P.runpodState({ keySet: true, http: 200, balance: -1.2 }).state, 'out_of_credit');
  assert.equal(P.runpodState({ keySet: true, http: 200, balance: 4.99, lowUsd: 5 }).state, 'low_balance');
  assert.equal(P.runpodState({ keySet: true, http: 200, balance: 5, lowUsd: 5 }).state, 'ok');
  assert.equal(P.runpodState({ keySet: true, http: 200, balance: 9, lowUsd: 10 }).state, 'low_balance');
});
test('Replicate state mapping', () => {
  assert.equal(P.replicateState({ keySet: false }).state, 'key_invalid');
  assert.equal(P.replicateState({ keySet: true, http: 401 }).state, 'key_invalid');
  assert.equal(P.replicateState({ keySet: true, http: 200 }).state, 'ok');
  assert.equal(P.replicateState({ keySet: true, http: 0 }).state, 'unknown');
  assert.equal(P.replicateState({ keySet: true, http: 503 }).state, 'unknown');
  assert.equal(P.replicateState({ keySet: true, http: 200, record: { out_of_credit: true, last_failure: { message: 'Insufficient credit' } } }).state, 'out_of_credit');
});
test('credit failures are recognised', () => {
  assert.ok(P.isCreditFailure(402, '')); assert.ok(P.isCreditFailure(422, 'You have insufficient credit to run this model'));
  assert.ok(P.isCreditFailure(null, 'Insufficient funds')); assert.ok(!P.isCreditFailure(500, 'boom')); assert.ok(!P.isCreditFailure(404, 'not found'));
});
test('thresholds read from the environment', () => {
  delete process.env.MF_RUNPOD_LOW_USD; delete process.env.MF_STALL_MINUTES;
  assert.equal(P.settings().lowUsd, 5); assert.equal(P.settings().stallMin, 5);
  process.env.MF_RUNPOD_LOW_USD = '12.5'; process.env.MF_STALL_MINUTES = '9';
  assert.equal(P.settings().lowUsd, 12.5); assert.equal(P.settings().stallMin, 9);
  process.env.MF_RUNPOD_LOW_USD = 'junk'; assert.equal(P.settings().lowUsd, 5);
  delete process.env.MF_RUNPOD_LOW_USD; delete process.env.MF_STALL_MINUTES;
});

test('live check through a fake provider server, cached for 30 seconds, never leaks a key', async () => {
  process.env.RUNPOD_API_KEY = RUNPOD_KEY; process.env.REPLICATE_API_TOKEN = REP_KEY; P.clearProviderCache();
  const a = await P.providerStatus(), b = await P.providerStatus();
  assert.equal(hits.runpod, 1); assert.equal(hits.replicate, 1); assert.equal(a, b);
  const [rp, rep] = a.providers;
  assert.equal(rp.state, 'ok'); assert.equal(rp.balance_usd, 20); assert.equal(rp.add_money, false); assert.equal(rep.state, 'ok');
  assert.ok(rp.checked_at);
  const blob = JSON.stringify(a); assert.ok(!blob.includes(RUNPOD_KEY) && !blob.includes(REP_KEY));
  mode.balance = 3.1; P.clearProviderCache(); const c = await P.providerStatus();
  assert.equal(c.providers[0].state, 'low_balance'); assert.equal(c.providers[0].add_money, true); assert.equal(c.providers[0].billing_url, 'https://console.runpod.io/user/billing');
  mode.balance = 0; P.clearProviderCache(); assert.equal((await P.providerStatus()).providers[0].state, 'out_of_credit');
  mode.runpod = 'noscope'; P.clearProviderCache(); const d = await P.providerStatus(); // v2 says 403, GraphQL answers 7.5
  assert.equal(d.providers[0].state, 'ok'); assert.equal(hits.graphql, 1);
  process.env.RUNPOD_API_KEY = 'rpa_WRONG'; mode.runpod = 'ok'; P.clearProviderCache(); assert.equal((await P.providerStatus()).providers[0].state, 'key_invalid');
  delete process.env.RUNPOD_API_KEY; P.clearProviderCache();
  const e = await P.providerStatus(); assert.equal(e.providers[0].state, 'key_invalid'); assert.equal(e.providers[0].key_set, false);
  mode.replicate = 401; P.clearProviderCache(); assert.equal((await P.providerStatus()).providers[1].state, 'key_invalid'); mode.replicate = 200;
  process.env.RUNPOD_API_KEY = RUNPOD_KEY;
});

test('Replicate out of credit comes from a real 402 and stays until a later success', async () => {
  P.clearProviderCache(); delete process.env.MF_REPLICATE_API; process.env.MF_REPLICATE_API = base;
  const gen = await import('./gen.mjs'); assert.ok(gen.GEN);
  await P.recordReplicate({ ok: false, status: 402, message: 'Insufficient credit ' + REP_KEY });
  let s = (await P.providerStatus()).providers[1];
  assert.equal(s.state, 'out_of_credit'); assert.equal(s.last_failure.status, 402); assert.ok(!JSON.stringify(s).includes(REP_KEY)); assert.equal(s.add_money, true);
  await P.recordReplicate({ ok: false, status: 500, message: 'server error' });   // another failure does not clear it
  P.clearProviderCache(); assert.equal((await P.providerStatus()).providers[1].state, 'out_of_credit');
  await P.recordReplicate({ ok: true });
  s = (await P.providerStatus()).providers[1];
  assert.equal(s.state, 'ok'); assert.ok(s.last_success.at); assert.equal(s.last_failure.status, 500);
  const file = await readFile(join(dir, 'provider-state.json'), 'utf8'); assert.ok(!file.includes(REP_KEY));
  await P.recordReplicate({ ok: false, status: 422, message: 'You have insufficient credit to run this model' });
  assert.equal((await P.providerStatus()).providers[1].state, 'out_of_credit');
  await P.recordReplicate({ ok: true });
});

const now = Date.parse('2026-12-14T20:00:00Z'), ago = m => new Date(now - m * 60000).toISOString();
const prov = (rp = 'ok', rep = 'ok') => [{ id: 'runpod', state: rp, key_set: true, balance_usd: 3.2, billing_url: P.BILLING.runpod, billing_text: 'console.runpod.io/user/billing' }, { id: 'replicate', state: rep, key_set: true, billing_url: P.BILLING.replicate, billing_text: 'replicate.com/account/billing' }];
const why = (job, kind, providers) => P.stallReason({ job: { created: ago(30), ...job }, kind, providers, now, stallMin: 5 });
test('stall reasons', () => {
  assert.equal(why({ status: 'building', updated: ago(2) }, 'gpu', prov()), null);                       // not quiet long enough
  assert.equal(why({ status: 'succeeded', updated: ago(60) }, 'gpu', prov()), null);                     // finished jobs never stall
  assert.equal(why({ status: 'queued', updated: ago(7) }, 'gpu', prov()).reason, 'waiting in queue: the builder has not picked it up yet');
  assert.match(why({ status: 'building', updated: ago(9) }, 'gpu', prov()).reason, /RunPod endpoint cold or no workers/);
  assert.match(why({ status: 'queued', updated: ago(9), nogpu: 2 }, 'gpu', prov()).reason, /no free GPU/);
  const oc = why({ status: 'building', updated: ago(9) }, 'gpu', prov('out_of_credit')); assert.equal(oc.reason, 'RunPod out of credit'); assert.equal(oc.add_money_url, P.BILLING.runpod); assert.equal(oc.severity, 'bad');
  assert.match(why({ status: 'building', updated: ago(9) }, 'gpu', prov('low_balance')).reason, /RunPod balance is low \(\$3\.20\)/);
  assert.equal(why({ status: 'processing', updated: ago(9) }, 'replicate', prov('ok', 'out_of_credit')).reason, 'Replicate out of credit');
  assert.equal(why({ status: 'processing', updated: ago(9) }, 'replicate', prov('out_of_credit', 'ok')).reason, 'Replicate is still processing');
  assert.equal(why({ status: 'starting', updated: ago(9) }, 'replicate', prov()).reason, 'waiting in queue at Replicate (cold start)');
  assert.match(why({ status: 'processing', updated: ago(9), poll_error: 'Replicate 502: bad gateway' }, 'replicate', prov()).reason, /not answering/);
  assert.equal(why({ status: 'starting', updated: ago(9), error: 'Replicate 402: Insufficient credit' }, 'replicate', prov()).reason, 'Replicate out of credit');   // last provider message decides even before the chip catches up
  assert.equal(why({ status: 'weird', updated: ago(9) }, 'gpu', prov()), null);
  const u = why({ status: 'building', updated: ago(9), step: 'Bearer abc.def.ghi ' + REP_KEY }, 'gpu', prov('unknown')); assert.ok(!u.last.includes(REP_KEY) && !u.last.includes('abc.def'));
});

test('fake mode needs the env var, shows every state without any network call', async () => {
  P.clearProviderCache();
  delete process.env.MF_PROVIDER_FAKE; const live = await P.providerStatus({ fake: 'runpod=out' }); assert.equal(live.fake, false);   // ?fake= is ignored in production
  const before = { ...hits };
  process.env.MF_PROVIDER_FAKE = '1'; P.clearProviderCache();
  let f = await P.providerStatus(); assert.equal(f.fake, true); assert.deepEqual(f.providers.map(p => p.state), ['ok', 'ok']);
  for (const [spec, a, b] of [['runpod=low,replicate=out', 'low_balance', 'out_of_credit'], ['runpod=key,replicate=unknown', 'key_invalid', 'unknown'], ['runpod:out', 'out_of_credit', 'ok']]) {
    f = await P.providerStatus({ fake: spec }); assert.deepEqual(f.providers.map(p => p.state), [a, b], spec);
  }
  assert.equal(f.providers[0].add_money, true); assert.equal(f.providers[1].add_money, false);
  process.env.MF_PROVIDER_FAKE = 'runpod=low,replicate=out_of_credit'; P.clearProviderCache();
  f = await P.providerStatus(); assert.deepEqual(f.providers.map(p => p.label), ['Low balance', 'Out of credit']);
  const js = await P.withStall([{ id: 'x', status: 'building', created: ago(30), updated: ago(20) }], 'gpu');
  assert.match(js[0].stall.reason, /RunPod balance is low/);
  delete process.env.MF_PROVIDER_FAKE;
  assert.deepEqual(hits, before);
});

test('through the real server: sign-in required, chips and a stall reason on the build, fake overrides only in fake mode', async () => {
  const { spawn } = await import('node:child_process'), { mkdirSync, writeFileSync } = await import('node:fs');
  const gen = join(dir, 'srv'), mins = m => new Date(Date.now() - m * 60000).toISOString(), id = new Date(Date.now() - 20 * 60000).toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '') + '-a1b2c3';
  mkdirSync(join(gen, id), { recursive: true }); mkdirSync(join(dir, 'up'), { recursive: true });
  writeFileSync(join(gen, id, 'job.json'), JSON.stringify({ id, name: 'Barn', kind: 'object', status: 'building', route: 'gpu', created: mins(20), started: mins(20), instruction: 'a barn', step: 'GPU pod started', log: [{ at: mins(12), msg: 'x' }], inputs: [] }));
  const port = 19800 + Math.floor(Math.random() * 90), base = 'http://127.0.0.1:' + port;
  const env = { ...process.env, PORT: String(port), MF_PASSWORD: 'p', MF_INBOX_KEY: 'k', MF_UPLOAD_DIR: join(dir, 'up'), MF_GEN_DIR: gen, MF_PROVIDER_FAKE: '1' };
  const child = spawn('node', ['server.mjs'], { env, stdio: 'ignore' });
  try {
    for (let i = 0; i < 40; i++) { try { if ((await fetch(base + '/healthz')).ok) break; } catch {} await new Promise(r => setTimeout(r, 250)); }
    assert.equal((await fetch(base + '/api/providers')).status, 401);
    const r = await fetch(base + '/login', { method: 'POST', body: 'password=p', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
    const cookie = r.headers.get('set-cookie').split(';')[0], H = { cookie };
    const p = await (await fetch(base + '/api/providers?fake=runpod=out,replicate=low', { headers: H })).json();
    assert.deepEqual(p.providers.map(x => x.state), ['out_of_credit', 'low_balance']);
    const b = await (await fetch(base + '/api/builds?fake=runpod=out', { headers: H })).json();
    assert.equal(b.builds[0].stall.reason, 'RunPod out of credit'); assert.equal(b.builds[0].stall.add_money_url, 'https://console.runpod.io/user/billing');
    const c = await (await fetch(base + '/api/builds?fake=runpod=ok', { headers: H })).json();
    assert.match(c.builds[0].stall.reason, /endpoint cold or no workers/);
  } finally { child.kill(); }
});
