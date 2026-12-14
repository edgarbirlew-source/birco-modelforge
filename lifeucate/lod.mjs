/* Phone-weight pass for the Lifeucate kit: simplify each baked mesh to a per-asset triangle target (lod.json) with meshoptimizer
   (open source, MIT, no paid service). Vertex normals and baked COLOR_0 shading are weighted in the error metric, so soft shading
   and silhouettes survive; unused vertices are dropped. Targets are totals per asset; a multi-role asset splits its target by share. */
import * as THREE from 'three';
import fs from 'node:fs'; import path from 'node:path';
import { MeshoptSimplifier } from 'meshoptimizer';
await MeshoptSimplifier.ready;
export const LOD = JSON.parse(fs.readFileSync(path.join(path.dirname(new URL(import.meta.url).pathname), 'lod.json'), 'utf8'));
export function simplifyGeo(g, target, minTris) {
  const tris = g.index.count / 3; target = Math.max(minTris || 24, Math.round(target)); if (tris <= target * 1.05) return g;
  const P = g.attributes.position.array, N = g.attributes.normal.array, Cc = g.attributes.color.array, n = g.attributes.position.count, A = new Float32Array(n * 6);
  for (let i = 0; i < n; i++) { A[i * 6] = N[i * 3]; A[i * 6 + 1] = N[i * 3 + 1]; A[i * 6 + 2] = N[i * 3 + 2]; A[i * 6 + 3] = Cc[i * 3]; A[i * 6 + 4] = Cc[i * 3 + 1]; A[i * 6 + 5] = Cc[i * 3 + 2]; }
  const I = new Uint32Array(g.index.array), [res] = MeshoptSimplifier.simplifyWithAttributes(I, new Float32Array(P), 3, A, 6, [0.5, 0.5, 0.5, 0.35, 0.35, 0.35], null, target * 3, 0.3, ['Sparse']);
  const remap = new Int32Array(n).fill(-1); let k = 0; const pos = [], nor = [], col = [], idx = new Array(res.length);
  for (let t = 0; t < res.length; t++) { const v = res[t]; if (remap[v] < 0) { remap[v] = k++; pos.push(P[v * 3], P[v * 3 + 1], P[v * 3 + 2]); nor.push(N[v * 3], N[v * 3 + 1], N[v * 3 + 2]); col.push(Cc[v * 3], Cc[v * 3 + 1], Cc[v * 3 + 2]); } idx[t] = remap[v]; }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); o.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); o.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); o.setIndex(idx); return o;
}
