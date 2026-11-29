#!/usr/bin/env node
// Gemini listens to engine clips (Edgar 2026-11-29). Sends each clip to the app's /api/inbox/sound-listen, which holds the
// Gemini key, and writes <out>/<name>.json (Gemini's marks, the --hints input of make_engine_sound.mjs) plus <out>/summary.md.
// Runs in .github/workflows/sound-listen.yml with its GitHub Actions identity (audience modelforge-sound-listen): no secret here.
// Usage: node tools/sound/listen.mjs <out dir> <clip> [<clip> ...]   (clip paths inside the repo; mp3, wav, ogg, flac, m4a, mp4)
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { join, extname, basename } from 'node:path';

const APP = process.env.MF_APP_URL || 'https://modelforge-web-production.up.railway.app';
const MIME = { '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.ogg': 'audio/ogg', '.flac': 'audio/flac', '.m4a': 'audio/aac', '.aac': 'audio/aac', '.mp4': 'video/mp4' };
const [out, ...clips] = process.argv.slice(2);
if (!out || !clips.length) { console.error('usage: node tools/sound/listen.mjs <out dir> <clip> [<clip> ...]'); process.exit(2); }
const seconds = f => { const r = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]); return +String(r.stdout).trim(); };
const r0 = await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=modelforge-sound-listen', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } });
if (!r0.ok) { console.error('id token ' + r0.status); process.exit(1); }
const tok = (await r0.json()).value;
await mkdir(out, { recursive: true });
let failed = 0; const rows = [];
for (const clip of clips) {
  const name = basename(clip, extname(clip)), mime = MIME[extname(clip).toLowerCase()];
  if (!mime) { console.log(`${clip}: not an audio file`); failed++; continue; }
  const data = (await readFile(clip)).toString('base64'), sec = seconds(clip);
  if (!(sec > 0)) { console.log(`${clip}: could not read its length (is ffprobe installed?)`); failed++; rows.push(`### ${name}\n\nCould not read the clip length (ffprobe).`); continue; }
  const r = await fetch(APP + '/api/inbox/sound-listen', { method: 'POST', signal: AbortSignal.timeout(240_000), headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json' },
    body: JSON.stringify({ mime, data, seconds: sec, title: name, cylinders: +(process.env.CYL || 8) }) });
  const j = await r.json().catch(() => ({ error: 'no JSON' }));
  if (!r.ok) { console.log(`${clip}: ${r.status} ${j.error}`); failed++; rows.push(`### ${name}\n\nNo answer: ${j.error}`); continue; }
  await writeFile(join(out, name + '.json'), JSON.stringify(j, null, 1) + '\n');
  rows.push(`### ${name} (${sec.toFixed(1)} s, ${j.by} ${j.model})\n\n${j.summary}\n\nIdle about ${j.idleRpm ?? '?'} rpm. Pulse: ${j.pulse.firingMs ?? '?'} ms between firings, ${j.pulse.cycleMs ?? '?'} ms per cycle. ${j.pulse.lope}\n\n` +
    '| from | to | what | rpm | clean | note |\n|---|---|---|---|---|---|\n' + j.segments.map(s => `| ${s.start} | ${s.end} | ${s.kind} | ${s.rpm ?? ''} | ${s.clean ? 'yes' : 'no'} | ${s.note} |`).join('\n') +
    '\n\nLoop candidates: ' + (j.loops.map(l => `${l.start}-${l.end} s (${l.rpm ?? '?'} rpm, ${l.confidence})`).join('; ') || 'none'));
  console.log(`${clip}: ${j.segments.length} segments, ${j.loops.length} loop candidates`);
}
await writeFile(join(out, 'summary.md'), '## What Gemini heard\n\n' + rows.join('\n\n') + '\n');
process.exit(failed ? 1 : 0);
