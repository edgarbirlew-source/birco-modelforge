#!/usr/bin/env node
import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync, readFileSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
import { promisify } from 'node:util';
import { decodeWav, encodeWav } from '../../host/public/mf-sound.mjs';

const run = promisify(execFile);
const source = 'tools/sound/make_interface_sounds.mjs';
const sampleRate = 48000;
const cues = [
  {
    id: 'sfx-ui-confirm', event: 'ui.confirm', title: 'Confirm',
    use: 'Affirm a successful selection or save.', seconds: 0.35, peakDbfs: -12,
    notes: [
      { start: 0, length: 0.17, from: 523.25, to: 523.25, gain: 0.82 },
      { start: 0.085, length: 0.245, from: 783.99, to: 783.99, gain: 1 },
    ],
  },
  {
    id: 'sfx-ui-warning', event: 'ui.warning', title: 'Warning',
    use: 'Call attention to a blocked action or invalid input.', seconds: 0.40, peakDbfs: -11,
    notes: [
      { start: 0, length: 0.14, from: 329.63, to: 300, gain: 1 },
      { start: 0.16, length: 0.22, from: 293.66, to: 235, gain: 0.92 },
    ],
  },
  {
    id: 'sfx-ui-dismiss', event: 'ui.dismiss', title: 'Dismiss',
    use: 'Acknowledge closing a panel or cancelling an interaction.', seconds: 0.24, peakDbfs: -14,
    notes: [{ start: 0, length: 0.205, from: 640, to: 360, gain: 1 }],
  },
];

function render(cue) {
  const samples = new Float32Array(Math.round(cue.seconds * sampleRate));
  for (const { start, length, from, to, gain } of cue.notes) {
    const offset = Math.round(start * sampleRate);
    const count = Math.round(length * sampleRate);
    for (let i = 0; i < count; i++) {
      const t = i / sampleRate;
      const edge = Math.min(1, t / 0.007, (count - i - 1) / (sampleRate * 0.025));
      const envelope = (0.5 - 0.5 * Math.cos(Math.PI * edge)) * Math.exp(-3.4 * t / length);
      const phase = 2 * Math.PI * (from * t + (to - from) * t * t / (2 * length));
      const tone = Math.sin(phase) + 0.19 * Math.sin(2 * phase) + 0.055 * Math.sin(3 * phase);
      samples[offset + i] += gain * envelope * tone;
    }
  }

  const peak = samples.reduce((maximum, value) => Math.max(maximum, Math.abs(value)), 0);
  const level = 10 ** (cue.peakDbfs / 20) / peak;
  return samples.map(value => value * level);
}

function measure(wav) {
  const { samples } = decodeWav(wav);
  let peak = 0;
  let sumSquares = 0;
  for (const sample of samples) {
    peak = Math.max(peak, Math.abs(sample));
    sumSquares += sample * sample;
  }
  return {
    peakDbfs: +(20 * Math.log10(peak)).toFixed(2),
    rmsDbfs: +(10 * Math.log10(sumSquares / samples.length)).toFixed(2),
  };
}

function fileRecord(path, bytes) {
  return {
    file: basename(path),
    bytes: bytes.byteLength,
    sha256: createHash('sha256').update(bytes).digest('hex'),
  };
}

async function build(directory) {
  const output = resolve(directory);
  mkdirSync(dirname(output), { recursive: true });
  const staging = mkdtempSync(join(dirname(output), '.sound-build-'));
  try {
    const assets = [];
    for (const { id, event, title, use, seconds, ...cue } of cues) {
      const wavPath = join(staging, id + '.wav');
      const oggPath = join(staging, id + '.ogg');
      const wav = encodeWav(render({ seconds, ...cue }), sampleRate);
      writeFileSync(wavPath, wav);
      await run('ffmpeg', [
        '-v', 'error', '-i', wavPath, '-map_metadata', '-1', '-c:a', 'libvorbis',
        '-q:a', '4', '-fflags', '+bitexact', oggPath,
      ]);
      assets.push({
        id, event, title, use, seconds, loop: false,
        stats: measure(wav),
        master: fileRecord(wavPath, wav),
        delivery: fileRecord(oggPath, readFileSync(oggPath)),
      });
    }

    const manifest = {
      format: 'modelforge-interface-sfx/1',
      version: 1,
      status: 'unreviewed_candidate',
      source: { recipe: source, kind: 'original procedural synthesis', thirdPartyAssets: [] },
      rights: { review: 'pending_owner_review' },
      sampleRate,
      channels: 1,
      masterEncoding: 'PCM signed 16-bit little-endian',
      deliveryEncoding: 'Ogg Vorbis',
      assets,
    };
    writeFileSync(join(staging, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
    renameSync(staging, output);
    console.log(output);
  } finally {
    rmSync(staging, { recursive: true, force: true });
  }
}

const [directory, ...extra] = process.argv.slice(2);
if (!directory || extra.length) {
  console.error('Usage: node tools/sound/make_interface_sounds.mjs <new-output-directory>');
  process.exitCode = 2;
} else {
  await build(directory);
}
