// Scene kits made from app builds (2026-11-29, Edgar's PDF 19 brief: "Group related models into scene kits (multiple
// individually selectable assets per file, realistic textures, working per-asset Approve/Deny in Models)").
// A kit lists finished builds (the Uploads screen / app-builds workflow builds kept on the volume). The Models page shows
// it like the other scene kits (model-candidates.mjs): one packed file (candidate-kit-pack.mjs, input bytes unchanged),
// an "Asset in kit" picker and Approve / Deny for each asset. A member's decision is the build's own Approve / Deny
// (job.decision, bound to the exact model.glb hash), so the build card and the kit always agree.
// Joining a kit also files every member build in the kit's folder (job.folder), e.g.
// "PDF 19 Architectural Specialty Interiors/Dental Operatory".
// Kits are made by the app-builds workflow input `kit` (POST /api/inbox/builds/kit) or by the signed-in owner
// (POST /api/model-candidates/build-kit). The list is kept on the Railway volume beside the builds.
import { approvable } from './review-gate.mjs';
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir, rename, stat } from 'node:fs/promises';
import { join } from 'node:path';
import { GEN_DIR, ID, readJob, saveJob, publicReview } from './gen.mjs';
import { folderOf } from './builds.mjs';

const DIR = () => process.env.MF_BUILD_KITS_DIR || '/data/build-kits';
const FILE = () => join(DIR(), 'kits.json');
const KIT_ID = /^[a-z0-9][a-z0-9_-]{0,79}$/;
const MAX_MEMBERS = 24;
const now = () => new Date().toISOString();
// same revision formula as model-candidates.mjs, so a revision names one exact file set
const digest = (id, version, files) => createHash('sha256')
  .update(JSON.stringify([id, version, [...files].sort(([a], [b]) => a.localeCompare(b))])).digest('hex');
const sha256 = b => createHash('sha256').update(b).digest('hex');
export const memberId = jobId => 'b-' + String(jobId).toLowerCase();
export const kitIdOf = title => 'bk-' + String(title || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 70);
const clean = (s, n) => String(s ?? '').replace(/[\u0000-\u001f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);

async function readKits() {
  try { const d = JSON.parse(await readFile(FILE(), 'utf8')); return Array.isArray(d.kits) ? d.kits : []; }
  catch { return []; }
}
async function writeKits(kits) {
  await mkdir(DIR(), { recursive: true });
  const tmp = FILE() + '.part'; await writeFile(tmp, JSON.stringify({ kits }, null, 1)); await rename(tmp, FILE());
}
let queue = Promise.resolve(); // one change at a time
const locked = fn => { const p = queue.then(fn, fn); queue = p.catch(() => {}); return p; };

// A finished build usable in a kit: a static model.glb with a known hash (rigged copies stay on their own card).
async function memberOf(jobId) {
  if (!ID.test(jobId)) return { error: 'not a build id: ' + jobId };
  let job; try { job = await readJob(jobId); } catch { return { error: 'no such build: ' + jobId }; }
  if (job.route !== 'gpu' || job.status !== 'succeeded' || !job.model) return { error: `build ${jobId} is not finished (${job.status || 'unknown'})` };
  if (job.type === 'material') return { error: `build ${jobId} is a material, not a model` };
  const file = join(GEN_DIR, jobId, 'model.glb');
  try { await stat(file); } catch { return { error: `build ${jobId} has no model file` }; }
  let hash = job.sha256;
  if (!/^[0-9a-f]{64}$/.test(hash || '')) { hash = sha256(await readFile(file)); job.sha256 = hash; await saveJob(job); }
  return { job, file, hash };
}

function candidateOf(kit, m) {
  const { job, file, hash } = m, id = memberId(job.id), version = 'v' + (job.attempt || 1);
  const revision = digest(id, version, [['lod0', hash]]);
  const d = job.decision && job.decision.sha256 === hash && !job.rigged?.sha256 ? job.decision : null;
  return {
    id, version, revision, title: job.name || 'Build', category: kit.category, folder: kit.folder, build: job.id,
    summary: clean(job.summary || job.instruction, 300) || undefined, faces: job.faces || null,
    thumb: job.images?.[0] || undefined,
    levels: [{ id: 'lod0', sha256: hash, file, glb: '/api/model-candidates/file?' + new URLSearchParams({ id, revision, lod: 'lod0' }) }],
    decision: d ? { decision: d.decision, id, version, at: d.at } : null,
    review: (job.review && job.review.sha256 === hash) ? publicReview(job.review) : null,
  };
}

/* Kits and their member assets, read fresh on every request (builds finish and decisions change while the app runs). */
export async function buildKitCatalog() {
  const kits = [], candidates = [];
  for (const kit of await readKits()) {
    const members = [];
    for (const jobId of kit.members || []) { const m = await memberOf(jobId); if (!m.error) members.push(candidateOf(kit, m)); }
    if (members.length < 2) continue;
    candidates.push(...members);
    kits.push({ id: kit.id, title: kit.title, category: kit.category, folder: kit.folder, memberIds: members.map(m => m.id),
      spacing: kit.spacing || 2.5, fromBuilds: true });
  }
  return { kits, candidates };
}

/* Make (or update, by id) a kit from finished builds, and file each member build in the kit's folder. */
export async function createBuildKit({ id, title, folder, members, spacing }) {
  const t = clean(title, 80), f = folderOf(folder);
  if (!t) return [400, { error: 'Give the kit a title.' }];
  if (!f) return [400, { error: 'Give the kit a folder, e.g. PDF 19 Architectural Specialty Interiors/Dental Operatory.' }];
  const kid = id ? String(id) : kitIdOf(t);
  if (!KIT_ID.test(kid)) return [400, { error: 'Kit id must be lower-case letters, digits, - or _.' }];
  const ids = [...new Set((Array.isArray(members) ? members : String(members || '').split(',')).map(x => String(x).trim().replace(/^job-/, '')).filter(Boolean))];
  if (ids.length < 2 || ids.length > MAX_MEMBERS) return [400, { error: `A kit needs 2 to ${MAX_MEMBERS} builds.` }];
  const sp = spacing == null || spacing === '' ? null : +spacing;
  if (sp !== null && !(sp > 0 && sp < 100)) return [400, { error: 'Spacing must be a positive number of metres.' }];
  return locked(async () => {
    const found = [];
    for (const j of ids) { const m = await memberOf(j); if (m.error) return [409, { error: 'Kit not made: ' + m.error }]; found.push(m); }
    for (const { job } of found) if (job.folder !== f) {
      (job.log ||= []).push({ at: now(), text: `Filed in ${f} (joined scene kit ${t})` + (job.folder ? `; was ${job.folder}` : '') });
      job.folder = f; await saveJob(job);
    }
    const kits = await readKits(), at = now(), prev = kits.find(k => k.id === kid);
    const kit = { id: kid, title: t, folder: f, category: 'folder:' + f.split('/')[0], members: ids, ...(sp ? { spacing: sp } : prev?.spacing ? { spacing: prev.spacing } : {}),
      created: prev?.created || at, updated: at };
    await writeKits([...kits.filter(k => k.id !== kid), kit]);
    return [200, { ok: true, kit, glb: '/api/model-candidates/kit?' + new URLSearchParams({ id: kid }) }];
  });
}

/* Approve / Deny one kit asset: saved as that build's own decision, bound to the exact model.glb hash. */
export async function decideBuildMember(candidate, decision) {
  const m = await memberOf(candidate.build);
  if (m.error || m.hash !== candidate.levels[0].sha256) return [409, { error: 'The build changed. Reload Models before deciding.' }];
  if (m.job.rigged?.sha256) return [409, { error: 'This build has a rigged copy; approve or deny it on its own card.' }];
  const job = m.job;
  if (decision === 'approve') { const a = approvable(publicReview(job.review), m.hash); if (!a.ok) return [409, { error: a.error, gate: a.status }]; }   // 2026-12-04 gate
  if (job.decision?.decision !== decision || job.decision?.sha256 !== m.hash) {
    job.decision = { decision, at: now(), sha256: m.hash, file: 'model.glb' };
    (job.log ||= []).push({ at: now(), text: (decision === 'approve' ? 'Approved' : 'Denied') + ' by the owner (scene kit)' });
    await saveJob(job);
  }
  return [200, { decision: { decision, id: candidate.id, version: candidate.version, at: job.decision.at } }];
}
