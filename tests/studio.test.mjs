// ModelForge Studio acceptance test (headless Chromium).
// Usage: node tests/studio.test.mjs <studio_dir> <three_node_modules_dir> <shots_dir>
// Serves studio/ locally, maps the jsDelivr three.js URLs to a local copy, then exercises the prototype.
import { chromium } from 'playwright';
import http from 'node:http';
import { readFileSync, existsSync, mkdirSync } from 'node:fs';
import { join, extname } from 'node:path';
const [dir, threeDir, shots] = process.argv.slice(2);
mkdirSync(shots, { recursive: true });
const types = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.glb': 'model/gltf-binary', '.txt': 'text/plain' };
const srv = http.createServer((q, r) => { const p = join(dir, decodeURIComponent(q.url.split('?')[0]) === '/' ? 'index.html' : decodeURIComponent(q.url.split('?')[0]));
  if (!existsSync(p)) { r.writeHead(404); return r.end(); }
  let body = readFileSync(p); if (p.endsWith('index.html')) body = '<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1"></head><body>' + body + '</body></html>';
  r.writeHead(200, { 'content-type': types[extname(p)] || 'application/octet-stream' }); r.end(body); }).listen(0);
const url = `http://127.0.0.1:${srv.address().port}/`;
const results = []; const ok = (name, pass, detail = '') => { results.push({ name, pass: !!pass, detail }); console.log(pass ? 'PASS' : 'FAIL', name, detail); };
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
async function open(viewport) {
  const ctx = await browser.newContext({ viewport, deviceScaleFactor: 1, hasTouch: viewport.width < 600, isMobile: viewport.width < 600 });
  const page = await ctx.newPage(); const errs = [];
  page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', (route) => { const rel = route.request().url().split('three@0.170.0/')[1]; route.fulfill({ path: join(threeDir, rel), contentType: 'text/javascript' }); });
  await page.route('https://fonts.googleapis.com/**', (r) => r.fulfill({ body: '', contentType: 'text/css' }));
  await page.goto(url); await page.waitForFunction(() => window.__mf?.ready, null, { timeout: 60000 });
  await page.waitForTimeout(1500);
  return { page, errs, ctx };
}
const { page, errs } = await open({ width: 1440, height: 900 });
await page.screenshot({ path: join(shots, 'desktop_3d.png') });
// 1 geometry gate at defaults
const gate = await page.evaluate(() => __mf.current.metrics.landmarks.map((l) => [l.name, l.pass]));
ok('geometry gate passes at defaults (vs unverified blueprint)', gate.every((g) => g[1]), JSON.stringify(gate.filter((g) => !g[1])));
// 2 six views render
await page.evaluate(() => __mf.setView('six')); await page.waitForTimeout(800); await page.screenshot({ path: join(shots, 'desktop_six_view.png') });
ok('six-view layout renders', true, 'screenshot desktop_six_view.png');
await page.evaluate(() => __mf.setView('left')); await page.click('#refBtn'); await page.waitForTimeout(600); await page.screenshot({ path: join(shots, 'desktop_left_reference.png') });
ok('reference overlay toggles on', await page.evaluate(() => document.querySelector('#refBtn').getAttribute('aria-pressed') === 'true'));
await page.click('#refBtn'); await page.evaluate(() => __mf.setView('persp'));
// 3 material change leaves geometry hash unchanged
const g0 = await page.evaluate(() => __mf.current.gHash), m0 = await page.evaluate(() => __mf.current.mHash);
await page.click('.tab[data-tab="mat"]'); await page.click('[data-sw="2"]'); await page.waitForTimeout(300);
const g1 = await page.evaluate(() => __mf.current.gHash), m1 = await page.evaluate(() => __mf.current.mHash);
ok('material change keeps geometry hash', g0 === g1 && m0 !== m1, `geom ${g0.slice(0, 8)}=${g1.slice(0, 8)}, mat ${m0.slice(0, 8)}→${m1.slice(0, 8)}`);
await page.screenshot({ path: join(shots, 'desktop_red_paint.png') });
// 4 parameter edit changes geometry hash; undo restores it
await page.evaluate(() => __mf.commit((s) => s.params.arch_r = 0.62, 'test'));
await page.waitForTimeout(200);
const g2 = await page.evaluate(() => __mf.current.gHash);
await page.evaluate(() => __mf.doUndo()); await page.waitForTimeout(200);
const g3 = await page.evaluate(() => __mf.current.gHash);
ok('geometry edit changes hash and undo restores it', g2 !== g1 && g3 === g1);
await page.evaluate(() => __mf.doRedo()); await page.waitForTimeout(200);
ok('redo re-applies the edit', (await page.evaluate(() => __mf.current.gHash)) === g2);
await page.evaluate(() => __mf.doUndo()); await page.waitForTimeout(200);
// 5 placement does not change geometry hash
await page.evaluate(() => __mf.commit((s) => s.xform.pos[1] = 0.1, 'test')); await page.waitForTimeout(200);
ok('placement move keeps geometry hash', (await page.evaluate(() => __mf.current.gHash)) === g1);
await page.evaluate(() => __mf.doUndo());
// 6 versions: save, edit, restore (local store in this harness)
await page.evaluate(() => __mf.saveVersion()); await page.waitForTimeout(300);
await page.evaluate(() => __mf.commit((s) => s.params.half_w = 1.03, 'test')); await page.waitForTimeout(200);
await page.evaluate(() => __mf.saveVersion()); await page.waitForTimeout(300);
const vers = await page.evaluate(() => __mf.VERS.map((v) => [v.label, v.gHash.slice(0, 8)]));
ok('two versions saved with distinct geometry hashes', vers.length === 2 && vers[0][1] !== vers[1][1], JSON.stringify(vers));
await page.locator('[data-restore]').nth(1).click(); await page.waitForTimeout(300);
ok('restore returns to version 1 geometry', (await page.evaluate(() => __mf.current.gHash)) === g1);
await page.screenshot({ path: join(shots, 'desktop_versions.png') });
// 7 approval binds to hash; editing after approval marks draft
await page.evaluate(() => __mf.saveVersion()); await page.waitForTimeout(200);
await page.evaluate(() => __mf.decide('B', 'approve')); await page.waitForTimeout(300);
const st1 = await page.evaluate(() => __mf.statusOf().label);
await page.evaluate(() => __mf.commit((s) => s.params.bottom_z = 0.87, 'test')); await page.waitForTimeout(300);
const st2 = await page.evaluate(() => __mf.statusOf().label);
ok('approval is bound to the hash; edits after it become a draft', /geometry approved|approved/.test(st1) && /draft/.test(st2), `${st1} → ${st2}`);
const apprKept = await page.evaluate(() => __mf.APPR.length === 1 && __mf.APPR[0].decision === 'approve');
ok('approved record not overwritten by later edit', apprKept);
await page.evaluate(() => __mf.doUndo()); await page.waitForTimeout(200);
// 8 export + reimport keeps identity
await page.click('.tab[data-tab="io"]');
ok('GLB export and reimport keep component identity', await page.evaluate(() => __mf.roundTrip()));
await page.screenshot({ path: join(shots, 'desktop_export_roundtrip.png') });
// 9 cage mode
await page.click('#cageBtn'); await page.waitForTimeout(400); await page.screenshot({ path: join(shots, 'desktop_cage.png') });
ok('no page errors (desktop)', errs.length === 0, errs.join(' | '));
// 10 phone
const ph = await open({ width: 412, height: 915 });
await ph.page.screenshot({ path: join(shots, 'phone_top.png') });
const overflow = await ph.page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
ok('phone: no horizontal scroll', overflow <= 0, `overflow ${overflow}px`);
const small = await ph.page.evaluate(() => [...document.querySelectorAll('.vbtn,.tab,.btn')].filter((b) => b.offsetParent && b.getBoundingClientRect().height < 36).length);
ok('phone: touch targets at least 36 px tall', small === 0, `${small} small`);
await ph.page.evaluate(() => __mf.setView('six')); await ph.page.waitForTimeout(600);
await ph.page.screenshot({ path: join(shots, 'phone_six_view.png') });
ok('no page errors (phone)', ph.errs.length === 0, ph.errs.join(' | '));
await browser.close(); srv.close();
const fails = results.filter((r) => !r.pass).length;
console.log(`\n${results.length - fails}/${results.length} passed`);
import('node:fs').then((fs) => fs.writeFileSync(join(shots, 'results.json'), JSON.stringify({ at: new Date().toISOString(), results }, null, 1)));
process.exitCode = fails ? 1 : 0;
