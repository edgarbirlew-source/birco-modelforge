/* Appearance versions: per-part colour, finish, see-through, tint and show/hide, saved apart from geometry.
   Append-only store; the shipped GLB and accepted geometry versions are never rewritten (MF-R002).
   GET  /api/appearance?source&modelId          current look + version list
   POST /api/appearance                          {source, modelId, sourceSha256, look, note} -> new version
   POST /api/appearance/restore                  {source, modelId, version}  (0 = the original look)
   GET  /api/appearance/glb?source&modelId[&version]      GLB with the look written into its materials (for the game)
   GET  /api/appearance/options?source&modelId   every saved look as a colour option, modelforge-appearance/1 */
import sharp from 'sharp';
import { randomUUID } from 'node:crypto';
import { mkdir, readFile, readdir, rename, stat, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { findModel } from './corrections.mjs';
import { readGLB, writeGLB, sha } from './edit-engine.mjs';
import { cleanLookDoc, gltfWithLook, parseKey, unpackTris, describeLook, LOOK_FORMAT, isEmptyLook, hexToLinear } from './public/mf-look.mjs';

const DIR = process.env.MF_APPEARANCE_DIR || '/data/appearance';
const MAX_BODY = 1024 * 1024;
const adir = (source, id) => join(DIR, source + '__' + id);
async function loadIndex(source, id) { try { return JSON.parse(await readFile(join(adir(source, id), 'index.json'), 'utf8')); } catch (e) { if (e.code === 'ENOENT') return { current: 0, versions: [] }; throw e; } }
async function saveIndex(source, id, ix) { const d = adir(source, id), t = join(d, '.' + randomUUID() + '.tmp'); await mkdir(d, { recursive: true, mode: 0o700 }); await writeFile(t, JSON.stringify(ix)); await rename(t, join(d, 'index.json')); }
const summary = v => ({ n: v.n, created: v.created, note: v.note, parts: Object.keys(v.look.parts).length, areas: v.look.regions.length, baseSha256: v.baseSha256 });

const srgbToLinear = x => x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
const linearToSrgb = x => x <= 0.0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - 0.055;
const luma = (p, i) => 0.2126 * p[i] + 0.7152 * p[i + 1] + 0.0722 * p[i + 2];
const byte = x => Math.min(255, Math.max(0, x));
// GLTFLoader leaves flipY off for embedded textures. Follow Closet's UV sampling
// on its 256px swatch image, including gamma, minimum mean, and sample count.
function outfitMean(doc, prim, texCoord, samples) {
  const a = doc.json.accessors?.[prim.attributes?.['TEXCOORD_' + texCoord]];
  if (!a) return 0.5;
  const view = doc.json.bufferViews?.[a.bufferView], b = doc.views[a.bufferView];
  const size = {5121: 1, 5123: 2, 5126: 4}[a.componentType];
  if (a.type !== 'VEC2' || a.sparse || !b || !size || !Number.isSafeInteger(a.count) || a.count <= 0 ||
      (a.componentType !== 5126 && !a.normalized)) throw new Error('unsupported UV layout');
  const get = {5121: 'readUInt8', 5123: 'readUInt16LE', 5126: 'readFloatLE'}[a.componentType];
  const stride = view.byteStride || size * 2, offset = a.byteOffset || 0, range = {5121: 255, 5123: 65535, 5126: 1}[a.componentType];
  if (offset + (a.count - 1) * stride + size * 2 > b.length) throw new Error('truncated UV data');
  const coord = x => Math.min(255, Math.max(0, Math.floor(x * 256)));
  let n = 0, sum = 0;
  for (let i = 0; i < a.count; i += Math.max(1, Math.floor(a.count / 3000))) {
    const u = coord(b[get](i * stride + offset) / range), v = coord(b[get](i * stride + offset + size) / range);
    if (!Number.isFinite(u) || !Number.isFinite(v)) throw new Error('non-finite UV');
    sum += srgbToLinear(luma(samples, (v * 256 + u) * 4) / 255); n++;
  }
  return Math.max(0.02, sum / n);
}

/* Bake colors only for authored options already in the exported character.
   External closet variants and vertex-color/scalp preview logic are not
   exported by this path; record a note rather than silently painting a fallback.
   Copy only material/texture objects, never meshes' vertex or animation data. */
async function bakeOutfitColors(doc, outfit, ownMesh, notes) {
  if (!outfit?.colors || !Object.keys(outfit.colors).length) return;
  const { json } = doc, layerOptions = new Map(), nodes = json.nodes || [];
  const visited = new Set();
  const stack = [...(json.scenes?.[json.scene || 0]?.nodes || [])].reverse();
  while (stack.length) {
    const i = stack.pop(), n = nodes[i];
    if (!n || visited.has(i)) continue;
    visited.add(i);
    for (const c of [...(n.children || [])].reverse()) stack.push(c);
    const e = n.extras || {};
    if (e.mf_layer && e.mf_option) {
      const opts = layerOptions.get(e.mf_layer) || [];
      opts.push({ index: i, id: e.mf_option, def: e.mf_default !== false });
      layerOptions.set(e.mf_layer, opts);
    }
  }
  const sampled = new Map(), addedTextures = new Map(), claimed = new Set(), noted = new Set();
  let derivedBytes = 0;
  const note = (layer, message) => {
    const s = layer + ': ' + message;
    if (!noted.has(s)) { notes.push(s); noted.add(s); }
  };
  for (const [layer, hex] of Object.entries(outfit.colors)) {
    const lin = hexToLinear(hex);
    if (!lin) continue;
    const options = layerOptions.get(layer) || [], selected = Object.hasOwn(outfit.layers || {}, layer) ? outfit.layers[layer] : null;
    const opt = selected !== null ? options.find(o => o.id === selected) : options.find(o => o.def) || options[0];
    if (!opt) { note(layer, 'selected Closet option is not embedded in this GLB; its color was not exported'); continue; }
    let matched = false;
    const todo = [opt.index], seen = new Set();
    while (todo.length) {
      const i = todo.pop(), node = nodes[i];
      if (!node || seen.has(i)) continue;
      seen.add(i);
      if (i !== opt.index && node.extras?.mf_layer && node.extras?.mf_option) continue;
      for (const c of node.children || []) todo.push(c);
      if (node.mesh == null || claimed.has(i)) continue;
      claimed.add(i);
      matched = true;
      for (const [k, prim] of json.meshes[node.mesh].primitives.entries()) {
        const src = json.materials[prim.material] || {}, pbr = src.pbrMetallicRoughness || {}, map = pbr.baseColorTexture;
        if (node.extras?.mf_vc_tint && prim.attributes?.COLOR_0 != null) {
          note(layer, 'point-color tint is only supported in the Closet preview'); continue;
        }
        if (layer === 'hair' && /^scalp/.test(src.name || '')) {
          note(layer, 'scalp color remains on the original material'); continue;
        }
        if (!map && /sole|^lens$|_under$|^pad$/i.test(src.name || '')) continue;
        const m = structuredClone(src), p = m.pbrMetallicRoughness ||= {};
        let factor = lin;
        if (map) {
          try {
            const t = json.textures?.[map.index], img = json.images?.[t?.source];
            if (t?.extensions || map.extensions || !['image/png', 'image/jpeg'].includes(img?.mimeType) ||
                !Buffer.isBuffer(doc.views[img.bufferView])) throw new Error('unsupported albedo map');
            const encoded = doc.views[img.bufferView], limits = { limitInputPixels: 4096 * 4096 };
            if (!sampled.has(t.source)) sampled.set(t.source,
              sharp(encoded, limits).toColourspace('srgb').ensureAlpha().resize(256, 256, { fit: 'fill', kernel: 'linear' }).raw().toBuffer());
            const mean = outfitMean(doc, prim, map.texCoord ?? 0, await sampled.get(t.source));
            const mS = 255 * linearToSrgb(mean);
            const gain = Math.min(188 / Math.max(mS, 1), 1.6);
            const wanted = lin.map(v => Math.min(4, v / srgbToLinear(188 / 255)));
            factor = wanted.map(v => Math.min(1, v));
            const boost = wanted.map(v => Math.max(1, v));
            const key = [map.index, Math.round(mS), ...boost].join(':');
            if (!addedTextures.has(key)) {
              const { data, info } = await sharp(encoded, limits).toColourspace('srgb').ensureAlpha().raw().toBuffer({ resolveWithObject: true });
              const level = new Uint8ClampedArray(1);
              const channels = boost.map(b => Uint8Array.from({length: 256}, (_, l) => Math.round(byte(255 * linearToSrgb(Math.min(1, srgbToLinear(l / 255) * b))))));
              for (let x = 0; x < data.length; x += 4) {
                level[0] = byte(188 + (luma(data, x) - mS) * gain);
                for (let c = 0; c < 3; c++) data[x + c] = channels[c][level[0]];
              }
              const png = await sharp(data, { raw: {width: info.width, height: info.height, channels: 4} }).png().toBuffer();
              if (derivedBytes + png.length > 32 * 1024 * 1024) throw new Error('derived albedo limit');
              derivedBytes += png.length;
              const v = json.bufferViews.push({ buffer: 0, byteLength: png.length }) - 1;
              doc.views.push(png);
              const source = json.images.push({ bufferView: v, mimeType: 'image/png' }) - 1;
              addedTextures.set(key, json.textures.push({ ...t, source }) - 1);
            }
            p.baseColorTexture.index = addedTextures.get(key);
          } catch {
            note(layer, 'an albedo map could not be safely baked; its original color was kept'); continue;
          }
        }
        p.baseColorFactor = [...factor, pbr.baseColorFactor?.[3] ?? 1];
        ownMesh(i).primitives[k].material = json.materials.push(m) - 1;
      }
    }
    if (!matched) note(layer, 'selected Closet option has no embedded mesh to recolor');
  }
}

/* Write a look into a GLB's materials. Positions, normals, UVs and skins keep their bytes; areas become extra primitives that reuse them. */
export async function bakeLook(bytes, look, { baseSha256 = null } = {}) {
  const doc = await readGLB(Buffer.from(bytes)), { json } = doc, notes = [];
  json.materials = json.materials || [];
  const regionsOk = !baseSha256 || baseSha256 === sha(Buffer.from(bytes));
  const nodeOf = k => { const p = parseKey(k); return p && json.nodes?.[p.node]?.mesh != null ? p : null; };
  const own = new Set();
  const ownMesh = node => { // a mesh placed by several nodes (four wheels) gets its own copy here, so the look stays on this node
    const n = json.nodes[node]; if (own.has(node)) return json.meshes[n.mesh];
    const users = json.nodes.filter(x => x.mesh === n.mesh).length;
    if (users > 1) { json.meshes.push(JSON.parse(JSON.stringify(json.meshes[n.mesh]))); n.mesh = json.meshes.length - 1; }
    own.add(node); return json.meshes[n.mesh];
  };
  const addMat = (src, l, tag) => { json.materials.push(gltfWithLook(src, l, tag)); return json.materials.length - 1; };
  const drop = new Map(); // mesh -> Set(prim index)
  const extra = new Map(); // mesh -> [primitive]
  const used = new Set();
  await bakeOutfitColors(doc, look.outfit, ownMesh, notes);
  for (const [k, l] of Object.entries(look.parts || {})) {
    const p = nodeOf(k); if (!p) { notes.push(`${k}: not on this model`); continue; }
    const mesh = ownMesh(p.node), prim = mesh.primitives[p.prim]; if (!prim) { notes.push(`${k}: not on this model`); continue; }
    if (l.hidden) { const s = drop.get(mesh) || new Set(); s.add(p.prim); drop.set(mesh, s); continue; }
    prim.material = addMat(json.materials[prim.material] || {}, l, 'look');
    if (l.finish === 'paint' || l.finish === 'gloss' || l.finish === 'chrome' || json.materials[prim.material].extensions?.KHR_materials_clearcoat) used.add('KHR_materials_clearcoat');
  }
  for (const r of look.regions || []) {
    if (!regionsOk) { notes.push(`${r.label}: drawn on another version of the model, so it was left out`); continue; }
    const p = nodeOf(r.part); if (!p) { notes.push(`${r.label}: not on this model`); continue; }
    const pt = doc.parts.find(x => x.node === p.node), q = pt?.prims.find(x => x.k === p.prim); if (!q) { notes.push(`${r.label}: not on this model`); continue; }
    const mesh = ownMesh(p.node), prim = mesh.primitives[p.prim], tris = unpackTris(r.tris), nt = q.idx.length / 3;
    if (tris.some(t => t >= nt)) { notes.push(`${r.label}: does not fit this model`); continue; }
    const inArea = new Uint8Array(nt); for (const t of tris) inArea[t] = 1;
    if (!q.keep) q.keep = new Uint8Array(nt).fill(1); // earlier areas on the same piece already took their triangles out
    const rest = [], mine = [];
    for (let t = 0; t < nt; t++) { if (!q.keep[t]) continue; (inArea[t] ? mine : rest).push(q.idx[t * 3], q.idx[t * 3 + 1], q.idx[t * 3 + 2]); if (inArea[t]) q.keep[t] = 0; }
    prim.indices = addIndex(doc, rest);
    if (!r.look?.hidden) {
      const np = JSON.parse(JSON.stringify(prim)); np.indices = addIndex(doc, mine);
      np.material = addMat(json.materials[q.material] || {}, r.look || {}, r.id); np.extras = { ...(np.extras || {}), birco_area: r.label };
      (extra.get(mesh) || extra.set(mesh, []).get(mesh)).push(np);
    }
  }
  for (const [mesh, list] of extra) mesh.primitives.push(...list);
  for (const [mesh, s] of drop) mesh.primitives = mesh.primitives.filter((_, i) => !s.has(i));
  for (const n of json.nodes || []) if (n.mesh != null && !json.meshes[n.mesh].primitives.length) delete n.mesh;
  if (json.materials.some(m => m.extensions?.KHR_materials_clearcoat)) used.add('KHR_materials_clearcoat');
  if (used.size) json.extensionsUsed = [...new Set([...(json.extensionsUsed || []), ...used])];
  json.asset = { ...(json.asset || {}), extras: { ...(json.asset?.extras || {}), birco_appearance: LOOK_FORMAT } };
  return { bytes: writeGLB(doc), notes };
}
function addIndex(doc, list) {
  const { json } = doc, big = list.some(v => v > 65535), b = big ? Buffer.from(Uint32Array.from(list).buffer) : Buffer.from(Uint16Array.from(list).buffer);
  const pad = b.length % 4 ? Buffer.concat([b, Buffer.alloc(4 - b.length % 4)]) : b;
  json.bufferViews.push({ buffer: 0, byteLength: pad.length, target: 34963 }); doc.views.push(pad);
  json.accessors.push({ bufferView: json.bufferViews.length - 1, componentType: big ? 5125 : 5123, count: list.length, type: 'SCALAR' });
  return json.accessors.length - 1;
}

/* The game's colour-options view: each saved look as an option, by node name, in glTF material terms. */
export async function optionsFor(bytes, ix, title) {
  const doc = await readGLB(Buffer.from(bytes)), { json } = doc;
  const name = k => { const p = parseKey(k); const n = json.nodes?.[p?.node]; return n ? (n.name || 'node_' + p.node) + (json.meshes[n.mesh]?.primitives.length > 1 ? '#' + p.prim : '') : k; };
  const opt = v => ({ version: v.n, name: v.note || 'Look ' + v.n, created: v.created,
    parts: Object.fromEntries(Object.entries(v.look.parts).map(([k, l]) => { const p = parseKey(k), n = json.nodes?.[p.node], prim = n && json.meshes[n.mesh]?.primitives[p.prim];
      const m = l.hidden ? null : gltfWithLook(json.materials?.[prim?.material] || {}, l); return [name(k), m ? { hidden: false, baseColorFactor: m.pbrMetallicRoughness.baseColorFactor, metallicFactor: m.pbrMetallicRoughness.metallicFactor, roughnessFactor: m.pbrMetallicRoughness.roughnessFactor, alphaMode: m.alphaMode || 'OPAQUE', look: l, says: describeLook(l) } : { hidden: true }]; })),
    areas: v.look.regions.map(r => ({ on: name(r.part), label: r.label, triangles: r.count, says: describeLook(r.look) })),
    ...(v.look.paint ? { paint: v.look.paint } : {}), ...(v.look.character ? { character: v.look.character } : {}) });   // creature paint: body-part colours, applied with mf-paint.mjs (docs/INTEGRATION_CONTRACT.md §4b)
  return { format: LOOK_FORMAT, asset: title, current: ix.current, note: 'Node names are the contract. Each option lists only the parts it changes; everything else keeps the shipped material. Areas need the baked GLB (/api/appearance/glb).', options: [{ version: 0, name: 'Original', parts: {}, areas: [] }, ...ix.versions.map(opt)] };
}

/* A look is saved against one build of a model (baseSha256) and keyed by node index (n12.p0). When the model is rebuilt
   (Edgar 2026-11-26: monster v8 added a tailgate part, so every node after it moved down one and his orange wheel caps would
   have landed on the next part), carry the look over by node name: find the old build among the kept files by its hash,
   read which node and material each key meant, and point it at the node of the same name in the new build. Areas (painted
   triangle sets) only fit the build they were drawn on, so they are left off a rebuilt model. */
const shaByFile = new Map();
async function fileBySha(root, want) {
  const dirs = [join(root, 'models/data'), join(root, 'workbench/data')];
  for (const d of dirs) {
    const names = await readdir(d).catch(() => []);
    for (const n of names) {
      if (!n.endsWith('.glb')) continue;
      const f = join(d, n), st = await stat(f).catch(() => null); if (!st) continue;
      const key = st.mtimeMs + ':' + st.size; let m = shaByFile.get(f);
      if (m?.key !== key) { m = { key, sha: sha(await readFile(f)) }; shaByFile.set(f, m); }
      if (m.sha === want) return f;
    }
  }
  return null;
}
export async function carryLook(root, look, baseSha256, bytes) {
  if (!look || !baseSha256 || baseSha256 === sha(Buffer.from(bytes))) return { look, carried: false };
  const oldFile = await fileBySha(root, baseSha256); if (!oldFile) return { look, carried: false };
  const [o, n] = [(await readGLB(await readFile(oldFile))).json, (await readGLB(Buffer.from(bytes))).json];
  const idx = new Map(); (n.nodes || []).forEach((x, i) => { if (x.name && x.mesh != null && !idx.has(x.name)) idx.set(x.name, i); });
  const matName = (j, node, prim) => { const m = j.meshes?.[j.nodes?.[node]?.mesh]?.primitives?.[prim]?.material; return m == null ? null : (j.materials?.[m]?.name ?? null); };
  const move = k => {
    const p = parseKey(k); const nm = o.nodes?.[p?.node]?.name; const ni = nm != null ? idx.get(nm) : undefined; if (ni === undefined) return null;
    const prims = n.meshes?.[n.nodes[ni].mesh]?.primitives || []; const want = matName(o, p.node, p.prim);
    let pi = want != null ? prims.findIndex((_, i) => matName(n, ni, i) === want) : -1; if (pi < 0) pi = p.prim < prims.length ? p.prim : -1;
    return pi < 0 ? null : `n${ni}.p${pi}`;
  };
  const parts = {}, names = {};
  for (const [k, l] of Object.entries(look.parts || {})) { const k2 = move(k); if (k2) { parts[k2] = l; if (look.names?.[k]) names[k2] = look.names[k]; } }
  return { look: { ...look, parts, regions: [], names }, carried: true };
}

async function body(req) { let n = 0; const c = []; for await (const x of req) { n += x.length; if (n > MAX_BODY) throw new RangeError('too large'); c.push(x); } return JSON.parse(Buffer.concat(c).toString('utf8')); }

export async function handleAppearance(req, res, url, { json, send, root }) {
  const p = url.pathname;
  try {
    if (req.method === 'GET') {
      const source = url.searchParams.get('source') || '', id = url.searchParams.get('modelId') || '';
      const t = await findModel(root, source, id).catch(e => { if (e.code === 'ENOENT') return null; throw e; });
      if (!t) return json(res, 404, { error: 'Choose a saved model that still exists.' });
      const ix = await loadIndex(source, id), bytes = await readFile(t.file);
      for (const v of ix.versions) { const c = await carryLook(root, v.look, v.baseSha256, bytes); if (c.carried) { v.look = c.look; v.baseSha256 = t.info.sha256; v.carried = true; } }
      const cur = ix.versions.find(v => v.n === ix.current) || null;
      if (p === '/api/appearance') return json(res, 200, { model: t.info, current: ix.current, look: cur?.look || null, versions: ix.versions.map(summary) });
      if (p === '/api/appearance/options') return json(res, 200, await optionsFor(bytes, ix, t.info.title));
      if (p === '/api/appearance/glb') {
        const want = url.searchParams.has('version') ? +url.searchParams.get('version') : ix.current;
        const v = ix.versions.find(x => x.n === want);
        if (want && !v) return json(res, 404, { error: 'That look is not available.' });
        const out = v ? await bakeLook(bytes, v.look, { baseSha256: v.baseSha256 }) : { bytes, notes: [] };
        return send(res, 200, out.bytes, { 'Content-Type': 'model/gltf-binary', 'Content-Length': out.bytes.length, 'Cache-Control': 'no-store',
          'Content-Disposition': `attachment; filename="${id}${v ? '_look' + v.n : ''}.glb"`, ...(out.notes.length ? { 'X-MF-Notes': encodeURIComponent(out.notes.join('; ')).slice(0, 1500) } : {}) });
      }
      return json(res, 404, { error: 'Not found.' });
    }
    if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
    if (!/^application\/json/i.test(String(req.headers['content-type'] || ''))) return json(res, 415, { error: 'Use JSON.' });
    let b; try { b = await body(req); } catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: 'This look is too large or damaged.' }); }
    if (typeof b.source !== 'string' || typeof b.modelId !== 'string') return json(res, 400, { error: 'Choose a model.' });
    const t = await findModel(root, b.source, b.modelId).catch(e => { if (e.code === 'ENOENT') return null; throw e; });
    if (!t) return json(res, 404, { error: 'Choose a saved model that still exists.' });
    const ix = await loadIndex(b.source, b.modelId);
    if (p === '/api/appearance/restore') {
      if (!Number.isInteger(b.version) || b.version < 0 || (b.version && !ix.versions.some(v => v.n === b.version))) return json(res, 404, { error: 'That look is not available.' });
      ix.current = b.version; await saveIndex(b.source, b.modelId, ix);
      return json(res, 200, { ok: true, current: ix.current, look: ix.versions.find(v => v.n === ix.current)?.look || null });
    }
    if (p !== '/api/appearance') return json(res, 404, { error: 'Not found.' });
    if (b.sourceSha256 !== t.info.sha256) return json(res, 409, { error: 'The model changed since you opened it. Reload, then save the look again.' });
    let look; try { look = cleanLookDoc(b.look); } catch (e) { return json(res, 400, { error: e.message }); }
    if (!b.look || !('outfit' in b.look)) { const prev = ix.versions.find(v => v.n === ix.current)?.look?.outfit; if (prev) look.outfit = prev; }   // saving part looks keeps the saved outfit
    if (!b.look || !('paint' in b.look)) { const prev = ix.versions.find(v => v.n === ix.current)?.look?.paint; if (prev) look.paint = prev; }   // ... and the saved creature paint
    if (!b.look || !('character' in b.look)) { const prev = ix.versions.find(v => v.n === ix.current)?.look?.character; if (prev) look.character = prev; }   // ... and the animal character
    if (!Object.keys(look.parts).length && !look.regions.length && !look.outfit && !look.paint && !look.character && !(b.look && ('outfit' in b.look || 'paint' in b.look || 'character' in b.look) && ix.current)) return json(res, 400, { error: 'Nothing is changed yet. Pick a part and change it first, or choose Original look.' });
    for (const r of look.regions) if (isEmptyLook(r.look)) return json(res, 400, { error: `${r.label} has no change yet.` });
    const n = ix.versions.reduce((m, v) => Math.max(m, v.n), 0) + 1;
    ix.versions.push({ n, created: new Date().toISOString(), note: String(b.note || '').trim().slice(0, 120) || 'Look ' + n, look, baseSha256: t.info.sha256, geometryVersion: t.info.version });
    ix.current = n; await saveIndex(b.source, b.modelId, ix);
    return json(res, 201, { ok: true, current: n, versions: ix.versions.map(summary) });
  } catch (e) { console.error('appearance:', e.code || e.name, e.message); return json(res, 503, { error: 'Could not reach saved looks. Nothing was changed.' }); }
}
