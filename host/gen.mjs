// ModelForge on-screen image to 3D (AI 3D pipeline step 1, the same hyper3d/rodin Gen-2 run as engine/ai3d/rodin_job.py).
// The owner picks up to 5 reference images on /models/, sees the estimated cost and the spend so far, confirms on
// screen, and the server starts the Replicate run. The result GLB lands in the model list on /models/.
// Spend guard: every run is written to the ledger BEFORE it is sent; a run that would pass the cap is refused.
// Nothing runs without REPLICATE_API_TOKEN on the service, and nothing runs without the on-screen confirm.
import { historicalIntakeMessage } from './character-worker-plan.mjs';
import { decide } from './review-gate.mjs';
import { randomBytes } from 'node:crypto';
import { readFile, writeFile, mkdir, readdir, stat, rename, unlink } from 'node:fs/promises';
import { createReadStream, createWriteStream } from 'node:fs';
import { pipeline } from 'node:stream/promises';
import { join } from 'node:path';
import { configuredTurnaroundClient, firstTurnaroundCrop, writeTurnaroundJpeg } from './turnaround_preprocessor.mjs';

const GEN_DIR = process.env.MF_GEN_DIR || '/data/gen'; // Railway volume mounted at /data
const API = process.env.MF_REPLICATE_API || 'https://api.replicate.com/v1'; // override only for the offline test
const CAP = +(process.env.MF_SPEND_CAP_USD || 10); // owner's cap (2026-11-23, "Yes, cap $10")
const EFFORT_CAP = +(process.env.MF_EFFORT_CAP_USD || 2); // per-effort cap (owner, 2026-12-14: hard $2.00 for the Milo character effort), counts only runs logged since EFFORT_SINCE
const EFFORT_SINCE = process.env.MF_EFFORT_SINCE || '2026-12-14';
const EST = 0.80; // hyper3d/rodin Gen-2, quality high, about $0.80 a run (engine/ai3d/README.md)
// Runs made from Claude sessions before this screen existed (Recon v1/v2 and the supercar), counted against the same cap.
const PRIOR = { usd: 1.60, note: 'image-to-3D runs made from Claude sessions on 2026-11-23 before the on-screen tool (estimate)' };
const KINDS = { character: { tapose: true, mesh_mode: 'Quad' }, vehicle: { tapose: false, mesh_mode: 'Raw' }, object: { tapose: false, mesh_mode: 'Quad' } };
const MAX_BODY = 25 * 1024 * 1024, MAX_IMG = 5;
const ID = /^[0-9]{8}T[0-9]{6}Z-[a-f0-9]{6}$/;
const FILE = /^(model\.glb|model_parts\.glb|model_rigged\.glb|model_raw\.glb|model_retopo\.glb|model_prev\.glb|finish_previews\.jpg|gpu_input\.png|material\.json|mat_(basecolor|normal|roughness|metallic|ao|height|orm)_(1k|2k|4k)\.png|input_[0-4]\.(jpg|png|webp))$/; // rigged copy and material maps: builds.mjs EXTRA_FILE
// Milo v5 (Dec 14, Characters) is the approved benchmark for this built-in
// route. Keep the order and complete set of individually supplied views.
export function replaceRodinCharacterView(images, index, jpeg) {
  if (!Number.isInteger(index) || index < 0 || index >= images.length ||
      !Buffer.isBuffer(jpeg) || jpeg.length < 3 || jpeg[0] !== 0xff || jpeg[1] !== 0xd8 || jpeg[2] !== 0xff) return images;
  // A second byte-identical copy is the same detected sheet, not another view.
  // Do not leak the original sheet to the generator through a duplicate upload.
  const sheet = images[index];
  return images.flatMap((image, i) => i === index ? [jpeg] :
    Buffer.isBuffer(sheet) && Buffer.isBuffer(image) && image.equals(sheet) ? [] : [image]);
}

// Keep provider-signed file URLs out of the signed-in recipe receipt.
export function rodinCharacterRecipe(job) {
  const i = job.input;
  if (job.kind !== 'character' || job.route === 'gpu' || !i || !job.prediction ||
      i.tier !== 'Gen-2' || i.quality !== 'high' || i.material !== 'PBR' ||
      i.mesh_mode !== 'Quad' || i.geometry_file_format !== 'glb' || i.tapose !== true ||
      !Number.isInteger(i.images) || i.images < 1 || i.images > MAX_IMG ||
      !Array.isArray(job.images) || job.images.length !== i.images) return null;
  return { version: 'rodin-character-gen2-v1', provider: 'hyper3d/rodin',
    tier: i.tier, quality: i.quality, material: i.material, meshMode: i.mesh_mode,
    format: i.geometry_file_format, tPose: i.tapose, referenceCount: i.images };
}

const token = () => process.env.REPLICATE_API_TOKEN || '';
let busy = false; // one start at a time, so two taps can't both pass the cap check

async function ledger() {
  try { return JSON.parse(await readFile(join(GEN_DIR, 'spend.json'), 'utf8')); } catch { return { cap: CAP, prior: PRIOR, runs: [] }; }
}
const spent = L => +((L.prior?.usd || 0) + L.runs.reduce((a, r) => a + r.est, 0)).toFixed(2);
const effortSpent = L => +L.runs.filter(r => String(r.at || '') >= EFFORT_SINCE).reduce((a, r) => a + r.est, 0).toFixed(2); // prior (Recon, supercar) runs are not part of the effort
async function quote() {
  const L = await ledger(), s = spent(L);
  if (!token()) { // no Replicate key: the owner's own GPU builder (the same route as the Uploads screen) makes the model
    const { GPU } = await import('./builds.mjs');
    return { route: 'gpu', engine: 'Hunyuan3D-2 on the ModelForge GPU', est_text: GPU.est, cap: GPU.cap, allowed: true, token_set: false, kinds: Object.keys(KINDS), max_images: MAX_IMG };
  }
  return { route: 'rodin', est: EST, spent: s, cap: CAP, remaining: +(CAP - s).toFixed(2), effort_cap: EFFORT_CAP, effort_since: EFFORT_SINCE, effort_spent: effortSpent(L), effort_remaining: +(EFFORT_CAP - effortSpent(L)).toFixed(2), allowed: s + EST <= CAP + 1e-9 && effortSpent(L) + EST <= EFFORT_CAP + 1e-9, token_set: true, kinds: Object.keys(KINDS), max_images: MAX_IMG };
}

import { recordReplicate, withStall } from './providers.mjs';
async function rep(method, url, body, headers = {}) {
  const r = await fetch(url.startsWith('http') ? url : API + url, { method, headers: { Authorization: 'Bearer ' + token(), ...(body && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}), ...headers },
    body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined });
  const t = await r.text(); let j = {}; try { j = JSON.parse(t || '{}'); } catch {}
  const msg = (j.detail || j.title || t).toString().slice(0, 200);
  if (!r.ok) { recordReplicate({ ok: false, status: r.status, message: msg }); throw new Error(`Replicate ${r.status}: ${msg}`); }   // feeds the funding chip on the Uploads page
  if (/\/predictions/.test(url)) recordReplicate({ ok: true });   // a prediction create or poll went through, so credit is fine
  return j;
}


export function publicReview(r) {
  if (!r || typeof r !== 'object') return null;
  const reviews = (Array.isArray(r.reviews) ? r.reviews : []).map(x => ({
    by: String(x?.by || '').slice(0, 40),
    model: x?.model ? String(x.model).slice(0, 80) : null,
    verdict: x?.verdict === 'ready' || x?.verdict === 'fix first' ? x.verdict : null,
    score: Number.isFinite(+x?.score) ? Math.max(1, Math.min(10, Math.round(+x.score))) : null,
    error: x?.error ? String(x.error).slice(0, 200) : null,
    looks_like: x?.looks_like ? String(x.looks_like).slice(0, 300) : undefined,
    problems: Array.isArray(x?.problems) ? [...x.problems].sort((a, b) => (b?.severity === 'major') - (a?.severity === 'major')).slice(0, 12).map(p => ({
      view: p?.view ? String(p.view).slice(0, 80) : undefined, part: String(p?.part || '').slice(0, 80), problem: String(p?.problem || '').slice(0, 200),
      evidence: p?.evidence ? String(p.evidence).slice(0, 120) : undefined, severity: p?.severity === 'major' ? 'major' : 'minor',
    })).filter(p => p.problem) : undefined,
    summary: x?.summary ? String(x.summary).slice(0, 400) : undefined,
  })).filter(x => x.by);
  const answered = reviews.filter(x => !x.error && x.verdict);
  const ready_votes = Number.isFinite(+r.ready_votes) ? Math.max(0, Math.min(3, Math.round(+r.ready_votes)))
    : answered.filter(x => x.verdict === 'ready').length;
  const all_answered = answered.length === 3;
  const sha = typeof r.sha256 === 'string' && /^[0-9a-f]{64}$/.test(r.sha256) ? r.sha256
    : (typeof r.glb_sha256 === 'string' && /^[0-9a-f]{64}$/.test(r.glb_sha256) ? r.glb_sha256 : null);
  // Edgar 2026-12-04: a gate, not a 2-of-3 vote (review-gate.mjs). Records without source photos and renders are incomplete.
  for (const x of reviews) { const src = (Array.isArray(r.reviews) ? r.reviews : []).find(y => String(y?.by || '') === x.by);
    x.missing_references = Array.isArray(src?.missing_references) ? src.missing_references.map(s => String(s).slice(0, 200)).slice(0, 10) : []; }
  const gate = decide(reviews.map(x => ({ ...x, error: x.error || (x.verdict ? null : 'no structured answer') })),
    { sha256: sha, sources: Array.isArray(r.inputs?.sources) ? r.inputs.sources.length : 0, renders: Array.isArray(r.inputs?.renders) ? r.inputs.renders.length : 0 });
  return {
    at: typeof r.at === 'string' ? r.at.slice(0, 40) : null,
    sha256: sha,
    ready_votes, all_answered,
    inputs: { sources: (Array.isArray(r.inputs?.sources) ? r.inputs.sources : []).slice(0, 12).map(x => String(x).slice(0, 100)),
      renders: (Array.isArray(r.inputs?.renders) ? r.inputs.renders : []).slice(0, 12).map(x => String(x).slice(0, 100)) },
    status: gate.status, reasons: gate.reasons.slice(0, 8),
    passed: gate.passed,
    reviews,
  };
}

async function readJob(id) { return JSON.parse(await readFile(join(GEN_DIR, id, 'job.json'), 'utf8')); }
async function saveJob(job) { const p = join(GEN_DIR, job.id, 'job.json'); await writeFile(p + '.tmp', JSON.stringify(job, null, 1)); await rename(p + '.tmp', p); }
const publicJob = j => ({ id: j.id, name: j.name, kind: j.kind, status: j.status, created: j.created, updated: j.log?.length ? j.log[j.log.length - 1].at : j.created, finished: j.finished || null, error: historicalIntakeMessage(j) || j.error || null, nogpu: j.nogpu || 0, poll_error: j.poll_error ? String(j.poll_error).slice(0, 200) : null, est: j.est,
  images: j.images, prompt: j.prompt || null, recipe: rodinCharacterRecipe(j), model: j.model ? `/api/gen/file?id=${j.id}&f=model.glb` : null, bytes: j.bytes || null,
  // builds started from the Uploads screen (builds.mjs): the owner's own words and the builder's progress
  route: j.route || 'replicate', instruction: j.instruction || null, purpose: j.purpose || null, step: j.step || null, cost: j.cost ?? null, size: j.size || null, engine: j.engine || null, summary: j.summary || null, photo_reason: j.photo_reason || null, understood_by: j.understood_by || null, faces: j.faces || null, views: j.views ? Object.keys(j.views) : null, from_words: !!j.from_words, private: !!j.private, capture: j.capture || null, flip_photos: j.flip_photos || null, coverage: j.coverage || null, mode: j.mode || null, refs: j.refs ? { by: j.refs.by, cost: j.refs.cost } : null, uploads: Array.isArray(j.inputs) ? j.inputs.map(x => x?.upload).filter(x => typeof x === 'string').slice(0, 300) : null, fine: j.type === 'photogrammetry', nogpu: j.nogpu || 0, started: j.started || j.created,
  // category folder, auto-rig, material master and the owner's Approve / Deny (builds.mjs, 2026-11-29)
  folder: j.folder || null, type: j.type || 'model', sha256: j.sha256 || null, decision: j.decision || null, rig: j.rig || null,
  rigged: j.rigged ? { ...j.rigged, model: j.rigged.file ? `/api/gen/file?id=${j.id}&f=${j.rigged.file}` : null } : null,
  material: j.material ? { ...j.material, files: (j.material.maps || []).map(f => ({ name: f, url: `/api/gen/file?id=${j.id}&f=${f}` })), json: j.files?.['material.json'] ? `/api/gen/file?id=${j.id}&f=material.json` : null } : null,
  parts: j.parts?.file ? { model: `/api/gen/file?id=${j.id}&f=${j.parts.file}`, count: j.parts.count || null, names: j.parts.names || [], spec: j.parts.spec || [], subject: j.parts.subject || null } : null,
  // scan finishing step (Fine builds, 2026-12-08): complete only when ok, for this exact model.glb; raw = the unsmoothed scan
  smoothed: j.smoothed ? { ...j.smoothed, current: !!(j.smoothed.ok && j.smoothed.sha256 === j.sha256), raw: j.smoothed.raw && j.files?.['model_raw.glb'] ? `/api/gen/file?id=${j.id}&f=model_raw.glb` : null,
    // photo-checked finishing (2026-12-10): before/after pictures and the version it replaced (Undo)
    previews: j.files?.['finish_previews.jpg'] ? `/api/gen/file?id=${j.id}&f=finish_previews.jpg&v=${j.files['finish_previews.jpg'].sha256.slice(0, 12)}` : null,
    prev: !!(j.prev?.sha256 && j.files?.['model_prev.glb']) } : null,
  // optional clean-quads copy (tools/pipeline/mf_postprocess.py --keep-shape); current = made from the model as it is now
  retopo: j.retopo ? { ...j.retopo, current: !!(j.retopo.ok && j.retopo.source_sha256 === j.sha256 && j.files?.['model_retopo.glb']),
    model: j.retopo.ok && j.files?.['model_retopo.glb'] ? `/api/gen/file?id=${j.id}&f=model_retopo.glb&v=${j.files['model_retopo.glb'].sha256.slice(0, 12)}` : null } : null,
  characterWorker: j.characterWorker ? { state: j.characterWorker.state, attempts: j.characterWorker.attempts || [],
    gpuInput: j.files?.['gpu_input.png'] ? '/api/gen/file?id=' + j.id + '&f=gpu_input.png' : null } : null,
  review: j.review ? publicReview(j.review) : null });

const outputs = o => Array.isArray(o) ? o : typeof o === 'string' ? [o] : o && typeof o === 'object' ? Object.values(o).flat() : [];
async function refresh(job) { // poll Replicate for a running job; download the GLB when it is done
  if (job.route === 'gpu' || !['starting', 'processing'].includes(job.status) || !token()) return job; // GPU builds report back by themselves
  if (Date.now() - (job.checked || 0) < 4000) return job;
  job.checked = Date.now();
  try {
    const p = await rep('GET', '/predictions/' + job.prediction);
    job.status = p.status;
    if (p.status === 'succeeded') {
      const urls = outputs(p.output).filter(u => typeof u === 'string' && (/^https:\/\//.test(u) || (API.startsWith('http://127.0.0.1:') && u.startsWith('http://127.0.0.1:')))); // http only for the offline test
      const u = urls.find(x => x.split('?')[0].toLowerCase().endsWith('.glb')) || urls[0];
      if (!u) { job.status = 'failed'; job.error = 'the run finished but returned no model file'; }
      else {
        const r = await fetch(u); if (!r.ok) throw new Error('download ' + r.status);
        const dest = join(GEN_DIR, job.id, 'model.glb');
        await pipeline(r.body, createWriteStream(dest + '.part')); await rename(dest + '.part', dest);
        job.model = 'model.glb'; job.bytes = (await stat(dest)).size;
      }
      job.finished = new Date().toISOString();
    } else if (p.status === 'failed' || p.status === 'canceled') { job.error = String(p.error || p.status).slice(0, 300); job.finished = new Date().toISOString(); }
  } catch (e) { job.poll_error = String(e.message || e).slice(0, 200); }
  await saveJob(job); return job;
}

async function listJobs() {
  let ids = []; try { ids = (await readdir(GEN_DIR)).filter(n => ID.test(n)); } catch { return []; }
  const out = [];
  for (const id of ids.sort().reverse()) { try { out.push(publicJob(await refresh(await readJob(id)))); } catch {} }
  return out;
}

async function body(req) {
  let n = 0; const parts = [];
  for await (const c of req) { n += c.length; if (n > MAX_BODY) throw Object.assign(new Error('too large'), { code: 413 }); parts.push(c); }
  return JSON.parse(Buffer.concat(parts).toString('utf8') || '{}');
}

async function start(req) {
  let b; try { b = await body(req); } catch (e) { return [e.code || 400, { error: e.code === 413 ? 'images are too large (25 MB in all)' : 'bad request' }]; }
  const imgs = Array.isArray(b.images) ? b.images : [];
  if (!imgs.length || imgs.length > MAX_IMG) return [400, { error: `pick 1 to ${MAX_IMG} images` }];
  const bufs = [];
  for (const d of imgs) { const m = /^data:image\/jpeg;base64,([A-Za-z0-9+/=]+)$/.exec(String(d)); const buf = m && Buffer.from(m[1], 'base64');
    if (!buf || buf.length < 100 || buf[0] !== 0xff || buf[1] !== 0xd8) return [400, { error: 'images must be JPEG (the page converts them)' }]; bufs.push(buf); }
  const kind = KINDS[b.kind] ? b.kind : null; if (!kind) return [400, { error: 'pick character, vehicle or object' }];
  const name = String(b.name || '').replace(/[^\w .,'()-]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60) || 'New model';
  const prompt = String(b.prompt || '').replace(/[\u0000-\u001f]+/g, ' ').trim().slice(0, 400);
  { const { moderate, blockAndRemove } = await import('./moderation.mjs');   // content safety (2026-12-10): the pictures and words, before any builder sees them
    const c = await moderate({ texts: [name, prompt], images: bufs.map(buf => ({ buf, mime: 'image/jpeg' })) });
    if (c.status === 'flagged') { await blockAndRemove({ what: 'Make a 3D model pictures', flag: c }); return [422, { error: 'Not allowed in ModelForge: this was flagged as inappropriate and has been removed. The owner can see the record on the Uploads page.', blocked: true }]; } }
  if (!token()) { // Rodin stays dormant until REPLICATE_API_TOKEN is set; the GPU builder takes the run
    if (!b.confirm || b.confirm.route !== 'gpu') return [409, { error: 'confirm on screen first', quote: await quote() }];
    const { createFromImages } = await import('./builds.mjs');
    const [code, out] = await createFromImages({ images: bufs, kind, name: String(b.name || '').trim() ? name : '', prompt, privateBuild: b.private === true });
    return [code, { ...out, quote: await quote() }];
  }
  if (!b.confirm || b.confirm.est !== EST) return [409, { error: 'confirm the cost on screen first', quote: await quote() }];
  if (busy) return [429, { error: 'another run is starting, try again in a few seconds' }];
  busy = true;
  try {
    await mkdir(GEN_DIR, { recursive: true });
    const L = await ledger(), s = spent(L);
    if (s + EST > CAP + 1e-9) return [402, { error: `REFUSED: spend so far $${s.toFixed(2)} + this run $${EST.toFixed(2)} would pass the $${CAP.toFixed(2)} cap. Nothing was run.`, quote: await quote() }];
    if (effortSpent(L) + EST > EFFORT_CAP + 1e-9) return [402, { error: `REFUSED: effort spend since ${EFFORT_SINCE} $${effortSpent(L).toFixed(2)} + this run $${EST.toFixed(2)} would pass the $${EFFORT_CAP.toFixed(2)} effort cap. Nothing was run.`, quote: await quote() }];
    if (b.confirm.spent !== s) return [409, { error: 'the spend changed since you confirmed; check the new total and confirm again', quote: await quote() }];
    const id = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z') + '-' + randomBytes(3).toString('hex');
    const dir = join(GEN_DIR, id); await mkdir(dir);
    let providerImages = bufs;
    if (kind === 'character' && b.private !== true) {
      const client = await configuredTurnaroundClient();
      if (client) {
        const originals = [];
        try {
          for (const [i, buf] of bufs.entries()) {
            const source = join(dir, `turnaround_source_${i}.jpg`);
            await writeFile(source, buf, { mode: 0o600, flag: 'wx' }); originals.push(source);
          }
          const crop = await firstTurnaroundCrop(id, originals, client);
          const cropJpeg = join(dir, 'turnaround_crop.jpg');
          if (crop && await writeTurnaroundJpeg(crop.path, cropJpeg))
            providerImages = replaceRodinCharacterView(bufs, crop.index, await readFile(cropJpeg));
          await unlink(cropJpeg).catch(() => {});
        } catch {
          // The original request remains usable if optional preprocessing fails.
        } finally {
          await Promise.all(originals.map(path => unlink(path).catch(() => {})));
        }
      }
    }
    for (let i = 0; i < providerImages.length; i++) await writeFile(join(dir, `input_${i}.jpg`), providerImages[i]);
    const urls = [];
    for (let i = 0; i < providerImages.length; i++) { const fd = new FormData(); fd.append('content', new Blob([providerImages[i]], { type: 'image/jpeg' }), `${id}_${i}.jpg`);
      urls.push((await rep('POST', '/files', fd)).urls.get); }
    const input = { images: urls, tier: 'Gen-2', quality: 'high', material: 'PBR', mesh_mode: KINDS[kind].mesh_mode, geometry_file_format: 'glb', tapose: KINDS[kind].tapose, ...(prompt ? { prompt } : {}) };
    // Ledger first: the run counts against the cap the moment it is sent, even if the server stops right after.
    L.cap = CAP; L.prior = L.prior || PRIOR; L.runs.push({ id, model: 'hyper3d/rodin', est: EST, at: new Date().toISOString(), confirmed_on_screen: true }); await writeFile(join(GEN_DIR, 'spend.json'), JSON.stringify(L, null, 1));
    let p;
    try { p = await rep('POST', '/models/hyper3d/rodin/predictions', { input }); }
    catch (e) { L.runs.pop(); await writeFile(join(GEN_DIR, 'spend.json'), JSON.stringify(L, null, 1)); throw e; } // not started, not charged
    L.runs[L.runs.length - 1].prediction = p.id; await writeFile(join(GEN_DIR, 'spend.json'), JSON.stringify(L, null, 1));
    const job = { id, name, kind, prompt, status: p.status || 'starting', prediction: p.id, created: new Date().toISOString(), est: EST, images: providerImages.map((_, i) => `/api/gen/file?id=${id}&f=input_${i}.jpg`), input: { ...input, images: providerImages.length } };
    await saveJob(job);
    return [200, { ok: true, job: publicJob(job), quote: await quote() }];
  } catch (e) { return [502, { error: String(e.message || e).slice(0, 300) }]; }
  finally { busy = false; }
}

async function sendFile(req, res, id, f, security) {
  if (!ID.test(id || '') || !FILE.test(f || '')) { res.writeHead(404, security); return res.end('Not found'); }
  const file = join(GEN_DIR, id, f);
  try { const st = await stat(file);
    res.writeHead(200, { ...security, 'Content-Type': f.endsWith('.glb') ? 'model/gltf-binary' : f.endsWith('.json') ? 'application/json' : f.endsWith('.png') ? 'image/png' : f.endsWith('.webp') ? 'image/webp' : 'image/jpeg', 'Content-Length': st.size, 'Cache-Control': 'private, max-age=86400', 'Content-Security-Policy': "default-src 'none'" });
    if (req.method === 'HEAD') return res.end(); await pipeline(createReadStream(file), res);
  } catch { if (!res.headersSent) { res.writeHead(404, security); res.end('Not found'); } }
}

// Called by server.mjs after sign-in is checked. Returns true when it handled the request.
export async function handleGen(req, res, url, { json, security }) {
  const path = url.pathname;
  if (path === '/api/gen/quote' && req.method === 'GET') { json(res, 200, await quote()); return true; }
  if (path === '/api/gen/jobs' && req.method === 'GET') { const all = await listJobs(), fake = url.searchParams.get('fake') || '';
    json(res, 200, { jobs: [...await withStall(all.filter(j => j.route !== 'gpu'), 'replicate', { fake }), ...await withStall(all.filter(j => j.route === 'gpu'), 'gpu', { fake })].sort((a, b) => (b.id > a.id) - (b.id < a.id)), quote: await quote() }); return true; }
  if (path === '/api/gen/jobs' && req.method === 'POST') { const [code, out] = await start(req); json(res, code, out); return true; }
  if (path === '/api/gen/file' && (req.method === 'GET' || req.method === 'HEAD')) { await sendFile(req, res, url.searchParams.get('id'), url.searchParams.get('f'), security); return true; }
  return false;
}
export const GEN = { EST, CAP, EFFORT_CAP, EFFORT_SINCE, PRIOR, KINDS };
export { GEN_DIR, ID, readJob, saveJob, publicJob };
