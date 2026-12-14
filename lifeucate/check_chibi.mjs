/* Intake + quality gate for the chibi hero kit (dist/chibi). Usage: node check_chibi.mjs [dir]. Exit 1 on any failure.
   Contract: docs/MODELFORGE-SPEC.md rig and sockets plus the CHIBI.md addendum (under 6000 tris per character, one material, one texture <= 1024).
   Quality gate (same checks a Workbench publish must pass, see tools/glb_quality_gate.py): triangle budget, finite data, UVs inside the atlas,
   degenerate triangles, non-manifold edges, flipped faces, speckle (tiny detached shells), noisy surface (share of sharp creases), open boundaries,
   no paid-service provenance. Face readability is checked by render in render/chibi_face_check.py. */
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto';
const dir = process.argv[2] || path.join(path.dirname(new URL(import.meta.url).pathname), 'dist', 'chibi');
const man = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
const BONES = ['root', 'hips', 'spine', 'chest', 'neck', 'head', ...['shoulder', 'elbow', 'hand', 'thigh', 'knee', 'foot'].flatMap((b) => [b + '_l', b + '_r'])];
const SOCKETS = ['sock_hand_l', 'sock_hand_r', 'sock_head_top', 'sock_back', 'sock_hip_l', 'sock_hip_r', 'sock_ear_l', 'sock_ear_r', 'sock_seat'];
export const LIMITS = { tris: 6000, heroTris: 12000, texture: 1024, sharpShare: 0.09, tinyShell: 12, tinyShellMax: 0, backfaceShare: 0.02, flipShare: 0.01, degenerate: 0, nonManifold: 0 };
function parse(buf) {
  const jl = buf.readUInt32LE(12), json = JSON.parse(buf.slice(20, 20 + jl).toString()), bin = buf.slice(20 + jl + 8);
  const rd = (ai) => { const a = json.accessors[ai], bv = json.bufferViews[a.bufferView], n = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type], off = (bv.byteOffset || 0) + (a.byteOffset || 0);
    const T = { 5126: Float32Array, 5123: Uint16Array, 5125: Uint32Array, 5121: Uint8Array }[a.componentType], out = new T(a.count * n), sz = T.BYTES_PER_ELEMENT;
    for (let i = 0; i < out.length; i++) out[i] = a.componentType === 5126 ? bin.readFloatLE(off + i * sz) : a.componentType === 5123 ? bin.readUInt16LE(off + i * sz) : a.componentType === 5125 ? bin.readUInt32LE(off + i * sz) : bin.readUInt8(off + i); return out; };
  return { json, rd };
}
/* mesh quality on welded positions; shells = connected components over welded vertices */
export function meshQuality(pos, idx, nrm) {
  const key = new Map(), weld = new Int32Array(pos.length / 3); let nw = 0;
  for (let i = 0; i < weld.length; i++) { const k = Math.round(pos[i * 3] * 5e4) + ',' + Math.round(pos[i * 3 + 1] * 5e4) + ',' + Math.round(pos[i * 3 + 2] * 5e4); if (!key.has(k)) key.set(k, nw++); weld[i] = key.get(k); }
  const T = idx.length / 3, edges = new Map(), par = Array.from({ length: nw }, (_, i) => i), find = (x) => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x]; } return x; };
  const fn = new Float32Array(T * 3), area = new Float32Array(T); let degenerate = 0, flipped = 0, totalArea = 0;
  for (let t = 0; t < T; t++) {
    const [a, b, c] = [idx[t * 3], idx[t * 3 + 1], idx[t * 3 + 2]], P = (v) => [pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]];
    const A = P(a), B = P(b), C = P(c), u = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], v = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n); area[t] = l / 2; totalArea += l / 2;
    if (l < 1e-9) { degenerate++; continue; } fn.set([n[0] / l, n[1] / l, n[2] / l], t * 3);
    const vn = [0, 1, 2].map((k) => (nrm ? nrm[[a, b, c][k] * 3] * fn[t * 3] + nrm[[a, b, c][k] * 3 + 1] * fn[t * 3 + 1] + nrm[[a, b, c][k] * 3 + 2] * fn[t * 3 + 2] : 1)); if (vn.reduce((s, x) => s + x, 0) / 3 < -0.25) flipped++;
    const w = [weld[a], weld[b], weld[c]]; for (let k = 0; k < 3; k++) { const p = w[k], q = w[(k + 1) % 3]; if (p === q) continue; const ek = p < q ? p + '_' + q : q + '_' + p; (edges.get(ek) || edges.set(ek, []).get(ek)).push(t); const rp = find(p), rq = find(q); if (rp !== rq) par[rp] = rq; }
  }
  let boundary = 0, nonManifold = 0, sharp = 0, inner = 0; const shellOf = (t) => find(weld[idx[t * 3]]), shellArea = new Map(), shellTris = new Map(), shellOpen = new Map();
  for (let t = 0; t < T; t++) { const s = shellOf(t); shellArea.set(s, (shellArea.get(s) || 0) + area[t]); shellTris.set(s, (shellTris.get(s) || 0) + 1); }
  for (const [, ts] of edges) {
    if (ts.length === 1) { boundary++; const s = shellOf(ts[0]); shellOpen.set(s, (shellOpen.get(s) || 0) + 1); }
    else if (ts.length > 2) nonManifold++;
    else { inner++; const d = fn[ts[0] * 3] * fn[ts[1] * 3] + fn[ts[0] * 3 + 1] * fn[ts[1] * 3 + 1] + fn[ts[0] * 3 + 2] * fn[ts[1] * 3 + 2]; if (d < Math.cos(Math.PI * 100 / 180)) sharp++; }
  }
  /* see-through test: rays from outside toward random surface points; first hit on a back face means an open hole shows the inside */
  let back = 0, hitCount = 0; { let seed = 12345; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }; const tc = (t, k) => (pos[idx[t * 3] * 3 + k] + pos[idx[t * 3 + 1] * 3 + k] + pos[idx[t * 3 + 2] * 3 + k]) / 3;
    for (let r = 0; r < 1200; r++) { const tt = Math.floor(rnd() * T), tgt = [tc(tt, 0), tc(tt, 1), tc(tt, 2)]; const th = rnd() * Math.PI * 2, z = rnd() * 2 - 1, rr = Math.sqrt(1 - z * z), d0 = [rr * Math.cos(th), z, rr * Math.sin(th)]; const o = [tgt[0] + d0[0] * 4, tgt[1] + d0[1] * 4, tgt[2] + d0[2] * 4], d = [-d0[0], -d0[1], -d0[2]]; let best = 1e9, bf = false;
      for (let t = 0; t < T; t++) { const a = idx[t * 3] * 3, b = idx[t * 3 + 1] * 3, c = idx[t * 3 + 2] * 3, e1 = [pos[b] - pos[a], pos[b + 1] - pos[a + 1], pos[b + 2] - pos[a + 2]], e2 = [pos[c] - pos[a], pos[c + 1] - pos[a + 1], pos[c + 2] - pos[a + 2]];
        const p = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]], det = e1[0] * p[0] + e1[1] * p[1] + e1[2] * p[2]; if (Math.abs(det) < 1e-12) continue; const inv = 1 / det, s = [o[0] - pos[a], o[1] - pos[a + 1], o[2] - pos[a + 2]], u = (s[0] * p[0] + s[1] * p[1] + s[2] * p[2]) * inv; if (u < 0 || u > 1) continue;
        const qv = [s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]], v = (d[0] * qv[0] + d[1] * qv[1] + d[2] * qv[2]) * inv; if (v < 0 || u + v > 1) continue; const tt2 = (e2[0] * qv[0] + e2[1] * qv[1] + e2[2] * qv[2]) * inv; if (tt2 > 1e-4 && tt2 < best) { best = tt2; bf = det < 0; } }
      if (best < 1e9) { hitCount++; if (bf) back++; } } }
  let openArea = 0, tiny = 0; for (const [s, a] of shellArea) { if (shellOpen.get(s)) openArea += a; if (shellTris.get(s) < LIMITS.tinyShell && a < 4e-4) tiny++; }
  return { tris: T, verts: pos.length / 3, shells: shellArea.size, degenerate, flipped, flipShare: flipped / T, boundaryEdges: boundary, nonManifold, sharpShare: sharp / Math.max(1, inner), openAreaShare: openArea / totalArea, tinyShells: tiny, backfaceShare: back / Math.max(1, hitCount) };
}
let bad = 0; const report = [];
for (const a of man.assets) {
  const buf = fs.readFileSync(path.join(dir, a.file)), errs = [], { json, rd } = parse(buf);
  if (crypto.createHash('sha256').update(buf).digest('hex') !== a.sha256) errs.push('sha256 differs from manifest');
  const pf = path.join(dir, a.id + '.provenance.json'); if (!fs.existsSync(pf)) errs.push('no provenance'); else { const p = JSON.parse(fs.readFileSync(pf, 'utf8')); if (p.paid_services !== false || p.image_to_3d !== false) errs.push('provenance must declare no paid services and no image-to-3D'); if (!p.job) errs.push('provenance has no job id'); }
  const isChar = a.kind === 'character' || a.kind === 'character_lod1', isStatic = a.kind === 'character_static', isChibi = isChar || isStatic;
  if (json.extensionsUsed && json.extensionsUsed.some((e) => /draco|meshopt/i.test(e))) errs.push('Draco/meshopt not allowed');
  let tris = 0; const q = [];
  for (const m of json.meshes) for (const pr of m.primitives) {
    const pos = rd(pr.attributes.POSITION), idx = rd(pr.indices), uv = rd(pr.attributes.TEXCOORD_0), nrm = rd(pr.attributes.NORMAL); tris += idx.length / 3;
    if (!pos.every(Number.isFinite)) errs.push('non-finite position'); if (!pr.attributes.COLOR_0) errs.push('no COLOR_0 (baked AO)'); for (let i = 0; i < uv.length; i++) if (!(uv[i] >= 0 && uv[i] <= 1)) { errs.push('UV outside the atlas'); break; }
    for (let i = 0; i < idx.length; i++) if (idx[i] >= pos.length / 3) { errs.push('index out of range'); break; }
    q.push(meshQuality(pos, idx, nrm));
  }
  if (isChibi) {
    const cap = a.tier === 'hero' ? LIMITS.heroTris : LIMITS.tris; if (tris >= cap) errs.push(`tris ${tris} >= ${cap}`); if (json.materials.length !== 1 || json.materials[0].name !== 'lifeucate_atlas') errs.push('needs exactly one material named lifeucate_atlas'); if (json.meshes.length !== 1) errs.push('needs one mesh (one draw call)');
    if (isChar) { if ((json.textures || []).length !== 1) errs.push('needs exactly one embedded texture'); const names = json.nodes.map((n) => n.name); for (const b of [...BONES, ...SOCKETS]) if (!names.includes(b)) errs.push('missing node ' + b); if (!json.skins || json.skins[0].joints.length !== BONES.length) errs.push('skin must have the 18 rig-v1 bones'); }
    const image = json.images && json.images[0]; if (isChar && !image) errs.push('texture not embedded'); if (isChar && man.atlas.size > LIMITS.texture) errs.push('atlas too large');
  } else if (a.tris > 3000 || tris > 3000) errs.push(`part tris ${tris} > 3000`);
  for (const m of q) {
    if (m.degenerate > LIMITS.degenerate) errs.push(m.degenerate + ' degenerate triangles'); if (m.nonManifold > LIMITS.nonManifold) errs.push(m.nonManifold + ' non-manifold edges'); if (m.flipShare > LIMITS.flipShare) errs.push('flipped faces ' + (m.flipShare * 100).toFixed(1) + '%');
    if (m.tinyShells > LIMITS.tinyShellMax) errs.push(m.tinyShells + ' speckle shells (tiny detached pieces)'); if (m.sharpShare > LIMITS.sharpShare) errs.push('noisy surface: ' + (m.sharpShare * 100).toFixed(1) + '% sharp creases'); if (isChibi && m.backfaceShare > LIMITS.backfaceShare) errs.push('see-through holes: ' + (m.backfaceShare * 100).toFixed(1) + '% of view rays hit a back face first');
  }
  report.push({ id: a.id, tris, quality: q[0] }); console.log((errs.length ? 'FAIL ' : 'ok   ') + a.id.padEnd(26) + String(tris).padStart(5) + ' tris' + (q[0] ? `  shells ${q[0].shells}  open ${(q[0].openAreaShare * 100).toFixed(1)}%  creases ${(q[0].sharpShare * 100).toFixed(1)}%  seethrough ${(q[0].backfaceShare * 100).toFixed(2)}%` : '') + (errs.length ? '  ' + errs.join('; ') : '')); bad += errs.length ? 1 : 0;
}
if (process.argv.includes('--json')) fs.writeFileSync(path.join(dir, 'mesh_report.json'), JSON.stringify(report, null, 1));
console.log(bad ? bad + ' failed' : 'all ' + man.assets.length + ' chibi assets pass'); process.exit(bad ? 1 : 0);
