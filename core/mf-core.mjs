// ModelForge Core (shared by every ModelForge consumer: Studio, the ProPorMit Design prototype, later the game exporter).
// No three.js and no DOM here: identity, units/frames, canonical hashing, append-only versions and approvals.
// Domain modules (studio/fender_cage.mjs for vehicles, domains/arch/room.mjs for architecture) build on it and keep
// their own rules: architecture never inherits vehicle assumptions and vice versa.

export const CORE_VERSION = '0.2.0';

// ---------------------------------------------------------------- units + frames
export const FT = 0.3048;
export const FRAMES = {
  // ModelForge master frame and glTF: metres, Y up, right-handed.
  'mf-m-yup': { units: 'm', up: 'Y', note: 'ModelForge master + glTF 2.0' },
  // ProPorMit plan frame (engine/model3d.py): feet, x along the road frontage, y from the road face to the rear, Z up.
  'ppm-plan-ft': { units: 'ft', up: 'Z', note: 'ProPorMit IQ floorplan.json / model3d.py' },
  // Racing game GLB contract (docs/INTEGRATION_CONTRACT.md): metres, Y up, nose -Z.
  'game-m-yup': { units: 'm', up: 'Y', note: 'car-game GLB contract' },
};
// ProPorMit plan (ft, Z up, y toward the rear) -> ModelForge (m, Y up). Plan +y (rear) maps to -Z so the road face is +Z.
export const planToMF = ([x, y, z]) => [x * FT, z * FT, -y * FT];
export const mfToPlan = ([X, Y, Z]) => [X / FT, -Z / FT, Y / FT];

// Feet-inches text <-> decimal feet. Accepts 12 | 12.5 | 12' | 12'-6" | 12' 6 1/2" | 150" | 12 6 (ft in).
export function parseFtIn(text) {
  const t = String(text).trim().replace(/[’′]/g, "'").replace(/[”″]/g, '"');
  if (!t) return NaN;
  const frac = (x) => { x = x.trim(); if (!x) return 0; const m = x.match(/^(\d+)\s*\/\s*(\d+)$/); if (m) return +m[1] / +m[2]; const parts = x.split(/[\s-]+/).filter(Boolean); if (parts.length === 2 && /\//.test(parts[1])) return +parts[0] + frac(parts[1]); return /^[\d.]+$/.test(x) ? +x : NaN; };
  let m = t.match(/^([\d.]+)\s*'\s*-?\s*(.*?)\s*"?$/);
  if (m) return +m[1] + frac(m[2]) / 12;
  m = t.match(/^(.*?)\s*"$/);
  if (m) return frac(m[1]) / 12;
  m = t.match(/^(\d+)\s+(\d+(?:\s+\d+\/\d+)?)$/);
  if (m) return +m[1] + frac(m[2]) / 12;
  return /^[\d.]+$/.test(t) ? +t : NaN;
}
export function fmtFtIn(ft, denom = 16) {
  if (!Number.isFinite(ft)) return '';
  const neg = ft < 0, n = Math.round(Math.abs(ft) * 12 * denom); let f = Math.floor(n / (12 * denom)), rem = n - f * 12 * denom;
  const inch = Math.floor(rem / denom); let num = rem - inch * denom, den = denom;
  while (num && num % 2 === 0) { num /= 2; den /= 2; }
  return `${neg ? '-' : ''}${f}'-${inch}${num ? ` ${num}/${den}` : ''}"`;
}

// ---------------------------------------------------------------- identity
// IDs are minted once and stored in the record. They never depend on build order, position or name, so a resize,
// a move or adding another element cannot renumber anything (fixes the sequential-IFC-id gap seen in ProPorMit).
export function mintId(prefix = 'cmp') {
  const r = (globalThis.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now();
  return `${prefix}_${r.replace(/-/g, '').slice(0, 16)}`;
}

// IFC GlobalId derived from a ModelForge id (22 chars, IFC base64). Same mf_id -> same GlobalId on every export, so
// adding, removing or reordering elements never changes another element's GlobalId (contract C.3 "IDs").
const IFC64 = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$';
export async function ifcGuid(mfId) {
  const b = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('birco-ifc:' + mfId))).slice(0, 16);
  let n = 0n; for (const x of b) n = (n << 8n) | BigInt(x);
  const out = [IFC64[Number(n >> 126n)]];
  for (let i = 20; i >= 0; i--) out.push(IFC64[Number((n >> BigInt(i * 6)) & 63n)]);
  return out.join('');
}

// ---------------------------------------------------------------- canonical JSON + hashes
export const q = (v, step) => Math.round(v / step) * step;
export function canonical(v) {
  if (Array.isArray(v)) return '[' + v.map(canonical).join(',') + ']';
  if (v && typeof v === 'object') return '{' + Object.keys(v).sort().filter((k) => v[k] !== undefined).map((k) => JSON.stringify(k) + ':' + canonical(v[k])).join(',') + '}';
  if (typeof v === 'number') return Number.isFinite(v) ? String(Math.round(v * 1e6) / 1e6) : 'null';
  return JSON.stringify(v);
}
export async function sha256(str) {
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(str));
  return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, '0')).join('');
}

// ---------------------------------------------------------------- status vocabulary (ProPorMit distinctions, V3 §C)
export const STATUS_AXES = {
  phase: ['existing', 'proposed', 'demolish'],
  basis: ['assumed', 'measured', 'verified'],
  maturity: ['conceptual', 'design_development', 'construction_ready'],
  discipline: ['architectural', 'structural', 'mep', 'civil', 'site'],
  intent: ['design_intent', 'engineering_approved'],
  approval: ['unapproved', 'approved', 'rejected'],
};
// Claims this prototype may never make on its own (no AI agent approves a master; nothing here is permit-ready).
export const FORBIDDEN_WITHOUT_HUMAN = { maturity: ['construction_ready'], intent: ['engineering_approved'], approval: ['approved'] };
export function checkStatus(s) {
  const bad = [];
  for (const [axis, vals] of Object.entries(STATUS_AXES)) if (!vals.includes(s[axis])) bad.push(`${axis}=${s[axis]} not in ${vals.join('|')}`);
  return bad;
}

// ---------------------------------------------------------------- append-only version store
// backend: { list(kind) -> Promise<array>, add(kind, rec) -> Promise<void> }   (db capability, localStorage or memory)
export function memoryBackend(seed = {}) {
  const S = JSON.parse(JSON.stringify(seed));
  return { list: async (k) => (S[k] || []).slice(), add: async (k, r) => { (S[k] = S[k] || []).push(JSON.parse(JSON.stringify(r))); }, dump: () => JSON.parse(JSON.stringify(S)) };
}

export class VersionStore {
  constructor(backend, assetId) { this.b = backend; this.assetId = assetId; }
  async versions() { return (await this.b.list('versions')).filter((v) => v.asset === this.assetId).sort((a, b) => a.seq - b.seq); }
  async approvals() { return (await this.b.list('approvals')).filter((v) => v.asset === this.assetId); }
  async latest() { const v = await this.versions(); return v[v.length - 1] || null; }
  // record: domain record; hashes: {geometry, material}; note: why. Never edits an existing version.
  async commit(record, hashes, note, author = 'prototype-user', restoredFrom = null) {
    const vs = await this.versions(), prev = vs[vs.length - 1];
    const seq = (prev ? prev.seq : 0) + 1;
    // g counts geometry changes, m counts material changes within one geometry (labels only; seq is the real order).
    // A geometry (or geometry + material) seen before keeps its old label, so a restore reads as the version it restores.
    const sameG = vs.find((x) => x.hashes.geometry === hashes.geometry);
    const gN = sameG ? sameG.g : (vs.length ? Math.max(...vs.map((x) => x.g)) + 1 : 1);
    const sameM = vs.find((x) => x.g === gN && x.hashes.material === hashes.material);
    const inG = vs.filter((x) => x.g === gN);
    const mN = sameM ? sameM.m : (inG.length ? Math.max(...inG.map((x) => x.m)) + 1 : 1);
    const rec = JSON.parse(JSON.stringify(record)), record_hash = await sha256(canonical(rec));
    const chain = await sha256([prev ? (prev.chain || 'legacy:' + prev.seq) : 'genesis', seq, record_hash, hashes.geometry, hashes.material].join('|'));
    const v = { schema: 'birco-version-1', asset: this.assetId, seq, parent_seq: prev ? prev.seq : null, g: gN, m: mN, label: `g${gN}.m${mN}`, at: new Date().toISOString(),
      author, note: note || '', restored_from: restoredFrom, hashes, record_hash, chain, record: rec };
    await this.b.add('versions', v);
    return v;
  }
  // Integrity: every version's record hash and its chain link to the previous version are recomputed. A version edited,
  // removed or reordered after it was written breaks the chain from that point on. Versions written before chaining
  // (core 0.1) are reported as legacy, not as failures.
  async verify(recomputeHashes) {
    const vs = await this.versions(), problems = [], legacy = [];
    let prev = null;
    for (const v of vs) {
      if (!v.chain) { legacy.push(v.seq); prev = v; continue; }
      if (v.seq !== (prev ? prev.seq + 1 : 1)) problems.push(`seq ${v.seq}: gap or reorder after ${prev ? prev.seq : 'start'}`);
      const rh = await sha256(canonical(v.record));
      if (rh !== v.record_hash) problems.push(`seq ${v.seq}: record changed after it was saved`);
      const ch = await sha256([prev ? (prev.chain || 'legacy:' + prev.seq) : 'genesis', v.seq, v.record_hash, v.hashes.geometry, v.hashes.material].join('|'));
      if (ch !== v.chain) problems.push(`seq ${v.seq}: chain link broken`);
      if (recomputeHashes) { const h = await recomputeHashes(v.record); if (h.geometry !== v.hashes.geometry || h.material !== v.hashes.material) problems.push(`seq ${v.seq}: stored hashes do not match the record`); }
      prev = v;
    }
    return { ok: !problems.length, versions: vs.length, legacy, problems };
  }
  async restore(seq, author) {
    const v = (await this.versions()).find((x) => x.seq === seq);
    if (!v) throw new Error('no version ' + seq);
    return this.commit(v.record, v.hashes, `restore of ${v.label} (seq ${seq})`, author, seq);
  }
  // Approvals bind to a hash. Only a human owner may record one; the caller passes who decided and how that was verified.
  async decide({ stage, hash, decision, by, reason, verifiedHuman }) {
    if (decision === 'approved' && !verifiedHuman) throw new Error('approval refused: only the verified human owner can approve (no AI agent approves a master)');
    if (decision === 'rejected' && !reason) throw new Error('a rejection needs a reason');
    const a = { schema: 'birco-approval-1', asset: this.assetId, stage, hash, decision, by, reason: reason || '', at: new Date().toISOString() };
    await this.b.add('approvals', a);
    return a;
  }
  async approvedHash(stage) { const a = (await this.approvals()).filter((x) => x.stage === stage); const l = a[a.length - 1]; return l && l.decision === 'approved' ? l.hash : null; }
}
