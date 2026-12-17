// Character source records (docs/CHARACTER_LINEAGE.md): one record per character ties its source art, build settings
// and every version together. The hand-written records live in public/models/characters.json; this module reads each
// version's GLB (read only) and adds its sha256, status, facts and what it changed from the version before.
// GET /api/characters (signed in) serves the result; tools/characters/lineage.mjs --check runs the same code in CI.
import { createHash } from 'node:crypto';
import { readFileSync, existsSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
// No dependencies: reads the glTF JSON chunk and the binary chunk directly.
//
// Each part of a character gets its own fingerprint, so a version can say what it changed:
//   mesh     = every primitive's POSITION and index bytes (morph targets and skin weights excluded)
//   textures = every image's bytes
//   skeleton = joint names and inverse bind matrices
//   weights  = JOINTS_0/WEIGHTS_0 bytes (these change whenever the mesh changes)
//   moves    = the animation clips (names, keys, targets)
//   face     = morph target names and bytes, eye/lid nodes and the faceRig extras
// A fingerprint is the first 16 hex characters of a sha256. Same bytes, same fingerprint.

const fp = h => h.digest('hex').slice(0, 16);
const BYTES = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
const COMPS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT2: 4, MAT3: 9, MAT4: 16 };

export function parseGlb(buf) {
  if (buf.length < 20 || buf.readUInt32LE(0) !== 0x46546c67) throw new Error('not a GLB file');
  let off = 12, json = null, bin = null;
  while (off + 8 <= buf.length) {
    const len = buf.readUInt32LE(off), type = buf.readUInt32LE(off + 4), body = buf.subarray(off + 8, off + 8 + len);
    if (type === 0x4e4f534a) json = JSON.parse(body.toString('utf8'));
    else if (type === 0x004e4942) bin = body;
    off += 8 + len;
  }
  if (!json) throw new Error('GLB has no JSON chunk');
  return { json, bin: bin || Buffer.alloc(0) };
}

// The raw bytes behind a buffer view (for a meshopt-compressed view: the compressed bytes, still deterministic).
function viewBytes(g, vi) {
  const v = g.json.bufferViews?.[vi]; if (!v) return Buffer.alloc(0);
  const m = v.extensions?.EXT_meshopt_compression;
  const src = m || v;
  return g.bin.subarray(src.byteOffset || 0, (src.byteOffset || 0) + src.byteLength);
}
function accessorBytes(g, ai) {
  const a = g.json.accessors?.[ai]; if (!a) return Buffer.alloc(0);
  const head = Buffer.from(JSON.stringify([a.componentType, a.type, a.count, a.normalized || false, a.byteOffset || 0, a.sparse ? 1 : 0]));
  if (a.bufferView === undefined) return head;
  const v = g.json.bufferViews[a.bufferView];
  if (v.extensions?.EXT_meshopt_compression) return Buffer.concat([head, viewBytes(g, a.bufferView)]);
  const size = BYTES[a.componentType] * COMPS[a.type], stride = v.byteStride || size, start = (v.byteOffset || 0) + (a.byteOffset || 0);
  if (stride === size) return Buffer.concat([head, g.bin.subarray(start, start + size * a.count)]);
  const out = Buffer.alloc(size * a.count);
  for (let i = 0; i < a.count; i++) g.bin.copy(out, i * size, start + i * stride, start + i * stride + size);
  return Buffer.concat([head, out]);
}

// Image size from the header (PNG, JPEG, WebP). null when it cannot tell.
export function imageSize(b) {
  if (b.length > 24 && b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  if (b.length > 4 && b[0] === 0xff && b[1] === 0xd8) {
    let i = 2;
    while (i + 9 < b.length) {
      if (b[i] !== 0xff) { i++; continue; }
      const mk = b[i + 1], len = b.readUInt16BE(i + 2);
      if (mk >= 0xc0 && mk <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(mk)) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
      i += 2 + len;
    }
    return null;
  }
  if (b.length > 30 && b.toString('ascii', 0, 4) === 'RIFF' && b.toString('ascii', 8, 12) === 'WEBP') {
    const k = b.toString('ascii', 12, 16);
    if (k === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)];
    if (k === 'VP8L') { const n = b.readUInt32LE(21); return [1 + (n & 0x3fff), 1 + ((n >> 14) & 0x3fff)]; }
    if (k === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
  }
  return null;
}

const EYEISH = /^(eye|eyeball|eyesocket|lid|lidupper|lidlower|socket)([._ -]|$)|eye\.(l|r)$|^eyeSocket|^eyelids?$/i;

export function glbFacts(buf) {
  const g = parseGlb(buf), j = g.json;
  const mesh = createHash('sha256'), tex = createHash('sha256'), skel = createHash('sha256'), wts = createHash('sha256'), anim = createHash('sha256'), face = createHash('sha256');
  let tris = 0, verts = 0;
  const morphNames = new Set(); let morphPrims = 0;
  for (const m of j.meshes || []) {
    const names = m.extras?.targetNames || [];
    for (const p of m.primitives || []) {
      const pos = p.attributes?.POSITION, n = pos !== undefined ? j.accessors[pos].count : 0;
      verts += n;
      const mode = p.mode ?? 4;
      if (mode === 4) tris += p.indices !== undefined ? j.accessors[p.indices].count / 3 : n / 3;
      if (pos !== undefined) mesh.update(accessorBytes(g, pos));
      if (p.indices !== undefined) mesh.update(accessorBytes(g, p.indices));
      for (const k of ['JOINTS_0', 'WEIGHTS_0']) if (p.attributes?.[k] !== undefined) wts.update(accessorBytes(g, p.attributes[k]));
      if (p.targets?.length) {
        morphPrims++;
        p.targets.forEach((t, i) => {
          const nm = names[i] || `target_${i}`; morphNames.add(nm); face.update(nm);
          for (const k of Object.keys(t).sort()) face.update(accessorBytes(g, t[k]));
        });
      }
    }
  }
  const images = (j.images || []).map(im => {
    const b = im.bufferView !== undefined ? viewBytes(g, im.bufferView) : Buffer.alloc(0);
    tex.update(b);
    return { mime: im.mimeType || null, size: imageSize(b), bytes: b.length };
  });
  const nodes = j.nodes || [];
  const jointSet = new Set();
  for (const s of j.skins || []) {
    for (const ji of s.joints || []) { jointSet.add(ji); skel.update(String(nodes[ji]?.name || ji)); }
    if (s.inverseBindMatrices !== undefined) skel.update(accessorBytes(g, s.inverseBindMatrices));
  }
  const clips = (j.animations || []).map(a => a.name || 'clip');
  for (const a of j.animations || []) {
    anim.update(a.name || '');
    for (const s of a.samplers || []) { anim.update(accessorBytes(g, s.input)); anim.update(accessorBytes(g, s.output)); }
    for (const c of a.channels || []) anim.update(`${nodes[c.target?.node]?.name}:${c.target?.path}`);
  }
  const eyeNodes = nodes.map(n => n.name || '').filter(n => EYEISH.test(n));
  for (const n of eyeNodes) face.update(n);
  const faceRigExtras = j.scenes?.[j.scene || 0]?.extras?.faceRig || j.extras?.faceRig ||
    nodes.map(n => n.extras?.faceRig).find(Boolean) || (j.meshes || []).map(m => m.extras?.faceRig).find(Boolean) || null;
  if (faceRigExtras) face.update(JSON.stringify(faceRigExtras));
  const maxTex = images.reduce((a, i) => Math.max(a, ...(i.size || [0])), 0);
  return {
    triangles: Math.round(tris), vertices: verts,
    meshes: (j.meshes || []).length, materials: (j.materials || []).length,
    textures: images.length, texture_max_px: maxTex || null,
    bones: jointSet.size, clips,
    face_shapes: [...morphNames].sort(),
    eye_nodes: eyeNodes,
    face_rig: faceRigExtras ? (faceRigExtras.look || 'yes') : null,
    meshopt: (j.extensionsUsed || []).includes('EXT_meshopt_compression'),
    fingerprints: {
      mesh: fp(mesh),
      textures: images.length ? fp(tex) : null,
      skeleton: jointSet.size ? fp(skel) : null,
      weights: jointSet.size ? fp(wts) : null,
      moves: clips.length ? fp(anim) : null,
      face: morphNames.size || eyeNodes.length || faceRigExtras ? fp(face) : null,
    },
  };
}

export const sha256 = buf => createHash('sha256').update(buf).digest('hex');



const MODELS = join(dirname(fileURLToPath(import.meta.url)), 'public', 'models');
export const FILE = join(MODELS, 'characters.json');
const PARTS = ['mesh', 'textures', 'skeleton', 'weights', 'moves', 'face'];
const COMPUTED = ['title', 'date', 'glb', 'sha256', 'status', 'why', 'facts', 'changed'];

export function libraryIndex(root = MODELS) {
  const lib = JSON.parse(readFileSync(join(root, 'library.json'), 'utf8')).models;
  const arc = JSON.parse(readFileSync(join(root, 'archive.json'), 'utf8')).models;
  const idx = new Map();
  for (const m of arc) idx.set(m.id, { ...m, where: 'archive' });
  for (const m of lib) idx.set(m.id, { ...m, where: 'library' });   // the library wins over an archived copy
  return idx;
}
const FACTS = new Map();
function factsFor(f) {
  const st = statSync(f), key = f + ':' + st.mtimeMs + ':' + st.size;
  let r = FACTS.get(key);
  if (!r) { const b = readFileSync(f); r = { sha: sha256(b), facts: glbFacts(b) }; FACTS.set(key, r); }
  return r;
}
const glbPath = (root, g) => join(root, g.replace(/^\/?models\//, ''));

// What a version changed from the one before it, part by part.
export function changedParts(prev, cur) {
  if (!prev || !cur) return null;
  return PARTS.filter(p => (prev.fingerprints[p] || null) !== (cur.fingerprints[p] || null));
}

export function build(doc, { root = MODELS } = {}) {
  const idx = libraryIndex(root), errors = [];
  const out = structuredClone(doc);
  for (const c of out.characters) {
    const art = new Set((c.source_art || []).map(a => a.id));
    for (const a of c.source_art || []) {
      if (a.thumb && !existsSync(join(root, a.thumb))) errors.push(`${c.id}: source art thumb ${a.thumb} is missing`);
      if (a.sha256 && !/^[0-9a-f]{64}$/.test(a.sha256)) errors.push(`${c.id}: source art ${a.id} sha256 is not a sha256`);
    }
    for (const line of c.lines || []) {
      if (line.source_art && !art.has(line.source_art)) errors.push(`${c.id}/${line.id}: source_art ${line.source_art} is not one of this character's source art`);
      let prevFacts = null;
      for (const v of line.versions) {
        if (v.lib) for (const k of COMPUTED) delete v[k];
        if (!v.lib) {
          if (!v.step || !v.title) errors.push(`${c.id}/${line.id}: a version needs lib, or step and title`);
          prevFacts = null; continue;
        }
        const m = idx.get(v.lib);
        if (!m) { errors.push(`${c.id}/${line.id}: ${v.lib} is in neither library.json nor archive.json`); prevFacts = null; continue; }
        const f = glbPath(root, m.glb);
        if (!existsSync(f)) { errors.push(`${c.id}/${line.id}: ${v.lib} file ${m.glb} is missing`); prevFacts = null; continue; }
        const r = factsFor(f);
        if (m.sha256 && m.sha256 !== r.sha) errors.push(`${c.id}/${line.id}: ${v.lib} sha256 in ${m.where}.json does not match its file`);
        v.title = m.title || v.lib;
        if (m.date) v.date = m.date;
        v.glb = '/models/' + m.glb.replace(/^\/?models\//, '');
        v.sha256 = r.sha;
        v.status = m.where === 'archive' ? 'archived' : m.preview ? 'preview' : 'library';
        if (m.where === 'archive' && (m.why || m.note)) v.why = m.why || m.note;
        const { fingerprints, ...rest } = r.facts;
        v.facts = { ...rest, fingerprints };
        const ch = changedParts(prevFacts, r.facts);
        if (ch) v.changed = ch;
        prevFacts = r.facts;
      }
    }
  }
  return { doc: out, errors };
}

// Library characters and people that no record covers yet (a warning, not a failure).
export function uncovered(doc, root = MODELS) {
  const seen = new Set(doc.characters.flatMap(c => (c.lines || []).flatMap(l => l.versions.map(v => v.lib).filter(Boolean))));
  const lib = JSON.parse(readFileSync(join(root, 'library.json'), 'utf8')).models;
  return lib.filter(m => (m.kind === 'character' || ['people', 'characters'].includes(m.category)) && !seen.has(m.id)).map(m => m.id);
}


// GET /api/characters: the records with computed fields. Rebuilt when characters.json or a GLB changes.
let SERVED = null;
export async function handleCharacters(req, res, { json }) {
  if (req.method !== 'GET') return json(res, 405, { error: 'GET only' });
  try {
    const st = statSync(FILE), key = st.mtimeMs + ':' + st.size;
    if (!SERVED || SERVED.key !== key) {
      const { doc, errors } = build(JSON.parse(readFileSync(FILE, 'utf8')));
      SERVED = { key, body: { ...doc, problems: errors } };
    }
    return json(res, 200, SERVED.body);
  } catch (e) { console.error('characters route:', e.message); return json(res, 500, { error: 'Character records could not be read.' }); }
}
