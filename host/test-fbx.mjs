// Download FBX (public/mf-fbx.mjs): a GLB turned into FBX and read back, then the FBX's own maths (bone transforms,
// animation curves, skin clusters, blend shapes) is evaluated here and compared with where the GLB's vertices really
// are (tools/fbx_truth.mjs, plain glTF rules). Blender is not used here; tools/fbx_reimport_check.py is the offline
// Blender check.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { glbToFbx, readFbx, parseGlb } from './public/mf-fbx.mjs';
import { MeshoptDecoder } from './public/vendor/three/addons/libs/meshopt_decoder.module.js';
import { gltfPoints } from '../tools/fbx_truth.mjs';

/* ---------- a tiny FBX evaluator (FBX conventions only, nothing shared with the writer) */
const KT = 46186158000;
const mul = (a, b) => { const o = []; for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[r + k * 4] * b[k + c * 4]; o[r + c * 4] = s; } return o; };
const inv = m => { // general 4x4 inverse (Gauss-Jordan)
  const a = [0, 1, 2, 3].map(r => [0, 1, 2, 3].map(c => m[r + c * 4]).concat([0, 1, 2, 3].map(c => (r === c ? 1 : 0))));
  for (let c = 0; c < 4; c++) { let p = c; for (let r = c + 1; r < 4; r++) if (Math.abs(a[r][c]) > Math.abs(a[p][c])) p = r; [a[c], a[p]] = [a[p], a[c]]; const d = a[c][c]; for (let k = 0; k < 8; k++) a[c][k] /= d; for (let r = 0; r < 4; r++) if (r !== c) { const f = a[r][c]; for (let k = 0; k < 8; k++) a[r][k] -= f * a[c][k]; } }
  const o = []; for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[r + c * 4] = a[r][4 + c]; return o;
};
const T = (x, y, z) => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1];
const Sc = (x, y, z) => [x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 0, 0, 0, 1];
const Rx = d => { const a = d * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]; };
const Ry = d => { const a = d * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]; };
const Rz = d => { const a = d * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return [c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; };

function scene(top) {
  const objs = new Map(), parentOf = new Map(), into = new Map(), props = new Map();
  const O = top.find(n => n.name === 'Objects'), C = top.find(n => n.name === 'Connections');
  for (const o of O.children) objs.set(o.props[0], o);
  for (const c of C.children) {
    const [kind, child, par, prop] = c.props;
    if (!into.has(par)) into.set(par, []); into.get(par).push({ child, prop });
    if (kind === 'OO' && objs.get(child)?.name === 'Model' && (par === 0n || objs.get(par)?.name === 'Model')) parentOf.set(child, par);   // a bone is also linked to its skin cluster
    if (prop) props.set(child + ':' + par, prop);
  }
  const kids = (id, name) => (into.get(id) || []).filter(c => objs.get(c.child)?.name === name);
  const p70 = (o, key) => o.children.find(c => c.name === 'Properties70')?.children.find(p => p.props[0] === key)?.props.slice(4);
  return { objs, parentOf, into, kids, p70 };
}
function evaluate(top, stackName, seconds, shapesOn) {
  const s = scene(top), { objs, kids, p70 } = s;
  const stack = [...objs.values()].find(o => o.name === 'AnimationStack' && o.props[1].split('\0')[0] === stackName);
  const layer = stack ? kids(stack.props[0], 'AnimationLayer')[0]?.child : null;
  const curveNodes = layer ? kids(layer, 'AnimationCurveNode').map(c => c.child) : [];
  const animated = new Map(); // "model:prop" -> [x,y,z]
  const t = BigInt(Math.round(seconds * KT));
  // which model/property each curve node drives, and its curves
  for (const c of top.find(n => n.name === 'Connections').children) {
    const [, child, par, prop] = c.props;
    if (!curveNodes.includes(child) || !prop) continue;
    const vals = ['d|X', 'd|Y', 'd|Z', 'd|DeformPercent'].map(axis => {
      const cv = (s.into.get(child) || []).find(x => x.prop === axis && objs.get(x.child)?.name === 'AnimationCurve');
      if (!cv) return null;
      const o = objs.get(cv.child), kt = o.children.find(n => n.name === 'KeyTime').props[0], kv = o.children.find(n => n.name === 'KeyValueFloat').props[0];
      let k = 0; while (k < kt.length - 2 && kt[k + 1] < t) k++;
      if (t <= kt[0]) return kv[0]; if (t >= kt[kt.length - 1]) return kv[kv.length - 1];
      const u = Number(t - kt[k]) / Number(kt[k + 1] - kt[k]); return kv[k] + (kv[k + 1] - kv[k]) * u;
    });
    animated.set(par + ':' + prop, vals);
  }
  const lcl = (id, key) => animated.get(id + ':' + key)?.slice(0, 3) || p70(objs.get(id), key) || (key === 'Lcl Scaling' ? [1, 1, 1] : [0, 0, 0]);
  const cache = new Map();
  const world = id => {
    if (!id) return T(0, 0, 0);
    if (cache.has(id)) return cache.get(id);
    const [tx, ty, tz] = lcl(id, 'Lcl Translation'), [rx, ry, rz] = lcl(id, 'Lcl Rotation'), [sx, sy, sz] = lcl(id, 'Lcl Scaling');
    const m = mul(world(s.parentOf.get(id) || 0n), mul(T(tx, ty, tz), mul(Rz(rz), mul(Ry(ry), mul(Rx(rx), Sc(sx, sy, sz))))));
    cache.set(id, m); return m;
  };
  const pts = [];
  for (const g of [...objs.values()].filter(o => o.name === 'Geometry' && o.props[2] === 'Mesh')) {
    const gid = g.props[0], model = [...s.into.entries()].find(([par, list]) => objs.get(par)?.name === 'Model' && list.some(x => x.child === gid))?.[0];
    const V = Float64Array.from(g.children.find(n => n.name === 'Vertices').props[0]), n = V.length / 3;
    for (const bs of kids(gid, 'Deformer').map(c => objs.get(c.child)).filter(d => d.props[2] === 'BlendShape'))
      for (const ch of kids(bs.props[0], 'Deformer').map(c => c.child)) {
        const pct = shapesOn ? 100 : animated.get(ch + ':DeformPercent')?.[3] ?? 0;
        const shape = objs.get(kids(ch, 'Geometry')[0].child), idx = shape.children.find(x => x.name === 'Indexes').props[0], d = shape.children.find(x => x.name === 'Vertices').props[0];
        for (let i = 0; i < idx.length; i++) for (let k = 0; k < 3; k++) V[idx[i] * 3 + k] += d[i * 3 + k] * pct / 100;
      }
    const skin = kids(gid, 'Deformer').map(c => objs.get(c.child)).find(d => d.props[2] === 'Skin');
    const M = world(model);
    const acc = skin ? Array.from({ length: n }, () => new Array(16).fill(0)) : null, wsum = skin ? new Float64Array(n) : null;
    if (skin) for (const cl of kids(skin.props[0], 'Deformer').map(c => objs.get(c.child))) {
      const bone = [...s.into.get(cl.props[0])].find(x => objs.get(x.child)?.name === 'Model').child;
      const get = name => cl.children.find(x => x.name === name).props[0];
      const D = mul(world(bone), mul(inv(Array.from(get('TransformLink'))), M));
      const idx = get('Indexes'), w = get('Weights');
      for (let i = 0; i < idx.length; i++) { for (let e = 0; e < 16; e++) acc[idx[i]][e] += w[i] * D[e]; wsum[idx[i]] += w[i]; }
    }
    for (let v = 0; v < n; v++) {
      const m = skin && wsum[v] > 0 ? acc[v] : M, x = V[v * 3], y = V[v * 3 + 1], z = V[v * 3 + 2];
      pts.push(m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]);
    }
  }
  return new Float64Array(pts);
}
/* largest distance from any point of a to its nearest point of b, looked up within one grid cell (cell = allowed gap);
   a point with nothing that close counts as Infinity */
function size(b) {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < b.length; i += 3) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], b[i + k]); hi[k] = Math.max(hi[k], b[i + k]); }
  return Math.max(...hi.map((h, k) => h - lo[k]));
}
function gap(a, b, cell) {
  const grid = new Map(), key = (x, y, z) => ((x * 73856093) ^ (y * 19349663) ^ (z * 83492791)) | 0;
  for (let i = 0; i < b.length; i += 3) { const k = key(Math.floor(b[i] / cell), Math.floor(b[i + 1] / cell), Math.floor(b[i + 2] / cell)); let l = grid.get(k); if (!l) grid.set(k, l = []); l.push(i); }
  let worst = 0;
  for (let i = 0; i < a.length; i += 3) {
    const cx = Math.floor(a[i] / cell), cy = Math.floor(a[i + 1] / cell), cz = Math.floor(a[i + 2] / cell); let best = Infinity;
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++)
      for (const j of grid.get(key(cx + dx, cy + dy, cz + dz)) || []) { const d = Math.hypot(a[i] - b[j], a[i + 1] - b[j + 1], a[i + 2] - b[j + 2]); if (d < best) best = d; }
    if (best > worst) worst = best;
  }
  return worst;
}

/* ---------- a small face-rigged GLB built here: two bones, a skinned quad, two named face shapes, a texture, two clips */
function makeGlb({ restTilt = false } = {}) {
  const f = a => Buffer.from(new Float32Array(a).buffer), u16 = a => { const b = Buffer.from(new Uint16Array(a).buffer); return Buffer.concat([b, Buffer.alloc((4 - b.length % 4) % 4)]); }, u8 = a => Buffer.from(new Uint8Array(a));
  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64');
  const parts = [
    f([-0.5, 0, 0, 0.5, 0, 0, -0.5, 1, 0, 0.5, 1, 0]), f([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]), f([0, 1, 1, 1, 0, 0, 1, 0]),
    u8([0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]), f([1, 0, 0, 0, 1, 0, 0, 0, 0.3, 0.7, 0, 0, 0.3, 0.7, 0, 0]), u16([0, 1, 2, 2, 1, 3]),
    f([0, 0, 0, 0, 0, 0, 0, 0.1, 0, 0, 0.1, 0]), f([0, 0, 0.2, 0, 0, 0.2, 0, 0, 0, 0, 0, 0]),
    f([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, -0.5, 0, 1]),
    f([0, 0.5, 1]), f([0, 0, 0, 1, 0, 0, 0.3826834, 0.9238795, 0, 0, 0, 1]), f([0, 0, 1, 0, 0, 0]), png, f([0, 0.25]), f([0, 0, 1, 0]),
  ];
  let off = 0; const bufferViews = parts.map(p => { const bv = { buffer: 0, byteOffset: off, byteLength: p.length }; off += p.length + ((4 - p.length % 4) % 4); return bv; });
  const bin = Buffer.concat(parts.map(p => Buffer.concat([p, Buffer.alloc((4 - p.length % 4) % 4)])));
  const A = (bv, ct, count, type, extra = {}) => ({ bufferView: bv, componentType: ct, count, type, ...extra });
  const json = {
    asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0, 3] }],
    nodes: [{ name: 'rig', children: [1] }, { name: 'root', children: [2] }, { name: 'tip', translation: [0, 0.5, 0], ...(restTilt ? { rotation: [0, 0, 0.0871557, 0.9961947] } : {}) }, { name: 'face', mesh: 0, skin: 0 }],
    skins: [{ joints: [1, 2], inverseBindMatrices: 8 }],
    meshes: [{ name: 'face', primitives: [{ attributes: { POSITION: 0, NORMAL: 1, TEXCOORD_0: 2, JOINTS_0: 3, WEIGHTS_0: 4 }, indices: 5, material: 0, targets: [{ POSITION: 6 }, { POSITION: 7 }] }], weights: [0, 0], extras: { targetNames: ['jawOpen', 'browUp'] } }],
    materials: [{ name: 'skin', pbrMetallicRoughness: { baseColorTexture: { index: 0 }, metallicFactor: 0 } }],
    textures: [{ source: 0 }], images: [{ name: 'skin_colour', bufferView: 12, mimeType: 'image/png' }],
    accessors: [A(0, 5126, 4, 'VEC3', { min: [-0.5, 0, 0], max: [0.5, 1, 0] }), A(1, 5126, 4, 'VEC3'), A(2, 5126, 4, 'VEC2'), A(3, 5121, 4, 'VEC4'), A(4, 5126, 4, 'VEC4'), A(5, 5123, 6, 'SCALAR'),
      A(6, 5126, 4, 'VEC3', { min: [0, 0, 0], max: [0, 0.1, 0] }), A(7, 5126, 4, 'VEC3', { min: [0, 0, 0], max: [0, 0, 0.2] }), A(8, 5126, 2, 'MAT4'),
      A(9, 5126, 3, 'SCALAR', { min: [0], max: [1] }), A(10, 5126, 3, 'VEC4'), A(11, 5126, 6, 'SCALAR'), A(13, 5126, 2, 'SCALAR', { min: [0], max: [0.25] }), A(14, 5126, 4, 'SCALAR')],
    animations: [
      { name: 'Nod', channels: [{ sampler: 0, target: { node: 2, path: 'rotation' } }, { sampler: 1, target: { node: 3, path: 'weights' } }], samplers: [{ input: 9, output: 10 }, { input: 9, output: 11 }] },
      { name: 'Blink', channels: [{ sampler: 0, target: { node: 3, path: 'weights' } }], samplers: [{ input: 12, output: 13 }] },
    ],
    buffers: [{ byteLength: bin.length }],
  };
  json.bufferViews = bufferViews;
  let js = Buffer.from(JSON.stringify(json)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 0x20)]);
  const h = Buffer.alloc(12); h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(12 + 8 + js.length + 8 + bin.length, 8);
  const c = (t, d) => { const x = Buffer.alloc(8); x.writeUInt32LE(d.length, 0); x.writeUInt32LE(t, 4); return Buffer.concat([x, d]); };
  return Buffer.concat([h, c(0x4e4f534a, js), c(0x004e4942, bin)]);
}

async function roundTrip(label, glb, { clip, frac = 0.5, expect = {}, tol = 1e-4, restIsBind = true }) {
  const { bytes, report } = await glbToFbx(glb, { meshopt: MeshoptDecoder });
  const { version, top } = await readFbx(bytes);
  assert.equal(version, 7400);
  assert.deepEqual(top.map(n => n.name), ['FBXHeaderExtension', 'FileId', 'CreationTime', 'Creator', 'GlobalSettings', 'Documents', 'References', 'Definitions', 'Objects', 'Connections', 'Takes']);
  const tail = Buffer.from(bytes.subarray(bytes.length - 16)).toString('hex');
  assert.equal(tail, 'f85a8c6adef5d97eece90ce3758f290b', label + ': FBX footer');
  const objs = top.find(n => n.name === 'Objects').children;
  const count = (name, type) => objs.filter(o => o.name === name && (type === undefined || o.props[2] === type)).length;
  for (const [k, v] of Object.entries(expect)) {
    const got = { bones: count('Model', 'LimbNode'), clusters: count('Deformer', 'Cluster'), skins: count('Deformer', 'Skin'), shapes: count('Geometry', 'Shape'), channels: count('Deformer', 'BlendShapeChannel'), stacks: count('AnimationStack'), videos: objs.filter(o => o.name === 'Video' && o.children.find(c => c.name === 'Content')?.props[0].length > 0).length, poses: count('Pose', 'BindPose') }[k];
    assert.equal(got, v, `${label}: ${k}`);
  }
  // every animation layer has the empty {} block the FBX SDK and Assimp need (read back as a node with a sentinel)
  for (const layer of objs.filter(o => o.name === 'AnimationLayer')) assert.equal(layer.children.length, 0);
  // skin weights per control point add up to 1 on every skinned mesh
  const conns = top.find(n => n.name === 'Connections').children.map(c => c.props);
  for (const sk of objs.filter(o => o.name === 'Deformer' && o.props[2] === 'Skin')) {
    const sums = new Map();
    for (const [, child, par] of conns) if (par === sk.props[0]) {
      const cl = objs.find(o => o.props[0] === child), idx = cl.children.find(c => c.name === 'Indexes').props[0], w = cl.children.find(c => c.name === 'Weights').props[0];
      idx.forEach((i, k) => sums.set(i, (sums.get(i) || 0) + w[k]));
    }
    for (const v of sums.values()) assert.ok(Math.abs(v - 1) < 1e-6, label + ': skin weights add up to 1');
  }
  // surface: the FBX evaluated by its own rules vs the GLB evaluated by the glTF rules
  for (const [name, c, fr, sh] of [[restIsBind ? 'rest' : null, '', 0, false], [clip ? 'pose ' + clip : null, clip, frac, false], ['all face shapes on', clip || '', clip ? frac : 0, true]]) {
    if (!name) continue;
    const truth = (await gltfPoints(glb, { clip: c, frac: fr, shapes: sh, weights: true })).points;
    let dur = 0; if (c) { const { json: j, bin } = parseGlb(glb); void bin; const an = j.animations.find(a => a.name === c); for (const s of an.samplers) dur = Math.max(dur, j.accessors[s.input].max?.[0] ?? 0); }
    const fbxPts = evaluate(top, c, dur * fr, sh);
    const allowed = Math.max(tol, size(truth) * 0.002), worst = Math.max(gap(fbxPts, truth, allowed), gap(truth, fbxPts, allowed));
    assert.ok(worst <= allowed, `${label} ${name}: FBX is ${(worst * 1000).toFixed(3)} mm from the GLB (allowed ${(allowed * 1000).toFixed(3)})`);
    console.log(`ok ${label} ${name}: within ${(worst * 1000).toFixed(4)} mm`);
  }
  console.log('ok', label, JSON.stringify({ ...report, shapes: report.shapes.length, clips: report.clips.length }));
  return { report, top };
}

/* 1. built here: bones, skin weights, named face shapes, texture, two clips (one only moves face shapes) */
{
  const { report, top } = await roundTrip('face-rig test file', makeGlb(), { clip: 'Nod', frac: 0.75, expect: { bones: 2, clusters: 2, skins: 1, shapes: 2, channels: 2, stacks: 2, videos: 1, poses: 1 } });
  assert.deepEqual(report.shapes, ['jawOpen', 'browUp']);
  assert.deepEqual(report.clips, ['Nod', 'Blink']);
  const names = top.find(n => n.name === 'Objects').children.filter(o => o.name === 'Deformer' && o.props[2] === 'BlendShapeChannel').map(o => o.props[1].split('\0')[0]);
  assert.deepEqual(names, ['jawOpen', 'browUp'], 'face shape names kept');
  const blink = evaluate(top, 'Blink', 0.125, false), noBlink = evaluate(top, '', 0, false);
  assert.ok(Math.abs((blink[7] - noBlink[7]) - 0.05) < 1e-6, 'Blink clip moves the jawOpen shape halfway at 0.125 s');
}
/* 1b. a file whose rest pose is not its bind pose (tip bent 10 degrees at rest; the Blink clip does not key the tip).
   The FBX bones sit in the bind pose (what Blender, Maya and Unreal expect) and every clip keys them, so clips still match. */
{
  const { report } = await roundTrip('rest-not-bind test file', makeGlb({ restTilt: true }), { clip: 'Blink', frac: 0.5, restIsBind: false, expect: { bones: 2, clusters: 2, stacks: 2 } });
  assert.ok(report.warnings.some(w => /not its bind pose/.test(w)));
}
/* 2. a library animal (big, several parts, textures, eight clips) */
await roundTrip('cr2_black_bear_v4', readFileSync(new URL('./public/models/data/cr2_black_bear_v4.glb', import.meta.url)), { clip: 'Walk', expect: { bones: 17, skins: 7, stacks: 8, videos: 2 } });
/* 3. a compressed library character (meshopt + quantized positions folded into the bind matrices + WebP texture) */
{
  const { report } = await roundTrip('chip_v3', readFileSync(new URL('./public/models/data/chip_v3.glb', import.meta.url)), { clip: 'cheer', expect: { bones: 9, skins: 1, stacks: 3 } });
  assert.ok(report.warnings.some(w => /WebP/.test(w)), 'WebP left as WebP is reported (the page turns it into PNG)');
}
/* 4. refuses what it cannot read */
await assert.rejects(glbToFbx(Buffer.from('not a glb at all')), /Not a GLB/);
console.log('ok FBX export');
