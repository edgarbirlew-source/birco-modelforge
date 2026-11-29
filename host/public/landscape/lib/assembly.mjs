// ModelForge landscape assemblies: the editable document, its edit operations, units and the seeded random source.
// Pure ES module (no three.js) so the same code runs in the Landscape screen and in node tests.
//
// An assembly is plain JSON:
//   { schema: 'birco-landscape-assembly-1', id, name, template, registry_id, params, site: {width_m, depth_m, slope}, ground: [zone],
//     items: [item], version, history: [] }
//   zone = { id, kind: 'lawn'|'mulch'|'pine_straw'|'paving'|'gravel'|'water'|'sand'|'soil'|'meadow'|'forest_floor'|'dg'|'road', poly: [[x, z], ...] }
//   item = { uid, asset, kind: 'plant'|'hardscape'|'rock', pos: [x, y, z], rot: deg about Y, scale, height_m (plants), role, locked }
// Metres, Y up, the street / front of a site is -Z. Every item is independent: removing, replacing, moving or resizing one
// never regenerates the rest (work order: "any asset can be removed, replaced, resized or moved without regenerating").

export const SCHEMA = 'birco-landscape-assembly-1';

// ---------------------------------------------------------------- seeded random (Park-Miller, same as recon/scenery/scnlib.py)
export function rng(seed) {
  let s = ((Math.abs(Math.floor(seed)) * 2654435761 + 0x9E3779B9) % 2147483647) || 1;
  const next = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 4; i++) next();
  const r = () => next();
  r.u = (a, b) => a + (b - a) * next();
  r.int = (a, b) => Math.floor(a + (b - a + 1) * next());
  r.pick = arr => arr[Math.floor(next() * arr.length) % arr.length];
  r.normal = () => { let u = 0, v = 0; while (u === 0) u = next(); v = next(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
  return r;
}

// ---------------------------------------------------------------- units
export const M_PER_FT = 0.3048;
export function fmtLen(m, units = 'imperial', opts = {}) {
  if (m == null || !isFinite(m)) return '–';
  if (units === 'metric') return m >= 10 || opts.round ? `${Math.round(m * 10) / 10} m` : m >= 1 ? `${m.toFixed(2)} m` : `${Math.round(m * 100)} cm`;
  const inTot = m / 0.0254;
  if (inTot < 24 && !opts.feet) return `${Math.round(inTot * 2) / 2} in`;
  let ft = Math.floor(inTot / 12), inch = Math.round(inTot - ft * 12);
  if (inch === 12) { ft += 1; inch = 0; }
  return inch && ft < 20 ? `${ft} ft ${inch} in` : `${ft} ft`;
}
export function fmtDims(d, units = 'imperial') {
  if (!d) return '–';
  const f = v => fmtLen(v, units);
  return `${f(d.w)} W × ${f(d.d)} D × ${f(d.h)} H`;
}
export function fmtArea(m2, units = 'imperial') {
  return units === 'metric' ? `${Math.round(m2)} m²` : `${Math.round(m2 / (M_PER_FT * M_PER_FT)).toLocaleString('en-US')} sq ft`;
}

// ---------------------------------------------------------------- ground height for a sloped site
// slope.percent is rise over run in %, slope.direction_deg is the downhill compass direction (0 = toward -Z, the street)
export function groundY(site, x, z) {
  const s = site.slope || { percent: 0, direction_deg: 0 };
  const g = (s.percent || 0) / 100, a = (s.direction_deg || 0) * Math.PI / 180;
  const dx = Math.sin(a), dz = -Math.cos(a);           // downhill unit vector in the ground plane
  return -g * (x * dx + z * dz);
}

// ---------------------------------------------------------------- edits (each returns the same assembly, mutated, and records undo)
let uidCounter = 0;
export function newUid(prefix = 'i') { uidCounter += 1; return `${prefix}${Date.now().toString(36)}${uidCounter.toString(36)}`; }

function snapshot(asm) { return JSON.stringify({ items: asm.items, ground: asm.ground }); }
function record(asm, label) {
  asm.history = asm.history || []; asm.future = [];
  asm.history.push({ label, state: snapshot(asm) });
  if (asm.history.length > 200) asm.history.shift();
  asm.version = (asm.version || 0) + 1;
}
export function canUndo(asm) { return !!(asm.history && asm.history.length); }
export function canRedo(asm) { return !!(asm.future && asm.future.length); }
export function undo(asm) {
  if (!canUndo(asm)) return false;
  const h = asm.history.pop(); asm.future = asm.future || [];
  asm.future.push({ label: h.label, state: snapshot(asm) });
  Object.assign(asm, JSON.parse(h.state)); asm.version = (asm.version || 0) + 1; return h.label;
}
export function redo(asm) {
  if (!canRedo(asm)) return false;
  const f = asm.future.pop();
  asm.history.push({ label: f.label, state: snapshot(asm) });
  Object.assign(asm, JSON.parse(f.state)); asm.version = (asm.version || 0) + 1; return f.label;
}

export function findItem(asm, uid) { return asm.items.find(i => i.uid === uid); }
function needItem(asm, uid) { const it = findItem(asm, uid); if (!it) throw new Error(`no item ${uid}`); if (it.locked) throw new Error(`item ${uid} is locked`); return it; }

export function addItem(asm, item) {
  record(asm, `add ${item.asset}`);
  const it = { uid: item.uid || newUid(), rot: 0, scale: 1, locked: false, ...item };
  it.pos = [it.pos[0], it.pos[1] ?? groundY(asm.site, it.pos[0], it.pos[2]), it.pos[2]];
  asm.items.push(it); return it;
}
export function removeItem(asm, uid) {
  needItem(asm, uid); record(asm, `remove ${uid}`);
  asm.items = asm.items.filter(i => i.uid !== uid); return true;
}
export function moveItem(asm, uid, x, z, { followGround = true } = {}) {
  const it = needItem(asm, uid); record(asm, `move ${uid}`);
  it.pos = [x, followGround ? groundY(asm.site, x, z) : it.pos[1], z]; return it;
}
export function rotateItem(asm, uid, deg) {
  const it = needItem(asm, uid); record(asm, `rotate ${uid}`);
  it.rot = ((deg % 360) + 360) % 360; return it;
}
// resize: plants take a new height (metres); hardscape takes a uniform scale factor
export function resizeItem(asm, uid, { height_m, scale } = {}) {
  const it = needItem(asm, uid); record(asm, `resize ${uid}`);
  if (height_m != null) it.height_m = Math.max(0.05, +height_m);
  if (scale != null) it.scale = Math.min(4, Math.max(0.25, +scale));
  return it;
}
export function replaceItem(asm, uid, asset, extra = {}) {
  const it = needItem(asm, uid); record(asm, `replace ${uid}`);
  it.asset = asset; Object.assign(it, extra); return it;
}
export function setLocked(asm, uid, locked) { const it = findItem(asm, uid); if (it) { record(asm, `lock ${uid}`); it.locked = !!locked; } return it; }

// ---------------------------------------------------------------- checks
// footprint radius of an item in metres (plants: half the spread for their height; hardscape: half the larger plan size)
export function footprint(item, cat) {
  const a = cat.get(item.asset);
  if (!a) return 0.5;
  if (a.kind === 'plant') {
    const sp = a.spread_m ? (a.spread_m[0] + a.spread_m[1]) / 2 : 1, h = a.height_m ? (a.height_m[0] + a.height_m[1]) / 2 : 1;
    return (sp / 2) * Math.min(1.2, (item.height_m || h) / h);
  }
  const d = a.dims_m || { w: 1, d: 1 }; return Math.max(d.w, d.d) / 2 * (item.scale || 1);
}
export function validate(asm, cat) {
  const problems = [], W = asm.site.width_m / 2, D = asm.site.depth_m / 2;
  for (const it of asm.items) {
    if (!cat.get(it.asset)) problems.push({ uid: it.uid, kind: 'unknown_asset', msg: `unknown asset ${it.asset}` });
    if (Math.abs(it.pos[0]) > W + 0.01 || Math.abs(it.pos[2]) > D + 0.01) problems.push({ uid: it.uid, kind: 'off_site', msg: `${it.asset} is outside the site` });
  }
  // hardscape overlapping hardscape (plants may overlap each other a little, like real planting)
  const hs = asm.items.filter(i => cat.get(i.asset)?.kind === 'hardscape' && !cat.get(i.asset)?.overlay);
  for (let i = 0; i < hs.length; i++) for (let j = i + 1; j < hs.length; j++) {
    const a = hs[i], b = hs[j], d = Math.hypot(a.pos[0] - b.pos[0], a.pos[2] - b.pos[2]);
    const ra = cat.get(a.asset), rb = cat.get(b.asset);
    if (ra.linear || rb.linear) continue;                               // fences, edging and walls are laid end to end on purpose
    if (d < Math.min(footprint(a, cat), footprint(b, cat)) * 0.8) problems.push({ uid: b.uid, kind: 'overlap', msg: `${b.asset} sits on ${a.asset}` });
  }
  return problems;
}

// ---------------------------------------------------------------- serialise
export function toJSON(asm) {
  const { history, future, ...rest } = asm;   // undo history stays in the session
  return JSON.stringify(rest, null, 1);
}
export function fromJSON(text) {
  const a = typeof text === 'string' ? JSON.parse(text) : text;
  if (a.schema !== SCHEMA) throw new Error(`not a landscape assembly (schema ${a.schema})`);
  a.history = []; a.future = []; return a;
}
export function summary(asm, cat) {
  const by = {};
  for (const it of asm.items) { const a = cat.get(it.asset); const k = a ? a.name : it.asset; by[k] = (by[k] || 0) + 1; }
  return Object.entries(by).sort((a, b) => b[1] - a[1]);
}
