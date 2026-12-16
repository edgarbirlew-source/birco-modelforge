import test from 'node:test';
import assert from 'node:assert/strict';
import {readGLB,writeGLB,sha} from './edit-engine.mjs';
import {browPlanDigest,previewReviewedBrow} from './reviewed-brow.mjs';
const encode=(values,type)=>Buffer.from(type===5123?Uint16Array.from(values).buffer:type===5121?
  Uint8Array.from(values).buffer:Float32Array.from(values).buffer);

function fixture({offHead=false,disconnected=false}={}){
  const views=[],accessors=[],bufferViews=[];
  const add=(data,componentType,type,count)=>{
    const b=encode(data,componentType),bufferView=views.length;
    views.push(b);bufferViews.push({buffer:0,byteLength:b.length});
    return accessors.push({bufferView,componentType,type,count})-1;
  };
  const p=(xyz,indices,bad)=>{const count=xyz.length/3;return {
    attributes:{POSITION:add(xyz,5126,'VEC3',count),
      JOINTS_0:add(Array.from({length:count*4},(_,i)=>i===0&&bad?0:1),5121,'VEC4',count),
      WEIGHTS_0:add(Array.from({length:count*4},(_,i)=>i%4?0:1),5126,'VEC4',count)},
    indices:add(indices,5123,'SCALAR',indices.length),material:0};};
  const a=p([.04,1.5,.1,.10,1.51,.1,.04,1.52,.1,.10,1.53,.1,
    ...(disconnected?[.05,1.51,.1,.06,1.51,.1,.06,1.52,.1]:[])],
    [0,1,2,1,3,2,...(disconnected?[4,5,6]:[])],offHead);
  const b=p([-.08,0,0,.08,0,0,0,1.6,0],[0,1,2],false);
  const nodes=[{name:'browLeft',mesh:0,skin:0,extras:{mf_part:'brow_left'}},{name:'face',mesh:1,skin:0},
    {name:'hips',children:[3]},{name:'head',translation:[0,1.5,0]}];
  const t=add([0,1],5126,'SCALAR',2);accessors[t].min=[0];accessors[t].max=[1];
  const r=add([0,0,0,1,0,0,.1,Math.sqrt(.99)],5126,'VEC4',2);
  const j={asset:{version:'2.0'},scene:0,scenes:[{nodes:[0,1,2]}],nodes,
    skins:[{joints:[2,3],skeleton:2}],animations:[{name:'Idle',samplers:[{input:t,output:r}],channels:[{sampler:0,target:{node:3,path:'rotation'}}]}],
    meshes:[{primitives:[a]},{primitives:[b]}],materials:[{name:'neutral'}],bufferViews,accessors};
  return writeGLB({json:j,parts:[],views,extBuffers:[]});
}
function planFor(source){
  return {version:1,sourceSha256:sha(source),node:0,anchors:[0,1],views:[{view:'front',sha256:'1'.repeat(64)},{view:'side',sha256:'2'.repeat(64)}]};
}
function trust(p){return {sourceSha256:p.sourceSha256,views:structuredClone(p.views),
  reviewers:['Claude','Gemini','OpenAI'].map(by=>({by,verdict:'accepted',planSha256:browPlanDigest(p)}))};}
export async function browFixture(){
  const source=fixture(),plan=planFor(source);
  return {source,preview:await previewReviewedBrow(source,plan,trust(plan))};
}
test('reviewed left brow receives a real upward target; neutral, face, skin and clip stay intact',async()=>{
  const {source,preview}=await browFixture(), a=await readGLB(source), b=await readGLB(preview.bytes);
  assert.equal(preview.state,'preview');assert.equal(preview.sha256,sha(preview.bytes));assert(preview.delta>.009&&preview.delta<.010);
  for(const key of ['skins','nodes','scenes','animations','materials'])assert.deepEqual(a.json[key],b.json[key]);
  assert.deepEqual(a.json.meshes[1],b.json.meshes[1]);
  assert.deepEqual(b.json.meshes[0].weights,[0]);
  assert.deepEqual(b.json.meshes[0].extras.targetNames,['browOuterUpLeft']);
  assert.deepEqual(b.views.slice(0,a.views.length),a.views);
  const m=b.json.accessors[b.json.meshes[0].primitives[0].targets[0].POSITION],d=b.views[m.bufferView];
  for(let i=0;i<m.count;i++)assert.deepEqual([0,4,8].map(k=>d.readFloatLE(i*12+k)),[0,preview.delta,0]);
});
test('rejects stale receipts, changed bytes, unregistered views and incorrect node roles',async()=>{
  const source=fixture(), p=planFor(source), good=trust(p);
  await assert.rejects(previewReviewedBrow(source,p,{...good,reviewers:good.reviewers.slice(1)}),/reviews/);
  await assert.rejects(previewReviewedBrow(source,{...p,anchors:[1,0]},good),/reviews/);
  const amended=Buffer.from(source);amended[amended.length-1]^=1;
  await assert.rejects(previewReviewedBrow(amended,p,good),/source/);
  const x={...p,node:1};await assert.rejects(previewReviewedBrow(source,x,trust(x)),/isolated/);
});
test('rejects detached surface islands and weights from below the head',async()=>{
  for(const [mode,msg] of [['disconnected',/connected/],['offHead',/non-head/]]){
    const source=fixture({[mode]:true}),p=planFor(source);
    await assert.rejects(previewReviewedBrow(source,p,trust(p)),msg);
  }
});
