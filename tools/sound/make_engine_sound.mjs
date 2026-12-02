#!/usr/bin/env node
/* Make a ModelForge car sound set from a video or audio clip (same steps as the Sounds page, run here with ffmpeg).
   node tools/sound/make_engine_sound.mjs <clip.mp4|.wav|...> --out <dir> [--cyl 8] [--title "..."] [--loop 2.4] [--drive-id ID] [--hints gemini.json] [--handoff false] [--devoice 0-12]
   --devoice FROM-TO: take voices / crowd murmur out from under the engine between those seconds (mf-sound.mjs devoice).
   --hints: what Gemini heard in this clip (tools/sound/listen.mjs, or the Sounds page): its loop points, blips, crackle and noise marks are used.
   Writes <dir>/manifest.json, idle.wav, steady_*.wav, rev_*.wav and <dir>/analysis.json (rpm track + flagged stretches).
   The clip itself is never copied: only the cut engine pieces. */
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { buildSoundSet, devoice, encodeWav } from '../../host/public/mf-sound.mjs';

const args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const clip = args.find((a, i) => !a.startsWith('--') && !(args[i - 1] || '').startsWith('--'));
if (!clip) { console.error('usage: make_engine_sound.mjs <clip> --out <dir> [--cyl 8] [--title T] [--loop 2.4] [--drive-id ID]'); process.exit(2); }
const out = opt('--out', 'sound_out'), cylinders = +opt('--cyl', 8), title = opt('--title', basename(clip)), sr = 48000;
const pcm = spawnSync('ffmpeg', ['-v', 'error', '-i', clip, '-vn', '-ac', '1', '-ar', String(sr), '-f', 'f32le', '-'], { maxBuffer: 1 << 30 });
if (pcm.status !== 0) { console.error(String(pcm.stderr)); process.exit(1); }
let x = new Float32Array(pcm.stdout.buffer, pcm.stdout.byteOffset, pcm.stdout.byteLength / 4);
const dv = opt('--devoice', null), [dvFrom, dvTo] = dv ? dv.split('-').map(Number) : [];
if (dv) x = devoice(x, sr, { from: dvFrom, to: dvTo });
const sha256 = createHash('sha256').update(readFileSync(clip)).digest('hex');
const hints = opt('--hints', null) ? JSON.parse(readFileSync(opt('--hints'), 'utf8')) : null;
const { manifest, buffers } = buildSoundSet(Float32Array.from(x), sr, { cylinders, title, loopSeconds: +opt('--loop', 2.4), hints,
  source: { file: basename(clip), sha256, driveId: opt('--drive-id', null), decodedBy: 'ffmpeg', ...(dv ? { devoiced: [dvFrom, dvTo] } : {}) } });
mkdirSync(out, { recursive: true });
for (const [f, y] of Object.entries(buffers)) writeFileSync(join(out, f), encodeWav(y, sr));
const { rpmTrack, ...rest } = manifest.report;
writeFileSync(join(out, 'analysis.json'), JSON.stringify({ rpmTrack }, null, 0));
if (opt('--handoff', null) === 'false') manifest.engine.handoff = false; // owner's choice: recording only, no coded voice
writeFileSync(join(out, 'manifest.json'), JSON.stringify({ ...manifest, report: rest }, null, 1));
console.log(JSON.stringify({ idleRpm: manifest.engine.idleRpm, layers: manifest.layers, oneshots: manifest.oneshots, flagged: rest.flagged, notes: rest.notes, clean: manifest.source.cleanShare }, null, 1));
