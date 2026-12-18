// ModelForge standalone web app server (Railway). Node standard library only.
// Serves public/ behind a single owner password (MF_PASSWORD). Fails closed when no password is set.
import http from 'node:http';
import { createHmac, createHash, timingSafeEqual } from 'node:crypto';
import { readFile, stat, mkdir, readdir, writeFile, unlink, rename } from 'node:fs/promises';
import { createWriteStream, createReadStream, readFileSync } from 'node:fs';
import { pipeline } from 'node:stream/promises';
import { join, normalize, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { handleConnect } from './connect.mjs'; // BIRCO-APPLINK-HUB v1 + BIRCO-ASK v1
import { handleApps, handleAppRequests, handleAppConnect } from './apps-api.mjs'; // Apps API v1: other BIRCO apps read models + ask for new ones (no builds)
import { handleGen } from './gen.mjs'; // on-screen image to 3D (AI 3D pipeline step 1)
import { handleProviders } from './providers.mjs'; // funding and stall indicator for RunPod and Replicate
import { handleCorrections, versionFileFor, libraryIdForPath } from './corrections.mjs';
import { handleWardrobe } from './wardrobe.mjs'; // closet: dress from a photo or words with ModelForge's AI readers
import { handleAppearance } from './appearance.mjs';
import { handleTouchup } from './touchup.mjs';
import { handleSay } from './say.mjs';
import { handleBuilds } from './builds.mjs'; // Uploads screen: type what to make, ModelForge starts the build itself
import { handleSounds } from './sounds.mjs'; // car engine sounds made from the owner's videos
import { handleStyleSheet } from './style-sheet.mjs'; // four-view drawings in an approved sheet's style, for the owner to approve before modelling
import { handleSoundListen } from './sound-listen.mjs'; // Gemini listens to an engine clip and marks loops, blips and crackle
import { handleAudiocom } from './audiocom.mjs'; // the owner's audio.com library, for the Sounds page
import { handleModelCandidates } from './model-candidates.mjs';
import { handleCategories } from './categories.mjs'; // Move to…: put a model in another category or folder (per-model choice, kept on the volume)
import { handleRemoved } from './removed.mjs'; // Delete button: hide a model from the lists, restore from the Archive (files kept)
import { handleFaceReview } from './face-review.mjs'; // Claude, Gemini and OpenAI review a person avatar's expressions (owner only)
import { handleReleaseReview } from './release-review.mjs'; // Claude, Gemini and OpenAI review a model before it goes into the game
import { report as storageReport } from './storage.mjs'; // /api/storage: free space and size per folder on the volume
import { cleanScanRecord, scanSummary } from './scans.mjs'; // phone scan import (/scan/): the page sends a scan record with the GLB
import { moderate, mimeOf, blockAndRemove, blockedHash, blockedSession, handleModeration } from './moderation.mjs'; // content safety: every photo, note and build request is checked; flagged items are removed for everyone
import { uprightPhoto } from './photo-prep.mjs';
import { handleCharacters } from './lineage.mjs'; // Workbench Source & history: each character's source art, build and versions
import { groupUploads, readSetNames, saveSetName, cleanSetId, cleanSetName, readPins, savePin, NOT_UPLOADS } from './upload-sets.mjs'; // Uploads page: files sent together are one named set
import { handleOwnerReview } from './release-review.mjs';
import { handleIssues } from './issues.mjs'; // problem reports with screenshots, tied to the model and view // per-part looks (tap a part: colour, finish, see-through, hide), saved apart from geometry

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), 'public');
const PORT = +process.env.PORT || 8080;
const PASSWORD = process.env.MF_PASSWORD || '';
const SECRET = process.env.MF_SECRET || PASSWORD; // rotate MF_SECRET (or the password) to sign everyone out
const COOKIE = 'mf_session';
const OWNER_REVIEW = '/owner-review/';
const ownerReviewPath = path => path === '/owner-review' || path.startsWith(OWNER_REVIEW);
const reviewLogin = '/login?next=owner-review';
const candidateModel = params => {
  const model = params.get('m') || '';
  return /^candidate-[a-z0-9_-]{1,100}$/.test(model) ? model : '';
};
const modelLogin = model => '/login?next=models&m=' + encodeURIComponent(model);
const publicIcon = path => /^\/icons\/[A-Za-z0-9_-]+\.png$/.test(path);
const MAX_AGE = 60 * 60 * 24 * 180; // 180 days, so the homescreen app stays signed in
const UPLOAD_DIR = process.env.MF_UPLOAD_DIR || '/data/uploads'; // Railway volume mounted at /data
const INBOX_KEY = process.env.MF_INBOX_KEY || ''; // read-only key so a Claude session can collect uploads
const MAX_UPLOAD = 200 * 1024 * 1024;
const PUBLIC = new Set(['/login', '/healthz', '/manifest.webmanifest', '/sw.js', '/favicon.ico', '/mf-shell.js', '/mf-mobile.css', '/mf-mobile.js']); // mf-shell.js: static header/nav script, no data, so the public QC pages get the shell too
// Read-only QC access (issue #72, owner decision): these GET paths need no sign-in so the QC auditor can check the
// live site. Published models only (qc_public.json, kept equal to docs/published_models.json by CI); every write
// route, the uploads, the other pages and every unpublished or withdrawn model stay behind the password.
const HERE = fileURLToPath(new URL('.', import.meta.url));
const QC_MODELS = (() => { try { return JSON.parse(readFileSync(join(HERE, 'qc_public.json'), 'utf8')).models || []; } catch { return []; } })();
const QC_GLB = new Set(QC_MODELS.map(m => `/workbench/data/${m}.glb`));
const qcPublic = p => p === '/status/' || p === '/status/index.html' || p === '/workbench/gt40.html' || p === '/api/qc/manifest' ||
  QC_GLB.has(p) || /^\/workbench\/data\/hdri\/[A-Za-z0-9_-]+\.hdr$/.test(p) || /^\/vendor\/three\/[A-Za-z0-9_./-]+\.js$/.test(p) && !p.includes('..');
const STARTED = new Date().toISOString();
let manifest = null;
async function qcManifest() {
  if (manifest) return manifest;
  const html = await readFile(join(ROOT, 'workbench', 'gt40.html'), 'utf8');
  const sel = (html.match(/<select id="model">([\s\S]*?)<\/select>/) || [, ''])[1];
  const opts = [...sel.matchAll(/<option value="([^"]+)"[^>]*>([^<]*)<\/option>/g)].map(m => ({ id: m[1], label: m[2] }));
  const glbs = {};
  for (const m of QC_MODELS) {
    try { const b = await readFile(join(ROOT, 'workbench', 'data', m + '.glb')); glbs[m] = { path: `/workbench/data/${m}.glb`, bytes: b.length, sha256: createHash('sha256').update(b).digest('hex') }; }
    catch { glbs[m] = { path: `/workbench/data/${m}.glb`, missing: true }; }
  }
  manifest = { git_sha: process.env.RAILWAY_GIT_COMMIT_SHA || null, git_branch: process.env.RAILWAY_GIT_BRANCH || null,
    deployment_id: process.env.RAILWAY_DEPLOYMENT_ID || null, deployed_at: STARTED,
    viewer: '/workbench/gt40.html', viewer_default_model: opts[0] ? opts[0].id : null, dropdown_models: opts, published_glbs: glbs };
  return manifest;
}

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.webmanifest': 'application/manifest+json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.glb': 'model/gltf-binary', '.css': 'text/css', '.webp': 'image/webp', '.hdr': 'application/octet-stream', '.wav': 'audio/wav' };

const sign = v => createHmac('sha256', SECRET).update(v).digest('base64url');
const token = () => { const exp = Math.floor(Date.now() / 1000) + MAX_AGE; return `${exp}.${sign(String(exp))}`; };
const same = (a, b) => { const x = Buffer.from(a), y = Buffer.from(b); return x.length === y.length && timingSafeEqual(x, y); };
function authed(req) {
  const m = (req.headers.cookie || '').match(/(?:^|;\s*)mf_session=([^;]+)/); if (!m) return false;
  const [exp, sig] = m[1].split('.'); return !!sig && +exp > Date.now() / 1000 && same(sig, sign(exp));
}
const fails = new Map(); // ip -> [count, firstAt]; 10 wrong passwords per 15 minutes
function limited(ip) { const f = fails.get(ip); if (!f) return false; if (Date.now() - f[1] > 9e5) { fails.delete(ip); return false; } return f[0] >= 10; }
const security = { 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY' };

// /login in the BIRCO standard look (BIRCO-DESIGN-SPEC-v1.1: PontiMax IQ sign-in layout and tokens; accent orange).
const loginPage = (msg, action = '/login') => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Sign in · ModelForge</title><link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/icons/icon-192.png"><link rel="apple-touch-icon" href="/icons/apple-touch-icon.png"><meta name="theme-color" content="#0F2437">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="ModelForge">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600&family=IBM+Plex+Sans:wght@400;600&family=Montserrat:wght@800&display=swap">
<style>
:root{--bg:#e9edf2;--panel:#fff;--panel2:#f3f5f8;--ink:#0f1d2e;--mute:#566579;--line:#d3dae4;--accent:#e8590c;--on-accent:#ffffff;--bad:#c42b2b}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0a131e;--panel:#111d2b;--panel2:#172638;--ink:#e3eaf3;--mute:#93a3b8;--line:#253850;--accent:#ff7a2e;--on-accent:#1a0d04;--bad:#ff6b6b}}
:root[data-theme="dark"]{--bg:#0a131e;--panel:#111d2b;--panel2:#172638;--ink:#e3eaf3;--mute:#93a3b8;--line:#253850;--accent:#ff7a2e;--on-accent:#1a0d04;--bad:#ff6b6b}
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;color:var(--ink);font:15px/1.5 "IBM Plex Sans",system-ui,sans-serif;
background:linear-gradient(180deg,#0F2437 0,#070f19 340px,var(--bg) 340px)}
.hero{width:100%;padding:56px 16px 40px;text-align:center}
.wm{font:800 34px/1 Montserrat,system-ui,sans-serif;letter-spacing:.04em;color:#C0C6CC;margin:0}.wm b{color:#007BFF;font-weight:800}
.tag{margin:10px 0 0;color:#C0C6CC;font:600 12px/1 "IBM Plex Sans",system-ui,sans-serif;letter-spacing:.3em;text-transform:uppercase}
main{width:min(420px,calc(100vw - 32px));background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:20px}
h1{font:600 26px/1.1 "Barlow Condensed",system-ui,sans-serif;margin:0 0 4px}.sub{margin:0 0 16px;color:var(--mute)}
label{display:block;font-weight:600;margin:0 0 6px}
input{width:100%;font:inherit;height:42px;padding:0 12px;border-radius:6px;border:1px solid var(--line);background:var(--panel2);color:var(--ink)}
input:focus{outline:2px solid var(--accent);outline-offset:1px}
button{width:100%;height:42px;margin-top:16px;font:600 15px "IBM Plex Sans",system-ui,sans-serif;border:0;border-radius:6px;background:var(--accent);color:var(--on-accent);cursor:pointer}
.err{margin:10px 0 0;color:var(--bad);min-height:1.2em}
.help{margin:12px 0 0;color:var(--mute);font-size:13px}
.foot{margin:20px 0 32px;color:var(--mute);font-size:13px;text-align:center}
</style></head><body><div class="hero"><p class="wm">MODEL<b>FORGE</b></p><p class="tag">3D model studio</p></div>
<main><form method="post" action="${action.replaceAll('&', '&amp;')}"><h1>Sign in</h1><p class="sub">Your ModelForge models, on any device.</p>
<label for="pw">Password</label><input id="pw" type="password" name="password" autocomplete="current-password" autofocus required>
<button>Sign in</button><p class="err" role="alert">${msg}</p><p class="help">Forgot the password? Ask the ModelForge owner.</p></form></main>
<p class="foot">ModelForge · a BIRCO, Inc. product</p></body></html>`;

function send(res, code, body, headers = {}) { res.writeHead(code, { ...security, ...headers }); res.end(body); }
const json = (res, code, obj) => send(res, code, JSON.stringify(obj), { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });

// ---------- uploads (stored on the Railway volume) ----------
const safeName = n => String(n || 'file').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9._-]+/g, '_').replace(/^[._]+/, '').slice(-120) || 'file';
const stored = name => { if (!/^[0-9TZ-]+_[A-Za-z0-9._-]+$/.test(name || '') || name.endsWith('.meta.json')) return null; return join(UPLOAD_DIR, name); };
async function listUploads() {
  let names = []; try { names = await readdir(UPLOAD_DIR); } catch { return []; }
  const out = [];
  for (const n of names) { if (n.endsWith('.meta.json') || n.endsWith('.part') || NOT_UPLOADS.has(n)) continue;
    let meta = {}; try { meta = JSON.parse(await readFile(join(UPLOAD_DIR, n + '.meta.json'), 'utf8')); } catch {}
    try { const st = await stat(join(UPLOAD_DIR, n)); out.push({ name: n, original: meta.original || n, note: meta.note || '', type: meta.type || '', size: st.size, uploaded: meta.uploaded || st.mtime.toISOString(), ...(meta.sha256 ? { sha256: meta.sha256 } : {}), ...(meta.scan ? { scan: meta.scan } : {}), ...(meta.scan_source_for ? { scan_source_for: meta.scan_source_for } : {}), ...(meta.private ? { private: true } : {}), ...(meta.capture ? { capture: meta.capture } : {}), ...(meta.moderation ? { moderation: meta.moderation.status } : {}), ...(meta.set ? { set: meta.set } : {}) }); } catch {} }
  return out.sort((a, b) => b.uploaded.localeCompare(a.uploaded));
}
async function receiveUpload(req, res) {
  const len = +req.headers['content-length'] || 0;
  if (!len) return json(res, 400, { error: 'empty upload' });
  if (len > MAX_UPLOAD) return json(res, 413, { error: 'file is larger than 200 MB' });
  let original = 'file'; try { original = decodeURIComponent(req.headers['x-filename'] || 'file'); } catch {}
  let note = ''; try { note = decodeURIComponent(req.headers['x-note'] || '').slice(0, 2000); } catch {}
  try { await mkdir(UPLOAD_DIR, { recursive: true }); } catch { return json(res, 503, { error: 'storage is not attached yet' }); }
  const name = new Date().toISOString().replace(/[:.]/g, '-') + '_' + safeName(original), dest = join(UPLOAD_DIR, name);
  let scan = null; try { scan = cleanScanRecord(decodeURIComponent(req.headers['x-scan'] || '')); } catch {}   // /scan/: the record of a converted phone scan
  if (scan && !/\.glb$/i.test(original)) scan = null;
  const scanSourceFor = /^[A-Za-z0-9._ -]{1,120}$/.test(req.headers['x-scan-source'] || '') ? String(req.headers['x-scan-source']) : null;   // an original scan file kept beside its GLB
  if (scan) note = note || scanSummary(scan);
  const isPrivate = req.headers['x-private'] === '1' || !!scan?.people;   // a person (Capture page, a scan flagged as a person): kept off the public GitHub copies; the AI reviewers do see it (Edgar 2026-12-10)
  let capture = null; try { const c = JSON.parse(decodeURIComponent(req.headers['x-capture'] || '') || 'null');   // Capture page: where the phone was for this frame
    if (c && /^[A-Za-z0-9-]{6,40}$/.test(c.session || '')) capture = { session: c.session, i: Number.isInteger(c.i) ? c.i : null, heading: c.heading != null && Number.isFinite(+c.heading) ? Math.round(+c.heading * 10) / 10 : null,
      pitch: c.pitch != null && Number.isFinite(+c.pitch) ? Math.round(+c.pitch * 10) / 10 : null, sharp: c.sharp != null && Number.isFinite(+c.sharp) ? Math.round(+c.sharp) : null, view: ['front', 'left', 'back', 'right', 'other'].includes(c.view) ? c.view : null }; } catch {}
  const set = cleanSetId(req.headers['x-set']);   // Uploads page: every file chosen together shares one set id
  const hash = createHash('sha256');
  let got = 0; req.on('data', c => { got += c.length; hash.update(c); if (got > MAX_UPLOAD) req.destroy(); });
  try { await pipeline(req, createWriteStream(dest + '.part')); await rename(dest + '.part', dest); }
  catch { await unlink(dest + '.part').catch(() => {}); return json(res, 400, { error: 'upload interrupted' }); }
  const sha256 = hash.digest('hex');
  // content safety (Edgar 2026-12-10): a file or capture that was blocked before never comes back in
  const was = await blockedHash(sha256) || (capture && await blockedSession(capture.session));
  if (was) { await unlink(dest).catch(() => {}); return json(res, 403, { error: 'This was blocked earlier as not allowed in ModelForge, so it was not saved.', blocked: true }); }
  const type = String(req.headers['content-type'] || ''), mime = mimeOf(original, type);
  let check;
  if (mime) { let buf = await readFile(dest); if (mime === 'image/jpeg') { const u = await uprightPhoto(buf, 1280).catch(() => null); if (u?.changed) buf = u.buf; } check = await moderate({ texts: [note], images: [{ buf, mime }] }); }
  else check = await moderate({ texts: [note] });
  await writeFile(dest + '.meta.json', JSON.stringify({ original, note, type, uploaded: new Date().toISOString(), sha256, ...(scan ? { scan } : {}), ...(scanSourceFor ? { scan_source_for: scanSourceFor } : {}), ...(isPrivate || capture ? { private: true } : {}), ...(capture ? { capture } : {}), ...(set ? { set } : {}),
    moderation: { status: check.status, by: check.by, at: check.at, ...(check.why ? { why: check.why } : {}) } }));
  if (check.status === 'flagged') {
    await blockAndRemove({ what: capture ? 'capture photo' : 'upload', flag: check, uploads: [name], sessions: capture ? [capture.session] : [], hashes: [sha256] });
    return json(res, 422, { error: 'Not allowed in ModelForge: this was flagged as inappropriate (' + check.categories.join(', ') + ') and has been removed' + (capture ? ', with the rest of this capture' : '') + '. The owner can see the record on the Uploads page.', blocked: true });
  }
  if (scan) return json(res, 200, { ok: true, name, sha256, scan });
  json(res, 200, { ok: true, name, sha256 });
}
async function sendUpload(req, res, name, download) {
  const file = stored(name); if (!file) return send(res, 404, 'Not found');
  try { const st = await stat(file); let type = 'application/octet-stream'; try { type = JSON.parse(await readFile(file + '.meta.json', 'utf8')).type || type; } catch {}
    if (!/^(image\/(png|jpeg|webp|gif|heic|heif)|model\/gltf-binary|application\/(pdf|octet-stream))$/.test(type)) type = 'application/octet-stream'; // never serve uploaded HTML/SVG inline
    res.writeHead(200, { ...security, 'Content-Type': type, 'Content-Length': st.size, 'Cache-Control': 'private, no-store', 'Content-Security-Policy': "default-src 'none'; img-src 'self'", ...(download ? { 'Content-Disposition': `attachment; filename="${name}"` } : {}) });
    if (req.method === 'HEAD') return res.end(); await pipeline(createReadStream(file), res);
  } catch { if (!res.headersSent) send(res, 404, 'Not found'); }
}

const ETAGS = new Map();
async function serveFile(req, res, path, override = null) {
  if (path.endsWith('/')) path += 'index.html';
  const file = override || normalize(join(ROOT, decodeURIComponent(path)));
  if (!override && !file.startsWith(ROOT + '/')) return send(res, 404, 'Not found');
  try {
    const st = await stat(file); if (!st.isFile()) return send(res, 404, 'Not found');
    const ext = extname(file), cache = (file.startsWith(join(ROOT, OWNER_REVIEW)) || path === '/api/model-candidates/file') ? 'private, no-store'
      : path.startsWith('/vendor/') ? 'private, max-age=86400' : 'no-cache';
    const key = `${st.size}:${st.mtimeMs}`; let ent = ETAGS.get(file), body;
    if (!ent || ent.key !== key) { body = await readFile(file); ent = { key, tag: '"' + createHash('sha256').update(body).digest('base64url').slice(0, 22) + '"' }; ETAGS.set(file, ent); } // tag from the file's bytes, so a changed file always gets a new tag
    const head = { 'Cache-Control': cache, ETag: ent.tag };
    if (req.headers['if-none-match'] === ent.tag) return send(res, 304, undefined, head); // unchanged: the phone keeps its copy, nothing re-downloads
    send(res, 200, req.method === 'HEAD' ? undefined : body || await readFile(file), { 'Content-Type': TYPES[ext] || 'application/octet-stream', 'Content-Length': st.size, ...head });
  } catch { send(res, 404, 'Not found'); }
}

const HTTP_SERVER = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x'), path = url.pathname;
  if (path === '/healthz') return send(res, 200, 'ok');
  if (path === '/api/storage' && req.method === 'GET') { // owner only: how full the /data volume is, per folder
    if (!PASSWORD || !authed(req)) return json(res, 401, { error: 'Sign in first.' });
    try { return json(res, 200, await storageReport({ fresh: url.searchParams.has('fresh') })); } catch (e) { return json(res, 503, { error: 'Storage report unavailable.' }); }
  }
  if (path.startsWith('/api/inbox/issues') || path === '/api/issues' || path.startsWith('/api/issues/')) { // problem reports: owner pages, plus the GitHub sync workflow
    if (!PASSWORD && !path.startsWith('/api/inbox/')) return send(res, 503, 'ModelForge is not configured yet (MF_PASSWORD missing).');
    try { return await handleIssues(req, res, url, { json, send, security, authed: r => !!PASSWORD && authed(r), inboxKeyOk: k => !!INBOX_KEY && !!k && same(sign('k:' + k), sign('k:' + INBOX_KEY)) }); }
    catch (e) { console.error('issues route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong. Nothing was saved.' }); return; }
  }
  if (path.startsWith('/api/inbox/builds') || path === '/api/builds' || (path.startsWith('/api/builds/') && path !== '/api/builds/review')) { // builds from the Uploads screen, plus the app-builds workflow
    if (!PASSWORD && !path.startsWith('/api/inbox/')) return send(res, 503, 'ModelForge is not configured yet (MF_PASSWORD missing).');
    try { return await handleBuilds(req, res, url, { json, send, security, authed: r => !!PASSWORD && authed(r), inboxKeyOk: k => !!INBOX_KEY && !!k && same(sign('k:' + k), sign('k:' + INBOX_KEY)) }); }
    catch (e) { console.error('builds route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong. Nothing was started.' }); return; }
  }
  if (path === '/api/inbox/sound-listen') { // sound-listen workflow (GitHub Actions identity): Gemini listens to an engine clip
    try { return await handleSoundListen(req, res, url, { json }); }
    catch (e) { console.error('sound listen route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong.' }); return; }
  }
  if (path === '/api/inbox/style-sheet') { // style-sheet workflow (GitHub Actions identity): a new subject drawn like approved sheets
    try { return await handleStyleSheet(req, res, url, { json }); }
    catch (e) { console.error('style sheet route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong.' }); return; }
  }
  if (path === '/api/inbox/release-review') { // release-review workflow (GitHub Actions identity): three AI reviews of a model
    try { return await handleReleaseReview(req, res, url, { json, send, buildEdit: id => versionFileFor(ROOT, 'generated', id), readUpload: name => { const f = stored(name); return f ? readFile(f) : Promise.reject(new Error('bad name')); }, listUploads }); }
    catch (e) { console.error('release review route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong.' }); return; }
  }
  if (path.startsWith('/api/inbox')) { // read-only access for Claude sessions with the inbox key
    if (!INBOX_KEY || !same(sign('k:' + (url.searchParams.get('key') || '')), sign('k:' + INBOX_KEY))) return send(res, 403, 'Forbidden');
    if (path === '/api/inbox') return json(res, 200, await listUploads());
    if (path === '/api/inbox/file') return sendUpload(req, res, url.searchParams.get('name'), true);
    return send(res, 404, 'Not found');
  }
  if (path.startsWith('/.well-known/') || path.startsWith('/oauth/') || path.startsWith('/api/connect/')) { // PontiMax Assistant IQ link
    try { if (await handleConnect(req, res, url, { authed: req2 => !!PASSWORD && authed(req2) })) return; } catch { if (!res.headersSent) return send(res, 400, 'Bad request'); return; }
  }
  if (path.startsWith('/api/apps/connect/')) { // one-tap Connect for Perceptifx: owner taps Allow, the app gets its own key
    try { return await handleAppConnect(req, res, url, { json, authed: r => !!PASSWORD && authed(r) }); }
    catch (e) { console.error('app connect route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong.' }); return; }
  }
  if (path.startsWith('/api/apps/v1/')) { // Apps API v1 (Perceptifx): app key only, read models + queue requests; never starts a build
    try { await handleApps(req, res, url, { json, root: ROOT, origin: (process.env.MF_PUBLIC_URL || 'https://modelforge-web-production.up.railway.app').replace(/\/$/, '') }); }
    catch (e) { console.error('apps route:', e.message); if (!res.headersSent) json(res, 500, { error: 'Something went wrong. Nothing was saved.' }); }
    return;
  }
  if (path === '/api/app-requests' || path === '/api/app-requests/decide' || path === '/api/app-keys' || path === '/api/app-keys/revoke') { // owner: app requests + app keys
    if (!PASSWORD) return send(res, 503, 'ModelForge is not configured yet (MF_PASSWORD missing).');
    try { return await handleAppRequests(req, res, url, { json, authed: r => authed(r) }); }
    catch (e) { console.error('app requests route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong. Nothing was saved.' }); return; }
  }
  if (!PASSWORD) return send(res, 503, 'ModelForge is not configured yet (MF_PASSWORD missing).');
  const returnToReview = path === '/login' && url.searchParams.get('next') === 'owner-review';
  const returnModel = path === '/login' && url.searchParams.get('next') === 'models' ? candidateModel(url.searchParams) : '';
  const loginAction = returnModel ? modelLogin(returnModel) : returnToReview ? reviewLogin : '/login';
  if (path === '/login' && req.method === 'POST') {
    const ip = (req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').split(',')[0].trim();
    if (limited(ip)) return send(res, 429, loginPage('Too many tries. Wait 15 minutes.', loginAction), { 'Content-Type': 'text/html; charset=utf-8' });
    let body = ''; for await (const c of req) { body += c; if (body.length > 4096) return send(res, 413, 'Too large'); }
    const pw = new URLSearchParams(body).get('password') || '';
    if (same(sign('pw:' + pw), sign('pw:' + PASSWORD))) {
      fails.delete(ip);
      return send(res, 303, '', { Location: returnModel ? '/models/?m=' + encodeURIComponent(returnModel) : returnToReview ? OWNER_REVIEW : '/', 'Set-Cookie': `${COOKIE}=${token()}; Path=/; Max-Age=${MAX_AGE}; HttpOnly; Secure; SameSite=Lax` });
    }
    const f = fails.get(ip) || [0, Date.now()]; f[0]++; fails.set(ip, f);
    return send(res, 401, loginPage('Wrong password.', loginAction), { 'Content-Type': 'text/html; charset=utf-8' });
  }
  if (path === '/login') return send(res, 200, loginPage('', loginAction), { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-cache' });
  if (path === '/logout') return send(res, 303, '', { Location: '/login', 'Set-Cookie': `${COOKIE}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax` });
  if (path.startsWith('/api/uploads')) {
    if (!authed(req)) return json(res, 401, { error: 'signed out' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'bad request' }); // custom header blocks cross-site form posts
    if (path === '/api/uploads' && req.method === 'POST') return receiveUpload(req, res);
    if (path === '/api/uploads' && req.method === 'GET') return json(res, 200, await listUploads());
    if (path === '/api/uploads/sets' && req.method === 'GET') return json(res, 200, { sets: groupUploads(await listUploads(), await readSetNames(UPLOAD_DIR)) });
    if (path === '/api/uploads/pins' && req.method === 'GET') return json(res, 200, { pins: await readPins(UPLOAD_DIR) });
    if (path === '/api/uploads/pins' && req.method === 'POST') { let b = ''; for await (const c of req) { b += c; if (b.length > 4096) return json(res, 413, { error: 'too large' }); }
      let d = {}; try { d = JSON.parse(b); } catch {} let pins = null;
      try { await mkdir(UPLOAD_DIR, { recursive: true }); pins = await savePin(UPLOAD_DIR, d.id, d.pin !== false); } catch { return json(res, 503, { error: 'storage is not attached yet' }); }
      return pins ? json(res, 200, { ok: true, pins }) : json(res, 400, { error: 'bad build' }); }
    if (path === '/api/uploads/set-name' && req.method === 'POST') { let b = ''; for await (const c of req) { b += c; if (b.length > 4096) return json(res, 413, { error: 'too large' }); }
      let d = {}; try { d = JSON.parse(b); } catch {} const id = cleanSetId(d.id); if (!id) return json(res, 400, { error: 'bad set' });
      try { await mkdir(UPLOAD_DIR, { recursive: true }); await saveSetName(UPLOAD_DIR, id, d.name); } catch { return json(res, 503, { error: 'storage is not attached yet' }); }
      return json(res, 200, { ok: true, id, name: cleanSetName(d.name) }); }
    if (path === '/api/uploads/file' && req.method === 'GET' && !url.searchParams.has('original') && !url.searchParams.has('download')) { // an accepted edit (Rig it) replaces what the viewer gets, never the uploaded file
      const v = await versionFileFor(ROOT, 'upload', url.searchParams.get('name') || ''); if (v) return serveFile(req, res, path, v);
    }
    if (path === '/api/uploads/file' && (req.method === 'GET' || req.method === 'HEAD')) return sendUpload(req, res, url.searchParams.get('name'), url.searchParams.has('download'));
    if (path === '/api/uploads/delete' && req.method === 'POST') { const f = stored(url.searchParams.get('name')); if (!f) return json(res, 404, { error: 'not found' });
      await unlink(f).catch(() => {}); await unlink(f + '.meta.json').catch(() => {}); return json(res, 200, { ok: true }); }
    return json(res, 405, { error: 'method not allowed' });
  }
  if (path === '/api/client-log') { // a page's script error, written to the server log (2026-11-23: a phone-only failure was silent)
    if (!authed(req)) return json(res, 401, { error: 'signed out' });
    if (req.method !== 'POST' || req.headers['x-mf'] !== '1') return json(res, 403, { error: 'bad request' });
    let b = ''; for await (const c of req) { b += c; if (b.length > 4096) return send(res, 413, 'Too large'); }
    console.log('client-error ' + JSON.stringify(b.slice(0, 2000)));
    return json(res, 200, { ok: true });
  }
  if (path === '/api/face-review') { // private person avatars: face crops + renders to the three APIs, structured fixes back; nothing stored
    const fk = process.env.MF_FACE_REVIEW_KEY || '', bk = String(req.headers.authorization || '').replace(/^Bearer /, '');
    const keyOk = !!fk && !!bk && same(sign('f:' + bk), sign('f:' + fk));   // private avatar pipeline in a Claude build session (key set fresh on Railway, stored nowhere else)
    if (!keyOk && !authed(req)) return json(res, 401, { error: 'signed out' });
    if (!keyOk && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'bad request' });
    try { return await handleFaceReview(req, res, { json }); }
    catch (e) { console.error('face review route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong.' }); return; }
  }
  if (path === '/api/moderation' || path.startsWith('/api/moderation/')) { // content safety audit (owner): what was blocked and why, never the material
    if (!authed(req)) return json(res, 401, { error: 'Sign in first.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    try { return await handleModeration(req, res, url, { json }); } catch (e) { console.error('moderation route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong. Nothing was changed.' }); return; }
  }
  if (path === '/api/builds/review') { // Workbench "Ask the AI reviewers": renders from the page + the build's own photos to Claude, Gemini and OpenAI, kept in the app
    if (!authed(req)) return json(res, 401, { error: 'Sign in first.' });
    if (req.method !== 'POST' || req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    try { return await handleOwnerReview(req, res, url, { json, buildEdit: id => versionFileFor(ROOT, 'generated', id) }); }
    catch (e) { console.error('owner review route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong.' }); return; }
  }
  if (path === '/api/corrections' || path.startsWith('/api/corrections/')) {
    if (!authed(req)) return json(res, 401, { error: 'Sign in to access model corrections.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    return handleCorrections(req, res, url, { json, send, root: ROOT });
  }
  if (path === '/api/say' || path === '/api/say/status' || path.startsWith('/api/voice/')) { // Workbench Say box + voices: our engine or ElevenLabs, all keys stay on the server
    if (!authed(req)) return json(res, 401, { error: 'Sign in to use the voice.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    return handleSay(req, res, url, { json, send });
  }
  if (path === '/api/wardrobe' || path.startsWith('/api/wardrobe/')) { // Workbench closet: wear what is in a photo (or typed), picked by Claude/Gemini/OpenAI
    if (!authed(req)) return json(res, 401, { error: 'Sign in to use the wardrobe.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    try { return await handleWardrobe(req, res, url, { json }); }
    catch (e) { console.error('wardrobe route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong.' }); return; }
  }
  if (path === '/api/touchup' || path.startsWith('/api/touchup/')) { // Workbench Touch up: Fix skin, Smooth, Fill hole, saved as new versions (originals kept)
    if (!authed(req)) return json(res, 401, { error: 'Sign in to save touch-ups.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    return handleTouchup(req, res, url, { json, root: ROOT });
  }
  if (path === '/api/appearance' || path.startsWith('/api/appearance/')) {
    if (!authed(req)) return json(res, 401, { error: 'Sign in to save looks.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    return handleAppearance(req, res, url, { json, send, root: ROOT });
  }
  if (path.startsWith('/api/audiocom/')) {
    if (!authed(req)) return path === '/api/audiocom/callback' ? send(res, 303, '', { Location: '/login' }) : json(res, 401, { error: 'Sign in first.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    return handleAudiocom(req, res, url, { json, send });
  }
  if (path === '/api/sounds' || path.startsWith('/api/sounds/')) {
    if (!authed(req)) return json(res, 401, { error: 'Sign in to use car sounds.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    if (path === '/api/sounds/listen') { try { return await handleSoundListen(req, res, url, { json }); } catch (e) { console.error('sound listen route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong.' }); return; } }
    return handleSounds(req, res, url, { json, send, root: ROOT });
  }
  if (path === '/api/model-candidates' || path.startsWith('/api/model-candidates/')) {
    if (!authed(req)) return json(res, 401, { error: 'Sign in to review candidates.' });
    try { return await handleModelCandidates(req, res, url, { json, serveFile, root: ROOT }); }
    catch (error) {
      console.error('candidate review:', error.message);
      return json(res, 503, { error: 'Candidate review is temporarily unavailable.' });
    }
  }
  if (path === '/api/characters') { // character source records (lineage.mjs): source art, build, every version with what it changed
    if (!authed(req)) return json(res, 401, { error: 'Sign in first.' });
    return handleCharacters(req, res, { json });
  }
  if (path === '/api/providers') { // funding and stall indicator (providers.mjs): signed-in owner only; keys never leave the server
    if (!authed(req)) return json(res, 401, { error: 'Sign in first.' });
    if (await handleProviders(req, res, url, { json })) return;
  }
  if (path === '/api/removed' || path.startsWith('/api/removed/')) { // Delete button (models move to Deleted models; nothing is erased)
    if (!authed(req)) return json(res, 401, { error: 'Sign in to delete or restore models.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    try { return await handleRemoved(req, res, url, { json }); } catch (e) { console.error('removed route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong. Nothing was changed.' }); return; }
  }
  if (path === '/api/categories' || path.startsWith('/api/categories/')) { // Move to… on the Models page
    if (!authed(req)) return json(res, 401, { error: 'Sign in to move models.' });
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'Bad request.' });
    try { return await handleCategories(req, res, url, { json }); } catch (e) { console.error('categories route:', e.message); if (!res.headersSent) return json(res, 500, { error: 'Something went wrong. Nothing was moved.' }); return; }
  }
  if (path.startsWith('/api/gen/')) { // image to 3D: sign-in required; POST also needs the app header (blocks cross-site posts)
    if (!authed(req)) return json(res, 401, { error: 'signed out' });
    if (path === '/api/gen/file' && url.searchParams.get('f') === 'model.glb' && req.method === 'GET') { // an accepted in-app edit replaces what the viewer gets, never the stored file
      const v = await versionFileFor(ROOT, 'generated', url.searchParams.get('id') || ''); if (v) return serveFile(req, res, path, v);
    }
    if (path === '/api/gen/file' && url.searchParams.get('f') === 'model_parts.glb' && req.method === 'GET') { // the same for the split copy
      const v = await versionFileFor(ROOT, 'generated', (url.searchParams.get('id') || '') + '~parts'); if (v) return serveFile(req, res, path, v);
    }
    if (req.method === 'POST' && req.headers['x-mf'] !== '1') return json(res, 403, { error: 'bad request' });
    if (await handleGen(req, res, url, { json, security })) return;
    return json(res, 404, { error: 'not found' });
  }
  if (req.method !== 'GET' && req.method !== 'HEAD') return send(res, 405, 'Method not allowed');
  if (path === '/api/qc/manifest') return json(res, 200, await qcManifest());
  if (!PUBLIC.has(path) && !qcPublic(path) && !publicIcon(path) && !authed(req)) {
    const page = path === '/owner-review' || path === OWNER_REVIEW || path === OWNER_REVIEW + 'index.html';
    const model = path === '/models/' ? candidateModel(url.searchParams) : '';
    return send(res, 303, '', { Location: model ? modelLogin(model) : page ? reviewLogin : '/login', ...(ownerReviewPath(path) ? { 'Cache-Control': 'private, no-store' } : {}) });
  }
  if (path === '/owner-review' || path === OWNER_REVIEW || path === OWNER_REVIEW + 'index.html') {
    const model = url.searchParams.get('model');
    return send(res, 303, '', { Location: '/models/' + (model ? '?m=' + encodeURIComponent('candidate-' + model) : ''), 'Cache-Control': 'private, no-store' });
  }
  if (ownerReviewPath(path)) return serveFile(req, res, path);
  if (path === '/api/version') return json(res, 200, { name: 'ModelForge', commit: (process.env.RAILWAY_GIT_COMMIT_SHA || '').slice(0, 7) || null, // MF-D2 About stamp
    branch: process.env.RAILWAY_GIT_BRANCH || null, deployed_at: STARTED });
  if (path === '/favicon.ico') return serveFile(req, res, '/icons/favicon.ico');
  if (path === '/' || path === '/index.html') return send(res, 302, '', { Location: '/models/' }); // open on the model list (AI 3D models + Make a 3D model)
  if (path.endsWith('.glb') && !url.searchParams.has('original') && authed(req)) { // accepted in-app edits: the viewer gets the current version; the shipped file stays as it is
    const lib = await libraryIdForPath(ROOT, path);
    if (lib) { const v = await versionFileFor(ROOT, lib.source, lib.id); if (v) return serveFile(req, res, path, v); }
  }
  return serveFile(req, res, path);
}).listen(PORT, () => console.log(`ModelForge listening on ${PORT}`));
HTTP_SERVER.requestTimeout = 20 * 60e3;   // a phone uploading a long video for a voice (up to 200 MB) needs more than Node's 5-minute default
if (process.env.MF_KEYCHECK === '1') setTimeout(() => import('./references.mjs').then(m => m.keyCheck()).catch(() => {}), 3000); // one-off image key check, see references.mjs
