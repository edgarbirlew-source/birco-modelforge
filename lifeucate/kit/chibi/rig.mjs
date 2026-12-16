/* lifeucate-rig-v1 skeleton for the chibi kit (exact bone and socket names from docs/MODELFORGE-SPEC.md section 3) and a skinned GLB writer.
   Rest pose is the A-pose (arms 20 degrees off the body), bones carry translation only, so mesh vertices are authored directly in rest-pose world space. */
import * as THREE from 'three';
import { embeddedLayerRoots } from './embedded-layers.mjs';
import { V } from './mesh.mjs';
const D2R = Math.PI / 180;
export const ARM = { shoulder: [0.186, 0.965, 0], up: V(Math.sin(20 * D2R), -Math.cos(20 * D2R), 0.03).normalize(), fo: V(Math.sin(17 * D2R), -Math.cos(17 * D2R) * Math.cos(9 * D2R), Math.sin(9 * D2R)).normalize(), upLen: 0.205, foLen: 0.185 };
export const LEG = { x: 0.084, hip: 0.645, knee: 0.365, ankle: 0.088 };
export const HEAD_C = 0.2; /* head centre above the head bone (chin pivot) */
function boneTable() {
  const L = [['root', null, V(0, 0, 0)], ['hips', 'root', V(0, 0.645, 0)], ['spine', 'hips', V(0, 0.74, 0)], ['chest', 'spine', V(0, 0.85, 0)], ['neck', 'chest', V(0, 1.0, 0)], ['head', 'neck', V(0, 1.05, 0)]];
  for (const s of [1, -1]) {
    const sd = s > 0 ? 'l' : 'r', sh = V(ARM.shoulder[0] * s, ARM.shoulder[1], 0), el = sh.clone().addScaledVector(V(ARM.up.x * s, ARM.up.y, ARM.up.z), ARM.upLen), wr = el.clone().addScaledVector(V(ARM.fo.x * s, ARM.fo.y, ARM.fo.z), ARM.foLen);
    L.push(['shoulder_' + sd, 'chest', sh], ['elbow_' + sd, 'shoulder_' + sd, el], ['hand_' + sd, 'elbow_' + sd, wr]);
    L.push(['thigh_' + sd, 'hips', V(LEG.x * s, LEG.hip, 0)], ['knee_' + sd, 'thigh_' + sd, V(LEG.x * s, LEG.knee, 0)], ['foot_' + sd, 'knee_' + sd, V(LEG.x * s, LEG.ankle, 0)]);
  }
  L.push(['sock_hand_l', 'hand_l', null, 'hand_l'], ['sock_hand_r', 'hand_r', null, 'hand_r'], ['sock_head_top', 'head', V(0, 1.05 + 0.405, 0)], ['sock_back', 'chest', V(0, 0.9, -0.115)], ['sock_hip_l', 'hips', V(0.14, 0.66, 0)], ['sock_hip_r', 'hips', V(-0.14, 0.66, 0)],
    ['sock_ear_l', 'head', V(0.222, 1.05 + HEAD_C - 0.02, 0)], ['sock_ear_r', 'head', V(-0.222, 1.05 + HEAD_C - 0.02, 0)], ['sock_seat', 'root', V(0, 0.46, -0.04)]);
  return L.map(([name, parent, pos, at]) => ({ name, parent, pos: pos || (at ? L.find((b) => b[0] === at)[2].clone() : V(0, 0, 0)) }));
}
export const BONES = boneTable(); export const BONE_IDX = Object.fromEntries(BONES.filter((b) => !b.name.startsWith('sock_')).map((b, i) => [b.name, i]));
export const SKIN_BONES = BONES.filter((b) => !b.name.startsWith('sock_'));
export const bonePos = (n) => BONES.find((b) => b.name === n).pos.clone();
/* build GLB. mesh: Mesh (skinned optional). opts: { name, texture: PNG Buffer|null, extras, skeleton: bool, scale } */
export function writeChibiGLB(parts, opts) {
  const bin = [], views = [], accs = [], pad4 = (n) => (n + 3) & ~3; let len = 0;
  const view = (b, target) => { const off = len; bin.push(b); const pd = pad4(b.length) - b.length; if (pd) bin.push(Buffer.alloc(pd)); len += b.length + pd; views.push({ buffer: 0, byteOffset: off, byteLength: b.length, ...(target ? { target } : {}) }); return views.length - 1; };
  const acc = (arr, type, comp, count, target, mm) => { const a = { bufferView: view(Buffer.from(arr.buffer, arr.byteOffset, arr.byteLength), target), componentType: comp, count, type }; if (mm) { a.min = mm[0]; a.max = mm[1]; } accs.push(a); return accs.length - 1; };
  const nodes = [], meshes = [], scale = opts.scale || 1; const idxOf = {};
  const bones = opts.skeleton ? BONES : [];
  if (opts.skeleton) {
    BONES.forEach((b) => { idxOf[b.name] = nodes.length; const par = b.parent ? BONES.find((x) => x.name === b.parent).pos : V(0, 0, 0), t = b.pos.clone().sub(par).multiplyScalar(scale); nodes.push({ name: b.name, translation: b.name === 'root' ? [0, 0, 0] : [t.x, t.y, t.z], extras: b.name.startsWith('sock_') ? { socket: true } : undefined }); });
    BONES.forEach((b) => { if (b.parent) { const p = nodes[idxOf[b.parent]]; (p.children = p.children || []).push(idxOf[b.name]); } });
  }
  const meshNodes = [], mats = [{ name: 'lifeucate_atlas', pbrMetallicRoughness: { baseColorFactor: [1, 1, 1, 1], metallicFactor: 0, roughnessFactor: 0.62 }, doubleSided: false }]; let skins = undefined, textures, images, samplers;
  if (opts.texture) { const iv = view(opts.texture); images = [{ bufferView: iv, mimeType: 'image/png', name: 'lifeucate_atlas' }]; samplers = [{ magFilter: 9729, minFilter: 9987, wrapS: 33071, wrapT: 33071 }]; textures = [{ sampler: 0, source: 0, name: 'lifeucate_atlas' }]; mats[0].pbrMetallicRoughness.baseColorTexture = { index: 0 }; }
  else mats[0].extras = { atlas: 'dist/chibi/atlas.png', note: 'shared 1024 atlas, bind at load' };
  parts.forEach((pt) => {
    const M = pt.mesh, n = M.verts, pos = new Float32Array(M.pos), mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9]; for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { pos[i * 3 + k] *= scale; mn[k] = Math.min(mn[k], pos[i * 3 + k]); mx[k] = Math.max(mx[k], pos[i * 3 + k]); }
    const attrs = { POSITION: acc(pos, 'VEC3', 5126, n, 34962, [mn, mx]), NORMAL: acc(new Float32Array(M.nrm), 'VEC3', 5126, n, 34962), TEXCOORD_0: acc(new Float32Array(M.uv), 'VEC2', 5126, n, 34962), COLOR_0: (() => { const c8 = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) c8[i * 4 + k] = Math.max(0, Math.min(255, Math.round(M.col[i * 3 + k] * 255))); c8[i * 4 + 3] = 255; } const ai = acc(c8, 'VEC4', 5121, n, 34962); accs[ai].normalized = true; return ai; })() };
    if (pt.skin) {
      const J = new Uint8Array(n * 4), W = new Float32Array(n * 4);
      for (let i = 0; i < n; i++) { let w = M.wj[i] || [[pt.defaultBone || 'root', 1]]; w = w.map(([b, x]) => [BONE_IDX[b], x]).sort((a, b) => b[1] - a[1]).slice(0, 4); const s = w.reduce((a, b) => a + b[1], 0); w.forEach(([b, x], k) => { J[i * 4 + k] = b; W[i * 4 + k] = x / s; }); }
      attrs.JOINTS_0 = acc(J, 'VEC4', 5121, n, 34962); attrs.WEIGHTS_0 = acc(W, 'VEC4', 5126, n, 34962);
    }
    const ia = M.idx, idx = acc(new Uint16Array(ia), 'SCALAR', 5123, ia.length, 34963); if (n > 65535) throw new Error('too many vertices');
    const material = opts.embeddedLayerOptions ? mats.length : 0;
    if (opts.embeddedLayerOptions) mats.push({ ...structuredClone(mats[0]), name: 'part_' + pt.name });
    meshes.push({ name: pt.name, primitives: [{ attributes: attrs, indices: idx, material }] }); const node = { name: pt.name, mesh: meshes.length - 1, extras: pt.extras }; if (pt.skin) node.skin = 0; if (pt.translation) node.translation = pt.translation.map((v) => v * scale); nodes.push(node); meshNodes.push(nodes.length - 1);
  });
  if (opts.skeleton) {
    const ibm = new Float32Array(SKIN_BONES.length * 16); SKIN_BONES.forEach((b, i) => { const m = new THREE.Matrix4().makeTranslation(-b.pos.x * scale, -b.pos.y * scale, -b.pos.z * scale); m.toArray(ibm, i * 16); });
    skins = [{ name: 'lifeucate-rig-v1', skeleton: idxOf.root, joints: SKIN_BONES.map((b) => idxOf[b.name]), inverseBindMatrices: acc(ibm, 'MAT4', 5126, SKIN_BONES.length) }];
  }
  let animations;
  if (opts.skeleton && opts.clips) {
    animations = opts.clips.map((c) => ({ name: c.name, channels: c.tracks.map((t) => ({ sampler: 0, target: { node: idxOf[t.bone], path: t.path } })), samplers: [] }));
    animations.forEach((a, ci) => { const c = opts.clips[ci]; a.channels.forEach((ch, ti) => { const t = c.tracks[ti]; const nd = nodes[idxOf[t.bone]]; const vals = t.path === 'translation' ? t.values.map((v, k) => v + (nd.translation[k % 3])) : t.values;
      const inp = acc(new Float32Array(t.times), 'SCALAR', 5126, t.times.length, undefined, [[t.times[0]], [t.times[t.times.length - 1]]]), out = acc(new Float32Array(vals), t.path === 'translation' ? 'VEC3' : 'VEC4', 5126, t.times.length);
      a.samplers.push({ input: inp, output: out, interpolation: 'LINEAR' }); ch.sampler = a.samplers.length - 1; }); });
  }
  const partRoots = opts.embeddedLayerOptions ? embeddedLayerRoots(nodes, meshNodes) : meshNodes;
  const roots = opts.skeleton ? [idxOf.root, ...partRoots] : partRoots;
  const json = { asset: { version: '2.0', generator: 'BIRCO ModelForge lifeucate chibi kit', extras: opts.extras }, scene: 0, scenes: [{ nodes: roots }], nodes, meshes, materials: mats, accessors: accs, bufferViews: views, buffers: [{ byteLength: len }] };
  if (animations) json.animations = animations;
  if (skins) json.skins = skins; if (textures) { json.textures = textures; json.images = images; json.samplers = samplers; }
  let js = Buffer.from(JSON.stringify(json)); const jp = pad4(js.length) - js.length; if (jp) js = Buffer.concat([js, Buffer.alloc(jp, 0x20)]); const bb = Buffer.concat(bin), total = 12 + 8 + js.length + 8 + bb.length;
  const h = Buffer.alloc(12); h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(total, 8); const jh = Buffer.alloc(8); jh.writeUInt32LE(js.length, 0); jh.writeUInt32LE(0x4e4f534a, 4); const bh = Buffer.alloc(8); bh.writeUInt32LE(bb.length, 0); bh.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([h, jh, js, bh, bb]);
}
/* Override the rest positions of the lifeucate-rig-v1 joints and sockets for a character built from a measured model sheet.
   table: { boneName: [x, y, z] } in the units of the authored mesh (the shipped scale is applied by writeChibiGLB). Names and hierarchy stay exactly as the spec. */
export function setBones(table) {
  for (const b of BONES) { const p = table[b.name]; if (p) b.pos.set(p[0], p[1], p[2]); }
  for (const s of ['l', 'r']) { const h = BONES.find((b) => b.name === 'hand_' + s), k = BONES.find((b) => b.name === 'sock_hand_' + s); if (h && k && !table['sock_hand_' + s]) k.pos.copy(h.pos); }
  return BONES;
}
