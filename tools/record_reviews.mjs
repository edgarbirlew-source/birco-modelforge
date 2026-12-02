// Attach already-run 3-API votes to finished ModelForge builds (record mode).
// Does not call Claude, Gemini, or OpenAI, and does not download or re-render models.
// Runs in .github/workflows/release-review.yml with record_only, signing in with the
// GitHub Actions identity token (audience modelforge-release-review).
//
// Usage:
//   node tools/record_reviews.mjs [--from <dir>]... [--out <dir>] <id> [<id> ...]
//
// Each id is a job-... or bare build id. --from directories are searched for <id>.json.
// If a --from path is a reviews/ root, every subdirectory is searched and the newest
// folder name wins when the same id appears more than once.
import { readFile, writeFile, mkdir, readdir, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join, basename, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const APP = process.env.MF_APP_URL || 'https://modelforge-web-production.up.railway.app';
const BUILD = /^job-([0-9]{8}T[0-9]{6}Z-[a-f0-9]{6})$/i;
const BARE = /^[0-9]{8}T[0-9]{6}Z-[a-f0-9]{6}$/i;

export function jobIdOf(id) {
  const s = String(id || '').trim();
  const m = s.match(/^(?:job-)?([0-9]{8})T([0-9]{6})Z-([a-f0-9]{6})$/i);
  return m ? `${m[1]}T${m[2]}Z-${m[3].toLowerCase()}` : null;
}

export function fileNamesFor(id) {
  const job = jobIdOf(id);
  if (!job) return [];
  return [`job-${job}.json`, `${job}.json`];
}

export async function listFromDirs(fromDirs) {
  const dirs = [];
  for (const raw of fromDirs) {
    const root = resolve(raw);
    if (!existsSync(root)) throw new Error('from dir not found: ' + raw);
    const names = await readdir(root);
    const hasVote = names.some(n => n.endsWith('.json') && n !== 'summary.md' && fileNamesFor(n.replace(/\.json$/, '')).includes(n));
    const sub = [];
    for (const n of names) {
      const p = join(root, n);
      const st = await stat(p);
      if (st.isDirectory()) sub.push(p);
    }
    if (hasVote) dirs.push(root);
    // Sorted so a later timestamp folder overwrites an earlier one when we search.
    sub.sort();
    dirs.push(...sub);
  }
  return dirs;
}

export function findVoteFile(id, dirs) {
  const names = fileNamesFor(id);
  if (!names.length) return null;
  let found = null;
  for (const dir of dirs) {
    for (const name of names) {
      const p = join(dir, name);
      if (existsSync(p)) found = p;
    }
  }
  return found;
}

export function recordPayload(existing, id) {
  const job = jobIdOf(id || existing?.id);
  if (!job) throw new Error('record needs a job id');
  if (!existing || !Array.isArray(existing.reviews)) throw new Error('record needs reviews');
  const sha = (typeof existing.glb_sha256 === 'string' && /^[0-9a-f]{64}$/.test(existing.glb_sha256))
    ? existing.glb_sha256
    : (typeof existing.sha256 === 'string' && /^[0-9a-f]{64}$/.test(existing.sha256) ? existing.sha256 : undefined);
  const body = {
    record: true,
    id: 'job-' + job,
    reviews: existing.reviews,
  };
  if (sha) { body.glb_sha256 = sha; body.sha256 = sha; }
  if (existing.at) body.at = existing.at;
  if (existing.title) body.title = existing.title;
  if (existing.technical_failed) body.technical_failed = true;
  return body;
}

async function appToken() {
  const r = await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=modelforge-release-review', {
    headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN },
  });
  if (!r.ok) throw new Error('id token ' + r.status);
  return (await r.json()).value;
}

export async function recordVotes({ ids, fromDirs, outDir, post }) {
  if (!ids?.length) throw new Error('usage: node tools/record_reviews.mjs [--from <dir>]... [--out <dir>] <id> [...]');
  const dirs = await listFromDirs(fromDirs);
  const rows = [];
  let failed = 0;
  const results = [];
  for (const id of ids) {
    const job = jobIdOf(id);
    if (!job) {
      failed++;
      rows.push(`| ${id} | not a finished job id |`);
      results.push({ id, ok: false, error: 'not a finished job id' });
      continue;
    }
    const file = findVoteFile(job, dirs);
    if (!file) {
      failed++;
      rows.push(`| job-${job} | no saved vote found |`);
      results.push({ id: 'job-' + job, ok: false, error: 'no saved vote found' });
      continue;
    }
    let existing;
    try { existing = JSON.parse(await readFile(file, 'utf8')); }
    catch (e) {
      failed++;
      rows.push(`| job-${job} | could not read ${basename(file)} |`);
      results.push({ id: 'job-' + job, ok: false, error: String(e?.message || e) });
      continue;
    }
    let body;
    try { body = recordPayload(existing, job); }
    catch (e) {
      failed++;
      rows.push(`| job-${job} | ${e.message} |`);
      results.push({ id: 'job-' + job, ok: false, error: e.message });
      continue;
    }
    const r = await post(body);
    if (!r.ok) {
      failed++;
      const text = (r.text || '').slice(0, 200);
      rows.push(`| ${existing.title || 'job-' + job} | app answered ${r.status} ${text} |`);
      results.push({ id: body.id, ok: false, error: `app answered ${r.status}`, file });
      continue;
    }
    const review = r.data?.review || null;
    const ready = review?.ready_votes ?? existing.ready_votes;
    const passed = review?.passed ?? false;
    const title = existing.title || ('job-' + job);
    rows.push(`| ${title} | recorded (${ready} of 3 ready${passed ? ', passed' : ''}) from ${basename(dirnameSafe(file))} |`);
    results.push({ id: body.id, ok: true, ready_votes: ready, passed, file, review });
    if (outDir) {
      await mkdir(outDir, { recursive: true });
      await writeFile(join(outDir, 'job-' + job + '.recorded.json'), JSON.stringify({ ok: true, id: body.id, from: file, review }, null, 1) + '\n');
    }
  }
  const md = `# Record already-run reviews on jobs\n\n${new Date().toISOString()}\n\nDid not call Claude, Gemini, or OpenAI.\n\n| Model | Result |\n|---|---|\n${rows.join('\n')}\n`;
  if (outDir) {
    await mkdir(outDir, { recursive: true });
    await writeFile(join(outDir, 'summary.md'), md);
  }
  return { failed, results, summary: md };
}

function dirnameSafe(p) {
  const i = Math.max(p.lastIndexOf('/'), p.lastIndexOf('\\'));
  return i >= 0 ? p.slice(0, i).split(/[/\\]/).pop() : '';
}

export function parseArgs(argv) {
  const fromDirs = [];
  let outDir = null;
  const ids = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--from') {
      if (!argv[i + 1]) throw new Error('missing value for --from');
      fromDirs.push(argv[++i]);
    } else if (a === '--out') {
      if (!argv[i + 1]) throw new Error('missing value for --out');
      outDir = argv[++i];
    } else if (a.startsWith('-')) {
      throw new Error('unknown flag ' + a);
    } else {
      ids.push(a);
    }
  }
  return { fromDirs, outDir, ids };
}

async function defaultPost(body) {
  const tok = await appToken();
  const r = await fetch(APP + '/api/inbox/release-review', {
    method: 'POST',
    signal: AbortSignal.timeout(60_000),
    headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const text = await r.text();
  let data = null;
  try { data = JSON.parse(text); } catch { /* keep raw */ }
  return { ok: r.ok, status: r.status, text, data };
}

async function main() {
  const { fromDirs, outDir, ids } = parseArgs(process.argv.slice(2));
  if (!fromDirs.length || !ids.length) {
    console.error('usage: node tools/record_reviews.mjs --from <dir> [--from <dir>] [--out <dir>] <id> [<id> ...]');
    process.exit(2);
  }
  const { failed, results, summary } = await recordVotes({ ids, fromDirs, outDir, post: defaultPost });
  process.stdout.write(summary);
  for (const r of results) {
    console.log(`${r.id}: ${r.ok ? 'recorded' : r.error}`);
  }
  if (failed) {
    console.log(`${failed} vote(s) were not recorded`);
    process.exitCode = 1;
  }
}

const self = fileURLToPath(import.meta.url);
if (process.argv[1] && resolve(process.argv[1]) === self) {
  await main();
}
