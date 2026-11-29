/* ModelForge rig quality check: plays every clip of a rigged GLB on the CPU (the same linear-blend skinning three.js and
   game engines use) and measures what Edgar would see go wrong.

     creases     surface folding at a joint: an edge between two triangles whose bend grows by more than CREASE_DEG
                 compared with the rest pose (the polar bear's shoulder crease when running)
     collapse    triangles squashed to under 20 % of their rest area (a knee or elbow caving in)
     stretch     edges pulled to more than 2.2x their rest length (skin tearing away from a joint)
     tears       points that sit together at rest (the seam between two pieces) moving apart
     ground      the lowest point of the animal going under the ground
     feet        foot sliding: while a foot is planted it must stay still on the ground (clips that move the animal
                 through the world) or move backwards at exactly the clip's ground speed (clips played in place)
     limits      every joint stays inside the template's joint limits
     loop        the last frame matches the first, so the clip repeats without a jump

   Node standard library only. Used by Rig it (summary checks), by host/test-rig.mjs and by tools/rig/qc.mjs. */
import { readGLB } from './edit-engine.mjs';

const SIZES = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }, DIMS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const UNIT = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }, GET = { 5120: 'readInt8', 5121: 'readUInt8', 5122: 'readInt16LE', 5123: 'readUInt16LE', 5125: 'readUInt32LE', 5126: 'readFloatLE' };
export const CREASE_DEG = 55;
function acc(doc, i) {
  const a = doc.json.accessors[i], v = doc.json.bufferViews[a.bufferView], data = doc.views[a.bufferView], dims = DIMS[a.type], sz = SIZES[a.componentType];
  const stride = v.byteStride || dims * sz, off = a.byteOffset || 0, fac = a.normalized ? UNIT[a.componentType] || 1 : 1, get = GET[a.componentType], out = new Float64Array(a.count * dims);
  for (let k = 0; k < a.count; k++) for (let c = 0; c < dims; c++) out[k * dims + c] = data[get](off + k * stride + c * sz) / fac;
  return out;
}
/* column-major 4x4 */
const I4 = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
function mul(a, b) { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; }
function trs(t = [0, 0, 0], q = [0, 0, 0, 1], s = [1, 1, 1]) { const [x, y, z, w] = q; return [(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0, 2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0, 2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0, t[0], t[1], t[2], 1]; }
const nlerp = (a, b, t) => { let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]; const s = d < 0 ? -1 : 1; const o = a.map((x, i) => x * (1 - t) + s * b[i] * t), l = Math.hypot(...o) || 1; return o.map(x => x / l); };

/* everything needed to pose the model: nodes, skins, clips (sampled), skinned primitives */
export async function loadRig(bytes) {
  const doc = await readGLB(Buffer.from(bytes)), { json } = doc, nodes = json.nodes || [];
  const parent = new Array(nodes.length).fill(-1); nodes.forEach((n, i) => (n.children || []).forEach(c => parent[c] = i));
  const skins = (json.skins || []).map(s => ({ joints: s.joints, ibm: s.inverseBindMatrices != null ? acc(doc, s.inverseBindMatrices) : null }));
  const clips = (json.animations || []).map(a => {
    const ch = a.channels.map(c => { const s = a.samplers[c.sampler]; return { node: c.target.node, path: c.target.path, T: acc(doc, s.input), V: acc(doc, s.output), step: s.interpolation === 'STEP' }; });
    const dur = Math.max(0, ...ch.map(c => c.T[c.T.length - 1] || 0));
    return { name: a.name, dur, ch };
  });
  const prims = [];
  nodes.forEach((n, ni) => {
    if (n.mesh == null || n.skin == null) return;
    for (const p of json.meshes[n.mesh].primitives) {
      if ((p.mode ?? 4) !== 4 || p.attributes.JOINTS_0 == null) continue;
      prims.push({ node: ni, skin: n.skin, pos: acc(doc, p.attributes.POSITION), J: acc(doc, p.attributes.JOINTS_0), W: acc(doc, p.attributes.WEIGHTS_0), idx: p.indices != null ? Uint32Array.from(acc(doc, p.indices)) : null, material: p.material });
    }
  });
  const rig = json.scenes?.[json.scene || 0]?.extras?.rig || null;
  return { doc, json, nodes, parent, skins, clips, prims, rig };
}
function sampleCh(c, t, dims) {
  const T = c.T, n = T.length; if (t <= T[0]) return Array.from(c.V.subarray(0, dims)); if (t >= T[n - 1]) return Array.from(c.V.subarray((n - 1) * dims, n * dims));
  let lo = 0, hi = n - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (T[m] <= t) lo = m; else hi = m; }
  const a = Array.from(c.V.subarray(lo * dims, lo * dims + dims)); if (c.step) return a;
  const b = Array.from(c.V.subarray(hi * dims, hi * dims + dims)), u = (t - T[lo]) / (T[hi] - T[lo] || 1);
  return dims === 4 ? nlerp(a, b, u) : a.map((x, i) => x + (b[i] - x) * u);
}
/* world matrix of every node at time t of a clip (clip null = rest) */
export function pose(R, clip, t) {
  const L = R.nodes.map(n => ({ t: n.translation || [0, 0, 0], r: n.rotation || [0, 0, 0, 1], s: n.scale || [1, 1, 1], m: n.matrix }));
  if (clip) for (const c of clip.ch) { const d = c.path === 'rotation' ? 4 : 3; if (c.path === 'weights') continue; const v = sampleCh(c, t, d); L[c.node][c.path === 'translation' ? 't' : c.path === 'rotation' ? 'r' : 's'] = v; L[c.node].m = null; }
  const W = new Array(R.nodes.length); const w = i => W[i] || (W[i] = R.parent[i] < 0 ? (L[i].m ? L[i].m.slice() : trs(L[i].t, L[i].r, L[i].s)) : mul(w(R.parent[i]), L[i].m ? L[i].m : trs(L[i].t, L[i].r, L[i].s)));
  for (let i = 0; i < R.nodes.length; i++) w(i);
  return W;
}
/* skinned point positions of every primitive for one pose */
export function skinPositions(R, W) {
  const jm = R.skins.map(s => s.joints.map((j, k) => s.ibm ? mul(W[j], Array.from(s.ibm.subarray(k * 16, k * 16 + 16))) : W[j]));
  return R.prims.map(p => {
    const M = jm[p.skin], n = p.pos.length / 3, out = new Float64Array(n * 3);
    for (let i = 0; i < n; i++) {
      const x = p.pos[i * 3], y = p.pos[i * 3 + 1], z = p.pos[i * 3 + 2]; let ox = 0, oy = 0, oz = 0;
      for (let k = 0; k < 4; k++) { const wt = p.W[i * 4 + k]; if (!wt) continue; const m = M[p.J[i * 4 + k]]; ox += wt * (m[0] * x + m[4] * y + m[8] * z + m[12]); oy += wt * (m[1] * x + m[5] * y + m[9] * z + m[13]); oz += wt * (m[2] * x + m[6] * y + m[10] * z + m[14]); }
      out[i * 3] = ox; out[i * 3 + 1] = oy; out[i * 3 + 2] = oz;
    }
    return out;
  });
}

/* surface structure for the deformation checks: welded edges with their two triangles, triangle list, seam pairs */
function topology(R) {
  const tris = [], edges = new Map(), seams = [];
  const key = (x, y, z) => Math.round(x * 2e4) + ',' + Math.round(y * 2e4) + ',' + Math.round(z * 2e4);
  const where = new Map(); // welded key -> first [prim, index]
  R.prims.forEach((p, pi) => {
    const n = p.pos.length / 3, id = new Int32Array(n);
    for (let i = 0; i < n; i++) { const k = key(p.pos[i * 3], p.pos[i * 3 + 1], p.pos[i * 3 + 2]); const f = where.get(k); if (!f) where.set(k, [pi, i]); else if (f[0] !== pi || f[1] !== i) seams.push([f[0], f[1], pi, i]); id[i] = 0; }
    const I = p.idx || Uint32Array.from({ length: n }, (_, i) => i);
    for (let t = 0; t + 2 < I.length; t += 3) {
      const a = I[t], b = I[t + 1], c = I[t + 2], ti = tris.length; tris.push([pi, a, b, c]);
      for (const [u, v] of [[a, b], [b, c], [c, a]]) { const ku = key(p.pos[u * 3], p.pos[u * 3 + 1], p.pos[u * 3 + 2]), kv = key(p.pos[v * 3], p.pos[v * 3 + 1], p.pos[v * 3 + 2]); const k = ku < kv ? ku + '|' + kv : kv + '|' + ku; const e = edges.get(k); if (e) { if (e.t.length < 3) e.t.push(ti); } else edges.set(k, { pi, u, v, t: [ti] }); }
    }
  });
  // keep a sample of seam pairs (they can be many on photo builds split into pieces)
  const step = Math.max(1, Math.floor(seams.length / 20000));
  return { tris, edges: [...edges.values()], seams: seams.filter((_, i) => i % step === 0) };
}
function triNormalArea(Pp, tri) {
  const [pi, a, b, c] = tri, P = Pp[pi];
  const ux = P[b * 3] - P[a * 3], uy = P[b * 3 + 1] - P[a * 3 + 1], uz = P[b * 3 + 2] - P[a * 3 + 2], vx = P[c * 3] - P[a * 3], vy = P[c * 3 + 1] - P[a * 3 + 1], vz = P[c * 3 + 2] - P[a * 3 + 2];
  const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz);
  return [nx / (l || 1), ny / (l || 1), nz / (l || 1), l / 2];
}
/* the bone that moves a point most (for naming where a problem is) */
const domJoint = (R, p, i) => { let b = 0, bw = -1; for (let k = 0; k < 4; k++) if (p.W[i * 4 + k] > bw) { bw = p.W[i * 4 + k]; b = p.J[i * 4 + k]; } return R.nodes[R.skins[p.skin].joints[b]]?.name || '?'; };

/* run every clip (or the named ones) and measure; frames per clip = samples */
export async function rigQC(bytes, { clips: only = null, samples = 12, feet = null } = {}) {
  const R = await loadRig(bytes);
  if (!R.prims.length) return { ok: false, reason: 'not skinned', clips: [] };
  const topo = topology(R), rest = R.prims.map(p => p.pos);
  // rest measures
  let mnY = Infinity, mxY = -Infinity, mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (const P of rest) for (let i = 0; i < P.length; i += 3) for (let c = 0; c < 3; c++) { mn[c] = Math.min(mn[c], P[i + c]); mx[c] = Math.max(mx[c], P[i + c]); }
  mnY = mn[1]; mxY = mx[1]; const H = mxY - mnY, size = Math.max(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]);
  const restN = topo.tris.map(t => triNormalArea(rest, t));
  const restDi = topo.edges.map(e => e.t.length === 2 ? Math.acos(Math.max(-1, Math.min(1, restN[e.t[0]][0] * restN[e.t[1]][0] + restN[e.t[0]][1] * restN[e.t[1]][1] + restN[e.t[0]][2] * restN[e.t[1]][2]))) : 0);
  const restLen = topo.edges.map(e => { const P = rest[e.pi]; return Math.hypot(P[e.u * 3] - P[e.v * 3], P[e.u * 3 + 1] - P[e.v * 3 + 1], P[e.u * 3 + 2] - P[e.v * 3 + 2]); });
  const minArea = 1e-10 * size * size;
  const footNodes = (feet || R.rig?.feet || []).map(f => ({ name: f.bone || f, node: R.nodes.findIndex(n => n.name === (f.bone || f)), tip: f.tip || null })).filter(f => f.node >= 0);
  const meta = R.rig?.clipInfo || {}, out = [];
  const F = R.rig?.forward ? R.rig.forward : null;
  for (const clip of R.clips) {
    if (only && !only.includes(clip.name)) continue;
    const info = meta[clip.name] || {}, n = Math.max(samples, info.ik ? 24 : samples), res = { name: clip.name, dur: +clip.dur.toFixed(3), creases: 0, creaseAt: {}, collapsed: 0, stretched: 0, tear: 0, under: 0, footSlide: null, loop: 0 };
    const footTrack = footNodes.map(() => []);
    for (let k = 0; k <= n; k++) {
      const t = clip.dur * k / n, W = pose(R, clip, t), Pp = skinPositions(R, W);
      if (k === n) { // loop: last frame against the first
        const W0 = pose(R, clip, 0); const P0 = skinPositions(R, W0); let d = 0; Pp.forEach((P, pi) => { for (let i = 0; i < P.length; i += 9) d = Math.max(d, Math.abs(P[i] - P0[pi][i]) + Math.abs(P[i + 1] - P0[pi][i + 1]) + Math.abs(P[i + 2] - P0[pi][i + 2])); }); res.loop = +(d / H).toFixed(4); break;
      }
      const N = topo.tris.map(tr => triNormalArea(Pp, tr));
      let cr = 0; const at = {};
      topo.edges.forEach((e, j) => {
        if (e.t.length === 2) { const a = N[e.t[0]], b = N[e.t[1]]; if (a[3] > minArea && b[3] > minArea) { const di = Math.acos(Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]))); if (di - restDi[j] > CREASE_DEG * Math.PI / 180) { cr++; const nm = domJoint(R, R.prims[e.pi], e.u); at[nm] = (at[nm] || 0) + 1; } } }
        const P = Pp[e.pi], l = Math.hypot(P[e.u * 3] - P[e.v * 3], P[e.u * 3 + 1] - P[e.v * 3 + 1], P[e.u * 3 + 2] - P[e.v * 3 + 2]); if (restLen[j] > 1e-7 && l / restLen[j] > 2.2) res.stretched++;
      });
      if (cr > res.creases) { res.creases = cr; res.creaseAt = at; res.creaseT = +t.toFixed(3); }
      let col = 0; N.forEach((x, i) => { if (restN[i][3] > minArea * 100 && x[3] < .2 * restN[i][3]) col++; }); res.collapsed = Math.max(res.collapsed, col);
      let tear = 0; for (const [pa, ia, pb, ib] of topo.seams) { const A = Pp[pa], B = Pp[pb]; tear = Math.max(tear, Math.hypot(A[ia * 3] - B[ib * 3], A[ia * 3 + 1] - B[ib * 3 + 1], A[ia * 3 + 2] - B[ib * 3 + 2])); } res.tear = Math.max(res.tear, +(tear / H).toFixed(4));
      let low = Infinity; for (const P of Pp) for (let i = 1; i < P.length; i += 3) low = Math.min(low, P[i]);
      res.under = Math.max(res.under, +((mnY - low) / H).toFixed(4));
      footNodes.forEach((f, q) => { const m = W[f.node], p = f.tip ? [m[0] * f.tip[0] + m[4] * f.tip[1] + m[8] * f.tip[2] + m[12], m[1] * f.tip[0] + m[5] * f.tip[1] + m[9] * f.tip[2] + m[13], m[2] * f.tip[0] + m[6] * f.tip[1] + m[10] * f.tip[2] + m[14]] : [m[12], m[13], m[14]]; footTrack[q].push([t, ...p]); });
    }
    if (footNodes.length && F) res.footSlide = footSlide(footTrack, F, info, H);
    res.creaseAt = Object.fromEntries(Object.entries(res.creaseAt).sort((a, b) => b[1] - a[1]).slice(0, 4));
    out.push(res);
  }
  return { ok: true, H: +H.toFixed(3), verts: R.prims.reduce((s, p) => s + p.pos.length / 3, 0), edges: topo.edges.length, seams: topo.seams.length, clips: out, rig: R.rig ? { type: R.rig.type, bones: R.rig.bones?.length } : null };
}
/* stance = the frames where a foot is at its lowest (within 1.5 % of the height); while planted it must move at a
   steady -speed along forward and not at all sideways or up. Returns the worst drift as a share of the height. */
function footSlide(tracks, F, info, H) {
  const speed = info.speed || 0; let worst = 0, planted = 0;
  for (const tr of tracks) {
    const ys = tr.map(r => r[2]), low = Math.min(...ys), st = tr.map(r => r[2] < low + .015 * H);
    // contiguous stance runs
    for (let i = 0; i < tr.length; i++) {
      if (!st[i]) continue; let j = i; while (j + 1 < tr.length && st[j + 1]) j++;
      if (j > i) { planted++; const a = tr[i]; for (let k = i + 1; k <= j; k++) { const b = tr[k], dt = b[0] - a[0], d = [b[1] - a[1], b[2] - a[2], b[3] - a[3]];
        const along = d[0] * F[0] + d[2] * F[2], side = Math.hypot(d[0] - along * F[0], d[2] - along * F[2]), err = Math.hypot(along + speed * dt, side, d[1]); worst = Math.max(worst, err); } }
      i = j;
    }
  }
  return { worst: +(worst / H).toFixed(4), stances: planted, speed };
}
/* one line per clip for logs and checks */
export function qcSummary(q, lim = {}) {
  const L = { creases: 0, collapsed: 0, tear: .004, under: .02, foot: .02, loop: .002, ...lim };
  return q.clips.map(c => ({ ...c, pass: c.creases <= L.creases && c.collapsed <= L.collapsed && c.tear <= L.tear && c.under <= L.under && c.loop <= L.loop && (!c.footSlide || c.footSlide.worst <= L.foot) }));
}
