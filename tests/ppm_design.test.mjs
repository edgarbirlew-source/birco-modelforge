// Test 2 (architectural), full sample-room workflow through the ProPorMit-specific interface, headless Chromium.
// Usage: node tests/ppm_design.test.mjs <modelforge_dir> <three_node_modules_dir> <shots_dir>
// Serves the modelforge folder (so ../core and ../domains resolve) and maps jsDelivr three.js to a local copy.
import { chromium } from 'playwright';
import http from 'node:http';
import { readFileSync, existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { join, extname } from 'node:path';
const [dir, threeDir, shots] = process.argv.slice(2);
mkdirSync(shots, { recursive: true });
const types = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png' };
const srv = http.createServer((q, r) => {
  let rel = decodeURIComponent(q.url.split('?')[0]); if (rel.endsWith('/')) rel += 'index.html';
  const p = join(dir, rel); if (!existsSync(p)) { r.writeHead(404); return r.end(); }
  let body = readFileSync(p);
  if (p.endsWith('index.html')) body = '<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>' + body + '</body></html>';
  r.writeHead(200, { 'content-type': types[extname(p)] || 'application/octet-stream' }); r.end(body);
}).listen(0);
const url = `http://127.0.0.1:${srv.address().port}/propormit-design/`;
const results = []; const ok = (name, pass, detail = '') => { results.push({ name, pass: !!pass, detail: String(detail).slice(0, 300) }); console.log(pass ? 'PASS' : 'FAIL', name, detail); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const errs = [];
async function newPage(ctx) {
  const page = await ctx.newPage();
  page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', (route) => route.fulfill({ path: join(threeDir, route.request().url().split('three@0.170.0/')[1]), contentType: 'text/javascript' }));
  await page.route('https://fonts.googleapis.com/**', (r) => r.fulfill({ body: '', contentType: 'text/css' }));
  await page.goto(url); await page.waitForFunction(() => window.__pd?.ready, null, { timeout: 60000 }); await page.waitForTimeout(500);
  return page;
}
const ident = (p) => p.evaluate(() => __pd.A.identity(__pd.R));
const hashes = (p) => p.evaluate(() => __pd.H);
const rules = (p) => p.evaluate(() => Object.fromEntries(__pd.A.validate(__pd.R).map((c) => [c.rule, c.ok])));
const cons = (p) => p.evaluate(() => __pd.consistency());
const center = async (p, sel) => { const b = await p.locator(sel).first().boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2, b]; };
async function dragFromTo(p, from, to, steps = 10) { await p.mouse.move(from[0], from[1]); await p.mouse.down(); await p.mouse.move(to[0], to[1], { steps }); await p.mouse.up(); await p.waitForTimeout(250); }
const fillFt = async (p, id, v) => { await p.fill('#' + id, v); await p.press('#' + id, 'Enter'); await p.waitForTimeout(250); };

const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
let page = await newPage(ctx);
const I0 = await ident(page), H0 = await hashes(page);
const [roomId, , , , , doorId, winId, cabId] = I0.ids;

// ---- 0 start state and the compact status panel
ok('sample opens: room, 4 walls, door, window, cabinet; record v2', I0.ids.length === 8 && (await page.evaluate(() => __pd.R.project.sample && __pd.R.offset_ref === 'plan-origin')));
ok('all 8 layout rules pass at start', Object.values(await rules(page)).every(Boolean));
const WARN = ['Sample project (fictional)', 'Conceptual design intent', 'Proposed', 'Dimensions assumed', 'Architectural only, not structural', 'Not engineered', 'Not for construction', 'Not permit-ready'];
const panelText = await page.evaluate(() => document.querySelector('#stPanel').textContent);
ok('status panel keeps all 8 warnings', WARN.every((w) => panelText.includes(w)), WARN.filter((w) => !panelText.includes(w)).join(','));
const barH = (await page.locator('.status-bar').boundingBox()).height;
ok('status panel is collapsed to one compact row by default', (await page.locator('#stPanel').isHidden()) && barH <= 48, `bar ${Math.round(barH)} px`);
await page.click('#stToggle'); await page.waitForTimeout(150);
ok('status panel expands on demand', (await page.locator('#stPanel').isVisible()) && (await page.getAttribute('#stToggle', 'aria-expanded')) === 'true');
await page.screenshot({ path: join(shots, '01_status_expanded.png') });
await page.click('#stToggle');

// ---- 1 all four views agree with the record
await page.evaluate(() => __pd.setLayout('4')); await page.waitForTimeout(1200);
let c = await cons(page);
ok('4 views drawn; plan, elevation, section and 3D agree with the record within 1/16 in', c && c.ok && c.views.length === 4 && c.rows.length >= 4, c && JSON.stringify(c.rows.map((r) => [r.q, r.worst, +(r.err * 12).toFixed(4)])));
await page.screenshot({ path: join(shots, '02_four_views_start.png') });

// ---- 2 resize by typing feet-inches
await fillFt(page, 'rW', `14'-0"`); await fillFt(page, 'rD', '15 6');
let I = await ident(page);
ok(`typed 14'-0" and "15 6": room is 14 x 15.5 ft`, eq(I.dims.room.slice(0, 2), [14, 15.5]));
ok('resize keeps all ids and every opening/cabinet size and position', eq(I.ids, I0.ids) && eq(I.dims.openings, I0.dims.openings) && eq(I.dims.items, I0.dims.items));
c = await cons(page); ok('views still agree after resize', c.ok, JSON.stringify(c.rows.filter((r) => !r.ok)));

// ---- 3 drag the east wall in the plan
const wE = I0.ids[2]; // S,E,N,W order -> index 2 is E
const eWb = await page.locator(`#svPlan rect[data-wall="E"]`).boundingBox(), eWall = [eWb.x + eWb.width / 2, eWb.y + eWb.height * 0.92], pxPerFt = await page.evaluate(() => 1) && (await page.evaluate(() => { const b = document.querySelector('#pl-room').getBBox(); return b.width / __pd.R.room.W; }));
await dragFromTo(page, [eWall[0], eWall[1]], [eWall[0] + pxPerFt * 1.0, eWall[1] + 30]);
I = await ident(page);
ok('dragging the east wall 1 ft widens the room to 15 ft (1 in snap) and moves nothing else', Math.abs(I.dims.room[0] - 15) <= 1 / 12 + 1e-9 && eq(I.dims.items, I0.dims.items) && eq(I.dims.openings, I0.dims.openings), `W=${I.dims.room[0]}`);
await fillFt(page, 'rW', `15'-0"`);

// ---- 4 drag the cabinet in the plan
await page.click(`#comps button[data-id="${cabId}"]`);
const cab = await center(page, `#svPlan rect[data-id="${cabId}"]`);
await dragFromTo(page, cab, [cab[0] - pxPerFt * 4, cab[1]]);
I = await ident(page);
const off = I.dims.items[0][2];
ok('cabinet dragged 4 ft west along the north wall, snapped to whole inches', Math.abs(off - (I0.dims.items[0][2] - 4)) <= 1 / 12 + 1e-9 && Math.abs(off * 12 - Math.round(off * 12)) < 1e-6 && I.dims.items[0][1] === I0.dims.items[0][1], `offset ${I0.dims.items[0][2]} -> ${off}`);
ok('cabinet keeps its id and size after the drag', eq(I.ids, I0.ids) && eq(I.dims.items[0].slice(3), I0.dims.items[0].slice(3)));
await page.screenshot({ path: join(shots, '03_cabinet_moved.png') });
// into the door swing: reported, not corrected
const arc = await page.locator(`#svPlan polyline[data-arc="${doorId}"]`).boundingBox(), cab2 = await center(page, `#svPlan rect[data-id="${cabId}"]`);
await dragFromTo(page, cab2, [arc.x + arc.width * 0.5, arc.y + arc.height - 4], 14);
const r4 = await rules(page);
const st4 = await page.evaluate(() => ({ side: __pd.A.hostSide(__pd.R, __pd.R.items[0]), off: __pd.R.items[0].offset, n: document.querySelector('#nFail').textContent }));
ok('cabinet dropped in the door swing fails A-R004, the Checks tab shows the count, and it stays put', !r4['A-R004'] && st4.n !== '' && st4.side === 'S', JSON.stringify([r4, st4]));
await page.screenshot({ path: join(shots, '04_door_swing_conflict.png') });
await page.click('#undo'); await page.waitForTimeout(250);
ok('undo puts it back and every rule passes', eq((await ident(page)).dims.items, I.dims.items) && Object.values(await rules(page)).every(Boolean));

// ---- 5 direct editing in the elevation and by numbers
await page.selectOption('#elevWall', 'E'); await page.waitForTimeout(300);
await page.click(`#svElev rect[data-el="${winId}"]`);
const win = await center(page, `#svElev rect[data-el="${winId}"]`), epx = await page.evaluate(() => { const b = document.querySelector('#el-wall').getBBox(); return b.height / __pd.R.room.H; });
await dragFromTo(page, win, [win[0], win[1] - epx * 0.5]);
let w = await page.evaluate((id) => __pd.R.openings.find((o) => o.id === id), winId);
ok('dragging the window up 6 in in the elevation raises the sill to 3\'-6"', Math.abs(w.sill - 3.5) < 1e-9, `sill ${w.sill}`);
await fillFt(page, 'sW', `5'-0"`); await fillFt(page, 'sSill', `3'-0"`);
w = await page.evaluate((id) => __pd.R.openings.find((o) => o.id === id), winId);
ok(`typed width 5'-0" and sill 3'-0": window 5 ft wide, sill 3 ft, same id, marked modified from library`, w.width === 5 && w.sill === 3 && /modified/.test(w.size_source));
await fillFt(page, 'sFar', `4'-6"`);
w = await page.evaluate((id) => __pd.R.openings.find((o) => o.id === id), winId);
ok(`typed 4'-6" to the north face: offset = 15.5 - 5 - 4.5 = 6 ft`, Math.abs(w.offset - 6) < 1e-9, `offset ${w.offset}`);
c = await cons(page); ok('views agree after the elevation and numeric edits (window size checked in elevation)', c.ok && c.rows.some((r) => /Window .* width/.test(r.q)), JSON.stringify(c.rows.filter((r) => !r.ok)));
await page.screenshot({ path: join(shots, '05_elevation_window_edit.png') });

// ---- 6 add and remove: ids stay stable
const before = await ident(page), hb = await hashes(page);
await page.evaluate(() => __pd.setTab('add')); await page.selectOption('#aWall', { label: 'West wall' }); await page.click('[data-asset="base_cabinet_24"]'); await page.waitForTimeout(300);
const after = await ident(page), newId = after.ids.find((x) => !before.ids.includes(x));
ok('adding a 24 in cabinet mints exactly one new id and keeps all others', after.ids.length === before.ids.length + 1 && eq(after.ids.filter((x) => x !== newId), before.ids) && /^cab_/.test(newId));
await page.screenshot({ path: join(shots, '06_added_cabinet.png') });
await page.keyboard.press('Delete'); await page.waitForTimeout(300);
ok('Delete removes it and the geometry hash returns to the previous value', eq((await ident(page)).ids, before.ids) && (await hashes(page)).geometry === hb.geometry);

// ---- 7 finishes (material only)
await page.evaluate(() => __pd.setTab('fin')); await page.waitForTimeout(200);
const hg = await hashes(page);
await page.click('.fin[data-g="floor"][data-k="porcelain_tile"]'); await page.click('.fin[data-g="cabinet"][data-k="wood_walnut"]'); await page.click('.fin[data-g="walls"][data-k="paint_sage"]'); await page.waitForTimeout(400);
const hf = await hashes(page), fins = await page.evaluate(() => __pd.R.finishes);
ok('finish changes keep the geometry hash and change the material hash', hg.geometry === hf.geometry && hg.material !== hf.material && fins.floor === 'porcelain_tile' && fins.cabinet === 'wood_walnut');
await page.evaluate(() => __pd.setLayout('4')); await page.waitForTimeout(1500);
await page.screenshot({ path: join(shots, '07_four_views_finishes.png') });

// ---- 8 save, reopen in a new page, restore, chain integrity
await page.evaluate(() => __pd.setTab('ver')); await page.waitForTimeout(300);
await page.fill('#vnote', 'resized 15 x 15-6, cabinet moved, window 5-0, tile + walnut + sage'); await page.click('#save2'); await page.waitForTimeout(500);
const saved = await ident(page), savedH = await hashes(page);
await page.close(); page = await newPage(ctx);
const Ire = await ident(page), Hre = await hashes(page);
ok('reopen in a new page: same ids', eq(Ire.ids, saved.ids));
ok('reopen: same dimensions (room, openings, cabinet)', eq(Ire.dims, saved.dims));
ok('reopen: same finishes and hashes', eq(Ire.finishes, saved.finishes) && eq(Hre, savedH));
const vs = await page.evaluate(async () => (await __pd.store.versions()).map((v) => [v.seq, v.label, !!v.chain]));
ok('one chained version saved (g1.m1)', vs.length === 1 && vs[0][1] === 'g1.m1' && vs[0][2], JSON.stringify(vs));
await page.evaluate(() => __pd.setTab('ver')); await page.waitForTimeout(300);
await page.evaluate(() => __pd.setTab('edit')); await fillFt(page, 'rH', `10'-0"`);
await page.evaluate(() => __pd.setTab('ver')); await page.waitForTimeout(200); await page.click('#save2'); await page.waitForTimeout(400);
await page.click('[data-restore="1"]'); await page.waitForTimeout(500);
const vs2 = await page.evaluate(async () => (await __pd.store.versions()).map((v) => [v.seq, v.label, v.restored_from, v.parent_seq]));
const chain = await page.evaluate(async () => __pd.store.verify(__pd.A.hashes));
ok('restore of #1 appends #3 (g1.m1), keeps #2 (g2.m1), and the chain verifies', vs2.length === 3 && vs2[2][1] === 'g1.m1' && vs2[2][2] === 1 && vs2[1][1] === 'g2.m1' && chain.ok, JSON.stringify([vs2, chain.problems]));
ok('restored room is back to 9 ft ceiling with the original ids', (await ident(page)).dims.room[2] === 9 && eq((await ident(page)).ids, saved.ids));
const chainTxt = await page.textContent('#chainNote');
ok('Versions tab reports the verified chain', /Chain verified across 3/.test(chainTxt), chainTxt);

// ---- 9 synchronized selection across views, 3D pick
await page.evaluate(() => __pd.setLayout('4')); await page.waitForTimeout(1500);
await page.evaluate(() => __pd.select(null));
const g = await page.locator('#gl').boundingBox();
await page.mouse.click(g.x + g.width * 0.5, g.y + g.height * 0.62); await page.waitForTimeout(500);
const picked = await page.evaluate(() => __pd.sel);
ok('3D click selects a component by its id', I0.ids.includes(picked), picked);
await page.evaluate(() => __pd.setTab('edit')); await page.evaluate((id) => __pd.select(id), cabId); await page.waitForTimeout(800);
const hl = await page.evaluate((id) => ({ plan: document.querySelector(`#svPlan rect[data-id="${id}"]`)?.getAttribute('stroke-width'), chip: document.querySelector(`#comps button[data-id="${id}"]`)?.classList.contains('on') }), cabId);
ok('selecting the cabinet highlights it in the plan and in the component list', hl.plan === '2.4' && hl.chip, JSON.stringify(hl));
c = await cons(page); ok('final state: all four views agree with the record', c.ok && c.views.length === 4, JSON.stringify(c.rows.filter((r) => !r.ok)));
writeFileSync(join(shots, 'consistency_final.json'), JSON.stringify(c, null, 1));
await page.screenshot({ path: join(shots, '08_four_views_selected.png') });
for (const v of ['plan', 'elev', 'sect', '3d']) { await page.evaluate((x) => { __pd.setLayout('1'); __pd.setView(x); }, v); await page.waitForTimeout(v === '3d' ? 1500 : 300); await page.screenshot({ path: join(shots, `09_single_${v}.png`) }); }

// ---- 10 phone
const pctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
const ph = await newPage(pctx), phCab = await ph.evaluate(() => __pd.R.items[0].id);
await ph.screenshot({ path: join(shots, '10_phone_plan.png') });
ok('phone: no horizontal page scroll and nothing wider than the screen', await ph.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1 && [...document.querySelectorAll('.app,.views,.insp,#svPlan,.status-bar,header')].every((e) => e.getBoundingClientRect().right <= innerWidth + 1)));
const pbar = (await ph.locator('.status-bar').boundingBox()).height;
ok('phone: status is one compact row (warnings one tap away)', pbar <= 52 && (await ph.locator('#stPanel').isHidden()), `${Math.round(pbar)} px`);
const small = await ph.evaluate(() => [...document.querySelectorAll('button,select,input')].filter((e) => e.offsetParent && !e.closest('.ph') && e.getBoundingClientRect().height < 34).map((e) => e.id || e.textContent.trim()).slice(0, 6));
ok('phone: controls are at least 34 px high', !small.length, small.join(','));
await ph.tap(`#svPlan rect[data-id="${phCab}"]`); await ph.waitForTimeout(300);
ok('phone: tapping the cabinet selects it', (await ph.evaluate(() => __pd.sel)) === phCab);
const pc = await center(ph, `#svPlan rect[data-id="${phCab}"]`), ppx = await ph.evaluate(() => { const b = document.querySelector('#pl-room').getBBox(); return b.width / __pd.R.room.W; });
const o0 = await ph.evaluate(() => __pd.R.items[0].offset);
await dragFromTo(ph, pc, [pc[0] - ppx * 2, pc[1]]);
const o1 = await ph.evaluate(() => __pd.R.items[0].offset);
ok('phone: dragging the cabinet moves it about 2 ft', Math.abs(o0 - o1 - 2) <= 0.25, `${o0} -> ${o1}`);
await ph.evaluate(() => scrollTo(0, 560)); await ph.waitForTimeout(200); await ph.screenshot({ path: join(shots, '11_phone_inspector.png') });
await ph.evaluate(() => { __pd.setView('3d'); scrollTo(0, 0); }); await ph.waitForTimeout(1500); await ph.screenshot({ path: join(shots, '12_phone_3d.png') });

// ---- photo import (ModelForge room-from-photo prototype, synthetic photos)
await page.evaluate(() => __pd.setLayout('4')); await page.waitForTimeout(800);
const prePhoto = await ident(page);
await page.evaluate(() => __pd.setTab('add')); await page.waitForTimeout(300);
ok('photo: Add tab offers three synthetic photo samples with images', (await page.locator('[data-photo]').count()) === 3 && (await page.evaluate(() => [...document.querySelectorAll('.photos img')].every((i) => i.complete && i.naturalWidth > 0))));
await page.click('[data-photo="room_b"]'); await page.waitForFunction(() => __pd.R.project.source === 'photo', null, { timeout: 10000 }); await page.waitForTimeout(400);
const phRec = await page.evaluate(() => ({ dims: [__pd.R.room.W, __pd.R.room.D, __pd.R.room.H], kinds: __pd.R.openings.map((o) => o.kind).sort(), bases: [...new Set([__pd.R.room, ...__pd.R.walls, ...__pd.R.openings].flatMap((e) => Object.values(e.provenance || {}).map((v) => v.basis)))].sort(), src: __pd.R.openings.every((o) => o.status.source === 'reconstructed_from_photo') }));
ok('photo: room B imports at 14 x 16 x 9 ft with one door and one window', eq(phRec.dims, [14, 16, 9]) && eq(phRec.kinds, ['door', 'window']), JSON.stringify(phRec));
ok('photo: every value is labelled estimated_from_photo or assumed', eq(phRec.bases, ['assumed', 'estimated_from_photo']) && phRec.src, JSON.stringify(phRec.bases));
ok('photo: imported record passes every check', Object.values(await rules(page)).every(Boolean), JSON.stringify(await rules(page)));
ok('photo: the import note states the estimate and the assumed scale', /estimated from photo/.test(await page.locator('.pnote').innerText()) && /assumed 6'-8"/.test(await page.locator('.pnote').innerText()));
await page.waitForTimeout(1200); c = await cons(page); ok('photo: all views agree with the imported record', c?.ok && c.views.length === 4, JSON.stringify(c.rows.filter((r) => !r.ok)));
const phDoorId = await page.evaluate(() => __pd.R.openings.find((o) => o.kind === 'door').id), phDoorOff = await page.evaluate(() => __pd.R.openings.find((o) => o.kind === 'door').offset);
await page.evaluate(() => __pd.setTab('edit')); await fillFt(page, 'rW', "15'");
const phAfterW = await page.evaluate((id) => [__pd.R.room.W, __pd.R.openings.find((o) => o.id === id)?.offset], phDoorId);
ok('photo: imported room is editable (width 14 -> 15 ft, door keeps its id and offset)', phAfterW[0] === 15 && phAfterW[1] === phDoorOff, JSON.stringify(phAfterW));
await page.evaluate(() => scrollTo(0, 0)); await page.screenshot({ path: join(shots, '13_photo_import.png') });
let nUndo = 0; while (nUndo < 5 && (await page.evaluate(() => __pd.R.project.source === 'photo'))) { await page.click('#undo'); await page.waitForTimeout(300); nUndo++; }
ok('photo: undo returns to the room that was open before the import', eq(await ident(page), prePhoto), `${nUndo} undo steps`);

ok('no page errors', !errs.length, errs.slice(0, 3).join(' | '));
await browser.close(); srv.close();
const failed = results.filter((r) => !r.pass).length;
writeFileSync(join(shots, 'results.json'), JSON.stringify({ test: 'ppm_design v2 (browser, Test 2 full workflow)', at: new Date().toISOString(), passed: results.length - failed, total: results.length, results }, null, 1));
console.log(`\n${results.length - failed}/${results.length} passed`);
process.exit(failed ? 1 : 0);
