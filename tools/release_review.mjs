// Release review client (Edgar 2026-11-29: every car goes through the 3 APIs attached to ModelForge before release).
// Sends each library model's pictures to the app's /api/inbox/release-review, where Claude, Gemini and OpenAI each review
// it, and writes <out>/<id>.json plus <out>/summary.md. Runs in .github/workflows/release-review.yml, which signs in
// with its GitHub Actions identity token (audience modelforge-release-review): no secret is stored anywhere.
// Also accepts saved candidates, individual numbered work-order previews and finished job- builds, and private candidates
// that exist only as reviews/pictures/<id>/entry.json plus pictures.
// Pictures: the library entry's thumb and photos, plus any JPEG/PNG in reviews/pictures/<id>/ (e.g. in-game shots), with
// reviews/pictures/<id>/about.txt added to the description when present.
// Usage: node tools/release_review.mjs [--prepare] <out dir> <id> [<id> ...]
import { readFile, writeFile, mkdir, readdir, mkdtemp, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join, extname, basename, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { tmpdir } from 'node:os';
import { createTokenSource, shouldRetryAuth } from './oidc_app_token.mjs';

const APP = process.env.MF_APP_URL || 'https://modelforge-web-production.up.railway.app';
const ROOT = new URL('..', import.meta.url).pathname;
const MODELS = join(ROOT, 'host/public/models');
const MIME = { '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp' };
const args = process.argv.slice(2);
const prepare = args[0] === '--prepare';
if (prepare) args.shift();
const [out, ...ids] = args;
const idPattern = /^[a-z0-9][a-z0-9_-]{0,79}$/;
if (!out || !ids.length || !ids.every(id => /^[A-Za-z0-9_.-]{1,80}$/.test(id) && id !== '.' && id !== '..')) {
  console.error('usage: node tools/release_review.mjs [--prepare] <out dir> <id> [<id> ...]');
  process.exit(2);
}

async function appToken() {
  const r = await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=modelforge-release-review', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } });
  if (!r.ok) throw new Error('id token ' + r.status); return (await r.json()).value;
}

const freshToken = createTokenSource({ mint: appToken });

export async function picturesFor(entry) {
  // before/after sheets are left out: they show the old version too
  const files = [...new Set([entry.thumb, ...(entry.photos || [])].filter(f => f && !/before_after/.test(f)))].map(f => ({ path: join(MODELS, f), label: basename(f) }));
  const extra = join(ROOT, 'reviews/pictures', entry.id);
  if (existsSync(extra)) for (const f of (await readdir(extra)).sort()) if (MIME[extname(f).toLowerCase()] && !f.includes('.render.') && !f.includes('.ref.')) files.push({ path: join(extra, f), label: 'extra ' + f });
  const pics = [];
  for (const f of files.slice(0, 6)) {
    if (!existsSync(f.path)) continue;
    const b = await readFile(f.path); if (b.length > 4 * 1024 * 1024) { console.log(`  skipped ${f.label}: over 4 MB`); continue; }
    pics.push({ mime: MIME[extname(f.path).toLowerCase()], data: b.toString('base64'), label: f.label });
  }
  return pics;
}

const lib = JSON.parse(await readFile(join(MODELS, 'library.json'), 'utf8')).models;
if (existsSync(join(MODELS, 'pending.json'))) lib.push(...JSON.parse(await readFile(join(MODELS, 'pending.json'), 'utf8')).models.filter(m => !lib.some(x => x.id === m.id)));
const workOrders = join(ROOT, 'host/public/owner-review/numbered-pdfs.json');
if (existsSync(workOrders)) {
  const { kits } = JSON.parse(await readFile(workOrders, 'utf8'));
  for (const kit of kits) for (const model of kit.models) {
    if (lib.some(entry => entry.id === model.id)) continue;
    const first = model.levels.find(level => level.id === 'lod0');
    if (!first || !idPattern.test(model.id) || !idPattern.test(kit.id) || !/^v[1-9][0-9]*$/.test(model.version) || !/^[a-f0-9]{64}$/.test(first.sha256)) continue;
    lib.push({ ...model, workOrder: true, sha256: first.sha256, kind: 'prop',
      glb: join(ROOT, 'host/public/owner-review/numbered-pdfs', kit.id, model.id, model.version, 'lod0.glb') });
  }
}

async function prepareCandidate(entry, work) {
  const manifest = join(work, 'model.json');
  const glb = entry.glb.startsWith('/') ? entry.glb : join(MODELS, entry.glb);
  await writeFile(manifest, JSON.stringify({ models: [{ id: entry.id, glb, sha256: entry.sha256, kind: entry.kind }] }));
  const run = spawnSync('python3', [join(ROOT, 'tools/perceptifx/gate.py'), '--library', manifest, '--ids', entry.id,
    '--out', work, '--width', '768'], { stdio: 'inherit' });
  const rawGate = await readFile(join(work, 'gate.json'), 'utf8').catch(error => {
    if (error.code === 'ENOENT') return null;
    throw error;
  });
  const gate = rawGate && JSON.parse(rawGate);
  if (gate) {
    gate.results[0].glb = entry.file || basename(entry.glb);
    const technical = resolve(out, 'technical');
    await mkdir(technical, { recursive: true });
    await writeFile(join(technical, entry.id + '.json'), JSON.stringify(gate, null, 1) + '\n');
  }
  // A failed technical gate still leaves the four review renders. Work-order builds use 300,000
  // triangles, and generated vehicles often have one material, so the gate can FAIL after the
  // pictures exist. Keep the report in technical/ and still send the pictures to Claude, Gemini
  // and OpenAI. Missing renders or a missing gate remain hard errors.
  if (!gate) throw new Error('PerceptiFX could not complete');
  if (run.status !== 0) entry.technical_failed = true;
  const renders = gate.results[0].qc.renders;
  const pictures = [];
  // 2026-12-04: the four standard views, in the model's own look and in neutral white (shape without paint reflections)
  for (const angle of ['three_quarter', 'front', 'side_left', 'rear']) {
    const look = renders.find(f => f === entry.id + '_look_' + angle + '.png') || renders.find(f => new RegExp('^' + entry.id + '_(?!white_)[a-z]+_' + angle + '\\.png$').test(f));
    const white = renders.find(f => f === entry.id + '_white_' + angle + '.png');
    if (!look && !white) throw new Error('Missing rendered view ' + angle);
    for (const [file, how] of [[look, 'as painted'], [white, 'neutral white, shape check']]) {
      if (!file || (file === look && file === white)) continue;
      const bytes = await readFile(join(work, entry.id, file));
      pictures.push({ mime: 'image/png', data: bytes.toString('base64'), label: angle.replaceAll('_', ' ') + ', ' + how });
    }
  }
  return pictures;
}

/* Detail close-ups rendered from the candidate (reviews/pictures/<id>/renders.json: { sha256, files: [{ file, label }] }).
   Used only when they were made from exactly this file; otherwise they are left out and the run says so. */
async function detailRenders(id, sha256) {
  const dir = join(ROOT, 'reviews/pictures', id), man = join(dir, 'renders.json');
  if (!existsSync(man)) return { pics: [], note: null };
  const m = JSON.parse(await readFile(man, 'utf8'));
  if (m.sha256 !== sha256) return { pics: [], note: 'detail renders were for another file and were left out' };
  const pics = [];
  for (const f of (m.files || []).slice(0, 4)) {
    const path = join(dir, basename(String(f.file || '')));
    if (!MIME[extname(path).toLowerCase()] || !existsSync(path)) continue;
    pics.push({ mime: MIME[extname(path).toLowerCase()], data: (await readFile(path)).toString('base64'), label: 'detail: ' + String(f.label || basename(path)).slice(0, 60) });
  }
  return { pics, note: null };
}
/* The owner's labelled source photos stay on the ModelForge volume; only their upload names and labels are in the repo. */
async function sourceList(id) {
  const f = join(ROOT, 'reviews/pictures', id, 'sources.json');
  if (!existsSync(f)) return [];
  return (JSON.parse(await readFile(f, 'utf8')).photos || []).slice(0, 12).map(p => ({ name: String(p.upload || ''), label: String(p.label || '').slice(0, 80) }));
}
/* Reference art the owner made himself (a cartoon character sheet, not a photo of a person) may live in the repo: sources.json
   reference_files [{ file, label }] next to it (*.ref.jpg/png) are sent as the source pictures. */
async function referenceSources(id) {
  const dir = join(ROOT, 'reviews/pictures', id), f = join(dir, 'sources.json');
  if (!existsSync(f)) return [];
  const out = [];
  for (const r of (JSON.parse(await readFile(f, 'utf8')).reference_files || []).slice(0, 6)) {
    const path = join(dir, basename(String(r.file || '')));
    if (!/\.ref\.(jpe?g|png)$/i.test(path) || !existsSync(path)) continue;
    out.push({ mime: MIME[extname(path).toLowerCase()], data: (await readFile(path)).toString('base64'), label: 'reference: ' + String(r.label || basename(path)).slice(0, 68) });
  }
  return out;
}
async function sourceBuild(id) {
  const f = join(ROOT, 'reviews/pictures', id, 'sources.json');
  return existsSync(f) ? JSON.parse(await readFile(f, 'utf8')).build || null : null;
}
async function sourceTag(id) {
  const f = join(ROOT, 'reviews/pictures', id, 'sources.json');
  return existsSync(f) ? JSON.parse(await readFile(f, 'utf8')).tag || null : null;
}

const buildId = /^job-([0-9]{8}T[0-9]{6}Z-[a-f0-9]{6})$/;
async function fetchBuild(id, work) {
  const url = APP + '/api/inbox/release-review?' + new URLSearchParams({ build: id.match(buildId)[1] });
  const get = token => fetch(url, { headers: { Authorization: 'Bearer ' + token }, signal: AbortSignal.timeout(60_000) });
  let r = await get(await freshToken());
  if (shouldRetryAuth(r.status)) r = await get(await freshToken({ force: true }));
  if (!r.ok) throw new Error('ModelForge build download returned HTTP ' + r.status);
  const meta = JSON.parse(Buffer.from(r.headers.get('X-MF-Review-Model') || '', 'base64url').toString());
  if (!/^[a-f0-9]{64}$/.test(meta.sha256)) throw new Error('ModelForge did not supply a build hash');
  const glb = join(work, 'build.glb');
  await writeFile(glb, Buffer.from(await r.arrayBuffer()));
  return { ...meta, id, glb };
}

await mkdir(out, { recursive: true });
const rows = [], details = [];
let failed = 0;
for (const id of ids) {
  let entry = lib.find(m => m.id === id);
  // a private candidate not shown anywhere yet (Edgar 2026-11-29: nothing reaches him until it passes): its title and
  // summary in reviews/pictures/<id>/entry.json, its pictures the JPEG/PNG files in that folder
  const pend = join(ROOT, 'reviews/pictures', id, 'entry.json');
  if (!entry && idPattern.test(id) && existsSync(pend)) entry = { id, ...JSON.parse(await readFile(pend, 'utf8')) };
  const liveBuild = !entry && buildId.test(id);
  if (!entry && !liveBuild) { console.log(`${id}: model ID not found`); failed++; rows.push(`| ${id} | model ID not found | | | |`); continue; }
  const candidate = liveBuild || entry.workOrder;
  const fromFile = candidate || (entry.glb && existsSync(join(MODELS, entry.glb)));   // 2026-12-04: renders always come from the file itself
  let pictures;
  let work;
  try {
    if (fromFile) {
      work = await mkdtemp(join(tmpdir(), 'mf-review-'));
      if (liveBuild) {
        entry = await fetchBuild(id, work);
      }
      const file = entry.glb.startsWith('/') ? entry.glb : join(MODELS, entry.glb);
      const actual = createHash('sha256').update(await readFile(file)).digest('hex');
      if (entry.sha256 && entry.sha256 !== actual) throw new Error('the file does not match its recorded hash');
      entry.sha256 = actual;
      pictures = await prepareCandidate(entry, work);
      const extra = await detailRenders(id, actual); pictures.push(...extra.pics); entry.detailNote = extra.note;
    } else pictures = await picturesFor(entry);
    if (!pictures.length) throw new Error('No review pictures found');
  } catch (error) {
    console.log(`${id}: ${error.message}`);
    failed++;
    rows.push(`| ${entry?.title || id} | preparation failed | | | |`);
    continue;
  } finally {
    if (work) await rm(work, { recursive: true, force: true });
  }
  if (prepare) {
    await writeFile(join(out, id + '.prepared.json'), JSON.stringify({ id, sha256: entry.sha256 ?? null, pictures: pictures.map(p => p.label) }, null, 1) + '\n');
    rows.push(`| ${entry.title} | prepared only | | | |`);
    continue;
  }
  const note = join(ROOT, 'reviews/pictures', id, 'about.txt');
  const about = (entry.summary || '') + (existsSync(note) ? '\n\n' + (await readFile(note, 'utf8')).trim() : '');
  const source_uploads = await sourceList(id);
  const source_tag = await sourceTag(id), source_build = await sourceBuild(id);
  const sources = await referenceSources(id);
  const body = JSON.stringify({ id, title: entry.title, about, pictures: pictures.slice(0, 12), sources, source_uploads, source_tag, source_build, sha256: fromFile ? entry.sha256 : null, target: candidate ? 'library' : 'game' });
  const post = token => fetch(APP + '/api/inbox/release-review', { method: 'POST', signal: AbortSignal.timeout(300_000), headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' }, body });
  let r = await post(await freshToken());
  if (shouldRetryAuth(r.status)) r = await post(await freshToken({ force: true }));
  if (!r.ok) { console.log(`${id}: app answered ${r.status} ${(await r.text()).slice(0, 200)}`); failed++; rows.push(`| ${entry.title} | app error ${r.status} | | | |`); continue; }
  const rev = await r.json();
  if (candidate) rev.glb_sha256 = entry.sha256;
  if (entry.technical_failed) rev.technical_failed = true;
  rev.pictures = pictures.map(p => p.label);
  await writeFile(join(out, id + '.json'), JSON.stringify(rev, null, 1) + '\n');
  const cell = x => x.error ? `no answer (${x.error})` : `${x.verdict}, ${x.score}/10`;
  const by = n => rev.reviews.find(x => x.by === n) || { error: 'missing' };
  // Edgar 2026-12-04: a gate, not a vote. Any major finding, missing reviewer, missing photo or reference blocks.
  const gate = rev.gate || { status: 'review incomplete', reasons: ['the app did not return a gate result'] };
  if (entry.detailNote) gate.reasons = [...(gate.reasons || []), entry.detailNote];
  const tech = entry.technical_failed ? ' (technical gate failed; visual review still ran)' : '';
  rows.push(`| ${entry.title} | ${cell(by('Claude'))} | ${cell(by('Gemini'))} | ${cell(by('OpenAI'))} | **${gate.status}**${tech} |`);
  details.push(`### ${entry.title} (\`${id}\`)\n\nFile sha256: ${rev.sha256 || 'none'}\n\nGate: **${gate.status}**${gate.reasons?.length ? ' (' + gate.reasons.join('; ') + ')' : ''}\n\n` +
    `Source photos sent: ${(rev.inputs?.sources || []).join(', ') || 'none'}\n\nRenders sent: ${(rev.inputs?.renders || rev.pictures).join(', ')}\n\n` + rev.reviews.map(x => x.error ? `**${x.by}**: no answer (${x.error})` :
    `**${x.by}** (${x.model}): ${x.verdict}, ${x.score}/10. ${x.summary}\n` + x.problems.map(p => `- ${p.severity}: ${p.view ? '[' + p.view + '] ' : ''}${p.part ? p.part + ': ' : ''}${p.problem}${p.evidence ? ' (evidence: ' + p.evidence + ')' : ''}`).join('\n') +
    (x.missing_references?.length ? '\n- missing reference: ' + x.missing_references.join('; ') : '')).join('\n\n'));
  if (!rev.all_answered) failed++;
  console.log(`${id}: ` + rev.reviews.map(x => `${x.by} ${x.error ? 'no answer' : x.verdict + ' ' + x.score}`).join(', '));
}
const md = `# Release review: Claude, Gemini and OpenAI\n\n${new Date().toISOString()}\n\n| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |\n|---|---|---|---|---|\n${rows.join('\n')}\n\n${details.join('\n\n')}\n`;
await writeFile(join(out, 'summary.md'), md);
if (failed) { console.log(`${failed} model(s) ${prepare ? 'could not be prepared' : 'without three answers'}`); process.exitCode = 1; }
