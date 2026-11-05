// node game_fps.js DIST GLB LABEL : local copy of Cross Country Chaos only. Puts GLB in as the Dually model, starts a race,
// measures render ms per frame (SwiftShader CPU rendering: numbers are relative between models, not a real device).
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const [dist, glb, label] = process.argv.slice(2);
  fs.copyFileSync(glb, dist + '/vehicles/f350.glb'); fs.writeFileSync(dist + '/vehicles/f350.glb.b64.txt', fs.readFileSync(glb).toString('base64'));
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'] });
  const p = await (await b.newContext({ viewport: { width: 1100, height: 650 } })).newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + dist + '/index.html?bundled'); await p.waitForTimeout(500);
  await p.waitForFunction(() => __cg.MODELS['20_edgars_f350'], null, { timeout: 120000 });
  const m = await p.evaluate(() => { const m = __cg.MODELS['20_edgars_f350']; return { bundled: m.bundled, tris: m.tris, wheels: m.wheels.length, size: m.size.map(x => +x.toFixed(2)) }; });
  await p.evaluate(() => { __cg.setGfx && __cg.setGfx('medium'); __cg.startRace('20_edgars_f350'); const g = __cg.game; g.countdown = 0; for (let k = 0; k < 240; k++) g.step(1 / 60, { gas: 1 }); g.updateCamera(0.3); });
  await p.waitForTimeout(2500);
  const runs = [];
  for (let r = 0; r < 5; r++) runs.push(await p.evaluate(() => { const g = __cg.game, gl = g.R.gl, px = new Uint8Array(4); g.render(1); gl.finish(); const t = performance.now();
    for (let k = 0; k < 6; k++) { g.render(1 + k / 60); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); } return { ms: (performance.now() - t) / 6, tris: g.R.stats.tris, calls: g.R.stats.calls }; }));
  const ms = runs.map(r => r.ms).sort((a, b) => a - b);
  await p.screenshot({ path: `/tmp/claude-0/-home-claude/36c10b45-c46a-5db3-99d1-372f1dac243f/scratchpad/c10/game_${label}.png` });
  console.log(JSON.stringify({ label, model: m, render_ms_median: +ms[2].toFixed(1), render_ms_runs: ms.map(x => +x.toFixed(1)), scene_tris: runs[0].tris, draw_calls: runs[0].calls, model_name: await p.evaluate(() => __cg.game.player.car.model), page_errors: errs }));
  await b.close();
})();
