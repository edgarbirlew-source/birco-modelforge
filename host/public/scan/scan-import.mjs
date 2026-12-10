// Phone scan import (Edgar 2026-12-06): read a scan exported by Polycam, Scaniverse, Apple Object Capture, 3d Scanner App,
// KIRI, Luma or any app as GLB/glTF, OBJ (+MTL and textures), PLY (mesh or point cloud), USDZ (USDA or the binary USDC that
// Apple apps write), or a ZIP of those; stand it upright, keep its true size (phone lidar scans are in metres), put it on the
// floor, centre it, lay its long side along the length axis (Z, like every vehicle in ModelForge), thin it to the chosen
// triangle count, and write one GLB. Uses three.js r187 loaders (USDC needs r187; the rest of the app stays on r160) and
// meshoptimizer's simplifier, both MIT. Nothing here talks to the server.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OBJLoader } from 'three/addons/loaders/OBJLoader.js';
import { MTLLoader } from 'three/addons/loaders/MTLLoader.js';
import { PLYLoader } from 'three/addons/loaders/PLYLoader.js';
import { USDLoader } from 'three/addons/loaders/USDLoader.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { unzipSync } from 'three/addons/libs/fflate.module.js';
import { MeshoptSimplifier } from 'three/addons/libs/meshopt_simplifier.module.js';

export const UNIT_M = { m: 1, cm: 0.01, mm: 0.001, in: 0.0254, ft: 0.3048 };
export const UPS = ['y', 'z', '-z', 'x', '-x', '-y'];   // which axis of the file points at the sky
export const UP_WORDS = { y: 'as scanned', z: 'tipped up from lying on its back', '-z': 'tipped up from lying on its front', x: 'stood up from its right side', '-x': 'stood up from its left side', '-y': 'turned the right way up' };
const MAIN = ['glb', 'gltf', 'usdz', 'usdc', 'usda', 'usd', 'obj', 'ply'];
const APPS = [[/polycam/i, 'Polycam'], [/scaniverse/i, 'Scaniverse'], [/niantic/i, 'Scaniverse'], [/object ?capture|photogrammetrysession|realitykit|com\.apple\.reality/i, 'Apple Object Capture'],
  [/reality ?composer/i, 'Reality Composer'], [/3d ?scanner ?app|laan ?labs/i, '3d Scanner App'], [/kiri/i, 'KIRI Engine'], [/luma ?ai|lumalabs/i, 'Luma AI'], [/metascan/i, 'Metascan'],
  [/record3d/i, 'Record3D'], [/sitescape/i, 'SiteScape'], [/heges/i, 'Heges'], [/trnio/i, 'Trnio'], [/qlone/i, 'Qlone'], [/realityscan|capturing ?reality/i, 'RealityScan'],
  [/blender/i, 'Blender'], [/sketchfab/i, 'Sketchfab'], [/poly ?haven/i, 'Poly Haven'], [/meshlab/i, 'MeshLab'], [/cloudcompare/i, 'CloudCompare']];
const ext = n => (String(n).toLowerCase().match(/\.([a-z0-9]+)$/) || [])[1] || '';
const base = n => String(n).split(/[\\/]/).pop().toLowerCase();

// Which app made it: read the text in the first and last 64 KB of each file (headers, comments, generator fields).
export function detectApp(entries) {
  const dec = new TextDecoder('latin1');
  for (const e of entries) {
    const b = e.data, head = dec.decode(b.subarray(0, 65536)), tail = b.length > 65536 ? dec.decode(b.subarray(Math.max(65536, b.length - 65536))) : '';
    for (const [re, app] of APPS) if (re.test(head) || re.test(tail) || re.test(e.name)) return app;
  }
  return 'unknown';
}

// Files (File objects or {name, data}) -> flat list of {name, data: Uint8Array}; ZIPs are opened.
export async function expand(files) {
  const out = [];
  for (const f of files) {
    const data = f.data instanceof Uint8Array ? f.data : new Uint8Array(await f.arrayBuffer());
    if (ext(f.name) === 'zip') { const z = unzipSync(data); for (const [n, d] of Object.entries(z)) if (!n.endsWith('/') && !/(^|\/)(__MACOSX|\.)/.test(n)) out.push({ name: n, data: d, fromZip: f.name }); }
    else out.push({ name: f.name, data });
  }
  return out;
}

function manager(entries) {
  const urls = new Map(), made = [];
  for (const e of entries) { const u = URL.createObjectURL(new Blob([e.data])); made.push(u); urls.set(base(e.name), u); urls.set(e.name.toLowerCase(), u); }
  const m = new THREE.LoadingManager();
  m.setURLModifier(u => { if (/^(blob|data):/.test(u)) return u; let k = u; try { k = decodeURIComponent(u); } catch {} return urls.get(k.toLowerCase()) || urls.get(base(k)) || u; });
  m.dispose = () => made.forEach(u => URL.revokeObjectURL(u));
  return m;
}
const idle = m => new Promise(ok => { let done = false; const fin = () => { if (!done) { done = true; ok(); } }; m.onLoad = fin; setTimeout(fin, 20000); setTimeout(() => { if (!m.itemsLoading) fin(); }, 50); });
const buf = d => d.buffer.slice(d.byteOffset, d.byteOffset + d.byteLength);

function plyHeader(data) {
  const t = new TextDecoder('latin1').decode(data.subarray(0, 4096)), h = t.slice(0, t.indexOf('end_header') + 10);
  return { verts: +(h.match(/element vertex (\d+)/) || [])[1] || 0, faces: +(h.match(/element face (\d+)/) || [])[1] || 0, comments: (h.match(/^comment .*$/gm) || []).join('\n') };
}

// Read the scan into a three.js object (unchanged size and orientation) plus what we learned about it.
export async function readScan(files) {
  const entries = await expand(files);
  const main = MAIN.map(x => entries.find(e => ext(e.name) === x)).find(Boolean);
  if (!main) throw new Error('No scan found. Pick a GLB, glTF, OBJ, PLY or USDZ file (or a ZIP holding one). LAS and E57 point clouds are not read yet: export the scan as GLB, OBJ, PLY or USDZ from the scanning app.');
  const format = ['usdc', 'usda', 'usd'].includes(ext(main.name)) ? 'usdz' : ext(main.name);
  const mgr = manager(entries); let root, pointCloud = false, defaults = { up: 'y', units: 'm' }, note = '';
  try {
    if (format === 'glb' || format === 'gltf') {
      const g = await new GLTFLoader(mgr).parseAsync(format === 'glb' ? buf(main.data) : new TextDecoder().decode(main.data), '');
      root = g.scene;
    } else if (format === 'usdz') {
      const usd = new USDLoader(mgr);
      root = await new Promise((ok, bad) => { try { usd.parse(ext(main.name) === 'usdz' ? buf(main.data) : (ext(main.name) === 'usda' ? new TextDecoder().decode(main.data) : buf(main.data)), '', ok, bad); } catch (e) { bad(e); } });
    } else if (format === 'obj') {
      const obj = new OBJLoader(mgr), text = new TextDecoder().decode(main.data);
      const lib = (text.match(/^mtllib\s+(.+)$/m) || [])[1], mtl = entries.find(e => ext(e.name) === 'mtl' && (!lib || base(e.name) === base(lib.trim()))) || entries.find(e => ext(e.name) === 'mtl');
      if (mtl) { const mats = new MTLLoader(mgr).parse(new TextDecoder().decode(mtl.data), ''); mats.preload(); obj.setMaterials(mats); }
      else if (lib) note = 'The OBJ names a material file (' + lib.trim() + ') that was not picked, so it has no colours. Pick the OBJ, its MTL and its pictures together, or a ZIP of them.';
      root = obj.parse(text); await idle(mgr);
    } else if (format === 'ply') {
      const h = plyHeader(main.data); if (/z[_ -]?up/i.test(h.comments)) defaults.up = 'z';
      const geo = new PLYLoader(mgr).parse(buf(main.data));
      pointCloud = !geo.index && !h.faces;
      const colours = !!geo.getAttribute('color');
      if (pointCloud) {
        root = new THREE.Group(); root.add(new THREE.Points(geo, new THREE.PointsMaterial({ size: 0.004, vertexColors: colours, color: colours ? 0xffffff : 0x9aa7b5 })));
      } else {
        if (!geo.getAttribute('normal')) geo.computeVertexNormals();
        root = new THREE.Group(); root.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: colours, color: colours ? 0xffffff : 0xb9c2cc, roughness: 0.85, metalness: 0 })));
      }
    }
  } finally { setTimeout(() => mgr.dispose(), 60000); }   // textures keep reading their blob URLs a moment longer
  if (!root) throw new Error('Could not read ' + main.name + '.');
  root.updateMatrixWorld(true);
  const s = stats(root);
  if (!s.triangles && !s.points) throw new Error('The file opened but holds no surface or points.');
  const box = new THREE.Box3().setFromObject(root, true), size = box.getSize(new THREE.Vector3()), big = Math.max(size.x, size.y, size.z);
  if ((format === 'obj' || format === 'ply') && big > 80) defaults.units = 'mm';   // phone scans are metres; a part more than 80 "metres" across was saved in millimetres
  return { root, format, main: main.name, entries, sourceApp: detectApp(entries), pointCloud, defaults, note, ...s, trianglesInFile: s.triangles, rawSize: size };
}

export function stats(root) {
  let triangles = 0, points = 0, vertices = 0, textured = false, vertexColours = false;
  root.traverse(o => {
    if (!o.geometry) return; const g = o.geometry, n = g.getAttribute('position')?.count || 0;
    if (o.isPoints) { points += n; return; }
    if (!o.isMesh) return;
    vertices += n; triangles += (g.index ? g.index.count : n) / 3;
    if (g.getAttribute('color')) vertexColours = true;
    for (const m of [].concat(o.material || [])) if (m && m.map) textured = true;
  });
  return { triangles: Math.round(triangles), points, vertices, textured, vertexColours };
}

const Q = (axis, deg) => new THREE.Quaternion().setFromAxisAngle(axis, THREE.MathUtils.degToRad(deg));
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
export function upQuat(up) {
  return { y: new THREE.Quaternion(), z: Q(X, -90), '-z': Q(X, 90), x: Q(Z, 90), '-x': Q(Z, -90), '-y': Q(X, 180) }[up] || new THREE.Quaternion();
}

// Wrap the scan: true size (units), upright (up), long side along Z (turn: 'auto' or degrees), centred, standing on y = 0.
export function arrange(scan, { units = 'm', up = 'y', turn = 'auto' } = {}) {
  const scale = UNIT_M[units] || 1, pivot = new THREE.Group(), wrap = new THREE.Group();
  pivot.name = 'scan_upright'; wrap.name = 'scan';
  if (scan.root.parent) scan.root.parent.remove(scan.root);
  pivot.add(scan.root); wrap.add(pivot);
  const qUp = upQuat(up);
  pivot.quaternion.copy(qUp); pivot.scale.setScalar(scale); wrap.updateMatrixWorld(true);
  let deg = Number(turn);
  if (turn === 'auto') { const s = new THREE.Box3().setFromObject(wrap, true).getSize(new THREE.Vector3()); deg = s.x > s.z * 1.1 ? 90 : 0; }
  pivot.quaternion.copy(Q(Y, deg).multiply(qUp)); wrap.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(wrap, true), c = box.getCenter(new THREE.Vector3());
  pivot.position.set(-c.x, -box.min.y, -c.z); wrap.updateMatrixWorld(true);
  const size = box.getSize(new THREE.Vector3());
  const r = v => Math.round(v * 1000) / 1000;
  return { object: wrap, turn: deg, units, scale, up, dims_m: { x: r(size.x), y: r(size.y), z: r(size.z) } };
}

// meshoptimizer simplification to about `target` triangles in all; point clouds are thinned to 3 million points.
export async function simplify(root, target, { err = 0.05, force = false } = {}) {   // force: reach the budget even if the shape suffers (game budgets)
  await MeshoptSimplifier.ready;
  const total = stats(root).triangles; let changed = false;
  splitGroups(root);
  const meshes = []; root.traverse(o => { if (o.isMesh && o.geometry) meshes.push(o); if (o.isPoints) thinPoints(o, 3e6); });
  if (!target || total <= target) return { changed, triangles: total };
  const ratio = target / total;
  for (const m of meshes) {
    let g = m.geometry; if (g.morphAttributes && Object.keys(g.morphAttributes).length) continue;
    if (!g.index) g = mergeVertices(g, 1e-6);
    const pos = g.getAttribute('position'), P = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) { P[i * 3] = pos.getX(i); P[i * 3 + 1] = pos.getY(i); P[i * 3 + 2] = pos.getZ(i); }
    const I = new Uint32Array(g.index.array), want = Math.max(3, Math.floor(I.length / 3 * ratio) * 3);
    if (want >= I.length) { m.geometry = g; continue; }
    let [out] = MeshoptSimplifier.simplify(I, P, 3, want, err, []);
    if (force && out.length > want * 1.15) [out] = MeshoptSimplifier.simplifySloppy(new Uint32Array(out), P, 3, null, want, 1);   // a hard budget: sloppy collapse for the rest
    m.geometry = compact(g, out); changed = true;
  }
  return { changed, triangles: stats(root).triangles };
}
// A mesh with several materials (OBJ + MTL) becomes one mesh per material, so thinning keeps every material.
function splitGroups(root) {
  const todo = []; root.traverse(o => { if (o.isMesh && Array.isArray(o.material) && o.geometry.groups.length > 1) todo.push(o); });
  for (const o of todo) {
    const g = o.geometry, parent = o.parent, idx = g.index;
    g.groups.forEach((gr, k) => {
      const part = new THREE.BufferGeometry(), count = Math.min(gr.count, (idx ? idx.count : g.getAttribute('position').count) - gr.start);
      if (count <= 0) return;
      if (idx) { for (const [n, a] of Object.entries(g.attributes)) part.setAttribute(n, a); part.setIndex(new THREE.BufferAttribute(new Uint32Array(idx.array.subarray(gr.start, gr.start + count)), 1)); }
      else for (const [n, a] of Object.entries(g.attributes)) { const k2 = a.itemSize; part.setAttribute(n, new THREE.BufferAttribute(a.array.slice(gr.start * k2, (gr.start + count) * k2), k2, a.normalized)); }
      const m = new THREE.Mesh(part, o.material[gr.materialIndex ?? k] || o.material[0]);
      m.name = (o.name || 'scan') + '_' + (m.material?.name || k); m.position.copy(o.position); m.quaternion.copy(o.quaternion); m.scale.copy(o.scale);
      parent.add(m);
    });
    parent.remove(o);
  }
}
function compact(g, index) {   // keep only the vertices the new triangles use
  const remap = new Int32Array(g.getAttribute('position').count).fill(-1); let n = 0;
  for (let i = 0; i < index.length; i++) { const v = index[i]; if (remap[v] < 0) remap[v] = n++; index[i] = remap[v]; }
  const out = new THREE.BufferGeometry();
  for (const [name, a] of Object.entries(g.attributes)) {
    const k = a.itemSize, arr = new (a.array.constructor)(n * k);
    for (let v = 0; v < remap.length; v++) { const w = remap[v]; if (w < 0) continue; for (let j = 0; j < k; j++) arr[w * k + j] = a.getComponent ? a.getComponent(v, j) : a.array[v * k + j]; }
    out.setAttribute(name, new THREE.BufferAttribute(arr, k, a.normalized));
  }
  out.setIndex(new THREE.BufferAttribute(n > 65535 ? index : new Uint16Array(index), 1));
  if (!out.getAttribute('normal')) out.computeVertexNormals();
  return out;
}
function thinPoints(p, cap) {
  const g = p.geometry, n = g.getAttribute('position').count; if (n <= cap) return;
  const step = n / cap, out = new THREE.BufferGeometry();
  for (const [name, a] of Object.entries(g.attributes)) { const k = a.itemSize, arr = new (a.array.constructor)(cap * k);
    for (let i = 0; i < cap; i++) { const v = Math.floor(i * step); for (let j = 0; j < k; j++) arr[i * k + j] = a.array[v * k + j]; }
    out.setAttribute(name, new THREE.BufferAttribute(arr, k, a.normalized)); }
  p.geometry = out;
}

// Materials the Workbench and the game read the same way: physically based, colour + texture kept.
export function tidyMaterials(root) {
  root.traverse(o => {
    if (!o.isMesh) return;
    const one = m => {
      if (!m || m.isMeshStandardMaterial || m.isMeshBasicMaterial) { if (m && o.geometry.getAttribute('color') && !m.map && m.vertexColors !== true && o.geometry.groups.length < 2) m.vertexColors = true; return m; }
      const n = new THREE.MeshStandardMaterial({ name: m.name, color: m.color ? m.color.clone() : 0xffffff, map: m.map || null, normalMap: m.normalMap || null, transparent: !!m.transparent, opacity: m.opacity ?? 1,
        vertexColors: !!o.geometry.getAttribute('color'), roughness: 0.85, metalness: 0, side: m.side ?? THREE.FrontSide });
      return n;
    };
    o.material = Array.isArray(o.material) ? o.material.map(one) : one(o.material);
    if (Array.isArray(o.material) && !o.geometry.groups.length) o.material = o.material[0];
  });
}

export async function toGLB(object, { maxTexture = 4096 } = {}) {
  const r = await new GLTFExporter().parseAsync(object, { binary: true, maxTextureSize: maxTexture, onlyVisible: true });
  return r;   // ArrayBuffer
}

export async function sha256(data) {
  const h = await crypto.subtle.digest('SHA-256', data);
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('');
}

// ---- Game-ready copy (2026-12-10, from a Gemini scan brief) ----
// Triangle budgets a game or a phone can carry without trouble, and what each is for.
export const GAME_BUDGETS = [[5000, '5,000: background, far away, phones'], [15000, '15,000: props and scenery'], [40000, '40,000: hero object, close up']];

// Bakes every node's position, turn and size into its points, so the file opens with no transforms anywhere (scale
// 1, 1, 1 on every node), standing on the floor at 0, 0, 0 with its middle over the origin. Metres are kept. glTF's own
// axes are used (Y up, front facing +Z, as the Workbench and the game read them).
export function bakeTransforms(object) {
  object.updateMatrixWorld(true);
  const out = new THREE.Group(); out.name = object.name || 'model';
  const meshes = []; object.traverse(o => { if ((o.isMesh || o.isPoints) && o.geometry && o.visible !== false) meshes.push(o); });
  for (const o of meshes) {
    if (o.isSkinnedMesh) throw new Error('This model has a skeleton (it is rigged). A game-ready copy of a rigged model is not made here: export it from the Workbench instead.');
    const g = o.geometry.clone(); g.applyMatrix4(o.matrixWorld);
    if (o.matrixWorld.determinant() < 0 && g.index) { const I = g.index.array; for (let i = 0; i < I.length; i += 3) { const t = I[i + 1]; I[i + 1] = I[i + 2]; I[i + 2] = t; } }   // a mirrored node: keep the faces pointing out
    const m = o.isPoints ? new THREE.Points(g, o.material) : new THREE.Mesh(g, o.material); m.name = o.name || 'part'; out.add(m);
  }
  const box = new THREE.Box3().setFromObject(out), c = box.getCenter(new THREE.Vector3());
  const shift = new THREE.Matrix4().makeTranslation(-c.x, -box.min.y, -c.z);
  out.children.forEach(m => m.geometry.applyMatrix4(shift));
  const size = box.getSize(new THREE.Vector3()), r = v => Math.round(v * 1000) / 1000;
  return { object: out, dims_m: { x: r(size.x), y: r(size.y), z: r(size.z) } };
}

// Pictures as WebP (much smaller than PNG; EXT_texture_webp, which three.js, Unity's glTFast, Godot 4 and Babylon read).
// Draco is left off on purpose: the ModelForge viewer and the game load meshes without a Draco decoder.
export function webpTextures(root) {
  let n = 0;
  root.traverse(o => { if (!o.isMesh) return; for (const m of [].concat(o.material || [])) for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap'])
    if (m?.[k] && m[k].userData?.mimeType !== 'image/webp') { m[k].userData = { ...m[k].userData, mimeType: 'image/webp' }; n++; } });
  return n;
}

// The whole game-ready copy: a clone thinned to `budget` triangles, transforms baked, on the floor, centred, optional
// WebP pictures, written as GLB. The scan on screen is not changed.
export async function gameReady(object, { budget = 15000, webp = true, maxTexture = 2048 } = {}) {
  const copy = object.clone(true);
  copy.traverse(o => { if (o.isMesh && o.geometry) { o.geometry = o.geometry.clone(); o.material = Array.isArray(o.material) ? o.material.map(m => m.clone()) : o.material?.clone(); } });
  const holder = new THREE.Group(); holder.add(copy);
  const thin = await simplify(holder, budget, { err: 0.25, force: true });
  const baked = bakeTransforms(holder);
  const pictures = webp ? webpTextures(baked.object) : 0;
  const glb = await new GLTFExporter().parseAsync(baked.object, { binary: true, maxTextureSize: maxTexture, onlyVisible: true });
  return { glb, triangles: thin.triangles, dims_m: baked.dims_m, webp: pictures };
}
