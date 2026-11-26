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
  assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /fender is an area of the one-piece body.*smooth/);
  r = await runEdit(src, 'the spoiler is too big', opts);
  assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /could not find the “spoiler”.*Say where it is/); assert.doesNotMatch(r.notDone[0].reason, /parts are/i);
  r = await runEdit(src, 'paint the cab black, keep the body', opts);
  assert.match(r.done[0].result, /new paint on cab_top only/);
  r = await runEdit(src, 'the tail lights are too small', opts);
  assert.match(r.done[0].result, /2 separate pieces each resized by 10%.*lamp_chrome/);
  assert.ok(r.checks.filter(c => c.pass !== null).every(c => c.pass));
  r = await runEdit(src, 'Make the wheels 10% bigger', opts);
  assert.equal(r.checks.find(c => /Overlap/.test(c.name)).pass, false, 'bigger rear tyres hit the frame and the check says so');
  r = await runEdit(src, 'make it look cooler', opts);
  assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /needs a builder/); assert.equal(r.notDone[0].builder, true);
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

test('everyday words on the v2 hot rod: "windshield is not Square side mirror is not attached" (Edgar, typed as one run-on sentence)', async () => {
  const src = await readFile(new URL('./public/models/data/ccc_hotrod_v2.glb', import.meta.url));
  const r = await runEdit(src, 'windshield is not Square side mirror is not attached', opts);
  assert.deepEqual(steps(r), ['Square up', 'Attach']);
  assert.equal(r.notDone.length, 0, JSON.stringify(r.notDone));
  assert.match(r.done[0].target, /windshield/); assert.match(r.done[0].result, /bottom 58 cm → 78\.6 cm, at the top 78\.6 cm → 78\.6 cm/);
  assert.match(r.done[1].target, /left \(driver\) mirror/); assert.match(r.done[1].result, /arm lengthened 6\.3 cm/);
  assert.ok(r.checks.filter(c => c.pass !== null).every(c => c.pass), JSON.stringify(r.checks));
  // the windshield sides are now straight up and down
  const d = await readGLB(Buffer.from(r.bytes)), body = d.parts.find(p => p.name === 'body_shell'), glass = body.prims.find(q => d.json.materials[q.material].name === 'glass');
  const half = (lo, hi) => { let l = 9, rr = -9; for (let i = 0; i < glass.pos.length; i += 3) if (glass.pos[i + 2] < -0.45 && glass.pos[i + 1] >= lo && glass.pos[i + 1] < hi) { l = Math.min(l, glass.pos[i]); rr = Math.max(rr, glass.pos[i]); } return rr - l; };
  assert.ok(Math.abs(half(1.34, 1.38) - half(1.52, 1.56)) < 0.015, 'bottom and top widths match');
  // other phrasings of the same things
  for (const [text, want] of [['square up the windshield', ['Square up']], ['the mirror is floating', ['Attach']], ['attach the side mirror to the door', ['Attach']], ['straighten the rear window', ['Square up']], ['move the mirror up 2 cm', ['Move']]]) {
    const x = await runEdit(src, text, opts); assert.deepEqual(steps(x), want, text);
  }
  const p = await runEdit(src, 'paint the door blue', opts);
  assert.equal(p.changed, false); assert.match(p.notDone[0].reason, /door is an area of the one-piece body/);
});

test('v3 hot rod has its own windshield_glass and mirror parts: the same words find them and say they are already right', async () => {
  const src = await readFile(new URL('./public/models/data/ccc_hotrod_v3.glb', import.meta.url));
  const r = await runEdit(src, 'windshield is not Square side mirror is not attached', opts);
  assert.equal(r.changed, false);
  assert.equal(r.notDone.length, 2, JSON.stringify(r.notDone));
  assert.match(r.notDone[0].reason, /windshield glass sides already run straight up and down/);
  assert.match(r.notDone[1].reason, /mirror already sits on/);
});

test('look complaints: "Windshield is blacked out and not translucent like the side windows" (Edgar, v3 and v2)', async () => {
  for (const f of ['ccc_hotrod_v3.glb', 'ccc_hotrod_v2.glb']) {
    const src = await readFile(new URL('./public/models/data/' + f, import.meta.url));
    const r = await runEdit(src, 'Windshield is blacked out and not translucent like the side windows', opts);
    assert.deepEqual(steps(r), ['Change the look'], f); assert.equal(r.notDone.length, 0, f);
    assert.match(r.done[0].result, /see-through.*68% of the light passes through/, f);
    const d = await readGLB(Buffer.from(r.bytes)), ws = f.includes('v3') ? d.parts.find(p => p.name === 'windshield_glass').prims[0] : d.parts.find(p => p.name === 'body_shell').prims.find(q => /glass/.test(d.json.materials[q.material].name));
    const m = d.json.materials[ws.material]; assert.equal(m.alphaMode, 'BLEND'); assert.ok(m.pbrMetallicRoughness.baseColorFactor[3] < 0.5);
    if (f.includes('v3')) assert.equal(d.json.materials[d.parts.find(p => p.name === 'body_shell').prims.find(q => /^glass$/.test(d.json.materials[q.material].name)).material].alphaMode, undefined, 'side windows keep their own look');
  }
  const src = await readFile(new URL('./public/models/data/ccc_hotrod_v3.glb', import.meta.url));
  let r = await runEdit(src, 'the body paint is too shiny', opts); assert.match(r.done[0].result, /paint_body is now matte/); assert.equal(r.notDone.length, 0);
  r = await runEdit(src, 'make the grille dull', opts); assert.match(r.done[0].result, /now matte/);
  r = await runEdit(src, 'windshield is too clear', opts); assert.match(r.done[0].result, /darker tinted/);
  r = await runEdit(src, 'the windshield should look like the side windows', opts); assert.match(r.notDone[0].reason, /already uses the same material/);
});
