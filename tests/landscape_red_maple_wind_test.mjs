import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { deform } from '../host/public/flora/engine/wind.mjs';

const bin = readFileSync(process.argv[2]);
const jsonLength = bin.readUInt32LE(12);
const gltf = JSON.parse(bin.toString('utf8', 20, 20 + jsonLength));
const binStart = 28 + jsonLength;
const height = gltf.nodes[gltf.scenes[gltf.scene].nodes[0]].extras.height_m;
function accessor(index) {
  const a = gltf.accessors[index], v = gltf.bufferViews[a.bufferView];
  const offset = bin.byteOffset + binStart + (v.byteOffset || 0) + (a.byteOffset || 0);
  const width = { SCALAR: 1, VEC3: 3, VEC4: 4 }[a.type];
  assert.ok(!v.byteStride && width);
  const type = { 5125: Uint32Array, 5126: Float32Array }[a.componentType];
  return new type(bin.buffer, offset, a.count * width);
}
const distance = (value, a, b) => Math.hypot(
  value[a * 3] - value[b * 3],
  value[a * 3 + 1] - value[b * 3 + 1],
  value[a * 3 + 2] - value[b * 3 + 2],
);
for (const mesh of gltf.meshes) for (const p of mesh.primitives) {
  const a = p.attributes;
  const part = { positions: accessor(a.POSITION), normals: accessor(a.NORMAL),
    windA: accessor(a._WIND_A), windB: accessor(a._WIND_B), windC: accessor(a._WIND_C) };
  const indices = accessor(p.indices);
  const maxOffset = new Map();
  let maxStrain = 0, maxBaseOffset = 0;
  for (const angle of [0, 45, 90, 180, 270]) for (const t of [0, .3, 1, 2.5, 7]) {
    const normals = new Float32Array(part.normals.length);
    const w = { level: 'storm', t, height, dirDeg: angle };
    const moved = deform(part, w, undefined, normals);
    for (let v = 0; v < moved.length / 3; v++) {
      const i = v * 3, j = v * 4;
      assert.ok(Number.isFinite(moved[i] + moved[i + 1] + moved[i + 2]));
      assert.ok(Math.abs(Math.hypot(...normals.subarray(i, i + 3)) - 1) < 1e-4);
      const d = Math.hypot(...moved.subarray(i, i + 3).map((x, k) => x - part.positions[i + k]));
      const level = part.windC[j];
      maxOffset.set(level, Math.max(maxOffset.get(level) || 0, d));
      if (level === 0 && part.windC[j + 2] <= 0) maxBaseOffset = Math.max(maxBaseOffset, d);
    }
    for (let i = 0; i < indices.length; i += 3) {
      for (let edge = 0; edge < 3; edge++) {
        const first = indices[i + edge], second = indices[i + (edge + 1) % 3];
        const d = distance(part.positions, first, second);
        if (d > 1e-5) maxStrain = Math.max(maxStrain, Math.abs(distance(moved, first, second) / d - 1));
      }
    }
  }
  assert.equal(maxBaseOffset, 0, mesh.name + ': base stays anchored');
  assert.ok(maxStrain < .006, mesh.name + ': sampled storm stretches an edge');
  assert.ok([...maxOffset.values()].some(value => value > .01), mesh.name + ': wind produces lift or sway');
  console.log(JSON.stringify({ mesh: mesh.name, maxStrain, maxBaseOffset, maxOffset: Object.fromEntries(maxOffset) }));
}
