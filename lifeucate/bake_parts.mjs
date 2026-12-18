/* Write a layered, skinned character GLB from a charkit export (every part its own node under its authored Workbench option, one atlas, lifeucate-rig-v1).
   usage: node bake_parts.mjs EXPORT.json ATLAS.png OUT_DIR ID */
import fs from 'node:fs'; import path from 'node:path';
import { writeChibiGLB, setBones } from './kit/chibi/rig.mjs'; import { rigClips } from './kit/chibi/clips.mjs';
const [exp, atlas, outDir, id = 'char'] = process.argv.slice(2);
const E = JSON.parse(fs.readFileSync(exp, 'utf8')); setBones(E.bones);
const parts = E.parts.map((p) => { const n = p.pos.length / 3; return { name: p.name, mesh: { verts: n, pos: p.pos, nrm: p.nrm, uv: p.uv, col: new Array(n * 3).fill(1), idx: p.idx, wj: p.wj }, skin: true, extras: { id, mf_layer: p.layer, mf_part: p.name } }; });
const png = fs.readFileSync(atlas), extras = { id, functional_outfit_options: 1, rig: 'lifeucate-rig-v1', source: 'charkit parts build (every part authored with its own UV island and painted in UV space)' };
const skinned = writeChibiGLB(parts, { skeleton: true, embeddedLayerOptions: true, texture: png, scale: 1, extras, clips: rigClips() });
fs.mkdirSync(outDir, { recursive: true }); fs.writeFileSync(path.join(outDir, id + '.glb'), skinned);
console.log('wrote', id, skinned.length, 'bytes,', parts.reduce((a, p) => a + p.mesh.idx.length / 3, 0), 'tris,', parts.length, 'parts');
