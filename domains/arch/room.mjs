// ModelForge architectural domain: a single room with walls, a door, a window and a base cabinet.
// Built on core/mf-core.mjs. Plan frame 'ppm-plan-ft' (feet; x along the road face, y toward the rear, Z up) so the
// records line up with ProPorMit's floorplan.json without conversion. Nothing here is engineered: every record is
// CONCEPTUAL / PROPOSED / ASSUMED until a licensed professional says otherwise (and this code cannot record that).
import { mintId, canonical, sha256, q, checkStatus, FORBIDDEN_WITHOUT_HUMAN } from '../../core/mf-core.mjs';

export const DOMAIN = 'architecture';
export const SNAP_FT = 1 / 12;                 // 1 inch snap for moves
export const END_CLEAR_FT = 4 / 12;            // openings stay 4 in clear of a wall end
export const Q_FT = 1 / 192;                   // 1/16 in hash quantum
export const SIDES = ['S', 'E', 'N', 'W'];     // walls run counter-clockwise; offsets are measured from each wall's start
export const SIDE_LABEL = { S: 'South wall (road side)', E: 'East wall', N: 'North wall (rear)', W: 'West wall' };

const DEF_STATUS = () => ({ phase: 'proposed', basis: 'assumed', maturity: 'conceptual', discipline: 'architectural', intent: 'design_intent', approval: 'unapproved' });

// ---------------------------------------------------------------- shared library entries (birco-asset-1, generic placeholders)
const asset = (id, category, name, dims_ft, extra = {}) => ({ schema: 'birco-asset-1', id, category, name, applications: ['propormit'], dims_ft, frame: 'ppm-plan-ft',
  provenance: { source: 'generic placeholder size (BIRCO)', verified: false, note: 'VERIFY the product before it goes on a sheet' }, licensing: 'BIRCO original',
  revision: 1, approval: 'unapproved', ...extra });
export const LIBRARY = {
  door_single_3070: asset('door_single_3070', 'door', 'Single swing door 3-0 x 7-0', [3, 0.15, 7], { ifc: 'IfcDoor', placement: { host: 'wall', min_end_clear_ft: END_CLEAR_FT } }),
  window_fixed_4040: asset('window_fixed_4040', 'window', 'Fixed window 4-0 x 4-0', [4, 0.25, 4], { ifc: 'IfcWindow', placement: { host: 'wall', min_end_clear_ft: END_CLEAR_FT } }),
  base_cabinet_36: asset('base_cabinet_36', 'casework', 'Base cabinet 36 in', [3, 2, 3], { ifc: 'IfcFurnishingElement', placement: { host: 'wall', mount: 'floor' } }),
};
export const FINISHES = {
  floor: { lvt_oak: ['LVT plank, light oak', '#c9a978'], sealed_concrete: ['Sealed concrete', '#a7a7a2'], carpet_tile: ['Carpet tile, slate', '#5d6670'] },
  walls: { paint_white: ['Paint, warm white', '#efebe3'], paint_sage: ['Paint, sage', '#b9c4a8'], paint_navy: ['Paint, navy accent', '#3d4f6b'] },
  cabinet: { laminate_white: ['Laminate, white', '#f4f4f1'], wood_walnut: ['Wood veneer, walnut', '#6b4a33'], laminate_grey: ['Laminate, grey', '#8d939a'] },
};

// ---------------------------------------------------------------- sample project (fictional: NOT production data)
export function sampleRoom() {
  const walls = SIDES.map((side) => ({ id: mintId('wall'), side, status: DEF_STATUS() }));
  const w = Object.fromEntries(walls.map((x) => [x.side, x.id]));
  return {
    schema: 'birco-assembly-1', domain: DOMAIN, app: 'propormit', frame: 'ppm-plan-ft', units: 'ft',
    project: { id: 'sample-room-001', name: 'Sample office (fictional sample project)', sample: true },
    room: { id: mintId('room'), name: 'Office 101', W: 12, D: 14, H: 9, wall_t: 0.375, status: DEF_STATUS() },
    walls,
    openings: [
      { id: mintId('door'), kind: 'door', asset: 'door_single_3070', host: w.S, offset: 1.5, width: 3, height: 7, sill: 0, status: DEF_STATUS() },
      { id: mintId('win'), kind: 'window', asset: 'window_fixed_4040', host: w.E, offset: 5, width: 4, height: 4, sill: 3, status: DEF_STATUS() },
    ],
    items: [{ id: mintId('cab'), kind: 'cabinet', asset: 'base_cabinet_36', host: w.N, offset: 1, width: 3, depth: 2, height: 3, status: DEF_STATUS() }],
    finishes: { floor: 'lvt_oak', walls: 'paint_white', cabinet: 'laminate_white' },
  };
}

// ---------------------------------------------------------------- geometry (plan feet)
export const wallById = (r, id) => r.walls.find((w) => w.id === id);
export const wallLength = (r, side) => (side === 'S' || side === 'N' ? r.room.W : r.room.D);
// point at distance s along a wall's interior face, and the inward normal
export function along(r, side, s) {
  const { W, D } = r.room;
  return { S: { p: [s, 0], n: [0, 1], d: [1, 0] }, E: { p: [W, s], n: [-1, 0], d: [0, 1] }, N: { p: [W - s, D], n: [0, -1], d: [-1, 0] }, W: { p: [0, D - s], n: [1, 0], d: [0, -1] } }[side];
}
const rect = (a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])];
// footprint of a span [s0, s1] on a wall, from the interior face going `inw` into the room (negative = into the wall)
export function spanRect(r, side, s0, s1, inw0, inw1) {
  const a = along(r, side, s0), b = along(r, side, s1);
  return rect([a.p[0] + a.n[0] * inw0, a.p[1] + a.n[1] * inw0], [b.p[0] + b.n[0] * inw1, b.p[1] + b.n[1] * inw1]);
}
export function hostSide(r, el) { const w = wallById(r, el.host); return w ? w.side : null; }

// solids: {id, part, kind, box:[x0,y0,z0,x1,y1,z1], color}
export function solids(r) {
  const { W, D, H, wall_t: t } = r.room, out = [];
  const col = (g, k) => FINISHES[g][k][1];
  out.push({ id: r.room.id, part: 'floor', kind: 'floor', box: [0, 0, -0.33, W, D, 0], color: col('floor', r.finishes.floor) });
  for (const w of r.walls) {
    const L = wallLength(r, w.side);
    // wall runs from -t to L+t so corners close; split around openings
    const ops = r.openings.filter((o) => o.host === w.id).map((o) => [o.offset, o.offset + o.width, o.sill, o.sill + o.height]).sort((a, b) => a[0] - b[0]);
    let s = -t;
    const piece = (s0, s1, z0, z1) => { if (s1 - s0 > 1e-6 && z1 - z0 > 1e-6) { const [x0, y0, x1, y1] = spanRect(r, w.side, s0, s1, 0, -t); out.push({ id: w.id, part: 'wall', kind: 'wall', box: [x0, y0, z0, x1, y1, z1], color: col('walls', r.finishes.walls) }); } };
    for (const [a, b, z0, z1] of ops) { piece(s, a, 0, H); piece(a, b, 0, z0); piece(a, b, z1, H); s = b; }
    piece(s, L + t, 0, H);
  }
  for (const o of r.openings) {
    const side = hostSide(r, o); if (!side) continue;
    const [x0, y0, x1, y1] = spanRect(r, side, o.offset, o.offset + o.width, o.kind === 'door' ? -0.05 : -t * 0.45, o.kind === 'door' ? -0.2 : -t * 0.55);
    out.push({ id: o.id, part: o.kind, kind: o.kind, box: [x0, y0, o.sill, x1, y1, o.sill + o.height], color: o.kind === 'door' ? '#8a6a4a' : '#9cc3dc', alpha: o.kind === 'window' ? 0.45 : 1 });
  }
  for (const it of r.items) {
    const side = hostSide(r, it); if (!side) continue;
    const [x0, y0, x1, y1] = spanRect(r, side, it.offset, it.offset + it.width, 0, it.depth);
    out.push({ id: it.id, part: 'cabinet', kind: 'cabinet', box: [x0, y0, 0, x1, y1, it.height - 0.125], color: col('cabinet', r.finishes.cabinet) });
    out.push({ id: it.id, part: 'counter', kind: 'cabinet', box: [x0, y0, it.height - 0.125, x1, y1, it.height], color: '#d9d6cf' });
  }
  return out;
}
export function doorSwing(r, o) { const side = hostSide(r, o); return spanRect(r, side, o.offset, o.offset + o.width, 0, o.width); }
export function footprint(r, it) { return spanRect(r, hostSide(r, it), it.offset, it.offset + it.width, 0, it.depth); }
const overlap = (a, b) => a[0] < b[2] - 1e-6 && b[0] < a[2] - 1e-6 && a[1] < b[3] - 1e-6 && b[1] < a[3] - 1e-6;

// ---------------------------------------------------------------- rules (architecture only; vehicle rules never apply here)
export const RULES = [
  { id: 'A-R001', text: 'Every opening and wall-hosted item sits on an existing wall of this room' },
  { id: 'A-R002', text: 'Openings stay inside their wall, 4 in clear of each end' },
  { id: 'A-R003', text: 'Openings on one wall do not overlap' },
  { id: 'A-R004', text: 'A cabinet stays inside its wall and out of every door swing' },
  { id: 'A-R005', text: 'A cabinet under a window sits below the sill' },
  { id: 'A-R006', text: 'Room size within the prototype range (6-40 ft plan, 7.5-14 ft height)' },
  { id: 'A-R007', text: 'No construction-ready, engineering-approved or approved status without a human record' },
];
export function validate(r) {
  const res = (id, ok, msg, ids = []) => ({ rule: id, ok, msg, ids });
  const out = [], ids = new Set(r.walls.map((w) => w.id));
  const hosted = [...r.openings, ...r.items], orphan = hosted.filter((h) => !ids.has(h.host));
  out.push(res('A-R001', !orphan.length, orphan.length ? `${orphan.length} element(s) without a host wall` : 'all hosted', orphan.map((o) => o.id)));
  const outW = r.openings.filter((o) => { const L = wallLength(r, hostSide(r, o)); return o.offset < END_CLEAR_FT - 1e-6 || o.offset + o.width > L - END_CLEAR_FT + 1e-6; });
  out.push(res('A-R002', !outW.length, outW.length ? 'opening past a wall end: ' + outW.map((o) => o.kind).join(', ') : 'all openings inside their walls', outW.map((o) => o.id)));
  const clash = [];
  for (const a of r.openings) for (const b of r.openings) if (a.id < b.id && a.host === b.host && a.offset < b.offset + b.width && b.offset < a.offset + a.width) clash.push(a.id, b.id);
  out.push(res('A-R003', !clash.length, clash.length ? 'overlapping openings' : 'no overlaps', clash));
  const bad4 = [], bad5 = [];
  for (const it of r.items) {
    const L = wallLength(r, hostSide(r, it)), fp = footprint(r, it);
    if (it.offset < -1e-6 || it.offset + it.width > L + 1e-6) bad4.push(it.id);
    for (const d of r.openings.filter((o) => o.kind === 'door')) if (overlap(fp, doorSwing(r, d))) bad4.push(it.id);
    for (const w of r.openings.filter((o) => o.kind === 'window' && o.host === it.host)) if (it.offset < w.offset + w.width && w.offset < it.offset + it.width && w.sill < it.height) bad5.push(it.id);
  }
  out.push(res('A-R004', !bad4.length, bad4.length ? 'cabinet past a wall end or inside a door swing' : 'clear of door swings', [...new Set(bad4)]));
  out.push(res('A-R005', !bad5.length, bad5.length ? 'cabinet taller than the window sill above it' : 'ok', bad5));
  const { W, D, H } = r.room, okDim = W >= 6 && W <= 40 && D >= 6 && D <= 40 && H >= 7.5 && H <= 14;
  out.push(res('A-R006', okDim, okDim ? `${W} x ${D} x ${H} ft` : `out of range: ${W} x ${D} x ${H} ft`));
  const st = [r.room, ...r.walls, ...r.openings, ...r.items], sbad = [];
  for (const e of st) { if (checkStatus(e.status).length) sbad.push(e.id); for (const [k, vals] of Object.entries(FORBIDDEN_WITHOUT_HUMAN)) if (vals.includes(e.status[k]) && !e.status.human_record) sbad.push(e.id); }
  out.push(res('A-R007', !sbad.length, sbad.length ? 'status claims without a human record' : 'all conceptual / proposed / assumed', sbad));
  return out;
}

// ---------------------------------------------------------------- edits (pure: return a new record, never mutate)
const clone = (r) => JSON.parse(JSON.stringify(r));
export function setRoom(r, patch) { const n = clone(r); for (const k of ['W', 'D', 'H']) if (patch[k] != null) n.room[k] = Math.round(+patch[k] * 192) / 192; return n; }
export function snap(v, step = SNAP_FT) { return Math.round(v / step) * step; }
// Move a wall-hosted element. The user's drag is limited to its wall (that is input, not a silent correction);
// rule A-R004 still reports a door-swing conflict instead of pushing the cabinet anywhere.
export function moveHosted(r, id, { host, offset }) {
  const n = clone(r), el = [...n.openings, ...n.items].find((e) => e.id === id);
  if (!el) throw new Error('no element ' + id);
  if (host) { if (!wallById(n, host)) throw new Error('no wall ' + host); el.host = host; }
  if (offset != null) { const L = wallLength(n, hostSide(n, el)); el.offset = Math.max(0, Math.min(L - el.width, snap(+offset))); }
  return n;
}
export function setFinish(r, group, key) { if (!FINISHES[group] || !FINISHES[group][key]) throw new Error('unknown finish'); const n = clone(r); n.finishes[group] = key; return n; }

// ---------------------------------------------------------------- canonical records + hashes (placement of the room in a site is not part of either)
export function geometryCanon(r) {
  const g = (v) => q(v, Q_FT);
  return canonical({ room: { id: r.room.id, W: g(r.room.W), D: g(r.room.D), H: g(r.room.H), t: g(r.room.wall_t) },
    walls: r.walls.map((w) => [w.id, w.side]),
    openings: r.openings.map((o) => [o.id, o.kind, o.asset, o.host, g(o.offset), g(o.width), g(o.height), g(o.sill)]),
    items: r.items.map((i) => [i.id, i.kind, i.asset, i.host, g(i.offset), g(i.width), g(i.depth), g(i.height)]) });
}
export const materialCanon = (r) => canonical({ finishes: r.finishes });
export async function hashes(r) { return { geometry: await sha256(geometryCanon(r)), material: await sha256(materialCanon(r)) }; }

// ---------------------------------------------------------------- measurements shown in the UI and kept as evidence
export function measure(r) {
  const { W, D, H } = r.room, out = { interior_W_ft: W, interior_D_ft: D, height_ft: H, area_sf: Math.round(W * D * 100) / 100, items: {} };
  for (const it of r.items) {
    const fp = footprint(r, it); let clear = Infinity;
    for (const d of r.openings.filter((o) => o.kind === 'door')) { const s = doorSwing(r, d); const dx = Math.max(0, s[0] - fp[2], fp[0] - s[2]), dy = Math.max(0, s[1] - fp[3], fp[1] - s[3]); clear = Math.min(clear, Math.hypot(dx, dy)); }
    out.items[it.id] = { wall: hostSide(r, it), offset_ft: it.offset, clear_to_door_swing_ft: Number.isFinite(clear) ? Math.round(clear * 1000) / 1000 : null };
  }
  return out;
}
// identity + dimension snapshot used by the save / reopen acceptance check
export function identity(r) {
  return { ids: [r.room.id, ...r.walls.map((w) => w.id), ...r.openings.map((o) => o.id), ...r.items.map((i) => i.id)],
    dims: { room: [r.room.W, r.room.D, r.room.H, r.room.wall_t], openings: r.openings.map((o) => [o.id, o.host, o.offset, o.width, o.height, o.sill]), items: r.items.map((i) => [i.id, i.host, i.offset, i.width, i.depth, i.height]) },
    finishes: r.finishes };
}

// ---------------------------------------------------------------- exchange record for ProPorMit (proposed contract v0.1; see docs/PROPORMIT_INTEGRATION.md)
export function toPPMExchange(r) {
  const space = { name: r.room.name.toUpperCase(), x0: 0, y0: 0, x1: r.room.W, y1: r.room.D, mf_id: r.room.id };
  return { schema: 'birco-ppm-exchange-0.1', units: 'ft', frame: 'ppm-plan-ft', source: 'ModelForge (prototype)', sample: true,
    disclaimer: 'Conceptual design intent. Not engineered, not construction-ready, not permit-ready.',
    floorplan_fragment: { units: 'ft', levels: { L1: { ff_ft: 0, spaces: [space] } } },
    components: [...r.walls.map((w) => ({ mf_id: w.id, ifc: 'IfcWall', side: w.side, status: w.status })),
      ...r.openings.map((o) => ({ mf_id: o.id, ifc: LIBRARY[o.asset].ifc, asset: o.asset, host: o.host, offset_ft: o.offset, width_ft: o.width, height_ft: o.height, sill_ft: o.sill, status: o.status })),
      ...r.items.map((i) => ({ mf_id: i.id, ifc: LIBRARY[i.asset].ifc, asset: i.asset, host: i.host, offset_ft: i.offset, size_ft: [i.width, i.depth, i.height], status: i.status }))],
    finishes: r.finishes };
}
