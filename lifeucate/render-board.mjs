/* Render each baked town GLB beside the approved style board. Full frame: the board image is object-fit contain, and the camera fits the whole model.
   Usage: node render-board.mjs <board.png> <glbDir> <outDir> */
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';

const board = process.argv[2];
const glbDir = process.argv[3];
const outDir = process.argv[4];
if (!board || !glbDir || !outDir) {
  console.error('usage: node render-board.mjs <board.png> <glbDir> <outDir>');
  process.exit(2);
}
fs.mkdirSync(outDir, { recursive: true });
const root = fs.mkdtempSync('/tmp/town-preview-');
fs.copyFileSync(board, path.join(root, 'board.png'));
fs.symlinkSync(path.join(path.dirname(new URL(import.meta.url).pathname), 'node_modules', 'three'), path.join(root, 'three'));
const manifest = JSON.parse(fs.readFileSync(path.join(glbDir, 'manifest.json'), 'utf8'));
for (const a of manifest.assets) fs.copyFileSync(path.join(glbDir, a.file), path.join(root, a.id + '.glb'));

const html = `<!doctype html><meta charset="utf-8"><title>board</title>
<style>
  html,body{margin:0;height:100%;background:#f6f1ea;overflow:hidden}
  .row{display:flex;width:100vw;height:100vh}
  .pane{flex:1;min-width:0;min-height:0;display:flex;align-items:center;justify-content:center}
  img{max-width:100%;max-height:100%;object-fit:contain;display:block}
  canvas{width:100%;height:100%;display:block}
</style>
<div class="row"><div class="pane"><img src="/board.png" alt="Approved style board"></div><div class="pane" id="view"></div></div>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
const id = new URLSearchParams(location.search).get('m');
const pane = document.getElementById('view');
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.78;
renderer.outputColorSpace = THREE.SRGBColorSpace;
pane.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf6f1ea);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;
scene.add(new THREE.HemisphereLight(0xfff6ea, 0xb7c6d6, 0.22));
const sun = new THREE.DirectionalLight(0xfff8ef, 0.85);
sun.position.set(4, 8, 6);
scene.add(sun);
const fill = new THREE.DirectionalLight(0xd5e4f5, 0.18);
fill.position.set(-5, 3, -2);
scene.add(fill);
async function frame() {
while (pane.clientWidth < 100) await new Promise((r) => requestAnimationFrame(r));
renderer.setSize(pane.clientWidth, pane.clientHeight);
const camera = new THREE.PerspectiveCamera(32, pane.clientWidth / pane.clientHeight, 0.05, 200);
const loader = new GLTFLoader();
loader.load('/' + id + '.glb', (gltf) => {
  const model = gltf.scene;
  model.traverse((o) => { if (o.name === 'lod1') o.visible = false; });
  scene.add(model);
  const box = new THREE.Box3().setFromObject(model);
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const dist = sphere.radius / Math.sin(THREE.MathUtils.degToRad(16)) * 1.12;
  camera.position.copy(sphere.center).add(new THREE.Vector3(dist * 0.85, dist * 0.42, dist * 0.9));
  camera.near = Math.max(0.01, dist / 200);
  camera.far = dist * 8;
  camera.lookAt(sphere.center);
  camera.updateProjectionMatrix();
  renderer.render(scene, camera);
  window.__ready = 1;
}, undefined, (err) => { document.title = 'ERR ' + err; window.__ready = -1; });
}
frame();
</script>`;
fs.writeFileSync(path.join(root, 'index.html'), html);

const mime = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.glb': 'model/gltf-binary' };
const server = createServer((req, res) => {
  const url = decodeURIComponent(req.url.split('?')[0]);
  const rel = url === '/' ? 'index.html' : url.replace(/^\/+/, '');
  const file = path.join(root, rel);
  if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end('no'); return; }
  res.writeHead(200, { 'content-type': mime[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const chrome = 'google-chrome';
const only = process.argv[5];
const list = only ? manifest.assets.filter((a) => a.id === only) : manifest.assets;
for (const a of list) {
  const shot = path.join(outDir, a.id + '-beside-board.png');
  if (fs.existsSync(shot)) fs.unlinkSync(shot);
  await new Promise((resolve, reject) => {
    const p = spawn(chrome, [
      '--headless=new', '--no-sandbox', '--disable-gpu', '--use-angle=swiftshader', '--hide-scrollbars',
      `--user-data-dir=/tmp/chrome-shot-${a.id}`,
      '--window-size=1920,1080', '--virtual-time-budget=8000',
      `--screenshot=${shot}`, `http://127.0.0.1:${port}/index.html?m=${a.id}`,
    ], { stdio: 'ignore' });
    const started = Date.now();
    const timer = setInterval(() => {
      if (fs.existsSync(shot) && fs.statSync(shot).size > 1000 && Date.now() - started > 7000) {
        clearInterval(timer);
        setTimeout(() => { try { p.kill('SIGKILL'); } catch { /* already gone */ } resolve(); }, 400);
      } else if (Date.now() - started > 25000) {
        clearInterval(timer);
        try { p.kill('SIGKILL'); } catch { /* already gone */ }
        reject(new Error('timeout ' + a.id));
      }
    }, 300);
  });
  console.log(shot);
}
server.close();
console.log('rendered', list.length);
