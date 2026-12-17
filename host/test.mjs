// Smoke test: node test.mjs (starts the server on a spare port and checks auth + files).
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const tmp = mkdtempSync(join(tmpdir(), 'mf-up-'));
const catDir = mkdtempSync(join(tmpdir(), 'mf-cat-'));
const port = 18080 + Math.floor(Math.random() * 1000), base = `http://127.0.0.1:${port}`;
const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass', MF_INBOX_KEY: 'inbox-key', MF_UPLOAD_DIR: tmp, MF_GEN_DIR: mkdtempSync(join(tmpdir(), 'mf-gen-')), MF_REMOVED_DIR: mkdtempSync(join(tmpdir(), 'mf-rm-')), MF_CATEGORIES_DIR: catDir, REPLICATE_API_TOKEN: '', MF_SPEND_CAP_USD: '' }, stdio: 'inherit' });
await new Promise(r => setTimeout(r, 600));
const ok = (c, m) => { if (!c) { console.error('FAIL', m); srv.kill(); process.exit(1); } console.log('ok', m); };
try {
  let r = await fetch(base + '/', { redirect: 'manual' }); ok(r.status === 303 && r.headers.get('location') === '/login', 'home redirects to login');
  r = await fetch(base + '/workbench/data/candidate_c9.glb', { redirect: 'manual' }); ok(r.status === 303, 'models need sign-in');
  r = await fetch(base + '/manifest.webmanifest'); ok(r.ok && (await r.json()).short_name === 'ModelForge', 'manifest is public');
  r = await fetch(base + '/icons/icon-192.png'); ok(r.ok, 'icon is public');
  r = await fetch(base + '/login'); { const h = await r.text(); ok(r.ok && h.includes('"Barlow Condensed"') && h.includes('"IBM Plex Sans"') && h.includes('#ff7a2e') && h.includes('#e8590c') && h.includes('MODEL<b>FORGE</b>') && !h.includes('#f97316') && !h.includes('#15171a'), 'login page uses the BIRCO standard look (spec v1.1)'); }
  r = await fetch(base + '/login', { method: 'POST', body: 'password=nope', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' }); ok(r.status === 401, 'wrong password refused');
  r = await fetch(base + '/login', { method: 'POST', body: 'password=test-pass', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' }); ok(r.status === 303, 'right password accepted');
  const cookie = r.headers.get('set-cookie').split(';')[0];
  {
    const review = '/owner-review/';
    r = await fetch(base + review, { redirect: 'manual' });
    ok(r.status === 303 && r.headers.get('location') === '/login?next=owner-review', 'Owner Review requires sign-in');
    r = await fetch(base + '/login?next=owner-review', { method: 'POST', body: 'password=test-pass', redirect: 'manual' });
    ok(r.status === 303 && r.headers.get('location') === review, 'Owner Review sign-in returns to the review');
    const manifestPath = review + 'batch-01.json';
    r = await fetch(base + manifestPath, { headers: { cookie } });
    const batch = await r.json();
    ok(r.ok && batch.models.length === 10, 'Owner Review serves the ten staged models');
    const exports = batch.models.flatMap(model => model.levels.flatMap(({old, new: revision}) => [old, revision].filter(Boolean)));
    for (const path of [manifestPath, ...exports.map(file => file.path)]) {
      r = await fetch(base + path, { method: 'HEAD', redirect: 'manual' });
      ok(r.status === 303 && r.headers.get('cache-control') === 'private, no-store', 'signed-out access refused: ' + path);
    }
  }
  r = await fetch(base + '/', { headers: { cookie }, redirect: 'manual' }); ok(r.status === 302 && r.headers.get('location') === '/models/', 'home opens the model list');
  for (const u of ['/workbench/data/candidate_c9.glb', '/generator/m/f350_g3_2024.glb']) { r = await fetch(base + u, { headers: { cookie } }); ok(r.ok && r.headers.get('content-type') === 'model/gltf-binary', 'model served after sign-in: ' + u); }
  r = await fetch(base + '/../server.mjs', { headers: { cookie } }); ok(r.status === 404 || r.status === 303 || r.ok === false || !(await r.text()).includes('createHmac'), 'no path traversal');
  r = await fetch(base + '/%2e%2e/server.mjs', { headers: { cookie } }); ok(!(await r.text()).includes('createHmac'), 'no encoded path traversal');
  r = await fetch(base + '/', { headers: { cookie: 'mf_session=9999999999.forged' } , redirect: 'manual'}); ok(r.status === 303, 'forged cookie refused');
  // Delete button (2026-11-28): models move to Deleted models, Restore brings them back, nothing is erased
  { const RM = { cookie, 'X-MF': '1', 'Content-Type': 'application/json' };
    r = await fetch(base + '/api/removed', {}); ok(r.status === 401, 'deleted list needs sign-in');
    r = await fetch(base + '/api/removed/delete', { method: 'POST', headers: { cookie, 'Content-Type': 'application/json' }, body: '{"key":"boss429_v4"}' }); ok(r.status === 403, 'delete needs the app header');
    r = await fetch(base + '/api/removed/delete', { method: 'POST', headers: RM, body: JSON.stringify({ key: '../server.mjs' }) }); ok(r.status === 400, 'delete refuses a key that is not a model id');
    r = await fetch(base + '/api/removed/delete', { method: 'POST', headers: RM, body: JSON.stringify({ key: 'boss429_v4', title: 'Boss 429 Mustang v4', from: 'library' }) }); ok(r.ok, 'library model deleted');
    r = await fetch(base + '/api/removed/delete', { method: 'POST', headers: RM, body: JSON.stringify({ key: 'job-20261128T120000Z-abc123', title: 'My build', from: 'build' }) }); ok(r.ok, 'app build deleted');
    let d = await (await fetch(base + '/api/removed', { headers: { cookie } })).json(); ok(d.removed.boss429_v4?.title === 'Boss 429 Mustang v4' && d.removed['job-20261128T120000Z-abc123'] && d.removed.boss429_v4.at, 'both listed in Deleted models');
    r = await fetch(base + '/models/data/boss429_v4.glb', { headers: { cookie } }); ok(r.ok, 'a deleted model file is kept (still served for Restore)');
    r = await fetch(base + '/api/removed/restore', { method: 'POST', headers: RM, body: JSON.stringify({ key: 'boss429_v4' }) }); ok(r.ok, 'restore');
    d = await (await fetch(base + '/api/removed', { headers: { cookie } })).json(); ok(!d.removed.boss429_v4 && d.removed['job-20261128T120000Z-abc123'], 'restored model back, the other stays deleted');
    r = await fetch(base + '/api/removed/restore', { method: 'POST', headers: RM, body: JSON.stringify({ key: 'boss429_v4' }) }); ok(r.status === 404, 'restoring twice says not deleted');
    const mh = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(mh.includes('/mf-remove.js') && mh.includes('id="delcard"') && mh.includes('deleteItem('), 'models page has Delete and Deleted models');
    const wh = await (await fetch(base + '/workbench/', { headers: { cookie } })).text(); ok(wh.includes('/mf-remove.js') && wh.includes('id="wbdel"'), 'workbench has Delete');
    const js = await (await fetch(base + '/mf-remove.js', { headers: { cookie } })).text(); ok(js.includes('does <b>not</b> take it out of the game') && js.includes('Nothing is erased'), 'confirm sheet warns about game models and says nothing is erased'); }
  // Move to… (2026-11-29): a per-model category / folder choice, kept on the volume; library models, builds and uploads
  { const MV = { cookie, 'X-MF': '1', 'Content-Type': 'application/json' }, mv = b => fetch(base + '/api/categories/move', { method: 'POST', headers: MV, body: JSON.stringify(b) });
    r = await fetch(base + '/api/categories'); ok(r.status === 401, 'moves list needs sign-in');
    r = await fetch(base + '/api/categories/move', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: '{"keys":["boss429_v4"],"to":"people"}' }); ok(r.status === 401, 'moving needs sign-in');
    r = await fetch(base + '/api/categories/move', { method: 'POST', headers: { cookie, 'Content-Type': 'application/json' }, body: '{"keys":["boss429_v4"],"to":"people"}' }); ok(r.status === 403, 'moving needs the app header');
    r = await mv({ keys: ['../server.mjs'], to: 'people' }); ok(r.status === 400, 'move refuses a key that is not a model id');
    r = await mv({ keys: [], to: 'people' }); ok(r.status === 400, 'move needs at least one model');
    r = await mv({ keys: ['boss429_v4'], to: 'Not A Category!' }); ok(r.status === 400, 'move refuses a made-up category id');
    r = await mv({ keys: ['boss429_v4'], to: 'folder:   ' }); ok(r.status === 400, 'move refuses an empty folder');
    r = await mv({ keys: ['boss429_v4'], to: 'people', titles: { boss429_v4: 'Boss 429' } }); let d = await r.json(); ok(r.ok && d.moves.boss429_v4.to === 'people' && d.moves.boss429_v4.title === 'Boss 429', 'library model moved to a category');
    const up = 'up-2026-11-29T22-00-00-000Z_my_truck.glb', job = 'job-20261129T120000Z-abc123';
    r = await mv({ keys: [job, up], to: 'folder:PDF 19 Architectural Specialty Interiors / Dental Operatory/../"x"' }); d = await r.json();
    ok(r.ok && d.moves[job].to === 'folder:PDF 19 Architectural Specialty Interiors/Dental Operatory/x' && d.moves[up].to === d.moves[job].to, 'a build and an upload moved together into a cleaned folder path');
    d = await (await fetch(base + '/api/categories', { headers: { cookie } })).json(); ok(Object.keys(d.moves).length === 3 && d.moves[up] && d.moves.boss429_v4.to === 'people', 'all three moves listed');
    ok(JSON.parse((await import('node:fs')).readFileSync(join(catDir, 'moves.json'), 'utf8')).moves[job], 'moves are written to the volume (survive a redeploy)');
    r = await mv({ keys: ['boss429_v4'], to: null }); d = await r.json(); ok(r.ok && d.moves.boss429_v4 === null, 'back to the automatic category');
    d = await (await fetch(base + '/api/categories', { headers: { cookie } })).json(); ok(!d.moves.boss429_v4 && d.moves[job], 'reset model gone from the list, the others stay');
    r = await mv({ keys: Array.from({ length: 201 }, (_, i) => 'm' + i), to: 'people' }); ok(r.status === 400, 'at most 200 models at once');
    const mh = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(mh.includes('id="selmode"') && mh.includes('/api/categories/move') && mh.includes('data-move') && mh.includes("fetch('/api/uploads'"), 'models page has Move to…, Select several and lists uploads'); }
  // uploads
  const H = { cookie, 'X-MF': '1' };
  r = await fetch(base + '/api/uploads', { method: 'POST', body: 'x', headers: { 'X-MF': '1', 'X-Filename': 'a.jpg' } }); ok(r.status === 401, 'upload needs sign-in');
  r = await fetch(base + '/api/uploads', { method: 'POST', body: 'x', headers: { cookie, 'X-Filename': 'a.jpg' } }); ok(r.status === 403, 'upload needs the app header');
  const png = Buffer.from('89504e470d0a1a0a', 'hex');
  r = await fetch(base + '/api/uploads', { method: 'POST', body: png, headers: { ...H, 'Content-Type': 'image/png', 'X-Filename': encodeURIComponent('front photo ü.png'), 'X-Note': encodeURIComponent('front of truck') } });
  const up = await r.json(); ok(r.ok && up.name.endsWith('_front_photo_u.png'), 'upload stored: ' + up.name);
  r = await fetch(base + '/api/uploads', { method: 'POST', body: '<script>alert(1)</script>', headers: { ...H, 'Content-Type': 'text/html', 'X-Filename': '../../evil.html' } });
  const ev = await r.json(); ok(r.ok && !ev.name.includes('/') && !ev.name.includes('..'), 'unsafe filename cleaned: ' + ev.name);
  r = await fetch(base + '/api/uploads/file?name=' + ev.name, { headers: { cookie } }); ok(r.headers.get('content-type') === 'application/octet-stream', 'uploaded HTML is never served as a page');
  r = await fetch(base + '/api/uploads', { headers: { cookie } }); let list = await r.json(); ok(list.length === 2 && list.some(x => x.note === 'front of truck' && x.original === 'front photo ü.png'), 'list shows uploads with notes');
  r = await fetch(base + '/api/uploads/file?name=' + up.name, { headers: { cookie } }); ok(r.ok && Buffer.from(await r.arrayBuffer()).equals(png) && r.headers.get('content-type') === 'image/png', 'upload reads back byte for byte');
  r = await fetch(base + '/api/uploads/file?name=..%2Fserver.mjs', { headers: { cookie } }); ok(r.status === 404, 'no traversal in upload names');
  r = await fetch(base + '/api/inbox?key=wrong'); ok(r.status === 403, 'inbox refuses a wrong key');
  r = await fetch(base + '/api/inbox?key=inbox-key'); ok(r.ok && (await r.json()).length === 2, 'inbox lists uploads with the key');
  r = await fetch(base + '/api/inbox/file?key=inbox-key&name=' + up.name); ok(r.ok && Buffer.from(await r.arrayBuffer()).equals(png), 'inbox downloads with the key');
  r = await fetch(base + '/api/uploads/delete?name=' + ev.name, { method: 'POST', headers: H }); list = await (await fetch(base + '/api/uploads', { headers: { cookie } })).json(); ok(r.ok && list.length === 1, 'delete removes the file');
  r = await fetch(base + '/uploads/', { headers: { cookie } }); ok(r.ok && (await r.text()).includes('Choose photos or files'), 'uploads page served');
  // BIRCO design spec (MF-D1): standard shell on the workbench, Settings list in spec order, decoded-text labels.
  const { decodeText, loadScript } = await import('./test-utils.mjs');
  ok(decodeText('<li>Team &amp; roles</li>') === 'Team & roles' && decodeText('Privacy, terms &#38; legal') === 'Privacy, terms & legal', 'decodeText reads "&" labels as text');
  r = await fetch(base + '/mf-shell.js', { headers: { cookie } }); ok(r.ok && r.headers.get('content-type') === 'text/javascript', 'shell script served');
  r = await fetch(base + '/workbench/', { headers: { cookie } }); const wbHtml = await r.text();
  ok(wbHtml.includes('src="/mf-shell.js?v=') && /name="theme-color" content="#0F2437"/i.test(wbHtml), 'workbench loads the shell with spec theme-color');
  const shell = (await loadScript('public/mf-shell.js')).__mfShellModel;
  ok(shell.SETTINGS.join('|') === ['Company profile', 'Team & roles', 'Connections', 'Subscription', 'Privacy, terms & legal', 'Help & support', 'About ModelForge', 'Data & export'].join('|'), 'Settings list in spec order and words');
  // MF-D6: the shell and spec theme-color on every hosted page; the public QC pages get it without sign-in.
  for (const u of ['/models/', '/workbench/gt40.html', '/generator/', '/uploads/', '/status/', '/kit/']) {
    r = await fetch(base + u, { headers: { cookie } }); const h = await r.text();
    ok(r.ok && h.includes('src="/mf-shell.js?v=') && /name="theme-color" content="#0F2437"/i.test(h) && !/content="#15171a"/i.test(h), 'shell + spec theme-color on ' + u); }
  r = await fetch(base + '/mf-shell.js', { redirect: 'manual' }); ok(r.status === 200, 'shell script public for QC pages');
  ok(shell.activeHref('/workbench/') === '/workbench/' && shell.activeHref('/workbench/gt40.html') === '/workbench/' && shell.activeHref('/status/') === '/status/', 'shell marks the active tab');
  // MF-D7: BIRCO-DESIGN-SPEC-v1.1 (PontiMax is the standard): orange accent, tab bar at 850px and below, Barlow Condensed headings.
  ok(shell.PHONE_MAX === 850 && shell.CSS.includes('@media (max-width:850px)') && !shell.CSS.includes('max-width:390px'), 'v1.1: bottom tab bar at 850px and below');
  ok(shell.ACCENT.light === '#e8590c' && shell.ACCENT.dark === '#ff7a2e' && shell.CSS.includes('a.active::before{content:"";position:absolute;left:-6px;top:8px;bottom:8px;width:3px;background:var(--mf-accent)') && shell.CSS.includes('.mf-avatar{background:var(--mf-accent)'), 'v1.1: active tab and avatar use PontiMax orange');
  // MF-D7g: gear sheet uses the theme tokens (so it goes dark in dark mode) and the old dark page menu is hidden under the shell.
  ok(shell.CSS.includes('.mf-sheet-in{width:min(380px,100%);height:100%;overflow:auto;background:var(--mf-surface,#fff);color:var(--mf-ink,#0f1d2e)') && !/\.mf-sheet[^{]*\{[^}]*(#C0C6CC|#5f6268|#0F2437)/i.test(shell.CSS), 'MF-D7g: gear sheet uses surface, ink, line and muted tokens');
  ok(shell.CSS.includes('body.mf-shelled>nav{display:none!important}'), 'MF-D7g/D7k: old dark page menu hidden once the shell is on, even against inline styles');
  for (const f of ['public/models/index.html', 'public/workbench/index.html', 'public/generator/index.html', 'public/uploads/index.html', 'public/status/index.html', 'public/kit/index.html']) {
    const src = (await import('node:fs')).readFileSync(f, 'utf8');
    ok(!/<nav style=/i.test(src) && !/background:#0a131e;font:14px/i.test(src), 'MF-D7k: no old dark page menu strip in ' + f); }
  // MF-D7j: page palettes read the shared --mf-* tokens (spec v1.1 PontiMax bg/surface/line/ink/muted/accent), and every page follows the Settings theme override.
  ok(/--mf-bg:#e9edf2/.test(shell.CSS) && (shell.CSS.match(/--mf-bg:#0a131e/g) || []).length === 2 && /--mf-surface-2:#172638/.test(shell.CSS), 'MF-D7j: shell defines --mf-bg and --mf-surface-2 for light and dark');
  for (const f of ['public/models/index.html', 'public/workbench/index.html', 'public/workbench/gt40.html', 'public/generator/index.html', 'public/uploads/index.html', 'public/status/index.html', 'public/kit/index.html', 'public/settings/index.html', 'public/settings/connections/index.html', 'public/settings/help/index.html']) {
    const src = (await import('node:fs')).readFileSync(f, 'utf8');
    ok((src.match(/--bg:var\(--mf-bg,/g) || []).length === 3 && !/--(bg|panel|ink|line):#/.test(src), 'MF-D7j: ' + f + ' palette uses --mf-* tokens');
    ok(src.includes(':root:not([data-theme="light"])') && src.includes(':root[data-theme="dark"]'), 'MF-D7j: ' + f + ' follows the light/dark Settings override'); }
  // MF-D7f: top bar and tab bar copy PontiMax (top bar on --surface with a --line border, tab bar on --rail, active tab = rail-ink text + orange bar), light and dark.
  ok(/mf-shell-head\{[^}]*\}?[^']*'height[^']*',\s*'background:var\(--mf-surface\);color:var\(--mf-ink\);border-bottom:1px solid var\(--mf-line\)/.test(shell.CSS) || shell.CSS.includes('background:var(--mf-surface);color:var(--mf-ink);border-bottom:1px solid var(--mf-line)'), 'v1.1: top bar on PontiMax surface with line border');
  ok(shell.CSS.includes('--mf-surface:#ffffff') && shell.CSS.includes('--mf-surface:#111d2b') && shell.CSS.includes('--mf-rail:#0f2238') && shell.CSS.includes('--mf-rail:#070f19') && shell.CSS.includes('background:var(--mf-rail)') && !/aside\.mf-rail\{[^}]*background:var\(--wm-top\)/.test(shell.CSS) && !/\.mf-shell-head[^}]*background:var\(--wm-top\)/.test(shell.CSS), 'v1.1: tab bar on PontiMax rail token in light and dark (never the silver wordmark colour)');
  ok(!/a\.active\{[^}]*--wm-blue/.test(shell.CSS) && !/mf-avatar\{[^}]*--wm-blue/.test(shell.CSS), 'v1.1: blue only on the wordmark');
  ok(shell.CSS.includes('h1,h2,h3{font-family:"Barlow Condensed"') && /family=Barlow\+Condensed:wght@600/.test(shell.FONTS_HREF) && /Montserrat:wght@[0-9;]*800/.test(shell.FONTS_HREF), 'v1.1: Barlow Condensed headings, Montserrat wordmark fonts loaded');
  ok(/IBM\+Plex\+Sans/.test(wbHtml), 'v1.1: body stays IBM Plex Sans');
  // MF-D8: page-level v1.1 pass. No old orange or rounder corners left on any hosted page; phone buttons 42px; Plex fonts loaded by the shell.
  for (const f of ['public/models/index.html', 'public/workbench/index.html', 'public/workbench/gt40.html', 'public/generator/index.html', 'public/uploads/index.html', 'public/settings/connections/index.html', 'public/settings/index.html', 'public/settings/help/index.html', 'public/status/index.html', 'public/kit/index.html', 'public/mf-mobile.css']) {
    const src = (await import('node:fs')).readFileSync(f, 'utf8');
    ok(!/#(f97316|e08a4f|b4541a|c2410c|1a0d03)\b/i.test(src) && !/border-radius:\s*(7|8|10|12)px/.test(src), 'v1.1 page pass (orange #e8590c/#ff7a2e, 6px corners): ' + f); }
  // MF-D9: PontiMax surface tokens (dark bg #0a131e, surface #111d2b, line #253850) on every hosted page; old grey surfaces gone.
  for (const f of ['public/models/index.html', 'public/workbench/index.html', 'public/workbench/gt40.html', 'public/generator/index.html', 'public/uploads/index.html', 'public/settings/connections/index.html', 'public/settings/index.html', 'public/settings/help/index.html', 'public/status/index.html', 'public/kit/index.html', 'public/mf-mobile.css']) {
    const src = (await import('node:fs')).readFileSync(f, 'utf8');
    ok((f.endsWith('.css') || (/#0a131e/i.test(src) && /#111d2b/i.test(src) && /#253850/i.test(src))) && !/#(15171a|16171a|101215|1d2024|181b20|33373d|2a2f36|f4f3ef|d9d7d0|202328)\b/i.test(src), 'v1.1 PontiMax surfaces: ' + f); }
  ok(/min-height:42px/.test(shell.CSS) && /IBM\+Plex\+Sans/.test(shell.FONTS_HREF) && /IBM\+Plex\+Mono/.test(shell.FONTS_HREF), 'v1.1: 42px phone buttons, IBM Plex Sans + Mono loaded by the shell');
  // MF-D2: Settings page (full list in spec order), About ModelForge with version stamp, /api/version signed-in only.
  r = await fetch(base + '/settings/', { redirect: 'manual' }); ok(r.status === 303, 'Settings page needs sign-in');
  r = await fetch(base + '/api/version', { redirect: 'manual' }); ok(r.status === 303, 'version needs sign-in');
  r = await fetch(base + '/api/version', { headers: { cookie } }); { const v = await r.json(); ok(r.ok && v.name === 'ModelForge' && 'commit' in v && v.deployed_at, 'version stamp served after sign-in'); }
  r = await fetch(base + '/settings/', { headers: { cookie } }); { const h = await r.text();
    const rows = [...h.replace(/<script[\s\S]*?<\/script>/g, '').matchAll(/<li>(?:<a [^>]*>|<span class="soon">)([^<]+)</g)].map(m => decodeText(m[1]));
    ok(r.ok && rows.join('|') === shell.SETTINGS.join('|'), 'Settings page lists every section in spec order');
    ok(h.includes('href="/settings/connections/"') && h.includes('id="about"') && h.includes('/api/version') && h.includes('a BIRCO, Inc. product') && h.includes('href="/logout"'), 'Settings page: Connections, About with version stamp, Sign out');
    ok(h.includes('src="/mf-shell.js?v=') && /name="theme-color" content="#0F2437"/i.test(h) && !/\b(Preview|prototype|simulated)\b/.test(h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/g, '')), 'Settings page: shell, theme-color, customer words');
    const vm = await import('node:vm'); const ctx = {}; vm.runInNewContext(/<script>([\s\S]*?)<\/script>/.exec(h)[1], ctx);
    ok(ctx.MF_ABOUT.commit({ commit: 'f0f52ad' }) === 'web f0f52ad' && ctx.MF_ABOUT.commit({ commit: null }) === 'web (local build)' && ctx.MF_ABOUT.when('2026-11-20T12:30:00Z') === 'Nov 20, 2026', 'About stamp in plain words'); }
  ok(shell.SETTINGS_LINKS['About ModelForge'] === '/settings/#about' && shell.SETTINGS_LINKS.Connections === '/settings/connections/', 'Settings sheet opens About and Connections');
  // MF-D2b: Help & support page, signed-in only, linked from Settings and the gear sheet.
  r = await fetch(base + '/settings/help/', { redirect: 'manual' }); ok(r.status === 303, 'Help page needs sign-in');
  r = await fetch(base + '/settings/help/', { headers: { cookie } }); { const h = await r.text(); const words = h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/g, '');
    ok(r.ok && h.includes('src="/mf-shell.js?v=') && /name="theme-color" content="#0F2437"/i.test(h) && ['id="sign-in"', 'id="upload"', 'id="open-model"', 'Choose photos or files', 'Ask the ModelForge owner', 'href="/uploads/"', 'href="/workbench/"'].every(x => h.includes(x)) && !/\b(Preview|prototype|simulated)\b/.test(words), 'Help page: sign in, upload, open a model, in the standard look'); }
  r = await fetch(base + '/settings/', { headers: { cookie } }); ok((await r.text()).includes('href="/settings/help/"') && shell.SETTINGS_LINKS['Help & support'] === '/settings/help/', 'Settings and the gear sheet open Help & support');
  // Models page (AI 3D pipeline): library models signed-in only; image to 3D refuses to run without the Replicate key or the on-screen confirm.
  for (const u of ['/models/library.json', '/models/data/recon_v5.glb', '/models/data/ccc_supercar.glb', '/models/data/ccc_supercar_v2.glb', '/models/data/ccc_supercar_v3.glb', '/models/data/ccc_supercar_v4.glb', '/models/data/ccc_supercar_v5.glb', '/models/data/ccc_supercar_v6.glb', '/models/data/ccc_supercar_v7.glb', '/models/data/ccc_supercar_v8.glb', '/models/data/ccc_supercar_v11.glb', '/models/data/ccc_supercar_v12.glb', '/models/data/ccc_supercar_v13.glb', '/models/data/ccc_supercar_v14.glb', '/models/data/ccc_supercar_v15.glb', '/models/data/ccc_supercar_v16.glb', '/models/data/ccc_supercar_v17.glb', '/models/data/ccc_supercar_v18.glb', '/models/data/ccc_supercar_v18_game.glb', '/models/data/ccc_supercar_v19.glb', '/models/data/ccc_supercar_v19_game.glb', '/models/data/ccc_supercar_v20.glb', '/models/data/ccc_supercar_v20_game.glb', '/models/data/ccc_supercar_v21.glb', '/models/data/ccc_supercar_v21_game.glb', '/models/data/ccc_hotrod.glb', '/models/data/ccc_hotrod_v2.glb', '/models/data/ccc_hotrod_v3.glb', '/models/data/ccc_hotrod_v4.glb', '/models/data/ccc_monster.glb', '/models/data/ccc_monster_v2.glb', '/models/data/ccc_school_bus.glb', '/models/data/ccc_police.glb', '/models/data/ccc_police_v2.glb', '/models/data/ccc_police_v3.glb', '/models/data/ccc_police_v4.glb', '/models/data/ccc_police_v5.glb', '/models/data/ccc_chevy.glb', '/models/data/ccc_chevy_v2.glb', '/models/data/ccc_chevy_v3.glb', '/models/data/ccc_mopar.glb', '/models/data/recon_v6.glb', '/models/data/recon_v7.glb', ...['chip', 'doda', 'soy', 'cohen', 'dumpy', 'elijah', 'chip_v2', 'chip_v3', 'soy_v2', 'dumpy_v2', 'elijah_v2'].map(c => '/models/data/' + c + '.glb')]) { r = await fetch(base + u, { headers: { cookie } }); ok(r.ok, 'models page file served after sign-in: ' + u); }
  // 2026-11-23 library clean-up: categories, hidden archive (files kept), trimmed workbench picker, fresh shell on phones
  { const lib = await (await fetch(base + '/models/library.json', { headers: { cookie } })).json(); const cats = lib.categories.map(c => c.id);
    const expectedCategories = ['characters', 'people', 'vehicles', 'world', 'buildings', 'building-materials', 'trees', 'street-furniture', 'objects', 'creatures'];
    ok(cats.join() === expectedCategories.join() && lib.models.every(m => cats.includes(m.category)), 'library lists the registered categories and assigns every model to one');
    ok(lib.models.filter(m => /_avatar/.test(m.id)).every(m => m.category === 'people') && lib.models.some(m => m.category === 'people') && lib.models.find(m => m.id === 'cohen')?.category === 'characters', 'Cohen photo avatar in People, Season 1 hedgehog stays in Characters');
    { const page = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(/\.cats\{display:grid/.test(page) && !/\.cats\{[^}]*overflow-x/.test(page) && !/\.pics\{[^}]*overflow-x/.test(page), 'category buttons and picture strip stack instead of scrolling sideways'); }
    const arch = (await (await fetch(base + '/models/archive.json', { headers: { cookie } })).json()).models;
    ok(arch.length >= 40 && arch.every(a => cats.includes(a.category) && !lib.models.some(m => m.id === a.id)), 'archive lists old models apart from the library');
    for (const a of [arch[0], arch[arch.length - 1]]) { r = await fetch(base + a.glb, { headers: { cookie } }); ok(r.ok, 'archived model file still served: ' + a.glb); }
    r = await fetch(base + '/models/archive.json', { redirect: 'manual' }); ok(r.status === 303, 'archive list private without sign-in');
    const wb = await (await fetch(base + '/workbench/', { headers: { cookie } })).text(); const pick = wb.slice(wb.indexOf('<select id="model"'), wb.indexOf('</select>', wb.indexOf('<select id="model"')));
    ok((pick.match(/<option value=/g) || []).length === 2 && pick.includes('value="candidate_c15"') && pick.includes('value="gt40_g6"') && !/Candidate C15 draft:/.test(pick), 'workbench picker fallback: C15 and the GT40 link, short names');
    // Workbench picker built from the library: every library model by category, drafts under Vehicles, nothing archived
    { const pickerStart = wb.search(/^const\s+URLS\s*=/m);
      const pickerEnd = wb.search(/^let\s+mixer\s*=/m);
      ok(pickerStart >= 0 && pickerEnd > pickerStart, 'workbench picker source is present');
      const src = wb.slice(pickerStart, pickerEnd);
      const mk = tag => ({ tag, children: [], disabled: false, value: '', textContent: '', label: '', appendChild(c) { this.children.push(c); } });
      const sel = { value: 'candidate_c15', children: [], appendChild(c) { this.children.push(c); }, set innerHTML(_) { this.children = []; }, get options() { return this.children.flatMap(g => g.children); } };
      const fakeDoc = { getElementById: () => sel, createElement: mk };
      const fakeFetch = async u => fetch(base + u.replace(/^https?:\/\/[^/]+/, ''), { headers: { cookie } });
      const run = new Function('document', 'fetch', 'location', src + '; return addLibrary().then(() => ({ URLS, LABELS }));');
      const { URLS } = await run(fakeDoc, fakeFetch, { origin: 'http://x', search: '' });
      const groups = sel.children.map(g => [g.label, g.children.filter(o => !o.disabled).map(o => o.value)]);
      const vals = groups.flatMap(g => g[1]);
      ok(groups.map(g => g[0]).join() === lib.categories.map(c => c.label).join(), 'workbench picker uses the library categories');
      ok(lib.models.every(m => vals.includes(m.wb_id || 'lib:' + m.id)) && new Set(vals).size === vals.length && vals.includes('candidate_c15') && vals.includes('gt40_g6') && !arch.some(a => vals.includes('lib:' + a.id)), 'workbench picker lists every library model plus C15 and GT40, no archived ones');
      ok(groups.find(g => g[0] === 'Vehicles')[1].includes('lib:ccc_supercar') && ['recon_v7', 'chip_v3', 'doda', 'soy_v2', 'cohen', 'dumpy_v2', 'elijah_v2'].every(c => groups.find(g => g[0] === 'Characters')[1].includes('lib:' + c)), 'Recon and the six other characters under Characters, supercar under Vehicles');
      for (const v of vals.filter(v => v.startsWith('lib:'))) { r = await fetch(base + URLS[v], { headers: { cookie } }); ok(r.ok && r.headers.get('content-type') === 'model/gltf-binary', 'workbench loads library model ' + URLS[v]); }
      ok(sel.value === 'candidate_c15', 'workbench keeps the current pick after the list is rebuilt'); }
    { const mp = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(mp.includes('Open in Workbench') && mp.includes('/workbench/?model=lib:') && mp.includes('wb: true'), 'Models page opens library models in Workbench (clay, wireframe, materials)'); }
    const navWin = await loadScript('public/mf-shell.js');
    const navLinks = ['/models/', '/workbench/', '/uploads/'].map(href => ({ href, dataset: { mfTab:href } }));
    navWin.document.querySelectorAll = () => navLinks;
    navWin.mfSetAssetNavigation('chip_v3');
    const [modelsChip, workbenchChip, uploads] = navLinks.map(a => a.href);
    ok(modelsChip === '/models/?m=chip_v3' && workbenchChip === '/workbench/?model=lib%3Achip_v3' && uploads === '/uploads/', 'shell keeps Chip selected between Models and Workbench');
    const chipWorkbench = await fetch(base + workbenchChip, { headers: { cookie } });
    const chipModels = await fetch(base + modelsChip, { headers: { cookie } });
    ok(chipWorkbench.ok && chipModels.ok && (await chipWorkbench.text()).includes('mfSetAssetNavigation') && (await chipModels.text()).includes('mfSetAssetNavigation'), 'both selected-asset destinations load after sign-in');
    navWin.mfSetAssetNavigation('');
    ok(navLinks.every(a => a.href === a.dataset.mfTab), 'shell resets tabs when no asset is selected');
    const tabs = (await loadScript('public/mf-shell.js')).__mfShellModel.TABS.map(t => t.href);
    ok(tabs[0] === '/models/' && !tabs.includes('/generator/'), 'Models is the first tab; the old Generator tab is gone (page still opens)');
    r = await fetch(base + '/mf-shell.js', { headers: { cookie } }); ok(r.headers.get('cache-control') === 'no-cache', 'shell script revalidates (phones never keep an old tab bar)');
    r = await fetch(base + '/vendor/three/build/three.module.js', { headers: { cookie } }); ok(/max-age/.test(r.headers.get('cache-control') || ''), 'three.js still cached');
    const mh = await (await fetch(base + '/models/?view=archive', { headers: { cookie } })).text(); ok(mh.includes('#loading[hidden]{display:none}') && mh.includes('id="cats"') && mh.includes('archive.json'), 'models page: loading text hides, category chips, archive view'); }
  // 2026-11-23 Models page fix: the page script had `const ctl` inside a comment, so it stopped before loading the list
  { const mh = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(/\nconst ctl = new OrbitControls/.test(mh), 'models page declares its orbit controls on their own line');
    let r2 = await fetch(base + '/models/data/recon_v5.glb', { headers: { cookie } }); const tag = r2.headers.get('etag'); await r2.arrayBuffer();
    ok(r2.headers.get('cache-control') === 'no-cache' && /^"[\w-]{22}"$/.test(tag || ''), 'model files revalidate and carry a content tag');
    r2 = await fetch(base + '/models/data/recon_v5.glb', { headers: { cookie, 'if-none-match': tag } }); ok(r2.status === 304, 'unchanged model is not downloaded again (304)');
    r2 = await fetch(base + '/models/', { headers: { cookie, 'if-none-match': '"stale"' } }); ok(r2.status === 200, 'changed page is sent in full');
    const sw = await (await fetch(base + '/sw.js', { headers: { cookie } })).text();
    ok(sw.includes("CACHE = 'mf-v5'") && sw.includes("cache: 'no-cache'") && sw.includes('e.respondWith(fetch(net)') && sw.includes('caches.delete') && sw.includes('skipWaiting') && sw.includes('clients.claim'), 'service worker is network first, clears old caches and takes over at once'); }
  // 2026-11-23 phone fix: a day-cached library.json without categories stopped the page; lists now revalidate and errors are reported
  { const mh = await (await fetch(base + '/models/', { headers: { cookie } })).text();
    ok(mh.includes("getJSON('library.json')") && mh.includes("fetch(u, { cache: 'no-cache' })") && mh.includes('DEFAULT_CATS') && mh.includes('/api/client-log'), 'models page: lists revalidate, old lists without categories still work, errors are reported');
    let r2 = await fetch(base + '/api/client-log', { method: 'POST', headers: { cookie, 'X-MF': '1' }, body: '{"msg":"test"}' }); ok(r2.status === 200, 'client error report accepted when signed in');
    r2 = await fetch(base + '/api/client-log', { method: 'POST', headers: { 'X-MF': '1' }, body: '{}' }); ok(r2.status === 401, 'client error report needs sign-in');
    r2 = await fetch(base + '/api/client-log', { method: 'POST', headers: { cookie }, body: '{}' }); ok(r2.status === 403, 'client error report needs the app header');
    r2 = await fetch(base + '/api/client-log', { method: 'POST', headers: { cookie, 'X-MF': '1' }, body: 'x'.repeat(5000) }); ok(r2.status === 413, 'client error report is size-capped');
    r2 = await fetch(base + '/models/library.json', { headers: { cookie } }); ok(r2.headers.get('cache-control') === 'no-cache', 'library list is never kept by the phone'); }
  // 2026-11-23 smoother supercar (viewer copy) and no Moves row on cars
  { const lib = await (await fetch(base + '/models/library.json', { headers: { cookie } })).json(); const car = lib.models.find(m => m.id === 'ccc_supercar');
    ok(car.glb === 'data/ccc_supercar_v21.glb' && car.use === 'viewer' && car.checks.some(c => c[1] === null && /Game copy/.test(c[0])), 'supercar v10 is listed and says where the game copy stands');
    const ar = (await (await fetch(base + '/models/archive.json', { headers: { cookie } })).json()).models; ok(['ccc_supercar_v1', 'ccc_supercar_v2', 'ccc_supercar_v3', 'ccc_supercar_v4', 'ccc_supercar_v5', 'ccc_supercar_v6', 'ccc_supercar_v7', 'ccc_supercar_v8', 'ccc_supercar_v9', 'ccc_supercar_v10', 'ccc_supercar_v11', 'ccc_supercar_v12', 'ccc_supercar_v13', 'ccc_supercar_v14', 'ccc_supercar_v15', 'ccc_supercar_v16', 'ccc_supercar_v17', 'ccc_supercar_v18', 'ccc_supercar_v19', 'ccc_supercar_v20', 'recon_v5', 'recon_v6', 'chip', 'chip_v2', 'soy', 'dumpy', 'elijah'].every(i => ar.some(a => a.id === i)), 'supercar v1 to v8 and the v9 redesign, Recon v5 and v6, and the first Chip, Soy, Dumpy and Elijah kept in the archive');
    const mh = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(mh.includes('[hidden]{display:none!important}'), 'hidden rows (Moves on a car) stay hidden'); }
  { const lib = await (await fetch(base + '/models/library.json', { headers: { cookie } })).json(); ok(lib.models.map(m => m.id).join() === 'recon_v7,chip_v3,doda,soy_v2,cohen,cohen_talk_v1,cohen_talk_v2,cohen_full13_talk_fixed,cohen_avatar_v6,cohen_layers_v1,milo_v3_measured,milo_v4_parts,milo_v5_rigged,milo_v5_face,milo_v5_arms,milo_v5_eyes,milo_v5_speech,milo_v5_final,milo_v31_patched,dumpy_v2,elijah_v2,ccc_supercar,ccc_hotrod,ccc_monster,ccc_atv,ccc_school_bus,ccc_police,ccc_chevy,ccc_mopar,ccc_fastback70,ccc_restomod69,ccc_widebody,ccc_trackgt,ccc_endurance,ccc_dually,ccc_groovy_van,ccc_shaggy_dog,ccc_hot_dog,ccc_stone_roller,ccc_dirt_bike,ccc_street_rocket,ccc_vtwin_cruiser,ccc_trike,ccc_air_jet,ccc_air_interceptor,ccc_air_attack,ccc_air_warbird,ccc_air_biplane,ccc_air_drone,ccc_air_saucer,ccc_air_heli,ccc_air_triangle,ccc_speedboat,ccc_offshore,ccc_jetski,ccc_gunboat,ccc_airboat,ccc_hover,ccc_bubble_car,ccc_amphib,ccc_crawler,ccc_skyhopper,ccc_triraider,gt40_g6,f350_c15,boss429_v2,boss429_v3,boss429_v3_frame,boss429_v4,boss429_v5,boss429_v6,boss429_v7,scn_trees,scn_rocks,scn_cacti,scn_roadside,scn_farm,scn_shrubs,cr2_trex_v3,cr2_brachiosaurus_v6,cr2_triceratops_v6,cr2_utahraptor_v3,cr2_pteranodon_v5,elk_v3,cr2_whitetail_deer_v4,cr2_black_bear_v4,exo_sto_c9,exo_c8,exo_c2,exo_f40,exo_f458,exo_cx75,exo_gt90,exo_stratos0,comet63_v1,comet63_v3_4,gt3rs_v8,ccc_police_v6,ccc_mopar_v4,ccc_fastback70_v3' && lib.models.every(m => m.checks.every(c => c[1] !== false)), 'library lists Recon v7, Chip v3, D.O.D.A., Soy v2, Cohen, the fixed layered Cohen first in People, Cohen v2 (new body), the fixed copy of the cohen_full13 upload, the Cohen photo avatar v6, Cohen in layers, Milo v3, v4, v5 (rig fixed), v5 with face controls and v3.1, Dumpy v2, Elijah v2, the supercar, hot rod, monster truck, school bus, the seven aircraft, the five boats, the GT40, the F-350 and the six scenery kits (trees, rocks, cacti, roadside, farm, shrubs), the six dinosaurs the polar bear, arctic wolf, elk, deer, moose, grizzly and black bear, the Huracán STO look c7 (shown on request, failing review), the seven exotics (Corvette and Ferrari look-alikes, C-X75, GT90, Stratos Zero), the 1963 Comet, the 911 GT3 RS, the rear shut-line Police v6, Muscle Coupe v4 and Fastback v3, no failed checks');
    const veh = lib.models.filter(m => m.category === 'vehicles');
    ok(veh.map(m => m.title).join() === "Supercar v21,'32 Hot Rod,Monster Truck,Sport Side-by-Side,School Bus,Police Interceptor,Fifties Cruiser,'70 Muscle Coupe,'70 Fastback,'69 Restomod,Widebody Pony,Track Pony GT,Endurance Racer,Edgar's Dually,Groovy Van v4.1,Shaggy Dog Van v4.1,Hot Dog Car v4.1,Stone Age Roller v4.1,Trail Dirt Bike,Street Rocket,V-Twin Cruiser,Trike,Strike Jet v2,Razor Interceptor v2,Hammerhead Attack Jet v2,Warbird v2,Barnstormer v2,Hornet Drone v2,Flying Saucer v2,Gunship Helicopter v3,TR-3B Black Triangle,Speedboat v2,Offshore Racer v2,Wave Jet v2,River Gunboat v2,Swamp Airboat v2,Hover Racer,Bubble Hover Car,Amphibious Racer,Mud Crawler,Sky Hopper,Tri-Raider,GT40 G6 (preview),F-350 truck C15 (draft),Boss 429 Mustang (repainted),Boss 429 Mustang (frame + panel skin),Boss 429 wire frame (shape guide),Boss 429 Mustang v4 (photo shape),Boss 429 Mustang v5 (smooth, photo-matched),Boss 429 Mustang v6 (brow, hips, narrower fastback),Boss 429 Mustang v7 ('69 identity pass),Huracán STO look (Viola) c9, FAILING review,American Mid-Engine GT (C8-style) v3,Split-Window Sting Coupe ('63 Corvette-style) v3,Twin-Turbo Berlinetta (F40-style) v3,Italian V8 Berlinetta (458-style) v3,Jaguar C-X75 concept (2010) v3,Ford GT90 concept (1995) v3,Lancia Stratos Zero concept (1970) v3,Mercury Comet two-door v3.3 (year provisional),Mercury Comet two-door v3.4 review (year provisional),911 GT3 RS (992) v8,Police Interceptor v6 (trunk + bumper lines),'70 Muscle Coupe v4 (trunk + bumper lines),'70 Fastback v3 (trunk + bumper lines)", 'Vehicles: supercar, hot rod, monster truck, school bus, GT40 and F-350 with short names (' + veh.length + ')');
    for (const m of veh) { const r2 = await fetch(base + new URL(m.glb, 'http://x/models/').pathname, { headers: { cookie } }); ok(r2.ok && r2.headers.get('content-type') === 'model/gltf-binary', 'vehicle file served after sign-in: ' + m.glb); }
    // vehicle viewer (old GT40 page): no own tab, lists every library vehicle, paint colour and shine, colour/clay/wireframe
    const tabs2 = (await loadScript('public/mf-shell.js')).__mfShellModel.TABS;
    ok(!tabs2.some(t => /gt40/i.test(t.href + t.label)) && tabs2.length === 6 && tabs2.some(t => t.href === '/capture/') && !tabs2.some(t => t.href === '/animals/'), 'bottom bar: no GT40 tab and no Animals tab (Models, Workbench, Uploads, Capture, Sounds, Status)');
    { const sm = (await loadScript('public/mf-shell.js')).__mfShellModel; ok(sm.activeHref('/animals/') === '/models/', 'Animal library page counts as Models in the bar');
      const mp = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(mp.includes('id="animal-lib"') && mp.includes('href="/animals/"'), 'Models page links the Animal library (Animals tab removed)'); }
    { const mp = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(mp.includes('id="people-review" href="/owner-review/cohen-ears9/"') && mp.includes("$('people-review').hidden = ARCHIVE || curCat !== 'people'"), 'Models > People links the private Cohen review page (Edgar 2026-11-30: reach it from ModelForge)'); }
    { const pc = (await import('node:fs')).readFileSync('public/mf-parts.css', 'utf8'); ok(/\.mfp \*[^{]*\{box-sizing:border-box\}/.test(pc), 'Parts and looks: inputs size inside their box, so Save look is never covered (Edgar 2026-11-29, Fold)'); }
    { const mp = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(mp.includes('<div class="tophead"><h1>Models</h1><label class="topcat">') && mp.includes('id="topcat"') && mp.includes('<p class="sub" hidden>'), 'Models: category picker up by the title, long help line gone (Edgar 2026-11-29)'); }
    // model switcher (Edgar 2026-11-29): Previous / Next in the same category, search, on Models, Animals and Workbench
    { const sw = (await loadScript('public/mf-switcher.js')).mfSwitcher;
      const L = [{ v: 'a', title: 'Lion', group: 'Animals' }, { v: 'b', title: 'Tiger', group: 'Animals' }, { v: 'c', title: 'Zebra', group: 'Animals' }, { v: 'm', title: 'Boss 429 Mustang', group: 'Vehicles' }, { v: 'l', title: 'Italian V8 Berlinetta', group: 'Vehicles', sub: 'Lamborghini' }];
      ok(sw.neighbour(L, 'a', 1).v === 'b' && sw.neighbour(L, 'c', 1).v === 'a' && sw.neighbour(L, 'a', -1).v === 'c' && sw.neighbour(L, 'm', 1).v === 'l' && sw.neighbour(L, 'c', 1, true).v === 'm', 'switcher: Next and Previous stay in the category and wrap round');
      ok(sw.matches(L[3], 'mustang') && sw.matches(L[4], 'lamborghini') && sw.matches(L[1], 'tig') && !sw.matches(L[0], 'zebra'), 'switcher: search finds by name, category or note');
      for (const u of ['/models/', '/animals/']) { const h = await (await fetch(base + u, { headers: { cookie } })).text(); ok(h.includes('/mf-switcher.js'), u + ' loads the model switcher'); }
      // the Workbench has its own switcher with the microphone (mf-voice.js, PR #511), so it does not load a second one
      const wbs = await (await fetch(base + '/workbench/', { headers: { cookie } })).text(); ok(wbs.includes('/mf-voice.js') && !wbs.includes('/mf-switcher.js'), 'Workbench has one model switcher (the voice bar)'); }
    const vh = await (await fetch(base + '/workbench/gt40.html', { headers: { cookie } })).text();
    ok(['<h1>Vehicle viewer</h1>', 'id="M_col"', 'id="M_clay"', 'id="M_wire"', 'id="pcol"', 'id="pgloss"', 'data-fin="matte"', 'id="porig"', 'id="B_lights"', 'id="B_brake"', 'id="B_turn"', 'id="B_night"', 'setMeshoptDecoder(MeshoptDecoder)', 'mf-mobile.js', 'function tpCanvas', 'userData.paintHue'].every(x => vh.includes(x)), 'vehicle viewer: paint colour, shine, colour/clay/wireframe, lamps, phone controls');
    { const src = vh.slice(vh.indexOf('const sel=document.getElementById'), vh.indexOf('const LAMP='));
      const opts = [{ value: 'gt40_g6_lod0', textContent: 'GT40 G6 (preview)' }];
      const sel = { value: 'gt40_g6_lod0', get options() { return opts; }, appendChild(o) { const i = opts.indexOf(o); if (i >= 0) opts.splice(i, 1); opts.push(o); } };
      const fakeDoc = { getElementById: () => sel, createElement: () => ({ value: '', textContent: '' }) };
      const fakeFetch = async u => fetch(base + u, { headers: { cookie } });
      const run = new Function('document', 'fetch', 'location', src + '; return addLibrary().then(() => ({ LIB, pickOf }));');
      const { LIB, pickOf } = await run(fakeDoc, fakeFetch, { origin: 'http://x' });
      ok(opts.map(o => o.value).join() === 'lib:ccc_supercar,lib:ccc_hotrod,lib:ccc_monster,lib:ccc_atv,lib:ccc_school_bus,lib:ccc_police,lib:ccc_chevy,lib:ccc_mopar,lib:ccc_fastback70,lib:ccc_restomod69,lib:ccc_widebody,lib:ccc_trackgt,lib:ccc_endurance,lib:ccc_dually,lib:ccc_groovy_van,lib:ccc_shaggy_dog,lib:ccc_hot_dog,lib:ccc_stone_roller,lib:ccc_dirt_bike,lib:ccc_street_rocket,lib:ccc_vtwin_cruiser,lib:ccc_trike,lib:ccc_air_jet,lib:ccc_air_interceptor,lib:ccc_air_attack,lib:ccc_air_warbird,lib:ccc_air_biplane,lib:ccc_air_drone,lib:ccc_air_saucer,lib:ccc_air_heli,lib:ccc_air_triangle,lib:ccc_speedboat,lib:ccc_offshore,lib:ccc_jetski,lib:ccc_gunboat,lib:ccc_airboat,lib:ccc_hover,lib:ccc_bubble_car,lib:ccc_amphib,lib:ccc_crawler,lib:ccc_skyhopper,lib:ccc_triraider,gt40_g6_lod0,lib:f350_c15,lib:boss429_v2,lib:boss429_v3,lib:boss429_v3_frame,lib:boss429_v4,lib:boss429_v5,lib:boss429_v6,lib:boss429_v7,lib:exo_sto_c9,lib:exo_c8,lib:exo_c2,lib:exo_f40,lib:exo_f458,lib:exo_cx75,lib:exo_gt90,lib:exo_stratos0,lib:comet63_v1,lib:comet63_v3_4,lib:gt3rs_v8,lib:ccc_police_v6,lib:ccc_mopar_v4,lib:ccc_fastback70_v3' && opts.map(o => o.textContent).join() === veh.map(m => m.title).join(), 'vehicle viewer lists every vehicle in library order: ' + opts.map(o => o.textContent).join(' | '));
      ok(pickOf('lib:ccc_supercar') === 'lib:ccc_supercar' && pickOf('lib:gt40_g6') === 'gt40_g6_lod0' && pickOf('f350_c15') === 'lib:f350_c15' && pickOf('lib:recon_v7') === null && LIB['lib:f350_c15'].url === '/workbench/data/candidate_c15.glb', 'vehicle viewer opens the vehicle named in the link');
      const opts2 = [{ value: 'gt40_g6_lod0', textContent: 'x' }]; const sel2 = { options: opts2, appendChild(o) { opts2.push(o); } };
      const run2 = new Function('document', 'fetch', 'location', src + '; return addLibrary();');
      await run2({ getElementById: () => sel2, createElement: () => ({}) }, async u => fetch(base + u), { origin: 'http://x' });
      ok(opts2.length === 1, 'vehicle viewer without sign-in (public QC) shows the GT40 only'); }
    { const mp = await (await fetch(base + '/models/', { headers: { cookie } })).text(); ok(mp.includes("it.category === 'vehicles'") && mp.includes('/workbench/gt40.html?model=lib:') && mp.includes('Paint, lights and views') && mp.includes("'Draft'"), 'Models page: every vehicle opens in the vehicle viewer; drafts are marked Draft'); }
    { const wb2 = await (await fetch(base + '/workbench/', { headers: { cookie } })).text(); ok(wb2.includes('id="toviewer"') && wb2.includes("VIEWER[v]='lib:'+m.id"), 'Workbench: vehicles have a Paint, lights and views button'); } }
  r = await fetch(base + '/api/gen/quote', { headers: { cookie } }); { const q = await r.json(); ok(r.ok && q.route === 'gpu' && q.token_set === false && q.cap === 100 && q.est_text, 'quote with no Replicate key: the GPU builder makes the model'); }
  const jpg = 'data:image/jpeg;base64,' + Buffer.concat([Buffer.from([0xff, 0xd8, 0xff]), Buffer.alloc(200)]).toString('base64');
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ images: [jpg], kind: 'object' }) }); ok(r.status === 409, 'no run without the on-screen cost confirm');
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ images: [jpg], kind: 'object', confirm: { est: 0.8, spent: 1.6 } }) }); ok(r.status === 409, 'a Rodin confirm does not start a run when there is no Replicate key (nothing charged)');
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ images: [jpg, jpg], kind: 'vehicle', name: 'Test truck', confirm: { route: 'gpu' } }) });
  { const d = await r.json(); ok(r.ok && d.job.route === 'gpu' && d.job.status === 'queued' && d.job.name === 'Test truck' && d.job.kind === 'vehicle' && d.job.images.length === 2, 'Models page with no Replicate key queues a GPU build (two pictures kept, Rodin untouched)'); }
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: { 'X-MF': '1', 'Content-Type': 'application/json' }, body: '{}' }); ok(r.status === 401, 'image to 3D needs sign-in');
  r = await fetch(base + '/api/gen/jobs', { method: 'POST', headers: { cookie, 'Content-Type': 'application/json' }, body: '{}' }); ok(r.status === 403, 'image to 3D needs the app header');
  r = await fetch(base + '/api/gen/file?id=../x&f=model.glb', { headers: { cookie } }); ok(r.status === 404, 'no traversal in generated file names');
  for (const u of ['/models/', '/models/data/recon_v5.glb', '/api/gen/jobs']) { r = await fetch(base + u, { redirect: 'manual' }); ok(r.status === 303 || r.status === 401, 'private without sign-in: ' + u); }
  // read-only QC access (issue #72): public GETs, everything else still signed in
  const { createHash } = await import('node:crypto'); const { readFileSync } = await import('node:fs');
  const qc = JSON.parse(readFileSync('qc_public.json', 'utf8')).models;
  for (const u of ['/status/', '/workbench/gt40.html', '/vendor/three/build/three.module.js', '/workbench/data/hdri/forest_slope_1k.hdr', ...qc.map(m => `/workbench/data/${m}.glb`)]) {
    r = await fetch(base + u, { redirect: 'manual' }); ok(r.status === 200, 'public without sign-in (QC): ' + u); }
  r = await fetch(base + '/api/qc/manifest', { redirect: 'manual' }); const man = await r.json();
  ok(r.status === 200 && man.viewer_default_model === 'gt40_g6_lod0' && man.dropdown_models.length >= 1 && 'git_sha' in man && man.deployed_at, 'QC manifest is public: default ' + man.viewer_default_model);
  for (const m of qc) { const h = createHash('sha256').update(readFileSync(`public/workbench/data/${m}.glb`)).digest('hex'); ok(man.published_glbs[m].sha256 === h, 'manifest sha256 matches ' + m); }
  for (const u of ['/workbench/', '/uploads/', '/generator/', '/workbench/data/gt40_g5_lod0.glb', '/workbench/data/gt40_g4_lod0.glb', '/workbench/data/gt40_full_8_angle.glb',
                   '/workbench/data/candidate_c9.glb', '/workbench/data/gt40_g4_scene/plate_01_front.jpg', '/api/uploads', '/vendor/three/LICENSE', '/vendor/three/%2e%2e/%2e%2e/server.mjs']) {
    r = await fetch(base + u, { redirect: 'manual' }); ok(r.status === 303 || r.status === 401 || r.status === 404, `still private without sign-in (${r.status}): ` + u); }
  for (const u of ['/api/uploads', '/api/uploads/delete?name=x', '/status/', '/api/qc/manifest', '/workbench/gt40.html']) {
    r = await fetch(base + u, { method: 'POST', body: 'x', headers: { 'X-MF': '1' }, redirect: 'manual' }); ok([401, 303, 405].includes(r.status), `POST without sign-in refused (${r.status}): ` + u); }
} finally { srv.kill(); rmSync(tmp, { recursive: true, force: true }); }
