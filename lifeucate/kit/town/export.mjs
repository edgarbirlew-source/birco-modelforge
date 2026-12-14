/* glTF 2.0 binary writer: one shared atlas (albedo, ORM, normal), metallic-roughness, vertex-colour AO.
   No Draco, no meshopt. Glass is an alpha-blended material named `glass`. */
import * as THREE from 'three';

const pad4 = (n) => (n + 3) & ~3;

function matPaint() {
  return {
    name: 'paint',
    pbrMetallicRoughness: {
      baseColorFactor: [1, 1, 1, 1],
      baseColorTexture: { index: 0 },
      metallicRoughnessTexture: { index: 1 },
      roughnessFactor: 1,
      metallicFactor: 1,
    },
    normalTexture: { index: 2 },
    doubleSided: false,
  };
}
function matGlass() {
  return {
    name: 'glass',
    alphaMode: 'BLEND',
    doubleSided: true,
    pbrMetallicRoughness: {
      baseColorFactor: [0.75, 0.88, 0.95, 0.22],
      roughnessFactor: 0.06,
      metallicFactor: 0,
    },
  };
}
function matLamp() {
  return {
    name: 'lamp',
    emissiveFactor: [1, 1, 1],
    emissiveTexture: { index: 0 },
    pbrMetallicRoughness: {
      baseColorTexture: { index: 0 },
      baseColorFactor: [1, 1, 1, 1],
      roughnessFactor: 0.35,
      metallicFactor: 0,
    },
  };
}
function matWindow() {
  return {
    name: 'window_lit',
    emissiveFactor: [1.5, 0.82, 0.28],
    emissiveTexture: { index: 0 },
    pbrMetallicRoughness: {
      baseColorTexture: { index: 0 },
      baseColorFactor: [1, 1, 1, 1],
      roughnessFactor: 0.45,
      metallicFactor: 0,
    },
  };
}
const MAT = { paint: matPaint, glass: matGlass, lamp: matLamp, window_lit: matWindow };

export function writeTownGLB(asset, images) {
  const baked = [];
  for (const n of asset.nodes) {
    const g = n.bake();
    if (!g || !g.attributes.position.count) continue;
    baked.push({ name: n.name, geometry: g, material: n.material || 'paint', translation: n.translation, rotation: n.rotation });
  }
  const bin = [];
  let binLen = 0;
  const bufferViews = [], accessors = [];
  const addBytes = (buf, target) => {
    const off = binLen;
    bin.push(buf);
    const padn = pad4(buf.length) - buf.length;
    if (padn) bin.push(Buffer.alloc(padn));
    binLen += buf.length + padn;
    const view = { buffer: 0, byteOffset: off, byteLength: buf.length };
    if (target) view.target = target;
    bufferViews.push(view);
    return bufferViews.length - 1;
  };
  const addAcc = (arr, type, comp, count, target, minmax) => {
    const v = addBytes(Buffer.from(arr.buffer, arr.byteOffset, arr.byteLength), target);
    const a = { bufferView: v, componentType: comp, count, type };
    if (minmax) { a.min = minmax[0]; a.max = minmax[1]; }
    accessors.push(a);
    return accessors.length - 1;
  };
  const meshes = [];
  const gnodes = [{ name: asset.id, extras: asset.extras || {} }];
  const used = [];
  const matIndex = (name) => {
    let i = used.indexOf(name);
    if (i < 0) { used.push(name); i = used.length - 1; }
    return i;
  };
  baked.forEach((n) => {
    const g = n.geometry;
    const p = g.attributes.position, nrm = g.attributes.normal, col = g.attributes.color, uv = g.attributes.uv;
    const count = p.count;
    const mn = [Infinity, Infinity, Infinity], mxv = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < count; i++) {
      for (let k = 0; k < 3; k++) {
        const v = p.getComponent(i, k);
        if (v < mn[k]) mn[k] = v;
        if (v > mxv[k]) mxv[k] = v;
      }
    }
    const pos = new Float32Array(count * 3), normal = new Float32Array(count * 3), color = new Float32Array(count * 3), tex = new Float32Array(count * 2);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = p.getX(i); pos[i * 3 + 1] = p.getY(i); pos[i * 3 + 2] = p.getZ(i);
      normal[i * 3] = nrm.getX(i); normal[i * 3 + 1] = nrm.getY(i); normal[i * 3 + 2] = nrm.getZ(i);
      color[i * 3] = col.getX(i); color[i * 3 + 1] = col.getY(i); color[i * 3 + 2] = col.getZ(i);
      tex[i * 2] = uv.getX(i); tex[i * 2 + 1] = uv.getY(i);
    }
    const attrs = {
      POSITION: addAcc(pos, 'VEC3', 5126, count, 34962, [mn, mxv]),
      NORMAL: addAcc(normal, 'VEC3', 5126, count, 34962),
      COLOR_0: addAcc(color, 'VEC3', 5126, count, 34962),
      TEXCOORD_0: addAcc(tex, 'VEC2', 5126, count, 34962),
    };
    const src = g.index.array;
    const big = count > 65535;
    const idx = big ? new Uint32Array(src) : new Uint16Array(src);
    const ix = addAcc(idx, 'SCALAR', big ? 5125 : 5123, src.length, 34963);
    meshes.push({ name: n.name, primitives: [{ attributes: attrs, indices: ix, material: matIndex(n.material) }] });
    const node = { name: n.name, mesh: meshes.length - 1 };
    if (n.translation) node.translation = n.translation;
    if (n.rotation) node.rotation = n.rotation;
    gnodes.push(node);
  });
  gnodes[0].children = baked.map((_, i) => i + 1);

  const imgViews = [images.albedo, images.orm, images.normal].map((png) => addBytes(png));
  const imagesJson = imgViews.map((bufferView) => ({ bufferView, mimeType: 'image/png' }));
  const texJson = [
    { sampler: 0, source: 0 },
    { sampler: 1, source: 1 },
    { sampler: 1, source: 2 },
  ];
  const samplers = [
    { magFilter: 9729, minFilter: 9987, wrapS: 33071, wrapT: 33071 },
    { magFilter: 9729, minFilter: 9987, wrapS: 33071, wrapT: 33071 },
  ];
  const materials = used.map((name) => MAT[name]());
  const json = {
    asset: { version: '2.0', generator: 'BIRCO ModelForge town-kit 2.0.0' },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes: gnodes,
    meshes,
    materials,
    textures: texJson,
    images: imagesJson,
    samplers,
    accessors,
    bufferViews,
    buffers: [{ byteLength: binLen }],
  };
  let js = Buffer.from(JSON.stringify(json));
  const jp = pad4(js.length) - js.length;
  if (jp) js = Buffer.concat([js, Buffer.alloc(jp, 0x20)]);
  const bb = Buffer.concat(bin);
  const total = 12 + 8 + js.length + 8 + bb.length;
  const head = Buffer.alloc(12);
  head.writeUInt32LE(0x46546c67, 0);
  head.writeUInt32LE(2, 4);
  head.writeUInt32LE(total, 8);
  const jh = Buffer.alloc(8);
  jh.writeUInt32LE(js.length, 0);
  jh.writeUInt32LE(0x4e4f534a, 4);
  const bh = Buffer.alloc(8);
  bh.writeUInt32LE(bb.length, 0);
  bh.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([head, jh, js, bh, bb]);
}

export { THREE };
