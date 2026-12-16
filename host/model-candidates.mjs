import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

import { packStaticKit } from './candidate-kit-pack.mjs';
import { buildKitCatalog, createBuildKit, decideBuildMember } from './build-kits.mjs';
import { readGate, gateFor, approvable } from './review-gate.mjs';
import { shadowStagedFunctionalReadiness } from './functional-readiness.mjs';

const route = '/api/model-candidates';
const batchKits = [
  { id: 'batch-01-world', title: 'Scene kit: map and world pieces', category: 'world' },
  { id: 'batch-01-building-materials', title: 'Scene kit: concrete masonry', category: 'building-materials' },
  { id: 'batch-01-objects', title: 'Scene kit: everyday objects', category: 'objects' },
];
const kitMembers = (staged, kit) => kit.memberIds.map(id => staged.find(item => item.id === id));
const kitCache = new Map();

// level.file: an absolute path on the volume (kits made from app builds, build-kits.mjs); level.path: under public/
const levelFile = (root, level) => level.file || join(root, level.path);
function kitExport(root, staged, kit) {
  // keyed by the members' exact revisions too: a build kit changes when a member is rebuilt or the kit is edited
  const key = kit.id + ':' + kitMembers(staged, kit).map(item => item.revision).join(',');
  if (!kitCache.has(key)) {
    for (const k of kitCache.keys()) if (k.startsWith(kit.id + ':')) kitCache.delete(k);
    const work = (async () => {
      const members = await Promise.all(kitMembers(staged, kit).map(async item => ({
        id: item.id, title: item.title, version: item.version, revision: item.revision,
        levels: await Promise.all(item.levels.map(async level => ({
          id: level.id, sha256: level.sha256, bytes: await readFile(levelFile(root, level)),
        }))),
      })));
      return packStaticKit({ id: kit.id, title: kit.title, members }, { gallery: true, spacing: kit.spacing });
    })().catch(error => { kitCache.delete(key); throw error; });
    kitCache.set(key, work);
  }
  return kitCache.get(key);
}
const storeDir = process.env.MF_CANDIDATE_DECISIONS_DIR || '/data/candidate-decisions';
const storePath = join(storeDir, 'decisions.json');
const batchPath = 'owner-review/batch-01.json';
const hashPattern = /^[0-9a-f]{64}$/;
const idPattern = /^[a-z0-9][a-z0-9_-]*$/;
const jsonFile = async path => JSON.parse(await readFile(path, 'utf8'));
const digest = (id, version, files) => createHash('sha256')
  .update(JSON.stringify([id, version, [...files].sort(([a], [b]) => a.localeCompare(b))])).digest('hex');

let writes = Promise.resolve();
function serialized(write) {
  const pending = writes.then(write);
  writes = pending.catch(() => {});
  return pending;
}

async function loadDecisions() {
  try {
    return await jsonFile(storePath);
  } catch (error) {
    if (error.code === 'ENOENT') return {};
    throw error;
  }
}

async function saveDecisions(decisions) {
  await mkdir(storeDir, { recursive: true });
  const temp = join(storeDir, randomUUID() + '.tmp');
  try {
    await writeFile(temp, JSON.stringify(decisions) + '\n', { mode: 0o600, flag: 'wx', flush: true });
    await rename(temp, storePath);
  } finally {
    await rm(temp, { force: true });
  }
}

function candidate(id, version, rawLevels, fields) {
  if (!idPattern.test(id) || !version || !rawLevels.length || !rawLevels.every(level => hashPattern.test(level.sha256))) {
    throw new Error('Invalid staged candidate ' + id);
  }
  const revision = digest(id, version, rawLevels.map(({id: lod, sha256}) => [lod, sha256]));
  const levels = rawLevels.map(({id: lod, sha256, path}) => ({
    id: lod, sha256, path,
    glb: route + '/file?' + new URLSearchParams({ id, revision, lod }),
  }));
  return { id, version, revision, ...fields, levels };
}

let catalog;
async function readWorkOrderKits(root, staged) {
  let manifest;
  try {
    manifest = await jsonFile(join(root, 'owner-review/numbered-pdfs.json'));
  } catch (error) {
    if (error.code === 'ENOENT') return [];
    throw error;
  }
  if (!Array.isArray(manifest.kits)) throw new Error('Invalid work order kit manifest');
  const kitIds = new Set(batchKits.map(kit => kit.id));
  const candidateIds = new Set(staged.map(item => item.id));
  return manifest.kits.map(({ id, title, category, models, spacing, collection }) => {
    if (typeof id !== 'string' || !idPattern.test(id) || kitIds.has(id) || typeof title !== 'string' || !title
        || typeof category !== 'string' || !category || !Array.isArray(models) || models.length < 2
        || (spacing !== undefined && (!Number.isFinite(spacing) || spacing <= 0))
        || (collection !== undefined && (typeof collection !== 'string' || !idPattern.test(collection)))) {
      throw new Error('Invalid work order kit ' + id);
    }
    kitIds.add(id);
    const memberIds = models.map(model => {
      if (typeof model.id !== 'string' || !idPattern.test(model.id) || candidateIds.has(model.id)
          || !/^v[1-9][0-9]*$/.test(model.version) || typeof model.title !== 'string' || !model.title || !Array.isArray(model.levels)
          || model.levels.some(level => !/^lod[0-9]+$/.test(level.id))
          || new Set(model.levels.map(level => level.id)).size !== model.levels.length) {
        throw new Error('Invalid work order candidate ' + model.id);
      }
      const levels = model.levels.map(({ id: level, sha256 }) => ({
        id: level, sha256,
        path: `owner-review/numbered-pdfs/${id}/${model.id}/${model.version}/${level}.glb`,
      }));
      staged.push(candidate(model.id, model.version, levels, {
        title: model.title, category, summary: model.summary, references: model.references,
      }));
      candidateIds.add(model.id);
      return model.id;
    });
    return { id, title, category, memberIds, spacing, collection };
  });
}

async function readCatalog(root) {
  const [batch, pending, library] = await Promise.all([
    jsonFile(join(root, batchPath)),
    jsonFile(join(root, 'models/pending.json')),
    jsonFile(join(root, 'models/library.json')),
  ]);
  const seeded = new Map((batch.ownerReview || []).map(entry => [
    digest(entry.id, entry.version, entry.files), { decision: entry.decision, source: entry.source },
  ]));
  const staged = batch.models.map(model => candidate(model.id, model.revisionVersion,
    model.levels.map(({ id, new: current }) => {
      if (!current || !/^\/owner-review\/batch-01\/[a-z0-9-]+\/v\d+\/lod\d+\.glb$/.test(current.path)) {
        throw new Error('Invalid Batch 01 export ' + model.id);
      }
      return { id, path: current.path.slice(1), sha256: current.sha256 };
    }),
    { title: model.title, category: model.category, summary: model.note, status: model.status, batch: batch.batch,
      references: model.references }));
  const published = new Set(library.models.map(model => model.id));
  for (const model of pending.models.filter(model => !published.has(model.id))) {
    if (!/^data\/[a-zA-Z0-9_.-]+\.glb$/.test(model.glb)) throw new Error('Invalid saved candidate export ' + model.id);
    staged.push(candidate(model.id, model.version || model.id,
      [{ id: 'lod0', path: 'models/' + model.glb, sha256: model.sha256 }],
      { title: model.title, category: model.category, summary: model.summary, source: model.source, thumb: model.thumb,
        photos: model.photos, checks: model.checks }));
  }
  const kits = batchKits.map(kit => ({
    ...kit, memberIds: staged.filter(item => item.batch === '01' && item.category === kit.category).map(item => item.id),
  })).filter(kit => kit.memberIds.length > 1);
  kits.push(...await readWorkOrderKits(root, staged));
  return { staged, seeded, kits };
}

async function readBody(req, limit = 2048) {
  let raw = '';
  for await (const chunk of req) {
    raw += chunk;
    if (raw.length > limit) return null;
  }
  try { return JSON.parse(raw); } catch { return null; }
}

export async function handleModelCandidates(req, res, url, { json, serveFile, root }) {
  catalog ??= readCatalog(root).catch(error => { catalog = undefined; throw error; });
  const fixed = await catalog;
  // Fixed staged candidates only in this pilot. Return before buildKitCatalog:
  // looking up a legacy build there can write a missing SHA back to its job.
  if (url.pathname === route + '/functional-readiness' && req.method === 'GET') {
    const model = fixed.staged.find(item => item.id === url.searchParams.get('id') &&
      item.revision === url.searchParams.get('revision'));
    const level = model?.levels.find(item => item.id === url.searchParams.get('lod'));
    if (!level) return json(res, 404, { error: 'This fixed staged export is unavailable. Reload Models.' });
    res.setHeader('Cache-Control', 'private, no-store');
    const verdict = await shadowStagedFunctionalReadiness({
      id: model.id, revision: model.revision, lod: level.id,
      expectedSha256: level.sha256, file: levelFile(root, level),
    });
    return json(res, 200, { id: model.id, revision: model.revision, lod: level.id, ...verdict });
  }
  const built = await buildKitCatalog();
  const fixedIds = new Set([...fixed.staged.map(item => item.id), ...fixed.kits.map(kit => kit.id)]);
  const builtKits = built.kits.filter(kit => !fixedIds.has(kit.id));
  const staged = [...fixed.staged, ...built.candidates.filter(item => !fixedIds.has(item.id))];
  const { seeded } = fixed, kits = [...fixed.kits, ...builtKits];
  if (url.pathname === route && req.method === 'GET') {
    const decisions = await loadDecisions();
    // 2026-12-04: the three-reviewer gate result for each candidate's exact file (stale or missing = review incomplete)
    const gates = new Map(await Promise.all(staged.filter(m => !m.build).map(async m => [m.id, gateFor(await readGate(m.id), m.levels[0]?.sha256)])));
    return json(res, 200, { kits: kits.map(kit => ({
      ...kit,
      glb: route + '/kit?' + new URLSearchParams({ id: kit.id }),
    })), candidates: staged.map(model => ({
      ...model,
      levels: model.levels.map(({ path, file, ...level }) => level),
      decision: model.build ? model.decision : decisions[model.revision] ?? seeded.get(model.revision) ?? null,
      ...(model.build ? {} : { review: gates.get(model.id) }),
    })) });
  }
  if (url.pathname === route + '/build-kit' && req.method === 'POST') { // the signed-in owner makes a kit from finished builds
    if (req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Use the Models screen to make a kit.' });
    const body = await readBody(req, 8192);
    if (!body) return json(res, 400, { error: 'bad request' });
    const [code, out] = await createBuildKit(body); return json(res, code, out);
  }
  if (url.pathname === route + '/kit' && ['GET', 'HEAD'].includes(req.method)) {
    const kit = kits.find(item => item.id === url.searchParams.get('id'));
    if (!kit) return json(res, 404, { error: 'Kit unavailable.' });
    const bytes = await kitExport(root, staged, kit);
    res.writeHead(200, { 'Content-Type': 'model/gltf-binary', 'Content-Length': bytes.length, 'Cache-Control': 'private, no-store' });
    return res.end(req.method === 'HEAD' ? undefined : bytes);
  }
  if (url.pathname === route + '/file' && ['GET', 'HEAD'].includes(req.method)) {
    const model = staged.find(item => item.id === url.searchParams.get('id') && item.revision === url.searchParams.get('revision'));
    const level = model?.levels.find(item => item.id === url.searchParams.get('lod'));
    if (!level) return json(res, 404, { error: 'This candidate export is unavailable. Reload Models.' });
    return serveFile(req, res, route + '/file', levelFile(root, level));
  }
  if (url.pathname === route + '/decision' && req.method === 'POST') {
    if (req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Use the Models screen to save a decision.' });
    const body = await readBody(req);
    if (!body || !['approve', 'deny'].includes(body.decision)) return json(res, 400, { error: 'Choose Approve or Deny.' });
    const model = staged.find(item => item.id === body.id && item.revision === body.revision);
    if (!model) return json(res, 409, { error: 'The candidate changed. Reload Models before deciding.' });
    if (model.build) { const [code, out] = await decideBuildMember(model, body.decision); return json(res, code, out); }
    if (body.decision === 'approve') { const a = approvable(await readGate(model.id), model.levels[0]?.sha256); if (!a.ok) return json(res, 409, { error: a.error, gate: a.status }); }
    const entry = await serialized(async () => {
      const decisions = await loadDecisions();
      if (decisions[model.revision]?.decision === body.decision) return decisions[model.revision];
      const decision = { decision: body.decision, id: model.id, version: model.version, at: new Date().toISOString() };
      decisions[model.revision] = decision;
      await saveDecisions(decisions);
      return decision;
    });
    return json(res, 200, { decision: entry });
  }
  return json(res, 405, { error: 'Method not allowed.' });
}
