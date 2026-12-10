// Phone scan import, end to end in a real browser (Chromium via Playwright):
//   python3 tests/scan/make_fixtures.py /tmp/scanfx && node tests/scan/scan_import.test.mjs /tmp/scanfx [shots-dir]
// Starts the host on a spare port with a test password and an empty upload folder, opens /scan/, imports each fixture and checks
// the true size, upright, floor and centring, the stored GLB and its scan record, the kept original, and thinning of a big mesh.
import { spawn } from 'node:child_process';
import { mkdtempSync, readdirSync, readFileSync, existsSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const { chromium } = await import('playwright').catch(() => createRequire(import.meta.url)('playwright'));
const FX = process.argv[2] || '/tmp/scanfx', SHOTS = process.argv[3] || '';
const HOST = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'host');
const up = mkdtempSync(join(tmpdir(), 'mf-scan-up-')), port = 19100 + Math.floor(Math.random() * 800), base = `http://127.0.0.1:${port}`;
const srv = spawn(process.execPath, ['server.mjs'], { cwd: HOST, env: { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass', MF_UPLOAD_DIR: up, MF_GEN_DIR: mkdtempSync(join(tmpdir(), 'mf-g-')), MF_REMOVED_DIR: mkdtempSync(join(tmpdir(), 'mf-r-')), MF_CATEGORIES_DIR: mkdtempSync(join(tmpdir(), 'mf-c-')) }, stdio: ['ignore', 'ignore', 'inherit'] });
await new Promise(r => setTimeout(r, 800));
let fails = 0; const ok = (c, m) => { console.log(c ? 'ok' : 'FAIL', m); if (!c) fails++; };
const near = (a, b, t = 0.01) => Math.abs(a - b) <= t;
const browser = await chromium.launch(); const page = await browser.newPage({ viewport: { width: 1100, height: 900 } });
page.on('pageerror', e => console.log('page error:', e.message));
try {
  await page.goto(base + '/login'); await page.fill('input[name=password]', 'test-pass'); await Promise.all([page.waitForNavigation(), page.press('input[name=password]', 'Enter')]);
  const cases = [
    { file: 'car_block_mm_zup.ply', dims: { z: 4.5, x: 1.8, y: 1.4 }, units: 'mm', up: 'z', app: 'unknown', what: 'PLY mesh saved Z-up in millimetres stands up at 4.5 m long' },
    { file: 'shed_cloud.ply', dims: { z: 3, x: 2, y: 1 }, cloud: true, what: 'PLY point cloud in metres' },
    { file: 'crate_obj.zip', dims: { z: 2, x: 1, y: 0.5 }, turn: 90, textured: true, what: 'OBJ + MTL + texture in a ZIP, long side turned onto Z' },
    { file: 'box_usdc_zup_cm.usdz', dims: { z: 1.2, x: 0.8, y: 0.6 }, what: 'USDZ with a binary USDC layer, Z-up in centimetres (Apple apps), stood up by its own up axis and units' },
  ];
  for (const c of cases) {
    if (!existsSync(join(FX, c.file))) { ok(false, 'fixture missing: ' + c.file); continue; }
    await page.goto(base + '/scan/');
    await page.setInputFiles('#file', join(FX, c.file));
    await page.waitForFunction(() => !document.getElementById('step2').hidden || /bad/.test(document.getElementById('msg').className), null, { timeout: 30000 });
    const msg = await page.textContent('#msg'); ok(!(await page.$eval('#msg', e => e.className)).includes('bad'), c.file + ' opens: ' + msg);
    if (SHOTS) { mkdirSync(SHOTS, { recursive: true }); await page.waitForTimeout(400); await page.screenshot({ path: join(SHOTS, c.file.replace(/\W+/g, '_') + '.png') }); }
    await page.fill('#subject', 'test ' + c.file.split('.')[0]);
    await page.click('#go');
    await page.waitForURL(/\/workbench\/\?upload=/, { timeout: 60000 });
    const name = decodeURIComponent(new URL(page.url()).searchParams.get('upload'));
    const list = await page.evaluate(async () => (await fetch('/api/uploads')).json()), it = list.find(u => u.name === name);
    const s = it?.scan;
    ok(!!s && s.kind === 'scan' && s.authority === 'shape-and-size', c.what + ': stored with a scan record');
    if (!s) continue;
    const d = s.dims_m, dimsOk = c.alt ? (near(d.y, c.dims.y) && near(Math.max(d.x, d.z), 1.2) && near(Math.min(d.x, d.z), 0.6)) : (near(d.x, c.dims.x) && near(d.y, c.dims.y) && near(d.z, c.dims.z));
    ok(dimsOk, `${c.what}: true size ${d.z} long, ${d.x} wide, ${d.y} tall`);
    if (c.units) ok(s.units === c.units && s.units_auto, `${c.file}: units read as ${s.units}`);
    if (c.up) ok(s.up === c.up, `${c.file}: upright from the file's ${s.up} axis`);
    if (c.turn != null) ok(s.turn_deg === c.turn, `${c.file}: turned ${s.turn_deg}°`);
    if (c.cloud) ok(s.point_cloud && s.points === 605, `${c.file}: kept as a point cloud of ${s.points} points`);
    if (c.textured) ok(s.textured, `${c.file}: texture kept`);
    ok(s.original_uploads.length >= 1 && list.some(u => u.name === s.original_uploads[0] && u.scan_source_for), `${c.file}: original file kept beside the GLB`);
    ok(/^[0-9a-f]{64}$/.test(it.sha256 || ''), `${c.file}: GLB sha256 recorded`);
    const shot = await page.evaluate(() => document.title); ok(/ModelForge|Workbench/i.test(shot), `${c.file}: Workbench opened`);
    if (SHOTS) { await page.waitForTimeout(3000); await page.screenshot({ path: join(SHOTS, 'wb_' + c.file.replace(/\W+/g, '_') + '.png') }); }
    // read the GLB back on the scan page with the same loader: on the floor, centred
    await page.goto(base + '/scan/');
    const box = await page.evaluate(async n => {
      const THREE = await import('three'), { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');
      const b = await (await fetch('/api/uploads/file?name=' + encodeURIComponent(n))).arrayBuffer(), g = await new GLTFLoader().parseAsync(b, '');
      const bx = new THREE.Box3().setFromObject(g.scene, true); return { min: bx.min.toArray(), max: bx.max.toArray() };
    }, name);
    ok(near(box.min[1], 0, 0.002) && near(box.min[0] + box.max[0], 0, 0.002) && near(box.min[2] + box.max[2], 0, 0.002), `${c.file}: GLB stands on the floor, centred`);
  }
  // thinning: a 1.3M-triangle sphere comes down to about 300k
  await page.goto(base + '/scan/');
  const thin = await page.evaluate(async () => {
    const THREE = await import('three'), m = await import('/scan/scan-import.mjs');
    const root = new THREE.Group(); root.add(new THREE.Mesh(new THREE.SphereGeometry(1, 820, 820), new THREE.MeshStandardMaterial()));
    const before = m.stats(root).triangles, r = await m.simplify(root, 300000); return { before, after: r.triangles };
  });
  ok(thin.before > 1.2e6 && thin.after <= 300000 && thin.after > 200000, `big mesh thinned ${thin.before} -> ${thin.after} triangles`);
  // game-ready copy (2026-12-10): a big sphere moved, turned and scaled inside nested nodes comes out at each budget
  // with no transforms left, on the floor at 0,0,0, same size, and a textured crate gets WebP pictures
  const game = await page.evaluate(async () => {
    const THREE = await import('three'), m = await import('/scan/scan-import.mjs');
    const outer = new THREE.Group(); outer.position.set(3, 2, -1); outer.rotation.y = 0.7; outer.scale.setScalar(2);
    const inner = new THREE.Mesh(new THREE.SphereGeometry(0.5, 400, 400), new THREE.MeshStandardMaterial()); inner.position.set(0.2, 0, 0); outer.add(inner);
    const res = [];
    for (const budget of [5000, 15000, 40000]) {
      const r = await m.gameReady(outer, { budget, webp: true }), j = parseGlb(r.glb);
      const plain = (j.nodes || []).every(n => !n.matrix && !n.translation && !n.rotation && !n.scale);
      const tris = j.meshes.reduce((t, me) => t + me.primitives.reduce((u, p) => u + j.accessors[p.indices].count / 3, 0), 0);
      const pos = j.meshes.map(me => j.accessors[me.primitives[0].attributes.POSITION]);
      const min = [0, 1, 2].map(k => Math.min(...pos.map(a => a.min[k]))), max = [0, 1, 2].map(k => Math.max(...pos.map(a => a.max[k])));
      res.push({ budget, tris, plain, min, max, dims: r.dims_m });
    }
    const tex = new THREE.DataTexture(new Uint8Array(64 * 64 * 4).fill(200), 64, 64); tex.needsUpdate = true;
    const box = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ map: tex }));
    const t = await m.gameReady(box, { budget: 5000, webp: true }), jt = parseGlb(t.glb);
    return { res, webp: (jt.extensionsUsed || []).includes('EXT_texture_webp'), webpCount: t.webp };
    function parseGlb(b) { const dv = new DataView(b), len = dv.getUint32(12, true); return JSON.parse(new TextDecoder().decode(new Uint8Array(b, 20, len))); }
  });
  for (const g of game.res) {
    ok(g.tris <= g.budget * 1.15 && g.tris >= g.budget * 0.5, `game-ready ${g.budget}: ${g.tris} triangles`);
    ok(g.plain, `game-ready ${g.budget}: no transforms left on any node`);
    ok(near(g.min[1], 0, 0.002) && near(g.min[0] + g.max[0], 0, 0.01) && near(g.min[2] + g.max[2], 0, 0.01), `game-ready ${g.budget}: on the floor, centred at 0,0,0`);
    ok(near(g.dims.y, 2, 0.02) && near(g.dims.x, 2, 0.03), `game-ready ${g.budget}: true size kept (${g.dims.x} x ${g.dims.y} x ${g.dims.z} m)`);
  }
  ok(game.webp && game.webpCount === 1, 'game-ready copy writes pictures as WebP (EXT_texture_webp)');
  // a bad file is refused with words, not a crash
  await page.setInputFiles('#file', { name: 'notes.txt', mimeType: 'text/plain', buffer: Buffer.from('hello') });
  await page.waitForFunction(() => /bad/.test(document.getElementById('msg').className));
  ok(/No scan found/.test(await page.textContent('#msg')), 'a non-scan file gets a plain message');
} catch (e) { console.error(e); fails++; }
await browser.close(); srv.kill();
console.log(fails ? `${fails} FAILED` : 'all scan import checks passed'); process.exit(fails ? 1 : 0);
