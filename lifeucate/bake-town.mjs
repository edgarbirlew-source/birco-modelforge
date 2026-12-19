/* Bake the Lifeucate town set (vehicles, buildings, props, tileable textures). Deterministic. No paid services.
   Usage: node bake-town.mjs [outDir] */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execSync } from 'node:child_process';
import { atlasImages, writeTileTextures } from './kit/town/atlas.mjs';
import { referenceAssetMap } from './kit/town/reference/photo.mjs';
import { writeTownGLB } from './kit/town/export.mjs';
import { allVehicles } from './kit/town/vehicles.mjs';
import { allBuildings } from './kit/town/buildings.mjs';
import { allProps } from './kit/town/props.mjs';

export const GENERATOR = 'modelforge-town-kit 2.0.0';
const root = path.dirname(new URL(import.meta.url).pathname);
const out = process.argv[2] || path.join(root, 'dist', 'town');
fs.mkdirSync(out, { recursive: true });

let commit = 'uncommitted';
try { commit = execSync('git rev-parse HEAD', { cwd: root }).toString().trim(); } catch { /* bake still runs */ }

const images = atlasImages();
const painted = referenceAssetMap(images.albedo);
images.albedo = painted.albedo;
fs.mkdirSync(path.join(out, 'atlas'), { recursive: true });
fs.writeFileSync(path.join(out, 'atlas', 'town-atlas.png'), images.albedo);
fs.writeFileSync(path.join(out, 'atlas', 'town-atlas-normal.png'), images.normal);
fs.writeFileSync(path.join(out, 'atlas', 'town-atlas-orm.png'), images.orm);
const textures = writeTileTextures(path.join(out, 'textures'));

const manifest = { generator: GENERATOR, spec: 'docs/MODELFORGE-SPEC.md (birco-lifeucate)', commit, atlas: 'atlas/town-atlas.png', textures, assets: [] };
const assets = [...allVehicles(), ...allBuildings(), ...allProps()].map((a) => painted.map.get(a.id) || a);
for (const asset of assets) {
  const buf = writeTownGLB(asset, images);
  const file = asset.id + '.glb';
  fs.writeFileSync(path.join(out, file), buf);
  const sha = crypto.createHash('sha256').update(buf).digest('hex');
  let tris = 0;
  const jsonLen = buf.readUInt32LE(12);
  const json = JSON.parse(buf.slice(20, 20 + jsonLen).toString());
  json.meshes.forEach((me) => { tris += json.accessors[me.primitives[0].indices].count / 3; });
  const prov = {
    id: asset.id, job: asset.job, generator: GENERATOR, seed: 20261214,
    inputs: ['lifeucate/kit/town/'], paid_services: false, sha256: sha, tris, commit,
  };
  fs.writeFileSync(path.join(out, asset.id + '.provenance.json'), JSON.stringify(prov, null, 1));
  manifest.assets.push({ id: asset.id, kind: asset.kind, job: asset.job, file, tris, bytes: buf.length, sha256: sha, extras: asset.extras });
  console.log(asset.id.padEnd(16), String(tris).padStart(6), 'tris', (buf.length / 1024).toFixed(0).padStart(5), 'KB');
}
fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 1));
console.log('wrote', manifest.assets.length, 'assets to', out);
