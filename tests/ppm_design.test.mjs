// Test 2 (architectural) through the ProPorMit-specific interface, headless Chromium.
// Usage: node tests/ppm_design.test.mjs <modelforge_dir> <three_node_modules_dir> <shots_dir>
// Serves the modelforge folder (so ../core and ../domains resolve), maps jsDelivr three.js to a local copy.
import { chromium } from 'playwright';
import http from 'node:http';
import { readFileSync, existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { join, extname } from 'node:path';
const [dir, threeDir, shots] = process.argv.slice(2);
mkdirSync(shots, { recursive: true });
const types = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, r) => {
  let rel = decodeURIComponent(q.url.split('?')[0]); if (rel.endsWith('/')) rel += 'index.html';
  const p = join(dir, rel); if (!existsSync(p)) { r.writeHead(404); return r.end(); }
  let body = readFileSync(p);
  if (p.endsWith('index.html')) body = '<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>' + body + '</body></html>';
  r.writeHead(200, { 'content-type': types[extname(p)] || 'application/octet-stream' }); r.end(body);
}).listen(0);
const url = `http://127.0.0.1:${srv.address().port}/propormit-design/`;
const results = []; const ok = (name, pass, detail = '') => { results.push({ name, pass: !!pass, detail }); console.log(pass ? 'PASS' : 'FAIL', name, detail); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const errs = [];
async function newPage(ctx) {
  const page = await ctx.newPage();
  page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', (route) => route.fulfill({ path: join(threeDir, route.request().url().split('three@0.170.0/')[1]), contentType: 'text/javascript' }));
  await page.route('https://fonts.googleapis.com/**', (r) => r.fulfill({ body: '', contentType: 'text/css' }));
  await page.goto(url); await page.waitForFunction(() => window.__pd?.ready, null, { timeout: 60000 }); await page.waitForTimeout(400);
  return page;
}
const ident = (page) => page.evaluate(() => __pd.A.identity(__pd.R));
const hashes = (page) => page.evaluate(() => __pd.H);
const checks = (page) => page.evaluate(() => [...document.querySelectorAll('.chk')].map((c) => [c.dataset.rule, c.classList.contains('ok')]));

const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
let page = await newPage(ctx);
const I0 = await ident(page), H0 = await hashes(page);
ok('sample opens: 4 walls, door, window, cabinet', I0.ids.length === 8 && (await page.evaluate(() => __pd.R.project.sample === true)));
ok('all layout checks pass at start', (await checks(page)).every((c) => c[1]));
ok('status banner says conceptual, not engineered, not permit-ready', /conceptual/i.test(await page.textContent('#banner')) && /not permit-ready/i.test(await page.textContent('#banner')) && /not engineered/i.test(await page.textContent('#banner')));
await page.screenshot({ path: join(shots, 'desktop_plan_start.png') });
await page.click('#save'); await page.waitForTimeout(300);

// 1 modify room dimensions through the inputs
await page.fill('#rW', '14'); await page.press('#rW', 'Enter'); await page.dispatchEvent('#rW', 'change');
await page.fill('#rD', '15.5'); await page.dispatchEvent('#rD', 'change'); await page.waitForTimeout(300);
const I1 = await ident(page);
ok('resize: room is 14 x 15.5 ft', eq(I1.dims.room.slice(0, 2), [14, 15.5]), JSON.stringify(I1.dims.room));
ok('resize keeps all 8 component ids', eq(I0.ids, I1.ids));
ok('resize keeps door, window and cabinet sizes and offsets', eq(I0.dims.openings, I1.dims.openings) && eq(I0.dims.items, I1.dims.items));

// 2 move the cabinet with a real pointer drag in the plan
const cab = I0.ids[7];
const bb = await page.locator(`rect[data-id="${cab}"]`).boundingBox();
await page.mouse.move(bb.x + bb.width / 2, bb.y + bb.height / 2); await page.mouse.down();
await page.mouse.move(bb.x + bb.width / 2 - 60, bb.y + bb.height / 2, { steps: 6 }); await page.mouse.move(bb.x + bb.width / 2 - 120, bb.y + bb.height / 2, { steps: 6 }); await page.mouse.up(); await page.waitForTimeout(300);
const I2 = await ident(page), cab2 = I2.dims.items[0];
ok('drag moved the cabinet along the north wall', cab2[1] === I0.dims.items[0][1] && cab2[2] > I0.dims.items[0][2] + 1, `offset ${I0.dims.items[0][2]} -> ${cab2[2]}`);
ok('drag snapped to whole inches', Math.abs(cab2[2] * 12 - Math.round(cab2[2] * 12)) < 1e-6);
ok('drag keeps ids and cabinet size', eq(I2.ids, I0.ids) && eq(cab2.slice(3), I0.dims.items[0].slice(3)));
await page.screenshot({ path: join(shots, 'desktop_plan_moved.png') });
// drag into the door swing: reported, not silently corrected; then undo
const door = await page.locator(`path[data-id="${I0.ids[5]}"]`).boundingBox(), bb2 = await page.locator(`rect[data-id="${cab}"]`).boundingBox();
await page.mouse.move(bb2.x + bb2.width / 2, bb2.y + bb2.height / 2); await page.mouse.down();
await page.mouse.move(door.x + door.width / 2, door.y + door.height - 4, { steps: 12 }); await page.mouse.up(); await page.waitForTimeout(300);
const c3 = await checks(page), I3 = await ident(page);
ok('cabinet dropped in the door swing fails A-R004 and stays where it was dropped', !c3.find((c) => c[0] === 'A-R004')[1] && I3.dims.items[0][1] !== I2.dims.items[0][1], JSON.stringify(I3.dims.items[0]));
await page.screenshot({ path: join(shots, 'desktop_plan_conflict.png') });
await page.click('#undo'); await page.waitForTimeout(300);
ok('undo returns the cabinet and the checks pass again', eq((await ident(page)).dims, I2.dims) && (await checks(page)).every((c) => c[1]));

// 3 change a finish
const Hg = await hashes(page);
await page.selectOption('#f_cabinet', 'wood_walnut'); await page.selectOption('#f_floor', 'sealed_concrete'); await page.waitForTimeout(300);
const Hf = await hashes(page);
ok('finish change keeps the geometry hash and changes the material hash', Hg.geometry === Hf.geometry && Hg.material !== Hf.material);

// 4 save, close, reopen in a new page (same browser profile)
await page.fill('#vnote', 'resized, cabinet moved, walnut + concrete'); await page.click('#save'); await page.waitForTimeout(400);
const saved = await ident(page), savedH = await hashes(page);
await page.close(); page = await newPage(ctx);
const Ire = await ident(page), Hre = await hashes(page);
ok('reopen: every component id is the same', eq(Ire.ids, saved.ids));
ok('reopen: every dimension is the same', eq(Ire.dims, saved.dims));
ok('reopen: finishes are the same', eq(Ire.finishes, saved.finishes) && saved.finishes.cabinet === 'wood_walnut');
ok('reopen: geometry and material hashes are the same', eq(Hre, savedH));
const vers = await page.evaluate(async () => (await __pd.store.versions()).map((v) => v.label));
ok('two versions saved (g1.m1, g2.m1)', eq(vers, ['g1.m1', 'g2.m1']), vers.join(','));
// restore the first version: appended, not overwritten
await page.click('[data-restore="1"]'); await page.waitForTimeout(400);
const vers2 = await page.evaluate(async () => (await __pd.store.versions()).map((v) => [v.seq, v.label, v.restored_from]));
ok('restore of #1 appends #3 labelled g1.m1 and keeps #2', vers2.length === 3 && vers2[2][1] === 'g1.m1' && vers2[2][2] === 1 && vers2[1][1] === 'g2.m1');
ok('restored room is 12 x 14 with the original ids', eq((await ident(page)).dims.room.slice(0, 2), [12, 14]) && eq((await ident(page)).ids, I0.ids));
await page.click('#reopen'); await page.waitForTimeout(300);

// 5 views: elevation, section, 3D (and 3D picking)
await page.evaluate(() => __pd.setView('elev')); await page.waitForTimeout(200); await page.selectOption('#elevWall', 'E'); await page.waitForTimeout(200);
await page.screenshot({ path: join(shots, 'desktop_elevation_east.png') });
ok('elevation shows the window on the east wall', (await page.locator(`#svg rect[data-id="${I0.ids[6]}"]`).count()) === 1);
await page.evaluate(() => __pd.setView('sect')); await page.waitForTimeout(200); await page.screenshot({ path: join(shots, 'desktop_section.png') });
ok('section cuts the east window', (await page.locator(`#svg rect[data-id="${I0.ids[6]}"]`).count()) >= 1);
await page.evaluate(() => __pd.setView('3d')); await page.waitForTimeout(1500); await page.screenshot({ path: join(shots, 'desktop_3d.png') });
const glb = await page.locator('#gl').boundingBox();
await page.evaluate(() => __pd.select(null));
await page.mouse.click(glb.x + glb.width / 2, glb.y + glb.height / 2); await page.waitForTimeout(400);
const picked = await page.evaluate(() => document.querySelector('#selp .mono')?.textContent || '');
ok('3D click selects a component by its id', I0.ids.includes(picked), picked);
await page.screenshot({ path: join(shots, 'desktop_3d_selected.png') });

// 6 phone layout
const pctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
const ph = await newPage(pctx), phCab = await ph.evaluate(() => __pd.R.items[0].id);
await ph.screenshot({ path: join(shots, 'phone_plan.png') });
ok('phone: no horizontal page scroll', await ph.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
const small = await ph.evaluate(() => [...document.querySelectorAll('button,select,input')].filter((e) => e.offsetParent && e.getBoundingClientRect().height < 34).map((e) => e.id || e.textContent.trim()).slice(0, 6));
ok('phone: controls are at least 34 px high', !small.length, small.join(','));
const tb = await ph.locator(`rect[data-id="${phCab}"]`).boundingBox();
await ph.tap(`rect[data-id="${phCab}"]`, { position: { x: 3, y: 3 } }).catch(() => {}); await ph.waitForTimeout(300);
ok('phone: tapping the cabinet selects it', (await ph.evaluate(() => document.querySelector('#selp .mono')?.textContent)) === phCab, tb ? `${Math.round(tb.width)}x${Math.round(tb.height)} px` : 'not found');
await ph.evaluate(() => scrollTo(0, 700)); await ph.waitForTimeout(200); await ph.screenshot({ path: join(shots, 'phone_inspector.png') });

ok('no page errors', !errs.length, errs.slice(0, 3).join(' | '));
await browser.close(); srv.close();
const failed = results.filter((r) => !r.pass).length;
writeFileSync(join(shots, 'results.json'), JSON.stringify({ test: 'ppm_design (browser, Test 2)', at: new Date().toISOString(), passed: results.length - failed, total: results.length, results }, null, 1));
console.log(`\n${results.length - failed}/${results.length} passed`);
process.exit(failed ? 1 : 0);
