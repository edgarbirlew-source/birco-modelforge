import test from 'node:test';
import assert from 'node:assert/strict';
import {readGLB,writeGLB,sha} from './edit-engine.mjs';
import {splitReviewedStatic,reviewedSplitDigest} from './reviewed-part-split.mjs';

export function fixture() {
  const xyz=[], normals=[], uv=[], ix=[], parts=[];
  function box(x,y,z,sx,sy,sz) {
    const a=xyz.length/3;
    for(const [i,[u,v,w]] of [[-1,-1,-1],[1,-1,-1],[-1,1,-1],[1,1,-1],[-1,-1,1],[1,-1,1],[-1,1,1],[1,1,1]].entries()){
      xyz.push(x+u*sx,y+v*sy,z+w*sz);normals.push(0,0,1);uv.push(i%2,(i>>1)%2);
    }
    ix.push(...[0,1,2,2,1,3,4,6,5,5,6,7,0,4,1,1,4,5,2,3,6,3,7,6,0,2,4,2,6,4,1,5,3,3,5,7].map(i=>a+i));
  }
  function part(id,f){const lo=ix.length/3;f();parts.push({id,triangles:Array.from({length:ix.length/3-lo},(_,i)=>lo+i),viewRefs:[0,1]});}
  part('body',()=>{box(0,.92,0,.21,.27,.12);box(0,1.5,0,.13,.17,.12);box(0,1.25,0,.07,.1,.06);
    for(const s of [-1,1]){box(s*.1,.35,0,.09,.35,.08);box(s*.1,.065,.05,.085,.06,.13);box(s*.31,1.03,0,.13,.065,.06);box(s*.45,.99,0,.09,.065,.06);}});
  part('hair',()=>box(0,1.67,0,.14,.075,.12));
  part('top',()=>box(0,1.01,0,.216,.18,.124));
  const views=[Buffer.from(Float32Array.from(xyz).buffer),Buffer.from(Float32Array.from(normals).buffer),Buffer.from(Float32Array.from(uv).buffer),Buffer.from(Uint16Array.from(ix).buffer)];
  const accessors=[['VEC3',xyz.length/3,5126],['VEC3',normals.length/3,5126],['VEC2',uv.length/2,5126],['SCALAR',ix.length,5123]].map(([type,count,componentType],bufferView)=>({type,count,componentType,bufferView}));
  const json={asset:{version:'2.0'},scene:0,scenes:[{nodes:[0]}],nodes:[{mesh:0,translation:[.25,0,-.2]}],
    meshes:[{primitives:[{attributes:{POSITION:0,NORMAL:1,TEXCOORD_0:2},indices:3,material:0}]}],
    materials:[{pbrMetallicRoughness:{baseColorFactor:[.5,.4,.3,1]}}],
    accessors,bufferViews:views.map(v=>({buffer:0,byteLength:v.length}))};
  const source=writeGLB({json,parts:[],views,extBuffers:[]});
  const plan={version:1,sourceSha256:sha(source),views:[{view:'front',sha256:'1'.repeat(64)},{view:'left',sha256:'2'.repeat(64)}],parts};
  return {source,plan,xyz,normals,uv,ix};
}
export function trust(plan) {
  return {sourceSha256:plan.sourceSha256,views:structuredClone(plan.views),
    reviewers:['Claude','Gemini','OpenAI'].map(by=>({by,verdict:'accepted',planSha256:reviewedSplitDigest(plan)}))};
}
test('reviewed disjoint partition keeps every source triangle, normal, UV and transform',async()=>{
  const {source,plan,xyz,normals,uv,ix}=fixture();
  const p=splitReviewedStatic(source,plan,trust(plan));assert.equal(p.state,'preview'); assert.equal(p.sha256,sha(p.bytes));
  const d=await readGLB(p.bytes);assert.deepEqual(d.json.nodes[0].translation,[.25,0,-.2]);
  assert.equal(d.parts.length,3);assert.equal(sha(source),plan.sourceSha256);
  assert.equal(new Set(d.parts.map(z=>z.prims[0].material)).size,3);
  assert.equal(new Set(d.parts.map(z=>z.prims[0].p.attributes.POSITION)).size,3);
  const read=(v,i,w)=>Array.from({length:w},(_,k)=>v.readFloatLE((i*w+k)*4));
  for(const [pi,x] of d.parts.entries()){
    const prim=x.prims[0],attrs=Object.entries(prim.p.attributes);
    assert.equal(prim.idx.length,plan.parts[pi].triangles.length*3);
    assert.equal(new Set(prim.idx).size,prim.pos.length/3);
    for(const [local,f] of plan.parts[pi].triangles.entries())for(let k=0;k<3;k++){
      const a=prim.idx[local*3+k], orig=ix[f*3+k];
      for(const [index,[name,id]] of attrs.entries()){
        const [arr,w]=({POSITION:[xyz,3],NORMAL:[normals,3],TEXCOORD_0:[uv,2]})[name];
        const acc=d.json.accessors[id], raw=d.views[acc.bufferView];
        assert.deepEqual(read(raw,a,w),arr.slice(orig*w,orig*w+w).map(Math.fround),index+':'+name);
      }
    }
  }
  assert.equal(d.json.nodes.find(n=>n.name==='hair').extras.mf_layer,'hair');
});
test('rejects stale reviews, non-covering or overlapping memberships and unsupported geometry',()=>{
  const {source,plan}=fixture(); const good=trust(plan);
  assert.throws(()=>splitReviewedStatic(source,plan,{...good,views:[...good.views].reverse()}),/exact-plan/);
  assert.throws(()=>splitReviewedStatic(source,plan,{...good,reviewers:good.reviewers.slice(1)}),/exact-plan/);
  const dup=structuredClone(plan);dup.parts[1].triangles[0]=0;
  assert.throws(()=>splitReviewedStatic(source,dup,good),/exact-plan/);
  assert.throws(()=>splitReviewedStatic(source,dup,trust(dup)),/overlapping/);
  const hole=structuredClone(plan);hole.parts[1].triangles.pop();
  assert.throws(()=>splitReviewedStatic(source,hole,trust(hole)),/complete partition/);
  const amended=Buffer.from(source);amended[amended.length-5]^=1;
  assert.throws(()=>splitReviewedStatic(amended,plan,good),/source or schema mismatch/);
});

test('correctly reviewed bytes are still refused when already skinned or morphable',async()=>{
  for(const mode of ['skin','morph']){
    const {source,plan}=fixture(),doc=await readGLB(source);
    if(mode==='skin')doc.json.nodes[0].skin=0;else doc.json.meshes[0].primitives[0].targets=[{POSITION:0}];
    const revised=writeGLB(doc),changed={...plan,sourceSha256:sha(revised)};
    assert.throws(()=>splitReviewedStatic(revised,changed,trust(changed)),/unsupported primitive or node/);
  }
});

test('boundaries joined in the source are flagged before any body rig can use the split',()=>{
  const {source,plan}=fixture();
  const corner=[0,1,6,7];
  plan.parts[0].triangles=plan.parts[0].triangles.filter(t=>!corner.includes(t));
  plan.parts[2].triangles=corner.concat(plan.parts[2].triangles);
  const out=splitReviewedStatic(source,plan,trust(plan));
  assert.equal(out.sharedSourceVertices,6);
  assert.equal(out.rigging,'requires_shared_seam_weights');
  assert.equal(out.state,'preview');
});

test('trusted split synchronizes only duplicate source-index rows, not touching independent parts',async()=>{
  const {rigModel}=await import('./rig.mjs');
  const {source,plan}=fixture(), corner=[0,1,6,7];
  plan.parts[0].triangles=plan.parts[0].triangles.filter(t=>!corner.includes(t));
  plan.parts[2].triangles=corner.concat(plan.parts[2].triangles);
  const raw=await readGLB(source), pos=raw.views[0];
  // A hair vertex shares an exact XYZ with a torso vertex, but is a different
  // source vertex. Do not weld by spatial proximity between parts.
  pos.copy(pos,88*12,0,12);
  const input=writeGLB(raw);plan.sourceSha256=sha(input);
  const preview=splitReviewedStatic(input,plan,trust(plan));
  const {reviewedSeamsFor}=await import('./reviewed-part-split.mjs');
  const seams=reviewedSeamsFor(preview.bytes,preview);
  assert.equal(seams.length,6);
  assert(seams.every(g=>g.length===2&&g[0].node===1&&g[1].node===3));
  const opts={kind:'character',as:'humanoid',extended:true};
  const plain=await rigModel(preview.bytes,opts);
  const fixed=await rigModel(preview.bytes,{...opts,reviewedSplit:preview});
  assert(plain.changed&&fixed.changed);
  const a=await readGLB(plain.bytes), b=await readGLB(fixed.bytes);
  const rows=(d,name,attr)=>{
    const part=d.parts.find(x=>x.skinned&&x.name===name), access=d.json.accessors[part.prims[0].p.attributes[attr]];
    const bin=d.views[access.bufferView], n=bin.length/access.count;
    return Array.from({length:access.count},(_,i)=>bin.subarray(i*n,(i+1)*n));
  };
  const targets=new Set(seams.map(g=>g[1].local));
  let altered=0;
  for(const attr of ['JOINTS_0','WEIGHTS_0']){
    const body=rows(b,'body',attr),top=rows(b,'top',attr),oldTop=rows(a,'top',attr);
    for(const [x,y] of seams)assert.deepEqual(top[y.local],body[x.local]);
    for(const [i,row] of top.entries())if(!row.equals(oldTop[i])){assert(targets.has(i));altered++;}
    for(const part of ['body','hair'])assert.deepEqual(rows(b,part,attr),rows(a,part,attr));
  }
  for(const part of ['body','hair','top'])for(const attr of ['POSITION','NORMAL','TEXCOORD_0'])
    assert.deepEqual(rows(b,part,attr),rows(a,part,attr));
  assert(altered>0);
  assert.deepEqual(b.json.materials,a.json.materials);
  assert.equal(b.json.skins[0].joints.length,17);
  assert.deepEqual(fixed.clips,plain.clips);
  assert.equal(sha(input),plan.sourceSha256);
  const alteredBytes=Buffer.from(preview.bytes);alteredBytes[20]^=1;
  await assert.rejects(rigModel(alteredBytes,{...opts,reviewedSplit:preview}),/exact split bytes/);
  await assert.rejects(rigModel(preview.bytes,{...opts,reviewedSplit:{...preview}}),/exact split bytes/);
});
