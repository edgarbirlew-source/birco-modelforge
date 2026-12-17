#!/usr/bin/env node
// Style sheets (Edgar 2026-12-17). Sends each drawing in a jobs file to the app's /api/inbox/style-sheet, which holds the
// Gemini and OpenAI keys, and writes <out>/<name>.png plus <out>/summary.md. Runs in .github/workflows/style-sheet.yml with
// its GitHub Actions identity (audience modelforge-style-sheet): no secret here.
// Jobs file: { "sheets": [{ "name": "bank", "title": "...", "styles": ["lifeucate/paint/refs/bakery-views.png"], "prompt": "..." }] }
// Usage: node tools/style-sheet/draw.mjs <out dir> <jobs.json> [name ...]   (names limit which sheets are drawn)
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { join, extname } from 'node:path';

const APP = process.env.MF_APP_URL || 'https://modelforge-web-production.up.railway.app';
const MIME = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp' };
const [out, jobsFile, ...only] = process.argv.slice(2);
if (!out || !jobsFile) { console.error('usage: node tools/style-sheet/draw.mjs <out dir> <jobs.json> [name ...]'); process.exit(2); }
const jobs = (JSON.parse(await readFile(jobsFile, 'utf8')).sheets || []).filter(j => !only.length || only.includes(j.name));
if (!jobs.length) { console.error('no sheets to draw'); process.exit(2); }
const r0 = await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=modelforge-style-sheet', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } });
if (!r0.ok) { console.error('id token ' + r0.status); process.exit(1); }
const tok = (await r0.json()).value;
await mkdir(out, { recursive: true });
let failed = 0; const rows = [];
for (const job of jobs) {
  const name = String(job.name).replace(/[^A-Za-z0-9_-]/g, '-');
  const styles = [];
  for (const s of job.styles || []) styles.push({ mime: MIME[extname(s).toLowerCase()], data: (await readFile(s)).toString('base64') });
  const r = await fetch(APP + '/api/inbox/style-sheet', { method: 'POST', signal: AbortSignal.timeout(400_000), headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt: job.prompt, styles, title: job.title || name }) });
  const j = await r.json().catch(() => ({ error: 'no JSON' }));
  if (!r.ok) { console.log(`${name}: ${r.status} ${j.error}`); failed++; rows.push(`### ${name}\n\nNo drawing: ${j.error}`); continue; }
  const ext = j.mime === 'image/jpeg' ? 'jpg' : j.mime === 'image/webp' ? 'webp' : 'png';
  await writeFile(join(out, `${name}.${ext}`), Buffer.from(j.data, 'base64'));
  rows.push(`### ${job.title || name}\n\n![${name}](${name}.${ext})\n\nDrawn by ${j.by} (${j.model}). Content check: ${j.moderation}. Style examples: ${(job.styles || []).join(', ')}`);
  console.log(`${name}: drawn by ${j.by}`);
}
await writeFile(join(out, 'summary.md'), '## Style sheets\n\nDrawings for owner approval only: not paint and not a source of dimensions.\n\n' + rows.join('\n\n') + '\n');
process.exit(failed ? 1 : 0);
