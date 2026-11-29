// Release review client (Edgar 2026-11-29: every car goes through the 3 APIs attached to ModelForge before release).
// Sends each library model's pictures to the app's /api/inbox/release-review, where Claude, Gemini and OpenAI each review
// it, and writes <out>/<id>.json plus <out>/summary.md. Runs in .github/workflows/release-review.yml, which signs in
// with its GitHub Actions identity token (audience modelforge-release-review): no secret is stored anywhere.
// Ids may also be candidates in host/public/models/pending.json (not shown in the app until they pass).
// Pictures: the library entry's thumb and photos, plus any JPEG/PNG in reviews/pictures/<id>/ (e.g. in-game shots), with
// reviews/pictures/<id>/about.txt added to the description when present.
// Usage: node tools/release_review.mjs <out dir> <id> [<id> ...]
import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join, extname, basename } from 'node:path';

const APP = process.env.MF_APP_URL || 'https://modelforge-web-production.up.railway.app';
const ROOT = new URL('..', import.meta.url).pathname;
const MODELS = join(ROOT, 'host/public/models');
const MIME = { '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp' };
const [out, ...ids] = process.argv.slice(2);
if (!out || !ids.length) { console.error('usage: node tools/release_review.mjs <out dir> <id> [<id> ...]'); process.exit(2); }

async function appToken() {
  const r = await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=modelforge-release-review', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } });
  if (!r.ok) throw new Error('id token ' + r.status); return (await r.json()).value;
}

export async function picturesFor(entry) {
  // before/after sheets are left out: they show the old version too
  const files = [...new Set([entry.thumb, ...(entry.photos || [])].filter(f => f && !/before_after/.test(f)))].map(f => ({ path: join(MODELS, f), label: basename(f) }));
  const extra = join(ROOT, 'reviews/pictures', entry.id);
  if (existsSync(extra)) for (const f of (await readdir(extra)).sort()) if (MIME[extname(f).toLowerCase()]) files.push({ path: join(extra, f), label: 'extra ' + f });
  const pics = [];
  for (const f of files.slice(0, 6)) {
    if (!existsSync(f.path)) continue;
    const b = await readFile(f.path); if (b.length > 4 * 1024 * 1024) { console.log(`  skipped ${f.label}: over 4 MB`); continue; }
    pics.push({ mime: MIME[extname(f.path).toLowerCase()], data: b.toString('base64'), label: f.label });
  }
  return pics;
}

const lib = JSON.parse(await readFile(join(MODELS, 'library.json'), 'utf8')).models;
// candidates not yet shown to anyone (host/public/models/pending.json): reviewed before they reach the library
if (existsSync(join(MODELS, 'pending.json'))) lib.push(...JSON.parse(await readFile(join(MODELS, 'pending.json'), 'utf8')).models.filter(m => !lib.some(x => x.id === m.id)));
const tok = await appToken();
await mkdir(out, { recursive: true });
const rows = [], details = [];
let failed = 0;
for (const id of ids) {
  const entry = lib.find(m => m.id === id);
  if (!entry) { console.log(`${id}: not in the library`); failed++; rows.push(`| ${id} | not in the library | | | |`); continue; }
  const pictures = await picturesFor(entry);
  const note = join(ROOT, 'reviews/pictures', id, 'about.txt');
  const about = (entry.summary || '') + (existsSync(note) ? '\n\n' + (await readFile(note, 'utf8')).trim() : '');
  const r = await fetch(APP + '/api/inbox/release-review', { method: 'POST', signal: AbortSignal.timeout(300_000), headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json' },
    body: JSON.stringify({ id, title: entry.title, about, pictures }) });
  if (!r.ok) { console.log(`${id}: app answered ${r.status} ${(await r.text()).slice(0, 200)}`); failed++; rows.push(`| ${entry.title} | app error ${r.status} | | | |`); continue; }
  const rev = await r.json();
  rev.pictures = pictures.map(p => p.label);
  await writeFile(join(out, id + '.json'), JSON.stringify(rev, null, 1) + '\n');
  const cell = x => x.error ? `no answer (${x.error})` : `${x.verdict}, ${x.score}/10`;
  const by = n => rev.reviews.find(x => x.by === n) || { error: 'missing' };
  const votes = rev.reviews.filter(x => !x.error && x.verdict === 'ready').length;   // Edgar 2026-11-29: a vote, 2 of 3 "ready" releases the car
  rows.push(`| ${entry.title} | ${cell(by('Claude'))} | ${cell(by('Gemini'))} | ${cell(by('OpenAI'))} | ${votes >= 2 ? `release (${votes} of 3 ready)` : rev.all_answered ? `fix first (${votes} of 3 ready)` : `incomplete (${votes} ready so far)`} |`);
  details.push(`### ${entry.title} (\`${id}\`)\n\nPictures: ${rev.pictures.join(', ')}\n\n` + rev.reviews.map(x => x.error ? `**${x.by}**: no answer (${x.error})` :
    `**${x.by}** (${x.model}): ${x.verdict}, ${x.score}/10. ${x.summary}\n` + x.problems.map(p => `- ${p.severity}: ${p.part ? p.part + ': ' : ''}${p.problem}`).join('\n')).join('\n\n'));
  if (!rev.all_answered) failed++;
  console.log(`${id}: ` + rev.reviews.map(x => `${x.by} ${x.error ? 'no answer' : x.verdict + ' ' + x.score}`).join(', '));
}
const md = `# Release review: Claude, Gemini and OpenAI\n\n${new Date().toISOString()}\n\n| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |\n|---|---|---|---|---|\n${rows.join('\n')}\n\n${details.join('\n\n')}\n`;
await writeFile(join(out, 'summary.md'), md);
if (failed) { console.log(`${failed} model(s) without three answers`); process.exitCode = 1; }
