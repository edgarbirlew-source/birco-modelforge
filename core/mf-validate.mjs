// D1 contract v1 validation (INTEGRATION-CONTRACTS-MODELFORGE-v1 §1, §2, §4). Pure functions, no DOM.
import { FRAMES } from './mf-core.mjs';
export const UNITS_TO_M = { m: 1, mm: 0.001, ft: 0.3048, in: 0.0254 };
// Contract v1.1 §1: default authored-part tolerance (mm) when a record omits tolerance_mm. Proposed defaults, pending D6/owner review.
export const DEFAULT_TOLERANCE_MM = { default: 0.1, vehicle: 0.5, architectural: 1.0, game: 1.0 };
export const toleranceMm = (r) => (r && Number.isFinite(r.tolerance_mm) && r.tolerance_mm > 0) ? r.tolerance_mm : DEFAULT_TOLERANCE_MM.default;
export const toMeters = (v, units) => { if (!(units in UNITS_TO_M)) throw new Error('unknown units: ' + units); return v * UNITS_TO_M[units]; };
export const fromMeters = (m, units) => { if (!(units in UNITS_TO_M)) throw new Error('unknown units: ' + units); return m / UNITS_TO_M[units]; };
function finiteAll(v, path, out) {
  if (typeof v === 'number') { if (!Number.isFinite(v)) out.push(`${path}: not finite`); }
  else if (Array.isArray(v)) v.forEach((x, i) => finiteAll(x, `${path}[${i}]`, out));
  else if (v && typeof v === 'object') for (const k of Object.keys(v)) finiteAll(v[k], `${path}.${k}`, out);
}
// Returns a list of problems; empty list = record accepted.
export function validateGeometryRecord(r) {
  const p = [];
  if (!r || typeof r !== 'object') return ['record missing'];
  if (r.schema !== 'birco-geom-1') p.push('schema must be birco-geom-1');
  if (!r.mf_id) p.push('mf_id missing');
  if (!r.units) p.push('units missing'); else if (!(r.units in UNITS_TO_M)) p.push('units unknown: ' + r.units);
  if (!r.frame) p.push('frame missing'); else if (!(r.frame in FRAMES)) p.push('frame unknown: ' + r.frame);
  finiteAll(r, 'record', p);
  return p;
}
