import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { readGLB } from '../host/edit-engine.mjs';

const root = new URL('../', import.meta.url);
const bundle = new URL('library/animation/prototypes/acknowledge/', root);
const manifest = JSON.parse(readFileSync(new URL('manifest.json', bundle)));
const digest = bytes => createHash('sha256').update(bytes).digest('hex');

for (const [profile, fixture] of Object.entries(manifest.validation)) {
  assert.equal(digest(readFileSync(new URL(fixture.rig, root))), fixture.sha256, `${profile} fixture changed`);

  const glbName = `${profile}-acknowledge.glb`;
  const glb = readFileSync(new URL(glbName, bundle));
  assert.equal(digest(glb), manifest.artifacts[glbName].sha256);
  const { json, views } = await readGLB(glb);
  assert.ok(!json.meshes?.length && !json.images?.length && !json.materials?.length, 'clip bundle contains only motion');
  assert.equal(json.animations.length, 1);
  const [clip] = json.animations;
  assert.equal(clip.name, 'acknowledge');

  function track(node, path) {
    const channel = clip.channels.find(channel => json.nodes[channel.target.node].name === node && channel.target.path === path);
    assert.ok(channel, `${profile} has ${node} ${path} animation`);
    const { input, output } = clip.samplers[channel.sampler];
    function read(index, width) {
      const accessor = json.accessors[index];
      const view = views[accessor.bufferView];
      return Array.from({ length: accessor.count }, (_, frame) =>
        Array.from({ length: width }, (_, component) =>
          view.readFloatLE((accessor.byteOffset || 0) + 4 * (width * frame + component))));
    }
    return { times: read(input, 1).flat(), values: read(output, path === 'rotation' ? 4 : 3) };
  }

  for (const node of ['hips', 'foot.L', 'foot.R']) {
    const { values } = track(node, 'translation');
    for (const frame of values) assert.deepEqual(frame, values[0], `${profile} keeps ${node} translation stationary`);
    const { values: rotations } = track(node, 'rotation');
    for (const frame of rotations) assert.deepEqual(frame, rotations[0], `${profile} keeps ${node} rotation stationary`);
  }

  const { times, values } = track('head', 'rotation');
  assert.equal(times.length, 37);
  assert.ok(Math.abs(times.at(-1) - 1.2) < 1e-6);
  assert.deepEqual(values[0], values.at(-1), `${profile} returns to the initial head pose`);
  assert.ok(values.some(value => Math.abs(value[0] - values[0][0]) > 0.03 ||
    Math.abs(value[1] - values[0][1]) > 0.03 || Math.abs(value[2] - values[0][2]) > 0.03));

  const bvhName = `${profile}-acknowledge.bvh`;
  const bvh = readFileSync(new URL(bvhName, bundle));
  assert.equal(digest(bvh), manifest.artifacts[bvhName].sha256);
  assert.match(bvh.toString(), /^HIERARCHY/);
  assert.match(bvh.toString(), /^Frames:\s*37$/m);
  assert.match(bvh.toString(), /^Frame Time:\s*0\.033333$/m);
}

console.log('Acknowledge animation profiles passed');
