// Rig it: a person, a four-legged animal, a car and a non-riggable model from the library, rigged and read back.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { rigModel, isRigRequest, wantsFlip } from './rig.mjs';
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
  if (bones) {
    assert.equal(re.json.skins[0].joints.length, bones);
    for (const mesh of re.json.meshes) for (const primitive of mesh.primitives) {
      const joints = re.json.accessors[primitive.attributes.JOINTS_0];
      const weights = re.json.accessors[primitive.attributes.WEIGHTS_0];
      assert.equal(joints.count, weights.count, id + ': every joint slot has a weight');
      const jointView = re.views[joints.bufferView], weightView = re.views[weights.bufferView];
      for (let slot = 0; slot < joints.count * 4; slot++) {
        if (weightView.readFloatLE((weights.byteOffset || 0) + slot * 4) === 0) {
          assert.equal(jointView[(joints.byteOffset || 0) + slot], 0, id + ': zero-weight slots must use joint 0');
        }
      }
    }
  }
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
console.log('rig tests passed');
