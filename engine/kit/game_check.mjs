// Read-only game-loader check for a kit GLB: runs car-game's own parser (src/glb.js parseGLB + fitModel) on the file.
// Nothing in the game repository is changed. usage: node engine/kit/game_check.mjs FILE.glb [CAR_GAME_DIR]
import fs from 'fs';
const file = process.argv[2], game = process.argv[3] || '/home/claude/car-game';
const G = await import(game + '/src/glb.js');
const V = await import(game + '/src/vehicles.js');
const buf = fs.readFileSync(file); const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const sp = V.VEHICLES['20_edgars_f350'];
const parts = await G.parseGLB(ab);
const split = await G.parseGLB(ab, { split: true });
const m = G.fitModel(parts, sp);
const J = JSON.parse(new TextDecoder().decode(new Uint8Array(ab, 20, new DataView(ab).getUint32(12, true))));
const prims = J.meshes.reduce((a, me) => a + me.primitives.length, 0);
const paintPrims = J.meshes.reduce((a, me) => a + me.primitives.filter(p => /paint/i.test(J.materials[p.material].name)).length, 0);
console.log(JSON.stringify({
  file: file.split('/').pop(), bytes: buf.length, under_15MB: buf.length <= 15 * 1024 * 1024,
  extensionsRequired: J.extensionsRequired || [], gltf_meshes: J.meshes.length, gltf_primitives: prims, gltf_materials: J.materials.length,
  gltf_textures: (J.textures || []).length, paint_primitives: paintPrims,
  game_parts: parts.map(p => ({ name: p.name, wheel: p.wheel, tris: p.i.length / 3 })),
  game_split_components: split.length,
  game_body_tris_after_fit: m.body.i.length / 3, game_wheels: m.wheels.map(w => ({ name: w.name, x: +w.x.toFixed(3), y: +w.y.toFixed(3), z: +w.z.toFixed(3), r: +w.r.toFixed(3) })),
  game_total_tris: m.tris, fused: m.fused, game_draw_calls_estimate: 1 + m.wheels.length,
  size_after_fit: m.size.map(v => +v.toFixed(3)), scale_applied: +m.scale.toFixed(4), spec_L: sp.L,
}));
