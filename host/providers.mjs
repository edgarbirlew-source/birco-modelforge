// Provider funding and stall indicator (owner request 2026-12-14): the Uploads page shows one chip each for RunPod and Replicate
// (OK, Low balance, Out of credit, Key missing or invalid, Unknown) and says why a quiet job is quiet.
// Everything here runs on the server. The keys (RUNPOD_API_KEY, REPLICATE_API_TOKEN) are only read from the environment, only sent to the
// provider, and never put in a response, a log line or a file. Results are cached for 30 seconds.
//   RunPod:    balance from its API (GET /v2/billing/balance, falling back to the GraphQL myself { clientBalance }).
//              Low balance below MF_RUNPOD_LOW_USD (default 5), Out of credit at 0 or less.
//   Replicate: has no balance endpoint. Key check by GET /account; Out of credit when a prediction create or poll fails with HTTP 402 or
//              "insufficient credit" (recorded by gen.mjs through recordReplicate) and it stays until a later prediction call succeeds.
//   Fake mode: MF_PROVIDER_FAKE=1 (or runpod=low,replicate=out_of_credit) answers without any network call; ?fake= overrides it per request.
import { readFile, writeFile, mkdir, rename } from 'node:fs/promises';
import { join } from 'node:path';

export const STATES = ['ok', 'low_balance', 'out_of_credit', 'key_invalid', 'unknown'];
export const LABEL = { ok: 'OK', low_balance: 'Low balance', out_of_credit: 'Out of credit', key_invalid: 'Key missing or invalid', unknown: 'Unknown' };
export const BILLING = { runpod: 'https://console.runpod.io/user/billing', replicate: 'https://replicate.com/account/billing' };
export const NAME = { runpod: 'RunPod', replicate: 'Replicate' };
const num = (v, d) => { const n = parseFloat(v); return Number.isFinite(n) && n >= 0 ? n : d; };
export const settings = () => ({ lowUsd: num(process.env.MF_RUNPOD_LOW_USD, 5), stallMin: num(process.env.MF_STALL_MINUTES, 5), cacheMs: num(process.env.MF_PROVIDER_CACHE_MS, 30000) });
const genDir = () => process.env.MF_GEN_DIR || '/data/gen';
const runpodApi = () => (process.env.MF_RUNPOD_API || 'https://api.runpod.io').replace(/\/$/, '');
const replicateApi = () => (process.env.MF_REPLICATE_API || 'https://api.replicate.com/v1').replace(/\/$/, '');

// ---- never let a key or token into text we keep or show
export function scrub(s, max = 200) {
  let t = String(s ?? '').replace(/\s+/g, ' ');
  for (const k of [process.env.RUNPOD_API_KEY, process.env.REPLICATE_API_TOKEN]) if (k && k.length > 5) t = t.split(k).join('[key]');
  return t.replace(/Bearer\s+[A-Za-z0-9._~+/=-]+/gi, 'Bearer [key]').replace(/\b(r8_|rpa_|sk-|key_)[A-Za-z0-9_-]{6,}/g, '[key]').trim().slice(0, max);
}

// ---- state mapping (pure; tested)
export function isCreditFailure(status, message) {
  return +status === 402 || /insufficient[\s_-]*(credit|funds|balance)|out of credit|no credit|payment required|credit.{0,20}(exhaust|run out|ran out)/i.test(String(message || ''));
}
export function runpodState({ keySet, http, balance, lowUsd = 5 }) {
  if (!keySet) return { state: 'key_invalid', detail: 'RUNPOD_API_KEY is not set on the server, so the balance cannot be read.' };
  if (http === 401) return { state: 'key_invalid', detail: 'RunPod rejected the key.' };
  if (http === 403) return { state: 'unknown', detail: 'RunPod accepted the key but it may not be allowed to read billing (it needs the billing:read permission).' };
  if (typeof balance !== 'number' || !Number.isFinite(balance)) return { state: 'unknown', detail: http ? `RunPod answered ${http} with no balance.` : 'RunPod could not be reached.' };
  if (balance <= 0) return { state: 'out_of_credit', detail: `Balance $${balance.toFixed(2)}.` };
  if (balance < lowUsd) return { state: 'low_balance', detail: `Balance $${balance.toFixed(2)}, below the $${lowUsd.toFixed(2)} warning level.` };
  return { state: 'ok', detail: `Balance $${balance.toFixed(2)}.` };
}
export function replicateState({ keySet, http, record = {} }) {
  if (!keySet) return { state: 'key_invalid', detail: 'REPLICATE_API_TOKEN is not set on the server.' };
  if (http === 401 || http === 403) return { state: 'key_invalid', detail: 'Replicate rejected the key.' };
  const lf = record.last_failure, ls = record.last_success;
  if (record.out_of_credit) return { state: 'out_of_credit', detail: `Replicate refused a run${lf?.message ? ': ' + lf.message : ' for lack of credit'}. This stays until a run goes through.` };
  if (!http || http >= 500 || http === 429) return { state: 'unknown', detail: http ? `Replicate answered ${http}.` : 'Replicate could not be reached.' };
  if (http >= 200 && http < 300) return { state: 'ok', detail: ls ? 'Key accepted; last run went through.' : 'Key accepted. Replicate does not show a balance, so credit is only known from real runs.' };
  return { state: 'unknown', detail: `Replicate answered ${http}.` };
}

// ---- what Replicate really did (written by gen.mjs on every prediction create and poll)
let writing = Promise.resolve();
async function readRecord() { try { return JSON.parse(await readFile(join(genDir(), 'provider-state.json'), 'utf8')).replicate || {}; } catch { return {}; } }
export function recordReplicate({ ok, status, message }) {
  writing = writing.then(async () => {
    try {
      const r = await readRecord(), at = new Date().toISOString();
      if (ok) { r.last_success = { at }; r.out_of_credit = false; }
      else { r.last_failure = { at, status: +status || null, message: scrub(message) }; if (isCreditFailure(status, message)) r.out_of_credit = true; }
      await mkdir(genDir(), { recursive: true }); const p = join(genDir(), 'provider-state.json');
      await writeFile(p + '.tmp', JSON.stringify({ replicate: r }, null, 1)); await rename(p + '.tmp', p);
      cache.clear();   // the chip must follow a real failure at once, not after the cache runs out
    } catch { /* the indicator never breaks a run */ }
  });
  return writing;
}

// ---- probes
const timeout = () => AbortSignal.timeout(8000);
async function runpodProbe() {
  const key = process.env.RUNPOD_API_KEY || ''; if (!key) return { keySet: false };
  const H = { Authorization: 'Bearer ' + key };
  try {
    const r = await fetch(runpodApi() + '/v2/billing/balance', { headers: H, signal: timeout() });
    if (r.ok) { const j = await r.json().catch(() => ({})); const b = Number(j.balanceAmount ?? j.balance); if (Number.isFinite(b)) return { keySet: true, http: 200, balance: b }; }
    else if (r.status === 401) return { keySet: true, http: 401 };
  } catch { /* try the older call */ }
  try {   // GraphQL, until RunPod retires it
    const r = await fetch(runpodApi() + '/graphql', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ query: 'query { myself { clientBalance } }' }), signal: timeout() });
    if (r.status === 401 || r.status === 403) return { keySet: true, http: r.status };
    const j = await r.json().catch(() => ({})); const b = Number(j?.data?.myself?.clientBalance);
    if (Number.isFinite(b)) return { keySet: true, http: 200, balance: b };
    return { keySet: true, http: r.status };
  } catch { return { keySet: true, http: 0 }; }
}
async function replicateProbe() {
  const key = process.env.REPLICATE_API_TOKEN || ''; if (!key) return { keySet: false };
  try { const r = await fetch(replicateApi() + '/account', { headers: { Authorization: 'Bearer ' + key }, signal: timeout() }); return { keySet: true, http: r.status }; }
  catch { return { keySet: true, http: 0 }; }
}

// ---- fake mode (no network, no credit)
const FAKE_BAL = { ok: 42.18, low_balance: 3.2, out_of_credit: 0, key_invalid: null, unknown: null };
export function fakeScenario(spec) {
  const s = String(spec ?? ''); if (!s) return null;
  const out = { runpod: 'ok', replicate: 'ok' }, alias = { low: 'low_balance', out: 'out_of_credit', key: 'key_invalid', bad: 'key_invalid', missing: 'key_invalid' };
  for (const part of s.split(/[,;]/)) { const [k, v] = part.split(/[=:]/).map(x => x?.trim()); if (out[k] !== undefined && v) out[k] = alias[v] || v; }
  for (const k of Object.keys(out)) if (!STATES.includes(out[k])) out[k] = 'ok';
  return out;
}
const fakeSpec = q => (process.env.MF_PROVIDER_FAKE ? (q || (process.env.MF_PROVIDER_FAKE === '1' ? 'ok' : process.env.MF_PROVIDER_FAKE)) : '');

// ---- assemble
const link = id => BILLING[id].replace(/^https?:\/\//, '');
function shape(id, m, extra) {
  return { id, name: NAME[id], state: m.state, label: LABEL[m.state], detail: m.detail, checked_at: extra.checked_at, ...(extra.balance_usd != null ? { balance_usd: extra.balance_usd } : {}),
    ...(id === 'runpod' ? { low_usd: extra.low_usd } : {}), key_set: !!extra.key_set, billing_url: BILLING[id], billing_text: link(id), add_money: m.state !== 'ok',
    last_success: extra.last_success || null, last_failure: extra.last_failure || null };
}
const cache = new Map();
export async function providerStatus({ fake } = {}) {
  const cfg = settings(), spec = fakeSpec(fake), ck = spec ? 'fake:' + spec : 'live', hit = cache.get(ck);
  if (hit && Date.now() - hit.at < cfg.cacheMs) return hit.p;
  const p = (async () => {
    const checked_at = new Date().toISOString();
    if (spec) {
      const sc = fakeScenario(spec) || { runpod: 'ok', replicate: 'ok' }, rb = FAKE_BAL[sc.runpod];
      const msg = { low_balance: 'fake: balance under the warning level', out_of_credit: 'fake: no credit', key_invalid: 'fake: key missing or rejected', unknown: 'fake: provider not answering', ok: 'fake: all good' };
      const lf = s => s === 'out_of_credit' ? { at: checked_at, status: 402, message: 'Insufficient credit (fake)' } : null;
      return { checked_at, stall_minutes: cfg.stallMin, fake: true, providers: [
        shape('runpod', { state: sc.runpod, detail: rb != null ? `Balance $${rb.toFixed(2)} (fake).` : msg[sc.runpod] }, { checked_at, balance_usd: rb ?? undefined, low_usd: cfg.lowUsd, key_set: sc.runpod !== 'key_invalid' }),
        shape('replicate', { state: sc.replicate, detail: msg[sc.replicate] }, { checked_at, key_set: sc.replicate !== 'key_invalid', last_failure: lf(sc.replicate), last_success: sc.replicate === 'ok' ? { at: checked_at } : null })] };
    }
    const [rp, rep, rec] = await Promise.all([runpodProbe(), replicateProbe(), readRecord()]);
    const a = runpodState({ ...rp, lowUsd: cfg.lowUsd }), b = replicateState({ ...rep, record: rec });
    return { checked_at, stall_minutes: cfg.stallMin, fake: false, providers: [
      shape('runpod', a, { checked_at, balance_usd: typeof rp.balance === 'number' ? +rp.balance.toFixed(2) : undefined, low_usd: cfg.lowUsd, key_set: rp.keySet }),
      shape('replicate', b, { checked_at, key_set: rep.keySet, last_success: rec.last_success, last_failure: rec.last_failure })] };
  })();
  cache.set(ck, { at: Date.now(), p }); p.catch(() => cache.delete(ck));
  return p;
}
export const clearProviderCache = () => cache.clear();

// ---- why is a job quiet?
const ACTIVE = { gpu: ['preparing', 'queued', 'building'], replicate: ['starting', 'processing'] };
export function stallReason({ job, kind, providers, now = Date.now(), stallMin = 5 }) {
  if (!job || !ACTIVE[kind]?.includes(job.status)) return null;
  const quiet = (now - Date.parse(job.updated || job.created)) / 60000;
  if (!Number.isFinite(quiet) || quiet < stallMin) return null;
  const pid = kind === 'gpu' ? 'runpod' : 'replicate', pv = (providers || []).find(p => p.id === pid) || {};
  const last = scrub(job.poll_error || job.error || job.step || '', 160), minutes = Math.round(quiet);
  const money = pv.billing_url ? { url: pv.billing_url, text: pv.billing_text } : null;
  const mk = (reason, severity, withMoney = false) => ({ minutes, reason, severity, provider: pid, last: last || null, ...(withMoney && money ? { add_money_url: money.url, add_money_text: money.text } : {}) });
  const name = NAME[pid];
  if (pv.state === 'out_of_credit' || isCreditFailure(null, last)) return mk(`${name} out of credit`, 'bad', true);
  if (pv.state === 'key_invalid' && pv.key_set) return mk(`${name} key missing or invalid`, 'bad');
  if (pv.state === 'low_balance') return mk(`${name} balance is low${typeof pv.balance_usd === 'number' ? ` ($${pv.balance_usd.toFixed(2)})` : ''}, it may not start a GPU`, 'bad', true);
  if (kind === 'gpu') {
    if (job.nogpu) return mk(`${name} had no free GPU; ModelForge tries again by itself`, 'warn');
    if (job.status === 'queued') return mk('waiting in queue: the builder has not picked it up yet', 'warn');
    if (job.status === 'preparing') return mk('still making the reference pictures', 'warn');
    if (job.status === 'building') return mk(`${name} endpoint cold or no workers: a GPU can take several minutes to start`, 'warn');
  } else {
    if (job.poll_error) return mk(`${name} is not answering the progress check`, 'warn');
    if (job.status === 'starting') return mk(`waiting in queue at ${name} (cold start)`, 'warn');
    if (job.status === 'processing') return mk(`${name} is still processing`, 'warn');
  }
  return mk('unknown', 'info');
}
export async function withStall(jobs, kind, { fake } = {}) {
  let st; try { st = await providerStatus({ fake }); } catch { st = { providers: [], stall_minutes: settings().stallMin }; }
  return jobs.map(j => ({ ...j, stall: stallReason({ job: j, kind, providers: st.providers, stallMin: st.stall_minutes }) }));
}

// ---- route: GET /api/providers (signed-in owner only; server.mjs checks that before calling this)
export async function handleProviders(req, res, url, { json }) {
  if (url.pathname !== '/api/providers' || req.method !== 'GET') return false;
  try { json(res, 200, await providerStatus({ fake: url.searchParams.get('fake') || '' })); }
  catch { json(res, 200, { checked_at: new Date().toISOString(), stall_minutes: settings().stallMin, fake: false, providers: [] }); }
  return true;
}
