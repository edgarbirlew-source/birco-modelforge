/**
 * Binary glTF assembly for ModelForge's static, self-contained review exports.
 * One file, separate named asset and level roots, unchanged input binary chunks.
 * Identity for approvals remains the source candidate revision, not the kit hash.
 */
import { createHash } from 'node:crypto';
const arrays = ['nodes', 'meshes', 'materials', 'textures', 'images', 'samplers', 'accessors', 'bufferViews'];
const stableId = /^[a-z0-9_-]+$/;
const levelId = /^lod[0-9]+$/;
const shaPattern = /^[0-9a-f]{64}$/;
const allowedMaterialExtensions = new Set(['KHR_materials_clearcoat']);

function pad(b, fill = 0) {
  return b.length % 4 ? Buffer.concat([b, Buffer.alloc(4 - b.length % 4, fill)]) : b;
}

function parseGlb(input, expectedSha, id) {
  if (!Buffer.isBuffer(input) || !shaPattern.test(expectedSha)
      || createHash('sha256').update(input).digest('hex') !== expectedSha) {
    throw new Error('Source hash mismatch: ' + id);
  }
  if (input.length < 28 || input.toString('ascii', 0, 4) !== 'glTF'
      || input.readUInt32LE(4) !== 2 || input.readUInt32LE(8) !== input.length) {
    throw new Error('Invalid GLB header: ' + id);
  }
  const docLength = input.readUInt32LE(12), binHeader = 20 + docLength;
  if (!docLength || docLength % 4 || binHeader + 8 > input.length
      || input.toString('ascii', 16, 20) !== 'JSON'
      || input.toString('ascii', binHeader + 4, binHeader + 8) !== 'BIN\0') {
    throw new Error('Expected embedded JSON and BIN: ' + id);
  }
  const binLength = input.readUInt32LE(binHeader);
  if (binLength % 4 || binHeader + binLength + 8 !== input.length) {
    throw new Error('Invalid embedded BIN length: ' + id);
  }
  const d = JSON.parse(input.toString('utf8', 20, binHeader));
  if ([...d.extensionsUsed || [], ...d.extensionsRequired || []].some(name => !allowedMaterialExtensions.has(name)) || d.extensions
      || d.skins?.length || d.animations?.length || d.cameras?.length || d.asset?.version !== '2.0') {
    throw new Error('Unsupported extended or rigged source: ' + id);
  }
  const source = d.buffers?.[0];
  if (d.buffers?.length !== 1 || !source || 'uri' in source || !Number.isInteger(source.byteLength)
      || source.byteLength <= 0 || source.byteLength > binLength || binLength - source.byteLength > 3) {
    throw new Error('Expected one valid embedded GLB buffer: ' + id);
  }
  const scene = d.scenes?.[d.scene ?? 0];
  if (!scene?.nodes?.length) throw new Error('Missing default scene content: ' + id);
  return { d, scene, bytes: input.subarray(binHeader + 8, binHeader + 8 + source.byteLength) };
}

function remap(record, kind, offsets, binaryOffset) {
  const reject = obj => { if (obj?.extensions) throw new Error('Unhandled GLB extension'); };
  const shift = (obj, key, dest) => {
    if (obj && Object.hasOwn(obj, key)) obj[key] += offsets[dest];
  };
  if (kind !== 'materials') reject(record);
  if (kind === 'nodes') {
    if ('skin' in record || 'camera' in record) throw new Error('Skin/camera not supported');
    shift(record, 'mesh', 'meshes');
    if (record.children) record.children = record.children.map(n => n + offsets.nodes);
  } else if (kind === 'meshes') {
    for (const p of record.primitives) {
      reject(p);
      shift(p, 'indices', 'accessors');
      shift(p, 'material', 'materials');
      for (const attr of [p.attributes, ...(p.targets || [])]) {
        for (const key of Object.keys(attr)) shift(attr, key, 'accessors');
      }
    }
  } else if (kind === 'materials') {
    const pbr = record.pbrMetallicRoughness;
    reject(pbr);
    if (Object.keys(record.extensions || {}).some(name => !allowedMaterialExtensions.has(name))) throw new Error('Unhandled GLB material extension');
    const clearcoat = record.extensions?.KHR_materials_clearcoat;
    for (const tex of [record.emissiveTexture, record.normalTexture, record.occlusionTexture,
      pbr?.baseColorTexture, pbr?.metallicRoughnessTexture, clearcoat?.clearcoatTexture,
      clearcoat?.clearcoatRoughnessTexture, clearcoat?.clearcoatNormalTexture]) {
      reject(tex);
      shift(tex, 'index', 'textures');
    }
  } else if (kind === 'textures') {
    shift(record, 'sampler', 'samplers');
    shift(record, 'source', 'images');
  } else if (kind === 'images') {
    if ('uri' in record) throw new Error('Images must be embedded in bufferViews');
    shift(record, 'bufferView', 'bufferViews');
  } else if (kind === 'accessors') {
    shift(record, 'bufferView', 'bufferViews');
    shift(record.sparse?.indices, 'bufferView', 'bufferViews');
    shift(record.sparse?.values, 'bufferView', 'bufferViews');
  } else if (kind === 'bufferViews') {
    if (record.buffer !== 0) throw new Error('Source must use buffer 0');
    record.byteOffset = (record.byteOffset || 0) + binaryOffset;
  }
  return record;
}

function chunk(name, bytes) {
  const header = Buffer.alloc(8);
  header.writeUInt32LE(bytes.length, 0);
  header.write(name, 4, 4, 'ascii');
  return [header, bytes];
}

/** Input {id,title,members:[{id,title,version,revision?,levels:[{id,bytes,sha256}]}]}.
 * With gallery=true, only the wrapper nodes translate for a scene-kit grid.
 * With gallery=false, wrapper transforms remain identity (viewer isolates member + level).
 * Output Buffer; glTF top-level extras.modelForgeKit indexes each member/level node.
 */
export function packStaticKit({ id, title, members }, { gallery = false, spacing = 1.5 } = {}) {
  if (!stableId.test(id) || !Array.isArray(members) || members.length < 2
      || new Set(members.map(m => m.id)).size !== members.length) {
    throw new Error('Kit requires a stable ID and multiple distinct members');
  }
  if (!Number.isFinite(spacing) || spacing <= 0) throw new Error('Kit spacing must be positive');
  const index = { id, version: 1, members: [] };
  const rootNodes = [];
  const out = { asset: { version: '2.0', generator: 'ModelForge static kit packer' }, scene: 0,
    scenes: [{ name: title, nodes: rootNodes }], extras: { modelForgeKit: index },
    ...Object.fromEntries(arrays.map(name => [name, []])) };
  const binaries = [], used = new Set(), required = new Set();
  let len = 0;
  for (const [col, member] of members.entries()) {
    const { id: assetId, title: label, version, revision, levels } = member;
    if (!stableId.test(assetId) || !Array.isArray(levels) || !levels.length
        || new Set(levels.map(l => l.id)).size !== levels.length) {
      throw new Error('Invalid member ID or levels: ' + assetId);
    }
    const info = { assetId, title: label, version, ...(revision ? { revision } : {}) };
    const parent = out.nodes.length, children = [];
    rootNodes.push(parent);
    const memberIndex = { ...info, levels: [], node: parent };
    index.members.push(memberIndex);
    out.nodes.push({ name: assetId, children, ...(gallery ? { translation: [col * spacing, 0, 0] } : {}),
      extras: { modelForgeMember: info } });
    for (const [row, level] of levels.entries()) {
      const levelName = level.id;
      if (!levelId.test(levelName)) throw new Error('Invalid level ID: ' + levelName);
      const { d, scene, bytes } = parseGlb(level.bytes, level.sha256, assetId + '/' + levelName);
      for (const extension of d.extensionsUsed || []) used.add(extension);
      for (const extension of d.extensionsRequired || []) required.add(extension);
      const levelInfo = { id: levelName, sourceSha256: level.sha256 };
      const child = out.nodes.length;
      children.push(child);
      memberIndex.levels.push({ ...levelInfo, node: child });
      const wrapper = { name: assetId + '__' + levelName, children: [],
        ...(gallery ? { translation: [0, 0, row * spacing] } : {}), extras: { modelForgeLOD: levelInfo } };
      out.nodes.push(wrapper);
      const offsets = Object.fromEntries(arrays.map(key => [key, out[key].length]));
      wrapper.children = scene.nodes.map(n => n + offsets.nodes);
      for (const key of arrays) {
        for (const r of d[key] || []) out[key].push(remap(r, key, offsets, len));
      }
      const aligned = pad(bytes);
      binaries.push(aligned);
      len += aligned.length;
    }
  }
  for (const key of arrays) if (!out[key].length) delete out[key];
  out.buffers = [{ byteLength: len }];
  if (used.size) out.extensionsUsed = [...used].sort();
  if (required.size) out.extensionsRequired = [...required].sort();
  const doc = pad(Buffer.from(JSON.stringify(out)), 32);
  const binHeader = Buffer.alloc(8);
  binHeader.writeUInt32LE(len, 0);
  binHeader.write('BIN\0', 4, 4, 'ascii');
  const header = Buffer.alloc(12);
  header.write('glTF', 0, 4, 'ascii');
  header.writeUInt32LE(2, 4);
  header.writeUInt32LE(28 + doc.length + len, 8);
  return Buffer.concat([header, ...chunk('JSON', doc), binHeader, ...binaries]);
}
