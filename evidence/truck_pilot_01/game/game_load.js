// Local, unpublished check: load each GLB into the Dually slot through the game's own .glb dialog, race it, time frames.
const { chromium } = require('playwright'); const fs = require('fs');
const OUT = process.argv[2]; const files = process.argv.slice(3);
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'] });
  const ctx = await b.newContext({ viewport: { width: 1100, height: 650 } }); const p = await ctx.newPage(); ctx.setDefaultTimeout(180000); const errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file:///home/claude/car-game/dist/index.html?bundled'); await p.waitForTimeout(800);
  await p.waitForFunction(() => __cg.MODELS['20_edgars_f350'], null, { timeout: 180000 });
  const res = {};
  const measure = async (tag) => {
    const r = await p.evaluate(() => { __cg.startRace('20_edgars_f350'); const g = __cg.game; g.countdown = 0; const P = g.player;
      for (let k = 0; k < 300; k++) g.step(1 / 60, { gas: 1 }); const v300 = +Math.hypot(P.vx || 0, P.vz || 0).toFixed(1); for (let k = 0; k < 60; k++) g.step(1 / 60, { gas: 1, steer: 1 });
      const m = P.car.model; return { model: m, wheels: P.car.wheels.length, wheelR: P.car.wheels.map(w => +w.r.toFixed(3)), steerSeen: +(-P.steerS * 0.45).toFixed(3), speed_after_5s_straight: v300, hp: P.health, sp: { L: P.sp.L, W: P.sp.W } }; });
    // frame time: render 30 frames with the race camera
    const ft = await p.evaluate(async () => { const g = __cg.game; const t = []; for (let i = 0; i < 30; i++) { const a = performance.now(); g.step(1 / 60, { gas: 1, steer: 0.5 }); g.updateCamera(1 / 60); if (__cg.renderFrame) __cg.renderFrame(); await new Promise(r => requestAnimationFrame(r)); t.push(performance.now() - a); } t.sort((x, y) => x - y); return { median_ms: +t[15].toFixed(1), p90_ms: +t[27].toFixed(1) }; });
    await p.waitForTimeout(1200); await p.screenshot({ path: `${OUT}/game_race_${tag}.png` });
    // collision: ram a rival, check damage registers and nothing throws
    const col = await p.evaluate(() => { const g = __cg.game, P = g.player; const before = P.health; P.invuln = 0; g.hit(P, 25, P.x + Math.sin(P.yaw) * 3, P.z + Math.cos(P.yaw) * 3, 'ram', null, 0.8); return { healthBefore: before, healthAfter: P.health, dents: P.car.dents }; });
    await p.evaluate(() => __cg.toGarage ? __cg.toGarage() : document.getElementById('quit').click()); await p.waitForTimeout(600);
    return { ...r, frame: ft, collision: col };
  };
  res.stock_bundled_dually = await measure('stock_bundled');
  for (const f of files) {
    const tag = f.split('/').pop().replace('.glb', '');
    await p.evaluate(() => { __cg.ui.sel = __cg.ORDER.indexOf('20_edgars_f350'); });
    await p.evaluate(() => document.getElementById('glbBtn').click()); await p.setInputFiles('#glbFile', f);
    await p.waitForFunction(() => !/Loading/.test(document.getElementById('glbStat').textContent), null, { timeout: 180000 }); await p.waitForTimeout(500);
    const info = await p.evaluate(() => { const m = __cg.MODELS['20_edgars_f350']; const v = m.body.v; let y1 = -1e9, z0 = 1e9, z1 = -1e9, x0 = 1e9, x1 = -1e9; for (let k = 0; k < v.length; k += 11) { y1 = Math.max(y1, v[k + 1]); z0 = Math.min(z0, v[k + 2]); z1 = Math.max(z1, v[k + 2]); x0 = Math.min(x0, v[k]); x1 = Math.max(x1, v[k]); }
      return { name: m.name, tris: m.tris, fused: m.fused, wheels: m.wheels.map(w => ({ n: w.name, x: +w.x.toFixed(2), y: +w.y.toFixed(3), z: +w.z.toFixed(2), r: +w.r.toFixed(3) })), len: +(z1 - z0).toFixed(2), width: +(x1 - x0).toFixed(2), height: +y1.toFixed(2), textured: !!m.textured, stat: document.getElementById('glbStat').textContent.slice(0, 200) }; });
    await p.click('#glbClose'); await p.waitForTimeout(1200); await p.screenshot({ path: `${OUT}/game_garage_${tag}.png` });
    res[tag] = { loaded: info, race: await measure(tag) };
  }
  res.page_errors = errs;
  fs.writeFileSync(`${OUT}/game_load_test.json`, JSON.stringify(res, null, 1)); console.log(JSON.stringify(res, null, 1)); await b.close();
})();
