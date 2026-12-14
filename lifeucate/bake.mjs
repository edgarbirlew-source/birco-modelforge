/* Bake the Lifeucate kit to GLB. Usage: node bake.mjs [outDir]. Deterministic (seeded). Writes dist/**.glb, provenance JSON and manifest.json. */
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto';
import { writeGLB, pbr } from './kit/glb.mjs';
import { HAIR_STYLES, HEADWEAR, FACIAL } from './kit/hair.mjs';
import { sneaker } from './kit/shoes.mjs';
import { VEHICLES } from './kit/vehicles.mjs';
import { PROPS } from './kit/props.mjs';
import { hand } from './kit/hand.mjs';
import { TOWN } from './kit/town.mjs';
import { BUILDINGS } from './kit/house.mjs';
import { GARMENTS } from './kit/garment.mjs';
import { LOD, simplifyGeo } from './lod.mjs';
export const GENERATOR = 'modelforge-lifeucate-kit 1.0.0';
const out = process.argv[2] || path.join(path.dirname(new URL(import.meta.url).pathname), 'dist'); fs.mkdirSync(out, { recursive: true });
const manifest = { generator: GENERATOR, spec: 'docs/MODELFORGE-SPEC.md (birco-lifeucate)', assets: [] };
function emit(rel, kind, name, builder, material, extras) {
  const g = simplifyGeo(builder.geometry(), LOD[rel] || 1e9); const buf = writeGLB([{ name, geometry: g, material: 0, extras }], [material], { kit: GENERATOR });
  const f = path.join(out, rel + '.glb'); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, buf);
  const sha = crypto.createHash('sha256').update(buf).digest('hex'); const tris = g.index.count / 3;
  fs.writeFileSync(path.join(out, rel + '.provenance.json'), JSON.stringify({ id: rel, job: 'MF-UCATE-20261213-RIG', generator: GENERATOR, inputs: [], paid_services: false, sha256: sha, tris }, null, 1));
  manifest.assets.push({ id: rel, kind, file: rel + '.glb', tris, bytes: buf.length, sha256: sha }); console.log(rel.padEnd(28), String(tris).padStart(6), 'tris', (buf.length / 1024).toFixed(0) + ' KB');
}
const hairMat = pbr('hair', [1, 1, 1], 0.5, 0), clothMat = pbr('cloth', [1, 1, 1], 0.85, 0);
Object.entries(HAIR_STYLES).forEach(([id, fn]) => emit('hair/' + id, 'hair', 'hair__' + id, fn(), hairMat, { slot: 'hair', style: id, headRadius: 1, origin: 'head', tint: 'hairColor' }));
Object.entries(HEADWEAR).forEach(([id, fn]) => emit('head/' + id, 'headwear', 'slot_head__' + id, fn(), clothMat, { slot: 'head', style: id, headRadius: 1, origin: 'head', tint: 'color' }));
Object.entries(FACIAL).forEach(([id, fn]) => emit('facial/' + id, 'facial', 'facial__' + id, fn(), hairMat, { slot: 'facial', style: id, headRadius: 1, origin: 'head', tint: 'hairColor' }));
function emitMulti(rel, kind, parts, mats, extras) {
  const full = Object.values(parts).reduce((a, b) => a + b.tris, 0), goal = LOD[rel] ? LOD[rel] / full : 1;
  const nodes = Object.entries(parts).map(([role, b]) => ({ name: kind + '__' + rel.split('/').pop() + '__' + role, geometry: simplifyGeo(b.geometry(), b.tris * goal, 36), material: mats.findIndex((m) => m.name === role), extras: Object.assign({ role }, extras) }));
  const buf = writeGLB(nodes, mats, { kit: GENERATOR }), f = path.join(out, rel + '.glb'); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, buf);
  const tris = nodes.reduce((a, n) => a + n.geometry.index.count / 3, 0), sha = crypto.createHash('sha256').update(buf).digest('hex');
  fs.writeFileSync(path.join(out, rel + '.provenance.json'), JSON.stringify({ id: rel, job: 'MF-UCATE-20261213-RIG', generator: GENERATOR, inputs: [], paid_services: false, sha256: sha, tris }, null, 1));
  manifest.assets.push({ id: rel, kind, file: rel + '.glb', tris, bytes: buf.length, sha256: sha, parts: Object.keys(parts) }); console.log(rel.padEnd(28), String(tris).padStart(6), 'tris', (buf.length / 1024).toFixed(0) + ' KB');
}
const shoeRoles = ['sole', 'upper', 'accent', 'tongue', 'lace', 'collar', 'stripe'];
emitMulti('shoes/sneaker', 'shoes', sneaker(), shoeRoles.map((r) => pbr(r, [1, 1, 1], r === 'sole' ? 0.35 : 0.8, 0)), { frame: 'unit shoe: scale by (width, height, length), sole bottom at y=0, heel z=-0.3, toe z=0.7', socket: 'foot' });
const VMAT = { body: [1, 1, 1, 0.45], accent: [1, 1, 1, 0.5], trim: [1, 1, 1, 0.3], dark: [1, 1, 1, 0.8], glass: [1, 1, 1, 0.1], tire: [1, 1, 1, 0.9], rim: [1, 1, 1, 0.3], lamp: [1, 1, 1, 0.3], tail: [1, 1, 1, 0.4], awning: [1, 1, 1, 0.8], awning2: [1, 1, 1, 0.8], wood: [1, 1, 1, 0.7], gold: [1, 1, 1, 0.5], pink: [1, 1, 1, 0.7], pink2: [1, 1, 1, 0.7] };
Object.entries(VEHICLES).forEach(([id, fn]) => { const parts = fn(), keep = {}; Object.entries(parts).forEach(([k, b]) => { if (b.tris > 0) keep[k] = b; }); emitMulti('vehicles/' + id, 'vehicle', keep, Object.keys(keep).map((r) => pbr(r, [1, 1, 1], VMAT[r][3], 0)), { frame: 'ground origin, +Z forward, X across; roles tinted in game; wheelbase centre at 0', socket: 'none' }); });
emit('body/hand', 'body', 'body__hand', hand(), clothMat, { slot: 'hand', frame: 'unit hand scale s, wrist y=+0.04, fingers -y, palm +Z, thumb +X (left); mirror x for right', tint: 'skin' });
Object.entries(PROPS).forEach(([id, fn]) => { const parts = fn(), keep = {}; Object.entries(parts).forEach(([k, b]) => { if (b.tris > 0) keep[k] = b; }); emitMulti('props/' + id, 'prop', keep, Object.keys(keep).map((r) => pbr(r, [1, 1, 1], r === 'iron' ? 0.4 : 0.7, 0)), { frame: 'unit prop frame, see kit/props.mjs; roles tinted in game', socket: 'none' }); });
const keepRoles = (parts) => { const keep = {}; Object.entries(parts).forEach(([k, x]) => { if (x.tris > 0) keep[k] = x; }); return keep; };
Object.entries(TOWN).forEach(([id, fn]) => { const keep = keepRoles(fn()); emitMulti('props/' + id, 'prop', keep, Object.keys(keep).map((r) => pbr(r, [1, 1, 1], r === 'iron' || r === 'glass' ? 0.4 : 0.8, 0)), { frame: 'ground origin, +Z front, game metres (see kit/town.mjs); roles tinted in game', socket: 'none' }); });
Object.entries(GARMENTS).forEach(([id, fn]) => { const keep = keepRoles(fn()); emitMulti('garment/' + id, 'garment', keep, Object.keys(keep).map((r) => pbr(r, [1, 1, 1], 0.85, 0)), { frame: 'collars in neck-radius units, lapels and pockets in head-radius units, +Z outward; see kit/garment.mjs', socket: 'none' }); });
Object.entries(BUILDINGS).forEach(([id, fn]) => { const keep = keepRoles(fn()); emitMulti('buildings/' + id, 'building', keep, Object.keys(keep).map((r) => pbr(r, [1, 1, 1], r === 'glass' ? 0.2 : 0.8, 0)), { frame: 'ground origin at footprint centre, +Z front, game metres (see kit/house.mjs); roles tinted in game', socket: 'none' }); });
fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 1));
