// In-app edit engine: plain-English instructions on the real '32 Hot Rod. node --test host/test-edit.mjs
import assert from 'node:assert/strict';
import test from 'node:test';
import { readFile } from 'node:fs/promises';
import { runEdit } from './edit-plan.mjs';
import { readGLB } from './edit-engine.mjs';
import { repairSingleSeam } from './mesh-repair.mjs';

const HOTROD = new URL('./public/models/data/ccc_hotrod.glb', import.meta.url);
const opts = { seamRepair: repairSingleSeam };
const steps = r => r.done.map(d => d.step);
async function partPositions(bytes, name) { const d = await readGLB(Buffer.from(bytes)); const p = d.parts.find(x => x.name === name); return p && Buffer.from(Float64Array.from(p.prims.flatMap(q => [...q.pos])).buffer); }

test('the hot rod cab instruction reshapes the cab on a copy and passes the checks', async () => {
  const src = await readFile(HOTROD), keep = Buffer.from(src);
  const r = await runEdit(src, 'The cab looks like a camper shell and does not blend into the body.', opts);
  assert.equal(r.changed, true);
  assert.deepEqual(steps(r), ['Taper the sides inward', 'Slope the back', 'Round the top edges', 'Blend into the body']);
  assert.ok(r.done.every(d => d.target === 'cab_top'), 'only the cab is the target, the body is the reference');
  assert.ok(r.checks.filter(c => c.pass !== null).every(c => c.pass), JSON.stringify(r.checks));
  assert.ok(!r.changedParts.includes('body_shell'));
  assert.deepEqual(await partPositions(r.bytes, 'body_shell'), await partPositions(src, 'body_shell'));
  assert.notDeepEqual(await partPositions(r.bytes, 'cab_top'), await partPositions(src, 'cab_top'));
  assert.deepEqual(src, keep, 'source bytes untouched');
});

test('every instruction gets either a measured result or a specific reason', async () => {
  const src = await readFile(HOTROD);
  let r = await runEdit(src, 'Lower the roof 2 inches', opts);
  assert.deepEqual(steps(r), ['Chop / lower the top']); assert.match(r.done[0].result, /top lowered 5\.1 cm/);
  r = await runEdit(src, 'make the fenders wider', opts);
  assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /no part I can match to “fenders”.*part of the body/);
  r = await runEdit(src, 'paint the cab black, keep the body', opts);
  assert.match(r.done[0].result, /new paint on cab_top only/);
  r = await runEdit(src, 'the tail lights are too small', opts);
  assert.match(r.done[0].result, /2 separate pieces each resized by 10%.*lamp_chrome/);
  assert.ok(r.checks.filter(c => c.pass !== null).every(c => c.pass));
  r = await runEdit(src, 'Make the wheels 10% bigger', opts);
  assert.equal(r.checks.find(c => /Overlap/.test(c.name)).pass, false, 'bigger rear tyres hit the frame and the check says so');
  r = await runEdit(src, 'make it look cooler', opts);
  assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /could not tell what change/);
});

test('a cab that is one skin with the body is edited as the upper zone of the body', async () => {
  const src = await readFile(HOTROD), n = src.readUInt32LE(12), j = JSON.parse(src.toString('utf8', 20, 20 + n));
  j.nodes.find(x => x.name === 'cab_top').name = 'body_upper';
  let js = Buffer.from(JSON.stringify(j)); if (js.length % 4) js = Buffer.concat([js, Buffer.alloc(4 - js.length % 4, 0x20)]);
  const rest = src.subarray(20 + n), h = Buffer.alloc(20); h.write('glTF'); h.writeUInt32LE(2, 4); h.writeUInt32LE(20 + js.length + rest.length, 8); h.writeUInt32LE(js.length, 12); h.write('JSON', 16);
  const r = await runEdit(Buffer.concat([h, js, rest]), 'The cab looks like a camper shell and does not blend into the body.', opts);
  assert.deepEqual(steps(r), ['Taper the sides inward', 'Slope the back', 'Round the top edges']);
  assert.match(r.done[0].target, /^the cab \(upper \d+ cm of body_shell, body_upper\)$/);
  assert.match(r.notDone[0].reason, /one skin/);
  assert.ok(r.checks.filter(c => c.pass !== null).every(c => c.pass));
});

test('the shipped one-skin hot rod (v2): cab edits carry the interior and pass the checks', async () => {
  const src = await readFile(new URL('./public/models/data/ccc_hotrod_v2.glb', import.meta.url));
  const r = await runEdit(src, 'Lower the roof 1 inch and round the roof a little', opts);
  assert.deepEqual(steps(r), ['Chop / lower the top', 'Round the top edges']);
  assert.match(r.done[0].result, /top lowered 2\.5 cm.*cabin/);
  assert.ok(r.checks.filter(c => c.pass !== null).every(c => c.pass), JSON.stringify(r.checks));
});
