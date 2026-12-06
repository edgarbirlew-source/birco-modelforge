// Perceptifx model QC, step 1: read any GLB ModelForge ships (meshopt, quantized, webp, skinned) and write a flat
// copy the Python checks can read: world-space triangles per primitive, UVs, material, base-colour image, skin weights.
// Usage: node flatten_glb.mjs in.glb outdir
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import fs from 'node:fs';
import path from 'node:path';

const [inp, outdir] = process.argv.slice(2);
if (!inp || !outdir) { console.error('usage: node flatten_glb.mjs in.glb outdir'); process.exit(2); }
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(inp);
const root = doc.getRoot();
fs.mkdirSync(outdir, { recursive: true });

function mul(m, v) { // column-major 4x4 * vec3 (point)
  return [m[0]*v[0]+m[4]*v[1]+m[8]*v[2]+m[12], m[1]*v[0]+m[5]*v[1]+m[9]*v[2]+m[13], m[2]*v[0]+m[6]*v[1]+m[10]*v[2]+m[14]];
}
function mulDir(m, v) { return [m[0]*v[0]+m[4]*v[1]+m[8]*v[2], m[1]*v[0]+m[5]*v[1]+m[9]*v[2], m[2]*v[0]+m[6]*v[1]+m[10]*v[2]]; }

const images = new Map();
function texFile(tex) {
  if (!tex) return null;
  if (!images.has(tex)) {
    const ext = (tex.getMimeType() || 'image/png').split('/')[1].replace('jpeg', 'jpg');
    const file = `tex${images.size}.${ext}`;
    fs.writeFileSync(path.join(outdir, file), Buffer.from(tex.getImage()));
    images.set(tex, file);
  }
  return images.get(tex);
}
const mats = root.listMaterials();
const matOut = mats.map((m, i) => {
  const trans = m.getExtension && m.getExtension('KHR_materials_transmission');
  return { index: i, name: m.getName() || `material_${i}`, baseColorFactor: m.getBaseColorFactor(),
           image: texFile(m.getBaseColorTexture()),
           normalImage: texFile(m.getNormalTexture ? m.getNormalTexture() : null),
           mrImage: texFile(m.getMetallicRoughnessTexture ? m.getMetallicRoughnessTexture() : null),
           metallic: m.getMetallicFactor(), roughness: m.getRoughnessFactor(), alphaMode: m.getAlphaMode(),
           transmission: trans && trans.getTransmissionFactor ? trans.getTransmissionFactor() : 0,
           unlit: !!(m.getExtension && m.getExtension('KHR_materials_unlit')),
           extras: m.getExtras() || {} };
});

const prims = [];
const bufs = { pos: [], nrm: [], uv: [], jnt: [], wgt: [], col: [] };
let anyColor = false;
const jointNames = []; const jointIx = new Map(); // skin joints by node name, for the character checks (PFX-M10 doubled body parts)
let vcount = 0;
for (const scene of root.listScenes()) {
  scene.traverse((node) => {
    const mesh = node.getMesh();
    if (!mesh) return;
    const W = node.getWorldMatrix();
    // nodes named after a part (wheel_front_l ...) are found by walking up to the nearest named ancestor
    let owner = node, label = node.getName();
    while (owner && !/^(wheel|body|q_body)/.test(owner.getName() || '')) owner = owner.getParentNode ? owner.getParentNode() : null;
    if (owner) label = owner.getName();
    for (const p of mesh.listPrimitives()) {
      if (p.getMode() !== 4) continue; // triangles only
      const P = p.getAttribute('POSITION'); if (!P) continue;
      const N = p.getAttribute('NORMAL'); const T = p.getAttribute('TEXCOORD_0');
      const VC = p.getAttribute('COLOR_0'); if (VC) anyColor = true;
      const J = p.getAttribute('JOINTS_0'), Wt = p.getAttribute('WEIGHTS_0'), skin = node.getSkin ? node.getSkin() : null;
      const jmap = skin ? skin.listJoints().map((j) => { const nm = j.getName() || ''; if (!jointIx.has(nm)) { jointIx.set(nm, jointNames.length); jointNames.push(nm); } return jointIx.get(nm); }) : [];
      const idx = p.getIndices();
      const n = P.getCount();
      const tri = idx ? Array.from({ length: idx.getCount() }, (_, k) => idx.getScalar(k)) : Array.from({ length: n }, (_, k) => k);
      const pos = new Float32Array(n * 3), nrm = new Float32Array(n * 3), uv = new Float32Array(n * 2);
      const jnt = new Uint16Array(n * 4), wgt = new Float32Array(n * 4), col = new Float32Array(n * 3).fill(1);
      const e3 = [0, 0, 0], e2 = [0, 0], e4 = [0, 0, 0, 0], f4 = [0, 0, 0, 0], c4 = [1, 1, 1, 1];
      for (let k = 0; k < n; k++) {
        const w = mul(W, P.getElement(k, e3)); pos.set(w, k * 3);
        if (N) { const d = mulDir(W, N.getElement(k, e3)); const l = Math.hypot(...d) || 1; nrm.set([d[0]/l, d[1]/l, d[2]/l], k * 3); }
        if (T) uv.set(T.getElement(k, e2), k * 2);
        // vertex colours (painted people and scans carry their colour here, not in a texture): linear in glTF, stored as sRGB like the textures
        if (VC) { VC.getElement(k, c4); for (let c = 0; c < 3; c++) col[k * 3 + c] = Math.pow(Math.min(Math.max(c4[c], 0), 1), 1 / 2.2); }
        if (J && Wt && jmap.length) { J.getElement(k, e4); Wt.getElement(k, f4); for (let c = 0; c < 4; c++) { jnt[k * 4 + c] = jmap[e4[c]] ?? 0; wgt[k * 4 + c] = f4[c]; } }
      }
      const ix = new Uint32Array(tri.map((v) => v + vcount));
      prims.push({ node: label || '', mesh: mesh.getName() || '', material: p.getMaterial() ? mats.indexOf(p.getMaterial()) : -1,
                   tris: ix.length / 3, has_normals: !!N, has_uv: !!T, first_index: 0 });
      bufs.pos.push(pos); bufs.nrm.push(nrm); bufs.uv.push(uv); bufs.jnt.push(jnt); bufs.wgt.push(wgt); bufs.col.push(col); prims[prims.length - 1]._ix = ix;
      vcount += n;
    }
  });
}
const cat = (arrs, T) => { const len = arrs.reduce((a, b) => a + b.length, 0); const o = new T(len); let off = 0; for (const a of arrs) { o.set(a, off); off += a.length; } return o; };
fs.writeFileSync(path.join(outdir, 'pos.f32'), Buffer.from(cat(bufs.pos, Float32Array).buffer));
fs.writeFileSync(path.join(outdir, 'nrm.f32'), Buffer.from(cat(bufs.nrm, Float32Array).buffer));
fs.writeFileSync(path.join(outdir, 'uv.f32'), Buffer.from(cat(bufs.uv, Float32Array).buffer));
fs.writeFileSync(path.join(outdir, 'jnt.u16'), Buffer.from(cat(bufs.jnt, Uint16Array).buffer));
fs.writeFileSync(path.join(outdir, 'wgt.f32'), Buffer.from(cat(bufs.wgt, Float32Array).buffer));
if (anyColor) fs.writeFileSync(path.join(outdir, 'col.f32'), Buffer.from(cat(bufs.col, Float32Array).buffer));
let off = 0; for (const p of prims) { p.first_index = off; off += p._ix.length; }
fs.writeFileSync(path.join(outdir, 'idx.u32'), Buffer.from(cat(prims.map((p) => p._ix), Uint32Array).buffer));
for (const p of prims) delete p._ix;
const anims = root.listAnimations().map((a) => a.getName());
const nodes = root.listNodes().map((n) => n.getName());
const skins = root.listSkins().length;
fs.writeFileSync(path.join(outdir, 'model.json'), JSON.stringify({
  source: path.basename(inp), bytes: fs.statSync(inp).size, extensions: root.listExtensionsUsed().map((e) => e.extensionName),
  materials: matOut, primitives: prims, vertices: vcount, animations: anims, nodes, skins, joints: jointNames }, null, 1));
console.log(`flattened ${path.basename(inp)}: ${prims.length} primitives, ${vcount} vertices, ${off / 3} triangles`);
