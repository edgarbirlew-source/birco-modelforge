// node tools/meshopt_views.mjs in.glb out.glb — packs the GLB's own buffer (buffer 0) with EXT_meshopt_compression,
// leaving any other buffer (e.g. a file the model reads from elsewhere in the repo) untouched.
// Used by tools/build_cohen_talk.py so cohen_talk_v1.glb stays small. The Workbench and /models/ set the meshopt decoder.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
// npm i meshoptimizer anywhere and pass MESHOPT_FROM=<that folder> (it is not a dependency of the app)
const { MeshoptEncoder } = createRequire((process.env.MESHOPT_FROM || process.cwd()) + '/')('meshoptimizer');
await MeshoptEncoder.ready;
const [inp, out] = process.argv.slice(2);
const b = readFileSync(inp), n = b.readUInt32LE(12), J = JSON.parse(b.subarray(20, 20 + n).toString()), bin = b.subarray(20 + n + 8, 20 + n + 8 + b.readUInt32LE(20 + n));
const SZ = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }, DIM = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const use = new Map();   // bufferView -> [stride, count]
const delta = new Set();   // sparse morph deltas: floats kept to 14 mantissa bits (EXPONENTIAL filter, far finer than a 0.1 mm move)
for (const a of J.accessors) {
  const note = (v, st, c) => { if (v === undefined) return; const u = use.get(v); use.set(v, u && (u[0] !== st) ? [0, 0] : [st, c]); };
  if (a.bufferView !== undefined) note(a.bufferView, J.bufferViews[a.bufferView].byteStride || SZ[a.componentType] * DIM[a.type], a.count);
  if (a.sparse) { note(a.sparse.indices.bufferView, SZ[a.sparse.indices.componentType], a.sparse.count); note(a.sparse.values.bufferView, SZ[a.componentType] * DIM[a.type], a.sparse.count); if (a.componentType === 5126 && a.type === 'VEC3') delta.add(a.sparse.values.bufferView); }   // morph deltas (sparse) pack too
}
const idx = new Set(); for (const m of J.meshes) for (const p of m.primitives) if (p.indices !== undefined) idx.add(J.accessors[p.indices].bufferView);
const chunks = []; let off = 0; let packed = 0, raw = 0;
const put = u8 => { const o = off; chunks.push(Buffer.from(u8)); off += u8.length; const pad = (4 - off % 4) % 4; if (pad) { chunks.push(Buffer.alloc(pad)); off += pad; } return o; };
J.bufferViews.forEach((v, k) => {
  if ((v.buffer || 0) !== 0) return;
  const src = bin.subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength), u = use.get(k);
  raw += v.byteLength;
  const tri = idx.has(k) && process.env.MESHOPT_MORE && v.byteLength > 1024 && J.accessors.filter(a => a.bufferView === k).length === 1 && (() => { const a = J.accessors.find(a => a.bufferView === k); return a.count % 3 === 0 && SZ[a.componentType] * a.count === v.byteLength && a.componentType !== 5121 && [a.count, SZ[a.componentType]]; })();
  if (tri) {   // index lists: TRIANGLES mode (MESHOPT_MORE=1; older builds keep plain indices)
    const enc = MeshoptEncoder.encodeGltfBuffer(new Uint8Array(src), tri[0], tri[1], 'TRIANGLES');
    v.extensions = { ...(v.extensions || {}), EXT_meshopt_compression: { buffer: 0, byteOffset: put(enc), byteLength: enc.length, byteStride: tri[1], count: tri[0], mode: 'TRIANGLES' } };
    v.buffer = 1; packed += enc.length; delete v.byteOffset; delete v.target;
  } else if (u && u[0] > 0 && u[0] % 4 === 0 && u[0] <= 256 && u[0] * u[1] === v.byteLength && !idx.has(k) && v.byteLength > 1024) {
    const dl = delta.has(k) && process.env.MESHOPT_MORE, data = dl ? MeshoptEncoder.encodeFilterExp(new Float32Array(src.buffer.slice(src.byteOffset, src.byteOffset + src.byteLength)), u[1], u[0], 14) : new Uint8Array(src);
    const enc = MeshoptEncoder.encodeGltfBuffer(data, u[1], u[0], 'ATTRIBUTES');
    v.extensions = { ...(v.extensions || {}), EXT_meshopt_compression: { buffer: 0, byteOffset: put(enc), byteLength: enc.length, byteStride: u[0], count: u[1], mode: 'ATTRIBUTES', ...(dl ? { filter: 'EXPONENTIAL' } : {}) } };
    v.buffer = 1; v.byteOffset = 0; v.byteStride = v.byteStride; packed += enc.length; delete v.byteOffset;
  } else { v.byteOffset = put(src); packed += v.byteLength; }
});
// buffer 0: the packed data; a new fallback buffer (no bytes) stands behind the packed views; others shift by one
const old = J.buffers; const fb = { byteLength: Math.max(...J.bufferViews.filter(v => v.extensions?.EXT_meshopt_compression).map(v => v.byteLength), 4), extensions: { EXT_meshopt_compression: { fallback: true } } };
J.bufferViews.forEach(v => { if (v.extensions?.EXT_meshopt_compression) { v.buffer = 1; v.byteOffset = 0; } else if ((v.buffer || 0) !== 0) v.buffer += 1; });
J.buffers = [{ ...old[0], byteLength: off }, fb, ...old.slice(1)];
J.extensionsUsed = [...new Set([...(J.extensionsUsed || []), 'EXT_meshopt_compression'])];
const B = Buffer.concat(chunks); let js = Buffer.from(JSON.stringify(J)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)]);
const h = Buffer.alloc(12); h.writeUInt32LE(0x46546C67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(12 + 8 + js.length + 8 + B.length, 8);
const c1 = Buffer.alloc(8); c1.writeUInt32LE(js.length, 0); c1.write('JSON', 4); const c2 = Buffer.alloc(8); c2.writeUInt32LE(B.length, 0); c2.write('BIN\0', 4);
writeFileSync(out, Buffer.concat([h, c1, js, c2, B]));
console.log(`meshopt: own buffer ${(raw / 1024) | 0} KB -> ${(off / 1024) | 0} KB`);
