// Phone scan import (Edgar 2026-12-06 "Ok build it"): a lidar/photo scan from Polycam, Scaniverse, Apple Object Capture or
// any app that exports GLB, OBJ, PLY or USDZ is turned into a GLB in the browser (/scan/), stood upright, put on the floor
// and kept at its true size, then stored as an ordinary upload so the Workbench, Rig it, looks and Move to… all work on it.
// The scan is the shape and size authority for the model built on top of it; spec numbers do not override it.
// This module only checks the scan record the page sends with the GLB (X-Scan header), so nothing odd lands in the meta file.

export const SCAN_FORMATS = ['glb', 'gltf', 'obj', 'ply', 'usdz', 'zip'];
export const LICENCES = {
  own: 'Owner\'s own scan (BIRCO owns it)',
  permission: 'Someone else\'s scan, used with their permission',
  cc0: 'Public domain (CC0)',
  'cc-by': 'Creative Commons Attribution (credit the author)',
  other: 'Other licence (see the note)',
};
const UNITS = ['m', 'cm', 'mm', 'in', 'ft'];
const UPS = ['y', 'z', '-z', 'x', '-x', '-y'];

const str = (v, n = 200) => (typeof v === 'string' ? v : v == null ? '' : String(v)).replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n);
const num = (v, lo, hi) => { const n = Number(v); return Number.isFinite(n) && n >= lo && n <= hi ? Math.round(n * 10000) / 10000 : null; };
const int = (v, hi = 1e9) => { const n = Number(v); return Number.isInteger(n) && n >= 0 && n <= hi ? n : null; };
const name = v => (/^[0-9TZ-]+_[A-Za-z0-9._-]+$/.test(v || '') ? String(v).slice(0, 160) : null);

// Returns a clean record or null when the header is missing or not a scan record.
export function cleanScanRecord(raw) {
  let r = raw;
  if (typeof raw === 'string') { if (!raw) return null; try { r = JSON.parse(raw); } catch { return null; } }
  if (!r || typeof r !== 'object' || Array.isArray(r)) return null;
  const format = str(r.format, 8).toLowerCase();
  if (!SCAN_FORMATS.includes(format)) return null;
  const dims = r.dims_m && typeof r.dims_m === 'object' ? { x: num(r.dims_m.x, 0, 10000), y: num(r.dims_m.y, 0, 10000), z: num(r.dims_m.z, 0, 10000) } : null;
  const licence = Object.hasOwn(LICENCES, r.licence) ? r.licence : 'own';
  return {
    kind: 'scan',
    authority: 'shape-and-size',   // the scan sets the shape and true size; clean parts are fitted on top of it
    format,
    source_app: str(r.source_app, 80) || 'unknown',
    original_name: str(r.original_name, 160),
    original_uploads: Array.isArray(r.original_uploads) ? r.original_uploads.map(name).filter(Boolean).slice(0, 40) : [],
    original_sha256: /^[0-9a-f]{64}$/.test(r.original_sha256 || '') ? r.original_sha256 : null,
    units: UNITS.includes(r.units) ? r.units : 'm',
    units_auto: !!r.units_auto,
    scale: num(r.scale, 1e-6, 1e6) ?? 1,
    up: UPS.includes(r.up) ? r.up : 'y',
    turn_deg: [0, 90, 180, 270].includes(Number(r.turn_deg)) ? Number(r.turn_deg) : 0,
    dims_m: dims && dims.x != null && dims.y != null && dims.z != null ? dims : null,   // x = width, y = height, z = length, after standing it up
    triangles: int(r.triangles), points: int(r.points), vertices: int(r.vertices),
    triangles_in_file: int(r.triangles_in_file), simplified: !!r.simplified,
    textured: !!r.textured, vertex_colours: !!r.vertex_colours, point_cloud: !!r.point_cloud,
    licence, licence_text: LICENCES[licence], licence_note: str(r.licence_note, 400),
    scanned_by: str(r.scanned_by, 80), subject: str(r.subject, 160),
    people: !!r.people,   // a scan of a person stays private (never in the repo or the game without Edgar)
    imported: new Date().toISOString(),
  };
}

// A short line for the Models page and the upload note.
export function scanSummary(s) {
  if (!s) return '';
  const d = s.dims_m ? `${s.dims_m.z} m long, ${s.dims_m.x} m wide, ${s.dims_m.y} m tall (from the scan)` : 'size from the scan';
  const what = s.point_cloud ? `${(s.points || 0).toLocaleString('en-US')} points` : `${(s.triangles || 0).toLocaleString('en-US')} triangles`;
  return `Phone scan (${s.format.toUpperCase()}${s.source_app !== 'unknown' ? ', ' + s.source_app : ''}): ${d}, ${what}. Licence: ${s.licence_text}.`;
}
