// Add missing smooth vertex normals to the plain single-primitive character GLBs
// emitted by the generation worker. Never replace a source normal or weld geometry.
export function addCharacterNormals(source) {
  if (!Buffer.isBuffer(source) || source.length < 28 || source.toString('ascii', 0, 4) !== 'glTF' ||
      source.readUInt32LE(4) !== 2 || source.readUInt32LE(8) !== source.length ||
      source.toString('ascii', 16, 20) !== 'JSON') throw new Error('Invalid character GLB');
  const end = 20 + source.readUInt32LE(12);
  if (end % 4 || end + 8 > source.length || source.toString('ascii', end + 4, end + 8) !== 'BIN\0' ||
      end + 8 + source.readUInt32LE(end) !== source.length) throw new Error('Invalid character GLB chunks');
  const doc = JSON.parse(source.toString('utf8', 20, end));
  const old = source.subarray(end + 8);
  const mesh = doc.meshes?.[0], prim = mesh?.primitives?.[0];
  if (doc.meshes?.length !== 1 || mesh.primitives?.length !== 1 || (prim.mode ?? 4) !== 4 ||
      doc.skins?.length || prim.targets?.length || prim.extensions || doc.buffers?.length !== 1 || doc.buffers[0].uri)
    return source;
  if (prim.attributes?.NORMAL != null) return source;
  function accessor(id, type, components, formats) {
    const a = doc.accessors?.[id], v = doc.bufferViews?.[a?.bufferView];
    const format = formats[a?.componentType];
    if (!format || !v || v.buffer !== 0 || a.type !== type || a.sparse || a.normalized || v.extensions ||
        !Number.isSafeInteger(a.count) || a.count < 1 || a.count > 4_000_000) throw new Error('Unsupported character accessor');
    const [size, read] = format, stride = v.byteStride ?? size * components;
    const start = (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
    const finish = start + stride * (a.count - 1) + size * components;
    if (start < (v.byteOffset ?? 0) || stride < size * components || finish > old.length ||
        finish > (v.byteOffset ?? 0) + v.byteLength) throw new Error('Truncated character accessor');
    return { count: a.count, at: (i, c = 0) => old[read](start + i * stride + c * size) };
  }
  const pos = accessor(prim.attributes?.POSITION, 'VEC3', 3, {5126:[4,'readFloatLE']});
  const idx = prim.indices == null ? { count: pos.count, at: i => i } :
    accessor(prim.indices, 'SCALAR', 1, {5121:[1,'readUInt8'],5123:[2,'readUInt16LE'],5125:[4,'readUInt32LE']});
  if (idx.count % 3) throw new Error('Incomplete triangle');
  const xyz = new Float64Array(pos.count * 3), sums = new Float64Array(xyz.length), groups = new Uint32Array(pos.count);
  const seam = new Map();
  for (let i = 0; i < pos.count; i++) {
    const x = pos.at(i, 0), y = pos.at(i, 1), z = pos.at(i, 2);
    if (![x,y,z].every(Number.isFinite)) throw new Error('Nonfinite character position');
    xyz.set([x,y,z], 3*i);
    const key = x + ',' + y + ',' + z;
    if (!seam.has(key)) seam.set(key, i);
    groups[i] = seam.get(key);
  }
  // Area-weighted face normals, aggregated across exactly coincident UV seam vertices.
  // The original vertex/index/UV buffers and texture bytes are untouched.
  for (let t = 0; t < idx.count; t += 3) {
    const a = idx.at(t), b = idx.at(t+1), c = idx.at(t+2);
    if (Math.max(a,b,c) >= pos.count) throw new Error('Character index out of range');
    const i=3*a, j=3*b, k=3*c;
    const ux=xyz[j]-xyz[i], uy=xyz[j+1]-xyz[i+1], uz=xyz[j+2]-xyz[i+2];
    const vx=xyz[k]-xyz[i], vy=xyz[k+1]-xyz[i+1], vz=xyz[k+2]-xyz[i+2];
    const x=uy*vz-uz*vy, y=uz*vx-ux*vz, z=ux*vy-uy*vx;
    for (const q of [a,b,c]) { const g=3*groups[q]; sums[g]+=x; sums[g+1]+=y; sums[g+2]+=z; }
  }
  const normals = Buffer.alloc(pos.count*12);
  for (let i=0; i<pos.count; i++) {
    const g=3*groups[i], x=sums[g], y=sums[g+1], z=sums[g+2], len=Math.hypot(x,y,z);
    // Degenerate or unused points do not have a meaningful surface direction.
    normals.writeFloatLE(len ? x/len : 0, 12*i);
    normals.writeFloatLE(len ? y/len : 1, 12*i+4);
    normals.writeFloatLE(len ? z/len : 0, 12*i+8);
  }
  const view = doc.bufferViews.push({buffer:0, byteOffset:old.length, byteLength:normals.length, target:34962})-1;
  prim.attributes.NORMAL = doc.accessors.push({bufferView:view, componentType:5126, count:pos.count, type:'VEC3'})-1;
  const binary = Buffer.concat([old,normals]);
  doc.buffers[0].byteLength=binary.length;
  const json=Buffer.from(JSON.stringify(doc));
  const jsonPadded=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)]);
  const head=Buffer.from(source.subarray(0,20)), tail=Buffer.alloc(8);
  head.writeUInt32LE(28+jsonPadded.length+binary.length,8);
  head.writeUInt32LE(jsonPadded.length,12);
  tail.writeUInt32LE(binary.length,0); tail.write('BIN\0',4);
  return Buffer.concat([head,jsonPadded,tail,binary]);
}
