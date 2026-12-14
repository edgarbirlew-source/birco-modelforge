/* Bake the Lifeucate chibi hero kit. Usage: node bake_chibi.mjs [outDir]  (default dist/chibi)
   Writes: atlas.png, chars/<id>.glb (skinned, atlas embedded), chars/<id>.static.glb (rest pose, no skin, for InstancedMesh crowds),
   parts/{hair,head,facial,hands,shoes}/<id>.glb (no texture, shared lifeucate_atlas material), provenance JSON per asset and manifest.json.
   Deterministic, no network, no paid services. See CHIBI.md. */
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto';
import { CAST, compose } from './kit/chibi/cast.mjs';
import { writeChibiGLB, HEAD_C, BONES } from './kit/chibi/rig.mjs';
import { buildAtlas, encodePNG } from './kit/chibi/atlas.mjs';
import { HAIR, HEADWEAR, FACIAL } from './kit/chibi/hair.mjs';
import { buildHand, buildShoe, shoeDefs } from './kit/chibi/extremities.mjs';
import { LEG } from './kit/chibi/rig.mjs';
export const GENERATOR = 'modelforge-lifeucate-chibi 1.0.0', JOB = 'MF-UCATE-20261214-CHIBI';
const out = process.argv[2] || path.join(path.dirname(new URL(import.meta.url).pathname), 'dist', 'chibi');
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const png = encodePNG(buildAtlas()); fs.writeFileSync(path.join(out, 'atlas.png'), png);
const manifest = { generator: GENERATOR, job: JOB, spec: 'docs/MODELFORGE-SPEC.md (birco-lifeucate) with the chibi addendum in lifeucate/CHIBI.md', rig: 'lifeucate-rig-v1', atlas: { file: 'atlas.png', size: 1024, bytes: png.length, sha256: sha(png), material: 'lifeucate_atlas' }, assets: [] };
function emit(rel, kind, glb, tris, extra) {
  const f = path.join(out, rel + '.glb'); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, glb);
  fs.writeFileSync(path.join(out, rel + '.provenance.json'), JSON.stringify({ id: rel, job: JOB, generator: GENERATOR, inputs: [], paid_services: false, image_to_3d: false, sha256: sha(glb), tris }, null, 1));
  manifest.assets.push(Object.assign({ id: rel, kind, file: rel + '.glb', tris, bytes: glb.length, sha256: sha(glb) }, extra || {})); console.log(rel.padEnd(26), String(tris).padStart(6), 'tris', (glb.length / 1024).toFixed(0) + ' KB');
}
/* characters */
for (const c of CAST) {
  const r = compose(c), extras = { id: c.id, name: c.name, role: c.role, rig: 'lifeucate-rig-v1', recipe: { hair: c.hair && c.hair.style, headwear: c.headwear && c.headwear.style, facial: c.facial && c.facial.style, shoes: c.outfit.shoes, skin: c.skin, eyes: c.eyes, mouth: c.mouth, headScale: c.headS, build: c.build, scale: c.scale }, sockets: 'see node names sock_*' };
  const skinned = writeChibiGLB([{ name: 'body', mesh: r.mesh, skin: true, extras: { id: c.id } }], { skeleton: true, texture: png, scale: c.scale, extras });
  emit('chars/' + c.id, 'character', skinned, r.mesh.tris, { role: c.role, name: c.name });
  const stat = writeChibiGLB([{ name: 'body', mesh: r.mesh, skin: false, extras: { id: c.id } }], { skeleton: false, texture: null, scale: c.scale, extras: Object.assign({ pose: 'rest A-pose, static, for instancing' }, extras) });
  emit('chars/' + c.id + '.static', 'character_static', stat, r.mesh.tris, { role: c.role });
}
/* swappable parts. frames: hair/head/facial = head-centre frame (node under head bone, offset [0,HEAD_C,0], uniform headScale); hand = wrist frame under hand_l/hand_r; shoe = floor-under-ankle frame under foot_l/foot_r (offset [0,-ankle,0], x mirrored for right) */
const partGLB = (name, mesh, extras) => writeChibiGLB([{ name, mesh, skin: false, extras }], { skeleton: false, texture: null, scale: 1, extras });
const HC = 'head bone child, translation [0,' + HEAD_C + ',0] scaled by headScale';
for (const [id, fn] of Object.entries(HAIR)) { const m = fn('hair_black', {}); emit('parts/hair/' + id, 'hair', partGLB('hair__' + id, m, { slot: 'hair', style: id, attach: 'head', frame: HC, tint: 'atlas cell, re-colour by swapping UV cell' }), m.tris); }
for (const [id, fn] of Object.entries(HEADWEAR)) { const m = fn('hat_yellow', 'hat_yellow_dark'); emit('parts/head/' + id, 'headwear', partGLB('slot_head__' + id, m, { slot: 'head', style: id, attach: 'head', frame: HC }), m.tris); }
for (const [id, fn] of Object.entries(FACIAL)) { const m = fn('hair_black'); emit('parts/facial/' + id, 'facial', partGLB('facial__' + id, m, { slot: 'facial', style: id, attach: 'head', frame: HC }), m.tris); }
{ const m = buildHand({ cell: 'skin2' }); emit('parts/hands/hand_l', 'hand', partGLB('hand_l', m, { slot: 'hand', attach: 'hand_l', frame: 'wrist origin, fingers -Y, scale 1.4 in the shipped characters; mirror X for hand_r' }), m.tris); }
for (const [id, [style, cols]] of Object.entries(shoeDefs)) { const m = buildShoe(style, cols); emit('parts/shoes/' + id, 'shoes', partGLB('shoes__' + id, m, { slot: 'shoes', style: id, attach: 'foot_l', frame: 'origin on the floor under the ankle, +Z toe; node translation [' + LEG.x + ',0,0] in rest pose (mirror X for foot_r), scale 1.3 in the shipped characters' }), m.tris); }
fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 1)); console.log('wrote', manifest.assets.length, 'assets to', out);
