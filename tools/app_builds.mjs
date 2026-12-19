// Runs builds the owner started from the ModelForge app's Uploads screen ("make a buffalo for the forest maps").
// Used by .github/workflows/app-builds.yml; the app is reached with this workflow's GitHub Actions identity token
// (audience modelforge-issues), so no secret is stored in the app. GPU work uses the owner-approved RunPod route
// (engine/gen3d/gpu/runpod_run.py, $100/month cap (raised from $40 by Edgar 2026-11-30), key only in the RUNPOD_API_KEY Actions secret).
//
//   node tools/app_builds.mjs poll    WORK              queue a build from workflow inputs (if any), fetch queued builds + photos
//   node tools/app_builds.mjs prepare WORK GJ RUN       cap check, write GPU jobs (GJ = mf-gen-jobs checkout, RUN = run folder)
//   node tools/app_builds.mjs finish  WORK GJ RUN       copy results to GJ, scale, send the model (or the reason) to the app
//   node tools/app_builds.mjs split   WORK GJ RUN       split each finished one-piece model into named parts (engine/parts),
//                                                       send the split copy back; MF_SPLIT=id,id also splits builds made before
//   node tools/app_builds.mjs resend  WORK GJ           MF_RESEND=id,id re-sends finished GPU results kept on mf-gen-jobs that
//                                                       never reached the app (app down at send time). No GPU, no cost
//   node tools/app_builds.mjs rig     WORK GJ RUN       MF_RIG_IDS=id:quadruped,id:flyer rigs builds made before (CPU, no cost)
//   node tools/app_builds.mjs smooth  WORK           MF_SMOOTH=id,id finishes finished Fine builds again from their raw
//                                                       scan: smoothing + photo check (engine/gen3d/scan_finish.py, CPU, no cost)
//   node tools/app_builds.mjs retopo  WORK              MF_RETOPO=id,id makes an optional clean-quads copy of finished builds
//                                                       (tools/pipeline/mf_postprocess.py --keep-shape, Blender on CPU, no cost);
//                                                       sent beside model.glb as model_retopo.glb, never in its place
//   node tools/app_builds.mjs repreview WORK GJ         re-run derive_pbr.py on existing albedos (CPU, no GPU) and send the
//                                                       cleaned preview sphere to the app. MF_IDS=id,id limits the set.
//
// Workflow inputs added 2026-11-29 (all optional): MF_CATEGORY (folder path shown on the Models page), MF_RIG (humanoid,
// quadruped, flyer or auto: rig the finished model on the runner's CPU with host/rig.mjs, no cost) and MF_MATERIAL
// ("2k, 0.6 m": make a tiling PBR material master instead of a model; GPU base colour + engine/materials/derive_pbr.py).
// Every GPU job, material or model, passes the same monthly cap check in prepare.
import { execFileSync, execFile } from 'node:child_process';
import { tmpdir } from 'node:os';
import { mkdir, writeFile, readFile, readdir, cp, stat, mkdtemp, rm } from 'node:fs/promises';
import { existsSync, appendFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { validCharacterPlan } from '../host/character-worker-plan.mjs';

const APP = process.env.MF_APP_URL || 'https://modelforge-web-production.up.railway.app';
const CAP = +(process.env.GPU_CAP_USD || 100), RESERVE = 0.5; // a build is not started unless $0.50 of the month's cap is left
const [cmd, WORK, GJ, RUN] = process.argv.slice(2);
const RUN_URL = process.env.GITHUB_RUN_ID ? `https://github.com/${process.env.GITHUB_REPOSITORY}/actions/runs/${process.env.GITHUB_RUN_ID}` : null;

let tok = null, tokAt = 0;
async function auth() { // GitHub identity tokens are short-lived: a fresh one every 4 minutes (a part split runs 30+ minutes)
  if (!tok || Date.now() - tokAt > 4 * 60e3) {
    tokAt = Date.now();
    const r = await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=modelforge-issues', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } });
    if (!r.ok) throw new Error('id token ' + r.status); tok = (await r.json()).value;
  }
  return { Authorization: 'Bearer ' + tok };
}
// The app is sometimes briefly down (a redeploy answers 502 "Application failed to respond"): retry those and network
// errors a few times, so one blip does not lose a finished (paid) GPU result.
const BUSY = new Set([502, 503, 504]);
async function app(path, opts = {}, tries = +(process.env.MF_APP_TRIES || 5)) {
  for (let i = 1; ; i++) {
    let r = null, err = null;
    const h = { ...(await auth()), ...(opts.headers || {}) }; // a missing identity token is not a blip: no retry
    try { r = await fetch(APP + path, { ...opts, headers: h }); } catch (e) { err = e; }
    if (r && r.ok) return r;
    const why = r ? path.split('?')[0] + ' -> ' + r.status + ' ' + (await r.text()).slice(0, 200) : path.split('?')[0] + ' -> ' + (err?.message || err);
    if (i >= tries || (r && !BUSY.has(r.status))) throw new Error(why);
    const wait = +(process.env.MF_APP_RETRY_MS || 15e3) * i;
    console.log('app busy, retrying in', Math.round(wait / 1e3), 's:', why.slice(0, 120));
    await new Promise(ok => setTimeout(ok, wait));
  }
}
const status = (id, body) => app('/api/inbox/builds/status', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, run: RUN_URL, ...body }) })
  .catch(e => console.log('status not sent for', id, e.message));
const out = (k, v) => process.env.GITHUB_OUTPUT && appendFileSync(process.env.GITHUB_OUTPUT, `${k}=${v}\n`);
const jobName = b => `app_${b.id.replace(/[^\w-]/g, '_')}_a${b.attempt || 1}`;
const builds = async () => { try { return JSON.parse(await readFile(join(WORK, 'builds.json'), 'utf8')); } catch { return []; } };

async function poll() {
  await mkdir(WORK, { recursive: true });
  const faces = process.env.MF_FACES || undefined, extra = { category: process.env.MF_CATEGORY || undefined, rig: process.env.MF_RIG || undefined, material: process.env.MF_MATERIAL || undefined };
  if (process.env.MF_INSTRUCTION && process.env.MF_MATCH) { // a builder queues a build from photos already uploaded
    const r = await app('/api/inbox/builds/create', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: process.env.MF_INSTRUCTION, match: process.env.MF_MATCH, faces, ...extra }) });
    console.log('queued', JSON.stringify((await r.json()).job?.id));
  } else if (process.env.MF_INSTRUCTION && process.env.MF_PHOTOS) { // photos the owner sent in chat, kept in a folder on the mf-gen-jobs branch
    const gh = { Authorization: 'Bearer ' + process.env.GITHUB_TOKEN, 'User-Agent': 'modelforge-app-builds' }, repo = process.env.GITHUB_REPOSITORY;
    const dir = String(process.env.MF_PHOTOS).replace(/[^\w./-]/g, '').replace(/\.\./g, '');
    let ref = process.env.MF_PHOTOS_REF || process.env.GITHUB_REF_NAME || 'mf-gen-jobs', ls = await (await fetch(`https://api.github.com/repos/${repo}/contents/${dir}?ref=${encodeURIComponent(ref)}`, { headers: gh })).json();
    if (!Array.isArray(ls)) { ref = 'mf-gen-jobs'; ls = await (await fetch(`https://api.github.com/repos/${repo}/contents/${dir}?ref=mf-gen-jobs`, { headers: gh })).json(); }
    const photos = [];
    for (const f of (Array.isArray(ls) ? ls : []).filter(f => /\.(jpe?g|png|webp)$/i.test(f.name)).sort((a, b) => a.name.localeCompare(b.name)).slice(0, 16)) {
      const r = await fetch(`https://api.github.com/repos/${repo}/contents/${f.path}?ref=${encodeURIComponent(ref)}`, { headers: { ...gh, Accept: 'application/vnd.github.raw' } });
      photos.push({ name: f.name, ext: f.name.split('.').pop().toLowerCase().replace('jpeg', 'jpg'), data: Buffer.from(await r.arrayBuffer()).toString('base64') });
    }
    if (!photos.length) throw new Error('no photos in ' + dir);
    const r = await app('/api/inbox/builds/create', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: process.env.MF_INSTRUCTION, photos, faces, note: process.env.MF_NOTE || '', ...extra }) });
    const j = await r.json(); console.log('queued', JSON.stringify(j.job?.id), photos.length, 'photos', JSON.stringify(j.job?.views || null));
  } else if (process.env.MF_INSTRUCTION) { // words alone: the app looks the subject up, draws front/side/back views, then queues the build
    const r = await app('/api/inbox/builds/create', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instruction: process.env.MF_INSTRUCTION, faces, ...extra }) });
    const j = await r.json(); console.log('queued from words', JSON.stringify(j.job?.id), j.job?.status || JSON.stringify(j));
  }
  if (process.env.MF_QUEUE_ONLY) return; // the queue job only adds the build; the one-at-a-time build job collects it
  const { builds: list } = await (await app('/api/inbox/builds')).json();
  // oldest first, at most MF_TAKE (default 6) per run, built side by side; builds whose name has a word from MF_FIRST or the repo file
  // .github/app-builds-first.txt (comma or line separated) jump the queue, so the owner's priority holds for scheduled runs too
  let words = process.env.MF_FIRST || ''; try { if (!words) words = await readFile(new URL('../.github/app-builds-first.txt', import.meta.url), 'utf8'); } catch {}
  const first = words.toLowerCase().split(/[,\n]/).map(w => w.trim()).filter(w => w && !w.startsWith('#'));
  const hit = b => first.some(w => (b.name || '').toLowerCase().includes(w));
  const order = list.slice().reverse(), n = Math.max(1, Math.min(8, +(process.env.MF_TAKE || 6)));
  const take = [...order.filter(hit), ...order.filter(b => !hit(b))].slice(0, n);
  for (const b of take) {
    const d = join(WORK, b.id); await mkdir(d, { recursive: true });
    for (const p of b.photos) await writeFile(join(d, `photo_${p.n}.${p.ext}`), Buffer.from(await (await app(p.url)).arrayBuffer()));
  }
  await writeFile(join(WORK, 'builds.json'), JSON.stringify(take, null, 1));
  console.log(take.length + ' queued build(s): ' + take.map(b => b.private ? `private build (${b.id})` : `${b.name} (${b.id})`).join(', '));   // Actions logs are public
  out('count', take.length);
}

async function monthSpend() {
  const month = new Date().toISOString().slice(0, 7); let usd = 0;
  for (const j of await readdir(join(GJ, 'jobs')).catch(() => [])) {
    const f = join(GJ, 'jobs', j, 'gpu_attempts.jsonl'); if (!existsSync(f)) continue;
    for (const l of (await readFile(f, 'utf8')).split('\n')) { try { const r = JSON.parse(l); if ((r.finished_utc || '').startsWith(month)) usd += r.cost_usd_estimate || 0; } catch {} }
  }
  return +usd.toFixed(2);
}

async function prepare() {
  const list = await builds(); let spent = await monthSpend(); console.log(`GPU spend this month $${spent} of $${CAP}`);
  await mkdir(RUN, { recursive: true }); const ready = [];
  for (const b of list) {
    const need = b.type === 'photogrammetry' ? FINE_RESERVE : RESERVE;
    if (spent + need > CAP) { await status(b.id, { status: 'failed', error: `Not started: the GPU builder has used $${spent.toFixed(2)} of its $${CAP} monthly cap. Nothing was charged.` }); continue; }
    const name = jobName(b);
    let job;
    try {
      job = gpuJob(b, name);
      if (b.characterPlan?.version === 2) {
        for (const {n,sha256} of b.characterPlan.views) {
          if (createHash('sha256').update(await readFile(join(WORK,b.id,`photo_${n}.jpg`))).digest('hex') !== sha256)
            throw new Error('input mismatch');
        }
      } else if (b.characterPlan && !validCharacterPlan(b.characterPlan, await readFile(join(WORK, b.id, job.images[0])))) throw new Error('input mismatch');
    } catch (error) {
      if (!b.characterPlan) throw error;
      await status(b.id, { status: 'failed', error: 'The worker input did not match the approved character plan. No GPU was started.' });
      continue;
    }
    const photos = job.images;
    // Photos go only to this run's folder, never to the mf-gen-jobs copy: the repository is public and owners' photos
    // (people, children) must never be committed (AGENTS.md privacy rule, 2026-12-06). The kept copy holds job.json.
    for (const dir of [join(GJ, 'jobs', name), join(RUN, name)]) {
      await mkdir(dir, { recursive: true }); if (job.capture_mode && dir === join(RUN, name)) await mkdir(join(dir, 'img'), { recursive: true });
      if (dir === join(RUN, name)) for (const f of photos) await cp(join(WORK, b.id, f), join(dir, job.capture_mode ? 'img' : '', f));   // colmap_mvs reads img/
      if (dir === join(RUN, name) && job.flip_images?.length) { await mkdir(join(dir, 'img_flip'), { recursive: true }); for (const f of job.flip_images) await cp(join(WORK, b.id, f), join(dir, 'img_flip', f)); }   // the object turned over: solved on its own
      await writeFile(join(dir, 'job.json'), JSON.stringify(dir === join(RUN, name) ? job : keptJob(job), null, 1));
    }
    await status(b.id, { status: 'building', step: b.type === 'photogrammetry' ? `Fine build on the GPU from all ${photos.length} photos: working out where the phone was for each photo, measuring depth from all of them, finding the size sheet, then making the surface. ` +
      (job.flip_images?.length ? `Then the same for the ${job.flip_images.length} photos of it turned over, and the two are lined up to fill in the underside. Usually 60 to 100 minutes.` : 'Usually 30 to 60 minutes.') : b.type === 'material' ? `Making the ${b.material?.res || '2k'} material on the GPU: a seamless base colour first, then the normal, roughness, metallic, AO and height maps. Usually 10 to 20 minutes.` : job.views
      ? `Building on the GPU from the ${Object.keys(job.views).join(', ')} views together: cutting the subject out of each photo, making the shape, then painting it. Usually 15 to 40 minutes.`
      : 'Building on the GPU: cutting the subject out of the photo, making the shape, then painting it. Usually 15 to 40 minutes.' });
    ready.push(b.id); spent += need;
  }
  out('count', ready.length);
}

// The GPU job for one build. With two or more straight views (front/left/back/right, labelled by Claude in the app)
// it uses Hunyuan3D-2mv, which builds from all of them together; otherwise Hunyuan3D-2 from the first (clearest) photo.
// A high polygon count (300k+) also gets a finer shape grid (octree 512), so small parts such as hands, hair and
// mirrors come through before the mesh is reduced to the count asked for.
export function gpuJob(b, name) {
  if (b.type === 'material') return materialJob(b, name);
  if (b.type === 'photogrammetry') return fineJob(b, name);
  if (b.characterPlan?.version === 2) {
    const plan = b.characterPlan;
    if (!validCharacterPlan(plan) || b.photos.length !== plan.views.length || Object.keys(b.views || {}).length !== plan.views.length ||
        plan.views.some(({view,n}) => b.views?.[view] !== n || b.photos[n]?.n !== n || b.photos[n].ext !== 'jpg'))
      throw new Error('Invalid multi-character worker plan');
  } else if (b.characterPlan && (!validCharacterPlan(b.characterPlan) || b.photos.length !== 1 ||
      b.photos[0].n !== 0 || b.photos[0].ext !== 'jpg' || Object.keys(b.views || {}).length)) {
    throw new Error('Invalid single-character worker plan');
  }
  const photos = b.photos.map(p => `photo_${p.n}.${p.ext}`), file = n => { const p = b.photos.find(q => q.n === n); return p ? `photo_${p.n}.${p.ext}` : null; };
  const views = {}; for (const [k, n] of Object.entries(b.views || {})) { const f = file(n); if (f && ['front', 'left', 'back', 'right'].includes(k)) views[k] = f; }
  const mv = Object.keys(views).length >= 2, faces = Math.min(+b.faces || 150000, 400000);
  return { id: name, model: mv ? 'hunyuan3d_2mv' : 'hunyuan3d_2', images: photos, ...(mv ? { views } : {}), ...(b.characterPlan ? { character_plan: b.characterPlan } : {}), device: 'gpu', texture: true, gpu_attempt: 1,
    gpu_max_faces: faces, ...(faces >= 300000 ? { gpu_octree_resolution: 512 } : {}), seed: 1234,
    source: b.private ? `Private ModelForge capture build ${b.id}; ` + (mv ? `built from the ${Object.keys(views).join(', ')} views together.` : 'the first photo is the input.')
      : `ModelForge app build ${b.id}: owner's instruction "${b.instruction}". Owner-uploaded photos; ` + (mv ? `built from the ${Object.keys(views).join(', ')} views together.` : 'the first is the input.'),
    app_build: b.private ? { id: b.id, private: true, kind: b.kind, size: b.size || null } : b };
}

// Fine capture build (Capture page "Fine build", 2026-12-07): measured photogrammetry from every photo on the GPU
// (pod_colmap.py in capture mode + capture_mesh.py): COLMAP cameras, PatchMatch depth at 2000 px, the printed size sheet
// for true size and the floor, Poisson surface with photo colours. Photos travel in img/ at full size. Always private.
export const FINE_RESERVE = 3;
// b.photos marked flip (an object turned over, 2026-12-10) go to img_flip/ as flip_images: a second, separate solve.
export function fineJob(b, name) {
  const images = b.photos.filter(p => p.ext === 'jpg' && !p.flip).map(p => `photo_${p.n}.jpg`);
  const flip = b.mode === 'object' ? b.photos.filter(p => p.ext === 'jpg' && p.flip).map(p => `photo_${p.n}.jpg`) : [];
  const fp = b.photos.find(p => p.n === b.front), front = fp ? `photo_${fp.n}.jpg` : images[0];
  return { id: name, model: 'colmap_mvs', capture_mode: true, mode: b.mode || 'person', images, front, device: 'gpu', gpu_attempt: 1,
    faces: Math.min(+b.faces || 300000, 400000), sp_long_side: 2000, max_keypoints: 4096, mvs_max_image_size: 2000, num_sources: 12,
    // 2026-12-10 (centrepiece needles): depth 11 everywhere (0.7 mm cells on a 0.7 m object, was 1.4 mm); the finer
    // point sampling and tighter trim are capture_mesh.py defaults (voxel_div 3000, trim 2.5 spacings), depth support on
    poisson_depth: 11, max_pod_s: flip.length >= 12 ? 10800 : 7200, spend_guard_usd: 3,
    ...(flip.length >= 12 ? { flip_images: flip } : {}),
    source: `Private ModelForge fine capture build ${b.id}: photogrammetry from ${images.length} photos.`,
    app_build: { id: b.id, private: true, type: 'photogrammetry', kind: b.kind, size: b.size || null } };
}

// The copy of job.json kept on the public mf-gen-jobs branch. A private build (a person scanned with the Capture page,
// e.g. the owner's children, 2026-12-06) keeps only what the spend check needs: no instruction, no name, no photo list.
export function keptJob(job) {
  if (!job.app_build?.private) return job;
  return { id: job.id, model: job.model, device: job.device, gpu_attempt: job.gpu_attempt, private: true, source: 'Private ModelForge capture build (details kept in the app only).' };
}

// A PDF 17 material master: one seamless base colour on the GPU (engine/gen3d/gpu/pod_material.py, SDXL base 1.0 with
// circular padding), a 30-minute pod life (less than a model build, so the per-job price guard is lower too).
export function materialJob(b, name) {
  const m = b.material || {};
  return { id: name, model: 'material_sdxl', images: [], device: 'gpu', gpu_attempt: 1, max_pod_s: 1800, seed: 1234, prompt: b.instruction, name: b.name, material: m,
    source: `ModelForge material build ${b.id}: owner's words "${b.instruction}"; ${m.res || '2k'}, one tile = ${m.tile_m || 1} m, class ${m.class || 'generic'}.`, app_build: b };
}

// Puts the model at a believable size, standing on the ground, centred: a person or upright character by its height
// (size.height_m, top of head to feet), anything else by its longest horizontal side (size.length_m or a number).
// Only when the file has plain top-level nodes (no rotations), so the box read from the accessors is the real box.
// lying: true when a character's height is not its biggest side (it may be lying down; reported, not guessed at).
export function scaleGlb(buf, size) {
  const lengthM = typeof size === 'number' ? size : size?.length_m, heightM = typeof size === 'object' ? size?.height_m : null;
  if (buf.toString('latin1', 0, 4) !== 'glTF') return null;
  const jl = buf.readUInt32LE(12), j = JSON.parse(buf.toString('utf8', 20, 20 + jl)), rest = buf.subarray(20 + jl);
  const sc = j.scenes?.[j.scene || 0]; if (!sc?.nodes?.length) return null;
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  const walk = (ni, depth) => { const n = j.nodes[ni];
    if (n.matrix || n.rotation || n.scale || n.translation) return false;
    if (n.mesh != null) for (const p of j.meshes[n.mesh].primitives) { const a = j.accessors[p.attributes.POSITION]; if (!a?.min) return false;
      for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], a.min[k]); hi[k] = Math.max(hi[k], a.max[k]); } }
    return (n.children || []).every(c => walk(c, depth + 1)); };
  if (!sc.nodes.every(n => walk(n, 0)) || !isFinite(lo[0])) return null;
  const len = Math.max(hi[0] - lo[0], hi[2] - lo[2]), tall = hi[1] - lo[1];
  const s = heightM > 0 && tall > 0 ? heightM / tall : lengthM > 0 && len > 0 ? lengthM / len : 0; if (!(s > 0)) return null;
  // The GPU builder's materials leave out metallicFactor, and glTF's default is 1.0 (fully metal): under the Workbench's
  // room light that renders a photo-painted model almost black (Elk, 2026-11-28). Built models are never metal.
  for (const m of j.materials || []) { const pb = m.pbrMetallicRoughness || (m.pbrMetallicRoughness = {}); if (pb.metallicFactor == null) pb.metallicFactor = 0; }
  j.nodes.push({ name: 'mf_real_size', scale: [s, s, s], translation: [-s * (lo[0] + hi[0]) / 2, -s * lo[1], -s * (lo[2] + hi[2]) / 2], children: sc.nodes });
  sc.nodes = [j.nodes.length - 1];
  let js = Buffer.from(JSON.stringify(j)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 0x20)]);
  const head = Buffer.alloc(20); head.write('glTF', 0, 'latin1'); head.writeUInt32LE(2, 4); head.writeUInt32LE(20 + js.length + rest.length, 8); head.writeUInt32LE(js.length, 12); head.write('JSON', 16, 'latin1');
  return { glb: Buffer.concat([head, js, rest]), scale: s, by: heightM > 0 ? 'height' : 'length', lying: heightM > 0 && tall < len,
    size: [(hi[0] - lo[0]) * s, (hi[1] - lo[1]) * s, (hi[2] - lo[2]) * s] };
}

// The reason shown on a failed build. A capture whose photos did not line up (pod_colmap.check_solved) says so in plain
// words instead of the end of a Python traceback.
export function whyFailed(err) {
  const m = /FEATURELESS: ([^\n]+)/.exec(String(err || ''));
  if (m) return 'The photos did not line up, so the GPU stopped early to save money: ' + m[1].slice(0, 400);
  return 'The GPU builder did not finish: ' + String(err || 'no model came back').slice(0, 250);
}
// One build's GPU result to the app. src = this run's job folder (finish) or the copy kept on mf-gen-jobs (resend).
async function finishOne(b, name, src) {
  const keep = join(GJ, 'jobs', name);
  // a private build keeps only its cost record on the public branch: the model (a person's likeness) goes to the app only
  if (b.private) { await mkdir(join(keep, 'out_gpu'), { recursive: true }); for (const f of ['out_gpu/meta.json', 'gpu_attempts.jsonl']) if (existsSync(join(src, f)) && resolve(src) !== resolve(keep)) await cp(join(src, f), join(keep, f)); }
  else if (resolve(src) !== resolve(keep)) for (const f of ['out_gpu', 'gpu_attempts.jsonl']) if (existsSync(join(src, f))) {
    // Worker conditioning can contain owner reference pixels. Keep that evidence on the app volume, not in git.
    await cp(join(src, f), join(keep, f), { recursive: true, filter: path => !b.characterPlan || !/input_seen[^/]*\.png$/.test(path) });
  }
  let meta = {}; try { meta = JSON.parse(await readFile(join(src, 'out_gpu', 'meta.json'), 'utf8')); } catch {}
  const cost = meta.cost_usd_estimate ?? null;
  if (b.type === 'material') return finishMaterial(b, name, src, meta, cost);
  const file = ['textured.glb', 'mesh.glb'].map(f => join(src, 'out_gpu', f)).find(f => existsSync(f));
  if (meta.status !== 'done' || !file) {
    // RunPod had no GPU free (nothing ran, nothing charged): back in the queue; the app counts the tries (2026-12-14)
    if (/no GPU available/i.test(String(meta.error || '')) && !cost) { await status(b.id, { status: 'queued', nogpu: true }); return false; }
    await status(b.id, { status: 'failed', cost, error: whyFailed(meta.error) + (cost ? ` (cost about $${cost.toFixed(2)})` : '') });
    return false;
  }
  if (b.characterPlan && (!validCharacterPlan(b.characterPlan) || meta.character_input_sha256 !== b.characterPlan.sha256 ||
      (b.characterPlan.version === 2 && b.characterPlan.views.some(v => meta.character_view_sha256?.[v.view] !== v.sha256)))) {
    await status(b.id, { status: 'failed', cost, error: 'GPU input receipt did not match this build’s approved reference. Candidate not accepted.' });
    return false;
  }
  let glb = await readFile(file), scaled = 0, smooth = null;
  // Scan finishing, every Fine build (Edgar 2026-12-08: "This needs to happen every time before the product is complete")
  // and (2026-12-10) checked against the build's own photos: engine/gen3d/scan_finish.py (cameras from the pod's meta)
  if (b.type === 'photogrammetry') smooth = await finishGlb(glb, b.id, meta).catch(e => ({ error: e.message }));
  const raw = glb; if (smooth?.glb) glb = smooth.glb;
  if (meta.scale_by === 'marker') console.log(b.id, 'true size from the printed size sheet', JSON.stringify(meta.capture_mesh?.dims || null));
  else if (b.size?.length_m || b.size?.height_m) { const r = scaleGlb(glb, b.size); if (r) { glb = r.glb; scaled = 1; console.log(b.id, 'scaled by ' + r.by + ' x' + r.scale.toFixed(3), 'size m', r.size.map(v => v.toFixed(2)).join(' x '), r.lying ? 'WARNING: wider than tall' : ''); } }
  if (!b.private) { await mkdir(join(keep, 'out_gpu'), { recursive: true }); await writeFile(join(keep, 'out_gpu', 'app_model.glb'), glb); }
  await app(`/api/inbox/builds/result?id=${encodeURIComponent(b.id)}&scaled=${scaled}${cost != null ? '&cost=' + cost : ''}${meta.scale_by === 'marker' && meta.capture_mesh?.dims ? '&measured=' + meta.capture_mesh.dims.join(',') : ''}`, { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary', ...(b.characterPlan ? {
    'X-MF-Input-Sha256': meta.character_input_sha256, 'X-MF-Build-Attempt': String(b.attempt || 1)
  } : {}) }, body: glb });
  if (b.characterPlan?.version === 2) {
    for (const {view} of b.characterPlan.views) {
      const input = await readFile(join(src,'out_gpu',`input_seen_${view}.png`)).catch(()=>null);
      if (!input || createHash('sha256').update(input).digest('hex') !== meta.character_seen_views_sha256?.[view]) continue;
      await app('/api/inbox/builds/file?id=' + encodeURIComponent(b.id) + '&f=gpu_input_' + view + '.png', {
        method:'POST',headers:{'Content-Type':'image/png','X-MF-Build-Attempt':String(b.attempt || 1)},body:input
      }).catch(()=>console.log(b.id,'worker view evidence not saved; review remains incomplete'));
    }
  } else if (b.characterPlan && existsSync(join(src, 'out_gpu', 'input_seen.png'))) {
    const input = await readFile(join(src, 'out_gpu', 'input_seen.png'));
    if (createHash('sha256').update(input).digest('hex') === meta.character_seen_sha256) {
      await app('/api/inbox/builds/file?id=' + encodeURIComponent(b.id) + '&f=gpu_input.png', {
        method: 'POST', headers: { 'Content-Type': 'image/png', 'X-MF-Build-Attempt': String(b.attempt || 1) }, body: input
      }).catch(() => console.log(b.id, 'worker conditioning not saved; review remains incomplete'));
    }
  }
  console.log(b.id, 'model sent to the app', glb.length, 'bytes', textured(file) ? '(textured)' : '(shape only)');
  if (smooth) await sendSmoothReport(b.id, raw, smooth);
  if (smooth?.previews) await app('/api/inbox/builds/file?id=' + encodeURIComponent(b.id) + '&f=finish_previews.jpg', { method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: smooth.previews }).catch(e => console.log(b.id, 'previews not sent:', e.message));
  if (meta.flip) await app('/api/inbox/builds/meta?id=' + encodeURIComponent(b.id), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ coverage: { flip: meta.flip } }) }).catch(e => console.log(b.id, 'coverage report not sent:', e.message));
  if (b.rig) {
    try { await rigBuild(b, name, glb, { queued: true }); }
    catch (e) {
      console.log(b.id, 'auto-rig failed:', e.message);
      await sendRigFailure(b, glb, 'Automatic rigging could not save a usable rig. The base preview is unchanged.')
        .catch(e => console.log(b.id, 'rig failure receipt not delivered:', e.message));
    }
  }
  return true;
}
async function finish() {
  const succeeded = [];
  let lost = 0;
  for (const b of await builds()) {
    const name = jobName(b), src = join(RUN, name);
    if (!existsSync(join(src, 'job.json'))) continue; // not started (cap) and already reported
    // One build that cannot reach the app must not stop the others; its result stays on mf-gen-jobs for `resend`.
    try { if (await finishOne(b, name, src) && !b.private) succeeded.push(b.id); }   // private builds are never sent to the three-API review
    catch (e) { lost++; console.log(b.id, 'NOT SENT (kept on mf-gen-jobs; re-send free with the workflow input resend=' + b.id + '):', e.message); }
  }
  await writeFile(join(WORK, 'succeeded-ids.json'), JSON.stringify(succeeded, null, 1));
  if (lost) process.exitCode = 1;
}
// Scan finishing step (Edgar 2026-12-08 on the pink slide: "how do we smooth it out and fill the gaps?" and "This needs
// to happen every time before the product is complete"). engine/gen3d/mesh_smooth_fill.py on this runner's CPU (numpy
// + scipy, free): crumbs off, small gaps patched from their own edges (the side the object stood on stays open), Taubin
// smoothing capped at 1.2% of the size, colour flecks fixed. The raw scan goes beside it as model_raw.glb, so it can be
// done again or undone; the app counts a Fine build complete only once the report says it worked.
const SMOOTH = resolve(new URL('../engine/gen3d/mesh_smooth_fill.py', import.meta.url).pathname);
const run = (f, a, o) => new Promise((ok, no) => execFile(f, a, { timeout: 30 * 60e3, maxBuffer: 1 << 24, ...o }, (e, so, se) => e ? no(Object.assign(e, { stderr: String(se || '') })) : ok(String(so))));
export async function smoothGlb(glb, py = process.env.PYTHON || 'python3') {
  const dir = await mkdtemp(join(tmpdir(), 'mf-smooth-'));
  try {
    const a = join(dir, 'raw.glb'), o = join(dir, 'smooth.glb'), r = join(dir, 'report.json');
    await writeFile(a, glb);
    const go = () => run(py, [SMOOTH, a, o, '--report', r]);
    try { await go(); }
    catch (e) { if (!/No module named/.test(e.stderr)) throw new Error(('smoothing failed: ' + (e.stderr.trim().split('\n').pop() || e.message)).slice(0, 300));
      await run(py, ['-m', 'pip', 'install', '-q', 'numpy', 'scipy']); await go(); }
    const report = JSON.parse(await readFile(r, 'utf8'));
    console.log('smoothed:', JSON.stringify(report));
    return { glb: await readFile(o), report };
  } finally { await rm(dir, { recursive: true, force: true }); }
}
// Photo-checked finishing (Edgar 2026-12-10 on the coffee-table centrepiece: "How do we get rid of the cloudy white
// edges and can we get more detailed?" ... "I want the software to do it and a plan in place for future models"):
// engine/gen3d/scan_finish.py smooths without melting thin parts, re-colours every point from the photos that really see
// it and removes "fog" (surface the photos see straight through), then scores the result (docs/SCAN_QUALITY_PLAN.md).
// The build's photos come from the app into a temporary folder on this runner (never committed, never logged). The
// cameras come from the pod's meta.json; builds made before 2026-12-10 have none, so the photos are solved again on this
// CPU (10 to 30 minutes). Falls back to the plain smoothing step if anything is missing.
const FINISH = resolve(new URL('../engine/gen3d/scan_finish.py', import.meta.url).pathname);
export async function finishGlb(glb, id, meta = null, before = null, py = process.env.PYTHON || 'python3') {
  const dir = await mkdtemp(join(tmpdir(), 'mf-finish-'));
  try {
    const info = await (await app('/api/inbox/builds/info?id=' + encodeURIComponent(id))).json();
    if (!meta) { const name = `app_${id.replace(/[^\w-]/g, '_')}_a${info.attempt || 1}`, repo = process.env.GITHUB_REPOSITORY || 'edgarbirlew-source/birco-modelforge';
      meta = await fetch(`https://raw.githubusercontent.com/${repo}/mf-gen-jobs/jobs/${name}/out_gpu/meta.json`).then(r => r.ok ? r.json() : null).catch(() => null); }
    const photos = join(dir, 'photos'); await mkdir(photos, { recursive: true });
    for (const p of info.photos || []) if (p.ext === 'jpg') await writeFile(join(photos, `photo_${p.n}.jpg`), Buffer.from(await (await app(p.url)).arrayBuffer()));
    const job = { ...(meta?.job || {}), mode: meta?.job?.mode || info.mode || 'object' };
    if (!job.front && Number.isInteger(info.front)) job.front = `photo_${info.front}.jpg`;
    const a = join(dir, 'raw.glb'), o = join(dir, 'out.glb'), r = join(dir, 'report.json'), m = join(dir, 'meta.json'), pv = join(dir, 'previews.jpg');
    await writeFile(a, glb); await writeFile(m, JSON.stringify({ ...(meta || {}), job }));
    const args = [FINISH, a, o, '--photos', photos, '--meta', m, '--report', r, '--previews', pv, '--work', join(dir, 'work')];
    if (before) { await writeFile(join(dir, 'before.glb'), before); args.push('--before', join(dir, 'before.glb')); }
    console.log(id, `finishing with ${(info.photos || []).length} photos`, meta?.cameras_model_frame ? '(cameras kept by the GPU build)' : '(no cameras kept: solving the photos again on this CPU)');
    await run(py, args, { timeout: 90 * 60e3, maxBuffer: 1 << 26 });
    const report = JSON.parse(await readFile(r, 'utf8'));
    console.log('finished:', JSON.stringify({ cameras: report.cameras, quality: report.quality, complete: report.complete, smooth: report.smooth?.smoothing }));
    return { glb: await readFile(o), report, previews: existsSync(pv) ? await readFile(pv) : null };
  } catch (e) {
    console.log(id, 'photo-checked finishing failed, using the plain smoothing step:', String(e.stderr || e.message).trim().split('\n').slice(-3).join(' | ').slice(0, 400));
    return smoothGlb(glb, py);
  } finally { await rm(dir, { recursive: true, force: true }); }
}
// after model.glb (smoothed, or the raw scan when smoothing failed) reached the app: the raw copy, then the report
async function sendSmoothReport(id, raw, smooth) {
  const q = '?id=' + encodeURIComponent(id);
  if (smooth.glb) await app('/api/inbox/builds/file' + q + '&f=model_raw.glb', { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: raw });
  await app('/api/inbox/builds/meta' + q, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ smoothed: smooth.glb ? { ok: true, report: smooth.report } : { ok: false, error: smooth.error || 'smoothing failed' } }) });
  console.log(id, smooth.glb ? 'smoothed and gap-filled (raw scan kept as model_raw.glb)' : 'NOT smoothed: ' + smooth.error);
}
// Finish finished Fine builds again (workflow input smooth=id,id; the Uploads "Finish again (free)" button). Always
// from the raw scan when the app has one, so smoothing twice never compounds. No GPU, no cost.
async function smoothMade() {
  const ids = resendIds(process.env.MF_SMOOTH);
  if (!ids.length) throw new Error('smooth input must list build ids');
  let bad = 0;
  for (const id of ids) {
    try {
      const q = '?id=' + encodeURIComponent(id);
      let raw = await app('/api/inbox/builds/model' + q + '&f=model_raw.glb', {}, 2).then(r => r.arrayBuffer()).catch(() => null);
      if (!raw) raw = await (await app('/api/inbox/builds/model' + q)).arrayBuffer();
      raw = Buffer.from(raw);
      const now = Buffer.from(await (await app('/api/inbox/builds/model' + q)).arrayBuffer());   // what the owner sees now: the "before" pictures
      const smooth = await finishGlb(raw, id, null, now).catch(e => ({ error: e.message }));
      if (smooth.glb) await app('/api/inbox/builds/result' + q + '&keep=1', { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: smooth.glb });
      await sendSmoothReport(id, raw, smooth);
      if (smooth.previews) await app('/api/inbox/builds/file' + q + '&f=finish_previews.jpg', { method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: smooth.previews }).catch(e => console.log(id, 'previews not sent:', e.message));
      if (!smooth.glb) bad++;
    } catch (e) { bad++; console.log(id, 'not smoothed:', e.message); }
  }
  if (bad) process.exitCode = 1;
}

// Optional clean-quads copy (workflow input retopo=id,id; the Uploads "Clean quads copy (free)" button), 2026-12-17.
// tools/pipeline/mf_postprocess.py --keep-shape on this runner's CPU (Blender as a Python module, free): even quads,
// UVs, colour and normal detail baked over from the finished model. It starts from what the owner has now (for a Fine
// scan, the finished, smoothed and gap-filled model: the scan finishing rule of 2026-12-08), mirrors nothing, closes
// only small holes, and its shape gates fail the copy if any part was lost or any surface invented. Only a copy that
// passes is sent, as model_retopo.glb beside model.glb; model.glb, its finishing and its review are never touched.
const RETOPO = resolve(new URL('../tools/pipeline/mf_postprocess.py', import.meta.url).pathname);
export function retopoSummary(r) {
  const n = v => (Number.isFinite(+v) ? +v : null);
  return { pass: !!r?.pass, gates: r?.gates || {}, faces: n(r?.result?.faces), tris: n(r?.result?.tris_after_triangulate),
    quad_ratio: n(r?.result?.quad_ratio), retopo: r?.steps?.retopo || null, open_edges: n(r?.result?.boundary_edges),
    holes_filled: n(r?.steps?.clean?.holes_filled), openings_left: n(r?.steps?.clean?.openings_left),
    lost_mm: r?.shape ? { p99: n(r.shape.lost?.p99_mm), max: n(r.shape.lost?.max_mm) } : null,
    invented_mm: r?.shape ? { p99: n(r.shape.invented?.p99_mm), max: n(r.shape.invented?.max_mm) } : null,
    allowed_mm: r?.shape ? { p99: n(r.shape.tol_mm), max: n(r.shape.max_mm_allowed) } : null, seconds: n(r?.seconds) };
}
async function retopoMade(py = process.env.BPY_PYTHON || process.env.PYTHON || 'python3') {
  const ids = resendIds(process.env.MF_RETOPO);
  if (!ids.length) throw new Error('retopo input must list build ids');
  let bad = 0;
  for (const id of ids) {
    const q = '?id=' + encodeURIComponent(id), dir = await mkdtemp(join(tmpdir(), 'mf-retopo-'));
    let retopo;
    try {
      const glb = Buffer.from(await (await app('/api/inbox/builds/model' + q)).arrayBuffer());
      const a = join(dir, 'model.glb'), o = join(dir, 'model_retopo.glb'), r = join(dir, 'report.json');
      await writeFile(a, glb);
      // exit 2 = a gate failed: the report still says which, so read it either way
      await run(py, [RETOPO, '--in', a, '--out', o, '--report', r, '--keep-shape', '--name', 'model'], { timeout: 60 * 60e3, maxBuffer: 1 << 26 }).catch(e => { if (e.code !== 2) throw e; });
      const report = JSON.parse(await readFile(r, 'utf8'));
      retopo = { ok: !!report.pass, source_sha256: createHash('sha256').update(glb).digest('hex'), report: retopoSummary(report) };
      console.log(id, 'clean quads copy:', JSON.stringify(retopo.report));
      if (report.pass) await app('/api/inbox/builds/file' + q + '&f=model_retopo.glb', { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: await readFile(o) });
      else { bad++; retopo.error = 'Not offered: ' + Object.entries(report.gates || {}).filter(([, v]) => !v).map(([k]) => k.replace(/_/g, ' ')).join(', '); }
    } catch (e) { bad++; retopo = { ok: false, error: ('clean-up failed: ' + String(e.stderr || e.message).trim().split('\n').pop()).slice(0, 300) }; console.log(id, retopo.error); }
    finally { await rm(dir, { recursive: true, force: true }); }
    await app('/api/inbox/builds/meta' + q, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ retopo }) }).catch(e => console.log(id, 'report not sent:', e.message));
  }
  if (bad) process.exitCode = 1;
}

// Re-send finished GPU results that never reached the app (workflow input resend=id,id). No GPU, no cost: the model
// (or material base colour) is read from the copy the build run kept on mf-gen-jobs. GJ = mf-gen-jobs checkout.
export function resendIds(v) { return [...new Set(String(v || '').split(/[,\s]+/).map(x => x.trim().replace(/^job-/, '')).filter(x => /^[\w-]+$/.test(x)))]; }
async function resend() {
  if (!GJ) throw new Error('resend needs the mf-gen-jobs checkout as the third argument');
  const ids = resendIds(process.env.MF_RESEND), root = join(GJ, 'jobs'), succeeded = [];
  if (!ids.length) throw new Error('resend input must list build ids');
  const dirs = (await readdir(root).catch(() => [])).filter(d => d.startsWith('app_'));
  let bad = 0;
  for (const id of ids) {
    const mine = dirs.filter(d => d.startsWith(`app_${id.replace(/[^\w-]/g, '_')}_a`)).sort((a, b) => +b.split('_a').pop() - +a.split('_a').pop());
    const name = mine[0], src = name && join(root, name);
    if (!name || !existsSync(join(src, 'job.json'))) { console.log(id, 'no kept GPU result on mf-gen-jobs; nothing to re-send'); bad++; continue; }
    const raw = JSON.parse(await readFile(join(src, 'job.json'), 'utf8')), b = typeof raw.app_build === 'object' && raw.app_build ? raw.app_build : null;
    if (!b || b.id !== id) { console.log(id, 'kept job.json has no app build record; not re-sent'); bad++; continue; }
    try { if (await finishOne(b, name, src)) { succeeded.push(id); console.log(id, 're-sent from', name); } else bad++; }
    catch (e) { bad++; console.log(id, 'NOT SENT:', e.message); }
  }
  await mkdir(WORK, { recursive: true });
  await writeFile(join(WORK, 'succeeded-ids.json'), JSON.stringify(succeeded, null, 1));
  if (bad) process.exitCode = 1;
}

// Auto-rig (workflow input `rig`): Rig it from the app (host/rig.mjs) with the extended clip set, on this runner's CPU, so
// it costs nothing and needs no key. The rigged copy goes back beside the build; model.glb stays the build as made.
const RIG_KIND = { humanoid: 'character', quadruped: 'creature', flyer: 'creature', auto: '' };
async function sendRigFailure(b, glb, reason) {
  return app(`/api/inbox/builds/meta?id=${encodeURIComponent(b.id)}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ rigFailure: { attempt: b.attempt || 1, baseSha256: createHash('sha256').update(glb).digest('hex'), reason } }),
  });
}
export async function rigBuild(b, name, glb, { queued = false } = {}) {
  const { rigModel } = await import('../host/rig.mjs');
  const as = b.rig === 'auto' ? '' : b.rig;
  const r = await rigModel(glb, { kind: RIG_KIND[b.rig] ?? b.kind, title: b.name, extended: true, as });
  if (!r.changed) {
    const why = (r.notDone || []).map(x => x.reason).filter(Boolean);
    console.log(b.id, 'not rigged:', why.join(' '));
    if (queued) await sendRigFailure(b, glb, why.join(' ') || 'Rig it made no change.');
    else await app(`/api/inbox/builds/meta?id=${encodeURIComponent(b.id)}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ rigged: { notDone: why.length ? why : ['Rig it made no change.'] } }) });
    return null;
  }
  if (!b.private) { const keep = join(GJ, 'jobs', name, 'out_gpu'); await mkdir(keep, { recursive: true }); await writeFile(join(keep, 'app_model_rigged.glb'), r.bytes); }
  await app(`/api/inbox/builds/file?id=${encodeURIComponent(b.id)}&f=model_rigged.glb`, { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: r.bytes });
  await app(`/api/inbox/builds/meta?id=${encodeURIComponent(b.id)}`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ rigged: { type: r.type, clips: r.clips, bones: r.bones?.length || null, sockets: r.sockets || [], root_motion: r.root_motion || null, checks: r.checks.filter(c => c.name !== 'Note') } }) });
  console.log(b.id, `rigged (${r.type}): ${r.clips.join(', ')}; sent to the app`);
  return r;
}

// Material builds: derive the maps from the GPU's base colour (engine/materials/derive_pbr.py, CPU), keep everything on
// mf-gen-jobs, send the preview (plane + sphere) as the build's model, then the maps and material.json beside it.
async function finishMaterial(b, name, src, meta, cost) {
  const albedo = join(src, 'out_gpu', 'albedo.png');
  if (meta.status !== 'done' || !existsSync(albedo)) {
    await status(b.id, { status: 'failed', cost, error: 'The GPU builder did not finish the base colour: ' + String(meta.error || 'no image came back').slice(0, 250) + (cost ? ` (cost about $${cost.toFixed(2)})` : '') });
    return false;
  }
  const m = b.material || {}, out = join(src, 'out_gpu', 'material');
  try {
    execFileSync('python', [resolve(new URL('../engine/materials/derive_pbr.py', import.meta.url).pathname), albedo, out, '--res', m.res || '2k', '--tile-m', String(m.tile_m || 1),
      '--class', m.class || 'generic', '--name', b.name || 'Material', '--words', b.instruction || ''], { stdio: 'inherit', timeout: 20 * 60e3 });
  } catch (e) { await status(b.id, { status: 'failed', cost, error: 'The base colour was made but the maps could not be derived: ' + String(e.message).slice(0, 200) }); return false; }
  if (resolve(out) !== resolve(join(GJ, 'jobs', name, 'out_gpu', 'material'))) await cp(out, join(GJ, 'jobs', name, 'out_gpu', 'material'), { recursive: true });
  const glb = await readFile(join(out, 'preview.glb'));
  await app(`/api/inbox/builds/result?id=${encodeURIComponent(b.id)}&scaled=0${cost != null ? '&cost=' + cost : ''}`, { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: glb });
  const mj = JSON.parse(await readFile(join(out, 'material.json'), 'utf8'));
  for (const f of [...Object.keys(mj.maps), 'material.json']) {
    const buf = await readFile(join(out, f));
    await app(`/api/inbox/builds/file?id=${encodeURIComponent(b.id)}&f=${encodeURIComponent(f)}`, { method: 'POST', headers: { 'Content-Type': f.endsWith('.json') ? 'application/json' : 'image/png' }, body: buf });
  }
  await app(`/api/inbox/builds/meta?id=${encodeURIComponent(b.id)}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ material: { checks: mj.checks } }) });
  console.log(b.id, 'material sent to the app:', Object.keys(mj.maps).length, 'maps, preview', glb.length, 'bytes, sha256', createHash('sha256').update(glb).digest('hex').slice(0, 12));
  return true;
}
const textured = f => f.endsWith('textured.glb');

// The published-spec sheet for a subject, when one is kept (engine/parts/specs/*.json, "match": words in the build's name)
async function specFor(text) {
  const dir = new URL('../engine/parts/specs/', import.meta.url).pathname, t = String(text || '').toLowerCase();
  for (const f of (await readdir(dir).catch(() => [])).filter(f => f.endsWith('.json'))) {
    try { const j = JSON.parse(await readFile(join(dir, f), 'utf8')); if ((j.match || []).some(w => t.includes(String(w).toLowerCase()))) return join(dir, f); } catch {}
  }
  return null;
}
async function split() {
  const todo = [];
  for (const b of await builds()) { if (b.type === 'material') continue; const f = join(GJ, 'jobs', jobName(b), 'out_gpu', 'app_model.glb'); if (existsSync(f)) todo.push({ id: b.id, name: b.name, kind: b.kind, instruction: b.instruction, file: f, keep: join(GJ, 'jobs', jobName(b), 'out_gpu') }); }
  if (process.env.MF_SPLIT) {
    const { builds: old } = await (await app('/api/inbox/builds/unsplit?ids=' + encodeURIComponent(process.env.MF_SPLIT))).json();
    for (const b of old) {
      if (todo.some(t => t.id === b.id)) continue;
      const d = join(WORK, 'split_' + b.id); await mkdir(d, { recursive: true }); const f = join(d, 'model.glb');
      await writeFile(f, Buffer.from(await (await app(b.model)).arrayBuffer())); todo.push({ ...b, file: f, keep: join(GJ, 'jobs', `app_${b.id}_split`) });
    }
  }
  for (const b of todo) {
    // Animals and people stay one skin so Rig it can bend them; the split found 94% one body on a Triceratops and took 23
    // minutes of runner time per build, which held up the next builds in the queue. Only named via MF_SPLIT are split anyway.
    if (['creature', 'character'].includes(b.kind) && !String(process.env.MF_SPLIT || '').split(',').includes(b.id)) { console.log(b.id, `not split (${b.kind}: kept as one skin for Rig it)`); continue; }
    const out = join(WORK, `parts_${b.id}.glb`), rep = join(WORK, `parts_${b.id}.json`), prev = join(WORK, `parts_${b.id}.jpg`);
    const spec = await specFor(`${b.name} ${b.instruction}`), kind = b.kind === 'vehicle' || /\b(car|truck|mustang|pickup|van|bus|sedan|coupe|jeep)\b/i.test(`${b.name} ${b.instruction}`) ? 'vehicle' : 'object';
    try {
      execFileSync('python', ['-m', 'engine.parts.split_parts', resolve(b.file), resolve(out), '--report', resolve(rep), '--preview', resolve(prev), '--kind', kind, ...(spec ? ['--spec', spec] : [])], { cwd: new URL('..', import.meta.url).pathname, stdio: 'inherit', timeout: 60 * 60e3 });
    } catch (e) { console.log(b.id, 'split failed:', e.message); continue; }
    const r = JSON.parse(await readFile(rep, 'utf8')), glb = await readFile(out);
    await app(`/api/inbox/builds/parts?id=${encodeURIComponent(b.id)}&count=${r.count}`, { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: glb });
    let subject = null; if (spec) try { subject = JSON.parse(await readFile(spec, 'utf8')).subject; } catch {}
    await app(`/api/inbox/builds/parts?id=${encodeURIComponent(b.id)}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ names: Object.keys(r.parts), spec: r.spec_check || [], subject }) });
    await mkdir(b.keep, { recursive: true }); for (const f of [out, rep, prev]) if (existsSync(f)) await cp(f, join(b.keep, f.endsWith('.glb') ? 'model_parts.glb' : f.endsWith('.json') ? 'parts_report.json' : 'parts_preview.jpg'));
    console.log(b.id, `split into ${r.count} parts and sent to the app`, spec ? '(spec checked)' : '(no spec sheet kept for this subject)');
  }
}

// Rig builds already made (workflow input `rig_ids`, 2026-11-29): "id:quadruped,id:flyer" or plain ids (then `rig`, else
// auto). Rig it with the extended clips on this runner's CPU, no cost; the rigged copy goes beside model.glb, which stays the
// build as made. Skipped: builds the owner already approved (a new rigged copy would clear the decision) and builds that
// already have a rigged copy.
async function rigMade() {
  const want = String(process.env.MF_RIG_IDS || '').split(',').map(x => x.trim()).filter(Boolean)
    .map(x => { const [id, as] = x.split(':'); return { id: id.trim().replace(/^job-/, ''), as: String(as || process.env.MF_RIG || 'auto').trim().toLowerCase() }; });
  for (let i = 0; i < want.length; i += 4) {
    const batch = want.slice(i, i + 4);
    const { builds: found } = await (await app('/api/inbox/builds/unsplit?ids=' + encodeURIComponent(batch.map(x => x.id).join(',')))).json();
    for (const w of batch) {
      const b = found.find(x => x.id === w.id);
      if (!b) { console.log(w.id, 'not rigged: not a finished build'); continue; }
      if (b.decision === 'approve') { console.log(w.id, 'skipped: already approved by the owner'); continue; }
      if (b.rigged) { console.log(w.id, 'skipped: already has a rigged copy (' + b.rigged.join(', ') + ')'); continue; }
      if (!Object.hasOwn(RIG_KIND, w.as)) { console.log(w.id, 'skipped: rig must be humanoid, quadruped, flyer or auto'); continue; }
      const glb = Buffer.from(await (await app(b.model)).arrayBuffer());
      await rigBuild({ ...b, rig: w.as }, `app_${b.id}_rig`, glb).catch(e => console.log(b.id, 'rig failed:', e.message));
    }
  }
}

// Scene kit from finished builds (workflow input kit = "Title | Folder | id, id, ..."): the app packs them into one kit
// with an Approve / Deny per asset and files each build in the folder (host/build-kits.mjs). No GPU, no cost.
export function parseKit(v) {
  const [title, folder, ids] = String(v || '').split('|').map(x => x.trim());
  const members = String(ids || '').split(/[,\s]+/).map(x => x.replace(/^job-/, '')).filter(Boolean);
  return title && folder && members.length >= 2 ? { title, folder, members } : null;
}
async function kitMade() {
  const k = parseKit(process.env.MF_KIT);
  if (!k) throw new Error('kit input must be: Title | Folder | build id, build id, ... (two or more builds)');
  const r = await fetch(APP + '/api/inbox/builds/kit', { method: 'POST', headers: { ...(await auth()), 'Content-Type': 'application/json' }, body: JSON.stringify(k) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error('kit not made: ' + r.status + ' ' + (j.error || ''));
  console.log('kit made', j.kit.id, j.kit.title, '->', j.kit.folder, '(' + j.kit.members.length + ' builds)', APP + '/models/?m=kit-' + j.kit.id);
}


export function reviewDispatchPlan(ids, { runId, ref = 'main' } = {}) {
  const list = [...new Set((Array.isArray(ids) ? ids : []).map(id => String(id).trim().replace(/^job-/, '')).filter(Boolean))]
    .map(id => 'job-' + id);
  if (!list.length) return null;
  const tag = ('app-builds' + (runId ? '-' + String(runId) : '')).slice(0, 40);
  return { ref, inputs: { ids: list.join(','), tag } };
}

// After a successful finish, start release-review.yml once with every succeeded id from this run
// (one dispatch, so the one-pending-run concurrency group does not drop a sibling).

// CPU-only backfill (Edgar 2026-11-30): pre-#575 material previews had 1.56% zero-area pole triangles. #575 already
// skips those in derive_pbr.py for new builds. This re-runs that function on albedos already on mf-gen-jobs and
// posts the new preview.glb (and maps) to the app. No RunPod job is started.
async function repreview() {
  if (!GJ) throw new Error('repreview needs the mf-gen-jobs checkout as the third argument');
  const want = (process.env.MF_IDS || '').split(',').map(s => s.trim().replace(/^job-/, '')).filter(Boolean);
  const root = join(GJ, 'jobs');
  const dirs = (await readdir(root, { withFileTypes: true })).filter(d => d.isDirectory() && d.name.startsWith('app_'));
  let ok = 0, fail = 0, skip = 0, uploaded = 0;
  const script = resolve(new URL('../engine/materials/derive_pbr.py', import.meta.url).pathname);
  for (const d of dirs) {
    const src = join(root, d.name);
    const jobPath = join(src, 'job.json'), albedo = join(src, 'out_gpu', 'albedo.png');
    if (!existsSync(jobPath) || !existsSync(albedo)) { skip++; continue; }
    const raw = JSON.parse(await readFile(jobPath, 'utf8'));
    if ((raw.model || raw.app_build?.type) !== 'material_sdxl' && raw.app_build?.type !== 'material' && raw.model !== 'material_sdxl') { skip++; continue; }
    const b = raw.app_build || {};
    const id = b.id || d.name.replace(/^app_/, '').replace(/_a\d+$/, '');
    if (!id || (want.length && !want.includes(id))) { skip++; continue; }
    const m = b.material || raw.material || {};
    const outDir = join(src, 'out_gpu', 'material');
    try {
      execFileSync('python', [script, albedo, outDir, '--res', m.res || '2k', '--tile-m', String(m.tile_m || 1),
        '--class', m.class || 'generic', '--name', b.name || raw.name || 'Material', '--words', b.instruction || raw.prompt || ''], { stdio: 'inherit', timeout: 20 * 60e3 });
    } catch (e) {
      console.log(id, 'derive failed:', String(e.message || e).slice(0, 200));
      fail++; continue;
    }
    ok++;
    try {
      const glb = await readFile(join(outDir, 'preview.glb'));
      await app(`/api/inbox/builds/result?id=${encodeURIComponent(id)}&scaled=0`, { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: glb });
      const mj = JSON.parse(await readFile(join(outDir, 'material.json'), 'utf8'));
      for (const f of [...Object.keys(mj.maps || {}), 'material.json']) {
        const buf = await readFile(join(outDir, f));
        await app(`/api/inbox/builds/file?id=${encodeURIComponent(id)}&f=${encodeURIComponent(f)}`, { method: 'POST', headers: { 'Content-Type': f.endsWith('.json') ? 'application/json' : 'image/png' }, body: buf });
      }
      await app(`/api/inbox/builds/meta?id=${encodeURIComponent(id)}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ material: { checks: mj.checks } }) });
      console.log(id, (b.name || raw.name || ''), 'repreview sent to the app,', glb.length, 'bytes, sha256', createHash('sha256').update(glb).digest('hex').slice(0, 12));
      uploaded++;
    } catch (e) {
      console.log(id, (b.name || raw.name || ''), 'derived, but the app did not take the preview:', String(e.message || e).slice(0, 240));
    }
  }
  console.log(`repreview derived=${ok} uploaded=${uploaded} failed=${fail} skipped=${skip}`);
  out('derived', ok); out('uploaded', uploaded); out('failed', fail);
  if (!ok) process.exitCode = 1;
}

async function reviewDispatch() {
  let ids = [];
  try { ids = JSON.parse(await readFile(join(WORK, 'succeeded-ids.json'), 'utf8')); } catch { ids = []; }
  const plan = reviewDispatchPlan(ids, { runId: process.env.GITHUB_RUN_ID || process.argv[5], ref: process.env.GITHUB_REF_NAME || 'main' });
  if (!plan) { console.log('no succeeded builds to review'); return; }
  const token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
  const repo = process.env.GH_REPO || process.env.GITHUB_REPOSITORY;
  if (!token || !repo) throw new Error('GH_TOKEN and GH_REPO (or GITHUB_REPOSITORY) are required to start the review');
  const r = await fetch(`https://api.github.com/repos/${repo}/actions/workflows/release-review.yml/dispatches`, {
    method: 'POST',
    headers: { Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28' },
    body: JSON.stringify(plan),
  });
  if (r.status !== 204 && r.status !== 200) {
    const text = await r.text();
    throw new Error('could not start release-review: HTTP ' + r.status + ' ' + String(text).slice(0, 200));
  }
  console.log('started release-review for', plan.inputs.ids, 'tag', plan.inputs.tag);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const go = { poll, prepare, finish, split, rig: rigMade, kit: kitMade, resend, smooth: smoothMade, retopo: retopoMade, 'review-dispatch': reviewDispatch, repreview }[cmd];
  if (!go || !WORK) { console.error('usage: app_builds.mjs poll|prepare|finish|split|rig|kit|resend|smooth|retopo|review-dispatch|repreview WORK [GJ RUN [RUN_ID]]'); process.exit(2); }
  await go();
}
