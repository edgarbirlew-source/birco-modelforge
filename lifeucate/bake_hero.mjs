/* Bake the Lifeucate hero kit (painted, sculpted look): a folder that drops into public/assets/mf/<name>/ with manifest.json and chars/<id> (hero, up to 12k tris), chars/<id>.lod1 (skinned, crowd, 4-6k) and chars/<id>.static (unskinned lod1 for InstancedMesh).
   Usage: node bake_hero.mjs [outDir] (default dist/milo2). Hero skeleton: same 18 bones and 9 sockets as lifeucate-rig-v1, shorter arm bones so hands reach the pockets (poses are rotations only, so animations are shared). Deterministic, no network, no paid services. */
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto';
import { HERO2, compose } from './kit/chibi/cast.mjs';
import { writeChibiGLB, setArmLen } from './kit/chibi/rig.mjs';
import { buildAtlas, encodePNG } from './kit/chibi/atlas.mjs';
export const GENERATOR = 'modelforge-lifeucate-hero 2.0.0', JOB = 'MF-UCATE-20261214-CHIBI-HERO';
const out = process.argv[2] || path.join(path.dirname(new URL(import.meta.url).pathname), 'dist', 'milo2');
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const png = encodePNG(buildAtlas()); fs.writeFileSync(path.join(out, 'atlas.png'), png);
const manifest = { generator: GENERATOR, job: JOB, spec: 'docs/MODELFORGE-SPEC.md with lifeucate/CHIBI.md', rig: 'lifeucate-rig-v1', rigNote: 'hero arms shortened (upper 0.17, fore 0.15); same bone and socket names', atlas: { file: 'atlas.png', size: 1024, bytes: png.length, sha256: sha(png), material: 'lifeucate_atlas' }, assets: [] };
function emit(rel, kind, glb, tris, extra) {
  const f = path.join(out, rel + '.glb'); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, glb);
  fs.writeFileSync(path.join(out, rel + '.provenance.json'), JSON.stringify({ id: rel, job: JOB, generator: GENERATOR, inputs: [], paid_services: false, image_to_3d: false, sha256: sha(glb), tris }, null, 1));
  manifest.assets.push(Object.assign({ id: rel, kind, file: rel + '.glb', tris, bytes: glb.length, sha256: sha(glb) }, extra || {})); console.log(rel.padEnd(22), String(tris).padStart(6), 'tris', (glb.length / 1024).toFixed(0) + ' KB');
}
setArmLen(...HERO2.armLen);
const id = HERO2.id, extras = { id, name: HERO2.name, rig: 'lifeucate-rig-v1' };
const hi = compose(HERO2), lo = compose(Object.assign({}, HERO2, { lod: true }));
emit('chars/' + id, 'character', writeChibiGLB([{ name: 'body', mesh: hi.mesh, skin: true, extras: { id } }], { skeleton: true, texture: png, scale: HERO2.scale, extras }), hi.mesh.tris, { role: 'hero', tier: 'hero' });
emit('chars/' + id + '.lod1', 'character_lod1', writeChibiGLB([{ name: 'body', mesh: lo.mesh, skin: true, extras: { id } }], { skeleton: true, texture: png, scale: HERO2.scale, extras }), lo.mesh.tris, { role: 'hero', tier: 'lod1', lodOf: 'chars/' + id });
emit('chars/' + id + '.static', 'character_static', writeChibiGLB([{ name: 'body', mesh: lo.mesh, skin: false, extras: { id } }], { skeleton: false, texture: null, scale: HERO2.scale, extras: Object.assign({ pose: 'rest A-pose, static, for instancing' }, extras) }), lo.mesh.tris, { role: 'hero', tier: 'static' });
fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 1)); console.log('wrote', manifest.assets.length, 'assets to', out);
