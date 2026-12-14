/* Write a skinned character GLB from a reference-to-character export (positions in metres, one atlas).
   usage: node bake_milo.mjs EXPORT.json ATLAS.png OUT_DIR ID */
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto';
import { writeChibiGLB, setBones } from './kit/chibi/rig.mjs'; import { rigClips } from './kit/chibi/clips.mjs';
const [exp, atlas, outDir, id = 'milo'] = process.argv.slice(2);
const E = JSON.parse(fs.readFileSync(exp, 'utf8')); setBones(E.bones);
const n = E.pos.length / 3, mesh = { verts: n, pos: E.pos, nrm: E.nrm, uv: E.uv, col: new Array(n * 3).fill(1), idx: E.idx, wj: E.wj };
const png = fs.readFileSync(atlas), extras = { id, rig: 'lifeucate-rig-v1', source: 'reference-to-character', note: 'projected from the approved art, fitted to the measured model sheet' };
const skinned = writeChibiGLB([{ name: 'body', mesh, skin: true, extras: { id, mf_layer: 'body' } }], { skeleton: true, texture: png, scale: 1, extras, clips: process.env.NO_CLIPS ? null : rigClips() });
const stat = writeChibiGLB([{ name: 'body', mesh, skin: false, extras: { id, mf_layer: 'body' } }], { skeleton: false, texture: png, scale: 1, extras });
fs.mkdirSync(outDir, { recursive: true }); fs.writeFileSync(path.join(outDir, id + '.glb'), skinned); fs.writeFileSync(path.join(outDir, id + '.static.glb'), stat);
console.log('wrote', id, skinned.length, 'bytes,', E.idx.length / 3, 'tris');
