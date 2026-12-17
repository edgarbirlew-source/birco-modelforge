// Character source records: fingerprints and "what changed" (docs/CHARACTER_LINEAGE.md). Synthetic GLBs only.
import assert from 'node:assert/strict';
import { glbFacts, imageSize, changedParts } from '../host/lineage.mjs';

function glb(json, bin) {
  const pad = (b, c) => Buffer.concat([b, Buffer.alloc((4 - b.length % 4) % 4, c)]);
  const j = pad(Buffer.from(JSON.stringify(json)), 0x20), b = pad(bin, 0);
  const head = Buffer.alloc(12); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(12 + 8 + j.length + 8 + b.length, 8);
  const ch = (buf, t) => { const h = Buffer.alloc(8); h.writeUInt32LE(buf.length, 0); h.writeUInt32LE(t, 4); return Buffer.concat([h, buf]); };
  return Buffer.concat([head, ch(j, 0x4e4f534a), ch(b, 0x004e4942)]);
}
function tri({ z = 0, png = 1, morph = false, joints = false }) {
  const pos = Buffer.alloc(36); [0, 0, z, 1, 0, z, 0, 1, z].forEach((v, i) => pos.writeFloatLE(v, i * 4));
  const idx = Buffer.alloc(8); [0, 1, 2].forEach((v, i) => idx.writeUInt16LE(v, i * 2));
  const img = Buffer.alloc(32); img.writeUInt32BE(0x89504e47, 0); img.writeUInt32BE(64 * png, 16); img.writeUInt32BE(32, 20);
  const parts = [pos, idx, img]; const views = []; let off = 0;
  for (const p of parts) { views.push({ buffer: 0, byteOffset: off, byteLength: p.length }); off += p.length; }
  const acc = [{ bufferView: 0, componentType: 5126, count: 3, type: 'VEC3' }, { bufferView: 1, componentType: 5123, count: 3, type: 'SCALAR' }];
  const prim = { attributes: { POSITION: 0 }, indices: 1 };
  const json = { asset: { version: '2.0' }, buffers: [{ byteLength: 0 }], bufferViews: views, accessors: acc, images: [{ bufferView: 2, mimeType: 'image/png' }],
    meshes: [{ primitives: [prim] }], nodes: [{ mesh: 0 }] };
  if (morph) { const d = Buffer.alloc(36); d.writeFloatLE(0.1, 8); views.push({ buffer: 0, byteOffset: off, byteLength: 36 }); off += 36; parts.push(d);
    acc.push({ bufferView: views.length - 1, componentType: 5126, count: 3, type: 'VEC3' }); prim.targets = [{ POSITION: acc.length - 1 }]; json.meshes[0].extras = { targetNames: ['jawOpen'] }; }
  if (joints) { json.nodes.push({ name: 'hips' }); json.skins = [{ joints: [1] }]; json.nodes[0].skin = 0; }
  const bin = Buffer.concat(parts); json.buffers[0].byteLength = bin.length;
  return glb(json, bin);
}

const a = glbFacts(tri({}));
assert.equal(a.triangles, 1); assert.equal(a.textures, 1); assert.equal(a.texture_max_px, 64); assert.equal(a.bones, 0);
assert.deepEqual(a.face_shapes, []); assert.equal(a.fingerprints.face, null);
assert.deepEqual(glbFacts(tri({})).fingerprints, a.fingerprints, 'same bytes, same fingerprints');
assert.deepEqual(changedParts(a, glbFacts(tri({ png: 2 }))), ['textures'], 'a paint-only change says textures only');
assert.deepEqual(changedParts(a, glbFacts(tri({ z: 1 }))), ['mesh'], 'a moved vertex says mesh only');
const m = glbFacts(tri({ morph: true }));
assert.deepEqual(m.face_shapes, ['jawOpen']); assert.deepEqual(changedParts(a, m), ['face'], 'face shapes change only the face rig');
const r = glbFacts(tri({ joints: true }));
assert.equal(r.bones, 1); assert.deepEqual(changedParts(a, r), ['skeleton', 'weights']);
assert.equal(changedParts(null, a), null, 'the first version has nothing to compare with');
assert.equal(imageSize(Buffer.from('nope')), null);
console.log('characters lineage tests passed');
