/* Intake check for the town set. Spec numbers from birco-lifeucate docs/MODELFORGE-SPEC.md,
   with the order cap of 6,000 triangles on each motor vehicle and 18,000 on the house. */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const root = path.dirname(new URL(import.meta.url).pathname);
const dir = process.argv[2] || path.join(root, 'dist', 'town');
const matchDir = process.argv.includes('--match') ? process.argv[process.argv.indexOf('--match') + 1] : null;

const VEH = ['body', 'wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr', 'glass', 'lamp_front_l', 'lamp_front_r', 'lamp_rear_l', 'lamp_rear_r'];
const SPEC = {
  pickup: { kind: 'vehicle', tris: [800, 12000], bytes: 1500000, size: [5.2, 2.0, 1.8], nodes: VEH, glass: true, lod: true },
  hatchback: { kind: 'vehicle', tris: [800, 12000], bytes: 1500000, size: [4.0, 1.8, 1.5], nodes: VEH, glass: true, lod: true },
  van: { kind: 'vehicle', tris: [800, 12000], bytes: 1500000, size: [5.2, 2.0, 2.2], nodes: VEH, glass: true, lod: true },
  bus: { kind: 'vehicle', tris: [800, 12000], bytes: 1500000, size: [9.5, 2.5, 3.0], nodes: VEH, glass: true, lod: true },
  foodTruck: { kind: 'vehicle', tris: [800, 12000], bytes: 1500000, size: [6.0, 2.2, 2.9], nodes: VEH, glass: true, lod: true },
  bike: { kind: 'bike', tris: [700, 2500], bytes: 1200000, size: [1.8, 0.6, 1.1], nodes: ['body', 'wheel_fl', 'wheel_rl'] },
  house: { kind: 'building', tris: [800, 12000], bytes: 2500000, footprint: [9.2, 6.0], shell: true, lod: true },
  bakery: { kind: 'building', tris: [800, 12000], bytes: 2500000, footprint: [6.063, 5.06], shell: true, lod: true },
  shop: { kind: 'building', tris: [7000, 10000], bytes: 2000000, footprint: [8, 6], shell: true },
  shop_teal: { kind: 'building', tris: [7000, 10000], bytes: 2000000, footprint: [8, 6], shell: true },
  shop_coral: { kind: 'building', tris: [7000, 10000], bytes: 2000000, footprint: [8, 6], shell: true },
  tree: { kind: 'tree', tris: [1500, 2500], bytes: 1200000 },
  tree_tall: { kind: 'tree', tris: [1500, 2500], bytes: 1200000 },
  hedge: { kind: 'prop', tris: [300, 1500], bytes: 1200000 },
  bench: { kind: 'prop', tris: [300, 1500], bytes: 1200000 },
  hydrant: { kind: 'prop', tris: [300, 1500], bytes: 1200000 },
  lamp: { kind: 'prop', tris: [300, 1500], bytes: 1200000 },
  bin: { kind: 'prop', tris: [300, 1500], bytes: 1200000 },
  mailbox: { kind: 'prop', tris: [300, 1500], bytes: 1200000 },
  planter: { kind: 'prop', tris: [300, 1500], bytes: 1200000 },
};

function parse(file) {
  const buf = fs.readFileSync(file);
  if (buf.readUInt32LE(0) !== 0x46546c67) throw new Error('not glb');
  const jl = buf.readUInt32LE(12);
  const json = JSON.parse(buf.slice(20, 20 + jl).toString());
  return { buf, json };
}
function boundsOf(json, buf, names) {
  const bo = 20 + buf.readUInt32LE(12) + 8;
  let mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  const nodes = json.nodes.filter((n) => !names || names.includes(n.name));
  for (const n of nodes) {
    if (n.mesh == null) continue;
    const prim = json.meshes[n.mesh].primitives[0];
    const pa = json.accessors[prim.attributes.POSITION];
    const t = n.translation || [0, 0, 0];
    for (let k = 0; k < 3; k++) {
      mn[k] = Math.min(mn[k], pa.min[k] + t[k]);
      mx[k] = Math.max(mx[k], pa.max[k] + t[k]);
    }
  }
  return { mn, mx, size: mn.map((v, i) => mx[i] - v) };
}

const manifest = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
let bad = 0;
const atlasHashes = new Set();
const fails = [];
function fail(id, msg) { fails.push(id + ': ' + msg); bad++; }

for (const a of manifest.assets) {
  const spec = SPEC[a.id];
  if (!spec) { fail(a.id, 'unexpected asset'); continue; }
  const { buf, json } = parse(path.join(dir, a.file));
  const errs = [];
  if (json.asset.version !== '2.0') errs.push('bad version');
  if (json.extensionsRequired || /draco|meshopt|KHR_draco/i.test(JSON.stringify(json.extensions || {}))) errs.push('compressed mesh');
  let near = 0, far = 0;
  json.nodes.forEach((n) => {
    if (n.mesh == null) return;
    const t = json.accessors[json.meshes[n.mesh].primitives[0].indices].count / 3;
    if (n.name === 'lod1') far += t; else near += t;
  });
  const tris = spec.lod ? near : near + far;
  if (tris < spec.tris[0] || tris > spec.tris[1]) errs.push('tris ' + tris + ' outside ' + spec.tris.join('-'));
  if (spec.lod && (far < 1500 || far >= 3000)) errs.push('far lod ' + far + ' outside 1500-2999');
  if (buf.length > spec.bytes) errs.push('bytes ' + buf.length + ' > ' + spec.bytes);
  const names = json.nodes.map((n) => n.name);
  (spec.nodes || []).forEach((n) => { if (!names.includes(n)) errs.push('missing node ' + n); });
  json.meshes.forEach((me) => {
    const prim = me.primitives[0];
    if (!prim.attributes.COLOR_0) errs.push(me.name + ' no COLOR_0');
    if (prim.attributes.POSITION == null) errs.push('no position');
  });
  const mats = json.materials.map((m) => m.name);
  if (spec.glass && !mats.includes('glass')) errs.push('no glass material');
  if (spec.shell && !mats.includes('window_lit')) errs.push('no window_lit');
  const glass = json.materials.find((m) => m.name === 'glass');
  if (glass && glass.alphaMode !== 'BLEND') errs.push('glass not blended');
  if (/ford|chevy|toyota|nike|lego|roblox|minecraft|brand|logo/i.test(JSON.stringify(json.nodes.map((n) => n.name)))) errs.push('brand name');
  const box = boundsOf(json, buf, null);
  if (box.mn[1] < -0.03 || box.mn[1] > 0.08) errs.push('ground ' + box.mn[1].toFixed(3));
  if (spec.size) {
    const [L, W, H] = spec.size;
    const tol = 0.05;
    if (Math.abs(box.size[2] - L) / L > tol) errs.push('length ' + box.size[2].toFixed(2) + ' vs ' + L);
    if (Math.abs(box.size[0] - W) / W > tol) errs.push('width ' + box.size[0].toFixed(2) + ' vs ' + W);
    if (Math.abs(box.size[1] - H) / H > tol) errs.push('height ' + box.size[1].toFixed(2) + ' vs ' + H);
  }
  if (spec.footprint) {
    const shell = boundsOf(json, buf, ['shell', 'porch']);
    const [W, D] = spec.footprint;
    if (Math.abs(shell.size[0] - W) / W > 0.06) errs.push('footprint width ' + shell.size[0].toFixed(2) + ' vs ' + W);
    if (Math.abs(shell.size[2] - D) / D > 0.06) errs.push('footprint depth ' + shell.size[2].toFixed(2) + ' vs ' + D);
  }
  const provPath = path.join(dir, a.id + '.provenance.json');
  if (!fs.existsSync(provPath)) errs.push('no provenance');
  else {
    const prov = JSON.parse(fs.readFileSync(provPath, 'utf8'));
    if (prov.paid_services !== false) errs.push('paid service');
    if (!prov.job || !prov.generator || !prov.sha256) errs.push('provenance fields');
    if (prov.tris !== near + far) errs.push('provenance tris');
  }
  if (json.images && json.images.length) {
    const view = json.bufferViews[json.images[0].bufferView];
    const start = 20 + buf.readUInt32LE(12) + 8 + (view.byteOffset || 0);
    const bytes = buf.slice(start, start + view.byteLength);
    atlasHashes.add(crypto.createHash('sha256').update(bytes).digest('hex'));
  } else errs.push('no atlas image');
  console.log((errs.length ? 'FAIL ' : 'ok   ') + a.id.padEnd(16) + String(tris).padStart(6) + '  ' + box.size.map((v) => v.toFixed(2)).join(' x ') + '  ' + errs.join('; '));
  bad += errs.length ? 1 : 0;
}
if (atlasHashes.size !== 1) { console.log('FAIL atlas not shared (' + atlasHashes.size + ' hashes)'); bad++; }
for (const name of ['brick', 'shingle', 'clapboard', 'paver', 'plank', 'grass']) {
  for (const suffix of ['', '-normal']) {
    const p = path.join(dir, 'textures', name + suffix + '.png');
    if (!fs.existsSync(p)) { console.log('FAIL missing texture ' + name + suffix); bad++; }
  }
}
if (matchDir) {
  const other = JSON.parse(fs.readFileSync(path.join(matchDir, 'manifest.json'), 'utf8'));
  for (const a of manifest.assets) {
    const b = other.assets.find((x) => x.id === a.id);
    if (!b || b.tris !== a.tris) { console.log('FAIL bake drift ' + a.id); bad++; }
  }
}
console.log(bad ? bad + ' failed' : 'all ' + manifest.assets.length + ' town assets pass');
process.exit(bad ? 1 : 0);
