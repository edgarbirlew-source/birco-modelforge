/* One deliberately bounded no-cost operation: cap a small, isolated open seam.
   Vertex positions, skin, UVs, animations, source files and library pointers are never rewritten. */
import { MeshoptDecoder } from './public/vendor/three/addons/libs/meshopt_decoder.module.js';
const sizes = {5120:1,5121:1,5122:2,5123:2,5125:4,5126:4};
const types = {SCALAR:1,VEC2:2,VEC3:3,VEC4:4};
const units = {5120:127,5121:255,5122:32767,5123:65535};
const MAX_BYTES=24*1024*1024;
const MAX_VERTICES=95000;
const fail=s=>{throw new Error(s);};
const norm=v=>Math.hypot(...v);
const cross2=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const dist2=(a,b)=>a.reduce((s,x,i)=>s+(x-b[i])**2,0);
function unpack(src){
 if(src.length>MAX_BYTES||src.length<40||src.toString('ascii',0,4)!=='glTF'||src.readUInt32LE(4)!==2||src.readUInt32LE(8)!==src.length)
  fail('This repair supports GLB 2 files up to 24 MB.');
 const n=src.readUInt32LE(12);
 if(n+28>src.length||src.toString('ascii',16,20)!=='JSON'||src.toString('ascii',n+24,n+28)!=='BIN\0')fail('Invalid GLB data.');
 const j=JSON.parse(src.toString('utf8',20,20+n));
 return {j,bin:src.subarray(28+n)};
}
async function readAccessor(j,bin,num,want){
 const a=j.accessors[num], v=j.bufferViews[a?.bufferView], dims=types[a?.type], sz=sizes[a?.componentType];
 if(!a||!v||a.sparse||dims!==want||!sz||!(a.count>0&&a.count<=MAX_VERTICES*6))fail('This mesh uses an unsupported attribute layout.');
 const x=v.extensions?.EXT_meshopt_compression;
 let data,stride=v.byteStride||dims*sz;
 if(x){
  if(x.buffer!==0||x.count*x.byteStride>MAX_BYTES)fail('This mesh uses an unsupported compressed layout.');
  const start=x.byteOffset||0, end=start+x.byteLength;
  if(end>bin.length)fail('Compressed mesh data is incomplete.');
  data=Buffer.alloc(x.count*x.byteStride);
  await MeshoptDecoder.ready;
  MeshoptDecoder.decodeGltfBuffer(data,x.count,x.byteStride,bin.subarray(start,end),x.mode,x.filter||'NONE');
  // Indexed triangle blocks declare their stride in the extension, not byteStride in the view.
  if(!v.byteStride&&dims===1)stride=x.byteStride;
 }else{
  if(v.buffer!==0)fail('The source mesh is not embedded.');
  data=bin.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength);
 }
 const offset=a.byteOffset||0;
 if(offset+stride*(a.count-1)+dims*sz>data.length)fail('Mesh attribute is truncated.');
 const get={5120:'readInt8',5121:'readUInt8',5122:'readInt16LE',5123:'readUInt16LE',5125:'readUInt32LE',5126:'readFloatLE'}[a.componentType];
 const fac=a.normalized?units[a.componentType]||1:1;
 return Array.from({length:a.count},(_,i)=>dims===1?data[get](offset+i*stride):Array.from({length:dims},(_,c)=>data[get](offset+i*stride+c*sz)/fac));
}
function caps(loop, u) {
 const n=loop.length, v=loop.map(x=>u[x]), xyz=[0,0,0];
 // Newell normal weights the entire boundary; choose its least distorted cardinal projection.
 for(let i=0;i<n;i++){
  const a=v[i],b=v[(i+1)%n];
  xyz[0]+=(a[1]-b[1])*(a[2]+b[2]);xyz[1]+=(a[2]-b[2])*(a[0]+b[0]);xyz[2]+=(a[0]-b[0])*(a[1]+b[1]);
 }
 if(norm(xyz)<1e-10)fail('The seam does not define a usable surface.');
 const k=xyz.map(Math.abs).indexOf(Math.max(...xyz.map(Math.abs)));
 const Q=v.map(a=>a.filter((_,i)=>i!==k));
 const sign=Math.sign(Q.reduce((z,a,i)=>{const b=Q[(i+1)%n];return z+a[0]*b[1]-a[1]*b[0];},0));
 if(!sign)fail('The seam folds over itself.');
 const poly=Q.map((_,i)=>i),tri=[];
 const tol=1e-11;
 while(poly.length>3) {
  let best=null;
  for(let i=0;i<poly.length;i++){
   const a=poly[(i+poly.length-1)%poly.length],b=poly[i],c=poly[(i+1)%poly.length];
   const [A,B,C]=[Q[a],Q[b],Q[c]],area=cross2(A,B,C)*sign;
   if(area<=tol||poly.some(t=>t!==a&&t!==b&&t!==c&&Math.min(cross2(A,B,Q[t])*sign,cross2(B,C,Q[t])*sign,cross2(C,A,Q[t])*sign)>=-tol))continue;
   const q=area/(dist2(v[a],v[b])+dist2(v[b],v[c])+dist2(v[c],v[a]));
   if(!best||q>best.q)best={i,a,b,c,q};
  }
  if(!best)fail('The seam folds over itself; no preview was created.');
  tri.push([loop[best.a],loop[best.b],loop[best.c]]);
  poly.splice(best.i,1);
 }
 tri.push(poly.map(i=>loop[i]));
 return tri;
}
export async function repairSingleSeam(source){
 const {j,bin}=unpack(source);
 if(j.meshes?.length!==1||j.meshes[0].primitives?.length!==1)fail('Close seam currently needs one connected surface. This model needs a more targeted repair.');
 const P=j.meshes[0].primitives[0];
 if((P.mode??4)!==4||P.indices==null||P.attributes?.POSITION==null)fail('This repair needs an indexed triangle surface.');
 const pos=await readAccessor(j,bin,P.attributes.POSITION,3),ix=await readAccessor(j,bin,P.indices,1);
 if(pos.length>MAX_VERTICES||ix.length<9||ix.length%3||ix.some(i=>i<0||i>=pos.length))fail('The indexed mesh is too large or invalid.');
 const u=[],ids=new Map(),map=pos.map(q=>{if(!q.every(Number.isFinite))fail('Invalid vertex position.'); const k=q.join(',');if(!ids.has(k)){ids.set(k,u.length);u.push(q);}return ids.get(k);});
 const edges=new Map();
 const add=(a,b)=>{
  if(a===b)return;
  const x=map[a],y=map[b]; if(x===y)return;
  const key=x<y?x+':'+y:y+':'+x,e=edges.get(key);
  if(e){e.count++;if(e.x===x)e.same++;}else edges.set(key,{x,y,a,b,count:1,same:0});
 };
 for(let i=0;i<ix.length;i+=3){add(ix[i],ix[i+1]);add(ix[i+1],ix[i+2]);add(ix[i+2],ix[i]);}
 if([...edges.values()].some(e=>e.count>2))fail('The mesh has overlapping edges. Select a region before attempting this repair.');
 const open=[...edges.values()].filter(e=>e.count===1);
 if(!open.length)fail('No open seam was found. Wrinkles or creases need a different edit.');
 if(open.length<3||open.length>72)fail('This model has too many or too large openings for automatic surface repair.');
 const next=new Map(),from=new Map();
 for(const e of open){if(next.has(e.y)||from.has(e.x))fail('The open seams meet at a junction and need a manual selection.');next.set(e.y,e.x);from.set(e.x,e.a);}
 let x=open[0].y;const start=x,loop=[];
 do{loop.push(x);x=next.get(x);if(x===undefined||loop.length>open.length)fail('Could not trace a closed repair boundary.');}while(x!==start);
 if(loop.length!==open.length)fail('More than one open seam was found. Choose a region first; nothing was changed.');
 const span=(a)=>[0,1,2].map(i=>a.reduce((m,v)=>Math.max(m,v[i]),-Infinity)-a.reduce((m,v)=>Math.min(m,v[i]),Infinity));
 if(norm(span(loop.map(i=>u[i])))>norm(span(u))*0.14)fail('The opening is too large to close automatically without altering the model’s shape.');
 const additions=caps(loop,u).flat().map(i=>from.get(i));
 for(let k=0;k<additions.length;k+=3){add(additions[k],additions[k+1]);add(additions[k+1],additions[k+2]);add(additions[k+2],additions[k]);}
 if([...edges.values()].some(e=>e.count!==2))fail('The preview did not pass seam validation.');
 const size=pos.length<=65535?2:4, buf=Buffer.alloc((ix.length+additions.length)*size);
 [...ix,...additions].forEach((v,i)=>size===2?buf.writeUInt16LE(v,i*size):buf.writeUInt32LE(v,i*size));
 const pad=(b,value=0)=>b.length%4?Buffer.concat([b,Buffer.alloc(4-b.length%4,value)]):b;
 const pre=pad(bin),data=pad(Buffer.concat([pre,buf]));
 j.bufferViews.push({buffer:0,byteOffset:pre.length,byteLength:buf.length,target:34963});
 j.accessors[P.indices]={type:'SCALAR',componentType:size===2?5123:5125,count:ix.length+additions.length,bufferView:j.bufferViews.length-1,byteOffset:0};
 j.buffers[0].byteLength=data.length;
 const json=pad(Buffer.from(JSON.stringify(j)),32),h=Buffer.alloc(20),b=Buffer.alloc(8);
 h.write('glTF');h.writeUInt32LE(2,4);h.writeUInt32LE(28+json.length+data.length,8);h.writeUInt32LE(json.length,12);h.write('JSON',16);
 b.writeUInt32LE(data.length);b.write('BIN',4);
 return {bytes:Buffer.concat([h,json,b,data]),openBefore:open.length,openAfter:0,trianglesAdded:additions.length/3};
}
