// Builds started from the Uploads screen: the owner types what to make ("make a buffalo for the forest maps"), picks
// photos, and ModelForge itself starts the work. No Claude thread is involved.
//
// How a build runs (no secret is stored in the app):
//   1. POST /api/builds saves the instruction and the photos as a model job (same store as Make a 3D model, so it
//      shows on the Models page and opens in the Workbench). Status: queued.
//   2. The GitHub workflow .github/workflows/app-builds.yml signs in to the app with its GitHub identity token,
//      collects queued builds, and runs each on the owner-approved RunPod GPU (Hunyuan3D-2, textured, ~$0.05-0.40,
//      inside the $10/month GPU cap). It reports progress (building) and posts the finished GLB back.
//      If MF_GITHUB_TOKEN is set on the server the workflow is started at once; otherwise its hourly run picks it up.
//   3. The result is saved as model.glb in the job: Models page "Made" list and /workbench/?model=job-<id>.
import { randomBytes } from 'node:crypto';
import { readFile, writeFile, mkdir, readdir, stat, rename, copyFile, unlink } from 'node:fs/promises';
import { createReadStream, createWriteStream } from 'node:fs';
import { pipeline } from 'node:stream/promises';
import { join, extname } from 'node:path';
import { GEN_DIR, ID, readJob, saveJob, publicJob } from './gen.mjs';
import { verifyActionsToken } from './issues.mjs';

const UPLOAD_DIR = process.env.MF_UPLOAD_DIR || '/data/uploads';
const REPO = process.env.MF_GITHUB_REPO || 'edgarbirlew-source/birco-modelforge';
const WORKFLOW = 'app-builds.yml';
const MAX_PHOTOS = 5, MAX_GLB = 80 * 1024 * 1024;
const PHOTO = { '.jpg': 'jpg', '.jpeg': 'jpg', '.png': 'png', '.webp': 'webp' };
export const GPU = { est: '0.05 to 0.40', cap: 10 }; // owner-approved RunPod GPU, $10/month cap (2026-11-03)

/* ---------- reading the instruction ---------- */
const KIND_WORDS = {
  creature: /\b(animal|creature|buffalo|bison|deer|elk|moose|bear|wolf|coyote|fox|horse|cow|bull|ox|goat|sheep|pig|boar|dog|cat|lion|tiger|elephant|giraffe|zebra|rhino|hippo|camel|kangaroo|dinosaur|dino|t-?rex|raptor|bird|eagle|hawk|owl|duck|chicken|fish|shark|whale|dolphin|snake|lizard|crocodile|alligator|turtle|frog|monkey|gorilla|rabbit|squirrel|raccoon|beaver|antelope|longhorn|mammoth)s?\b/i,
  vehicle: /\b(car|truck|pickup|van|bus|suv|sedan|coupe|jeep|tractor|bike|motorcycle|atv|boat|plane|jet|helicopter|tank|trailer|wagon)s?\b/i,
  building: /\b(house|barn|shed|building|cabin|garage|church|tower|shop|store|station|warehouse|silo|lighthouse)s?\b/i,
  scenery: /\b(tree|rock|boulder|bush|shrub|cactus|fence|sign|pole|bridge|stump|log|plant|flower)s?\b/i,
  character: /\b(person|man|woman|kid|driver|rider|character|figure|statue)s?\b/i,
};
// Typical full-grown size, longest horizontal length in metres, so a creature arrives at a believable scale.
// A typical value, not a measurement of the animal in the photos; the Workbench can rescale it.
const SIZES = { buffalo: 3.0, bison: 3.0, moose: 3.0, elk: 2.4, deer: 1.8, bear: 2.0, wolf: 1.5, coyote: 1.2, fox: 0.9, horse: 2.4,
  cow: 2.5, bull: 2.7, ox: 2.7, longhorn: 2.7, goat: 1.3, sheep: 1.3, pig: 1.5, boar: 1.5, dog: 0.9, cat: 0.5, lion: 2.5, tiger: 2.8,
  elephant: 6.0, giraffe: 4.5, zebra: 2.4, rhino: 3.8, hippo: 4.0, camel: 3.0, kangaroo: 1.6, alligator: 3.5, crocodile: 4.0,
  turtle: 0.5, rabbit: 0.4, squirrel: 0.4, raccoon: 0.8, beaver: 1.0, antelope: 1.6, mammoth: 5.5 };

const titleCase = s => s.replace(/\b[a-z]/g, c => c.toUpperCase());
export function readInstruction(text) {
  const t = String(text || '').replace(/[\u0000-\u001f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 600);
  let rest = t.replace(/^(please\s+)?(can you\s+|could you\s+|i want( you)? to\s+|i need( you)? to\s+|let'?s\s+)?/i, '')
    .replace(/^(make|build|create|model|generate|turn (these|this|them|it) into|do)\s+(me\s+|us\s+)?/i, '')
    .replace(/^(a|an|the|some|one|another)\s+/i, '');
  let purpose = null;
  const m = /\s+(for|to use (on|in|for)|to go (on|in))\s+(the\s+)?(.+)$/i.exec(rest);
  if (m) { purpose = m[5].replace(/[.!]+$/, ''); rest = rest.slice(0, m.index); }
  const subject = rest.split(/\s+(from|with|using|out of|based on|like)\s+|[,.;!]/i)[0].replace(/\b(3d|model|of|from these|photos?|pictures?)\b/gi, ' ').replace(/\s+/g, ' ').trim();
  const name = titleCase(subject.split(' ').slice(0, 6).join(' ')).replace(/[^\w .,'()-]+/g, ' ').trim().slice(0, 60) || 'New model';
  const kind = Object.keys(KIND_WORDS).find(k => KIND_WORDS[k].test(subject)) || Object.keys(KIND_WORDS).find(k => KIND_WORDS[k].test(t)) || 'object';
  const sizeWord = Object.keys(SIZES).find(w => new RegExp('\\b' + w + 's?\\b', 'i').test(subject));
  return { instruction: t, name, kind, purpose, size: sizeWord ? { length_m: SIZES[sizeWord], basis: `typical full-grown ${sizeWord}, not measured` } : null };
}

/* ---------- understanding the instruction with Claude (owner's ANTHROPIC_API_KEY on the server) ----------
   Reads the owner's words and looks at the photos, so it can name the model, say what kind it is, give a typical real
   size, and pick the photo the 3D builder should use (one clear view of the whole subject). The key stays on the
   server: it is never logged, stored with the build, or sent to the page. Without a key, or if the call fails, the
   word reader above is used and the build still runs. */
const KINDS = ['creature', 'vehicle', 'building', 'scenery', 'character', 'object'];
const UNDERSTAND_SCHEMA = { type: 'object', additionalProperties: false,
  required: ['name', 'kind', 'purpose', 'length_m', 'size_basis', 'best_photo', 'photo_reason', 'summary'],
  properties: {
    name: { type: 'string', description: 'Short model name, 1 to 4 words, title case, e.g. "Buffalo"' },
    kind: { type: 'string', enum: KINDS },
    purpose: { type: 'string', description: 'Where or how it will be used, from the owner\'s words, or empty' },
    length_m: { type: 'number', description: 'Typical real length of the longest horizontal side in metres, or 0 if unknown' },
    size_basis: { type: 'string', description: 'Why that length, e.g. "typical adult male American bison"' },
    best_photo: { type: 'integer', description: 'Index (0-based) of the photo that shows the whole subject most clearly from a side or three-quarter view' },
    photo_reason: { type: 'string' },
    summary: { type: 'string', description: 'One plain sentence telling the owner what ModelForge will make' },
  } };
let anthropic = null;
export async function client() {
  if (!process.env.ANTHROPIC_API_KEY) return null;
  if (!anthropic) { const { default: Anthropic } = await import('@anthropic-ai/sdk'); anthropic = new Anthropic({ timeout: 45_000, maxRetries: 1 }); }
  return anthropic;
}
const MEDIA = { jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp' };
export async function understand(text, photos = []) {
  const base = readInstruction(text);
  const c = await client().catch(() => null); if (!c) return { ...base, by: 'word reader' };
  try {
    const images = [];
    for (const p of photos.slice(0, MAX_PHOTOS)) { const b = await readFile(p.file); if (b.length <= 4.5 * 1024 * 1024) images.push({ type: 'image', source: { type: 'base64', media_type: MEDIA[p.ext], data: b.toString('base64') } }); else images.push(null); }
    const content = [];
    images.forEach((im, i) => { content.push({ type: 'text', text: `Photo ${i}:` }); content.push(im || { type: 'text', text: '(too large to show)' }); });
    content.push({ type: 'text', text: `The owner typed: "${base.instruction}"` });
    const r = await c.beta.messages.create({
      model: 'claude-opus-5-5', max_tokens: 4000, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
      output_config: { effort: 'low', format: { type: 'json_schema', schema: UNDERSTAND_SCHEMA } },
      system: 'You read build requests for ModelForge, a photo-to-3D modelling app for a racing game. The owner types what to make and uploads reference photos. ' +
        'Work out what to make, what kind it is, the typical real size of a full-grown example, and which single photo a single-image 3D generator should use. ' +
        'Prefer a photo with the whole subject in view, little cut off, from the side or a three-quarter angle, with the subject large and clear of other objects.',
      messages: [{ role: 'user', content }],
    });
    if (r.stop_reason === 'refusal') throw new Error('declined');
    const t = r.content.find(b => b.type === 'text'); const o = JSON.parse(t.text);
    const best = Number.isInteger(o.best_photo) && o.best_photo >= 0 && o.best_photo < photos.length ? o.best_photo : 0;
    return { instruction: base.instruction, name: String(o.name || base.name).replace(/[^\w .,'()-]+/g, ' ').trim().slice(0, 60) || base.name,
      kind: KINDS.includes(o.kind) ? o.kind : base.kind, purpose: String(o.purpose || '').slice(0, 120) || base.purpose,
      size: o.length_m > 0 && o.length_m < 500 ? { length_m: +(+o.length_m).toFixed(2), basis: String(o.size_basis || 'typical size').slice(0, 160) + ', not measured' } : base.size,
      best_photo: best, photo_reason: String(o.photo_reason || '').slice(0, 200), summary: String(o.summary || '').slice(0, 300), by: 'Claude' };
  } catch (e) { console.log('mf-build understand fell back to the word reader: ' + String(e?.status || e?.name || 'error')); return { ...base, by: 'word reader' }; }
}

/* ---------- helpers ---------- */
const storedUpload = name => (/^[0-9TZ-]+_[A-Za-z0-9._-]+$/.test(name || '') && !name.endsWith('.meta.json')) ? join(UPLOAD_DIR, name) : null;
const newId = () => new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z') + '-' + randomBytes(3).toString('hex');
async function body(req, max = 64 * 1024) {
  let n = 0; const parts = [];
  for await (const c of req) { n += c.length; if (n > max) throw Object.assign(new Error('too large'), { code: 413 }); parts.push(c); }
  return JSON.parse(Buffer.concat(parts).toString('utf8') || '{}');
}
const now = () => new Date().toISOString();
async function gpuJobs() {
  let ids = []; try { ids = (await readdir(GEN_DIR)).filter(n => ID.test(n)); } catch { return []; }
  const out = []; for (const id of ids.sort().reverse()) { try { const j = await readJob(id); if (j.route === 'gpu') out.push(j); } catch {} }
  return out;
}
async function dispatch() { // start the builder at once when the owner has given ModelForge a GitHub token; otherwise the hourly run picks it up
  const tok = process.env.MF_GITHUB_TOKEN; if (!tok) return false;
  try {
    const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, { method: 'POST',
      headers: { Authorization: 'Bearer ' + tok, Accept: 'application/vnd.github+json', 'Content-Type': 'application/json', 'User-Agent': 'modelforge-app' }, body: JSON.stringify({ ref: 'main' }) });
    return r.status === 204;
  } catch { return false; }
}
function nextRunNote(started) {
  if (started) return 'The builder is starting now.';
  const d = new Date(), m = d.getUTCMinutes(); const wait = m < 17 ? 17 - m : 77 - m;
  return `The builder checks for new work every hour; next check in about ${wait} minutes.`;
}

/* ---------- create a build from uploaded photos ---------- */
/* Polygon count (2026-11-28, Edgar: "How can I manually type in the polygon count?"): the triangles the GPU builder
   keeps, from the Uploads box or typed in the words ("at 300k triangles", "100,000 polygons"). 10,000 to 400,000. */
export const FACES = { min: 10_000, max: 400_000, standard: 150_000 };
export function facesOf(v, text = '') {
  let n = Number(String(v ?? '').replace(/[\s,_]/g, ''));
  if (!(n > 0)) { const m = String(text).match(/(\d[\d,.]*)\s*(k|thousand)?\s*(?:triangles|tris|polygons|polys|faces|poly)\b/i); if (m) n = parseFloat(m[1].replace(/,/g, '')) * (m[2] ? 1000 : 1); }
  return n > 0 ? Math.round(Math.min(FACES.max, Math.max(FACES.min, n))) : null;
}
export async function createBuild({ instruction, uploads, faces }) {
  if (!readInstruction(instruction).instruction) return [400, { error: 'Type what ModelForge should make, for example "make a buffalo for the forest maps".' }];
  const names = (Array.isArray(uploads) ? uploads : []).map(String).filter(Boolean);
  const photos = [];
  for (const n of names) { const f = storedUpload(n); const ext = f && PHOTO[extname(n).toLowerCase()]; if (!f || !ext) continue;
    try { await stat(f); photos.push({ file: f, ext, name: n }); } catch {} }
  if (!photos.length) return [400, { error: 'Pick at least one photo (JPEG, PNG or WebP) to build from.' }];
  let use = photos.slice(0, MAX_PHOTOS);
  const r = await understand(instruction, use);
  if (r.best_photo > 0) use = [use[r.best_photo], ...use.filter((_, i) => i !== r.best_photo)]; // the builder uses the first photo
  const id = newId(), dir = join(GEN_DIR, id); await mkdir(dir, { recursive: true });
  const images = [];
  for (const [i, p] of use.entries()) { await copyFile(p.file, join(dir, `input_${i}.${p.ext}`)); images.push(`/api/gen/file?id=${id}&f=input_${i}.${p.ext}`); }
  const started = await dispatch();
  const job = { id, route: 'gpu', engine: 'Hunyuan3D-2 on the ModelForge GPU', name: r.name, kind: r.kind, purpose: r.purpose, instruction: r.instruction, size: r.size,
    understood_by: r.by, summary: r.summary || null, photo_reason: r.photo_reason || null, faces: facesOf(faces, instruction),
    status: 'queued', step: nextRunNote(started), created: now(), attempt: 1, images, inputs: use.map((p, i) => ({ n: i, ext: p.ext, upload: p.name })),
    log: [{ at: now(), text: 'Queued from the Uploads screen' + (started ? '; builder started' : '') }] };
  await saveJob(job);
  console.log('mf-build ' + JSON.stringify({ id, name: job.name, kind: job.kind, photos: use.length, instruction: job.instruction, dispatched: started }));
  return [200, { ok: true, job: publicJob(job), skipped: names.length - use.length }];
}

/* The Models page "Make a 3D model" card (2026-11-28): with no Replicate key its pictures go to the GPU builder too.
   Claude (or the word reader) reads the name and description and picks the clearest picture, which the builder uses. */
const KIND_OF = { character: 'character', vehicle: 'vehicle', object: 'object' };
export async function createFromImages({ images, kind, name, prompt }) {
  const id = newId(), dir = join(GEN_DIR, id); await mkdir(dir, { recursive: true });
  const tmp = []; for (const [i, b] of images.slice(0, MAX_PHOTOS).entries()) { const f = join(dir, `pick_${i}.jpg`); await writeFile(f, b); tmp.push({ file: f, ext: 'jpg' }); }
  const words = [name, prompt].filter(Boolean).join(': ') || 'a ' + kind;
  const r = await understand(/^\s*(make|build|create)\b/i.test(words) ? words : 'make ' + words, tmp);
  const order = r.best_photo > 0 ? [r.best_photo, ...tmp.map((_, i) => i).filter(i => i !== r.best_photo)] : tmp.map((_, i) => i);
  const inputs = [], urls = [];
  for (const [n, i] of order.entries()) { await rename(tmp[i].file, join(dir, `input_${n}.jpg`)); inputs.push({ n, ext: 'jpg', from: 'models-page' }); urls.push(`/api/gen/file?id=${id}&f=input_${n}.jpg`); }
  const started = await dispatch();
  const job = { id, route: 'gpu', engine: 'Hunyuan3D-2 on the ModelForge GPU', name: (name || r.name).slice(0, 60), kind: KIND_OF[kind] || r.kind, purpose: r.purpose, instruction: prompt || r.instruction,
    size: r.size, understood_by: r.by, summary: r.summary || null, photo_reason: r.photo_reason || null, prompt,
    status: 'queued', step: nextRunNote(started), created: now(), attempt: 1, images: urls, inputs,
    log: [{ at: now(), text: 'Queued from the Models page' + (started ? '; builder started' : '') }] };
  await saveJob(job);
  console.log('mf-build ' + JSON.stringify({ id, name: job.name, kind: job.kind, photos: inputs.length, from: 'models-page', dispatched: started }));
  return [200, { ok: true, job: publicJob(job) }];
}

/* A rebuild asked for in Edit with instructions (2026-11-28): the same photos as an earlier photo-built model go back to
   the GPU builder with the owner's words, at twice the face count so finer shapes can come through. The new model
   appears beside the old one; nothing is replaced. Returns the public job, or null when the model has no photos kept. */
export async function rebuildFrom(genId, { instruction, brief }) {
  if (!ID.test(genId || '')) return null;
  let old; try { old = await readJob(genId); } catch { return null; }
  const files = (await readdir(join(GEN_DIR, genId)).catch(() => [])).filter(n => /^input_\d+\.(jpg|png|webp)$/.test(n)).sort().slice(0, MAX_PHOTOS);
  if (!files.length) return null;
  const id = newId(), dir = join(GEN_DIR, id); await mkdir(dir, { recursive: true });
  const inputs = [], images = [];
  for (const [i, n] of files.entries()) { const ext = n.split('.').pop(); await copyFile(join(GEN_DIR, genId, n), join(dir, `input_${i}.${ext}`)); inputs.push({ n: i, ext, from: genId }); images.push(`/api/gen/file?id=${id}&f=input_${i}.${ext}`); }
  const started = await dispatch(), words = String(instruction || '').replace(/\s+/g, ' ').trim().slice(0, 300);
  const job = { id, route: 'gpu', engine: 'Hunyuan3D-2 on the ModelForge GPU', name: String(old.name || 'Model').slice(0, 50) + ' (rebuilt)', kind: old.kind || 'object', purpose: old.purpose || '',
    instruction: words, size: old.size || null, understood_by: 'Claude', summary: String(brief || '').slice(0, 300) || null, rebuild_of: genId, faces: facesOf(null, instruction) || 300000,
    status: 'queued', step: nextRunNote(started), created: now(), attempt: 1, images, inputs,
    log: [{ at: now(), text: 'Rebuild asked for in Edit with instructions' + (started ? '; builder started' : '') }] };
  await saveJob(job);
  console.log('mf-build ' + JSON.stringify({ id, rebuild_of: genId, photos: files.length, dispatched: started }));
  return publicJob(job);
}

/* ---------- routes ---------- */
export async function handleBuilds(req, res, url, { json, send, security, authed, inboxKeyOk }) {
  const p = url.pathname;
  if (p.startsWith('/api/inbox/builds')) { // the app-builds workflow (GitHub Actions identity) or a session holding the inbox key
    const auth = String(req.headers.authorization || '');
    const ok = inboxKeyOk(url.searchParams.get('key')) || (auth.startsWith('Bearer ') && await verifyActionsToken(auth.slice(7), { workflow: WORKFLOW }).catch(() => null));
    if (!ok) return send(res, 403, 'Forbidden');
    if (p === '/api/inbox/builds' && req.method === 'GET') {
      const all = await gpuJobs();
      return json(res, 200, { builds: all.filter(j => j.status === 'queued').map(j => ({ id: j.id, name: j.name, kind: j.kind, purpose: j.purpose, instruction: j.instruction,
        size: j.size, faces: j.faces || null, attempt: j.attempt || 1, photos: (j.inputs || []).map(x => ({ n: x.n, ext: x.ext, url: `/api/inbox/builds/photo?id=${j.id}&n=${x.n}` })) })) });
    }
    if (p === '/api/inbox/builds/photo' && req.method === 'GET') {
      const id = url.searchParams.get('id') || '', n = +url.searchParams.get('n');
      if (!ID.test(id) || !(n >= 0 && n < MAX_PHOTOS)) return send(res, 404, 'Not found');
      let job; try { job = await readJob(id); } catch { return send(res, 404, 'Not found'); }
      const inp = (job.inputs || []).find(x => x.n === n); if (!inp) return send(res, 404, 'Not found');
      const f = join(GEN_DIR, id, `input_${n}.${inp.ext}`);
      try { const st = await stat(f); res.writeHead(200, { ...security, 'Content-Type': 'application/octet-stream', 'Content-Length': st.size }); return await pipeline(createReadStream(f), res); }
      catch { if (!res.headersSent) return send(res, 404, 'Not found'); return; }
    }
    if (p === '/api/inbox/builds/create' && req.method === 'POST') { // a builder (workflow run) queues a build from photos already uploaded
      let b; try { b = await body(req); } catch { return json(res, 400, { error: 'bad request' }); }
      let names = Array.isArray(b.uploads) ? b.uploads : [];
      if (b.match) { const re = String(b.match).toLowerCase(); let all = []; try { all = await readdir(UPLOAD_DIR); } catch {}
        const hits = [];
        for (const n of all.sort()) { if (n.endsWith('.meta.json') || n.endsWith('.part')) continue;
          let meta = {}; try { meta = JSON.parse(await readFile(join(UPLOAD_DIR, n + '.meta.json'), 'utf8')); } catch {}
          if ((meta.note || '').toLowerCase().includes(re) || n.toLowerCase().includes(re)) hits.push(n); }
        names = hits; }
      const [code, out] = await createBuild({ instruction: b.instruction, uploads: names }); return json(res, code, out);
    }
    if (p === '/api/inbox/builds/status' && req.method === 'POST') {
      let b; try { b = await body(req); } catch { return json(res, 400, { error: 'bad request' }); }
      if (!ID.test(b.id || '')) return json(res, 404, { error: 'not found' });
      let job; try { job = await readJob(b.id); } catch { return json(res, 404, { error: 'not found' }); }
      if (job.route !== 'gpu' || job.status === 'succeeded') return json(res, 409, { error: 'not a running build' });
      if (['building', 'failed', 'queued'].includes(b.status)) job.status = b.status;
      if (b.step) job.step = String(b.step).slice(0, 300);
      if (b.status === 'failed') { job.error = String(b.error || b.step || 'the builder stopped').slice(0, 400); job.finished = now(); }
      if (b.cost != null && isFinite(+b.cost)) job.cost = +(+b.cost).toFixed(3);
      if (b.run) job.run = String(b.run).slice(0, 200);
      (job.log ||= []).push({ at: now(), text: job.step || job.status });
      await saveJob(job); return json(res, 200, { ok: true });
    }
    if (p === '/api/inbox/builds/result' && req.method === 'POST') {
      const id = url.searchParams.get('id') || '';
      if (!ID.test(id)) return json(res, 404, { error: 'not found' });
      let job; try { job = await readJob(id); } catch { return json(res, 404, { error: 'not found' }); }
      if (job.route !== 'gpu') return json(res, 409, { error: 'not a build' });
      const len = +req.headers['content-length'] || 0; if (!len || len > MAX_GLB) return json(res, 413, { error: 'model missing or too large' });
      const dest = join(GEN_DIR, id, 'model.glb'); let got = 0, head = null;
      req.on('data', c => { if (!head) head = c.subarray(0, 4); got += c.length; if (got > MAX_GLB) req.destroy(); });
      try { await pipeline(req, createWriteStream(dest + '.part')); } catch { return json(res, 400, { error: 'upload interrupted' }); }
      if (!head || head.toString('latin1') !== 'glTF') { await unlink(dest + '.part').catch(() => {}); return json(res, 400, { error: 'not a GLB file' }); }
      await rename(dest + '.part', dest);
      job.model = 'model.glb'; job.bytes = (await stat(dest)).size; job.status = 'succeeded'; job.finished = now(); job.error = null;
      const cost = url.searchParams.get('cost'); if (cost && isFinite(+cost)) job.cost = +(+cost).toFixed(3);
      const scaled = url.searchParams.get('scaled'); if (scaled) job.size = { ...(job.size || {}), applied: scaled === '1' };
      job.step = 'Ready. Open it in the Workbench.';
      (job.log ||= []).push({ at: now(), text: 'Model received' + (job.cost != null ? ` (GPU cost about $${job.cost})` : '') });
      await saveJob(job); console.log('mf-build-done ' + JSON.stringify({ id, bytes: job.bytes, cost: job.cost }));
      return json(res, 200, { ok: true });
    }
    return send(res, 404, 'Not found');
  }
  // owner routes
  if (!authed(req)) return json(res, 401, { error: 'signed out' });
  if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'bad request' });
  if (p === '/api/builds' && req.method === 'GET') return json(res, 200, { builds: (await gpuJobs()).map(publicJob), gpu: GPU, instant: !!process.env.MF_GITHUB_TOKEN });
  if (p === '/api/builds/read' && req.method === 'GET') return json(res, 200, { ...readInstruction(url.searchParams.get('text')), smart: !!process.env.ANTHROPIC_API_KEY });
  if (p === '/api/builds' && req.method === 'POST') {
    let b; try { b = await body(req); } catch { return json(res, 400, { error: 'bad request' }); }
    const [code, out] = await createBuild(b); return json(res, code, out);
  }
  if (p === '/api/builds/retry' && req.method === 'POST') {
    const id = url.searchParams.get('id') || ''; if (!ID.test(id)) return json(res, 404, { error: 'not found' });
    let job; try { job = await readJob(id); } catch { return json(res, 404, { error: 'not found' }); }
    if (job.route !== 'gpu' || !['failed', 'building'].includes(job.status)) return json(res, 409, { error: 'only a failed or stuck build can be tried again' });
    const started = await dispatch();
    job.status = 'queued'; job.attempt = (job.attempt || 1) + 1; job.error = null; job.finished = null; job.step = nextRunNote(started);
    (job.log ||= []).push({ at: now(), text: 'Tried again by the owner' }); await saveJob(job);
    return json(res, 200, { ok: true, job: publicJob(job) });
  }
  return json(res, 404, { error: 'not found' });
}
