/* Minimal glTF 2.0 binary writer for ModelForge kit meshes (POSITION, NORMAL, COLOR_0, optional TEXCOORD_0, indices). No dependencies beyond three BufferGeometry. */
import * as THREE from 'three';

export function writeGLB(nodes, materials, extra) {
  /* nodes: [{ name, geometry, material: index, translation?, rotation?, scale?, extras?, children?: [node] }]; node without geometry is an empty (socket). */
  const bin = []; let binLen = 0; const bufferViews = [], accessors = [], meshes = [], gnodes = [];
  const pad4 = (n) => (n + 3) & ~3;
  const addView = (arr, target) => { const buf = Buffer.from(arr.buffer, arr.byteOffset, arr.byteLength); const off = binLen; bin.push(buf); const padn = pad4(buf.length) - buf.length; if (padn) bin.push(Buffer.alloc(padn)); binLen += buf.length + padn; bufferViews.push({ buffer: 0, byteOffset: off, byteLength: buf.length, target }); return bufferViews.length - 1; };
  const addAcc = (arr, type, comp, count, target, minmax) => { const v = addView(arr, target); const a = { bufferView: v, componentType: comp, count, type }; if (minmax) { a.min = minmax[0]; a.max = minmax[1]; } accessors.push(a); return accessors.length - 1; };
  const emit = (n) => {
    const o = { name: n.name }; if (n.translation) o.translation = n.translation; if (n.rotation) o.rotation = n.rotation; if (n.scale) o.scale = n.scale; if (n.extras) o.extras = n.extras;
    if (n.geometry) {
      const g = n.geometry, p = g.attributes.position, nrm = g.attributes.normal, col = g.attributes.color, uv = g.attributes.uv, count = p.count;
      const mn = [1e9, 1e9, 1e9], mxv = [-1e9, -1e9, -1e9]; for (let i = 0; i < count; i++) for (let k = 0; k < 3; k++) { const v = p.array[i * 3 + k]; if (v < mn[k]) mn[k] = v; if (v > mxv[k]) mxv[k] = v; }
      const attrs = { POSITION: addAcc(new Float32Array(p.array), 'VEC3', 5126, count, 34962, [mn, mxv]) };
      if (nrm) attrs.NORMAL = addAcc(new Float32Array(nrm.array), 'VEC3', 5126, count, 34962);
      if (col) attrs.COLOR_0 = addAcc(new Float32Array(col.array), 'VEC3', 5126, count, 34962);
      if (uv) attrs.TEXCOORD_0 = addAcc(new Float32Array(uv.array), 'VEC2', 5126, count, 34962);
      const ia = g.index.array, big = count > 65535, idx = big ? new Uint32Array(ia) : new Uint16Array(ia);
      const ix = addAcc(idx, 'SCALAR', big ? 5125 : 5123, ia.length, 34963);
      meshes.push({ name: n.name, primitives: [{ attributes: attrs, indices: ix, material: n.material || 0 }] }); o.mesh = meshes.length - 1;
    }
    const idxSelf = gnodes.length; gnodes.push(o);
    if (n.children && n.children.length) o.children = n.children.map((c) => emit(c));
    return idxSelf;
  };
  const roots = nodes.map((n) => emit(n));
  const json = { asset: { version: '2.0', generator: 'BIRCO ModelForge lifeucate-kit' }, scene: 0, scenes: [{ nodes: roots }], nodes: gnodes, meshes, materials, accessors, bufferViews, buffers: [{ byteLength: binLen }] };
  if (extra) Object.assign(json.asset, { extras: extra });
  let js = Buffer.from(JSON.stringify(json)); const jp = pad4(js.length) - js.length; if (jp) js = Buffer.concat([js, Buffer.alloc(jp, 0x20)]);
  const bb = Buffer.concat(bin); const total = 12 + 8 + js.length + 8 + bb.length;
  const head = Buffer.alloc(12); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(total, 8);
  const jh = Buffer.alloc(8); jh.writeUInt32LE(js.length, 0); jh.writeUInt32LE(0x4e4f534a, 4); const bh = Buffer.alloc(8); bh.writeUInt32LE(bb.length, 0); bh.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([head, jh, js, bh, bb]);
}
export function pbr(name, color, rough, metal, extra) { return Object.assign({ name, pbrMetallicRoughness: { baseColorFactor: [color[0], color[1], color[2], 1], roughnessFactor: rough, metallicFactor: metal || 0 }, doubleSided: false }, extra || {}); }
export { THREE };
