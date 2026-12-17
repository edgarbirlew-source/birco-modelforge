/* global Buffer, CompressionStream, DecompressionStream */
/* ModelForge FBX export (Edgar 2026-12-17, addition 4 of the comparison doc).
 *
 * Turns a GLB into a binary FBX 7.4 file that Blender, Maya and Unreal open:
 *   - every node becomes an FBX Model (bones become LimbNodes with a skeleton attribute),
 *   - skinned meshes get a Skin deformer with one Cluster per bone (weights, bind matrices) and a BindPose,
 *   - morph targets become BlendShape channels (face rigs), keeping their names,
 *   - base colour, normal and emissive maps are embedded in the file,
 *   - animation clips become one AnimationStack each (bone moves and face shape weights).
 *
 * Plain JavaScript, no Blender and no outside service (AGENTS.md: everything runs inside ModelForge).
 * The same module runs in the page (Download FBX) and in Node (host/test-fbx.mjs).
 *
 *   const { bytes, report } = await glbToFbx(glbArrayBuffer, { meshopt, transcodeImage });
 *
 * meshopt: three.js MeshoptDecoder, needed only for files that use EXT_meshopt_compression.
 * loadUri(uri) -> ArrayBuffer: optional, for GLBs whose buffers live in another file.
 * transcodeImage(bytes, mimeType) -> { bytes, mimeType, ext } | null: optional, used to turn WebP into PNG
 * because Unreal and Maya do not read WebP.
 */

const KTIME_PER_SECOND = 46186158000n;
const FPS = 30;
const FBX_VERSION = 7400;
const FILE_ID = [0x28, 0xb3, 0x2a, 0xeb, 0xb6, 0x24, 0xcc, 0xc2, 0xbf, 0xc8, 0xb0, 0x2a, 0xa9, 0x2b, 0xfc, 0xf1];
const TIME_ID = '1970-01-01 10:00:00:000';
const FOOT_ID = [0xfa, 0xbc, 0xab, 0x09, 0xd0, 0xc8, 0xd4, 0x66, 0xb1, 0x76, 0xfb, 0x83, 0x1c, 0xf7, 0x26, 0x7e];
const FOOT_MAGIC = [0xf8, 0x5a, 0x8c, 0x6a, 0xde, 0xf5, 0xd9, 0x7e, 0xec, 0xe9, 0x0c, 0xe3, 0x75, 0x8f, 0x29, 0x0b];

/* ---------------------------------------------------------------- GLB reading */

const COMP = { 5120: [Int8Array, 1, 127], 5121: [Uint8Array, 1, 255], 5122: [Int16Array, 2, 32767], 5123: [Uint16Array, 2, 65535], 5125: [Uint32Array, 4, 0], 5126: [Float32Array, 4, 0] };
const NCOMP = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT2: 4, MAT3: 9, MAT4: 16 };

export function parseGlb(buf) {
  const ab = buf instanceof ArrayBuffer ? buf : buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const dv = new DataView(ab);
  if (dv.getUint32(0, true) !== 0x46546c67) throw new Error('Not a GLB file');
  let off = 12, json = null, bin = null;
  while (off + 8 <= ab.byteLength) {
    const len = dv.getUint32(off, true), type = dv.getUint32(off + 4, true);
    const data = new Uint8Array(ab, off + 8, len);
    if (type === 0x4e4f534a) json = JSON.parse(new TextDecoder().decode(data));
    else if (type === 0x004e4942) bin = data;
    off += 8 + len;
  }
  if (!json) throw new Error('GLB has no JSON chunk');
  return { json, bin };
}

function dataUri(uri) {
  const m = /^data:([^;,]*)(;base64)?,(.*)$/s.exec(uri || '');
  if (!m) return null;
  if (!m[2]) return new TextEncoder().encode(decodeURIComponent(m[3]));
  const s = typeof atob === 'function' ? atob(m[3]) : Buffer.from(m[3], 'base64').toString('binary');
  const out = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

export class Gltf {
  constructor(json, bin, meshopt) {
    this.j = json; this.meshopt = meshopt; this.views = new Map();
    this.buffers = (json.buffers || []).map((b, i) => (i === 0 && !b.uri ? bin : dataUri(b.uri)));
  }
  view(i) {
    if (this.views.has(i)) return this.views.get(i);
    const bv = this.j.bufferViews[i], mo = bv.extensions?.EXT_meshopt_compression;
    let out;
    if (mo) {
      if (!this.meshopt) throw new Error('This file uses meshopt compression and no decoder was given');
      const src = this.buffers[mo.buffer]; if (!src) throw new Error('meshopt source buffer missing');
      out = new Uint8Array(mo.count * mo.byteStride);
      this.meshopt.decodeGltfBuffer(out, mo.count, mo.byteStride, src.subarray(mo.byteOffset || 0, (mo.byteOffset || 0) + mo.byteLength), mo.mode, mo.filter || 'NONE');
    } else {
      const b = this.buffers[bv.buffer]; if (!b) throw new Error('buffer ' + bv.buffer + ' is not inside the GLB');
      out = b.subarray(bv.byteOffset || 0, (bv.byteOffset || 0) + bv.byteLength);
    }
    this.views.set(i, out); return out;
  }
  /* Accessor as a plain JS typed array: Float32Array (normalized ints scaled) or Uint32Array (ints). */
  read(ai, asInt = false) {
    const a = this.j.accessors[ai], n = NCOMP[a.type], [T, size, max] = COMP[a.componentType];
    const out = asInt ? new Uint32Array(a.count * n) : new Float32Array(a.count * n);
    const norm = a.normalized && max;
    const put = (dst, v) => { out[dst] = norm && !asInt ? Math.max(v / max, -1) : v; };
    const fill = (bytes, byteOffset, stride, count, idxOf) => {
      const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      const get = { 5120: o => dv.getInt8(o), 5121: o => dv.getUint8(o), 5122: o => dv.getInt16(o, true), 5123: o => dv.getUint16(o, true), 5125: o => dv.getUint32(o, true), 5126: o => dv.getFloat32(o, true) }[a.componentType];
      for (let i = 0; i < count; i++) { const base = byteOffset + i * stride, d = idxOf(i) * n; for (let k = 0; k < n; k++) put(d + k, get(base + k * size)); }
    };
    if (a.bufferView !== undefined) {
      const bv = this.j.bufferViews[a.bufferView], mo = bv.extensions?.EXT_meshopt_compression;
      const stride = (mo ? mo.byteStride : bv.byteStride) || size * n;
      fill(this.view(a.bufferView), a.byteOffset || 0, stride, a.count, i => i);
    }
    if (a.sparse) {
      const s = a.sparse, ic = COMP[s.indices.componentType];
      const ib = this.view(s.indices.bufferView), idv = new DataView(ib.buffer, ib.byteOffset, ib.byteLength), io = s.indices.byteOffset || 0;
      const idx = i => ic[1] === 1 ? idv.getUint8(io + i) : ic[1] === 2 ? idv.getUint16(io + i * 2, true) : idv.getUint32(io + i * 4, true);
      fill(this.view(s.values.bufferView), s.values.byteOffset || 0, size * n, s.count, idx);
    }
    return { array: out, n, count: a.count };
  }
  image(ii) {
    const im = this.j.images[ii];
    if (im.bufferView !== undefined) return { bytes: this.view(im.bufferView).slice(), mimeType: im.mimeType || 'image/png' };
    const d = dataUri(im.uri); if (d) return { bytes: d, mimeType: /^data:([^;,]*)/.exec(im.uri)[1] || 'image/png' };
    return null;
  }
}

/* ---------------------------------------------------------------- maths (column-major 4x4, like glTF and FBX) */

const I4 = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
function mul(a, b) { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[r + k * 4] * b[k + c * 4]; o[r + c * 4] = s; } return o; }
function compose(t, q, s) {
  const [x, y, z, w] = q, x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
  return [(1 - (yy + zz)) * s[0], (xy + wz) * s[0], (xz - wy) * s[0], 0, (xy - wz) * s[1], (1 - (xx + zz)) * s[1], (yz + wx) * s[1], 0, (xz + wy) * s[2], (yz - wx) * s[2], (1 - (xx + yy)) * s[2], 0, t[0], t[1], t[2], 1];
}
function invert(m) {
  const [a00, a01, a02, a03, a10, a11, a12, a13, a20, a21, a22, a23, a30, a31, a32, a33] = m;
  const b00 = a00 * a11 - a01 * a10, b01 = a00 * a12 - a02 * a10, b02 = a00 * a13 - a03 * a10, b03 = a01 * a12 - a02 * a11, b04 = a01 * a13 - a03 * a11, b05 = a02 * a13 - a03 * a12;
  const b06 = a20 * a31 - a21 * a30, b07 = a20 * a32 - a22 * a30, b08 = a20 * a33 - a23 * a30, b09 = a21 * a32 - a22 * a31, b10 = a21 * a33 - a23 * a31, b11 = a22 * a33 - a23 * a32;
  let det = b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06;
  if (!det) return I4(); det = 1 / det;
  return [(a11 * b11 - a12 * b10 + a13 * b09) * det, (a02 * b10 - a01 * b11 - a03 * b09) * det, (a31 * b05 - a32 * b04 + a33 * b03) * det, (a22 * b04 - a21 * b05 - a23 * b03) * det,
    (a12 * b08 - a10 * b11 - a13 * b07) * det, (a00 * b11 - a02 * b08 + a03 * b07) * det, (a32 * b02 - a30 * b05 - a33 * b01) * det, (a20 * b05 - a22 * b02 + a23 * b01) * det,
    (a10 * b10 - a11 * b08 + a13 * b06) * det, (a01 * b08 - a00 * b10 - a03 * b06) * det, (a30 * b04 - a31 * b02 + a33 * b00) * det, (a21 * b02 - a20 * b04 - a23 * b00) * det,
    (a11 * b07 - a10 * b09 - a12 * b06) * det, (a00 * b09 - a01 * b07 + a02 * b06) * det, (a31 * b01 - a30 * b03 - a32 * b00) * det, (a20 * b03 - a21 * b01 + a22 * b00) * det];
}
const DEG = 180 / Math.PI;
/* Rotation part of m (scale removed) to FBX eEulerXYZ degrees: R = Rz * Ry * Rx. */
function eulerFromMatrix(m, sx = 1, sy = 1, sz = 1) {
  const r00 = m[0] / sx, r10 = m[1] / sx, r20 = m[2] / sx, r11 = m[5] / sy, r21 = m[6] / sy, r12 = m[9] / sz, r22 = m[10] / sz;
  const y = Math.asin(Math.max(-1, Math.min(1, -r20)));
  if (Math.abs(r20) < 0.9999999) return [Math.atan2(r21, r22) * DEG, y * DEG, Math.atan2(r10, r00) * DEG];
  return [Math.atan2(-r12, r11) * DEG, y * DEG, 0];
}
const eulerFromQuat = q => eulerFromMatrix(compose([0, 0, 0], q, [1, 1, 1]));
function decompose(m) {
  let sx = Math.hypot(m[0], m[1], m[2]); const sy = Math.hypot(m[4], m[5], m[6]), sz = Math.hypot(m[8], m[9], m[10]);
  const det = m[0] * (m[5] * m[10] - m[9] * m[6]) - m[4] * (m[1] * m[10] - m[9] * m[2]) + m[8] * (m[1] * m[6] - m[5] * m[2]);
  if (det < 0) sx = -sx;
  return { t: [m[12], m[13], m[14]], r: eulerFromMatrix(m, sx || 1, sy || 1, sz || 1), s: [sx, sy, sz] };
}
/* Keep a key's euler close to the previous key's (no 360 jumps, pick the closer of the two equivalent solutions). */
function unwrapEuler(prev, e) {
  const near = (p, v) => v + 360 * Math.round((p - v) / 360);
  const a = e.map((v, i) => near(prev[i], v));
  const b = [e[0] + 180, 180 - e[1], e[2] + 180].map((v, i) => near(prev[i], v));
  const d = x => x.reduce((s, v, i) => s + Math.abs(v - prev[i]), 0);
  return d(b) < d(a) ? b : a;
}
function slerp(a, b, t) {
  let [ax, ay, az, aw] = a, [bx, by, bz, bw] = b, c = ax * bx + ay * by + az * bz + aw * bw;
  if (c < 0) { c = -c; bx = -bx; by = -by; bz = -bz; bw = -bw; }
  let k0 = 1 - t, k1 = t;
  if (c < 0.9995) { const o = Math.acos(c), so = Math.sin(o); k0 = Math.sin((1 - t) * o) / so; k1 = Math.sin(t * o) / so; }
  const q = [ax * k0 + bx * k1, ay * k0 + by * k1, az * k0 + bz * k1, aw * k0 + bw * k1], l = Math.hypot(...q) || 1;
  return q.map(v => v / l);
}

/* ---------------------------------------------------------------- FBX node tree + binary writer */

const node = (name, props = [], children = []) => ({ name, props, children });
const S = v => ['S', v];
const I = v => ['I', v | 0];
const D = v => ['D', +v];
const L = v => ['L', BigInt(v)];
const C = v => ['C', v ? 1 : 0];
const R = v => ['R', v];
const ARR = { d: Float64Array, f: Float32Array, i: Int32Array, l: BigInt64Array };
const arr = (t, v) => [t, v instanceof ARR[t] ? v : ARR[t].from(v)];
const leaf = (name, ...props) => node(name, props);
const objName = (name, cls) => String(name || '').replace(/\0/g, '') + '\x00\x01' + cls;

/* Properties70 entry. type decides how the values are stored. */
function P(name, type, label, flags, ...vals) {
  const props = [S(name), S(type), S(label), S(flags)];
  for (const v of vals) {
    if (typeof v === 'string') props.push(S(v));
    else if (typeof v === 'bigint' || type === 'KTime') props.push(L(v));
    else if (['bool', 'int', 'Integer', 'enum', 'Visibility Inheritance'].includes(type)) props.push(I(v));
    else props.push(D(v));
  }
  return node('P', props);
}
const P70 = (...ps) => node('Properties70', [], ps);

async function deflate(u8) {
  if (typeof CompressionStream !== 'function') return null;
  const cs = new CompressionStream('deflate');
  const out = new Response(new Blob([u8]).stream().pipeThrough(cs)).arrayBuffer();
  return new Uint8Array(await out);
}

/* Arrays bigger than this are zlib-compressed (as Blender and the FBX SDK write them); small ones are stored plain.
   All compressions run at once: in a busy page every stream step waits for the next frame, so one at a time with
   thousands of small curves took minutes. */
const COMPRESS_OVER = 16384;

function prepare(n, jobs) {
  for (const p of n.props) {
    if (!'dfil'.includes(p[0]) || p.length > 2) continue;
    const raw = new Uint8Array(p[1].buffer, p[1].byteOffset, p[1].byteLength);
    p.push(p[1].length, 0, raw);
    if (raw.byteLength > COMPRESS_OVER) jobs.push(deflate(raw).then(z => { if (z && z.byteLength < raw.byteLength) { p[3] = 1; p[4] = z; } }));
  }
  for (const c of n.children) prepare(c, jobs);
}
const enc = new TextEncoder();
function propSize(p) {
  switch (p[0]) {
    case 'Y': return 3; case 'C': return 2; case 'I': case 'F': return 5; case 'D': case 'L': return 9;
    case 'S': return 5 + (p.bytes ||= enc.encode(p[1])).byteLength;
    case 'R': return 5 + p[1].byteLength;
    default: return 13 + p[4].byteLength;
  }
}
function nodeSize(n) {
  n.nameBytes ||= enc.encode(n.name);
  n.propLen = n.props.reduce((s, p) => s + propSize(p), 0);
  n.size = 13 + n.nameBytes.byteLength + n.propLen + n.children.reduce((s, c) => s + nodeSize(c), 0) + (n.children.length || !n.props.length || n.block ? 13 : 0);
  return n.size;
}
class Out {
  constructor(size) { this.u8 = new Uint8Array(size); this.dv = new DataView(this.u8.buffer); this.o = 0; }
  u32(v) { this.dv.setUint32(this.o, v, true); this.o += 4; }
  bytes(b) { this.u8.set(b, this.o); this.o += b.byteLength; }
}
function writeNode(w, n) {
  const end = w.o + n.size;
  w.u32(end); w.u32(n.props.length); w.u32(n.propLen); w.u8[w.o++] = n.nameBytes.byteLength; w.bytes(n.nameBytes);
  for (const p of n.props) {
    w.u8[w.o++] = p[0].charCodeAt(0);
    switch (p[0]) {
      case 'C': w.u8[w.o++] = p[1]; break;
      case 'Y': w.dv.setInt16(w.o, p[1], true); w.o += 2; break;
      case 'I': w.dv.setInt32(w.o, p[1], true); w.o += 4; break;
      case 'F': w.dv.setFloat32(w.o, p[1], true); w.o += 4; break;
      case 'D': w.dv.setFloat64(w.o, p[1], true); w.o += 8; break;
      case 'L': w.dv.setBigInt64(w.o, p[1], true); w.o += 8; break;
      case 'S': w.u32(p.bytes.byteLength); w.bytes(p.bytes); break;
      case 'R': w.u32(p[1].byteLength); w.bytes(p[1]); break;
      default: w.u32(p[2]); w.u32(p[3]); w.u32(p[4].byteLength); w.bytes(p[4]);
    }
  }
  for (const c of n.children) writeNode(w, c);
  if (n.children.length || !n.props.length || n.block) { w.u8.fill(0, w.o, w.o + 13); w.o += 13; }
  if (w.o !== end) throw new Error('FBX writer size mismatch in ' + n.name);
}
export async function encodeFbx(top) {
  const jobs = []; for (const n of top) prepare(n, jobs);
  await Promise.all(jobs);
  const body = top.reduce((s, n) => s + nodeSize(n), 0);
  const head = 27, afterNull = head + body + 13;
  const pad = ((afterNull + 16 + 4 + 15) & ~15) - (afterNull + 16 + 4) || 16;
  const w = new Out(afterNull + 16 + 4 + pad + 4 + 120 + 16);
  w.bytes(enc.encode('Kaydara FBX Binary  \0')); w.u8[w.o++] = 0x1a; w.u8[w.o++] = 0; w.u32(FBX_VERSION);
  for (const n of top) writeNode(w, n);
  w.o += 13;
  w.bytes(Uint8Array.from(FOOT_ID)); w.o += 4 + pad; w.u32(FBX_VERSION); w.o += 120; w.bytes(Uint8Array.from(FOOT_MAGIC));
  return w.u8;
}

/* ---------------------------------------------------------------- GLB -> FBX scene */

export async function glbToFbx(glb, opts = {}) {
  const { json: j, bin } = parseGlb(glb);
  if (opts.meshopt?.ready) await opts.meshopt.ready;
  const g = new Gltf(j, bin, opts.meshopt);
  for (const [i, b] of (j.buffers || []).entries()) {   /* a GLB may point at a second file (e.g. a shared talking-head buffer) */
    if (g.buffers[i] || !b.uri || b.extensions?.EXT_meshopt_compression?.fallback) continue;
    if (!opts.loadUri) throw new Error('This GLB uses an outside file (' + b.uri + ') and it could not be loaded');
    g.buffers[i] = new Uint8Array(await opts.loadUri(b.uri));
  }
  const report = { models: 0, bones: 0, meshes: 0, skinnedMeshes: 0, clusters: 0, triangles: 0, vertices: 0, shapes: [], materials: 0, textures: 0, clips: [], warnings: [] };
  const warn = m => { if (!report.warnings.includes(m)) report.warnings.push(m); };
  for (const e of j.extensionsRequired || []) if (!['EXT_meshopt_compression', 'KHR_mesh_quantization', 'EXT_texture_webp', 'KHR_materials_unlit'].includes(e)) warn('Extension ' + e + ' is not carried into the FBX');
  if (j.extensionsUsed?.includes('KHR_draco_mesh_compression')) throw new Error('Draco-compressed GLB files are not supported yet');

  let nextId = 1000000n;
  const id = () => nextId++;
  const objects = [], conns = [], counts = {};
  const add = (n, type) => { objects.push(n); counts[type] = (counts[type] || 0) + 1; return n; };
  const OO = (c, p) => conns.push(node('C', [S('OO'), L(c), L(p)]));
  const OP = (c, p, prop) => conns.push(node('C', [S('OP'), L(c), L(p), S(prop)]));

  const nodes = j.nodes || [];
  const scene = j.scenes?.[j.scene ?? 0];
  const roots = scene ? scene.nodes : nodes.map((_, i) => i).filter(i => !nodes.some(n => n.children?.includes(i)));
  const parent = new Map(); nodes.forEach((n, i) => (n.children || []).forEach(c => parent.set(c, i)));
  const local = n => n.matrix ? n.matrix.slice() : compose(n.translation || [0, 0, 0], n.rotation || [0, 0, 0, 1], n.scale || [1, 1, 1]);
  const worldCache = new Map();
  const world = i => { if (!worldCache.has(i)) { const p = parent.get(i); worldCache.set(i, p === undefined ? local(nodes[i]) : mul(world(p), local(nodes[i]))); } return worldCache.get(i); };
  const joints = new Set(); (j.skins || []).forEach(s => s.joints.forEach(k => joints.add(k)));
  /* Skin bind analysis. When every joint's rest pose matches its inverse bind matrix up to one shared matrix M
     (gltfpack folds its position de-quantization scale into M), M is baked into the vertices so bones keep clean,
     unscaled bind matrices (Blender and Unreal dislike scaled bones). When the file's rest pose is not its bind pose,
     the bones are written in the bind pose (so every importer agrees on the rest) and every clip keys all of those
     bones, so the motion still matches the GLB exactly. */
  const skinInfo = (j.skins || []).map(skin => {
    const ibm = skin.inverseBindMatrices !== undefined ? g.read(skin.inverseBindMatrices).array : null;
    const Ms = skin.joints.map((jn, k) => ibm ? mul(world(jn), Array.from(ibm.subarray(k * 16, k * 16 + 16))) : I4());
    const scale = Math.max(1e-9, ...Ms[0].map(Math.abs));
    const clean = Ms.every(M => M.every((v, e) => Math.abs(v - Ms[0][e]) <= 1e-4 * scale));
    const bake = clean && Ms[0].some((v, e) => Math.abs(v - I4()[e]) > 1e-7) ? Ms[0] : null;
    const link = skin.joints.map((jn, k) => clean || !ibm ? world(jn) : invert(Array.from(ibm.subarray(k * 16, k * 16 + 16))));
    return { ibm, clean, bake, link };
  });
  const bindWorld = new Map();
  (j.skins || []).forEach((skin, si) => { if (!skinInfo[si].clean) skin.joints.forEach((jn, k) => { if (!bindWorld.has(jn)) bindWorld.set(jn, skinInfo[si].link[k]); }); });
  const bindWorldOf = i => bindWorld.get(i) || (parent.has(i) ? mul(bindWorldOf(parent.get(i)), local(nodes[i])) : local(nodes[i]));
  const bindLocal = i => !bindWorld.has(i) ? local(nodes[i]) : parent.has(i) ? mul(invert(bindWorldOf(parent.get(i))), bindWorld.get(i)) : bindWorld.get(i);
  if (bindWorld.size) warn('The rest pose in this GLB is not its bind pose; the FBX bones are in the bind pose and every clip keys them');
  const used = new Set(); const nameOf = i => { let b = nodes[i].name || ('node_' + i), n = b, k = 1; while (used.has(n)) n = b + '_' + (++k); used.add(n); return n; };

  /* materials + textures */
  const texCache = new Map();
  const texture = async (ti, role) => {
    if (ti === undefined) return null;
    const key = ti + ':' + role; if (texCache.has(key)) return texCache.get(key);
    const t = j.textures[ti], src = t.extensions?.EXT_texture_webp?.source ?? t.source;
    let img = src === undefined ? null : g.image(src);
    if (!img) { warn('A texture could not be read and was left out'); texCache.set(key, null); return null; }
    if (img.mimeType === 'image/webp') {
      const tr = opts.transcodeImage ? await opts.transcodeImage(img.bytes, img.mimeType).catch(() => null) : null;
      if (tr) img = tr; else warn('WebP textures were kept as WebP; Unreal and Maya cannot read WebP');
    }
    if (t.extensions?.KHR_texture_transform) warn('Texture offsets/scales (KHR_texture_transform) are not carried over');
    const ext = img.ext || ({ 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp', 'image/ktx2': 'ktx2' }[img.mimeType] || 'png');
    const name = (j.images[src].name || ('texture_' + src)).replace(/[^\w.-]+/g, '_').replace(/\.(png|jpe?g|webp)$/i, '') + '.' + ext;
    const vid = id(), tid = id();
    add(node('Video', [L(vid), S(objName(name, 'Video')), S('Clip')], [
      leaf('Type', S('Clip')), P70(P('Path', 'KString', 'XRefUrl', '', name)), leaf('UseMipMap', I(0)),
      leaf('Filename', S(name)), leaf('RelativeFilename', S(name)), leaf('Content', R(img.bytes))]), 'Video');
    add(node('Texture', [L(tid), S(objName(name, 'Texture')), S('')], [
      leaf('Type', S('TextureVideoClip')), leaf('Version', I(202)), leaf('TextureName', S(objName(name, 'Texture'))),
      P70(P('UseMaterial', 'bool', '', '', 1), P('UVSet', 'KString', '', '', 'UVMap')),
      leaf('Media', S(objName(name, 'Video'))), leaf('FileName', S(name)), leaf('RelativeFilename', S(name)),
      leaf('ModelUVTranslation', D(0), D(0)), leaf('ModelUVScaling', D(1), D(1)), leaf('Texture_Alpha_Source', S('None')), leaf('Cropping', I(0), I(0), I(0), I(0))]), 'Texture');
    OO(vid, tid); report.textures++;
    texCache.set(key, tid); return tid;
  };
  const matIds = new Map();
  const material = async mi => {
    const k = mi ?? -1; if (matIds.has(k)) return matIds.get(k);
    const m = mi === undefined ? { name: 'Default' } : j.materials[mi], pbr = m.pbrMetallicRoughness || {};
    const bc = pbr.baseColorFactor || [1, 1, 1, 1], em = m.emissiveFactor || [0, 0, 0], rough = pbr.roughnessFactor ?? 1, metal = pbr.metallicFactor ?? 1;
    const mid = id(), name = m.name || ('material_' + k);
    add(node('Material', [L(mid), S(objName(name, 'Material')), S('')], [
      leaf('Version', I(102)), leaf('ShadingModel', S('Phong')), leaf('MultiLayer', I(0)),
      P70(P('DiffuseColor', 'Color', '', 'A', bc[0], bc[1], bc[2]), P('DiffuseFactor', 'Number', '', 'A', 1),
        P('TransparencyFactor', 'Number', '', 'A', 1 - bc[3]), P('Opacity', 'double', 'Number', '', bc[3]),
        P('EmissiveColor', 'Color', '', 'A', em[0], em[1], em[2]), P('EmissiveFactor', 'Number', '', 'A', m.extensions?.KHR_materials_emissive_strength?.emissiveStrength ?? 1),
        P('SpecularColor', 'Color', '', 'A', 1, 1, 1), P('SpecularFactor', 'Number', '', 'A', 0.5 * (1 - rough)),
        P('ShininessExponent', 'Number', '', 'A', Math.max(2, 2 / Math.max(rough * rough, 1e-4) - 2) > 1024 ? 1024 : Math.max(2, 2 / Math.max(rough * rough, 1e-4) - 2)),
        P('ReflectionFactor', 'Number', '', 'A', metal))]), 'Material');
    report.materials++;
    matIds.set(k, mid);
    const bt = await texture(pbr.baseColorTexture?.index, 'base'); if (bt) OP(bt, mid, 'DiffuseColor');
    const nt = await texture(m.normalTexture?.index, 'normal'); if (nt) OP(nt, mid, 'NormalMap');
    const et = await texture(m.emissiveTexture?.index, 'emissive'); if (et) OP(et, mid, 'EmissiveColor');
    if (pbr.metallicRoughnessTexture || m.occlusionTexture) warn('Metal/roughness and occlusion maps are not carried over (FBX has no standard slot for them)');
    return mid;
  };

  /* models */
  const modelId = new Map();      // glTF node -> FBX model id (its place in the hierarchy)
  const shapeChannels = new Map(); // glTF node -> [channel ids] for weight animation
  const bindPose = [];             // [model id, global matrix]
  const rootId = 0n;

  const makeModel = (name, type, m, parentId) => {
    const mid = id(), { t, r, s } = decompose(m);
    add(node('Model', [L(mid), S(objName(name, 'Model')), S(type)], [
      leaf('Version', I(232)),
      P70(P('RotationActive', 'bool', '', '', 1), P('InheritType', 'enum', '', '', 1), P('ScalingMax', 'Vector3D', 'Vector', '', 0, 0, 0), P('DefaultAttributeIndex', 'int', 'Integer', '', 0),
        P('Lcl Translation', 'Lcl Translation', '', 'A', ...t), P('Lcl Rotation', 'Lcl Rotation', '', 'A', ...r), P('Lcl Scaling', 'Lcl Scaling', '', 'A', ...s)),
      leaf('MultiLayer', I(0)), leaf('MultiTake', I(0)), leaf('Shading', C(1)), leaf('Culling', S('CullingOff'))]), 'Model');
    OO(mid, parentId); report.models++;
    if (type === 'LimbNode' || type === 'Null') {
      const aid = id();
      add(node('NodeAttribute', [L(aid), S(objName(name, 'NodeAttribute')), S(type)], type === 'LimbNode'
        ? [P70(P('Size', 'double', 'Number', '', 1)), leaf('TypeFlags', S('Skeleton'))] : [leaf('TypeFlags', S('Null'))]), 'NodeAttribute');
      OO(aid, mid);
    }
    return mid;
  };

  /* One FBX geometry from all primitives of a glTF mesh, welded so the surface is connected in Blender/Maya. */
  const buildGeometry = async (meshIndex, name, skin, nodeIndex, bake) => {
    const mesh = j.meshes[meshIndex];
    const pos = [], nrm = [], uv = [], col = [], jnt = [], wgt = [], tgt = [], tris = [], polyMat = [];
    let base = 0, hasN = false, hasUV = false, hasC = false;
    const nT = Math.max(0, ...mesh.primitives.map(p => p.targets?.length || 0));
    for (let t = 0; t < nT; t++) tgt.push({ p: [], n: [] });
    const mats = [];
    for (const prim of mesh.primitives) {
      const mode = prim.mode ?? 4;
      if (![4, 5, 6].includes(mode)) { warn('Points and lines are left out of the FBX'); continue; }
      const A = prim.attributes; if (A.POSITION === undefined) continue;
      const P_ = g.read(A.POSITION), cnt = P_.count;
      const N = A.NORMAL !== undefined ? g.read(A.NORMAL) : null, T = A.TEXCOORD_0 !== undefined ? g.read(A.TEXCOORD_0) : null, Co = A.COLOR_0 !== undefined ? g.read(A.COLOR_0) : null;
      const J = skin && A.JOINTS_0 !== undefined ? g.read(A.JOINTS_0, true) : null, W = skin && A.WEIGHTS_0 !== undefined ? g.read(A.WEIGHTS_0) : null;
      const J1 = skin && A.JOINTS_1 !== undefined ? g.read(A.JOINTS_1, true) : null, W1 = skin && A.WEIGHTS_1 !== undefined ? g.read(A.WEIGHTS_1) : null;
      for (let v = 0; v < cnt; v++) {
        pos.push(P_.array[v * 3], P_.array[v * 3 + 1], P_.array[v * 3 + 2]);
        if (N) { hasN = true; nrm.push(N.array[v * 3], N.array[v * 3 + 1], N.array[v * 3 + 2]); } else nrm.push(0, 0, 0);
        if (T) { hasUV = true; uv.push(T.array[v * 2], 1 - T.array[v * 2 + 1]); } else uv.push(0, 0);
        if (Co) { hasC = true; for (let k = 0; k < 4; k++) col.push(k < Co.n ? Co.array[v * Co.n + k] : 1); } else col.push(1, 1, 1, 1);
        const js = [], ws = [];
        if (J && W) for (let k = 0; k < 4; k++) { js.push(J.array[v * 4 + k]); ws.push(W.array[v * 4 + k]); }
        if (J1 && W1) for (let k = 0; k < 4; k++) { js.push(J1.array[v * 4 + k]); ws.push(W1.array[v * 4 + k]); }
        jnt.push(js); wgt.push(ws);
      }
      for (let t = 0; t < nT; t++) {
        const tg = prim.targets?.[t] || {};
        const dp = tg.POSITION !== undefined ? g.read(tg.POSITION).array : null, dn = tg.NORMAL !== undefined ? g.read(tg.NORMAL).array : null;
        for (let k = 0; k < cnt * 3; k++) { tgt[t].p.push(dp ? dp[k] : 0); tgt[t].n.push(dn ? dn[k] : 0); }
      }
      let idx = prim.indices !== undefined ? Array.from(g.read(prim.indices, true).array) : Array.from({ length: cnt }, (_, i) => i);
      if (mode === 5) { const o = []; for (let i = 0; i + 2 < idx.length; i++) o.push(...(i % 2 ? [idx[i + 1], idx[i], idx[i + 2]] : [idx[i], idx[i + 1], idx[i + 2]])); idx = o; }
      if (mode === 6) { const o = []; for (let i = 1; i + 1 < idx.length; i++) o.push(idx[0], idx[i], idx[i + 1]); idx = o; }
      const mslot = mats.length; mats.push(await material(prim.material));
      for (let i = 0; i + 2 < idx.length; i += 3) { tris.push(idx[i] + base, idx[i + 1] + base, idx[i + 2] + base); polyMat.push(mslot); }
      base += cnt;
    }
    if (!tris.length) return null;
    /* weld: same position, same weights, same shape deltas -> one control point */
    const f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer), bits = v => { f32[0] = v; return u32[0]; };
    const remap = new Int32Array(base), keyToCp = new Map(), cps = [];
    for (let v = 0; v < base; v++) {
      let k = bits(pos[v * 3]) + ',' + bits(pos[v * 3 + 1]) + ',' + bits(pos[v * 3 + 2]);
      if (skin) k += '|' + jnt[v].map((x, i) => wgt[v][i] > 0 ? x + ':' + bits(wgt[v][i]) : '').join(',');
      if (nT) { let h = 2166136261; for (const t of tgt) for (let c = 0; c < 3; c++) { h ^= bits(t.p[v * 3 + c]); h = Math.imul(h, 16777619); } k += '#' + (h >>> 0); }
      let cp = keyToCp.get(k); if (cp === undefined) { cp = cps.length; cps.push(v); keyToCp.set(k, cp); }
      remap[v] = cp;
    }
    if (bake) {
      const B = bake, Ni = invert(B), lin = (x, y, z) => [B[0] * x + B[4] * y + B[8] * z, B[1] * x + B[5] * y + B[9] * z, B[2] * x + B[6] * y + B[10] * z];
      for (let v = 0; v < base; v++) {
        const [x, y, z] = lin(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); pos[v * 3] = x + B[12]; pos[v * 3 + 1] = y + B[13]; pos[v * 3 + 2] = z + B[14];
        const a = nrm[v * 3], b = nrm[v * 3 + 1], c = nrm[v * 3 + 2];   /* normals: inverse transpose */
        const nx = Ni[0] * a + Ni[1] * b + Ni[2] * c, ny = Ni[4] * a + Ni[5] * b + Ni[6] * c, nz = Ni[8] * a + Ni[9] * b + Ni[10] * c, l = Math.hypot(nx, ny, nz) || 1;
        nrm[v * 3] = nx / l; nrm[v * 3 + 1] = ny / l; nrm[v * 3 + 2] = nz / l;
        for (const t of tgt) {
          const d = lin(t.p[v * 3], t.p[v * 3 + 1], t.p[v * 3 + 2]); t.p[v * 3] = d[0]; t.p[v * 3 + 1] = d[1]; t.p[v * 3 + 2] = d[2];
          const e = t.n, ex = Ni[0] * e[v * 3] + Ni[1] * e[v * 3 + 1] + Ni[2] * e[v * 3 + 2], ey = Ni[4] * e[v * 3] + Ni[5] * e[v * 3 + 1] + Ni[6] * e[v * 3 + 2], ez = Ni[8] * e[v * 3] + Ni[9] * e[v * 3 + 1] + Ni[10] * e[v * 3 + 2];
          e[v * 3] = ex; e[v * 3 + 1] = ey; e[v * 3 + 2] = ez;
        }
      }
      if (B[0] * (B[5] * B[10] - B[9] * B[6]) - B[4] * (B[1] * B[10] - B[9] * B[2]) + B[8] * (B[1] * B[6] - B[5] * B[2]) < 0) for (let i = 0; i < tris.length; i += 3) { const t = tris[i + 1]; tris[i + 1] = tris[i + 2]; tris[i + 2] = t; }
    }
    const nCp = cps.length, nTri = tris.length / 3;
    const verts = new Float64Array(nCp * 3); cps.forEach((v, c) => { verts[c * 3] = pos[v * 3]; verts[c * 3 + 1] = pos[v * 3 + 1]; verts[c * 3 + 2] = pos[v * 3 + 2]; });
    const pvi = new Int32Array(tris.length), normals = new Float64Array(tris.length * 3), uvIndex = new Int32Array(tris.length);
    const colors = new Float64Array(tris.length * 4);
    for (let i = 0; i < tris.length; i++) {
      const v = tris[i], c = remap[v];
      pvi[i] = i % 3 === 2 ? ~c : c;
      normals[i * 3] = nrm[v * 3]; normals[i * 3 + 1] = nrm[v * 3 + 1]; normals[i * 3 + 2] = nrm[v * 3 + 2];
      uvIndex[i] = v;
      for (let k = 0; k < 4; k++) colors[i * 4 + k] = col[v * 4 + k];
    }
    const layers = [], layerRefs = [];
    if (hasN) { layers.push(node('LayerElementNormal', [I(0)], [leaf('Version', I(101)), leaf('Name', S('')), leaf('MappingInformationType', S('ByPolygonVertex')), leaf('ReferenceInformationType', S('Direct')), leaf('Normals', arr('d', normals))])); layerRefs.push('LayerElementNormal'); }
    if (hasC) { layers.push(node('LayerElementColor', [I(0)], [leaf('Version', I(101)), leaf('Name', S('Col')), leaf('MappingInformationType', S('ByPolygonVertex')), leaf('ReferenceInformationType', S('Direct')), leaf('Colors', arr('d', colors))])); layerRefs.push('LayerElementColor'); }
    if (hasUV) { layers.push(node('LayerElementUV', [I(0)], [leaf('Version', I(101)), leaf('Name', S('UVMap')), leaf('MappingInformationType', S('ByPolygonVertex')), leaf('ReferenceInformationType', S('IndexToDirect')), leaf('UV', arr('d', uv)), leaf('UVIndex', arr('i', uvIndex))])); layerRefs.push('LayerElementUV'); }
    const allSame = polyMat.every(m => m === polyMat[0]);
    layers.push(node('LayerElementMaterial', [I(0)], [leaf('Version', I(101)), leaf('Name', S('')), leaf('MappingInformationType', S(allSame ? 'AllSame' : 'ByPolygon')), leaf('ReferenceInformationType', S('IndexToDirect')), leaf('Materials', arr('i', allSame ? [polyMat[0]] : polyMat))]));
    layerRefs.push('LayerElementMaterial');
    const gid = id();
    add(node('Geometry', [L(gid), S(objName(name, 'Geometry')), S('Mesh')], [
      P70(), leaf('GeometryVersion', I(124)), leaf('Vertices', arr('d', verts)), leaf('PolygonVertexIndex', arr('i', pvi)), ...layers,
      node('Layer', [I(0)], [leaf('Version', I(100)), ...layerRefs.map(t => node('LayerElement', [], [leaf('Type', S(t)), leaf('TypedIndex', I(0))]))])]), 'Geometry');
    report.meshes++; report.triangles += nTri; report.vertices += nCp;

    /* blend shapes (face rigs): one channel per glTF morph target, names from extras.targetNames */
    if (nT) {
      const names = mesh.extras?.targetNames || [];
      const bsId = id(); add(node('Deformer', [L(bsId), S(objName(name, 'Deformer')), S('BlendShape')], [leaf('Version', I(100))]), 'Deformer');
      OO(bsId, gid);
      const weights = nodes[nodeIndex].weights || mesh.weights || [];
      const chans = [];
      for (let t = 0; t < nT; t++) {
        const sname = names[t] || ('shape_' + t);
        const idx = [], dv = [], dn = [];
        for (let c = 0; c < nCp; c++) {
          const v = cps[c], x = tgt[t].p[v * 3], y = tgt[t].p[v * 3 + 1], z = tgt[t].p[v * 3 + 2];
          if (x || y || z) { idx.push(c); dv.push(x, y, z); dn.push(tgt[t].n[v * 3], tgt[t].n[v * 3 + 1], tgt[t].n[v * 3 + 2]); }
        }
        if (!idx.length) { idx.push(0); dv.push(0, 0, 0); dn.push(0, 0, 0); }
        const shId = id(), chId = id();
        add(node('Geometry', [L(shId), S(objName(sname, 'Geometry')), S('Shape')], [leaf('Version', I(100)), leaf('Indexes', arr('i', idx)), leaf('Vertices', arr('d', dv)), leaf('Normals', arr('d', dn))]), 'Geometry');
        add(node('Deformer', [L(chId), S(objName(sname, 'SubDeformer')), S('BlendShapeChannel')], [
          leaf('Version', I(100)), leaf('DeformPercent', D((weights[t] || 0) * 100)), leaf('FullWeights', arr('d', [100])),
          P70(P('DeformPercent', 'Number', '', 'A', (weights[t] || 0) * 100))]), 'Deformer');
        OO(chId, bsId); OO(shId, chId); chans.push(chId); report.shapes.push(sname);
      }
      shapeChannels.set(nodeIndex, chans);
    }
    return { gid, mats, nCp, cps, jnt, wgt };
  };

  /* hierarchy pass: Null / LimbNode / Mesh models in glTF order */
  const deferred = [];
  const visit = (i, parentId) => {
    const n = nodes[i], isJoint = joints.has(i);
    const skinned = n.mesh !== undefined && n.skin !== undefined;
    const ownMesh = n.mesh !== undefined && !skinned && !isJoint;
    const type = isJoint ? 'LimbNode' : ownMesh ? 'Mesh' : 'Null';
    if (skinned && !isJoint && !(n.children || []).length) { deferred.push({ i, parentId: rootId }); return; }   /* glTF ignores a skinned mesh node's own transform */
    const name = nameOf(i), mid = makeModel(name, type, bindLocal(i), parentId);
    modelId.set(i, mid); if (isJoint) report.bones++;
    if (ownMesh) deferred.push({ i, mid, name });
    else if (n.mesh !== undefined) deferred.push({ i, parentId: rootId, attached: true });
    for (const c of n.children || []) visit(c, mid);
  };
  for (const r of roots) visit(r, rootId);

  for (const d of deferred) {
    const n = nodes[d.i];
    const skin = n.skin !== undefined ? j.skins[n.skin] : null;
    let mid = d.mid, name = d.name;
    if (!mid) { name = nameOf(d.i) + (d.attached ? '_mesh' : ''); mid = makeModel(name, 'Mesh', I4(), rootId); if (!d.attached) modelId.set(d.i, mid); }
    const info = skin ? skinInfo[n.skin] : null, bake = info?.bake || null;
    const geo = await buildGeometry(n.mesh, name, skin, d.i, bake);
    if (!geo) continue;
    OO(geo.gid, mid);
    for (const m of geo.mats) OO(m, mid);
    if (skin) {
      report.skinnedMeshes++;
      const skinId = id(); add(node('Deformer', [L(skinId), S(objName(name, 'Deformer')), S('Skin')], [leaf('Version', I(101)), leaf('Link_DeformAcuracy', D(50))]), 'Deformer');
      OO(skinId, geo.gid);
      const per = skin.joints.map(() => ({ idx: [], w: [] }));
      for (let c = 0; c < geo.nCp; c++) {
        const v = geo.cps[c], js = geo.jnt[v], ws = geo.wgt[v], sum = ws.reduce((s, x) => s + x, 0) || 1;
        js.forEach((jj, k) => { if (ws[k] > 0 && per[jj]) { per[jj].idx.push(c); per[jj].w.push(ws[k] / sum); } });
      }
      bindPose.push([mid, I4()]);
      skin.joints.forEach((jn, k) => {
        const boneId = modelId.get(jn); if (boneId === undefined) return;
        const link = info.link[k];
        bindPose.push([boneId, link]);
        if (!per[k].idx.length) return;
        const cid = id();
        add(node('Deformer', [L(cid), S(objName(nodes[jn].name || ('joint_' + jn), 'SubDeformer')), S('Cluster')], [
          leaf('Version', I(100)), leaf('UserData', S(''), S('')), leaf('Indexes', arr('i', per[k].idx)), leaf('Weights', arr('d', per[k].w)),
          leaf('Transform', arr('d', invert(link))), leaf('TransformLink', arr('d', link))]), 'Deformer');
        OO(cid, skinId); OO(boneId, cid); report.clusters++;
      });
    }
  }
  if (bindPose.length) {
    const seen = new Set(), list = bindPose.filter(([m]) => !seen.has(m) && seen.add(m));
    add(node('Pose', [L(id()), S(objName('', 'Pose')), S('BindPose')], [leaf('Type', S('BindPose')), leaf('Version', I(100)), leaf('NbPoseNodes', I(list.length)),
      ...list.map(([m, mat]) => node('PoseNode', [], [leaf('Node', L(m)), leaf('Matrix', arr('d', mat))]))]), 'Pose');
  }

  /* animations: resampled (30 fps plus the GLB's own key times) so every importer sees the same motion (glTF quaternions -> FBX euler degrees) */
  let maxStop = 0n;
  const ktime = s => BigInt(Math.round(s * 46186158)) * 1000n;   /* FBX time: 46186158000 ticks per second */
  const curve = (times, values) => {
    const cid = id();
    add(node('AnimationCurve', [L(cid), S(objName('', 'AnimCurve')), S('')], [
      leaf('Default', D(values[0] || 0)), leaf('KeyVer', I(4008)), leaf('KeyTime', arr('l', times)), leaf('KeyValueFloat', arr('f', values)),
      leaf('KeyAttrFlags', arr('i', [8452])), leaf('KeyAttrDataFloat', arr('f', [0, 0, 0, 0])), leaf('KeyAttrRefCount', arr('i', [values.length]))]), 'AnimationCurve');
    return cid;
  };
  const curveNode = (label, comps, defaults, layer) => {
    const cn = id();
    add(node('AnimationCurveNode', [L(cn), S(objName(label, 'AnimCurveNode')), S('')], [P70(...comps.map((c, k) => P('d|' + c, 'Number', '', 'A', defaults[k])))]), 'AnimationCurveNode');
    OO(cn, layer); return cn;
  };
  (j.animations || []).forEach((an, ai) => {
    const samplers = an.samplers.map(s => ({ t: g.read(s.input).array, v: g.read(s.output).array, interp: s.interpolation || 'LINEAR' }));
    let dur = 0; for (const s of samplers) dur = Math.max(dur, s.t[s.t.length - 1] || 0);
    /* keys on a 30 fps grid plus every key time of the GLB itself, so no pose in the clip is cut off */
    const frames = Math.max(1, Math.round(dur * FPS)), raw = [];
    for (let f = 0; f <= frames; f++) raw.push(Math.min(dur, f / FPS));
    for (const s of samplers) raw.push(...s.t);
    const times = []; for (const t of raw.sort((a, b) => a - b)) if (!times.length || t - times[times.length - 1] > 1e-4) times.push(t);
    const sample = (s, t, n) => {
      const T = s.t, cubic = s.interp === 'CUBICSPLINE', stride = cubic ? n * 3 : n, off = cubic ? n : 0;
      const at = k => Array.from(s.v.subarray(k * stride + off, k * stride + off + n));
      if (t <= T[0]) return at(0);
      if (t >= T[T.length - 1]) return at(T.length - 1);
      let k = 0; while (k < T.length - 2 && T[k + 1] < t) k++;
      if (s.interp === 'STEP') return at(k);
      const u = (t - T[k]) / ((T[k + 1] - T[k]) || 1), a = at(k), b = at(k + 1);
      if (cubic) {
        const dt = T[k + 1] - T[k], u2 = u * u, u3 = u2 * u;
        const ob = Array.from(s.v.subarray(k * stride + 2 * n, k * stride + 3 * n)), ia = Array.from(s.v.subarray((k + 1) * stride, (k + 1) * stride + n));
        const r = a.map((p0, c) => (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * dt * ob[c] + (-2 * u3 + 3 * u2) * b[c] + (u3 - u2) * dt * ia[c]);
        if (n === 4) { const l = Math.hypot(...r) || 1; return r.map(x => x / l); }
        return r;
      }
      return n === 4 ? slerp(a, b, u) : a.map((x, c) => x + (b[c] - x) * u);
    };
    const stackId = id(), layerId = id(), clip = an.name || ('clip_' + ai);
    const kt = times.map(ktime), stop = kt[kt.length - 1];
    if (stop > maxStop) maxStop = stop;
    add(node('AnimationStack', [L(stackId), S(objName(clip, 'AnimStack')), S('')], [P70(P('LocalStart', 'KTime', 'Time', '', 0n), P('LocalStop', 'KTime', 'Time', '', stop), P('ReferenceStart', 'KTime', 'Time', '', 0n), P('ReferenceStop', 'KTime', 'Time', '', stop))]), 'AnimationStack');
    add(Object.assign(node('AnimationLayer', [L(layerId), S(objName('BaseLayer', 'AnimLayer')), S('')], []), { block: true }), 'AnimationLayer');   /* an empty {} block: the FBX SDK and Assimp require it */
    OO(layerId, stackId);
    let any = false;
    const chans = an.channels.map(ch => ({ ni: ch.target.node, path: ch.target.path, s: samplers[ch.sampler] }));
    for (const jn of bindWorld.keys()) for (const path of ['translation', 'rotation', 'scale'])
      if (!chans.some(c => c.ni === jn && c.path === path)) chans.push({ ni: jn, path, s: null });   /* hold the GLB's rest value */
    for (const { ni, path, s } of chans) {
      if (ni === undefined) continue;
      if (path === 'weights') {
        const shapeCh = shapeChannels.get(ni); if (!shapeCh) continue;
        shapeCh.forEach((chId, t) => {
          const vals = times.map(tt => 100 * sample({ ...s, v: s.v, t: s.t }, tt, shapeCh.length)[t]);
          const cn = curveNode('DeformPercent', ['DeformPercent'], [vals[0]], layerId);
          OP(curve(kt, vals), cn, 'd|DeformPercent'); OP(cn, chId, 'DeformPercent'); any = true;
        });
        continue;
      }
      const mid = modelId.get(ni); if (mid === undefined) continue;
      const n = path === 'rotation' ? 4 : 3;
      if (!s) {
        const nd = nodes[ni], c = path === 'translation' ? nd.translation || (nd.matrix ? nd.matrix.slice(12, 15) : [0, 0, 0]) : path === 'scale' ? nd.scale || (nd.matrix ? decompose(nd.matrix).s : [1, 1, 1]) : null;
        const e = c || decompose(local(nd)).r;
        const label = { translation: 'T', rotation: 'R', scale: 'S' }[path], prop = { translation: 'Lcl Translation', rotation: 'Lcl Rotation', scale: 'Lcl Scaling' }[path];
        const cn = curveNode(label, ['X', 'Y', 'Z'], e, layerId);
        ['X', 'Y', 'Z'].forEach((x, k) => OP(curve(kt, kt.map(() => e[k])), cn, 'd|' + x));
        OP(cn, mid, prop); continue;
      }
      let vals = times.map(tt => sample(s, tt, n));
      if (path === 'rotation') { let prev = null; vals = vals.map(q => { const e = eulerFromQuat(q); prev = prev ? unwrapEuler(prev, e) : e; return prev; }); }
      const label = { translation: 'T', rotation: 'R', scale: 'S' }[path], prop = { translation: 'Lcl Translation', rotation: 'Lcl Rotation', scale: 'Lcl Scaling' }[path];
      if (!label) continue;
      const cn = curveNode(label, ['X', 'Y', 'Z'], vals[0], layerId);
      ['X', 'Y', 'Z'].forEach((c, k) => OP(curve(kt, vals.map(v => v[k])), cn, 'd|' + c));
      OP(cn, mid, prop); any = true;
    }
    if (any) report.clips.push(clip); else warn('Clip "' + clip + '" moves nothing that is in the FBX');
  });

  /* file */
  const now = new Date();
  const total = Object.values(counts).reduce((s, v) => s + v, 0) + 1;
  const defs = node('Definitions', [], [leaf('Version', I(100)), leaf('Count', I(total)), node('ObjectType', [S('GlobalSettings')], [leaf('Count', I(1))]),
    ...Object.entries(counts).map(([k, v]) => node('ObjectType', [S(k)], [leaf('Count', I(v))]))]);
  const creator = 'BIRCO ModelForge FBX export';
  const top = [
    node('FBXHeaderExtension', [], [leaf('FBXHeaderVersion', I(1003)), leaf('FBXVersion', I(FBX_VERSION)), leaf('EncryptionType', I(0)),
      node('CreationTimeStamp', [], [leaf('Version', I(1000)), leaf('Year', I(now.getUTCFullYear())), leaf('Month', I(now.getUTCMonth() + 1)), leaf('Day', I(now.getUTCDate())), leaf('Hour', I(now.getUTCHours())), leaf('Minute', I(now.getUTCMinutes())), leaf('Second', I(now.getUTCSeconds())), leaf('Millisecond', I(0))]),
      leaf('Creator', S(creator)),
      node('SceneInfo', [S(objName('GlobalInfo', 'SceneInfo')), S('UserData')], [leaf('Type', S('UserData')), leaf('Version', I(100)),
        node('MetaData', [], [leaf('Version', I(100)), leaf('Title', S(opts.title || '')), leaf('Subject', S('')), leaf('Author', S('BIRCO ModelForge')), leaf('Keywords', S('')), leaf('Revision', S('')), leaf('Comment', S(''))]),
        P70(P('DocumentUrl', 'KString', 'Url', '', 'modelforge.fbx'), P('SrcDocumentUrl', 'KString', 'Url', '', 'modelforge.fbx'), P('Original', 'Compound', '', ''), P('Original|ApplicationVendor', 'KString', '', '', 'BIRCO'), P('Original|ApplicationName', 'KString', '', '', 'ModelForge'), P('Original|ApplicationVersion', 'KString', '', '', '1'))])]),
    leaf('FileId', R(Uint8Array.from(FILE_ID))), leaf('CreationTime', S(TIME_ID)), leaf('Creator', S(creator)),
    node('GlobalSettings', [], [leaf('Version', I(1000)), P70(
      P('UpAxis', 'int', 'Integer', '', 1), P('UpAxisSign', 'int', 'Integer', '', 1), P('FrontAxis', 'int', 'Integer', '', 2), P('FrontAxisSign', 'int', 'Integer', '', 1),
      P('CoordAxis', 'int', 'Integer', '', 0), P('CoordAxisSign', 'int', 'Integer', '', 1), P('OriginalUpAxis', 'int', 'Integer', '', 1), P('OriginalUpAxisSign', 'int', 'Integer', '', 1),
      P('UnitScaleFactor', 'double', 'Number', '', 100), P('OriginalUnitScaleFactor', 'double', 'Number', '', 100),
      P('AmbientColor', 'ColorRGB', 'Color', '', 0, 0, 0), P('DefaultCamera', 'KString', '', '', 'Producer Perspective'),
      P('TimeMode', 'enum', '', '', 6), P('TimeProtocol', 'enum', '', '', 2), P('SnapOnFrameMode', 'enum', '', '', 0),
      P('TimeSpanStart', 'KTime', 'Time', '', 0n), P('TimeSpanStop', 'KTime', 'Time', '', maxStop || KTIME_PER_SECOND),
      P('CustomFrameRate', 'double', 'Number', '', -1), P('TimeMarker', 'Compound', '', ''), P('CurrentTimeMarker', 'int', 'Integer', '', -1))]),
    node('Documents', [], [leaf('Count', I(1)), node('Document', [L(id()), S('Scene'), S('Scene')], [P70(P('SourceObject', 'object', '', ''), P('ActiveAnimStackName', 'KString', '', '', report.clips[0] || '')), leaf('RootNode', L(0))])]),
    node('References', [], []),
    defs,
    node('Objects', [], objects),
    node('Connections', [], conns),
    node('Takes', [], [leaf('Current', S(report.clips[0] || ''))]),
  ];
  const bytes = await encodeFbx(top);
  return { bytes, report };
}

/* ---------------------------------------------------------------- reader (tests and the page's own self-check) */

export async function readFbx(u8) {
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength), dec = new TextDecoder();
  if (dec.decode(u8.subarray(0, 18)) !== 'Kaydara FBX Binary') throw new Error('not a binary FBX');
  const version = dv.getUint32(23, true), wide = version >= 7500;
  const inflate = async b => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
  const readNode = async o => {
    const end = wide ? Number(dv.getBigUint64(o, true)) : dv.getUint32(o, true);
    if (end === 0) return [null, o + (wide ? 25 : 13)];
    const np = wide ? Number(dv.getBigUint64(o + 8, true)) : dv.getUint32(o + 4, true);
    o += wide ? 24 : 12;
    const nl = u8[o++], name = dec.decode(u8.subarray(o, o + nl)); o += nl;
    const props = [];
    for (let i = 0; i < np; i++) {
      const t = String.fromCharCode(u8[o++]);
      if (t === 'C') props.push(!!u8[o++]);
      else if (t === 'Y') { props.push(dv.getInt16(o, true)); o += 2; }
      else if (t === 'I') { props.push(dv.getInt32(o, true)); o += 4; }
      else if (t === 'F') { props.push(dv.getFloat32(o, true)); o += 4; }
      else if (t === 'D') { props.push(dv.getFloat64(o, true)); o += 8; }
      else if (t === 'L') { props.push(dv.getBigInt64(o, true)); o += 8; }
      else if (t === 'S' || t === 'R') { const l = dv.getUint32(o, true); o += 4; const b = u8.slice(o, o + l); props.push(t === 'S' ? dec.decode(b) : b); o += l; }
      else {
        const len = dv.getUint32(o, true), encd = dv.getUint32(o + 4, true), cl = dv.getUint32(o + 8, true); o += 12;
        let b = u8.slice(o, o + cl); o += cl; if (encd === 1) b = await inflate(b);
        const T = { d: Float64Array, f: Float32Array, i: Int32Array, l: BigInt64Array, b: Uint8Array }[t];
        const a = new T(b.buffer, b.byteOffset, len); props.push(a);
      }
    }
    const children = [];
    while (o < end) { const [c, n] = await readNode(o); o = n; if (!c) break; children.push(c); }
    return [{ name, props, children }, end];
  };
  const top = []; let o = 27;
  while (o < u8.byteLength) { const [n, next] = await readNode(o); o = next; if (!n) break; top.push(n); }
  return { version, top };
}
