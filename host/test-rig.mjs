// Rig it: a person, a four-legged animal, a car and a non-riggable model from the library, rigged and read back.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { rigModel, isRigRequest, wantsFlip, standUp, isStandRequest } from './rig.mjs';
import { readGLB } from './edit-engine.mjs';
const lib = JSON.parse(readFileSync(new URL('./public/models/library.json', import.meta.url)));
const file = id => readFileSync(new URL('./public/models/' + (lib.models.find(m => m.id === id)?.glb || 'data/' + id + '.glb'), import.meta.url)); // archived models keep their file
assert.ok(isRigRequest('Rig it') && isRigRequest('rig it, front and back swapped') && isRigRequest('make it animated') && !isRigRequest('make the rig bumper red'));
assert.ok(wantsFlip('Rig it, front and back swapped') && !wantsFlip('Rig it'));
async function check(id, kind, type, clips, bones) {
  const r = await rigModel(file(id), { kind });
  assert.equal(r.changed, true, id + ': ' + JSON.stringify(r.notDone)); assert.equal(r.type, type);
  assert.deepEqual(r.clips, clips); assert.ok(r.checks.every(c => c.pass !== false), id + ' checks ' + JSON.stringify(r.checks));
  const re = await readGLB(r.bytes);
  assert.deepEqual(re.json.animations.map(a => a.name), clips);
  if (bones) { assert.equal(re.json.skins[0].joints.length, bones); assert.ok(re.json.meshes.every(m => m.primitives.every(p => p.attributes.JOINTS_0 != null && p.attributes.WEIGHTS_0 != null))); }
  const again = await rigModel(r.bytes, { kind }); assert.equal(again.changed, false); assert.equal(again.already, true);
  console.log('ok', id, type, clips.join(','), r.seconds + 's');
}
await check('cohen_avatar_v3', 'avatar', 'humanoid', ['Idle', 'Walk', 'Run', 'Wave', 'Cheer', 'Point', 'Talk', 'Sit'], 17);
await check('elk_v2', 'creature', 'quadruped', ['Idle', 'Walk', 'Run', 'Sit', 'Lay'], 16);
await check('ccc_hotrod', 'vehicle', 'vehicle', ['Drive', 'Steer']);
const rocks = await rigModel(file('scn_rocks'), { kind: 'scenery' }); assert.equal(rocks.changed, false); assert.match(rocks.notDone[0].reason, /nothing was changed/);
// front and back swapped: the elk's head end moves to the other end
const a = await rigModel(file('elk_v2'), { kind: 'creature' }), b = await rigModel(file('elk_v2'), { kind: 'creature', flip: true });
assert.notEqual(a.facing, b.facing);
// the build pipeline's auto-rig (app-builds `rig`): extended clips, root-motion speeds and hand sockets; forced type
{
  const HX = ['Idle', 'Walk', 'Run', 'Wave', 'Cheer', 'Point', 'Talk', 'Sit', 'Jog', 'Crouch', 'Jump', 'Climb', 'Swim', 'Combat', 'Hit', 'Recovery'];
  const h = await rigModel(file('cohen_avatar_v3'), { kind: 'avatar', extended: true, as: 'humanoid' });
  assert.equal(h.changed, true); assert.deepEqual(h.clips, HX); assert.ok(h.checks.every(c => c.pass !== false), JSON.stringify(h.checks));
  assert.deepEqual(h.sockets, ['socket.hand.L', 'socket.hand.R']); assert.ok(h.root_motion.Walk.speed_mps > 0.5 && h.root_motion.Run.speed_mps > h.root_motion.Jog.speed_mps && h.root_motion.Climb.axis === 'up');
  const hr = await readGLB(h.bytes); assert.deepEqual(hr.json.animations.map(a => a.name), HX); assert.equal(hr.json.skins[0].joints.length, 17);
  assert.ok(['L', 'R'].every(s => { const hi = hr.json.nodes.findIndex(n => n.name === 'hand.' + s); return (hr.json.nodes[hi].children || []).some(c => hr.json.nodes[c].name === 'socket.hand.' + s); }), 'sockets sit under the hands');
  for (const a of hr.json.animations) for (const s of a.samplers) { const acc = hr.json.accessors[s.output]; assert.ok(acc.count > 0); }
  const q = await rigModel(file('elk_v2'), { kind: 'creature', extended: true });
  assert.deepEqual(q.clips, ['Idle', 'Walk', 'Run', 'Sit', 'Lay', 'Jog', 'Jump', 'Swim', 'Combat', 'Hit', 'Recovery']); assert.ok(q.checks.every(c => c.pass !== false)); assert.deepEqual(q.sockets, []);
  const forced = await rigModel(file('elk_v2'), { kind: 'scenery', as: 'quadruped' }); assert.equal(forced.type, 'quadruped', 'as overrides the kind');
  console.log('ok auto-rig extended: person', HX.length, 'clips + 2 hand sockets; four-legged', q.clips.length, 'clips');
}
{ // animal to character (Edgar 2026-11-30, item 3): stood up on its back legs and rigged as a person
  assert.ok(isStandRequest('Make it a character') && isStandRequest('stand it up') && isStandRequest('animal to character') && !isStandRequest('Rig it') && !isRigRequest('Make it a character'));
  for (const id of ['elk_v2', 'cr2_black_bear_v4']) {   // unrigged, and rigged with four-legged moves (those are replaced)
    const r = await standUp(file(id), { title: id });
    assert.equal(r.changed, true, id + ': ' + JSON.stringify(r.notDone)); assert.equal(r.type, 'humanoid');
    assert.ok(r.checks.every(c => c.pass !== false), id + ': ' + JSON.stringify(r.checks.filter(c => c.pass === false)));
    assert.ok(r.clips.includes('Walk') && r.clips.includes('Wave') && r.bones.includes('upperarm.L') && r.bones.includes('thigh.R'), id + ' person moves and bones');
    const re = await readGLB(r.bytes); assert.equal(re.json.skins.length, 1);
  }
  const p = await standUp(file('cohen_avatar_v3'), {}); assert.equal(p.changed, false); assert.match(p.notDone[0].reason, /already stands upright/);
  console.log('ok animal to character: elk and black bear stand up as people');
}
console.log('rig tests passed');
