/* Internal pilot: partition a reviewed static character surface. Inputs are bytes
   and server-owned review evidence, never a provider-supplied command or file path.
   This creates a preview copy, not new anatomy or a release verdict. */
import { createHash } from 'node:crypto';
import { writeGLB } from './edit-engine.mjs';
const digest = data => createHash('sha256').update(data).digest('hex');
const HEX = /^[a-f0-9]{64}$/;
const ORDER = ['front','left','right','back'];
const PROVIDERS = ['Claude','Gemini','OpenAI'];
const PART = {body:null, hair:'hair', mustache:'facial_hair', top:'top', bottom:'bottom', shoes:'shoes'};
const ATTR = {POSITION:3,NORMAL:3,TANGENT:4,TEXCOORD_0:2,TEXCOORD_1:2};
const LIMIT = 40*1024*1024;
const TRI_LIMIT = 320000;
const SEAM_LIMIT = 65536;
const seamPlans = new WeakMap();

// Capability is minted by the verified splitter, never taken from GLB extras or a request body.
export function reviewedSeamsFor(bytes, preview) {
  const record = seamPlans.get(preview);
  valid(record && Buffer.isBuffer(bytes) && bytes.length <= LIMIT &&
    digest(bytes) === record.sha256, 'seam capability does not match the exact split bytes');
  return record.groups;
}
const int = x=>Number.isSafeInteger(x)&&x>=0;
const valid = (ok, why)=>{if (!ok) throw new Error('Reviewed part split: '+why);};
const keys = (o, k)=>o && typeof o==='object' && !Array.isArray(o) && Object.keys(o).length===k.length && k.every(s=>Object.hasOwn(o,s));

function planFor(bytes, plan, verified) {
  valid(Buffer.isBuffer(bytes)&&bytes.length>=32&&bytes.length<=LIMIT,'invalid source size');
  valid(keys(plan,['version','sourceSha256','views','parts'])&&plan.version===1&&digest(bytes)===plan.sourceSha256,'source or schema mismatch');
  valid(Array.isArray(plan.views)&&plan.views.length>=2&&plan.views.length<=4&&plan.views[0]?.view==='front'&&
    plan.views.every((v,i)=>keys(v,['view','sha256'])&&HEX.test(v.sha256)&&ORDER.includes(v.view)&&(!i||ORDER.indexOf(v.view)>ORDER.indexOf(plan.views[i-1].view)))&&
    new Set(plan.views.map(v=>v.sha256)).size===plan.views.length,'expected distinct front and registered side/rear');
  valid(Array.isArray(plan.parts)&&plan.parts.length>=2&&plan.parts.length<=Object.keys(PART).length&&
    plan.parts[0]?.id==='body'&&plan.parts.every(p=>keys(p,['id','triangles','viewRefs'])&&Object.hasOwn(PART,p.id)&&
      Array.isArray(p.triangles)&&p.triangles.length>0&&p.triangles.length<=TRI_LIMIT&&
      p.triangles.every((x,i)=>int(x)&&(!i||p.triangles[i-1]<x))&&
      Array.isArray(p.viewRefs)&&p.viewRefs.length>=2&&p.viewRefs.length<=plan.views.length&&
      p.viewRefs.every((x,i)=>int(x)&&x<plan.views.length&&(!i||p.viewRefs[i-1]<x)))&&
    new Set(plan.parts.map(p=>p.id)).size===plan.parts.length&&
    plan.parts.reduce((n,p)=>n+p.triangles.length,0)<=TRI_LIMIT,'invalid reviewed memberships or missing view evidence');
  // Compact canonical document. The authenticated caller supplies the job snapshot
  // and results of its own review gate, never JSON taken from the planner's response.
  const canonical = {version:1,sourceSha256:plan.sourceSha256,
    views:plan.views.map(({view,sha256})=>({view,sha256})),
    parts:plan.parts.map(({id,triangles,viewRefs})=>({id,triangles,viewRefs}))};
  const sha256=reviewedSplitDigest(canonical);
  valid(verified?.sourceSha256===plan.sourceSha256&&Array.isArray(verified.views)&&
    JSON.stringify(canonical.views)===JSON.stringify(verified.views.map(v=>({view:v.view,sha256:v.sha256})))&&
    Array.isArray(verified.reviewers)&&verified.reviewers.length===PROVIDERS.length&&
    PROVIDERS.every(by=>verified.reviewers.some(r=>r?.by===by&&r.verdict==='accepted'&&r.planSha256===sha256)),
    'source views or exact-plan reviews were not verified');
  return sha256;
}

// Accept proposals for a review digest only; the worker validates them before writing.
export function reviewedSplitDigest(plan) {
  return digest(JSON.stringify({
    version:plan.version,sourceSha256:plan.sourceSha256,
    views:plan.views.map(({view,sha256})=>({view,sha256})),
    parts:plan.parts.map(({id,triangles,viewRefs})=>({id,triangles,viewRefs})),
  }));
}

function readStatic(b) {
  const n=b.readUInt32LE(12),start=28+n;
  valid(b.toString('ascii',0,4)==='glTF'&&b.readUInt32LE(4)===2&&b.readUInt32LE(8)===b.length&&
    n<=4*1024*1024&&n%4===0&&start<=b.length&&b.readUInt32LE(16)===0x4e4f534a&&
    b.readUInt32LE(20+n)===b.length-start&&b.readUInt32LE(24+n)===0x004e4942,'unsupported GLB container');
  const j=JSON.parse(b.toString('utf8',20,20+n));
  const count=b.length-start;
  valid(j.asset?.version==='2.0'&&j.buffers?.length===1&&j.buffers[0].uri===undefined&&int(j.buffers[0].byteLength)&&
    j.buffers[0].byteLength<=count&&count-j.buffers[0].byteLength<4&&
    !j.extensions&&!j.extensionsRequired?.length&&!j.extensionsUsed?.length&&
    !j.animations?.length&&!j.skins?.length&&j.scenes?.length===1&&(j.scene??0)===0&&
    j.nodes?.length===1&&JSON.stringify(j.scenes[0].nodes)==='[0]'&&
    j.meshes?.length===1&&j.meshes[0].primitives?.length===1&&!j.meshes[0].weights,
    'expected one uncompressed static source mesh and scene');
  const node=j.nodes[0], p=j.meshes[0].primitives[0], srcMat=j.materials?.[p.material];
  valid(node.mesh===0&&!Object.hasOwn(node,'skin')&&!node.children?.length&&
    !node.weights&&!node.camera&&!node.extensions&&Object.keys(node).every(k=>['mesh','name','matrix','translation','rotation','scale','extras','children'].includes(k))&&
    !p.targets&&!p.extensions&&(p.mode??4)===4&&p.attributes?.POSITION!==undefined&&int(p.indices)&&srcMat&&
    j.accessors?.length<=12&&j.bufferViews?.length<=64,'unsupported primitive or node encoding');
  const transform={};
  for(const [k,w] of [['matrix',16],['translation',3],['rotation',4],['scale',3]]) if(Object.hasOwn(node,k)) {
    valid(Array.isArray(node[k])&&node[k].length===w&&node[k].every(Number.isFinite),'invalid node transform');
    transform[k]=node[k];
  }
  valid(!transform.matrix||Object.keys(transform).length===1,'cannot mix matrix and TRS');
  const data=b.subarray(start,start+j.buffers[0].byteLength);
  const views=j.bufferViews.map(v=>{
    const at=v.byteOffset??0;
    valid(v.buffer===0&&int(at)&&int(v.byteLength)&&v.byteLength>0&&at+v.byteLength<=data.length&&!v.extensions,'invalid embedded view');
    return data.subarray(at,at+v.byteLength);
  });
  valid((j.images??[]).every(i=>i.uri===undefined&&int(i.bufferView)&&!!views[i.bufferView]),'external or missing image');
  const access=(i,type,componentTypes,w)=>{
    const a=j.accessors[i],v=j.bufferViews[a?.bufferView];
    valid(a&&v&&a.type===type&&componentTypes.includes(a.componentType)&&!a.sparse&&!a.normalized&&
      int(a.count)&&a.count>0&&a.count<=TRI_LIMIT*3&&int(a.byteOffset??0)&&!a.extensions,'unsupported accessor');
    const unit=a.componentType===5123?2:4, rowSize=unit*w, stride=v.byteStride??rowSize,off=a.byteOffset??0;
    valid(int(stride)&&stride>=rowSize&&stride<=252&&off%unit===0&&(v.byteOffset??0)%unit===0&&
      off+(a.count-1)*stride+rowSize<=v.byteLength,'invalid accessor bounds');
    const d=views[a.bufferView], row=k=>{const from=off+k*stride;return d.subarray(from,from+rowSize);};
    return {a,row,rowSize};
  };
  const attrs=Object.entries(p.attributes).map(([name,index])=>{
    valid(Object.hasOwn(ATTR,name)&&int(index),'unsupported vertex attribute '+name);
    return [name,access(index,'VEC'+ATTR[name],[5126],ATTR[name])];
  });
  const iv=access(p.indices,'SCALAR',[5123,5125],1);
  const vertexCount=attrs.find(([n])=>n==='POSITION')[1].a.count;
  valid(iv.a.count%3===0&&attrs.every(([,q])=>q.a.count===vertexCount)&&
    new Set([...Object.values(p.attributes),p.indices]).size===attrs.length+1,'inconsistent or shared accessors');
  return {j,srcMat,views,transform,attrs,iv,vertexCount};
}

export function splitReviewedStatic(source, plan, trustedReview) {
  const planSha256=planFor(source,plan,trustedReview);
  const {j,srcMat,views,transform,attrs,iv,vertexCount}=readStatic(source);
  const count=iv.a.count/3, seen=new Uint8Array(count);
  valid(plan.parts.reduce((n,p)=>n+p.triangles.length,0)===count,'membership is not a complete partition');
  for (const p of plan.parts) for (const i of p.triangles) {
    valid(i<count&&!seen[i],'overlapping or out-of-range triangle');seen[i]=1;
  }
  j.nodes=[{name:'Reviewed part preview',...transform,children:[]}]; j.scenes[0].nodes=[0];
  j.meshes=[];j.accessors=[];j.materials=[];
  const append=(b,type,componentType,n,target,range={})=>{
    const bufferView=j.bufferViews.length,index=j.accessors.length;
    j.bufferViews.push({buffer:0,byteLength:b.length,target});views.push(b);
    j.accessors.push({bufferView,type,componentType,count:n,...range});return index;
  };
  const summary=[], localMaps=[], ownership=new Uint8Array(vertexCount), shared=new Uint8Array(vertexCount);
  for(const [partIndex,p] of plan.parts.entries()) {
    const verts=new Map(), map=[], indices=Buffer.alloc(p.triangles.length*12);
    let out=0;
    for(const f of p.triangles) for(let k=0;k<3;k++) {
      const row=iv.row(f*3+k), i=iv.a.componentType===5123?row.readUInt16LE():row.readUInt32LE();
      valid(i<vertexCount,'triangle references missing vertex');
      if(!verts.has(i)){
        verts.set(i,map.length);map.push(i);
        if(ownership[i] && ownership[i]!==partIndex+1) shared[i]=1;
        if(!ownership[i])ownership[i]=partIndex+1;
      }
      indices.writeUInt32LE(verts.get(i),out);out+=4;
    }
    const attributes={};
    for(const [name,q] of attrs){
      const payload=Buffer.alloc(map.length*q.rowSize),min=Array(3).fill(Infinity),max=Array(3).fill(-Infinity);
      for(const [to,from] of map.entries()){
        const raw=q.row(from);
        for(let k=0;k<ATTR[name];k++){
          const value=raw.readFloatLE(k*4);
          valid(Number.isFinite(value),'nonfinite vertex attribute');
          if(name==='POSITION'){min[k]=Math.min(min[k],value);max[k]=Math.max(max[k],value);}
        }
        raw.copy(payload,to*q.rowSize);
      }
      attributes[name]=append(payload,q.a.type,5126,map.length,34962,name==='POSITION'?{min,max}:{});
    }
    const material=j.materials.push({...structuredClone(srcMat),name:p.id+' material'})-1;
    const index=append(indices,'SCALAR',5125,indices.length/4,34963);
    const mesh=j.meshes.push({name:p.id,primitives:[{attributes,indices:index,material,mode:4}]})-1;
    const layer=PART[p.id];
    const meta={mf_part:p.id,...(layer?{mf_layer:layer,mf_option:p.id,mf_label:p.id,mf_default:true,mf_keep:true}:{})};
    j.nodes[0].children.push(j.nodes.push({name:p.id,mesh,extras:meta})-1);
    localMaps.push(map);
    summary.push({id:p.id,triangles:p.triangles.length,vertices:map.length});
  }
  const bytes=writeGLB({json:j,parts:[],views,extBuffers:[]});
  valid(bytes.length<=LIMIT,'output exceeds preview byte cap');
  const sharedSourceVertices=shared.reduce((n,x)=>n+x,0);
  const sha256=digest(bytes), bySource=new Map();
  let members=0;
  for(const [part,map] of localMaps.entries()) for(const [local,source] of map.entries()) {
    if(!shared[source])continue;
    valid(++members<=SEAM_LIMIT,'too many joined boundary copies for the rig pilot');
    if(!bySource.has(source))bySource.set(source,[]);
    bySource.get(source).push(Object.freeze({node:part+1,local}));
  }
  const preview={bytes,sha256,planSha256,parts:summary,state:'preview',sharedSourceVertices,
    rigging:sharedSourceVertices?'requires_shared_seam_weights':'not_verified'};
  seamPlans.set(preview,{sha256,groups:Object.freeze([...bySource.values()].map(Object.freeze))});
  return preview;
}
