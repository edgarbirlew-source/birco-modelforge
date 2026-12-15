import assert from 'node:assert/strict';
import { test } from 'node:test';
import { addCharacterNormals } from './character-normals.mjs';

function fixture() {
  const pos = [0,0,0, 1,0,0, 0,1,0, 0,0,0, 0,1,0, 0,0,1];
  const bin = Buffer.alloc(84);
  pos.forEach((v,i)=>bin.writeFloatLE(v,4*i));
  [0,1,2,3,4,5].forEach((v,i)=>bin.writeUInt16LE(v,72+2*i));
  const doc = {asset:{version:'2.0'}, scenes:[{nodes:[0]}],nodes:[{mesh:0}],buffers:[{byteLength:bin.length}],
    bufferViews:[{buffer:0,byteLength:72},{buffer:0,byteOffset:72,byteLength:12}],
    accessors:[{bufferView:0,componentType:5126, count:6,type:'VEC3'},{bufferView:1,componentType:5123,count:6,type:'SCALAR'}],
    meshes:[{primitives:[{attributes:{POSITION:0},indices:1}]}]};
  let j=Buffer.from(JSON.stringify(doc));
  j=Buffer.concat([j,Buffer.alloc((4-j.length%4)%4,32)]);
  const h=Buffer.alloc(20), t=Buffer.alloc(8);
  h.write('glTF');h.writeUInt32LE(2,4);h.writeUInt32LE(28+j.length+bin.length,8);
  h.writeUInt32LE(j.length,12);h.write('JSON',16);t.writeUInt32LE(bin.length);t.write('BIN\0',4);
  return Buffer.concat([h,j,t,bin]);
}
function read(b) {
  const e=20+b.readUInt32LE(12);
  return {json:JSON.parse(b.toString('utf8',20,e)),bin:b.subarray(e+8)};
}
test('writes unit surface normals across a UV seam without modifying source buffers',()=>{
  const a=fixture(), input=read(a), b=addCharacterNormals(a), output=read(b);
  assert.equal(input.json.meshes[0].primitives[0].attributes.NORMAL,undefined);
  assert(output.bin.subarray(0,input.bin.length).equals(input.bin));
  assert.deepEqual(output.json.nodes,input.json.nodes);
  const n=output.json.accessors[output.json.meshes[0].primitives[0].attributes.NORMAL];
  const normal=(i)=>Array.from({length:3},(_,c)=>output.bin.readFloatLE(output.json.bufferViews[n.bufferView].byteOffset+i*12+c*4));
  assert.equal(n.count,6);
  assert.deepEqual(normal(0),normal(3));assert.deepEqual(normal(2),normal(4));
  assert(Math.abs(normal(0)[0]-Math.SQRT1_2)<1e-6 && Math.abs(normal(0)[2]-Math.SQRT1_2)<1e-6);
  assert.deepEqual(normal(1),[0,0,1]);assert.deepEqual(normal(5),[1,0,0]);
  assert.equal(addCharacterNormals(b),b);
});
test('rejects malformed GLB instead of quietly exporting bad data',()=>{
  assert.throws(()=>addCharacterNormals(fixture().subarray(0,-1)),/Invalid/);
  const f=fixture(); f.writeUInt16LE(99,f.length-2);
  assert.throws(()=>addCharacterNormals(f),/index out of range/);
});
