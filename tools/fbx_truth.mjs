/* Ground truth for tools/fbx_reimport_check.py: where every vertex of a GLB really is, computed straight from the
 * glTF rules (node transforms, skinning, morph targets) with no importer in between.
 *
 *   node tools/fbx_truth.mjs model.glb out.bin [clip] [fraction 0..1] [shapes]
 *
 * Writes float64 x,y,z triples in glTF axes (Y up, metres). "shapes" turns every morph target fully on; otherwise
 * morph targets are off (gltfPoints({ weights: true }) applies the clip's own face-shape weights instead).
 * host/test-fbx.mjs uses gltfPoints() directly.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseGlb, Gltf } from '../host/public/mf-fbx.mjs';
import { MeshoptDecoder } from '../host/public/vendor/three/addons/libs/meshopt_decoder.module.js';

export async function gltfPoints(glb, { clip = '', frac = 0, shapes = false, weights = false, loadUri = null } = {}) {
const { json: j, bin } = parseGlb(glb);
await MeshoptDecoder.ready;
const g = new Gltf(j, bin, MeshoptDecoder);
for (const [i, b] of (j.buffers || []).entries()) if (!g.buffers[i] && b.uri && !b.extensions?.EXT_meshopt_compression?.fallback) g.buffers[i] = new Uint8Array(await loadUri(b.uri));
const acc = i => g.read(i).array;

const comp = (t, q, s) => { const [x, y, z, w] = q, x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2; return [(1 - (yy + zz)) * s[0], (xy + wz) * s[0], (xz - wy) * s[0], 0, (xy - wz) * s[1], (1 - (xx + zz)) * s[1], (yz + wx) * s[1], 0, (xz + wy) * s[2], (yz - wx) * s[2], (1 - (xx + yy)) * s[2], 0, t[0], t[1], t[2], 1]; };
const mul = (a, b) => { const o = []; for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[r + k * 4] * b[k + c * 4]; o[r + c * 4] = s; } return o; };
const trs = j.nodes.map(n => n.matrix ? null : { t: n.translation || [0, 0, 0], r: n.rotation || [0, 0, 0, 1], s: n.scale || [1, 1, 1] });
const an = clip ? (j.animations || []).find(a => a.name === clip) : null;
const morph = j.nodes.map(n => (n.weights || (n.mesh !== undefined ? j.meshes[n.mesh].weights : null) || []).slice());   /* used when weights: true */
if (clip && !an) throw new Error('no clip ' + clip);
if (an) {
  let dur = 0; for (const s of an.samplers) { const t = acc(s.input); dur = Math.max(dur, t[t.length - 1]); }
  const time = dur * frac;
  for (const ch of an.channels) {
    if (ch.target.node === undefined || (ch.target.path !== 'weights' && !trs[ch.target.node])) continue;
    const s = an.samplers[ch.sampler], T = acc(s.input), V = acc(s.output), cubic = s.interpolation === 'CUBICSPLINE';
    const n = ch.target.path === 'rotation' ? 4 : ch.target.path === 'weights' ? V.length / T.length / (cubic ? 3 : 1) : 3;
    const at = k => Array.from(V.slice(cubic ? (k * 3 + 1) * n : k * n, cubic ? (k * 3 + 2) * n : (k + 1) * n));
    let k = 0; while (k < T.length - 2 && T[k + 1] < time) k++;
    let v;
    if (time <= T[0]) v = at(0); else if (time >= T[T.length - 1]) v = at(T.length - 1); else if (s.interpolation === 'STEP') v = at(k);
    else {
      const u = (time - T[k]) / ((T[k + 1] - T[k]) || 1), a = at(k), b = at(k + 1);
      if (n === 4) { let d = a.reduce((s2, x, i) => s2 + x * b[i], 0); if (d < 0) { b.forEach((x, i) => { b[i] = -x; }); d = -d; } const o = Math.acos(Math.min(1, d)), so = Math.sin(o); v = so < 1e-6 ? a.map((x, i) => x + (b[i] - x) * u) : a.map((x, i) => (Math.sin((1 - u) * o) * x + Math.sin(u * o) * b[i]) / so); const l = Math.hypot(...v); v = v.map(x => x / l); }
      else v = a.map((x, i) => x + (b[i] - x) * u);
    }
    if (ch.target.path === 'weights') morph[ch.target.node] = v;
    else trs[ch.target.node][{ translation: 't', rotation: 'r', scale: 's' }[ch.target.path]] = v;
  }
}
const parent = new Map(); j.nodes.forEach((n, i) => (n.children || []).forEach(c => parent.set(c, i)));
const W = i => { const l = trs[i] ? comp(trs[i].t, trs[i].r, trs[i].s) : j.nodes[i].matrix; return parent.has(i) ? mul(W(parent.get(i)), l) : l; };
const inScene = new Set(); const walk = i => { inScene.add(i); (j.nodes[i].children || []).forEach(walk); };
(j.scenes ? j.scenes[j.scene || 0].nodes : j.nodes.map((_, i) => i).filter(i => !parent.has(i))).forEach(walk);
const pts = [];
for (const ni of [...inScene].sort((a, b) => a - b)) {
  const n = j.nodes[ni]; if (n.mesh === undefined) continue;
  const sk = n.skin !== undefined ? j.skins[n.skin] : null;
  const ibm = sk && sk.inverseBindMatrices !== undefined ? acc(sk.inverseBindMatrices) : null;
  const jm = sk ? sk.joints.map((jn, k) => mul(W(jn), ibm ? Array.from(ibm.slice(k * 16, k * 16 + 16)) : [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])) : null, M = W(ni);
  for (const p of j.meshes[n.mesh].primitives) {
    if (![4, 5, 6, undefined].includes(p.mode)) continue;
    const P = Float64Array.from(acc(p.attributes.POSITION));
    (p.targets || []).forEach((t, ti) => {
      const w = shapes ? 1 : weights ? morph[ni][ti] || 0 : 0;
      if (w && t.POSITION !== undefined) { const d = acc(t.POSITION); for (let i = 0; i < P.length; i++) P[i] += w * d[i]; }
    });
    const J = sk ? g.read(p.attributes.JOINTS_0, true).array : null, Wt = sk ? acc(p.attributes.WEIGHTS_0) : null;
    for (let v = 0; v < P.length / 3; v++) {
      const x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2];
      let m = M;
      if (sk) { const sum = Wt[v * 4] + Wt[v * 4 + 1] + Wt[v * 4 + 2] + Wt[v * 4 + 3]; if (sum > 0) { m = new Array(16).fill(0); for (let k = 0; k < 4; k++) { const w = Wt[v * 4 + k] / sum; if (!w) continue; const mm = jm[J[v * 4 + k]]; for (let e = 0; e < 16; e++) m[e] += w * mm[e]; } } else m = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; }
      pts.push(m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]);
    }
  }
}
return { points: new Float64Array(pts), clip: an ? an.name : null };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [src, out, clip, frac = '0', shapes] = process.argv.slice(2);
  const r = await gltfPoints(readFileSync(src), { clip, frac: +frac, shapes: !!shapes, loadUri: async u => readFileSync(new URL(u, 'file://' + resolve(src))) });
  writeFileSync(out, Buffer.from(r.points.buffer));
  console.log(JSON.stringify({ points: r.points.length / 3, clip: r.clip }));
}
