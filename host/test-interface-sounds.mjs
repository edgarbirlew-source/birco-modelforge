import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { decodeWav } from './public/mf-sound.mjs';

const directory = new URL('./public/sounds/sfx/interface_v1/', import.meta.url);
const manifest = JSON.parse(await readFile(new URL('manifest.json', directory), 'utf8'));

test('interface cues are distinct, hash-bound one-shot candidates', async () => {
  assert.equal(manifest.status, 'unreviewed_candidate');
  assert.equal(manifest.rights.review, 'pending_owner_review');
  assert.deepEqual(manifest.source.thirdPartyAssets, []);
  assert.deepEqual(manifest.assets.map(cue => cue.event).sort(), ['ui.confirm', 'ui.dismiss', 'ui.warning']);
  assert.equal(new Set(manifest.assets.map(cue => cue.id)).size, manifest.assets.length);
  assert.equal(new Set(manifest.assets.map(cue => cue.master.sha256)).size, manifest.assets.length);

  for (const cue of manifest.assets) {
    assert.equal(cue.loop, false);
    for (const record of [cue.master, cue.delivery]) {
      const bytes = await readFile(new URL(record.file, directory));
      assert.equal(bytes.byteLength, record.bytes);
      assert.equal(createHash('sha256').update(bytes).digest('hex'), record.sha256);
    }

    const master = await readFile(new URL(cue.master.file, directory));
    assert.equal(master.toString('ascii', 0, 4), 'RIFF');
    assert.equal(master.readUInt16LE(20), 1, 'PCM sample format');
    assert.equal(master.readUInt16LE(22), 1, 'mono');
    assert.equal(master.readUInt16LE(34), 16, '16 bits per sample');

    const { samples, sampleRate } = decodeWav(master);
    assert.equal(sampleRate, 48000);
    assert.equal(samples.length, Math.round(cue.seconds * sampleRate));
    assert.ok(Math.abs(samples[0]) < 1 / 32768);
    assert.ok(Math.abs(samples[samples.length - 1]) < 1 / 32768);
    assert.ok(samples.slice(-480).every(sample => Object.is(sample, 0)), '10 ms silence at the end');

    let peak = 0;
    let sumSquares = 0;
    let largestStep = 0;
    let previous = 0;
    for (const sample of samples) {
      peak = Math.max(peak, Math.abs(sample));
      sumSquares += sample * sample;
      largestStep = Math.max(largestStep, Math.abs(sample - previous));
      previous = sample;
    }
    assert.ok(peak > 0.15 && peak < 0.30, 'headroom and audible level');
    assert.ok(largestStep < 0.06, 'no abrupt transient discontinuity');
    assert.equal(+(20 * Math.log10(peak)).toFixed(2), cue.stats.peakDbfs);
    assert.equal(+(10 * Math.log10(sumSquares / samples.length)).toFixed(2), cue.stats.rmsDbfs);

    const delivery = await readFile(new URL(cue.delivery.file, directory));
    assert.equal(delivery.toString('ascii', 0, 4), 'OggS');
    assert.ok(delivery.length < master.length, 'compressed delivery is smaller than the master');
  }
});
