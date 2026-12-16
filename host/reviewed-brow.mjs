/* Internal preview only. Accepts server-verified, exact-source review receipts,
   not raw planner responses. Does not discover anatomy, edit originals, or promote. */
import {writeGLB,sha,EditError} from './edit-engine.mjs';
const HEX=/^[a-f0-9]{64}$/;
const MAX=40*1024*1024, NAME='browOuterUpLeft';
const require=(ok,why)=>{if(!ok)throw new EditError('Reviewed brow: '+why);};
const ordinal=x=>Number.isSafeInteger(x)&&x>=0;
const schema=(o,keys)=>o&&Object.getPrototypeOf(o)===Object.prototype&&
  Object.keys(o).length===keys.length&&keys.every(x=>Object.hasOwn(o,x));
export function browPlanDigest(p){
  return sha(Buffer.from(JSON.stringify([p.version,p.sourceSha256,p.node,p.anchors,p.views.map(v=>[v.view,v.sha256])])));
}

export async function previewReviewedBrow(input, plan, verified){
  require(Buffer.isBuffer(input)&&input.length>=32&&input.length<=MAX,'invalid source');
  const sourceSha256=sha(input);
  require(schema(plan,['version','sourceSha256','node','anchors','views'])&&plan.version===1&&
    sourceSha256===plan.sourceSha256&&ordinal(plan.node)&&Array.isArray(plan.anchors)&&
    plan.anchors.length===2&&plan.anchors.every(ordinal)&&plan.anchors[0]!==plan.anchors[1]&&
    Array.isArray(plan.views)&&plan.views.length===2&&plan.views.every((v,i)=>
      schema(v,['view','sha256'])&&v.view===['front','side'][i]&&typeof v.sha256==='string'&&HEX.test(v.sha256))&&
    plan.views[0].sha256!==plan.views[1].sha256,'source or reviewed landmarks mismatch');
  const planSha256=browPlanDigest(plan);
  require(verified?.sourceSha256===sourceSha256&&Array.isArray(verified.views)&&verified.views.length===2&&
    plan.views.every((v,i)=>verified.views[i]?.view===v.view&&verified.views[i]?.sha256===v.sha256)&&
    Array.isArray(verified.reviewers)&&verified.reviewers.length===3&&
    ['Claude','Gemini','OpenAI'].every(by=>verified.reviewers.some(r=>r?.by===by&&
      r.verdict==='accepted'&&r.planSha256===planSha256)), 'exact source views and plan reviews are required');
  const jsonBytes=input.readUInt32LE(12),start=28+jsonBytes;
  require(input.toString('ascii',0,4)==='glTF'&&input.readUInt32LE(4)===2&&input.readUInt32LE(8)===input.length&&
    jsonBytes%4===0&&jsonBytes<=2*1024*1024&&start<=input.length&&input.toString('ascii',16,20)==='JSON'&&
    input.readUInt32LE(start-8)===input.length-start&&input.readUInt32LE(start-4)===0x004e4942,'unsupported GLB');
  const raw=JSON.parse(input.toString('utf8',20,20+jsonBytes));
  require(raw.buffers?.length===1&&!raw.buffers[0].uri&&ordinal(raw.buffers[0].byteLength)&&
    raw.buffers[0].byteLength===input.length-start&&!raw.extensions&&!raw.extensionsUsed?.length&&
    !raw.extensionsRequired?.length&&raw.scenes?.length===1&&(raw.scene??0)===0&&
    raw.nodes?.length<=256&&raw.meshes?.length<=128&&raw.accessors?.length<=2048&&raw.bufferViews?.length<=2048&&
    raw.images?.every(i=>!i.uri&&ordinal(i.bufferView))!==false&&raw.bufferViews.every(v=>
      v.buffer===0&&!v.extensions&&ordinal(v.byteOffset??0)&&ordinal(v.byteLength)&&
      (v.byteOffset??0)+v.byteLength<=raw.buffers[0].byteLength)&&
    raw.accessors.every(a=>!a.sparse&&ordinal(a.count)&&a.count<=960000),
    'unsupported compressed, sparse or external layout');
  const n=raw.nodes[plan.node], m=raw.meshes[n?.mesh], p=m?.primitives?.[0], skin=raw.skins?.[n?.skin];
  const hp=skin?.joints?.map(i=>raw.nodes[i]?.name).reduce((a,k,i)=>k==='head'?a.concat(i):a,[])??[];
  require(n?.extras?.mf_part==='brow_left'&&raw.scenes[0].nodes.includes(plan.node)&&
    !raw.nodes.some(x=>x.children?.includes(plan.node))&&
    ['matrix','translation','rotation','scale','weights'].every(k=>!Object.hasOwn(n,k))&&
    raw.nodes.filter(x=>x.mesh===n.mesh).length===1&&hp.length===1&&m.primitives.length===1&&
    !m.weights&&!m.extras?.targetNames&&!p.targets&&!p.extensions&&(p.mode??4)===4&&
    Object.keys(p.attributes).every(k=>!/^JOINTS_|^WEIGHTS_/.test(k)||['JOINTS_0','WEIGHTS_0'].includes(k))&&
    !(raw.animations??[]).some(a=>a.channels?.some(c=>c.target?.node===plan.node)),
    'needs one isolated aligned left brow, weighted to the head and with no existing brow animation');
  const access=(index,type,types,width,limit)=>{
    const a=raw.accessors[index],v=raw.bufferViews[a?.bufferView];const step=a?.componentType===5121?1:a?.componentType===5123?2:4;
    const size=step*width,stride=v?.byteStride??size,off=a?.byteOffset??0;
    require(a&&v&&a.type===type&&types.includes(a.componentType)&&!a.normalized&&!a.extensions&&
      a.count>0&&a.count<=limit&&ordinal(off)&&ordinal(stride)&&stride>=size&&stride<=252&&
      off+(a.count-1)*stride+size<=v.byteLength,'invalid brow accessor');
    const get=({5121:'readUInt8',5123:'readUInt16LE',5125:'readUInt32LE',5126:'readFloatLE'})[a.componentType];
    return {count:a.count,get:(i,k=0)=>input[get](start+(v.byteOffset??0)+off+i*stride+k*step)};
  };
  const pos=access(p.attributes.POSITION,'VEC3',[5126],3,2048);
  const joints=access(p.attributes.JOINTS_0,'VEC4',[5121,5123],4,2048);
  const weights=access(p.attributes.WEIGHTS_0,'VEC4',[5126],4,2048);
  const ix=access(p.indices,'SCALAR',[5123,5125],1,12288);
  require(pos.count>=3&&pos.count===joints.count&&pos.count===weights.count&&
    plan.anchors.every(i=>i<pos.count)&&ix.count%3===0,'mismatched topology');
  const seen=Array.from({length:pos.count},()=>[]),faces=new Set(),edges=new Map();
  for(let i=0;i<ix.count;i+=3){
    const tri=[ix.get(i),ix.get(i+1),ix.get(i+2)], key=tri.slice().sort((a,b)=>a-b).join(',');
    require(tri.every(i=>i<pos.count)&&new Set(tri).size===3&&!faces.has(key),'invalid or duplicate triangle');
    faces.add(key);
    const [a,b,c]=tri.map(j=>[0,1,2].map(k=>pos.get(j,k)));
    const u=b.map((x,k)=>x-a[k]),v=c.map((x,k)=>x-a[k]);
    require(Math.hypot(...u.map((_,k)=>u[(k+1)%3]*v[(k+2)%3]-u[(k+2)%3]*v[(k+1)%3]))>1e-12,'zero-area brow triangle');
    for(let j=0;j<3;j++){
      const a=tri[j],b=tri[(j+1)%3],e=Math.min(a,b)+','+Math.max(a,b);
      seen[a].push(b);seen[b].push(a);edges.set(e,(edges.get(e)??0)+1);
      require(edges.get(e)<=2,'non-manifold brow edge');
    }
  }
  const reached=new Set([0]),stack=[0];while(stack.length)for(const i of seen[stack.pop()])if(!reached.has(i)){reached.add(i);stack.push(i);}
  require(reached.size===pos.count,'brow surface is not one connected component');
  const width=Math.abs(pos.get(plan.anchors[1])-pos.get(plan.anchors[0]));
  let min=Infinity,max=-Infinity,minY=Infinity,maxY=-Infinity;
  for(let i=0;i<pos.count;i++){
    const [x,y,z]=[0,1,2].map(k=>pos.get(i,k));
    require([x,y,z].every(Number.isFinite),'nonfinite position');
    min=Math.min(min,x);max=Math.max(max,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y);
    let sum=0;for(let j=0;j<4;j++){
      const w=weights.get(i,j),slot=joints.get(i,j);
      require(Number.isFinite(w)&&w>=0&&w<=1&&slot<skin.joints.length&&
        (w===0||slot===hp[0]),'non-head skin influence');
      sum+=w;
    }
    require(Math.abs(sum-1)<1e-6,'unnormalized skin weights');
  }
  require(width>=1e-4&&width>=.65*(max-min)&&maxY-minY<=.9*width,'landmarks do not span a brow-shaped component');
  const delta=Math.fround(width*.16), d=Buffer.alloc(pos.count*12);
  for(let i=0;i<pos.count;i++) d.writeFloatLE(delta,i*12+4);
  const j=raw,mesh=m,prim=p;
  const doc={json:j,parts:[],extBuffers:[],views:j.bufferViews.map(v=>input.subarray(start+(v.byteOffset??0),start+(v.byteOffset??0)+v.byteLength))};
  const bufferView=j.bufferViews.length, accessor=j.accessors.length;
  j.bufferViews.push({buffer:0,byteLength:d.length,target:34962});doc.views.push(d);
  j.accessors.push({bufferView,type:'VEC3',componentType:5126,count:pos.count,min:[0,delta,0],max:[0,delta,0]});
  mesh.extras={...mesh.extras,targetNames:[NAME]};mesh.weights=[0];prim.targets=[{POSITION:accessor}];
  const bytes=writeGLB(doc);
  require(bytes.length<=MAX,'preview exceeds size limit');
  return {state:'preview',bytes,sha256:sha(bytes),planSha256,control:NAME,delta};
}
