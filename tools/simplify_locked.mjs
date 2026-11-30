// node tools/simplify_locked.mjs in.bin out.bin — simplify a triangle list with some points locked in place (meshoptimizer).
// in.bin: u32 nv, u32 ni, f32 ratio, f32 maxError, then nv*3 f32 positions, nv u8 lock flags (padded to 4), ni u32 indices,
// optionally u32 na then nv*na f32 attributes (e.g. colours, weighted 1). out.bin: u32 indices. The open edge of the mesh is always kept.
// Used by tools/build_cohen_talk.py to thin the bald scalp under the hair (its edge with the face is locked, so no cracks).
// needs `npm i meshoptimizer` (MESHOPT_FROM=<folder with node_modules>)
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const { MeshoptSimplifier } = createRequire((process.env.MESHOPT_FROM || process.cwd()) + '/')('meshoptimizer');
await MeshoptSimplifier.ready;
const [inp, out] = process.argv.slice(2), b = readFileSync(inp);
const nv = b.readUInt32LE(0), ni = b.readUInt32LE(4), ratio = b.readFloatLE(8), err = b.readFloatLE(12);
let o = 16; const P = new Float32Array(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + nv * 12)); o += nv * 12;
const lock = new Uint8Array(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + nv)); o += nv; o = (o + 3) & ~3;
const I = new Uint32Array(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + ni * 4)); o += ni * 4;
let na = 0, A = new Float32Array(nv); if (o < b.length) { na = b.readUInt32LE(o); o += 4; A = new Float32Array(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + nv * na * 4)); }
const target = Math.floor(ni * ratio / 3) * 3;
const [res, e] = MeshoptSimplifier.simplifyWithAttributes(I, P, 3, A, Math.max(na, 1), na ? new Array(na).fill(1) : [0], lock, target, err, ['LockBorder']);
writeFileSync(out, Buffer.from(res.buffer, res.byteOffset, res.byteLength));
console.log('simplified', ni / 3, '->', res.length / 3, 'triangles, error', e.toFixed(5));
