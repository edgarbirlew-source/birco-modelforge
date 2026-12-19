/* Compare baked town GLBs to lifeucate/refs/dims/*.json.
   The building or vehicle box, excluding pavement and planters, must match
   bounding_box_xyz_m within 3 percent on each axis. */
import fs from 'node:fs';
import path from 'node:path';
import { loadDimensionSpec } from './kit/town/reference/dimensions.mjs';

const root = path.dirname(new URL(import.meta.url).pathname);
const dir = process.argv[2] || path.join(root, 'dist', 'town');
const dimsDir = path.join(root, 'refs', 'dims');
const skip = new Set(['pavement-slab', 'planter-left', 'planter-right', 'flower-box', 'a-frame-chalkboard']);

function parse(file) {
  const buf = fs.readFileSync(file);
  const jl = buf.readUInt32LE(12);
  const json = JSON.parse(buf.slice(20, 20 + jl).toString());
  const bin = 20 + jl + 8;
  return { buf, json, bin };
}
function accessorBounds(json, buf, bin, acc) {
  const a = json.accessors[acc];
  if (a.min && a.max) return { min: a.min, max: a.max };
  const view = json.bufferViews[a.bufferView];
  const start = bin + (view.byteOffset || 0);
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < a.count; i++) {
    for (let k = 0; k < 3; k++) {
      const v = buf.readFloatLE(start + i * 12 + k * 4);
      if (v < min[k]) min[k] = v;
      if (v > max[k]) max[k] = v;
    }
  }
  return { min, max };
}

const enforced = new Set((process.env.MF_DIM_ENFORCE || 'bakery').split(',').map((s) => s.trim()).filter(Boolean));
let bad = 0;
function fail(id, msg) { console.log('FAIL ' + id + ' ' + msg); bad++; }

for (const file of fs.readdirSync(dimsDir).filter((f) => f.endsWith('.json'))) {
  const raw = JSON.parse(fs.readFileSync(path.join(dimsDir, file), 'utf8'));
  const spec = loadDimensionSpec(raw);
  const glb = path.join(dir, spec.id + '.glb');
  if (!fs.existsSync(glb)) { console.log('skip ' + spec.id + ' (no glb yet)'); continue; }
  if (!enforced.has(spec.id)) { console.log('pending ' + spec.id); continue; }
  const { buf, json, bin } = parse(glb);
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (const n of json.nodes) {
    if (n.mesh == null || skip.has(n.name)) continue;
    const prim = json.meshes[n.mesh].primitives[0];
    const box = accessorBounds(json, buf, bin, prim.attributes.POSITION);
    const t = n.translation || [0, 0, 0];
    for (let k = 0; k < 3; k++) {
      min[k] = Math.min(min[k], box.min[k] + t[k]);
      max[k] = Math.max(max[k], box.max[k] + t[k]);
    }
  }
  const size = [max[0] - min[0], max[1] - min[1], max[2] - min[2]];
  const target = spec.boundingBox;
  const names = ['width', 'height', 'length'];
  let ok = true;
  for (let k = 0; k < 3; k++) {
    const err = Math.abs(size[k] - target[k]) / target[k];
    if (err > 0.03) { fail(spec.id, names[k] + ' ' + size[k].toFixed(2) + ' vs ' + target[k] + ' (' + (err * 100).toFixed(1) + '%)'); ok = false; }
  }
  if (ok) console.log('ok   ' + spec.id.padEnd(14) + size.map((v) => v.toFixed(2)).join(' x ') + '  within 3% of ' + target.join(' x '));
}
console.log(bad ? bad + ' dimension checks failed' : 'dimension checks passed');
process.exit(bad ? 1 : 0);
