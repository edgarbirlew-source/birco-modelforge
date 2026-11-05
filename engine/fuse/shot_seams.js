// node shot_seams.js OUTDIR model1,model2 : Materials-mode seam close-ups from the Workbench viewer
const { chromium } = require('playwright');
(async () => {
  const [out, models] = [process.argv[2], process.argv[3].split(',')];
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 960, height: 1200 } });
  await p.route('https://cdn.jsdelivr.net/npm/three@0.160.0/**',r=>{const u=r.request().url().replace('https://cdn.jsdelivr.net/npm/three@0.160.0/','');r.fulfill({path:'/tmp/claude-0/-home-claude/36c10b45-c46a-5db3-99d1-372f1dac243f/scratchpad/npm/node_modules/three/'+u,contentType:'application/javascript'})});
  await p.route('https://fonts.googleapis.com/**',r=>r.fulfill({body:'',contentType:'text/css'}));
  const errs=[]; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8765/index.html');
  await p.waitForFunction(() => /triangles/.test(document.getElementById('status').textContent), null, { timeout: 180000 });
  await p.addStyleTag({ content: '.grid2{grid-template-columns:1fr!important} .grid2>div:nth-child(2){display:none!important}' }); await p.waitForTimeout(500);
  await p.click('#mats');
  const keys = await p.$$eval('#seamv option', os => os.map(o => o.value).filter(Boolean));
  for (const m of models) {
    if (!(await p.$(`#model option[value="${m}"]`))) await p.$eval('#model', (s, m) => { const o = document.createElement('option'); o.value = m; o.textContent = m; s.appendChild(o); }, m);
    await p.selectOption('#model', m);
    await p.waitForFunction(m => document.getElementById('status').textContent.startsWith(m.replace(/_/g,' ')), m, { timeout: 180000 });
    await p.click('#mats'); await p.waitForTimeout(1500);
    for (const k of keys) {
      await p.selectOption('#seamv', k); await p.waitForTimeout(1500);
      const bb = await (await p.$('#view')).boundingBox(); await p.screenshot({ path: `${out}/${m}__${k.replace(/[^a-z0-9]+/gi,'_')}.png`, clip: bb, timeout: 120000 });
    }
    console.log(m, await p.textContent('#status'));
  }
  console.log('errors', JSON.stringify(errs));
  await b.close();
})();
