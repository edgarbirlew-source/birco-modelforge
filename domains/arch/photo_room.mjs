// Photo -> room record v2 (ProPorMit Design prototype). Converts the JSON of tools/arch/photo_to_room.py into an
// editable room record (domains/arch/room.mjs). Nothing here is measured or verified: the room box and openings are
// ESTIMATED FROM A PHOTO, the metric scale rests on an ASSUMED door height, and the wall build-up is ASSUMED (an
// interior photo cannot show wall thickness). Every value says so in its provenance, and every element's status says
// it was reconstructed from a photo.
import { mintId } from '../../core/mf-core.mjs';
import { SIDES, WALL_TYPES, RECORD_VERSION, DOMAIN, LIBRARY, validate } from './room.mjs';

export const PHOTO_SCHEMA = 'birco-photo-room-0.1';
export const RECON_NOTE = 'Reconstructed from photo (single-view metrology, ModelForge prototype). Not measured, not verified.';
const BASES = ['assumed', 'estimated_from_photo'];
const snap16 = (v) => Math.round(v * 192) / 192;
// status axes stay inside core STATUS_AXES (basis 'assumed'); the photo origin is recorded alongside them
const photoStatus = () => ({ phase: 'existing', basis: 'assumed', maturity: 'conceptual', discipline: 'architectural', intent: 'design_intent',
  approval: 'unapproved', source: 'reconstructed_from_photo', note: RECON_NOTE });
const prov = (q, extra = {}) => {
  if (!q || !Number.isFinite(q.in)) throw new Error('photo result is missing a value');
  if (!BASES.includes(q.basis)) throw new Error('unexpected basis ' + q.basis);
  return { basis: q.basis, err_in: q.err_in, confidence: q.confidence, ...(q.note ? { note: q.note } : {}), ...extra };
};
const ft = (q) => snap16(q.in / 12);

export function roomFromPhotoResult(json, opts = {}) {
  if (!json || json.schema !== PHOTO_SCHEMA) throw new Error('not a ' + PHOTO_SCHEMA + ' result');
  if (json.units !== 'ft' || json.offset_ref !== 'plan-origin') throw new Error('photo result must be in feet with plan-origin offsets');
  for (const k of ['W', 'D', 'H']) if (!json[k]) throw new Error(`room ${k} was not recovered from the photo(s); take a photo that shows both ends of that wall`);
  const walls = SIDES.map((side) => ({ id: mintId('wall'), side, type: 'P1', status: photoStatus(), provenance: { position: side === 'N' ? prov(json.D) : side === 'E' ? prov(json.W) : { basis: 'assumed', note: 'carries the plan origin' }, type: { basis: 'assumed', note: 'wall build-up not visible in an interior photo' } } }));
  const w = Object.fromEntries(walls.map((x) => [x.side, x.id]));
  const openings = (json.openings || []).map((o) => {
    const asset = o.kind === 'door' ? 'door_single_3070' : 'window_fixed_4040';
    const el = { id: mintId(o.kind === 'door' ? 'door' : 'win'), kind: o.kind, asset, host: w[o.wall], offset: ft(o.offset), width: ft(o.width), height: ft(o.height), sill: ft(o.sill),
      size_source: 'estimated from photo', status: photoStatus(), photo: o.source,
      provenance: { offset: prov(o.offset), width: prov(o.width), height: prov(o.height), sill: prov(o.sill), asset: { basis: 'assumed', note: `generic ${LIBRARY[asset].name}, product not identified` } } };
    if (o.kind === 'door') { el.hinge = 'start'; el.provenance.hinge = { basis: 'assumed', note: 'hinge side and swing not detected' }; }
    return el;
  });
  const sb = json.scale_basis || {};
  const r = {
    schema: 'birco-assembly-1', record_version: RECORD_VERSION, offset_ref: 'plan-origin', domain: DOMAIN, app: 'propormit', frame: 'ppm-plan-ft', units: 'ft',
    project: { id: opts.projectId || 'photo-room', name: opts.name || 'Room reconstructed from photo (prototype)', sample: !!opts.synthetic, source: 'photo',
      photos: (json.views || []).map((v) => ({ file: v.file, corner: v.corner })), synthetic_input: !!opts.synthetic,
      scale_basis: { reference: sb.reference, value: sb.value, basis: 'assumed', confidence: sb.confidence, note: sb.note,
        cross_check_8ft_ceiling: sb.cross_check_8ft_ceiling ? { W_ft: sb.cross_check_8ft_ceiling.W_ft, D_ft: sb.cross_check_8ft_ceiling.D_ft, ratio_to_door_basis: sb.cross_check_8ft_ceiling.ratio_to_door_basis } : null } },
    room: { id: mintId('room'), name: opts.roomName || 'Room from photo', W: ft(json.W), D: ft(json.D), H: ft(json.H), wall_t: WALL_TYPES.P1.t_ft, plan_origin: [0, 0], status: photoStatus(),
      provenance: { W: prov(json.W), D: prov(json.D), H: prov(json.H), wall_t: { basis: 'assumed', note: 'P1 partition assumed; not visible in an interior photo' }, plan_origin: { basis: 'assumed', note: 'room placed at the plan origin; site position unknown' } } },
    walls, openings, items: [],
    finishes: { floor: 'lvt_oak', walls: 'paint_white', cabinet: 'laminate_white', counter: 'quartz_white' },
    finishes_basis: { basis: 'assumed', note: 'finishes not identified from the photo; library defaults' },
  };
  const v = validate(r);
  r.import_check = { ok: v.every((x) => x.ok), failed: v.filter((x) => !x.ok).map((x) => ({ rule: x.rule, msg: x.msg })) };
  return r;
}

// every recorded value carries basis 'assumed' or 'estimated_from_photo'
export function provenanceBases(r) {
  const out = [];
  const walk = (p) => { for (const v of Object.values(p || {})) out.push(v.basis); };
  for (const e of [r.room, ...r.walls, ...r.openings]) walk(e.provenance);
  return out;
}
