// MF-D7d phone screenshots: node screenshots.mjs (needs the playwright package and its Chromium).
// Starts this server on a spare port with a throwaway test password (never a real one), signs in,
// and saves a 390px-wide screenshot of each page to screenshots-out/, plus summary.json.
// MF-D7h: also a dark-mode pass (*-dark.png) and the gear sheet open (sheet.png, sheet-dark.png).
// MF-D7k: page load timeout 60 s (the workbench 3D page timed out at 30 s on a busy runner).
// MF-D7l: /kit/ and /generator/ added; each row records the page background (bgColor), and /kit/ fails
// if its light pass is not light or its dark pass is not dark (it used to be dark-only).
// Fails only when a page does not load (HTTP error) or scrolls sideways at phone width.
import { spawn } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright';

const OUT = process.env.MF_SHOT_DIR || 'screenshots-out';
mkdirSync(OUT, { recursive: true });
const PAGES = ['/login', '/workbench/', '/uploads/', '/settings/', '/settings/connections/', '/settings/help/', '/status/', '/kit/', '/generator/'];
const port = 19080 + Math.floor(Math.random() * 1000), base = `http://127.0.0.1:${port}`;
const srv = spawn(process.execPath, ['server.mjs'], {
  env: { ...process.env, PORT: String(port), MF_PASSWORD: 'ci-throwaway-pass', MF_INBOX_KEY: 'ci-inbox-key', MF_UPLOAD_DIR: mkdtempSync(join(tmpdir(), 'mf-shots-')) },
  stdio: 'inherit',
});
const stop = code => { srv.kill(); process.exit(code); };
for (let i = 0; i < 50; i++) { try { if ((await fetch(base + '/healthz')).ok) break; } catch {} await new Promise(r => setTimeout(r, 200)); }

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const page = await ctx.newPage();
const summary = [];
let failed = false;
const lum = rgb => { const m = String(rgb).match(/\d+(\.\d+)?/g); if (!m || m.length < 3) return null; const [r, g, b] = m.slice(0, 3).map(Number); return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255; };
const shoot = async (path, name, mode = 'light') => {
  const errors = [];
  const onErr = e => errors.push(String(e.message || e).slice(0, 200));
  page.on('pageerror', onErr);
  const res = await page.goto(base + path, { waitUntil: 'load', timeout: 60000 });
  await page.waitForTimeout(1200); // let the shell script and any 3D viewer settle
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const bgColor = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  const L = lum(bgColor);
  const bgWrong = path === '/kit/' && L !== null && (mode === 'dark' ? L > 0.3 : L < 0.6);
  const file = `${name}.png`;
  await page.screenshot({ path: join(OUT, file), fullPage: true, timeout: 60000 }); // MF-D7j: the full-page shot of the 3D workbench also needs 60 s
  page.off('pageerror', onErr);
  const row = { path, finalUrl: page.url().replace(base, ''), status: res ? res.status() : null, sidewaysScrollPx: overflow, scriptErrors: errors, bgColor, mode, file };
  const bad = !res || res.status() >= 400 || overflow > 1 || bgWrong;
  if (bad) failed = true;
  console.log(bad ? 'FAIL' : 'ok', JSON.stringify(row));
  summary.push(row);
};
try {
  await shoot('/login', 'login');
  await page.fill('input[name="password"]', 'ci-throwaway-pass');
  await Promise.all([page.waitForNavigation({ waitUntil: 'load' }), page.press('input[name="password"]', 'Enter')]);
  if (page.url().endsWith('/login')) { console.error('FAIL sign-in with the test password did not work'); failed = true; }
  // Verify the real signed-in phone route, not just the generated hrefs in a stub DOM.
  await page.goto(base + '/models/?m=chip_v3', { waitUntil: 'load', timeout: 60000 });
  await page.waitForFunction(() => /^Chip v3\b/.test(document.querySelector('#badge')?.textContent || ''), undefined, { timeout: 45000 });
  const workbenchTab = page.locator('.mf-rail [data-mf-tab="/workbench/"]');
  await Promise.all([page.waitForURL(url => url.pathname === '/workbench/' && url.searchParams.get('model') === 'lib:chip_v3'), workbenchTab.click()]);
  await page.locator('#workbench-title').filter({ hasText: 'Chip v3' }).waitFor({ timeout: 45000 });
  // The mobile pencil must open the actual editor on the first tap, not an intermediate tray.
  await page.locator('#mfc-slot button').filter({ hasText: 'Edit with instructions' }).waitFor({ state: 'attached', timeout: 45000 });
  await page.waitForFunction(() => { const b = document.querySelector('.mfd-b[data-k="fix"]'); return b && !b.disabled && b.offsetParent; }, undefined, { timeout: 45000 });
  await page.tap('.mfd-b[data-k="fix"]');
  const prompt = page.locator('#mfc-dialog[open]');
  await prompt.locator('textarea').waitFor({ timeout: 10000 });
  await prompt.getByRole('button', { name: 'Close', exact: true }).click();
  await page.evaluate(async () => {
    const { attachFaceRig } = await import('/workbench/face-rig.js?v=20261216a');
    const panel = document.createElement('div');
    let pauses = 0;
    const assert = (ok, msg) => { if (!ok) throw new Error(msg); };
    const base = {count:1, itemSize:3, getX:()=>0, getY:()=>0, getZ:()=>0};
    const target = {...base, getY:()=>-.01};
    const face = {isMesh:true, morphTargetDictionary:{eyeBlinkLeft:0, browOuterUpRight:1},morphTargetInfluences:[0],
      geometry:{attributes:{position:base}, morphTargetsRelative:true, morphAttributes:{position:[target]}}};
    const bind = (o) => attachFaceRig(panel,{traverse: (fn) => { if(o) fn(o); }},
      {stopAnims:()=>{pauses++;}});
    const input = (label) => panel.querySelector('input[aria-label="'+label+'"]');
    bind(null);
    assert([...panel.querySelectorAll('input')].every(e=>e.disabled),'Unrigged face must not show active dials');
    input('Blink left').dispatchEvent(new Event('input'));
    assert(pauses===0,'Unbound dial must not interrupt a body clip');
    bind(face);
    const blink=input('Blink left');
    assert(!blink.disabled && input('Blink right').disabled,'Bind per eyelid, independent of jawOpen');
    assert(input('Outer up right').disabled && input('Look left / right').disabled,'Invalid morph index and missing eye cannot animate');
    blink.value='1';blink.dispatchEvent(new Event('input'));
    assert(face.morphTargetInfluences[0]===1&&pauses===1,'Connected control must drive its actual mesh weight');
  });
  await page.locator('#mfc-slot').getByRole('button', { name: 'Report a problem', exact: true }).waitFor({ timeout: 10000 });
  if (await page.locator('#truck-reports').isVisible()) throw new Error('Truck reports shown for Chip');
  const modelsTab = page.locator('.mf-rail [data-mf-tab="/models/"]');
  await Promise.all([page.waitForURL(url => url.pathname === '/models/' && url.searchParams.get('m') === 'chip_v3'), modelsTab.click()]);
  await page.waitForFunction(() => /^Chip v3\b/.test(document.querySelector('#badge')?.textContent || ''), undefined, { timeout: 45000 });
  console.log('ok signed-in mobile model round trip for Chip v3');
  for (const p of PAGES.slice(1)) await shoot(p, p.replace(/^\/|\/$/g, '').replace(/\//g, '-') || 'home');
} catch (e) { console.error('FAIL', e); failed = true; }
// MF-D7h: dark-mode pass (prefers-color-scheme: dark) on the same pages, plus the gear sheet open in both modes.
try {
  await page.goto(base + '/settings/', { waitUntil: 'load' }); await page.waitForTimeout(800);
  if (await page.$('.mf-gear')) { await page.click('.mf-gear'); await page.waitForTimeout(300); await page.screenshot({ path: join(OUT, 'sheet.png') }); summary.push({ path: '/settings/ (gear sheet)', finalUrl: '/settings/', status: 200, sidewaysScrollPx: 0, scriptErrors: [], file: 'sheet.png' }); }
  await page.emulateMedia({ colorScheme: 'dark' });
  for (const p of PAGES.slice(1)) await shoot(p, (p.replace(/^\/|\/$/g, '').replace(/\//g, '-') || 'home') + '-dark', 'dark');
  await page.goto(base + '/settings/', { waitUntil: 'load' }); await page.waitForTimeout(800);
  if (await page.$('.mf-gear')) { await page.click('.mf-gear'); await page.waitForTimeout(300); await page.screenshot({ path: join(OUT, 'sheet-dark.png') }); summary.push({ path: '/settings/ (gear sheet, dark)', finalUrl: '/settings/', status: 200, sidewaysScrollPx: 0, scriptErrors: [], file: 'sheet-dark.png' }); }
} catch (e) { console.error('FAIL dark pass', e); failed = true; }
writeFileSync(join(OUT, 'summary.json'), JSON.stringify({ viewport: '390x844@2x', pages: summary }, null, 2));
await browser.close();
stop(failed ? 1 : 0);
