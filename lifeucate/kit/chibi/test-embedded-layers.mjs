import assert from 'node:assert/strict';
import test from 'node:test';
import { embeddedLayerRoots } from './embedded-layers.mjs';

test('groups distinct authored hair pieces as one usable Workbench option', () => {
  const nodes=[{name:'headBone'},{name:'hair_front',mesh:0,skin:0,extras:{mf_layer:'hair',mf_part:'hair_front'}},
    {name:'face',mesh:1,skin:0,extras:{mf_layer:'body',mf_part:'face'}},
    {name:'hair_rear',mesh:2,skin:0,extras:{mf_layer:'hair',mf_part:'hair_rear'}},
    {name:'other',mesh:3,extras:{mf_layer:'unknown'}}];
  const original=structuredClone(nodes);
  const roots=embeddedLayerRoots(nodes,[1,2,3,4]);
  assert.deepEqual(roots,[5,6,4]);
  assert.deepEqual(nodes.slice(0,5),original);
  const runtimeOptions=roots.map(i=>nodes[i]).filter(n=>n.extras?.mf_layer&&n.extras?.mf_option);
  assert.deepEqual(runtimeOptions.map(n=>[n.extras.mf_layer,n.extras.mf_option,n.children]),[['hair','authored',[1,3]],['body','authored',[2]]]);
  assert.equal(new Set(runtimeOptions.flatMap(n=>n.children)).size,3);
  assert.deepEqual(embeddedLayerRoots(nodes,[]),[]);
});

test('actual GLB export isolates authored materials without changing skin, clips or binary mesh data', async () => {
  const { writeChibiGLB }=await import('./rig.mjs');
  const part=(name,layer,bone)=>({name,skin:true,extras:{mf_layer:layer,mf_part:name},mesh:{
    verts:3,pos:[0,0,0,0.1,0,0,0,0.1,0],nrm:[0,0,1,0,0,1,0,0,1],
    uv:[0,0,0.1,0,0,0.1],col:new Array(9).fill(1),idx:[0,1,2],wj:[[[bone,1]],[[bone,1]],[[bone,1]]]
  }});
  const opts={skeleton:true,scale:1,clips:[{name:'Head test',tracks:[{bone:'head',path:'rotation',times:[0,1],values:[0,0,0,1,0,0.0871557,0,0.9961947]}]}]};
  const parts=[part('hair_front','hair','head'),part('face','body','head'),part('hair_rear','hair','head')];
  const read=b=>{const end=20+b.readUInt32LE(12);return [JSON.parse(b.toString('utf8',20,end)),b.subarray(end+8)];};
  const [old,oldBin]=read(writeChibiGLB(parts,opts)),[next,newBin]=read(writeChibiGLB(parts,{...opts,embeddedLayerOptions:true}));
  assert.deepEqual(newBin,oldBin);
  assert.deepEqual(next.skins,old.skins);
  assert.deepEqual(next.animations,old.animations);
  assert.deepEqual(next.nodes.slice(0,old.nodes.length),old.nodes);
  const g=next.scenes[0].nodes.map(i=>next.nodes[i]).find(n=>n.extras?.mf_layer==='hair');
  assert.equal(g.extras.mf_option,'authored');
  assert.deepEqual(g.children.map(i=>next.nodes[i].name),['hair_front','hair_rear']);
  const materialFor=n=>next.meshes[next.nodes.find(x=>x.name===n).mesh].primitives[0].material;
  const hair=materialFor('hair_front'),face=materialFor('face'),hairRear=materialFor('hair_rear');
  assert.equal(new Set([hair,face,hairRear]).size,3);
  next.materials[hair].pbrMetallicRoughness.baseColorFactor[0]=0.2;
  assert.equal(next.materials[face].pbrMetallicRoughness.baseColorFactor[0],1);
  assert.equal(next.materials[hairRear].pbrMetallicRoughness.baseColorFactor[0],1);
});
