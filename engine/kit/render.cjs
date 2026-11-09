// Headless three.js renderer for kit GLBs (no network: three comes from host/public/vendor).
// node engine/kit/render.cjs JOB.json
// JOB: { glb, out_dir, size:[w,h], views:[{name, eye:[x,y,z], target:[x,y,z], fov, ortho?:halfHeight}],
//        highlight?: "node name regex" (others greyed), clay?: bool, bg?: "#rrggbb", ground?: bool, transparent?: bool }
//        view.up?: [x,y,z] camera up vector (photo cameras with roll)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../../host/public/vendor/three');
const PAGE = `<!doctype html><html><body style="margin:0;background:#000"><canvas id=c></canvas>
<script type=importmap>{"imports":{"three":"http://kit.local/three/build/three.module.js","three/addons/":"http://kit.local/three/addons/"}}</script>
<script type=module>
import * as THREE from 'three'; import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
window.go = async (job) => {
  const [W,H] = job.size || [1280, 800];
  const r = new THREE.WebGLRenderer({canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true, alpha: !!job.transparent});
  r.setSize(W, H); r.setPixelRatio(1); r.outputColorSpace = THREE.SRGBColorSpace; r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.0;
  r.shadowMap.enabled = true;
  const sc = new THREE.Scene(); sc.background = job.transparent ? null : new THREE.Color(job.bg || '#c9cdd4');
  const pm = new THREE.PMREMGenerator(r); sc.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(6, 12, 4); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, {left: -8, right: 8, top: 8, bottom: -8}); sc.add(sun);
  sc.add(new THREE.HemisphereLight(0xffffff, 0x445566, 0.4));
  if (job.ground !== false) { const g = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({opacity: 0.25})); g.rotation.x = -Math.PI/2; g.receiveShadow = true; sc.add(g);
    const grid = new THREE.GridHelper(20, 20, 0x888888, 0xaaaaaa); grid.material.opacity = 0.35; grid.material.transparent = true; sc.add(grid); }
  const gl = await new GLTFLoader().loadAsync(job.glb); const root = gl.scene; sc.add(root);
  const hi = job.highlight ? new RegExp(job.highlight) : null;
  root.traverse(o => { if (!o.isMesh) return; o.castShadow = true;
    if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();   // generator meshes often ship without normals
    let named = false; for (let p = o; p; p = p.parent) if (hi && hi.test(p.name)) named = true;
    if (hi) o.material = named ? new THREE.MeshStandardMaterial({color: 0xff3355, roughness: 0.5}) : new THREE.MeshStandardMaterial({color: 0xdddddd, roughness: 0.9, transparent: true, opacity: 0.25});
    else if (job.clay) o.material = new THREE.MeshStandardMaterial({color: 0xb8b8b8, roughness: 0.6}); });
  const out = {};
  for (const v of job.views) {
    let cam; if (v.ortho) { const a = W / H; cam = new THREE.OrthographicCamera(-v.ortho*a, v.ortho*a, v.ortho, -v.ortho, 0.01, 200); }
    else cam = new THREE.PerspectiveCamera(v.fov || 35, W / H, 0.05, 300);
    cam.position.set(...v.eye); if (v.up) cam.up.set(...v.up); cam.lookAt(new THREE.Vector3(...v.target)); r.render(sc, cam);
    out[v.name] = r.domElement.toDataURL('image/png');
  }
  return out;
};
window.ready = true;
</script></body></html>`;
(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: (job.size || [1280])[0], height: (job.size || [0, 800])[1] } });
  await p.route('http://kit.local/**', r => {
    const u = r.request().url().replace('http://kit.local/', '');
    if (u === 'index.html') return r.fulfill({ body: PAGE, contentType: 'text/html' });
    if (u.startsWith('three/')) return r.fulfill({ path: path.join(ROOT, u.slice(6)), contentType: 'text/javascript' });
    if (u === 'model.glb') return r.fulfill({ path: path.resolve(job.glb), contentType: 'model/gltf-binary' });
    r.fulfill({ status: 404, body: '' });
  });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://kit.local/index.html'); await p.waitForFunction(() => window.ready, null, { timeout: 60000 });
  const res = await p.evaluate(j => window.go({ ...j, glb: 'http://kit.local/model.glb' }), job);
  fs.mkdirSync(job.out_dir, { recursive: true });
  for (const [k, d] of Object.entries(res)) fs.writeFileSync(path.join(job.out_dir, k + '.png'), Buffer.from(d.split(',')[1], 'base64'));
  if (errs.length) console.error('page errors', errs);
  await b.close(); console.log('rendered', Object.keys(res).length);
})();
