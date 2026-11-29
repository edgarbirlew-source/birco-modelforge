// Rig proof sheets: renders a rigged GLB with three.js (the Workbench's own copy) in headless Chromium, posed at chosen
// clip times, from chosen views, into one JPEG grid. Clay shading by default so folds and creases show.
//   node tools/rig/render.mjs model.glb out.jpg --clips=Run@0.25,Sit@0.5 --views=side,front34,front --size=420 [--mats] [--label=Title]
// Several models side by side (before | after): pass model.glb several times with --cols=models.
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');

const args = process.argv.slice(2), flags = Object.fromEntries(args.filter(a => a.startsWith('--')).map(a => { const [k, v] = a.slice(2).split('='); return [k, v ?? true]; }));
const files = args.filter(a => !a.startsWith('--')), out = files.pop();
const VENDOR = resolve(new URL('../../host/public/vendor', import.meta.url).pathname);
const clips = String(flags.clips || 'rest').split(',').map(s => { const [n, t] = s.split('@'); return { name: n, t: t == null ? 0 : +t }; });
const views = String(flags.views || 'side,front34').split(','), size = +(flags.size || 420), mats = !!flags.mats;
const labels = String(flags.labels || '').split('|');
const page = `<!doctype html><html><body style="margin:0;background:#fff">
<script type="importmap">{"imports":{"three":"/vendor/three/build/three.module.js","three/addons/":"/vendor/three/addons/"}}</script>
<script type="module">
import * as THREE from 'three'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(${size}, ${size}); r.setPixelRatio(1); document.body.appendChild(r.domElement);
window.shoot = async (url, clipName, tNorm, view, mats) => {
  const g = await new GLTFLoader().loadAsync(url), sc = new THREE.Scene(); sc.background = new THREE.Color(0xf4f4f2);
  sc.add(new THREE.HemisphereLight(0xffffff, 0x888877, 1.6)); const d = new THREE.DirectionalLight(0xffffff, 2.2); d.position.set(3, 5, 4); sc.add(d); const d2 = new THREE.DirectionalLight(0xffffff, .7); d2.position.set(-4, 2, -3); sc.add(d2);
  const root = g.scene; sc.add(root);
  if (!mats) root.traverse(o => { if (o.isMesh) o.material = new THREE.MeshStandardMaterial({ color: 0xd9cfc0, roughness: .62, metalness: 0, side: THREE.DoubleSide, flatShading: false }); });
  const box0 = new THREE.Box3().setFromObject(root);
  const clip = g.animations.find(a => a.name === clipName);
  if (clip) { const m = new THREE.AnimationMixer(root); m.clipAction(clip).play(); m.setTime(tNorm * clip.duration); }
  root.updateMatrixWorld(true);
  const box = new THREE.Box3(); root.traverse(o => { if (o.isSkinnedMesh) { o.skeleton.update(); o.computeBoundingBox?.(); } });
  box.copy(box0); const c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3()), R = Math.max(s.x, s.y, s.z) * .78;
  // ground line
  const gr = new THREE.Mesh(new THREE.PlaneGeometry(R * 8, R * 8), new THREE.MeshStandardMaterial({ color: 0xe6e2da, roughness: 1 })); gr.rotation.x = -Math.PI / 2; gr.position.y = box0.min.y - 1e-3; sc.add(gr);
  const grid = new THREE.GridHelper(R * 8, 40, 0xbbb6aa, 0xd2cdc2); grid.position.y = box0.min.y; sc.add(grid);
  const cam = new THREE.PerspectiveCamera(30, 1, R / 50, R * 50);
  const dirs = { side: [1, .12, 0], sideL: [-1, .12, 0], front: [0, .15, 1], rear: [0, .15, -1], front34: [.8, .35, .9], rear34: [-.8, .35, -.9], top: [0, 1, .001], under: [.3, -.5, .8], low: [.9, .05, .5] };
  const dv = new THREE.Vector3(...(dirs[view] || dirs.side)).normalize();
  // the model's front is +Z after Rig it's frame? use the rig's forward when present
  const fwd = g.scene.userData?.rig?.forward; if (fwd) { const yaw = Math.atan2(fwd[0], fwd[2]); dv.applyAxisAngle(new THREE.Vector3(0, 1, 0), yaw); }
  cam.position.copy(c).addScaledVector(dv, R / Math.tan(15 * Math.PI / 180) * 1.0); cam.lookAt(c);
  r.render(sc, cam); return r.domElement.toDataURL('image/jpeg', .9);
};
window.ready = true;
</script></body></html>`;
const srv = createServer((q, s) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  try {
    if (u === '/') { s.setHeader('content-type', 'text/html'); return s.end(page); }
    if (u.startsWith('/vendor/')) { s.setHeader('content-type', u.endsWith('.js') ? 'text/javascript' : 'application/octet-stream'); return s.end(readFileSync(join(VENDOR, u.slice(8)))); }
    if (u.startsWith('/m/')) { s.setHeader('content-type', 'model/gltf-binary'); return s.end(readFileSync(files[+u.slice(3)])); }
  } catch { }
  s.statusCode = 404; s.end();
}).listen(0);
const port = srv.address().port, b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage();
p.on('pageerror', e => console.error('page', e.message));
await p.goto(`http://127.0.0.1:${port}/`); await p.waitForFunction(() => window.ready);
// grid: one row per (model, clip), one column per view; with --cols=models: rows = clip x view, columns = models
const tiles = [];
for (let mi = 0; mi < files.length; mi++) for (const c of clips) for (const v of views) tiles.push({ mi, c, v, img: await p.evaluate(([u, n, t, v, m]) => window.shoot(u, n, t, v, m), [`/m/${mi}`, c.name, c.t, v, mats]) });
const byModels = flags.cols === 'models', cols = byModels ? files.length : views.length, rows = Math.ceil(tiles.length / cols);
const order = byModels ? clips.flatMap(c => views.map(v => files.map((_, mi) => tiles.find(t => t.mi === mi && t.c === c && t.v === v)))).flat() : tiles;
const html = `<html><body style="margin:0;background:#fff;font:600 15px system-ui">${flags.title ? `<div style="padding:8px 10px;font-size:18px">${flags.title}</div>` : ''}
<div style="display:grid;grid-template-columns:repeat(${cols},${size}px);gap:4px;padding:4px">${order.map(t => `<div style="position:relative"><img src="${t.img}" width=${size} height=${size}><div style="position:absolute;left:6px;top:4px;background:#fffc;padding:1px 6px;border-radius:4px">${labels[t.mi] ? labels[t.mi] + ' · ' : ''}${t.c.name === 'rest' ? 'rest' : t.c.name + ' ' + Math.round(t.c.t * 100) + '%'} · ${t.v}</div></div>`).join('')}</div></body></html>`;
const p2 = await b.newPage({ viewport: { width: cols * (size + 4) + 4, height: 100 } }); await p2.setContent(html); await p2.waitForTimeout(200);
writeFileSync(out, await p2.screenshot({ type: 'jpeg', quality: 88, fullPage: true }));
await b.close(); srv.close(); console.log('wrote', out, rows + 'x' + cols);
