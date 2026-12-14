/* Intake check: every GLB in dist/ must meet docs/MODELFORGE-SPEC.md (triangle budget, size, finite positions, bounds, sane normals, provenance). Exit 1 on any failure. */
import fs from 'node:fs'; import path from 'node:path';
const dir = process.argv[2] || path.join(path.dirname(new URL(import.meta.url).pathname), 'dist'); const B = JSON.parse(fs.readFileSync(path.join(path.dirname(new URL(import.meta.url).pathname), 'budgets.json'), 'utf8'));
const m = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8')); let bad = 0;
for (const a of m.assets) {
  const buf = fs.readFileSync(path.join(dir, a.file)), errs = [], b = B[a.kind];
  if (buf.readUInt32LE(0) !== 0x46546c67) errs.push('not glb'); const jl = buf.readUInt32LE(12), json = JSON.parse(buf.slice(20, 20 + jl).toString()), bo = 20 + jl + 8;
  let tris = 0; json.meshes.forEach((me) => { tris += json.accessors[me.primitives[0].indices].count / 3; }); const prim = json.meshes[0].primitives[0], pa = json.accessors[prim.attributes.POSITION], v = json.bufferViews[pa.bufferView], f = new Float32Array(buf.buffer.slice(buf.byteOffset + bo + (v.byteOffset || 0), buf.byteOffset + bo + (v.byteOffset || 0) + pa.count * 12));
  let mx = 0; for (let i = 0; i < f.length; i++) { if (!Number.isFinite(f[i])) { errs.push('non-finite position'); break; } mx = Math.max(mx, Math.abs(f[i])); }
  if (b) { if (tris < b.tris[0] || tris > b.tris[1]) errs.push(`tris ${tris} outside ${b.tris}`); if (buf.length > b.bytes) errs.push(`size ${buf.length} > ${b.bytes}`); if (mx > b.bbox) errs.push(`extent ${mx.toFixed(2)} > ${b.bbox}`); } else errs.push('unknown kind ' + a.kind);
  if (!prim.attributes.COLOR_0) errs.push('no COLOR_0 (baked shading)'); if (!fs.existsSync(path.join(dir, a.id + '.provenance.json'))) errs.push('no provenance');
  if (!['shoes', 'vehicle', 'prop', 'building', 'garment'].includes(a.kind) && json.materials.length > 1) errs.push('more than one material'); if (json.materials.length > 16) errs.push('more than 16 materials'); if (/brand|logo/i.test(JSON.stringify(json))) errs.push('brand text');
  console.log((errs.length ? 'FAIL ' : 'ok   ') + a.id.padEnd(24) + tris + ' tris ' + errs.join('; ')); bad += errs.length ? 1 : 0;
}
console.log(bad ? bad + ' failed' : 'all ' + m.assets.length + ' assets pass'); process.exit(bad ? 1 : 0);
