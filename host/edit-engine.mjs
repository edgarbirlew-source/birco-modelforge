/* ModelForge in-app edit engine. Reads a GLB, applies planned operations to a copy in world space, checks the
   result (tears, orphan pieces, new part crossings, untouched parts) and writes a new GLB. Node standard library
   only, no paid service. The source bytes are never modified. Coordinate convention for vehicles: +Y up, -Z front. */
import { createHash } from 'node:crypto';
import { MeshoptDecoder } from './public/vendor/three/addons/libs/meshopt_decoder.module.js';

const MAX_BYTES = 40 * 1024 * 1024;
const SIZES = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
const DIMS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const UNIT = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 };
const GET = { 5120: 'readInt8', 5121: 'readUInt8', 5122: 'readInt16LE', 5123: 'readUInt16LE', 5125: 'readUInt32LE', 5126: 'readFloatLE' };
const ORPHAN_AREA = 0.005; // 50 cm², the project orphan rule
export class EditError extends Error {}
const fail = m => { throw new EditError(m); };

/* ---------- small matrix helpers (column-major, as glTF) ---------- */
const I4 = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
function mul(a, b) { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; }
function trs(n) {
  if (n.matrix) return n.matrix.slice();
  const [x, y, z, w] = n.rotation || [0, 0, 0, 1], [sx, sy, sz] = n.scale || [1, 1, 1], [tx, ty, tz] = n.translation || [0, 0, 0];
  return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
    2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
    2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1];
}
function inv(m) {
  const a = m, o = new Array(16);
  const b00 = a[0] * a[5] - a[1] * a[4], b01 = a[0] * a[6] - a[2] * a[4], b02 = a[0] * a[7] - a[3] * a[4], b03 = a[1] * a[6] - a[2] * a[5],
    b04 = a[1] * a[7] - a[3] * a[5], b05 = a[2] * a[7] - a[3] * a[6], b06 = a[8] * a[13] - a[9] * a[12], b07 = a[8] * a[14] - a[10] * a[12],
    b08 = a[8] * a[15] - a[11] * a[12], b09 = a[9] * a[14] - a[10] * a[13], b10 = a[9] * a[15] - a[11] * a[13], b11 = a[10] * a[15] - a[11] * a[14];
  let d = b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06; if (!d) fail('A part has a collapsed transform.'); d = 1 / d;
  o[0] = (a[5] * b11 - a[6] * b10 + a[7] * b09) * d; o[1] = (a[2] * b10 - a[1] * b11 - a[3] * b09) * d; o[2] = (a[13] * b05 - a[14] * b04 + a[15] * b03) * d; o[3] = (a[10] * b04 - a[9] * b05 - a[11] * b03) * d;
  o[4] = (a[6] * b08 - a[4] * b11 - a[7] * b07) * d; o[5] = (a[0] * b11 - a[2] * b08 + a[3] * b07) * d; o[6] = (a[14] * b02 - a[12] * b05 - a[15] * b01) * d; o[7] = (a[8] * b05 - a[10] * b02 + a[11] * b01) * d;
  o[8] = (a[4] * b10 - a[5] * b08 + a[7] * b06) * d; o[9] = (a[1] * b08 - a[0] * b10 - a[3] * b06) * d; o[10] = (a[12] * b04 - a[13] * b02 + a[15] * b00) * d; o[11] = (a[9] * b02 - a[8] * b04 - a[11] * b00) * d;
  o[12] = (a[5] * b07 - a[4] * b09 - a[6] * b06) * d; o[13] = (a[0] * b09 - a[1] * b07 + a[2] * b06) * d; o[14] = (a[13] * b01 - a[12] * b03 - a[14] * b00) * d; o[15] = (a[8] * b03 - a[9] * b01 + a[10] * b00) * d;
  return o;
}
const xf = (m, p, i, o, w = 1) => { const x = p[i], y = p[i + 1], z = p[i + 2]; o[i] = m[0] * x + m[4] * y + m[8] * z + m[12] * w; o[i + 1] = m[1] * x + m[5] * y + m[9] * z + m[13] * w; o[i + 2] = m[2] * x + m[6] * y + m[10] * z + m[14] * w; };

/* ---------- GLB read ---------- */
/* external: (uri, buffer) => Buffer|null. A layered model (Cohen) keeps some parts in a separate source file named by a
   buffer uri. With a resolver the editor reads those parts too; writeGLB keeps them pointing at that file (unchanged
   parts are not copied), so an edit of the body leaves the approved head file alone. */
export async function readGLB(src, { external = null } = {}) {
  if (!Buffer.isBuffer(src) || src.length > MAX_BYTES || src.length < 28 || src.toString('ascii', 0, 4) !== 'glTF' || src.readUInt32LE(4) !== 2) fail('Edits need a GLB 2 file up to 40 MB.');
  const n = src.readUInt32LE(12); if (src.toString('ascii', 16, 20) !== 'JSON' || 20 + n > src.length) fail('The model file is damaged.');
  const json = JSON.parse(src.toString('utf8', 20, 20 + n));
  const binStart = 20 + n + 8, bin = src.length > binStart ? src.subarray(binStart, binStart + src.readUInt32LE(20 + n)) : Buffer.alloc(0);
  const ext = {};
  for (const [i, b] of (json.buffers || []).entries()) {
    if (!b.uri || (json.bufferViews || []).every(v => v.buffer !== i || v.extensions?.EXT_meshopt_compression)) continue;
    const data = external ? await Promise.resolve(external(b.uri, b)).catch(() => null) : null;
    if (!Buffer.isBuffer(data) || data.length < (b.byteLength || 0)) { const e = new EditError('This is a layered model built from a separate source file, so Fix it cannot change its shapes in the app.'); e.layered = true; throw e; }
    ext[i] = data;
  }
  const extBuffers = (json.buffers || []).map((b, i) => ext[i] ? { ...b } : null);
  const views = [];
  for (const v of json.bufferViews || []) {
    const x = v.extensions?.EXT_meshopt_compression;
    if (x) {
      if (x.buffer !== 0) fail('Unsupported compressed layout.');
      const out = Buffer.alloc(x.count * x.byteStride); await MeshoptDecoder.ready;
      MeshoptDecoder.decodeGltfBuffer(out, x.count, x.byteStride, bin.subarray(x.byteOffset || 0, (x.byteOffset || 0) + x.byteLength), x.mode, x.filter || 'NONE');
      if (x.mode === 'ATTRIBUTES') v.byteStride = x.byteStride;
      v._stride = x.byteStride; views.push(out); delete v.extensions.EXT_meshopt_compression; if (!Object.keys(v.extensions).length) delete v.extensions;
    } else if (ext[v.buffer]) { v._ext = { buffer: v.buffer, byteOffset: v.byteOffset || 0 }; views.push(ext[v.buffer].subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength)); }
    else if (v.buffer === 0 || (json.buffers[v.buffer] && !json.buffers[v.buffer].uri)) views.push(bin.subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength));
    else views.push(null); // meshopt fallback buffer, never referenced after decode
  }
  const doc = { json, views, added: [], extBuffers };
  for (const k of ['extensionsUsed', 'extensionsRequired']) if (json[k]) { json[k] = json[k].filter(e => e !== 'EXT_meshopt_compression'); if (!json[k].length) delete json[k]; }
  buildParts(doc);
  return doc;
}
function accessor(doc, i) {
  const a = doc.json.accessors?.[i]; if (!a) fail('The model refers to missing data.');
  if (a.sparse) fail('This model uses sparse data, which the editor does not change yet.');
  const dims = DIMS[a.type], sz = SIZES[a.componentType], out = new Float64Array(a.count * dims);
  if (a.bufferView == null) return out;
  const v = doc.json.bufferViews[a.bufferView], data = doc.views[a.bufferView]; if (!data) fail('The model refers to missing data.');
  const stride = v.byteStride || v._stride && dims > 1 && v._stride || dims * sz, off = a.byteOffset || 0, fac = a.normalized ? UNIT[a.componentType] || 1 : 1, get = GET[a.componentType];
  if (off + stride * (a.count - 1) + dims * sz > data.length) fail('The model data is truncated.');
  for (let i = 0; i < a.count; i++) for (let c = 0; c < dims; c++) out[i * dims + c] = data[get](off + i * stride + c * sz) / fac;
  return out;
}
function buildParts(doc) {
  const { json } = doc, nodes = json.nodes || [], world = new Array(nodes.length), parent = new Array(nodes.length).fill(-1);
  nodes.forEach((n, i) => (n.children || []).forEach(c => parent[c] = i));
  const W = i => world[i] || (world[i] = parent[i] < 0 ? trs(nodes[i]) : mul(W(parent[i]), trs(nodes[i])));
  const users = {}; nodes.forEach((n, i) => { if (n.mesh != null) (users[n.mesh] = users[n.mesh] || []).push(i); });
  doc.parts = [];
  const refs = nodes.map((n, i) => ({ n, i })).filter(x => x.n.mesh != null);
  (json.meshes || []).forEach((mesh, k) => { if (!users[k]) { refs.push({ n: { mesh: k, name: mesh.name }, i: -1 }); users[k] = [-1]; } }); // meshes no node places
  refs.forEach(({ n, i }) => {
    const mesh = json.meshes[n.mesh], m = n.skin != null || i < 0 ? I4() : W(i), prims = [];
    mesh.primitives.forEach((p, k) => {
      if ((p.mode ?? 4) !== 4 || p.attributes?.POSITION == null) return;
      const local = accessor(doc, p.attributes.POSITION), pos = new Float64Array(local.length);
      for (let q = 0; q < local.length; q += 3) xf(m, local, q, pos);
      let idx;
      if (p.indices != null) idx = Uint32Array.from(accessor(doc, p.indices)); else idx = Uint32Array.from({ length: pos.length / 3 }, (_, q) => q);
      const nor = p.attributes.NORMAL != null ? accessor(doc, p.attributes.NORMAL) : null;
      if (nor) { const nm = mul(I4(), m); nm[12] = nm[13] = nm[14] = 0; const it = inv(nm); const t = [it[0], it[4], it[8], 0, it[1], it[5], it[9], 0, it[2], it[6], it[10], 0, 0, 0, 0, 1]; const o = new Float64Array(nor.length); for (let q = 0; q < nor.length; q += 3) { xf(t, nor, q, o, 0); const l = Math.hypot(o[q], o[q + 1], o[q + 2]) || 1; o[q] /= l; o[q + 1] /= l; o[q + 2] /= l; } prims.push({ k, p, pos, orig: pos.slice(), idx, nor: o, origNor: o.slice(), material: p.material }); }
      else prims.push({ k, p, pos, orig: pos.slice(), idx, nor: null, origNor: null, material: p.material });
    });
    if (!prims.length) return;
    doc.parts.push({ node: i, name: n.name || mesh.name || 'part_' + i, mesh: n.mesh, shared: users[n.mesh].length > 1, matrix: m, prims, changed: false, skinned: n.skin != null });
  });
}

/* ---------- geometry helpers ---------- */
export function bbox(parts, which = 'pos') {
  const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (const pt of parts) for (const p of pt.prims) { const a = p[which]; for (let i = 0; i < a.length; i += 3) for (let c = 0; c < 3; c++) { if (a[i + c] < mn[c]) mn[c] = a[i + c]; if (a[i + c] > mx[c]) mx[c] = a[i + c]; } }
  return { min: mn, max: mx, size: mx.map((v, c) => v - mn[c]), center: mx.map((v, c) => (v + mn[c]) / 2) };
}
function weld(prim, which = 'pos') { // vertex -> welded id by exact position, so a deformation that is a function of position never opens a seam
  const a = prim[which], ids = new Map(), map = new Uint32Array(a.length / 3); let n = 0;
  for (let i = 0; i < map.length; i++) { const k = a[i * 3].toFixed(6) + ',' + a[i * 3 + 1].toFixed(6) + ',' + a[i * 3 + 2].toFixed(6); let v = ids.get(k); if (v === undefined) { v = n++; ids.set(k, v); } map[i] = v; }
  return { map, n };
}
function topology(prim, which = 'orig') {
  const { map, n } = weld(prim, which), edges = new Map(), idx = prim.idx;
  for (let t = 0; t < idx.length; t += 3) for (let e = 0; e < 3; e++) {
    const a = map[idx[t + e]], b = map[idx[t + (e + 1) % 3]]; if (a === b) continue;
    const key = a < b ? a * 4294967296 + b : b * 4294967296 + a; edges.set(key, (edges.get(key) || 0) + 1);
  }
  let open = 0; for (const c of edges.values()) if (c === 1) open++;
  // connected pieces and their areas
  const par = new Int32Array(n).map((_, i) => i), find = x => { while (par[x] !== x) x = par[x] = par[par[x]]; return x; };
  for (let t = 0; t < idx.length; t += 3) { const a = find(map[idx[t]]), b = find(map[idx[t + 1]]), c = find(map[idx[t + 2]]); par[b] = a; par[find(c)] = a; }
  const area = new Map(), P = prim[which];
  for (let t = 0; t < idx.length; t += 3) {
    const i = idx[t] * 3, j = idx[t + 1] * 3, k = idx[t + 2] * 3;
    const ux = P[j] - P[i], uy = P[j + 1] - P[i + 1], uz = P[j + 2] - P[i + 2], vx = P[k] - P[i], vy = P[k + 1] - P[i + 1], vz = P[k + 2] - P[i + 2];
    const s = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2, r = find(map[idx[t]]); area.set(r, (area.get(r) || 0) + s);
  }
  return { open, pieces: area.size, small: [...area.values()].filter(s => s < ORPHAN_AREA).length, map, n, par };
}
/* Normals follow the deformation exactly: n' = J^-T n, with J the Jacobian of the chain of fields at the original point. */
function fieldNormals(prim) {
  const O = prim.orig, N = prim.origNor, out = new Float64Array(N.length), e = 1e-4, run = (x, y, z) => { let p = [x, y, z]; for (const f of prim.fields) p = f(p[0], p[1], p[2]); return p; };
  for (let i = 0; i < O.length; i += 3) {
    const x = O[i], y = O[i + 1], z = O[i + 2], c0 = run(x, y, z), cx = run(x + e, y, z), cy = run(x, y + e, z), cz = run(x, y, z + e);
    const a = [(cx[0] - c0[0]) / e, (cx[1] - c0[1]) / e, (cx[2] - c0[2]) / e], b = [(cy[0] - c0[0]) / e, (cy[1] - c0[1]) / e, (cy[2] - c0[2]) / e], c = [(cz[0] - c0[0]) / e, (cz[1] - c0[1]) / e, (cz[2] - c0[2]) / e];
    // J^-T n is proportional to the cofactor matrix times n: columns are b×c, c×a, a×b
    const bc = [b[1] * c[2] - b[2] * c[1], b[2] * c[0] - b[0] * c[2], b[0] * c[1] - b[1] * c[0]], ca = [c[1] * a[2] - c[2] * a[1], c[2] * a[0] - c[0] * a[2], c[0] * a[1] - c[1] * a[0]], ab = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const n = [N[i], N[i + 1], N[i + 2]], r = [0, 1, 2].map(k => bc[k] * n[0] + ca[k] * n[1] + ab[k] * n[2]), l = Math.hypot(...r) || 1;
    out[i] = r[0] / l; out[i + 1] = r[1] / l; out[i + 2] = r[2] / l;
  }
  prim.nor = out;
}
function recomputeNormals(prim) { // keep hard edges: average only faces whose normal agrees with the vertex's original normal
  if (!prim.nor) return;
  const P = prim.pos, idx = prim.idx, { map } = weld(prim, 'orig'), nv = P.length / 3, fn = new Float64Array(idx.length);
  for (let t = 0; t < idx.length; t += 3) { const i = idx[t] * 3, j = idx[t + 1] * 3, k = idx[t + 2] * 3; const ux = P[j] - P[i], uy = P[j + 1] - P[i + 1], uz = P[j + 2] - P[i + 2], vx = P[k] - P[i], vy = P[k + 1] - P[i + 1], vz = P[k + 2] - P[i + 2]; fn[t] = uy * vz - uz * vy; fn[t + 1] = uz * vx - ux * vz; fn[t + 2] = ux * vy - uy * vx; }
  const byWeld = new Map(); for (let t = 0; t < idx.length; t += 3) for (let e = 0; e < 3; e++) { const w = map[idx[t + e]]; let l = byWeld.get(w); if (!l) byWeld.set(w, l = []); l.push(t); }
  const O = prim.origNor, out = new Float64Array(nv * 3);
  for (let v = 0; v < nv; v++) {
    let x = 0, y = 0, z = 0; const o = [O[v * 3], O[v * 3 + 1], O[v * 3 + 2]];
    for (const t of byWeld.get(map[v]) || []) { const l = Math.hypot(fn[t], fn[t + 1], fn[t + 2]) || 1; if ((fn[t] * o[0] + fn[t + 1] * o[1] + fn[t + 2] * o[2]) / l > 0.5) { x += fn[t]; y += fn[t + 1]; z += fn[t + 2]; } }
    const l = Math.hypot(x, y, z); if (l > 1e-12) { out[v * 3] = x / l; out[v * 3 + 1] = y / l; out[v * 3 + 2] = z / l; } else { out[v * 3] = o[0]; out[v * 3 + 1] = o[1]; out[v * 3 + 2] = o[2]; }
  }
  prim.nor = out;
}
const smoothstep = t => t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t);

/* Apply a world-space field f(x,y,z) -> [x,y,z] to every vertex of the given parts. */
function field(parts, f) { for (const pt of parts) { pt.changed = true; for (const p of pt.prims) { if (!p.fields) p.fields = []; p.fields.push(f); const P = p.pos; for (let i = 0; i < P.length; i += 3) { const r = f(P[i], P[i + 1], P[i + 2]); P[i] = r[0]; P[i + 1] = r[1]; P[i + 2] = r[2]; } } } }

/* Separate connected pieces of one primitive (welded by position), with their boxes. */
export function islandsOf(prim) {
  const t = topology(prim, 'pos'), groups = new Map(), find = x => { while (t.par[x] !== x) x = t.par[x]; return x; };
  for (let v = 0; v < t.map.length; v++) { const r = find(t.map[v]); (groups.get(r) || groups.set(r, []).get(r)).push(v); }
  return [...groups.values()].map(vs => { const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity]; for (const v of vs) for (let c = 0; c < 3; c++) { mn[c] = Math.min(mn[c], prim.pos[v * 3 + c]); mx[c] = Math.max(mx[c], prim.pos[v * 3 + c]); } return { verts: vs, box: { min: mn, max: mx, size: mx.map((v, c) => v - mn[c]), center: mx.map((v, c) => (v + mn[c]) / 2) } }; });
}
/* Stray pieces on a one-piece model (2026-11-28, the GPU buffalo's thin sheet off one horn). A photo-to-3D model often
   carries thin sheets or loose bits that are not part of the subject. Two kinds are found:
     loose piece  a separate island much smaller than the main body
     thin sheet   a patch whose surface has its back side within a hair's breadth (thickness under 0.6% of the model's
                  size) and that covers a real area: a fin of skin, not the tip of a horn
   Each candidate gets an id, its triangles, area, centre and size, and a plain description of where it is. */
export function strayCandidates(doc, { maxTris = 600_000 } = {}) {
  const live = doc.parts.filter(p => !p.removed), all = bbox(live), L = Math.max(...all.size), out = [];
  const where = c => { const f = k => (c[k] - all.min[k]) / (all.size[k] || 1);
    const x = f(0), y = f(1), z = f(2), w = (v, lo, hi, a, b, m) => v < lo ? a : v > hi ? b : m;
    return `${w(y, 0.33, 0.66, 'low', 'high', 'middle height')}, ${w(x, 0.25, 0.75, 'at the −X end', 'at the +X end', 'middle along X')}, ${w(z, 0.25, 0.75, 'at the −Z side', 'at the +Z side', 'middle along Z')}`; };
  let tris = 0; for (const pt of live) for (const p of pt.prims) tris += p.idx.length / 3;
  if (tris > maxTris) return out;
  for (const pt of live) for (const p of pt.prims) {
    const T = topoW(p), { WP, W, nw, Tw } = T, nt = Tw.length / 3;
    const FA = new Float64Array(nt), N = new Float64Array(nw * 3);
    for (let t = 0; t < nt; t++) { const n = triN(WP, Tw[t * 3], Tw[t * 3 + 1], Tw[t * 3 + 2]), a = Tw[t * 3] * 3, b = Tw[t * 3 + 1] * 3, c = Tw[t * 3 + 2] * 3;
      const ux = WP[b] - WP[a], uy = WP[b + 1] - WP[a + 1], uz = WP[b + 2] - WP[a + 2], vx = WP[c] - WP[a], vy = WP[c + 1] - WP[a + 1], vz = WP[c + 2] - WP[a + 2];
      FA[t] = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2; for (const v of [a, b, c]) for (let k = 0; k < 3; k++) N[v + k] += n[k] * FA[t]; }
    for (let v = 0; v < nw; v++) { const l = Math.hypot(N[v * 3], N[v * 3 + 1], N[v * 3 + 2]) || 1; for (let k = 0; k < 3; k++) N[v * 3 + k] /= l; }
    const area = FA.reduce((s, a) => s + a, 0);
    // islands
    const par = new Int32Array(nw).map((_, i) => i), find = x => { while (par[x] !== x) x = par[x] = par[par[x]]; return x; };
    for (let t = 0; t < nt; t++) { par[find(Tw[t * 3])] = find(Tw[t * 3 + 1]); par[find(Tw[t * 3 + 1])] = find(Tw[t * 3 + 2]); }
    const isl = new Map(); for (let t = 0; t < nt; t++) { const r = find(Tw[t * 3]); let s = isl.get(r); if (!s) isl.set(r, s = { tris: [], area: 0 }); s.tris.push(t); s.area += FA[t]; }
    const biggest = Math.max(...[...isl.values()].map(s => s.area));
    for (const s of isl.values()) if (s.area < 0.02 * biggest) out.push(cand('loose piece', pt, p, s.tris, s.area));
    // thin sheets: thickness along the inward normal
    const cell = Math.max(L / 100, 1e-3), G = new Map(), gk = (i, j, k) => i + ',' + j + ',' + k;
    for (let t = 0; t < nt; t++) { const mn = [0, 1, 2].map(c => Math.min(WP[Tw[t * 3] * 3 + c], WP[Tw[t * 3 + 1] * 3 + c], WP[Tw[t * 3 + 2] * 3 + c])), mx = [0, 1, 2].map(c => Math.max(WP[Tw[t * 3] * 3 + c], WP[Tw[t * 3 + 1] * 3 + c], WP[Tw[t * 3 + 2] * 3 + c]));
      for (let i = Math.floor(mn[0] / cell); i <= Math.floor(mx[0] / cell); i++) for (let j = Math.floor(mn[1] / cell); j <= Math.floor(mx[1] / cell); j++) for (let k = Math.floor(mn[2] / cell); k <= Math.floor(mx[2] / cell); k++) { const key = gk(i, j, k); let l = G.get(key); if (!l) G.set(key, l = []); l.push(t); } }
    // thickness of every point; a sheet is seeded where it is very thin (0.6% of the model's size) and then followed
    // out to where it is still thin (1.5%), so a whole strand goes, not just its thinnest middle
    const thr = 0.006 * L, thr2 = 2.5 * thr, TH = new Float64Array(nw);
    for (let v = 0; v < nw; v++) TH[v] = rayHit(WP, Tw, G, gk, cell, [WP[v * 3], WP[v * 3 + 1], WP[v * 3 + 2]], [-N[v * 3], -N[v * 3 + 1], -N[v * 3 + 2]], 1.2 * thr2, v);
    const minA = 1e-4 * L * L; // about 11 cm² on a 3.3 m animal
    const clusters = lim => { const ok = v => TH[v] < lim, par2 = new Int32Array(nw).map((_, i) => i), f2 = x => { while (par2[x] !== x) x = par2[x] = par2[par2[x]]; return x; };
      for (let t = 0; t < nt; t++) { const a = Tw[t * 3], b = Tw[t * 3 + 1], c = Tw[t * 3 + 2]; if (ok(a) && ok(b)) par2[f2(a)] = f2(b); if (ok(b) && ok(c)) par2[f2(b)] = f2(c); if (ok(a) && ok(c)) par2[f2(a)] = f2(c); }
      const cl = new Map(); for (let t = 0; t < nt; t++) { const a = Tw[t * 3], b = Tw[t * 3 + 1], c = Tw[t * 3 + 2], n = ok(a) + ok(b) + ok(c); if (n < 2) continue;
        const r = f2(ok(a) ? a : b); let s = cl.get(r); if (!s) cl.set(r, s = { tris: [], area: 0, seed: 0, root: r }); s.tris.push(t); s.area += FA[t];
        if ((TH[a] < thr) + (TH[b] < thr) + (TH[c] < thr) >= 2) s.seed += FA[t]; }
      return [...cl.values()]; };
    const sheets = [], wide = clusters(thr2);
    for (const s of wide) { if (s.seed < minA) continue;
      if (s.area < 0.05 * area) sheets.push(s);
      else { const vs = new Set(s.tris.flatMap(t => [Tw[t * 3], Tw[t * 3 + 1], Tw[t * 3 + 2]])); // too big when followed out: keep the very thin core
        for (const c of clusters(thr)) if (c.area >= minA && c.area < 0.05 * area && vs.has(Tw[c.tris[0] * 3])) sheets.push(c); } }
    for (const s of sheets) {
      // one ring more, so the root of the sheet goes with it
      const vs = new Set(s.tris.flatMap(t => [Tw[t * 3], Tw[t * 3 + 1], Tw[t * 3 + 2]])), grown = [];
      for (let t = 0; t < nt; t++) if (vs.has(Tw[t * 3]) || vs.has(Tw[t * 3 + 1]) || vs.has(Tw[t * 3 + 2])) grown.push(t);
      out.push(cand('thin sheet', pt, p, grown, grown.reduce((a, t) => a + FA[t], 0)));
    }
    function cand(kind, part, prim, list, a) {
      const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
      for (const t of list) for (let e = 0; e < 3; e++) { const v = Tw[t * 3 + e] * 3; for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], WP[v + k]); mx[k] = Math.max(mx[k], WP[v + k]); } }
      const center = mx.map((v, k) => (v + mn[k]) / 2), size = mx.map((v, k) => v - mn[k]);
      return { kind, part, prim, tris: list, area: a, center, size, where: where(center) };
    }
  }
  out.sort((a, b) => b.area - a.area).forEach((c, i) => { c.id = i + 1; c.label = `piece ${c.id}: ${c.kind}, about ${Math.round(c.area * 1e4)} cm², ${Math.round(Math.max(...c.size) * 100)} cm across, ${c.where}`; });
  return out;
}
function topoW(p) { const { map, n } = weld(p, 'pos'), WP = new Float64Array(n * 3); for (let i = 0; i < map.length; i++) for (let c = 0; c < 3; c++) WP[map[i] * 3 + c] = p.pos[i * 3 + c]; return { W: map, nw: n, WP, Tw: Uint32Array.from(p.idx, i => map[i]) }; }
function rayHit(WP, T, G, gk, cell, o, d, maxd, skip) {
  let best = Infinity; const seen = new Set(), step = cell * 0.5, n = Math.ceil(maxd / step);
  for (let s = 0; s <= n; s++) {
    const l = G.get(gk(Math.floor((o[0] + d[0] * s * step) / cell), Math.floor((o[1] + d[1] * s * step) / cell), Math.floor((o[2] + d[2] * s * step) / cell))); if (!l) continue;
    for (const t of l) { if (seen.has(t)) continue; seen.add(t); const a = T[t * 3], b = T[t * 3 + 1], c = T[t * 3 + 2]; if (a === skip || b === skip || c === skip) continue;
      const A = [WP[a * 3], WP[a * 3 + 1], WP[a * 3 + 2]], e1 = [WP[b * 3] - A[0], WP[b * 3 + 1] - A[1], WP[b * 3 + 2] - A[2]], e2 = [WP[c * 3] - A[0], WP[c * 3 + 1] - A[1], WP[c * 3 + 2] - A[2]];
      const h = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]], det = e1[0] * h[0] + e1[1] * h[1] + e1[2] * h[2]; if (Math.abs(det) < 1e-14) continue;
      const f = 1 / det, sv = [o[0] - A[0], o[1] - A[1], o[2] - A[2]], u = f * (sv[0] * h[0] + sv[1] * h[1] + sv[2] * h[2]); if (u < 0 || u > 1) continue;
      const q = [sv[1] * e1[2] - sv[2] * e1[1], sv[2] * e1[0] - sv[0] * e1[2], sv[0] * e1[1] - sv[1] * e1[0]], v = f * (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]); if (v < 0 || u + v > 1) continue;
      const tt = f * (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]); if (tt > 1e-6 && tt < best) best = tt; }
    if (best < s * step - cell) break;
  }
  return best;
}
/* Take some triangles out of a primitive and close each hole they leave with a fan, so the skin stays closed. */
function cutTris(prim, list) {
  const drop = new Set(list), { map } = weld(prim, 'pos'), keep = [], I = prim.idx;
  for (let t = 0; t < I.length / 3; t++) if (!drop.has(t)) keep.push(I[t * 3], I[t * 3 + 1], I[t * 3 + 2]);
  // boundary edges of what is left that were inside before
  const count = idx => { const m = new Map(); for (let t = 0; t < idx.length; t += 3) for (let e = 0; e < 3; e++) { const a = map[idx[t + e]], b = map[idx[t + (e + 1) % 3]], k = a < b ? a + ',' + b : b + ',' + a; m.set(k, (m.get(k) || 0) + 1); } return m; };
  const before = count(I), after = count(keep), next = new Map(), rep = new Map();
  for (let t = 0; t < keep.length; t += 3) for (let e = 0; e < 3; e++) { const ia = keep[t + e], ib = keep[t + (e + 1) % 3], a = map[ia], b = map[ib], k = a < b ? a + ',' + b : b + ',' + a;
    if (after.get(k) === 1 && before.get(k) === 2) { next.set(a, b); rep.set(a, ia); rep.set(b, rep.get(b) ?? ib); } }
  let filled = 0;
  while (next.size) { const start = next.keys().next().value, loop = [start]; let v = next.get(start); next.delete(start);
    while (v !== undefined && v !== start && loop.length < 100000) { loop.push(v); const w = next.get(v); next.delete(v); v = w; }
    if (v !== start || loop.length < 3) continue;
    for (let i = 1; i + 1 < loop.length; i++) keep.push(rep.get(loop[0]), rep.get(loop[i + 1]), rep.get(loop[i])); filled++; }
  prim.idx = Uint32Array.from(keep); prim.idxChanged = true;
  return filled;
}

/* Move only some vertices of a primitive (a piece inside a bigger mesh). f gets and returns world positions. */
function moveVerts(pt, prim, verts, f) { pt.changed = true; prim.resmooth = true; const P = prim.pos; for (const v of verts) { const r = f(P[v * 3], P[v * 3 + 1], P[v * 3 + 2]); P[v * 3] = r[0]; P[v * 3 + 1] = r[1]; P[v * 3 + 2] = r[2]; } }
function triN(P, i, j, k) { i *= 3; j *= 3; k *= 3; const ux = P[j] - P[i], uy = P[j + 1] - P[i + 1], uz = P[j + 2] - P[i + 2], vx = P[k] - P[i], vy = P[k + 1] - P[i + 1], vz = P[k + 2] - P[i + 2], n = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx], l = Math.hypot(...n) || 1; return n.map(v => v / l); }
function fitLine(xs, ys) { const n = xs.length, mx = xs.reduce((a, b) => a + b, 0) / n, my = ys.reduce((a, b) => a + b, 0) / n; let sxx = 0, sxy = 0; for (let i = 0; i < n; i++) { sxx += (xs[i] - mx) ** 2; sxy += (xs[i] - mx) * (ys[i] - my); } const b = sxx ? sxy / sxx : 0; return y => my + b * (y - mx); }

/* ---------- operations ---------- */
// Each returns a plain-English sentence of what was done, with measured numbers.
const cm = m => (m * 100).toFixed(1).replace(/\.0$/, '') + ' cm';
export const OPS = {
  square(ctx, { glass, parts, name }) { // make a window's side edges straight up and down; the frame round it follows, the outside skin stays put
    const { prim, verts } = glass, P = prim.pos, b = glass.box, y0 = b.min[1], y1 = b.max[1], H = y1 - y0;
    if (H < 0.03) fail(`The ${name} is too short to square up.`);
    const bins = 12, ys = [], ls = [], rs = [], zs = [];
    for (let k = 1; k < bins - 1; k++) { const lo = y0 + H * k / bins, hi = y0 + H * (k + 1) / bins; let l = Infinity, r = -Infinity, zsum = 0, n = 0;
      for (const v of verts) { const y = P[v * 3 + 1]; if (y < lo || y >= hi) continue; l = Math.min(l, P[v * 3]); r = Math.max(r, P[v * 3]); zsum += P[v * 3 + 2]; n++; }
      if (n) { ys.push((lo + hi) / 2); ls.push(l); rs.push(r); zs.push(zsum / n); } }
    if (ys.length < 4) fail(`I could not read the outline of the ${name}.`);
    const L = fitLine(ys, ls), R = fitLine(ys, rs), Z = fitLine(ys, zs), XL = L(y1), XR = R(y1); // the top edge stays: it meets the curved roof, the lower edge meets the flatter cowl
    const lean = Math.max(Math.abs(L(y1) - L(y0)), Math.abs(R(y1) - R(y0)));
    if (lean < 0.01) fail(`The ${name} sides already run straight up and down (they lean less than 1 cm), so there was nothing to square.`);
    // the window's facing direction
    let ng = [0, 0, 0]; { const seen = new Set(verts); for (let t = 0; t < prim.idx.length; t += 3) { const i = prim.idx[t], j = prim.idx[t + 1], k = prim.idx[t + 2]; if (!seen.has(i)) continue; const n = triN(P, i, j, k); if (n[2] > 0) { n[0] = -n[0]; n[1] = -n[1]; n[2] = -n[2]; } ng = ng.map((v, c) => v + n[c]); } const l = Math.hypot(...ng) || 1; ng = ng.map(v => v / l); }
    const inZone = (x, y, z) => { const yc = Math.max(y0, Math.min(y1, y)); return Math.abs(y - yc) <= 0.05 && Math.abs(z - Z(yc)) <= 0.1; };
    const mapX = (x, y, ol, or) => { const yc = Math.max(y0, Math.min(y1, y)), l = L(yc), r = R(yc); ol = Math.min(ol, l - 0.01, XL - 0.01); or = Math.max(or, r + 0.01, XR + 0.01);
      if (x >= l && x <= r) return XL + (x - l) * (XR - XL) / (r - l); if (x > ol && x < l) return ol + (x - ol) * (XL - ol) / (l - ol); if (x > r && x < or) return or + (x - or) * (XR - or) / (r - or); return x; };
    const touched = new Set();
    // the frame: the surface of the window's own part that faces the same way as the glass, plus the lip of the opening; the weight fades out over a few rings so nothing creases
    const host = glass.part, step = 0.01, nb = Math.ceil((H + 0.1) / step) + 1, yb = y => Math.max(0, Math.min(nb - 1, Math.round((y - (y0 - 0.05)) / step)));
    const OL = new Array(nb).fill(Infinity), OR = new Array(nb).fill(-Infinity), plan = [];
    for (const q of host.prims) {
      const { map, n } = weld(q, 'pos'), Q = q.pos, core = new Uint8Array(n), any = new Uint8Array(n), pos = new Float64Array(n * 3), nbr = Array.from({ length: n }, () => []);
      for (let v = 0; v < map.length; v++) for (let c = 0; c < 3; c++) pos[map[v] * 3 + c] = Q[v * 3 + c];
      for (let t = 0; t < q.idx.length; t += 3) { const ids = [q.idx[t], q.idx[t + 1], q.idx[t + 2]], w = ids.map(i => map[i]), nf = triN(Q, ...ids), front = Math.abs(nf[0] * ng[0] + nf[1] * ng[1] + nf[2] * ng[2]) > 0.7;
        for (let e = 0; e < 3; e++) { nbr[w[e]].push(w[(e + 1) % 3], w[(e + 2) % 3]); if (front) any[w[e]] = 1; } }
      for (let v = 0; v < n; v++) { const x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2]; if (!inZone(x, y, z)) continue; const yc = Math.max(y0, Math.min(y1, y));
        const lip = y >= y0 - 0.015 && y <= y1 + 0.015 && x >= L(yc) - 0.015 && x <= R(yc) + 0.015;
        if (q === prim || any[v] || lip) { core[v] = 1; if (any[v] && !lip) { const k = yb(y); OL[k] = Math.min(OL[k], x); OR[k] = Math.max(OR[k], x); } } }
      plan.push({ q, map, n, core, pos, nbr });
    }
    const fill = (A, d) => { let last = null; for (let k = 0; k < nb; k++) { if (Number.isFinite(A[k])) last = A[k]; else A[k] = last; } last = null; for (let k = nb - 1; k >= 0; k--) { if (A[k] != null && Number.isFinite(A[k])) last = A[k]; else A[k] = last; } for (let k = 0; k < nb; k++) if (A[k] == null) A[k] = d; };
    fill(OL, Math.min(XL, L(y0), L(y1)) - 0.1); fill(OR, Math.max(XR, R(y0), R(y1)) + 0.1);
    for (const { q, map, n, core, pos, nbr } of plan) {
      const wy = v => { const y = pos[v * 3 + 1]; return 1 - smoothstep((y < y0 ? y0 - y : y > y1 ? y - y1 : 0) / 0.035); };
      let w = Float64Array.from(core, (c, v) => c ? wy(v) : 0);
      for (let it = 0; it < 6; it++) { const w2 = w.slice(); for (let v = 0; v < n; v++) { if ((core[v] && (q === prim || wy(v) === 1)) || !nbr[v].length) continue; let s2 = 0; for (const u of nbr[v]) s2 += w[u]; w2[v] = s2 / nbr[v].length; } w = w2; }
      const nx = new Float64Array(n); let moved = false;
      for (let v = 0; v < n; v++) { const x = pos[v * 3], y = pos[v * 3 + 1], k = yb(y); nx[v] = w[v] > 1e-4 ? x + w[v] * (mapX(x, y, OL[k] + 0.003, OR[k] - 0.003) - x) : x; if (Math.abs(nx[v] - x) > 1e-7) moved = true; }
      if (!moved) continue;
      host.changed = true; q.resmooth = true; touched.add(host);
      for (let v = 0; v < map.length; v++) q.pos[v * 3] = nx[map[v]];
    }
    // trim on other parts lying on the frame or the glass follows it
    for (const pt of parts) { if (pt === host) continue; for (const q of pt.prims) { const Q = q.pos; const vs = []; for (let i = 0; i < Q.length; i += 3) { const y = Q[i + 1], yc = Math.max(y0, Math.min(y1, y)); if (y >= y0 - 0.01 && y <= y1 + 0.01 && Math.abs(Q[i + 2] - Z(yc)) < 0.03 && Q[i] > OL[yb(y)] && Q[i] < OR[yb(y)]) vs.push(i / 3); }
      if (vs.length) { moveVerts(pt, q, vs, (x, y, z) => [mapX(x, y, OL[yb(y)] + 0.003, OR[yb(y)] - 0.003), y, z]); touched.add(pt); } } }
    return { touched: [...touched], text: `${name} sides now run straight up and down: glass width at the bottom ${cm(R(y0) - L(y0))} → ${cm(XR - XL)}, at the top ${cm(R(y1) - L(y1))} → ${cm(XR - XL)}; the frame round it moved with it and the outside of the body stayed where it was` };
  },
  attach(ctx, { clusters, surface }) { // bring floating pieces onto the surface next to them; a piece with an arm gets its arm lengthened, otherwise the piece moves
    const out = [];
    for (const cl of clusters) {
      const ax = cl.axis, dir = cl.dir; // move along axis ax in direction dir (+1/-1) to reach the surface
      const items = cl.items, inner = it => { let e = -Infinity; for (const v of it.verts) e = Math.max(e, dir * it.prim.pos[v * 3 + ax]); return e; };
      const arm = items.reduce((a, b) => inner(b) > inner(a) ? b : a), tip = inner(arm), P = arm.prim.pos;
      const foot = { min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity] };
      for (const v of arm.verts) if (dir * P[v * 3 + ax] >= tip - 0.01) for (let c = 0; c < 3; c++) { foot.min[c] = Math.min(foot.min[c], P[v * 3 + c]); foot.max[c] = Math.max(foot.max[c], P[v * 3 + c]); }
      let surf = Infinity, host = null; const pad = 0.025, mine = new Set(items.map(it => it.prim));
      // the surface is the first one met going from the tip in the move direction
      for (const pt of surface) for (const q of pt.prims) { if (mine.has(q)) continue; const Q = q.pos; for (let i = 0; i < Q.length; i += 3) {
        if ([0, 1, 2].some(c => c !== ax && (Q[i + c] < foot.min[c] - pad || Q[i + c] > foot.max[c] + pad))) continue;
        const s = dir * Q[i + ax]; if (s >= tip - 0.002 && s < surf) { surf = s; host = pt; } } }
      if (!host || surf - tip > 0.3) { out.push({ name: cl.name, done: false, why: `there is no surface within 30 cm of the ${cl.name} to attach it to` }); continue; }
      const gap = surf - tip;
      if (gap <= 0.003) { out.push({ name: cl.name, done: false, why: `the ${cl.name} already sits on ${host.name}` }); continue; }
      const d = gap + 0.001;
      if (items.length > 1) { // lengthen the arm: its outer end stays on the piece it holds, its inner end reaches the surface
        let lo = Infinity; for (const v of arm.verts) lo = Math.min(lo, dir * P[v * 3 + ax]);
        moveVerts(arm.part, arm.prim, arm.verts, (x, y, z) => { const p = [x, y, z], t = Math.max(0, Math.min(1, (dir * p[ax] - lo) / ((tip - lo) || 1))); p[ax] += dir * d * t; return p; });
        out.push({ name: cl.name, done: true, text: `${cl.name}: arm lengthened ${cm(d)} so it now meets ${host.name}; the ${cl.name} head stayed where it was`, host });
      } else {
        moveVerts(arm.part, arm.prim, arm.verts, (x, y, z) => { const p = [x, y, z]; p[ax] += dir * d; return p; });
        out.push({ name: cl.name, done: true, text: `${cl.name}: moved ${cm(d)} so it now sits on ${host.name}`, host });
      }
    }
    return out;
  },
  moveIslands(ctx, { items, delta }) { for (const it of items) moveVerts(it.part, it.prim, it.verts, (x, y, z) => [x + delta[0], y + delta[1], z + delta[2]]); return OPS.move.describe(delta); },
  scaleIslands(ctx, { items, factor, axis }) {
    const ax = axis == null ? [0, 1, 2] : [axis];
    for (const it of items) { const c = it.box.center; moveVerts(it.part, it.prim, it.verts, (x, y, z) => { const p = [x, y, z]; for (const a of ax) p[a] = c[a] + (p[a] - c[a]) * factor; return p; }); }
    return `${items.length} piece${items.length > 1 ? 's' : ''} resized by ${Math.round((factor - 1) * 100)}% about ${items.length > 1 ? 'their' : 'its'} own centre`;
  },
  scale(ctx, { parts, axis, factor, anchor }) {
    if (parts.length === 1 && parts[0].prims.length === 1) { // one mesh holding separate pieces far apart (a pair of lamps): each piece grows on its own
      const p = parts[0].prims[0], t = topology(p, 'pos'), groups = new Map();
      for (let v = 0; v < t.map.length; v++) { let r = t.map[v]; while (t.par[r] !== r) r = t.par[r]; (groups.get(r) || groups.set(r, []).get(r)).push(v); }
      const all = bbox(parts);
      if (groups.size > 1 && groups.size <= 16) {
        const boxes = [...groups.values()].map(vs => { const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity]; for (const v of vs) for (let c = 0; c < 3; c++) { mn[c] = Math.min(mn[c], p.pos[v * 3 + c]); mx[c] = Math.max(mx[c], p.pos[v * 3 + c]); } return { vs, mn, mx }; });
        const apart = boxes.every((a, i) => boxes.every((b, j) => i === j || [0, 1, 2].some(c => a.mn[c] > b.mx[c] + 0.05 * all.size[c] || b.mn[c] > a.mx[c] + 0.05 * all.size[c])));
        if (apart) {
          parts[0].changed = true; const ax = axis == null ? [0, 1, 2] : [axis];
          const grow = (b, k) => { const d = Math.max(...b.mx.map((m, c) => m - b.mn[c])) * k + 0.005; return { mn: b.mn.map(m => m - d), mx: b.mx.map(m => m + d) }; };
          const xfFor = b => (x, y, z) => { const c0 = b.mn.map((m, c) => (m + b.mx[c]) / 2); if (anchor !== 'center') c0[1] = b.mn[1]; const q = [x, y, z]; for (const a of ax) q[a] = c0[a] + (q[a] - c0[a]) * factor; return q; };
          const f = (x, y, z) => { const b = boxes.find(b => [x, y, z].every((q, c) => q >= b.mn[c] - 1e-6 && q <= b.mx[c] + 1e-6)); return b ? xfFor(b)(x, y, z) : [x, y, z]; };
          field(parts, f);
          // trim pieces of other parts that sit on a piece (a chrome bezel round a lens) grow with it, whole piece at a time
          const riders = [];
          for (const other of ctx.doc.parts) {
            if (other === parts[0] || other.removed || ctx.protect?.has(other)) continue;
            for (const q of other.prims) {
              const tq = topology(q, 'pos'), isl = new Map(); for (let v = 0; v < tq.map.length; v++) { let r = tq.map[v]; while (tq.par[r] !== r) r = tq.par[r]; (isl.get(r) || isl.set(r, []).get(r)).push(v); }
              for (const vs of isl.values()) {
                const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity]; for (const v of vs) for (let c = 0; c < 3; c++) { mn[c] = Math.min(mn[c], q.pos[v * 3 + c]); mx[c] = Math.max(mx[c], q.pos[v * 3 + c]); }
                const host = boxes.find(b => { const g = grow(b, 0), big = Math.max(...b.mx.map((m, c) => m - b.mn[c])); return [0, 1, 2].every(c => mx[c] >= g.mn[c] && mn[c] <= g.mx[c]) && Math.max(...mx.map((m, c) => m - mn[c])) <= big * 1.6; });
                if (!host) continue;
                const fx = xfFor(host); for (const v of vs) { const r = fx(q.pos[v * 3], q.pos[v * 3 + 1], q.pos[v * 3 + 2]); q.pos[v * 3] = r[0]; q.pos[v * 3 + 1] = r[1]; q.pos[v * 3 + 2] = r[2]; }
                q.resmooth = true; other.changed = true; if (!riders.includes(other.name)) riders.push(other.name);
              }
            }
          }
          return `${boxes.length} separate pieces each resized by ${Math.round((factor - 1) * 100)}% about their own centre${riders.length ? ' (trim on them resized too: ' + riders.join(', ') + ')' : ''}`;
        }
      }
    }
    const b = bbox(parts), c = b.center.slice(); if (anchor !== 'center') c[1] = b.min[1]; // grow or shrink from the base, so a part stays seated; wheels and lamps about their centre
    const ax = axis == null ? [0, 1, 2] : [axis];
    const f = (x, y, z) => { const p = [x, y, z]; for (const a of ax) p[a] = c[a] + (p[a] - c[a]) * factor; return p; }; f.affine = true;
    field(parts, f);
    const after = bbox(parts), names = ['width', 'height', 'length'];
    return ax.map(a => `${names[a]} ${cm(b.size[a])} → ${cm(after.size[a])}`).join(', ');
  },
  move(ctx, { parts, delta }) {
    const f = (x, y, z) => [x + delta[0], y + delta[1], z + delta[2]]; f.affine = true;
    field(parts, f);
    return OPS.move.describe(delta);
  },
  chop(ctx, { parts, amount, meters, region }) { // lower the top; the lowest fifth (where it meets the body) stays exactly where it is
    const b = region || bbox(parts), y0 = b.min[1], H = b.size[1], yb = y0 + 0.2 * H, drop = meters ?? amount * H, f = 1 - drop / (b.max[1] - yb);
    if (f < 0.3) fail('That would squash the part flat. Ask for a smaller drop.');
    field(parts, (x, y, z) => [x, y < yb ? y : yb + (y - yb) * f, z]);
    return `top lowered ${cm(drop)}: height ${cm(H)} → ${cm(H - drop)}, the join with the body left as it was`;
  },
  taper(ctx, { parts, amount, region }) { // sides lean inward toward the top (tumblehome)
    const b = region || bbox(parts), y0 = b.min[1], H = b.size[1] || 1, cx = b.center[0];
    field(parts, (x, y, z) => { const t = Math.max(0, Math.min(1, (y - y0) / H)); return [cx + (x - cx) * (1 - amount * Math.pow(t, 1.4)), y, z]; });
    const after = bbox(parts);
    return `sides now lean in toward the top: width at the top ${cm(b.size[0])} → about ${cm(b.size[0] * (1 - amount))} (overall ${cm(after.size[0])} at the base)`;
  },
  rake(ctx, { parts, amount, end, region }) { // slope the front or rear face: upper part moves toward the middle
    const b = region || bbox(parts), y0 = b.min[1], H = b.size[1] || 1, zc = b.center[2], half = b.size[2] / 2 || 1, s = end === 'front' ? -1 : 1, shift = amount * b.size[2];
    field(parts, (x, y, z) => { const t = Math.max(0, Math.min(1, (y - y0) / H)), w = Math.max(0, Math.min(1, ((z - zc) * s) / half)); return [x, y, z - s * shift * Math.pow(t, 1.3) * smoothstep(w)]; });
    return `${end} face slopes in: top edge moved ${cm(shift)} toward the middle`;
  },
  round(ctx, { parts, amount, region }) { // crown the top and roll its side and end edges down
    const b = region || bbox(parts), y0 = b.min[1], H = b.size[1] || 1, cx = b.center[0], cz = b.center[2], hw = b.size[0] / 2 || 1, hl = b.size[2] / 2 || 1, drop = amount * H;
    field(parts, (x, y, z) => { const t = Math.max(0, Math.min(1, (y - y0) / H)), up = smoothstep((t - 0.55) / 0.45), ex = Math.pow(Math.min(1, Math.abs(x - cx) / hw), 4), ez = Math.pow(Math.min(1, Math.abs(z - cz) / hl), 6); return [x, y - drop * up * Math.max(ex, ez * 0.7), z]; });
    return `top edges rolled down by up to ${cm(drop)} so the top is crowned instead of flat`;
  },
  blend(ctx, { parts, into, band }) { // flare the lower band of a part so its sides continue the surface it sits on
    const b = bbox(parts), y0 = b.min[1], H = b.size[1] || 1, depth = (band || 0.35) * H, cx = b.center[0];
    const slices = 40, z0 = b.min[2], L = b.size[2] || 1, sl = z => Math.max(0, Math.min(slices - 1, Math.floor((z - z0) / L * slices)));
    const host = new Float64Array(slices).fill(-1), own = new Float64Array(slices).fill(-1);
    for (const pt of into) for (const p of pt.prims) { const P = p.pos; for (let i = 0; i < P.length; i += 3) { const y = P[i + 1], z = P[i + 2]; if (y < y0 - 0.12 * H || y > y0 + 0.06 * H || z < z0 || z > z0 + L) continue; const s = sl(z); host[s] = Math.max(host[s], Math.abs(P[i] - cx)); } }
    for (const pt of parts) for (const p of pt.prims) { const P = p.pos; for (let i = 0; i < P.length; i += 3) { if (P[i + 1] > y0 + 0.06 * H) continue; const s = sl(P[i + 2]); own[s] = Math.max(own[s], Math.abs(P[i] - cx)); } }
    // per-slice step between the part's side and the surface below it; only small, consistent steps are closed
    const raw = Array.from({ length: slices }, (_, s) => host[s] > 0 && own[s] > 0 && Math.abs(host[s] - own[s]) <= Math.min(0.05, 0.1 * own[s]) ? host[s] - own[s] : null);
    const med = raw.map((_, s) => { const w = raw.slice(Math.max(0, s - 2), s + 3).filter(v => v != null).sort((x, y) => x - y); return w.length >= 3 ? w[w.length >> 1] : null; });
    const gap = med.map((_, s) => { const w = med.slice(Math.max(0, s - 3), s + 4).filter(v => v != null); return w.length ? w.reduce((x, y) => x + y, 0) / w.length : 0; });
    if (!gap.some(v => Math.abs(v) > 0.002)) return `the sides already meet the ${into.map(p => p.name).join(', ')} (step under 2 mm), nothing to flare`;
    const g = z => { const f = Math.max(0, Math.min(slices - 1.001, (z - z0) / L * slices - 0.5)), i = Math.floor(f), t = f - i; return gap[i] * (1 - t) + gap[Math.min(slices - 1, i + 1)] * t; };
    const ref = Math.max(...own.filter(v => v > 0));
    field(parts, (x, y, z) => { const w = 1 - smoothstep((y - y0) / depth); if (!w) return [x, y, z]; const k = 1 + g(z) * w / ref; return [cx + (x - cx) * k, y, z]; });
    return `lower ${cm(depth)} now flares to meet the ${into.map(p => p.name).join(', ')} side (largest step closed: ${cm(Math.max(...gap.map(Math.abs)))})`;
  },
  smooth(ctx, { parts, strength, region }) { // Taubin smoothing (no shrink), open borders held
    let moved = 0;
    for (const pt of parts) {
      pt.changed = true;
      for (const p of pt.prims) {
        const { map, n } = weld(p, 'pos'), nb = Array.from({ length: n }, () => new Set()), edgeCount = new Map(), idx = p.idx;
        for (let t = 0; t < idx.length; t += 3) for (let e = 0; e < 3; e++) { const a = map[idx[t + e]], c = map[idx[t + (e + 1) % 3]]; if (a === c) continue; nb[a].add(c); nb[c].add(a); const key = a < c ? a * 4294967296 + c : c * 4294967296 + a; edgeCount.set(key, (edgeCount.get(key) || 0) + 1); }
        const fixed = new Uint8Array(n); for (const [key, c] of edgeCount) if (c !== 2) { fixed[Math.floor(key / 4294967296)] = 1; fixed[key % 4294967296] = 1; }
        if (p.nor) { const first = new Int32Array(n).fill(-1); for (let v = 0; v < map.length; v++) { const w = map[v]; if (first[w] < 0) first[w] = v; else { const u = first[w]; if (p.nor[u * 3] * p.nor[v * 3] + p.nor[u * 3 + 1] * p.nor[v * 3 + 1] + p.nor[u * 3 + 2] * p.nor[v * 3 + 2] < 0.87) fixed[w] = 1; } } } // hard edges (split normals over 30°) are design lines: keep them
        const cap = Math.min(Math.max(...bbox([pt]).size), region ? Math.max(...region.max.map((v, c) => v - region.min[c])) : Infinity) * 0.01; // an area edit stays small next to the area
        const X = new Float64Array(n * 3); for (let v = 0; v < map.length; v++) for (let c = 0; c < 3; c++) X[map[v] * 3 + c] = p.pos[v * 3 + c];
        const inRegion = new Uint8Array(n).fill(1);
        if (region) for (let v = 0; v < n; v++) inRegion[v] = X[v * 3] >= region.min[0] && X[v * 3] <= region.max[0] && X[v * 3 + 1] >= region.min[1] && X[v * 3 + 1] <= region.max[1] && X[v * 3 + 2] >= region.min[2] && X[v * 3 + 2] <= region.max[2] ? 1 : 0;
        const start = X.slice();
        for (let it = 0; it < strength * 2; it++) {
          const f = it % 2 ? -0.53 : 0.5, Y = X.slice();
          for (let v = 0; v < n; v++) { if (fixed[v] || !inRegion[v] || !nb[v].size) continue; for (let c = 0; c < 3; c++) { let s = 0; for (const u of nb[v]) s += X[u * 3 + c]; Y[v * 3 + c] = X[v * 3 + c] + f * (s / nb[v].size - X[v * 3 + c]); } }
          X.set(Y);
        }
        for (let v = 0; v < n; v++) { const d = Math.hypot(X[v * 3] - start[v * 3], X[v * 3 + 1] - start[v * 3 + 1], X[v * 3 + 2] - start[v * 3 + 2]); if (d > cap) for (let c = 0; c < 3; c++) X[v * 3 + c] = start[v * 3 + c] + (X[v * 3 + c] - start[v * 3 + c]) * cap / d; moved = Math.max(moved, Math.min(d, cap)); }
        for (let v = 0; v < map.length; v++) for (let c = 0; c < 3; c++) p.pos[v * 3 + c] = X[map[v] * 3 + c];
        p.resmooth = true;
      }
    }
    return `surface smoothed (${strength} passes, largest local change ${(moved * 1000).toFixed(1)} mm); open borders and sharp design lines held in place`;
  },
  look(ctx, { prims, apply, name }) { // change how a surface looks (see-through, darker, glossy, matte): only the given primitives get the new look
    const mats = ctx.doc.json.materials || (ctx.doc.json.materials = []), out = [];
    for (const mi of new Set(prims.map(([, q]) => q.material).filter(m => m != null))) {
      const users = ctx.doc.parts.flatMap(pt => pt.prims.filter(q => q.material === mi).map(q => [pt, q]));
      const mine = new Set(prims.filter(([, q]) => q.material === mi).map(([, q]) => q));
      let use = mi;
      if (users.some(([, q]) => !mine.has(q))) { use = mats.length; mats.push(JSON.parse(JSON.stringify(mats[mi]))); mats[use].name = (mats[mi].name || 'material') + '_' + name.replace(/\W+/g, '_'); for (const q of mine) { q.p.material = use; q.material = use; } }
      const m = mats[use]; m.pbrMetallicRoughness = m.pbrMetallicRoughness || {};
      out.push(apply(m, mats[mi].name || 'material ' + mi) + (use !== mi ? ` (as its own material, so ${[...new Set(users.filter(([, q]) => !mine.has(q)).map(([pt]) => pt.name))].join(', ')} keep${users.length - mine.size > 1 ? '' : 's'} the old look)` : ''));
    }
    ctx.materialsChanged = true;
    return out.join('; ');
  },
  paint(ctx, { parts, color, name }) {
    const { json } = ctx.doc, mats = json.materials || (json.materials = []);
    const targetMats = new Set(parts.flatMap(pt => pt.prims.map(p => p.material)).filter(m => m != null && ctx.paintable(m)));
    if (!targetMats.size) return null;
    const touched = [];
    for (const mi of targetMats) {
      const users = ctx.doc.parts.flatMap(pt => pt.prims.filter(p => p.material === mi).map(p => [pt, p]));
      const allInside = users.every(([pt]) => parts.includes(pt));
      let use = mi;
      if (!allInside) { use = mats.length; mats.push(JSON.parse(JSON.stringify(mats[mi]))); mats[use].name = (mats[mi].name || 'paint') + '_' + name.replace(/\W+/g, '_'); for (const [pt, p] of users) if (parts.includes(pt)) { p.p.material = use; p.material = use; } }
      const m = mats[use]; m.pbrMetallicRoughness = m.pbrMetallicRoughness || {};
      const a = m.pbrMetallicRoughness.baseColorFactor?.[3] ?? 1; m.pbrMetallicRoughness.baseColorFactor = [...color, a];
      const textured = !!m.pbrMetallicRoughness.baseColorTexture; // a photo texture stays: the colour tints it
      touched.push((textured ? 'tinted ' : '') + (mats[mi].name || 'material ' + mi) + (use !== mi ? ' (as a new paint on ' + [...new Set(users.filter(([pt]) => parts.includes(pt)).map(([pt]) => pt.name))].join(', ') + ' only)' : ''));
    }
    ctx.materialsChanged = true;
    return `${touched.join(', ')} → ${name}`;
  },
  trim(ctx, { parts, side }) { // take away one section of a part ("the line across the top of the tailgate"), keep the rest
    const ax = { top: 1, bottom: 1, left: 0, right: 0, front: 2, rear: 2 }[side], hi = ['top', 'right', 'rear'].includes(side);
    if (ax == null) fail('Say which section to take away: the top, bottom, front, back, left or right.');
    const tris = []; // [prim, t, centroid]
    for (const pt of parts) for (const p of pt.prims) { const P = p.pos, I = p.idx; for (let t = 0; t < I.length; t += 3) tris.push([pt, p, t, (P[I[t] * 3 + ax] + P[I[t + 1] * 3 + ax] + P[I[t + 2] * 3 + ax]) / 3]); }
    if (!tris.length) fail('This part has no surface to trim.');
    let lo = Infinity, top = -Infinity; for (const x of tris) { lo = Math.min(lo, x[3]); top = Math.max(top, x[3]); }
    const span = top - lo; if (span < 1e-4) fail(`${parts.map(p => p.name).join(', ')} is flat across that direction, so there is no ${side} section to take away. Remove the whole part instead.`);
    // the section is the dense band at that end (a rail or line along the edge), else the outer 15%
    const B = 50, bins = new Array(B).fill(0), bin = c => Math.min(B - 1, Math.floor((hi ? top - c : c - lo) / span * B)); for (const x of tris) bins[bin(x[3])]++;
    const nz = bins.filter(Boolean).sort((a, b) => a - b), med = nz[Math.floor(nz.length / 2)] || 0; let k = 0;
    while (k < B * 0.4 && bins[k] > 2 * med) k++;
    if (!k) k = Math.round(B * 0.15);
    const cut = new Set(tris.filter(x => bin(x[3]) < k).map(x => x[1].k + ':' + x[2] + ':' + x[0].node));
    if (cut.size === tris.length) fail(`That is all of ${parts.map(p => p.name).join(', ')}; say “remove the …” to take the whole part away.`);
    let n = 0; const left = [];
    for (const pt of parts) { let any = false; for (const p of pt.prims) { const keep = []; for (let t = 0; t < p.idx.length; t += 3) { if (cut.has(p.k + ':' + t + ':' + pt.node)) { n++; any = true; continue; } keep.push(p.idx[t], p.idx[t + 1], p.idx[t + 2]); } if (keep.length !== p.idx.length) { p.idx = Uint32Array.from(keep); p.idxChanged = true; } } if (any) { pt.changed = true; left.push(pt.name); } }
    return `took away the ${side} section (${n} of ${tris.length} triangles, the outer ${cm(span * k / B)}) of ${left.join(', ')}; the rest is kept`;
  },
  remove(ctx, { parts }) {
    for (const pt of parts) { if (pt.node < 0) fail('This part is not placed by the scene, so it cannot be removed here.'); const n = ctx.doc.json.nodes[pt.node]; delete n.mesh; pt.removed = true; }
    return 'removed from the copy (still in the original)';
  },
  removePieces(ctx, { pieces }) { // stray pieces found by strayCandidates: their triangles go, holes are closed (one cut per primitive, so indices stay valid)
    const by = new Map(); for (const c of pieces) { if (ctx.protect.has(c.part)) continue; const a = by.get(c.prim) || []; a.push(c); by.set(c.prim, a); }
    const out = [];
    for (const [prim, cs] of by) { cs[0].part.changed = true; const holes = cutTris(prim, [...new Set(cs.flatMap(c => c.tris))]);
      out.push(cs.map(c => `piece ${c.id} (${c.kind}, ${Math.round(c.area * 1e4)} cm², ${c.tris.length} triangles)`).join(' and ') + ` taken off${holes ? `, ${holes} opening${holes > 1 ? 's' : ''} closed` : ''}`); }
    return out.join('; ');
  },
  /* "more detail" (2026-11-28): split every triangle into four. The original points stay exactly where they are; each
     new point sits on the curve its neighbours describe (Loop's edge rule), except on sharp edges and open borders,
     where it sits on the straight edge so crisp lines stay crisp. Colours and texture coordinates are carried over. */
  detail(ctx, { parts, levels = 1, maxTris = 1_500_000 }) {
    const tris = pt => pt.prims.reduce((n, p) => n + p.idx.length / 3, 0), before = parts.reduce((n, pt) => n + tris(pt), 0);
    const all = ctx.doc.parts.filter(p => !p.removed).reduce((n, pt) => n + tris(pt), 0);
    let lv = levels; while (lv > 1 && all + before * (4 ** lv - 1) > maxTris) lv--;
    if (all + before * (4 ** lv - 1) > maxTris) fail(`That would take the model from ${all.toLocaleString('en-US')} to about ${(all + before * 3).toLocaleString('en-US')} triangles, more than the ${maxTris.toLocaleString('en-US')} the app can edit. Name fewer parts.`);
    const crease = Math.cos(35 * Math.PI / 180), out = [];
    /* where another part sits on this one (lips, eyes and teeth on an animal's body), new points stay on the flat
       triangle, so the finer surface does not bulge into it */
    const others = ctx.doc.parts.filter(p => !p.removed && !parts.includes(p)), box = bbox(parts), R = Math.max(0.01, 0.015 * Math.hypot(...box.size)), grid = new Map(), gk = (x, y, z) => x + ',' + y + ',' + z;
    for (const o of others) for (const q of o.prims) for (let i = 0; i < q.pos.length; i += 3) { const k = gk(Math.floor(q.pos[i] / R), Math.floor(q.pos[i + 1] / R), Math.floor(q.pos[i + 2] / R)); let l = grid.get(k); if (!l) grid.set(k, l = []); l.push(q.pos[i], q.pos[i + 1], q.pos[i + 2]); }
    const near = grid.size ? (x, y, z) => { const a = Math.floor(x / R), b = Math.floor(y / R), c = Math.floor(z / R);
      for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) { const l = grid.get(gk(a + i, b + j, c + k)); if (l) for (let n = 0; n < l.length; n += 3) if ((l[n] - x) ** 2 + (l[n + 1] - y) ** 2 + (l[n + 2] - z) ** 2 < R * R) return true; }
      return false; } : null;
    for (const pt of parts) {
      pt.changed = true; const t0 = tris(pt);
      for (const p of pt.prims) for (let l = 0; l < lv; l++) subdivide(ctx.doc, p, crease, near);
      out.push(`${pt.name} ${t0.toLocaleString('en-US')} → ${tris(pt).toLocaleString('en-US')} triangles`);
    }
    return out.join('; ') + ' (finer curves; original points and sharp edges kept)';
  },
};
const SKIP_ATTR = /^(POSITION|NORMAL|TANGENT|JOINTS_\d+|WEIGHTS_\d+)$/;
function subdivide(doc, p, crease, near = null) {
  const P = p.pos, idx = p.idx, nv = P.length / 3, { map } = weld(p, 'pos');
  if (!p.extra) { p.extra = {}; for (const [name, a] of Object.entries(p.p.attributes || {})) if (!SKIP_ATTR.test(name)) { const acc = doc.json.accessors[a]; p.extra[name] = { type: acc.type, data: accessor(doc, a) }; } }
  /* rigged meshes (2026-11-29, Edgar: "add more polygons and more detail" on the animals): each new point takes the bone
     weights of the two points it sits between, and the face shapes (morph targets) are split the same way, so the
     animal still moves, blinks and opens its mouth after the finer mesh */
  if (p.bones === undefined) { const A = p.p.attributes || {}, sets = [];
    for (let s = 0; A['JOINTS_' + s] != null && A['WEIGHTS_' + s] != null; s++) sets.push({ j: accessor(doc, A['JOINTS_' + s]), w: accessor(doc, A['WEIGHTS_' + s]) });
    p.bones = sets.length ? sets : null; }
  if (p.morphs === undefined) p.morphs = (p.p.targets || []).map(t => Object.fromEntries(Object.entries(t).filter(([n]) => n === 'POSITION' || n === 'NORMAL').map(([n, a]) => [n, Array.from(accessor(doc, a))])));
  const bones = p.bones ? p.bones.map(x => ({ j: Array.from(x.j), w: Array.from(x.w) })) : null, morphs = p.morphs;
  const mixBones = (i, k) => { const m = new Map(); for (const x of bones) for (const v of [i, k]) for (let c = 0; c < 4; c++) { const w = x.w[v * 4 + c]; if (w > 0) m.set(x.j[v * 4 + c], (m.get(x.j[v * 4 + c]) || 0) + w / 2); }
    const top = [...m].sort((a, b) => b[1] - a[1]).slice(0, bones.length * 4), sum = top.reduce((n, t) => n + t[1], 0) || 1;
    bones.forEach((x, s) => { for (let c = 0; c < 4; c++) { const t = top[s * 4 + c]; x.j.push(t ? t[0] : 0); x.w.push(t ? t[1] / sum : 0); } }); };
  // per welded edge: the far corners of the faces on it, and whether the faces meet at a sharp angle
  const fn = []; for (let t = 0; t < idx.length; t += 3) fn.push(triN(P, idx[t], idx[t + 1], idx[t + 2]));
  const wedge = new Map(), wk = (a, b) => a < b ? a * 4294967296 + b : b * 4294967296 + a;
  for (let t = 0; t < idx.length; t += 3) for (let e = 0; e < 3; e++) {
    const a = map[idx[t + e]], b = map[idx[t + (e + 1) % 3]], k = wk(a, b); let w = wedge.get(k); if (!w) wedge.set(k, w = { opp: [], faces: [] });
    w.opp.push(idx[t + (e + 2) % 3]); w.faces.push(t / 3);
  }
  const point = new Map(); // welded edge -> new position, so both sides of a colour or texture seam get the same point
  const edgePoint = (i, j) => { const k = wk(map[i], map[j]); let q = point.get(k); if (q) return q; const w = wedge.get(k);
    let smooth = w.opp.length === 2; if (smooth) { const [n1, n2] = w.faces.map(f => fn[f]); smooth = n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2] >= crease; }
    if (smooth && near && near((P[i * 3] + P[j * 3]) / 2, (P[i * 3 + 1] + P[j * 3 + 1]) / 2, (P[i * 3 + 2] + P[j * 3 + 2]) / 2)) smooth = false;
    q = [0, 1, 2].map(c => smooth ? 0.375 * (P[i * 3 + c] + P[j * 3 + c]) + 0.125 * (P[w.opp[0] * 3 + c] + P[w.opp[1] * 3 + c]) : 0.5 * (P[i * 3 + c] + P[j * 3 + c]));
    point.set(k, q); return q; };
  const mid = new Map(), pos = Array.from(P), flat = Array.from(P), nor = p.nor ? Array.from(p.nor) : null, ex = Object.values(p.extra).map(x => ({ x, d: DIMS[x.type], out: Array.from(x.data) }));
  const vert = (i, j) => { const k = i < j ? i * 4294967296 + j : j * 4294967296 + i; let v = mid.get(k); if (v !== undefined) return v; v = pos.length / 3; mid.set(k, v);
    pos.push(...edgePoint(i, j)); for (let c = 0; c < 3; c++) flat.push(0.5 * (P[i * 3 + c] + P[j * 3 + c]));
    if (nor) { const n = [0, 1, 2].map(c => p.nor[i * 3 + c] + p.nor[j * 3 + c]), l = Math.hypot(...n) || 1; nor.push(n[0] / l, n[1] / l, n[2] / l); }
    for (const e of ex) for (let c = 0; c < e.d; c++) e.out.push(0.5 * (e.x.data[i * e.d + c] + e.x.data[j * e.d + c]));
    if (bones) mixBones(i, j);
    for (const t of morphs) for (const d of Object.values(t)) for (let c = 0; c < 3; c++) d.push(0.5 * (d[i * 3 + c] + d[j * 3 + c]));
    return v; };
  const ni = [];
  for (let t = 0; t < idx.length; t += 3) { const a = idx[t], b = idx[t + 1], c = idx[t + 2], ab = vert(a, b), bc = vert(b, c), ca = vert(c, a); ni.push(a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca); }
  p.pos = Float64Array.from(pos); p.orig = Float64Array.from(flat); p.idx = Uint32Array.from(ni);
  if (nor) { p.nor = Float64Array.from(nor); p.origNor = p.nor.slice(); }
  for (const e of ex) e.x.data = Float64Array.from(e.out);
  if (bones) p.bones = bones.map(x => ({ j: Float64Array.from(x.j), w: Float64Array.from(x.w) }));
  p.idxChanged = true; p.vertsChanged = true; p.resmooth = true; delete p.fields;
  return nv;
}

OPS.move.describe = delta => { const d = []; if (delta[1]) d.push((delta[1] > 0 ? 'up ' : 'down ') + cm(Math.abs(delta[1]))); if (delta[2]) d.push((delta[2] < 0 ? 'forward ' : 'back ') + cm(Math.abs(delta[2]))); if (delta[0]) d.push((delta[0] < 0 ? 'left ' : 'right ') + cm(Math.abs(delta[0]))); return 'moved ' + d.join(', '); };

/* ---------- checks ---------- */
function triGrid(prims, box, cell) {
  const g = new Map(), key = (i, j, k) => i + ',' + j + ',' + k, tris = [];
  for (const p of prims) { const P = p.pos, idx = p.idx; for (let t = 0; t < idx.length; t += 3) {
    const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3, mn = [0, 1, 2].map(q => Math.min(P[a + q], P[b + q], P[c + q])), mx = [0, 1, 2].map(q => Math.max(P[a + q], P[b + q], P[c + q]));
    if (mx.some((v, q) => v < box.min[q]) || mn.some((v, q) => v > box.max[q])) continue;
    const id = tris.length; tris.push([P[a], P[a + 1], P[a + 2], P[b], P[b + 1], P[b + 2], P[c], P[c + 1], P[c + 2]]);
    for (let i = Math.floor(mn[0] / cell); i <= Math.floor(mx[0] / cell); i++) for (let j = Math.floor(mn[1] / cell); j <= Math.floor(mx[1] / cell); j++) for (let k = Math.floor(mn[2] / cell); k <= Math.floor(mx[2] / cell); k++) { const kk = key(i, j, k); let l = g.get(kk); if (!l) g.set(kk, l = []); l.push(id); }
  } }
  return { g, tris, key };
}
function segTri(o, d, T) { // Möller–Trumbore, segment o + t d, t in (0,1)
  const e1 = [T[3] - T[0], T[4] - T[1], T[5] - T[2]], e2 = [T[6] - T[0], T[7] - T[1], T[8] - T[2]];
  const p = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]], det = e1[0] * p[0] + e1[1] * p[1] + e1[2] * p[2];
  if (Math.abs(det) < 1e-14) return false; const f = 1 / det, s = [o[0] - T[0], o[1] - T[1], o[2] - T[2]], u = f * (s[0] * p[0] + s[1] * p[1] + s[2] * p[2]); if (u < 1e-6 || u > 1 - 1e-6) return false;
  const q = [s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]], v = f * (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]); if (v < 1e-6 || u + v > 1 - 1e-6) return false;
  const t = f * (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]); return t > 1e-6 && t < 1 - 1e-6;
}
function crossings(A, B) { // edges of part A passing through the surface of part B
  const bA = bbox([A]), bB = bbox([B]), box = { min: bA.min.map((v, q) => Math.max(v, bB.min[q]) - 0.002), max: bA.max.map((v, q) => Math.min(v, bB.max[q]) + 0.002) };
  if (box.min.some((v, q) => v > box.max[q])) return 0;
  const cell = Math.max(0.02, Math.max(...box.max.map((v, q) => v - box.min[q])) / 40), grid = triGrid(B.prims, box, cell);
  if (!grid.tris.length) return 0;
  let hits = 0; const seen = new Set();
  for (const p of A.prims) { const P = p.pos, idx = p.idx; for (let t = 0; t < idx.length; t += 3) for (let e = 0; e < 3; e++) {
    const a = idx[t + e], b = idx[t + (e + 1) % 3], key = a < b ? a * 4294967296 + b : b * 4294967296 + a; if (seen.has(key)) continue; seen.add(key);
    const o = [P[a * 3], P[a * 3 + 1], P[a * 3 + 2]], q = [P[b * 3], P[b * 3 + 1], P[b * 3 + 2]];
    if ([0, 1, 2].some(c => Math.max(o[c], q[c]) < box.min[c] || Math.min(o[c], q[c]) > box.max[c])) continue;
    const d = [q[0] - o[0], q[1] - o[1], q[2] - o[2]], cand = new Set();
    for (let i = Math.floor(Math.min(o[0], q[0]) / cell); i <= Math.floor(Math.max(o[0], q[0]) / cell); i++) for (let j = Math.floor(Math.min(o[1], q[1]) / cell); j <= Math.floor(Math.max(o[1], q[1]) / cell); j++) for (let k = Math.floor(Math.min(o[2], q[2]) / cell); k <= Math.floor(Math.max(o[2], q[2]) / cell); k++) for (const id of grid.g.get(grid.key(i, j, k)) || []) cand.add(id);
    for (const id of cand) if (segTri(o, d, grid.tris[id])) { hits++; break; }
  } }
  return hits;
}
function asOriginal(pt) { return { ...pt, prims: pt.prims.map(p => ({ ...p, pos: p.orig })) }; }
export function checks(doc) {
  const changed = doc.parts.filter(p => p.changed && !p.removed), out = [];
  const finite = changed.every(pt => pt.prims.every(p => p.pos.every(Number.isFinite)));
  out.push({ name: 'Every edited point is a real number', pass: finite });
  if (!finite) return out;
  let tears = 0, orphans = 0;
  for (const pt of changed) for (const p of pt.prims) {
    // a tear = points that were welded together (one seam) no longer in the same place
    const { map, n } = weld(p, 'orig'), first = new Int32Array(n).fill(-1);
    for (let v = 0; v < map.length; v++) { const w = map[v]; if (first[w] < 0) { first[w] = v; continue; } const u = first[w], d0 = Math.hypot(p.orig[u * 3] - p.orig[v * 3], p.orig[u * 3 + 1] - p.orig[v * 3 + 1], p.orig[u * 3 + 2] - p.orig[v * 3 + 2]); if (Math.hypot(p.pos[u * 3] - p.pos[v * 3], p.pos[u * 3 + 1] - p.pos[v * 3 + 1], p.pos[u * 3 + 2] - p.pos[v * 3 + 2]) > 3 * d0 + 1e-6) tears++; }
    const before = topology(p, 'orig'), after = topology({ ...p, orig: p.pos }, 'orig');
    if (after.small > before.small) orphans += after.small - before.small;
  }
  out.push({ name: 'No new tears or holes in the edited parts', pass: tears === 0, detail: tears ? tears + ' seam points pulled apart' : 'every seam still closed' });
  out.push({ name: 'Orphan test: no new loose pieces under 50 cm²', pass: orphans === 0, detail: orphans ? orphans + ' pieces now under 50 cm²' : 'no new small pieces' });
  let worse = [], checked = 0;
  for (const A of changed) for (const B of doc.parts) {
    if (B === A || B.removed) continue;
    const bA = bbox([A]), bB = bbox([B]); if (bA.min.some((v, q) => v > bB.max[q] + 0.01) || bA.max.some((v, q) => v < bB.min[q] - 0.01)) continue;
    if (B.changed && doc.parts.indexOf(B) < doc.parts.indexOf(A)) continue; // each changed pair once
    const fa = A.prims[0].fields || [], fb = B.prims[0].fields || [];
    if (B.changed && fa.length && fa.length === fb.length && fa.every((f, i) => f === fb[i] && f.affine) && A.prims.every(p => !p.resmooth) && B.prims.every(p => !p.resmooth)) continue; // moved or scaled together as one: nothing new can cross
    checked++;
    const before = crossings(asOriginal(A), B.changed ? asOriginal(B) : B) + crossings(B.changed ? asOriginal(B) : B, asOriginal(A));
    const after = crossings(A, B) + crossings(B, A);
    if (after > before + Math.max(4, before * 0.05)) worse.push(`${A.name} now cuts through ${B.name} (${before} → ${after} crossing edges)`);
  }
  out.push({ name: 'Overlap test: edited parts do not newly cut through other parts', pass: !worse.length, detail: worse.length ? worse.join('; ') : `${checked} neighbouring part pairs checked` });
  return out;
}

/* ---------- GLB write ---------- */
export function writeGLB(doc) {
  const { json } = doc;
  const newData = [];
  const addView = (buf, target) => { json.bufferViews.push({ buffer: 0, byteLength: buf.length, ...(target ? { target } : {}) }); doc.views.push(buf); return json.bufferViews.length - 1; };
  const addAcc = (arr, type, min, max) => { const b = Buffer.from(Float32Array.from(arr).buffer); json.accessors.push({ bufferView: addView(b, 34962), componentType: 5126, count: arr.length / DIMS[type], type, ...(min ? { min, max } : {}) }); return json.accessors.length - 1; };
  for (const pt of doc.parts) {
    if (!pt.changed || pt.removed) continue;
    const node = pt.node >= 0 ? json.nodes[pt.node] : { mesh: pt.mesh };
    if (pt.shared && pt.node >= 0) { json.meshes.push(JSON.parse(JSON.stringify(json.meshes[pt.mesh]))); node.mesh = json.meshes.length - 1; pt.shared = false; pt.mesh = node.mesh; }
    const mesh = json.meshes[node.mesh], im = inv(pt.matrix), nt = [pt.matrix[0], pt.matrix[4], pt.matrix[8], 0, pt.matrix[1], pt.matrix[5], pt.matrix[9], 0, pt.matrix[2], pt.matrix[6], pt.matrix[10], 0, 0, 0, 0, 1];
    for (const p of pt.prims) {
      const trimOnly = p.idxChanged && !p.fields && !p.resmooth; // a section taken away: points and normals as they were
      if (p.nor && !trimOnly) { if (p.resmooth || !p.fields) recomputeNormals(p); else fieldNormals(p); }
      const local = new Float64Array(p.pos.length); for (let i = 0; i < local.length; i += 3) xf(im, p.pos, i, local);
      const mn = [0, 1, 2].map(c => { let v = Infinity; for (let i = c; i < local.length; i += 3) v = Math.min(v, local[i]); return Math.fround(v); }), mx = [0, 1, 2].map(c => { let v = -Infinity; for (let i = c; i < local.length; i += 3) v = Math.max(v, local[i]); return Math.fround(v); });
      const prim = mesh.primitives[p.k];
      prim.attributes.POSITION = addAcc(local, 'VEC3', mn, mx);
      if (p.idxChanged) { json.accessors.push({ bufferView: addView(Buffer.from(Uint32Array.from(p.idx).buffer), 34963), componentType: 5125, count: p.idx.length, type: 'SCALAR' }); prim.indices = json.accessors.length - 1; }
      if (p.nor && !trimOnly) { const ln = new Float64Array(p.nor.length); for (let i = 0; i < ln.length; i += 3) { xf(nt, p.nor, i, ln, 0); const l = Math.hypot(ln[i], ln[i + 1], ln[i + 2]) || 1; ln[i] /= l; ln[i + 1] /= l; ln[i + 2] /= l; } prim.attributes.NORMAL = addAcc(ln, 'VEC3'); }
      if (p.vertsChanged) { // more points than before: every other per-point attribute is written again at the new count
        for (const [name, x] of Object.entries(p.extra || {})) prim.attributes[name] = addAcc(x.data, x.type);
        delete prim.attributes.TANGENT; // viewers rebuild tangents when a normal map needs them
        if (p.bones) p.bones.forEach((x, s) => { // joints as whole numbers (glTF requires it), weights as they are
          const jb = Buffer.from(Uint16Array.from(x.j).buffer); json.accessors.push({ bufferView: addView(jb, 34962), componentType: 5123, count: x.j.length / 4, type: 'VEC4' }); prim.attributes['JOINTS_' + s] = json.accessors.length - 1;
          prim.attributes['WEIGHTS_' + s] = addAcc(x.w, 'VEC4'); });
      }
      if (prim.targets && p.vertsChanged && p.morphs?.length === prim.targets.length) // finer mesh: face shapes carried at the new count
        prim.targets = p.morphs.map(t => Object.fromEntries(Object.entries(t).map(([n, d]) => { const mn = [0, 1, 2].map(c => { let v = Infinity; for (let i = c; i < d.length; i += 3) v = Math.min(v, d[i]); return Math.fround(v); }), mx = [0, 1, 2].map(c => { let v = -Infinity; for (let i = c; i < d.length; i += 3) v = Math.max(v, d[i]); return Math.fround(v); }); return [n, addAcc(d, 'VEC3', n === 'POSITION' ? mn : undefined, n === 'POSITION' ? mx : undefined)]; })));
      else if (prim.targets) delete prim.targets; // morph targets would no longer line up with the edited shape
    }
  }
  // drop unreferenced views, pack the rest into one buffer
  const used = new Set(); for (const a of json.accessors || []) { if (a.bufferView != null) used.add(a.bufferView); if (a.sparse) { used.add(a.sparse.indices.bufferView); used.add(a.sparse.values.bufferView); } }
  for (const im of json.images || []) if (im.bufferView != null) used.add(im.bufferView);
  const remap = new Map(), views = [], parts = [], keptExt = []; let off = 0;
  json.bufferViews.forEach((v, i) => { if (!used.has(i)) return; const data = doc.views[i]; if (!data) fail('The model refers to missing data.');
    if (v._ext && doc.extBuffers?.[v._ext.buffer]) { // still in the layered model's source file: keep pointing at it
      let k = keptExt.indexOf(v._ext.buffer); if (k < 0) { keptExt.push(v._ext.buffer); k = keptExt.length - 1; }
      const nv = { buffer: 1 + k, byteOffset: v._ext.byteOffset, byteLength: data.length }; if (v.byteStride) nv.byteStride = v.byteStride; if (v.target) nv.target = v.target; if (v.name) nv.name = v.name;
      remap.set(i, views.length); views.push(nv); return; }
    const pad = (4 - off % 4) % 4; if (pad) { parts.push(Buffer.alloc(pad)); off += pad; }
    const nv = { buffer: 0, byteOffset: off, byteLength: data.length }; if (v.byteStride) nv.byteStride = v.byteStride; if (v.target) nv.target = v.target; if (v.name) nv.name = v.name;
    remap.set(i, views.length); views.push(nv); parts.push(data); off += data.length; });
  for (const a of json.accessors || []) { if (a.bufferView != null) a.bufferView = remap.get(a.bufferView); if (a.sparse) { a.sparse.indices.bufferView = remap.get(a.sparse.indices.bufferView); a.sparse.values.bufferView = remap.get(a.sparse.values.bufferView); } }
  for (const im of json.images || []) if (im.bufferView != null) im.bufferView = remap.get(im.bufferView);
  json.bufferViews = views;
  let bin = Buffer.concat(parts); if (bin.length % 4) bin = Buffer.concat([bin, Buffer.alloc(4 - bin.length % 4)]);
  json.buffers = [{ byteLength: bin.length }, ...keptExt.map(b => doc.extBuffers[b])];
  for (const v of views) delete v._stride;
  let js = Buffer.from(JSON.stringify(json)); if (js.length % 4) js = Buffer.concat([js, Buffer.alloc(4 - js.length % 4, 0x20)]);
  const h = Buffer.alloc(20); h.write('glTF'); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + js.length + bin.length, 8); h.writeUInt32LE(js.length, 12); h.write('JSON', 16);
  const bh = Buffer.alloc(8); bh.writeUInt32LE(bin.length); bh.write('BIN\0', 4);
  return Buffer.concat([h, js, bh, bin]);
}
export const sha = b => createHash('sha256').update(b).digest('hex');
