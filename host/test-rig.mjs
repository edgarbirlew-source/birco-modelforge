// Rig it: a person, a four-legged animal, a car and a non-riggable model from the library, rigged and read back.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { rigModel, isRigRequest, wantsFlip, standUp, isStandRequest } from './rig.mjs';
import { readGLB, writeGLB } from './edit-engine.mjs';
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

async function checkAuthoredOptions(input) {
  const doc = await readGLB(input), j = doc.json, sc = j.scenes[j.scene ?? 0];
  const sample = doc.parts[0];
  const m = j.meshes[sample.mesh];
  // Synthetic extra head pieces built from a repo fixture, with their own
  // distinct materials and nested, nonidentity transforms. No photo/assets added.
  const bounds = sample.prims[0].pos;
  let maxY = -Infinity;
  for (let i = 1; i < bounds.length; i += 3) maxY = Math.max(maxY, bounds[i]);
  const add = n => j.nodes.push(n) - 1;
  const hairMaterials = [0.34, 0.23, 0.18].map(n => (j.materials ||= []).push({ pbrMetallicRoughness: { baseColorFactor: [n, .2, .15, 1] } }) - 1);
  const piece = (name, mat) => {
    const mesh = j.meshes.push({ ...m, primitives: m.primitives.map(p => ({ ...p, material: mat })) }) - 1;
    return add({ name, mesh, extras: { mf_part: name, mf_vc_tint: name.startsWith('hair') }, scale: [.024, .021, .025] });
  };
  const front = piece('hair_front', hairMaterials[0]), back = piece('hair_back', hairMaterials[1]), top = piece('shirt_patch', hairMaterials[2]);
  const nested = add({ translation: [.008, .001, 0], children: [front, back] });
  const hair = add({ name: 'Hair option', translation: [0, maxY - .06, 0], extras: { mf_layer: 'hair', mf_option: 'authored', mf_default: true, mf_label: 'Original', mf_keep: true }, children: [nested] });
  j.nodes[top].extras = { ...j.nodes[top].extras, mf_layer: 'top', mf_option: 'authored' };
  sc.nodes.push(hair, top);
  const floatAcc = (values, type, count, bounds = {}) => {
    const bytes = Buffer.from(Float32Array.from(values).buffer);
    const bufferView = doc.views.push(bytes) - 1;
    j.bufferViews.push({ buffer: 0, byteLength: bytes.length });
    return j.accessors.push({ bufferView, componentType: 5126, type, count, ...bounds }) - 1;
  };
  const face = j.nodes[sample.node];
  m.extras = { ...m.extras, targetNames: ['blink'] };
  m.weights = [.1];
  face.weights = [.35];
  for (const primitive of sample.prims) {
    const delta = new Float32Array(primitive.pos.length); delta[1] = -.02;
    m.primitives[primitive.k].targets = [{ POSITION: floatAcc(delta,'VEC3',delta.length/3,{min:[0,-.02,0],max:[0,0,0]}) }];
  }
  j.animations = [{ name:'Run', channels:[{ sampler:0, target:{node:sample.node,path:'weights'} }],
    samplers:[{ input:floatAcc([0,1],'SCALAR',2,{min:[0],max:[1]}), output:floatAcc([.35,.9],'SCALAR',2) }] }];
  const raw = writeGLB(doc), before = await readGLB(raw);
  const result = await rigModel(raw, { kind: 'avatar', extended: true, as: 'humanoid' });
  assert.equal(result.changed, true, JSON.stringify(result.notDone));
  const after = await readGLB(result.bytes), jj = after.json;
  const options = jj.nodes.filter(n => n.extras?.mf_layer && n.extras?.mf_option);
  assert.deepEqual(options.map(n => n.extras.mf_layer).sort(), ['hair', 'top']);
  const h = options.find(n => n.extras.mf_layer === 'hair'), t = options.find(n => n.extras.mf_layer === 'top');
  assert.deepEqual([h.extras.mf_label, h.extras.mf_keep, h.extras.mf_default], ['Original', true, true]);
  assert.deepEqual(h.children.map(i => jj.nodes[i].name), ['hair_front', 'hair_back']);
  assert.equal(jj.nodes[t.children[0]].name, 'shirt_patch');
  for (const [i, name] of ['hair_front', 'hair_back', 'shirt_patch'].entries()) {
    const node = jj.nodes.find(n => n.name === name && n.mesh != null);
    assert.equal(node.skin, 0);
    assert.equal(node.extras.mf_vc_tint, i < 2);
    assert.ok(jj.meshes[node.mesh].primitives.every(p => p.material === hairMaterials[i]));
    const prev = before.parts.find(p => p.name === name), next = after.parts.find(p => p.name === name);
    assert.equal(next.prims[0].pos.length, prev.prims[0].pos.length);
    assert.ok(next.prims[0].pos.every((v, k) => Math.abs(v - prev.prims[0].pos[k]) < 1e-5), name + ': rest positions');
  }
  assert.ok(result.clips.includes('Run'));
  assert.equal(jj.skins[0].joints.length, 17);
  const faceNode = jj.nodes.findIndex(n => n.mesh != null && n.name === sample.name);
  assert.equal(jj.nodes[faceNode].skin, 0);
  assert.deepEqual(jj.nodes[faceNode].weights, [.35]);
  assert.deepEqual(jj.meshes[jj.nodes[faceNode].mesh].weights, [.1]);
  const retained = jj.animations.find(a => a.name === 'Run (face 1)');
  assert.deepEqual(retained.channels[0].target, {node: faceNode, path: 'weights'});
  assert.ok(result.clips.includes(retained.name));
  assert.ok(result.checks.every(c => c.pass !== false));
  const faceOnly = await readGLB(raw);
  faceOnly.json.animations[0].channels[0].target.path = 'rotation';
  assert.equal((await rigModel(writeGLB(faceOnly), {as:'humanoid'})).changed, false,
    'a source body animation is not overwritten');
  console.log('ok wardrobe, node rest expression and face clip survive Rig it and reopening');
}

await checkAuthoredOptions(file('cohen_avatar_v3'));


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
