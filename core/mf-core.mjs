// ModelForge Core (shared by every ModelForge consumer: Studio, the ProPorMit Design prototype, later the game exporter).
// No three.js and no DOM here: identity, units/frames, canonical hashing, append-only versions and approvals.
// Domain modules (studio/fender_cage.mjs for vehicles, domains/arch/room.mjs for architecture) build on it and keep
// their own rules: architecture never inherits vehicle assumptions and vice versa.

export const CORE_VERSION = '0.1.0';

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

// ---------------------------------------------------------------- identity
// IDs are minted once and stored in the record. They never depend on build order, position or name, so a resize,
// a move or adding another element cannot renumber anything (fixes the sequential-IFC-id gap seen in ProPorMit).
export function mintId(prefix = 'cmp') {
  const r = (globalThis.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now();
  return `${prefix}_${r.replace(/-/g, '').slice(0, 16)}`;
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
    const v = { schema: 'birco-version-1', asset: this.assetId, seq, g: gN, m: mN, label: `g${gN}.m${mN}`, at: new Date().toISOString(),
      author, note: note || '', restored_from: restoredFrom, hashes, record: JSON.parse(JSON.stringify(record)) };
    await this.b.add('versions', v);
    return v;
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
