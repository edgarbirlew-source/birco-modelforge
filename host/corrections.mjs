// Owner-only request and deterministic mesh preview. No paid generators or automatic publishing.
import { checkText, blockAndRemove } from './moderation.mjs';
import { createHash, randomUUID } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { link, mkdir, readFile, readdir, rename, stat, unlink, writeFile, copyFile } from 'node:fs/promises';
import { join } from 'node:path';
import { stabilizeHead } from './rig-deformation.mjs';
import { repairSingleSeam } from './mesh-repair.mjs';
import { runEdit } from './edit-plan.mjs';
import { EditError, readGLB } from './edit-engine.mjs';
import { understandEdit, understandRigRepair, checkEdit, teamOf, READERS, readersAvailable } from './edit-understand.mjs';
import { rigModel, isRigRequest, wantsFlip, standUp, isStandRequest } from './rig.mjs'; // "Rig it": skeleton + moves, saved as a new version like any edit
import { focusOf, fileForBuilder, picturesOf } from './issues.mjs';
import { FULL_MESSAGE, isFull } from './storage.mjs'; // a screenshot attached to the instruction: what its marks circled

const DIR = process.env.MF_CORRECTIONS_DIR || '/data/corrections';
const GEN = process.env.MF_GEN_DIR || '/data/gen';
const ID = /^[a-z0-9][a-z0-9_-]{0,79}$/i;
const RUN = /^\d{8}T\d{6}Z-[a-f0-9]{6}$/;
const UP = /^[0-9TZ-]+_[A-Za-z0-9._-]{1,180}\.glb$/i; // a .glb uploaded on the Uploads screen (stored name)
const UPLOADS = () => process.env.MF_UPLOAD_DIR || '/data/uploads';
const UUID = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i;
const DATE_LIMIT = 150;
const MAX_BYTES = 30000;
const shaMemo = new Map();
let activeRepair = 0; // edits running now; up to three at once so "All three" readers can run side by side
const MAX_EDITS = 3;
async function jsonFile(file) { return JSON.parse(await readFile(file, 'utf8')); }
async function modelSHA(file) {
  const st = await stat(file);
  if (!st.isFile()) return null;
  const key = st.mtimeMs + ':' + st.size, old = shaMemo.get(file);
  if (old?.key === key) return old.sha256;
  const h = createHash('sha256');
  for await (const b of createReadStream(file)) h.update(b);
  const sha256 = h.digest('hex');
  if (shaMemo.size > 160) shaMemo.clear();
  shaMemo.set(file, { key, sha256 });
  return sha256;
}

export async function findModel(root, source, id) {
  let file, title, kind = '', served = null;
  if (source === 'library' && ID.test(id)) {
    const catalog = await jsonFile(join(root, 'models/library.json'));
    const item = catalog.models.find(m => m.id === id);
    if (!item || !/^data\/[a-z0-9][a-z0-9_.-]{0,90}\.glb$/i.test(item.glb)) return null;
    file = join(root, 'models', item.glb); title = item.title; kind = item.kind || ''; served = '/models/' + item.glb;
  } else if (source === 'workbench' && ID.test(id)) {
    // A model explicitly offered by the production vehicle viewer, not an arbitrary upload.
    const html = await readFile(join(root, 'workbench/gt40.html'), 'utf8');
    const opt = Array.from(html.matchAll(/<option value="([a-z0-9_]+)">([^<]+)<\/option>/gi)).find(m => m[1] === id);
    if (!opt || !/^gt40_/.test(id)) return null;
    file = join(root, 'workbench/data', id + '.glb'); title = opt[2]; served = '/workbench/data/' + id + '.glb';
  } else if (source === 'generated' && RUN.test(id.replace(/~parts$/, ''))) { // "<build>~parts": the builder's split copy (model_parts.glb)
    const run = id.replace(/~parts$/, ''), split = run !== id, job = await jsonFile(join(GEN, run, 'job.json'));
    if (job.id !== run || job.status !== 'succeeded' || (split && job.parts?.file !== 'model_parts.glb')) return null;
    file = join(GEN, run, split ? 'model_parts.glb' : 'model.glb'); title = (job.name || 'Generated model') + (split ? ' (in parts)' : ''); kind = job.kind || '';
  } else if (source === 'upload' && UP.test(id) && !id.includes('..')) { // private uploads: Rig it, edits and looks work on them too (Edgar 2026-11-30); the uploaded file is never replaced
    file = join(UPLOADS(), id); title = id.replace(/^[0-9TZ-]+_/, '').replace(/\.glb$/i, '');
    try { const m = await jsonFile(file + '.meta.json'); if (m.original) title = String(m.original).replace(/\.glb$/i, ''); } catch {}
  } else return null;
  const shipped = await modelSHA(file);
  if (!shipped) return null;
  const v = await currentVersion(source, id, shipped);
  if (v) return { info: { source, id, title: String(title || id).slice(0, 140), sha256: v.sha256, version: v.n }, file: v.file, shipped, shippedFile: file, kind, served };
  return { info: { source, id, title: String(title || id).slice(0, 140), sha256: shipped, version: 0 }, file, shipped, shippedFile: file, kind, served };
}

/* ---------- accepted versions: append-only, the shipped file is never replaced ---------- */
const vdir = (source, id) => join(DIR, 'versions', source + '__' + id);
async function versionIndex(source, id) { return jsonFile(join(vdir(source, id), 'index.json')).catch(e => { if (e.code === 'ENOENT') return null; throw e; }); }
async function saveIndex(source, id, ix) { const d = vdir(source, id), t = join(d, '.' + randomUUID() + '.tmp'); await mkdir(d, { recursive: true, mode: 0o700 }); await writeFile(t, JSON.stringify(ix, null, 1)); await rename(t, join(d, 'index.json')); }
async function currentVersion(source, id, shipped) {
  const ix = await versionIndex(source, id);
  if (!ix || !ix.current || ix.shippedSha256 !== shipped) return null; // a newer shipped file from a rebuild wins over older in-app versions
  const v = ix.versions.find(x => x.n === ix.current); if (!v) return null;
  return { ...v, file: join(vdir(source, id), 'v' + v.n + '.glb') };
}
/* The file a viewer should get for a stored model: the accepted version if there is one, else null (serve the shipped file). */
export async function versionFileFor(root, source, id) {
  try { const t = await findModel(root, source, id); return t && t.info.version ? t.file : null; } catch { return null; }
}
export async function libraryIdForPath(root, path) {
  if (path.startsWith('/workbench/data/')) { const m = path.match(/^\/workbench\/data\/(gt40_[a-z0-9_]+)\.glb$/i); if (m) return { source: 'workbench', id: m[1] }; }
  try {
    const cat = await jsonFile(join(root, 'models/library.json'));
    const hit = cat.models.find(m => m.glb && normalizeGlb(m.glb) === path);
    return hit ? { source: 'library', id: hit.id } : null;
  } catch { return null; }
}
const normalizeGlb = g => g.startsWith('../') ? '/' + g.slice(3) : '/models/' + g;

async function loadRequests(id, source) {
  const names = await readdir(DIR).catch(err => { if (err.code === 'ENOENT') return []; throw err; });
  // Include past source hashes, so a previous request remains visible after a library update.
  const rows = await Promise.all(names.filter(n => n.endsWith('.json') && UUID.test(n.slice(0, -5))).map(n => jsonFile(join(DIR, n))));
  return rows.filter(x => x.model?.id === id && x.model?.source === source).sort((a, b) => b.created.localeCompare(a.created)).slice(0, DATE_LIMIT);
}

async function addRequest(record) {
  await mkdir(DIR, { recursive: true, mode: 0o700 });
  const path = join(DIR, record.id + '.json'), temporary = join(DIR, '.' + randomUUID() + '.tmp');
  await writeFile(temporary, JSON.stringify(record) + '\n', { flag: 'wx', mode: 0o600 });
  try { await link(temporary, path); return { record, fresh: true }; }
  catch (err) {
    if (err.code !== 'EEXIST') throw err;
    const prior = await jsonFile(path);
    if (!sameRequest(prior, record)) return null;
    return { record: prior, fresh: false };
  } finally { await unlink(temporary).catch(() => {}); }
}

const sameRequest = (prior,now)=>prior.model?.source===now.model.source && prior.model.id===now.model.id && prior.model.sha256===now.model.sha256 && prior.instructions===now.instructions && (prior.baseId||null)===(now.baseId||null);
async function priorRequest(id) {
  return jsonFile(join(DIR,id+'.json')).catch(err=>{if(err.code==='ENOENT')return null;throw err;});
}
async function addPreview(id, bytes) {
  await mkdir(DIR,{recursive:true,mode:0o700});
  const stage=join(DIR,'.'+randomUUID()+'.tmp'),file=join(DIR,id+'.preview.glb');
  await writeFile(stage,bytes,{flag:'wx',mode:0o600});
  try{await link(stage,file);}
  catch(e){if(e.code!=='EEXIST')throw e;}
  finally{await unlink(stage).catch(()=>{});}
}

async function bodyJSON(req) {
  let length = 0; const pieces = [];
  for await (const chunk of req) {
    length += chunk.length;
    if (length > MAX_BYTES) {
      // Finish consuming this bounded request without storing any additional bytes.
      pieces.length = 0;
    } else pieces.push(chunk);
  }
  if (length > MAX_BYTES) throw new RangeError('too large');
  return JSON.parse(Buffer.concat(pieces).toString('utf8'));
}

const PREVIEW_URL = /^\/api\/corrections\/preview\?id=[a-f0-9-]{36}$/i;
async function postBody(req, json, res) {
  if (!/^application\/json(?:\s*;|$)/i.test(String(req.headers['content-type'] || ''))) { json(res, 415, { error: 'Use JSON.' }); return null; }
  try { return await bodyJSON(req); }
  catch (e) { json(res, e instanceof RangeError ? 413 : 400, { error: 'Invalid correction request.' }); return null; }
}
async function versionsFor(source, id, shipped) {
  const ix = await versionIndex(source, id);
  if (!ix || ix.shippedSha256 !== shipped) return { current: 0, list: [] };
  return { current: ix.current || 0, list: ix.versions.map(v => ({ n: v.n, created: v.created, instructions: v.instructions, sha256: v.sha256, fromCorrection: v.fromCorrection })) };
}


/* A layered model (Cohen v2) keeps its approved head in a separate file that its GLB names by a relative link. The
   editor may read that file (inside the app's own public folder only, checked against its recorded sha256) so the
   body can be edited; the edited copy keeps the same link. The copy is shown from /api/corrections/preview and a saved
   version from the model's own address, so the link must lead to the same file from both. */
export function externalFor(root, served) {
  if (!served) return null;
  return async (uri, b) => {
    if (typeof uri !== 'string' || !uri || /^[a-z][a-z0-9+.-]*:/i.test(uri) || uri.startsWith('/') || uri.includes('\\')) return null;
    const a = new URL(uri, 'http://mf' + served).pathname, p = new URL(uri, 'http://mf/api/corrections/preview').pathname;
    if (a !== p || !/\.(glb|bin)$/i.test(a)) return null;
    const file = join(root, decodeURIComponent(a));
    if (!file.startsWith(join(root, '/'))) return null;
    const data = await readFile(file);
    if (b?.extras?.sha256 && createHash('sha256').update(data).digest('hex') !== b.extras.sha256) return null;
    return data;
  };
}
/* Save an edited copy as the next version and show it (the original and every version stay; Go back undoes it). */
async function saveVersion(root, item) {
  const target = await findModel(root, item.model.source, item.model.id).catch(e => { if (e.code === 'ENOENT') return null; throw e; });
  if (!target) return { status: 404, error: 'The model no longer exists.' };
  if (target.info.sha256 !== item.model.sha256) return { status: 409, error: 'The model changed since this copy was made. Reload and run the instruction again.' };
  let ix = await versionIndex(item.model.source, item.model.id);
  if (!ix || ix.shippedSha256 !== target.shipped) ix = { shippedSha256: target.shipped, current: 0, versions: [] };
  const prior = ix.versions.find(v => v.fromCorrection === item.id);
  if (prior) { ix.current = prior.n; await saveIndex(item.model.source, item.model.id, ix); return { version: prior.n }; }
  const n = (ix.versions.reduce((m, v) => Math.max(m, v.n), 0)) + 1, d = vdir(item.model.source, item.model.id);
  await mkdir(d, { recursive: true, mode: 0o700 });
  await copyFile(join(DIR, item.id + '.preview.glb'), join(d, 'v' + n + '.glb'));
  ix.versions.push({ n, created: new Date().toISOString(), instructions: item.chain || item.instructions, sha256: item.preview.sha256, fromCorrection: item.id, parentSha256: item.model.sha256, ...(item.vote ? { vote: item.vote } : {}) });
  ix.current = n; await saveIndex(item.model.source, item.model.id, ix);
  return { version: n, fresh: true };
}
/* The 3-reviewer vote (Edgar: two of the three AIs must say ready): the reader that made the copy counts as one "ready"
   when it understood the words; each checker that agrees is another. */
export function voteOf(r, have) {
  const made = r.interpreted && !r.interpreted.error ? [{ by: r.interpreted.by, ready: !!r.interpreted.used, note: r.interpreted.used ? r.interpreted.understood || '' : 'its own commands were not used' }] : [];
  const checks = (r.reviews || []).map(v => ({ by: v.by, ready: !v.error && !!v.agrees, note: v.note || (v.error ? 'did not answer' : '') }));
  const all = [...made, ...checks], ready = all.filter(x => x.ready).length;
  return { ready, of: Math.max(have, all.length), passed: ready >= 2, by: all };
}

// Private, reviewed recipe. Operators cannot supply bounds, scripts, or a different source.
const HEAD_PREVIEW = Object.freeze({
  id: '20261214T210458Z-df4d72', sourceSha256: 'c3eb21f1f0fcf39cbe9ce442f23981cf604e20caaec63987053a559e5c534cfb',
  version: 1, lowerY: 0.34, upperY: 0.46, bytes: 11550096,
  outputSha256: '9d7b46ebae87c85b0d00c9507162c45008a09a2c58884b1fa91e9de7da45b8a8',
  requestId: '43fb8747-0710-4b5a-a9c0-a25c361ebf29'
});
const digest = b => createHash('sha256').update(b).digest('hex');
const headRecipeMatches = m => m?.source === 'generated' && m.id === HEAD_PREVIEW.id &&
  m.version === HEAD_PREVIEW.version && m.sha256 === HEAD_PREVIEW.sourceSha256;

async function handleHeadPreview(req, res, { json, root }, selected = null) {
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  const b = selected?.body || await postBody(req, json, res);
  if (!b) return;
  if (Object.keys(b).sort().join(',') !== 'modelId,source,sourceSha256' ||
      !headRecipeMatches({source: b.source, id: b.modelId, sha256: b.sourceSha256, version: 1})) {
    return json(res, 422, { error: 'This head-stability preview is only available on the checked Milo v1.' });
  }
  try {
    const target = await findModel(root, 'generated', HEAD_PREVIEW.id).catch(e => { if (e.code === 'ENOENT') return null; throw e; });
    if (!headRecipeMatches(target?.info)) return json(res, 409, { error: 'Milo v1 is no longer the current version. No change was made.' });
    const id = HEAD_PREVIEW.requestId;
    const prior = await priorRequest(id);
    if (prior && (prior.op !== 'diagnostic_head_preview' || !headRecipeMatches(prior.model) ||
        prior.state !== 'preview_ready' || prior.preview?.sha256 !== HEAD_PREVIEW.outputSha256)) {
      return json(res, 409, { error: 'This preview has a conflicting record.' });
    }
    if (!prior) {
      const info = await stat(target.file);
      if (!info.isFile() || info.size !== HEAD_PREVIEW.bytes) return json(res, 409, { error: 'The source file did not match. No change was made.' });
      const original = await readFile(target.file);
      const result = stabilizeHead(original, HEAD_PREVIEW);
      if (!result.changed || result.sha256 !== HEAD_PREVIEW.outputSha256) {
        return json(res, 422, { error: 'The new preview did not match the checked repair. No change was made.' });
      }
      await addPreview(id, result.bytes);
    }
    const stored = await readFile(join(DIR, id + '.preview.glb'));
    if (stored.length !== HEAD_PREVIEW.bytes || digest(stored) !== HEAD_PREVIEW.outputSha256) {
      return json(res, 409, { error: 'The stored preview did not match the checked repair.' });
    }
    const interpretation = selected ? { repairPlanner: selected.by } : {};
    if (prior) return json(res, 200, { correction: prior, ...interpretation });
    const instructions = 'Preview head stability during Run';
    const entry = await addRequest({ id, model: target.info, instructions, chain: instructions, op: 'diagnostic_head_preview',
      createState: 'isolated', state: 'preview_ready', created: new Date().toISOString(),
      report: { gatesPassed: false, done: [{step:'Head stability',target:'head and neck',result:'Preview only; original unchanged.'}],
        notDone:[{reason:'This preview cannot be applied as a version. Full review is still required.'}], checks:[] },
      preview: { url: '/api/corrections/preview?id=' + id, sha256: HEAD_PREVIEW.outputSha256 } });
    if (!entry || entry.record.op !== 'diagnostic_head_preview') return json(res, 409, { error: 'This preview has a conflicting record.' });
    return json(res, entry.fresh ? 201 : 200, { correction: entry.record, ...interpretation });
  } catch (err) {
    if (await isFull(err).catch(() => false)) return json(res, 507, { error: FULL_MESSAGE, full: true });
    return json(res, 503, { error: 'The head preview is unavailable. The original was not changed.' });
  }
}

export async function handleCorrections(req, res, url, { json, send, root }) {
  if (url.pathname === '/api/corrections/head-preview') return handleHeadPreview(req, res, {json, root});
  if (url.pathname === '/api/corrections/preview') {
    if (req.method !== 'GET') return json(res,405,{error:'Method not allowed.'});
    const id=url.searchParams.get('id')||'';
    if (!UUID.test(id)) return json(res,404,{error:'Preview not found.'});
    try{
      const item=await priorRequest(id);
      if(item?.state!=='preview_ready') return json(res,404,{error:'Preview not found.'});
      const b=await readFile(join(DIR,id+'.preview.glb'));
      if (item.op === 'diagnostic_head_preview' && digest(b) !== HEAD_PREVIEW.outputSha256) return json(res, 409, {error:'This preview failed its integrity check.'});
      return send(res,200,b,{'Content-Type':'model/gltf-binary','Cache-Control':'no-store','Content-Length':b.length,'X-Content-Type-Options':'nosniff'});
    } catch(e){return json(res,e.code==='ENOENT'?404:503,{error:'Preview unavailable.'});}
  }
  if (url.pathname === '/api/corrections/accept' || url.pathname === '/api/corrections/restore') {
    if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
    const b = await postBody(req, json, res); if (!b) return;
    try {
      if (url.pathname === '/api/corrections/accept') {
        if (typeof b.id !== 'string' || !UUID.test(b.id)) return json(res, 400, { error: 'Choose an edited copy to accept.' });
        const item = await priorRequest(b.id);
        if (item?.state !== 'preview_ready') return json(res, 404, { error: 'That edited copy no longer exists.' });
        if (item.op === 'diagnostic_head_preview') return json(res, 422, { error: 'This diagnostic preview cannot be saved as a version.' });
        if (item.report && item.report.gatesPassed === false) return json(res, 422, { error: 'This copy failed a check, so it cannot become a version. Try a smaller change or a different wording.' });
        const sv = await saveVersion(root, item);
        if (sv.error) return json(res, sv.status, { error: sv.error });
        return json(res, sv.fresh ? 201 : 200, { ok: true, version: sv.version });
      }
      // restore: make an earlier version (0 = the original) the current one; nothing is deleted
      if (typeof b.source !== 'string' || typeof b.modelId !== 'string' || !Number.isInteger(b.version) || b.version < 0) return json(res, 400, { error: 'Choose a version.' });
      const target = await findModel(root, b.source, b.modelId).catch(e => { if (e.code === 'ENOENT') return null; throw e; });
      if (!target) return json(res, 404, { error: 'The model no longer exists.' });
      const ix = await versionIndex(b.source, b.modelId);
      if (!ix || ix.shippedSha256 !== target.shipped) return b.version === 0 ? json(res, 200, { ok: true, version: 0 }) : json(res, 404, { error: 'That version is not available.' });
      if (b.version && !ix.versions.some(v => v.n === b.version)) return json(res, 404, { error: 'That version is not available.' });
      ix.current = b.version; await saveIndex(b.source, b.modelId, ix);
      return json(res, 200, { ok: true, version: b.version });
    } catch (err) { console.error('correction versions:', err.code || err.name); return json(res, 503, { error: 'Could not save the version. Nothing was changed.' }); }
  }
  if (url.pathname !== '/api/corrections') return json(res, 404, { error: 'Not found.' });
  if (req.method !== 'GET' && req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  let b = null;
  if (req.method === 'POST') {
    b = await postBody(req, json, res); if (!b) return;
    if (typeof b.source !== 'string' || typeof b.modelId !== 'string' || typeof b.sourceSha256 !== 'string' ||
      typeof b.instructions !== 'string' || typeof b.requestId !== 'string' || !UUID.test(b.requestId)) return json(res, 400, { error: 'Model, revision, description and request ID are required.' });
    if (b.instructions.length > 2400 || !b.instructions.trim()) return json(res, 400, { error: 'Enter correction instructions, up to 2,400 characters.' });
    { const c = await checkText(b.instructions, b.title || ''); if (c.status === 'flagged') { await blockAndRemove({ what: 'edit request', flag: c }); return json(res, 422, { error: 'Not allowed in ModelForge: these words were flagged as inappropriate. Nothing was changed. The owner can see the record on the Uploads page.', blocked: true }); } }   // content safety (2026-12-10)
    if (b.baseId != null && (typeof b.baseId !== 'string' || !UUID.test(b.baseId))) return json(res, 400, { error: 'Invalid edited copy.' });
    if (b.ai != null && b.ai !== 'auto' && b.ai !== 'team' && !Object.hasOwn(READERS, b.ai)) return json(res, 400, { error: 'Pick Team, Claude, Gemini, OpenAI or Auto to read the instructions.' });
    if (b.issueId != null && (typeof b.issueId !== 'string' || !/^\d{8}T\d{6}Z-[a-f0-9]{6}$/.test(b.issueId))) return json(res, 400, { error: 'Invalid screenshot report.' });
  }
  const source = b ? b.source : url.searchParams.get('source') || '';
  const id = b ? b.modelId : url.searchParams.get('modelId') || '';
  try {
    const target = await findModel(root, source, id).catch(err => { if (err.code === 'ENOENT') return null; throw err; });
    if (!target) return json(res, 404, { error: 'Choose a saved model that still exists.' });
    const model=target.info;
    if (!b) return json(res, 200, { model, corrections: await loadRequests(id, source), versions: await versionsFor(source, id, target.shipped), readers: readersAvailable(), ...(headRecipeMatches(model) ? { headStabilityPreview: true } : {}) });
    if (model.sha256 !== b.sourceSha256) return json(res, 409, { error: 'The model version changed. Reload before running an edit.', currentSha256: model.sha256 });
    const instructions = b.instructions.trim(), record={id:b.requestId,model,instructions,...(b.ai&&b.ai!=='auto'?{ai:b.ai}:{}),...(b.baseId?{baseId:b.baseId}:{}),...(b.issueId?{issueId:b.issueId}:{})};
    const prior=await priorRequest(record.id);
    if(prior) return sameRequest(prior,record) ? json(res,200,{correction:prior}) : json(res,409,{error:'That request was already used for another edit.'});
    // Only prompts with explicit motion and head/face context enter the bounded repair planner.
    if (headRecipeMatches(model) && !b.baseId && /\b(?:head|face|facial)\b/i.test(instructions) &&
        /\b(?:run(?:s|ning)?|walk(?:s|ing)?|motion|animation|moving)\b/i.test(instructions) &&
        !/\b(?:don['’]?t|do not|never|without|leave|keep)\b[^.!?;]{0,45}\b(?:head|face|facial)\b/i.test(instructions)) {
      if (activeRepair >= MAX_EDITS) return json(res,429,{error:'Other edits are running. Try again in a few seconds.'});
      activeRepair++;
      try {
        const plan = await understandRigRepair(instructions, b.ai || 'auto');
        if (plan?.action === 'stabilize_head_in_motion') return await handleHeadPreview(req,res,{json,root},{
          by:plan.by,body:{source,modelId:id,sourceSha256:model.sha256}
        });
        if (!plan) return json(res,503,{error:'No internal AI returned a safe repair. You can still use Preview head stability. No rebuild was started.'});
        return json(res,422,{error:'The internal AI did not find a matching head-motion repair. No rebuild was started.'});
      } finally { activeRepair--; }
    }
    let baseFile = target.file, base = null;
    if (b.baseId) {
      base = await priorRequest(b.baseId);
      if (base?.op === 'diagnostic_head_preview') return json(res, 422, { error: 'Start from the original model, not the diagnostic preview.' });
      if (base?.state !== 'preview_ready' || base.model?.source !== source || base.model?.id !== id || base.model?.sha256 !== model.sha256) return json(res, 409, { error: 'That edited copy belongs to another model version. Start again from the current model.' });
      baseFile = join(DIR, base.id + '.preview.glb');
    }
    if(activeRepair>=MAX_EDITS)return json(res,429,{error:'Other edits are running. Try again in a few seconds.'});
    activeRepair++;
    try{
      const fs=await stat(baseFile);
      if(fs.size>40*1024*1024)return json(res,422,{error:'This model is over 40 MB, too large for in-app edits.'});
      const original=await readFile(baseFile);
      if(!base && createHash('sha256').update(original).digest('hex')!==model.sha256)return json(res,409,{error:'The source changed. Reload before editing.'});
      let r;
      const focus = b.issueId ? await focusOf(b.issueId).catch(() => null) : null;
      // the marks were drawn on this model: use them only if the report is for the same model
      const aim = focus && focus.model?.source === source && focus.model?.id === id && focus.hits.length ? focus : null;
      // the pictures themselves, for the vision model to see what was circled (only pictures taken of this model)
      const pictures = focus && focus.model?.source === source && focus.model?.id === id ? await picturesOf(b.issueId).catch(() => []) : [];
      const external = externalFor(root, target.served);
      const rig = isRigRequest(instructions) && !b.baseId, stand = isStandRequest(instructions) && !b.baseId;
      try { if (stand) r = await standUp(original, { title: model.title, flip: wantsFlip(instructions) });   // animal to character: stood up and rigged as a person
        else if (rig) { // "rig it, front and back swapped" on an already rigged version: start again from the original as built
          const opts = { kind: target.kind, title: model.title, flip: wantsFlip(instructions) };
          r = await rigModel(original, opts);
          if (r.already && opts.flip && model.version) { r = await rigModel(await readFile(target.shippedFile), opts); if (r.changed) r.done.push({ step: 'Rig it', target: 'model', result: 'Started again from the original as built, front and back swapped.' }); } }
        else {
          // team (Edgar 2026-11-29, "one makes it, two check it"): the first connected reader makes the copy, the others check it
          const team = record.ai === 'team' ? teamOf() : null, maker = team ? team.maker : record.ai;
          r = await runEdit(original, instructions, { seamRepair: repairSingleSeam, focus: aim, understand: a => understandEdit({ ...a, ai: maker || 'auto' }), ask: !!maker, title: model.title, pictures, external });
          if (team?.checkers.length && r.interpreted && !r.interpreted.error) {
            const doc = await readGLB(original, { external }).catch(() => null);
            if (doc) r.reviews = (await Promise.all(team.checkers.map(ai => checkEdit({ text: instructions, doc, title: model.title, by: r.interpreted.by, done: r.done, notDone: r.notDone, ai })))).filter(Boolean).map(v => ({ ...v, ai: Object.keys(READERS).find(k => READERS[k] === v.by) }));
          }
        }
        if (b.issueId) r.screenshot = { issueId: b.issueId, circled: aim ? [...new Set(aim.hits.map(h => h.name).filter(Boolean))] : [], used: !!aim, pictures: pictures.length, readBy: r.interpreted?.pictures ? r.interpreted.by : null }; }
      catch (e) { if (!(e instanceof EditError) && !(e instanceof SyntaxError)) throw e; r = e.layered
        // Edgar 2026-11-30 ("these glasses are terrible ... holes in his hoodie"): a layered model (Cohen) keeps its
        // parts in a separate source file. Say so plainly and send the words to the builder, with Paint and Closet as what works now
        ? { changed: false, done: [], notDone: [{ step: 'Sent to the builder', text: instructions, builder: true, parts: [], reason: 'This is a layered model: its parts are built from a separate source file, so Fix it cannot reshape them here. Your request went to the builder as a problem report. Colours: use Paint. Hair, hats and glasses: use Closet or Parts.' }], checks: [] }
        : { changed: false, done: [], notDone: [{ step: 'Read the model', text: instructions, reason: String(e.message || 'The model could not be read.').slice(0, 220) }], checks: [] }; }
      // what the app could not do goes to a builder as a problem report, instead of only a refusal
      // A correction authorizes a local preview, not a new GPU build. An AI
      // may recommend a rebuild, but that recommendation stays on the problem
      // report. To start a new job explicitly, use the separate Uploads flow.
      for (const step of r.notDone.filter(d => d.rebuild)) {
        step.step = 'Local edit unavailable';
        step.reason = 'No safe local edit was made. No new build was started. ' + step.reason;
        step.builder = true;
        delete step.rebuild;
      }
      const forBuilder = r.notDone.filter(d => d.builder);
      if (forBuilder.length) {
        try { const issueId = await fileForBuilder({ issueId: b.issueId, model: { ...model, title: model.title }, instructions, correctionId: record.id, notDone: forBuilder }); r.builder = { issueId, clauses: forBuilder.length }; }
        catch (e) { console.error('builder report:', e.code || e.name, e.message); r.builder = { issueId: null, clauses: forBuilder.length, error: 'Could not file it as a problem report. Use Report a problem to send it.' }; }
      }
      const gatesPassed = r.changed ? r.checks.every(c => c.pass !== false) : false;
      const team = record.ai === 'team' || !record.ai ? teamOf() : null;
      const vote = team && r.changed && !rig && !stand ? voteOf(r, [team.maker, ...team.checkers].filter(Boolean).length) : null;
      const report = { done: r.done, notDone: r.notDone, checks: r.checks, size: r.size || null, changedParts: r.changedParts || [], gatesPassed, ...(r.screenshot ? { screenshot: r.screenshot } : {}), ...(r.builder ? { builder: r.builder } : {}), ...(r.build ? { build: r.build } : {}), ...(r.interpreted ? { understood: { by: r.interpreted.by, text: r.interpreted.understood, commands: r.interpreted.used ? r.interpreted.commands : [], ...(r.interpreted.error ? { error: r.interpreted.error } : {}) } } : {}), ...(record.ai && record.ai !== 'team' ? { reader: READERS[record.ai] } : {}), ...(r.reviews ? { reviews: r.reviews } : {}), ...(vote ? { vote } : {}) };
      const chain = base ? (base.chain || base.instructions) + '\n' + instructions : instructions;
      if (!r.changed) {
        const entry = await addRequest({ ...record, chain, createState: 'isolated', state: 'not_changed', created: new Date().toISOString(), report });
        return entry ? json(res, entry.fresh ? 201 : 200, { correction: entry.record }) : json(res, 409, { error: 'That request ID belongs to another edit.' });
      }
      await addPreview(record.id, r.bytes);
      const entry=await addRequest({...record,chain,op:'edit',createState:'isolated',state:'preview_ready',created:new Date().toISOString(),report,
       preview:{url:'/api/corrections/preview?id='+record.id,sha256:r.sha256}});
      if(!entry)return json(res,409,{error:'That request ID belongs to another edit.'});
      // Edgar 2026-12-01: "Make the change" should make the change. When every check passed and two of the three AIs
      // say ready, the copy is saved as the next version straight away (Go back to the original undoes it).
      let saved=null;
      if(entry.fresh&&gatesPassed&&vote?.passed){
        try{const sv=await saveVersion(root,{...entry.record,vote});saved=sv.error?{error:sv.error}:{version:sv.version};}
        catch(e){console.error('auto version:',e.code||e.name,e.message);saved={error:e.code==='ENOSPC'?'ModelForge storage is full, so the version could not be saved.':'The version could not be saved. Use Accept as new version.'};}
      }
      return json(res,entry.fresh?201:200,{correction:entry.record,...(saved?{saved}:{})});
    }finally{activeRepair--;}
  } catch (err) {
    console.error('correction store:', err.code || err.name, err.message);
    if (await isFull(err).catch(() => false)) return json(res, 507, { error: FULL_MESSAGE, full: true });
    return json(res, 503, { error: 'The edit could not be saved (' + String(err.code || err.name || 'error').slice(0, 30) + '). Nothing was changed.' });
  }
}
