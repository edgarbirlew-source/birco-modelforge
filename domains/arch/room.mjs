// ModelForge architectural domain (v2): one room with walls, doors, windows and base cabinets.
// Built on core/mf-core.mjs. Plan frame 'ppm-plan-ft' (feet; x along the road face, y toward the rear, Z up), the same
// frame and door convention as ProPorMit's floorplan.json, so records map onto ProPorMit plans without conversion.
// Nothing here is engineered: every element is CONCEPTUAL / PROPOSED / ASSUMED until a licensed professional says
// otherwise, and this code has no way to record that.
//
// Offsets (record v2, offset_ref 'plan-origin'): every wall-hosted element's offset is measured from the wall end
// nearest the plan origin (S and N walls from the west corner along +x, E and W walls from the south corner along +y),
// so an offset is that element's plan coordinate inside the room. Moving the east or north wall leaves everything else
// where it is, like a plan edit in ProPorMit. v1 records (offsets from each wall's counter-clockwise start) are migrated.
import { mintId, canonical, sha256, q, checkStatus, FORBIDDEN_WITHOUT_HUMAN, fmtFtIn, ifcGuid } from '../../core/mf-core.mjs';

export const DOMAIN = 'architecture';
export const RECORD_VERSION = 2;
export const SNAP_FT = 1 / 12;                 // 1 in snap for drags
export const END_CLEAR_FT = 4 / 12;            // openings stay 4 in clear of a wall end
export const Q_FT = 1 / 192;                   // 1/16 in hash and edit quantum
export const SIDES = ['S', 'E', 'N', 'W'];
export const SIDE_LABEL = { S: 'South wall (road side)', E: 'East wall', N: 'North wall (rear)', W: 'West wall' };
export const MOVABLE_WALLS = ['E', 'N'];       // S and W carry the plan origin; resize by moving E (width) or N (depth)
export const WALL_TYPES = {
  P1: { label: 'P1 partition: 3-5/8" metal stud, 5/8" gypsum board each side', t_ft: 4.875 / 12, layers: [['gwb', 0.625 / 12], ['stud', 3.625 / 12], ['gwb', 0.625 / 12]] },
};
export const DIM_NOTE = 'Room dimensions are clear, face of finish to face of finish. Openings are rough sizes along the wall.';
export const ft = (v) => fmtFtIn(v);

const DEF_STATUS = () => ({ phase: 'proposed', basis: 'assumed', maturity: 'conceptual', discipline: 'architectural', intent: 'design_intent', approval: 'unapproved' });
const snap16 = (v) => Math.round(v * 192) / 192;

// ---------------------------------------------------------------- shared library (birco-asset-1, generic placeholders)
const asset = (id, category, name, dims_ft, extra = {}) => ({ schema: 'birco-asset-1', id, category, name, applications: ['propormit'], dims_ft, frame: 'ppm-plan-ft',
  provenance: { source: 'generic placeholder size (BIRCO)', verified: false, note: 'VERIFY the product before it goes on a sheet' }, licensing: 'BIRCO original',
  revision: 1, approval: 'unapproved', ...extra });
export const LIBRARY = {
  door_single_3070: asset('door_single_3070', 'door', 'Single swing door 3-0 x 7-0', [3, 0.146, 7], { ifc: 'IfcDoor', kind: 'door', defaults: { width: 3, height: 7, sill: 0 }, placement: { host: 'wall', min_end_clear_ft: END_CLEAR_FT } }),
  window_fixed_4040: asset('window_fixed_4040', 'window', 'Fixed window 4-0 x 4-0', [4, 0.25, 4], { ifc: 'IfcWindow', kind: 'window', defaults: { width: 4, height: 4, sill: 3 }, placement: { host: 'wall', min_end_clear_ft: END_CLEAR_FT } }),
  base_cabinet_36: asset('base_cabinet_36', 'casework', 'Base cabinet 36 in', [3, 2, 3], { ifc: 'IfcFurnishingElement', kind: 'cabinet', defaults: { width: 3, depth: 2, height: 3 }, placement: { host: 'wall', mount: 'floor' } }),
  base_cabinet_24: asset('base_cabinet_24', 'casework', 'Base cabinet 24 in', [2, 2, 3], { ifc: 'IfcFurnishingElement', kind: 'cabinet', defaults: { width: 2, depth: 2, height: 3 }, placement: { host: 'wall', mount: 'floor' } }),
};
// Finishes: name, base colour, texture kind (procedural, drawn in the viewer), texture repeat in feet, roughness.
export const FINISHES = {
  floor: {
    lvt_oak: { name: 'LVT plank, light oak (7-1/4" x 48")', color: '#c9a978', tex: 'plank', unit: [4, 0.6042], rough: 0.55 },
    sealed_concrete: { name: 'Sealed concrete', color: '#a9a8a2', tex: 'concrete', unit: [6, 6], rough: 0.35 },
    carpet_tile: { name: 'Carpet tile, slate (24" x 24")', color: '#5d6670', tex: 'carpet', unit: [2, 2], rough: 0.95 },
    porcelain_tile: { name: 'Porcelain tile, warm grey (24" x 24")', color: '#cfc9bf', tex: 'tile', unit: [2, 2], rough: 0.3 },
  },
  walls: {
    paint_white: { name: 'Paint, warm white (eggshell)', color: '#efebe3', tex: 'paint', unit: [4, 4], rough: 0.8 },
    paint_sage: { name: 'Paint, sage (eggshell)', color: '#b9c4a8', tex: 'paint', unit: [4, 4], rough: 0.8 },
    paint_navy: { name: 'Paint, navy accent (eggshell)', color: '#3d4f6b', tex: 'paint', unit: [4, 4], rough: 0.75 },
  },
  cabinet: {
    laminate_white: { name: 'Laminate, white', color: '#f2f1ec', tex: 'flat', unit: [4, 4], rough: 0.4 },
    wood_walnut: { name: 'Wood veneer, walnut', color: '#6b4a33', tex: 'grain', unit: [2, 2], rough: 0.5 },
    laminate_grey: { name: 'Laminate, grey', color: '#8d939a', tex: 'flat', unit: [4, 4], rough: 0.45 },
  },
  counter: {
    quartz_white: { name: 'Quartz, white', color: '#ece9e3', tex: 'stone', unit: [3, 3], rough: 0.2 },
    solid_surface_grey: { name: 'Solid surface, grey', color: '#b8b6b0', tex: 'flat', unit: [3, 3], rough: 0.35 },
  },
};
export const finish = (group, key) => FINISHES[group][key];

// ---------------------------------------------------------------- sample project (fictional: NOT production data)
export function sampleRoom() {
  const walls = SIDES.map((side) => ({ id: mintId('wall'), side, type: 'P1', status: DEF_STATUS() }));
  const w = Object.fromEntries(walls.map((x) => [x.side, x.id]));
  return {
    schema: 'birco-assembly-1', record_version: RECORD_VERSION, offset_ref: 'plan-origin', domain: DOMAIN, app: 'propormit', frame: 'ppm-plan-ft', units: 'ft',
    project: { id: 'sample-room-001', name: 'Sample office (fictional sample project)', sample: true },
    room: { id: mintId('room'), name: 'Office 101', W: 12, D: 14, H: 9, wall_t: WALL_TYPES.P1.t_ft, plan_origin: [0, 0], status: DEF_STATUS() },
    walls,
    openings: [
      { id: mintId('door'), kind: 'door', asset: 'door_single_3070', host: w.S, offset: 1.5, width: 3, height: 7, sill: 0, hinge: 'start', status: DEF_STATUS() },
      { id: mintId('win'), kind: 'window', asset: 'window_fixed_4040', host: w.E, offset: 5, width: 4, height: 4, sill: 3, status: DEF_STATUS() },
    ],
    items: [{ id: mintId('cab'), kind: 'cabinet', asset: 'base_cabinet_36', host: w.N, offset: 8, width: 3, depth: 2, height: 3, status: DEF_STATUS() }],
    finishes: { floor: 'lvt_oak', walls: 'paint_white', cabinet: 'laminate_white', counter: 'quartz_white' },
  };
}

// v1 -> v2: offsets were measured from each wall's counter-clockwise start (N from the east corner, W from the north).
export function migrate(r0) {
  const r = JSON.parse(JSON.stringify(r0));
  if (r.offset_ref === 'plan-origin') return r;
  const { W, D } = r.room, side = (id) => (r.walls.find((x) => x.id === id) || {}).side;
  for (const e of [...r.openings, ...r.items]) { const s = side(e.host); if (s === 'N') e.offset = W - e.offset - e.width; if (s === 'W') e.offset = D - e.offset - e.width; }
  for (const w of r.walls) w.type = w.type || 'P1';
  r.room.plan_origin = r.room.plan_origin || [0, 0];
  r.finishes.counter = r.finishes.counter || 'quartz_white';
  r.record_version = RECORD_VERSION; r.offset_ref = 'plan-origin';
  r.migrated_from = 1;
  return r;
}

// ---------------------------------------------------------------- geometry (plan feet)
export const wallById = (r, id) => r.walls.find((w) => w.id === id);
export const wallLength = (r, side) => (side === 'S' || side === 'N' ? r.room.W : r.room.D);
// point at distance s along a wall's interior face (from its origin-side end), the inward normal and the run direction
export function along(r, side, s) {
  const { W, D } = r.room;
  return { S: { p: [s, 0], n: [0, 1], d: [1, 0] }, N: { p: [s, D], n: [0, -1], d: [1, 0] }, E: { p: [W, s], n: [-1, 0], d: [0, 1] }, W: { p: [0, s], n: [1, 0], d: [0, 1] } }[side];
}
const rect = (a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])];
export function spanRect(r, side, s0, s1, inw0, inw1) {
  const a = along(r, side, s0), b = along(r, side, s1);
  return rect([a.p[0] + a.n[0] * inw0, a.p[1] + a.n[1] * inw0], [b.p[0] + b.n[0] * inw1, b.p[1] + b.n[1] * inw1]);
}
export function hostSide(r, el) { const w = wallById(r, el.host); return w ? w.side : null; }

// solids: {id, part, kind, box:[x0,y0,z0,x1,y1,z1], mat:{group,key}|{color}, alpha?}
export function solids(r) {
  const { W, D, H, wall_t: t } = r.room, out = [];
  out.push({ id: r.room.id, part: 'floor', kind: 'floor', box: [0, 0, -0.33, W, D, 0], mat: { group: 'floor', key: r.finishes.floor } });
  for (const w of r.walls) {
    const L = wallLength(r, w.side);
    const ops = r.openings.filter((o) => o.host === w.id).map((o) => [o.offset, o.offset + o.width, o.sill, o.sill + o.height]).sort((a, b) => a[0] - b[0]);
    let s = -t;
    const piece = (s0, s1, z0, z1) => { if (s1 - s0 > 1e-6 && z1 - z0 > 1e-6) { const [x0, y0, x1, y1] = spanRect(r, w.side, s0, s1, 0, -t); out.push({ id: w.id, part: 'wall', kind: 'wall', side: w.side, box: [x0, y0, z0, x1, y1, z1], mat: { group: 'walls', key: r.finishes.walls } }); } };
    for (const [a, b, z0, z1] of ops) { piece(s, a, 0, H); piece(a, b, 0, z0); piece(a, b, z1, H); s = b; }
    piece(s, L + t, 0, H);
    // 4 in rubber base along the wall, broken at doors
    let b0 = 0;
    for (const o of r.openings.filter((o) => o.host === w.id && o.kind === 'door').sort((a, b) => a.offset - b.offset)) { if (o.offset - b0 > 0.01) { const [x0, y0, x1, y1] = spanRect(r, w.side, b0, o.offset, 0, 0.02); out.push({ id: w.id, part: 'base', kind: 'wall', side: w.side, box: [x0, y0, 0, x1, y1, 1 / 3], mat: { color: '#3a3a3a' } }); } b0 = o.offset + o.width; }
    if (L - b0 > 0.01) { const [x0, y0, x1, y1] = spanRect(r, w.side, b0, L, 0, 0.02); out.push({ id: w.id, part: 'base', kind: 'wall', side: w.side, box: [x0, y0, 0, x1, y1, 1 / 3], mat: { color: '#3a3a3a' } }); }
  }
  for (const o of r.openings) {
    const side = hostSide(r, o); if (!side) continue;
    const z0 = o.sill, z1 = o.sill + o.height, fw = 2 / 12, add = (part, box, mat, alpha) => out.push({ id: o.id, part, kind: o.kind, side, box, mat, alpha });
    if (o.kind === 'door') {
      // hollow-metal frame (2 in face) and a 1-3/4 in leaf shown open 90 degrees into the room from the hinge side
      for (const [a, b] of [[o.offset - fw, o.offset], [o.offset + o.width, o.offset + o.width + fw]]) add('frame', boxOf(spanRect(r, side, a, b, 0.02, -t - 0.02), z0, z1 + fw), { color: '#5f6670' });
      add('frame', boxOf(spanRect(r, side, o.offset - fw, o.offset + o.width + fw, 0.02, -t - 0.02), z1, z1 + fw), { color: '#5f6670' });
      const hs = o.hinge === 'end' ? o.offset + o.width : o.offset, a = along(r, side, hs);
      const lt = 1.75 / 12, sgn = o.hinge === 'end' ? -1 : 1;
      const p0 = [a.p[0] + a.d[0] * sgn * 0.01, a.p[1] + a.d[1] * sgn * 0.01], p1 = [p0[0] + a.n[0] * o.width + a.d[0] * sgn * lt, p0[1] + a.n[1] * o.width + a.d[1] * sgn * lt];
      add('leaf', boxOf(rect(p0, p1), z0 + 0.03, z1 - 0.01), { color: '#9a7752' });
    } else {
      for (const [a, b] of [[o.offset, o.offset + fw], [o.offset + o.width - fw, o.offset + o.width]]) add('frame', boxOf(spanRect(r, side, a, b, -t * 0.3, -t * 0.7), z0, z1), { color: '#2f3338' });
      add('frame', boxOf(spanRect(r, side, o.offset, o.offset + o.width, -t * 0.3, -t * 0.7), z0, z0 + fw), { color: '#2f3338' });
      add('frame', boxOf(spanRect(r, side, o.offset, o.offset + o.width, -t * 0.3, -t * 0.7), z1 - fw, z1), { color: '#2f3338' });
      add('glass', boxOf(spanRect(r, side, o.offset + fw, o.offset + o.width - fw, -t * 0.47, -t * 0.53), z0 + fw, z1 - fw), { color: '#a9c7da' }, 0.35);
      add('stool', boxOf(spanRect(r, side, o.offset - 0.17, o.offset + o.width + 0.17, -t * 0.3, 0.12), z0 - 0.06, z0), { color: '#e9e6df' });
    }
  }
  for (const it of r.items) {
    const side = hostSide(r, it); if (!side) continue;
    const fp = spanRect(r, side, it.offset, it.offset + it.width, 0, it.depth), toe = spanRect(r, side, it.offset, it.offset + it.width, 0, it.depth - 0.25);
    out.push({ id: it.id, part: 'toe', kind: 'cabinet', side, box: boxOf(toe, 0, 0.375), mat: { color: '#2b2b2b' } });
    out.push({ id: it.id, part: 'cabinet', kind: 'cabinet', side, box: boxOf(spanRect(r, side, it.offset, it.offset + it.width, 0, it.depth - 0.06), 0.375, it.height - 0.125), mat: { group: 'cabinet', key: r.finishes.cabinet } });
    out.push({ id: it.id, part: 'counter', kind: 'cabinet', side, box: boxOf(spanRect(r, side, it.offset, it.offset + it.width, 0, it.depth + 0.0833), it.height - 0.125, it.height), mat: { group: 'counter', key: r.finishes.counter } });
  }
  return out;
}
function boxOf([x0, y0, x1, y1], z0, z1) { return [x0, y0, z0, x1, y1, z1]; }
export function doorSwing(r, o) { const side = hostSide(r, o); return spanRect(r, side, o.offset, o.offset + o.width, 0, o.width); }
export function footprint(r, it) { return spanRect(r, hostSide(r, it), it.offset, it.offset + it.width, 0, it.depth); }
const overlap = (a, b) => a[0] < b[2] - 1e-6 && b[0] < a[2] - 1e-6 && a[1] < b[3] - 1e-6 && b[1] < a[3] - 1e-6;

// ---------------------------------------------------------------- rules (architecture only; vehicle rules never apply here)
export const RULES = [
  { id: 'A-R001', text: 'Every opening and wall-hosted item sits on an existing wall of this room' },
  { id: 'A-R002', text: 'Openings stay inside their wall, 4 in clear of each end' },
  { id: 'A-R003', text: 'Openings on one wall do not overlap' },
  { id: 'A-R004', text: 'Cabinets stay inside their wall, out of every door swing and clear of each other' },
  { id: 'A-R005', text: 'A cabinet under a window sits below the sill' },
  { id: 'A-R006', text: 'Room size within the prototype range (6-40 ft plan, 7.5-14 ft height)' },
  { id: 'A-R007', text: 'No construction-ready, engineering-approved or approved status without a human record' },
  { id: 'A-R008', text: 'Every opening head is at least 6 in below the ceiling' },
];
export function validate(r) {
  const res = (id, ok, msg, ids = []) => ({ rule: id, ok, msg, ids });
  const out = [], ids = new Set(r.walls.map((w) => w.id));
  const hosted = [...r.openings, ...r.items], orphan = hosted.filter((h) => !ids.has(h.host));
  out.push(res('A-R001', !orphan.length, orphan.length ? `${orphan.length} element(s) without a host wall` : 'all hosted', orphan.map((o) => o.id)));
  const outW = r.openings.filter((o) => { const L = wallLength(r, hostSide(r, o)); return o.offset < END_CLEAR_FT - 1e-6 || o.offset + o.width > L - END_CLEAR_FT + 1e-6; });
  out.push(res('A-R002', !outW.length, outW.length ? 'opening closer than 4 in to a wall end: ' + outW.map((o) => o.kind).join(', ') : 'all openings inside their walls', outW.map((o) => o.id)));
  const clash = [];
  for (const a of r.openings) for (const b of r.openings) if (a.id < b.id && a.host === b.host && a.offset < b.offset + b.width && b.offset < a.offset + a.width) clash.push(a.id, b.id);
  out.push(res('A-R003', !clash.length, clash.length ? 'overlapping openings' : 'no overlaps', clash));
  const bad4 = [], bad5 = [];
  for (const it of r.items) {
    const L = wallLength(r, hostSide(r, it)), fp = footprint(r, it);
    if (it.offset < -1e-6 || it.offset + it.width > L + 1e-6) bad4.push(it.id);
    for (const d of r.openings.filter((o) => o.kind === 'door')) if (overlap(fp, doorSwing(r, d))) bad4.push(it.id);
    for (const o of r.items) if (o.id !== it.id && overlap(fp, footprint(r, o))) bad4.push(it.id);
    for (const w of r.openings.filter((o) => o.host === it.host)) if (it.offset < w.offset + w.width && w.offset < it.offset + it.width && w.sill < it.height) bad5.push(it.id);
  }
  out.push(res('A-R004', !bad4.length, bad4.length ? 'cabinet past a wall end, in a door swing or on another cabinet' : 'clear of door swings and each other', [...new Set(bad4)]));
  out.push(res('A-R005', !bad5.length, bad5.length ? 'cabinet in front of an opening lower than the cabinet' : 'ok', [...new Set(bad5)]));
  const { W, D, H } = r.room, okDim = W >= 6 && W <= 40 && D >= 6 && D <= 40 && H >= 7.5 && H <= 14;
  out.push(res('A-R006', okDim, okDim ? `${ft(W)} x ${ft(D)} x ${ft(H)}` : `out of range: ${ft(W)} x ${ft(D)} x ${ft(H)}`));
  const st = [r.room, ...r.walls, ...r.openings, ...r.items], sbad = [];
  for (const e of st) { if (checkStatus(e.status).length) sbad.push(e.id); for (const [k, vals] of Object.entries(FORBIDDEN_WITHOUT_HUMAN)) if (vals.includes(e.status[k]) && !e.status.human_record) sbad.push(e.id); }
  out.push(res('A-R007', !sbad.length, sbad.length ? 'status claims without a human record' : 'all conceptual / proposed / assumed', sbad));
  const hi = r.openings.filter((o) => o.sill + o.height > H - 0.5 + 1e-6);
  out.push(res('A-R008', !hi.length, hi.length ? 'opening head within 6 in of the ceiling' : 'heads clear of the ceiling', hi.map((o) => o.id)));
  return out;
}

// ---------------------------------------------------------------- edits (pure: return a new record, never mutate)
const clone = (r) => JSON.parse(JSON.stringify(r));
const findEl = (n, id) => [...n.openings, ...n.items].find((e) => e.id === id);
export function setRoom(r, patch) { const n = clone(r); for (const k of ['W', 'D', 'H']) if (patch[k] != null && Number.isFinite(+patch[k])) n.room[k] = snap16(+patch[k]); if (patch.name) n.room.name = String(patch.name).slice(0, 60); return n; }
export function snap(v, step = SNAP_FT) { return Math.round(v / step) * step; }
// Move a wall-hosted element. A drag is limited to its wall (that is input, not a silent correction); rules still
// report any conflict (door swing, overlap, sill) instead of pushing the element somewhere else.
export function moveHosted(r, id, { host, offset }, step = SNAP_FT) {
  const n = clone(r), el = findEl(n, id);
  if (!el) throw new Error('no element ' + id);
  if (host) { if (!wallById(n, host)) throw new Error('no wall ' + host); el.host = host; }
  if (offset != null) { const L = wallLength(n, hostSide(n, el)); el.offset = Math.max(0, Math.min(L - el.width, step ? snap(+offset, step) : snap16(+offset))); }
  return n;
}
// Resize an element. Typed values are kept exactly (to 1/16 in); the rules report any conflict.
export function resizeHosted(r, id, patch) {
  const n = clone(r), el = findEl(n, id);
  if (!el) throw new Error('no element ' + id);
  for (const k of ['width', 'height', 'sill', 'depth']) if (patch[k] != null && Number.isFinite(+patch[k]) && +patch[k] >= 0 && k in el) el[k] = snap16(+patch[k]);
  if (patch.hinge && el.kind === 'door') el.hinge = patch.hinge === 'end' ? 'end' : 'start';
  const lib = LIBRARY[el.asset].defaults;
  el.size_source = Object.keys(lib).some((k) => k in el && Math.abs(el[k] - lib[k]) > 1e-9) ? 'modified from library (assumed)' : 'library default (generic)';
  return n;
}
// Drag the east or north wall: the room grows or shrinks; nothing else moves (offsets are plan coordinates).
export function moveWall(r, side, coord) {
  if (!MOVABLE_WALLS.includes(side)) throw new Error('the ' + side + ' wall carries the plan origin; move the E or N wall');
  return setRoom(r, side === 'E' ? { W: snap(coord) } : { D: snap(coord) });
}
export function addHosted(r, assetId, host, offset) {
  const a = LIBRARY[assetId]; if (!a) throw new Error('unknown asset ' + assetId);
  const n = clone(r), id = mintId({ door: 'door', window: 'win', cabinet: 'cab' }[a.kind]);
  const el = { id, kind: a.kind, asset: assetId, host, offset: 0, ...a.defaults, status: DEF_STATUS() };
  if (a.kind === 'door') el.hinge = 'start';
  (a.kind === 'cabinet' ? n.items : n.openings).push(el);
  const L = wallLength(n, hostSide(n, el)); el.offset = Math.max(0, Math.min(L - el.width, snap16(offset ?? (L - el.width) / 2)));
  return { record: n, id };
}
export function removeHosted(r, id) { const n = clone(r); n.openings = n.openings.filter((e) => e.id !== id); n.items = n.items.filter((e) => e.id !== id); return n; }
export function setFinish(r, group, key) { if (!FINISHES[group] || !FINISHES[group][key]) throw new Error('unknown finish'); const n = clone(r); n.finishes[group] = key; return n; }

// ---------------------------------------------------------------- canonical records + hashes (site placement excluded)
export function geometryCanon(r) {
  const g = (v) => q(v, Q_FT);
  return canonical({ room: { id: r.room.id, W: g(r.room.W), D: g(r.room.D), H: g(r.room.H), t: g(r.room.wall_t) },
    walls: r.walls.map((w) => [w.id, w.side, w.type || 'P1']),
    openings: r.openings.map((o) => [o.id, o.kind, o.asset, o.host, g(o.offset), g(o.width), g(o.height), g(o.sill), o.hinge || 'start']),
    items: r.items.map((i) => [i.id, i.kind, i.asset, i.host, g(i.offset), g(i.width), g(i.depth), g(i.height)]) });
}
export const materialCanon = (r) => canonical({ finishes: r.finishes });
export async function hashes(r) { return { geometry: await sha256(geometryCanon(r)), material: await sha256(materialCanon(r)) }; }

// ---------------------------------------------------------------- measurements
export function measure(r) {
  const { W, D, H } = r.room, out = { interior_W_ft: W, interior_D_ft: D, height_ft: H, area_sf: Math.round(W * D * 100) / 100, items: {}, openings: {} };
  for (const it of r.items) {
    const fp = footprint(r, it); let clear = Infinity;
    for (const d of r.openings.filter((o) => o.kind === 'door')) { const s = doorSwing(r, d); const dx = Math.max(0, s[0] - fp[2], fp[0] - s[2]), dy = Math.max(0, s[1] - fp[3], fp[1] - s[3]); clear = Math.min(clear, Math.hypot(dx, dy)); }
    out.items[it.id] = { wall: hostSide(r, it), offset_ft: it.offset, to_far_end_ft: wallLength(r, hostSide(r, it)) - it.offset - it.width, clear_to_door_swing_ft: Number.isFinite(clear) ? Math.round(clear * 1000) / 1000 : null };
  }
  for (const o of r.openings) out.openings[o.id] = { wall: hostSide(r, o), offset_ft: o.offset, to_far_end_ft: wallLength(r, hostSide(r, o)) - o.offset - o.width, head_ft: o.sill + o.height };
  return out;
}
export function identity(r) {
  return { ids: [r.room.id, ...r.walls.map((w) => w.id), ...r.openings.map((o) => o.id), ...r.items.map((i) => i.id)],
    dims: { room: [r.room.W, r.room.D, r.room.H, r.room.wall_t], openings: r.openings.map((o) => [o.id, o.host, o.offset, o.width, o.height, o.sill]), items: r.items.map((i) => [i.id, i.host, i.offset, i.width, i.depth, i.height]) },
    finishes: r.finishes };
}

// ---------------------------------------------------------------- ProPorMit exchange (contract v0.2, PROPOSED)
// ProPorMit's plan stays the source of truth. ModelForge reads a space from it, and returns a change set that ProPorMit
// may apply through its own engine. It never rewrites the plan file itself.
export function roomFromPPM(fp, levelKey, spaceName, opts = {}) {
  if (fp.units !== 'ft') throw new Error('ProPorMit plan must be in feet');
  const L = fp.levels[levelKey], sp = L.spaces.find((s) => s.name === spaceName);
  if (!sp) throw new Error('no space ' + spaceName);
  const t = WALL_TYPES.P1.t_ft, r = sampleRoom();
  r.project = { id: opts.projectId || 'ppm-sample', name: opts.projectName || fp.source || 'ProPorMit plan', sample: !!opts.sample, source: 'ppm-floorplan', level: levelKey, space: spaceName };
  r.room.name = sp.name.replace(/\b\w/g, (c) => c.toUpperCase()).replace(/\B\w+/g, (w) => w.toLowerCase());
  r.room.W = snap16(sp.x1 - sp.x0); r.room.D = snap16(sp.y1 - sp.y0); r.room.plan_origin = [sp.x0, sp.y0];
  if (sp.mf_id) r.room.id = sp.mf_id;
  r.openings = []; r.items = [];
  const w = Object.fromEntries(r.walls.map((x) => [x.side, x.id]));
  // ProPorMit doors: {axis 'h'|'v', at (wall line), start, end, hinge, kind}. A door is this room's if its line is
  // within one wall thickness of a room face and its span lies inside that face.
  for (const d of L.doors || []) {
    const a = Math.min(d.start, d.end), b = Math.max(d.start, d.end);
    const hit = d.axis === 'h'
      ? [['S', sp.y0], ['N', sp.y1]].find(([, y]) => Math.abs(d.at - y) <= t + 1e-6 && a >= sp.x0 - 1e-6 && b <= sp.x1 + 1e-6)
      : [['W', sp.x0], ['E', sp.x1]].find(([, x]) => Math.abs(d.at - x) <= t + 1e-6 && a >= sp.y0 - 1e-6 && b <= sp.y1 + 1e-6);
    if (!hit) continue;
    const base = d.axis === 'h' ? sp.x0 : sp.y0;
    r.openings.push({ id: d.mf_id || mintId('door'), kind: 'door', asset: 'door_single_3070', host: w[hit[0]], offset: snap16(a - base), width: snap16(b - a), height: 7, sill: 0, hinge: d.hinge === 'b' ? 'end' : 'start', ppm_ref: { axis: d.axis, at: d.at, start: d.start, end: d.end }, status: DEF_STATUS() });
  }
  return r;
}
// Change set from the original ProPorMit plan to the edited room: plain {op, path, from, to, mf_id} entries.
export function ppmChangeSet(fp, levelKey, r) {
  const L = fp.levels[levelKey], i = L.spaces.findIndex((s) => s.name === r.project.space), sp = L.spaces[i], ch = [], [x0, y0] = r.room.plan_origin;
  const set = (path, from, to, id) => { if (Math.abs((from ?? NaN) - to) > 1e-6 || from == null) ch.push({ op: from == null ? 'add' : 'set', path, from: from ?? null, to, mf_id: id }); };
  if (!sp.mf_id) ch.push({ op: 'add', path: `levels.${levelKey}.spaces[${i}].mf_id`, from: null, to: r.room.id, mf_id: r.room.id });
  set(`levels.${levelKey}.spaces[${i}].x1`, sp.x1, snap16(x0 + r.room.W), r.room.id);
  set(`levels.${levelKey}.spaces[${i}].y1`, sp.y1, snap16(y0 + r.room.D), r.room.id);
  for (const o of r.openings.filter((o) => o.kind === 'door')) {
    const side = hostSide(r, o), axis = side === 'S' || side === 'N' ? 'h' : 'v', base = axis === 'h' ? x0 : y0;
    const at = { S: y0, N: y0 + r.room.D, W: x0, E: x0 + r.room.W }[side];
    const j = (L.doors || []).findIndex((d) => d.mf_id === o.id || (o.ppm_ref && d.start === o.ppm_ref.start && d.end === o.ppm_ref.end && d.at === o.ppm_ref.at));
    const want = { axis, at: o.ppm_ref && o.ppm_ref.axis === axis && Math.abs(o.ppm_ref.at - at) <= r.room.wall_t ? o.ppm_ref.at : at, start: snap16(base + o.offset), end: snap16(base + o.offset + o.width) };
    if (j < 0) { ch.push({ op: 'add', path: `levels.${levelKey}.doors[]`, from: null, to: { ...want, swing: -1, hinge: o.hinge === 'end' ? 'b' : 'a', kind: 'door', mf_id: o.id }, mf_id: o.id }); continue; }
    const d = L.doors[j];
    if (!d.mf_id) ch.push({ op: 'add', path: `levels.${levelKey}.doors[${j}].mf_id`, from: null, to: o.id, mf_id: o.id });
    for (const k of ['axis', 'at', 'start', 'end']) if (d[k] !== want[k] && !(typeof want[k] === 'number' && Math.abs(d[k] - want[k]) < 1e-6)) ch.push({ op: 'set', path: `levels.${levelKey}.doors[${j}].${k}`, from: d[k], to: want[k], mf_id: o.id });
  }
  return ch;
}
export async function toPPMExchange(r) {
  const comp = async (e, extra) => ({ mf_id: e.id, ifc_guid: await ifcGuid(e.id), ...extra, status: e.status });
  return { schema: 'birco-ppm-exchange-0.2', units: 'ft', frame: 'ppm-plan-ft', offset_ref: 'plan-origin', plan_origin: r.room.plan_origin, source: 'ModelForge (prototype)', sample: !!r.project.sample,
    disclaimer: 'Conceptual design intent. Not engineered, not construction-ready, not permit-ready.',
    room: await comp(r.room, { ifc: 'IfcSpace', name: r.room.name, W: r.room.W, D: r.room.D, H: r.room.H }),
    components: [
      ...(await Promise.all(r.walls.map((w) => comp(w, { ifc: 'IfcWall', side: w.side, type: w.type, thickness_ft: r.room.wall_t })))),
      ...(await Promise.all(r.openings.map((o) => comp(o, { ifc: LIBRARY[o.asset].ifc, asset: o.asset, host: o.host, offset_ft: o.offset, width_ft: o.width, height_ft: o.height, sill_ft: o.sill, hinge: o.hinge })))),
      ...(await Promise.all(r.items.map((i) => comp(i, { ifc: LIBRARY[i.asset].ifc, asset: i.asset, host: i.host, offset_ft: i.offset, size_ft: [i.width, i.depth, i.height] }))))],
    finishes: r.finishes };
}
