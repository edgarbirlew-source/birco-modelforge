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


// Regression: the weight-only action must preserve the source file, geometry and every non-head/neck byte.
{
  const { createHash } = await import('node:crypto');
  const { stabilizeHead } = await import('./rig-deformation.mjs');
  const ys=[-1,-.80,-.7,-.5,-.3,-.2,0,.1,.2,.3,.4,.45,.55,.6,.68,.7,.78,.82,.91,1];
  const nv=ys.length, payload=Buffer.alloc(nv*32);
  for(let i=0;i<nv;i++){
    payload.writeFloatLE(ys[i],i*12+4);
    payload.set([0,1,2,0],12*nv+i*4);
    payload.writeFloatLE(.5,16*nv+i*16);
    payload.writeFloatLE(.25,16*nv+i*16+4);
    payload.writeFloatLE(.25,16*nv+i*16+8);
  }
  const meta={asset:{version:'2.0'},buffers:[{byteLength:payload.length}],
    nodes:[{name:'neck',children:[1]},{name:'head'},{name:'chest'},{name:'hand.L'},{mesh:0,skin:0}],
    skins:[{joints:[0,1,2,3]}],
    meshes:[{primitives:[{attributes:{POSITION:0,JOINTS_0:1,WEIGHTS_0:2}}]}],
    bufferViews:[{buffer:0,byteOffset:0,byteLength:nv*12},{buffer:0,byteOffset:nv*12,byteLength:nv*4},{buffer:0,byteOffset:nv*16,byteLength:nv*16}],
    accessors:[{bufferView:0,componentType:5126,type:'VEC3',count:nv},{bufferView:1,componentType:5121,type:'VEC4',count:nv},{bufferView:2,componentType:5126,type:'VEC4',count:nv}]};
  const json=JSON.stringify(meta), padded=Buffer.from(json.padEnd(Math.ceil(json.length/4)*4));
  const header=Buffer.alloc(12);
  header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+padded.length+payload.length,8);
  const jh=Buffer.alloc(8),bh=Buffer.alloc(8);
  jh.writeUInt32LE(padded.length);jh.write('JSON',4);bh.writeUInt32LE(payload.length);bh.write('BIN\0',4);
  const input=Buffer.concat([header,jh,padded,bh,payload]), snapshot=Buffer.from(input);
  const sourceSha256=createHash('sha256').update(input).digest('hex');
  const band={lowerY:.40,upperY:.59,sourceSha256};
  const result=stabilizeHead(input,band), out=result.bytes, bin=28+padded.length;
  assert.deepEqual(input,snapshot);
  assert.deepEqual(out.subarray(0,bin+12*nv),input.subarray(0,bin+12*nv));
  assert.deepEqual(out.subarray(bin+12*nv,bin+12*nv+10*4),input.subarray(bin+12*nv,bin+12*nv+10*4));
  assert.deepEqual(out.subarray(bin+16*nv,bin+16*nv+10*16),input.subarray(bin+16*nv,bin+16*nv+10*16));
  assert.equal(out[bin+12*nv+15*4],1); assert.equal(out.readFloatLE(bin+16*nv+15*16),1);
  for(let i=0;i<nv;i++){let sum=0;for(let k=0;k<4;k++)sum+=out.readFloatLE(bin+16*nv+i*16+k*4);assert.ok(Math.abs(sum-1)<1e-6);}
  assert.throws(()=>stabilizeHead(input,{...band,sourceSha256:'0'.repeat(64)}),/version changed/);
  assert.throws(()=>stabilizeHead(input,{...band,lowerY:-.8}),/unverified head region/);
  const raisedHand=Buffer.from(input), hand=18;
  raisedHand.set([3,0,0,0],bin+12*nv+4*hand);
  for(let k=0;k<4;k++) raisedHand.writeFloatLE(k===0?1:0,bin+16*nv+16*hand+4*k);
  const handSnapshot=Buffer.from(raisedHand);
  assert.throws(()=>stabilizeHead(raisedHand,{...band,sourceSha256:createHash('sha256').update(raisedHand).digest('hex')}),/unverified head\/neck influence/);
  assert.deepEqual(raisedHand,handSnapshot);
  console.log('Verified weight-only head core, bounded transition, unchanged lower body, pinned source, and normalized weights.');
}
