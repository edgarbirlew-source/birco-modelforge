// Verifies the red maple draft GLBs against both CPU and WebGL wind deformation.
// Run with Playwright and Chromium available. Set MODELFORGE_CHROMIUM to use system Chromium.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { chromium } from 'playwright';

const root = new URL('../', import.meta.url);
const assets = 'evidence/landscape/red-maple-prototype-v4/';
const engine = 'host/public/flora/engine/wind.mjs';
const fixture = 'tests/fixtures/landscape_red_maple_wind_parity.mjs';
const hashes = Object.fromEntries((await readFile(new URL(assets + 'sha256.txt', root), 'utf8'))
  .trim().split('\n').map(line => {
    const [digest, file] = line.split(/\s+/);
    return [file, digest];
  }));
const files = new Map(await Promise.all([engine, fixture, ...Object.keys(hashes).map(name => assets + name)]
  .map(async name => ['/' + name, await readFile(new URL(name, root))])));
for (const [file, expected] of Object.entries(hashes)) {
  assert.equal(createHash('sha256').update(files.get('/' + assets + file)).digest('hex'), expected, file);
}

const server = createServer((request, response) => {
  if (request.url === '/') {
    response.writeHead(200, { 'Content-Type': 'text/html' });
    return response.end(`<!doctype html><canvas></canvas><script type="module" src="/${fixture}"></script>`);
  }
  const file = files.get(request.url);
  if (!file) return response.writeHead(404).end();
  const mime = request.url.endsWith('.mjs') ? 'text/javascript' : 'model/gltf-binary';
  response.writeHead(200, { 'Content-Type': mime });
  response.end(file);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));

let browser;
try {
  browser = await chromium.launch({
    executablePath: process.env.MODELFORGE_CHROMIUM,
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });
  const page = await browser.newPage();
  await page.goto('http://127.0.0.1:' + server.address().port);
  await page.waitForFunction(() => window.result !== undefined, { timeout: 60_000 });
  const result = await page.evaluate(() => window.result);
  const shaderSha256 = createHash('sha256').update(files.get('/' + engine)).digest('hex');
  console.log(JSON.stringify({ shaderSha256, prototypeHashes: hashes, chromium: browser.version(), ...result }, null, 2));
  assert(result.pass, result.error || 'CPU/WebGL parity exceeded tolerance');
} finally {
  await browser?.close();
  server.close();
}
