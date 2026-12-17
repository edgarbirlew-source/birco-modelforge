// Weight-only head stabilization. No geometry, material, rig, clip, or provider changes.
import { createHash } from 'node:crypto';
const hash = b => createHash('sha256').update(b).digest('hex');
const fail = reason => { throw new Error('Head stabilization: ' + reason); };
export function stabilizeHead(input, { sourceSha256, lowerY, upperY }) {
  if (!Buffer.isBuffer(input) || input.length < 32 || input.length > 80 * 1024 * 1024) fail('invalid GLB byte count');
  if (!/^[a-f0-9]{64}$/.test(sourceSha256 || '') || hash(input) !== sourceSha256) fail('source version changed');
  if (input.toString('ascii', 0, 4) !== 'glTF' || input.readUInt32LE(4) !== 2 || input.readUInt32LE(8) !== input.length) fail('invalid GLB');
  const len = input.readUInt32LE(12), bin = 28 + len;
  if (bin >= input.length || input.readUInt32LE(16) !== 0x4e4f534a || input.readUInt32LE(24+len) !== 0x004e4942 ||
      input.readUInt32LE(20+len) !== input.length-bin) fail('unsupported chunk layout');
  const gltf = JSON.parse(input.toString('utf8', 20, 20+len));
  if (gltf.buffers?.length !== 1 || gltf.buffers[0].uri) fail('external buffer');
  if (gltf.skins?.length !== 1 || gltf.meshes?.length !== 1 || gltf.meshes[0].primitives?.length !== 1) fail('expected one body skin and primitive');
  const meshNodes = (gltf.nodes || []).filter(n => n.mesh === 0);
  if (meshNodes.length !== 1 || meshNodes[0].skin !== 0 ||
      ['matrix','translation','scale','rotation'].some(k=>k in meshNodes[0])) fail('nonidentity skinned mesh transform');
  const skin = gltf.skins[0], names = skin.joints.map(i => gltf.nodes[i]?.name);
  const head = names.indexOf('head'), neck = names.indexOf('neck');
  if (head < 0 || neck < 0 || names.lastIndexOf('head') !== head || names.lastIndexOf('neck') !== neck ||
      !(gltf.nodes[skin.joints[neck]].children || []).includes(skin.joints[head])) fail('no unique neck/head chain');
  const prim = gltf.meshes[0].primitives[0];
  if (prim.mode != null && prim.mode !== 4 || prim.attributes?.JOINTS_1 != null || prim.attributes?.WEIGHTS_1 != null) fail('unsupported skin attributes');
  const at = (id, comps, allowed) => {
    const a = gltf.accessors?.[id], v = gltf.bufferViews?.[a?.bufferView];
    if (!a || !v || a.type !== 'VEC'+comps || a.sparse || a.normalized || (v.buffer ?? 0) !== 0 || !allowed.includes(a.componentType)) fail('unsupported accessor');
    const unit = a.componentType === 5121 ? 1 : a.componentType === 5123 ? 2 : 4;
    const stride = v.byteStride ?? comps * unit, viewOff = v.byteOffset ?? 0, off = a.byteOffset ?? 0, from = bin + viewOff + off;
    const span = (a.count-1)*stride + comps*unit;
    if (![a.count,stride,viewOff,off,v.byteLength,span].every(Number.isSafeInteger) || a.count < 3 || a.count > 400000 ||
        stride < comps*unit || off < 0 || viewOff < 0 || off+span > v.byteLength || from+span > input.length) fail('accessor range');
    return {from,stride,unit,count:a.count,view:a.bufferView,span};
  };
  const a = prim.attributes, pos = at(a.POSITION,3,[5126]), js = at(a.JOINTS_0,4,[5121,5123]), ws = at(a.WEIGHTS_0,4,[5126]);
  if (pos.count !== js.count || js.count !== ws.count || new Set([pos.view,js.view,ws.view]).size !== 3) fail('shared or inconsistent skin buffers');
  const touches=(a,b)=>a.from < b.from+b.span && b.from < a.from+a.span;
  for (const x of [js,ws]) for(const [index,view] of gltf.bufferViews.entries()) {
    if(index!==x.view && touches(x,{from:bin+(view.byteOffset??0),span:view.byteLength})) fail('overlapping payloads');
  }
  if (![lowerY, upperY].every(Number.isFinite) || lowerY >= upperY) fail('invalid verified neck transition');
  const joint = (bytes, i) => js.unit === 1 ? bytes.readUInt8(i) : bytes.readUInt16LE(i);
  const putJoint = (bytes, value, i) => js.unit === 1 ? bytes.writeUInt8(value,i) : bytes.writeUInt16LE(value,i);
  let minY=Infinity,maxY=-Infinity, core=0, changed=0, maxLeak=0;
  for(let i=0;i<pos.count;i++){
    const y=input.readFloatLE(pos.from+i*pos.stride+4);
    if(!Number.isFinite(y)) fail('nonfinite position');
    minY=Math.min(y,minY);maxY=Math.max(y,maxY);
  }
  const h=maxY-minY, neckRel=(lowerY-minY)/h, coreRel=(upperY-minY)/h;
  if(!(h>0) || neckRel<0.65 || coreRel>0.86 || (upperY-lowerY)/h<0.025 || (upperY-lowerY)/h>0.13) fail('unverified head region');
  const out=Buffer.from(input);
  for(let i=0;i<pos.count;i++){
    const y=input.readFloatLE(pos.from+i*pos.stride+4);
    if(y<=lowerY) continue;
    const t=Math.min(1,(y-lowerY)/(upperY-lowerY)), b=t*t*(3-2*t);
    const jo=js.from+i*js.stride, wo=ws.from+i*ws.stride;
    const row=new Map(); let sum=0;
    for(let k=0;k<4;k++){
      const s=joint(input,jo+k*js.unit), w=input.readFloatLE(wo+k*4);
      if(!Number.isFinite(w)||w<0||s>=names.length)fail('invalid joint weight');
      if(w>0)row.set(s,(row.get(s)||0)+w);
      sum+=w;
    }
    if(Math.abs(1-sum)>1e-5)fail('unnormalized source weights');
    // A height threshold is not anatomy: refuse the entire repair if a raised hand,
    // prop, or unrelated surface enters the band without meaningful head/neck weight.
    if((row.get(head)||0)+(row.get(neck)||0)<0.40)fail('unverified head/neck influence in candidate region');
    const prior=row.get(head)||0;
    if(t===1){core++;maxLeak=Math.max(maxLeak,1-prior);}
    if(1-prior<1e-7)continue;
    if(!row.has(head)&&row.size===4&&t<1) {
      // Refuse ambiguous neck vertices rather than abruptly discarding an influence there.
      fail('transition vertex needs a fifth influence');
    }
    const mix=[...row].filter(([idx])=>idx!==head && t<1).map(([idx,w])=>[idx,(w/sum)*(1-b)]);
    mix.push([head,(prior/sum)*(1-b)+b]);
    mix.sort((x,y)=>y[1]-x[1]||x[0]-y[0]);
    for(let k=0;k<4;k++){putJoint(out,mix[k]?.[0]??head,jo+k*js.unit);out.writeFloatLE(mix[k]?.[1]??0,wo+4*k);}
    changed++;
  }
  if(core<pos.count*0.02 || core>pos.count*0.70)fail('unexpected head coverage');
  return {bytes:out,sha256:hash(out),changed,core,maxCoreLeakBefore:maxLeak};
}
